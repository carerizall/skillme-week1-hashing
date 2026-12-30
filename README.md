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

## Week 4 - Integrity Report and Dashboard
`report.py` parses `filewatch.log` into a table of change events and
generates a standalone HTML or Markdown integrity report with counts by
type and an hourly timeline. `dashboard.py` serves the same data as a
small local web page (standard library only, no Flask/Streamlit install
needed) showing the latest changes, counts by type and a timeline chart,
refreshing every 10 seconds. This is where file integrity monitoring fits
in real defence: it does not stop an attacker, it makes unauthorised
changes visible quickly so defenders can investigate and recover.

```
python filewatch.py watch test_folder 5
python report.py filewatch.log report.html
python dashboard.py
```

Then open http://127.0.0.1:5000 in a browser. Screenshots: dashboard with
recent changes, generated HTML report, and the terminal `[ALERT]` lines.

14 pytest tests cover Weeks 2-4, including log parsing, counts by type
and hour, HTML/Markdown report generation and dashboard rendering.

### Limitations and how to reduce them
1. **An attacker who edits the baseline can hide changes.** The HMAC
   signature detects baseline tampering, but only while the
   `FILEWATCH_HMAC_KEY` stays secret. Reduce it by keeping the key and a
   copy of the baseline on a separate system the attacker cannot reach.
2. **Polling can miss fast changes.** A file created and deleted between
   two checks is never seen. Reduce it with a shorter interval, or use
   OS file-system events (inotify / ReadDirectoryChangesW) in real tools.
3. **The log itself can be edited or deleted.** Anyone with write access
   can erase evidence. Reduce it by shipping logs to a remote collector
   (syslog/SIEM) and making local logs append-only.
4. **It detects, it does not prevent.** FileWatch raises alerts; it does
   not block writes. Pair it with least-privilege permissions, backups
   and an incident response process.
