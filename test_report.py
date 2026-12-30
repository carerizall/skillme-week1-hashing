"""Tests for the Week 4 report and dashboard data layer."""
from dashboard import render_dashboard
from report import (counts_by_hour, counts_by_type, generate_report,
                    parse_log, render_html, render_markdown)

SAMPLE = """2026-12-30 14:10:01 INFO Watch started on test_folder (interval=5s)
2026-12-30 14:10:06 INFO MODIFIED file1.txt (15 -> 24 bytes)
2026-12-30 14:10:11 INFO ADDED file7.txt (4 bytes)
2026-12-30 15:02:00 INFO DELETED old.txt
2026-12-30 15:02:05 INFO Watch stopped by user (Ctrl+C)
"""


def write_log(tmp_path):
    log = tmp_path / "filewatch.log"
    log.write_text(SAMPLE)
    return log


def test_parse_log_extracts_only_change_events(tmp_path):
    events = parse_log(write_log(tmp_path))
    assert [e["type"] for e in events] == ["MODIFIED", "ADDED", "DELETED"]
    assert events[0]["path"] == "file1.txt"
    assert events[0]["detail"] == "15 -> 24 bytes"


def test_parse_missing_log_returns_empty(tmp_path):
    assert parse_log(tmp_path / "nope.log") == []


def test_counts_by_type_and_hour(tmp_path):
    events = parse_log(write_log(tmp_path))
    assert counts_by_type(events) == {"ADDED": 1, "MODIFIED": 1, "DELETED": 1}
    assert counts_by_hour(events) == [("2026-12-30 14:00", 2),
                                      ("2026-12-30 15:00", 1)]


def test_generate_html_and_markdown_reports(tmp_path):
    log = write_log(tmp_path)
    html_out, total = generate_report(log, str(tmp_path / "report.html"))
    assert total == 3
    assert "file1.txt" in (tmp_path / "report.html").read_text()
    generate_report(log, str(tmp_path / "report.md"))
    assert "| MODIFIED | 1 |" in (tmp_path / "report.md").read_text()


def test_dashboard_shows_counts_and_latest(tmp_path):
    page = render_dashboard(parse_log(write_log(tmp_path)))
    assert "FileWatch Dashboard" in page
    assert "old.txt" in page
    assert render_markdown([]).count("No changes recorded") == 1
    assert "No changes recorded" in render_html([])
