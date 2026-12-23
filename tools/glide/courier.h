// SPDX-License-Identifier: LGPL-2.1-or-later
// Forward camera only. The inboard bezel can disappear above the top clip plane.
#pragma once
#include "canopy.h"

namespace canopy {
struct Courier {
    static constexpr unsigned palette=0xa18b0eb8, salvage=0x48d4bd97, independence=0xf06715d7;
    // Each sector tints all panels together. Reject mixed lighting within
    // one cabin, then forget the sector at the end of the current frame.
    unsigned lighting=0;
    bool compatible(unsigned sample) const {
        return lighting ? sample==lighting : (sample==palette || sample==salvage || sample==independence);
    }
    static constexpr uint64_t first=0x7a274029181759d9ULL;
    enum Phase { Empty, Shelf, Frame, Spar, Lip, Glass, Base };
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

    bool accept(const materials::Key& k, long n, bool write, bool blend, Extent e) {
        if (!compatible(k.palette) || k.format!=5 || write==blend) return false;
        const auto near=[](double v, double ref, double limit=.14) {
            return std::fabs(v-ref)<limit;
        };
        const bool full=near(e.l,1) && near(e.t,1) && near(e.r,639);
        switch (phase) {
        case Empty:
            if (k.tag!=first || blend || k.width!=64 || k.height!=64 ||
                n!=27 || !near(e.b,479)) return false;
            x=(e.l+e.r)*.5-321.9;
            y=e.t-371.2;
            // Horizontal span and vertical travel covary under pitch.
            if (std::fabs(x)>7.1 || std::fabs(y)>5.95 ||
                !near((e.r-e.l)*.5-256.,-1.75*y,.68)) return false;
            lighting=k.palette;
            phase=Shelf;
            return true;
        case Shelf:
            if (k.tag!=0x1e27f185a142e0c0ULL || blend || k.width!=32 || k.height!=32 ||
                (n!=42 && n!=45 && n!=46) || !full) return false;
            edge=e.b-453.7;
            if (!near(edge,frameBottom(),.48)) return false;
            phase=Frame;
            return true;
        case Frame:
            if (k.tag!=0x89d3b9aa64951a51ULL || blend || k.width!=64 || k.height!=32 ||
                n<42 || n>44 || !full || !near(e.b,479)) return false;
            phase=Spar;
            return true;
        case Spar:
            if (k.tag==0xb812df04b351e2c7ULL) {
                if (blend || k.width!=64 || k.height!=64 || (n!=3 && n!=9) ||
                    !near(e.t,1) || !(e.l>165 && e.l<346 && e.r>255 && e.r<448 && e.r>e.l) ||
                    !near(e.b,2.8+1.44*y,1.04)) return false;
                phase=Lip;
                return true;
            }
            if (y>-1.) return false;
            // Only the upper lip is allowed to be wholly outside the viewport.
            break;
        case Lip:
            break;
        case Glass:
            if (k.tag!=0x603610d7db382b87ULL || blend || k.width!=64 || k.height!=128 ||
                n!=12 || !near(e.b,479) || !near(e.l,257.2+.93*x,.67) ||
                !near(e.r,381.4+.93*x,.67) || !near(e.t,369.6+.97*y,.54)) return false;
            phase=Base;
            return true;
        default:
            return false;
        }
        if (k.tag!=0xc6e6683b63ddb32eULL || !blend || k.width!=64 || k.height!=64 ||
            n<25 || n>28 || !full || !near(e.b,440.6+edge,1.74) ||
            !near(e.b,440.6+glassBottom(),.48)) return false;
        phase=Glass;
        return true;
    }

    template<class Triangle>
    bool match(const materials::Key& k,const Triangle* triangles,long count,bool write,bool blend) {
        Extent e;
        return compatible(k.palette) && e.measure(triangles,count) && accept(k,count,write,blend,e);
    }
};
}
