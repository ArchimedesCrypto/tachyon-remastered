// SPDX-License-Identifier: LGPL-2.1-or-later
// The active graphics driver holds only the recognized opaque layers
// until the matching forward window is submitted. No game pixels leave the GPU.
#include <cstdio>
#include <cstring>
#include <vector>
#include "canopy.h"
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
GLuint image = 0;
Layer pending = NoLayer;
Motion motion;
bool tried = false;
unsigned matched = 0, restored = 0, unsupported = 0, completed = 0;
unsigned moving = 0;
unsigned interruptions = 0;
unsigned reported = 0;

bool load(FILE* file) {
    struct Header {
        char magic[4];
        uint32_t x,y,upper,lower,crc;
    } header;
    static_assert(sizeof(Header)==24, "CAB1 header size");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.magic,"CAB1",4) ||
        header.x != width || header.y != height || header.upper != above || header.lower != below)
        return false;
    std::vector<uint8_t> rgba(bytes);
    if (std::fread(rgba.data(),1,bytes,file)!=bytes || std::fgetc(file) != EOF ||
        std::ferror(file) || transport::checksum(rgba.data(),bytes) != header.crc) return false;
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
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,width,rows,0,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
    GLint x=0, y=0, mip=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&x);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&y);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    if (mip == width/2) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glPopClientAttrib();
    glPopAttrib();
    return x == width && y == rows;
}

bool available() {
    if (tried) return image != 0 && glIsTexture(image);
    tried = true;
    bool ok = false;
    FILE* file = std::fopen("LabCabin.pack","rb");
    if (file) {
        try { ok = load(file); } catch (...) { ok = false; }
        std::fclose(file);
    }
    if (!ok && image) {
        glDeleteTextures(1,&image);
        image = 0;
    }
    GlideMsg("Cabin: %s\n",ok ? "forward bands ready" : "original, no valid CAB1 image");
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

void display() {
    glPushAttrib(GL_ALL_ATTRIB_BITS);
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
    glBindTexture(GL_TEXTURE_2D,image);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4f(.5f,.5f,.5f,1);
    glBegin(GL_QUADS);
    const Motion shift=motion.moving() ? motion : Motion{};
    band(true,shift.x,shift.y,.2*shift.roll);
    band(false,shift.consoleX(),shift.consoleY(),.157*shift.roll);
    glEnd();
    glPopAttrib();
}
} // namespace

Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured) {
    if (!pending && (!textured || key.tag != parts[0].tag)) return Original;
    const bool state = textured && plates::enabled() && airframe::available() &&
        Glide.WindowWidth == 640 && Glide.WindowHeight == 480 &&
        Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        Glide.State.OriginInformation == GR_ORIGIN_UPPER_LEFT;
    const Layer section = state ?
        layer(key,v,count,Glide.State.DepthBufferWritting != 0,OpenGL.Blend != 0,&motion) : NoLayer;
    if (!section || section != motion.next(pending)) {
        if (pending && interruptions<24 &&
            GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
            ++interruptions;
            GlideMsg("Cabin interruption: after=%u expected=%u tag=%016llx count=%ld "
                     "movement=%.2f,%.2f lower=%d partial=%d\n",
                     unsigned(pending),unsigned(motion.next(pending)),key.tag,count,
                     motion.x,motion.y,int(motion.extended),int(motion.partial));
        }
        flush();
        return Original;
    }
    if (section == Overhead) {
        placement::flush();
        ++matched;
        if (!available()) return Original;
    }
    if (section == Window) {
        if (!available()) {
            flush();
            return Original;
        }
        pending = NoLayer;
        display();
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
    if (pending) scene::end();
}

void flush() {
    if (!pending) return;
    scene::restore();
    pending = NoLayer;
    motion={};
    ++restored;
}

void present() {
    if (matched != reported && (matched == 1 || matched % 240 == 0)) {
        GlideMsg("Cabin: matched=%u displayed=%u restored=%u unsupported=%u moving=%u\n",
                 matched,completed,restored,unsupported,moving);
        reported = matched;
    }
}

void release() {
    if (image) glDeleteTextures(1,&image);
    image = 0;
    tried = false;
    motion={};
    moving=0;
    interruptions=0;
    pending = NoLayer;
    matched = restored = unsupported = completed = reported = 0;
}
} // namespace canopy
