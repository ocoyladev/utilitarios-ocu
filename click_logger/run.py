"""Punto de entrada del Click Logger.

Uso (en Windows, dentro del venv del proyecto):

    python run.py
    python run.py --screenshot full
    python run.py --screenshot control_crop --buttons left right

Detener con Ctrl+C. Cada ejecución crea un par de archivos nuevos en logs/
(session_<fecha>.jsonl y .log); las sesiones previas nunca se sobreescriben.
"""

from __future__ import annotations

import argparse
import sys
import threading

from app import screen
from app.config import ALL_BUTTONS, SCREENSHOT_MODES, SCREENSHOT_NONE, Config
from app.event_log import (
    SessionLogger,
    build_event,
    build_session_metadata,
    now_iso,
)
from app.listener import ClickListener
from app.screenshot import capture
from app.window_inspect import inspect_at


def parse_args(argv: list[str]) -> Config:
    parser = argparse.ArgumentParser(
        description="Registra cada click con datos de pantalla, app y control."
    )
    parser.add_argument(
        "--screenshot",
        choices=SCREENSHOT_MODES,
        default=SCREENSHOT_NONE,
        help="Modo de captura por click (default: none).",
    )
    parser.add_argument(
        "--buttons",
        nargs="+",
        choices=ALL_BUTTONS,
        default=list(ALL_BUTTONS),
        help="Botones a registrar (default: los tres).",
    )
    parser.add_argument(
        "--uia-timeout",
        type=float,
        default=1.0,
        help="Tope de tiempo (s) para la inspección UIA por click.",
    )
    args = parser.parse_args(argv)
    return Config(
        screenshot_mode=args.screenshot,
        buttons=frozenset(args.buttons),
        uia_timeout_s=args.uia_timeout,
    )


def _shot_stem(timestamp: str) -> str:
    """Nombre de archivo de imagen derivado del timestamp ISO."""
    return (
        timestamp.replace(":", "").replace("-", "").replace(".", "_").replace("T", "_")
    )


def main(argv: list[str] | None = None) -> int:
    cfg = parse_args(sys.argv[1:] if argv is None else argv)

    screen.set_dpi_awareness()

    try:
        monitors = [m.to_dict() for m in screen.enumerate_monitors()]
    except Exception:  # noqa: BLE001
        monitors = []

    logger = SessionLogger(cfg.logs_dir).open()
    logger.write_session_metadata(
        build_session_metadata(
            started_at=now_iso(),
            screenshot_mode=cfg.screenshot_mode,
            monitors=monitors,
        )
    )

    # Serializa la escritura porque pynput invoca el callback desde su propio hilo.
    write_lock = threading.Lock()
    stop_event = threading.Event()

    def on_click(button: str, x: int, y: int) -> None:
        timestamp = now_iso()
        screen_ctx = screen.get_screen_context(x, y)
        inspect = inspect_at(x, y, cfg.uia_timeout_s)
        control_rect = (
            (inspect.get("control") or {}).get("rect")
            if inspect.get("control")
            else None
        )
        shot = capture(
            mode=cfg.screenshot_mode,
            out_dir=cfg.shots_dir,
            filename_stem=_shot_stem(timestamp),
            control_rect=control_rect,
        )
        event = build_event(
            timestamp=timestamp,
            button=button,
            x=x,
            y=y,
            screen=screen_ctx,
            inspect=inspect,
            screenshot=shot,
        )
        with write_lock:
            logger.write_event(event)

    listener = ClickListener(on_click, cfg.buttons)
    listener.start()

    print(f"Click Logger activo. Modo captura: {cfg.screenshot_mode}.")
    print(f"Botones: {sorted(cfg.buttons)}.")
    print(f"Log JSONL: {logger.jsonl_path}")
    print(f"Log texto: {logger.text_path}")
    print("Detener con Ctrl+C.")

    try:
        while not stop_event.is_set():
            stop_event.wait(0.5)
    except KeyboardInterrupt:
        print("\nDeteniendo...")
    finally:
        listener.stop()
        with write_lock:
            logger.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
