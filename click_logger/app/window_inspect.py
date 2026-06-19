"""Inspección de app, ventana y control bajo un punto (solo Windows).

App y ventana se resuelven con Win32 (robusto). El control específico se resuelve con
UI Automation (`uiautomation`), que puede fallar en controles puntuales: en ese caso el
evento se registra igual con `control` nulo e `inspect_error`.
"""

from __future__ import annotations

import ctypes
import os
from typing import Any

# Constantes Win32.
_GA_ROOT = 2
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_MAX_PATH = 32768


def _rect_dict(left: int, top: int, right: int, bottom: int) -> dict[str, int]:
    return {
        "left": int(left),
        "top": int(top),
        "right": int(right),
        "bottom": int(bottom),
    }


def _window_info_at(x: int, y: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """Devuelve (app, window) usando solo Win32."""
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    point = wintypes.POINT(x, y)
    hwnd = user32.WindowFromPoint(point)
    top = user32.GetAncestor(hwnd, _GA_ROOT) if hwnd else None

    title = ""
    rect = None
    if top:
        length = user32.GetWindowTextLengthW(top)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(top, buf, length + 1)
        title = buf.value

        r = wintypes.RECT()
        if user32.GetWindowRect(top, ctypes.byref(r)):
            rect = _rect_dict(r.left, r.top, r.right, r.bottom)

    pid = wintypes.DWORD(0)
    if top:
        user32.GetWindowThreadProcessId(top, ctypes.byref(pid))

    exe_path = ""
    if pid.value:
        handle = kernel32.OpenProcess(
            _PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value
        )
        if handle:
            try:
                size = wintypes.DWORD(_MAX_PATH)
                buf = ctypes.create_unicode_buffer(_MAX_PATH)
                if kernel32.QueryFullProcessImageNameW(
                    handle, 0, buf, ctypes.byref(size)
                ):
                    exe_path = buf.value
            finally:
                kernel32.CloseHandle(handle)

    app = {
        "process_name": os.path.basename(exe_path) if exe_path else None,
        "exe_path": exe_path or None,
        "pid": pid.value or None,
    }
    window = {
        "title": title or None,
        "hwnd": int(top) if top else None,
        "rect": rect,
    }
    return app, window


def _control_info_at(x: int, y: int) -> dict[str, Any] | None:
    """Datos del control UIA bajo el punto. Lanza si UIA falla."""
    import uiautomation as auto

    control = auto.ControlFromPoint(x, y)
    if control is None:
        return None

    rect = None
    try:
        br = control.BoundingRectangle
        rect = _rect_dict(br.left, br.top, br.right, br.bottom)
    except Exception:  # noqa: BLE001 - rect opcional
        rect = None

    def safe(getter) -> str:
        try:
            value = getter()
            return value if value is not None else ""
        except Exception:  # noqa: BLE001
            return ""

    return {
        "name": safe(lambda: control.Name),
        "control_type": safe(lambda: control.ControlTypeName),
        "class_name": safe(lambda: control.ClassName),
        "automation_id": safe(lambda: control.AutomationId),
        "rect": rect,
    }


def inspect_at(x: int, y: int, uia_timeout_s: float = 1.0) -> dict[str, Any]:
    """Inspecciona el punto (x, y). Devuelve dict con app, window, control, inspect_error.

    Nunca lanza: cualquier fallo en UIA se reporta en `inspect_error` y el control queda
    nulo, pero app/window se conservan si Win32 los pudo resolver.
    """
    try:
        app, window = _window_info_at(x, y)
    except Exception as exc:  # noqa: BLE001
        app, window = None, None
        win_error = f"win32: {exc}"
    else:
        win_error = None

    control = None
    control_error = None
    try:
        import uiautomation as auto

        auto.SetGlobalSearchTimeout(uia_timeout_s)
        control = _control_info_at(x, y)
    except Exception as exc:  # noqa: BLE001
        control_error = f"uia: {exc}"

    errors = [e for e in (win_error, control_error) if e]
    return {
        "app": app,
        "window": window,
        "control": control,
        "inspect_error": "; ".join(errors) if errors else None,
    }
