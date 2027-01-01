"""Exercise the pinned driver patch and its dispatch without a retail installation."""

from hashlib import sha256
from itertools import combinations
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tests.test_renderer import compile_fixture
from tools.glide import extension, media_pack, plates, sources, ui_icons
from tools.lab import revisions


class DriverIntegrationTests(unittest.TestCase):
    def test_pinned_sources(self):
        revision = extension.revision()
        for name in (
            "frontend_keys.h", "frontend_screens.h", "frontend_screens.cpp",
            "combat_vfx.h", "combat_vfx_keys.h", "fleet_drives.h", "shipyard_views_keys.h", "ui_widgets_keys.h",
            "sky_keys.h", "sky_shader.h", "gate_effects.h", "driver_effects.h", "driver_effects.cpp",
        ):
            self.assertEqual(extension.SOURCES.count(name), 1)
            self.assertEqual(revision[name], sha256((extension.HERE / name).read_bytes()).hexdigest())

    def test_disjoint_material_tables(self):
        tables = {}
        for name in (
            "deck", "map_keys", "terminal_keys", "frontend_keys", "sky_keys", "portrait_keys",
            "encyclopedia_keys",
        ):
            source = (extension.HERE / (name + ".h")).read_text("utf8")
            # Repeated tiles within a single family are intentional.
            tags = {int(tag, 16) for tag in re.findall(r"0x([\da-f]+)ULL\b", source, re.I)}
            self.assertTrue(tags, name)
            tables[name] = tags
        # Compare dispatch keys after alias resolution. misc_2d is split between packs.
        tables["icons"] = {tag for _, tag, _ in ui_icons.SLOTS}
        tables["media"] = {tag for _, tag, _ in media_pack.SLOTS} | {media_pack.FINA_CLEAR}
        self.assertEqual(len(tables["icons"]), 171)
        self.assertEqual(len(tables["media"]), 291)
        self.assertEqual(len(set.union(*tables.values())), 1822)
        art = revisions.steam_plates()
        self.assertIn(plates.SHIPYARD[0], art)
        self.assertIn(plates.SHIPYARD[1].tag, tables["icons"])
        tables["plates"] = {p.tag for p in art} | {a[0] for p in art for a in p.aliases}
        for name, count in (("world_keys", 23974), ("effect_keys", 107), ("ui_widgets_keys", 99)):
            # Only the first word is a texture key. World ownership masks follow it.
            source = (extension.HERE / (name + ".h")).read_text()
            tags = re.findall(r"0x([0-9a-f]{16})ULL,\s*\d+,\s*\d+,", source)
            tables[name] = {int(tag, 16) for tag in tags}
            self.assertEqual(len(tables[name]), count, name)
        for name in ("shipyard_views_keys", "combat_vfx_keys"):
            tags = re.findall(r"0x([0-9a-f]+)ULL", (extension.HERE / (name + ".h")).read_text())
            self.assertEqual(len(set(tags)), 2494 if name.startswith("combat") else 16)
            tables[name] = {int(tag, 16) for tag in tags}
            for path in extension.HERE.glob("*.h"):
                if path.stem != name:
                    self.assertFalse(set(tags) & set(re.findall(r"0x([0-9a-f]+)ULL", path.read_text())), path)
        # Debriefing and the map intentionally share the three NAV3 states
        # in each theme. No other cross-screen identity may overlap.
        nav3 = set()
        for line in (extension.HERE / "terminal_keys.h").read_text().splitlines():
            if "NAVBTN3" in line or "NAV_BTN3" in line:
                nav3.update(int(t, 16) for t in re.findall(r"0x([0-9a-f]+)ULL", line)[:3])
        self.assertEqual(len(nav3), 9)
        self.assertEqual(tables["terminal_keys"] & tables["map_keys"], nav3)
        tables["terminal_keys"] -= nav3
        for a, b in combinations(tables, 2):
            self.assertFalse(tables[a] & tables[b], (a, b, tables[a] & tables[b]))

    def test_existing_stream_slots(self):
        for module, count, digest in (
            (media_pack, 194, "a996fedeb51196f049e86fcc6b4aff97914d730be16e9860d9892da8f15adb4e"),
            (ui_icons, 122, "f59d77ac1a0405c4589159abdf757376d3d40168f4fac7bc760e7f25c86bdcc8"),
        ):
            table = b"".join(module.ENTRY.pack(tag, slot, 0)
                             for slot, (_, tag, _) in enumerate(module.SLOTS[:count], 1))
            self.assertEqual(sha256(table).hexdigest(), digest)

    def test_stock_draw_precedes_overlay_and_context_outlives_release(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).is_file():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            stage = Path(work) / "driver"
            sources.unpack(sources.ARCHIVE.read(cache, False), stage)
            extension.integrate(stage)
            source = (stage / "GLRender.cpp").read_text("latin1").split("void RenderAddTriangle(")[0]
            for call in ("frontend_screens::submit(", "terminal_screens::draw(", "driver_effects::begin(",
                         "glDrawArrays(", "if (shaded) driver_effects::end()", "plates::end()",
                         "if (overlay != frontend::Screen::Count) frontend::render(overlay)"):
                _, found, source = source.partition(call)
                self.assertTrue(found, call)
            cache_source = (stage / "TexDB.cpp").read_text("latin1")
            destructor = cache_source.split("TexDB::Record::~Record", 1)[1]
            self.assertLess(destructor.index("materials::forget(texNum)"), destructor.index("glDeleteTextures"))
            clip = (stage / "grguMisc.cpp").read_text("latin1").split("grClipWindow(", 1)[1]
            for field in ("ClipMinX", "ClipMaxX", "ClipMinY", "ClipMaxY"):
                self.assertIn("Glide.State." + field + " !=", clip.split("placement::flush();", 1)[0])
            self.assertLess(clip.index("placement::flush();"), clip.index("Glide.State.ClipMinX = minx"))
            close = (stage / "grguSstGlide.cpp").read_text("latin1")
            self.assertLess(close.index("materials::release();"), close.index("FinaliseOpenGLWindow( );"))
            materials = (stage / "materials.cpp").read_text("utf8")
            release, present = materials.split("void present()")
            self.assertIn("frontend_screens::release();", release)
            self.assertIn("driver_effects::release();", release)
            self.assertIn("frontend_screens::present();", present)

    def test_material_names_retire_with_texture_records(self):
        # Exercise the production upload and selection paths with monotonically
        # increasing GL names. Only two names are live at any given time.
        source = (extension.HERE / "materials.cpp").read_text("utf8")
        functions = source[source.index("void upload("):source.index("void batch(")]
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            fixture = root / "churn.cpp"
            fixture.write_text(r"""
#include <cassert>
#include <map>
#include "layout.h"
#include "plates.h"
namespace presentation { Layout active{}; }
bool plates::requested() { return true; }
namespace materials {
constexpr int GR_TEXFMT_16BIT=8;
bool enabled() { return false; }
std::map<unsigned,Key> identifiers;
Key current{};
""" + functions + r"""
}
int main() {
    using namespace materials;
    unsigned char data[]={42};
    upload(1,1,1,5,123,data,1);
    for (unsigned i=2;i<=20000;++i) {
        upload(i,1,1,5,i,data,1);
        select(i);
        assert(current.palette==i && current.tag);
        forget(i);
        select(i);
        assert(!current.tag);
    }
    select(1);
    assert(current.palette==123 && current.tag);
}
""", encoding="ascii")
            exe = root / ("churn.exe" if os.name == "nt" else "churn")
            compile_fixture(fixture, exe)
            subprocess.run([str(exe)], check=True, cwd=root, timeout=10)

    def test_driver_dispatch(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            # Compile the actual bridge against a recording context.
            shutil.copyfile(extension.HERE / "driver_effects.cpp", root / "driver_effects.cpp")
            (root / "scene.h").write_text(STUB, encoding="ascii")
            (root / "GLRender.h").touch()
            fixture = root / "main.cpp"
            fixture.write_text(FIXTURE, encoding="ascii")
            exe = root / ("driver.exe" if os.name == "nt" else "driver")
            compile_fixture(fixture, exe)
            subprocess.run([str(exe)], check=True, cwd=root, timeout=10)


STUB = r"""
#include <cassert>
#include <cstring>
using GLuint=unsigned;
using DWORD=unsigned;
constexpr int GL_FOG=1, GR_ORIGIN_UPPER_LEFT=0;
bool glIsEnabled(int) { return false; }
struct { int WindowWidth=640, WindowHeight=480; struct { int OriginInformation=0; } State; } Glide;
struct TVertexStruct { float ax,ay,az,bx,by,bz,cx,cy,cz; };
struct TTextureStruct { float as,at,aoow,bs,bt,boow,cs,ct,coow; };
struct TColorStruct { float ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
bool enabled=false, fail=false, optOut=true;
unsigned bound=0, deleted=0, compiled=0;
DWORD GetEnvironmentVariableA(const char* key,char* value,DWORD size) {
    const bool sky=std::strcmp(key,"TACHYON_SKY")==0;
    if (!(sky ? optOut : enabled && std::strcmp(key,"TACHYON_GATE")==0)) return 0;
    const char* text=sky ? "0" : "abcd,64,64,3,0.5,0.25";
    assert(std::strlen(text)<size);
    std::strcpy(value,text);
    return std::strlen(text);
}
namespace scene {
bool backBuffer() { return !bound; }
struct Api {
    bool load() { return true; }
    unsigned program(const char*,const char*) { ++compiled; return fail ? 0 : compiled; }
    int uniform(unsigned,const char*) { return 1; }
    void use(unsigned id) { bound=id; }
    void setInt(int,int) { assert(bound); }
    void setFloat(int,float) { assert(bound); }
    void setVector(int,float,float,float) { assert(bound); }
    void deleteProgram(unsigned id) { assert(id && !bound); ++deleted; }
};
}
"""

FIXTURE = r"""
#include "driver_effects.cpp"
namespace drive { bool boostCard(const light::Bounds&,float&) { return true; } }
namespace bolts { bool projectileCard(const light::Bounds&,bool,float&) { return true; } }
int main() {
    constexpr float f=240.f/255;
    TColorStruct tone{f,f,f,1,f,f,f,1,f,f,f,1}, colors[]={tone,tone};
    TVertexStruct v[2];
    auto quad=[&](float x,float y,float r,float b,float z) {
        v[0]={x,y,z,r,y,z,x,b,z};
        v[1]={x,b,z,r,y,z,r,b,z};
    };
    for (unsigned p=0;p<frontend::count;++p) {
        auto submit=[&](unsigned i,bool eligible=true) {
            unsigned w=i%3==2 ? 128 : 256;
            float x=(i%3)*256,y=(i/3)*256;
            quad(x,y,x+w,i<3 ? 256 : 480,0);
            return frontend_screens::submit({frontend::sheets[p].tags[i],0,w,256,11},v,colors,2,eligible);
        };
        for (unsigned i=0;i<6;++i) assert(submit(i,i!=3)==frontend::Screen::Count);
        for (unsigned i=0;i<5;++i) assert(submit(i)==frontend::Screen::Count);
        frontend_screens::release();
        assert(submit(5)==frontend::Screen::Count);
        for (unsigned i=0;i<5;++i) assert(submit(i)==frontend::Screen::Count);
        assert(submit(5)==static_cast<frontend::Screen>(p));
        frontend_screens::present();
    }
    using namespace driver_effects;
    TTextureStruct uv[]={{0,0,1,1,0,1,0,1,1},{0,1,1,1,0,1,1,1,1}};
    materials::Key skyKey{sky::entries[0].tag,0,256,256,11}, gate{0xabcd,0,64,64,11};
    quad(10,10,310,310,0);
    assert(!begin(skyKey,v,colors,uv,2) && !compiled);
    release();
    optOut=false;
    enabled=fail=true;
    assert(!begin(skyKey,v,colors,uv,2) && !bound && compiled==2);
    release();
    fail=false;
    assert(!begin({123,0,64,64,11},v,colors,uv,2) && !bound);
    assert(begin(skyKey,v,colors,uv,2) && bound==3);
    end();
    assert(!begin(gate,v,colors,uv,2) && !bound);
    quad(10,10,110,110,.25f);
    assert(begin(gate,v,colors,uv,2) && bound==4);
    end();
    release();
    release();
    assert(!bound && deleted==2);
    optOut=true;
    enabled=false;
    fail=true;
    const auto& s=combat_vfx::keys[0];
    materials::Key combat{s.tag,123,unsigned(s.width),unsigned(s.height),5};
    assert(!begin(combat,v,colors,uv,2) && !bound && compiled==5);
    release();
}
"""
