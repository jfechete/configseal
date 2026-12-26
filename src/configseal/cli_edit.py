import argparse
import getpass
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .core import generate_key_hex, has_sealed_fields, seal_text, unseal_text

DEFAULT_TEMPLATE = "[section]\nkey = value\nkey_enc = secret\n"


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    edit_file(Path(args.file))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="configseal-edit",
        description="Create or edit an ini file with sealed (encrypted) values",
    )
    parser.add_argument("file", help="Path to the ini file")
    return parser


def edit_file(path: Path) -> None:
    if not path.exists():
        print(f"{path} does not exist, creating new file.")
        plaintext = _run_editor(DEFAULT_TEMPLATE)
        _save(path, plaintext, key_hex=None)
    else:
        original = path.read_text(encoding="utf-8")
        key_hex = getpass.getpass("Key: ") if has_sealed_fields(original) else None
        editable = unseal_text(original, key_hex) if key_hex else original
        new_plaintext = _run_editor(editable)

        if new_plaintext == editable:
            print("No changes made.")
            return

        _save(path, new_plaintext, key_hex)


def _save(path: Path, plaintext: str, key_hex: str | None) -> None:
    if has_sealed_fields(plaintext):
        if key_hex is None:
            key_hex = generate_key_hex()
            print("New sealed fields detected, generated a new key.")
            print("Save this key, it will not be shown again:")
            print(key_hex)
        plaintext = seal_text(plaintext, key_hex)

    path.write_text(plaintext, encoding="utf-8")
    print(f"Saved {path}")


def _run_editor(initial_content: str) -> str:
    editor = os.environ.get("EDITOR", "vi")
    fd, tmp_name = tempfile.mkstemp(suffix=".ini")
    tmp_path = Path(tmp_name)

    try:
        os.chmod(tmp_path, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as tf:
            tf.write(initial_content)

        subprocess.run([editor, str(tmp_path)], check=True)
        return tmp_path.read_text(encoding="utf-8")
    finally:
        _shred(tmp_path)


def _shred(path: Path) -> None:
    shred_bin = shutil.which("shred")
    if shred_bin:
        subprocess.run([shred_bin, "-u", "-z", str(path)], check=False)
    else:
        print("Warning: 'shred' not found, deleting file without secure wipe.")
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
