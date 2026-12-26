import configparser
import os
from functools import cache
from pathlib import Path

from .core import has_sealed_fields, unseal_text

__all__ = ["read_config", "read_text"]


@cache
def read_config(
    filename: str, key: str | None=None, creds: str="configseal-key"
) -> configparser.ConfigParser:
    """Load an ini file and return it with sealed (``*_enc``) values decrypted.

    :param filename: Path to the ini file.
    :param key: Hex-encoded Fernet key, supplied manually.
    :param creds: systemd credential ID to load the key from
        (reads ``$CREDENTIALS_DIRECTORY/<creds>``).
    """
    content = read_text(filename, key=key, creds=creds)
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(content)
    return config


@cache
def read_text(
    filename: str, key: str | None=None, creds: str="configseal-key"
) -> str:
    """Read an ini file and decrypt any sealed (``*_enc``) values.

    :param filename: Path to the ini file.
    :param key: Hex-encoded Fernet key, supplied manually.
    :param creds: systemd credential ID to load the key from
        (reads ``$CREDENTIALS_DIRECTORY/<creds>``).
    """
    content = Path(filename).read_text(encoding="utf-8")
    if not has_sealed_fields(content):
        return content

    key_hex = _resolve_key(key, creds)
    return unseal_text(content, key_hex)


def _resolve_key(key: str | None, creds: str="configseal-key") -> str:
    if key:
        return key

    creds_dir = os.environ.get("CREDENTIALS_DIRECTORY")
    if not creds_dir:
        raise ValueError(
            "CREDENTIALS_DIRECTORY is not set; cannot load systemd credential"
        )

    cred_path = Path(creds_dir) / creds
    if not cred_path.exists():
        raise ValueError(f"Credential '{creds}' not found in {creds_dir}")

    return cred_path.read_text(encoding="utf-8").strip()
