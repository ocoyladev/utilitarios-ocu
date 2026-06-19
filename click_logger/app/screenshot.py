"""Capturas de pantalla: modos none / full / control_crop.

La aritmética de recorte es pura y testeable; la captura real usa `mss` + `Pillow`
(import perezoso, solo cuando se captura).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import SCREENSHOT_CONTROL_CROP, SCREENSHOT_FULL, SCREENSHOT_NONE

Rect = tuple[int, int, int, int]  # (left, top, right, bottom)


def clamp_rect(rect: Rect, bounds: Rect) -> Rect | None:
    """Intersecta `rect` con `bounds`. Devuelve None si no hay área válida."""
    left = max(rect[0], bounds[0])
    top = max(rect[1], bounds[1])
    right = min(rect[2], bounds[2])
    bottom = min(rect[3], bounds[3])
    if right <= left or bottom <= top:
        return None
    return (left, top, right, bottom)


def _rect_from_dict(d: dict[str, Any] | None) -> Rect | None:
    if not d:
        return None
    try:
        return (int(d["left"]), int(d["top"]), int(d["right"]), int(d["bottom"]))
    except (KeyError, TypeError, ValueError):
        return None


def capture(
    *,
    mode: str,
    out_dir: Path,
    filename_stem: str,
    control_rect: dict[str, Any] | None = None,
) -> str | None:
    """Captura según el modo y devuelve la ruta relativa a la carpeta de logs, o None.

    - "none": no captura.
    - "full": pantalla completa (todos los monitores).
    - "control_crop": recorte del rectángulo del control; si no hay rect válido, None.

    La ruta devuelta es relativa a `out_dir.parent` (la carpeta de logs), para que el
    log la referencie de forma portable, p. ej. "shots/2026-06-19_160512_345.png".
    """
    if mode == SCREENSHOT_NONE:
        return None

    try:
        import mss  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
    except ImportError:
        return None

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{filename_stem}.png"

    try:
        with mss.mss() as sct:
            virtual = sct.monitors[0]  # bounding box de todos los monitores
            bounds = (
                virtual["left"],
                virtual["top"],
                virtual["left"] + virtual["width"],
                virtual["top"] + virtual["height"],
            )

            if mode == SCREENSHOT_CONTROL_CROP:
                rect = _rect_from_dict(control_rect)
                if rect is None:
                    return None
                clamped = clamp_rect(rect, bounds)
                if clamped is None:
                    return None
                region = {
                    "left": clamped[0],
                    "top": clamped[1],
                    "width": clamped[2] - clamped[0],
                    "height": clamped[3] - clamped[1],
                }
            elif mode == SCREENSHOT_FULL:
                region = virtual
            else:  # pragma: no cover - validado por Config
                return None

            shot = sct.grab(region)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            img.save(out_path)
    except Exception:  # noqa: BLE001 - una captura nunca debe tumbar el logger
        return None

    return f"{out_path.parent.name}/{out_path.name}"
