// SPDX-License-Identifier: LGPL-2.1-or-later
// Synthetic forward-view draws, built only from the bounds published in the renderer.
// The includer supplies the OpenGLide structures and state before this file.
#pragma once
#include <cassert>
#include <vector>
#include "canopy.h"
#include "courier.h"
#include "pillars.h"

namespace flight {
using Mesh=std::vector<TVertexStruct>;

inline TVertexStruct triangle(double ax,double ay,double bx,double by,double cx,double cy,double z) {
    TVertexStruct t{};
    t.ax=float(ax); t.ay=float(ay); t.az=float(z);
    t.bx=float(bx); t.by=float(by); t.bz=float(z);
    t.cx=float(cx); t.cy=float(cy); t.cz=float(z);
    return t;
}
inline void quad(Mesh& mesh,double l,double t,double r,double b,double z=0) {
    mesh.push_back(triangle(l,t,r,t,l,b,z));
    mesh.push_back(triangle(l,b,r,t,r,b,z));
}

inline canopy::Result layer(uint64_t tag,unsigned palette,unsigned w,unsigned h,long count,
                            double l,double t,double r,double b,bool blend,double z=1) {
    OpenGL.Texture=true;
    OpenGL.Blend=blend;
    Glide.State.DepthBufferWritting=!blend;
    const Mesh mesh(count,triangle(l,t,r,t,l,b,z));
    const auto result=canopy::submit({tag,palette,w,h,5},mesh.data(),count,true);
    canopy::end();
    return result;
}

// Return the outcome of the pane which completes each cockpit.
inline canopy::Result orion(double z=1) {
    canopy::Result last=canopy::Original;
    for (int i : {0,1,2,3}) {
        const auto& p=canopy::parts[i];
        last=layer(p.tag,0x4d118319,p.width,p.height,p.triangles,p.left,p.top,p.right,p.bottom,i==3,z);
        if (i<3 && last!=canopy::Staging) return last;
    }
    return last;
}
inline canopy::Result mako(double z=1) {
    struct Draw { uint64_t tag; unsigned w,h; long n; double l,t,r,b; bool blend; };
    constexpr Draw draws[]={
        {canopy::Courier::first,64,64,27,65.9,371.2,577.9,479,false},
        {0x1e27f185a142e0c0ULL,32,32,42,1,1,639,453.67,false},
        {0x89d3b9aa64951a51ULL,64,32,42,1,1,639,479,false},
        {0xb812df04b351e2c7ULL,64,64,3,200,1,440,2.8,false},
        {0xc6e6683b63ddb32eULL,64,64,25,1,1,639,440.56,true}
    };
    canopy::Result last=canopy::Original;
    for (const auto& d : draws) {
        last=layer(d.tag,canopy::Courier::palette,d.w,d.h,d.n,d.l,d.t,d.r,d.b,d.blend,z);
        if (!d.blend && last!=canopy::Staging) return last;
    }
    return last;
}
inline canopy::Result pillared(const canopy::Pillar& p) {
    auto draw=[&](unsigned w,unsigned h,canopy::Pair a,bool blend) {
        OpenGL.Texture=true;
        OpenGL.Blend=blend;
        Glide.State.DepthBufferWritting=!blend;
        const auto t=triangle(a.left,a.top,a.right,a.bottom,320,240,1);
        const auto* m=canopy::surface(unsigned(&p-canopy::pillars)+2,blend ? canopy::Glazing : canopy::Frame);
        const auto result=canopy::submit({m->tag,7,w,h,5},&t,1,true);
        canopy::end();
        return result;
    };
    const auto first=draw(p.w,p.h,p.frame,false);
    return first==canopy::Staging ? draw(p.gw,p.gh,p.glass,true) : first;
}

// One flat, untextured quad ends the frame. Its measured bounds stop at 639 by 479.
inline canopy::Result finish(float level,double right=639) {
    static TColorStruct colors[2];
    for (auto& c : colors)
        for (float* p : {&c.ar,&c.br,&c.cr}) { p[0]=p[1]=p[2]=level; p[3]=1; }
    OGLRender.TColor=colors;
    OpenGL.Texture=false;
    OpenGL.Blend=true;
    Glide.State.DepthBufferWritting=false;
    Mesh mesh;
    quad(mesh,0,0,right,479);
    return canopy::submit({},mesh.data(),2,false);
}
}

// The original single-triangle sway fixture uses symbolic material IDs
// 7/8. Translate them here so production never accepts a placeholder tag.
namespace canopy {
inline Result submit(materials::Key k,const TVertexStruct* v,int n,bool textured) {
    static unsigned ship=0;
    if (n==1 && v && (k.tag==7 || k.tag==8)) {
        if (k.tag==7) {
            for (unsigned i=0;i<pillarCount;++i) {
                const auto& p=pillars[i];
                Drift pose;
                if (p.w==k.width && p.h==k.height && pose.fit(p.frame,v,n,true)) {
                    ship=i+2;
                    break;
                }
            }
        }
        if (ship) k.tag=surface(ship,k.tag==7 ? Frame : Glazing)->tag;
    }
    return submit(k,v,long(n),textured);
}
}
