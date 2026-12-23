"""Build-time integration for the pinned, LGPL-licensed OpenGLide source only."""

from hashlib import sha256
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
INPUTS = ("presentation.h", "extension.py")


def revision():
    return {name: sha256((HERE / name).read_bytes()).hexdigest() for name in INPUTS}


def substitute(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected OpenGLide source near {anchor[:45]}")
    return source.replace(anchor, replacement)


def integrate(directory):
    shutil.copyfile(HERE / "presentation.h", directory / "platform/windows/presentation.h")
    path = directory / "platform/windows/window.cpp"
    source = path.read_text("latin1")
    anchor = "static HDC   hDC;"
    source = substitute(source, anchor, '#include "presentation.h"\n' + anchor)
    source = substitute(
        source,
        "if ( UserConfig.InitFullScreen )",
        """if (UserConfig.InitFullScreen && width == 2880 && height == 2160)
    {
        SetWindowLong(hwnd, GWL_STYLE, WS_POPUP | WS_VISIBLE | WS_CLIPCHILDREN | WS_CLIPSIBLINGS);
        MoveWindow(hwnd, 0, 0, 640, 480, false);
        hwnd = presentation::open(hwnd, width, height);
        if (!hwnd) return false;
    }
    else if ( UserConfig.InitFullScreen )""",
    )
    anchor = "ReleaseDC( hWND, hDC );"
    source = substitute(source, anchor, anchor + "\n    presentation::close();")
    path.write_text(source, encoding="latin1", newline="\n")
