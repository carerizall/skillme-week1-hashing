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
