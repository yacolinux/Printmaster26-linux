"""Classic PrintMaster (1985-1989) 12 monochrome pixel-art borders."""

from __future__ import annotations

import math
from typing import List, Tuple

from PIL import Image, ImageDraw

BORDER_NAMES: List[str] = [
    "None",
    "Single Line",
    "Double Line",
    "Thick Block",
    "Dotted",
    "Stars",
    "Hearts",
    "Checkerboard",
    "Diamonds",
    "Art Deco",
    "Confetti",
    "Braid",
]


def _draw_star(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, ink: int = 0) -> None:
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rad = r if i % 2 == 0 else max(2, int(r * 0.42))
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=ink)


def _draw_heart(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, ink: int = 0) -> None:
    s = max(3, r)
    # Two top lobes + bottom triangle
    draw.ellipse([cx - s, cy - s, cx, cy], fill=ink)
    draw.ellipse([cx, cy - s, cx + s, cy], fill=ink)
    draw.polygon([(cx - s, cy - s // 3), (cx + s, cy - s // 3), (cx, cy + s)], fill=ink)


def _draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, ink: int = 0) -> None:
    draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=ink)


def draw_border(
    img: Image.Image,
    border_name: str,
    margin: int = 24,
    thickness: int = 36,
    ink: int = 0,
    bg: int = 255,
) -> Tuple[int, int, int, int]:
    """Draw a classic PrintMaster border on `img` and return the inner content box (x0, y0, x1, y1)."""
    w, h = img.size
    if border_name == "None" or border_name not in BORDER_NAMES:
        return (margin, margin, w - margin, h - margin)

    draw = ImageDraw.Draw(img)
    x0, y0 = margin, margin
    x1, y1 = w - margin - 1, h - margin - 1
    t = max(12, thickness)
    inner = (x0 + t + 12, y0 + t + 12, x1 - t - 12, y1 - t - 12)

    if border_name == "Single Line":
        lw = max(3, t // 6)
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=lw)

    elif border_name == "Double Line":
        lw1 = max(4, t // 5)
        lw2 = max(2, t // 9)
        gap = max(6, t // 3)
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=lw1)
        draw.rectangle([x0 + gap, y0 + gap, x1 - gap, y1 - gap], outline=ink, width=lw2)

    elif border_name == "Thick Block":
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=t)
        # Inner white pinstripe for classic woodblock feel
        p = max(4, t // 4)
        draw.rectangle([x0 + p, y0 + p, x1 - p, y1 - p], outline=bg, width=max(2, t // 10))

    elif border_name == "Dotted":
        r = max(4, t // 4)
        step = max(r * 3, int(t * 0.85))
        cx0, cy0 = x0 + t // 2, y0 + t // 2
        cx1, cy1 = x1 - t // 2, y1 - t // 2
        for x in range(cx0, cx1 + 1, step):
            draw.ellipse([x - r, cy0 - r, x + r, cy0 + r], fill=ink)
            draw.ellipse([x - r, cy1 - r, x + r, cy1 + r], fill=ink)
        for y in range(cy0 + step, cy1, step):
            draw.ellipse([cx0 - r, y - r, cx0 + r, y + r], fill=ink)
            draw.ellipse([cx1 - r, y - r, cx1 + r, y + r], fill=ink)

    elif border_name in ("Stars", "Hearts", "Diamonds"):
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=max(2, t // 14))
        draw.rectangle([x0 + t, y0 + t, x1 - t, y1 - t], outline=ink, width=max(2, t // 14))
        r = max(5, int(t * 0.36))
        step = max(int(t * 1.15), r * 3)
        cx0, cy0 = x0 + t // 2, y0 + t // 2
        cx1, cy1 = x1 - t // 2, y1 - t // 2
        fn = _draw_star if border_name == "Stars" else (_draw_heart if border_name == "Hearts" else _draw_diamond)
        for x in range(cx0, cx1 + 1, step):
            fn(draw, x, cy0, r, ink)
            fn(draw, x, cy1, r, ink)
        for y in range(cy0 + step, cy1, step):
            fn(draw, cx0, y, r, ink)
            fn(draw, cx1, y, r, ink)

    elif border_name == "Checkerboard":
        cell = max(6, t // 2)
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=2)
        # Top & bottom strips
        for row in range(2):
            for idx, x in enumerate(range(x0, x1 - cell + 1, cell)):
                if (idx + row) % 2 == 0:
                    draw.rectangle([x, y0 + row * cell, x + cell - 1, y0 + (row + 1) * cell - 1], fill=ink)
                    draw.rectangle([x, y1 - (row + 1) * cell + 1, x + cell - 1, y1 - row * cell], fill=ink)
        # Left & right strips
        for col in range(2):
            for idx, y in enumerate(range(y0 + t, y1 - t - cell + 1, cell)):
                if (idx + col) % 2 == 0:
                    draw.rectangle([x0 + col * cell, y, x0 + (col + 1) * cell - 1, y + cell - 1], fill=ink)
                    draw.rectangle([x1 - (col + 1) * cell + 1, y, x1 - col * cell, y + cell - 1], fill=ink)

    elif border_name == "Art Deco":
        lw = max(3, t // 8)
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=lw)
        draw.rectangle([x0 + t, y0 + t, x1 - t, y1 - t], outline=ink, width=lw)
        # Corner geometric squares
        c = t + max(8, t // 2)
        for (px, py) in [(x0, y0), (x1 - c, y0), (x0, y1 - c), (x1 - c, y1 - c)]:
            draw.rectangle([px, py, px + c, py + c], fill=bg, outline=ink, width=lw)
            inset = max(5, c // 4)
            draw.rectangle([px + inset, py + inset, px + c - inset, py + c - inset], fill=ink)
        # Stepped mid-lines
        m = t // 2
        draw.rectangle([x0 + m, y0 + m, x1 - m, y1 - m], outline=ink, width=max(2, lw // 2))

    elif border_name == "Confetti":
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=max(2, t // 12))
        draw.rectangle([x0 + t, y0 + t, x1 - t, y1 - t], outline=ink, width=max(2, t // 12))
        step = max(16, int(t * 0.9))
        r = max(4, t // 4)
        cx0, cy0 = x0 + t // 2, y0 + t // 2
        cx1, cy1 = x1 - t // 2, y1 - t // 2
        for idx, x in enumerate(range(cx0, cx1 + 1, step)):
            for cy in (cy0, cy1):
                kind = idx % 3
                if kind == 0:
                    draw.ellipse([x - r, cy - r, x + r, cy + r], outline=ink, width=max(2, r // 2))
                elif kind == 1:
                    _draw_star(draw, x, cy, r, ink)
                else:
                    draw.line([x - r, cy - r, x + r, cy + r], fill=ink, width=max(2, r // 2))
        for idx, y in enumerate(range(cy0 + step, cy1, step)):
            for cx in (cx0, cx1):
                kind = idx % 3
                if kind == 0:
                    draw.ellipse([cx - r, y - r, cx + r, y + r], outline=ink, width=max(2, r // 2))
                elif kind == 1:
                    _draw_star(draw, cx, y, r, ink)
                else:
                    draw.line([cx - r, y + r, cx + r, y - r], fill=ink, width=max(2, r // 2))

    elif border_name == "Braid":
        lw = max(2, t // 10)
        draw.rectangle([x0, y0, x1, y1], outline=ink, width=lw)
        draw.rectangle([x0 + t, y0 + t, x1 - t, y1 - t], outline=ink, width=lw)
        step = max(14, int(t * 0.75))
        for x in range(x0, x1 - step, step):
            draw.line([x, y0, x + step, y0 + t], fill=ink, width=lw)
            draw.line([x + step, y0, x, y0 + t], fill=ink, width=lw)
            draw.line([x, y1 - t, x + step, y1], fill=ink, width=lw)
            draw.line([x + step, y1 - t, x, y1], fill=ink, width=lw)
        for y in range(y0 + t, y1 - t - step, step):
            draw.line([x0, y, x0 + t, y + step], fill=ink, width=lw)
            draw.line([x0 + t, y, x0, y + step], fill=ink, width=lw)
            draw.line([x1 - t, y, x1, y + step], fill=ink, width=lw)
            draw.line([x1, y, x1 - t, y + step], fill=ink, width=lw)

    return inner
