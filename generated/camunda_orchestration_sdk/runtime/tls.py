"""Build an ``ssl.SSLContext`` from the unified TLS configuration.

This module is the single place that translates ``CAMUNDA_MTLS_*`` config
fields into a stdlib ``ssl.SSLContext`` that can be handed to httpx.

It supports three modes:

1. **CA-only** — trust a self-signed server certificate (no client identity).
2. **Client cert + key** — present a client identity using system CAs.
3. **Full mTLS** — both a custom CA and a client cert/key pair.

Key-strength guidance (CNSA 1.0)
--------------------------------

For client keys and private CAs, use **ECDSA P-384** or **RSA-3072 or
larger**. Google Chrome stops trusting TLS chains that contain an ECDSA P-256
CA key from 2027-03-15. When the configured mTLS material contains an EC P-256
key or an RSA key shorter than 3072 bits, the SDK logs one warning naming the
key type. It never rejects the material, so existing setups keep working.

The SDK deliberately does not pin TLS versions, key-exchange groups, curves,
signature algorithms or ciphers. That lets OpenSSL 3.5+ negotiate the hybrid
post-quantum key exchange X25519MLKEM768 when the server supports it, and keeps
the SDK compatible with every Camunda 8 server certificate chain (P-256
included).
"""

from __future__ import annotations

import ssl
import tempfile
from pathlib import Path
import base64
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .configuration_resolver import CamundaSdkConfiguration
    from .logging import CamundaLogger


def build_ssl_context(
    config: CamundaSdkConfiguration, logger: CamundaLogger | None = None
) -> ssl.SSLContext | None:
    """Return an ``ssl.SSLContext`` configured for custom TLS, or ``None``.

    Supports three modes:

    1. **CA-only** — trust a self-signed server certificate without presenting
       a client identity (set ``CAMUNDA_MTLS_CA`` / ``CAMUNDA_MTLS_CA_PATH``).
    2. **Client cert + key** — present a client identity using system CAs.
    3. **Full mTLS** — both a custom CA *and* a client cert/key pair.

    Returns ``None`` when no ``CAMUNDA_MTLS_*`` fields are set.

    Inline PEM values (``CAMUNDA_MTLS_CERT``, ``CAMUNDA_MTLS_KEY``,
    ``CAMUNDA_MTLS_CA``) take precedence over their ``_PATH`` counterparts.

    When ``logger`` is given, weak key material (EC P-256, RSA < 3072 bits)
    in the client certificate or CA is reported as a single warning. The
    material is still used.
    """

    # Resolve cert material — inline takes precedence over path.
    cert_pem = config.CAMUNDA_MTLS_CERT or _read_path(config.CAMUNDA_MTLS_CERT_PATH)
    key_pem = config.CAMUNDA_MTLS_KEY or _read_path(config.CAMUNDA_MTLS_KEY_PATH)
    ca_pem = config.CAMUNDA_MTLS_CA or _read_path(config.CAMUNDA_MTLS_CA_PATH)
    passphrase = config.CAMUNDA_MTLS_KEY_PASSPHRASE

    if not cert_pem and not key_pem and not ca_pem:
        return None

    if logger is not None:
        warn_on_weak_mtls_material(logger, cert_pem=cert_pem, ca_pem=ca_pem)

    ctx = ssl.create_default_context()

    if ca_pem:
        ctx.load_verify_locations(cadata=ca_pem)

    # Client cert + key pair (for mutual TLS).
    if cert_pem and key_pem:
        _load_cert_chain(ctx, cert_pem, key_pem, passphrase)

    return ctx


def _read_path(path: str | None) -> str | None:
    """Read a PEM file and return its contents, or ``None``."""
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"mTLS certificate file not found: {path}")
    return p.read_text(encoding="utf-8")


def _load_cert_chain(
    ctx: ssl.SSLContext,
    cert_pem: str,
    key_pem: str,
    passphrase: str | None,
) -> None:
    """Load a cert+key pair into the SSL context.

    ``ssl.SSLContext.load_cert_chain`` requires file paths, so we write
    inline PEM material to secure temp files, load them, then clean up.
    """
    cert_path = _write_temp_pem(cert_pem)
    key_path = _write_temp_pem(key_pem)
    try:
        ctx.load_cert_chain(
            certfile=str(cert_path),
            keyfile=str(key_path),
            password=passphrase or None,
        )
    finally:
        cert_path.unlink(missing_ok=True)
        key_path.unlink(missing_ok=True)


def _write_temp_pem(pem: str) -> Path:
    """Write PEM material to a secure temporary file and return its path.

    The file is created with owner-read/write only (0o600) to protect
    private key material on disk.  Callers should unlink the file as
    soon as it has been loaded.
    """
    import os

    fd = tempfile.NamedTemporaryFile(
        mode="w", suffix=".pem", delete=False, encoding="utf-8"
    )
    try:
        fd.write(pem)
    finally:
        fd.close()
    os.chmod(fd.name, 0o600)
    return Path(fd.name)


# ---------------------------------------------------------------------------
# Diagnostics (log only — never change behaviour)
# ---------------------------------------------------------------------------

_PQ_MIN_OPENSSL = (3, 5)
_openssl_note_logged = False


def warn_if_verify_disabled(verify: object, logger: CamundaLogger) -> None:
    """Log a warning when TLS certificate verification is disabled.

    ``verify_ssl=False`` turns off all certificate checks. Behaviour is not
    changed; this only makes the insecure setting visible.
    """
    if verify is False:
        logger.warning(
            "TLS certificate verification is disabled (verify_ssl=False). "
            "The connection is vulnerable to interception; use this only for "
            "local development. To trust a private CA, set CAMUNDA_MTLS_CA or "
            "CAMUNDA_MTLS_CA_PATH instead."
        )


def log_openssl_pq_note(logger: CamundaLogger) -> None:
    """Log a one-time debug note when OpenSSL cannot do hybrid PQ key exchange."""
    global _openssl_note_logged
    if _openssl_note_logged:
        return
    _openssl_note_logged = True
    if not openssl_supports_hybrid_pq():
        logger.debug(
            f"Python is linked against {ssl.OPENSSL_VERSION}; the post-quantum "
            "hybrid key exchange X25519MLKEM768 needs OpenSSL 3.5 or later. "
            "TLS connections use classical key exchange."
        )


def openssl_supports_hybrid_pq(
    version: str | None = None,
    version_info: tuple[int, ...] | None = None,
) -> bool:
    """Return True when the linked OpenSSL offers X25519MLKEM768 by default."""
    version = ssl.OPENSSL_VERSION if version is None else version
    version_info = ssl.OPENSSL_VERSION_INFO if version_info is None else version_info
    if not version.startswith("OpenSSL"):
        return False  # LibreSSL / BoringSSL builds: not assumed
    return tuple(version_info[:2]) >= _PQ_MIN_OPENSSL


def warn_on_weak_mtls_material(
    logger: CamundaLogger, *, cert_pem: str | None = None, ca_pem: str | None = None
) -> None:
    """Log one warning if mTLS certificates use EC P-256 or RSA < 3072 keys."""
    weak: list[str] = []
    for label, pem in (("client certificate", cert_pem), ("CA", ca_pem)):
        if not pem:
            continue
        for der in _pem_certificates(pem):
            desc = describe_weak_key(der)
            if desc and f"{label}: {desc}" not in weak:
                weak.append(f"{label}: {desc}")
    if weak:
        logger.warning(
            "mTLS material uses a key weaker than CNSA 1.0 ("
            + "; ".join(weak)
            + "). Prefer ECDSA P-384 or RSA-3072+; Chrome distrusts P-256 CA "
            "keys from 2027-03-15. The material is still used."
        )


# Every certificate PEM label OpenSSL's loaders accept (pem.h: PEM_STRING_X509,
# PEM_STRING_X509_OLD, PEM_STRING_X509_TRUSTED).
_PEM_CERT_RE = re.compile(
    r"-----BEGIN ((?:X509 |TRUSTED )?CERTIFICATE)-----(.+?)-----END \1-----",
    re.DOTALL,
)

# DER-encoded OIDs
_OID_RSA = bytes.fromhex("2a864886f70d010101")  # 1.2.840.113549.1.1.1
_OID_RSA_PSS = bytes.fromhex("2a864886f70d01010a")  # 1.2.840.113549.1.1.10
_OID_EC = bytes.fromhex("2a8648ce3d0201")  # 1.2.840.10045.2.1
_OID_P256 = bytes.fromhex("2a8648ce3d030107")  # 1.2.840.10045.3.1.7
_OID_PRIME_FIELD = bytes.fromhex("2a8648ce3d0101")  # 1.2.840.10045.1.1
# P-256 field prime, used to recognise explicitly-encoded ECParameters.
_P256_PRIME = 2**256 - 2**224 + 2**192 + 2**96 - 1


def _is_p256_params(der: bytes, tag: int, start: int, end: int) -> bool:
    """True if EC parameters (named OID or explicit ECParameters) denote P-256."""
    if tag == 0x06:  # namedCurve
        return der[start:end] == _OID_P256
    if tag == 0x30:  # explicit ECParameters: version, fieldID{fieldType, prime}, ...
        _, fs, fe = _children(der, start, end)[1]
        (_, ts, te), (_, ps, pe) = _children(der, fs, fe)[:2]
        return (
            der[ts:te] == _OID_PRIME_FIELD
            and int.from_bytes(der[ps:pe], "big") == _P256_PRIME
        )
    return False


def _pem_certificates(pem: str) -> list[bytes]:
    out: list[bytes] = []
    for m in _PEM_CERT_RE.finditer(pem):
        try:
            out.append(base64.b64decode("".join(m.group(2).split())))
        except ValueError:
            continue
    return out


def _tlv(data: bytes, pos: int) -> tuple[int, int, int]:
    """Parse a DER TLV at ``pos``; return (tag, content_start, content_end)."""
    tag = data[pos]
    length = data[pos + 1]
    pos += 2
    if length & 0x80:
        n = length & 0x7F
        length = int.from_bytes(data[pos : pos + n], "big")
        pos += n
    end = pos + length
    if end > len(data):
        raise ValueError("truncated DER")
    return tag, pos, end


def _children(data: bytes, start: int, end: int) -> list[tuple[int, int, int]]:
    items: list[tuple[int, int, int]] = []
    pos = start
    while pos < end:
        tag, cs, ce = _tlv(data, pos)
        items.append((tag, cs, ce))
        pos = ce
    return items


def describe_weak_key(cert_der: bytes) -> str | None:
    """Return a key description if the certificate key is EC P-256 or RSA < 3072.

    Uses a minimal DER walk of the certificate's SubjectPublicKeyInfo so it
    needs no third-party dependency. Unparseable input returns ``None``.
    """
    try:
        _, cs, ce = _tlv(cert_der, 0)
        _, ts, te = _children(cert_der, cs, ce)[0]  # tbsCertificate
        fields = _children(cert_der, ts, te)
        if fields and fields[0][0] == 0xA0:  # explicit version
            fields = fields[1:]
        _, ss, se = fields[5]  # subjectPublicKeyInfo
        (_, as_, ae), (_, bs, _) = _children(cert_der, ss, se)[:2]
        alg = _children(cert_der, as_, ae)
        oid = cert_der[alg[0][1] : alg[0][2]]
        if oid == _OID_EC and len(alg) > 1:
            if _is_p256_params(cert_der, *alg[1]):
                return "EC P-256"
            return None
        if oid in (_OID_RSA, _OID_RSA_PSS):
            # BIT STRING: first byte = unused bits, then RSAPublicKey SEQUENCE
            _, rs, re_ = _tlv(cert_der, bs + 1)
            _, ns, ne = _children(cert_der, rs, re_)[0]
            bits = int.from_bytes(cert_der[ns:ne], "big").bit_length()
            if bits < 3072:
                return f"RSA-{bits}"
        return None
    except (IndexError, ValueError):
        return None
