"""FileWatch: baseline, change detection and continuous monitoring.

SkillMe Week 2: baseline + check.
SkillMe Week 3: watch loop, structured logging, ignore rules,
robust error handling, coloured alerts, HMAC-signed baseline.
"""
import fnmatch
import hashlib
import hmac
import json
import logging
import os
import sys
import time
from pathlib import Path

DEFAULT_IGNORE = ["*.tmp", ".git", "__pycache__", "filewatch.log", "baseline.json*"]
CONFIG_FILE = "filewatch.ini"
LOG_FILE = "filewatch.log"


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(4096):
            h.update(chunk)
    return h.hexdigest()


def load_ignore_patterns(config_file=CONFIG_FILE):
    """Read ignore patterns from filewatch.ini, one pattern per line.

    Lines starting with # are comments. Falls back to DEFAULT_IGNORE
    when the config file does not exist.
    """
    cfg = Path(config_file)
    if not cfg.exists():
        return list(DEFAULT_IGNORE)
    patterns = []
    for line in cfg.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("["):
            patterns.append(line)
    return patterns or list(DEFAULT_IGNORE)


def is_ignored(rel_path, patterns):
    parts = Path(rel_path).parts
    for pattern in patterns:
        if fnmatch.fnmatch(rel_path, pattern):
            return True
        if fnmatch.fnmatch(Path(rel_path).name, pattern):
            return True
        if any(fnmatch.fnmatch(part, pattern) for part in parts):
            return True
    return False


def snapshot(folder, ignore_patterns=None, logger=None):
    folder = Path(folder)
    patterns = DEFAULT_IGNORE if ignore_patterns is None else ignore_patterns
    result = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(folder).as_posix()
        if is_ignored(rel, patterns):
            continue
        try:
            result[rel] = {
                "sha256": hash_file(path),
                "size": path.stat().st_size,
                "mtime": int(path.stat().st_mtime),
            }
        except OSError as exc:
            # Locked, vanished or permission-denied file: log and keep going.
            if logger:
                logger.warning("SKIP %s (%s)", rel, exc)
            continue
    return result


def _hmac_key():
    return os.environ.get("FILEWATCH_HMAC_KEY", "filewatch-dev-key").encode()


def sign_baseline(baseline_file="baseline.json"):
    data = Path(baseline_file).read_bytes()
    sig = hmac.new(_hmac_key(), data, hashlib.sha256).hexdigest()
    Path(str(baseline_file) + ".hmac").write_text(sig)
    return sig


def verify_baseline(baseline_file="baseline.json"):
    sig_file = Path(str(baseline_file) + ".hmac")
    if not sig_file.exists():
        return None  # unsigned baseline (Week 2 style)
    expected = hmac.new(
        _hmac_key(), Path(baseline_file).read_bytes(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, sig_file.read_text().strip())


def save_baseline(folder, baseline_file="baseline.json", ignore_patterns=None):
    data = snapshot(folder, ignore_patterns)
    Path(baseline_file).write_text(json.dumps(data, indent=2))
    sign_baseline(baseline_file)
    print(f"Baseline saved: {len(data)} files -> {baseline_file} (HMAC signed)")
    return data


def diff(baseline, current):
    added = sorted(set(current) - set(baseline))
    deleted = sorted(set(baseline) - set(current))
    modified = sorted(
        p for p in set(current) & set(baseline)
        if current[p]["sha256"] != baseline[p]["sha256"]
    )
    return added, modified, deleted


def check(folder, baseline_file="baseline.json", ignore_patterns=None, logger=None):
    if verify_baseline(baseline_file) is False:
        msg = "WARNING: baseline HMAC mismatch - baseline may have been tampered with!"
        print(msg)
        if logger:
            logger.warning(msg)
    baseline = json.loads(Path(baseline_file).read_text())
    current = snapshot(folder, ignore_patterns, logger)
    added, modified, deleted = diff(baseline, current)
    print("ADDED:")
    [print(f"  + {p} ({current[p]['size']} bytes)") for p in added] or print("  (none)")
    print("MODIFIED:")
    [print(f"  * {p} ({baseline[p]['size']} -> {current[p]['size']} bytes)") for p in modified] or print("  (none)")
    print("DELETED:")
    [print(f"  - {p}") for p in deleted] or print("  (none)")
    if not (added or modified or deleted):
        print("No changes detected.")
    return added, modified, deleted


def setup_logger(log_file=LOG_FILE):
    logger = logging.getLogger("filewatch")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    handler = logging.FileHandler(log_file)
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    )
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def alert(message):
    # Coloured terminal alert (red bold). Works in modern Windows Terminal too.
    print(f"\033[1;31m[ALERT] {message}\033[0m", flush=True)


def watch(folder, interval=5, baseline_file="baseline.json",
          config_file=CONFIG_FILE, log_file=LOG_FILE, max_cycles=None):
    """Monitor folder continuously until Ctrl+C.

    Compares against the saved baseline, logs every change with a
    timestamp to filewatch.log and prints a coloured alert.
    After alerting, the baseline in memory is updated so the same
    change is not reported again on the next cycle.
    """
    patterns = load_ignore_patterns(config_file)
    logger = setup_logger(log_file)
    if verify_baseline(baseline_file) is False:
        logger.warning("Baseline HMAC mismatch - baseline may have been tampered with!")
        alert("Baseline HMAC mismatch - baseline may have been tampered with!")
    baseline = json.loads(Path(baseline_file).read_text())
    print(f"Watching {folder} every {interval}s (ignore: {', '.join(patterns)})", flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    logger.info("Watch started on %s (interval=%ss)", folder, interval)
    cycles = 0
    try:
        while True:
            current = snapshot(folder, patterns, logger)
            added, modified, deleted = diff(baseline, current)
            for p in added:
                logger.info("ADDED %s (%s bytes)", p, current[p]["size"])
                alert(f"ADDED {p}")
            for p in modified:
                logger.info("MODIFIED %s (%s -> %s bytes)", p,
                            baseline[p]["size"], current[p]["size"])
                alert(f"MODIFIED {p}")
            for p in deleted:
                logger.info("DELETED %s", p)
                alert(f"DELETED {p}")
            if added or modified or deleted:
                baseline = current
            cycles += 1
            if max_cycles is not None and cycles >= max_cycles:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped cleanly.")
        logger.info("Watch stopped by user (Ctrl+C)")
    return cycles


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    folder = sys.argv[2] if len(sys.argv) > 2 else "test_folder"
    if cmd == "baseline":
        save_baseline(folder, ignore_patterns=load_ignore_patterns())
    elif cmd == "check":
        check(folder, ignore_patterns=load_ignore_patterns())
    elif cmd == "watch":
        interval = int(sys.argv[3]) if len(sys.argv) > 3 else 5
        watch(folder, interval=interval)
    else:
        print("Usage: python filewatch.py baseline|check|watch [folder] [interval_seconds]")
