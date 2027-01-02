"""Private WGL replay and in-memory silhouette audit for the training range."""

from pathlib import Path
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

from tools.glide import build, combat_vfx_keys as kit, registry, sources, world_packs as world
from tools.studio import flight_vfx
from tools.probe import compiler_environment
from tests.test_world_hulls_runtime import replay, archive_path, INCLUDE, HERE

OUTPUT = INCLUDE.parents[1] / ".local/vfx-preview"
MODELS = (*world.DEPLOYED, "merc_piranha", "bora_miner", "nav_buoy")

# Use the actual x86 placement and effects code. Upload the original RGB
# planes over stdin only. No game data is needed by the shipped shaders.
FIXTURE = r"""

// Keep the real packed hull's W buffer. Replay its child at the joint
// depth, with the 21.017-unit billboard at the same focal length.
void beaconOverHull(float distance) {
    const float q=1/distance, r=10.5085f*686.21f*q;
    float x=320-r,X=320+r,y=240-r,Y=240+r;
    TVertexStruct v[]={{x,y,q,1,X,y,q,1,x,Y,q,1},{x,Y,q,1,X,y,q,1,X,Y,q,1}};
    TTextureStruct uv[]={{0,0,0,q,q,0,0,q,0,q,0,q},{0,q,0,q,q,0,0,q,q,q,0,q}};
    TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1}, colors[]={white,white};
    materials::Key key{0xa3ad233b0d78ba2fULL,0x822e6927,64,64,5};
    int radius=int(r*4.5f), n=2*radius+2;
    std::vector<unsigned> before(n*n),after(n*n);
    std::vector<float> depth(n*n);
    auto read=[&](unsigned* p) {
        glReadPixels(1440-radius,1080-radius,n,n,GL_RGBA,GL_UNSIGNED_BYTE,p);
    };
    read(before.data());
    glReadPixels(1440-radius,1080-radius,n,n,GL_DEPTH_COMPONENT,GL_FLOAT,depth.data());
    glPushAttrib(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_CURRENT_BIT);
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_FALSE);
    glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    assert(driver_effects::begin(key,v,colors,uv,2));
    glColor4f(1,1,1,1);
    glBegin(GL_TRIANGLES);
    for (int i=0;i<2;i++) {
        auto& t=uv[i];
        glTexCoord4f(t.as,t.at,0,q); glVertex3fv(&v[i].ax);
        glTexCoord4f(t.bs,t.bt,0,q); glVertex3fv(&v[i].bx);
        glTexCoord4f(t.cs,t.ct,0,q); glVertex3fv(&v[i].cx);
    }
    glEnd();
    driver_effects::end();
    glPopAttrib();
    read(after.data());
    int bright[2]={},halo[2]={},protectedPixels=0,rim=0;
    for (int i=0;i<n*n;++i) {
        if (depth[i]<.5f-.5f*q-1e-6f) {
            assert(before[i]==after[i]);
            ++protectedPixels;
        }
        if (before[i]&0xffffff) continue;
        const auto* p=(const BYTE*)&after[i];
        if (p[0]>=230 && p[1]>=240 && p[2]>=250) ++bright[i/n>=radius];
        // The center can be entirely behind the hub. Measure exposed
        // cool halo separately from the saturated core on large cards.
        if (p[0]>=20 && p[2]>p[1] && p[1]>p[0]) ++halo[i/n>=radius];
        if (p[0]>20 && p[1]<10 && p[2]<5) ++rim;
    }
    printf("Buoy distance %.1f white=%d/%d rim=%d protected=%d\n",
           distance,bright[0],bright[1],rim,protectedPixels);
    fflush(stdout);
    printf("Cool halo %d/%d, ring coverage %.3f\n",halo[0],halo[1],double(rim)/(radius*radius));
    assert(halo[0]>100 && halo[1]>100 && protectedPixels>100);
    assert(bright[0]+bright[1]<.01*radius*radius);
    // At distance 50 the warm rim covered 155468 pixels at radius 648.
    assert(rim>.90*(155468./(648*648))*radius*radius);
    assert(glGetError()==GL_NO_ERROR);
}

void sample(FILE* out) {
    int count;
    assert(fread(&count,4,1,stdin)==1);
    struct Layer {
        materials::Key key{};
        std::vector<TVertexStruct> v;
        std::vector<TTextureStruct> uv;
        GLuint texture;
    };
    std::vector<Layer> layers(count);
    for (auto& l:layers) {
        unsigned n;
        auto& k=l.key;
        assert(fread(&k.tag,8,1,stdin)==1 && fread(&n,4,1,stdin)==1);
        k.palette=count==1 ? 0x822e6927 : 123;
        k.width=k.height=count==1 ? 64 : 32;
        k.format=5;
        l.v.resize(n);
        l.uv.resize(n);
        assert(fread(l.v.data(),sizeof(TVertexStruct),n,stdin)==n);
        assert(fread(l.uv.data(),sizeof(TTextureStruct),n,stdin)==n);
        std::vector<unsigned char> rgb(k.width*k.height*3);
        assert(fread(rgb.data(),1,rgb.size(),stdin)==rgb.size());
        glGenTextures(1,&l.texture);
        glBindTexture(GL_TEXTURE_2D,l.texture);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGB,k.width,k.height,0,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    }
    constexpr int W=1536,H=576;
    glViewport(0,0,W,H);
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glDisable(GL_DITHER);
    auto draw=[&](bool modern,float alpha,bool save) {
        glClear(GL_COLOR_BUFFER_BIT);
        for (auto& l:layers) {
            glBindTexture(GL_TEXTURE_2D,l.texture);
            TColorStruct white{1,1,1,alpha,1,1,1,alpha,1,1,1,alpha};
            std::vector<TColorStruct> colors(l.v.size(),white);
            if (modern) assert(driver_effects::begin(l.key,l.v.data(),colors.data(),l.uv.data(),long(l.v.size())));
            glBegin(GL_TRIANGLES);
            glColor4f(1,1,1,alpha);
            for (size_t i=0;i<l.v.size();++i) {
                auto t=l.uv[i]; auto v=l.v[i];
                glTexCoord4f(t.as,t.at,0,t.aoow); glVertex2f(v.ax,v.ay);
                glTexCoord4f(t.bs,t.bt,0,t.boow); glVertex2f(v.bx,v.by);
                glTexCoord4f(t.cs,t.ct,0,t.coow); glVertex2f(v.cx,v.cy);
            }
            glEnd();
            if (modern) driver_effects::end();
        }
        std::vector<unsigned char> pixels(W*H*3);
        glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
        assert(glGetError()==GL_NO_ERROR);
        unsigned energy=0;
        for (auto b:pixels) energy+=b;
        if (save) assert(fwrite(pixels.data(),1,pixels.size(),out)==pixels.size());
        return energy;
    };
    const auto retail=draw(false,1,true);
    assert(retail);
    const auto full=draw(true,1,true);
    const auto half=draw(true,.5f,false);
    assert(full && half>.45*full && half<.58*full);
    if (count==1) {
        auto& l=layers[0];
        assert(strstr((const char*)glGetString(GL_RENDERER),"RTX 3090"));
        glViewport(0,0,288,288);
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity();
        glOrtho(0,288,0,288,-1,1);
        glMatrixMode(GL_MODELVIEW);
        TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1};
        std::vector<TColorStruct> colors(l.v.size(),white);
        glColor4f(1,1,1,1);
        for (int size:{256,128,64,32,16,8,4,2}) {
            double energy[2]={}, peak=0, lowest=255;
            int n=size+4;
            std::vector<BYTE> pixels(n*n*4);
            for (int phase=0;phase<16;++phase) for (int modern=0;modern<=1;++modern) {
                glClear(GL_COLOR_BUFFER_BIT);
                float x=2+.25f*(phase%4),y=2+.25f*(phase/4);
                const auto raw=l.key.tag;
                if (modern) {
                    if (phase%3==1) l.key.tag=0x19ed3aa9f15cb5f6ULL;
                    if (phase%3==2) l.key.tag=0x21151b8eea9a9fe2ULL;
                    assert(driver_effects::begin(l.key,l.v.data(),colors.data(),l.uv.data(),long(l.v.size())));
                    l.key.tag=raw;
                }
                glBegin(GL_QUADS);
                glTexCoord2f(0,0); glVertex2f(x,y);
                glTexCoord2f(1,0); glVertex2f(x+size,y);
                glTexCoord2f(1,1); glVertex2f(x+size,y+size);
                glTexCoord2f(0,1); glVertex2f(x,y+size);
                glEnd();
                if (modern) driver_effects::end();
                glReadPixels(0,0,n,n,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
                double high=0;
                for (int k=0;k<n*n*4;k+=4) {
                    double Y=.2126*pixels[k]+.7152*pixels[k+1]+.0722*pixels[k+2];
                    high=(std::max)(high,Y);
                    energy[modern]+=Y;
                }
                if (modern) {
                    peak=(std::max)(peak,high);
                    lowest=(std::min)(lowest,high);
                    assert(high>0 && (size<16 || high>=235));
                }
                assert(glGetError()==GL_NO_ERROR);
            }
            printf("Buoy %d px Y %.2f..%.2f energy %.4f\n",size,lowest,peak,energy[1]/energy[0]);
            assert(size<4 || (peak>=235 && fabs(energy[1]/energy[0]-1)<.15));
        }
        glMatrixMode(GL_PROJECTION); glPopMatrix(); glMatrixMode(GL_MODELVIEW);
        glViewport(0,0,W,H);
        driver_effects::release();
        auto bypass=[&]() {
            return !driver_effects::begin(l.key,l.v.data(),colors.data(),l.uv.data(),long(l.v.size()));
        };
        presentation::remastered()=false;
        assert(bypass());
        presentation::remastered()=true;
        SetEnvironmentVariableA("TACHYON_VFX","0");
        assert(bypass() && draw(false,1,false)==retail);
        driver_effects::release();
        SetEnvironmentVariableA("TACHYON_VFX",nullptr);
    }
    for (auto& l:layers) glDeleteTextures(1,&l.texture);
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    _setmode(_fileno(stdin),_O_BINARY);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,2880,2160,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt={sizeof(fmt),1,PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER};
    fmt.cColorBits=32;
    fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC rc=wglCreateContext(dc);
    assert(rc && wglMakeCurrent(dc,rc) && scene::api.load());
    printf("x86 WGL %s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    Glide.WindowWidth=640;
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=2160;
    glViewport(0,0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    unsigned index,n;
    while (fread(&index,4,1,stdin)==1 && index!=~0u) {
        assert(fread(&n,4,1,stdin)==1 && n);
        world(index,n,false);
        if (!strcmp(world_hulls::profiles[index].label,"nav_buoy")) {
            float distance;
            assert(fread(&distance,4,1,stdin)==1);
            beaconOverHull(distance);
        }
    }
    placement::release();
    FILE* out=fopen("readback.rgb","wb");
    assert(out);
    for (int i=0;i<3;i++) sample(out);
    fclose(out);
    driver_effects::release();
    assert(glGetError()==GL_NO_ERROR);
    printf("Beacon and tractor GL_NO_ERROR\n");
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(rc);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""


def samples(entries):
    import numpy as np
    from tools.studio import ocf_probe as probe

    for stem, frame in (("BOUY", 0), ("TRACTOR", 4), ("TRACTOR", 17)):
        a = entries[stem + ".PAK"]
        planes = list(kit.planes(a))
        v, uv, faces, slots, _ = probe.model(a, {})[0][-1]
        x, y, z = (v - (v.min(0) + v.max(0)) / 2).T
        if stem == "BOUY":
            u, t, q = 320 + x * 8, 240 - y * 16, np.full(len(v), 0.05)
            indices = [3]
        else:
            # Oblique view down the beam, showing both walls of each shell.
            q = 1 / (25 + 0.38 * z + 0.925 * x)
            u, t = 320 + 1020 * (0.925 * z - 0.38 * x) * q, 240 - 4350 * y * q
            indices = [frame, frame + 32]
        yield struct.pack("<I", len(indices))
        for slot, index in zip(sorted(set(slots)), indices):
            _, w, h, data, pal = planes[index]
            f = faces[slots == slot]
            yield struct.pack("<QI", kit.fnv(data), len(f))
            yield np.c_[u, t, q, np.ones(len(v))][f].astype("<f4").tobytes()
            yield np.c_[uv * q[:, None], np.zeros(len(v)), q][f].astype("<f4").tobytes()
            yield np.frombuffer(pal, "u1").reshape(-1, 3)[np.frombuffer(data, "u1")].tobytes()


def sheet(data):
    from PIL import Image, ImageChops, ImageDraw, ImageFont

    canvas = Image.new("RGB", (3840, 2160), "#080e19")
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("segoeuib.ttf", 44)
    for i, title in enumerate(("Retail", "Procedural GLSL   /   RTX 3090")):
        pen.text((525 + 1640 * i, 65), title, font=font, fill="#85dce3")
    stride = 1536 * 576 * 3
    assert len(data) == 6 * stride
    for j, label in enumerate(("Nav light", "Tractor   04", "Tractor   17")):
        y = 182 + j * 640
        pen.text((80, y + 245), label, font=font, fill="#eef3ff")
        for i in range(2):
            at = stride * (j * 2 + i)
            tile = Image.frombytes("RGB", (1536, 576), data[at : at + stride]).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            )
            canvas.paste(
                ImageChops.add(Image.new("RGB", tile.size, "#0c1524"), tile), (525 + i * 1640, y)
            )
    OUTPUT.mkdir(exist_ok=True, parents=True)
    canvas.save(OUTPUT / "wave28c_buoy_tractor_compare.png")


class TrainingTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt" and archive_path(), "Local Windows replay required")
    def test_models(self):
        from tools.studio import ocf_probe as probe
        from PIL import Image, ImageDraw, ImageFont
        import numpy as np

        canvas = Image.new("RGB", (3840, 2160), "#080e19")
        pen = ImageDraw.Draw(canvas)
        font = ImageFont.truetype("segoeuib.ttf", 38)
        pen.text(
            (55, 45),
            "Mine silhouettes     /     White overlap     •     Amber retail     •     Blue study",
            font=font,
        )
        with probe.retail() as entries:
            for i, (name, path) in enumerate(world.DEPLOYED.items()):
                ref = world.reference(entries, path)
                study = probe.glb_triangles(OUTPUT.parents[1] / "assets/studies" / name / "r01/near.glb")
                y = 142 + 398 * i
                pen.text((55, y + 143), name, font=font)
                for j, (view, direction) in enumerate(probe.VIEWS.items()):
                    camera = probe.frame(ref, direction)
                    a, b = (probe.mask(t, camera, 1536) for t in (ref, study))
                    score = (a & b).sum() / (a | b).sum()
                    self.assertGreaterEqual(score, 0.90, (name, view, score))
                    rgb = np.array([[8, 14, 25], [252, 154, 72], [44, 152, 252], [213, 228, 241]], "u1")[
                        a + 2 * b
                    ]
                    x = 415 + j * 845
                    canvas.paste(Image.fromarray(rgb).resize((640, 360)), (x, y))
                    pen.text((x + 645, y + 150), f"{view}\n{score:.3f}", font=font, fill="#84dce3")
        OUTPUT.mkdir(exist_ok=True, parents=True)
        canvas.save(OUTPUT / "wave28c_mines_compare.png")

    @unittest.skipUnless(archive_path(), "Local PFF required")
    def test_keys(self):
        from tools.studio.ocf_probe import retail

        with retail() as entries:
            for des, path in (
                ("TRNGFITR.DES", "PIRANHA.PAK"),
                ("TRNGMINE.DES", "SGPOD.PAK"),
                ("MINERF.DES", "DRONE.PAK"),
            ):
                # The training DES files have a trailing value beyond the named fields.
                # Verify the exterior pair directly in the CBIN string pool.
                a = entries[des]
                offset, size, _, key = a.fields(4, "4I")
                data = bytearray(a.read(20, a.size - 20))
                for i in range(len(data)):
                    key = ((key << 7) | (key >> 25)) & 0xFFFFFFFF
                    data[i] ^= key & 255
                self.assertEqual(offset + size, a.size)
                self.assertIn(
                    (path + "\0" + world.TRAINING[path] + "\0").encode(), data[offset - 20 :].upper()
                )
            for path, rows in world.headers(entries):
                actual = (INCLUDE / path).read_text()
                if path == "effect_keys.h":
                    self.assertEqual(actual, flight_vfx.effect_header(entries))
                    # The first four fields retain the original world_packs ownership.
                    bare = [",".join(row.split(",")[:4]) + "}," for row in actual.splitlines()[2:]]
                    self.assertEqual(bare, rows[1:])
                else:
                    self.assertEqual(actual.splitlines(), rows)
            effects = flight_vfx.signatures(entries)
            self.assertEqual(sum(row[2] == 9 for row in effects.values()), 73)
            self.assertEqual(sum(row[2] == 8 for row in effects.values()), 33)
            tags = re.findall(r"\{0x([0-9a-f]+)ULL,\d+,\d+,", (INCLUDE / "world_keys.h").read_text())
            self.assertEqual(tags, sorted(set(tags)))
            table = {int(x, 16) for x in tags}
            self.assertFalse(table & (world.reserved() | effects.keys()))
            other = set()
            for path in (*INCLUDE.glob("*.h"), *INCLUDE.glob("*.cpp")):
                if path.name != "world_keys.h":
                    other.update(
                        int(tag, 16) for tag in re.findall(r"0x([0-9a-f]{16})", path.read_text(), re.I)
                    )
            for source in set(world.TRAINING) | set(world.DEPLOYED.values()):
                for name, (tag, _, _) in world.textures(
                    entries[source], entries.get(world.TRAINING.get(source))
                ):
                    if name.startswith(world.MINE_LIGHTS):
                        continue
                    self.assertIn(tag, table, (source, name))
                    self.assertNotIn(tag, other, (source, name))
            for name in ("merc_piranha", "bora_miner"):
                from tools.studio import ocf_probe as probe

                study = probe.glb_triangles(OUTPUT.parents[1] / "assets/studies" / name / "r01/near.glb")
                scores = probe.scores(world.reference(entries, world.SOURCES[name]), study, 1024)
                self.assertGreaterEqual(min(scores.values()), 0.90, scores)

    @unittest.skipUnless(os.name == "nt" and archive_path(), "Local Windows replay required")
    def test_wgl(self):
        from tools.studio.ocf_probe import retail

        with tempfile.TemporaryDirectory() as tmp, retail() as entries:
            work = Path(tmp)
            try:
                sources.prepare(work, False)
                env = compiler_environment()
            except FileNotFoundError as exc:
                self.skipTest(str(exc))
            helpers = (HERE / "renderer/world_runtime.cpp").read_text().split("int main()")[0]
            (work / "test.cpp").write_text(helpers + FIXTURE)
            subprocess.run(
                [
                    shutil.which("cl.exe", path=env["PATH"]),
                    "/nologo",
                    "/EHsc",
                    "/O2",
                    "/W2",
                    "/DCPPDLL",
                    "/DWIN32",
                    "/D_WINDOWS",
                    "/D_CRT_SECURE_NO_WARNINGS",
                    "/I.",
                    "/Iplatform/windows",
                    f"/I{INCLUDE}",
                    f"/I{HERE / 'renderer'}",
                    "test.cpp",
                    *(str(INCLUDE / f) for f in ("bolts.cpp", "drive.cpp", "scene.cpp")),
                    "/link",
                    *build.LIBRARIES,
                ],
                cwd=work,
                env=env,
                check=True,
            )
            (work / "LabShape.kite").touch()
            records = []
            for name in MODELS:
                (work / world.HULL_FILES[name]).write_bytes(registry.pack_study(name))
                if name == "nav_buoy":
                    import numpy as np
                    for distance in (50, 115):
                        view = (np.eye(3), np.array([0, 0, -distance]))
                        records.append(replay(entries, name, view=view))
                        records.append(struct.pack("<f", distance))
                else:
                    records.append(replay(entries, name))
            records.append(struct.pack("<I", 0xFFFFFFFF))
            records.extend(samples(entries))
            subprocess.run(
                [work / "test.exe"], cwd=work, input=b"".join(records), check=True, timeout=90
            )
            sheet((work / "readback.rgb").read_bytes())
