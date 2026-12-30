"""Full-raster station and menu checks on the actual x86 WGL resolve path."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tests.test_widescreen_subscreens import GEOMETRY, INCLUDES
from tools.glide import rooms


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class CanvasTests(unittest.TestCase):
    def test_pixels(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, FIXTURE)
            for wide in (False, True):
                name = "LabRoomWide" if wide else "LabRoom"
                (root / f"{name}2.pack").write_bytes(rooms.pack(2, wide=wide))
            subprocess.run([exe], cwd=root, check=True, timeout=180)


FIXTURE = INCLUDES + GEOMETRY + r"""
static int page,edgeCase;
static void inspectSwap(HDC) {
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    const int w=desktopWidth,h=desktopHeight;
    std::vector<unsigned char> pixels(w*h*3);
    glReadPixels(0,0,w,h,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    assert(glGetError()==GL_NO_ERROR);
    // Check every column outside the original image, not just the corners.
    std::vector<int> lit(w);
    for (int y=0;y<h;++y) {
        const auto* row=pixels.data()+3*y*w;
        for (int x=0;x<w/8;++x) for (int col:{x,w-1-x}) {
            const auto* p=row+3*col;
            lit[col]+=p[0] || p[1] || p[2];
        }
    }
    for (int x=0;x<w/8;++x) for (int col:{x,w-1-x}) {
        if (!lit[col]) fprintf(stderr,"page %d width %d blank %d\n",page,w,col);
        assert(lit[col]);
        if (edgeCase) assert(lit[col]==h);
    }
    if (edgeCase) return; // A clipped retail border is intentionally black.
    for (int x:{w/8,7*w/8}) {
        int sum=0,outliers=0;
        for (int y=0;y<h;++y) {
            const auto* p=pixels.data()+3*(y*w+x);
            int d=0;
            for (int c=0;c<3;++c) d+=std::abs(int(p[c])-p[c-3]);
            sum+=d;
            outliers+=d>48;
        }
        // Allow crossing features, reject sustained changes in luminance.
        if (sum>12*h || outliers>h/16)
            fprintf(stderr,"page %d width %d x %d delta %d rows %d\n",page,w,x,sum/h,outliers);
        assert(sum<=12*h && outliers<=h/16);
    }
}

template<class DrawPage>
static void check(HDC dc,DrawPage draw) {
    using namespace presentation;
    for (bool wide:{false,true}) {
        active.wide=wide;
        widePlate=false;
        const auto s=active.safe();
        glDisable(GL_SCISSOR_TEST);
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        glViewport(s.x,0,s.width,s.height);
        glScissor(s.x,0,s.width,s.height);
        glEnable(GL_SCISSOR_TEST);
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        glOrtho(0,640,480,0,-1,1);
        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();
        draw();
        const bool stale=wide && edgeCase==4 && defaultFbo();
        if (stale) {
            scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
            glReadBuffer(GL_FRONT);
            scene::api.bindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
            glDrawBuffer(GL_NONE);
        }
        terminal_screens::reset();
        if (stale) {
            GLint value;
            glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&value); assert(!value);
            glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&value); assert(!value);
            glGetIntegerv(GL_READ_BUFFER,&value); assert(value==GL_FRONT);
            glGetIntegerv(GL_DRAW_BUFFER,&value); assert(value==GL_NONE);
            glReadBuffer(GL_BACK);
            glDrawBuffer(GL_BACK);
            scene::api.bindFramebuffer(GL_FRAMEBUFFER,defaultFbo());
            glDrawBuffer(GL_COLOR_ATTACHMENT0);
        }
        if (wide && edgeCase) {
            assert(terminal::loadingPlate());
            terminal::wings({0,0,0},{0,0,0},{0,0,0},0,1);
        }
        assert(widePlate==wide);
        rooms::present();
        if (wide) resolve(dc);
        else {
            std::vector<unsigned char> guard(960*2160*3);
            glReadPixels(2880,0,960,2160,GL_RGB,GL_UNSIGNED_BYTE,guard.data());
            for (auto value:guard) assert(!value);
        }
        assert(glGetError()==GL_NO_ERROR);
    }
    ++page;
}

// Stand-in for already submitted game art. No installation or retail data.
static void original() {
    station::Draw state;
    terminal::gradient(0,0,640,480,station::midnight,station::steel);
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    _set_error_mode(_OUT_TO_STDERR);
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    for (int width:{3840,2560,1920}) {
        desktopWidth=width; desktopHeight=width*9/16;
        HWND child{};
        HDC dc{};
        HGLRC rc{};
        assert(presentation::tryContext(nullptr,3840,child,dc,rc));
        assert(scene::api.load());
        page=0;
        for (const auto& sheet:terminal_screens::sheets) check(dc,[&] {
            tiles(sheet,[](materials::Key k,int) {
                rooms::observe(k,v,colors,2);
                terminal_screens::draw(k,v,colors,uv,2);
            });
        });
        for (const auto& sheet:contracts::sheets) check(dc,[&] {
            tiles(sheet,[](materials::Key k,int) {contracts::draw(k,v,colors,uv,2);});
            contracts::present();
        });
        for (const auto& sheet:navigation::sheets) check(dc,[&] {
            tiles(sheet,[](materials::Key k,int) {navigation::draw(k,v,colors,uv,2,true);});
            for (auto cloud:navigation::clouds) {
                const auto b=cloud.box;
                quad(b.left,b.top,b.width,b.height,128.f/255);
                navigation::draw({cloud.key,0,256,cloud.height,11},v,colors,uv,2,true);
            }
            navigation::present();
        });
        for (unsigned i=0;i<frontend::count;++i) check(dc,[&] {
            original();
            frontend::render(frontend::Screen(i));
        });
        for (auto tag:{0x81451cd5be1688fcULL,0xa9a04da4401d4a92ULL,0x5bed6ca051548c76ULL})
            for (edgeCase=0;edgeCase<=4;++edgeCase) check(dc,[&] {
                quad(0,0,256,256);
                assert(!terminal_screens::draw({tag,0,256,256,11},v,colors,uv,2));
                assert(terminal_screens::textScreen());
                const auto area=presentation::active.safe();
                if (edgeCase==1) glScissor(area.x+32,0,area.width-32,area.height);
                if (edgeCase==2) glScissor(area.x,0,area.width-32,area.height);
                if (edgeCase==3) glScissor(area.x,5,area.width-5,area.height-5); // 639x479
                original();
            });
        edgeCase=0;
        check(dc,[] {
            original();
            quad(158,89,145,28);
            assert(!terminal_screens::draw({0xb8fae53fe0fc8e4cULL,0,256,128,11},v,colors,uv,2));
        });
        for (auto tag:{0x0b02c707b147083eULL,0x6e2f51d1d7f325c4ULL,0x1216ddcdb7b4b573ULL,
                       0xe373ac009a9a2ce9ULL,0x7f732bf6b3a6c55bULL,0xad00e485ad7ba910ULL,
                       0x5c50fd618a156c5dULL,0x1fb45e6f7ec350cbULL,0xbf2f701562e8cbb2ULL,
                       0x420fe3382c907f1dULL,0xd68bd219c35acb30ULL,0x03b0cd98b6c7db33ULL})
            check(dc,[&] {
                quad(0,0,256,256);
                assert(!terminal_screens::draw({tag,0,256,256,11},v,colors,uv,2));
                original();
            });
        printf("%s %dx%d: %d pages passed\n",glGetString(GL_RENDERER),width,desktopHeight,page);
        navigation::release();
        contracts::release();
        lettering::release();
        presentation::target.release();
        assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
        ReleaseDC(child,dc);
        presentation::close();
    }
}
"""
