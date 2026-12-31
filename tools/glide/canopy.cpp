// SPDX-License-Identifier: LGPL-2.1-or-later
// Hold registered cockpit layers on the GPU until frame and glass agree,
// or a confirmed interior ends its opaque sequence without glazing.
#include <cstdio>
#include <cctype>
#include <cstring>
#include <vector>
#include "canopy.h"
#include "bora_dials.h"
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
unsigned layers=0, candidates=0;
uint64_t firstMaterial=0;
bool distinctOpaque=false, primaryAnchor=false, interiorHint=false;
const char* pakHint=nullptr;
unsigned playerHint=0, shieldHint=0, shieldFrame=0;
constexpr unsigned icons[]={instruments::Orion,instruments::Mako,instruments::Phoenix,
    instruments::Mace,instruments::Warhammer,instruments::Poseidon,instruments::Pegasus,
    instruments::Archangel,instruments::Cutlass,instruments::Battleaxe,instruments::Claymore};
unsigned shipIndex(const Pillar* p) { return unsigned(p-pillars)+2; }
unsigned bit(unsigned ship) { return 1u<<ship; }
uint64_t frameTag=0;
bool borrowedFrame=false;
Drift frame, glass;
Drift earlyGlassPose;
unsigned earlyGlassShip=0, stagedInterior=0;
uint64_t earlyGlassTag=0;
bool earlyGlassCaptured=false, earlyWide=false, glassDepthOverride=false;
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
    struct Event { const char* reason; uint64_t tag; int format; };
    Event events[16]{};
    unsigned used=0, matched=0, displayed=0, restored=0, reported=0;
};
Trace traces[2+pillarCount]{};
struct Draw {
    materials::Key key;
    long triangles;
    int blend,depth,write;
    float zMin=0,zMax=0;
    void measure(const TVertexStruct* v) {
        if (!v || triangles<=0) return;
        zMin=zMax=v[0].az;
        for (long i=0;i<triangles;++i)
            for (float z:{v[i].az,v[i].bz,v[i].cz}) {
                if (z<zMin) zMin=z;
                if (z>zMax) zMax=z;
            }
    }
};
Draw currentDraw{}, stagedDraw{};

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

Trace& stats(Hull hull,const Pillar* pillar) {
    return traces[hull==Pillared ? shipIndex(pillar) : unsigned(hull)];
}

void trace(Hull hull,const Pillar* pillar,const char* reason,const Draw& draw,const char* detail=nullptr) {
    const auto& key=draw.key;
    if (hull==Pillared && !pillar) return;
    auto& log=stats(hull,pillar);
    // Reserve a slot for the first restoration even after many successful poses.
    if (log.used>=16 || (log.used==15 && !detail)) return;
    for (unsigned i=0;i<log.used;++i)
        if (log.events[i].tag==key.tag && log.events[i].format==key.format &&
            !std::strcmp(log.events[i].reason,reason)) return;
    log.events[log.used++]={reason,key.tag,key.format};
    GLint v[4]{};
    glGetIntegerv(GL_VIEWPORT,v);
    GLint clip[4]{};
    glGetIntegerv(GL_SCISSOR_BOX,clip);
    const char* ship=hull==Kite ? "Orion" : hull==Sable ? "Mako" : pillar->path+3;
    const char* suffix=std::strstr(ship,"Cabin.pack");
    const double x=hull==Kite ? motion.x : hull==Sable ? courier.x : frame.x;
    const double y=hull==Kite ? motion.y : hull==Sable ? courier.y : frame.y;
    GlideMsg("Cockpit: ship=%.*s event=%s tag=%016llx size=%ux%u drift=%.2f,%.2f "
             "format=%d canonicalPalette=%08x triangles=%ld blend=%d depth=%d write=%d viewport=%d,%d,%d,%d wide=%d "
             "frame=%u pakHint=%s interiorHint=%d zMin=%.9g zMax=%.9g scissor=%d:%d,%d,%d,%d "
             "earlyGlass=%d layers=%u candidates=%x selectedPack=%s reason=%s\n",
             suffix ? int(suffix-ship) : int(std::strlen(ship)),ship,reason,key.tag,
             key.width,key.height,x,y,key.format,key.palette,draw.triangles,
             draw.blend,draw.depth,draw.write,v[0],v[1],v[2],v[3],int(presentation::active.wide),
             frameNumber,pakHint ? pakHint : "none",int(interiorHint),draw.zMin,draw.zMax,
             int(glIsEnabled(GL_SCISSOR_TEST)),clip[0],clip[1],clip[2],clip[3],
             int(earlyGlassCaptured),layers,candidates,selectedPack ? selectedPack : "none",detail ? detail : reason);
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

// Keep both aspects for just the current ship across Ctrl+W.
// A rejected file stays rejected until the context closes.
void discard(const Bands* keep,const Bands* other=nullptr) {
    const auto drop=[keep,other](Bands& bands) {
        if (&bands==keep || &bands==other || !bands.texture) return;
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
    if (hull==Kite) discard(&front,&wideFront);
    else if (hull==Sable) discard(&cabin,&wideCabin);
    else discard(&full[staging-pillars],&wideFull[staging-pillars]);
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
    trace(hull,staging,glassTag ? "glass" : "suppressed glass",currentDraw);
    display(plate,hull);
    trace(hull,staging,plate.wide ? "wide composite" : "safe composite",currentDraw);
    last={plate,hull,staging,frameTag,glassTag,motion,courier,frame,glass,0,true};
    showingKite=hull==Kite;
    showingCourier=hull==Sable;
    ++stats(hull,staging).displayed;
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
    trace(hull,staging,"pose recovery",currentDraw);
    display(last.plate,hull);
    showingKite=hull==Kite;
    showingCourier=hull==Sable;
    displayed=staging;

    staging=nullptr;
    pending=NoLayer;
    motion={};
    courier={};
    last.drawn=true;
    ++stats(hull,last.pillar).displayed;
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

void clearPlayerHint() { playerHint=0; interiorHint=false; pakHint=nullptr; }

void hintPlayerShip(const char* pakName) {
    clearPlayerHint();
    if (!pakName) return;
    static const char* const names[]={"ORION.PAK","WASP.PAK","PHOENIX.PAK","MACE.PAK",
        "WARHAMMR.PAK","CLAW.PAK","BLADE.PAK","PEGASUS.PAK","CUTLESS.PAK","MOHAWK.PAK","SCARAB.PAK"};
    static const char* const interiors[]={"ORN_VC.PAK","WASPCPIT.PAK","PHOXCPIT.PAK",
        "MACECPIT.PAK","WHCPIT.PAK","CLAW_VC.PAK","BL_CPIT.PAK","PEGAS_VC.PAK",
        "CUT_CAN.PAK","MHCPIT.PAK","SCB_C.PAK"};
    auto same=[](const char* a,const char* b) {
        while (*a && std::toupper(static_cast<unsigned char>(*a))==*b) { ++a; ++b; }
        return !*a && !*b;
    };
    if (same(pakName,"PHX.PAK")) pakName="PHOENIX.PAK";
    for (unsigned i=0;i<2+pillarCount;++i)
        if (same(pakName,names[i]) || same(pakName,interiors[i])) {
            playerHint=bit(i);
            interiorHint=same(pakName,interiors[i]);
            pakHint=interiorHint ? interiors[i] : names[i];
            return;
        }
}

void shieldProfile(unsigned icon) {
    for (unsigned i=0;i<2+pillarCount;++i)
        if (icons[i]==icon) {
            shieldHint=bit(i);
            shieldFrame=frameNumber;
            return;
        }
}

void fallback(const char* reason) {
    if (selectedPack) {
        if (selectedPack==front.path || selectedPack==wideFront.path) trace(Kite,nullptr,reason,currentDraw);
        else if (selectedPack==cabin.path || selectedPack==wideCabin.path) trace(Sable,nullptr,reason,currentDraw);
        else for (const auto& p:pillars)
            if (selectedPack==p.path || selectedPack==p.wide) trace(Pillared,&p,reason,currentDraw);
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
bool stagingActive() {
    return staging || pending || (courier.phase && courier.phase<Courier::Glass) || earlyGlassCaptured;
}

static void resetRegistration() {
    earlyGlassCaptured=false;
    earlyGlassTag=0;
    stagedInterior=0;
    layers=candidates=0;
    distinctOpaque=primaryAnchor=false;
    borrowedFrame=false;
    frameTag=0;
}
unsigned cockpitSequence() { return last.drawn ? sequence : 0; }

// Discard any outstanding registration before flush can borrow a pose
// from a different camera. No untagged frame can paint a cockpit.
void leaveView() {
    instruments::hud()={};
    resetRegistration();
    measuredGlass=false;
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

static Result classify(const materials::Key& key, const TVertexStruct* v, long count, bool textured,
              bool exterior) {
    currentDraw={key,count,int(OpenGL.Blend),int(Glide.State.DepthBufferMode),
                 int(Glide.State.DepthBufferWritting)};
    if (!presentation::remastered()) {
        if (last.plate || stagingActive() || courier.phase) leaveView();
        return Original;
    }
    const auto& camera=presentation::camera();
    if (stagingActive() && (camera.hangar || camera.cinematic || camera.bars ||
        (stagedInterior && playerHint && playerHint!=stagedInterior))) leaveView();
    if (earlyGlassCaptured && (earlyWide!=presentation::active.wide ||
        (playerHint && playerHint!=bit(earlyGlassShip)))) leaveView();
    if (exterior || plates::shipyardFrame() || ((last.plate || stagingActive() || courier.phase) &&
        otherView(key,v,count,textured))) {
        leaveView();
        return tint(v,count,exterior) ? Displayed : Original;
    }
    if (tint(v,count,exterior)) return Displayed;
    const bool state=textured && key.format==5 && plates::enabled() &&
        Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER &&
        Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT;
    const bool write=Glide.State.DepthBufferWritting!=0, blend=OpenGL.Blend!=0;
    // The selected Key already contains the canonical P8 palette.
    const unsigned hint=playerHint ? playerHint : frameNumber-shieldFrame<=1 ? shieldHint : 0;
    // Keep the cheap near-plane rejection for ordinary world draws. Only
    // a matching material from the active interior may use reciprocal W.
    Extent bounds;
    const bool eligible=state && (blend || write);
    const bool strict=eligible && !interiorHint && cockpitMesh(v,count,&bounds);
    unsigned owners=0;
    const CockpitMaterial* found[2+pillarCount]{};
    if (strict || (eligible && interiorHint)) for (const auto& m:inventory) {
        if (interiorHint && playerHint!=bit(m.ship)) continue;
        if (!m.matches(key,blend)) continue;
        // Check the viewport even on trailing draws after a composite.
        if (interiorHint && (!cockpitMesh(v,count,m.ship<2 ? &bounds : nullptr,&m) ||
                             !fullView(true))) return Original;
        owners|=bit(m.ship);
        found[m.ship]=&m;
        if (interiorHint) break;
    }
    const bool mesh=strict || owners;
    const bool opaque=mesh && !blend && write;
    const bool pane=mesh && blend;
    if (owners || stagingActive()) currentDraw.measure(v);
    if (earlyGlassCaptured && !(owners&bit(earlyGlassShip))) return Original;
    if (displayed && !found[shipIndex(displayed)]) return Original;
    if (interiorHint && !owners) return Original;
    if (last.drawn && ((showingKite && found[0]) || (showingCourier && found[1] &&
        courier.phase!=Courier::Glass))) return Displayed;
    if (found[1] && found[1]->role==Pane && (courier.phase || showingCourier))
        return Displayed;
    // Preserve the calibrated Orion path, including sector-remapped P8 tags.
    // A shared trim alone must also have Orion overhead geometry.
    auto orionKey=key;
    if ((pending || (!staging && key.width==128 && key.height==32)) && found[0]) {
        for (const auto& part:parts)
            if (part.width==key.width && part.height==key.height && key.width!=64)
                orionKey.tag=part.tag;
        if (found[0]->tag==0x41d64f008f9be6c4ULL) orionKey.tag=parts[4].tag;
    }
    auto makoKey=key;
    if (found[1]) makoKey.tag=found[1]->tag;
    const auto sable=state && (write!=blend || (blend && courier.phase)) ?
        Courier::material(makoKey,blend) : Courier::Empty;
    Layer kite=state ? material(orionKey,write,blend) : NoLayer;
    if ((interiorHint && playerHint!=bit(0)) || (earlyGlassCaptured && earlyGlassShip!=0))
        kite=NoLayer;
    if (kite==Overhead) {
        Motion probe;
        if (staging || !mesh || !layer(orionKey,v,count,write,blend,&probe,&bounds)) kite=NoLayer;
    }
    if (staging && (owners&candidates)) kite=NoLayer;
    // At maximum upward displacement the entire Orion roof can clip out.
    // Require the full-width lowered sill before admitting a roofless view.
    if (!pending && kite==Sill && mesh && !staging) {
        const auto& e=bounds;
        if (count<=64 && e.l<=2 && e.r>=638 && e.b>=478 && e.t>=373 && e.t<=381) {
            if (!fullView(true)) return Original;
            if (last.plate && last.hull!=Kite) leaveView();
            if (!earlyGlassCaptured) placement::flush();
            if (!forward() || !scene::begin(!earlyGlassCaptured)) return Original;
            motion={};
            motion.y=e.t-parts[1].top;
            motion.extended=true;
            pending=Sill;
            ++matched;
            ++stats(Kite,nullptr).matched;
            trace(Kite,nullptr,"clipped roof",currentDraw);
            return Staging;
        }
    }
    if ((pending || courier.phase) && !kite && !sable && !owners)
        return Original;
    const auto& mako=bounds;
    const bool registered=(kite || sable) && mesh;
    if ((kite || sable) && !registered)
        trace(kite ? Kite : Sable,nullptr,"rejected cockpit geometry",currentDraw);
    if (registered) {
        if (last.plate && last.hull!=(kite ? Kite : Sable)) leaveView();
        if (kite==Overhead || sable==Courier::Shelf) trace(kite ? Kite : Sable,nullptr,"frame",currentDraw);
        if (!fullView(true)) {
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
         (last.hull==Sable && sable && (last.drawn || sable!=Courier::Shelf))) && mesh) {
        if (last.drawn) return Displayed;
        placement::flush();
        if (resume(last.hull)) return Displayed;
        fallback("missing first cockpit panel");
    }
    if (!pending && !courier.phase && (staging || displayed || owners)) {
        // Glass is blended independently of the Glide depth mask. Only
        // P8 materials from this cockpit with validated depth may be consumed.
        if (displayed && found[shipIndex(displayed)]) {
            const auto& m=*found[shipIndex(displayed)];
            if (last.age && measuredGlass && opaque && key.tag==last.frameTag) {
                Drift late;
                if (late.fit(m,v,count) && std::fabs(late.x-earlyGlassPose.x)<37 &&
                    std::fabs(late.y-earlyGlassPose.y)<29) {
                    last.frame=late;
                    last.glass=earlyGlassPose;
                    last.age=0;
                    trace(Pillared,displayed,"reordered pair",currentDraw);
                }
            }
            return Displayed;
        }
        if (staging && !(owners&candidates)) {
            if (textured && key.width==staging->gw && key.height==staging->gh)
                trace(Pillared,staging,"intervening draw",currentDraw);
            return Original;
        }
        if (pane && staging) {
            if (!fullView(true)) return Original;
            for (unsigned i=2;i<2+pillarCount;++i) {
                if (!(candidates&bit(i)) || !found[i]) continue;
                if (found[i]->role==Pane) return Displayed;
                const auto& p=pillars[i-2];
                Drift measured;
                if ((!borrowedFrame || staging!=&p) && measured.fit(*found[i],v,count)) {
                    if (staging!=&p) {
                        --stats(Pillared,staging).matched;
                        staging=&p;
                        ++stats(Pillared,staging).matched;
                        frame=measured;
                    }
                    if (std::fabs(frame.x-measured.x)>=37 || std::fabs(frame.y-measured.y)>=29)
                        frame=measured;
                    glass=measured;
                    if (const Plate plate=pillared(p)) {
                        complete(plate,Pillared,key.tag);
                        displayed=staging;
                        staging=nullptr;
                        return Displayed;
                    }
                }
                if (last.pillar==&p && key.tag==last.glassTag && resume(Pillared))
                    return Displayed;
                trace(Pillared,staging,"unregistered principal glass",currentDraw);
            }
            return Original;
        }
        if (pane && last.pillar && key.tag==last.glassTag && found[shipIndex(last.pillar)]) {
            placement::flush();
            if (resume(Pillared)) {
                measuredGlass=earlyGlassPose.fit(*found[shipIndex(last.pillar)],v,count);
                return Displayed;
            }
        }
        // Priority 1 glass can precede every measurable opaque anchor.
        // Keep its depth in the private target even for read-only Glide draws.
        if (pane && owners && !staging && !displayed && !earlyGlassCaptured && fullView(true)) {
            for (unsigned i=0;i<2+pillarCount;++i) {
                if (!found[i] || (playerHint && playerHint!=bit(i))) continue;
                if (found[i]->role==Pane) return interiorHint ? Displayed : Original;
                if (found[i]->role!=Glazing) continue;
                Drift pose;
                if (i>=2) {
                    if (!pose.fit(*found[i],v,count)) continue;
                } else {
                    const auto& box=bounds;
                    if (!interiorHint || count>64 || box.l>36 || box.r<604 ||
                        box.t>36 || box.b<380) continue;
                }
                if (last.plate) leaveView();
                const Plate plate=i==0 ? forward() : i==1 ? courierPlate() : pillared(pillars[i-2]);
                if (!plate) return Original;
                placement::flush();
                glPushAttrib(GL_DEPTH_BUFFER_BIT);
                glDepthMask(GL_TRUE);
                if (!scene::begin(true)) {
                    glPopAttrib();
                    fallback("early glass staging unavailable");
                    return Original;
                }
                glassDepthOverride=true;
                earlyGlassPose=pose;
                earlyGlassShip=i;
                earlyGlassTag=key.tag;
                earlyGlassCaptured=true;
                earlyWide=presentation::active.wide;
                candidates=bit(i);
                return Staging;
            }
        }
        if (earlyGlassCaptured && pane) return Displayed;
        if (opaque && !sable && !kite && owners) {
            const unsigned possible=owners & (staging || earlyGlassCaptured ? candidates : ~3u);
            unsigned best=0, score=0;
            Drift pose;
            bool borrowed=false;
            for (unsigned i=2;i<2+pillarCount;++i) {
                if (!(possible&bit(i))) continue;
                const auto& m=*found[i];
                Drift fit;
                const bool measured=fit.fit(m,v,count);
                const bool known=last.pillar==&pillars[i-2] && key.tag==last.frameTag &&
                                 last.ready(Pillared);
                if (!measured && !known) continue;
                const unsigned rank=1+8*unsigned(measured)+4*unsigned(m.role==Frame)+
                                    2*unsigned(hint==bit(i))+unsigned(known);
                if (rank<=score) continue;
                best=i;
                score=rank;
                pose=measured ? fit : last.frame;
                borrowed=!measured;
            }
            if (earlyGlassCaptured) {
                if (!best || borrowed || std::fabs(pose.x-earlyGlassPose.x)>=37 ||
                    std::fabs(pose.y-earlyGlassPose.y)>=29 || !fullView(true)) return Original;
                const auto& p=pillars[best-2];
                const Plate plate=pillared(p);
                if (!plate) return Original;
                staging=&p;
                frame=pose;
                glass=earlyGlassPose;
                frameTag=key.tag;
                layers=1;
                ++stats(Pillared,staging).matched;
                ++matched;
                complete(plate,Pillared,earlyGlassTag);
                earlyGlassCaptured=false;
                displayed=staging;
                staging=nullptr;
                return Displayed;
            }
            if (staging) {
                if (!best && !(possible&bit(shipIndex(staging)))) return Original;
                candidates=possible;
                if (best && (staging!=&pillars[best-2] || borrowedFrame)) {
                    --stats(Pillared,staging).matched;
                    staging=&pillars[best-2];
                    ++stats(Pillared,staging).matched;
                    frame=pose;
                    frameTag=key.tag;
                    borrowedFrame=borrowed;
                }
                const auto& part=*found[shipIndex(staging)];
                distinctOpaque|=part.tag!=firstMaterial;
                if (best && !borrowed && part.role==Frame) {
                    primaryAnchor=true;
                    frame=pose;
                    frameTag=key.tag;
                    borrowedFrame=false;
                }
                if (++layers<=64 && scene::begin(false)) return Staging;
                flush();
                return Original;
            }
            if (!best) return Original;
            const auto& p=pillars[best-2];
            if (last.plate && last.pillar!=&p) leaveView();
            frame=pose;
            borrowedFrame=borrowed;
            trace(Pillared,&p,borrowedFrame ? "clipped frame" : "frame",currentDraw);
            if (!fullView(true)) {
                selectedPack=p.wide;
                fallback("masked pillar frame");
                leaveView();
                return Original;
            }
            if (!pillared(p)) return Original;
            placement::flush();
            if (!scene::begin(true)) {
                if (last.pillar==&p && key.tag==last.frameTag && resume(Pillared))
                    return Displayed;
                fallback("pillar staging unavailable");
                return Original;
            }
            candidates=possible;
            staging=&p;
            layers=1;
            firstMaterial=found[best]->tag;
            distinctOpaque=false;
            primaryAnchor=!borrowed && found[best]->role==Frame;
            frameTag=key.tag;
            ++stats(Pillared,staging).matched;
            ++matched;
            return Staging;
        }
    }
    if (stagedInterior==bit(1) && courier.phase>=Courier::Spar && courier.phase<Courier::Glass &&
        sable==Courier::Base && registered && scene::begin(false)) return Staging;
    if (courier.phase || (!pending && sable==Courier::Shelf)) {
        const bool first=courier.phase==Courier::Empty;
        if (courier.phase==Courier::Glass) {
            // The final opaque base rides on top of the completed glass.
            const bool base=sable==Courier::Base && mesh;
            courier={};
            if (!base) return Original;
            ++postGlass;
            return Displayed;
        }
        Courier next=courier;
        // A lowered shelf expands as its side walls enter the viewport.
        const bool lowered=first && sable==Courier::Shelf && registered && count<=40 &&
            mako.t>=330 && mako.t<343.2 && mako.b>=478 && mako.r-mako.l>=550 &&
            std::fabs((mako.l+mako.r)*.5-321.9)<44;
        if (lowered) {
            next.phase=Courier::Shelf;
            next.x=(mako.l+mako.r)*.5-321.9;
            next.y=mako.t-371.2;
            next.lighting=key.palette;
        } else if (!registered || !sable || count>64 ||
                   !next.accept(makoKey,count,!blend,blend,mako,true)) {
            if (sable && last.ready(Sable) && mesh) {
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
            if (!earlyGlassCaptured) placement::flush();
            ++stats(Sable,nullptr).matched;
            ++matched;
            if (!courierPlate()) return Original;
        }
        if (earlyGlassCaptured && next.phase==Courier::Spar) {
            courier=next;
            complete(courierPlate(),Sable,earlyGlassTag);
            earlyGlassCaptured=false;
            courier={};
            return Displayed;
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
        if (!scene::begin(first && !earlyGlassCaptured)) {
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
    Layer section=kite && mesh ? layer(orionKey,v,count,write,blend,&motion,&bounds) : NoLayer;
    if (!section && registered && motion.y<=-31 && pending && kite==motion.next(pending))
        section=kite;
    const bool optionalFoot=pending==Console && (section==Window || section==Foot);
    if (!section || (section!=motion.next(pending) && !optionalFoot)) {
        if (kite && last.ready(Kite) && mesh) {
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
        if (!earlyGlassCaptured) placement::flush();
        ++stats(Kite,nullptr).matched;
        ++matched;
        if (!forward()) return Original;
    }
    if (section == Window || (earlyGlassCaptured && section==Console)) {
        const Plate plate=forward();
        if (!plate) {
            flush();
            return Original;
        }
        pending = NoLayer;
        complete(plate,Kite,earlyGlassCaptured ? earlyGlassTag : key.tag);
        earlyGlassCaptured=false;
        if (motion.moving()) ++moving;
        motion={};
        return Displayed;
    }
    if (!scene::begin(section == Overhead && !earlyGlassCaptured)) {
        if (section==Overhead && resume(Kite)) return Displayed;
        fallback("Orion staging unavailable");
        ++unsupported;
        flush();
        return Original;
    }
    pending = section;
    return Staging;
}

Result submit(const materials::Key& key,const TVertexStruct* v,long count,bool textured,bool exterior) {
    const Result result=classify(key,v,count,textured,exterior);
    if (result==Staging) {
        // The engine can restore the exterior PAK before the flush. Latch
        // evidence only on accepted geometry, never on intervening draws.
        if (interiorHint) stagedInterior=playerHint;
        stagedDraw=currentDraw;
    }
    return result;
}

void end() {
    if (stagingActive()) scene::end();
    if (glassDepthOverride) {
        glPopAttrib();
        glassDepthOverride=false;
    }
}

void flush() {
    const bool partial=courier.phase && courier.phase<Courier::Glass;
    if (!stagingActive()) {
        courier={};
        return;
    }
    currentDraw=stagedDraw;
    const Hull hull=staging ? Pillared : pending ? Kite : partial ? Sable :
                    earlyGlassShip<2 ? Hull(earlyGlassShip) : Pillared;
    const auto* pillar=staging ? staging : hull==Pillared ? &pillars[earlyGlassShip-2] : nullptr;
    const bool confirmed=staging && (!playerHint || playerHint==bit(shipIndex(staging))) &&
        (stagedInterior==bit(shipIndex(staging)) || last.pillar==staging);
    const bool solid=confirmed && !borrowedFrame && (primaryAnchor || distinctOpaque);
    const bool bands=(!playerHint || playerHint==stagedInterior) &&
        ((stagedInterior==bit(0) && (pending==Console || pending==Foot)) ||
         (stagedInterior==bit(1) && partial && courier.phase>=Courier::Spar));
    const auto& camera=presentation::camera();
    const bool valid=presentation::remastered() && plates::enabled() && fullView(true) &&
        !camera.hangar && !camera.cinematic && !camera.bars && !plates::shipyardFrame() &&
        (!earlyGlassCaptured || earlyWide==presentation::active.wide);
    if (valid && (solid || bands)) {
        const Plate plate=solid ? pillared(*staging) : pending ? forward() : courierPlate();
        if (plate) {
            glass=frame;
            complete(plate,hull,0);
            displayed=staging;
            staging=nullptr;
            pending=NoLayer;
            courier={};
            motion={};
            resetRegistration();
            return;
        }
    }
    const bool samePillar=staging && staging==last.pillar && frameTag && frameTag==last.frameTag;
    if (valid && ((pending && resume(Kite)) || (partial && resume(Sable)) ||
        (samePillar && resume(Pillared)))) return;
    const char* reason=!valid ? "invalid view at flush" : earlyGlassCaptured ? "missing matching opaque anchor" :
        !staging ? "incomplete band sequence" : !confirmed ? "unconfirmed interior" :
        !solid ? "insufficient opaque registration" : "plate unavailable";
    trace(hull,pillar,"retail restoration",currentDraw,reason);
    ++stats(hull,pillar).restored;
    fallback(reason);
    staging=nullptr;
    resetRegistration();
    scene::restore();
    pending=NoLayer;
    courier={};
    motion={};
    ++restored;
}

void present() {
    if (stagingActive() || courier.phase) flush();
    resetRegistration();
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
    for (unsigned i=0;i<2+pillarCount;++i) {
        auto& log=traces[i];
        if (log.matched==log.reported || (log.matched>1 && log.matched%240)) continue;
        log.reported=log.matched;
        GlideMsg("Cabin: ship=%s matched=%u displayed=%u restored=%u\n",
                 i<2 ? (i ? "Mako" : "Orion") : pillars[i-2].path,
                 log.matched,log.displayed,log.restored);
    }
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
    resetRegistration();
    measuredGlass=false;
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
    for (auto& log:traces) log={};
    currentDraw={};
    clearPlayerHint();
    shieldHint=shieldFrame=0;
    frameNumber=diagnostics=0;
    interruptions=0;
    pending = NoLayer;
    matched = restored = unsupported = completed = reported = 0;
}
} // namespace canopy
