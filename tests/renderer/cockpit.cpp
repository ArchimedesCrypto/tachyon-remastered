// SPDX-License-Identifier: LGPL-2.1-or-later
// Run the production canopy.cpp against a recording context. The test copies it here.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <set>
#include <string>
#include <vector>
#include <initializer_list>
#include "layout.h"

using GLuint=unsigned;
using GLint=int;
using GLenum=unsigned;
using GLfloat=float;
enum {
    GL_FALSE, GL_TRUE,
    GL_SCISSOR_BIT=1, GL_TRANSFORM_BIT=2, GL_VIEWPORT_BIT=4, GL_ENABLE_BIT=8, GL_CURRENT_BIT=16,
    GL_COLOR_BUFFER_BIT=32, GL_DEPTH_BUFFER_BIT=64, GL_FOG_BIT=128, GL_TEXTURE_BIT=256,
    GL_CLIENT_PIXEL_STORE_BIT=1,
    GL_ALPHA_TEST=1000, GL_BLEND, GL_CLAMP_TO_EDGE, GL_COLOR_SUM, GL_CULL_FACE, GL_DEPTH_TEST, GL_FOG,
    GL_GENERATE_MIPMAP, GL_LIGHTING, GL_LINEAR, GL_LINEAR_MIPMAP_LINEAR, GL_MODELVIEW, GL_MODULATE,
    GL_ONE_MINUS_SRC_ALPHA, GL_PROJECTION, GL_QUADS, GL_RGBA, GL_RGBA8, GL_SCISSOR_BOX, GL_SCISSOR_TEST, GL_SRC_ALPHA,
    GL_TEXTURE_2D, GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_TEXTURE_HEIGHT, GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_WIDTH, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_UNPACK_ALIGNMENT,
    GL_UNPACK_ROW_LENGTH, GL_UNPACK_SKIP_PIXELS, GL_UNPACK_SKIP_ROWS, GL_UNSIGNED_BYTE, GL_VIEWPORT
};

struct Box {
    int v[4];
    bool operator==(const Box& b) const { return !std::memcmp(v,b.v,sizeof(v)); }
};
struct Matrix {
    double l,r,b,t;
    bool operator==(const Matrix& m) const { return l==m.l && r==m.r && b==m.b && t==m.t; }
};
struct State {
    Box viewport, scissor;
    std::set<int> enabled;
    int mode;
    GLuint texture;
    bool operator==(const State& s) const {
        return viewport==s.viewport && scissor==s.scissor && enabled==s.enabled &&
               mode==s.mode && texture==s.texture;
    }
} now{};
struct Saved { State state; int mask; };
std::vector<Saved> saved;
std::vector<Matrix> projection(1);
int clients=0;

struct Vertex { double x,y,u,v; };
struct Draw { GLuint texture; Box viewport; Matrix ortho; std::vector<Vertex> points; };
std::vector<Draw> draws, washes;
std::vector<Box> clears;
struct Image { int w,h; };
std::vector<Image> images(1);
std::set<GLuint> live;
int smallest=0;  // A context which rejects images at least this wide.
double u=0,v=0;

void glPushAttrib(int mask) { saved.push_back({now,mask}); }
void glPopAttrib() {
    assert(!saved.empty());
    const auto old=saved.back();
    saved.pop_back();
    if (old.mask&GL_VIEWPORT_BIT) now.viewport=old.state.viewport;
    if (old.mask&GL_TRANSFORM_BIT) now.mode=old.state.mode;
    if (old.mask&GL_TEXTURE_BIT) now.texture=old.state.texture;
    if (old.mask&GL_ENABLE_BIT) now.enabled=old.state.enabled;
    if (old.mask&GL_SCISSOR_BIT) {
        now.scissor=old.state.scissor;
        now.enabled.erase(GL_SCISSOR_TEST);
        if (old.state.enabled.count(GL_SCISSOR_TEST)) now.enabled.insert(GL_SCISSOR_TEST);
    }
}
void glPushClientAttrib(int) { ++clients; }
void glPopClientAttrib() { assert(clients-- > 0); }
void glEnable(int k) { now.enabled.insert(k); }
void glDisable(int k) { now.enabled.erase(k); }
bool glIsEnabled(int k) { return now.enabled.count(k)!=0; }
void glViewport(int x,int y,int w,int h) { now.viewport={{x,y,w,h}}; }
void glScissor(int x,int y,int w,int h) { now.scissor={{x,y,w,h}}; }
void glGetIntegerv(int k,int* out) {
    assert(k==GL_VIEWPORT || k==GL_SCISSOR_BOX);
    std::memcpy(out,k==GL_VIEWPORT ? now.viewport.v : now.scissor.v,sizeof(now.viewport.v));
}
void glMatrixMode(int mode) { now.mode=mode; }
void glPushMatrix() {
    assert(now.mode==GL_PROJECTION && projection.size()<2);  // Minimum depth in OpenGL 1.1.
    projection.push_back(projection.back());
}
void glPopMatrix() { assert(now.mode==GL_PROJECTION && projection.size()>1); projection.pop_back(); }
void glLoadIdentity() { assert(now.mode==GL_PROJECTION); projection.back()={-1,1,-1,1}; }
void glOrtho(double l,double r,double b,double t,double n,double f) {
    assert(now.mode==GL_PROJECTION && n==-1 && f==1);
    projection.back()={l,r,b,t};
}
void glClear(int bits) {
    assert(bits==GL_COLOR_BUFFER_BIT && glIsEnabled(GL_SCISSOR_TEST));
    clears.push_back(now.scissor);
}
void glGenTextures(int n,GLuint* ids) {
    while (n--) {
        *ids=GLuint(images.size());
        images.push_back({0,0});
        live.insert(*ids++);
    }
}
void glDeleteTextures(int n,const GLuint* ids) { while (n--) assert(live.erase(*ids++)==1); }
bool glIsTexture(GLuint id) { return live.count(id)!=0; }
void glBindTexture(int,GLuint id) { assert(!id || live.count(id)); now.texture=id; }
void glTexImage2D(int,int,int,int w,int h,int,int,int,const void* data) {
    assert(data);
    images[now.texture]={smallest && w>=smallest ? 0 : w,h};
}
void glGetTexLevelParameteriv(int,int level,int k,int* out) {
    const auto i=images[now.texture];
    *out=(k==GL_TEXTURE_WIDTH ? i.w : i.h)>>level;
}
void glBegin(int mode) {
    assert(mode==GL_QUADS && now.mode==GL_MODELVIEW && glIsEnabled(GL_TEXTURE_2D));
    draws.push_back({now.texture,now.viewport,projection.back(),{}});
}
void glEnd() { assert(!draws.back().points.empty() && draws.back().points.size()%4==0); }
void glTexCoord2d(double s,double t) { u=s; v=t; }
void glVertex2d(double x,double y) { draws.back().points.push_back({x,y,u,v}); }
void glRectd(double l,double t,double r,double b) {
    assert(!glIsEnabled(GL_TEXTURE_2D) && !glIsEnabled(GL_DEPTH_TEST));
    washes.push_back({0,now.viewport,projection.back(),{{l,t,0,0},{r,b,0,0}}});
}
void glTexParameteri(int,int,int) {}
void glPixelStorei(int,int) {}
void glTexEnvi(int,int,int) {}
void glBlendFunc(int,int) {}
void glColor4f(float,float,float,float) {}
void glColor4fv(const float*) {}
void glDepthMask(int) {}
void glColorMask(int,int,int,int) {}
void glClearColor(float,float,float,float) {}

struct TVertexStruct { float ax,ay,az,aw,bx,by,bz,bw,cx,cy,cz,cw; };
struct TColorStruct { float ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
constexpr int GR_DEPTHBUFFER_WBUFFER=2, GR_ORIGIN_UPPER_LEFT=0;
struct { bool Texture, Blend; } OpenGL{};
struct {
    int WindowWidth=640, WindowHeight=480;
    struct { int DepthBufferMode=GR_DEPTHBUFFER_WBUFFER, OriginInformation=0; bool DepthBufferWritting=false; } State;
} Glide;
struct { TColorStruct* TColor; } OGLRender{};
constexpr unsigned INVALID_FILE_ATTRIBUTES=~0u;
unsigned GetFileAttributesA(const char*) { return INVALID_FILE_ATTRIBUTES; }
std::string journal;
template<class... T> void GlideMsg(const char* format,T... values) {
    char line[512];
    std::snprintf(line,sizeof(line),format,values...);
    journal+=line;
}
void GlideMsg(const char* format) { journal+=format; }
namespace scene {
int restored=0;
bool begin(bool,bool=false) { return true; }
void end() {}
void restore(bool=false) { ++restored; }
}
#include "canopy.cpp"
#include "cockpit.h"
namespace presentation { Layout active{}; bool widePlate=false; }
namespace plates { bool enabled() { return true; } }
namespace airframe { bool available() { return true; } }
namespace placement { void flush() { canopy::flush(); } }

const Box wideView{{0,0,3840,2160}};
Box safeView() { return {{presentation::offset(),0,2880,2160}}; }
const Matrix logical{0,640,480,0}, expanded{presentation::Layout::L,presentation::Layout::R,480,0};

void game(Box viewport) {
    now={};
    now.viewport=now.scissor=viewport;
    now.mode=GL_MODELVIEW;
    now.enabled={GL_DEPTH_TEST,GL_TEXTURE_2D,GL_BLEND,GL_FOG};
    projection.assign(1,logical);
    draws.clear();
    washes.clear();
    clears.clear();
}

bool near(double a,double b) { return std::fabs(a-b)<1e-9; }

// Check one cockpit. The expected width is zero when the game keeps its own.
void check(int ship,int width) {
    const auto start=now;
    presentation::widePlate=false;
    const auto result=ship==0 ? flight::orion() : ship==1 ? flight::mako() : flight::pillared(canopy::pillars[ship-2]);
    assert(result==(width ? canopy::Displayed : canopy::Original));
    assert(now==start && saved.empty() && !clients);
    assert(projection.size()==1 && projection[0]==logical);
    const bool wide=width==3840;
    assert(draws.size()==(width ? 1u : 0u) && presentation::widePlate==wide);
    assert(clears.size()==(wide ? 2u : 0u));
    if (width) {
        const auto& d=draws[0];
        const auto image=images[d.texture];
        assert(image.w==width && image.h==(ship<2 ? 972 : 2160));
        assert(d.viewport==(wide ? wideView : start.viewport));
        assert(d.ortho==(wide ? expanded : logical));
        double left=1e9,right=-1e9;
        for (const auto& p : d.points) {
            left=std::fmin(left,p.x);
            right=std::fmax(right,p.x);
            // At rest every texel covers one pixel, at the same place in both modes.
            const double x=4.5*p.x+(wide ? 480 : 0);
            assert(std::fabs(width*p.u-x)<.2 && p.y>=0 && p.y<=480);
        }
        assert(left==d.ortho.l && right==d.ortho.r);
    }
    if (wide) {
        assert(clears[0]==(Box{{0,0,480,2160}}) && clears[1]==(Box{{3360,0,480,2160}}));
        // An earlier ship cannot hold memory in this mode.
        assert(live.size()==1 && live.count(draws[0].texture));
        // A smaller quad is part of the scene. The last one covers both wings.
        assert(flight::finish(1,400)==canopy::Original && washes.empty());
        assert(flight::finish(1)==canopy::Displayed && washes.size()==1);
        const auto& w=washes[0];
        assert(w.viewport==wideView && w.ortho==expanded);
        assert(w.points[0].x==expanded.l && w.points[1].x==expanded.r);
        assert(w.points[0].y==0 && w.points[1].y==480);
        assert(now==start && saved.empty() && projection.size()==1);
    } else assert(flight::finish(1)==canopy::Original && washes.empty());
    canopy::present();
    assert(flight::finish(1)==canopy::Original);
    draws.clear();
    washes.clear();
    clears.clear();
}

struct Edge { double u,v,y; };
Edge at(const Vertex& a,const Vertex& b,double x) {
    const double t=(x-a.x)/(b.x-a.x);
    return {a.u+t*(b.u-a.u),a.v+t*(b.v-a.v),a.y+t*(b.y-a.y)};
}

// A moving cabin has to pass through the same points at both edges of the safe area.
void motion() {
    const presentation::Ortho narrow{0,640,480,0}, broad{expanded.l,expanded.r,480,0};
    for (int kind : {0,1,2}) {
        std::vector<Vertex> shape[2];
        for (int i : {0,1}) {
            draws.clear();
            const auto& o=i ? broad : narrow;
            now.enabled.insert(GL_TEXTURE_2D);
            glBegin(GL_QUADS);
            if (kind==2) canopy::composite(o,{5,-3,.021},{-2,4,-.013});
            else canopy::band(o,kind==0,6.25,-3.5,1.75);
            shape[i]=draws[0].points;
        }
        assert(shape[0].size()==shape[1].size());
        for (size_t i=0;i<shape[0].size();i+=2) {
            const auto a=at(shape[0][i],shape[0][i+1],320), b=at(shape[1][i],shape[1][i+1],320);
            assert(near(2880*a.u,3840*b.u-480) && near(a.v,b.v) && near(a.y,b.y));
            for (double x : {0.,640.}) {
                const auto c=at(shape[0][i],shape[0][i+1],x), d=at(shape[1][i],shape[1][i+1],x);
                assert(near(2880*c.u,3840*d.u-480) && near(c.v,d.v) && near(c.y,d.y));
            }
        }
    }
    draws.clear();
}

int main(int argc,char** argv) {
    // wide, smallest rejected image, expected Orion, Mako and Mace width.
    assert(argc==6);
    presentation::active.wide=std::atoi(argv[1])!=0;
    smallest=std::atoi(argv[2]);
    const int ships[]={0,1,3};
    game(safeView());
    motion();
    for (int context=0;context<2;++context) {
        game(safeView());
        for (int frame=0;frame<2;++frame)
            for (int i=0;i<3;++i) check(ships[i],std::atoi(argv[3+i]));
        if (presentation::active.wide) {
            // The game can stop its clip one unit short. A launch mask is not a full view.
            game({{480,4,2876,2156}});
            check(0,std::atoi(argv[3]));
            game({{480,540,2880,1080}});
            check(0,std::atoi(argv[3]) ? 2880 : 0);
            game(safeView());
            now.enabled.insert(GL_SCISSOR_TEST);
            check(0,std::atoi(argv[3]));
            now.scissor={{480,0,400,400}};
            check(0,std::atoi(argv[3]) ? 2880 : 0);
        } else assert(journal.find("Wide.pack")==std::string::npos);
        canopy::release();
        assert(live.empty() && !presentation::widePlate);
        canopy::release();
        for (const auto* p : {&canopy::front,&canopy::cabin,&canopy::wideFront,&canopy::wideCabin})
            assert(!p->tried && !p->texture && p->path);
        for (unsigned i=0;i<canopy::pillarCount;++i)
            assert(!canopy::full[i].tried && !canopy::wideFull[i].tried);
    }
    std::fputs(journal.c_str(),stdout);
    return 0;
}
