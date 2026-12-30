// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "layout.h"
#include <algorithm>
#include <cmath>

namespace target_mfd {
constexpr double centerX=49.5, centerY=406.5, radius=.94*69/2, distance=20;

inline double lens(double d,double r) {
    if (!(r>0)) return 0;
    d=(std::max)(d,r*1.001);
    return radius*std::sqrt(d*d-r*r)/r;
}

// Inner brackets, excluding range and shield readouts.
inline void clip() {
    const auto r=presentation::active.clip(7,369,92,444,presentation::Origin::UpperLeft).viewport;
    GLint x=r.x,y=r.y,right=x+r.width,top=y+r.height;
    if (glIsEnabled(GL_SCISSOR_TEST)) {
        GLint prior[4];
        glGetIntegerv(GL_SCISSOR_BOX,prior);
        x=(std::max)(x,prior[0]);
        y=(std::max)(y,prior[1]);
        right=(std::min)(right,prior[0]+prior[2]);
        top=(std::min)(top,prior[1]+prior[3]);
    }
    glEnable(GL_SCISSOR_TEST);
    glScissor(x,y,(std::max)(0,right-x),(std::max)(0,top-y));
}

struct Scope {
    unsigned target,descriptor;
    int inset[4];
    bool decided,accepted,flushed,linked;
    unsigned ok,fallback,rejected;
    unsigned children[512],count;

    void begin(unsigned hud,unsigned object) {
        count=0;
        target=object;
        descriptor=object+0x18;
        decided=accepted=flushed=linked=false;
        __try {
            for (int j=0;j<4;++j) inset[j]=reinterpret_cast<const int*>(hud+0x6ac)[j];
            if (inset[2]<=inset[0] || inset[3]<=inset[1]) target=0;
        } __except(EXCEPTION_EXECUTE_HANDLER) { target=0; }
    }

    bool dispatch(unsigned ret,unsigned desc) {
        if (!target || flushed || !desc) return false;
        if (ret==0x411ef8) {
            for (unsigned j=0;linked && j<count;++j) if (children[j]==desc) return true;
            return false;
        }
        if (desc!=descriptor || (ret!=0x42ae03 && ret!=0x40bf9c && ret!=0x411e44)) return false;
        linked=ret==0x411e44;
        return true;
    }
};

// Transform the near packet's box into calibrated model space once, before
// applying the camera rotation. A multipart packet contains the entire OCF.
template<class Instance> bool fit(Instance& i) {
    auto& a=i.asset;
    if (!a.mesh || !a.mesh->levels[0].count) return false;
    double half[3],mid[3];
    for (int k=0;k<3;++k) {
        half[k]=(a.mesh->high[k]-a.mesh->low[k])*.5;
        mid[k]=(a.mesh->high[k]+a.mesh->low[k])*.5;
    }
    double squared=0;
    for (int corner=0;corner<8;++corner) {
        double sum=0;
        for (int k=0;k<3;++k) {
            double v=0;
            for (int j=0;j<3;++j) v+=a.axes[3*j+k]*half[j]*((corner&(1<<j)) ? 1 : -1);
            sum+=v*v;
        }
        squared=(std::max)(squared,sum);
    }
    const double r=std::sqrt(squared);
    if (!(r>0 && std::isfinite(r))) return false;

    // Discard engine magnification, keeping the signed camera basis.
    // The calibrated center includes the asset translation, which cancels
    // when placing that center on the optical axis.
    for (int k=0;k<3;++k) {
        float* column=i.mat+3*k;
        const double length=std::sqrt(column[0]*column[0]+column[1]*column[1]+column[2]*column[2]);
        if (!(length>0)) return false;
        for (int j=0;j<3;++j) column[j]=float(column[j]/length);
        for (int j=0;j<k;++j) {
            const float* prior=i.mat+3*j;
            if (std::abs(prior[0]*column[0]+prior[1]*column[1]+prior[2]*column[2])>.002f) return false;
        }
        a.offset[k]=0;
        for (int j=0;j<3;++j) {
            a.axes[3*j+k]=float(a.axes[3*j+k]/r);
            a.offset[k]-=float(a.axes[3*j+k]*mid[j]);
        }
    }
    i.pos[0]=i.pos[1]=0;
    i.pos[2]=float(distance);
    i.nearZ=1;
    i.farZ=float(distance+2);
    i.cx=float(centerX);
    i.cy=float(centerY);
    i.focal=float(lens(distance*r,r));
    return valid(i);
}

template<class Instance> void render(const Instance& i) {
    glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT|GL_DEPTH_BUFFER_BIT);
    clip();
    const auto area=presentation::active.safe();
    glViewport(area.x,area.y,area.width,area.height);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    glDepthMask(GL_TRUE);
    glClearDepth(1);
    glClear(GL_DEPTH_BUFFER_BIT);
    draw(i,true);
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glPopAttrib();
}
}
