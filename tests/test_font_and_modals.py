"""Read back Escape chrome and measure submitted glyphs on the x86 WGL path."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tests.test_widescreen_subscreens import GEOMETRY, INCLUDES


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class FontAndModals(unittest.TestCase):
    def test_pixels(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, FIXTURE)
            subprocess.run([exe], cwd=root, check=True, timeout=90)


CAPTURE = r"""
static std::vector<presentation::Point> submitted;
static void vertex(double x,double y) {
    submitted.push_back({x,y});
    glVertex2d(x,y);
}
#define glVertex2d vertex
#include "lettering.cpp"
#undef glVertex2d
#include "dials.cpp"
namespace canopy {
void fallback(const char*) {}
void shieldProfile(unsigned) {}
unsigned cockpitSequence() { return 0; }
bool courierView() { return false; }
bool cockpitDrawn() { return false; }
}
"""
FIXTURE = INCLUDES.replace('#include "lettering.cpp"', CAPTURE).replace(
    "namespace dials { void present() {} void release() {} }", ""
) + GEOMETRY + r"""
static void inspectSwap(HDC) {}
template<unsigned N>
void chrome(const instruments::Rect (&parts)[N]) {
    TVertexStruct mesh[2*N];
    TColorStruct tone[2*N];
    for (unsigned i=0;i<N;++i) {
        const auto& b=parts[i];
        quad(b.left,b.top,b.width,b.height);
        memcpy(mesh+2*i,v,sizeof v);
        tone[2*i]=tone[2*i+1]={0,0,.251f,1,0,0,.251f,1,0,0,.251f,1};
    }
    const materials::Key sheet{0x0b23d3fd2f722a6dULL,0,64,64,2};
    bool sky=false;
    const bool spatial=presentation::worldBatch(sheet,mesh,2*N,false,false,sky);
    presentation::WorldView view(sky,spatial);
    assert(!view.expanded && !presentation::camera().cinematic && !presentation::flight);
    assert(dials::commands(sheet,mesh,tone,2*N));
}
static void expect(double x,double y,int r,int g,int b) {
    unsigned char rgb[4]{};
    glReadPixels(int(480+x*4.5),int((480-y)*4.5),1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
    assert(abs(rgb[0]-r)<=2 && abs(rgb[1]-g)<=2 && abs(rgb[2]-b)<=2);
}
int main() {
    _set_error_mode(_OUT_TO_STDERR);
    desktopWidth=3840; desktopHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(presentation::tryContext(nullptr,3840,child,dc,rc));
    assert(scene::api.load());
    glViewport(480,0,2880,2160);
    glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glLoadIdentity();
    glClearColor(0,0,0,1); glClear(GL_COLOR_BUFFER_BIT);
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.Texture=true;
    chrome(keychart::tab);
    chrome(keychart::body);
    dials::present();
    glClear(GL_COLOR_BUFFER_BIT);
    chrome(keychart::exitTab);
    chrome(keychart::exitBody);
    // Flight gain doubles these framebuffer values later.
    expect(230,78,1,2,47);
    expect(230,88.5,127,0,0);
    expect(296.5,153,127,27,16);
    expect(325,154,0,1,56);
    using namespace lettering;
    assert(kern['A']['V']<0 && advance['W']>advance['0']);
    submitted.clear();
    caption("0WMgyj",300,240,22,54,0);
    assert(submitted.size()==24);
    double previous=0;
    int n=0;
    for (char id:"0WMgyj") {
        if (!id) break;
        const auto m=metrics[int(id)];
        const auto a=submitted[n], b=submitted[n+2];
        const double sx=(b.x-a.x)/(m[2]-m[0]+2), sy=(b.y-a.y)/(m[3]-m[1]+2);
        assert(fabs(sx-sy)<1e-6 && (!n || fabs(previous-sx)<1e-6));
        const double base=(a.y-sy*(m[1]-48))*4.5;
        assert(fabs(base-round(base))<1e-6);
        if (n>=12) assert(b.y*4.5>base);
        previous=sx; n+=4;
    }
    quad(100,100,7,12,.4f);
    const TTextureStruct tex[]={{1.f/64,1.f/16,0,1,8.f/64,1.f/16,0,1,1.f/64,13.f/16,0,1},
        {1.f/64,13.f/16,0,1,8.f/64,1.f/16,0,1,8.f/64,13.f/16,0,1}};
    const materials::Key key{0x12bcb5f457169746ULL,0,64,16,2};
    assert(lettering::draw(key,v,colors,tex,2,{},false));
    unsigned char pixels[36*60*4];
    glReadPixels(930,1650,36,60,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    int peak=0;
    for (int i=0;i<36*60;++i) peak=(std::max)(peak,int(pixels[4*i]));
    assert(peak>=90 && peak<=98);
    // One unknown column keeps the adjacent known glyph retail. The
    // separated word still gets its shadow and foreground, in order.
    TVertexStruct mesh[6];
    TColorStruct shades[6];
    TTextureStruct mixed[6];
    for (int i=0;i<3;++i) {
        quad(i==2 ? 140 : 100+7*i,100,7,12,.4f);
        memcpy(mesh+2*i,v,sizeof v);
        memcpy(shades+2*i,colors,sizeof colors);
        memcpy(mixed+2*i,tex,sizeof tex);
    }
    for (int i:{2,3}) {
        mixed[i].as+=.5f; mixed[i].bs+=.5f; mixed[i].cs+=.5f;
    }
    const unsigned kept=retainedCells();
    submitted.clear();
    assert(lettering::draw(key,mesh,shades,mixed,6,{},false));
    assert(retainedCells()==kept+2 && submitted.size()==8 && submitted[0].x>139);
    assert(fabs((submitted[0].y-submitted[4].y)*4.5-3)<1e-6);
    // Menu and loadout pages share verified columns. One unsupported
    // word should not send the next independent label back to retail.
    submitted.clear();
    assert(lettering::draw(key,mesh,shades,mixed,6,{},false,Terminal));
    assert(retainedCells()==kept+4 && submitted.size()==4 && submitted[0].x>139);
    char columns[9]{};
    const auto heading=terminalPage({0x9dff014f384d59c0ULL,0,128,16,2},columns);
    assert(heading.at(34)=='d' && heading.at(59)=='g' && !heading.at(35));
    for (unsigned id=1;id<=40;++id) {
        assert(!lettering::draw({id,0,64,16,2},v,colors,tex,2,{},false,Terminal));
        lettering::present();
    }
    assert(missedPages==16);
    colors[1].ba=.8f;
    assert(!lettering::draw(key,v,colors,tex,2,{},false));
    quad(100,100,34,20);
    const Page wide{1,64,TerminalCell,"W",{1}};
    const Page narrow{1,64,TerminalCell,"M",{1}};
    Glyph cell{};
    assert(cell.read(wide,v,colors,tex));
    assert(!cell.read(narrow,v,colors,tex));
    for (const auto& tube:{terminal::greenTube,terminal::amberTube,terminal::violetTube}) {
        glDisable(GL_SCISSOR_TEST);
        glClear(GL_COLOR_BUFFER_BIT);
        presentation::active.wide=true;
        presentation::widePlate=false;
        terminal::extend(tube.edge,tube.field,tube.line,.36,0,false,true,{1,1,1},true);
        assert(presentation::widePlate);
        for (int x:{0,479,3360,3839}) for (int y:{0,1080,2159}) {
            unsigned char rgba[4]{};
            glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
            assert(rgba[0]+rgba[1]+rgba[2]>0);
        }
    }
    assert(glGetError()==GL_NO_ERROR);
    printf("%s font and Escape passed\n",glGetString(GL_RENDERER));
    dials::release(); presentation::target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}
"""
