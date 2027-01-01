"""Exercise the driver's cockpit-free triangle decision in a real x86 WGL context."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tools.glide import extension, model, sources


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class Cutscenes(unittest.TestCase):
    def test_external_cameras(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            if not (sources.ROOT / "sources" / sources.REVISION / sources.ARCHIVE.name).is_file():
                self.skipTest("OpenGLide cache not populated")
            # Exercise the integrated viewport and scissor arithmetic, including
            # the inverted bounds. No queued triangles in this isolated caller.
            driver = root / "driver"
            driver.mkdir()
            sources.prepare(driver, False)
            extension.integrate(driver)
            misc = (driver / "grguMisc.cpp").read_text("latin1")
            clip = misc[misc.index("grClipWindow( FxU32"):]
            clip = clip[:clip.index("\n}") + 2]
            exe = compile_presentation(root, "void RenderDrawTriangles() {}\n"
                                       "namespace placement { void flush() {} }\n"
                                       "void FX_CALL " + clip + BODY)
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
    if (shot==-3) {
        std::vector<unsigned> pixels(active.wideWidth()*active.height);
        glReadPixels(0,0,active.wideWidth(),active.height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        for (unsigned p:pixels) assert(!(p&0xffffff));
        return;
    }
    if (shot==-2) return; // Transition frames read the back buffer before swap.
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

static void autopilot(HDC dc,bool wide) {
    using namespace presentation;
    const int w=active.drawable().width,h=active.height;
    const materials::Key alpha{0x098ec6eff2b2e77aULL,0x68c69c46,128,128,5};
    const materials::Key sector{0x36b694f5d49af9e2ULL,7,256,256,5};
    const auto safe=active.safe();
    const auto clip=[](int x,int y,int r,int b) {
        return active.clip(x,y,r,b,Origin::UpperLeft).viewport;
    };
    auto viewport=[](Rect box) { glViewport(box.x,box.y,box.width,box.height); };
    auto extent=[]() {
        GLdouble m[16];
        glGetDoublev(GL_PROJECTION_MATRIX,m);
        return -2/m[5];
    };
    shot=-2;
    camera()={};
    glDisable(GL_DEPTH_TEST);
    glReadBuffer(GL_BACK);
    std::vector<unsigned char> row(4*w);
    auto frame=[&](const materials::Key& key,int y,int path) {
        // Retail inclusive viewport, scissor-only, CPU-only and a split
        // opaque world with an exclusive clip. Leave margins black.
        const int guard=y+1;
        const float t=float(guard),b=480-t;
        // The scissor-only path splits the dome into two halves. The
        // first fragment on return to flight touches just the top edge.
        const float mid=path==1 ? 240.f : b;
        TVertexStruct v[]={{1,t,0,1,639,t,0,1,1,mid,0,1},
                           {1,mid,0,1,639,t,0,1,639,mid,0,1},
                           {1,mid,0,1,639,mid,0,1,1,b,0,1},
                           {1,b,0,1,639,mid,0,1,639,b,0,1}};
        glDisable(GL_SCISSOR_TEST);
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        const auto box=path==0 ? clip(0,y,639,479-y) :
                       path==3 ? clip(0,y,640,480-y) : safe;
        viewport(box);
        if (path==1) {
            auto s=clip(0,y,639,479-y);
            glScissor(s.x,s.y,s.width,s.height);
            glEnable(GL_SCISSOR_TEST);
        }
        const bool enabled=wide && remastered();
        const bool opaque=path==3;
        Glide.State.DepthBufferWritting=opaque;
        if (opaque) for (auto& a:v) { a.az=a.bz=.1f; a.cz=.2f; }
        const int n=path==1 || path==2 ? 2 : 1;
        for (int i=0;i<(path==1 ? 4 : 2);i+=n) {
            bool sky=false;
            const bool spatial=worldBatch(key,v+i,n,false,false,sky);
            WorldView view(sky,spatial);
            assert(view.expanded==enabled);
            if (enabled) {
                assert(camera().cinematic==bool(y));
                assert(fabs(extent()-(y ? 358 : opaque ? 480 : 478))<.001);
                glColor3f(0,1,0);
                glBegin(GL_TRIANGLES);
                for (int j=i;j<i+n;++j) {
                    glVertex2f(v[j].ax,v[j].ay);
                    glVertex2f(v[j].bx,v[j].by);
                    glVertex2f(v[j].cx,v[j].cy);
                }
                glEnd();
            } else assert(!camera().bars && !camera().cinematic);
        }
        if (enabled) {
            WorldView hull;
            assert(hull.expanded && fabs(extent()-(y ? 358 : 480))<.001);
            if (y) for (int edge:{0,h-1}) {
                glReadPixels(0,edge,w,1,GL_RGBA,GL_UNSIGNED_BYTE,row.data());
                for (int x=0;x<w;++x) assert(row[4*x+1]==255);
            }
        }
        GLint restored[4];
        glGetIntegerv(GL_VIEWPORT,restored);
        assert(restored[0]==box.x && restored[1]==box.y && restored[2]==box.width &&
               restored[3]==box.height && bool(glIsEnabled(GL_SCISSOR_TEST))==(path==1));
        widePlate=false;
        swap(dc);
    };
    if (wide) {
        for (int path:{0,1,2,3}) {
            camera()={};
            // Sample every intermediate step, including repeated cruise.
            const auto& key=path==0 ? alpha : path==1 ? night : sector;
            for (int y=0;y<=60;++y) frame(key,y,path);
            for (int y=60;y>=0;--y) frame(key,y,path);
        }
        for (const auto& key:{alpha,night,sector}) {
            for (int y:{0,2,8,16,30,45,60,60,45,16,2,0}) frame(key,y,2);
            // Camera updates, independent of the number of swaps per tick.
            int fixed=0;
            while (fixed<60*128) {
                int step=60*128-fixed;
                if (step>8) step>>=3;
                fixed+=(std::min)(step,6*128);
                frame(key,fixed>>7,0);
            }
            for (int y=60;y>=0;y-=6) frame(key,y,0);
        }
        remastered()=false;
    }
    for (int y:{0,2,30,60,16,0}) frame(night,y,0);
    remastered()=true;
    viewport(safe);
    glEnable(GL_DEPTH_TEST);
    assert(glGetError()==GL_NO_ERROR);
}

static void launch(HDC dc) {
    using namespace presentation;
    auto& state=Glide.State;
    const int h=active.height,w=active.wideWidth();
    const auto clip=[&](int y) {
        state.ClipMinX=0; state.ClipMaxX=639;
        state.ClipMinY=y; state.ClipMaxY=479-y;
        auto box=active.clip(0,y,639,479-y,Origin::UpperLeft).viewport;
        glViewport(box.x,box.y,box.width,box.height);
    };
    glDisable(GL_SCISSOR_TEST);
    clip(235);
    { WorldView unrelated(false,true); assert(!unrelated.expanded); }
    camera().hangar=true;
    swap(dc);
    swap(dc); // loading
    double previous=0;
    for (int y=235;y>=60;y=y==60 ? 0 : (std::max)(60,y-6)) {
        clip(y);
        for (int pass=0;pass<3;++pass) {
            if (pass==2) {
                glEnable(GL_SCISSOR_TEST);
                glScissor(9,0,w-18,h);
            }
            {
                WorldView world(pass==1,pass!=1);
                assert(world.expanded && camera().cinematic && picture.emittedCinematicWorld);
                GLdouble m[16]; glGetDoublev(GL_PROJECTION_MATRIX,m);
                assert(fabs(-2/m[5]-358)<.001);
                if (previous) assert(fabs(m[5]/previous-1)<.02);
                previous=m[5];
                if (y>60) {
                    GLint box[4]; glGetIntegerv(GL_SCISSOR_BOX,box);
                    assert(glIsEnabled(GL_SCISSOR_TEST));
                    assert(box[0]==(pass==2 ? 9 : 0) && box[2]==w-2*box[0]);
                    assert(box[1]==h-MulDiv(418-y,h,358));
                    assert(box[3]==h-box[1]-MulDiv(y-61,h,358));
                }
            }
            glDisable(GL_SCISSOR_TEST);
        }
        if (y==60) for (int j=0;j<12;++j) {
            camera()={};
            WorldView again(false,true);
            assert(again.expanded && camera().cinematic && !picture.croppedThisFrame);
        }
        widePlate=false;
        swap(dc);
    }
    // Recorded cockpit handoff. The full-picture blend must cover both
    // wings after HUD resets, with no change to the next world lens.
    for (int y:{54,48,42,36,30,24,18,12}) {
        clip(y);
        OpenGL.ClipMinX=0; OpenGL.ClipMaxX=639*h/480;
        OpenGL.ClipMinY=y*h/480; OpenGL.ClipMaxY=(479-y)*h/480;
        { WorldView bridge(false,true); assert(bridge.expanded && cameraFrame); }
        for (int j=0;j<9;++j) camera()={};
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        OpenGL.Texture=false;
        OpenGL.Blend=true;
        state.DepthBufferWritting=false;
        const float t=float(y),b=479-t;
        TVertexStruct quad[]={{0,t,0,1,639,t,0,1,0,b,0,1},{0,b,0,1,639,t,0,1,639,b,0,1}};
        TColorStruct colors[2]{};
        bool sky=false;
        glDisable(GL_DEPTH_TEST);
        for (int j=0;j<2;++j) {
            worldBatch({},quad,2,false,false,sky,colors);
            WorldView fade(false,false,true);
            assert(fade.expanded && !picture.croppedThisFrame);
            glColor3f(0,1,0);
            glRectf(0,t,639,b);
        }
        GLubyte pixel[4];
        for (int x:{1,w/2,w-2}) {
            glReadPixels(x,h/2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(pixel[1]>200);
        }
        glEnable(GL_DEPTH_TEST);
        glViewport(0,0,120,90);
        { WorldView preview(false,true); assert(!preview.expanded); }
        OpenGL.Texture=true;
        OpenGL.Blend=false;
        widePlate=false;
        swap(dc);
    }
    state.ClipMinY=0; state.ClipMaxY=480; state.ClipMaxX=640;
    camera()={};
    // Gate return in ordinary cockpit flight, with no cinematic history.
    assert(!picture.emittedCinematicWorld);
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    const auto safe=active.safe();
    glViewport(safe.x,0,safe.width,h);
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    OpenGL.Texture=false; OpenGL.Blend=true;
    TVertexStruct screen[]={{0,0,0,1,640,0,0,1,0,480,0,1},
                            {0,480,0,1,640,0,0,1,640,480,0,1}};
    for (float tone:{0.f,1.f}) {
        glDisable(GL_SCISSOR_TEST);
        glClearColor(1-tone,1-tone,1-tone,1);
        glClear(GL_COLOR_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glScissor(safe.x,0,safe.width,h);
        bool sky=false;
        TColorStruct colors[2]{};
        for (auto& c:colors) for (auto p:{&c.ar,&c.br,&c.cr}) {
            p[0]=p[1]=p[2]=tone; p[3]=.5f;
        }
        worldBatch({},screen,2,false,true,sky,colors);
        {
            WorldView fade(false,false,true);
            assert(fade.expanded);
            glColor4f(tone,tone,tone,.5f);
            glRecti(0,0,640,480);
        }
        std::vector<unsigned char> pixels(w*h*4);
        glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        for (int j=0;j<w*h;++j) for (int k=0;k<3;++k)
            assert(std::abs(int(pixels[j*4+k])-128)<=1);
        GLint box[4]; glGetIntegerv(GL_VIEWPORT,box);
        assert(box[0]==safe.x && box[2]==safe.width && glIsEnabled(GL_SCISSOR_TEST));
    }
    // The contact shadow keeps the same pitch as the room and ships.
    // Following button artwork stays aligned with safe-area hit testing.
    OpenGL.Texture=true;
    roomSubmitted()=plates::shipyardFrame()=true;
    bool sky=false;
    const materials::Key shadow{yard::singleShadow,0,128,128,2};
    assert(worldBatch(shadow,screen,2,false,false,sky));
    {
        WorldView floor(false,true,true);
        assert(floor.expanded);
        GLint box[4]; GLdouble projection[16];
        glGetIntegerv(GL_VIEWPORT,box);
        glGetDoublev(GL_PROJECTION_MATRIX,projection);
        assert(box[0]==0 && box[2]==w);
        for (int x:{0,160,320,480,640}) {
            const double projected=(projection[0]*x+projection[12]+1)*w/2;
            assert(std::abs(projected-active.raster(x,0).x)<.01);
        }
    }
    assert(!worldBatch({0,0,128,32,11},screen,2,false,false,sky));
    { WorldView button(false,false,true); assert(!button.expanded); }
    roomSubmitted()=plates::shipyardFrame()=false;
    glPopAttrib();
    OpenGL.Texture=true; OpenGL.Blend=false;
    assert(glGetError()==GL_NO_ERROR);
}

static void landing(HDC dc) {
    using namespace presentation;
    const int h=active.height,w=active.wideWidth();
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_SCISSOR_TEST);
    std::vector<unsigned> pixels(w*h);
    camera()={};
    std::vector<int> edges{60,61};
    for (int y=66;y<=228;y+=6) edges.push_back(y);
    edges.insert(edges.end(),{229,235,238,239});
    for (int y:edges) {
        // Seed stale colour outside the clipped clear, including both wings.
        glClearColor(0,1,1,1);
        glClear(GL_COLOR_BUFFER_BIT);
        grClipWindow(0,y,639,479-y);
        glEnable(GL_SCISSOR_TEST);
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        if (y%12!=6) glDisable(GL_SCISSOR_TEST);
        {
            WorldView world(false,y<235,true);
            assert(world.expanded && camera().cinematic && !picture.croppedThisFrame);
            GLdouble m[16]; glGetDoublev(GL_PROJECTION_MATRIX,m);
            assert(fabs(-2/m[5]-358)<.001);
            glColor3f(1,0,0);
            glRecti(1,61,639,419);
        }
        glDisable(GL_SCISSOR_TEST);
        glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        const int b=y==60 ? 0 : h-MulDiv(418-y,h,358);
        const int t=y==60 ? h : h-MulDiv(y-61,h,358);
        assert(t>b);
        for (int row=0;row<h;++row) {
            const unsigned expect=row>=b && row<t ? 255 : 0;
            for (int x=0;x<w;++x) assert((pixels[row*w+x]&0xffffff)==expect);
        }
        widePlate=false;
        swap(dc);
    }
    shot=-3;
    for (int y:{240,241,241}) {
        grClipWindow(0,0,640,480);
        glClearColor(1,1,1,1);
        glClear(GL_COLOR_BUFFER_BIT);
        grClipWindow(0,y,639,479-y);
        GLint view[4]; glGetIntegerv(GL_VIEWPORT,view);
        assert(view[3]==0 && glGetError()==GL_NO_ERROR);
        glRecti(0,0,640,480);
        swap(dc);
    }
    shot=-2;
    grClipWindow(0,0,640,480);
    glPopAttrib();
}

static void overlays(bool wide) {
    using namespace presentation;
    const int h=active.height,w=active.drawable().width;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_BLEND);
    OpenGL.Blend=true;
    Glide.State.DepthBufferWritting=false;
    std::vector<unsigned> pixels(w*h);
    const auto uniform=[&](int value) {
        glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        for (unsigned p:pixels) for (int shift:{0,8,16})
            assert(abs(int((p>>shift)&255)-value)<=1);
    };
    // 45857E -> 45BEDD -> 427910. Retail submits TL/TR/BL and BR/TR/BL
    // over the entire logical raster while the inherited clip still moves.
    GLuint texture=0;
    glGenTextures(1,&texture);
    glBindTexture(GL_TEXTURE_2D,texture);
    const unsigned white=0xffffffff;
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,&white);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glEnable(GL_TEXTURE_2D);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    OpenGL.Texture=true;
    bool sky=false;
    TColorStruct colors[2]{};
    for (int y:{54,48,42,36,30,24,18,12,6,0}) {
        grClipWindow(0,y,639,479-y);
        glDisable(GL_SCISSOR_TEST);
        glClearColor(0,0,0,1);
        glClear(GL_COLOR_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        const float z=y ? 1.f : 0.f,alpha=(80+y*3)/255.f;
        TVertexStruct flash[]={{0,0,z,1,640,0,z,1,0,480,z,1},
                               {640,480,z,1,640,0,z,1,0,480,z,1}};
        for (auto& c:colors) for (auto p:{&c.ar,&c.br,&c.cr}) {
            p[0]=p[1]=p[2]=1; p[3]=alpha;
        }
        // Same geometry with HUDFLASH.PCX must retain its original clip.
        worldBatch({},flash,2,false,true,sky,colors,0x5b00c4);
        assert(!fadeBatch.width);
        worldBatch({},flash,2,false,true,sky,colors,0x5b0100);
        {
            WorldView view(false,false,true);
            assert(view.expanded==wide);
            glColor4f(1,1,1,alpha);
            glBegin(GL_TRIANGLES);
            for (const auto& v:flash) {
                glVertex3f(v.ax,v.ay,v.az);
                glVertex3f(v.bx,v.by,v.bz);
                glVertex3f(v.cx,v.cy,v.cz);
            }
            glEnd();
        }
        if (wide) uniform(80+y*3);
        else {
            unsigned p=0;
            glReadPixels(w/2,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,&p);
            assert(!(p&0xffffff));
            glReadPixels(w/2,h/2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,&p);
            assert(abs(int(p&255)-(80+y*3))<=1);
        }
    }
    glDeleteTextures(1,&texture);
    glDisable(GL_TEXTURE_2D);
    OpenGL.Texture=false;
    // The bridge suppresses the retail bay. No flight or camera batch
    // precedes the 2x destination-colour pass in the shipyard.
    roomSubmitted()=plates::shipyardFrame()=true;
    assert(!flight);
    glDisable(GL_SCISSOR_TEST);
    glClearColor(.25f,.25f,.25f,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glEnable(GL_SCISSOR_TEST);
    glBlendFunc(GL_DST_COLOR,GL_ONE);
    TVertexStruct tint[]={{0,0,0,1,639,0,0,1,0,479,0,1},
                          {639,479,0,1,639,0,0,1,0,479,0,1}};
    worldBatch({},tint,2,false,false,sky,colors);
    {
        WorldView room(false,false,true);
        assert(room.expanded==wide);
        glColor3f(1,1,1);
        glRecti(0,0,639,479);
    }
    if (wide) uniform(128);
    tint[0].bx=200;
    worldBatch({},tint,2,false,false,sky,colors);
    { WorldView button(false,false,true); assert(!button.expanded); }
    roomSubmitted()=plates::shipyardFrame()=false;
    OpenGL.Texture=true; OpenGL.Blend=false;
    grClipWindow(0,0,640,480);
    glPopAttrib();
    assert(glGetError()==GL_NO_ERROR);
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
    autopilot(dc,wide);
    if (wide) { launch(dc); landing(dc); }
    overlays(wide);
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
    _set_error_mode(_OUT_TO_STDERR);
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
