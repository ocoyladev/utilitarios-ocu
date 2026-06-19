"""Hook global de clicks con pynput. Registra un evento por click confirmado (al soltar)."""

from __future__ import annotations

from typing import Callable

# Tipo del callback: (button_name, x, y) -> None
ClickCallback = Callable[[str, int, int], None]


def _button_name(button: object) -> str | None:
    """Normaliza el botón de pynput a 'left' | 'right' | 'middle' | None."""
    name = getattr(button, "name", None)
    if name in ("left", "right", "middle"):
        return name
    return None


class ClickListener:
    """Escucha clicks globales y llama al callback al soltar el botón."""

    def __init__(self, on_click: ClickCallback, buttons: frozenset[str]) -> None:
        self._on_click = on_click
        self._buttons = buttons
        self._listener = None

    def _handle(self, x: int, y: int, button: object, pressed: bool) -> None:
        if pressed:
            return  # registramos al soltar (click confirmado)
        name = _button_name(button)
        if name is None or name not in self._buttons:
            return
        self._on_click(name, int(x), int(y))

    def start(self) -> None:
        """Inicia el hook en un hilo de fondo."""
        from pynput import mouse

        self._listener = mouse.Listener(on_click=self._handle)
        self._listener.start()

    def join(self) -> None:
        """Bloquea hasta que el listener se detenga."""
        if self._listener is not None:
            self._listener.join()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
