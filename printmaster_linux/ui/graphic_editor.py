"""Authentic 88x52 monochrome PrintMaster Graphic Editor with drawing tools and .SHP/.SDR import."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageOps
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.clipart import GRAPHIC_H, GRAPHIC_W, ClipartLibrary
from .widgets import GraphicPickerDialog, pil_to_qpixmap


class PixelCanvas(QWidget):
    """Interactive 88x52 1-bit pixel grid canvas."""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.image = Image.new("L", (GRAPHIC_W, GRAPHIC_H), 255)
        self.tool = "pencil"  # pencil, eraser, line, rect, fill
        self.show_grid = True
        self.cell_px = 9
        self._undo_stack: List[Image.Image] = []
        self._dragging = False
        self._drag_ink = 0
        self._start_pt: Optional[Tuple[int, int]] = None
        self._preview_img: Optional[Image.Image] = None
        self.setFixedSize(GRAPHIC_W * self.cell_px + 2, GRAPHIC_H * self.cell_px + 2)
        self.setMouseTracking(True)

    def push_undo(self) -> None:
        self._undo_stack.append(self.image.copy())
        if len(self._undo_stack) > 40:
            self._undo_stack.pop(0)

    def undo(self) -> None:
        if self._undo_stack:
            self.image = self._undo_stack.pop()
            self.update()
            self.changed.emit()

    def set_image(self, im: Image.Image) -> None:
        self.push_undo()
        clean = im.convert("L")
        if clean.size != (GRAPHIC_W, GRAPHIC_H):
            clean = clean.resize((GRAPHIC_W, GRAPHIC_H), Image.Resampling.NEAREST)
        self.image = clean.point(lambda p: 0 if p < 128 else 255)
        self.update()
        self.changed.emit()

    def _pos_to_cell(self, x: float, y: float) -> Tuple[int, int]:
        cx = max(0, min(GRAPHIC_W - 1, int((x - 1) // self.cell_px)))
        cy = max(0, min(GRAPHIC_H - 1, int((y - 1) // self.cell_px)))
        return cx, cy

    def _flood_fill(self, sx: int, sy: int, target_val: int) -> None:
        pix = self.image.load()
        orig = pix[sx, sy]
        if orig == target_val:
            return
        q = deque([(sx, sy)])
        while q:
            x, y = q.popleft()
            if 0 <= x < GRAPHIC_W and 0 <= y < GRAPHIC_H and pix[x, y] == orig:
                pix[x, y] = target_val
                q.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])

    def mousePressEvent(self, event: QMouseEvent) -> None:
        cx, cy = self._pos_to_cell(event.position().x(), event.position().y())
        right = event.button() == Qt.MouseButton.RightButton
        ink = 255 if (right or self.tool == "eraser") else 0

        self.push_undo()
        self._dragging = True
        self._drag_ink = ink
        self._start_pt = (cx, cy)

        if self.tool == "fill" and not right:
            self._flood_fill(cx, cy, ink)
            self._dragging = False
            self.update()
            self.changed.emit()
        elif self.tool in ("pencil", "eraser") or right:
            self.image.putpixel((cx, cy), ink)
            self.update()
            self.changed.emit()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._dragging or self._start_pt is None:
            return
        cx, cy = self._pos_to_cell(event.position().x(), event.position().y())
        if self.tool in ("pencil", "eraser"):
            d = ImageDraw.Draw(self.image)
            d.line([self._start_pt, (cx, cy)], fill=self._drag_ink, width=1)
            self._start_pt = (cx, cy)
            self.update()
            self.changed.emit()
        elif self.tool in ("line", "rect"):
            temp = self.image.copy()
            d = ImageDraw.Draw(temp)
            if self.tool == "line":
                d.line([self._start_pt, (cx, cy)], fill=self._drag_ink, width=1)
            else:
                x0, y0 = self._start_pt
                d.rectangle([min(x0, cx), min(y0, cy), max(x0, cx), max(y0, cy)], outline=self._drag_ink, width=1)
            self._preview_img = temp
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if not self._dragging:
            return
        if self._preview_img is not None:
            self.image = self._preview_img
            self._preview_img = None
            self.changed.emit()
        self._dragging = False
        self._start_pt = None
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        img = self._preview_img if self._preview_img is not None else self.image
        pix = img.load()
        c = self.cell_px

        painter.fillRect(self.rect(), QColor("#FFFFFF"))
        for y in range(GRAPHIC_H):
            for x in range(GRAPHIC_W):
                if pix[x, y] < 128:
                    painter.fillRect(1 + x * c, 1 + y * c, c, c, QColor("#000000"))

        if self.show_grid:
            painter.setPen(QPen(QColor("#CCCCCC"), 1))
            for x in range(GRAPHIC_W + 1):
                px = 1 + x * c
                painter.drawLine(px, 1, px, 1 + GRAPHIC_H * c)
            for y in range(GRAPHIC_H + 1):
                py = 1 + y * c
                painter.drawLine(1, py, 1 + GRAPHIC_W * c, py)
        painter.setPen(QPen(QColor("#55FFFF"), 2))
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)


class GraphicEditorStudio(QWidget):
    """Full PrintMaster 88x52 Graphic Editor studio."""

    library_updated = pyqtSignal()

    def __init__(self, library: ClipartLibrary, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.library = library
        self.current_name = "My Graphic"

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        # Left scrollable toolbox
        left_box = QFrame()
        left_box.setObjectName("RetroBox")
        left_box.setFixedWidth(315)
        left_outer = QVBoxLayout(left_box)
        left_outer.setContentsMargins(6, 6, 6, 6)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        left_inner = QWidget()
        lv = QVBoxLayout(left_inner)
        lv.setSpacing(6)
        lv.setContentsMargins(4, 4, 6, 4)

        hdr = QLabel("GRAPHIC EDITOR (88x52)")
        hdr.setObjectName("SectionTitle")
        lv.addWidget(hdr)

        hint = QLabel("L-click: Ink | R-click: Erase")
        hint.setObjectName("HintLabel")
        lv.addWidget(hint)

        # Drawing tools
        self.tool_buttons = {}
        tools = [
            ("pencil", "1. Pencil"),
            ("eraser", "2. Eraser"),
            ("line", "3. Line"),
            ("rect", "4. Box"),
            ("fill", "5. Flood Fill"),
        ]
        for key, lbl in tools:
            b = QPushButton(lbl)
            b.setCheckable(True)
            b.clicked.connect(lambda checked, k=key: self._select_tool(k))
            lv.addWidget(b)
            self.tool_buttons[key] = b
        self.tool_buttons["pencil"].setChecked(True)

        # Transforms
        lv.addSpacing(4)
        t_lbl = QLabel("TRANSFORMS")
        t_lbl.setObjectName("SectionTitle")
        lv.addWidget(t_lbl)

        row1 = QHBoxLayout()
        b_fh = QPushButton("Flip H")
        b_fh.clicked.connect(lambda: self._transform(lambda im: ImageOps.mirror(im)))
        b_fv = QPushButton("Flip V")
        b_fv.clicked.connect(lambda: self._transform(lambda im: ImageOps.flip(im)))
        row1.addWidget(b_fh)
        row1.addWidget(b_fv)
        lv.addLayout(row1)

        row2 = QHBoxLayout()
        b_inv = QPushButton("Invert")
        b_inv.clicked.connect(lambda: self._transform(lambda im: ImageOps.invert(im)))
        b_clr = QPushButton("Clear")
        b_clr.clicked.connect(lambda: self.canvas.set_image(Image.new("L", (GRAPHIC_W, GRAPHIC_H), 255)))
        row2.addWidget(b_inv)
        row2.addWidget(b_clr)
        lv.addLayout(row2)

        # Shift nudge buttons
        row3 = QHBoxLayout()
        for sym, dx, dy in [("◄", -1, 0), ("▲", 0, -1), ("▼", 0, 1), ("►", 1, 0)]:
            b = QPushButton(sym)
            b.clicked.connect(lambda _, x=dx, y=dy: self._transform(lambda im: ImageChops.offset(im, x, y)))
            row3.addWidget(b)
        lv.addLayout(row3)

        b_undo = QPushButton("Undo")
        b_undo.clicked.connect(lambda: self.canvas.undo())
        lv.addWidget(b_undo)

        self.grid_chk = QCheckBox("Show Pixel Grid")
        self.grid_chk.setChecked(True)
        self.grid_chk.toggled.connect(self._toggle_grid)
        lv.addWidget(self.grid_chk)

        # 1:1 Actual-size preview
        p_lbl = QLabel("ACTUAL SIZE (2x)")
        p_lbl.setObjectName("HintLabel")
        lv.addWidget(p_lbl)
        self.mini_preview = QLabel()
        self.mini_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mini_preview.setFixedHeight(GRAPHIC_H * 2 + 12)
        self.mini_preview.setStyleSheet("background: #FFFFFF; border: 2px solid #555555; padding: 4px;")
        lv.addWidget(self.mini_preview)

        # File/Library buttons
        b_load = QPushButton("Load From Library...")
        b_load.clicked.connect(self._load_from_library)
        b_imp_img = QPushButton("Import PNG/BMP...")
        b_imp_img.clicked.connect(self._import_png)
        b_imp_shp = QPushButton("Import .SHP/.SDR...")
        b_imp_shp.clicked.connect(self._import_shp)
        b_save = QPushButton("SAVE TO LIBRARY")
        b_save.setObjectName("ActionButton")
        b_save.clicked.connect(self._save_to_library)
        b_exp = QPushButton("Export Graphic PNG...")
        b_exp.clicked.connect(self._export_png)

        for b in (b_load, b_imp_img, b_imp_shp, b_save, b_exp):
            lv.addWidget(b)
        lv.addStretch(1)

        scroll.setWidget(left_inner)
        left_outer.addWidget(scroll)
        root.addWidget(left_box)

        # Right pixel canvas holder
        right = QFrame()
        right.setObjectName("RetroBox")
        rv = QVBoxLayout(right)
        rv.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas = PixelCanvas()
        self.canvas.changed.connect(self._update_mini_preview)
        rv.addWidget(self.canvas, 0, Qt.AlignmentFlag.AlignCenter)
        root.addWidget(right, 1)

        # Start with a classic graphic loaded so editor feels immediately alive
        starter = self.library.get("smiley")
        if starter:
            self.canvas.image = starter.image.copy()
        self._update_mini_preview()

    def _select_tool(self, key: str) -> None:
        self.canvas.tool = key
        for k, b in self.tool_buttons.items():
            b.setChecked(k == key)

    def _toggle_grid(self, checked: bool) -> None:
        self.canvas.show_grid = checked
        self.canvas.update()

    def _transform(self, fn) -> None:
        self.canvas.set_image(fn(self.canvas.image.copy()))

    def _update_mini_preview(self) -> None:
        scaled = self.canvas.image.resize((GRAPHIC_W * 2, GRAPHIC_H * 2), Image.Resampling.NEAREST)
        self.mini_preview.setPixmap(pil_to_qpixmap(scaled))

    def _load_from_library(self) -> None:
        dlg = GraphicPickerDialog(self.library, allow_none=False, parent=self)
        if dlg.exec() and dlg.selected_id:
            item = self.library.get(dlg.selected_id)
            if item:
                self.current_name = item.name
                self.canvas.set_image(item.image.copy())

    def _import_png(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(self, "Import Image", "", "Images (*.png *.bmp *.jpg *.jpeg *.gif)")
        if not fn:
            return
        try:
            item = self.library.import_image_file(Path(fn), dither=True)
            self.current_name = item.name
            self.canvas.set_image(item.image.copy())
            self.library_updated.emit()
        except Exception as exc:
            QMessageBox.warning(self, "Import Error", str(exc))

    def _import_shp(self) -> None:
        fn, _ = QFileDialog.getOpenFileName(
            self, "Import Classic PrintMaster .SHP", "", "PrintMaster Shape (*.SHP *.shp);;All (*)"
        )
        if not fn:
            return
        try:
            items = self.library.import_shp_library(Path(fn))
            if items:
                self.current_name = items[0].name
                self.canvas.set_image(items[0].image.copy())
            self.library_updated.emit()
            QMessageBox.information(self, "Imported", f"Imported {len(items)} graphics from {Path(fn).name}!")
        except Exception as exc:
            QMessageBox.warning(self, "SHP Import Error", str(exc))

    def _save_to_library(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Graphic", "Graphic name:", text=self.current_name)
        if not ok or not name.strip():
            return
        self.current_name = name.strip()
        self.library.save_custom_graphic(self.current_name, self.canvas.image)
        self.library_updated.emit()
        QMessageBox.information(self, "Saved", f"Saved '{self.current_name}' to User Library!")

    def _export_png(self) -> None:
        fn, _ = QFileDialog.getSaveFileName(self, "Export Graphic PNG", f"{self.current_name}.png", "PNG Image (*.png)")
        if not fn:
            return
        # Export crisp 4x scaled monochrome PNG
        out = self.canvas.image.resize((GRAPHIC_W * 4, GRAPHIC_H * 4), Image.Resampling.NEAREST)
        out.save(fn, format="PNG")
        QMessageBox.information(self, "Exported", f"Saved graphic to:\n{fn}")
