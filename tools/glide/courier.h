// SPDX-License-Identifier: LGPL-2.1-or-later
// Forward camera only. The inboard bezel can disappear above the top clip plane.
#pragma once
#include "canopy.h"

namespace canopy {
struct Courier {
    static constexpr unsigned palette=0xa18b0eb8, salvage=0x48d4bd97, independence=0xf06715d7;
    // Calibrated sector fit. Runtime matching also handles flash-lit panels.
    unsigned lighting=0;
    bool compatible(unsigned sample) const {
        return lighting ? sample==lighting : (sample==palette || sample==salvage || sample==independence);
    }
    static constexpr uint64_t first=0x7a274029181759d9ULL;
    enum Phase { Empty, Shelf, Frame, Spar, Lip, Glass, Base };
    static Phase material(const materials::Key& k,bool blend) {
        if (k.format!=5) return Empty;
        if (blend) return k.tag==0xc6e6683b63ddb32eULL && k.width==64 && k.height==64 ? Glass : Empty;
        if (k.tag==0x1e27f185a142e0c0ULL && k.width==32 && k.height==32) return Frame;
        if (k.width!=64) return Empty;
        if (k.tag==first && k.height==64) return Shelf;
        if (k.tag==0x89d3b9aa64951a51ULL && k.height==32) return Spar;
        if (k.tag==0xb812df04b351e2c7ULL && k.height==64) return Lip;
        if (k.tag==0x603610d7db382b87ULL && k.height==128) return Base;
        return Empty;
    }
    Phase phase=Empty;
    double x=0,y=0,edge=0;
    // The envelope follows the lower of two corners. They cross at different
    // offsets on the frame and glazing. A single slope loses the port corner.
    double frameBottom() const {
        return 1.24*y+std::fmax(.53*x-.03,-.52*x-1.72);
    }
    double glassBottom() const {
        return 1.17*y+std::fmax(.47*x-.05,-.44*x-2.55);
    }
    bool moving() const { return std::fabs(x)>.17 || std::fabs(y)>.17; }

    bool accept(const materials::Key& k,long n,bool write,bool blend,Extent e,bool movingView=false) {
        // A flash can tint a single draw. During forward registration the
        // exact texture, dimensions, depth pass and order identify the part.
        if (write==blend || (!movingView && !compatible(k.palette))) return false;
        const auto near=[](double v,double ref,double limit=.14) {
            return std::fabs(v-ref)<limit;
        };
        const bool full=movingView ? e.l<=36 && e.t<=36 && e.r>=604 :
                                     near(e.l,1) && near(e.t,1) && near(e.r,639);
        const Phase part=material(k,blend);
        switch (phase) {
        case Empty: {
            if (part!=Shelf) return false;
            const double dx=(e.l+e.r)*.5-321.9, dy=e.t-371.2;
            if (movingView) {
                if (n>40 || e.b<445 || e.r-e.l<390 || e.r-e.l>630 ||
                    std::fabs(dx)>44 || std::fabs(dy)>28) return false;
            } else if (n!=27 || !near(e.b,479) || std::fabs(dx)>7.1 || std::fabs(dy)>5.95 ||
                       !near((e.r-e.l)*.5-256.,-1.75*dy,.68)) return false;
            x=dx;
            y=dy;
            lighting=k.palette;
            break;
        }
        case Shelf:
            if (part!=Frame || !full) return false;
            if (movingView ? e.b<395 : ((n!=42 && n!=45 && n!=46) ||
                !near(e.b-453.7,frameBottom(),.48))) return false;
            edge=e.b-453.7;
            break;
        case Frame:
            if (part!=Spar || !full ||
                (movingView ? e.b<440 : (n<42 || n>44 || !near(e.b,479)))) return false;
            break;
        case Spar:
            if (part==Lip) {
                if (movingView) {
                    if (e.b>=60 || e.l<110 || e.r>510) return false;
                } else if ((n!=3 && n!=9) || !near(e.t,1) ||
                           !(e.l>165 && e.l<346 && e.r>255 && e.r<448 && e.r>e.l) ||
                           !near(e.b,2.8+1.44*y,1.04)) return false;
                break;
            }
            // Banking can hide the entire lip even at positive pitch.
            if (!movingView && y>-1.) return false;
            [[fallthrough]];
        case Lip:
            if (part!=Glass || !full) return false;
            if (movingView ? e.b<380 : (n<25 || n>28 || !near(e.b,440.6+edge,1.74) ||
                !near(e.b,440.6+glassBottom(),.48))) return false;
            break;
        case Glass:
            if (part!=Base || (movingView ? e.b<440 : (n!=12 || !near(e.b,479))) ||
                !near(e.l,257.2+.93*x,movingView ? 24 : .67) ||
                !near(e.r,381.4+.93*x,movingView ? 24 : .67) ||
                !near(e.t,369.6+.97*y,movingView ? 24 : .54)) return false;
            break;
        default: return false;
        }
        phase=part;
        return true;
    }

    template<class Triangle>
    bool match(const materials::Key& k,const Triangle* triangles,long count,bool write,bool blend) {
        Extent e;
        return e.measure(triangles,count) && accept(k,count,write,blend,e,true);
    }
};
}
