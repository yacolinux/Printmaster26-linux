#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Pick a Python 3 interpreter that has PyQt6 installed (handles pyenv/venv/system python cleanly)
PYTHON_BIN=""
for candidate in "$(command -v python3 || true)" "/usr/bin/python3"; do
    if [[ -n "$candidate" && -x "$candidate" ]]; then
        if "$candidate" -c "import PyQt6, PIL, reportlab" >/dev/null 2>&1; then
            PYTHON_BIN="$candidate"
            break
        fi
    fi
done

if [[ -z "$PYTHON_BIN" ]]; then
    echo "Error: PyQt6, Pillow, or reportlab not found." >&2
    echo "On Ubuntu/Debian run: sudo apt install python3-pyqt6 qt6-wayland python3-pil python3-reportlab" >&2
    echo "Or in a virtualenv:   pip install -r requirements.txt" >&2
    exit 1
fi

# Prefer native Wayland on Wayland desktops, with automatic XCB fallback
if [[ -z "${QT_QPA_PLATFORM:-}" && -n "${WAYLAND_DISPLAY:-}" ]]; then
    export QT_QPA_PLATFORM="wayland;xcb"
fi

exec "$PYTHON_BIN" -m printmaster_linux.main "$@"
