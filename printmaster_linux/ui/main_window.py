"""Main Window for PrintMaster-Linux: Classic Splash, Main Menu (1-8), Setup, and Studio Router."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..core.clipart import ClipartLibrary
from ..core.theme import PALETTES, AppSettings, build_stylesheet
from .graphic_editor import GraphicEditorStudio
from .studios import (
    BannerStudio,
    CalendarStudio,
    GreetingCardStudio,
    SignStudio,
    StationeryStudio,
)
from .widgets import GraphicPickerDialog

ASCII_LOGO = r"""
 ██████╗ ██████╗ ██╗███╗   ██╗████████╗███╗   ███╗ █████╗ ███████╗████████╗███████╗██████╗
 ██╔══██╗██╔══██╗██║████╗  ██║╚══██╔══╝████╗ ████║██╔══██╗██╔════╝╚══██╔══╝██╔════╝██╔══██╗
 ██████╔╝██████╔╝██║██╔██╗ ██║   ██║   ██╔████╔██║███████║███████╗   ██║   █████╗  ██████╔╝
 ██╔═══╝ ██╔══██╗██║██║╚██╗██║   ██║   ██║╚██╔╝██║██╔══██║╚════██║   ██║   ██╔══╝  ██╔══██╗
 ██║     ██║  ██║██║██║ ╚████║   ██║   ██║ ╚═╝ ██║██║  ██║███████║   ██║   ███████╗██║  ██║
 ╚═╝     ╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝   ╚═╝   ╚═╝     ╚═╝╚═╝  ╚═╝╚══════╝   ╚═╝   ╚══════╝╚═╝  ╚═╝
""".strip("\n")


class SetupScreen(QWidget):
    """Retro PrintMaster Display & Output Setup screen."""

    def __init__(self, settings: AppSettings, on_changed, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.on_changed = on_changed

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        box = QFrame()
        box.setObjectName("RetroBox")
        box.setFixedWidth(560)
        v = QVBoxLayout(box)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(14)

        title = QLabel("PRINTMASTER SETUP — DISPLAY & OUTPUT")
        title.setObjectName("SectionTitle")
        v.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.theme_cb = QComboBox()
        for key, pal in PALETTES.items():
            self.theme_cb.addItem(pal.name, key)
        idx = self.theme_cb.findData(settings.theme)
        if idx >= 0:
            self.theme_cb.setCurrentIndex(idx)
        form.addRow("CRT Display Mode:", self.theme_cb)

        self.paper_cb = QComboBox()
        self.paper_cb.addItems(["Letter", "A4"])
        self.paper_cb.setCurrentText(settings.paper_size)
        form.addRow("Paper Size:", self.paper_cb)

        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(100, 300)
        self.dpi_spin.setSingleStep(50)
        self.dpi_spin.setValue(settings.dpi)
        self.dpi_spin.setSuffix(" DPI")
        form.addRow("Export Resolution:", self.dpi_spin)

        dir_row = QHBoxLayout()
        self.dir_ed = QLineEdit(settings.export_dir)
        b_dir = QPushButton("Browse...")
        b_dir.clicked.connect(self._browse_dir)
        dir_row.addWidget(self.dir_ed, 1)
        dir_row.addWidget(b_dir)
        form.addRow("Default Export Dir:", dir_row)

        v.addLayout(form)

        self.dot_chk = QCheckBox("Enable 9-Pin Dot-Matrix Printer Texture on Output")
        self.dot_chk.setChecked(settings.dot_matrix_effect)
        v.addWidget(self.dot_chk)

        self.tractor_chk = QCheckBox("Include Continuous-Feed Tractor Holes on Banners by Default")
        self.tractor_chk.setChecked(settings.tractor_holes)
        v.addWidget(self.tractor_chk)

        btn_apply = QPushButton("SAVE && APPLY SETTINGS")
        btn_apply.setObjectName("ActionButton")
        btn_apply.clicked.connect(self._apply)
        v.addWidget(btn_apply)

        outer.addWidget(box)

    def _browse_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose Default Export Directory", self.dir_ed.text())
        if d:
            self.dir_ed.setText(d)

    def _apply(self) -> None:
        self.settings.theme = self.theme_cb.currentData()
        self.settings.paper_size = self.paper_cb.currentText()
        self.settings.dpi = self.dpi_spin.value()
        self.settings.dot_matrix_effect = self.dot_chk.isChecked()
        self.settings.tractor_holes = self.tractor_chk.isChecked()
        self.settings.export_dir = self.dir_ed.text().strip() or self.settings.export_dir
        Path(self.settings.export_dir).mkdir(parents=True, exist_ok=True)
        self.settings.save()
        self.on_changed()


class MainWindow(QMainWindow):
    """PrintMaster-Linux main retro window (native Qt6 Wayland/X11)."""

    def __init__(self) -> None:
        super().__init__()
        self.settings = AppSettings.load()
        self.library = ClipartLibrary()

        self.setWindowTitle(f"PrintMaster-Linux v{__version__}  —  Retro Desktop Publishing")
        self.resize(1220, 820)
        self.setMinimumSize(980, 660)

        central = QWidget()
        self.setCentralWidget(central)
        main_v = QVBoxLayout(central)
        main_v.setContentsMargins(0, 0, 0, 0)
        main_v.setSpacing(0)

        # Top Retro Header Bar
        header = QFrame()
        header.setObjectName("RetroHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 8, 14, 8)

        self.btn_menu = QPushButton("◄ MAIN MENU [ESC]")
        self.btn_menu.clicked.connect(self.show_main_menu)
        hl.addWidget(self.btn_menu)

        self.header_title = QLabel("PRINTMASTER-LINUX  v2.0")
        self.header_title.setObjectName("TitleBanner")
        self.header_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hl.addWidget(self.header_title, 1)

        self.quick_theme_cb = QComboBox()
        for key, pal in PALETTES.items():
            self.quick_theme_cb.addItem(key.upper(), key)
        idx = self.quick_theme_cb.findData(self.settings.theme)
        if idx >= 0:
            self.quick_theme_cb.setCurrentIndex(idx)
        self.quick_theme_cb.currentIndexChanged.connect(self._on_quick_theme)
        hl.addWidget(QLabel("CRT:"))
        hl.addWidget(self.quick_theme_cb)
        main_v.addWidget(header)

        # Central Stacked Pages
        self.stack = QStackedWidget()
        main_v.addWidget(self.stack, 1)

        self.pages: Dict[str, QWidget] = {}
        self._build_splash_page()
        self._build_main_menu_page()
        self._build_studios()

        # Bottom Retro Status Bar
        status = QFrame()
        status.setObjectName("RetroStatusBar")
        sl = QHBoxLayout(status)
        sl.setContentsMargins(14, 5, 14, 5)
        self.status_lbl = QLabel("KEYS: [1-8] Select Module   [ESC] Main Menu   Output: PNG Images & PDF (Wayland Native)")
        self.status_lbl.setObjectName("HintLabel")
        sl.addWidget(self.status_lbl)
        main_v.addWidget(status)

        self.apply_theme()
        self.navigate("splash")

    def _build_splash_page(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)

        box = QFrame()
        box.setObjectName("RetroBox")
        bv = QVBoxLayout(box)
        bv.setContentsMargins(32, 28, 32, 28)
        bv.setSpacing(14)

        logo = QLabel(ASCII_LOGO)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("font-size: 11px; font-weight: bold;")
        bv.addWidget(logo)

        sub = QLabel("╔═══════════════════════════════════════════════════════════════╗\n"
                     "║   LINUX / WAYLAND RETRO EDITION  •  INSPIRED BY UNISON 1985   ║\n"
                     "║    GREETING CARDS • SIGNS • BANNERS • CALENDARS • GRAPHICS    ║\n"
                     "╚═══════════════════════════════════════════════════════════════╝")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bv.addWidget(sub)

        btn = QPushButton("►  PRESS [ENTER] OR CLICK TO START PRINTMASTER  ◄")
        btn.setObjectName("ActionButton")
        btn.clicked.connect(self.show_main_menu)
        bv.addWidget(btn, 0, Qt.AlignmentFlag.AlignCenter)

        v.addWidget(box)
        self.pages["splash"] = w
        self.stack.addWidget(w)

    def _build_main_menu_page(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setAlignment(Qt.AlignmentFlag.AlignCenter)

        box = QFrame()
        box.setObjectName("RetroBox")
        box.setFixedWidth(760)
        bv = QVBoxLayout(box)
        bv.setContentsMargins(30, 24, 30, 24)
        bv.setSpacing(10)

        t = QLabel("═══════════════════  MAIN MENU  ═══════════════════")
        t.setObjectName("SectionTitle")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bv.addWidget(t)

        entries = [
            ("1.  GREETING CARD      — Foldable 4-panel cards (Front + Inside)", "card"),
            ("2.  SIGN / POSTER      — Full-page posters, flyers && notices", "sign"),
            ("3.  STATIONERY         — Personalized letterhead && ruled paper", "stationery"),
            ("4.  BANNER             — Long continuous-feed PNG && tiled PDF", "banner"),
            ("5.  CALENDAR           — Monthly calendars with custom events", "calendar"),
            ("6.  GRAPHIC EDITOR     — 88x52 pixel art studio + .SHP import", "editor"),
            ("7.  GRAPHIC LIBRARY    — Browse && import clipart (.SHP / PNG)", "library"),
            ("8.  DISPLAY && SETUP   — CGA/Amber/Green CRT, Paper && DPI", "setup"),
        ]
        for label, key in entries:
            btn = QPushButton(label)
            btn.setObjectName("MenuButton")
            if key == "library":
                btn.clicked.connect(self._open_library_browser)
            else:
                btn.clicked.connect(lambda _, k=key: self.navigate(k))
            bv.addWidget(btn)

        footer = QLabel("Choose an item with keys [1]-[8] or click • Outputs crisp PNG & PDF")
        footer.setObjectName("HintLabel")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bv.addWidget(footer)

        v.addWidget(box)
        self.pages["menu"] = w
        self.stack.addWidget(w)

    def _build_studios(self) -> None:
        self.studios = {
            "card": GreetingCardStudio(self.library, self.settings),
            "sign": SignStudio(self.library, self.settings),
            "stationery": StationeryStudio(self.library, self.settings),
            "banner": BannerStudio(self.library, self.settings),
            "calendar": CalendarStudio(self.library, self.settings),
        }
        for key, st in self.studios.items():
            self.pages[key] = st
            self.stack.addWidget(st)

        self.editor = GraphicEditorStudio(self.library)
        self.pages["editor"] = self.editor
        self.stack.addWidget(self.editor)

        self.setup_page = SetupScreen(self.settings, self._on_settings_updated)
        self.pages["setup"] = self.setup_page
        self.stack.addWidget(self.setup_page)

    def apply_theme(self) -> None:
        pal = PALETTES.get(self.settings.theme, PALETTES["cga"])
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(pal))

    def _on_quick_theme(self) -> None:
        key = self.quick_theme_cb.currentData()
        if key and key != self.settings.theme:
            self.settings.theme = key
            self.settings.save()
            self.apply_theme()

    def _on_settings_updated(self) -> None:
        idx = self.quick_theme_cb.findData(self.settings.theme)
        if idx >= 0:
            self.quick_theme_cb.blockSignals(True)
            self.quick_theme_cb.setCurrentIndex(idx)
            self.quick_theme_cb.blockSignals(False)
        self.apply_theme()
        for st in self.studios.values():
            st.refresh_preview()
        self.status_lbl.setText(
            f"SETTINGS SAVED — Theme: {self.settings.theme.upper()} | Paper: {self.settings.paper_size} | {self.settings.dpi} DPI"
        )

    def _open_library_browser(self) -> None:
        dlg = GraphicPickerDialog(self.library, allow_none=False, parent=self)
        dlg.exec()

    def show_main_menu(self) -> None:
        self.navigate("menu")

    def navigate(self, key: str) -> None:
        if key not in self.pages:
            return
        self.stack.setCurrentWidget(self.pages[key])
        self.btn_menu.setVisible(key not in ("splash", "menu"))
        titles = {
            "splash": "PRINTMASTER-LINUX  v2.0",
            "menu": "PRINTMASTER-LINUX  —  MAIN MENU",
            "card": "PRINTMASTER  —  GREETING CARD",
            "sign": "PRINTMASTER  —  SIGN / POSTER",
            "stationery": "PRINTMASTER  —  STATIONERY",
            "banner": "PRINTMASTER  —  BANNER",
            "calendar": "PRINTMASTER  —  CALENDAR",
            "editor": "PRINTMASTER  —  GRAPHIC EDITOR",
            "setup": "PRINTMASTER  —  SETUP",
        }
        self.header_title.setText(titles.get(key, "PRINTMASTER-LINUX"))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        cur = self.stack.currentWidget()
        if cur is self.pages["splash"]:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                self.show_main_menu()
                return
        elif cur is self.pages["menu"]:
            keymap = {
                Qt.Key.Key_1: "card",
                Qt.Key.Key_2: "sign",
                Qt.Key.Key_3: "stationery",
                Qt.Key.Key_4: "banner",
                Qt.Key.Key_5: "calendar",
                Qt.Key.Key_6: "editor",
                Qt.Key.Key_8: "setup",
            }
            if event.key() == Qt.Key.Key_7:
                self._open_library_browser()
                return
            if event.key() in keymap:
                self.navigate(keymap[event.key()])
                return
        elif event.key() == Qt.Key.Key_Escape:
            self.show_main_menu()
            return
        super().keyPressEvent(event)
