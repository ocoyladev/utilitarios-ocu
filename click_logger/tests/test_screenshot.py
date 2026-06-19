from app.config import SCREENSHOT_NONE
from app.screenshot import capture, clamp_rect


def test_clamp_fully_inside():
    assert clamp_rect((10, 10, 50, 50), (0, 0, 100, 100)) == (10, 10, 50, 50)


def test_clamp_partial_overlap():
    assert clamp_rect((-10, -10, 50, 50), (0, 0, 100, 100)) == (0, 0, 50, 50)


def test_clamp_no_overlap_returns_none():
    assert clamp_rect((200, 200, 300, 300), (0, 0, 100, 100)) is None


def test_clamp_zero_area_returns_none():
    assert clamp_rect((50, 50, 50, 80), (0, 0, 100, 100)) is None


def test_capture_none_mode_returns_none(tmp_path):
    assert capture(mode=SCREENSHOT_NONE, out_dir=tmp_path, filename_stem="x") is None
