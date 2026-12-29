"""The 5 classic PrintMaster document studios: Sign, Greeting Card, Banner, Calendar, Stationery."""

from __future__ import annotations

import calendar
from pathlib import Path
from typing import Callable, Optional

from PIL import Image
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..core.borders import BORDER_NAMES
from ..core.clipart import ClipartLibrary
from ..core.exporter import (
    export_banner_single_wide_pdf,
    export_banner_tiled_pdf,
    export_pdf_single_page,
    export_png,
)
from ..core.fonts import CLASSIC_FONTS, TEXT_ALIGNMENTS, TEXT_STYLES
from ..core.renderer import (
    BannerConfig,
    CalendarConfig,
    GreetingCardConfig,
    SignConfig,
    StationeryConfig,
    render_banner,
    render_calendar,
    render_greeting_card,
    render_sign,
    render_stationery,
)
from ..core.theme import AppSettings
from .widgets import GraphicPickerDialog, RetroPreviewCanvas


def _font_names() -> list[str]:
    return [f.name for f in CLASSIC_FONTS]


class _BaseStudio(QWidget):
    """Shared two-column layout: left retro controls panel + right live Print Preview."""

    def __init__(
        self,
        title: str,
        library: ClipartLibrary,
        settings: AppSettings,
        banner_mode: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.library = library
        self.settings = settings
        self._last_image: Optional[Image.Image] = None

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self.refresh_preview)

        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # Left scrollable retro box
        left_frame = QFrame()
        left_frame.setObjectName("RetroBox")
        left_frame.setFixedWidth(340)
        left_outer = QVBoxLayout(left_frame)
        left_outer.setContentsMargins(8, 8, 8, 8)

        hdr = QLabel(title)
        hdr.setObjectName("SectionTitle")
        left_outer.addWidget(hdr)

        ctrl_scroll = QScrollArea()
        ctrl_scroll.setWidgetResizable(True)
        ctrl_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.ctrl_widget = QWidget()
        self.ctrl_layout = QVBoxLayout(self.ctrl_widget)
        self.ctrl_layout.setContentsMargins(2, 4, 6, 4)
        self.ctrl_layout.setSpacing(8)
        ctrl_scroll.setWidget(self.ctrl_widget)
        left_outer.addWidget(ctrl_scroll, 1)

        # Export action footer
        self.export_bar = QVBoxLayout()
        self.export_bar.setSpacing(6)
        left_outer.addLayout(self.export_bar)

        root.addWidget(left_frame)

        # Right preview box
        right_frame = QFrame()
        right_frame.setObjectName("RetroBox")
        rv = QVBoxLayout(right_frame)
        rv.setContentsMargins(10, 10, 10, 10)
        self.preview = RetroPreviewCanvas(banner_mode=banner_mode)
        rv.addWidget(self.preview, 1)
        root.addWidget(right_frame, 1)

    def schedule_preview(self) -> None:
        self._timer.start()

    def _get_graphic(self, gid: Optional[str]) -> Optional[Image.Image]:
        if not gid:
            return None
        item = self.library.get(gid)
        return item.image if item else None

    def _graphic_label(self, gid: Optional[str]) -> str:
        if not gid:
            return "None"
        item = self.library.get(gid)
        return item.name if item else "None"

    def _pick_graphic(self, current_id: Optional[str], on_selected: Callable[[Optional[str]], None]) -> None:
        dlg = GraphicPickerDialog(self.library, current_id=current_id, allow_none=True, parent=self)
        if dlg.exec():
            on_selected(dlg.selected_id)
            self.schedule_preview()

    def render_preview_image(self) -> Image.Image:
        raise NotImplementedError

    def render_export_image(self) -> Image.Image:
        return self.render_preview_image()

    def refresh_preview(self) -> None:
        img = self.render_preview_image()
        self._last_image = img
        self.preview.set_image(img)

    def _default_path(self, default_name: str) -> str:
        out_dir = Path(self.settings.export_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir / default_name)

    def export_as_png(self, default_name: str = "printmaster_output.png") -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export PNG Image", self._default_path(default_name), "PNG Image (*.png)")
        if not fn:
            return
        img = self.render_export_image()
        export_png(img, Path(fn))
        QMessageBox.information(self, "PNG Exported", f"Saved image ({img.width} x {img.height} px):\n{fn}")

    def export_as_pdf(self, default_name: str = "printmaster_output.pdf", is_landscape: bool = False) -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export PDF Document", self._default_path(default_name), "PDF Document (*.pdf)")
        if not fn:
            return
        img = self.render_export_image()
        export_pdf_single_page(img, Path(fn), paper_size=self.settings.paper_size, is_landscape=is_landscape)
        QMessageBox.information(self, "PDF Exported", f"Saved PDF ({self.settings.paper_size}):\n{fn}")


# ---------------------------------------------------------------------------
# 1. SIGN / POSTER STUDIO
# ---------------------------------------------------------------------------
class SignStudio(_BaseStudio):
    def __init__(self, library: ClipartLibrary, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__("SIGN / POSTER STUDIO", library, settings, parent=parent)
        self.cfg = SignConfig()

        form = QFormLayout()
        self.border_cb = QComboBox()
        self.border_cb.addItems(BORDER_NAMES)
        self.border_cb.setCurrentText(self.cfg.border)
        self.border_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Border:", self.border_cb)

        self.layout_cb = QComboBox()
        self.layout_cb.addItems(["Large Center", "Medium Top", "Small Top", "Staggered", "Tiled", "None"])
        self.layout_cb.setCurrentText(self.cfg.graphic_layout)
        self.layout_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Layout:", self.layout_cb)

        self.btn_graphic = QPushButton(self._graphic_label(self.cfg.graphic_id))
        self.btn_graphic.clicked.connect(self._choose_graphic)
        form.addRow("Graphic:", self.btn_graphic)

        self.font_cb = QComboBox()
        self.font_cb.addItems(_font_names())
        self.font_cb.setCurrentText(self.cfg.font_name)
        self.font_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Font:", self.font_cb)

        self.style_cb = QComboBox()
        self.style_cb.addItems(TEXT_STYLES)
        self.style_cb.setCurrentText(self.cfg.text_style)
        self.style_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Style:", self.style_cb)

        self.align_cb = QComboBox()
        self.align_cb.addItems(TEXT_ALIGNMENTS)
        self.align_cb.setCurrentText(self.cfg.align)
        self.align_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Align:", self.align_cb)
        self.ctrl_layout.addLayout(form)

        self.ctrl_layout.addWidget(QLabel("Top Headline Lines:"))
        self.title_edit = QPlainTextEdit("\n".join(self.cfg.title_lines))
        self.title_edit.setFixedHeight(76)
        self.title_edit.textChanged.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.title_edit)

        self.ctrl_layout.addWidget(QLabel("Bottom Caption Lines:"))
        self.bottom_edit = QPlainTextEdit("\n".join(self.cfg.bottom_lines))
        self.bottom_edit.setFixedHeight(70)
        self.bottom_edit.textChanged.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.bottom_edit)
        self.ctrl_layout.addStretch(1)

        btn_png = QPushButton("EXPORT SIGN AS PNG")
        btn_png.setObjectName("ActionButton")
        btn_png.clicked.connect(lambda: self.export_as_png("sign_poster.png"))
        btn_pdf = QPushButton("EXPORT SIGN AS PDF")
        btn_pdf.clicked.connect(lambda: self.export_as_pdf("sign_poster.pdf"))
        self.export_bar.addWidget(btn_png)
        self.export_bar.addWidget(btn_pdf)

        self.refresh_preview()

    def _choose_graphic(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.graphic_id = gid
            self.btn_graphic.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.graphic_id, _set)

    def _sync_cfg(self) -> SignConfig:
        self.cfg.border = self.border_cb.currentText()
        self.cfg.graphic_layout = self.layout_cb.currentText()
        self.cfg.font_name = self.font_cb.currentText()
        self.cfg.text_style = self.style_cb.currentText()
        self.cfg.align = self.align_cb.currentText()
        self.cfg.title_lines = self.title_edit.toPlainText().splitlines()
        self.cfg.bottom_lines = self.bottom_edit.toPlainText().splitlines()
        return self.cfg

    def render_preview_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_sign(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=110, dot_matrix=self.settings.dot_matrix_effect)

    def render_export_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_sign(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=self.settings.dpi, dot_matrix=self.settings.dot_matrix_effect)


# ---------------------------------------------------------------------------
# 2. GREETING CARD STUDIO
# ---------------------------------------------------------------------------
class GreetingCardStudio(_BaseStudio):
    def __init__(self, library: ClipartLibrary, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__("GREETING CARD STUDIO", library, settings, parent=parent)
        self.cfg = GreetingCardConfig()

        self.mode_cb = QComboBox()
        self.mode_cb.addItems(["Side-by-Side Preview", "Quarter-Fold Print Sheet"])
        self.mode_cb.currentTextChanged.connect(self.schedule_preview)
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("View:"))
        mode_row.addWidget(self.mode_cb, 1)
        self.ctrl_layout.addLayout(mode_row)

        tabs = QTabWidget()

        # Front Tab
        front_w = QWidget()
        fv = QVBoxLayout(front_w)
        ff = QFormLayout()
        self.f_border = QComboBox()
        self.f_border.addItems(BORDER_NAMES)
        self.f_border.setCurrentText(self.cfg.front_border)
        self.f_border.currentTextChanged.connect(self.schedule_preview)
        ff.addRow("Border:", self.f_border)

        self.f_btn_g = QPushButton(self._graphic_label(self.cfg.front_graphic_id))
        self.f_btn_g.clicked.connect(self._choose_front_graphic)
        ff.addRow("Graphic:", self.f_btn_g)

        self.f_font = QComboBox()
        self.f_font.addItems(_font_names())
        self.f_font.setCurrentText(self.cfg.front_font)
        self.f_font.currentTextChanged.connect(self.schedule_preview)
        ff.addRow("Font:", self.f_font)

        self.f_style = QComboBox()
        self.f_style.addItems(TEXT_STYLES)
        self.f_style.setCurrentText(self.cfg.front_style)
        self.f_style.currentTextChanged.connect(self.schedule_preview)
        ff.addRow("Style:", self.f_style)
        fv.addLayout(ff)

        fv.addWidget(QLabel("Front Cover Text:"))
        self.f_text = QPlainTextEdit("\n".join(self.cfg.front_lines))
        self.f_text.setFixedHeight(80)
        self.f_text.textChanged.connect(self.schedule_preview)
        fv.addWidget(self.f_text)
        tabs.addTab(front_w, "1. FRONT")

        # Inside Tab
        inside_w = QWidget()
        iv = QVBoxLayout(inside_w)
        inf = QFormLayout()
        self.i_border = QComboBox()
        self.i_border.addItems(BORDER_NAMES)
        self.i_border.setCurrentText(self.cfg.inside_border)
        self.i_border.currentTextChanged.connect(self.schedule_preview)
        inf.addRow("Border:", self.i_border)

        self.i_btn_g = QPushButton(self._graphic_label(self.cfg.inside_graphic_id))
        self.i_btn_g.clicked.connect(self._choose_inside_graphic)
        inf.addRow("Graphic:", self.i_btn_g)

        self.i_font = QComboBox()
        self.i_font.addItems(_font_names())
        self.i_font.setCurrentText(self.cfg.inside_font)
        self.i_font.currentTextChanged.connect(self.schedule_preview)
        inf.addRow("Font:", self.i_font)

        self.i_style = QComboBox()
        self.i_style.addItems(TEXT_STYLES)
        self.i_style.setCurrentText(self.cfg.inside_style)
        self.i_style.currentTextChanged.connect(self.schedule_preview)
        inf.addRow("Style:", self.i_style)
        iv.addLayout(inf)

        iv.addWidget(QLabel("Inside Message:"))
        self.i_text = QPlainTextEdit("\n".join(self.cfg.inside_lines))
        self.i_text.setFixedHeight(80)
        self.i_text.textChanged.connect(self.schedule_preview)
        iv.addWidget(self.i_text)
        tabs.addTab(inside_w, "2. INSIDE")

        self.ctrl_layout.addWidget(tabs)

        self.fold_chk = QCheckBox("Show dashed fold guides")
        self.fold_chk.setChecked(self.cfg.show_fold_lines)
        self.fold_chk.toggled.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.fold_chk)
        self.ctrl_layout.addStretch(1)

        btn_png = QPushButton("EXPORT CARD AS PNG")
        btn_png.setObjectName("ActionButton")
        btn_png.clicked.connect(lambda: self.export_as_png("greeting_card.png"))
        btn_pdf = QPushButton("EXPORT FOLDABLE SHEET PDF")
        btn_pdf.clicked.connect(self._export_foldable_pdf)
        self.export_bar.addWidget(btn_png)
        self.export_bar.addWidget(btn_pdf)

        self.refresh_preview()

    def _choose_front_graphic(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.front_graphic_id = gid
            self.f_btn_g.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.front_graphic_id, _set)

    def _choose_inside_graphic(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.inside_graphic_id = gid
            self.i_btn_g.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.inside_graphic_id, _set)

    def _sync_cfg(self) -> GreetingCardConfig:
        self.cfg.front_border = self.f_border.currentText()
        self.cfg.front_font = self.f_font.currentText()
        self.cfg.front_style = self.f_style.currentText()
        self.cfg.front_lines = self.f_text.toPlainText().splitlines()
        self.cfg.inside_border = self.i_border.currentText()
        self.cfg.inside_font = self.i_font.currentText()
        self.cfg.inside_style = self.i_style.currentText()
        self.cfg.inside_lines = self.i_text.toPlainText().splitlines()
        self.cfg.show_fold_lines = self.fold_chk.isChecked()
        return self.cfg

    def _view_mode(self) -> str:
        return "foldable" if self.mode_cb.currentIndex() == 1 else "preview"

    def render_preview_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_greeting_card(
            cfg,
            self._get_graphic(cfg.front_graphic_id),
            self._get_graphic(cfg.inside_graphic_id),
            mode=self._view_mode(),
            paper_size=self.settings.paper_size,
            dpi=110,
            dot_matrix=self.settings.dot_matrix_effect,
        )

    def render_export_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_greeting_card(
            cfg,
            self._get_graphic(cfg.front_graphic_id),
            self._get_graphic(cfg.inside_graphic_id),
            mode=self._view_mode(),
            paper_size=self.settings.paper_size,
            dpi=self.settings.dpi,
            dot_matrix=self.settings.dot_matrix_effect,
        )

    def _export_foldable_pdf(self) -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export Foldable Card PDF", self._default_path("greeting_card_foldable.pdf"), "PDF Document (*.pdf)")
        if not fn:
            return
        cfg = self._sync_cfg()
        sheet = render_greeting_card(
            cfg,
            self._get_graphic(cfg.front_graphic_id),
            self._get_graphic(cfg.inside_graphic_id),
            mode="foldable",
            paper_size=self.settings.paper_size,
            dpi=self.settings.dpi,
            dot_matrix=self.settings.dot_matrix_effect,
        )
        export_pdf_single_page(sheet, Path(fn), paper_size=self.settings.paper_size)
        QMessageBox.information(self, "PDF Exported", f"Saved quarter-fold Greeting Card PDF:\n{fn}")


# ---------------------------------------------------------------------------
# 3. BANNER STUDIO (Long Panoramic PNG + Tiled / Wide PDF!)
# ---------------------------------------------------------------------------
class BannerStudio(_BaseStudio):
    def __init__(self, library: ClipartLibrary, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__("CONTINUOUS BANNER STUDIO", library, settings, banner_mode=True, parent=parent)
        self.cfg = BannerConfig(tractor_holes=settings.tractor_holes)

        form = QFormLayout()
        self.line1_ed = QLineEdit(self.cfg.line1)
        self.line1_ed.textChanged.connect(self.schedule_preview)
        form.addRow("Line 1:", self.line1_ed)

        self.line2_ed = QLineEdit(self.cfg.line2)
        self.line2_ed.setPlaceholderText("(optional 2nd line)")
        self.line2_ed.textChanged.connect(self.schedule_preview)
        form.addRow("Line 2:", self.line2_ed)

        self.font_cb = QComboBox()
        self.font_cb.addItems(_font_names())
        self.font_cb.setCurrentText(self.cfg.font_name)
        self.font_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Font:", self.font_cb)

        self.style_cb = QComboBox()
        self.style_cb.addItems(TEXT_STYLES)
        self.style_cb.setCurrentText(self.cfg.text_style)
        self.style_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Style:", self.style_cb)

        self.btn_left_g = QPushButton(self._graphic_label(self.cfg.left_graphic_id))
        self.btn_left_g.clicked.connect(self._choose_left_g)
        form.addRow("Left Art:", self.btn_left_g)

        self.btn_right_g = QPushButton(self._graphic_label(self.cfg.right_graphic_id))
        self.btn_right_g.clicked.connect(self._choose_right_g)
        form.addRow("Right Art:", self.btn_right_g)

        self.height_spin = QSpinBox()
        self.height_spin.setRange(400, 2000)
        self.height_spin.setSingleStep(100)
        self.height_spin.setValue(self.cfg.height_px)
        self.height_spin.setSuffix(" px")
        self.height_spin.valueChanged.connect(self.schedule_preview)
        form.addRow("Export Ht:", self.height_spin)
        self.ctrl_layout.addLayout(form)

        self.stripes_chk = QCheckBox("Top && Bottom Banner Stripes")
        self.stripes_chk.setChecked(self.cfg.border_stripes)
        self.stripes_chk.toggled.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.stripes_chk)

        self.tractor_chk = QCheckBox("Tractor-Feed Sprocket Holes")
        self.tractor_chk.setChecked(self.cfg.tractor_holes)
        self.tractor_chk.toggled.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.tractor_chk)

        hint = QLabel("Tip: Long banners scroll horizontally in preview and export as full-width panoramic PNG or multi-page tiled PDF!")
        hint.setWordWrap(True)
        hint.setObjectName("HintLabel")
        self.ctrl_layout.addWidget(hint)
        self.ctrl_layout.addStretch(1)

        btn_png = QPushButton("EXPORT LONG BANNER PNG")
        btn_png.setObjectName("ActionButton")
        btn_png.clicked.connect(lambda: self.export_as_png("printmaster_banner.png"))
        btn_tiled = QPushButton("EXPORT TILED MULTI-PAGE PDF")
        btn_tiled.clicked.connect(self._export_tiled_pdf)
        btn_wide = QPushButton("EXPORT SINGLE WIDE PDF")
        btn_wide.clicked.connect(self._export_wide_pdf)
        self.export_bar.addWidget(btn_png)
        self.export_bar.addWidget(btn_tiled)
        self.export_bar.addWidget(btn_wide)

        self.refresh_preview()

    def _choose_left_g(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.left_graphic_id = gid
            self.btn_left_g.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.left_graphic_id, _set)

    def _choose_right_g(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.right_graphic_id = gid
            self.btn_right_g.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.right_graphic_id, _set)

    def _sync_cfg(self) -> BannerConfig:
        self.cfg.line1 = self.line1_ed.text()
        self.cfg.line2 = self.line2_ed.text()
        self.cfg.font_name = self.font_cb.currentText()
        self.cfg.text_style = self.style_cb.currentText()
        self.cfg.border_stripes = self.stripes_chk.isChecked()
        self.cfg.tractor_holes = self.tractor_chk.isChecked()
        self.cfg.height_px = self.height_spin.value()
        return self.cfg

    def render_preview_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        preview_cfg = BannerConfig(
            line1=cfg.line1,
            line2=cfg.line2,
            font_name=cfg.font_name,
            text_style=cfg.text_style,
            left_graphic_id=cfg.left_graphic_id,
            right_graphic_id=cfg.right_graphic_id,
            border_stripes=cfg.border_stripes,
            tractor_holes=cfg.tractor_holes,
            height_px=min(520, cfg.height_px),
        )
        return render_banner(
            preview_cfg,
            self._get_graphic(cfg.left_graphic_id),
            self._get_graphic(cfg.right_graphic_id),
            dot_matrix=self.settings.dot_matrix_effect,
        )

    def render_export_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_banner(
            cfg,
            self._get_graphic(cfg.left_graphic_id),
            self._get_graphic(cfg.right_graphic_id),
            dot_matrix=self.settings.dot_matrix_effect,
        )

    def _export_tiled_pdf(self) -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export Tiled Banner PDF", self._default_path("banner_tiled.pdf"), "PDF Document (*.pdf)")
        if not fn:
            return
        img = self.render_export_image()
        out, pages = export_banner_tiled_pdf(img, Path(fn), paper_size=self.settings.paper_size)
        QMessageBox.information(self, "Tiled PDF Exported", f"Saved {pages}-page tiled banner PDF:\n{out}")

    def _export_wide_pdf(self) -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export Single Wide Banner PDF", self._default_path("banner_panoramic.pdf"), "PDF Document (*.pdf)")
        if not fn:
            return
        img = self.render_export_image()
        out = export_banner_single_wide_pdf(img, Path(fn))
        QMessageBox.information(self, "Wide PDF Exported", f"Saved panoramic single-page banner PDF:\n{out}")


# ---------------------------------------------------------------------------
# 4. CALENDAR STUDIO
# ---------------------------------------------------------------------------
class CalendarStudio(_BaseStudio):
    def __init__(self, library: ClipartLibrary, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__("MONTHLY CALENDAR STUDIO", library, settings, parent=parent)
        self.cfg = CalendarConfig()

        form = QFormLayout()
        self.year_spin = QSpinBox()
        self.year_spin.setRange(1980, 2100)
        self.year_spin.setValue(self.cfg.year)
        self.year_spin.valueChanged.connect(self.schedule_preview)
        form.addRow("Year:", self.year_spin)

        self.month_cb = QComboBox()
        self.month_cb.addItems([calendar.month_name[m] for m in range(1, 13)])
        self.month_cb.setCurrentIndex(self.cfg.month - 1)
        self.month_cb.currentIndexChanged.connect(self.schedule_preview)
        form.addRow("Month:", self.month_cb)

        self.title_ed = QLineEdit()
        self.title_ed.setPlaceholderText("(default: MONTH YEAR)")
        self.title_ed.textChanged.connect(self.schedule_preview)
        form.addRow("Title:", self.title_ed)

        self.border_cb = QComboBox()
        self.border_cb.addItems(BORDER_NAMES)
        self.border_cb.setCurrentText(self.cfg.border)
        self.border_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Border:", self.border_cb)

        self.btn_graphic = QPushButton(self._graphic_label(self.cfg.graphic_id))
        self.btn_graphic.clicked.connect(self._choose_graphic)
        form.addRow("Graphic:", self.btn_graphic)

        self.font_cb = QComboBox()
        self.font_cb.addItems(_font_names())
        self.font_cb.setCurrentText(self.cfg.font_name)
        self.font_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Font:", self.font_cb)

        self.style_cb = QComboBox()
        self.style_cb.addItems(TEXT_STYLES)
        self.style_cb.setCurrentText(self.cfg.text_style)
        self.style_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Style:", self.style_cb)
        self.ctrl_layout.addLayout(form)

        # Day notes editor
        self.ctrl_layout.addWidget(QLabel("Day Events (format: DAY: Note):"))
        self.notes_edit = QPlainTextEdit("25: Christmas Day\n31: New Year Eve")
        self.notes_edit.setFixedHeight(110)
        self.notes_edit.textChanged.connect(self.schedule_preview)
        self.ctrl_layout.addWidget(self.notes_edit)
        self.ctrl_layout.addStretch(1)

        btn_png = QPushButton("EXPORT CALENDAR AS PNG")
        btn_png.setObjectName("ActionButton")
        btn_png.clicked.connect(lambda: self.export_as_png("calendar.png"))
        btn_pdf = QPushButton("EXPORT CALENDAR AS PDF")
        btn_pdf.clicked.connect(lambda: self.export_as_pdf("calendar.pdf", is_landscape=True))
        self.export_bar.addWidget(btn_png)
        self.export_bar.addWidget(btn_pdf)

        self.refresh_preview()

    def _choose_graphic(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.graphic_id = gid
            self.btn_graphic.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.graphic_id, _set)

    def _sync_cfg(self) -> CalendarConfig:
        self.cfg.year = self.year_spin.value()
        self.cfg.month = self.month_cb.currentIndex() + 1
        self.cfg.title_override = self.title_ed.text()
        self.cfg.border = self.border_cb.currentText()
        self.cfg.font_name = self.font_cb.currentText()
        self.cfg.text_style = self.style_cb.currentText()
        notes = {}
        for line in self.notes_edit.toPlainText().splitlines():
            if ":" in line:
                left, right = line.split(":", 1)
                try:
                    day = int(left.strip())
                    if 1 <= day <= 31:
                        notes[day] = right.strip()
                except ValueError:
                    continue
        self.cfg.notes = notes
        return self.cfg

    def render_preview_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_calendar(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=110, dot_matrix=self.settings.dot_matrix_effect)

    def render_export_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_calendar(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=self.settings.dpi, dot_matrix=self.settings.dot_matrix_effect)


# ---------------------------------------------------------------------------
# 5. STATIONERY / LETTERHEAD STUDIO
# ---------------------------------------------------------------------------
class StationeryStudio(_BaseStudio):
    def __init__(self, library: ClipartLibrary, settings: AppSettings, parent: Optional[QWidget] = None) -> None:
        super().__init__("STATIONERY / LETTERHEAD", library, settings, parent=parent)
        self.cfg = StationeryConfig()

        form = QFormLayout()
        self.title_ed = QLineEdit(self.cfg.header_title)
        self.title_ed.textChanged.connect(self.schedule_preview)
        form.addRow("Header:", self.title_ed)

        self.sub_ed = QLineEdit(self.cfg.header_subtitle)
        self.sub_ed.textChanged.connect(self.schedule_preview)
        form.addRow("Subtitle:", self.sub_ed)

        self.border_cb = QComboBox()
        self.border_cb.addItems(BORDER_NAMES)
        self.border_cb.setCurrentText(self.cfg.border)
        self.border_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Border:", self.border_cb)

        self.place_cb = QComboBox()
        self.place_cb.addItems(["Top Left", "Top Center", "Top Right", "Top & Bottom", "Four Corners"])
        self.place_cb.setCurrentText(self.cfg.placement)
        self.place_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Placement:", self.place_cb)

        self.btn_graphic = QPushButton(self._graphic_label(self.cfg.graphic_id))
        self.btn_graphic.clicked.connect(self._choose_graphic)
        form.addRow("Graphic:", self.btn_graphic)

        self.font_cb = QComboBox()
        self.font_cb.addItems(_font_names())
        self.font_cb.setCurrentText(self.cfg.font_name)
        self.font_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Font:", self.font_cb)

        self.style_cb = QComboBox()
        self.style_cb.addItems(TEXT_STYLES)
        self.style_cb.setCurrentText(self.cfg.text_style)
        self.style_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Style:", self.style_cb)

        self.lines_cb = QComboBox()
        self.lines_cb.addItems(["Ruled Lines", "Light Grid", "Blank"])
        self.lines_cb.setCurrentText(self.cfg.lines_style)
        self.lines_cb.currentTextChanged.connect(self.schedule_preview)
        form.addRow("Body:", self.lines_cb)
        self.ctrl_layout.addLayout(form)
        self.ctrl_layout.addStretch(1)

        btn_png = QPushButton("EXPORT STATIONERY PNG")
        btn_png.setObjectName("ActionButton")
        btn_png.clicked.connect(lambda: self.export_as_png("stationery.png"))
        btn_pdf = QPushButton("EXPORT STATIONERY PDF")
        btn_pdf.clicked.connect(lambda: self.export_as_pdf("stationery.pdf"))
        self.export_bar.addWidget(btn_png)
        self.export_bar.addWidget(btn_pdf)

        self.refresh_preview()

    def _choose_graphic(self) -> None:
        def _set(gid: Optional[str]) -> None:
            self.cfg.graphic_id = gid
            self.btn_graphic.setText(self._graphic_label(gid))

        self._pick_graphic(self.cfg.graphic_id, _set)

    def _sync_cfg(self) -> StationeryConfig:
        self.cfg.header_title = self.title_ed.text()
        self.cfg.header_subtitle = self.sub_ed.text()
        self.cfg.border = self.border_cb.currentText()
        self.cfg.placement = self.place_cb.currentText()
        self.cfg.font_name = self.font_cb.currentText()
        self.cfg.text_style = self.style_cb.currentText()
        self.cfg.lines_style = self.lines_cb.currentText()
        return self.cfg

    def render_preview_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_stationery(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=110, dot_matrix=self.settings.dot_matrix_effect)

    def render_export_image(self) -> Image.Image:
        cfg = self._sync_cfg()
        return render_stationery(cfg, self._get_graphic(cfg.graphic_id), self.settings.paper_size, dpi=self.settings.dpi, dot_matrix=self.settings.dot_matrix_effect)
