"""Datos de pantalla: monitor bajo el cursor, resolución y escala DPI.

La parte de enumeración real de monitores usa la API Win32 (solo Windows). La lógica
de selección de monitor es pura y se prueba en aislamiento.
"""

from __future__ import annotations

import ctypes
from dataclasses import dataclass
from typing import Sequence

# `ctypes.wintypes` solo existe en Windows; se importa de forma perezosa dentro de las
# funciones específicas de plataforma para que este módulo se pueda importar (y testear
# su lógica pura) en cualquier SO.


@dataclass(frozen=True)
class MonitorInfo:
    """Un monitor: índice, rectángulo (px físicos) y escala DPI (1.0 = 100%)."""

    index: int
    left: int
    top: int
    right: int
    bottom: int
    scale: float

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def contains(self, x: int, y: int) -> bool:
        return self.left <= x < self.right and self.top <= y < self.bottom

    def to_dict(self) -> dict:
        return {
            "monitor_index": self.index,
            "monitor_rect": {
                "left": self.left,
                "top": self.top,
                "right": self.right,
                "bottom": self.bottom,
            },
            "width": self.width,
            "height": self.height,
            "scale": self.scale,
        }


def pick_monitor_for_point(
    x: int, y: int, monitors: Sequence[MonitorInfo]
) -> MonitorInfo | None:
    """Devuelve el monitor que contiene el punto.

    Si ninguno lo contiene (p. ej. coordenada en un borde), devuelve el más cercano
    por distancia al centro. Devuelve None solo si la lista está vacía.
    """
    if not monitors:
        return None
    for mon in monitors:
        if mon.contains(x, y):
            return mon

    def center_distance_sq(mon: MonitorInfo) -> int:
        cx = (mon.left + mon.right) // 2
        cy = (mon.top + mon.bottom) // 2
        return (cx - x) ** 2 + (cy - y) ** 2

    return min(monitors, key=center_distance_sq)


# --- Parte específica de Windows -------------------------------------------------

# Constantes Win32 (winuser.h / shcore.h).
_MONITOR_DEFAULTTONEAREST = 0x00000002
_MDT_EFFECTIVE_DPI = 0
_DEFAULT_DPI = 96.0


def set_dpi_awareness() -> None:
    """Declara el proceso Per-Monitor DPI Aware v2 (píxeles físicos).

    Debe llamarse lo antes posible, antes de consultar resoluciones. Silencioso si la
    API no está disponible (Windows antiguo) o ya se configuró.
    """
    try:
        # PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except (AttributeError, OSError):
        pass
    try:
        # PROCESS_PER_MONITOR_DPI_AWARE = 2
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except (AttributeError, OSError):
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


def _monitor_scale(hmonitor) -> float:
    """Escala DPI efectiva del monitor (1.5 = 150%)."""
    from ctypes import wintypes

    try:
        dpi_x = wintypes.UINT()
        dpi_y = wintypes.UINT()
        res = ctypes.windll.shcore.GetDpiForMonitor(
            hmonitor, _MDT_EFFECTIVE_DPI, ctypes.byref(dpi_x), ctypes.byref(dpi_y)
        )
        if res == 0 and dpi_x.value:
            return round(dpi_x.value / _DEFAULT_DPI, 4)
    except (AttributeError, OSError):
        pass
    return 1.0


def enumerate_monitors() -> list[MonitorInfo]:
    """Enumera todos los monitores con su rect físico y escala (solo Windows)."""
    from ctypes import wintypes

    class _RECT(ctypes.Structure):
        _fields_ = [
            ("left", ctypes.c_long),
            ("top", ctypes.c_long),
            ("right", ctypes.c_long),
            ("bottom", ctypes.c_long),
        ]

    monitors: list[MonitorInfo] = []
    monitor_enum_proc = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(_RECT),
        ctypes.c_double,
    )

    def _callback(hmonitor, _hdc, lprect, _data):
        r = lprect.contents
        monitors.append(
            MonitorInfo(
                index=len(monitors),
                left=r.left,
                top=r.top,
                right=r.right,
                bottom=r.bottom,
                scale=_monitor_scale(hmonitor),
            )
        )
        return 1

    ctypes.windll.user32.EnumDisplayMonitors(
        None, None, monitor_enum_proc(_callback), 0
    )
    return monitors


def get_screen_context(x: int, y: int) -> dict:
    """Contexto de pantalla del punto (x, y): dict serializable del monitor bajo el cursor.

    Solo Windows. Si la enumeración falla, devuelve un dict con `scale` 1.0 y rect nulo.
    """
    try:
        monitors = enumerate_monitors()
    except (AttributeError, OSError):
        monitors = []
    chosen = pick_monitor_for_point(x, y, monitors)
    if chosen is None:
        return {
            "monitor_index": None,
            "monitor_rect": None,
            "width": None,
            "height": None,
            "scale": 1.0,
        }
    return chosen.to_dict()
