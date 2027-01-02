"""Wave 55 flight regressions in isolated x86 WGL contexts."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_format5_gamma_and_effects import palette
from tests.test_presentation import compile_presentation
from tests.test_renderer import INCLUDE, compile_fixture
from tests.test_wave55_skies import UPLOADS
from tools.glide import combat_vfx_keys, world_packs, worlds
from tools.glide.registry import pack_study
from tools.studio.ocf_probe import model, retail


def limbs():
    """Send the retail limb triangles and RGB texels to the private host in memory."""
    import numpy as np

    with retail() as entries:
        for stem in ("OPHELIA", "EMERALD"):
            pak = entries[stem + ".PAK"]
            pal = entries[stem + ".PAL"]
            rgb = np.frombuffer(pal.read(pal.size - 768, 768), "u1").reshape(256, 3)
            vertices, uv, faces, indices, materials = model(pak, {})[0][0]
            triangles = faces[indices == 1]
            assert triangles.shape == (32, 3) and b"ATM" in materials[1][0]
            yield np.column_stack((vertices[:, :2], uv))[triangles].astype("<f4").tobytes()
            data, = (p for n, w, h, p, _ in combat_vfx_keys.planes(pak) if "ATM" in n and w == h == 64)
            yield rgb[np.frombuffer(data, "u1")].tobytes()


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class FlightDepth(unittest.TestCase):
    def test_limb_keys(self):
        checks = set()
        with retail() as entries:
            stems = "LAVARK1 GAMILON TITAN VULCAN MALKAR5 OPHELIA SKAV3 EMERALD SAPPHIRE MARS VENUS EARTH"
            for stem in stems.split():
                pak, pal = entries[stem + ".PAK"], entries[stem + ".PAL"]
                tags = {(tag, w, h) for name, (tag, w, h) in world_packs.textures(pak, pal) if b"ATM" in name}
                self.assertTrue(tags)
                for name, w, h, data, _ in combat_vfx_keys.planes(pak):
                    if "ATM" in name:
                        tags.add((combat_vfx_keys.fnv(data.replace(b"\xff", b"\xfe")), w, h))
                for tag, w, h in tags:
                    for level in (128, 67):
                        checks.add(f"{{0x{tag:x}ULL,0x{palette(pal, level, 256):x},{w},{h},5}}")
        with tempfile.TemporaryDirectory() as work:
            src = Path(work) / "limbs.cpp"
            src.write_text('#include "orbit.h"\nint main(){ materials::Key keys[]={' +
                           ",".join(sorted(checks)) + r"""}; for(auto k:keys) {
                if(!orbit::limb(k) || orbit::identify(k)) return 1;
                k.palette^=1;
                if(orbit::limb(k)) return 2;
            }}""")
            exe = src.with_suffix(".exe")
            compile_fixture(src, exe)
            subprocess.run([exe], check=True, cwd=work, timeout=30)

    def test_independence(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "station.exe"
            compile_bridge(root, FIXTURE.split("    SetEnvironmentVariableA")[0] + STATION, exe)
            (root / "Lab_independence_base.pack").write_bytes(pack_study("independence_base"))
            subprocess.run([exe], cwd=root, check=True, timeout=90)

    def test_sky_and_limb(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            keys = []
            for slot in (*range(9, 22), 25, 26):
                path = worlds.ROOT / (worlds.MAPS[slot][0] + ".png")
                (root / f"LabWorld{slot}.pack").write_bytes(worlds.pack(slot, path))
                if slot not in (21, 26):
                    tag, pal, _, width = UPLOADS.strip().splitlines()[slot-1].split()
                    keys.append(f"{{0x{tag}ULL,0x{pal},{width},{width},5}}")
            guard = (INCLUDE / "engine_bridge.cpp").read_text().split("CloudDepth::CloudDepth")[1].split("void onFlush()")[0]
            guard = "namespace engine_bridge { struct { unsigned cloudBatches; } totals;\nCloudDepth::CloudDepth"+guard+"}\n"
            extension = (INCLUDE / "extension.py").read_text()
            start = extension.index("const bool planetPass=")
            end = extension.index(";", extension.index("CloudDepth planetDepth", start))
            policy = extension[start:end+1].replace("cabin==canopy::Original", "true")
            body = SKY.replace("// guard", policy).replace("// keys", ",".join(keys))
            exe = compile_presentation(root, guard + body)
            subprocess.run([exe], input=b"".join(limbs()), cwd=root, check=True, timeout=90)


STATION = r"""
    Instance i{};
    for (auto& a:catalog::assemblies) if (!strcmp(a.ocf,"INDPNDCE.OCF")) {
        auto slot=load(a.packFile);
        CHECK(slot && a.count==137);
        i.asset=assemblyAsset(a,&slot->mesh);
    }
    CHECK(i.asset.mesh);
    i.objectPtr=i.modelPtr=1;
    i.cx=320; i.cy=240; i.focal=686.21f; i.nearZ=1;
    i.mat[0]=i.mat[4]=i.mat[8]=1;
    i.pos[1]=1160;
    presentation::active.wide=true;
    presentation::WorldView view(false,true);
    glViewport(0,0,3840,2160);
    const auto study=i.asset.study;
    for (float distance:{4800.f,6000.f,6500.f,7750.f,8000.f}) {
        // Exercise both real packet levels even if LOD hysteresis retains Near.
        if (distance==8000) const_cast<Resident*>(i.asset.mesh)->threshold=10000;
        i.pos[2]=distance;
        auto capture=[&](float farPlane,DrawTrace& trace) {
            i.farZ=farPlane;
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            BatchScope batch(i);
            batch.submit(i,false,true,&trace);
            std::vector<unsigned> rgb(3840*2160);
            glReadPixels(0,0,3840,2160,GL_RGBA,GL_UNSIGNED_BYTE,rgb.data());
            return rgb;
        };
        DrawTrace ref{},actual{};
        i.asset.study=nullptr;
        auto full=capture(32768,ref);
        i.asset.study=study;
        auto frame=capture(7500,actual);
        unsigned changed=0,lit=0;
        for (size_t j=0;j<full.size();++j) {
            changed+=frame[j]!=full[j];
            lit+=(full[j]&0xffffff)!=0;
        }
        printf("z=%g LOD=%d triangles=%u lit=%u changed=%u\n",
               distance,actual.level,actual.triangles,lit,changed);
        CHECK(actual.triangles==(distance==8000 ? 7352 : 77496) && actual.triangles==ref.triangles && lit>100000);
        CHECK(distance<6500 || actual.farMask);
        CHECK(!changed && glGetError()==GL_NO_ERROR);
    }
}
"""


SKY = r"""
RenderStruct OGLRender{};
#undef near
#include "worlds.cpp"
#include <io.h>
#include <fcntl.h>
struct Limb {
    float points[32][3][4];
    BYTE rgb[64*64*3];
} cards[2];
static void inspectSwap(HDC) {}
static std::vector<unsigned> pixels() {
    std::vector<unsigned> data(3840*2160);
    glReadPixels(0,0,3840,2160,GL_RGBA,GL_UNSIGNED_BYTE,data.data());
    return data;
}

static void diagonal(materials::Key key,bool wide,bool flipX,bool flipY) {
    using namespace presentation;
    active.wide=wide;
    flight=widePlate=true;
    glViewport(offset(),0,2880,2160);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    glDisable(GL_BLEND);
    glDisable(GL_TEXTURE_2D);
    glDepthMask(GL_FALSE);
    // Clipped BLUGRN1 edge 19--18, mirrored into all four corners. Its
    // untextured neighbor used to paint over the expanded nebula.
    auto x=[&](float u){return flipX ? 640-u : u;};
    auto y=[&](float v){return flipY ? 480-v : v;};
    TVertexStruct patch{x(1),y(193),0,1,x(177),y(323),0,1,x(177),y(92),0,1};
    TVertexStruct space{x(1),y(193),0,1,x(177),y(323),0,1,x(1),y(479),0,1};
    TTextureStruct uv{.0005f,.83f,0,1,.0005f,.9995f,0,1,.239f,.774f,0,1};
    TColorStruct black{};
    OpenGL.Texture=true;
    bool sky=false;
    {
        bool spatial=worldBatch(key,&patch,1,false,true,sky);
        WorldView view(sky,spatial,true);
        assert(worlds::draw(key,&patch,&uv,1));
    }
    auto before=pixels();
    OpenGL.Texture=false;
    auto surround=[&](bool classify) {
        bool spatial=worldBatch({},&space,1,false,true,sky,&black);
        WorldView view(classify && sky,spatial,true);
        glColor3f(0,0,0);
        glBegin(GL_TRIANGLES);
        glVertex3fv(&space.ax); glVertex3fv(&space.bx); glVertex3fv(&space.cx);
        glEnd();
    };
    surround(true);
    auto after=pixels();
    surround(false); // Negative control with the old world projection.
    auto old=pixels();
    unsigned lost=0,legacy=0,lit=0;
    for (size_t i=0;i<before.size();++i) if (before[i]&0xffffff) {
        ++lit;
        lost+=before[i]!=after[i];
        legacy+=before[i]!=old[i];
    }
    printf("slot=%d wide=%d corner=%d%d sky=%u legacy=%u lost=%u\n",
           orbit::identify(key),wide,flipX,flipY,lit,legacy,lost);
    assert(lit && !lost && (!wide || orbit::identify(key)!=orbit::Nereus || legacy>1000) && !glGetError());
    glDepthMask(GL_TRUE);
}

static void planet(orbit::Kind kind,materials::Key material,bool first,float q) {
    glViewport(0,0,2880,2160);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    auto hull=[] {
        glDepthFunc(GL_LEQUAL);
        glDisable(GL_BLEND);
        glColor3f(1,0,0);
        glBegin(GL_QUADS);
        for (float y:{220.f,260.f}) {
            float l=y==220 ? 200.f : 440.f;
            glVertex3f(l,y,1.f/32768); glVertex3f(640-l,y,1.f/32768);
        }
        glEnd();
    };
    if (first) hull();
    orbit::Body b{};
    b.center={0,0,-12000}; b.radius=1600;
    b.east={1,0,0}; b.north={0,1,0}; b.prime={0,0,1};
    glDepthFunc(GL_ALWAYS);
    assert(worlds::submit(kind,b));
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    OpenGL.Texture=true;
    auto& card=cards[kind==orbit::Emerald];
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,0);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,64,64,0,GL_RGB,GL_UNSIGNED_BYTE,card.rgb);
    TVertexStruct v[32]{};
    for (auto& t:v) t.az=t.bz=t.cz=q;
    OGLRender.TVertex=v;
    OGLRender.NumberOfTriangles=32;
    auto draw=[&] {
        glColor4f(1,1,1,1);
        glBegin(GL_TRIANGLES);
        for (auto& tri:card.points) for (auto& p:tri) {
            glTexCoord2fv(p+2);
            glVertex3f(320+9.15f*p[0],240-9.15f*p[1],q);
        }
        glEnd();
    };
    {
        const bool remaster=true,use_two_tex=false,sheet=false,opaqueWorld=false;
        // guard
        assert(limb && glIsEnabled(GL_DEPTH_TEST));
        GLboolean mask;
        glGetBooleanv(GL_DEPTH_WRITEMASK,&mask);
        assert(!mask);
        draw();
    }
    glDisable(GL_TEXTURE_2D);
    if (!first) hull();
    auto frame=pixels();
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_BLEND);
    glDepthFunc(GL_ALWAYS);
    draw();
    glDisable(GL_TEXTURE_2D);
    auto legacy=pixels();
    unsigned overwritten=0,old=0;
    for (int y=990;y<1170;++y) for (int x=900;x<1980;++x) {
        overwritten+=(frame[y*3840+x]&0xffffff)!=255;
        old+=(legacy[y*3840+x]&0xffffff)!=255;
    }
    assert(old>1000 && !overwritten && !glGetError());
    printf("planet=%d first=%d q=%g legacy=%u overwritten=%u\n",kind,first,q,old,overwritten);
}

int main() {
    using namespace presentation;
    desktopWidth=3840; desktopHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=0;
    HWND child{}; HGLRC rc{}; HDC dc{};
    assert(tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
    printf("%s\n",glGetString(GL_RENDERER));
    glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW); glLoadIdentity();
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL);
    _setmode(_fileno(stdin),_O_BINARY);
    assert(fread(cards,1,sizeof cards,stdin)==sizeof cards);
    const materials::Key keys[]={// keys
    };
    for (auto key:keys) for (bool wide:{false,true}) for (bool x:{false,true}) for (bool y:{false,true})
        diagonal(key,wide,x,y);
    for (bool first:{false,true}) for (float q:{.0002f,1.f}) {
        planet(orbit::Ophelia,{0xa6ada186824ce5b9ULL,0x81f599f1,64,64,5},first,q);
        planet(orbit::Emerald,{0x6b25d0b075942b2dULL,0x811a4634,64,64,5},first,q);
    }
    worlds::release(); scene::release(); target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}
"""
