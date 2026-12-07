"""TLS hardening (issue 559): CNSA 1.0 diagnostics with no behaviour change.

- The default configuration still connects to servers whose chain uses an
  ECDSA P-256 CA (and P-384). Weak user-supplied mTLS material is only logged.
- ``verify_ssl=False`` logs a warning but still disables verification.
"""

from __future__ import annotations

import asyncio
import http.server
import shutil
import ssl
import subprocess
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient
from camunda_orchestration_sdk.runtime.configuration_resolver import (
    CamundaSdkConfigPartial,
    ConfigurationResolver,
)
from camunda_orchestration_sdk.runtime.tls import (
    _pem_certificates,
    build_ssl_context,
    describe_weak_key,
    openssl_supports_hybrid_pq,
    warn_if_verify_disabled,
    warn_on_weak_mtls_material,
)

pytestmark = pytest.mark.skipif(
    shutil.which("openssl") is None,
    reason="openssl CLI needed to mint test certificates",
)


class CaptureLogger:
    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    def debug(self, msg: str, *a: Any, **k: Any) -> None:
        self.records.append(("debug", msg))

    def info(self, msg: str, *a: Any, **k: Any) -> None:
        self.records.append(("info", msg))

    def warning(self, msg: str, *a: Any, **k: Any) -> None:
        self.records.append(("warning", msg))

    def error(self, msg: str, *a: Any, **k: Any) -> None:
        self.records.append(("error", msg))

    def warnings(self) -> list[str]:
        return [m for lvl, m in self.records if lvl == "warning"]


def _run(*args: str) -> None:
    r = subprocess.run(["openssl", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"openssl {' '.join(args)} failed: {r.stderr}")


# Python 3.13+ verifies with VERIFY_X509_STRICT, so mint RFC 5280-conformant
# certificates (CA basicConstraints, SKI/AKI, keyUsage).
_OPENSSL_CNF = """\
[req]
distinguished_name = dn
[dn]
[v3_ca]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
[v3_leaf]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost, IP:127.0.0.1
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
"""


def _cnf(d: Path) -> str:
    p = d / "openssl.cnf"
    p.write_text(_OPENSSL_CNF)
    return str(p)


def _keygen(path: Path, kind: str) -> None:
    if kind.startswith("rsapss"):
        _run(
            "genpkey",
            "-algorithm",
            "RSA-PSS",
            "-pkeyopt",
            f"rsa_keygen_bits:{kind[6:]}",
            "-out",
            str(path),
        )
    elif kind.startswith("rsa"):
        _run("genrsa", "-out", str(path), kind[3:])
    else:
        # "-explicit" suffix: encode the curve as explicit ECParameters instead
        # of a named-curve OID (both encodings are valid in X.509).
        base, explicit = kind.removesuffix("-explicit"), kind.endswith("-explicit")
        curve = {"p256": "prime256v1", "p384": "secp384r1"}[base]
        args = ["ecparam", "-name", curve, "-genkey", "-noout", "-out", str(path)]
        if explicit:
            args[3:3] = ["-param_enc", "explicit"]
        _run(*args)


def _make_ca(d: Path, kind: str) -> tuple[Path, Path]:
    key, crt = d / f"ca-{kind}.key", d / f"ca-{kind}.pem"
    _keygen(key, kind)
    _run(
        "req",
        "-x509",
        "-new",
        "-key",
        str(key),
        "-out",
        str(crt),
        "-config",
        _cnf(d),
        "-extensions",
        "v3_ca",
        "-sha384",
        "-days",
        "2",
        "-subj",
        f"/CN=test-ca-{kind}",
    )
    return key, crt


def _make_leaf(d: Path, ca_key: Path, ca_crt: Path, kind: str) -> tuple[Path, Path]:
    key, csr, crt = d / f"srv-{kind}.key", d / f"srv-{kind}.csr", d / f"srv-{kind}.pem"
    cnf = _cnf(d)
    _keygen(key, kind)
    _run(
        "req",
        "-new",
        "-key",
        str(key),
        "-out",
        str(csr),
        "-config",
        cnf,
        "-subj",
        "/CN=localhost",
    )
    _run(
        "x509",
        "-req",
        "-in",
        str(csr),
        "-CA",
        str(ca_crt),
        "-CAkey",
        str(ca_key),
        "-set_serial",
        "1",
        "-sha384",
        "-out",
        str(crt),
        "-days",
        "2",
        "-extfile",
        cnf,
        "-extensions",
        "v3_leaf",
    )
    return key, crt


@pytest.fixture(scope="module")
def certdir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("tls559")


# ---------------------------------------------------------------------------
# Key classification — every weak/strong class, not one instance
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("p256", "EC P-256"),
        ("p384", None),
        ("p256-explicit", "EC P-256"),
        ("p384-explicit", None),
        ("rsa2048", "RSA-2048"),
        ("rsa3072", None),
        ("rsapss2048", "RSA-2048"),
        ("rsapss3072", None),
    ],
)
def test_describe_weak_key(certdir: Path, kind: str, expected: str | None) -> None:
    _, crt = _make_ca(certdir, kind)
    ders = _pem_certificates(crt.read_text())
    assert len(ders) == 1
    assert describe_weak_key(ders[0]) == expected


@pytest.mark.parametrize("label", ["CERTIFICATE", "X509 CERTIFICATE", "TRUSTED CERTIFICATE"])
def test_pem_certificates_accepts_every_openssl_cert_label(
    certdir: Path, label: str
) -> None:
    _, crt = _make_ca(certdir, "rsa2048")
    pem = crt.read_text().replace("CERTIFICATE-----", f"{label}-----")
    ders = _pem_certificates(pem)
    assert len(ders) == 1
    assert describe_weak_key(ders[0]) == "RSA-2048"
    log = CaptureLogger()
    warn_on_weak_mtls_material(log, ca_pem=pem)
    assert len(log.warnings()) == 1


def test_describe_weak_key_tolerates_garbage() -> None:
    assert describe_weak_key(b"\x30\x03\x02\x01") is None
    assert describe_weak_key(b"") is None


def test_weak_material_logs_single_warning_and_is_still_loaded(certdir: Path) -> None:
    _, p256 = _make_ca(certdir, "p256")
    _, rsa = _make_ca(certdir, "rsa2048")
    log = CaptureLogger()
    warn_on_weak_mtls_material(log, cert_pem=rsa.read_text(), ca_pem=p256.read_text())
    w = log.warnings()
    assert len(w) == 1
    assert "EC P-256" in w[0] and "RSA-2048" in w[0]

    config = (
        ConfigurationResolver(
            environment={}, explicit_configuration={"CAMUNDA_MTLS_CA": p256.read_text()}
        )
        .resolve()
        .effective
    )
    log2 = CaptureLogger()
    ctx = build_ssl_context(config, logger=log2)
    assert isinstance(ctx, ssl.SSLContext)  # never rejected
    assert len(log2.warnings()) == 1


def test_strong_material_does_not_warn(certdir: Path) -> None:
    _, p384 = _make_ca(certdir, "p384")
    log = CaptureLogger()
    warn_on_weak_mtls_material(log, ca_pem=p384.read_text())
    assert log.warnings() == []


# ---------------------------------------------------------------------------
# Regression: default config still connects to P-256 (and P-384) chains
# ---------------------------------------------------------------------------


@pytest.fixture
def tls_server(
    certdir: Path, request: pytest.FixtureRequest
) -> Iterator[tuple[str, Path]]:
    kind: str = request.param
    ca_key, ca_crt = _make_ca(certdir, kind)
    srv_key, srv_crt = _make_leaf(certdir, ca_key, ca_crt, kind)

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, format: str, *args: Any) -> None:
            pass

    httpd = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.minimum_version = ssl.TLSVersion.TLSv1_2
    sctx.load_cert_chain(str(srv_crt), str(srv_key))
    httpd.socket = sctx.wrap_socket(httpd.socket, server_side=True)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        yield f"https://localhost:{httpd.server_address[1]}/", ca_crt
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.mark.parametrize("tls_server", ["p256", "p384"], indirect=True)
def test_default_config_connects_to_ec_ca_chain(tls_server: tuple[str, Path]) -> None:
    """Exercise the SDK-owned HTTP clients: the CA context must be injected."""
    url, ca_crt = tls_server
    configuration: CamundaSdkConfigPartial = {
        "CAMUNDA_AUTH_STRATEGY": "NONE",
        "CAMUNDA_REST_ADDRESS": url,
        "CAMUNDA_MTLS_CA": ca_crt.read_text(),
    }
    client = CamundaClient(configuration=configuration, logger=CaptureLogger())
    assert isinstance(client.client._verify_ssl, ssl.SSLContext)
    assert client.client.get_httpx_client().get(url).text == "ok"

    async def _async_get() -> str:
        aclient = CamundaAsyncClient(
            configuration=configuration, logger=CaptureLogger()
        )
        assert isinstance(aclient.client._verify_ssl, ssl.SSLContext)
        r = await aclient.client.get_async_httpx_client().get(url)
        return r.text

    assert asyncio.run(_async_get()) == "ok"


# ---------------------------------------------------------------------------
# verify_ssl=False warning (behaviour unchanged)
# ---------------------------------------------------------------------------


def test_verify_disabled_warns() -> None:
    log = CaptureLogger()
    warn_if_verify_disabled(False, log)
    assert len(log.warnings()) == 1 and "verify_ssl=False" in log.warnings()[0]
    for v in (True, "/path/ca.pem", ssl.create_default_context()):
        log = CaptureLogger()
        warn_if_verify_disabled(v, log)
        assert log.warnings() == []


@pytest.mark.parametrize("verify", [False, True])
def test_client_warns_on_verify_ssl_false_without_changing_it(verify: bool) -> None:
    log = CaptureLogger()
    client = CamundaClient(
        configuration={"CAMUNDA_AUTH_STRATEGY": "NONE"}, logger=log, verify_ssl=verify
    )
    hits = [w for w in log.warnings() if "verify_ssl=False" in w]
    assert len(hits) == (1 if verify is False else 0)
    assert client.client._verify_ssl is verify  # behaviour unchanged


# ---------------------------------------------------------------------------
# OpenSSL version note
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("version", "info", "expected"),
    [
        ("OpenSSL 3.5.0 8 Apr 2025", (3, 5, 0, 0, 0), True),
        ("OpenSSL 3.6.1", (3, 6, 1, 0, 0), True),
        ("OpenSSL 3.0.13", (3, 0, 0, 13, 0), False),
        ("LibreSSL 3.3.6", (3, 3, 6, 0, 0), False),
    ],
)
def test_openssl_supports_hybrid_pq(
    version: str, info: tuple[int, ...], expected: bool
) -> None:
    assert openssl_supports_hybrid_pq(version, info) is expected
