import json
from filewatch import snapshot, save_baseline, check


def make(folder, name, text):
    p = folder / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_snapshot_includes_subfolders(tmp_path):
    make(tmp_path, "a.txt", "hello")
    make(tmp_path, "sub/b.txt", "world")
    snap = snapshot(tmp_path)
    assert set(snap) == {"a.txt", "sub/b.txt"}


def test_baseline_saved_as_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make(tmp_path, "a.txt", "hello")
    save_baseline(tmp_path)
    data = json.loads((tmp_path / "baseline.json").read_text())
    assert "a.txt" in data and len(data["a.txt"]["sha256"]) == 64


def test_no_changes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make(tmp_path, "a.txt", "hello")
    save_baseline(tmp_path)
    added, modified, deleted = check(tmp_path)
    assert added == modified == deleted == []


def test_added_modified_deleted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make(tmp_path, "keep.txt", "same")
    make(tmp_path, "edit.txt", "before")
    make(tmp_path, "gone.txt", "bye")
    save_baseline(tmp_path)
    make(tmp_path, "new.txt", "new")
    make(tmp_path, "edit.txt", "after!")
    (tmp_path / "gone.txt").unlink()
    added, modified, deleted = check(tmp_path)
    assert added == ["new.txt"]
    assert modified == ["edit.txt"]
    assert deleted == ["gone.txt"]


def test_hash_changes_with_content(tmp_path):
    make(tmp_path, "a.txt", "hello")
    first = snapshot(tmp_path)["a.txt"]["sha256"]
    make(tmp_path, "a.txt", "hellp")
    assert snapshot(tmp_path)["a.txt"]["sha256"] != first


# --- Week 3 tests ---
from filewatch import is_ignored, load_ignore_patterns, verify_baseline, watch


def test_ignored_patterns_never_in_snapshot(tmp_path):
    make(tmp_path, "keep.txt", "x")
    make(tmp_path, "scratch.tmp", "x")
    make(tmp_path, ".git/config", "x")
    snap = snapshot(tmp_path, ["*.tmp", ".git"])
    assert set(snap) == {"keep.txt"}
    assert is_ignored("a/b.tmp", ["*.tmp"])
    assert is_ignored(".git/config", [".git"])


def test_ignore_config_file(tmp_path):
    cfg = tmp_path / "filewatch.ini"
    cfg.write_text("# comment\n*.log\nbuild\n")
    assert load_ignore_patterns(cfg) == ["*.log", "build"]


def test_baseline_hmac_detects_tampering(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make(tmp_path, "a.txt", "hello")
    save_baseline(tmp_path)
    assert verify_baseline() is True
    data = json.loads((tmp_path / "baseline.json").read_text())
    data["a.txt"]["sha256"] = "0" * 64
    (tmp_path / "baseline.json").write_text(json.dumps(data))
    assert verify_baseline() is False


def test_watch_logs_change_and_ignores_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make(tmp_path, "a.txt", "hello")
    save_baseline(tmp_path)
    make(tmp_path, "a.txt", "tampered!")
    make(tmp_path, "noise.tmp", "ignore me")
    watch(tmp_path, interval=0, max_cycles=1)
    log = (tmp_path / "filewatch.log").read_text()
    assert "MODIFIED a.txt" in log
    assert "noise.tmp" not in log
