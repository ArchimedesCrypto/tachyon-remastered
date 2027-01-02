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
                assert (width, height, family, part) == (w, h, effect, 4 if effect == 6 else 0)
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

    @unittest.skipUnless(os.name == "nt", "requires x86 WGL and retail archive")
    def test_option_b(self):
        from tests.test_fleet_runtime import archive_path
        from tools.glide import sources
        from tools.probe import compiler_environment
        from tests.test_widescreen_subscreens import INCLUDES
        from tools.studio.ocf_probe import retail
        if not archive_path():
            self.skipTest("Retail archive unavailable")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with retail() as entries:
                cases = native_cases(entries, root)
            sources.prepare(root, False)
            setup = (ROOT/"tests/renderer/presentation.cpp").read_text().split("static void inspectSwap(HDC dc) {")[0]
            setup, count = re.subn(r"namespace bolts .*", '#include "bolts.cpp"', setup)
            self.assertEqual(count, 1)
            src = root/"exercise.cpp"
            src.write_text(setup + INCLUDES + NATIVE.replace("// cases", cases))
            exe = root/"exercise.exe"
            env = compiler_environment()
            subprocess.run([shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/std:c++14",
                            "/DWIN32", "/D_WINDOWS", "/DCPPDLL", "/I"+str(kit.HERE), "/I"+str(root),
                            "/I"+str(root/"platform/windows"), str(src)], cwd=root, env=env, check=True, timeout=240)
            subprocess.run([exe, archive_path()], cwd=root, timeout=150, check=True)


def native_cases(entries, root):
    import numpy as np
    from tests.test_format5_gamma_and_effects import LEVELS, palette
    from tools.studio.ocf_probe import model

    class RGB:
        size = 768

        def __init__(self, rgb):
            self.rgb = rgb

        def read(self, offset, size):
            return self.rgb[offset:offset+size]

    colors = set()
    for stem in ("ALLASER MISSILES WEAPMISC TORPEDOS " + " ".join(kit.GROUPS[1:7])).split():
        if pal := entries.get(stem+".PAL"):
            colors.add(pal.read(pal.size-768, 768))
        if pak := entries.get(stem+".PAK"):
            colors.update(p for *_, p in kit.planes(pak) if p)
    for stem in ("EXPLODE", "FIRE"):
        pal = entries[stem+".PAL"]
        colors.add(bytes(3)+pal.read(pal.size-765, 765))
    hashes = {tuple(palette(RGB(p), b, 256) for b in LEVELS) for p in colors}
    assert (0xc55a2b40, 0x4921afa9, 0x4b3e682d, 0x6fd94e5e) in hashes
    assert (0xd1913432, 0xb76be45c, 0x0184e32f, 0x5f3e3da9) in hashes
    checks = ["static const unsigned palettes[][4]={"]
    checks.extend("{"+",".join(map(hex, row))+"}," for row in sorted(hashes))
    checks.append("}; verifyPalettes(argv[1],palettes);")
    keys = flight_vfx.signatures(entries)
    for stem in "BFLASH BFLASH_A FLASH03 FIRE FIRE2 SMOKE WHT_SMK TORPBLST".split():
        variants = {kit.fnv(data.translate(table))
                    for _, _, _, data, rgb in kit.planes(entries[stem+".PAK"])
                    for table in kit.remaps(rgb, None)}
        assert any(tag in keys and keys[tag][2] == 4 for tag in variants), stem
    assert not any(k in keys for _, (k, _, _) in kit.world_packs.textures(entries["RINGS.PAK"]))
    for stem in ("PLASBOLT", "PLASCHRG"):
        pak = entries[stem+".PAK"]
        assert all(a == 0 for *_, materials in model(pak, {})[0] for _, a, _, _ in materials)
        assert not any(k in keys for _, (k, _, _) in kit.world_packs.textures(
            pak, entries[stem+".PAL"], per_texture=True))

    # Replay retail face/UV data at the surveyed batch sizes. The capture
    # retained counts, not vertices, so project the meshes in a test camera.
    with (root/"faces.bin").open("wb") as out:
        for stem, prefix, count, effect in (("SHIELD3", "SHLD3", 53, 6), ("SHIELD6", "SHLD6", 60, 6),
                                             ("ROKTPLAS", "PTHST", 4, 3), ("EXPLODE3", "EXP03", 6, 4)):
            pak = entries[stem+".PAK"]
            name, w, h, data, _ = next(row for row in kit.planes(pak) if row[0].startswith(prefix))
            tag = kit.fnv(data)
            assert keys[tag][:3] == (w, h, effect)
            pal = palette(entries[kit.palette_name(stem)+".PAL"], 128, 256)
            if effect != 4:
                xyz, uv, faces, ids, materials = model(pak, {})[0][0]
                slot = next(i for i, m in enumerate(materials) if m[0].startswith(name.encode()))
                indices = faces[ids == slot][:count]
                assert len(indices) == count
                x, y, z = xyz[indices].T
                if effect == 3:
                    x, y, z = z+5.8, x+y, x-y
                q = 1/(50-z)
                np.stack([320+3000*x*q, 240+3000*y*q, q, uv[indices][:,:,0].T*q,
                          uv[indices][:,:,1].T*q]).T.astype("<f4").tofile(out)
            checks.append(f"batch({{0x{tag:x}ULL,0x{pal:x},{w},{h},5}},{count},{effect});")
    return "\n".join(checks)


NATIVE = r"""
static void inspectSwap(HDC) {}
static TVertexStruct v[256];
static TColorStruct c[256];
static TTextureStruct t[256];
static FILE* faces;

template<size_t N>
void verifyPalettes(const char* path,const unsigned (&rows)[N][4]) {
    volatile unsigned slider=67;
    gamma_alias::slider()=&slider;
    unsigned i=0;
    for (unsigned b:{67,128,0,255}) {
        slider=b;
        gamma_alias::load(b,path,false);
        for (auto& row:rows) {
            unsigned char data[64]={1};
            materials::upload(1,8,8,5,row[i],data,sizeof(data));
            materials::select(1);
            auto id=materials::selectedPalette();
            if (id.canonical!=row[1]) fprintf(stderr,"b=%u raw=%08x got=%08x want=%08x\n",
                                               b,id.raw,id.canonical,row[1]);
            assert(id.raw==row[i] && id.canonical==row[1] && data[0]==1);
        }
        printf("brightness %u: %u palette variants\n",b,unsigned(N));
        ++i;
    }
    gamma_alias::slider()=nullptr;
}

void card(int i,float x,float y,float size,float q) {
    v[i]={x,y,q,1,x+size,y,q,1,x,y+size,q,1};
    v[i+1]={x,y+size,q,1,x+size,y,q,1,x+size,y+size,q,1};
    t[i]={0,0,0,1,1,0,0,1,0,1,0,1};
    t[i+1]={0,1,0,1,1,0,0,1,1,1,0,1};
}

void verifyState(bool lit) {
    GLint program,src,dst,depth;
    GLboolean write;
    glGetIntegerv(GL_CURRENT_PROGRAM,&program);
    glGetIntegerv(GL_BLEND_SRC,&src);
    glGetIntegerv(GL_BLEND_DST,&dst);
    glGetIntegerv(GL_DEPTH_FUNC,&depth);
    glGetBooleanv(GL_DEPTH_WRITEMASK,&write);
    assert(!program && !write && depth==GL_LESS && glIsEnabled(GL_DEPTH_TEST));
    assert(glIsEnabled(GL_BLEND) && src==GL_SRC_ALPHA && dst==GL_ONE);
    static unsigned char rgb[1024*1024*3];
    glReadPixels(1408,568,1024,1024,GL_RGB,GL_UNSIGNED_BYTE,rgb);
    bool seen=false;
    for (auto channel:rgb) seen|=channel!=0;
    assert(glGetError()==GL_NO_ERROR && lit==seen);
}

void lasers() {
    using namespace bolts;
    assert(!airframe::available() && !scene::api.programInfo);
    for (auto& f:profile) for (auto tag:{f.trail,f.tip,f.halo}) {
        bool trail=tag==f.trail,tip=tag==f.tip;
        int n=trail ? 24 : 2;
        materials::Key key{tag,0x5281eb61,16,16,5};
        float size=float((tip ? f.tipMin+f.tipMax : f.haloMin+f.haloMax)*registration::focal/100/sqrt(2.));
        card(0,320-size/2,240-size/2,size,.02f);
        if (trail) for (int j=0;j<n;++j) {
            double angle=j*.5235987756, half=(f.shortLimit+f.longLimit)*.25;
            Vec center{0,.25*cos(angle),-50+.25*sin(angle)};
            auto a=project(center-Vec{half,0,0}),b=project(center),d=project(center+Vec{half,0,0});
            v[j]={float(a.x),float(a.y),float(a.z),1,float(b.x),float(b.y),float(b.z),1,
                  float(d.x),float(d.y),float(d.z),1};
            t[j]=t[0];
        }
        glClear(GL_COLOR_BUFFER_BIT);
        presentation::remastered()=false;
        assert(!draw(key,v,c,t,n));
        presentation::remastered()=true;
        glDepthMask(GL_TRUE);
        assert(!draw(key,v,c,t,n));
        glDepthMask(GL_FALSE);
        verifyState(false);
        assert(draw(key,v,c,t,n));
        verifyState(true);
    }
    printf("15 laser passes\n");
}

void batch(materials::Key k,int n,int effect) {
    using namespace driver_effects;
    assert(combatKey(k) && combatKey(k)->effect==effect);
    if (effect==4) {
        for (int i=0;i<n;i+=2) card(i,230.f+i*32,210,54,.02f+.001f*i);
    } else for (int i=0;i<n;++i) {
        float p[3][5];
        assert(fread(p,sizeof(p),1,faces)==1);
        auto a=p[0],b=p[1],d=p[2];
        v[i]={a[0],a[1],a[2],1,b[0],b[1],b[2],1,d[0],d[1],d[2],1};
        t[i]={a[3],a[4],0,a[2],b[3],b[4],0,b[2],d[3],d[4],0,d[2]};
        c[i].aa=.45f;
    }
    glClear(GL_COLOR_BUFFER_BIT);
    presentation::remastered()=false;
    assert(!begin(k,v,c,t,n));
    presentation::remastered()=true;
    assert(!begin({},v,c,t,n));
    assert(!begin(k,v,c,t,effect==6 ? 257 : 3));
    float q=t[n-1].coow;
    t[n-1].coow=0;
    assert(!begin(k,v,c,t,n));
    t[n-1].coow=q;
    verifyState(false);
    assert(begin(k,v,c,t,n));
    glBegin(GL_TRIANGLES);
    for (int i=0;i<n;++i) {
        glColor4fv(&c[i].ar); glTexCoord4fv(&t[i].as); glVertex4fv(&v[i].ax);
        glColor4fv(&c[i].br); glTexCoord4fv(&t[i].bs); glVertex4fv(&v[i].bx);
        glColor4fv(&c[i].cr); glTexCoord4fv(&t[i].cs); glVertex4fv(&v[i].cx);
    }
    glEnd();
    end();
    verifyState(true);
    printf("effect %d: %d triangles\n",effect,n);
}

int main(int argc,char** argv) {
    static_assert(sizeof(void*)==4,"x86");
    _set_error_mode(_OUT_TO_STDERR);
    desktopWidth=OpenGL.WindowWidth=3840;
    desktopHeight=OpenGL.WindowHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.SrcBlend=GL_SRC_ALPHA; OpenGL.DstBlend=GL_ONE;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(argc==2 && presentation::tryContext(nullptr,3840,child,dc,rc));
    printf("x86 %s\n",glGetString(GL_RENDERER));
    glViewport(0,0,3840,2160);
    glOrtho(0,640,480,0,-1,1);
    glEnable(GL_DEPTH_TEST);
    glClear(GL_DEPTH_BUFFER_BIT);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    for (auto& color:c) color={1,1,1,1,1,1,1,1,1,1,1,1};
    lasers();
    faces=fopen("faces.bin","rb");
    assert(faces);
    // cases
    fclose(faces);
    bolts::release();
    materials::release();
    scene::release();
    presentation::target.release();
    assert(glGetError()==GL_NO_ERROR);
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}
"""
