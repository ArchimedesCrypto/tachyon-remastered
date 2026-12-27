// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include "GlOgl.h"
#include "GLRender.h"
#include "comm_portraits.h"
#include "portrait_keys.h"
#include "instruments.h"
#include "station.h"
#include "checksum.h"

namespace comm_portraits {
namespace {
constexpr unsigned side = 512, bytes = side * side * 4, capacity = 6;
struct Header { char magic[4]; uint32_t count, crc; };
struct Record { uint32_t slot, crc; };
static_assert(sizeof(Header)==12 && sizeof(Record)==8, "PRT1 layout");
struct Location { long offset; uint32_t crc; };
struct Texture { unsigned slot; GLuint name; };

struct Cache {
    bool tried;
    FILE* file;
    Location locations[portrait_keys::slots + 1];
    Texture recent[capacity]; // Most recently drawn first.
} cache = {};

bool readTable(FILE* file) {
    Header h;
    Record table[portrait_keys::slots];
    if (fread(&h,sizeof(h),1,file)!=1 || memcmp(h.magic,"PRT1",4) ||
        !h.count || h.count>portrait_keys::slots ||
        fread(table,sizeof(Record),h.count,file)!=h.count ||
        transport::checksum(reinterpret_cast<const uint8_t*>(table),h.count*sizeof(Record))!=h.crc)
        return false;
    const long start = sizeof(h) + h.count*sizeof(Record);
    if (fseek(file,0,SEEK_END) || ftell(file)!=long(start+h.count*bytes)) return false;
    for (unsigned i=0; i<h.count; ++i) {
        const auto& r = table[i];
        if (!r.slot || r.slot>portrait_keys::slots || (i && table[i-1].slot>=r.slot)) return false;
        cache.locations[r.slot] = {long(start+i*bytes),r.crc};
    }
    return true;
}

GLuint load(unsigned slot) {
    if (!cache.tried) {
        cache.tried = true;
        FILE* file = fopen("LabPortraits.pack","rb");
        if (file && readTable(file)) cache.file = file;
        else if (file) fclose(file);
    }
    auto& loc = cache.locations[slot];
    if (!cache.file || !loc.offset) return 0;
    std::unique_ptr<uint8_t[]> pixels(new(std::nothrow) uint8_t[bytes]);
    if (!pixels) return 0;
    if (fseek(cache.file,loc.offset,SEEK_SET) || fread(pixels.get(),bytes,1,cache.file)!=1 ||
        transport::checksum(pixels.get(),bytes)!=loc.crc) {
        loc.offset = 0; // Leave every other slot usable.
        return 0;
    }

    GLuint name = 0;
    glGenTextures(1,&name);
    if (!name) return 0;
    glBindTexture(GL_TEXTURE_2D,name);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,side,side,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels.get());
    glPopClientAttrib();
    GLint width=0, height=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&height);
    if (width==side && height==side) return name;
    glDeleteTextures(1,&name);
    return 0;
}

GLuint texture(unsigned slot) {
    auto& items = cache.recent;
    unsigned i = 0;
    while (i<capacity && items[i].slot!=slot) ++i;
    const GLuint name = i<capacity ? items[i].name : load(slot);
    if (!name) return 0;
    if (i==capacity) {
        --i;
        if (items[i].name) glDeleteTextures(1,&items[i].name);
    }
    for (; i; --i) items[i] = items[i-1];
    items[0] = {slot,name};
    return name;
}
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count) {
    if (key.width!=128 || key.height!=128 || key.format!=11 || key.palette ||
        count!=2 || !plates::enabled()) return false;
    for (const auto& entry : portrait_keys::keys) {
        if (entry.tag!=key.tag) continue;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        // Preserve the game's projection, viewport and scissor. Draw also guards
        // texture binding on first upload and on every fallback path.
        station::Draw state;
        const GLuint name = texture(entry.slot);
        if (!name) return false;
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D,name);
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_REPLACE);
        glBegin(GL_QUADS);
        glTexCoord2f(0,0); glVertex2i(box.left,box.top);
        glTexCoord2f(1,0); glVertex2i(box.right(),box.top);
        glTexCoord2f(1,1); glVertex2i(box.right(),box.bottom());
        glTexCoord2f(0,1); glVertex2i(box.left,box.bottom());
        glEnd();
        return true;
    }
    return false;
}

void release() {
    for (auto& item : cache.recent)
        if (item.name) glDeleteTextures(1,&item.name);
    if (cache.file) fclose(cache.file);
    cache = {};
}
}
