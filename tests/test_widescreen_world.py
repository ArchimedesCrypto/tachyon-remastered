"""Render a synthetic flight through the driver's x86 WGL projection and resolve."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tests.test_renderer import HERE
from tools.glide import cabin, model, worlds


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class WideWorld(unittest.TestCase):
    def test_world(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, WORLD)
            (root / "LabCabinWide.pack").write_bytes(cabin.pack_wide())
            (root / "LabShape.pack").write_bytes(model.pack("kite")[1])
            (root / "LabWorld9.pack").write_bytes(worlds.pack(9, worlds.ROOT / "night.png"))
            subprocess.run([exe], cwd=root, check=True, timeout=90)
            if os.getenv("WIDE_PREVIEW"):
                folder = HERE.parent / ".local/icons-preview"
                folder.mkdir(parents=True, exist_ok=True)
                rgb = (root / "world.rgb").read_bytes()
                image = Image.frombytes("RGB", (3840, 2160), rgb, "raw", "RGB", 0, -1)
                image.save(folder / "wave28d_wide_space_preview.png")


WORLD = r"""
RenderStruct OGLRender{};
#undef near
#include "canopy.cpp"
#include "worlds.cpp"
void placement::flush() {}

static void inspectSwap(HDC dc) {
    const int w=desktopWidth,h=desktopHeight;
    std::vector<unsigned char> pixels(w*h*3);
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    glReadPixels(0,0,w,h,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    int l=w,r=0,t=h,b=0;
    for (int y=h/2;y<2*h/3;++y)
        for (int x=0;x<w;++x) {
            auto p=&pixels[3*(y*w+x)];
            if (x<w/8 || x>=7*w/8) assert(p[2]>0);
            if (p[0]>170 && p[1]<10 && x<w/8) {
                if (x<l) l=x;
                if (x>r) r=x;
                if (y<t) t=y;
                if (y>b) b=y;
            }
        }
    printf("%s %dx%d circle %dx%d\n",glGetString(GL_RENDERER),w,h,r-l+1,b-t+1);
    fflush(stdout);
    assert(abs(r-l-b+t)<=1 && abs(r-l+1-w*3/40)<=1);
    if (w==3840) {
        auto f=fopen("world.rgb","wb");
        assert(f && fwrite(pixels.data(),pixels.size(),1,f)==1 && !fclose(f));
    }
    assert(glGetError()==GL_NO_ERROR && SwapBuffers(dc));
}

static void render(int w,int h) {
    using namespace presentation;
    desktopWidth=w;
    desktopHeight=h;
    HWND child{};
    HGLRC rc{};
    HDC dc{};
    assert(tryContext(nullptr,3840,child,dc,rc));
    assert(scene::api.load());
    glViewport(offset(),0,2880,2160);
    glScissor(offset(),0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    TVertexStruct v[]={{1,1,0,1,639,1,0,1,1,479,0,1},
                       {1,479,0,1,639,1,0,1,639,479,0,1}};
    assert(dome(v,2));
    glEnable(GL_SCISSOR_TEST);
    { WorldView inset(true); assert(!inset.expanded); }
    glDisable(GL_SCISSOR_TEST);
    {
        WorldView skyPass(dome(v,2));
        assert(skyPass.expanded && widePlate);
        const TTextureStruct uv[]={{.09,.2,0,1,.91,.2,0,1,.09,.8,0,1},
                                   {.09,.8,0,1,.91,.2,0,1,.91,.8,0,1}};
        assert(worlds::sky(orbit::Night,v,uv,2));
    }
    {
        WorldView world;
        assert(world.expanded);
        glColor3f(1,0,.3f);
        glBegin(GL_TRIANGLE_FAN);
        for (int i=0;i<=128;++i) glVertex2d(-160./3+32*cos(i*.049087385),200+32*sin(i*.049087385));
        glEnd();
        glEnable(GL_DEPTH_TEST);
        assert(scene::begin(true));
        static registration::DepthGrid empty;
        registration::Frame pose{{0,0,-32},{1,0,0},{0,1,0},{0,0,1},1,0,0};
        assert(airframe::draw(pose,empty));
        scene::end();
        scene::restore(false);
    }
    GLint vp[4];
    glGetIntegerv(GL_VIEWPORT,vp);
    assert(vp[0]==480 && vp[2]==2880);
    const auto plate=canopy::forward();
    assert(plate && plate.wide);
    {
        const auto pass=active.full(Pass::Wide);
        canopy::WideView view(pass);
        canopy::paint(plate,canopy::Kite,pass.ortho);
    }
    resolve(dc);
    assert(glGetError()==GL_NO_ERROR);
    input(true,false,true);
    assert(!active.wide && scene::backBuffer());
    input(true,false,true);
    assert(!active.wide);
    input(false,false,true);
    aspectHover=true;
    input(false,true,true);
    assert(active.wide && scene::backBuffer());
    assert(scene::begin(true));
    scene::end();
    assert(glGetError()==GL_NO_ERROR);
    canopy::release();
    worlds::release();
    airframe::release();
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
}
"""
