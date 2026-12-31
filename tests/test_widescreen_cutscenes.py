"""Exercise the driver's cockpit-free triangle decision in a real x86 WGL context."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tools.glide import model


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class Cutscenes(unittest.TestCase):
    def test_external_cameras(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, BODY)
            (root / "LabShape.pack").write_bytes(model.pack("kite")[1])
            subprocess.run([exe], cwd=root, check=True, timeout=90)


BODY = r"""
static int failures, shot;
static const materials::Key night{0xf3d629e48f19fe88ULL,0x0273f3c2,128,128,5};

static void batch(const materials::Key& material,TVertexStruct* v,long count,bool write,bool marker=false) {
    Glide.State.DepthBufferWritting=write;
    glDepthMask(write);
    bool sky=false;
    const bool spatial=presentation::worldBatch(material,v,count,false,false,sky);
    presentation::WorldView world(sky,spatial);
    if (shot<0) { assert(!world.expanded && !presentation::flight); return; }
    if (marker) {
        glColor3f(1,0,0);
        glBegin(GL_TRIANGLE_FAN);
        for (int i=0;i<=128;++i)
            glVertex3d((shot>=2 ? 44 : -52)+32*cos(i*.049087385),240+32*sin(i*.049087385),.1);
        glEnd();
    } else {
        glColor3f(0,.5f,1);
        glBegin(GL_TRIANGLES);
        for (long i=0;i<count;++i) {
            glVertex3f(v[i].ax,v[i].ay,v[i].az);
            glVertex3f(v[i].bx,v[i].by,v[i].bz);
            glVertex3f(v[i].cx,v[i].cy,v[i].cz);
        }
        glEnd();
    }
}

static void inspectSwap(HDC dc) {
    using namespace presentation;
    const int w=presentation::display.width,h=presentation::display.height;
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    std::vector<unsigned char> pixels(w*h*4);
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    int black=0,l=w,r=-1,t=h,b=-1;
    for (int y=0;y<h;++y) for (int x=0;x<w;++x) {
        auto p=&pixels[4*(y*w+x)];
        if (!p[0] && !p[1] && !p[2]) ++black;
        if (x<w/8 && p[0]>127) {
            l=(std::min)(x,l); r=(std::max)(x,r);
            t=(std::min)(y,t); b=(std::max)(y,b);
        }
    }
    printf("%s %dx%d shot=%d black=%d marker=%dx%d\n",glGetString(GL_RENDERER),w,h,shot,black,r<0 ? 0 : r-l+1,b<0 ? 0 : b-t+1);
    fflush(stdout);
    if (active.wide) {
        if (black || abs(r-l-b+t)>1 || abs(r-l+1-(shot>=2 ? h*64./358 : w*3./40))>1) ++failures;
    } else {
        assert(presentation::display.x==desktopWidth/8 && w==desktopWidth*3/4);
        if (shot>=2) {
            // Classic keeps the 60-unit bars and the original pixel pitch.
            assert(black>=w*h/4 && abs(r-l+1-h*64./480)<=1 && abs(r-l-b+t)<=1);
        } else assert(r==-1);
    }
    assert(glGetError()==GL_NO_ERROR && SwapBuffers(dc));
}

static void render(int w,int h,bool wide) {
    using namespace presentation;
    desktopWidth=w; desktopHeight=h;
    UserConfig.InitFullScreen=true;
    SetEnvironmentVariableA("TACHYON_RENDER_HEIGHT",nullptr);
    HWND child{}; HGLRC rc{}; HDC dc{};
    assert(tryContext(nullptr,wide ? 3840 : 2880,child,dc,rc) && scene::api.load());
    assert(!defaultFbo() && active.height==h && OpenGL.WindowHeight==h);
    assert(OpenGL.WindowWidth==active.safeWidth());
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    OpenGL.Texture=true;
    TVertexStruct sky[]={{1,61,0,1,639,61,0,1,1,419,0,1},
                         {1,419,0,1,639,61,0,1,639,419,0,1}};
    TVertexStruct dome[]={{1,1,0,1,639,1,0,1,1,479,0,1},
                          {1,479,0,1,639,1,0,1,639,479,0,1}};
    // The game clips a bay wall to the camera before submitting it to Glide.
    TVertexStruct wall[]={{1,61,.02f,1,639,61,.02f,1,1,419,.04f,1},
                          {1,419,.04f,1,639,61,.02f,1,639,419,.04f,1}};
    TVertexStruct bay[]={{-110,0,.02f,1,750,0,.02f,1,-110,480,.04f,1},
                         {-110,480,.04f,1,750,0,.02f,1,750,480,.04f,1}};
    TVertexStruct panels[]={{1,60,.5f,1,639,60,.5f,1,1,420,.5f,1},
                            {1,420,.4f,1,639,60,.4f,1,639,420,.4f,1}};
    const materials::Key menu{0,0,256,256,11};
    for (int i=0;i<8;++i) {
        glDisable(GL_SCISSOR_TEST);
        glDepthMask(GL_TRUE);
        glClearDepth(0);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        // Both grClipWindow and CPU-only clipping occur in this path.
        const int margin=i==2 || i==3 ? 60 : i==6 ? 61 : 1;
        const auto box=active.clip(1,margin,639,480-margin,Origin::UpperLeft).viewport;
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        glOrtho(1,639,480-margin,margin,-1,1);
        glMatrixMode(GL_MODELVIEW);
        glViewport(box.x,box.y,box.width,box.height);
        glScissor(box.x,box.y,box.width,box.height);
        glEnable(GL_SCISSOR_TEST);
        glClearDepth(1);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        if (i%2) glDisable(GL_SCISSOR_TEST);
        shot=-1;
        Glide.State.DepthBufferMode=GR_DEPTHBUFFER_DISABLE;
        batch({},wall,2,true);
        Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
        batch(menu,sky,2,false);
        batch(menu,panels,2,true);
        widePlate=true; // A station console has already supplied its wings.
        batch({},bay,2,true);
        widePlate=false;
        glViewport(box.x,box.y,720,720);
        batch(night,sky,2,false);
        batch({},bay,2,true);
        glViewport(box.x,box.y,box.width,box.height);
        OpenGL.Blend=true;
        batch({},bay,2,true);
        OpenGL.Blend=false;
        assert(!widePlate);
        shot=i;
        OpenGL.Texture=i!=3;
        if (!i) batch({},bay,2,true);
        else if (i==1) batch(night,dome,2,false);
        else if (i==4) batch({},wall,2,true);
        else if (i==6) {
            // No single batch needs to span the inset when the viewport does.
            wall[0].cy=wall[1].ay=wall[1].cy=240;
            batch({},wall,2,true);
            wall[0].ay=wall[0].by=wall[1].by=240;
            wall[0].cy=wall[1].ay=wall[1].cy=419;
            batch({},wall,2,true);
        } else if (i==7) {
            wall[0].ay=wall[0].by=wall[1].by=60;
            wall[0].cy=wall[1].ay=wall[1].cy=420;
            batch({},wall,2,true);
        } else batch(night,sky,2,false);
        OpenGL.Texture=true;
        assert(flight==wide && widePlate==wide);
        // A deferred draw can see the restored full clip without the mask.
        if (wide && i==2) glViewport(offset(),0,active.safeWidth(),h);
        batch({},bay,2,true,true);
        if (i==2) glViewport(box.x,box.y,box.width,box.height);
        if (wide && (i==1 || i==4)) {
            // A deferred flyby flush has no cockpit or sky argument. Verify
            // the actual SHP1 mesh writes depth beyond the old right edge.
            WorldView flyby;
            glClear(GL_DEPTH_BUFFER_BIT);
            assert(flyby.expanded && scene::begin(true));
            static registration::DepthGrid empty;
            registration::Frame pose{{i==4 ? 12. : 16.,0,-32},{1,0,0},{0,1,0},{0,0,1},1,0,0};
            assert(airframe::draw(pose,empty));
            scene::end();
            scene::restore(false);
            std::vector<float> depth(offset()*h);
            glReadPixels(w-offset(),0,offset(),h,GL_DEPTH_COMPONENT,GL_FLOAT,depth.data());
            unsigned covered=0;
            for (auto d:depth) if (d<1) ++covered;
            assert(covered>100);
        }
        GLint restored[4];
        glGetIntegerv(GL_VIEWPORT,restored);
        assert(restored[0]==box.x && restored[1]==box.y && restored[2]==box.width && restored[3]==box.height);
        assert(bool(glIsEnabled(GL_SCISSOR_TEST))==!(i%2));
        assert(flight==widePlate);
        widePlate=false; // rooms::present consumes the flag before swap.
        swap(dc);
        assert(!flight);
    }
    airframe::release();
    scene::release();
    releaseTargets();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    for (int w : {3840,2560,2160,1920}) {
        render(w,w*9/16,true);
        render(w,w*9/16,false);
    }
    return failures ? 1 : 0;
}
"""
