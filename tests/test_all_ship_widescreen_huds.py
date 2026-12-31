"""All eleven real cockpit packs on the x86 WGL path, with projected retail and synthetic Glide draws."""

import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests import test_cockpit_and_3d_shields as wgl
from tests.test_wide_cockpit_runtime import CAB1, ROSTER, retail_batches
from tools.glide import cabin, extension, sources, typeface
from tools.probe import compiler_environment


CHECKS = r"""
#include <limits>
using namespace canopy;

bool gauge(uint64_t tag, int x, int y, std::initializer_list<instruments::Rect> boxes,
           float r=0,float g=0,float b=0) {
    flight::Mesh mesh;
    for (auto box:boxes)
        flight::quad(mesh,x+box.left,y+box.top,x+box.right(),y+box.bottom());
    const TColorStruct color{r,g,b,1,r,g,b,1,r,g,b,1};
    std::vector<TColorStruct> colors(mesh.size(),color);
    return dials::draw({tag,0,256,256,2},mesh.data(),colors.data(),nullptr,long(mesh.size()));
}

void controls(int ship,int x,int y,int age) {
    using namespace instruments;
    const bool mako=ship==1, rebel=ship>=2 && pillars[ship-2].bora;
    const uint64_t radar=mako ? courier::display : rebel ? bora::wipe : 0x82d210cf8fb2e953ULL;
    Rect box=mako ? Rect{150,361,129,87} : rebel ? Rect{258,376,125,83} : Rect{257,379,129,87};
    if (!age) {
        assert(!gauge(radar,17,0,{box}));
        assert(gauge(radar,x,y,{box}));
    } else if (age==1 && (mako || rebel)) {
        box.width-=11;
        assert(gauge(radar,x,y,{box}));
    }
    const bool expected=age<=2;
    if (mako) {
        assert(gauge(courier::legend,x,y,{{25,338,256,128},{281,338,256,128}},0,.498f,.035f)==expected);
    } else if (rebel) {
        assert(gauge(bora::wipe,x,y,{{436,376,42,7},{436,392,51,7}})==expected);
        assert(gauge(bora::left,x,y,{{297,221,45,38}},170.f/512,95.f/512)==expected);
        if (expected) {
            const int cut=x<0 ? 12 : 0;
            assert(gauge(bora::left,x,y,{{4+cut,337,256-cut,y>0 ? 127 : 137}},170.f/512,95.f/512));
        }
    } else {
        assert(gauge(0x43f45f8b53b8e995ULL,x,y,{{301,223,37,37}},.5f,0,.5f)==expected);
    }
    if (expected) assert(dials::offset.x==x && dials::offset.y==y);
    dials::present();
}

unsigned wing(int x,bool lit) {
    std::vector<unsigned char> pixels(480*2160*3);
    glReadPixels(x,0,480,2160,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    unsigned count=0;
    for (size_t i=0;i<pixels.size();i+=3)
        if (pixels[i]>2 || pixels[i+1]>2 || pixels[i+2]>2) ++count;
    assert((count>1000)==lit);
    return count;
}


// Exercise production recognition with clipped PAK triangles. Each record
// carries the P8 hash and the hash of the brightness-adjusted RGB palette.
void retailReplay() {
    using namespace presentation;
    const char* names[]={"orion.pak","WASP.PAK","PHX.PAK","MACE.PAK","WARHAMMR.PAK",
        "CLAW.PAK","BLADE.PAK","PEGASUS.PAK","CUTLESS.PAK","MOHAWK.PAK","SCARAB.PAK"};
    const char* interiors[]={"ORN_VC.PAK","WASPCPIT.PAK","PHOXCPIT.PAK","MACECPIT.PAK",
        "WHCPIT.PAK","CLAW_VC.PAK","bl_cpit.pak","PEGAS_VC.PAK","CUT_CAN.PAK","MHCPIT.PAK","SCB_C.PAK"};
    for (unsigned i=0;i<11;++i) {
        hintPlayerShip(interiors[i]);
        assert(playerHint==bit(i) && interiorHint);
        hintPlayerShip(names[i]);
        assert(playerHint==bit(i) && !interiorHint);
    }
    clearPlayerHint();
    assert(!playerHint);
    FILE* input=std::fopen("cockpit.bin","rb");
    if (!input) return; // The retail archive is optional on build-only hosts.
    auto read=[&](void* ptr,size_t size) { assert(std::fread(ptr,1,size,input)==size); };
    for (bool wide:{false,true}) {
        scene::release();
        active.wide=wide;
        glViewport(active.safe().x,0,2880,2160);
        std::rewind(input);
        for (int brightness:{67,128}) for (int sway:{0,1}) for (unsigned ship=0;ship<11;++ship) {
          for (int mode=0;mode<4;++mode) {
            leaveView();
            if (mode) hintPlayerShip(interiors[ship]);
            else clearPlayerHint();
            const auto before=traces[ship].displayed;
            unsigned batches;
            read(&batches,4);
            std::fprintf(stderr,"retail ship=%u wide=%d brightness=%d sway=%d mode=%d\n",
                         ship,wide,brightness,sway,mode);
            glClearColor(0,0,0,1);
            glClear(GL_COLOR_BUFFER_BIT);
            for (unsigned i=0;i<batches;++i) {
                materials::Key k{};
                unsigned phase,n;
                read(&k.tag,8); read(&k.width,4); read(&k.height,4); read(&k.palette,4);
                read(&phase,4); read(&n,4);
                k.format=5;
                flight::Mesh mesh;
                for (unsigned j=0;j<n;++j) {
                    float a[9];
                    read(a,sizeof(a));
                    auto t=flight::triangle(a[0],a[1],a[2],a[3],a[4],a[5],1);
                    if (mode) {
                        t.az=a[6]; t.bz=a[7]; t.cz=a[8];
                    }
                    mesh.push_back(t);
                }
                OpenGL.Texture=true;
                OpenGL.Blend=phase==1 || phase==2;
                Glide.State.DepthBufferWritting=!OpenGL.Blend || (ship>=2 && brightness==67);
                glDepthMask(Glide.State.DepthBufferWritting ? GL_TRUE : GL_FALSE);
                auto result=submit(k,mesh.data(),long(n),true);
                end();
                GLboolean mask;
                glGetBooleanv(GL_DEPTH_WRITEMASK,&mask);
                assert(bool(mask)==bool(Glide.State.DepthBufferWritting));
                glDepthMask(GL_TRUE);
                if (mode==2 && !i) assert(result==Staging && earlyGlassCaptured);
                if (phase==2) assert(result!=Original);
                if (mode && phase==1) assert(result!=Original);
                if (mode && last.drawn) assert(result==Displayed);
                if (result==Staging || (phase==2 && ship>=2)) {
                    // Model the driver's placement call, including its implicit flush.
                    for (int format:{2,5,11}) {
                        const auto cabin=submit({42,0,256,256,format},mesh.data(),long(n),true);
                        assert(cabin==Original);
                        const bool remaster=presentation::remastered();
                        // GENERATED_PLACEMENT_GUARD
                            placement::flush();
                        end();
                    }
                }
            }
            if (mode==3 && sway) hintPlayerShip(names[ship]); // engine restores obj+0x58
            flush();
            assert(last.drawn && last.plate.wide==wide && !last.age);
            assert(last.pillar==(ship>=2 ? pillars+ship-2 : nullptr));
            assert(traces[ship].displayed==before+1 && !traces[ship].restored && !restored);
            if (wide) {
                const unsigned left=wing(0,true),right=wing(3360,true);
                if ((ship==6 || ship==7) && !sway)
                    std::fprintf(stderr,"pixels ship=%u mode=%d brightness=%d left=%u right=%u\n",
                                 ship,mode,brightness,left,right);
            }
            controls(ship,-16,-16,0);
            present();
            assert(!stagingActive());
            widePlate=false;
          }
          clearPlayerHint();
        }
    }
    std::fclose(input);
    for (unsigned ship=0;ship<11;++ship) {
        assert(traces[ship].matched==32 && traces[ship].displayed==32 && !traces[ship].restored);
        std::fprintf(stderr,"retail ship=%u matched=%u displayed=%u restored=%u\n",ship,
            traces[ship].matched,traces[ship].displayed,traces[ship].restored);
    }
    leaveView();
}

void registrationChecks() {
    using namespace presentation;
    auto anchor=[](Pair a,double depth) {
        return flight::triangle(a.left,a.top,a.right,a.bottom,320,240,depth);
    };
    auto draw=[](const CockpitMaterial& m,flight::Mesh mesh,bool exterior=false) {
        OpenGL.Texture=true;
        OpenGL.Blend=m.role==Glazing || m.role==Pane;
        Glide.State.DepthBufferWritting=!OpenGL.Blend;
        const auto result=submit({m.tag,7,m.w,m.h,5},mesh.data(),long(mesh.size()),true,exterior);
        end();
        return result;
    };
    // Both valid anchor pairs in a single batch make the shared tag
    // genuinely ambiguous. Only the interior PAK decides the winner.
    const auto& framePart=*surface(6,Frame);
    assert(framePart.tag==surface(7,Frame)->tag);
    const flight::Mesh both={anchor(pillars[4].frame,1),anchor(pillars[5].frame,1)};
    for (unsigned ship:{6u,7u}) {
        leaveView();
        hintPlayerShip(ship==6 ? "BL_CPIT.PAK" : "PEGAS_VC.PAK");
        assert(draw(framePart,both)==Staging && candidates==bit(ship));
        flush();
        assert(last.drawn && last.pillar==pillars+ship-2 && !last.glassTag);
        glEnable(GL_SCISSOR_TEST);
        glScissor(1120,240,640,480);
        assert(draw(framePart,{anchor(pillars[ship-2].frame,.7)})==Original);
        glDisable(GL_SCISSOR_TEST);
        present();
        widePlate=false;
    }
    leaveView();
    glClear(GL_COLOR_BUFFER_BIT);
    const auto before=completed;
    const auto& window=*surface(6,Glazing);
    const flight::Mesh pane={anchor(pillars[4].glass,1)};
    hintPlayerShip("PEGAS_VC.PAK");
    assert(draw(window,{anchor(pillars[4].glass,.7)})==Original && !stagingActive());
    assert(draw(window,pane)==Original && !stagingActive());
    hintPlayerShip("BLADE.PAK");
    assert(draw(framePart,both,true)==Original); // exterior camera
    assert(draw(framePart,both)==Staging);
    flush();
    clearPlayerHint();
    assert(draw(framePart,both)==Staging);
    flush();
    assert(draw(framePart,{anchor(pillars[4].frame,.99)})==Original);
    hintPlayerShip("BLADE.PAK");
    assert(draw(framePart,{anchor(pillars[4].frame,.7)})==Original);
    hintPlayerShip("BL_CPIT.PAK");
    assert(draw(framePart,{anchor(pillars[4].frame,.7)},true)==Original);
    for (float bad:{0.f,-.5f,.01f,.099f,1.51f,std::numeric_limits<float>::infinity(),
                    std::numeric_limits<float>::quiet_NaN()}) {
        auto tri=anchor(pillars[4].frame,.7);
        tri.cz=bad;
        assert(draw(framePart,{tri})==Original && !stagingActive());
    }
    glEnable(GL_SCISSOR_TEST);
    glScissor(1120,240,640,480); // target MFD
    assert(draw(framePart,both)==Original && draw(window,pane)==Original);
    glDisable(GL_SCISSOR_TEST);
    plates::shipyardFrame()=true;
    assert(draw(framePart,both)==Original);
    plates::shipyardFrame()=false;
    remastered()=false;
    assert(draw(framePart,both)==Original && draw(window,pane)==Original);
    remastered()=true;
    const auto& trim=*surface(6,Trim);
    const flight::Mesh rib={anchor(trim.anchors[0],1)};
    assert(draw(trim,rib)==Staging && draw(trim,rib)==Staging);
    flush(); // repeats are not two distinct opaque materials
    assert(draw(window,pane)==Staging);
    flight::Mesh room;
    flight::quad(room,0,0,640,480);
    assert(submit({42,0,256,256,2},room.data(),2L,true)==Original);
    assert(!stagingActive()); // station background
    assert(draw(window,pane)==Staging);
    active.wide=false;
    assert(submit({},nullptr,0L,false)==Original && !stagingActive());
    active.wide=true;
    assert(draw(window,pane)==Staging);
    present();
    assert(!stagingActive() && !earlyGlassCaptured);
    clearPlayerHint();
    assert(draw(framePart,both)==Staging);
    flush();
    assert(!last.drawn && completed==before);
    wing(0,false);
    wing(3360,false);
    assert(draw(window,pane)==Staging);
    leaveView();
    assert(!stagingActive());
    assert(draw(window,pane)==Staging);
    release();
    assert(!stagingActive());
}

void stress() {
    retailReplay();
    using namespace presentation;
    static_assert(pillarCount==9,"flight roster");
    for (int ship=0;ship<11;++ship) {
        const Pillar* p=ship>=2 ? pillars+ship-2 : nullptr;
        auto draw=[&]() { return p ? flight::pillared(*p) : ship ? flight::mako() : flight::orion(); };
        std::fprintf(stderr,"testing %s\n",p ? p->wide : ship ? "Mako" : "Orion");
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        assert(draw()==Displayed && last.plate.wide && last.pillar==p);
        assert(!p || !std::strcmp(last.plate.image->path,p->wide));
        const GLuint resident=last.plate.image->texture;
        wing(0,true);
        wing(3360,true);
        assert(traces[ship].used>=3 && traces[ship].used<=16);
        controls(ship,-16,-16,0);
        nextFrame();
        assert(draw()==Displayed);
        controls(ship,16,16,0);
        nextFrame();
        if (p) {
            // Reversed complete pairs can refresh registration for longer
            // than the clipped-pose limit. Test subpixel drift at both ends.
            for (int i=0;i<10;++i) {
                for (bool pane:{true,false}) {
                    const auto a=pane ? p->glass : p->frame;
                    auto tri=flight::triangle(a.left+.32,a.top-.25,a.right-.32,a.bottom+.25,
                                              320,240,.99999994);
                    OpenGL.Blend=pane;
                    Glide.State.DepthBufferWritting=!pane;
                    assert(submit({surface(ship,pane ? Glazing : Frame)->tag,7,pane ? p->gw : p->w,pane ? p->gh : p->h,5},
                                  &tri,1,true)==Displayed);
                    end();
                }
                assert(!last.age && traces[ship].used<=16);
                controls(ship,16,16,0);
                nextFrame();
            }
        }
        for (int i=1;i<=8;++i) {
            glViewport(408,36,3024,2100);
            glEnable(GL_SCISSOR_TEST);
            glScissor(544,72,2752,2016);
            if (p) {
                auto piece=[&](bool pane) {
                    return flight::layer(surface(ship,pane ? Glazing : Frame)->tag,7,pane ? p->gw : p->w,pane ? p->gh : p->h,
                                         1,310,140,325,155,pane);
                };
                if (i%2) {
                    assert(piece(true)==Displayed);
                    assert(piece(false)==Displayed);
                } else assert(piece(false)==Staging);
            } else if (ship) {
                assert(flight::layer(0xc6e6683b63ddb32eULL,1,64,64,3,31,31,580,400,true)==Displayed);
                assert(flight::layer(Courier::first,1,64,64,3,80,370,540,478,false)==Displayed);
            } else {
                assert(flight::layer(parts[0].tag,1,64,64,8,169,1,459,32,false)==Staging);
            }
            flush();
            assert(last.age==unsigned(i) && last.plate.image->texture==resident);
            GLint view[4],clip[4];
            glGetIntegerv(GL_VIEWPORT,view);
            glGetIntegerv(GL_SCISSOR_BOX,clip);
            assert(view[0]==408 && view[2]==3024 && clip[0]==544 && glIsEnabled(GL_SCISSOR_TEST));
            glDisable(GL_SCISSOR_TEST);
            glViewport(480,0,2880,2160);
            if (i<=3) controls(ship,16,16,i);
            nextFrame();
        }
        assert(submit({},nullptr,0,false,true)==Original && !cockpitDrawn() && !wideCockpit());
        present();
        assert(draw()==Displayed && last.plate.image->texture==resident && !last.age);
        nextFrame();
        // Drive the presentation state that Ctrl+W and Ctrl+Q change at swap.
        for (bool wide:{false,true}) {
            scene::release();
            active.wide=wide;
            glViewport(active.safe().x,0,2880,2160);
            glClear(GL_COLOR_BUFFER_BIT);
            if (p) assert(flight::layer(surface(ship,Glazing)->tag,7,p->gw,p->gh,1,310,140,325,155,true)==Displayed);
            else if (ship) assert(flight::layer(0xc6e6683b63ddb32eULL,1,64,64,3,31,31,580,400,true)==Displayed);
            else assert(flight::layer(parts[3].tag,1,256,128,15,1,1,639,462,true)==Displayed);
            assert(last.age==1 && last.plate.wide==wide);
            wing(3360,wide);
            if (wide) assert(last.plate.image->texture==resident);
            for (int x:{150,257,320,438}) {
                const auto pt=active.raster(x,240);
                const auto ndc=active.ndc(x,240,Pass::Wide);
                assert(pt.y==1080 && pt.x==active.safe().x+4.5*x);
                assert(std::abs((ndc.x+1)*active.drawable().width/2-pt.x)<1e-8);
            }
            present();
            widePlate=false;
            remastered()=false;
            glClear(GL_COLOR_BUFFER_BIT);
            assert(draw()==Original && !cockpitDrawn());
            wing(0,false);
            wing(3360,false);
            present();
            remastered()=true;
            assert(draw()==Displayed && last.plate.wide==wide);
            present();
            widePlate=false;
        }
        assert(draw()==Displayed && last.plate.image->texture==resident);
        nextFrame();
        leaveView();
    }
    registrationChecks();
}
"""

DRIVER = (wgl.DRIVER.split("void stress()")[0] + CHECKS + "int main()"
          + wgl.DRIVER.split("int main()")[1].replace("    gauges();", ""))


@unittest.skipUnless(os.name == "nt", "Windows WGL integration")
class AllShipHuds(unittest.TestCase):
    def test_roster(self):
        cache = Path(os.environ.get("GLIDE_SOURCES", sources.ROOT / "sources"))
        if not (cache / sources.REVISION / "GL/glext.h").exists():
            self.skipTest("Requires cached OpenGL headers and typeface")
        env = compiler_environment()
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for header in sources.HEADERS:
                path = work / header.name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(header.read(cache / sources.REVISION, False))
            (work / "GlOgl.h").write_text(wgl.GLOGL, encoding="ascii")
            (work / "GLRender.h").write_text(wgl.GLRENDER, encoding="ascii")
            # Compile the generated placement predicate in the WGL driver.
            # Treat every forwarded batch as a flush to test the worst case.
            with tempfile.TemporaryDirectory() as build:
                root = Path(build)
                sources.unpack(sources.ARCHIVE.read(cache / sources.REVISION, False), root)
                extension.integrate(root)
                hook = (root / "GLRender.cpp").read_text("latin1")
            start = hook.index("const bool place =")
            guard = hook[start:hook.index(";", start) + 1]
            self.assertIn("if (place &&", hook[start:hook.index("placement::collectLight(")])
            batch = hook.index("placement::batch(", start)
            guard += "\n" + hook[hook.rindex("if (", start, batch):batch]
            driver = DRIVER.replace("// GENERATED_PLACEMENT_GUARD", guard)
            (work / "driver.cpp").write_text(driver, encoding="ascii")
            with patch.object(typeface, "CACHE", cache / "type"):
                typeface.embed(work)
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/std:c++14", "/EHsc", "/O2", "/W2",
                "/D_CRT_SECURE_NO_WARNINGS", f"/I{work}", f"/I{wgl.INCLUDE}", f"/I{wgl.HERE / 'renderer'}",
                "driver.cpp", str(wgl.INCLUDE / "scene.cpp"), str(wgl.INCLUDE / "lettering.cpp"),
                "opengl32.lib", "gdi32.lib", "user32.lib",
            ], env=env, cwd=work, check=True, timeout=240)
            for name in (*cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS):
                (work / name).write_bytes(cabin.pack_named(name))
            for name, (path, _) in CAB1.items():
                (work / name).write_bytes(cabin.pack(path))
            for name, path in cabin.FULL_PACKS.items():
                (work / name).write_bytes(cabin.pack_full(path))
            from tools.studio.ocf_probe import retail
            try:
                with retail() as entries, (work / "cockpit.bin").open("wb") as output:
                    for brightness in (67, 128):
                        for sway in (False, True):
                            for ship in range(len(ROSTER)):
                                batches = retail_batches(entries, ship, brightness, sway)
                                if ship in (6, 7) and not sway:
                                    order = [b[1] for b in batches]
                                    expected = ("KBLCOCK3 KBLGLASS KBLCOCK2 KBLCOCK4 KBLCOCK1" if ship == 6 else
                                                "CPMTL CPANFNT SPANFNT SPANBAK CPGLASS CPGLASS2 PEGPIT2")
                                    self.assertEqual(order, expected.split())
                                if brightness == 67 and not sway and ship in (6, 7):
                                    # Use the live survey extrema on the actual materials in
                                    # one replay. Keep the other projection samples unaltered.
                                    live = {"KBLGLASS": (.594527781, 1.03876698),
                                            "CPANFNT": (.437474102, .469180375),
                                            "PEGPIT2": (.458947867, 1.10468388)}
                                    for _, name, _, mesh in batches:
                                        if name in live:
                                            low, high = live[name]
                                            mesh[0] = (*mesh[0][:6], low, mesh[0][7], high)
                                variants = (
                                    sorted(batches, key=lambda b: b[0]),  # original unhinted regression
                                    batches,
                                    sorted(batches, key=lambda b: b[0] != 2),
                                    [b for b in batches if b[0] not in (1, 2)],
                                )
                                for draws in variants:
                                    output.write(struct.pack("<I", len(draws)))
                                    for phase, _, key, mesh in draws:
                                        output.write(struct.pack("<Q5I", *key, phase, len(mesh)))
                                        for triangle in mesh:
                                            output.write(struct.pack("<9f", *triangle))
            except FileNotFoundError:
                if (work / "cockpit.bin").exists():
                    raise
            subprocess.run([work / "driver.exe"], cwd=work, check=True, timeout=240)
