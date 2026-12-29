"""Built-in 88x52 monochrome pixel-art clipart library + PNG and classic PrintMaster .SHP/.SDR importer."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

from .theme import DEFAULT_USER_GRAPHICS_DIR

# Native Unison World PrintMaster graphic bitmap resolution!
GRAPHIC_W = 88
GRAPHIC_H = 52


@dataclass
class GraphicItem:
    id: str
    name: str
    category: str
    image: Image.Image  # Mode '1' or 'L' (88x52, 0=black ink, 255=white paper)
    is_custom: bool = False
    source_path: Optional[str] = None


def _blank() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("L", (GRAPHIC_W, GRAPHIC_H), 255)
    return im, ImageDraw.Draw(im)


def _finalize(im: Image.Image) -> Image.Image:
    return im.point(lambda p: 0 if p < 128 else 255)


# --- 32 Built-In Classic 88x52 Monochrome Pixel-Art Graphics ---

def _art_cake() -> Image.Image:
    im, d = _blank()
    # Plate
    d.ellipse([12, 42, 76, 50], outline=0, width=2)
    # Bottom tier
    d.rectangle([18, 28, 70, 44], fill=0)
    # Scalloped icing
    for x in range(20, 68, 8):
        d.ellipse([x, 26, x + 8, 34], fill=255)
    d.rectangle([18, 28, 70, 30], fill=255)
    d.rectangle([18, 28, 70, 44], outline=0, width=2)
    # Top tier
    d.rectangle([28, 16, 60, 28], fill=255, outline=0, width=2)
    for x in range(30, 58, 7):
        d.line([x, 18, x, 26], fill=0, width=2)
    # 3 candles + flames
    for cx in (34, 44, 54):
        d.rectangle([cx - 1, 8, cx + 1, 16], fill=0)
        d.polygon([(cx, 2), (cx - 3, 7), (cx + 3, 7)], fill=0)
    return _finalize(im)


def _art_balloons() -> Image.Image:
    im, d = _blank()
    specs = [(24, 16, 12, 15), (44, 12, 13, 16), (64, 18, 12, 15)]
    for cx, cy, rx, ry in specs:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255, outline=0, width=2)
        # Shine highlight
        d.arc([cx - rx + 3, cy - ry + 3, cx + rx - 3, cy + ry - 3], 200, 260, fill=0, width=2)
        # Knot
        d.polygon([(cx, cy + ry), (cx - 3, cy + ry + 3), (cx + 3, cy + ry + 3)], fill=0)
        # String to bottom center
        d.line([(cx, cy + ry + 3), (44, 50)], fill=0, width=1)
    # Fill center balloon with retro stripes
    for y in range(4, 24, 4):
        d.line([(34, y), (54, y)], fill=0, width=1)
    return _finalize(im)


def _art_party_hat() -> Image.Image:
    im, d = _blank()
    d.polygon([(44, 6), (22, 46), (66, 46)], fill=255, outline=0, width=2)
    # Diagonal stripes
    for y in range(16, 46, 8):
        half = int((y - 6) * 22 / 40)
        d.line([(44 - half, y), (44 + half, y)], fill=0, width=2)
    # Pom-pom
    d.ellipse([39, 1, 49, 11], fill=0)
    # Confetti dots
    for (x, y) in [(14, 14), (18, 28), (74, 16), (70, 30), (12, 40), (78, 42)]:
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=0)
    return _finalize(im)


def _art_cheers() -> Image.Image:
    im, d = _blank()
    # Two clinking champagne flutes
    for dx, tilt in [(-14, -5), (14, 5)]:
        cx = 44 + dx
        d.polygon([(cx - 8 + tilt, 10), (cx + 8 + tilt, 10), (cx + 4, 28), (cx - 4, 28)], fill=255, outline=0, width=2)
        d.line([(cx, 28), (cx, 44)], fill=0, width=2)
        d.line([(cx - 8, 44), (cx + 8, 44)], fill=0, width=2)
    # Sparkles
    for (x, y) in [(44, 4), (36, 6), (52, 6), (44, 14)]:
        d.line([(x - 3, y), (x + 3, y)], fill=0, width=1)
        d.line([(x, y - 3), (x, y + 3)], fill=0, width=1)
    return _finalize(im)


def _art_heart() -> Image.Image:
    im, d = _blank()
    d.ellipse([20, 6, 46, 30], fill=0)
    d.ellipse([42, 6, 68, 30], fill=0)
    d.polygon([(20, 20), (68, 20), (44, 48)], fill=0)
    # Inner white double-heart outline
    d.ellipse([26, 11, 45, 28], outline=255, width=2)
    d.ellipse([43, 11, 62, 28], outline=255, width=2)
    d.polygon([(27, 21), (61, 21), (44, 41)], outline=255, width=2)
    return _finalize(im)


def _art_flower() -> Image.Image:
    im, d = _blank()
    cx, cy = 44, 20
    for i in range(8):
        ang = math.radians(i * 45)
        px = cx + int(11 * math.cos(ang))
        py = cy + int(11 * math.sin(ang))
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=255, outline=0, width=2)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=0)
    # Stem & leaves
    d.line([(44, 30), (44, 49)], fill=0, width=3)
    d.ellipse([44, 35, 62, 43], fill=0)
    d.ellipse([26, 38, 44, 46], fill=0)
    return _finalize(im)


def _art_star() -> Image.Image:
    im, d = _blank()
    cx, cy = 44, 26
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        r = 22 if i % 2 == 0 else 9
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=0)
    pts2 = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        r = 14 if i % 2 == 0 else 6
        pts2.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts2, fill=255)
    return _finalize(im)


def _art_trophy() -> Image.Image:
    im, d = _blank()
    # Cup
    d.rectangle([28, 6, 60, 24], fill=0)
    d.pieslice([28, 12, 60, 34], 0, 180, fill=0)
    # Handles
    d.arc([16, 8, 32, 24], 90, 270, fill=0, width=3)
    d.arc([56, 8, 72, 24], 270, 90, fill=0, width=3)
    # Stem & base
    d.rectangle([40, 32, 48, 42], fill=0)
    d.rectangle([28, 42, 60, 48], fill=0)
    # Star on cup
    d.polygon([(44, 11), (46, 16), (51, 16), (47, 19), (48, 24), (44, 21), (40, 24), (41, 19), (37, 16), (42, 16)], fill=255)
    return _finalize(im)


def _art_ribbon() -> Image.Image:
    im, d = _blank()
    # Tails
    d.polygon([(34, 28), (44, 28), (38, 49), (33, 44), (27, 49)], fill=0)
    d.polygon([(44, 28), (54, 28), (61, 49), (55, 44), (50, 49)], fill=0)
    # Rosette
    cx, cy = 44, 19
    for i in range(12):
        ang = math.radians(i * 30)
        px = cx + int(13 * math.cos(ang))
        py = cy + int(13 * math.sin(ang))
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=0)
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=255, outline=0, width=2)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=0, width=2)
    return _finalize(im)


def _art_smiley() -> Image.Image:
    im, d = _blank()
    d.ellipse([21, 3, 67, 49], fill=255, outline=0, width=3)
    d.ellipse([33, 15, 39, 23], fill=0)
    d.ellipse([49, 15, 55, 23], fill=0)
    d.arc([30, 20, 58, 41], 15, 165, fill=0, width=3)
    return _finalize(im)


def _art_cat() -> Image.Image:
    im, d = _blank()
    # Ears
    d.polygon([(26, 20), (30, 5), (39, 14)], fill=0)
    d.polygon([(62, 20), (58, 5), (49, 14)], fill=0)
    # Head
    d.ellipse([24, 12, 64, 46], fill=255, outline=0, width=3)
    # Eyes
    d.ellipse([33, 22, 39, 28], fill=0)
    d.ellipse([49, 22, 55, 28], fill=0)
    # Nose & mouth
    d.polygon([(41, 30), (47, 30), (44, 34)], fill=0)
    d.arc([38, 31, 44, 38], 0, 180, fill=0, width=2)
    d.arc([44, 31, 50, 38], 0, 180, fill=0, width=2)
    # Whiskers
    for dy in (-3, 0, 3):
        d.line([(10, 30 + dy), (28, 31 + dy // 2)], fill=0, width=1)
        d.line([(60, 31 + dy // 2), (78, 30 + dy)], fill=0, width=1)
    return _finalize(im)


def _art_dog() -> Image.Image:
    im, d = _blank()
    # Floppy ears
    d.ellipse([16, 12, 32, 38], fill=0)
    d.ellipse([56, 12, 72, 38], fill=0)
    # Head
    d.ellipse([24, 8, 64, 46], fill=255, outline=0, width=3)
    # Eyes
    d.ellipse([33, 18, 39, 24], fill=0)
    d.ellipse([49, 18, 55, 24], fill=0)
    # Snout & nose
    d.ellipse([36, 26, 52, 36], fill=0)
    d.ellipse([41, 28, 47, 32], fill=255)
    # Tongue
    d.ellipse([41, 37, 47, 45], fill=0)
    return _finalize(im)


def _art_owl() -> Image.Image:
    im, d = _blank()
    # Body
    d.ellipse([24, 10, 64, 48], fill=0)
    # Ear tufts
    d.polygon([(26, 16), (24, 4), (36, 12)], fill=0)
    d.polygon([(62, 16), (64, 4), (52, 12)], fill=0)
    # Big eyes
    d.ellipse([29, 14, 43, 28], fill=255, outline=0, width=2)
    d.ellipse([45, 14, 59, 28], fill=255, outline=0, width=2)
    d.ellipse([34, 19, 39, 24], fill=0)
    d.ellipse([49, 19, 54, 24], fill=0)
    # Beak
    d.polygon([(41, 25), (47, 25), (44, 32)], fill=255)
    # Belly feathers
    for y in range(34, 45, 4):
        for x in range(34, 54, 6):
            d.arc([x, y, x + 5, y + 4], 0, 180, fill=255, width=1)
    return _finalize(im)


def _art_butterfly() -> Image.Image:
    im, d = _blank()
    # Upper wings
    d.ellipse([10, 6, 42, 30], fill=0)
    d.ellipse([46, 6, 78, 30], fill=0)
    # Lower wings
    d.ellipse([18, 24, 43, 46], fill=0)
    d.ellipse([45, 24, 70, 46], fill=0)
    # Wing spots
    d.ellipse([18, 12, 30, 22], fill=255)
    d.ellipse([58, 12, 70, 22], fill=255)
    d.ellipse([24, 30, 34, 38], fill=255)
    d.ellipse([54, 30, 64, 38], fill=255)
    # Body & antennae
    d.rectangle([42, 10, 46, 44], fill=0)
    d.line([(43, 10), (36, 3)], fill=0, width=2)
    d.line([(45, 10), (52, 3)], fill=0, width=2)
    return _finalize(im)


def _art_sun() -> Image.Image:
    im, d = _blank()
    cx, cy = 44, 26
    for i in range(12):
        ang = math.radians(i * 30)
        x1 = cx + int(14 * math.cos(ang))
        y1 = cy + int(14 * math.sin(ang))
        x2 = cx + int(23 * math.cos(ang))
        y2 = cy + int(23 * math.sin(ang))
        d.line([(x1, y1), (x2, y2)], fill=0, width=2)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=255, outline=0, width=3)
    d.ellipse([cx - 5, cy - 4, cx - 2, cy - 1], fill=0)
    d.ellipse([cx + 2, cy - 4, cx + 5, cy - 1], fill=0)
    d.arc([cx - 6, cy - 2, cx + 6, cy + 7], 15, 165, fill=0, width=2)
    return _finalize(im)


def _art_pine_tree() -> Image.Image:
    im, d = _blank()
    d.polygon([(44, 3), (30, 18), (58, 18)], fill=0)
    d.polygon([(44, 12), (24, 30), (64, 30)], fill=0)
    d.polygon([(44, 22), (18, 42), (70, 42)], fill=0)
    d.rectangle([40, 42, 48, 50], fill=0)
    # White ornaments
    for (x, y) in [(44, 13), (37, 24), (50, 25), (32, 36), (44, 34), (56, 37)]:
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=255)
    return _finalize(im)


def _art_snowman() -> Image.Image:
    im, d = _blank()
    # Hat
    d.rectangle([36, 2, 52, 10], fill=0)
    d.rectangle([30, 9, 58, 12], fill=0)
    # Head & body
    d.ellipse([34, 11, 54, 27], fill=255, outline=0, width=2)
    d.ellipse([28, 25, 60, 49], fill=255, outline=0, width=2)
    # Eyes, buttons
    d.ellipse([40, 16, 42, 18], fill=0)
    d.ellipse([46, 16, 48, 18], fill=0)
    d.polygon([(44, 19), (53, 21), (44, 22)], fill=0)
    for y in (31, 37, 43):
        d.ellipse([42, y, 46, y + 3], fill=0)
    # Stick arms
    d.line([(29, 32), (14, 22)], fill=0, width=2)
    d.line([(59, 32), (74, 22)], fill=0, width=2)
    return _finalize(im)


def _art_pumpkin() -> Image.Image:
    im, d = _blank()
    d.rectangle([41, 4, 47, 12], fill=0)
    d.ellipse([16, 10, 72, 48], fill=0)
    # Jack-o-lantern face
    d.polygon([(30, 18), (24, 27), (36, 27)], fill=255)
    d.polygon([(58, 18), (52, 27), (64, 27)], fill=255)
    d.polygon([(44, 26), (41, 31), (47, 31)], fill=255)
    d.polygon([(26, 34), (32, 40), (38, 36), (44, 41), (50, 36), (56, 40), (62, 34), (56, 43), (32, 43)], fill=255)
    return _finalize(im)


def _art_ghost() -> Image.Image:
    im, d = _blank()
    d.pieslice([24, 4, 64, 44], 180, 360, fill=255, outline=0, width=2)
    d.rectangle([24, 24, 64, 46], fill=255)
    d.line([(24, 24), (24, 46)], fill=0, width=2)
    d.line([(64, 24), (64, 46)], fill=0, width=2)
    # Wavy bottom
    d.polygon([(24, 46), (31, 40), (38, 47), (44, 40), (50, 47), (57, 40), (64, 46)], outline=0, fill=255)
    # Spooky eyes & mouth
    d.ellipse([33, 16, 40, 24], fill=0)
    d.ellipse([48, 16, 55, 24], fill=0)
    d.ellipse([40, 28, 48, 36], fill=0)
    return _finalize(im)


def _art_bell() -> Image.Image:
    im, d = _blank()
    d.ellipse([40, 3, 48, 10], outline=0, width=2)
    d.pieslice([24, 8, 64, 46], 180, 360, fill=0)
    d.polygon([(24, 27), (64, 27), (70, 42), (18, 42)], fill=0)
    d.ellipse([39, 41, 49, 50], fill=0)
    # Shine
    d.line([(32, 16), (27, 36)], fill=255, width=3)
    return _finalize(im)


def _art_gift() -> Image.Image:
    im, d = _blank()
    # Box
    d.rectangle([22, 16, 66, 48], fill=255, outline=0, width=3)
    # Lid
    d.rectangle([18, 12, 70, 20], fill=255, outline=0, width=2)
    # Ribbon
    d.rectangle([40, 12, 48, 48], fill=0)
    d.rectangle([22, 29, 66, 35], fill=0)
    # Bow loops
    d.ellipse([28, 3, 44, 14], outline=0, width=3)
    d.ellipse([44, 3, 60, 14], outline=0, width=3)
    return _finalize(im)


def _art_music() -> Image.Image:
    im, d = _blank()
    # Beamed eighth notes
    d.polygon([(26, 12), (62, 6), (62, 13), (26, 19)], fill=0)
    d.line([(27, 14), (27, 40)], fill=0, width=3)
    d.line([(61, 8), (61, 34)], fill=0, width=3)
    d.ellipse([16, 35, 30, 45], fill=0)
    d.ellipse([50, 29, 64, 39], fill=0)
    # Single small note
    d.line([(74, 18), (74, 38)], fill=0, width=2)
    d.ellipse([66, 34, 75, 41], fill=0)
    d.line([(74, 18), (80, 22)], fill=0, width=2)
    return _finalize(im)


def _art_computer() -> Image.Image:
    im, d = _blank()
    # Classic IBM PC / CRT monitor
    d.rectangle([20, 4, 68, 32], fill=255, outline=0, width=3)
    d.rectangle([26, 9, 62, 27], fill=0)
    # Prompt C:\> on screen
    d.line([(30, 14), (42, 14)], fill=255, width=2)
    d.line([(30, 19), (52, 19)], fill=255, width=2)
    # Desktop unit + floppy drives
    d.rectangle([14, 33, 74, 45], fill=255, outline=0, width=2)
    d.rectangle([46, 37, 68, 41], fill=0)
    d.rectangle([20, 38, 32, 41], fill=0)
    # Keyboard
    d.polygon([(12, 46), (76, 46), (80, 50), (8, 50)], fill=0)
    return _finalize(im)


def _art_floppy() -> Image.Image:
    im, d = _blank()
    # 5.25" / 3.5" retro diskette
    d.rectangle([20, 4, 68, 48], fill=0)
    # Label top
    d.rectangle([28, 6, 60, 24], fill=255)
    for y in (11, 16, 20):
        d.line([(32, y), (56, y)], fill=0, width=1)
    # Center spindle ring
    d.ellipse([36, 28, 52, 44], fill=255, outline=0, width=2)
    d.ellipse([41, 33, 47, 39], fill=0)
    # Write-protect notch
    d.rectangle([64, 12, 68, 19], fill=255)
    return _finalize(im)


def _art_telephone() -> Image.Image:
    im, d = _blank()
    # Handset
    d.arc([16, 4, 72, 26], 180, 360, fill=0, width=6)
    d.rectangle([14, 13, 28, 21], fill=0)
    d.rectangle([60, 13, 74, 21], fill=0)
    # Base
    d.polygon([(26, 22), (62, 22), (72, 46), (16, 46)], fill=0)
    # Rotary dial
    d.ellipse([34, 26, 54, 44], fill=255)
    d.ellipse([41, 32, 47, 38], fill=0)
    return _finalize(im)


def _art_house() -> Image.Image:
    im, d = _blank()
    # Roof
    d.polygon([(44, 4), (12, 26), (76, 26)], fill=0)
    # Chimney
    d.rectangle([58, 7, 66, 20], fill=0)
    # Walls
    d.rectangle([20, 26, 68, 48], fill=255, outline=0, width=3)
    # Door
    d.rectangle([38, 33, 50, 48], fill=0)
    # Windows
    d.rectangle([25, 31, 34, 40], outline=0, width=2)
    d.line([(29, 31), (29, 40)], fill=0, width=1)
    d.line([(25, 35), (34, 35)], fill=0, width=1)
    d.rectangle([54, 31, 63, 40], outline=0, width=2)
    d.line([(58, 31), (58, 40)], fill=0, width=1)
    d.line([(54, 35), (63, 35)], fill=0, width=1)
    return _finalize(im)


def _art_car() -> Image.Image:
    im, d = _blank()
    # Cabin
    d.polygon([(24, 24), (32, 10), (58, 10), (66, 24)], fill=0)
    # Windows
    d.polygon([(28, 22), (34, 13), (43, 13), (43, 22)], fill=255)
    d.polygon([(46, 22), (46, 13), (56, 13), (62, 22)], fill=255)
    # Lower body
    d.rectangle([10, 24, 78, 38], fill=0)
    # Wheels
    d.ellipse([18, 32, 34, 48], fill=255, outline=0, width=4)
    d.ellipse([54, 32, 70, 48], fill=255, outline=0, width=4)
    return _finalize(im)


def _art_sailboat() -> Image.Image:
    im, d = _blank()
    # Mast
    d.line([(44, 4), (44, 36)], fill=0, width=2)
    # Sails
    d.polygon([(42, 6), (42, 33), (20, 33)], fill=0)
    d.polygon([(47, 10), (47, 33), (66, 33)], fill=255, outline=0, width=2)
    # Hull
    d.polygon([(14, 36), (74, 36), (64, 45), (24, 45)], fill=0)
    # Waves
    for x in range(8, 76, 14):
        d.arc([x, 45, x + 14, 51], 180, 360, fill=0, width=2)
    return _finalize(im)


def _art_rocket() -> Image.Image:
    im, d = _blank()
    # Body
    d.polygon([(44, 3), (34, 18), (34, 38), (54, 38), (54, 18)], fill=0)
    # Porthole
    d.ellipse([39, 18, 49, 28], fill=255)
    # Fins
    d.polygon([(34, 28), (22, 42), (34, 38)], fill=0)
    d.polygon([(54, 28), (66, 42), (54, 38)], fill=0)
    # Flame
    d.polygon([(38, 39), (50, 39), (44, 50)], fill=0)
    return _finalize(im)


def _art_coffee() -> Image.Image:
    im, d = _blank()
    # Steam
    for cx in (32, 42, 52):
        d.arc([cx - 3, 4, cx + 3, 14], 90, 270, fill=0, width=2)
    # Cup
    d.rectangle([22, 16, 62, 42], fill=0)
    # Handle
    d.arc([56, 20, 72, 36], 270, 90, fill=0, width=3)
    # Saucer
    d.rectangle([16, 43, 68, 47], fill=0)
    # White stripe on cup
    d.rectangle([26, 24, 58, 30], fill=255)
    return _finalize(im)


def _art_grad_cap() -> Image.Image:
    im, d = _blank()
    # Mortarboard diamond
    d.polygon([(44, 8), (10, 22), (44, 34), (78, 22)], fill=0)
    # Cap skull
    d.polygon([(26, 28), (26, 40), (44, 46), (62, 40), (62, 28)], fill=0)
    # Tassel
    d.line([(72, 23), (72, 42)], fill=0, width=2)
    d.ellipse([69, 41, 75, 48], fill=0)
    return _finalize(im)


def _art_warning() -> Image.Image:
    im, d = _blank()
    d.polygon([(44, 4), (12, 48), (76, 48)], fill=255, outline=0, width=4)
    d.rectangle([41, 17, 47, 34], fill=0)
    d.ellipse([41, 38, 47, 44], fill=0)
    return _finalize(im)


_BUILTIN_SPECS: List[Tuple[str, str, str, Callable[[], Image.Image]]] = [
    ("cake", "Birthday Cake", "Celebrations", _art_cake),
    ("balloons", "Balloons", "Celebrations", _art_balloons),
    ("party_hat", "Party Hat", "Celebrations", _art_party_hat),
    ("cheers", "Champagne Cheers", "Celebrations", _art_cheers),
    ("gift", "Gift Box", "Celebrations", _art_gift),
    ("trophy", "Trophy", "Awards", _art_trophy),
    ("ribbon", "Award Ribbon", "Awards", _art_ribbon),
    ("star", "Classic Star", "Symbols", _art_star),
    ("heart", "Double Heart", "Symbols", _art_heart),
    ("smiley", "Happy Face", "Symbols", _art_smiley),
    ("music", "Music Notes", "Symbols", _art_music),
    ("warning", "Attention Sign", "Symbols", _art_warning),
    ("flower", "Daisy Flower", "Nature", _art_flower),
    ("sun", "Smiling Sun", "Nature", _art_sun),
    ("pine_tree", "Pine Tree", "Holidays", _art_pine_tree),
    ("snowman", "Snowman", "Holidays", _art_snowman),
    ("pumpkin", "Jack-o-Lantern", "Holidays", _art_pumpkin),
    ("ghost", "Friendly Ghost", "Holidays", _art_ghost),
    ("bell", "Holiday Bell", "Holidays", _art_bell),
    ("cat", "Classic Cat", "Animals", _art_cat),
    ("dog", "Happy Dog", "Animals", _art_dog),
    ("owl", "Wise Owl", "Animals", _art_owl),
    ("butterfly", "Butterfly", "Animals", _art_butterfly),
    ("computer", "IBM PC 1985", "Office & Tech", _art_computer),
    ("floppy", "Floppy Disk", "Office & Tech", _art_floppy),
    ("telephone", "Rotary Phone", "Office & Tech", _art_telephone),
    ("coffee", "Coffee Mug", "Office & Tech", _art_coffee),
    ("grad_cap", "Graduation Cap", "Office & Tech", _art_grad_cap),
    ("house", "Cozy House", "Travel & Home", _art_house),
    ("car", "Classic Car", "Travel & Home", _art_car),
    ("sailboat", "Sailboat", "Travel & Home", _art_sailboat),
    ("rocket", "Space Rocket", "Travel & Home", _art_rocket),
]


class ClipartLibrary:
    """Manages built-in 88x52 PrintMaster graphics, user graphics, and .SHP/.SDR imports."""

    def __init__(self, user_dir: Path = DEFAULT_USER_GRAPHICS_DIR) -> None:
        self.user_dir = Path(user_dir)
        self.user_dir.mkdir(parents=True, exist_ok=True)
        self.items: List[GraphicItem] = []
        self._by_id: Dict[str, GraphicItem] = {}
        self.reload()

    def reload(self) -> None:
        self.items.clear()
        self._by_id.clear()
        for gid, name, cat, fn in _BUILTIN_SPECS:
            item = GraphicItem(id=gid, name=name, category=cat, image=fn(), is_custom=False)
            self.items.append(item)
            self._by_id[gid] = item

        # Load custom PNGs saved in user_graphics/
        for png in sorted(self.user_dir.glob("*.png")):
            try:
                im = Image.open(png).convert("L")
                if im.size != (GRAPHIC_W, GRAPHIC_H):
                    im = im.resize((GRAPHIC_W, GRAPHIC_H), Image.Resampling.NEAREST)
                im = _finalize(im)
                gid = f"user_{png.stem}"
                item = GraphicItem(
                    id=gid,
                    name=png.stem.replace("_", " ").title(),
                    category="User Library",
                    image=im,
                    is_custom=True,
                    source_path=str(png),
                )
                self.items.append(item)
                self._by_id[gid] = item
            except Exception:
                continue

    def get(self, gid: str) -> Optional[GraphicItem]:
        return self._by_id.get(gid)

    def categories(self) -> List[str]:
        cats: List[str] = []
        for it in self.items:
            if it.category not in cats:
                cats.append(it.category)
        return cats

    def save_custom_graphic(self, name: str, image: Image.Image) -> GraphicItem:
        safe = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in name.strip().lower()).strip("_")
        if not safe:
            safe = "custom_graphic"
        out_path = self.user_dir / f"{safe}.png"
        clean = image.convert("L")
        if clean.size != (GRAPHIC_W, GRAPHIC_H):
            clean = clean.resize((GRAPHIC_W, GRAPHIC_H), Image.Resampling.NEAREST)
        clean = _finalize(clean)
        clean.save(out_path)
        self.reload()
        gid = f"user_{safe}"
        return self._by_id[gid]

    def import_image_file(self, path: Path, name: Optional[str] = None, dither: bool = True) -> GraphicItem:
        """Import any PNG/JPG/BMP image and convert it to authentic 88x52 monochrome."""
        src = Image.open(path).convert("L")
        # Fit preserving aspect ratio onto 88x52 white canvas
        src.thumbnail((GRAPHIC_W, GRAPHIC_H), Image.Resampling.LANCZOS)
        canvas = Image.new("L", (GRAPHIC_W, GRAPHIC_H), 255)
        ox = (GRAPHIC_W - src.width) // 2
        oy = (GRAPHIC_H - src.height) // 2
        canvas.paste(src, (ox, oy))
        if dither:
            mono = canvas.convert("1", dither=Image.Dither.FLOYDSTEINBERG).convert("L")
        else:
            mono = _finalize(canvas)
        title = name or path.stem
        return self.save_custom_graphic(title, mono)

    def import_shp_library(self, shp_path: Path) -> List[GraphicItem]:
        """Import classic Unison World PrintMaster .SHP (+ optional companion .SDR) graphic library."""
        shp_path = Path(shp_path)
        data = shp_path.read_bytes()
        sdr_path = shp_path.with_suffix(".SDR")
        if not sdr_path.exists():
            sdr_path = shp_path.with_suffix(".sdr")

        names: List[str] = []
        if sdr_path.exists():
            sdr = sdr_path.read_bytes()
            # Classic .SDR has 16-byte records (15-char ASCII name + 1 byte)
            for off in range(0, len(sdr) - 15, 16):
                raw_name = sdr[off : off + 15].split(b"\x00")[0].decode("ascii", errors="ignore").strip()
                if raw_name:
                    names.append(raw_name)

        imported: List[GraphicItem] = []
        pos = 0
        idx = 0
        # Auto-detect 8-byte per-graphic header (width_bytes=11, height=52) vs raw 572-byte records
        while pos + 572 <= len(data):
            w_bytes, h_px = 11, 52
            if pos + 580 <= len(data):
                hdr_w, hdr_h = struct.unpack_from("<HH", data, pos)
                if 1 <= hdr_w <= 32 and 8 <= hdr_h <= 128 and pos + 8 + hdr_w * hdr_h <= len(data):
                    w_bytes, h_px = hdr_w, hdr_h
                    pos += 8
            payload_len = w_bytes * h_px
            if pos + payload_len > len(data):
                break
            chunk = data[pos : pos + payload_len]
            pos += payload_len

            w_px = w_bytes * 8
            im = Image.new("L", (w_px, h_px), 255)
            pix = im.load()
            for y in range(h_px):
                row_off = y * w_bytes
                for bx in range(w_bytes):
                    byte = chunk[row_off + bx]
                    for bit in range(8):
                        if byte & (0x80 >> bit):
                            pix[bx * 8 + bit, y] = 0
            if (w_px, h_px) != (GRAPHIC_W, GRAPHIC_H):
                im = im.resize((GRAPHIC_W, GRAPHIC_H), Image.Resampling.NEAREST)
            gname = names[idx] if idx < len(names) else f"{shp_path.stem}_{idx + 1:02d}"
            imported.append(self.save_custom_graphic(gname, im))
            idx += 1

        return imported
