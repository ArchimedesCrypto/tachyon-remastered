// SPDX-License-Identifier: LGPL-2.1-or-later
// The close Mako flyby leaves only a small part of the stern onscreen.
// Resolve it against the light passes in this draw, never a cached pose.
#pragma once
#include "tunnelview.h"

namespace sablepass {
using namespace registration;
using tunnelview::center;
using tunnelview::power;

inline drive::Pass identify(const materials::Key& k,long n) {
    if (k.palette!=sable::passage || k.format!=5 || k.width!=32 || k.height!=32)
        return drive::None;
    if (k.tag==0x54a4f32953fa5df2ULL && n>=4 && n<=18) return drive::Halo;
    if (k.tag==0xe79f86553aef16c8ULL && n>=12 && n<=21) return drive::Jet;
    return drive::None;
}

inline bool eligible(const Candidate& c,unsigned mask,bool wall) {
    const auto& e=c.envelope;
    if (!wall || c.palette!=sable::passage || c.backgroundQ || c.foregroundQ ||
        !e.edge || e.invalid || e.x1<638.875 || e.x0<336 || e.x0>636 ||
        e.y0<160 || e.y0>249 || e.y1<232 || e.y1>419.125 ||
        !(e.q0>1./34 && e.q1<1./7.1 && e.q1>1./26 && e.q0<e.q1) ||
        c.post.batches!=1 || c.post.invalid || c.post.points<3 ||
        c.drive.invalid || c.drive.batches>1 || c.post.points>48) return false;
    unsigned batches=0;
    for (unsigned k=mask;k;k&=k-1) ++batches;
    if (c.batches!=batches) return false;
    switch (mask) {
    case 0x77ff: case 0x37ff: case 0x36fe: case 0x367e: case 0x267a:
    case 0x2672: case 0x2462: case 0x442:
        return e.x0<554 && e.points>=66 && e.points<=1125 &&
            c.post.points>=15 && c.drive.complete() && c.drive.points>=12;
    case 0xc42:
        return e.points>=30 && e.points<=84 && c.drive.points>=3 && c.post.edge &&
               e.x0>531 && e.x0<591 && e.q0>1./11;
    case 0x40:
        return !c.drive.points && e.points==c.post.points && c.post.edge &&
               e.points>=6 && e.points<=24 && e.x0>572 && e.y1<298 && e.q0>1./11;
    case 0x242:
        return !c.drive.points && c.post.edge && e.points>=24 && e.points<=72 &&
               e.x0>594 && e.q0>1./22 && e.q1<1./13;
    case 0xe42: case 0xe7e: case 0x1eff: case 0x1fff:
        return c.drive.points>=6 && c.post.points>=15 && e.x0>487 &&
               e.points>=75 && e.points<=1062 && e.q1<1./14 && e.y1<312;
    default: return false;
    }
}

inline bool frame(Vec socket,Vec f,Frame& out) {
    const Vec horizon={.025,1,.225};
    const Vec right=horizon.cross(f);
    const double norm=right.length();
    if (!(norm>.81 && f.x>.32 && f.y>-.37 && f.y<.26 && f.z>-.9 && f.z<.93 &&
          socket.x>1.1 && socket.x<8.92 && socket.y>-.98 && socket.y<.66 &&
          socket.z< -7.8 && socket.z> -26)) return false;
    const Vec x=right*(1/norm), u=f.cross(x);
    const Vec o=socket+(f*sable::nozzle-u*sable::height)*sable::size;
    if (!(o.x>2 && o.x<11.7 && o.z< -7.15 && o.z> -29)) return false;
    out={o,x,u,f,sable::size,0,Corridor|Edge,{},Hull::Sable};
    return true;
}

// A cut shaft briefly remains after the last opaque post has gone.
// Estimate the distance from its visible midpoint to the emitter along
// the passing axis. Only the plume is drawn, never an invented hull.
inline bool trail(const light::Bounds& b,bool recent,bool tunnel,Frame& out) {
    if (!recent || !tunnel || b.points!=54 || b.edges<24 || b.edges>33 ||
        b.x.hi<638.875 || b.y.lo<180 || b.y.hi>310 || !(power(b)>.025)) return false;
    const Vec m=center(b);
    if (!(m.x>3.51 && m.x<6.03 && m.y>-.65 && m.y<-.1 &&
          m.z< -9.6 && m.z> -14.6 && b.dx.width()>1.36 && b.dx.width()<2.32 &&
          b.dy.width()>.29 && b.dy.width()<.63 && b.dz.width()>.59 && b.dz.width()<1.67))
        return false;
    const double z=-.06-.232*(m.x-3.4), y=.057*(m.x-4.6);
    const Vec f={std::sqrt(1-y*y-z*z),y,z};
    const double end=1.23+2.22*power(b)-.5*b.dx.width()/f.x;
    const Vec mouth=m+f*end;
    if (!(mouth.x*focal/(-mouth.z)+centerX>639)) return false;
    return frame(mouth,f,out);
}

struct Flyby {
    Vec glow{},jet{};
    double halo=0, powerJet=0;
    bool edge=false;
    bool observe(drive::Pass pass,const light::Bounds& b) {
        const double energy=power(b);
        if (powerJet || !(energy>.025 && energy<=1.001 && b.q.lo>1./30 &&
                          b.q.hi<1./7.3 && b.q.hi>b.q.lo)) return false;
        const Vec mid=center(b);
        const double w=b.dx.width(),h=b.dy.width(),d=b.dz.width();
        if (pass==drive::Halo && !halo) {
            if (!(w>.18 && w<1.36 && h>.63 && h<1.29 && d>.012 && d<1.7 &&
                  (b.points==12 || b.points==36 || b.edges))) return false;
            glow=mid;
            halo=energy;
            return true;
        }
        if (pass!=drive::Jet || !(w>1.33 && w<3.35 && h>.31 && h<1.24 &&
            d>.49 && d<3.18 && (b.points==36 || b.edges>=3) &&
            (!halo || std::fabs(energy-halo)<.02))) return false;
        jet=mid;
        edge=b.edges>0;
        powerJet=energy;
        return true;
    }
    bool fit(const Candidate& c,unsigned mask,bool wall,Frame& out) const {
        if (!powerJet || !eligible(c,mask,wall)) return false;
        const Vec post=c.post.estimate();
        if (!halo) {
            // The last tip on entry is smaller than the glow. The only
            // independent landmarks left are the post and the cut shaft.
            if (mask!=0x40 || !edge || c.envelope.x0<616 ||
                !(jet.x>3.25 && jet.x<3.81 && jet.y<-.26 && jet.y>-.7 &&
                  jet.z> -10.1 && jet.z< -9.12 && (post-jet).length()<1.25 &&
                  (post-jet).length()>.72)) return false;
            const Vec f={.997746,-.03,-.06};
            return frame(jet+f*1.77,f,out);
        }
        const Vec chord=glow-jet;
        const double len=chord.length();
        if (!(len>.98 && len<1.57 && (post-glow).length()<1.12)) return false;
        Vec f=chord*(1/len);
        Vec socket=glow+f*.39;
        if (c.drive.complete()) {
            const Vec b=c.drive.estimate();
            const double d=(b-jet).length();
            if (!(d>1.41 && d<1.84 && (b-glow).length()<.78 &&
                  (b-post).length()<.65)) return false;
            const Vec axis=f+(b-jet)*(1/d);
            if (axis.length()<1.94) return false;
            f=axis*(1/axis.length());
            socket=b-f*.08-Vec{0,.081,0};
        } else {
            const bool partialExit=mask==0xe7e && c.drive.edge && c.pod.edge &&
                c.post.edge && c.drive.points>=24 && c.envelope.x0>565 &&
                (c.drive.estimate()-glow).length()<.58;
            if ((!edge && !partialExit) || c.envelope.x0<536) return false;
        }
        if (c.envelope.q1>1./12.8) {
            if (!(f.z>-.13 && f.y<.05 && socket.x<5.3 && socket.z> -17.9)) return false;
        } else if (!(f.z<-.32 && f.y>-.02 && socket.x>6.6 && socket.z< -14)) return false;
        return frame(socket,f,out);
    }
};
} // namespace sablepass
