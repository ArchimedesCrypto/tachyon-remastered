// SPDX-License-Identifier: LGPL-2.1-or-later
// Soft overhead light for the hangar. Generate the mask once per loaded
// studio mesh, using only the artist's own opaque geometry in SHP1 space.
#pragma once
#include "shape.h"

namespace contact {
constexpr int side=320;
constexpr int pixels=side*side;
constexpr double span=25.6;
struct Point { double x,y; };
inline Point floorPoint(const shape::Vertex& vertex) {
    return {side*(.5+vertex.position[0]/span),side*(.5+vertex.position[2]/span)};
}
inline double line(Point p,Point a,Point b) {
    return (p.x-a.x)*(b.y-a.y)-(p.y-a.y)*(b.x-a.x);
}
inline int lower(double a,double b,double c) {
    return int(std::floor(a<b ? (a<c?a:c) : (b<c?b:c)));
}
using Mask=std::vector<float>;

// A bounded box filter in both directions. Use black outside the map, so
// a bad extent can't cause wrapping onto the opposite edge of the deck.
inline void soften(Mask& src,Mask& tmp,int radius) {
    for (int pass=0;pass<2;++pass) {
        const Mask& in=pass ? tmp : src;
        Mask& out=pass ? src : tmp;
        for (int y=0;y<side;++y) {
            float sum=0;
            for (int x=-radius;x<side;++x) {
                if (x+radius<side) sum+=in[y*side+x+radius];
                if (x-radius>0) sum-=in[y*side+x-radius-1];
                if (x>=0) out[x*side+y]=sum/(2*radius+1);
            }
        }
    }
}

inline uint8_t quantize(float v) {
    return v<=0 ? 0 : v>=1 ? 255 : uint8_t(v*255+.5f);
}
inline bool stamp(const shape::Level& mesh,shape::Map& map) {
    // Limit setup even for a model with thousands of screen-sized faces.
    int remaining=16*1024*1024;
    Mask field(pixels),scratch(pixels);
    bool any=false;
    for (const auto& part : mesh.parts) {
        if (part.surface.blend) continue;
        if (part.indices.size()%3) return false;
        for (size_t i=0;i<part.indices.size();i+=3) {
            Point p[3];
            for (int j=0;j<3;++j) {
                uint32_t index=part.indices[i+j];
                if (index>=part.vertices.size()) return false;
                p[j]=floorPoint(part.vertices[index]);
                if (!(p[j].x>=12 && p[j].y>=12 && p[j].x<side-12 && p[j].y<side-12)) return false;
            }
            Point a=p[0],b=p[1],c=p[2];
            double area=line(c,a,b);
            if (std::fabs(area)<1.e-6) continue;
            int x0=lower(a.x,b.x,c.x),x1=-lower(-a.x,-b.x,-c.x);
            int y0=lower(a.y,b.y,c.y),y1=-lower(-a.y,-b.y,-c.y);
            remaining-=(x1-x0)*(y1-y0);
            if (remaining<0) return false;
            if (area<0) std::swap(a,b);
            for (int y=y0;y<y1;++y) for (int x=x0;x<x1;++x) {
                Point v{x+.5,y+.5};
                if (line(v,a,b)>=0 && line(v,b,c)>=0 && line(v,c,a)>=0) {
                    field[y*side+x]=1;
                    any=true;
                }
            }
        }
    }
    if (!any) return false;
    shape::Map next={side,side,{}};
    next.rgba.resize(pixels*4);
    soften(field,scratch,3);
    soften(field,scratch,3);
    for (int i=0;i<pixels;++i) next.rgba[i*4]=quantize(field[i]);
    soften(field,scratch,9);
    soften(field,scratch,9);
    for (int i=0;i<pixels;++i) {
        next.rgba[i*4+1]=quantize(field[i]);
        next.rgba[i*4+3]=255;
    }
    map=std::move(next);
    return true;
}
} // namespace contact
