# Hashing Files in Python

SkillMe Cybersecurity Internship - Week 1 milestone.

## Ethics and law
Scanning or attacking systems you do not own or have written permission to test is illegal. This tool only monitors my own test folder.

## What it does
`hash_files.py` calculates SHA-256 hashes for every file in a folder, reading files in binary mode in 4096-byte chunks with Python's `hashlib`. Changing even one character in a file produces a completely different hash, which is how hashing detects file changes and verifies integrity. Running it twice on unchanged files gives identical hashes.

## Usage
```
python hash_files.py test_folder
python hash_files.py test_folder sha1
```

## SHA-256 vs SHA-1
SHA-256 is preferred because SHA-1 has known collision attacks, while SHA-256 remains secure for integrity checking.

## Verify
Compare output with `certutil -hashfile file SHA256` on Windows or `sha256sum` on Linux.
