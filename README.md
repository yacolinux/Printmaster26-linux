# Printmaster26-linux

![Printmaster26-linux — Sign / Poster Studio](docs/screenshots/ui_sign.png)

| Menú Principal (CGA) | Estudio de Banners |
| :---: | :---: |
| ![Menú Principal](docs/screenshots/ui_menu.png) | ![Banner Studio](docs/screenshots/ui_banner.png) |
| **Calendarios Mensuales** | **Editor de Gráficos (88×52)** |
| ![Calendar Studio](docs/screenshots/ui_calendar.png) | ![Graphic Editor](docs/screenshots/ui_editor.png) |

Réplica visual retro de la clásica aplicación **PrintMaster** (Unison World, 1985–1989) diseñada para ejecutarse de forma nativa en **Linux** dentro de una ventana **Wayland** (con respaldo automático a X11) usando **Python 3 + Qt6 (PyQt6)**.

En lugar de imprimir en papel continuo de matriz de puntos, genera salidas digitales nítidas en **imágenes PNG** (incluidos **banners panorámicos largos**) y **documentos PDF** (`Letter` / `A4`, pliegos plegables y banners multipágina en mosaico).

## Características principales

- **4 modos de pantalla CRT intercambiables en vivo**:
  - `IBM CGA (Cyan / Magenta)` — Paleta clásica 1985.
  - `Amber Monochrome CRT` — Monitor fósforo ámbar.
  - `Green Phosphor (IBM MDA)` — Monitor fósforo verde.
  - `High-Contrast Paper (B&W)` — Blanco y negro de alto contraste.
- **6 estudios completos** (navegables con teclado `1`–`8` y `ESC`, o con mouse):
  1. **Greeting Card**: Tarjetas plegables de 4 paneles (portada + interior independientes, vista previa lado a lado o pliego *quarter-fold* con líneas guía).
  2. **Sign / Poster**: Carteles y volantes con 6 distribuciones (`Large Center`, `Medium Top`, `Small Top`, `Staggered`, `Tiled`, `None`).
  3. **Stationery**: Hojas membretadas con cuerpo rayado, cuadriculado o liso.
  4. **Banner**: Banners continuos de 1 o 2 líneas con gráficos laterales, franjas y perforaciones opcionales (*tractor-feed*), exportables a **PNG panorámico largo**, **PDF multipágina en mosaico** o **PDF panorámico de 1 página**.
  5. **Calendar**: Calendarios mensuales con encabezado ilustrado y notas por día.
  6. **Graphic Editor (`88×52`)**: Editor pixel-art monocromático en la resolución nativa de PrintMaster, con importador de librerías originales **`.SHP` / `.SDR`** e imágenes `PNG/BMP/JPG`.
- **8 fuentes clásicas** (`Office`, `Times`, `Western`, `DeVille`, `Scribe`, `Hampton`, `Utopia` stencil y `Computer`), **3 estilos** (`Solid`, `Outline`, `3-D Shadow`), **12 bordes pixel-art**, **32 gráficos `88×52`** incluidos y textura opcional de **matriz de puntos 9-pin**.

## Requisitos e instalación (Ubuntu / Debian / Linux)

```bash
sudo apt update
sudo apt install python3-pyqt6 qt6-wayland python3-pil python3-reportlab
```

O con `pip` en un entorno virtual:

```bash
pip install -r requirements.txt
```

## Ejecución (Wayland nativo / X11)

```bash
chmod +x run.sh
./run.sh
```

## Verificación automática

```bash
python3 tests/verify_all.py
```
