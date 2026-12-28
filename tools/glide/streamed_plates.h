// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include "GlOgl.h"
#include "GLRender.h"
#include "instruments.h"
#include "station.h"
#include "checksum.h"

namespace streamed_plates {
struct Header { char magic[4]; uint32_t count, crc; };
static_assert(sizeof(Header)==12, "PRT1/ICN1/ENC1 header");
struct Location { long offset; uint32_t crc; unsigned width, height; };
struct Texture { unsigned slot; GLuint name; };

// Dimensions come only from the compiled tables. Even a full index of
// 512-square plates fits in a signed x86 file offset.
template<class Record, unsigned slots, unsigned capacity>
struct Cache {
    bool tried;
    FILE* file;
    Location locations[slots + 1];
    Texture recent[capacity]; // Most recently drawn first.

    bool readTable(FILE* input, const char* magic) {
        Header h;
        Record table[slots];
        if (fread(&h,sizeof(h),1,input)!=1 || memcmp(h.magic,magic,4) ||
            !h.count || h.count>slots ||
            fread(table,sizeof(Record),h.count,input)!=h.count ||
            transport::checksum(reinterpret_cast<const uint8_t*>(table),h.count*sizeof(Record))!=h.crc)
            return false;
        long offset = sizeof(h) + h.count*sizeof(Record);
        for (unsigned i=0; i<h.count; ++i) {
            const auto& r = table[i];
            if (!r.slot || r.slot>slots || (i && table[i-1].slot>=r.slot)) return false;
            unsigned width, height;
            if (!r.dimensions(width,height)) return false;
            locations[r.slot] = {offset,r.crc,width,height};
            offset += width*height*4;
        }
        return !fseek(input,0,SEEK_END) && ftell(input)==offset;
    }

    GLuint load(unsigned slot) {
        auto& loc = locations[slot];
        if (!file || !loc.offset) return 0;
        const unsigned bytes = loc.width*loc.height*4;
        std::unique_ptr<uint8_t[]> pixels(new(std::nothrow) uint8_t[bytes]);
        if (!pixels) return 0;
        if (fseek(file,loc.offset,SEEK_SET) || fread(pixels.get(),bytes,1,file)!=1 ||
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
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,loc.width,loc.height,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels.get());
        glPopClientAttrib();
        GLint width=0, height=0;
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&height);
        if (width==GLint(loc.width) && height==GLint(loc.height)) return name;
        glDeleteTextures(1,&name);
        return 0;
    }

    GLuint texture(unsigned slot) {
        auto& items = recent;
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

    void open(const char* path, const char* magic) {
        if (!tried) {
            tried = true;
            FILE* input = fopen(path,"rb");
            if (input && readTable(input,magic)) file = input;
            else if (input) fclose(input);
        }
    }

    // Call inside station::Draw to restore bindings even when the upload fails.
    bool bind(unsigned slot, const char* path, const char* magic) {
        open(path,magic);
        if (!file || !locations[slot].offset) return false;
        const GLuint name = texture(slot);
        if (!name) return false;
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D,name);
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_REPLACE);
        return true;
    }

    bool draw(unsigned slot, const instruments::Rect& box, const char* path, const char* magic,
              float bottomUV=1.f) {
        station::Draw state;
        if (!bind(slot,path,magic)) return false;
        glBegin(GL_QUADS);
        glTexCoord2f(0,0); glVertex2i(box.left,box.top);
        glTexCoord2f(1,0); glVertex2i(box.right(),box.top);
        glTexCoord2f(1,bottomUV); glVertex2i(box.right(),box.bottom());
        glTexCoord2f(0,bottomUV); glVertex2i(box.left,box.bottom());
        glEnd();
        return true;
    }

    void release() {
        for (auto& item : recent)
            if (item.name) glDeleteTextures(1,&item.name);
        if (file) fclose(file);
        *this = {};
    }
};
} // namespace streamed_plates
