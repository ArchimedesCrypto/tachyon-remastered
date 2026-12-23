// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "registration.h"

// Only consider a flat translucent group after a successful exterior draw.
// Work in the current camera. No world-space data is retained between calls.
namespace glazing {
using registration::Vec;
using registration::Frame;

struct Range {
    double low=1e9, high=-1e9;
    void add(double t) {
        low=std::fmin(low,t);
        high=std::fmax(high,t);
    }
};

struct Pane {
    Range across, vertical, along, opacity, tone;
    double tint=0;
    unsigned samples=0;

    // A second glass layer would otherwise float ahead of the replacement
    // nose. Retain unrelated glows, bursts, weapon trails and screen fades.
    bool sableWindshield() const {
        return samples==33 && opacity.low>.999 && opacity.high<1.001 &&
               tone.low<.06 && tone.high<.54 && tint<.005 &&
               across.low>-.42 && across.low<-.26 && across.high>.23 && across.high<.39 &&
               vertical.low>-.05 && vertical.low<.24 && vertical.high>.23 && vertical.high<.51 &&
               along.low>2.93 && along.low<3.26 && along.high>3.86 && along.high<4.22 &&
               across.high-across.low>.60 && across.high-across.low<.70 &&
               vertical.high-vertical.low>.19 && vertical.high-vertical.low<.36 &&
               along.high-along.low>.89 && along.high-along.low<1.01;
    }

    bool point(const Frame& f, double x,double y,double q,
               double r,double g,double b,double a) {
        if (!(x>=.875 && x<=639.125 && y>=.875 && y<=479.125 && q>.0001 && q<1 &&
            r>=0 && r<1.001 && g>=0 && g<1.001 && b>=0 && b<1.001 && a>=0 && a<1.001))
            return false;
        const double d=1./(q*f.view.units);
        const Vec v=Vec{(x-f.view.x)*d/registration::focal,(f.view.y-y)*d/registration::focal,-d}-
                    f.origin;
        auto projection=[&](Vec axis) { return v.x*axis.x+v.y*axis.y+v.z*axis.z; };
        across.add(projection(f.across));
        vertical.add(projection(f.up));
        along.add(projection(f.forward));
        opacity.add(a);
        tone.add(g);
        tint=std::fmax(tint,std::fmax(std::fabs(r-g),std::fabs(b-g)));
        ++samples;
        return true;
    }
};
}
