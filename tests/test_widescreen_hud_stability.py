"""Exercise cockpit continuity and mixed HUD batches on the x86 WGL path."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests import test_cockpit_and_3d_shields as wgl
from tools.glide import cabin, sources, typeface
from tools.probe import compiler_environment

STABILITY = r"""
#include "lettering.cpp"

void hud() {
    using namespace instruments;
    const TColorStruct black{0,0,0,1,0,0,0,1,0,0,0,1};
    const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1};
    TColorStruct colors[6]={black,black,white,white,white,white};
    flight::Mesh radar,ship;
    flight::quad(radar,268,371,397,458);
    flight::quad(ship,449,404,505,437);
    flight::quad(ship,432,396,514,425);
    flight::quad(ship,432,417,517,450);
    const materials::Key dial{0x82d210cf8fb2e953ULL,0,256,256,2};
    const materials::Key shield{profiles[0].tag,0,128,128,2};
    assert(dials::draw(dial,radar.data(),colors,nullptr,2));
    assert(dials::offset.x==11 && dials::offset.y==-8);
    assert(dials::draw(shield,ship.data(),colors,nullptr,6));

    flight::Mesh text;
    TTextureStruct uv[6]{};
    for (int i=0;i<3;++i) {
        colors[2*i]=colors[2*i+1]=white;
        flight::quad(text,100+i*10,100,107+i*10,112);
        const float s=(i==1 ? 32 : 1)/64.f, e=s+7/64.f;
        uv[2*i]={s,.0625f,0,1,e,.0625f,0,1,s,.8125f,0,1};
        uv[2*i+1]={s,.8125f,0,1,e,.0625f,0,1,e,.8125f,0,1};
    }
    const materials::Key page{0x12bcb5f457169746ULL,0,64,16,2};
    // Solid red stands in for the original atlas. Both supported cells
    // must draw white type and the middle one must retain the red source.
    glPushAttrib(GL_ENABLE_BIT|GL_TEXTURE_BIT|GL_COLOR_BUFFER_BIT);
    glClearColor(0,0,0,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_TEXTURE_2D);
    GLuint source=0;
    glGenTextures(1,&source);
    glBindTexture(GL_TEXTURE_2D,source);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    const unsigned char red[]={255,0,0,255};
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,red);
    assert(dials::draw(page,text.data(),colors,uv,6));
    assert(lettering::drawn==2 && lettering::original==1);
    for (int i=0;i<3;++i) {
        unsigned char rgba[30*54*4]={};
        glReadPixels(931+45*i,1656,30,54,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
        int green=0;
        for (int j=0;j<30*54;++j) green+=rgba[4*j+1]>80;
        if (i==1) assert(!green && rgba[4*800]>240);
        else assert(green>20 && green<1200);
    }
    glDeleteTextures(1,&source);
    glPopAttrib();
    assert(!dials::draw(page,text.data()+2,colors+2,uv+2,2));
    assert(lettering::drawn==2 && lettering::original==2);
    for (int i=0;i<20;++i) assert(!dials::draw(page,text.data()+2,colors+2,uv+2,2));
    for (int i=1;i<=3;++i) {
        dials::present();
        nextFrame();
        assert(!dials::draw(shield,ship.data(),colors,nullptr,6));
        assert(flight::orion()==canopy::Displayed);
        assert(dials::draw(shield,ship.data(),colors,nullptr,6)==(i<=2));
    }
    dials::present();
}

void stress() {
    using namespace canopy;
    glViewport(0,0,3840,2160);
    assert(fullView() && flight::orion()==Displayed);
    const GLuint resident=wideFront.texture;
    assert(resident && !front.tried);
    nextFrame();
    glEnable(GL_SCISSOR_TEST);
    glScissor(548,72,2744,2016);
    assert(!fullView() && fullView(true));
    assert(flight::orion()==Displayed);
    nextFrame();
    const auto& part=parts[0];
    for (unsigned i=1;i<=8;++i) {
        // Alternate a clipped first panel with a missing final window.
        const bool clipped=i%2!=0;
        assert(flight::layer(part.tag,1,64,64,8,clipped ? 310 : 169,1,459,32,false)
               ==(clipped ? Displayed : Staging));
        flush();
        assert(wideCockpit() && kiteView() && last.age==i);
        assert(wideFront.texture==resident && glIsTexture(resident) && !front.tried);
        GLint box[4]={};
        glGetIntegerv(GL_SCISSOR_BOX,box);
        assert(glIsEnabled(GL_SCISSOR_TEST) && box[0]==548 && box[2]==2744);
        nextFrame();
    }
    glScissor(480,90,2880,1980);
    assert(!fullView(true));
    glDisable(GL_SCISSOR_TEST);
    glViewport(540,72,2760,2016);
    assert(fullView(true) && flight::orion()==Displayed);
    nextFrame();
    glViewport(480,0,2880,2160);
    assert(flight::orion()==Displayed);
    hud();
    nextFrame();
    for (int i=0;i<5;++i) {
        assert(wideCockpit());
        flight::Mesh mesh;
        OpenGL.Texture=i==1 || i==3 || i==4;
        OpenGL.Blend=Glide.State.DepthBufferWritting=false;
        if (i==2) flight::quad(mesh,1,60,639,420);
        else if (i==4) flight::quad(mesh,0,0,256,256);
        else flight::quad(mesh,20,20,620,460);
        plates::shipyardFrame()=i==3;
        const materials::Key key=i==4 ? materials::Key{deck::alpha[0].tag[0],0,256,256,11}
                                     : materials::Key{3,0,256,256,2};
        assert(submit(key,mesh.data(),2,OpenGL.Texture,i==0)==Original);
        plates::shipyardFrame()=false;
        assert(!wideCockpit() && !last.plate && !cockpitDrawn());
        assert(flight::orion()==Displayed);
        nextFrame();
    }
    assert(flight::layer(Courier::first,1,64,64,27,66,371,578,479,false)==Staging);
    assert(!wideCockpit() && !last.plate);
    assert(submit({},nullptr,0,false,true)==Original);
    assert(!cockpitDrawn() && !restored && !front.tried);
    release();
    assert(!wideCockpit() && !last.plate && !glIsTexture(resident));
}
"""

# Reuse the 3840 x 2160 context and the exact same mock Glide ABI.
DRIVER = (wgl.DRIVER.split("void stress()")[0] + STABILITY + "int main()"
          + wgl.DRIVER.split("int main()")[1].replace("    gauges();", ""))


@unittest.skipUnless(os.name == "nt", "Windows WGL integration")
class WidescreenHudStability(unittest.TestCase):
    def test_clipped_flight(self):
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
                "driver.cpp", str(wgl.INCLUDE / "scene.cpp"), "opengl32.lib", "gdi32.lib", "user32.lib",
            ], env=env, cwd=work, check=True, timeout=120)
            for name in cabin.WIDE_PACKS:
                (work / name).write_bytes(cabin.pack_named(name))
            (work / "LabCabin.pack").write_bytes(cabin.pack())
            result = subprocess.run([work / "driver.exe"], cwd=work, capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr.count("(LabCabinWide.pack)"), 1)
            self.assertNotIn("(LabCabin.pack)", result.stderr)
            self.assertNotIn("Flight fallback:", result.stderr)
            (work / "LabSurvey.enabled").touch()
            survey = subprocess.run([work / "driver.exe"], cwd=work, capture_output=True, text=True, timeout=90)
            self.assertEqual(survey.returncode, 0, survey.stderr)
            self.assertEqual(survey.stderr.count("Flight fallback:"), 16)
            self.assertIn("viewport=480,0,2880,2160 scissor=0:", survey.stderr)
            self.assertIn("wide=1 pack=LabCabinWide.pack reason=unsupported flight text cell", survey.stderr)
