"""Private retail comparison. Run python -m unittest tests.test_combat_vfx."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tools.glide import combat_vfx_keys as kit
from tools.studio import flight_vfx

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/".local/vfx-preview/wave24c_combat_vfx_compare.png"
ROWS = (
    ("Beam", "BEAM_A", "BMA_"),
    ("Plasma ball", "PLASMA", "RGBOLT_"),
    ("Tracer", "FBLAST", "FBLAST_"),
    ("Rocket flame", "ROKTPLAS", "PTHST_"),
    ("Explosion", "EXPLODE3", "EXP03_"),
    ("Shockwave", "BIGSHOCK", "SHOCK"),
    ("Shield hit", "SHIELD4", "SHLD4_"),
    ("Arc & spark", "LTNING", "FZAP_"),
)


def samples(entries, keys):
    from PIL import Image
    for effect, (_, stem, prefix) in enumerate(ROWS):
        strip = []
        for name, w, h, data, palette in kit.planes(entries[stem+".PAK"]):
            if name.startswith(prefix):
                width, height, family, part, u = keys[kit.fnv(data)]
                assert (width, height, family, part) == (w, h, effect, 0)
                image = Image.frombytes("P", (w, h), data)
                image.putpalette(palette)
                strip.append((u, image.convert("RGB")))
        for target in (.14, .5, .85):
            yield min(strip, key=lambda pair: abs(pair[0]-target))


def sheet(frames, pixels, renderer):
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    canvas = Image.new("RGB", (3840, 2160), "#080e19")
    pen = ImageDraw.Draw(canvas)

    def label(x, y, title, size, color="#e3edff", bold=False):
        font = ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)
        pen.text((x, y), title, font=font, fill=color, anchor="lm")

    label(60, 64, "E12    /    COMBAT VFX", 38, bold=True)
    label(590, 64, "RETAIL 2000    /    Indexed sprites", 40, "#efbc79", True)
    label(2250, 64, "GLSL 1.20    /    "+renderer.split("/")[0], 40, "#65e4ec", True)
    for j in range(6):
        label(596+j*536+(j//3)*52, 147, ("EARLY", "MID", "LATE")[j%3], 26, "#95aabe", True)
    stride = 512*224*3
    for i, (title, stem, _) in enumerate(ROWS):
        y = 192+238*i
        pen.line((54, y-7, 3786, y-7), fill="#223045", width=2)
        label(62, y+92, f"{i:02}", 27, "#65e4ec", True)
        label(130, y+91, title, 41, bold=True)
        label(132, y+147, stem, 26, "#95aabe")
        for j in range(3):
            k = i*3+j
            u, retail = frames[k]
            live = Image.frombytes("RGB", (512, 224), pixels[k*stride:(k+1)*stride])
            live = live.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            width = 224 if i in (1, 4, 5, 6) else 512
            for side, tile in enumerate((retail.resize((width, 224), Image.Resampling.NEAREST), live)):
                x = 552+j*536+side*1660
                bg = Image.new("RGB", tile.size, "#080e19")
                canvas.paste(ImageChops.add(bg, tile), (x+(512-tile.width)//2, y))
                label(x+6, y+200, f"{u:.2f}", 20, "#8095b1")
    label(62, 2125, "Normalized strip position    /    Isolated UV samples    /    Illustrative beam and shield tints", 24, "#95aabe")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUTPUT)


class CombatTests(unittest.TestCase):
    def test_tables(self):
        self.assertEqual((kit.HERE/"fleet_drives.h").read_text(), kit.fleet_header())
        rows = re.findall(r"0x([a-f0-9]+)ULL,([0-9]+),([0-9]+),(\d),[0-3],([.0-9]+)f",
                          (kit.HERE/"combat_vfx_keys.h").read_text())
        tags = {int(row[0], 16) for row in rows}
        self.assertEqual(len(tags), len(rows))
        self.assertFalse(tags & kit.blocked())
        self.assertEqual({int(row[3]) for row in rows}, set(range(10)))
        self.assertTrue(all(0 <= float(row[4]) <= 1 for row in rows))

    @unittest.skipUnless(os.name == "nt", "requires WGL and MSVC")
    def test_retail_and_gl(self):
        from tools.probe import compiler_environment
        from tools.studio.ocf_probe import retail
        try:
            with retail() as entries:
                keys = flight_vfx.signatures(entries)
                self.assertEqual((kit.HERE/"combat_vfx_keys.h").read_text(), flight_vfx.header(keys))
                frames = list(samples(entries, keys))
            env = compiler_environment()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as tmp:
            src = ROOT/"tests/renderer/combat_vfx_test.cpp"
            subprocess.run([shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/I"+str(kit.HERE), str(src),
                            "user32.lib", "gdi32.lib", "opengl32.lib"], cwd=tmp, env=env, check=True)
            result = subprocess.run([Path(tmp)/"combat_vfx_test.exe"], cwd=tmp, capture_output=True,
                                    input=" ".join(str(u) for u, _ in frames).encode(), timeout=45)
        report = result.stderr.decode()
        print(report)
        self.assertEqual(result.returncode, 0, report)
        self.assertEqual(len(result.stdout), 24*512*224*3)
        sheet(frames, result.stdout, report.split(" / ")[0])
