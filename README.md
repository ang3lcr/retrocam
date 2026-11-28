# RETROCAM

Cámara de escritorio Python con estética de compacta digital de 2004. Procesa una webcam real con OpenCV, diez presets vintage, ajustes en vivo y guardado de fotos.

## Instalación

Requiere Python 3.11+ y una cámara compatible con OpenCV.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Para el seguimiento facial, confirma que instalaste el paquete oficial en el
**mismo intérprete** que ejecuta `main.py`:

```powershell
python -m pip uninstall -y cv2 opencv-python opencv-contrib-python opencv-python-headless
python -m pip install opencv-python
```

El indicador de estado debe decir `FACE TRACKING ON`. Si dice `OFF`, la cámara
seguirá funcionando, pero OpenCV no dispone del detector Haar necesario.

En Linux, sustituye la activación por `source .venv/bin/activate`. Las fotos se guardan en `~/RETROCAM/photos` con fecha y hora. Selecciona una cámara y resolución desde el panel; `ESC` sale de Viewfinder o Fullscreen.

## Diseño técnico

`CaptureThread` mantiene la lectura de cámara fuera del hilo de interfaz. `FilterEngine` aplica cada preset y controles universales por fotograma. La imagen guardada es el último fotograma procesado que se muestra en el visor.
