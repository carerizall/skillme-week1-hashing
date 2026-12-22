"""FileWatch: baseline and change detection - SkillMe Week 2."""
import hashlib
import json
import sys
from pathlib import Path


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(4096):
            h.update(chunk)
    return h.hexdigest()


def snapshot(folder):
    folder = Path(folder)
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.name != "baseline.json":
            rel = path.relative_to(folder).as_posix()
            result[rel] = {
                "sha256": hash_file(path),
                "size": path.stat().st_size,
                "mtime": int(path.stat().st_mtime),
            }
    return result


def save_baseline(folder, baseline_file="baseline.json"):
    data = snapshot(folder)
    Path(baseline_file).write_text(json.dumps(data, indent=2))
    print(f"Baseline saved: {len(data)} files -> {baseline_file}")
    return data


def check(folder, baseline_file="baseline.json"):
    baseline = json.loads(Path(baseline_file).read_text())
    current = snapshot(folder)
    added = sorted(set(current) - set(baseline))
    deleted = sorted(set(baseline) - set(current))
    modified = sorted(
        p for p in set(current) & set(baseline)
        if current[p]["sha256"] != baseline[p]["sha256"]
    )
    print("ADDED:")
    [print(f"  + {p} ({current[p]['size']} bytes)") for p in added] or print("  (none)")
    print("MODIFIED:")
    [print(f"  * {p} ({baseline[p]['size']} -> {current[p]['size']} bytes)") for p in modified] or print("  (none)")
    print("DELETED:")
    [print(f"  - {p}") for p in deleted] or print("  (none)")
    if not (added or modified or deleted):
        print("No changes detected.")
    return added, modified, deleted


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    folder = sys.argv[2] if len(sys.argv) > 2 else "test_folder"
    if cmd == "baseline":
        save_baseline(folder)
    elif cmd == "check":
        check(folder)
    else:
        print("Usage: python filewatch.py baseline|check [folder]")
