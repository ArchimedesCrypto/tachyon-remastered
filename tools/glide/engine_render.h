// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "engine_bridge.h"
#include "shape.h"
#include <windows.h>
#include <GL/gl.h>

namespace engine_bridge {
struct Instance {
    unsigned viewGen, objectPtr, modelPtr;
    float pos[3], mat[9];
    float cx, cy, focal, nearZ, farZ;
    Asset asset;
};

inline bool valid(const Instance& i) {
    if (!i.objectPtr || !i.modelPtr || !i.asset.list || !(i.nearZ>0 && i.farZ>i.nearZ &&
        i.farZ<=32768 && i.focal>0 && i.focal<65536 && std::abs(i.cx)<640 && std::abs(i.cy)<480))
        return false;
    for (auto p : {i.pos,i.asset.offset}) for (int j=0;j<3;j++)
        if (!(std::abs(p[j])<=32768)) return false;
    for (auto m : {i.mat,i.asset.axes}) {
        for (int j=0;j<9;j++) if (!(std::abs(m[j])<=32768)) return false;
        if (!(std::abs(m[0]*(m[4]*m[8]-m[5]*m[7])+m[1]*(m[5]*m[6]-m[3]*m[8])+
                       m[2]*(m[3]*m[7]-m[4]*m[6]))>0)) return false;
    }
    return true;
}

// Keep the driver's pixel-space projection and depth range. After division
// the third coordinate is exactly Glide's reciprocal W.
inline void draw(const Instance& i) {
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_CULL_FACE);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    glDepthFunc(GL_LEQUAL);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    GLdouble front[]={0,0,-i.nearZ,1}, back[]={0,0,i.farZ,-1};
    glClipPlane(GL_CLIP_PLANE0,front);
    glClipPlane(GL_CLIP_PLANE1,back);
    glEnable(GL_CLIP_PLANE0);
    glEnable(GL_CLIP_PLANE1);
    const float lens[]={i.focal,0,0,0, 0,-i.focal,0,0, i.cx,i.cy,0,1, 0,0,1,0};
    glLoadMatrixf(lens);
    auto transform=[](const float* m,const float* t) {
        const float a[]={m[0],m[1],m[2],0,m[3],m[4],m[5],0,m[6],m[7],m[8],0,t[0],t[1],t[2],1};
        glMultMatrixf(a);
    };
    transform(i.mat,i.pos);
    transform(i.asset.axes,i.asset.offset);
    glCallList(i.asset.list);
    glPopMatrix();
    glPopAttrib();
}

struct Resident {
    GLuint list=0;
    std::vector<GLuint> maps;
    void release() {
        if (list) glDeleteLists(list,1);
        if (!maps.empty()) glDeleteTextures(GLsizei(maps.size()),maps.data());
        list=0;
        maps.clear();
    }
    bool upload(const shape::Model& model) {
        if (model.levels[0].parts.empty()) return false;
        maps.resize(model.maps.size());
        glPushAttrib(GL_TEXTURE_BIT);
        if (!maps.empty()) glGenTextures(GLsizei(maps.size()),maps.data());
        for (size_t j=0;j<maps.size();++j) {
            const auto& map=model.maps[j];
            glBindTexture(GL_TEXTURE_2D,maps[j]);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,map.width,map.height,0,GL_RGBA,
                         GL_UNSIGNED_BYTE,map.rgba.data());
        }
        glPopAttrib();
        list=glGenLists(1);
        if (!list) { release(); return false; }
        glNewList(list,GL_COMPILE);
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
        for (auto& part:model.levels[0].parts) {
            auto& s=part.surface;
            if (s.colorMap) {
                glEnable(GL_TEXTURE_2D);
                glBindTexture(GL_TEXTURE_2D,maps[s.colorMap-1]);
            } else glDisable(GL_TEXTURE_2D);
            if (s.blend) {
                glEnable(GL_BLEND);
                glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
            } else glDisable(GL_BLEND);
            glColor4fv(s.tint);
            glBegin(GL_TRIANGLES);
            for (auto index:part.indices) {
                auto& v=part.vertices[index];
                glTexCoord2fv(v.uv);
                glVertex3fv(v.position);
            }
            glEnd();
        }
        glEndList();
        if (glGetError()!=GL_NO_ERROR) release();
        return list!=0;
    }
};
}
