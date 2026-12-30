// SPDX-License-Identifier: LGPL-2.1-or-later
// The active graphics driver holds only the recognized opaque layers
// until the matching forward window is submitted. No game pixels leave the GPU.
#include <cstdio>
#include <cstring>
#include <vector>
#include "canopy.h"
#include "courier.h"
#include "deck.h"
#include "sable.h"
#include "instruments.h"
#include "layout.h"
#include "pillars.h"
#include "scene.h"
#include "GLRender.h"
#include "placement.h"
#include "checksum.h"

namespace canopy {
namespace {
constexpr unsigned width = 2880, height = 2160, above = 216, below = 1404;
constexpr unsigned wideWidth = 3840;
constexpr unsigned rows = above+height-below;
constexpr unsigned bytes = width*rows*4;
static_assert(bytes == 11197440, "CAB1 image extent");
struct Bands {
    const char* path;
    GLuint texture=0;
    bool tried=false;
};
Bands front{"LabCabin.pack"}, cabin{"LabSableCabin.pack"};
Bands full[pillarCount]{};
// Optional 16:9 counterparts. Each fails on its own and leaves the centered image.
Bands wideFront{"LabCabinWide.pack"}, wideCabin{"LabSableCabinWide.pack"};
Bands wideFull[pillarCount]{};
struct Format {
    const char* magic;
    unsigned width, upper, lower, rows;
};
constexpr Format formats[2][2]={
    {{"CAB1",width,above,below,rows}, {"CAB2",width,0,height,height}},
    {{"CAB3",wideWidth,above,below,rows}, {"CAB4",wideWidth,0,height,height}}
};
const Pillar* staging=nullptr;
const Pillar* displayed=nullptr;
unsigned layers=0, extra=0;
uint64_t frameTag=0;
bool borrowedFrame=false;
Drift frame, glass;
Drift earlyGlass;
bool measuredGlass=false;
Courier courier;
bool showingCourier=false, showingKite=false, wideShown=false, previousWide=false;
unsigned postGlass=0;
Layer pending = NoLayer;
Motion motion;
unsigned matched = 0, restored = 0, unsupported = 0, completed = 0;
unsigned moving = 0;
unsigned interruptions = 0;
unsigned reported = 0;
unsigned frameNumber=0, diagnostics=0, sequence=1;
// One bounded stream per ship. Keep rejection reasons distinct even
// after thousands of successful draws with the same texture.
struct Trace {
    struct Event { const char* reason; uint64_t tag; };
    Event events[16]{};
    unsigned used=0;
};
Trace traces[2+pillarCount]{};
materials::Key sample{};

const char* selectedPack=nullptr;
constexpr unsigned holdFrames=8;

enum Hull { Kite, Sable, Pillared };
struct Plate {
    const Bands* image=nullptr;
    bool wide=false;
    explicit operator bool() const { return image!=nullptr; }
};

// Save only a completed forward view. A partial frame may borrow its pose
// for up to eight tagged frames. Only a new complete view resets the age.
struct Continuity {
    Plate plate;
    Hull hull=Kite;
    const Pillar* pillar=nullptr;
    uint64_t frameTag=0, glassTag=0;
    Motion motion;
    Courier courier;
    Drift frame, glass;
    unsigned age=0;
    bool drawn=false;
    bool ready(Hull kind) const {
        return plate && !drawn && age<holdFrames && hull==kind;
    }
} last;

void trace(Hull hull,const Pillar* pillar,const char* reason) {
    if (hull==Pillared && !pillar) return;
    auto& log=traces[hull==Pillared ? 2+(pillar-pillars) : int(hull)];
    if (log.used>=16) return;
    for (unsigned i=0;i<log.used;++i)
        if (log.events[i].tag==sample.tag && !std::strcmp(log.events[i].reason,reason)) return;
    log.events[log.used++]={reason,sample.tag};
    GLint v[4]{};
    glGetIntegerv(GL_VIEWPORT,v);
    const char* ship=hull==Kite ? "Orion" : hull==Sable ? "Mako" : pillar->path+3;
    const char* suffix=std::strstr(ship,"Cabin.pack");
    const double x=hull==Kite ? motion.x : hull==Sable ? courier.x : frame.x;
    const double y=hull==Kite ? motion.y : hull==Sable ? courier.y : frame.y;
    GlideMsg("Cockpit: ship=%.*s event=%s tag=%016llx size=%ux%u drift=%.2f,%.2f "
             "blend=%d depth=%d write=%d viewport=%d,%d,%d,%d wide=%d\n",
             suffix ? int(suffix-ship) : int(std::strlen(ship)),ship,reason,sample.tag,
             sample.width,sample.height,x,y,int(OpenGL.Blend),int(Glide.State.DepthBufferMode),
             int(Glide.State.DepthBufferWritting),v[0],v[1],v[2],v[3],int(presentation::active.wide));
}

bool load(FILE* file,GLuint& image,const Format& format) {
    const unsigned size=format.width*format.rows*4;
    struct Header {
        char magic[4];
        uint32_t x,y,upper,lower,crc;
    } header;
    static_assert(sizeof(Header)==24, "CAB1 header size");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.magic,format.magic,4) ||
        header.x != format.width || header.y != height || header.upper != format.upper ||
        header.lower != format.lower)
        return false;
    std::vector<uint8_t> rgba(size);
    if (std::fread(rgba.data(),1,size,file)!=size || std::fgetc(file) != EOF ||
        std::ferror(file) || transport::checksum(rgba.data(),size) != header.crc) return false;
    glGenTextures(1,&image);
    if (!image) return false;
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glBindTexture(GL_TEXTURE_2D,image);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_GENERATE_MIPMAP,GL_TRUE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,format.width,format.rows,0,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
    GLint x=0, y=0, mip=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&x);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&y);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    if (mip == GLint(format.width/2)) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glPopClientAttrib();
    glPopAttrib();
    return x == GLint(format.width) && y == GLint(format.rows);
}

bool available(Bands& bands,bool whole=false,bool wide=false) {
    auto& image=bands.texture;
    if (bands.tried) return image != 0 && glIsTexture(image);
    bands.tried = true;
    bool ok = false;
    FILE* file = std::fopen(bands.path,"rb");
    if (file) {
        try { ok = load(file,image,formats[wide][whole]); } catch (...) { ok = false; }
        std::fclose(file);
    }
    if (!ok && image) {
        glDeleteTextures(1,&image);
        image = 0;
    }
    GlideMsg("Cabin: %s (%s)\n",ok ? "forward image ready" : wide ? "centered, no valid wide image" :
             "original, no valid cabin image",bands.path);
    return ok;
}

// A wide image takes a third more memory. Keep the current ship's image only.
// A rejected file stays rejected until the context closes.
void discard(const Bands* keep) {
    const auto drop=[keep](Bands& bands) {
        if (&bands==keep || !bands.texture) return;
        glDeleteTextures(1,&bands.texture);
        bands.texture=0;
        bands.tried=false;
    };
    for (auto* bands : {&front,&cabin,&wideFront,&wideCabin}) drop(*bands);
    for (auto* group : {full,wideFull})
        for (unsigned i=0;i<pillarCount;++i) drop(group[i]);
}

// Outside the safe area each edge continues the same slope.
void band(const presentation::Ortho& o, bool top, double x, double y, double tilt) {
    // Clamp the exposed outer edges and move only the transparent inner
    // boundaries. Neither packed band can sample its neighbor.
    constexpr double seam=above/double(rows);
    constexpr double row=height/(480.*rows);
    const double span=o.right-o.left, lean=tilt*(span/640);
    const double u=-x/span, left=y-lean, right=y+lean;
    if (top) {
        glTexCoord2d(u,-row*left); glVertex2d(o.left,0);
        glTexCoord2d(u+1,-row*right); glVertex2d(o.right,0);
        glTexCoord2d(u+1,seam); glVertex2d(o.right,48+right);
        glTexCoord2d(u,seam); glVertex2d(o.left,48+left);
    } else {
        glTexCoord2d(u,seam); glVertex2d(o.left,312+left);
        glTexCoord2d(u+1,seam); glVertex2d(o.right,312+right);
        glTexCoord2d(u+1,1-row*right); glVertex2d(o.right,480);
        glTexCoord2d(u,1-row*left); glVertex2d(o.left,480);
    }
}

// Interpolate between the upper and lower motion across the opening.
// Extend the outer texels with CLAMP_TO_EDGE so a bank cannot uncover a gap.
void composite(const presentation::Ortho& o,Drift upper,Drift lower) {
    const double span=o.right-o.left;
    for (int i=0;i<16;++i) {
        for (int j : {0,1,2,3}) {
            const double t=(i+(j>=2))/16.;
            const double x=(j==1 || j==2) ? o.right : o.left, y=480*t;
            const double bank=(1-t)*upper.roll+t*lower.roll;
            const double u=x-(1-t)*upper.x-t*lower.x+bank*(y-240);
            const double v=y-(1-t)*upper.y-t*lower.y-bank*(x-320);
            glTexCoord2d((u-o.left)/span,v/480);
            glVertex2d(x,y);
        }
    }
}

// Launch masks and insets keep their logical bounds. The game may stop its
// ordinary clip at 639 by 479, up to two logical units inside the safe area.
bool fullView(bool cockpit=false) {
    GLint view[4]={};
    glGetIntegerv(GL_VIEWPORT,view);
    const auto& layout=presentation::active;
    const auto safe=layout.safe();
    const auto covers=[&]() {
        if (layout.coversSafe(view)) return true;
        // Honor the symmetric cinematic masks recognized by WorldView.
        if (!cockpit || (view[0]<=safe.x+9 && view[0]+view[2]>=safe.x+safe.width-9 &&
            view[1]>9 && std::abs(2*view[1]+view[3]-safe.height)<=6)) return false;
        constexpr int margin=int(32*presentation::Layout::s);
        return view[0]<=safe.x+margin && view[1]<=margin &&
               view[0]+view[2]>=safe.x+safe.width-margin && view[1]+view[3]>=safe.height-margin;
    };
    // A clipped wide viewport may start inside either wing.
    const bool expanded=layout.wide && view[0]>=0 &&
        view[0]+view[2]<=layout.drawable().width && (cockpit || view[2]==layout.drawable().width);
    if ((!expanded && view[0]<safe.x) || view[1]<0 || !covers()) return false;
    if (!glIsEnabled(GL_SCISSOR_TEST)) return true;
    glGetIntegerv(GL_SCISSOR_BOX,view);
    return covers();
}

Plate choose(Bands& centered,Bands& wide,bool whole=false) {
    if (presentation::active.wide && available(wide,whole,true)) {
        selectedPack=wide.path;
        return {&wide,true};
    }
    const bool ready=available(centered,whole);
    selectedPack=presentation::active.wide ? wide.path : centered.path;
    if (!ready) fallback("no valid cabin image");
    else if (presentation::active.wide) fallback("wide image unavailable");
    selectedPack=ready ? centered.path : nullptr;
    return ready ? Plate{&centered,false} : Plate{};
}
Plate forward() { return choose(front,wideFront); }
Plate courierPlate() { return choose(cabin,wideCabin); }
Plate pillared(const Pillar& p) {
    const auto i=&p-pillars;
    full[i].path=p.path;
    wideFull[i].path=p.wide;
    return choose(full[i],wideFull[i],true);
}

// Only cockpit art may leave the safe viewport. Restore it for the instruments.
struct WideView {
    explicit WideView(const presentation::Clip& pass) {
        const auto& v=pass.viewport;
        const auto& o=pass.ortho;
        glPushAttrib(GL_SCISSOR_BIT|GL_TRANSFORM_BIT|GL_VIEWPORT_BIT);
        glViewport(v.x,v.y,v.width,v.height);
        glDisable(GL_SCISSOR_TEST);
        glMatrixMode(GL_PROJECTION);
        glPushMatrix();
        glLoadIdentity();
        glOrtho(o.left,o.right,o.bottom,o.top,-1,1);
        glMatrixMode(GL_MODELVIEW);
    }
    ~WideView() {
        glMatrixMode(GL_PROJECTION);
        glPopMatrix();
        glPopAttrib();
    }
};

// If the world stops at the safe area, a transparent side window otherwise
// shows the last room, and soft cabin edges build up over successive frames.
void clearWings() {
    const auto safe=presentation::active.safe();
    glPushAttrib(GL_SCISSOR_BIT|GL_COLOR_BUFFER_BIT);
    glEnable(GL_SCISSOR_TEST);
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glClearColor(0,0,0,1);
    for (int x : {0,safe.x+safe.width}) {
        glScissor(x,0,safe.x,safe.height);
        glClear(GL_COLOR_BUFFER_BIT);
    }
    glPopAttrib();
}

void paint(const Plate& plate,Hull hull,const presentation::Ortho& o) {
    glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT |
                 GL_FOG_BIT | GL_TEXTURE_BIT);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_CULL_FACE);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_DEPTH_TEST);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,plate.image->texture);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4f(.5f,.5f,.5f,1);
    glBegin(GL_QUADS);
    if (hull==Sable) {
        // The upper lip moves further under pitch than the lower tray.
        band(o,true,1.37*courier.x,1.44*courier.y,.085*courier.x);
        band(o,false,.93*courier.x,.97*courier.y,.034*courier.x);
    } else if (hull==Pillared) {
        if (staging->frameAboveGlass()) composite(o,frame,glass);
        else composite(o,glass,frame);
    } else {
        const Motion shift=motion.moving() ? motion : Motion{};
        band(o,true,shift.x,shift.y,.2*shift.roll);
        band(o,false,shift.consoleX(),shift.consoleY(),.157*shift.roll);
    }
    glEnd();
    glPopAttrib();
}

void display(const Plate& plate,Hull hull) {
    using namespace presentation;
    camera()={};
    auto& hud=instruments::hud();
    using Registration=instruments::HudRegistration;
    const auto family=hull==Sable ? Registration::Mako :
        hull==Pillared && staging->bora ? Registration::Bora : Registration::NoneActive;
    if (hud.family!=family) hud={};
    hud.family=family;
    hud.visible=family!=Registration::NoneActive;
    hud.report=fallback;
    if (active.wide) discard(plate.image);
    const auto pass=active.full(plate.wide ? Pass::Wide : Pass::Safe);
    if (!plate.wide) {
        paint(plate,hull,pass.ortho);
        return;
    }
    if (!presentation::widePlate) clearWings();
    WideView view(pass);
    paint(plate,hull,pass.ortho);
    wideShown=widePlate=true;
}

void complete(Plate plate,Hull hull,uint64_t glassTag) {
    trace(hull,staging,"glass");
    display(plate,hull);
    trace(hull,staging,plate.wide ? "wide composite" : "safe composite");
    last={plate,hull,staging,frameTag,glassTag,motion,courier,frame,glass,0,true};
    showingKite=hull==Kite;
    showingCourier=hull==Sable;
    ++completed;
}

// Only called for an identified cockpit material in this frame. Revalidate
// the texture and viewport before borrowing the last complete registration.
bool resume(Hull hull) {
    if (!last.ready(hull) || !plates::enabled() ||
        (presentation::active.wide && !fullView(true))) return false;
    // Ctrl+W may resize the target between a complete and a partial frame.
    // Borrow the pose, but select the image for the new aspect.
    if (last.plate.wide!=presentation::active.wide) {
        const Plate plate=hull==Kite ? forward() : hull==Sable ? courierPlate() : pillared(*last.pillar);
        if (!plate) return false;
        last.plate=plate;
    }
    if (!glIsTexture(last.plate.image->texture)) return false;
    motion=last.motion;
    courier=last.courier;
    frame=last.frame;
    glass=last.glass;
    staging=last.pillar;
    trace(hull,staging,"pose recovery");
    display(last.plate,hull);
    showingKite=hull==Kite;
    showingCourier=hull==Sable;
    displayed=staging;
    extra=0;
    staging=nullptr;
    pending=NoLayer;
    motion={};
    courier={};
    last.drawn=true;
    ++last.age;
    ++completed;
    return true;
}

// The game ends a flight frame with one flat 639 by 479 quad which brightens the
// picture, and fades it the same way. In exterior flight the widened sky and
// exhaust need the same blend as the center. Preserve the original blend state.
bool tint(const TVertexStruct* v,long count,bool exterior) {
    if (!wideShown && (!exterior || last.drawn || !presentation::active.wide ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT)) return false;
    instruments::Rect box;
    if (OpenGL.Texture || !OpenGL.Blend || Glide.State.DepthBufferWritting ||
        count!=2 || !OGLRender.TColor || !instruments::rectangle(v,box) ||
        box.left>1 || box.top>1 || box.right()<639 || box.bottom()<479 || !fullView()) return false;
    const auto& c=OGLRender.TColor[0];
    const float tone[]={c.ar,c.ag,c.ab,c.aa};
    for (int i=0;i<2;++i)
        for (const float* corner : {&OGLRender.TColor[i].ar,&OGLRender.TColor[i].br,&OGLRender.TColor[i].cr})
            if (std::memcmp(corner,tone,sizeof(tone))) return false;
    placement::flush();
    const auto pass=presentation::active.full(presentation::Pass::Wide);
    const auto& o=pass.ortho;
    WideView view(pass);
    glPushAttrib(GL_ENABLE_BIT|GL_CURRENT_BIT);
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_FOG);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_CULL_FACE);
    glDisable(GL_DEPTH_TEST);
    glColor4fv(tone);
    glRectd(o.left,o.top,o.right,o.bottom);
    glPopAttrib();
    return true;
}
} // namespace

void fallback(const char* reason) {
    if (selectedPack) {
        if (selectedPack==front.path || selectedPack==wideFront.path) trace(Kite,nullptr,reason);
        else if (selectedPack==cabin.path || selectedPack==wideCabin.path) trace(Sable,nullptr,reason);
        else for (const auto& p:pillars)
            if (selectedPack==p.path || selectedPack==p.wide) trace(Pillared,&p,reason);
    }
    if (diagnostics>=16) return;
    ++diagnostics;
    GLint v[4]={}, s[4]={};
    glGetIntegerv(GL_VIEWPORT,v);
    glGetIntegerv(GL_SCISSOR_BOX,s);
    GlideMsg("Flight fallback: frame=%u viewport=%d,%d,%d,%d scissor=%d:%d,%d,%d,%d "
             "wide=%d pack=%s reason=%s\n",frameNumber,v[0],v[1],v[2],v[3],
             int(glIsEnabled(GL_SCISSOR_TEST)),s[0],s[1],s[2],s[3],int(presentation::active.wide),
             selectedPack ? selectedPack : "none",reason);
}

// The cockpit usually follows the world. Allow one frame of evidence for
// a depth-bearing draw or dome, never for an arbitrary menu quad.
bool wideCockpit() { return wideShown || previousWide; }
bool courierView() { return showingCourier; }
bool kiteView() { return showingKite; }
bool cockpitDrawn() { return last.drawn; }
unsigned cockpitSequence() { return last.drawn ? sequence : 0; }

// Discard any outstanding registration before flush can borrow a pose
// from a different camera. No untagged frame can paint a cockpit.
void leaveView() {
    instruments::hud()={};
    measuredGlass=borrowedFrame=false;
    frameTag=0;
    ++sequence;
    selectedPack=nullptr;
    last={};
    previousWide=wideShown=showingKite=showingCourier=false;
    pending=NoLayer;
    staging=displayed=nullptr;
    motion={};
    courier={};
}

static bool otherView(const materials::Key& key,const TVertexStruct* v,long count,bool textured) {
    if (plates::shipyardFrame()) return true;
    if (!v || count<2) return false;
    if (textured && count==2 && (key.format==11 || key.format==2)) {
        instruments::Rect r;
        TVertexStruct pair[2];
        if (!instruments::stationPair(v,pair) || !instruments::rectangle(pair,r)) return false;
        if (key.format==2) return r.width>=560 && r.height>=400;
        deck::Frame room;
        room.background(key,r);
        return room.next!=0;
    }
    if (OpenGL.Blend || Glide.State.DepthBufferWritting || count>48 ||
        (textured && (key.format!=5 || key.width!=key.height))) return false;
    sable::Bars bars;
    for (long i=0;i<count;++i) {
        const auto& t=v[i];
        if (!bars.add(t.ax,t.ay,t.az) || !bars.add(t.bx,t.by,t.bz) ||
            !bars.add(t.cx,t.cy,t.cz)) return false;
    }
    return bars.valid();
}

Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured,
              bool exterior) {
    if (!presentation::remastered()) {
        if (last.plate || staging || pending || courier.phase) leaveView();
        return Original;
    }
    if (exterior || ((last.plate || staging || pending || courier.phase) &&
        otherView(key,v,count,textured))) leaveView();
    if (!textured && (pending || staging || courier.phase)) flush();
    if (tint(v,count,exterior)) return Displayed;
    const bool state=textured && key.format==5 && plates::enabled() &&
        Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER &&
        Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT;
    const bool write=Glide.State.DepthBufferWritting!=0, blend=OpenGL.Blend!=0;
    if (textured && key.format==5) sample=key;
    const auto sable=state && write!=blend ? Courier::material(key,blend) : Courier::Empty;
    const Layer kite=state ? material(key,write,blend) : NoLayer;
    Extent mako;
    const bool registered=(kite || sable) && cockpitMesh(v,count,sable ? &mako : nullptr);
    if ((kite || sable) && !registered)
        trace(kite ? Kite : Sable,nullptr,"rejected cockpit geometry");
    if (registered) {
        if (last.plate && last.hull!=(kite ? Kite : Sable)) leaveView();
        if (kite==Overhead || sable==Courier::Shelf) trace(kite ? Kite : Sable,nullptr,"frame");
        if (presentation::active.wide && !fullView(true)) {
            selectedPack=kite ? wideFront.path : wideCabin.path;
            fallback("masked cockpit material");
            leaveView();
            return Original;
        }
    }
    // A clipped first panel, or the remaining draws after recovery, still
    // carry an unambiguous cabin tag. Never swallow an unrelated batch.
    if (!staging && !pending && !courier.phase && last.plate &&
        ((last.hull==Kite && kite && kite!=Overhead) ||
         (last.hull==Sable && sable && (last.drawn || sable!=Courier::Shelf))) && cockpitMesh(v,count)) {
        if (last.drawn) return Displayed;
        placement::flush();
        if (resume(last.hull)) return Displayed;
        fallback("missing first cockpit panel");
    }
    if (!pending && !courier.phase && (staging || displayed || (textured && key.format==5))) {
        const bool mesh=state && cockpitMesh(v,count);
        const bool opaque=mesh && !OpenGL.Blend && Glide.State.DepthBufferWritting;
        const bool pane=mesh && OpenGL.Blend && !Glide.State.DepthBufferWritting;
        // Reordered glass may already have consumed this frame's hold.
        // Suppress its late opaque layer only on an exact learned tag.
        if (last.drawn && last.age && last.pillar && key.tag) {
            const auto& p=*last.pillar;
            if (pane && key.tag==last.glassTag && key.width==p.gw && key.height==p.gh)
                return Displayed;
            if (opaque && key.tag==last.frameTag && key.width==p.w && key.height==p.h) {
                // Only a newly measured pair can renew the bounded hold.
                // The image was already drawn, so update next frame's pose.
                Drift late;
                if (measuredGlass && late.fit(p.frame,v,count,true) &&
                    std::fabs(late.x-earlyGlass.x)<37 && std::fabs(late.y-earlyGlass.y)<29) {
                    last.frame=late;
                    last.glass=earlyGlass;
                    last.age=0;
                    trace(Pillared,&p,"reordered pair");
                }
                return Displayed;
            }
        }
        if (displayed) {
            // Edge clipping can remove the first of two smaller panes.
            if (pane) for (;extra<2;++extra) {
                if (!displayed->nextPane(extra,key.width,key.height)) continue;
                ++extra;
                return Displayed;
            }
            displayed=nullptr;
        }
        if (staging) {
            if (!mesh && key.width==staging->gw && key.height==staging->gh)
                trace(Pillared,staging,"rejected glass state or geometry");
            Plate plate;
            if (!borrowedFrame && pane && key.width==staging->gw && key.height==staging->gh &&
                glass.fit(staging->glass,v,count,true) && std::fabs(frame.x-glass.x)<37 &&
                std::fabs(frame.y-glass.y)<29 && (plate=pillared(*staging))) {
                complete(plate,Pillared,key.tag);
                displayed=staging;
                extra=0;
                staging=nullptr;
                return Displayed;
            }
            if (pane && last.pillar==staging && key.tag && key.tag==last.glassTag &&
                key.width==staging->gw && key.height==staging->gh && resume(Pillared))
                return Displayed;
            // A smaller pane can precede or replace the main glass.
            if (pane && last.pillar==staging && frameTag && frameTag==last.frameTag &&
                (staging->nextPane(0,key.width,key.height) || staging->nextPane(1,key.width,key.height)) &&
                resume(Pillared)) return Displayed;
            if (opaque && ++layers<=32 && scene::begin(false))
                return Staging;
            flush();
            return Original;
        }
        if (pane && last.pillar && key.tag && key.tag==last.glassTag &&
            last.pillar->gw==key.width && last.pillar->gh==key.height) {
            placement::flush();
            if (resume(Pillared)) {
                measuredGlass=earlyGlass.fit(last.pillar->glass,v,count,true);
                return Displayed;
            }
            fallback("pillar glass without valid frame");
        }
        if (opaque && !sable && !kite) for (unsigned i=0;i<pillarCount;++i) {
            const auto& p=pillars[i];
            if (key.width!=p.w || key.height!=p.h) continue;
            borrowedFrame=!frame.fit(p.frame,v,count,true);
            if (borrowedFrame) {
                if (last.pillar!=&p || !key.tag || key.tag!=last.frameTag) continue;
                if (!last.ready(Pillared)) {
                    fallback("pillar registration expired");
                    continue;
                }
                frame=last.frame;
            }
            if (last.plate && last.pillar!=&p) leaveView();
            trace(Pillared,&p,borrowedFrame ? "clipped frame" : "frame");
            if (presentation::active.wide && !fullView(true)) {
                selectedPack=p.wide;
                fallback("masked pillar frame");
                leaveView();
                return Original;
            }
            if (!pillared(p)) continue;
            placement::flush();
            if (!scene::begin(true)) {
                if (last.pillar==&p && key.tag && key.tag==last.frameTag && resume(Pillared))
                    return Displayed;
                fallback("pillar staging unavailable");
                return Original;
            }
            staging=&p;
            layers=1;
            frameTag=key.tag;
            ++matched;
            return Staging;
        }
    }
    if (courier.phase || (!pending && sable==Courier::Shelf)) {
        const bool first=courier.phase==Courier::Empty;
        if (courier.phase==Courier::Glass) {
            // The final opaque base rides on top of the completed glass.
            const bool base=sable==Courier::Base && cockpitMesh(v,count);
            courier={};
            if (!base) return Original;
            ++postGlass;
            return Displayed;
        }
        Courier next=courier;
        if (!registered || !sable || count>64 || !next.accept(key,count,write,blend,mako,true)) {
            if (sable && last.ready(Sable) && cockpitMesh(v,count)) {
                if (first) placement::flush();
                if (resume(Sable)) return Displayed;
            }
            if (first && sable) {
                selectedPack=presentation::active.wide ? wideCabin.path : cabin.path;
                fallback("unregistered Mako shelf");
            }
            if (!first && interruptions<24 && GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
                ++interruptions;
                GlideMsg("Courier interruption: after=%u tag=%016llx count=%ld movement=%.2f,%.2f\n",
                    unsigned(courier.phase),key.tag,count,courier.x,courier.y);
            }
            flush();
            return Original;
        }
        if (first) {
            placement::flush();
            ++matched;
            if (!courierPlate()) return Original;
        }
        if (next.phase==Courier::Glass) {
            const Plate plate=courierPlate();
            if (!plate) {
                flush();
                return Original;
            }
            courier=next;
            complete(plate,Sable,key.tag);
            if (courier.moving()) ++moving;
            return Displayed;
        }
        if (!scene::begin(first)) {
            if (first && resume(Sable)) return Displayed;
            fallback("Mako staging unavailable");
            ++unsupported;
            flush();
            return Original;
        }
        courier=next;
        return Staging;
    }
    if (!pending && kite!=Overhead) return Original;
    const Layer section=kite ? layer(key,v,count,write,blend,&motion) : NoLayer;
    const bool optionalFoot=pending==Console && (section==Window || section==Foot);
    if (!section || (section!=motion.next(pending) && !optionalFoot)) {
        if (kite && last.ready(Kite) && cockpitMesh(v,count)) {
            if (!pending) placement::flush();
            if (resume(Kite)) return Displayed;
        }
        if (!pending && kite) {
            selectedPack=presentation::active.wide ? wideFront.path : front.path;
            fallback("unregistered Orion overhead");
        }
        if (pending && interruptions<64 &&
            GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
            ++interruptions;
            Extent box;
            const bool measured=box.measure(v,count);
            GlideMsg("Cabin interruption: after=%u expected=%u tag=%016llx count=%ld "
                     "movement=%.3f,%.3f lower=%d partial=%d top=%.3f sill=%.3f "
                     "bank=%.3f step=%.0f,%.0f kick=%d bounds=%d:%.3f,%.3f,%.3f,%.3f\n",
                     unsigned(pending),unsigned(motion.next(pending)),key.tag,count,
                     motion.x,motion.y,int(motion.extended),int(motion.partial),
                     motion.upper,motion.lower,motion.roll,motion.kickX,motion.kickY,
                     int(motion.kick),int(measured),box.l,box.t,box.r,box.b);
        }
        flush();
        return Original;
    }
    if (section == Overhead) {
        placement::flush();
        ++matched;
        if (!forward()) return Original;
    }
    if (section == Window) {
        const Plate plate=forward();
        if (!plate) {
            flush();
            return Original;
        }
        pending = NoLayer;
        complete(plate,Kite,key.tag);
        if (motion.moving()) ++moving;
        motion={};
        return Displayed;
    }
    if (!scene::begin(section == Overhead)) {
        if (section==Overhead && resume(Kite)) return Displayed;
        fallback("Orion staging unavailable");
        ++unsupported;
        flush();
        return Original;
    }
    pending = section;
    return Staging;
}

void end() {
    if (staging || pending || (courier.phase && courier.phase<Courier::Glass)) scene::end();
}

void flush() {
    const bool partial=courier.phase && courier.phase<Courier::Glass;
    displayed=nullptr;
    const bool samePillar=staging && staging==last.pillar && frameTag && frameTag==last.frameTag;
    if ((pending && resume(Kite)) || (partial && resume(Sable)) ||
        (samePillar && resume(Pillared))) return;
    courier={};
    if (!staging && !pending && !partial) return;
    trace(staging ? Pillared : pending ? Kite : Sable,staging,"retail restoration");
    staging=nullptr;
    fallback("incomplete cockpit sequence");
    scene::restore();
    pending = NoLayer;
    motion={};
    ++restored;
}

void present() {
    if (staging || pending || courier.phase) flush();
    displayed=nullptr;
    measuredGlass=false;
    ++frameNumber;
    auto& hud=instruments::hud();
    hud.visible=false;
    if (hud.age<3) ++hud.age;
    if (!last.drawn) {
        hud={};
        ++sequence;
        last={};
        selectedPack=nullptr;
    }
    last.drawn=false;
    previousWide=wideShown;
    showingCourier=showingKite=wideShown=false;
    courier={};
    if (matched != reported && (matched == 1 || matched % 240 == 0)) {
        GlideMsg("Cabin: matched=%u displayed=%u restored=%u unsupported=%u moving=%u\n",
                 matched,completed,restored,unsupported,moving);
        if (postGlass) GlideMsg("Cabin: Sable console=%u\n",postGlass);
        reported = matched;
    }
}

void release() {
    instruments::hud()={};
    previousWide=false;
    last={};
    staging=nullptr;
    displayed=nullptr;
    measuredGlass=borrowedFrame=false;
    frameTag=0;
    discard(nullptr);
    // Try rejected files again in the next context.
    for (auto* bands : {&front,&cabin,&wideFront,&wideCabin}) bands->tried=false;
    for (auto& image : full) image={};
    for (auto& image : wideFull) image={};
    postGlass=0;
    showingCourier=showingKite=wideShown=false;
    courier={};
    motion={};
    moving=0;
    ++sequence;
    selectedPack=nullptr;
    for (auto& log:traces) log.used=0;
    sample={};
    frameNumber=diagnostics=0;
    interruptions=0;
    pending = NoLayer;
    matched = restored = unsupported = completed = reported = 0;
}
} // namespace canopy
