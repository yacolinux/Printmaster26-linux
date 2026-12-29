"""Export engine for PrintMaster-Linux: high-res PNG images (including long banners) and single/tiled PDFs."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

from PIL import Image
from reportlab.lib.pagesizes import A4, LETTER, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas


def _rl_pagesize(paper_size: str, is_landscape: bool = False) -> Tuple[float, float]:
    base = A4 if paper_size.upper() == "A4" else LETTER
    return landscape(base) if is_landscape else base


def export_png(img: Image.Image, output_path: Path) -> Path:
    """Save any rendered PrintMaster document (including long panoramic banners) as PNG."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, format="PNG", optimize=True)
    return out


def export_pdf_single_page(
    img: Image.Image,
    output_path: Path,
    paper_size: str = "Letter",
    is_landscape: bool = False,
) -> Path:
    """Export a rendered PrintMaster page cleanly fitted onto a single A4/Letter PDF page."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pw, ph = _rl_pagesize(paper_size, is_landscape)
    c = rl_canvas.Canvas(str(out), pagesize=(pw, ph))
    c.setTitle("PrintMaster-Linux Output")

    margin = 8 * mm
    avail_w = pw - margin * 2
    avail_h = ph - margin * 2
    iw, ih = img.size
    scale = min(avail_w / iw, avail_h / ih)
    dw, dh = iw * scale, ih * scale
    dx = (pw - dw) / 2.0
    dy = (ph - dh) / 2.0

    c.drawImage(ImageReader(img.convert("RGB")), dx, dy, width=dw, height=dh, preserveAspectRatio=True)
    c.showPage()
    c.save()
    return out


def export_banner_single_wide_pdf(img: Image.Image, output_path: Path, height_mm: float = 210.0) -> Path:
    """Export a continuous long banner as a single custom-width panoramic PDF page."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    iw, ih = img.size
    page_h = height_mm * mm
    page_w = page_h * (iw / max(1, ih))
    c = rl_canvas.Canvas(str(out), pagesize=(page_w, page_h))
    c.setTitle("PrintMaster-Linux Panoramic Banner")
    c.drawImage(ImageReader(img.convert("RGB")), 0, 0, width=page_w, height=page_h)
    c.showPage()
    c.save()
    return out


def export_banner_tiled_pdf(
    img: Image.Image,
    output_path: Path,
    paper_size: str = "Letter",
) -> Tuple[Path, int]:
    """Slice a long horizontal banner across multiple landscape PDF pages with tape-alignment marks.

    Returns (output_path, num_pages).
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pw, ph = _rl_pagesize(paper_size, is_landscape=True)

    margin_x = 10 * mm
    margin_y = 12 * mm
    printable_w = pw - margin_x * 2
    printable_h = ph - margin_y * 2

    iw, ih = img.size
    # Map full banner height to printable_h; compute how many pixels of width fit per page
    px_per_pt = ih / printable_h
    slice_w_px = max(100, int(round(printable_w * px_per_pt)))
    num_pages = max(1, math.ceil(iw / slice_w_px))

    c = rl_canvas.Canvas(str(out), pagesize=(pw, ph))
    c.setTitle("PrintMaster-Linux Tiled Banner")

    rgb = img.convert("RGB")
    for idx in range(num_pages):
        x0 = idx * slice_w_px
        x1 = min(iw, x0 + slice_w_px)
        tile = rgb.crop((x0, 0, x1, ih))
        tile_w_pt = (x1 - x0) / px_per_pt

        c.drawImage(ImageReader(tile), margin_x, margin_y, width=tile_w_pt, height=printable_h)

        # Draw retro alignment crop marks and page footer
        c.setStrokeColorRGB(0.5, 0.5, 0.5)
        c.setLineWidth(0.5)
        c.rect(margin_x, margin_y, tile_w_pt, printable_h, stroke=1, fill=0)
        c.setFont("Courier", 8)
        c.setFillColorRGB(0.35, 0.35, 0.35)
        c.drawString(
            margin_x,
            4 * mm,
            f"PrintMaster-Linux Banner  |  Tile {idx + 1} of {num_pages}  |  Cut & Tape along guide marks",
        )
        c.showPage()

    c.save()
    return out, num_pages
