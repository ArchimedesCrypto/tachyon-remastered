// SPDX-License-Identifier: LGPL-2.1-or-later
// The slot and dimensions are fixed by the caller. No size is taken from unvalidated data.
#pragma once
#include <cstdio>
#include <cstring>
#include <vector>
#include "GlOgl.h"
#include <GL/glext.h>
#include "checksum.h"

namespace surface {
struct Map {
    unsigned width, height;
    GLuint texture = 0;
    bool tried = false;
};

inline bool upload(FILE* file, Map& m, unsigned index, const char* magic, GLint wrapS, GLint wrapT) {
    struct Header { char tag[4]; uint32_t slot, w, h, crc; } header;
    static_assert(sizeof(Header)==20,"SKY1 header mismatch");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.tag,magic,4) ||
        header.slot!=index || header.w!=m.width || header.h!=m.height) return false;
    const unsigned size = m.width*m.height*3;
    std::vector<uint8_t> image(size);
    if (std::fread(image.data(),1,size,file)!=size || std::fgetc(file)!=EOF ||
        std::ferror(file) || transport::checksum(image.data(),size)!=header.crc) return false;
    glGenTextures(1,&m.texture);
    if (!m.texture) return false;
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glBindTexture(GL_TEXTURE_2D,m.texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,wrapS);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,wrapT);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_GENERATE_MIPMAP,GL_TRUE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,m.width,m.height,0,GL_RGB,GL_UNSIGNED_BYTE,image.data());
    GLint w=0,h=0,mip=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&w);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&h);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    if (unsigned(mip)==m.width/2) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glPopClientAttrib();
    glPopAttrib();
    return unsigned(w)==m.width && unsigned(h)==m.height;
}

inline GLuint texture(Map& m, const char* group, const char* magic, unsigned index,
                      GLint wrapS=GL_CLAMP_TO_EDGE, GLint wrapT=GL_CLAMP_TO_EDGE) {
    if (!m.tried) {
        m.tried = true;
        char path[40];
        std::snprintf(path,sizeof(path),"Lab%s%u.pack",group,index);
        FILE* input = std::fopen(path,"rb");
        bool ok = false;
        if (input) {
            try { ok = upload(input,m,index,magic,wrapS,wrapT); } catch (...) { ok = false; }
            std::fclose(input);
        }
        if (!ok && m.texture) {
            glDeleteTextures(1,&m.texture);
            m.texture=0;
        }
        GlideMsg("%s: surface=%u %s\n",group,index,ok ? "ready" : "unavailable, using original");
    }
    return m.texture && glIsTexture(m.texture) ? m.texture : 0;
}

inline void release(Map& m) {
    if (m.texture) glDeleteTextures(1,&m.texture);
    m.texture=0;
    m.tried=false;
}
} // namespace surface
