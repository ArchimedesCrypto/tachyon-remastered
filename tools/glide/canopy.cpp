// SPDX-License-Identifier: LGPL-2.1-or-later
// The active graphics driver holds only the recognized opaque layers
// until the matching forward window is submitted. No game pixels leave the GPU.
#include <cstdio>
#include <cstring>
#include <vector>
#include "canopy.h"
#include "courier.h"
#include "pillars.h"
#include "scene.h"
#include "GLRender.h"
#include "placement.h"
#include "airframe.h"
#include "checksum.h"

namespace canopy {
namespace {
constexpr unsigned width = 2880, height = 2160, above = 216, below = 1404;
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
const Pillar* staging=nullptr;
const Pillar* displayed=nullptr;
unsigned lighting=0, layers=0, extra=0;
Drift frame, glass;
Courier courier;
bool showingCourier=false, showingKite=false;
unsigned postGlass=0;
Layer pending = NoLayer;
Motion motion;
unsigned matched = 0, restored = 0, unsupported = 0, completed = 0;
unsigned moving = 0;
unsigned interruptions = 0;
unsigned reported = 0;

bool load(FILE* file,GLuint& image,bool whole=false) {
    const unsigned imageRows=whole ? height : rows;
    const unsigned size=width*imageRows*4;
    struct Header {
        char magic[4];
        uint32_t x,y,upper,lower,crc;
    } header;
    static_assert(sizeof(Header)==24, "CAB1 header size");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.magic,whole ? "CAB2" : "CAB1",4) ||
        header.x != width || header.y != height || header.upper != (whole ? 0 : above) ||
        header.lower != (whole ? height : below))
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
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,width,imageRows,0,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
    GLint x=0, y=0, mip=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&x);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&y);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    if (mip == width/2) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glPopClientAttrib();
    glPopAttrib();
    return x == width && y == imageRows;
}

bool available(Bands& bands,bool whole=false) {
    auto& image=bands.texture;
    if (bands.tried) return image != 0 && glIsTexture(image);
    bands.tried = true;
    bool ok = false;
    FILE* file = std::fopen(bands.path,"rb");
    if (file) {
        try { ok = load(file,image,whole); } catch (...) { ok = false; }
        std::fclose(file);
    }
    if (!ok && image) {
        glDeleteTextures(1,&image);
        image = 0;
    }
    GlideMsg("Cabin: %s (%s)\n",ok ? "forward image ready" : "original, no valid cabin image",bands.path);
    return ok;
}

void band(bool top, double x, double y, double tilt) {
    // Clamp the exposed outer edges and move only the transparent inner
    // boundaries. Neither packed band can sample its neighbor.
    constexpr double seam=above/double(rows);
    constexpr double row=height/(480.*rows);
    const double u=-x/640, left=y-tilt, right=y+tilt;
    if (top) {
        glTexCoord2d(u,-row*left); glVertex2d(0,0);
        glTexCoord2d(u+1,-row*right); glVertex2d(640,0);
        glTexCoord2d(u+1,seam); glVertex2d(640,48+right);
        glTexCoord2d(u,seam); glVertex2d(0,48+left);
    } else {
        glTexCoord2d(u,seam); glVertex2d(0,312+left);
        glTexCoord2d(u+1,seam); glVertex2d(640,312+right);
        glTexCoord2d(u+1,1-row*right); glVertex2d(640,480);
        glTexCoord2d(u,1-row*left); glVertex2d(0,480);
    }
}

// Interpolate between the upper and lower motion across the opening.
// Extend the outer texels with CLAMP_TO_EDGE so a bank cannot uncover a gap.
void composite(Drift upper,Drift lower) {
    for (int i=0;i<16;++i) {
        for (int j : {0,1,2,3}) {
            const double t=(i+(j>=2))/16.;
            const double x=(j==1 || j==2) ? 640 : 0, y=480*t;
            const double bank=(1-t)*upper.roll+t*lower.roll;
            const double u=x-(1-t)*upper.x-t*lower.x+bank*(y-240);
            const double v=y-(1-t)*upper.y-t*lower.y-bank*(x-320);
            glTexCoord2d(u/640,v/480);
            glVertex2d(x,y);
        }
    }
}

void display(const Bands& bands) {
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
    glBindTexture(GL_TEXTURE_2D,bands.texture);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4f(.5f,.5f,.5f,1);
    glBegin(GL_QUADS);
    if (&bands==&cabin) {
        // The upper lip moves further under pitch than the lower tray.
        band(true,1.37*courier.x,1.44*courier.y,.085*courier.x);
        band(false,.93*courier.x,.97*courier.y,.034*courier.x);
    } else if (&bands!=&front) {
        if (staging->frame.top<240) composite(frame,glass);
        else composite(glass,frame);
    } else {
        const Motion shift=motion.moving() ? motion : Motion{};
        band(true,shift.x,shift.y,.2*shift.roll);
        band(false,shift.consoleX(),shift.consoleY(),.157*shift.roll);
    }
    glEnd();
    glPopAttrib();
}
} // namespace

bool courierView() { return showingCourier; }
bool kiteView() { return showingKite; }

Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured) {
    if (!pending && !courier.phase && (staging || displayed || (textured && key.format==5))) {
        const bool mesh=textured && key.format==5 && plates::enabled() &&
            Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
            Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER &&
            Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT &&
            cockpitMesh(v,count);
        const bool opaque=mesh && !OpenGL.Blend && Glide.State.DepthBufferWritting;
        const bool pane=mesh && OpenGL.Blend && !Glide.State.DepthBufferWritting &&
                        lighting==key.palette;
        if (displayed) {
            if (pane && extra<2 && displayed->extra[extra][0]==key.width &&
                displayed->extra[extra][1]==key.height) {
                ++extra;
                return Displayed;
            }
            displayed=nullptr;
        }
        if (staging) {
            if (pane && key.width==staging->gw && key.height==staging->gh &&
                glass.fit(staging->glass,v,count) && std::fabs(frame.x-glass.x)<14 &&
                std::fabs(frame.y-glass.y)<9 && available(full[staging-pillars],true)) {
                display(full[staging-pillars]);
                displayed=staging;
                extra=0;
                staging=nullptr;
                ++completed;
                return Displayed;
            }
            if (opaque && lighting==key.palette && ++layers<=16 && scene::begin(false))
                return Staging;
            flush();
            return Original;
        }
        if (opaque) for (unsigned i=0;i<pillarCount;++i) {
            const auto& p=pillars[i];
            if (key.width!=p.w || key.height!=p.h || !frame.fit(p.frame,v,count)) continue;
            full[i].path=p.path;
            if (!available(full[i],true)) continue;
            placement::flush();
            if (!scene::begin(true)) return Original;
            staging=&p;
            layers=1;
            lighting=key.palette;
            ++matched;
            return Staging;
        }
    }
    const bool secondary=courier.phase || (textured && !pending && key.tag==Courier::first);
    if (!secondary && !pending && (!textured || key.tag!=parts[0].tag)) return Original;
    const bool state = textured && plates::enabled() && (secondary || airframe::available()) &&
        Glide.WindowWidth == 640 && Glide.WindowHeight == 480 &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        Glide.State.OriginInformation == GR_ORIGIN_UPPER_LEFT;
    if (secondary) {
        const bool first=courier.phase==Courier::Empty;
        const bool write=Glide.State.DepthBufferWritting!=0;
        const bool blend=OpenGL.Blend!=0;
        if (courier.phase==Courier::Glass) {
            // The final opaque lower plate rides on top of the glass. Only suppress it
            // if the new glass has already been drawn and its position agrees.
            const bool base=state && courier.match(key,v,count,write,blend);
            courier={};
            if (!base) return Original;
            ++postGlass;
            return Displayed;
        }
        Courier next=courier;
        if (!state || !next.match(key,v,count,write,blend)) {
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
            if (!available(cabin)) return Original;
        }
        if (next.phase==Courier::Glass) {
            if (!available(cabin)) {
                flush();
                return Original;
            }
            courier=next;
            display(cabin);
            showingCourier=true;
            if (courier.moving()) ++moving;
            ++completed;
            return Displayed;
        }
        if (!scene::begin(first)) {
            ++unsupported;
            flush();
            return Original;
        }
        courier=next;
        return Staging;
    }
    const Layer section = state ?
        layer(key,v,count,Glide.State.DepthBufferWritting != 0,OpenGL.Blend != 0,&motion) : NoLayer;
    if (!section || section != motion.next(pending)) {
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
        if (!available(front)) return Original;
    }
    if (section == Window) {
        if (!available(front)) {
            flush();
            return Original;
        }
        pending = NoLayer;
        display(front);
        showingKite=true;
        if (motion.moving()) ++moving;
        motion={};
        ++completed;
        return Displayed;
    }
    if (!scene::begin(section == Overhead)) {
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
    courier={};
    displayed=nullptr;
    if (!staging && !pending && !partial) return;
    staging=nullptr;
    scene::restore();
    pending = NoLayer;
    motion={};
    ++restored;
}

void present() {
    displayed=nullptr;
    if (staging) flush();
    showingCourier=showingKite=false;
    courier={};
    if (matched != reported && (matched == 1 || matched % 240 == 0)) {
        GlideMsg("Cabin: matched=%u displayed=%u restored=%u unsupported=%u moving=%u\n",
                 matched,completed,restored,unsupported,moving);
        if (postGlass) GlideMsg("Cabin: Sable console=%u\n",postGlass);
        reported = matched;
    }
}

void release() {
    staging=nullptr;
    displayed=nullptr;
    for (auto& image : full) {
        if (image.texture) glDeleteTextures(1,&image.texture);
        image={};
    }
    for (auto* band : {&front,&cabin}) {
        if (band->texture) glDeleteTextures(1,&band->texture);
        band->texture=0;
        band->tried=false;
    }
    postGlass=0;
    showingCourier=showingKite=false;
    courier={};
    motion={};
    moving=0;
    interruptions=0;
    pending = NoLayer;
    matched = restored = unsupported = completed = reported = 0;
}
} // namespace canopy
