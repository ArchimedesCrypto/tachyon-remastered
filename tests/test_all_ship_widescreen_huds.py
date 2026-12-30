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
from tools.glide import cabin, sources, typeface
from tools.probe import compiler_environment


CHECKS = r"""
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

void wing(int x,bool lit) {
    std::vector<unsigned char> pixels(480*2160*3);
    glReadPixels(x,0,480,2160,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    assert((std::count_if(pixels.begin(),pixels.end(),[](unsigned char c){return c>2;})>1000)==lit);
}


// Exercise production recognition with clipped PAK triangles. Each record
// carries the P8 hash and the hash of the brightness-adjusted RGB palette.
void retailReplay() {
    using namespace presentation;
    const char* names[]={"orion.pak","WASP.PAK","PHX.PAK","MACE.PAK","WARHAMMR.PAK",
        "CLAW.PAK","BLADE.PAK","PEGASUS.PAK","CUTLESS.PAK","MOHAWK.PAK","SCARAB.PAK"};
    for (unsigned i=0;i<11;++i) {
        hintPlayerShip(names[i]);
        assert(playerHint==bit(i));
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
            const auto before=traces[ship].displayed;
            unsigned batches;
            read(&batches,4);
            std::fprintf(stderr,"retail ship=%u wide=%d brightness=%d sway=%d\n",ship,wide,brightness,sway);
            glClear(GL_COLOR_BUFFER_BIT);
            for (unsigned i=0;i<batches;++i) {
                materials::Key k{};
                unsigned phase,n;
                read(&k.tag,8); read(&k.width,4); read(&k.height,4); read(&k.palette,4);
                read(&phase,4); read(&n,4);
                k.format=5;
                flight::Mesh mesh;
                for (unsigned j=0;j<n;++j) {
                    float a[6];
                    read(a,sizeof(a));
                    mesh.push_back(flight::triangle(a[0],a[1],a[2],a[3],a[4],a[5],1));
                }
                OpenGL.Texture=true;
                OpenGL.Blend=phase==1 || phase==2;
                Glide.State.DepthBufferWritting=!OpenGL.Blend || (ship>=2 && brightness==67);
                if (phase==2) {
                    const bool write=Glide.State.DepthBufferWritting;
                    Glide.State.DepthBufferWritting=true;
                    for (int format:{2,5,11}) {
                        assert(submit({42,0,256,256,format},mesh.data(),long(n),true)==Original);
                        end();
                    }
                    Glide.State.DepthBufferWritting=write;
                }
                auto result=submit(k,mesh.data(),long(n),true);
                end();
                if (phase==2 && result!=Displayed)
                    std::fprintf(stderr,"missed glass %016llx n=%u\n",k.tag,n);
                if (phase) assert(result==Displayed);
            }
            flush();
            assert(last.drawn && last.plate.wide==wide && !last.age);
            assert(last.pillar==(ship>=2 ? pillars+ship-2 : nullptr));
            assert(traces[ship].displayed==before+1 && !traces[ship].restored && !restored);
            controls(ship,-16,-16,0);
            present();
            widePlate=false;
        }
    }
    std::fclose(input);
    for (unsigned ship=0;ship<11;++ship) {
        assert(traces[ship].matched==8 && traces[ship].displayed==8 && !traces[ship].restored);
        std::fprintf(stderr,"retail ship=%u matched=%u displayed=%u restored=%u\n",ship,
            traces[ship].matched,traces[ship].displayed,traces[ship].restored);
    }
    leaveView();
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
            (work / "driver.cpp").write_text(DRIVER, encoding="ascii")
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
                                output.write(struct.pack("<I", len(batches)))
                                for phase, _, key, mesh in batches:
                                    output.write(struct.pack("<Q5I", *key, phase, len(mesh)))
                                    for triangle in mesh:
                                        output.write(struct.pack("<6f", *triangle))
            except FileNotFoundError:
                if (work / "cockpit.bin").exists():
                    raise
            subprocess.run([work / "driver.exe"], cwd=work, check=True, timeout=240)
