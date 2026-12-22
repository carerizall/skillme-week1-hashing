# FileWatch: File Integrity Monitor

SkillMe Cybersecurity Internship - Week 1 and Week 2 milestones.

## Ethics and law
Scanning or attacking systems you do not own or have written permission to test is illegal. This tool only monitors my own test folder.

## Week 1 - Hashing Files in Python
`hash_files.py` calculates SHA-256 hashes for every file in a folder, reading files in binary mode in 4096-byte chunks with Python's `hashlib`. Changing even one character in a file produces a completely different hash, while unchanged files keep identical hashes. SHA-256 is preferred over SHA-1, which has known collision attacks.

```
python hash_files.py test_folder
```

## Week 2 - Baseline and Change Detection
`filewatch.py` builds on Week 1 in the same repo. It walks the test folder including subfolders, saves a baseline of relative paths to SHA-256 hash, file size and modified time in `baseline.json`, then compares a new snapshot against that baseline and reports added, modified and deleted files in separate sections. Checking an unchanged folder reports no changes. This is how file integrity monitors detect tampering.

```
python filewatch.py baseline test_folder
python filewatch.py check test_folder
python -m pytest test_filewatch.py -v
```

The 5 pytest tests use temporary folders (`tmp_path`) and cover subfolder walking, baseline JSON saving, no-change checks, added/modified/deleted detection, and hash changes when content changes.
