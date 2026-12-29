"""Private comparison of the eleven in-flight gauges with locally installed art.

The three monochrome layers are HULL, FRONT and REAR in that order. No
side channels exist. Exercise green and an illustrative orange hull, yellow
front and fading red rear. Retail supplies the actual values during play.
"""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests import test_cockpit_and_3d_shields as wgl
from tools.glide import sources, typeface
from tools.probe import compiler_environment

SHIPS = (
    ("Orion", "ORION", "ORIOSHLD"),
    ("Poseidon", "CLAW", "PSDNSHLD"),
    ("Pegasus", "BLADE", "PEGSHLD"),
    ("Phoenix", "PHOENIX", "PHNXSHLD"),
    ("Archangel", "ARCHANGL", "ARCHSHLD"),
    ("Cutlass", "CUTLASS", "CUT_SHLD"),
    ("Battleaxe", "BATTLAXE", "BTL_SHLD"),
    ("Mace", "MACE", "MCE_SHLD"),
    ("Claymore", "CLAYMORE", "CLY_SHLD"),
    ("Warhammer", "WARHAMMR", "WAR_SHLD"),
    ("Mako", "MAKO", "MAKOSHLD"),
)
PREVIEW = wgl.PREVIEW.with_name("wave32_issue40_shields_compare.png")

# One reading at a time, then both composite states. Output is 5x logical
# resolution, slightly above the 4.5x scale of the 2160-line cockpit.
GAUGES = r"""
void gauges() {
    using namespace instruments;
    glViewport(0,0,560,360);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,112,72,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glClearColor(0,0,0,1);
    FILE* output=std::fopen("parts.raw","wb");
    assert(output);
    for (int i=0;i<=Mako;++i) {
        const bool mako=i==Mako, bora=i>=Cutlass && !mako;
        const unsigned size=i<Cutlass ? 128 : 256;
        const uint64_t tag=mako ? courier::profile : profiles[i].tag;
        const Rect boxes[]={
            mako ? Rect{313,379,46,36} : profiles[i].hull,
            mako ? Rect{286,373,84,26} : bora ? Rect{529,371,79,42} : Rect{421,404,82,29},
            mako ? Rect{290,394,96,38} : bora ? Rect{541,386,84,51} : Rect{421,425,85,33}
        };
        glLoadIdentity();
        glTranslated(6-boxes[1].left,3-boxes[1].top,0);
        flight::Mesh mesh;
        for (auto b:boxes) flight::quad(mesh,b.left,b.top,b.right(),b.bottom());
        for (int state=0;state<5;++state) {
            glClear(GL_COLOR_BUFFER_BIT);
            canopy::showingCourier=mako;
            dials::boraActive=bora;
            dials::seen=(1u<<Backing)|(1u<<Port)|(1u<<Starboard)|(1u<<Fields);
            std::vector<TColorStruct> colors;
            for (int j=0;j<3;++j) {
                float r=state==4 ? .5f : 0, g=state==4 ? (j==0 ? .25f : j==1 ? .5f : 0) : .5f;
                float a=state<3 ? float(j==state) : state==4 && j==2 ? .6f : 1;
                const TColorStruct c{r,g,0,a,r,g,0,a,r,g,0,a};
                colors.insert(colors.end(),2,c);
            }
            assert(dials::draw({tag,0,size,size,2},mesh.data(),colors.data(),nullptr,6));
            dials::present();
            std::vector<unsigned char> pixels(560*360*3);
            glReadPixels(0,0,560,360,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
            assert(std::fwrite(pixels.data(),1,pixels.size(),output)==pixels.size());
        }
    }
    std::fclose(output);
}
"""


def render(work, cache):
    from PIL import Image

    # Reuse the real x86 ABI stubs and context setup, without loading canopy packs.
    prefix, main = wgl.DRIVER.split("void gauges() {")[0], wgl.DRIVER.split("int main() {")[1]
    source = prefix + GAUGES + "int main() {" + main.replace("    stress();", "")
    env = compiler_environment()
    for header in sources.HEADERS:
        path = work / header.name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(header.read(cache / sources.REVISION, False))
    for name, text in (("GlOgl.h", wgl.GLOGL), ("GLRender.h", wgl.GLRENDER), ("driver.cpp", source)):
        (work / name).write_text(text, encoding="ascii")
    with patch.object(typeface, "CACHE", cache / "type"):
        typeface.embed(work)
    subprocess.run([
        shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/std:c++17", "/EHsc", "/O2", "/W2",
        "/D_CRT_SECURE_NO_WARNINGS", f"/I{work}", f"/I{wgl.INCLUDE}", f"/I{wgl.HERE / 'renderer'}",
        "driver.cpp", str(wgl.INCLUDE / "scene.cpp"), str(wgl.INCLUDE / "lettering.cpp"),
        "opengl32.lib", "gdi32.lib", "user32.lib",
    ], env=env, cwd=work, check=True, timeout=180)
    subprocess.run([str(work / "driver.exe")], cwd=work, check=True, timeout=90)
    with (work / "parts.raw").open("rb") as stream:
        return [[Image.frombytes("RGB", (560, 360), stream.read(560*360*3), "raw", "RGB", 0, -1)
                 .point(lambda n: min(255, n*2)) for _ in range(5)] for _ in SHIPS]


def references(entries, hud, sprite):
    from PIL import Image
    from tools.studio.ocf_probe import config

    entry = entries[sprite + ".PCX"]
    atlas = Image.open(io.BytesIO(entry.read(0, entry.size)))
    layers = dict(config(entries[hud + ".HUD"])["SHIELDS"])
    assert set(layers) == {"HULL", "FRONT", "REAR"}
    left, top = layers["FRONT"][:2]
    for key in ("HULL", "FRONT", "REAR"):
        x, y, u, v, w, h = layers[key][:6]
        layer = Image.new("L", (112, 72))
        layer.paste(atlas.crop((u, v, u+w, v+h)), (6+x-left, 3+y-top))
        yield layer


def compare(test, rows):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import numpy as np
    from tools.studio.ocf_probe import retail

    sheet = Image.new("RGB", (2420, 4040), "#060b13")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf", 26)
    for j, title in enumerate(("Retail / full", "4K / full", "Retail / damage", "4K / damage")):
        draw.text((180+560*j, 22), title, font=font, fill="#c5d6e2")
    with retail() as entries:
        for i, ((name, hud, sprite), row) in enumerate(zip(SHIPS, rows)):
            layers = list(references(entries, hud, sprite))
            y = 70+i*360
            draw.text((12, y+130), name, font=font, fill="#ffffff")
            for state, palette in enumerate(((0x00ff00,)*3, (0xff8000, 0xffff00, 0x990000))):
                original = Image.new("RGB", (112, 72))
                for layer, color in zip(layers, palette):
                    paint = ImageOps.colorize(layer, "black", f"#{color:06x}")
                    original.paste(paint, mask=layer.point(lambda v: 255 if v else 0))
                x = 180+1120*state
                sheet.paste(original.resize((560, 360), Image.Resampling.NEAREST), (x, y))
                sheet.paste(row[3+state], (x+560, y))
            scores = []
            for layer, actual in zip(layers, row):
                # Compare pixel centers at native HUD resolution with zero
                # padding. No registration, dilation or bounding-box fitting.
                mask = np.asarray(layer) > 0
                result = np.asarray(actual)[2::5, 2::5, 1] > 0
                scores.append((mask & result).sum() / (mask | result).sum())
            draw.text((12, y+174), f"{scores[0]:.4f}", font=font, fill="#78d5bb")
            print(name, *(f"{value:.5f}" for value in scores))
            with test.subTest(ship=name):
                test.assertGreaterEqual(min(scores), .92, scores)
                test.assertEqual(row[3].getchannel("R").getbbox(), None)
                for part, ratio in enumerate(((1, .5), (1, 1), (.6, 0))):
                    sample = np.asarray(row[part])[:, :, 1].astype(float)
                    isolated = sample > 50
                    for other in range(3):
                        if other != part:
                            isolated &= np.asarray(row[other])[:, :, 1] == 0
                    test.assertGreater(isolated.sum(), 100)
                    for channel, factor in enumerate(ratio):
                        live = np.asarray(row[4])[:, :, channel]
                        test.assertLessEqual(abs(live[isolated]-sample[isolated]*factor).max(), 4)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


@unittest.skipUnless(os.name == "nt", "Windows WGL integration")
class FaithfulShields(unittest.TestCase):
    def test_all_ships(self):
        from tachyon.inventory import locate

        cache = Path(os.environ.get("GLIDE_SOURCES", sources.ROOT / "sources"))
        if not (cache / sources.REVISION / "GL/glext.h").exists():
            self.skipTest("Requires cached OpenGL headers and typeface")
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as directory:
            compare(self, render(Path(directory), cache))
