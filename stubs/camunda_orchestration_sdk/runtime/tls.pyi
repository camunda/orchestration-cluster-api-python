from __future__ import annotations

import ssl
from pathlib import Path
import re
from .configuration_resolver import CamundaSdkConfiguration
from .logging import CamundaLogger

def build_ssl_context(
    config: CamundaSdkConfiguration, logger: CamundaLogger | None = None
) -> ssl.SSLContext | None: ...
def _read_path(path: str | None) -> str | None: ...
def _load_cert_chain(
    ctx: ssl.SSLContext, cert_pem: str, key_pem: str, passphrase: str | None
) -> None: ...
def _write_temp_pem(pem: str) -> Path: ...

_PQ_MIN_OPENSSL = (3, 5)
_openssl_note_logged = False

def warn_if_verify_disabled(verify: object, logger: CamundaLogger) -> None: ...
def log_openssl_pq_note(logger: CamundaLogger) -> None: ...
def openssl_supports_hybrid_pq(
    version: str | None = None, version_info: tuple[int, ...] | None = None
) -> bool: ...
def warn_on_weak_mtls_material(
    logger: CamundaLogger, *, cert_pem: str | None = None, ca_pem: str | None = None
) -> None: ...

_PEM_CERT_RE = re.compile(
    r"-----BEGIN ((?:X509 |TRUSTED )?CERTIFICATE)-----(.+?)-----END \1-----",
    re.DOTALL,
)
_OID_RSA = bytes.fromhex("2a864886f70d010101")
_OID_RSA_PSS = bytes.fromhex("2a864886f70d01010a")
_OID_EC = bytes.fromhex("2a8648ce3d0201")
_OID_P256 = bytes.fromhex("2a8648ce3d030107")
_OID_PRIME_FIELD = bytes.fromhex("2a8648ce3d0101")
_P256_PRIME = 2**256 - 2**224 + 2**192 + 2**96 - 1

def _is_p256_params(der: bytes, tag: int, start: int, end: int) -> bool: ...
def _pem_certificates(pem: str) -> list[bytes]: ...
def _tlv(data: bytes, pos: int) -> tuple[int, int, int]: ...
def _children(data: bytes, start: int, end: int) -> list[tuple[int, int, int]]: ...
def describe_weak_key(cert_der: bytes) -> str | None: ...
