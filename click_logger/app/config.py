"""Configuración del logger. Editable a mano."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# Modos de captura de pantalla disponibles.
SCREENSHOT_NONE = "none"
SCREENSHOT_FULL = "full"
SCREENSHOT_CONTROL_CROP = "control_crop"
SCREENSHOT_MODES = (SCREENSHOT_NONE, SCREENSHOT_FULL, SCREENSHOT_CONTROL_CROP)

# Botones soportados (nombres normalizados de pynput).
BUTTON_LEFT = "left"
BUTTON_RIGHT = "right"
BUTTON_MIDDLE = "middle"
ALL_BUTTONS = (BUTTON_LEFT, BUTTON_RIGHT, BUTTON_MIDDLE)

# Raíz del proyecto (carpeta que contiene este paquete).
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    """Parámetros de ejecución del logger."""

    # Modo de captura: "none" | "full" | "control_crop".
    screenshot_mode: str = SCREENSHOT_NONE
    # Botones a registrar.
    buttons: frozenset[str] = field(default_factory=lambda: frozenset(ALL_BUTTONS))
    # Carpeta donde se guardan los logs (nunca se sobreescriben sesiones previas).
    logs_dir: Path = field(default_factory=lambda: _PROJECT_ROOT / "logs")
    # Tope de tiempo (segundos) para la inspección UIA por click; evita bloqueos.
    uia_timeout_s: float = 1.0

    def __post_init__(self) -> None:
        if self.screenshot_mode not in SCREENSHOT_MODES:
            raise ValueError(
                f"screenshot_mode inválido: {self.screenshot_mode!r}. "
                f"Use uno de {SCREENSHOT_MODES}."
            )
        invalid = set(self.buttons) - set(ALL_BUTTONS)
        if invalid:
            raise ValueError(
                f"Botones inválidos: {sorted(invalid)}. Use {ALL_BUTTONS}."
            )
        if not self.buttons:
            raise ValueError("Debe registrarse al menos un botón.")
        self.logs_dir = Path(self.logs_dir)

    @property
    def shots_dir(self) -> Path:
        """Carpeta para las imágenes de captura."""
        return self.logs_dir / "shots"
