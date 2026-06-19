from app.screen import MonitorInfo, pick_monitor_for_point


def _mon(index, left, top, right, bottom, scale=1.0):
    return MonitorInfo(index, left, top, right, bottom, scale)


def test_empty_returns_none():
    assert pick_monitor_for_point(0, 0, []) is None


def test_point_inside_single_monitor():
    mons = [_mon(0, 0, 0, 1920, 1080)]
    chosen = pick_monitor_for_point(100, 200, mons)
    assert chosen.index == 0


def test_point_in_second_monitor():
    mons = [_mon(0, 0, 0, 1920, 1080), _mon(1, 1920, 0, 3840, 1080, scale=1.5)]
    chosen = pick_monitor_for_point(2500, 500, mons)
    assert chosen.index == 1
    assert chosen.scale == 1.5


def test_point_outside_picks_nearest():
    mons = [_mon(0, 0, 0, 1920, 1080), _mon(1, 1920, 0, 3840, 1080)]
    # Punto muy a la derecha, fuera de ambos; el segundo está más cerca.
    chosen = pick_monitor_for_point(5000, 500, mons)
    assert chosen.index == 1


def test_monitor_geometry_and_dict():
    mon = _mon(0, 10, 20, 1930, 1100, scale=1.25)
    assert mon.width == 1920
    assert mon.height == 1080
    d = mon.to_dict()
    assert d == {
        "monitor_index": 0,
        "monitor_rect": {"left": 10, "top": 20, "right": 1930, "bottom": 1100},
        "width": 1920,
        "height": 1080,
        "scale": 1.25,
    }


def test_contains_is_half_open():
    mon = _mon(0, 0, 0, 100, 100)
    assert mon.contains(0, 0)
    assert not mon.contains(100, 100)
    assert mon.contains(99, 99)
