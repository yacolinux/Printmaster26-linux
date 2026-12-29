"""End-to-end headless verification of PrintMaster-Linux rendering, exports, .SHP import, and Qt6 UI."""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import QApplication

from printmaster_linux.core.clipart import ClipartLibrary
from printmaster_linux.core.exporter import (
    export_banner_single_wide_pdf,
    export_banner_tiled_pdf,
    export_pdf_single_page,
    export_png,
)
from printmaster_linux.core.renderer import (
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
from printmaster_linux.ui.main_window import MainWindow


def test_shp_importer(lib: ClipartLibrary) -> None:
    tmp_dir = ROOT / "tests" / "_tmp_shp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    shp_file = tmp_dir / "TESTPACK.SHP"
    sdr_file = tmp_dir / "TESTPACK.SDR"

    # Write a valid 1-graphic 88x52 PrintMaster .SHP (8-byte header + 572-byte checkerboard)
    header = struct.pack("<HHHH", 11, 52, 0, 0)
    rows = bytearray()
    for y in range(52):
        byte_val = 0xAA if (y // 4) % 2 == 0 else 0x55
        rows.extend([byte_val] * 11)
    shp_file.write_bytes(header + bytes(rows))
    sdr_file.write_bytes(b"CHECKER TEST\x00\x00\x00\x00")

    imported = lib.import_shp_library(shp_file)
    assert len(imported) == 1, f"Expected 1 imported graphic, got {len(imported)}"
    assert imported[0].image.size == (88, 52)
    # Clean up temporary user graphic & shp test files
    if imported[0].source_path:
        Path(imported[0].source_path).unlink(missing_ok=True)
    shp_file.unlink(missing_ok=True)
    sdr_file.unlink(missing_ok=True)
    tmp_dir.rmdir()
    lib.reload()
    print("[OK] .SHP/.SDR classic library importer verified")


def test_renders_and_exports(lib: ClipartLibrary) -> None:
    out_dir = ROOT / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Sign
    sign_img = render_sign(SignConfig(), lib.get("cake").image, dpi=150, dot_matrix=True)
    export_png(sign_img, out_dir / "sample_sign.png")
    export_pdf_single_page(sign_img, out_dir / "sample_sign.pdf")
    print(f"[OK] Sign exported: {sign_img.size}")

    # 2. Greeting Card (preview & foldable)
    card_fold = render_greeting_card(
        GreetingCardConfig(),
        lib.get("balloons").image,
        lib.get("cake").image,
        mode="foldable",
        dpi=150,
        dot_matrix=True,
    )
    export_png(card_fold, out_dir / "sample_card_foldable.png")
    export_pdf_single_page(card_fold, out_dir / "sample_card_foldable.pdf")
    print(f"[OK] Greeting Card exported: {card_fold.size}")

    # 3. Long Panoramic Banner + Tiled PDF + Single Wide PDF
    bcfg = BannerConfig(
        line1="PRINTMASTER-LINUX 1985!",
        line2="RETRO WAYLAND EDITION",
        font_name="Western",
        text_style="3-D Shadow",
        height_px=800,
    )
    banner_img = render_banner(bcfg, lib.get("computer").image, lib.get("star").image, dot_matrix=True)
    assert banner_img.width > 2400, f"Expected wide banner, got {banner_img.width}"
    export_png(banner_img, out_dir / "sample_banner_long.png")
    _, pages = export_banner_tiled_pdf(banner_img, out_dir / "sample_banner_tiled.pdf")
    export_banner_single_wide_pdf(banner_img, out_dir / "sample_banner_panoramic.pdf")
    print(f"[OK] Long Banner exported: {banner_img.size}, tiled into {pages} PDF pages")

    # 4. Calendar
    cal_cfg = CalendarConfig(year=2026, month=12, notes={25: "Christmas!", 31: "New Year Eve"})
    cal_img = render_calendar(cal_cfg, lib.get("pine_tree").image, dpi=150, dot_matrix=True)
    export_png(cal_img, out_dir / "sample_calendar.png")
    export_pdf_single_page(cal_img, out_dir / "sample_calendar.pdf", is_landscape=True)
    print(f"[OK] Calendar exported: {cal_img.size}")

    # 5. Stationery
    stat_img = render_stationery(StationeryConfig(), lib.get("computer").image, dpi=150, dot_matrix=False)
    export_png(stat_img, out_dir / "sample_stationery.png")
    export_pdf_single_page(stat_img, out_dir / "sample_stationery.pdf")
    print(f"[OK] Stationery exported: {stat_img.size}")


def test_qt_ui_screenshots() -> None:
    shot_dir = ROOT / "tests" / "screenshots"
    shot_dir.mkdir(parents=True, exist_ok=True)

    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    app.processEvents()

    for page in ("splash", "menu", "sign", "card", "banner", "calendar", "editor", "setup"):
        win.navigate(page)
        app.processEvents()
        pix = win.grab()
        out = shot_dir / f"ui_{page}.png"
        pix.save(str(out))
        assert out.exists() and out.stat().st_size > 1000
    print(f"[OK] Captured 8 headless Qt6 UI screenshots in {shot_dir}")


if __name__ == "__main__":
    library = ClipartLibrary()
    assert len(library.items) >= 32, f"Expected >=32 built-in clipart items, got {len(library.items)}"
    print(f"[OK] Loaded {len(library.items)} built-in 88x52 clipart graphics")
    test_shp_importer(library)
    test_renders_and_exports(library)
    test_qt_ui_screenshots()
    print("ALL VERIFICATION TESTS PASSED!")
