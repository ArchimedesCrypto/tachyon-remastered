"""Build-time integration for the pinned, LGPL-licensed OpenGLide source only."""

from hashlib import sha256
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
INPUTS = ("presentation.h", "materials.h", "materials.cpp", "extension.py")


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

    for name in ("materials.h", "materials.cpp"):
        shutil.copyfile(HERE / name, directory / name)
    for name in ("PGTexture.cpp", "GLRender.cpp", "grguBuffer.cpp"):
        path = directory / name
        source = '#include "materials.h"\n' + path.read_text("latin1")
        if name == "PGTexture.cpp":
            anchor = "glBindTexture( GL_TEXTURE_2D, texNum );\n        glTexParameteri( GL_TEXTURE_2D, GL_TEXTURE_WRAP_S,"
            head, sep, body = source.partition("bool PGTexture::MakeReady( void )")
            if not sep:
                raise ValueError("Missing OpenGLide texture cache")
            source = (
                head
                + sep
                + substitute(
                    body,
                    anchor,
                    """if (m_startAddress < m_tex_memory_size)
            materials::upload(texNum, texVals.width, texVals.height, m_info.format,
                test_hash, data, m_tex_memory_size - m_startAddress);
        """
                    + anchor,
                )
            )
            source = substitute(
                source,
                "return use_two_textures;",
                "materials::select(texNum);\n    return use_two_textures;",
            )
        elif name == "GLRender.cpp":
            anchor = "if ( OpenGL.Blend )\n    {"
            # Only the batch submission, before drawing triangles. Lines and points pass through.
            head, sep, tail = source.partition("void RenderAddTriangle(")
            if not sep:
                raise ValueError("Missing OpenGLide triangle boundary")
            source = (
                substitute(
                    head,
                    anchor,
                    """materials::batch(OGLRender.TVertex, OGLRender.NumberOfTriangles,
        OpenGL.Texture, Glide.State.DepthBufferMode, Glide.State.DepthBufferWritting, OpenGL.Blend);

    """
                    + anchor,
                )
                + sep
                + tail
            )
        else:
            source = substitute(
                source, "    SwapBuffers( );", "    materials::present();\n    SwapBuffers( );"
            )
        path.write_text(source, encoding="latin1", newline="\n")
