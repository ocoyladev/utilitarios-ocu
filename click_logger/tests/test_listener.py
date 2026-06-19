from app.config import ALL_BUTTONS
from app.listener import ClickListener, _button_name


class _FakeButton:
    def __init__(self, name):
        self.name = name


def test_button_name_normalizes():
    assert _button_name(_FakeButton("left")) == "left"
    assert _button_name(_FakeButton("right")) == "right"
    assert _button_name(_FakeButton("middle")) == "middle"
    assert _button_name(_FakeButton("x1")) is None
    assert _button_name(object()) is None


def test_handle_fires_only_on_release_for_enabled_button():
    calls = []
    listener = ClickListener(
        lambda name, x, y: calls.append((name, x, y)),
        frozenset(ALL_BUTTONS),
    )

    # press: no dispara
    listener._handle(10, 20, _FakeButton("left"), pressed=True)
    assert calls == []

    # release: dispara
    listener._handle(10, 20, _FakeButton("left"), pressed=False)
    assert calls == [("left", 10, 20)]


def test_handle_respects_button_filter():
    calls = []
    listener = ClickListener(
        lambda name, x, y: calls.append((name, x, y)),
        frozenset({"left"}),
    )
    listener._handle(1, 2, _FakeButton("right"), pressed=False)
    assert calls == []
    listener._handle(3, 4, _FakeButton("left"), pressed=False)
    assert calls == [("left", 3, 4)]
