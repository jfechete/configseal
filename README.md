ConfigSeal encrypts and decrypts individual values in an INI file, so you can keep secrets alongside plain configuration and read them safely in your Python code.

## How ConfigSeal Works

ConfigSeal seals (encrypts) only the values you mark. A value is sealed if its key or its section name ends with `_enc`. All other values stay as plaintext.

```ini
[section]
key = value
key_enc = secret
```

ConfigSeal uses a key to seal and unseal these values. Store the key in a safe place, because ConfigSeal cannot recover a lost key.



## CLI Usage

ConfigSeal gives you one command: `configseal-edit`.

### Create a New Encrypted File

Run this command to create a new file:

```bash
configseal-edit secrets.ini
```

The command opens your editor with a template that includes a sealed field (`key_enc`). Edit the template, save the file, and close the editor.

If the file contains sealed fields, the command generates a new key, prints it, and encrypts those fields before writing the file. Copy the key now and store it in a safe place, because ConfigSeal does not show the key again.

### Edit an Existing Encrypted File

Run the same command on an existing file:

```bash
configseal-edit secrets.ini
```

If the file has sealed fields, the command asks for the key, decrypts those fields, and opens your editor so you can make changes. Save the file and close the editor when you are done.

The command then re-seals any sealed fields and writes the new content back to the file.

### Notes on the CLI

- The CLI uses the `EDITOR` environment variable to select your editor, and falls back to `vi` if the variable is not set.



## API Usage

Import functions from the `configseal` package to read a file with sealed values in your code.

```python
from configseal import read_config, read_text
```

### read_config

Use `read_config` to read an INI file as a `ConfigParser` object, with sealed values decrypted.

```python
config = read_config("secrets.ini", key="your-key")
value = config["section"]["key_enc"]
```

### read_text

Use `read_text` to read the raw text of a file, with sealed values decrypted.

```python
text = read_text("secrets.ini", key="your-key")
```

### Key Resolution

Both functions accept a key in two ways: you can pass the key directly with the `key` parameter, or you can store the key as a systemd credential and set the `creds` parameter to the credential name (the default name is `configseal-key`). When you use a credential, ConfigSeal reads the key from `$CREDENTIALS_DIRECTORY/<creds>`.

If the file has no sealed fields, no key is required. If you do not supply a key, the file has sealed fields, and `CREDENTIALS_DIRECTORY` is not set, ConfigSeal raises an error.

### Caching

`read_config` and `read_text` cache their results, so ConfigSeal reads a file only once per unique set of arguments during a process run.
