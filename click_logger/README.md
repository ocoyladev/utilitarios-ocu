# Click Logger

Registra cada click del mouse en Windows junto con la resolución/escala de la pantalla,
la aplicación, la ventana y el **control específico** bajo el cursor (vía UI Automation).
Los logs sirven para, más adelante, diseñar la automatización de la interacción con esos
programas.

> Plataforma de ejecución: **Windows 10/11**. (El desarrollo se hizo en Linux, pero el
> hook de mouse y UI Automation solo funcionan en Windows.)

## Qué registra por cada click

- Timestamp ISO-8601 con milisegundos.
- Botón (izquierdo / derecho / central) — al soltar (click confirmado).
- Posición `(x, y)` en píxeles físicos.
- Pantalla: monitor bajo el cursor → ancho × alto + **escala DPI** (ej. 1.5 = 150%).
- App: `process_name`, `exe_path`, `pid`.
- Ventana: título, HWND, rectángulo.
- Control: `name`, `control_type`, `class_name`, `automation_id`, rectángulo.
- Screenshot (opcional): ruta a la imagen, o `null`.

Si UI Automation falla en un control puntual, el evento se registra igual con `control`
nulo y el motivo en `inspect_error`. El logger nunca se cae por un control problemático.

## Instalación (Windows)

```bat
cd click_logger
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bat
python run.py                                  :: sin capturas (default)
python run.py --screenshot full                :: + screenshot de pantalla completa
python run.py --screenshot control_crop        :: + recorte del control clickeado
python run.py --buttons left right             :: solo botones izquierdo y derecho
python run.py --uia-timeout 0.5                :: tope de inspección UIA por click (s)
```

Detener con **Ctrl+C** (cierre limpio, con flush de los archivos).

## Logs

Cada ejecución crea un par de archivos nuevos en `logs/` (las sesiones previas **nunca**
se sobreescriben):

- `session_<YYYY-MM-DD_HHMMSS>.jsonl` — un objeto JSON por línea (para procesar con código).
- `session_<YYYY-MM-DD_HHMMSS>.log` — una línea legible por evento (para leer a ojo).

La primera línea de cada sesión es metadata: monitores, resoluciones, escalas, hostname,
versión y modo de captura. Las imágenes (si se habilitan) van en `logs/shots/`.

## Configuración

Las opciones se pasan por línea de comandos (ver arriba) o se editan en
`app/config.py` (dataclass `Config`).

## Estructura

```
click_logger/
├── app/
│   ├── config.py          # configuración (modo captura, botones, rutas, timeout)
│   ├── screen.py          # DPI-awareness, monitor bajo el cursor, resolución + escala
│   ├── window_inspect.py  # app/exe/PID, ventana y control UIA bajo el punto
│   ├── screenshot.py      # capturas: none | full | control_crop
│   ├── event_log.py       # escritura paralela JSONL + texto legible (append)
│   └── listener.py        # hook global de clicks (pynput)
├── tests/                 # tests de la lógica pura (corren en cualquier SO)
├── run.py                 # punto de entrada
└── requirements.txt
```

## Tests

La lógica pura (config, serialización de eventos, selección de monitor, recorte,
parseo de argumentos) tiene tests que corren en cualquier SO:

```bash
pip install pytest
python -m pytest
```

La parte específica de Windows (hook real, UIA, DPI multi-monitor) se verifica
manualmente ejecutando `run.py` en Windows.

## Notas técnicas

- El proceso se declara *Per-Monitor DPI Aware v2* al arrancar para que las coordenadas y
  resoluciones sean píxeles físicos reales.
- La escritura está serializada con un lock porque `pynput` invoca el callback desde su
  propio hilo. Cada evento hace `flush` para no perder datos ante un cierre abrupto.
