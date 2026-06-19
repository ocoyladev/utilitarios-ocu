import json

from app.event_log import (
    SessionLogger,
    build_event,
    build_session_metadata,
    format_text_line,
)


def _sample_inspect():
    return {
        "app": {
            "process_name": "notepad.exe",
            "exe_path": "C:\\notepad.exe",
            "pid": 42,
        },
        "window": {
            "title": "Sin título",
            "hwnd": 123,
            "rect": {"left": 0, "top": 0, "right": 800, "bottom": 600},
        },
        "control": {
            "name": "Editor",
            "control_type": "Edit",
            "class_name": "RichEdit",
            "automation_id": "txtMain",
            "rect": {"left": 0, "top": 20, "right": 800, "bottom": 600},
        },
        "inspect_error": None,
    }


def test_build_event_shape():
    ev = build_event(
        timestamp="2026-06-19T16:05:12.345",
        button="left",
        x=120,
        y=240,
        screen={"width": 1920, "height": 1080, "scale": 1.0},
        inspect=_sample_inspect(),
        screenshot=None,
    )
    assert ev["position"] == {"x": 120, "y": 240}
    assert ev["button"] == "left"
    assert ev["app"]["process_name"] == "notepad.exe"
    assert ev["control"]["automation_id"] == "txtMain"
    assert ev["screenshot"] is None
    assert ev["inspect_error"] is None


def test_format_text_line_contains_key_fields():
    ev = build_event(
        timestamp="2026-06-19T16:05:12.345",
        button="right",
        x=5,
        y=9,
        screen={"width": 1920, "height": 1080, "scale": 1.5},
        inspect=_sample_inspect(),
        screenshot="shots/x.png",
    )
    line = format_text_line(ev)
    assert "[right]" in line
    assert "(5,9)" in line
    assert "1920x1080@1.5" in line
    assert "notepad.exe" in line
    assert "shots/x.png" in line


def test_format_text_line_tolerates_missing_fields():
    ev = build_event(
        timestamp="t",
        button="left",
        x=1,
        y=2,
        screen={"width": None, "height": None, "scale": 1.0},
        inspect={"app": None, "window": None, "control": None, "inspect_error": "boom"},
        screenshot=None,
    )
    line = format_text_line(ev)
    assert "ERR=" in line
    assert "boom" in line


def test_session_logger_writes_both_files(tmp_path):
    logger = SessionLogger(tmp_path)
    with logger:
        meta = build_session_metadata(
            started_at="2026-06-19T16:00:00", screenshot_mode="none", monitors=[]
        )
        logger.write_session_metadata(meta)
        ev = build_event(
            timestamp="2026-06-19T16:05:12.345",
            button="left",
            x=120,
            y=240,
            screen={"width": 1920, "height": 1080, "scale": 1.0},
            inspect=_sample_inspect(),
            screenshot=None,
        )
        logger.write_event(ev)

    assert logger.jsonl_path.exists()
    assert logger.text_path.exists()

    lines = logger.jsonl_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["record_type"] == "session_start"
    second = json.loads(lines[1])
    assert second["button"] == "left"

    text_lines = logger.text_path.read_text(encoding="utf-8").strip().splitlines()
    assert text_lines[0].startswith("# session_start")
    assert "[left]" in text_lines[1]


def test_session_logger_appends_not_overwrites(tmp_path):
    from datetime import datetime

    start = datetime(2026, 6, 19, 16, 0, 0)
    a = SessionLogger(tmp_path, started_at=start).open()
    a.write_event(
        build_event(
            timestamp="t1",
            button="left",
            x=1,
            y=1,
            screen={"width": 1, "height": 1, "scale": 1.0},
            inspect={
                "app": None,
                "window": None,
                "control": None,
                "inspect_error": None,
            },
            screenshot=None,
        )
    )
    a.close()

    # Reabrir el mismo nombre de sesión: debe acumular, no truncar.
    b = SessionLogger(tmp_path, started_at=start).open()
    b.write_event(
        build_event(
            timestamp="t2",
            button="right",
            x=2,
            y=2,
            screen={"width": 1, "height": 1, "scale": 1.0},
            inspect={
                "app": None,
                "window": None,
                "control": None,
                "inspect_error": None,
            },
            screenshot=None,
        )
    )
    b.close()

    lines = b.jsonl_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
