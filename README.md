# FileWatch: File Integrity Monitor

SkillMe Cybersecurity Internship - Week 1, Week 2 and Week 3 milestones.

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

## Week 3 - Continuous Monitoring and Alerts
`filewatch.py watch` turns the Week 2 checker into a continuous monitor. It
re-checks the folder every N seconds against the saved baseline, writes every
change with a timestamp to `filewatch.log` using Python's `logging` module,
and prints a red `[ALERT]` line in the terminal. Ignore patterns live in
`filewatch.ini` (one fnmatch pattern per line, e.g. `*.tmp` and `.git`) and
never trigger alerts. Locked, vanished or permission-denied files are logged
as `SKIP` and the monitor keeps running. Ctrl+C stops it cleanly with no
traceback. Stretch goal done: the baseline is HMAC-signed
(`baseline.json.hmac`, key from the `FILEWATCH_HMAC_KEY` environment
variable), so tampering with the baseline itself is detected on check/watch.

```
python filewatch.py baseline test_folder
python filewatch.py watch test_folder 5
python -m pytest test_filewatch.py -v
```

9 pytest tests cover Weeks 2-3: subfolder walking, baseline JSON,
added/modified/deleted detection, ignore patterns and config, HMAC tamper
detection, and watch logging that ignores `*.tmp` files.
