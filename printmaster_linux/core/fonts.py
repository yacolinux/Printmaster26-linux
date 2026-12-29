"""Classic PrintMaster (1985) 8-font engine with Solid, Outline, and 3-D Shadow styles."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

_WIN_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"


@dataclass(frozen=True)
class PrintMasterFontSpec:
    name: str
    subtitle: str
    candidates: Tuple[str, ...]
    uppercase_only: bool = False
    stencil_cuts: bool = False
    stretch_x: float = 1.0


# Authentic 8 classic fonts from PrintMaster 1.0 / Plus (Unison World, 1985-1988)
CLASSIC_FONTS: List[PrintMasterFontSpec] = [
    PrintMasterFontSpec(
        name="Office",
        subtitle="Clean Sans-Serif (Helvetica style)",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            str(_WIN_FONTS / "arialbd.ttf"),
            str(_WIN_FONTS / "seguisb.ttf"),
        ),
    ),
    PrintMasterFontSpec(
        name="Times",
        subtitle="Classic Serif (Times style)",
        candidates=(
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
            str(_WIN_FONTS / "timesbd.ttf"),
            str(_WIN_FONTS / "georgiab.ttf"),
        ),
    ),
    PrintMasterFontSpec(
        name="Western",
        subtitle="Condensed Slab / Playbill",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
            str(_WIN_FONTS / "impact.ttf"),
            str(_WIN_FONTS / "timesbd.ttf"),
        ),
        stretch_x=0.78,
    ),
    PrintMasterFontSpec(
        name="DeVille",
        subtitle="Brush / Italic Script",
        candidates=(
            "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
            str(_WIN_FONTS / "georgiaz.ttf"),
            str(_WIN_FONTS / "timesbi.ttf"),
        ),
    ),
    PrintMasterFontSpec(
        name="Scribe",
        subtitle="Old English / Formal Italic",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
            str(_WIN_FONTS / "timesbi.ttf"),
            str(_WIN_FONTS / "georgiaz.ttf"),
        ),
        stretch_x=0.9,
    ),
    PrintMasterFontSpec(
        name="Hampton",
        subtitle="Wide Deco Display",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            str(_WIN_FONTS / "ariblk.ttf"),
            str(_WIN_FONTS / "arialbd.ttf"),
        ),
        uppercase_only=True,
        stretch_x=1.22,
    ),
    PrintMasterFontSpec(
        name="Utopia",
        subtitle="Heavy Stencil Block",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            str(_WIN_FONTS / "impact.ttf"),
            str(_WIN_FONTS / "ariblk.ttf"),
            str(_WIN_FONTS / "arialbd.ttf"),
        ),
        uppercase_only=True,
        stencil_cuts=True,
        stretch_x=1.08,
    ),
    PrintMasterFontSpec(
        name="Computer",
        subtitle="1980s Retro Data Monospace",
        candidates=(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf",
            str(_WIN_FONTS / "consolab.ttf"),
            str(_WIN_FONTS / "courbd.ttf"),
        ),
        uppercase_only=True,
    ),
]

FONT_BY_NAME: Dict[str, PrintMasterFontSpec] = {f.name: f for f in CLASSIC_FONTS}
TEXT_STYLES = ["Solid", "Outline", "3-D Shadow"]
TEXT_ALIGNMENTS = ["Center", "Left", "Right"]


@lru_cache(maxsize=32)
def resolve_font_path(font_name: str) -> str | None:
    spec = FONT_BY_NAME.get(font_name, CLASSIC_FONTS[0])
    for candidate in spec.candidates:
        if Path(candidate).exists():
            return candidate
    if sys.platform == "win32":
        for fallback in ("arialbd.ttf", "arial.ttf", "timesbd.ttf", "consolab.ttf"):
            p = _WIN_FONTS / fallback
            if p.exists():
                return str(p)
        return None
    # Fallback via fc-match on Linux
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "DejaVu Sans:bold"],
            text=True,
            timeout=2,
        ).strip()
        if out and Path(out).exists():
            return out
    except Exception:
        pass
    return None


@lru_cache(maxsize=128)
def load_pil_font(font_name: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = resolve_font_path(font_name)
    if path:
        try:
            return ImageFont.truetype(path, max(8, int(size)))
        except Exception:
            pass
    return ImageFont.load_default()


def render_styled_line(
    text: str,
    font_name: str,
    pixel_height: int,
    style: str = "Solid",
    ink: int = 0,
    bg: int = 255,
) -> Image.Image:
    """Render a single line of text in classic PrintMaster Solid, Outline, or 3-D Shadow style.

    Returns an 'L' mode PIL image (white=255 background, black=0 ink) tightly cropped vertically
    with a small safe margin.
    """
    spec = FONT_BY_NAME.get(font_name, CLASSIC_FONTS[0])
    display_text = text.upper() if spec.uppercase_only else text
    if not display_text.strip():
        return Image.new("L", (max(10, pixel_height // 2), max(10, pixel_height)), bg)

    font = load_pil_font(font_name, pixel_height)
    dummy = Image.new("L", (16, 16), bg)
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), display_text, font=font)
    tw = max(1, bbox[2] - bbox[0])
    th = max(1, bbox[3] - bbox[1])

    stroke = max(2, pixel_height // 18)
    shadow_dx = max(3, pixel_height // 12)
    shadow_dy = max(3, pixel_height // 12)
    pad = stroke * 2 + shadow_dx + 6

    canvas = Image.new("L", (tw + pad * 2, th + pad * 2), bg)
    draw = ImageDraw.Draw(canvas)
    ox = pad - bbox[0]
    oy = pad - bbox[1]

    if style == "Outline":
        # Draw thick outline, then knock out interior with background color
        draw.text((ox, oy), display_text, font=font, fill=bg, stroke_width=stroke, stroke_fill=ink)
    elif style == "3-D Shadow":
        # Classic PrintMaster extruded 3-D block shadow
        steps = max(shadow_dx, shadow_dy)
        for i in range(steps, 0, -1):
            dx = int(round(shadow_dx * i / steps))
            dy = int(round(shadow_dy * i / steps))
            draw.text((ox + dx, oy + dy), display_text, font=font, fill=ink, stroke_width=max(1, stroke // 2), stroke_fill=ink)
        # Foreground letter outlined in black with white interior (classic PrintMaster 3D look!)
        draw.text((ox, oy), display_text, font=font, fill=bg, stroke_width=stroke, stroke_fill=ink)
    else:
        # Solid
        draw.text((ox, oy), display_text, font=font, fill=ink)

    # Apply stencil cuts for Utopia font
    if spec.stencil_cuts:
        mid_y = canvas.height // 2
        cut_h = max(2, pixel_height // 24)
        draw.rectangle([0, mid_y - cut_h // 2, canvas.width, mid_y + cut_h // 2], fill=bg)

    # Apply horizontal stretch/condense for Western / Hampton / Scribe
    if abs(spec.stretch_x - 1.0) > 0.02:
        new_w = max(4, int(round(canvas.width * spec.stretch_x)))
        canvas = canvas.resize((new_w, canvas.height), Image.Resampling.NEAREST)

    # Tight horizontal crop while keeping uniform vertical padding
    inv = canvas.point(lambda p: 255 - p)
    crop_box = inv.getbbox()
    if crop_box:
        x0 = max(0, crop_box[0] - 4)
        y0 = max(0, crop_box[1] - 4)
        x1 = min(canvas.width, crop_box[2] + 4)
        y1 = min(canvas.height, crop_box[3] + 4)
        canvas = canvas.crop((x0, y0, x1, y1))

    # Threshold to crisp 1-bit look
    canvas = canvas.point(lambda p: 0 if p < 160 else 255)
    return canvas


def draw_text_block(
    target: Image.Image,
    box: Tuple[int, int, int, int],
    lines: List[str],
    font_name: str,
    style: str = "Solid",
    align: str = "Center",
    size_mode: str = "Large",
) -> None:
    """Render multi-line PrintMaster text centered/aligned neatly inside `box` (x0, y0, x1, y1)."""
    clean_lines = [ln for ln in lines]
    while clean_lines and not clean_lines[-1].strip():
        clean_lines.pop()
    if not clean_lines:
        return

    x0, y0, x1, y1 = box
    bw = max(10, x1 - x0)
    bh = max(10, y1 - y0)

    n = len(clean_lines)
    base_scale = 0.82 if size_mode == "Large" else (0.58 if size_mode == "Medium" else 0.40)
    line_slot = bh / max(1, n)
    px_h = max(14, int(min(line_slot * base_scale, bw * 0.22 if size_mode == "Large" else bw * 0.14)))

    rendered: List[Image.Image] = []
    for ln in clean_lines:
        img = render_styled_line(ln, font_name, px_h, style=style)
        if img.width > bw:
            ratio = bw / img.width
            img = img.resize((bw, max(6, int(img.height * ratio))), Image.Resampling.NEAREST)
        rendered.append(img)

    spacing = max(6, px_h // 5)
    total_h = sum(im.height for im in rendered) + spacing * (len(rendered) - 1)
    if total_h > bh:
        ratio = bh / total_h
        resized = []
        for im in rendered:
            resized.append(
                im.resize(
                    (max(4, int(im.width * ratio)), max(4, int(im.height * ratio))),
                    Image.Resampling.NEAREST,
                )
            )
        rendered = resized
        spacing = max(2, int(spacing * ratio))
        total_h = sum(im.height for im in rendered) + spacing * (len(rendered) - 1)

    cur_y = y0 + max(0, (bh - total_h) // 2)
    for im in rendered:
        if align == "Left":
            px = x0
        elif align == "Right":
            px = x1 - im.width
        else:
            px = x0 + (bw - im.width) // 2
        # Paste black pixels transparently over target
        mask = im.point(lambda p: 255 if p < 128 else 0)
        target.paste(0, (px, cur_y), mask)
        cur_y += im.height + spacing
