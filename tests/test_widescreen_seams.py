"""Check both safe-area boundaries before and after a real x86 WGL resolve."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tools.glide import cabin, worlds


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class WidescreenSeams(unittest.TestCase):
    def test_flight_boundaries(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, SEAMS)
            (root / "LabCabinWide.pack").write_bytes(cabin.pack_wide())
            (root / "LabWorld9.pack").write_bytes(worlds.pack(9, worlds.ROOT / "night.png"))
            subprocess.run([exe], cwd=root, check=True, timeout=90)


SEAMS = r"""
RenderStruct OGLRender{};
#undef near
#include "canopy.cpp"
#include "worlds.cpp"
void placement::flush() {}

static bool reference, cockpit;
static unsigned failures;

static void border() {
    using namespace presentation;
    const TColorStruct black{0,0,0,1,0,0,0,1}, color{0,0,0,1,0,.5f,0,1};
    const TVertexStruct edges[]={
        {0,0,0,1,0,479,0,1}, {639,479,0,1,639,0,0,1},
        {0,479,0,1,639,479,0,1}, {639,0,0,1,0,0,0,1}};
    WorldView world;
    assert(world.expanded);
    glPushAttrib(GL_ENABLE_BIT|GL_CURRENT_BIT);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_BLEND);
    for (const auto& v : edges) {
        assert(!world.frameLine(v,color,black) && !world.frameLine(v,black,color));
        if (world.frameLine(v,black,black)) continue;
        glBegin(GL_LINES);
        glColor4fv(&black.ar); glVertex3fv(&v.ax);
        glColor4fv(&black.br); glVertex3fv(&v.bx);
        glEnd();
    }
    // Keep dark HUD strokes and lines crossing the old frame.
    for (const auto& v : {TVertexStruct{0,100,0,1,0,479,0,1},
                          TVertexStruct{1,0,0,1,1,479,0,1},
                          TVertexStruct{-2,100,0,1,642,100,0,1}})
        assert(!world.frameLine(v,black,black));
    glPopAttrib();
}

static void inspectSwap(HDC dc) {
    const int w=desktopWidth,h=desktopHeight;
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    static std::vector<unsigned char> expected;
    std::vector<unsigned char> pixels(2*17*h*4);
    for (int side : {0,1}) {
        const int start=(side ? 7*w/8 : w/8)-8;
        glReadPixels(start,0,17,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data()+side*17*h*4);
        for (int x=0;x<17;++x) {
            int dark=0, changed=0;
            for (int y=0;y<h;++y) {
                const int i=4*((side*h+y)*17+x);
                // Compare the entire cabin to a full-clip reference, including
                // legitimate dark artwork. Open space must be lit on every row.
                if ((!cockpit || (y>h*35/100 && y<h*89/100)) &&
                    !(pixels[i] || pixels[i+1] || pixels[i+2])) ++dark;
                if (!cockpit && y==h*275/480) {
                    assert(std::abs(int(pixels[i])-150)<=2 && std::abs(int(pixels[i+1])-80)<=2);
                }
                if (!reference && memcmp(&pixels[i],&expected[i],3)) ++changed;
            }
            if (dark || changed) {
                fprintf(stderr,"%d cabin=%d x=%d black=%d changed=%d\n",w,cockpit,start+x,dark,changed);
                ++failures;
            }
        }
    }
    if (reference) expected=pixels;
    assert(glGetError()==GL_NO_ERROR && SwapBuffers(dc));
}

// A uniform witness crosses both old edges. Reproduce a closing destination
// double, then check absolute intensity as well as continuity after resolve.
static void closingBlend() {
    using namespace presentation;
    TVertexStruct v[]={{0,0,0,1,639,0,0,1,0,479,0,1},
                       {0,479,0,1,639,0,0,1,639,479,0,1}};
    const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1};
    TColorStruct colors[]={white,white};
    OGLRender.TColor=colors;
    OpenGL.Texture=false;
    OpenGL.Blend=true;
    Glide.State.DepthBufferWritting=false;
    glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_SCISSOR_BIT);
    glEnable(GL_BLEND);
    glBlendFunc(GL_DST_COLOR,GL_ONE);
    auto draw=[&](bool exterior) { return canopy::submit({},v,2,false,exterior)==canopy::Displayed; };
    if (!cockpit) {
        assert(fullFlight() && !draw(false));
        active.wide=false;
        assert(!fullFlight() && !draw(true));
        active.wide=true;
        cameraFrame=true;
        assert(!fullFlight() && !draw(fullFlight()));
        cameraFrame=false;
        colors[1].cr=.5f;
        assert(!draw(true));
        colors[1]=white;
        v[1].cz=.1f;
        assert(!draw(true));
        v[1].cz=0;
        v[0].bx=v[1].bx=v[1].cx=320;
        assert(!draw(true));
        v[0].bx=v[1].bx=v[1].cx=639;
        glPushAttrib(GL_SCISSOR_BIT);
        glEnable(GL_SCISSOR_TEST);
        glScissor(480,0,640,480);
        assert(!draw(true));
        glPopAttrib();
    }
    assert(draw(!cockpit && fullFlight()));
    glPopAttrib();
    OpenGL.Blend=false;
    OGLRender.TColor=nullptr;
}

static void frame(HDC dc,int left,int right,bool scissor) {
    using namespace presentation;
    reference=left==0 && right==640;
    flight=widePlate=false;
    glDisable(GL_SCISSOR_TEST);
    glClearColor(0,0,0,1);
    glClearDepth(0); // A prior scene occludes the incoming dome wherever depth survives.
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    const auto box=active.clip(left,left,right,reference ? 480 : 479,Origin::UpperLeft).viewport;
    glViewport(box.x,box.y,box.width,box.height);
    glEnable(GL_SCISSOR_TEST);
    glScissor(box.x,box.y,box.width,box.height);
    glClearDepth(1);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    if (!scissor) glDisable(GL_SCISSOR_TEST); // grBufferClear disables it after clearing.
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    TVertexStruct v[]={{1,1,0,1,639,1,0,1,1,479,0,1},
                       {1,479,0,1,639,1,0,1,639,479,0,1}};
    const TTextureStruct uv[]={{.09,.2,0,1,.91,.2,0,1,.09,.8,0,1},
                               {.09,.8,0,1,.91,.2,0,1,.91,.8,0,1}};
    {
        WorldView skyPass(dome(v,2));
        assert(skyPass.expanded && flight && widePlate);
        assert(worlds::draw({0xf3d629e48f19fe88ULL,0x0273f3c2,128,128,5},v,uv,2));
    }
    {
        WorldView space;
        assert(space.expanded);
        glDisable(GL_BLEND);
        glDisable(GL_TEXTURE_2D);
        glDisable(GL_DEPTH_TEST);
        glColor3ub(75,40,15);
        glRecti(-10,200,650,210);
    }
    if (cockpit) {
        auto plate=canopy::forward();
        assert(plate && plate.wide);
        canopy::display(plate,canopy::Kite);
    }
    closingBlend();
    // The reference omits the border. Compare every RGB sample after
    // resolve, including partially attenuated and naturally dark pixels.
    if (!reference) border();
    GLint vp[4],clip[4];
    glGetIntegerv(GL_VIEWPORT,vp);
    glGetIntegerv(GL_SCISSOR_BOX,clip);
    assert(vp[0]==box.x && vp[1]==box.y && vp[2]==box.width && vp[3]==box.height);
    assert(!memcmp(vp,clip,sizeof(vp)) && bool(glIsEnabled(GL_SCISSOR_TEST))==scissor);
    resolve(dc);
    canopy::present();
}

static void render(int w,int h) {
    using namespace presentation;
    desktopWidth=w;
    desktopHeight=h;
    HWND child{};
    HGLRC rc{};
    HDC dc{};
    assert(tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
    printf("x86 %s %dx%d\n",glGetString(GL_RENDERER),w,h);
    glViewport(offset(),0,720,720);
    const TVertexStruct edge{0,0,0,1,0,479,0,1};
    const TColorStruct black{};
    { WorldView mfd(true); assert(!mfd.expanded && !flight && !mfd.frameLine(edge,black,black)); }
    active.wide=false;
    glViewport(0,0,2880,2160);
    { WorldView classic(true); assert(!classic.frameLine(edge,black,black)); }
    active.wide=true;
    for (bool cabin : {false,true}) {
        cockpit=cabin;
        frame(dc,0,640,false);
        frame(dc,1,639,false);
        frame(dc,0,639,true);
    }
    canopy::release();
    worlds::release();
    scene::release();
    target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    render(3840,2160);
    render(2560,1440);
    render(1920,1080);
    return failures ? 1 : 0;
}
"""
