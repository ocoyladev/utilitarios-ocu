import pytest

from app.config import (
    ALL_BUTTONS,
    SCREENSHOT_NONE,
    Config,
)


def test_defaults():
    cfg = Config()
    assert cfg.screenshot_mode == SCREENSHOT_NONE
    assert set(cfg.buttons) == set(ALL_BUTTONS)
    assert cfg.shots_dir == cfg.logs_dir / "shots"
    assert cfg.uia_timeout_s > 0


def test_invalid_screenshot_mode():
    with pytest.raises(ValueError):
        Config(screenshot_mode="bogus")


def test_invalid_button():
    with pytest.raises(ValueError):
        Config(buttons=frozenset({"left", "scroll"}))


def test_empty_buttons():
    with pytest.raises(ValueError):
        Config(buttons=frozenset())
