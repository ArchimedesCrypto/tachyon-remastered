"""Shipyard buttons, miniature surfaces and the separate SYV1 loadout stream."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import plates, shipyard_views as views, sources
from tools.lab.revisions import steam_plates


class ShipyardPreview(unittest.TestCase):
    def test_selection_is_button_art(self):
        from tachyon.inventory import locate
        from tools.studio.jake_strips import draw_key

        try:
            locate()
        except FileNotFoundError:
            self.skipTest("No retail installation")
        sheet = views.retail({"GSHP_BTN": (128, 512)})["GSHP_BTN"]
        tags = [draw_key(sheet.crop((0, y, 98, y+75)).crop((0, 0, 128, 128)), True)
                for y in (0, 75, 150)]
        self.assertEqual(tags, [0xcd372626d6a91065, 0x387ddf757a6be705, 0x7d84d8571c07a525])
        self.assertEqual(plates.SHIPYARD[0].tag, tags[2])
        self.assertFalse(set(tags).intersection(tag for _, tag, _ in views.SLOTS))
        for name, im in views.retail(views.SIZES).items():
            if name in views.TALL:
                self.assertIsNone(im.crop((0, 256, 256, 512)).getbbox(), name)
            if name == "MAKO":
                self.assertIsNone(im.crop((128, 0, 256, 256)).getbbox())

    def test_current_loadout_art(self):
        for name, (hull, bounds) in views.VIEWS.items():
            scale = 4096 // views.SIZES[name][1]
            box = tuple(v * scale for v in bounds)
            with Image.open(views.ROOT / hull / "r01/loadout.png") as source, Image.open(
                    views.ROOT / "shipyard_views/r01" / (name.lower() + ".png")) as plate:
                actual = plate.crop(box)
                expected = source.crop(source.getbbox()).resize(actual.size, Image.Resampling.LANCZOS)
                self.assertTrue(actual.tobytes() == expected.tobytes(), name)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_selection_and_surface_replay(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).exists():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            sources.prepare(root, False)
            setup = (HERE / "renderer/ui_icons_draw.cpp").read_text("utf8").split(
                "    glPixelStorei(GL_UNPACK_ROW_LENGTH", 1)[0]
            setup = setup.replace("bool active = true;\nbool plates::enabled() { return active; }",
                                  '#include "plates.cpp"\nOpenGLStruct OpenGL{};\n'
                                  'void GlideMsg(const char*,...) {}')
            fixture = root / "preview.cpp"
            fixture.write_text(setup + REPLAY, encoding="utf8")
            exe = root / "preview.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                compile_fixture(fixture, exe)
            (root / "LabArt.enabled").touch()
            (root / "LabArt.pack").write_bytes(plates.pack(steam_plates()))
            (root / views.FILENAME).write_bytes(views.pack())
            output = subprocess.check_output([exe], cwd=root, timeout=90).decode()
            print(output.strip())
            self.assertIn("Mako overrides=0 copper overrides=0", output)


REPLAY = r"""
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.SClampMode=OpenGL.TClampMode=GL_REPEAT;
    plates::present();
    assert(plates::enabled());
    TVertexStruct v[2]{};
    TTextureStruct uv[2]{};
    auto quad=[&](float x,float y,float w,float h,float z=0) {
        v[0]={x,y,z,1,x+w,y,z,1,x,y+h,z,1};
        v[1]={x,y+h,z,1,x+w,y,z,1,x+w,y+h,z,1};
    };
    auto overrideBound=[&](materials::Key key,bool blend) {
        plates::begin(key,v,uv,2,2,true,blend);
        GLint id=0;
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);
        plates::end();
        assert(glGetError()==GL_NO_ERROR);
        return GLuint(id)!=stock;
    };
    const materials::Key copper[]={
        {0xeb6837404713fdaaULL,0x4d118319,64,32,5},
        {0x5e8d0d20f063ceadULL,0x4d118319,32,16,5},
        {0x7e477c88ce53bda3ULL,0x4d118319,16,32,5}};
    // A matching texture away from the backdrop origin must not disable flight paint.
    quad(1,0,256,256);
    assert(!ui_icons::draw({0x723332a22fb2fd8cULL,0,256,256,11},v,2,uv));
    assert(plates::mapped(copper[0]));
    struct Theme { uint64_t bg,normal,selected; };
    const Theme themes[]={
        {0x723332a22fb2fd8cULL,0xcd372626d6a91065ULL,0x7d84d8571c07a525ULL},
        {0x0e37484617ed8b81ULL,0x391b960240768825ULL,0xbb00196e211d5185ULL},
        {0xc797152dc6ff5726ULL,0x9a92d13d818af1e5ULL,0xcd4c416b91d60805ULL}};
    unsigned mako=0,orange=0;
    for (auto theme:themes) {
        for (int selected:{0,1,0,1}) {
            plates::present();
            quad(0,0,256,256);
            assert(!ui_icons::draw({theme.bg,0,256,256,11},v,2,uv));
            for (int slot:{0,1}) {
                quad(30.f+slot*120,60,98,75);
                auto tag=slot==selected ? theme.selected : theme.normal;
                mako+=overrideBound({tag,0,128,128,11},true);
            }
            quad(180,96,20,3,.00345f);
            for (auto key:copper) orange+=overrideBound(key,false);
        }
    }
    printf("Mako overrides=%u copper overrides=%u\n",mako,orange);
    plates::present();
    for (auto key:copper) assert(plates::mapped(key) && overrideBound(key,false));
    // Compare every framebuffer across different selection orders and LRU evictions.
    std::vector<unsigned char> pixels(1024*1024*4);
    unsigned checks[16]{};
    for (unsigned pass=0;pass<3;++pass) {
        for (unsigned i=0;i<16;++i) {
            unsigned index=pass==0 ? i : (i*7+pass*5)%16;
            const auto& tile=shipyard_views_keys::entries[index];
            quad(176,50,float(tile.width),256);
            glClear(GL_COLOR_BUFFER_BIT);
            assert(ui_icons::draw({tile.tag,0,tile.width,256,11},v,2,uv));
            assert(ui_icons::shipyard::views.recent[0].slot==index+1);
            glReadPixels(704,h-200-1024,1024,1024,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
            auto crc=transport::checksum(pixels.data(),unsigned(pixels.size()));
            if (pass) assert(crc==checks[index]);
            else {
                for (unsigned j=0;j<i;++j) assert(crc!=checks[j]);
                checks[index]=crc;
            }
            assert(glGetError()==GL_NO_ERROR);
        }
    }
    ui_icons::release();
    plates::release();
    glDeleteTextures(1,&stock);
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""
