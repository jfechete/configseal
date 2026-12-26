import re

from cryptography.fernet import Fernet, InvalidToken

SEALED_SUFFIX = "_enc"

_SECTION_RE = re.compile(r"^\s*\[(?P<name>[^]]+)\]\s*$")
_COMMENT_RE = re.compile(r"^\s*[#;]")
_OPTION_RE = re.compile(
    r"^(?P<indent>\s*)(?P<key>[^=:\s][^=:]*?)\s*(?P<sep>[=:])\s*(?P<value>.*?)\s*$"
)


def generate_key_hex() -> str:
    """Generate a new random Fernet key, hex-encoded for easy storage."""
    return Fernet.generate_key().hex()


def seal_text(text: str, key_hex: str) -> str:
    """Encrypt plaintext values of sealed keys/sections in an ini document.

    A value is sealed if its key ends with ``_enc`` or its section name
    ends with ``_enc``. Values that are already sealed are left untouched.
    """
    return _transform_text(text, key_hex, _seal_value)


def unseal_text(text: str, key_hex: str) -> str:
    """Decrypt sealed values in an ini document, e.g. for editing."""
    return _transform_text(text, key_hex, _unseal_value)


def has_sealed_fields(text: str) -> bool:
    """Check whether a document declares any sealed keys/sections.

    This only inspects key/section names, so it does not require a key.
    """
    section = ""
    for line in text.splitlines():
        if _COMMENT_RE.match(line):
            continue

        section_match = _SECTION_RE.match(line)
        if section_match:
            section = section_match.group("name")
            continue

        option_match = _OPTION_RE.match(line)
        if option_match and _is_sealed(section, option_match.group("key")):
            return True

    return False


def _transform_text(text: str, key_hex: str, transform) -> str:
    fernet = _fernet_from_hex(key_hex)
    section = ""
    lines = []

    for line in text.splitlines():
        if _COMMENT_RE.match(line):
            lines.append(line)
            continue

        section_match = _SECTION_RE.match(line)
        if section_match:
            section = section_match.group("name")
            lines.append(line)
            continue

        option_match = _OPTION_RE.match(line)
        if option_match and _is_sealed(section, option_match.group("key")):
            new_value = transform(fernet, option_match.group("value"))
            lines.append(
                f"{option_match.group('indent')}{option_match.group('key')} "
                f"{option_match.group('sep')} {new_value}"
            )
        else:
            lines.append(line)

    result = "\n".join(lines)
    if text.endswith("\n"):
        result += "\n"
    return result


def _is_sealed(section: str, key: str) -> bool:
    return section.endswith(SEALED_SUFFIX) or key.endswith(SEALED_SUFFIX)


def _seal_value(fernet: Fernet, value: str) -> str:
    if _looks_sealed(fernet, value):
        return value
    return fernet.encrypt(value.encode("utf-8")).decode("ascii")


def _unseal_value(fernet: Fernet, value: str) -> str:
    try:
        return fernet.decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as e:
        raise ValueError("Incorrect key or corrupted value") from e


def _looks_sealed(fernet: Fernet, value: str) -> bool:
    try:
        fernet.decrypt(value.encode("utf-8"))
        return True
    except InvalidToken:
        return False
    except Exception:
        return False


def _fernet_from_hex(key_hex: str) -> Fernet:
    try:
        key = bytes.fromhex(key_hex.strip())
    except ValueError as e:
        raise ValueError("Invalid key format, expected hex string") from e

    try:
        return Fernet(key)
    except ValueError as e:
        raise ValueError("Invalid Fernet key") from e
