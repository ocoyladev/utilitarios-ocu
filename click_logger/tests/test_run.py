from app.config import ALL_BUTTONS, SCREENSHOT_CONTROL_CROP, SCREENSHOT_NONE
from run import _shot_stem, parse_args


def test_parse_defaults():
    cfg = parse_args([])
    assert cfg.screenshot_mode == SCREENSHOT_NONE
    assert set(cfg.buttons) == set(ALL_BUTTONS)
    assert cfg.uia_timeout_s == 1.0


def test_parse_screenshot_and_buttons():
    cfg = parse_args(["--screenshot", "control_crop", "--buttons", "left", "right"])
    assert cfg.screenshot_mode == SCREENSHOT_CONTROL_CROP
    assert set(cfg.buttons) == {"left", "right"}


def test_shot_stem_is_filename_safe():
    stem = _shot_stem("2026-06-19T16:05:12.345")
    assert ":" not in stem
    assert stem == "20260619_160512_345"
