"""Authentic retro display palettes and Qt6 QSS stylesheets for PrintMaster-Linux."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_EXPORT_DIR = BASE_DIR / "exports"
DEFAULT_USER_GRAPHICS_DIR = BASE_DIR / "user_graphics"
SETTINGS_FILE = BASE_DIR / "settings.json"


@dataclass(frozen=True)
class RetroPalette:
    key: str
    name: str
    description: str
    bg: str           # Main screen background
    panel_bg: str     # Slightly elevated box/panel background
    fg: str           # Primary text & borders
    accent: str       # Highlight / title / secondary CGA color
    highlight_bg: str # Selected menu bar background
    highlight_fg: str # Selected menu bar foreground
    muted: str        # Secondary hint text
    border: str       # Retro double-line border color
    preview_ink: str  # Ink color in live preview (if tinted)
    preview_paper: str


PALETTES: Dict[str, RetroPalette] = {
    "cga": RetroPalette(
        key="cga",
        name="IBM CGA (Cyan / Magenta)",
        description="Classic 1985 IBM PC PrintMaster CGA Palette 1",
        bg="#000000",
        panel_bg="#080814",
        fg="#55FFFF",
        accent="#FF55FF",
        highlight_bg="#55FFFF",
        highlight_fg="#000000",
        muted="#AA55AA",
        border="#55FFFF",
        preview_ink="#000000",
        preview_paper="#FFFFFF",
    ),
    "amber": RetroPalette(
        key="amber",
        name="Amber Monochrome CRT",
        description="Warm 1980s Hercules / MDA Amber Phosphor",
        bg="#120A00",
        panel_bg="#1C1000",
        fg="#FFB000",
        accent="#FFD566",
        highlight_bg="#FFB000",
        highlight_fg="#120A00",
        muted="#996600",
        border="#FFB000",
        preview_ink="#1A0E00",
        preview_paper="#FFF6E0",
    ),
    "green": RetroPalette(
        key="green",
        name="Green Phosphor (IBM MDA)",
        description="Classic IBM 5151 Green Monochrome Display",
        bg="#001205",
        panel_bg="#001D09",
        fg="#33FF66",
        accent="#AAFFBB",
        highlight_bg="#33FF66",
        highlight_fg="#001205",
        muted="#1C8838",
        border="#33FF66",
        preview_ink="#001A08",
        preview_paper="#F2FFF5",
    ),
    "paper": RetroPalette(
        key="paper",
        name="High-Contrast Paper (B&W)",
        description="Crisp Black-on-White Desktop Publishing Mode",
        bg="#F4F2EA",
        panel_bg="#FFFFFF",
        fg="#111111",
        accent="#000088",
        highlight_bg="#111111",
        highlight_fg="#FFFFFF",
        muted="#555555",
        border="#111111",
        preview_ink="#000000",
        preview_paper="#FFFFFF",
    ),
}


@dataclass
class AppSettings:
    theme: str = "cga"
    paper_size: str = "Letter"  # "Letter" or "A4"
    dpi: int = 200
    dot_matrix_effect: bool = True
    tractor_holes: bool = True
    export_dir: str = str(DEFAULT_EXPORT_DIR)

    @classmethod
    def load(cls) -> "AppSettings":
        if SETTINGS_FILE.exists():
            try:
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                valid = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
                return cls(**valid)
            except Exception:
                pass
        return cls()

    def save(self) -> None:
        try:
            SETTINGS_FILE.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except Exception:
            pass


def build_stylesheet(palette: RetroPalette) -> str:
    """Generate a cohesive retro PrintMaster Qt6 QSS stylesheet."""
    return f"""
    QMainWindow, QWidget {{
        background-color: {palette.bg};
        color: {palette.fg};
        font-family: "DejaVu Sans Mono", "Liberation Mono", "Courier 10 Pitch", monospace;
        font-size: 13px;
    }}

    QFrame#RetroBox {{
        background-color: {palette.panel_bg};
        border: 3px double {palette.border};
        border-radius: 0px;
    }}

    QFrame#RetroHeader {{
        background-color: {palette.panel_bg};
        border-bottom: 2px solid {palette.border};
    }}

    QFrame#RetroStatusBar {{
        background-color: {palette.panel_bg};
        border-top: 2px solid {palette.border};
    }}

    QLabel#TitleBanner {{
        color: {palette.accent};
        font-size: 22px;
        font-weight: bold;
        letter-spacing: 3px;
    }}

    QLabel#SectionTitle {{
        color: {palette.accent};
        font-size: 15px;
        font-weight: bold;
        letter-spacing: 1px;
    }}

    QLabel#HintLabel {{
        color: {palette.muted};
        font-size: 12px;
    }}

    QPushButton {{
        background-color: {palette.panel_bg};
        color: {palette.fg};
        border: 2px solid {palette.border};
        padding: 7px 14px;
        font-weight: bold;
        text-align: center;
    }}

    QPushButton:hover {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
    }}

    QPushButton:pressed {{
        background-color: {palette.accent};
        color: {palette.bg};
    }}

    QPushButton:checked {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
        border: 2px solid {palette.accent};
    }}

    QPushButton#MenuButton {{
        text-align: left;
        padding: 11px 18px;
        font-size: 15px;
        border: 2px solid {palette.border};
    }}

    QPushButton#MenuButton:focus, QPushButton#MenuButton:hover {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
        border: 2px solid {palette.accent};
    }}

    QPushButton#ActionButton {{
        background-color: {palette.accent};
        color: {palette.bg};
        border: 2px solid {palette.fg};
        font-size: 14px;
        padding: 8px 16px;
    }}

    QPushButton#ActionButton:hover {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
    }}

    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox {{
        background-color: {palette.bg};
        color: {palette.fg};
        border: 2px solid {palette.border};
        padding: 5px 8px;
        selection-background-color: {palette.highlight_bg};
        selection-color: {palette.highlight_fg};
    }}

    QComboBox::drop-down {{
        border-left: 2px solid {palette.border};
        width: 24px;
    }}

    QComboBox QAbstractItemView {{
        background-color: {palette.panel_bg};
        color: {palette.fg};
        border: 2px solid {palette.border};
        selection-background-color: {palette.highlight_bg};
        selection-color: {palette.highlight_fg};
    }}

    QListWidget {{
        background-color: {palette.bg};
        color: {palette.fg};
        border: 2px solid {palette.border};
        outline: none;
    }}

    QListWidget::item {{
        padding: 6px 8px;
    }}

    QListWidget::item:selected {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
    }}

    QCheckBox, QRadioButton {{
        spacing: 8px;
        color: {palette.fg};
    }}

    QCheckBox::indicator, QRadioButton::indicator {{
        width: 16px;
        height: 16px;
        border: 2px solid {palette.border};
        background-color: {palette.bg};
    }}

    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
        background-color: {palette.accent};
    }}

    QTabWidget::pane {{
        border: 2px solid {palette.border};
        background-color: {palette.panel_bg};
    }}

    QTabBar::tab {{
        background-color: {palette.bg};
        color: {palette.fg};
        border: 2px solid {palette.border};
        padding: 6px 14px;
        margin-right: 2px;
        font-weight: bold;
    }}

    QTabBar::tab:selected {{
        background-color: {palette.highlight_bg};
        color: {palette.highlight_fg};
    }}

    QScrollArea {{
        border: 2px solid {palette.border};
        background-color: {palette.bg};
    }}

    QScrollBar:vertical, QScrollBar:horizontal {{
        background: {palette.bg};
        border: 1px solid {palette.border};
        width: 14px;
        height: 14px;
    }}

    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {palette.fg};
        min-height: 24px;
        min-width: 24px;
    }}

    QGroupBox {{
        border: 2px solid {palette.border};
        margin-top: 12px;
        padding-top: 10px;
        font-weight: bold;
        color: {palette.accent};
    }}

    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 6px;
    }}
    """
