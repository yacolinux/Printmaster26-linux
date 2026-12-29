"""Shared retro PrintMaster Qt6 widgets: live preview canvas and 88x52 clipart picker."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QImage, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.clipart import ClipartLibrary, GraphicItem


def pil_to_qpixmap(img: Image.Image) -> QPixmap:
    rgb = img.convert("RGB")
    data = rgb.tobytes("raw", "RGB")
    qimg = QImage(data, rgb.width, rgb.height, rgb.width * 3, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimg.copy())


class RetroPreviewCanvas(QWidget):
    """Scrollable, zoomable PrintMaster Print Preview panel (supports tall pages and wide banners)."""

    def __init__(self, parent: Optional[QWidget] = None, banner_mode: bool = False) -> None:
        super().__init__(parent)
        self._banner_mode = banner_mode
        self._pixmap: Optional[QPixmap] = None
        self._zoom: float = 1.0
        self._fit_mode: bool = True

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        bar = QHBoxLayout()
        self.info_label = QLabel("PREVIEW READY")
        self.info_label.setObjectName("HintLabel")
        bar.addWidget(self.info_label)
        bar.addStretch(1)

        btn_fit = QPushButton("FIT")
        btn_fit.setFixedWidth(56)
        btn_fit.clicked.connect(self.set_fit)
        btn_out = QPushButton("-")
        btn_out.setFixedWidth(36)
        btn_out.clicked.connect(lambda: self.adjust_zoom(0.8))
        btn_in = QPushButton("+")
        btn_in.setFixedWidth(36)
        btn_in.clicked.connect(lambda: self.adjust_zoom(1.25))
        bar.addWidget(btn_fit)
        bar.addWidget(btn_out)
        bar.addWidget(btn_in)
        layout.addLayout(bar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.img_label = QLabel("Rendering preview...")
        self.img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_label.setStyleSheet("background-color: #FFFFFF; border: 2px solid #555555;")
        self.scroll.setWidget(self.img_label)
        layout.addWidget(self.scroll, 1)

    def set_image(self, img: Image.Image) -> None:
        self._pixmap = pil_to_qpixmap(img)
        self.info_label.setText(f"OUTPUT SIZE: {img.width} x {img.height} px")
        self._refresh_pixmap()

    def set_fit(self) -> None:
        self._fit_mode = True
        self._zoom = 1.0
        self._refresh_pixmap()

    def adjust_zoom(self, factor: float) -> None:
        if self._pixmap is None:
            return
        if self._fit_mode:
            self._fit_mode = False
            # Compute current displayed scale as baseline
            vw = max(100, self.scroll.viewport().width() - 24)
            vh = max(100, self.scroll.viewport().height() - 24)
            if self._banner_mode:
                self._zoom = min(1.0, vh / max(1, self._pixmap.height()))
            else:
                self._zoom = min(vw / max(1, self._pixmap.width()), vh / max(1, self._pixmap.height()))
        self._zoom = max(0.12, min(3.0, self._zoom * factor))
        self._refresh_pixmap()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._fit_mode and self._pixmap is not None:
            self._refresh_pixmap()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._fit_mode and self._pixmap is not None:
            self._refresh_pixmap()

    def _refresh_pixmap(self) -> None:
        if self._pixmap is None:
            return
        vw = max(120, self.scroll.viewport().width() - 24)
        vh = max(120, self.scroll.viewport().height() - 24)
        pw, ph = self._pixmap.width(), self._pixmap.height()
        if self._fit_mode:
            if self._banner_mode:
                # Fit height comfortably so long banners scroll horizontally!
                scale = min(1.0, (vh * 0.85) / max(1, ph))
                if pw * scale < vw * 0.92:
                    scale = min(vw / max(1, pw), vh / max(1, ph))
            else:
                scale = min(vw / max(1, pw), vh / max(1, ph))
        else:
            scale = self._zoom

        tw = max(40, int(pw * scale))
        th = max(40, int(ph * scale))
        scaled = self._pixmap.scaled(
            tw,
            th,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.img_label.setPixmap(scaled)
        self.img_label.resize(scaled.size())


class GraphicPickerDialog(QDialog):
    """Retro PrintMaster Graphic Library Browser with category filter and .SHP/.SDR + PNG import."""

    def __init__(
        self,
        library: ClipartLibrary,
        current_id: Optional[str] = None,
        allow_none: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.library = library
        self.selected_id: Optional[str] = current_id
        self.setWindowTitle("PrintMaster Graphic Library (88x52)")
        self.resize(780, 540)

        root = QVBoxLayout(self)

        top = QHBoxLayout()
        title = QLabel("SELECT GRAPHIC FROM LIBRARY")
        title.setObjectName("SectionTitle")
        top.addWidget(title)
        top.addStretch(1)

        top.addWidget(QLabel("Category:"))
        self.cat_combo = QComboBox()
        self.cat_combo.currentTextChanged.connect(self._populate)
        top.addWidget(self.cat_combo)
        root.addLayout(top)

        self.grid = QListWidget()
        self.grid.setViewMode(QListWidget.ViewMode.IconMode)
        self.grid.setIconSize(QSize(132, 78))
        self.grid.setGridSize(QSize(156, 114))
        self.grid.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.grid.setMovement(QListWidget.Movement.Static)
        self.grid.itemDoubleClicked.connect(self._accept_selected)
        root.addWidget(self.grid, 1)

        btns = QHBoxLayout()
        btn_imp_img = QPushButton("IMPORT PNG/BMP...")
        btn_imp_img.clicked.connect(self._import_image)
        btn_imp_shp = QPushButton("IMPORT .SHP/.SDR...")
        btn_imp_shp.clicked.connect(self._import_shp)
        btns.addWidget(btn_imp_img)
        btns.addWidget(btn_imp_shp)
        btns.addStretch(1)

        if allow_none:
            btn_none = QPushButton("NO GRAPHIC")
            btn_none.clicked.connect(self._choose_none)
            btns.addWidget(btn_none)

        btn_cancel = QPushButton("CANCEL")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("SELECT")
        btn_ok.setObjectName("ActionButton")
        btn_ok.clicked.connect(self._accept_selected)
        btns.addWidget(btn_cancel)
        btns.addWidget(btn_ok)
        root.addLayout(btns)

        self._reload_categories()

    def _reload_categories(self) -> None:
        self.cat_combo.blockSignals(True)
        self.cat_combo.clear()
        self.cat_combo.addItem("All Categories")
        for cat in self.library.categories():
            self.cat_combo.addItem(cat)
        self.cat_combo.blockSignals(False)
        self._populate()

    def _populate(self) -> None:
        self.grid.clear()
        cat = self.cat_combo.currentText()
        for item in self.library.items:
            if cat != "All Categories" and item.category != cat:
                continue
            pix = pil_to_qpixmap(item.image.resize((132, 78), Image.Resampling.NEAREST))
            li = QListWidgetItem(QIcon(pix), item.name)
            li.setData(Qt.ItemDataRole.UserRole, item.id)
            self.grid.addItem(li)
            if item.id == self.selected_id:
                self.grid.setCurrentItem(li)

    def _choose_none(self) -> None:
        self.selected_id = None
        self.accept()

    def _accept_selected(self) -> None:
        cur = self.grid.currentItem()
        if cur is not None:
            self.selected_id = cur.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def _import_image(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(
            self,
            "Import Image to 88x52 PrintMaster Library",
            "",
            "Images (*.png *.bmp *.jpg *.jpeg *.gif)",
        )
        if not fn:
            return
        try:
            item = self.library.import_image_file(Path(fn), dither=True)
            self.selected_id = item.id
            self._reload_categories()
            QMessageBox.information(self, "Imported", f"Imported '{item.name}' into User Library!")
        except Exception as exc:
            QMessageBox.warning(self, "Import Error", str(exc))

    def _import_shp(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(
            self,
            "Import Classic PrintMaster .SHP Library",
            "",
            "PrintMaster Shape Library (*.SHP *.shp);;All Files (*)",
        )
        if not fn:
            return
        try:
            items = self.library.import_shp_library(Path(fn))
            if items:
                self.selected_id = items[0].id
            self._reload_categories()
            QMessageBox.information(self, "SHP Imported", f"Imported {len(items)} graphics from {Path(fn).name}!")
        except Exception as exc:
            QMessageBox.warning(self, "SHP Import Error", str(exc))
