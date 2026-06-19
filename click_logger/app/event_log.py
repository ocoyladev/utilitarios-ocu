"""Construcción y escritura de eventos: JSONL para máquina + texto legible para humanos."""

from __future__ import annotations

import json
import socket
from datetime import datetime
from pathlib import Path
from typing import Any, TextIO

from . import __version__


def now_iso() -> str:
    """Timestamp ISO-8601 local con milisegundos."""
    return datetime.now().isoformat(timespec="milliseconds")


def build_event(
    *,
    timestamp: str,
    button: str,
    x: int,
    y: int,
    screen: dict[str, Any],
    inspect: dict[str, Any],
    screenshot: str | None,
) -> dict[str, Any]:
    """Arma el dict del evento a partir de las partes ya recolectadas.

    `inspect` trae las claves `app`, `window`, `control` e `inspect_error`
    (ver window_inspect.inspect_at).
    """
    return {
        "timestamp": timestamp,
        "button": button,
        "position": {"x": x, "y": y},
        "screen": screen,
        "app": inspect.get("app"),
        "window": inspect.get("window"),
        "control": inspect.get("control"),
        "screenshot": screenshot,
        "inspect_error": inspect.get("inspect_error"),
    }


def format_text_line(event: dict[str, Any]) -> str:
    """Representación de una línea, legible a ojo, del mismo evento."""
    pos = event.get("position") or {}
    screen = event.get("screen") or {}
    app = event.get("app") or {}
    window = event.get("window") or {}
    control = event.get("control") or {}

    scale = screen.get("scale")
    res = (
        f"{screen.get('width')}x{screen.get('height')}"
        if screen.get("width") is not None
        else "?"
    )
    parts = [
        event.get("timestamp", "?"),
        f"[{event.get('button', '?')}]",
        f"({pos.get('x')},{pos.get('y')})",
        f"screen={res}@{scale}",
        f"app={app.get('process_name') or '?'}",
        f"win={window.get('title') or '?'!r}",
        f"ctrl={control.get('control_type') or '?'}:{control.get('name') or ''!r}",
    ]
    if control.get("automation_id"):
        parts.append(f"autoid={control['automation_id']!r}")
    if event.get("screenshot"):
        parts.append(f"shot={event['screenshot']}")
    if event.get("inspect_error"):
        parts.append(f"ERR={event['inspect_error']!r}")
    return " ".join(parts)


def build_session_metadata(
    *, started_at: str, screenshot_mode: str, monitors: list[dict[str, Any]]
) -> dict[str, Any]:
    """Primera línea de la sesión: contexto del entorno."""
    return {
        "record_type": "session_start",
        "started_at": started_at,
        "version": __version__,
        "hostname": socket.gethostname(),
        "screenshot_mode": screenshot_mode,
        "monitors": monitors,
    }


class SessionLogger:
    """Escribe eventos a un par de archivos por sesión (JSONL + texto), en append.

    Nunca sobreescribe sesiones previas: el nombre incluye timestamp de inicio.
    """

    def __init__(self, logs_dir: Path, started_at: datetime | None = None) -> None:
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        stamp = (started_at or datetime.now()).strftime("%Y-%m-%d_%H%M%S")
        self.jsonl_path = self.logs_dir / f"session_{stamp}.jsonl"
        self.text_path = self.logs_dir / f"session_{stamp}.log"
        self._jsonl: TextIO | None = None
        self._text: TextIO | None = None

    def open(self) -> "SessionLogger":
        self._jsonl = self.jsonl_path.open("a", encoding="utf-8")
        self._text = self.text_path.open("a", encoding="utf-8")
        return self

    def write_session_metadata(self, metadata: dict[str, Any]) -> None:
        self._write_jsonl(metadata)
        self._write_text(
            f"# session_start {metadata.get('started_at')} "
            f"host={metadata.get('hostname')} "
            f"shots={metadata.get('screenshot_mode')}"
        )

    def write_event(self, event: dict[str, Any]) -> None:
        self._write_jsonl(event)
        self._write_text(format_text_line(event))

    def _write_jsonl(self, obj: dict[str, Any]) -> None:
        assert self._jsonl is not None, "SessionLogger no está abierto"
        self._jsonl.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self._jsonl.flush()

    def _write_text(self, line: str) -> None:
        assert self._text is not None, "SessionLogger no está abierto"
        self._text.write(line + "\n")
        self._text.flush()

    def close(self) -> None:
        for fh in (self._jsonl, self._text):
            if fh is not None:
                fh.close()
        self._jsonl = None
        self._text = None

    def __enter__(self) -> "SessionLogger":
        return self.open()

    def __exit__(self, *exc: object) -> None:
        self.close()
