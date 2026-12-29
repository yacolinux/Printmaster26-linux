"""Application entry point for PrintMaster-Linux (native Wayland / X11 Qt6)."""

from __future__ import annotations

import os
import sys

from PyQt6.QtWidgets import QApplication

from .ui.main_window import MainWindow


def main() -> int:
    # Prefer native Wayland when running inside a Wayland session, falling back gracefully
    if "QT_QPA_PLATFORM" not in os.environ and os.environ.get("WAYLAND_DISPLAY"):
        os.environ["QT_QPA_PLATFORM"] = "wayland;xcb"

    app = QApplication(sys.argv)
    app.setApplicationName("PrintMaster-Linux")
    app.setDesktopFileName("printmaster-linux")

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
