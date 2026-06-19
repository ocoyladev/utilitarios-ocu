# Click Logger — Documento de diseño

- **Fecha:** 2026-06-19
- **Estado:** Aprobado (pendiente de revisión final del usuario)
- **Plataforma objetivo de ejecución:** Windows (10/11)
- **Plataforma de desarrollo:** Linux (no se puede ejecutar/probar el hook ni UIA desde aquí; las pruebas en vivo las corre el usuario en Windows)

## 1. Objetivo

Registrar cada click del mouse en cualquier programa de Windows, capturando:

1. Coordenadas del click + resolución y escala del monitor bajo el cursor.
2. Aplicación (proceso/exe/PID), ventana (título/HWND/rect) y el control específico
   bajo el punto (vía UI Automation: nombre, tipo, clase, AutomationId, rect).

El fin es usar estos logs para, más adelante, diseñar la automatización de la
interacción con esos programas. Por eso se prioriza el dato semántico del control
(lo que permite re-localizar el elemento), no solo las coordenadas.

## 2. Alcance

- **Captura global:** todos los clicks del escritorio, sin filtrar por app. Cada
  evento dice a qué app/ventana pertenece.
- **Botones:** izquierdo, derecho y central.
- **Registro:** un evento por click confirmado (al soltar).
- **Fuera de alcance:** teclado, scroll, movimiento del mouse, drag&drop detallado,
  reproducción/replay de los eventos (eso es trabajo posterior, no de este proyecto).

## 3. Enfoque técnico

| Necesidad | Librería |
|---|---|
| Hook global de clicks (izq/der/medio) | `pynput` |
| Datos semánticos del control bajo el cursor | `uiautomation` |
| DPI-awareness, resolución, escala, monitor, ventana, proceso/exe/PID | `ctypes` (Win32) |
| Capturas (completa o recorte) | `mss` + `Pillow` |

**Descartado:**
- *Solo Win32 puro* (rápido, sin deps), porque solo da HWND/ClassName sin nombre ni
  AutomationId → insuficiente para el objetivo de automatización.
- *`pywinauto`*: capaz pero más pesado que `uiautomation` para esta tarea puntual.

**DPI / escala:** el proceso se declara *Per-Monitor DPI Aware v2* al arrancar, para que
coordenadas y resolución sean píxeles físicos. La escala (ej. 1.5 = 150%) se obtiene del
monitor bajo el cursor. Multi-monitor soportado: se reporta el monitor donde ocurrió el click.

## 4. Estructura del proyecto

```
utilitarios_ocu/
└── click_logger/
    ├── app/
    │   ├── __init__.py
    │   ├── config.py          # Config (modo captura, botones, rutas, filtros)
    │   ├── screen.py          # DPI-aware, resolución + escala del monitor bajo el cursor
    │   ├── window_inspect.py  # app/exe/PID, título de ventana, control UIA bajo el punto
    │   ├── screenshot.py      # modos: none | full | control_crop
    │   ├── event_log.py       # escritura paralela JSONL + texto legible (append)
    │   └── listener.py        # hook pynput → arma el evento → escribe
    ├── tests/
    ├── logs/                  # se crea solo; nunca se sobreescribe
    ├── run.py                 # punto de entrada, Ctrl+C limpio
    └── requirements.txt
```

Módulos pequeños y aislados: cada uno tiene un propósito único e interfaz clara.
`screen`, `event_log` y `screenshot` (modo crop sobre un rect dado) son puros y
testeables en aislamiento; `listener` y `window_inspect` (UIA) se prueban manualmente
en Windows.

## 5. Esquema del evento (JSONL)

Un objeto JSON por línea:

```json
{
  "timestamp": "2026-06-19T16:05:12.345",
  "button": "left",
  "position": { "x": 1280, "y": 740 },
  "screen": {
    "monitor_index": 0,
    "monitor_rect": { "left": 0, "top": 0, "right": 2560, "bottom": 1440 },
    "width": 2560,
    "height": 1440,
    "scale": 1.5
  },
  "app": { "process_name": "notepad.exe", "exe_path": "C:\\Windows\\System32\\notepad.exe", "pid": 4242 },
  "window": { "title": "Sin título: Bloc de notas", "hwnd": 132456, "rect": { "left": 100, "top": 80, "right": 900, "bottom": 700 } },
  "control": {
    "name": "Texto del editor",
    "control_type": "Edit",
    "class_name": "RichEditD2DPT",
    "automation_id": "",
    "rect": { "left": 100, "top": 120, "right": 900, "bottom": 700 }
  },
  "screenshot": "shots/2026-06-19_160512_345.png",
  "inspect_error": null
}
```

- Campos del control que UIA no exponga quedan en cadena vacía (no se omiten).
- `screenshot` es `null` si la captura está deshabilitada.
- `inspect_error` lleva el mensaje si la inspección UIA falló en ese punto (el evento se
  registra igual, con `control` parcial). El logger nunca se cae por un control problemático.

El log de texto legible es una representación de una línea del mismo evento, pensada para
leer a ojo (no para parsear).

## 6. Persistencia (logs)

- Carpeta `logs/` creada automáticamente.
- Por cada ejecución se crea un par de archivos con timestamp en el nombre:
  `session_YYYY-MM-DD_HHMMSS.jsonl` y `session_YYYY-MM-DD_HHMMSS.log`.
- Apertura en modo **append**; las sesiones previas **nunca** se sobreescriben.
- Primera línea de cada sesión = metadata: monitores/resoluciones/escala, hostname,
  versión, modo de captura activo, timestamp de inicio.
- Flush por evento para no perder datos ante cierre abrupto.

## 7. Capturas de pantalla (configurable)

Flag en `config.py` con tres modos:

- `none` — sin imágenes (default).
- `full` — screenshot de toda la pantalla por click.
- `control_crop` — recorte del rectángulo del control clickeado.

Imágenes en `logs/shots/`, nombradas por timestamp y referenciadas desde el evento.

## 8. Configuración (`config.py`)

Dataclass con valores por defecto, editable a mano:

- `screenshot_mode`: `"none" | "full" | "control_crop"` (default `"none"`).
- `buttons`: `{"left", "right", "middle"}` (default los tres).
- `logs_dir`: ruta a `logs/`.
- `uia_timeout_s`: tope de tiempo para la inspección UIA por click (evita bloqueos).

## 9. Errores y robustez

- Inspección UIA envuelta en try/except con timeout: ante fallo, evento parcial +
  `inspect_error`, nunca crash.
- Escritura de archivos con flush; si una imagen falla, el evento se registra sin imagen.
- Cierre limpio con `Ctrl+C`: flush y cierre de archivos.

## 10. Detención

El logger corre hasta `Ctrl+C` en la consola (cierre limpio).

## 11. Pruebas

- Unitarias (en cualquier OS): `screen` (parseo/forma de datos donde sea posible),
  `event_log` (serialización JSONL + línea de texto), `screenshot` modo `control_crop`
  sobre un rect dado.
- Manuales (Windows): hook de clicks real, inspección UIA sobre apps reales,
  DPI/escala multi-monitor.

## 12. Dependencias (`requirements.txt`)

```
pynput
uiautomation
mss
Pillow
```

`ctypes` es de la stdlib. Instalación en venv del proyecto en Windows.
