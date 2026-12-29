"""Core PrintMaster document rendering engine (Sign, Greeting Card, Banner, Calendar, Stationery)."""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from .borders import draw_border
from .fonts import draw_text_block, load_pil_font, render_styled_line

PAPER_INCHES: Dict[str, Tuple[float, float]] = {
    "Letter": (8.5, 11.0),
    "A4": (8.27, 11.69),
}


def page_pixel_size(paper_size: str = "Letter", dpi: int = 150, landscape: bool = False) -> Tuple[int, int]:
    w_in, h_in = PAPER_INCHES.get(paper_size, PAPER_INCHES["Letter"])
    if landscape:
        w_in, h_in = h_in, w_in
    return (int(round(w_in * dpi)), int(round(h_in * dpi)))


def apply_dot_matrix_effect(img: Image.Image) -> Image.Image:
    """Apply a subtle authentic 9-pin dot-matrix printer scanline texture to black ink pixels."""
    rgb = img.convert("L")
    w, h = rgb.size
    # Create a light horizontal pin-pass mask every 3rd pixel row (classic Epson FX-80 look)
    overlay = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(overlay)
    for y in range(2, h, 3):
        d.line([(0, y), (w, y)], fill=48, width=1)
    # Only lighten ink pixels slightly where scanline gap falls
    res = Image.composite(
        rgb.point(lambda p: min(255, p + 55)),
        rgb,
        overlay.point(lambda p: 255 if p > 0 else 0),
    )
    return res


def _paste_graphic(
    target: Image.Image,
    graphic: Optional[Image.Image],
    box: Tuple[int, int, int, int],
    keep_aspect: bool = True,
) -> None:
    if graphic is None:
        return
    x0, y0, x1, y1 = box
    bw = max(8, x1 - x0)
    bh = max(8, y1 - y0)
    gw, gh = graphic.size
    if keep_aspect:
        scale = min(bw / gw, bh / gh)
        nw = max(4, int(round(gw * scale)))
        nh = max(4, int(round(gh * scale)))
    else:
        nw, nh = bw, bh
    scaled = graphic.convert("L").resize((nw, nh), Image.Resampling.NEAREST)
    px = x0 + (bw - nw) // 2
    py = y0 + (bh - nh) // 2
    mask = scaled.point(lambda p: 255 if p < 128 else 0)
    target.paste(0, (px, py), mask)


# ---------------------------------------------------------------------------
# 1. SIGN / POSTER
# ---------------------------------------------------------------------------
@dataclass
class SignConfig:
    border: str = "Stars"
    graphic_id: Optional[str] = "cake"
    graphic_layout: str = "Large Center"  # Large Center, Medium Top, Small Top, Staggered, Tiled, None
    title_lines: List[str] = field(default_factory=lambda: ["HAPPY", "BIRTHDAY!"])
    bottom_lines: List[str] = field(default_factory=lambda: ["SATURDAY AT 4 PM"])
    font_name: str = "Western"
    text_style: str = "3-D Shadow"
    align: str = "Center"


def render_sign(
    cfg: SignConfig,
    graphic: Optional[Image.Image],
    paper_size: str = "Letter",
    dpi: int = 150,
    dot_matrix: bool = False,
) -> Image.Image:
    w, h = page_pixel_size(paper_size, dpi)
    img = Image.new("L", (w, h), 255)
    margin = max(20, w // 28)
    thickness = max(22, w // 24)
    ix0, iy0, ix1, iy1 = draw_border(img, cfg.border, margin=margin, thickness=thickness)
    iw, ih = ix1 - ix0, iy1 - iy0

    layout = cfg.graphic_layout
    if layout == "None" or graphic is None:
        all_lines = [l for l in cfg.title_lines if l.strip()] + ([""] if cfg.bottom_lines else []) + [l for l in cfg.bottom_lines if l.strip()]
        draw_text_block(img, (ix0 + 16, iy0 + 16, ix1 - 16, iy1 - 16), all_lines, cfg.font_name, cfg.text_style, cfg.align, "Large")
    elif layout == "Large Center":
        # Top title (28%), Large center graphic (44%), Bottom text (28%)
        t_y1 = iy0 + int(ih * 0.28)
        g_y1 = iy0 + int(ih * 0.72)
        draw_text_block(img, (ix0 + 16, iy0 + 8, ix1 - 16, t_y1), cfg.title_lines, cfg.font_name, cfg.text_style, cfg.align, "Large")
        _paste_graphic(img, graphic, (ix0 + int(iw * 0.08), t_y1 + 8, ix1 - int(iw * 0.08), g_y1 - 8))
        draw_text_block(img, (ix0 + 16, g_y1, ix1 - 16, iy1 - 8), cfg.bottom_lines, cfg.font_name, cfg.text_style, cfg.align, "Medium")
    elif layout == "Medium Top":
        g_y1 = iy0 + int(ih * 0.34)
        _paste_graphic(img, graphic, (ix0 + int(iw * 0.2), iy0 + 8, ix1 - int(iw * 0.2), g_y1 - 8))
        all_lines = cfg.title_lines + cfg.bottom_lines
        draw_text_block(img, (ix0 + 16, g_y1 + 8, ix1 - 16, iy1 - 12), all_lines, cfg.font_name, cfg.text_style, cfg.align, "Large")
    elif layout == "Small Top":
        g_y1 = iy0 + int(ih * 0.20)
        _paste_graphic(img, graphic, (ix0 + int(iw * 0.32), iy0 + 6, ix1 - int(iw * 0.32), g_y1 - 6))
        all_lines = cfg.title_lines + cfg.bottom_lines
        draw_text_block(img, (ix0 + 16, g_y1 + 8, ix1 - 16, iy1 - 12), all_lines, cfg.font_name, cfg.text_style, cfg.align, "Large")
    elif layout == "Staggered":
        # Classic PrintMaster Staggered 3-graphic diagonal pattern behind/around text
        gw = int(iw * 0.36)
        gh = int(ih * 0.22)
        _paste_graphic(img, graphic, (ix0 + 10, iy0 + 10, ix0 + 10 + gw, iy0 + 10 + gh))
        _paste_graphic(img, graphic, (ix1 - 10 - gw, iy0 + 10, ix1 - 10, iy0 + 10 + gh))
        _paste_graphic(img, graphic, (ix0 + (iw - gw) // 2, iy1 - 10 - gh, ix0 + (iw + gw) // 2, iy1 - 10))
        draw_text_block(
            img,
            (ix0 + 16, iy0 + gh + 12, ix1 - 16, iy1 - gh - 12),
            cfg.title_lines + cfg.bottom_lines,
            cfg.font_name,
            cfg.text_style,
            cfg.align,
            "Large",
        )
    elif layout == "Tiled":
        # Tiled 3x4 background grid of small graphics with clean white center plaque for text
        cols, rows = 3, 4
        cw, ch = iw // cols, ih // rows
        for r in range(rows):
            for c in range(cols):
                _paste_graphic(
                    img,
                    graphic,
                    (ix0 + c * cw + 12, iy0 + r * ch + 12, ix0 + (c + 1) * cw - 12, iy0 + (r + 1) * ch - 12),
                )
        # Central framed text plaque
        px0, py0 = ix0 + int(iw * 0.1), iy0 + int(ih * 0.28)
        px1, py1 = ix1 - int(iw * 0.1), iy1 - int(ih * 0.28)
        d = ImageDraw.Draw(img)
        d.rectangle([px0, py0, px1, py1], fill=255, outline=0, width=max(4, w // 220))
        draw_text_block(
            img,
            (px0 + 16, py0 + 16, px1 - 16, py1 - 16),
            cfg.title_lines + cfg.bottom_lines,
            cfg.font_name,
            cfg.text_style,
            cfg.align,
            "Large",
        )

    return apply_dot_matrix_effect(img) if dot_matrix else img


# ---------------------------------------------------------------------------
# 2. GREETING CARD
# ---------------------------------------------------------------------------
@dataclass
class GreetingCardConfig:
    front_border: str = "Hearts"
    front_graphic_id: Optional[str] = "balloons"
    front_lines: List[str] = field(default_factory=lambda: ["HAPPY", "BIRTHDAY!"])
    front_font: str = "DeVille"
    front_style: str = "3-D Shadow"
    inside_border: str = "Double Line"
    inside_graphic_id: Optional[str] = "cake"
    inside_lines: List[str] = field(default_factory=lambda: ["Wishing you a", "wonderful day", "filled with joy!"])
    inside_font: str = "Times"
    inside_style: str = "Solid"
    show_fold_lines: bool = True
    back_credit: str = "Made with PrintMaster-Linux"


def _render_card_panel(
    panel_w: int,
    panel_h: int,
    border: str,
    graphic: Optional[Image.Image],
    lines: List[str],
    font_name: str,
    style: str,
) -> Image.Image:
    panel = Image.new("L", (panel_w, panel_h), 255)
    margin = max(12, panel_w // 26)
    thick = max(14, panel_w // 22)
    ix0, iy0, ix1, iy1 = draw_border(panel, border, margin=margin, thickness=thick)
    iw, ih = ix1 - ix0, iy1 - iy0
    if graphic is not None:
        g_y1 = iy0 + int(ih * 0.48)
        _paste_graphic(panel, graphic, (ix0 + int(iw * 0.1), iy0 + 8, ix1 - int(iw * 0.1), g_y1 - 8))
        draw_text_block(panel, (ix0 + 10, g_y1 + 4, ix1 - 10, iy1 - 8), lines, font_name, style, "Center", "Medium")
    else:
        draw_text_block(panel, (ix0 + 10, iy0 + 10, ix1 - 10, iy1 - 10), lines, font_name, style, "Center", "Medium")
    return panel


def render_greeting_card(
    cfg: GreetingCardConfig,
    front_graphic: Optional[Image.Image],
    inside_graphic: Optional[Image.Image],
    mode: str = "preview",  # "preview" (side-by-side) or "foldable" (4-panel quarter-fold sheet)
    paper_size: str = "Letter",
    dpi: int = 150,
    dot_matrix: bool = False,
) -> Image.Image:
    w, h = page_pixel_size(paper_size, dpi)
    pw, ph = w // 2, h // 2
    front = _render_card_panel(pw, ph, cfg.front_border, front_graphic, cfg.front_lines, cfg.front_font, cfg.front_style)
    inside = _render_card_panel(pw, ph, cfg.inside_border, inside_graphic, cfg.inside_lines, cfg.inside_font, cfg.inside_style)

    if mode == "preview":
        # Comfortable side-by-side preview of Front + Inside
        gap = max(24, pw // 16)
        hdr = max(32, ph // 14)
        canvas = Image.new("L", (pw * 2 + gap * 3, ph + hdr + gap * 2), 235)
        d = ImageDraw.Draw(canvas)
        lbl_font = load_pil_font("Computer", max(14, hdr // 2))
        d.text((gap, gap // 2), "FRONT COVER", fill=0, font=lbl_font)
        d.text((pw + gap * 2, gap // 2), "INSIDE MESSAGE", fill=0, font=lbl_font)
        canvas.paste(front, (gap, hdr + gap // 2))
        canvas.paste(inside, (pw + gap * 2, hdr + gap // 2))
        d.rectangle([gap, hdr + gap // 2, gap + pw - 1, hdr + gap // 2 + ph - 1], outline=0, width=2)
        d.rectangle([pw + gap * 2, hdr + gap // 2, pw * 2 + gap * 2 - 1, hdr + gap // 2 + ph - 1], outline=0, width=2)
        return apply_dot_matrix_effect(canvas) if dot_matrix else canvas

    # Classic PrintMaster Quarter-Fold single sheet:
    # Top-Left: Back credit (upside-down 180 deg)
    # Top-Right: Front Cover (upside-down 180 deg)
    # Bottom-Left: Inside Left (blank)
    # Bottom-Right: Inside Right (message, right-side up)
    sheet = Image.new("L", (w, h), 255)
    back = Image.new("L", (pw, ph), 255)
    bd = ImageDraw.Draw(back)
    credit_font = load_pil_font("Office", max(12, pw // 28))
    bbox = bd.textbbox((0, 0), cfg.back_credit, font=credit_font)
    cw = bbox[2] - bbox[0]
    bd.text(((pw - cw) // 2, int(ph * 0.82)), cfg.back_credit, fill=0, font=credit_font)

    sheet.paste(back.rotate(180), (0, 0))
    sheet.paste(front.rotate(180), (pw, 0))
    sheet.paste(inside, (pw, ph))

    if cfg.show_fold_lines:
        sd = ImageDraw.Draw(sheet)
        step = max(12, w // 60)
        for x in range(0, w, step * 2):
            sd.line([(x, ph), (min(w, x + step), ph)], fill=150, width=2)
        for y in range(0, h, step * 2):
            sd.line([(pw, y), (pw, min(h, y + step))], fill=150, width=2)

    return apply_dot_matrix_effect(sheet) if dot_matrix else sheet


# ---------------------------------------------------------------------------
# 3. BANNER (Continuous-Feed Long Panoramic Image + Tiled PDF!)
# ---------------------------------------------------------------------------
@dataclass
class BannerConfig:
    line1: str = "WELCOME TO PRINTMASTER!"
    line2: str = ""
    font_name: str = "Western"
    text_style: str = "3-D Shadow"
    left_graphic_id: Optional[str] = "star"
    right_graphic_id: Optional[str] = "star"
    border_stripes: bool = True
    tractor_holes: bool = True
    height_px: int = 900  # Tall crisp banner height


def render_banner(
    cfg: BannerConfig,
    left_graphic: Optional[Image.Image],
    right_graphic: Optional[Image.Image],
    dot_matrix: bool = False,
) -> Image.Image:
    h = max(360, cfg.height_px)
    tractor_band = int(h * 0.08) if cfg.tractor_holes else 0
    stripe_band = int(h * 0.06) if cfg.border_stripes else 0
    pad_y = tractor_band + stripe_band + int(h * 0.06)
    content_h = h - pad_y * 2

    lines = [cfg.line1.strip() or "PRINTMASTER BANNER"]
    if cfg.line2.strip():
        lines.append(cfg.line2.strip())

    # Render each line tall and crisp
    line_imgs: List[Image.Image] = []
    if len(lines) == 1:
        line_imgs.append(render_styled_line(lines[0], cfg.font_name, int(content_h * 0.85), style=cfg.text_style))
    else:
        lh = int(content_h * 0.42)
        for ln in lines:
            line_imgs.append(render_styled_line(ln, cfg.font_name, lh, style=cfg.text_style))

    # Scale rendered lines to fit content_h vertically without clipping
    gap_lines = int(content_h * 0.08) if len(line_imgs) > 1 else 0
    total_th = sum(im.height for im in line_imgs) + gap_lines
    if total_th > content_h:
        ratio = content_h / total_th
        line_imgs = [
            im.resize((max(8, int(im.width * ratio)), max(8, int(im.height * ratio))), Image.Resampling.NEAREST)
            for im in line_imgs
        ]
        gap_lines = int(gap_lines * ratio)
        total_th = sum(im.height for im in line_imgs) + gap_lines

    text_w = max(im.width for im in line_imgs)
    g_slot = int(content_h * 1.15)
    left_w = g_slot if left_graphic is not None else 0
    right_w = g_slot if right_graphic is not None else 0
    side_pad = int(h * 0.14)
    inner_gap = int(h * 0.08)

    total_w = side_pad * 2 + text_w + (left_w + inner_gap if left_w else 0) + (right_w + inner_gap if right_w else 0)
    total_w = max(total_w, int(h * 2.2))

    banner = Image.new("L", (total_w, h), 255)
    d = ImageDraw.Draw(banner)

    # Tractor-feed sprocket holes on top and bottom edges (classic continuous-feed fanfold paper!)
    if cfg.tractor_holes:
        hole_r = max(6, tractor_band // 4)
        hole_step = max(36, int(tractor_band * 1.4))
        d.line([(0, tractor_band), (total_w, tractor_band)], fill=180, width=2)
        d.line([(0, h - tractor_band), (total_w, h - tractor_band)], fill=180, width=2)
        for x in range(hole_step // 2, total_w, hole_step):
            cy_top = tractor_band // 2
            cy_bot = h - tractor_band // 2
            d.ellipse([x - hole_r, cy_top - hole_r, x + hole_r, cy_top + hole_r], fill=220, outline=80, width=2)
            d.ellipse([x - hole_r, cy_bot - hole_r, x + hole_r, cy_bot + hole_r], fill=220, outline=80, width=2)

    # Decorative top/bottom PrintMaster banner stripes
    if cfg.border_stripes:
        y_top = tractor_band + 6
        y_bot = h - tractor_band - stripe_band - 6
        lw = max(4, stripe_band // 5)
        d.rectangle([side_pad // 2, y_top, total_w - side_pad // 2, y_top + lw], fill=0)
        d.rectangle([side_pad // 2, y_top + stripe_band - lw, total_w - side_pad // 2, y_top + stripe_band], fill=0)
        d.rectangle([side_pad // 2, y_bot, total_w - side_pad // 2, y_bot + lw], fill=0)
        d.rectangle([side_pad // 2, y_bot + stripe_band - lw, total_w - side_pad // 2, y_bot + stripe_band], fill=0)

    # Paste left graphic
    cur_x = side_pad
    if left_graphic is not None:
        _paste_graphic(banner, left_graphic, (cur_x, pad_y, cur_x + left_w, h - pad_y))
        cur_x += left_w + inner_gap

    # Paste centered text block
    cur_y = pad_y + (content_h - total_th) // 2
    for im in line_imgs:
        px = cur_x + (text_w - im.width) // 2
        mask = im.point(lambda p: 255 if p < 128 else 0)
        banner.paste(0, (px, cur_y), mask)
        cur_y += im.height + gap_lines
    cur_x += text_w + (inner_gap if right_w else 0)

    # Paste right graphic
    if right_graphic is not None:
        _paste_graphic(banner, right_graphic, (cur_x, pad_y, cur_x + right_w, h - pad_y))

    return apply_dot_matrix_effect(banner) if dot_matrix else banner


# ---------------------------------------------------------------------------
# 4. CALENDAR (Monthly or Weekly)
# ---------------------------------------------------------------------------
@dataclass
class CalendarConfig:
    year: int = 2026
    month: int = 12
    title_override: str = ""
    border: str = "Double Line"
    graphic_id: Optional[str] = "pine_tree"
    font_name: str = "Times"
    text_style: str = "Solid"
    notes: Dict[int, str] = field(default_factory=dict)  # day -> short note text


def render_calendar(
    cfg: CalendarConfig,
    graphic: Optional[Image.Image],
    paper_size: str = "Letter",
    dpi: int = 150,
    dot_matrix: bool = False,
) -> Image.Image:
    w, h = page_pixel_size(paper_size, dpi, landscape=True)
    img = Image.new("L", (w, h), 255)
    margin = max(18, w // 40)
    thick = max(18, w // 45)
    ix0, iy0, ix1, iy1 = draw_border(img, cfg.border, margin=margin, thickness=thick)
    iw, ih = ix1 - ix0, iy1 - iy0
    d = ImageDraw.Draw(img)

    # Header area (top 22%)
    hdr_h = int(ih * 0.22)
    month_name = calendar.month_name[max(1, min(12, cfg.month))]
    title_text = cfg.title_override.strip() or f"{month_name.upper()} {cfg.year}"

    if graphic is not None:
        gw = int(iw * 0.16)
        _paste_graphic(img, graphic, (ix0 + 10, iy0 + 6, ix0 + 10 + gw, iy0 + hdr_h - 6))
        _paste_graphic(img, graphic, (ix1 - 10 - gw, iy0 + 6, ix1 - 10, iy0 + hdr_h - 6))
        draw_text_block(img, (ix0 + gw + 20, iy0 + 6, ix1 - gw - 20, iy0 + hdr_h - 6), [title_text], cfg.font_name, cfg.text_style, "Center", "Large")
    else:
        draw_text_block(img, (ix0 + 16, iy0 + 6, ix1 - 16, iy0 + hdr_h - 6), [title_text], cfg.font_name, cfg.text_style, "Center", "Large")

    # Calendar grid
    gx0, gy0 = ix0 + 12, iy0 + hdr_h + 8
    gx1, gy1 = ix1 - 12, iy1 - 12
    gw = gx1 - gx0
    gh = gy1 - gy0

    days_hdr = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    cal = calendar.Calendar(firstweekday=6)  # Sunday first (classic US PrintMaster style)
    weeks = cal.monthdayscalendar(cfg.year, max(1, min(12, cfg.month)))
    n_rows = len(weeks)

    day_bar_h = max(28, gh // 12)
    cell_w = gw / 7.0
    cell_h = (gh - day_bar_h) / max(1, n_rows)

    # Day header bar (inverted black bar with white text!)
    d.rectangle([gx0, gy0, gx1, gy0 + day_bar_h], fill=0)
    hdr_font = load_pil_font("Office", max(14, int(day_bar_h * 0.58)))
    for c, day_lbl in enumerate(days_hdr):
        cx = int(gx0 + c * cell_w)
        bbox = d.textbbox((0, 0), day_lbl, font=hdr_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        d.text((cx + (cell_w - tw) / 2, gy0 + (day_bar_h - th) / 2 - bbox[1]), day_lbl, fill=255, font=hdr_font)

    # Grid lines & day numbers
    num_font = load_pil_font("Office", max(14, int(min(cell_w, cell_h) * 0.28)))
    note_font = load_pil_font("Office", max(10, int(min(cell_w, cell_h) * 0.14)))
    lw = max(2, w // 450)
    d.rectangle([gx0, gy0, gx1, gy1], outline=0, width=lw)

    for c in range(1, 7):
        x = int(gx0 + c * cell_w)
        d.line([(x, gy0), (x, gy1)], fill=0, width=lw)
    for r in range(n_rows + 1):
        y = int(gy0 + day_bar_h + r * cell_h)
        d.line([(gx0, y), (gx1, y)], fill=0, width=lw)

    for r, week in enumerate(weeks):
        for c, day_num in enumerate(week):
            if day_num == 0:
                continue
            cx = int(gx0 + c * cell_w)
            cy = int(gy0 + day_bar_h + r * cell_h)
            d.text((cx + 8, cy + 5), str(day_num), fill=0, font=num_font)
            note = cfg.notes.get(day_num, "").strip()
            if note:
                # Wrap short note into 2 lines inside cell
                words = note.split()
                line_a, line_b = "", ""
                for wd in words:
                    if len(line_a) + len(wd) + 1 <= 14:
                        line_a = (line_a + " " + wd).strip()
                    else:
                        line_b = (line_b + " " + wd).strip()
                ny = cy + int(cell_h * 0.45)
                d.text((cx + 8, ny), line_a[:16], fill=0, font=note_font)
                if line_b:
                    d.text((cx + 8, ny + int(cell_h * 0.22)), line_b[:16], fill=0, font=note_font)

    return apply_dot_matrix_effect(img) if dot_matrix else img


# ---------------------------------------------------------------------------
# 5. STATIONERY / LETTERHEAD
# ---------------------------------------------------------------------------
@dataclass
class StationeryConfig:
    border: str = "Single Line"
    graphic_id: Optional[str] = "computer"
    placement: str = "Top Left"  # Top Center, Top Left, Top Right, Top & Bottom, Four Corners
    header_title: str = "FROM THE DESK OF..."
    header_subtitle: str = "123 Retro Way • Linux City"
    font_name: str = "Office"
    text_style: str = "Solid"
    lines_style: str = "Ruled Lines"  # Blank, Ruled Lines, Light Grid


def render_stationery(
    cfg: StationeryConfig,
    graphic: Optional[Image.Image],
    paper_size: str = "Letter",
    dpi: int = 150,
    dot_matrix: bool = False,
) -> Image.Image:
    w, h = page_pixel_size(paper_size, dpi)
    img = Image.new("L", (w, h), 255)
    margin = max(20, w // 28)
    thick = max(18, w // 32)
    ix0, iy0, ix1, iy1 = draw_border(img, cfg.border, margin=margin, thickness=thick)
    iw, ih = ix1 - ix0, iy1 - iy0
    d = ImageDraw.Draw(img)

    hdr_h = int(ih * 0.16)
    gw = int(iw * 0.20)

    if cfg.placement == "Top Center":
        if graphic is not None:
            _paste_graphic(img, graphic, (ix0 + (iw - gw) // 2, iy0 + 6, ix0 + (iw + gw) // 2, iy0 + int(hdr_h * 0.55)))
        draw_text_block(
            img,
            (ix0 + 16, iy0 + int(hdr_h * 0.56), ix1 - 16, iy0 + hdr_h),
            [cfg.header_title, cfg.header_subtitle],
            cfg.font_name,
            cfg.text_style,
            "Center",
            "Small",
        )
    elif cfg.placement == "Top Left":
        if graphic is not None:
            _paste_graphic(img, graphic, (ix0 + 12, iy0 + 8, ix0 + 12 + gw, iy0 + hdr_h - 8))
        draw_text_block(
            img,
            (ix0 + gw + 24, iy0 + 8, ix1 - 16, iy0 + hdr_h - 8),
            [cfg.header_title, cfg.header_subtitle],
            cfg.font_name,
            cfg.text_style,
            "Left",
            "Small",
        )
    elif cfg.placement == "Top Right":
        if graphic is not None:
            _paste_graphic(img, graphic, (ix1 - 12 - gw, iy0 + 8, ix1 - 12, iy0 + hdr_h - 8))
        draw_text_block(
            img,
            (ix0 + 16, iy0 + 8, ix1 - gw - 24, iy0 + hdr_h - 8),
            [cfg.header_title, cfg.header_subtitle],
            cfg.font_name,
            cfg.text_style,
            "Right",
            "Small",
        )
    elif cfg.placement == "Top & Bottom":
        if graphic is not None:
            _paste_graphic(img, graphic, (ix0 + 12, iy0 + 8, ix0 + 12 + gw, iy0 + hdr_h - 8))
            _paste_graphic(img, graphic, (ix1 - 12 - gw, iy1 - int(ih * 0.11), ix1 - 12, iy1 - 8))
        draw_text_block(
            img,
            (ix0 + gw + 24, iy0 + 8, ix1 - 16, iy0 + hdr_h - 8),
            [cfg.header_title, cfg.header_subtitle],
            cfg.font_name,
            cfg.text_style,
            "Center",
            "Small",
        )
    elif cfg.placement == "Four Corners":
        cw = int(iw * 0.14)
        ch = int(ih * 0.09)
        if graphic is not None:
            _paste_graphic(img, graphic, (ix0 + 10, iy0 + 10, ix0 + 10 + cw, iy0 + 10 + ch))
            _paste_graphic(img, graphic, (ix1 - 10 - cw, iy0 + 10, ix1 - 10, iy0 + 10 + ch))
            _paste_graphic(img, graphic, (ix0 + 10, iy1 - 10 - ch, ix0 + 10 + cw, iy1 - 10))
            _paste_graphic(img, graphic, (ix1 - 10 - cw, iy1 - 10 - ch, ix1 - 10, iy1 - 10))
        draw_text_block(
            img,
            (ix0 + cw + 20, iy0 + 10, ix1 - cw - 20, iy0 + hdr_h - 6),
            [cfg.header_title, cfg.header_subtitle],
            cfg.font_name,
            cfg.text_style,
            "Center",
            "Small",
        )

    # Divider under letterhead
    div_y = iy0 + hdr_h + 6
    d.line([(ix0 + 16, div_y), (ix1 - 16, div_y)], fill=0, width=max(2, w // 400))

    # Optional ruled lines or grid in writing body
    body_top = div_y + int(ih * 0.04)
    body_bot = iy1 - (int(ih * 0.13) if cfg.placement in ("Top & Bottom", "Four Corners") else int(ih * 0.04))
    line_step = max(28, int(ih * 0.036))

    if cfg.lines_style == "Ruled Lines":
        for y in range(body_top + line_step, body_bot, line_step):
            d.line([(ix0 + 24, y), (ix1 - 24, y)], fill=175, width=1)
    elif cfg.lines_style == "Light Grid":
        for y in range(body_top, body_bot, line_step):
            d.line([(ix0 + 24, y), (ix1 - 24, y)], fill=200, width=1)
        for x in range(ix0 + 24, ix1 - 24, line_step):
            d.line([(x, body_top), (x, body_bot)], fill=200, width=1)

    return apply_dot_matrix_effect(img) if dot_matrix else img
