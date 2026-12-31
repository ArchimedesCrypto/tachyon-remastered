"""Measure actual projection, pill caps and type on the x86 WGL renderer."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_font_and_modals import CAPTURE
from tests.test_presentation import compile_presentation
from tests.test_widescreen_subscreens import GEOMETRY, INCLUDES


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class CutsceneAndHangar(unittest.TestCase):
    def test_transition_and_buttons(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, FIXTURE)
            subprocess.run([exe], cwd=root, check=True, timeout=90)


FIXTURE = INCLUDES.replace('#include "lettering.cpp"', CAPTURE.split('#include "dials.cpp"')[0]) + GEOMETRY + r"""
static void inspectSwap(HDC) {}
static double extent(bool sky=false,bool spatial=true) {
    presentation::WorldView view(sky,spatial);
    assert(view.expanded);
    GLdouble m[16];
    glGetDoublev(GL_PROJECTION_MATRIX,m);
    return -2/m[5];
}
static int green(double x,double y) {
    unsigned char pixel[4]{};
    glReadPixels(int(480+4.5*x),int((480-y)*4.5),1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
    return pixel[1];
}
int main() {
    using namespace presentation;
    _set_error_mode(_OUT_TO_STDERR);
    desktopWidth=3840; desktopHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
    glViewport(480,0,2880,2160);
    glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glLoadIdentity();
    glClearColor(0,0,0,1);
    OpenGL.Texture=true;
    Glide.State.DepthBufferWritting=true;
    bool sky=false;
    quad(1,1,638,478);
    for (auto& t:v) { t.az=t.bz=.1f; t.cz=.2f; }
    const materials::Key bay{0x12eedd36de9508e1ULL,7,256,256,5};
    assert(worldBatch(bay,v,2,false,false,sky));
    assert(fabs(extent()-358.875)<.001 && hangarFrame);
    for (bool bright:{false,true}) {
        glClear(GL_COLOR_BUFFER_BIT);
        for (bool left:{true,false}) {
            const uint64_t tag=left ? (bright ? 0xc153d2391fff4fa9ULL : 0xede7ad582c42d171ULL)
                                    : (bright ? 0x2f318a33cf75f4c1ULL : 0x8cb709b739d48411ULL);
            const materials::Key key{tag,0,256,32,11};
            const int x=left ? 0 : 500;
            quad(left ? 0 : 514,425,140,29,.588f);
            assert(!rooms::draw({1,0,256,32,11},v,colors,uv,2));
            assert(rooms::draw(key,v,colors,uv,2));
            for (double edge:{x+.5,x+139.5}) {
                assert(green(edge,439.5)>150);
                assert(!green(edge,426) && !green(edge,453));
            }
            int first=0,last=0;
            for (int i=0;i<630;++i) {
                if (green(x+(i+.5)/4.5,428)>0) {
                    if (!first) first=i;
                    last=i;
                }
            }
            assert(first>10 && abs(first+last-629)<=1);
            quad(250,425,140,29);
            assert(!rooms::draw(key,v,colors,uv,2));
        }
    }
    // A repeated retail side caption is suppressed, but the same page
    // remains available on the unmodified center buttons.
    quad(19,432,10,14);
    uv[0]={40.f/128,1.f/16,0,1,50.f/128,1.f/16,0,1,40.f/128,15.f/16,0,1};
    uv[1]={40.f/128,15.f/16,0,1,50.f/128,1.f/16,0,1,50.f/128,15.f/16,0,1};
    submitted.clear();
    assert(rooms::draw({0x5c25866e34863105ULL,0,128,16,2},v,colors,uv,2));
    assert(submitted.empty());
    // Two adjacent pages, deliberately different cell advances.
    auto glyph=[](uint64_t tag,int start,int x,int width,char code) {
        quad(x,433,width,14);
        float l=start/64.f,r=(start+width)/64.f,t=1.f/16,b=15.f/16;
        uv[0]={l,t,0,1,r,t,0,1,l,b,0,1};
        uv[1]={l,b,0,1,r,t,0,1,r,b,0,1};
        submitted.clear();
        assert(rooms::draw({tag,0,64,16,2},v,colors,uv,2));
        assert(submitted.size()==4);
        const auto m=lettering::metrics[int(code)];
        double s=(submitted[2].y-submitted[0].y)/(m[3]-m[1]+2);
        return Point{s,submitted[0].y-s*(m[1]-48)};
    };
    auto a=glyph(0xacbd1e644c6aeb19ULL,1,315,4,'h');
    auto b=glyph(0x47ca91cec3bcd1b8ULL,11,319,8,'y');
    assert(fabs(a.x-b.x)<1e-6 && fabs(a.y-b.y)<1e-6);
    assert(fabs(a.y*4.5-round(a.y*4.5))<1e-6);
    auto next=[&]() { rooms::present(); swap(dc); };
    next();
    assert(fabs(extent()-358)<.001);
    next();
    assert(fabs(extent()-480)<.001);
    next();
    glEnable(GL_SCISSOR_TEST);
    glScissor(480,270,2880,1620);
    assert(fabs(extent()-358)<.001);
    glDisable(GL_SCISSOR_TEST);
    next();
    for (int i=0;i<2;++i) {
        assert(fabs(extent()-358)<.001 && widePlate);
        next();
    }
    // A verified launch starts at the final pitch even before a wall
    // spans both borders. A narrow viewport/scissor keeps its own clip.
    const materials::Key alpha{0x098ec6eff2b2e77aULL,0x68c69c46,128,128,5};
    auto mask=[&](int count,int top,bool texture) {
        TVertexStruct batch[36]{};
        quad(1,float(top),638,float(480-2*top));
        for (int i=0;i<count;++i) batch[i]=v[i%2];
        OpenGL.Texture=texture;
        Glide.State.DepthBufferWritting=false;
        assert(!worldBatch(texture ? alpha : materials::Key{},batch,count,false,false,sky) && sky);
    };
    auto wall=[&](int top,int bottom) {
        quad(1,float(top),638,float(bottom-top));
        for (auto& t:v) { t.az=t.bz=.1f; t.cz=.2f; }
        Glide.State.DepthBufferWritting=true;
        const bool spatial=worldBatch({},v,2,false,false,sky);
        return extent(sky,spatial);
    };
    // A full-width perspective wall can lead the sky. A menu plate,
    // constant-W panel, off-center wall or target subview cannot.
    for (int y:{2,7,28,45,59}) {
        camera()={};
        assert(fabs(wall(y,480-y)-358)<.001);
        next();
        camera()={};
        assert(fabs(wall(y,474-y)-480)<.001);
        next();
        auto box=active.clip(0,y,639,479-y,Origin::UpperLeft).viewport;
        glViewport(box.x,box.y,box.width,box.height);
        quad(1,float(y),638,float(480-2*y));
        for (int format:{2,5,11}) {
            const materials::Key panel{1,7,128,128,format};
            for (bool write:{false,true}) {
                for (auto& t:v) t.az=t.bz=t.cz=write ? .5f : 0;
                Glide.State.DepthBufferWritting=write;
                const bool spatial=worldBatch(panel,v,2,false,false,sky);
                WorldView ui(sky,spatial);
                assert(!ui.expanded && !camera().bars && !flight);
            }
        }
        plates::shipyardFrame()=true;
        { WorldView shipyard(false,true); assert(!shipyard.expanded && !flight); }
        plates::shipyardFrame()=false;
        widePlate=true;
        Glide.State.DepthBufferWritting=false;
        quad(1,float(y),638,float(480-2*y));
        assert(!worldBatch(alpha,v,2,false,false,sky) && !sky);
        widePlate=false;
        glViewport(480,0,720,720);
        mask(2,y,true);
        { WorldView mfd(sky,false); assert(!mfd.expanded && !camera().bars && !flight); }
        glViewport(480,0,2880,2160);
        quad(1,1,638,478);
        assert(!worldBatch(alpha,v,2,false,true,sky) && sky);
        assert(fabs(extent(sky,false)-478)<.001 && fullFlight());
        next();
    }
    for (int mode:{0,1,2}) {
        camera()={};
        const auto strip=active.clip(1,236,639,244,Origin::UpperLeft).viewport;
        if (mode==1) glViewport(strip.x,strip.y,strip.width,strip.height);
        if (mode==2) {
            glEnable(GL_SCISSOR_TEST);
            glScissor(strip.x,strip.y,strip.width,strip.height);
        }
        mask(8,236,false);
        if (!mode) assert(fabs(extent(sky,false)-358)<.001);
        else {
            WorldView opening(sky,false);
            assert(!opening.expanded && camera().opening && !flight);
            GLint box[4];
            glGetIntegerv(mode==1 ? GL_VIEWPORT : GL_SCISSOR_BOX,box);
            assert(box[1]==strip.y && box[3]==strip.height);
            glDisable(GL_SCISSOR_TEST);
            glViewport(480,0,2880,2160);
            // Flat UI and a target preview cannot consume pending evidence.
            WorldView ui;
            assert(!ui.expanded);
            glViewport(480,0,720,720);
            WorldView preview(false,true);
            assert(!preview.expanded && camera().opening);
            glViewport(480,0,2880,2160);
        }
        assert(fabs(wall(61,240)-358)<.001 && !camera().opening);
        assert(fabs(wall(61,419)-358)<.001);
        next();
    }
    camera()={};
    mask(24,30,true);
    assert(fabs(extent(sky,false)-358)<.001);
    mask(24,60,true);
    assert(fabs(extent(sky,false)-358)<.001);
    next();
    camera()={};
    glViewport(484,1062,2871,36);
    mask(8,236,false);
    { WorldView strip(sky,false); assert(!strip.expanded && camera().opening); }
    next();
    glViewport(480,0,2880,2160);
    assert(!camera().opening && fabs(wall(61,240)-480)<.001);
    next();
    // A flush with neither clip nor prior evidence precedes the CPU mask.
    glClearDepth(1);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_ALWAYS);
    glDepthMask(GL_TRUE);
    {
        WorldView early(false,true);
        glColor3f(0,1,0);
        glRectd(40,180,600,300);
    }
    assert(!green(320,165));
    quad(1,61,638,358);
    Glide.State.DepthBufferWritting=false;
    OpenGL.Texture=false;
    worldBatch({},v,2,false,false,sky);
    assert(fabs(extent(sky,false)-358)<.001);
    assert(green(320,165)>200 && !green(320,150));
    float depth=1;
    glReadPixels(1920,int((480-165)*4.5),1,1,GL_DEPTH_COMPONENT,GL_FLOAT,&depth);
    assert(fabs(depth-.5)<.001);
    assert(glGetError()==GL_NO_ERROR);
    const GLuint cached=cropFbo, color=scratch.buffers[0], z=scratch.buffers[1];
    assert(cached && color && z);
    cropEarlyWorld();
    assert(cropFbo==cached && scratch.buffers[0]==color && scratch.buffers[1]==z);
    assert(green(320,150)>200 && glGetError()==GL_NO_ERROR);
    assert(toggle() && !cropFbo && !scratch.buffers[0] && !scratch.buffers[1]);
    printf("%s transition, pills and cross-page type passed\n",glGetString(GL_RENDERER));
    lettering::release(); target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}
"""
