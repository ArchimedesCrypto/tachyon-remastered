"""Render the production hangar charts on a hidden compatibility context."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import numpy as np

from tools.glide import combat_vfx_keys, engine_catalog
from tachyon.archive import Region, directory
from tests.test_fleet_runtime import archive_path, tags
from tests.test_renderer import compile_fixture

GLIDE = Path(__file__).resolve().parents[1] / "tools/glide"


def finishes():
    header = (GLIDE / "yard.h").read_text()
    roles = [name.strip() for name in header.split("enum Finish {")[1].split("}")[0].split(",")]
    result = {}
    for palette in ("8d1717b3", "84e3470c"):
        table = header.split("set_" + palette + "[]={")[1].split("};")[0]
        result[palette] = {tag: roles.index(name) for tag, name in
                           re.findall(r"0x(\w+)ULL,\d+,\d+,(\w+)", table)}
    return result


def renderer(case, source):
    import glfw
    from OpenGL import GL as gl
    from OpenGL.GL import shaders

    case.assertTrue(glfw.init())
    case.addCleanup(glfw.terminate)
    glfw.window_hint(glfw.VISIBLE, False)
    window = glfw.create_window(256, 256, "Hangar", None, None)
    case.assertTrue(window)
    case.addCleanup(glfw.destroy_window, window)
    glfw.make_context_current(window)
    print(gl.glGetString(gl.GL_RENDERER).decode())

    def shader(text, name, kind):
        code = text.split(name + '=R"glsl(')[1].split(')glsl"')[0]
        return shaders.compileShader(code, kind)

    program = shaders.compileProgram(
        shader((GLIDE / "foundry.h").read_text(), "vertex", gl.GL_VERTEX_SHADER),
        shader(source, "fragment", gl.GL_FRAGMENT_SHADER))
    gl.glUseProgram(program)
    gl.glViewport(0, 0, 256, 256)
    gl.glOrtho(0, 640, 0, 480, -1, 1)
    gl.glColor3ub(100, 100, 100)

    def draw(role):
        gl.glUniform1i(gl.glGetUniformLocation(program, "role"), role)
        gl.glBegin(gl.GL_TRIANGLE_STRIP)
        for v in (0, 1):
            for u in (0, 1):
                gl.glTexCoord4f(u, v, 0, 1)
                gl.glVertex3f(640*u, 480*v, .02)
        gl.glEnd()
        data = gl.glReadPixels(0, 0, 256, 256, gl.GL_RGB, gl.GL_UNSIGNED_BYTE)
        case.assertEqual(gl.glGetError(), gl.GL_NO_ERROR)
        # Presentation doubles the back buffer.
        return np.frombuffer(data, np.uint8).reshape(256, 256, 3).astype(float)*2
    return draw


class HangarFidelity(unittest.TestCase):
    def test_package_isolation(self):
        path = archive_path()
        if not path:
            self.skipTest("Requires installed hangar packages")
        # Only these opaque surfaces may be replaced. Include every frame
        # of animated materials and every keyed mask in the negative cases.
        allowed = {
            "AGTHANG": ("8d1717b3", "IPAD OWALSIDH OBEMEDGH OGRYEDGH ODORFRMH ODOORH "
                         "ODOREDGH OTNKTOPH OTNKSIDH JCRATE06 OLOWWALH OLOWDORH"),
            "HUBHANG": ("84e3470c", "IHANGMTL IPAD IHANGWND IEDGTOP IEDGTRIM IPILBASE "
                        "IRNDVENT IPADEDGE JCRATE06 IPROPYLO IRAMPPAN ILAMPLIT ISTAIR "
                        "ISHAFT IPILLITE ITANK ITANKTOP IBDOOR ISHAFT2 ISHAFT3 IRNDRMPH ISCREENH"),
        }
        bays = "AGTHANG HUBHANG FRNTHANG GALHNGA GALHNGB BHANGA BHANGB MYSTHANG".split()
        palettes = re.findall(r"case 0x([0-9a-f]+):", (GLIDE / "yard.h").read_text())
        self.assertTrue({"8d1717b3", "84e3470c"} <= set(palettes))
        checks = []
        with path.open("rb") as stream:
            _, entries = directory(Region(stream, path.name, 0, path.stat().st_size))
            for bay in bays:
                maps = tags(entries[bay+".PAK"], 256)
                palette, names = allowed.get(bay, (None, ""))
                self.assertTrue({s+".PCX" for s in names.split()} <= maps.keys())
                for name, (tag, w, h) in maps.items():
                    expected = palette if name.split(".")[0] in names.split() else None
                    checks.append((bay, name, tag, w, h, expected))
        self.assertEqual(len(checks), 225)
        # Exercise both production paths, including launch's palette-independent
        # fallback. Only numeric signatures cross into the test executable.
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "lookup.cpp"
            exe = source.with_suffix(".exe")
            source.write_text(r"""
#include "yard.h"
#include <iostream>
int main() {
    materials::Key k{};
    k.format=5;
    while (std::cin >> std::hex >> k.tag >> k.palette >> k.width >> k.height)
        std::cout << (yard::identify(k,1)!=yard::None)
                  << (yard::launchFinish(k,1)!=yard::None) << '\n';
}
""")
            compile_fixture(source, exe)
            cases = [(f"{tag:x} {p} {w:x} {h:x}", "10" if p == expected else "00",
                      f"{bay}/{name} palette {p}")
                     for bay, name, tag, w, h, expected in checks for p in palettes]
            data = "".join(row+"\n" for row, _, _ in cases)
            results = subprocess.check_output([exe], input=data, text=True, timeout=30).splitlines()
            self.assertEqual(len(results), len(cases))
            for result, (_, expected, context) in zip(results, cases):
                self.assertEqual(result, expected, context)

    def test_protected_bays_and_sockets(self):
        self.assertTrue({"GALHNGA", "GALHNGB"} <= engine_catalog.BAYS)
        header = (GLIDE / "fleet_drives.h").read_text()
        self.assertEqual(header, combat_vfx_keys.fleet_header())
        expected = {
            "sable": [(-.62928, 6.32, .1652, .195), (0, 6.32, .1652, .233),
                      (.62928, 6.32, .1652, .195)],
            "cutlass": [(.723672, 7.047936, .283176, .33163056),
                        (-.723672, 7.047936, .283176, .33163056)],
            "mace": [(0, 5.131392, .50232, .4466784),
                     (.88872, 4.760448, .50232, .197064),
                     (-.88872, 4.760448, .50232, .197064)],
        }
        for hull, sockets in expected.items():
            block = header.split(f'"{hull}",')[1].split("}}")[0].splitlines()
            self.assertEqual(int(block[0].split(",")[2]), len(sockets))
            actual = [tuple(map(float, row.strip(" {},").split(","))) for row in block[1:] if row.strip()]
            self.assertEqual(actual, sockets)

    @unittest.skipUnless(os.name == "nt", "requires WGL")
    def test_charts(self):
        draw = renderer(self, (GLIDE / "yard_shader.h").read_text())
        sol, hub = finishes().values()
        for table, count in ((sol, 12), (hub, 22)):
            images = [draw(role) for role in table.values()]
            self.assertEqual(len({image.tobytes() for image in images}), count)
            for image in images:
                self.assertGreater(image.std(), 2)
        pad = draw(sol["12eedd36de9508e1"])
        self.assertLess(np.max(pad[:, :, 0]-pad[:, :, 2]), 30)
        self.assertGreater(pad[40, 48, 0], pad[215, 48, 0]+20)
        alpha = draw(hub["1982bfd6616bcb6f"])
        self.assertGreater(alpha[215, 48, 0], alpha[215, 48, 2]+30)
        monitor = draw(hub["20e0c71865eba30e"])
        self.assertGreater(monitor[:, :, 1].mean(), monitor[:, :, 0].mean()+20)
        # Fit each circle to peak luminance along oblique rays, excluding
        # the approach lines. The fit is free to move in both axes.
        angles = np.deg2rad(np.arange(5, 360, 10))
        rays = np.column_stack((np.cos(angles), np.sin(angles)))
        for chart in (pad, alpha):
            for radius in (36, 56):
                samples = [128, 146] + rays[:, None, :]*np.arange(radius-8, radius+9)[:, None]
                x, y = samples.astype(int).transpose(2, 0, 1)
                light = chart[y, x].mean(axis=2)
                self.assertGreater(np.median(light.max(axis=1)-light.min(axis=1)), 40)
                peaks = samples[np.arange(len(rays)), light.argmax(axis=1)]
                center_x, center_y, c = np.linalg.lstsq(
                    np.column_stack((2*peaks, np.ones(len(peaks)))),
                    (peaks**2).sum(axis=1), rcond=None)[0]
                fitted = np.sqrt(c+center_x**2+center_y**2)
                np.testing.assert_allclose([center_x, center_y, fitted], [128, 146, radius], atol=2)
