// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cmath>
#include <initializer_list>
#include <limits>
#include "registration.h"
#include "layout.h"
#include "sampling.h"
#include "chaseview.h"
#include "orion.h"
#include "launchmask.h"
#include "tunnelview.h"
#include "airframe.h"
#include "formation.h"
#include "depth_grid.h"
#include "drive.h"
#include "sable.h"
#include "sable_zoom.h"
#include "sable_pass.h"
#include "light.h"
#include "instruments.h"
#include "courier_dials.h"
#include "glyphs.h"
#include "canopy.h"
#include "courier.h"
#include "orbit.h"
#include "bolts.h"
#include "impacts.h"
#include "aperture.h"
#include "architecture.h"
#include "course.h"
#include "yard.h"
#include "contact.h"
#include "glazing.h"
#include "deck.h"
#include "map_keys.h"
#include "job_board.h"

using namespace registration;

Region sample(Vec v, View view = {}) {
    Region r;
    r.batches = 1;
    const double q = -1/v.z;
    const double x = view.x + focal*v.x*q;
    const double y = view.y - focal*v.y*q;
    for (int i = 0; i < 3; ++i) {
        r.add(x-1, y-1, q/view.units);
        r.add(x+1, y+1, q/view.units);
    }
    return r;
}

Candidate triangle(double angle) {
    Candidate c;
    c.palette = 1;
    c.batches = 25;
    const Vec b = {2, -1, -55};
    const Vec f = {std::sin(angle), 0, -std::cos(angle)};
    const Vec side = {std::cos(angle), 0, std::sin(angle)};
    const double ahead = (11.32*11.32 + 10.17*10.17 - 7.31*7.31)/(2*11.32);
    const double width = std::sqrt(10.17*10.17 - ahead*ahead);
    c.nose = sample(b + f*11.32);
    c.drive = sample(b);
    c.pod = sample(b + side*width + f*ahead);
    for (unsigned i = 0; i < 400; ++i) {
        c.envelope.add(228, 180, 1.0/55);
        c.envelope.add(433, 259, 1.0/54);
    }
    return c;
}

void orionInterruptions() {
    using namespace orion;
    const materials::Key panel{0x980fb6d3514b59beULL,0x1b961449,16,8,5};
    const materials::Key streak{0x2ea1c6c1a6015fe8ULL,0xac0bebf8,8,32,5};
    const materials::Key grain{0xcd59fa684440955bULL,0,16,16,11};
    assert(identify(panel,2,false,true)==Relay);
    assert(identify({0xd83d683bde53aca3ULL,panel.palette,16,4,5},4,false,true)==Relay);
    assert(!identify(panel,2,true,true) && !identify(panel,9,false,true));
    assert(!identify({panel.tag,panel.palette+1,16,8,5},2,false,true));
    assert(!identify({panel.tag,panel.palette,16,4,5},2,false,true));
    assert(identify(streak,2,true,false)==Streak && !identify(streak,2,true,true));
    assert(identify(grain,1,true,true)==Grain && !identify(grain,4,true,true));

    auto c=triangle(.5);
    c.palette=0x4d118319;
    c.post=sample({2,-2,-56});
    const auto nose=c.nose;
    c.nose={};
    Frame pose{};
    assert(!c.fit(pose) && prefix(c,windows) && !prefix(c,c.palette));
    assert(!separate(c,Relay,sample({0,0,-500})));
    assert(!separate(c,Streak,c.drive));
    auto broken=sample({0,0,-12});
    broken.add(300,240,1);
    assert(!separate(c,Grain,broken) && !c.foregroundQ && !c.backgroundQ);
    assert(separate(c,Relay,sample({0,0,-4500})));
    assert(separate(c,Streak,sample({0,0,-14})));
    assert(separate(c,Grain,sample({0,0,-12})));
    assert(!c.fit(pose));
    c.nose=nose;
    assert(!prefix(c,windows) && c.fit(pose));
    c.foregroundQ=c.envelope.q1*1.01;
    c.envelope.add(320,240,c.foregroundQ);
    assert(!c.fit(pose));

    Trace trace;
    assert(trace.take(1,panel.tag,1) && !trace.take(120,panel.tag,1));
    assert(trace.take(121,panel.tag,1) && trace.take(122,panel.tag,3));
    assert(trace.take(123,streak.tag,3));
    for (unsigned i=trace.records;i<Trace::limit;++i) assert(trace.take(124+i,i,0));
    assert(!trace.take(9999,0,0));
}

void formationDepth() {
    using namespace formation;
    DepthTrial trial;
    for (int i=0;i<135;++i) assert(trial.sample()==(i<96 || i%12==0));
    assert(DepthTrial::hidden(2383,1181)==1202);
    assert(DepthTrial::hidden(3,3)==0 && DepthTrial::hidden(731,0)==731);
    assert(DepthTrial::hidden(2,3)==-1 && DepthTrial::hidden(-1,-1)==-1);
    assert(DepthTrial::hidden(-1,4)==-1 && DepthTrial::hidden(42,-1)==-1);
    constexpr unsigned agt=0x4d118319;
    const materials::Key low{0x99c6b828b58928d1ULL,agt,16,16,5};
    // An early engine light can wait for the last opaque part, provided
    // it belongs to the same near emitter. Re-check it after the fit.
    auto local=triangle(.08);
    local.palette=agt;
    Frame mounted{};
    assert(local.fit(mounted));
    const materials::Key glow{0x79babb1c74271c2eULL,agt,64,64,5};
    drive::PendingHalo wait;
    assert(!wait.accepts(glow,16,local));
    local.nose={};
    assert(wait.accepts(glow,16,local));
    assert(!wait.accepts(glow,15,local) && !wait.accepts(low,16,local));
    light::Bounds b;
    for (int i=0;i<48;++i) {
        const double sx=centerX+(2.+(i%2 ? 1. : -1.))*focal/55;
        const double sy=centerY+(1.+(i%3 ? 1. : -1.))*focal/55;
        assert(b.add(sx,sy,1./55,.5,.5,1,.72,.72,.72,1));
    }
    auto mixed=b;
    mixed.q.lo=1./140;
    assert(!wait.measure(mixed,local.drive));
    mixed=b;
    mixed.edges=1;
    assert(!wait.measure(mixed,local.drive));
    mixed=b;
    mixed.dx.hi+=9;
    assert(!wait.measure(mixed,local.drive));
    mixed=b;
    mixed.g.lo=.2;
    assert(!wait.measure(mixed,local.drive));
    assert(!wait.measure(b,sample({10,1,-55})));
    assert(wait.measure(b,local.drive));
    assert(!wait.accepts(glow,16,local) && !wait.measure(b,local.drive));
    assert(wait.fits(mounted));
    mounted.origin.z-=40;
    assert(!wait.fits(mounted));
    const materials::Key tiny{0xb0cd45c21c6a2594ULL,agt,64,64,5};
    const materials::Key wing{0xb7b24e379d25879dULL,agt,32,64,5};
    const materials::Key plate{0x7e477c88ce53bda3ULL,agt,32,32,5};
    assert(lowerDetail(low) && lowerDetail(tiny) && lowerDetail(wing));
    assert(!lowerDetail({low.tag,agt,16,32,5}) && !lowerDetail({low.tag,0,16,16,5}));
    assert(!lowerDetail({low.tag,agt,16,16,11}));
    const auto distant=sample({-8,0,-178}), nearPart=sample({-8,0,-56});
    Traffic view;
    Candidate c;
    // Reusing a material at another depth cannot by itself enable this path.
    assert(view.route(plate,true,distant,c)==Ordinary);
    assert(view.route(low,false,nearPart,c)==Ambiguous);
    assert(view.route(low,false,distant,c)==Distant);
    assert(!view.separate(c));
    c=triangle(.22);
    c.palette=agt;
    assert(view.route(plate,true,nearPart,c)==Foreground);
    assert(view.route(plate,true,distant,c)==Distant);
    assert(view.route(wing,false,sample({0,0,-450}),c)==Distant);
    assert(view.distant==3 && view.nearest==distant.q1 && view.separate(c));
    c.backgroundQ=view.nearest;
    Frame pose{};
    assert(c.fit(pose));
    assert(view.route(plate,false,distant,c)==Ambiguous);
    assert(view.route(plate,true,sample({0,0,-94}),c)==Ambiguous);
    auto crossed=distant;
    crossed.add(150,220,1./55);
    assert(view.route(plate,true,crossed,c)==Ambiguous);
    crossed.invalid=true;
    assert(view.route(plate,true,crossed,c)==Ambiguous);
    auto bad=distant;
    bad.q0=NAN;
    assert(view.route(plate,true,bad,c)==Ambiguous);
    // A second front group with the same support cannot masquerade as one.
    auto doubled=c;
    ++doubled.nose.batches;
    assert(!doubled.fit(pose));
    c.envelope.add(150,220,1./96);
    assert(!view.separate(c) && view.route(low,false,distant,c)==Ambiguous);
    view={};
    assert(view.route(plate,true,nearPart,c)==Ordinary && !view.distant);
    // A lone distant ship remains eligible. If a close surface follows,
    // move the complete first island, even before any detail marker. This
    // is the order seen immediately after switching the artwork back on.
    Candidate remote;
    remote.batches=1;
    remote.envelope=distant;
    remote.palette=agt;
    assert(view.route(plate,true,distant,remote)==Ordinary && !view.distant);
    assert(view.route(plate,true,nearPart,remote)==MoveAndStage);
    assert(view.distant==1 && view.nearest==distant.q1);
    c=triangle(.22);
    c.palette=agt;
    assert(view.route(low,false,distant,c)==Distant && view.separate(c));
    assert(view.route(plate,true,nearPart,c)==Foreground);
    view={};
    assert(view.route(low,false,distant,remote)==MoveAndKeep && view.distant==2);
    assert(!view.separate(remote));
    view={};
    remote.envelope.add(150,220,1./98);
    assert(view.route(low,false,distant,remote)==Ambiguous && !view.distant);
    // Same-detail pair in either order. The material has no identity of
    // its own. Both live depth intervals are required every time.
    assert(view.route(plate,true,nearPart,c)==Ordinary);
    assert(view.route(plate,true,distant,c)==Distant);
    assert(view.route(plate,true,crossed,c)==Ambiguous);
    const materials::Key halo{0x79babb1c74271c2eULL,agt,64,64,5};
    const materials::Key jet{0x8d91e5450354201cULL,agt,64,64,5};
    assert(!Traffic{}.backlight(halo,2,distant,c));
    assert(view.backlight(halo,2,distant,c) && c.backgroundQ==distant.q1);
    assert(view.backlight(jet,2,distant,c));
    assert(!view.backlight(plate,2,distant,c));
    assert(!view.backlight(halo,2,nearPart,c));
    assert(!view.backlight(jet,2,sample({4,0,-93}),c));
    assert(!view.backlight(jet,2,bad,c));
    assert(!view.backlight(jet,4,distant,c));
    assert(!view.backlight({jet.tag,agt,64,32,5},2,distant,c));
    assert(c.fit(pose));
    // A well resolved second ship must pass its own orientation and scale
    // checks. A hybrid with one misplaced feature must leave the original.
    auto trailing=triangle(-.43);
    trailing.palette=agt;
    const Vec offset={-7.,4.,-112.};
    for (Region* mark : {&trailing.nose,&trailing.drive,&trailing.pod})
        *mark=sample(mark->estimate()+offset);
    trailing.envelope={};
    for (unsigned i=0;i<400;++i) {
        trailing.envelope.add(272,205,1./165);
        trailing.envelope.add(337,249,1./179);
    }
    view={};
    view.remember(trailing.batches,trailing.envelope.q1);
    c.backgroundQ=view.nearest;
    Frame other{};
    assert(c.fit(pose) && view.solve(c,trailing,other));
    assert(other.origin.z<pose.origin.z-95 && other.forward.x*pose.forward.x<0);
    assert((drive::reference(pose)-drive::reference(other)).length()>90);
    auto partial=trailing;
    --partial.batches;
    assert(!view.solve(c,partial,other));
    partial=trailing;
    partial.pod=c.pod;
    assert(!view.solve(c,partial,other));
    partial=trailing;
    partial.envelope.edge=true;
    assert(!view.solve(c,partial,other));
    partial=trailing;
    partial.palette=1;
    assert(!view.solve(c,partial,other));
    partial=trailing;
    partial.nose.batches=2;
    assert(!view.solve(c,partial,other));
    view.remember(1,distant.q1);
    assert(!view.solve(c,trailing,other));
}

void orbitPlume() {
    const double c=std::sqrt(.75);
    Frame f={{0,.65,-26.6},{1,0,0},{0,c,-.5},{0,-.5,-c},.757,.01,0};
    constexpr unsigned palette=0x4d118319, lit=drive::Halo|drive::Diffuser;
    const materials::Key key{0x8d91e5450354201cULL,palette,64,64,5};
    assert(drive::orbitJet(f,palette,lit,key,48));
    assert(!drive::orbitJet(f,palette,drive::Halo,key,48));
    assert(!drive::orbitJet(f,palette,lit|drive::Jet,key,48));
    assert(!drive::orbitJet(f,palette,lit,key,32));
    assert(!drive::orbitJet(f,palette,lit,key,73));
    assert(!drive::orbitJet(f,1,lit,key,48));
    Frame other=f;
    other.hull=Hull::Sable;
    assert(!drive::orbitJet(other,palette,lit,key,48));
    other=f;
    other.origin.z=-160;
    assert(!drive::orbitJet(other,palette,lit,key,48));
    other=f;
    other.forward.z=.5;
    assert(!drive::orbitJet(other,palette,lit,key,48));
    auto halo=key;
    halo.tag=0x79babb1c74271c2eULL;
    assert(!drive::orbitJet(f,palette,lit,halo,48));

    drive::Sample jet;
    const Vec base=f.world(0,0,-6.75);
    // Solve the sight line at the top clip plane to get a real screen
    // intersection rather than setting the edge counter in the test.
    const double angle=(centerY-1)/focal;
    const double exit=(-base.z*angle-base.y)/(.5+c*angle);
    assert(exit>4.5 && exit<6.1);
    for (unsigned i=0;i<144;++i) {
        const Vec v=base-f.forward*(i%3 ? exit : .05)+f.across*(i%2 ? .8 : -.7);
        const double q=-1/v.z;
        const double y=i%3 ? 1 : centerY-focal*v.y*q;
        assert(jet.add(f,centerX+focal*v.x*q,y,q,.42,.42,.42,1));
    }
    assert(!jet.belongs(drive::Jet));
    assert(jet.clippedOrbitJet() && std::fabs(jet.lastEdge-exit)<1e-8);
    auto wrong=jet;
    wrong.edges=0;
    assert(!wrong.clippedOrbitJet());
    wrong=jet;
    wrong.lastEdge-=1.6;
    assert(!wrong.clippedOrbitJet());
    wrong=jet;
    wrong.radius=2.1;
    assert(!wrong.clippedOrbitJet());
    wrong=jet;
    wrong.closest=1.6;
    assert(!wrong.clippedOrbitJet());
}

void exhaust(const Frame& pose) {
    const Vec base = pose.world(0, 0, -6.75);
    assert((drive::reference(pose)-base).length()<1e-9);
    const Frame model=drive::modelFrame(pose);
    const Vec port=model.world(-.375,.02,-6.75), starboard=model.world(.375,.02,-6.75);
    assert(((port+starboard)*.5-model.world(0,.02,-6.75)).length()<1e-9);
    assert(std::fabs((port-starboard).length()-.75*1.08656*.98865)<1e-9);
    const auto engines = drive::cluster(pose);
    assert(engines.count==2 && (engines.nozzles[0].mouth-port).length()<1e-9 &&
           (engines.nozzles[1].mouth-starboard).length()<1e-9);
    // Two separate mouths, each clear of its neighbor.
    assert(engines.nozzles[0].bore+engines.nozzles[1].bore < (port-starboard).length());
    materials::Key tag{0x8d91e5450354201cULL, 1, 64, 64, 5};
    assert(drive::identify(tag, 1, 32) == drive::Jet);
    assert(!drive::identify(tag, 1, 64));
    assert(drive::identify(tag, 1, 64,true) == drive::Jet);
    assert(!drive::identify(tag, 1, 73,true));
    assert(!drive::identify(tag, 0, 32));
    assert(!drive::identify(tag, 2, 32));
    assert(!drive::identify(tag, 1, 31));
    tag.width = 32;
    assert(!drive::identify(tag, 1, 32));
    tag = {0x36b58b65c19a3e25ULL, 1, 32, 32, 5};
    assert(drive::identify(tag, 1, 24) == drive::Diffuser);
    tag = {0x79babb1c74271c2eULL, 1, 64, 64, 5};
    assert(drive::identify(tag, 1, 16) == drive::Halo);
    assert(!drive::identify(tag, 1, 20));
    assert(drive::identify(tag, 1, 20,true) == drive::Halo);
    tag = {0x3a4c1538bcc4cddeULL, 0x4d118319, 64, 64, 5};
    assert(drive::identify(tag, tag.palette, 16)==drive::Halo);
    assert(drive::identify(tag, tag.palette, 20, true)==drive::Halo);
    assert(!drive::identify(tag, tag.palette, 20));
    assert(!drive::identify(tag, tag.palette, 33, true));
    tag.tag=0xafb8ff5a7ef7734cULL;
    assert(drive::identify(tag, tag.palette, 32)==drive::Jet);
    assert(drive::identify(tag, tag.palette, 64, true)==drive::Jet);
    assert(!drive::identify(tag, tag.palette, 64));
    assert(!drive::identify(tag, tag.palette, 16, true));
    assert(!drive::identify(tag, 1, 32));
    drive::Sample s;
    assert(!s.belongs(drive::Jet));
    assert(!s.add(pose, 10, 10, 0, 0, 0, 0, 1));
    assert(!s.add(pose, 10, 10, .03, 0, 1, 0, 1));
    assert(!s.add(pose, 10, 10, .03, 0, 0, 0, std::numeric_limits<double>::quiet_NaN()));
    assert(!s.add(pose, 10, 10, .03, INFINITY, 0, 0, 1));
    for (int i = 0; i < 96; ++i) {
        const Vec p = base - pose.forward*(i%2 ? 5.5 : 0.0) + pose.across*(i%3 ? .7 : 1.1);
        const double q = -1/p.z;
        assert(s.add(pose, centerX+focal*p.x*q, centerY-focal*p.y*q, q, .4, .4, .4, 1));
    }
    assert(std::fabs(s.power()-.4) < 1e-8);
    assert(s.belongs(drive::Jet));
    drive::Sample clipped=s;
    clipped.points=192;
    clipped.end=3.65;
    assert(!clipped.belongs(drive::Jet,true));
    clipped.edges=16;
    assert(!clipped.belongs(drive::Jet));
    assert(clipped.belongs(drive::Jet,true));
    clipped.end=1;
    assert(!clipped.belongs(drive::Jet,true));
    assert(!s.belongs(drive::Halo) && !s.belongs(drive::Diffuser));
    s.end = 1;
    assert(!s.belongs(drive::Jet));
    s.points = 72;
    s.farthest = 1.3;
    assert(s.belongs(drive::Diffuser));
    s.points = 48;
    s.radius = 2.3;
    s.farthest = 2.6;
    assert(s.belongs(drive::Halo));
    s.closest = 4;
    assert(!s.belongs(drive::Halo));
}

Candidate support(Candidate c, const Frame& f) {
    const Vec b = c.drive.estimate();
    c.brace = sample(b - f.across*3.115 + f.up*.281 + f.forward*7.423);
    c.post = sample(b + f.across*.032 - f.up*.151 + f.forward*1.701);
    return c;
}

void missingLandmarks(const Candidate& original, const Frame& f) {
    Frame p = {};
    Candidate c = support(original,f);
    assert(c.fit(p) && !p.support);
    c.pod = {};
    assert(c.fit(p) && p.support == WithoutPod);
    assert((p.origin-f.origin).length() < 1e-8);
    assert((p.up-f.up).length() < 1e-8);
    c.post = sample(c.post.estimate()+f.up*.51);
    assert(!c.fit(p));
    c = support(original,f);
    c.drive = {};
    assert(c.fit(p) && p.support == WithoutDrive);
    assert((p.origin-f.origin).length() < .002);
    assert((p.up-f.up).length() < .002);
    c.brace = sample(c.brace.estimate()+f.up*.43);
    assert(!c.fit(p));
    c = support(original,f);
    c.drive = c.pod = {};
    assert(!c.fit(p));
    c = support(original,f);
    c.post.batches = 2;
    assert(!c.fit(p));
    c = support(original,f);
    c.drive.points = 2;
    assert(!c.fit(p));
    c = support(original,f);
    c.pod.add(-1,100,.017);
    assert(!c.fit(p));
    c = support(original,f);
    c.envelope.add(1,240,.017);
    assert(!c.fit(p));
}

void closeUp() {
    Candidate c = triangle(0);
    const Vec b = {0,0,-19.25};
    c.drive = sample(b);
    c.nose = sample(b + Vec{0,0,-11.32});
    c.pod = {};
    c.envelope = {};
    for (int i = 0; i < 400; ++i) {
        c.envelope.add(1, 155, 1.0/20);
        c.envelope.add(639, 315, 1.0/5);
    }
    Frame f{};
    assert(orient(c.nose.estimate(), b, b+Vec{5,0,-5}, false, f));
    c = support(c,f);
    Frame p = {};
    assert(!c.fit(p)); // 19.25 units to the rear followed by a further 5 to the origin
    c.nose = sample(b + Vec{0,0,11.32});
    assert(orient(c.nose.estimate(), b, b+Vec{-5,0,5}, false, f));
    c = support(c,f);
    assert(c.fit(p) && p.support == (WithoutPod | Close | Edge));
    assert((p.up-f.up).length() < 1e-8);
    c.pod.batches = 1;
    c.pod.add(1,100,.09);
    assert(c.fit(p) && p.support == (WithoutPod | Close | Edge));
    Candidate bad = c;
    bad.post.add(639,200,.05);
    assert(!bad.fit(p));
    bad = c;
    bad.envelope.add(640,155,.07);
    assert(!bad.fit(p));
    bad = c;
    bad.envelope.add(333,255,.4);
    assert(!bad.fit(p));
    bad = c;
    bad.brace = {};
    assert(!bad.fit(p));
}

void chaseView() {
    Candidate c=triangle(0);
    const Vec b{0,0,-7};
    c.drive=sample(b);
    c.nose=sample(b+Vec{0,0,-11.32});
    c.pod={};
    c.pod.batches=1;
    c.pod.add(639,250,1./14);
    c.batches=28;
    c.envelope={};
    for (int i=0;i<516;++i) {
        c.envelope.add(22,180,1./26);
        c.envelope.add(639,415,1./6.2);
    }
    Frame f{}, p{};
    assert(orient(c.nose.estimate(),b,b+Vec{5,0,-5},false,f));
    c=support(c,f);
    assert(c.fit(p));
    assert(p.support==(WithoutPod|Close|Edge|Chase));
    Candidate bad=c;
    bad.post={};
    assert(!bad.fit(p));
    bad=c;
    bad.batches=23;
    assert(!bad.fit(p));
    bad=c;
    bad.envelope.add(321,240,1./5);
    assert(!bad.fit(p));
    bad=c;
    bad.envelope.add(320,240,1./30);
    assert(!bad.fit(p));
    bad=c;
    bad.brace=sample(b+Vec{4.2,0,-6.5});
    assert(!bad.fit(p));
}

void tunnelCamera() {
    using namespace tunnelview;
    const Vec tail{3.2,-.8,-10.5};
    Candidate c{};
    c.palette=palette;
    c.batches=5;
    c.envelope.add(475,209,1./11.8);
    c.envelope.add(639,386,1./9.25);
    c.envelope.points=315;
    const auto window=[](Vec b,double width,double height,double depth) {
        Region r{};
        const double x=centerX-focal*b.x/b.z;
        const double y=centerY+focal*b.y/b.z;
        r.add(x-width,y-height,1./(-b.z+depth));
        r.add(x+width,y+height,1./(-b.z-depth));
        return r;
    };
    c.drive=window(tail,34,42,.7);
    c.drive.points=174;
    c.drive.batches=2;
    c.post=window(tail+Vec{.8,0,0},10,31,.6);
    c.post.x0-=639-c.post.x1;
    c.post.x1=639;
    c.post.edge=true;
    c.post.batches=1;
    c.post.points=57;
    Frame at{};
    assert(!c.fit(at) && eligible(c,true) && !eligible(c,false));
    for (int i=0;i<6;++i) {
        Candidate bad=c;
        if (i==0) bad.backgroundQ=.0001;
        if (i==1) bad.drive.batches=1;
        if (i==2) bad.post.edge=false;
        if (i==3) bad.envelope.x1=610;
        if (i==4) bad.palette=0x4d118319;
        if (i==5) bad.envelope.points=222;
        assert(!eligible(bad,true));
    }
    const auto bounds=[](Vec v,Vec size,int count) {
        light::Bounds b;
        b.points=count;
        b.a={1,1};
        b.r=b.g=b.b={.75,.75};
        b.q={1./12,1./9};
        b.dx={v.x-.5*size.x,v.x+.5*size.x};
        b.dy={v.y-.5*size.y,v.y+.5*size.y};
        b.dz={v.z-.5*size.z,v.z+.5*size.z};
        return b;
    };
    const auto halo=bounds(tail-Vec{.56,-.1,0},{2.2,3,2},48);
    const auto diff=bounds(tail-Vec{.32,0,0},{.9,1.6,1.7},72);
    const auto jet=bounds(tail-Vec{2.7,0,0},{5.6,1.5,1.8},96);
    Crossing shot;
    assert(!shot.observe(c,drive::Jet,jet) && !shot.observe(c,drive::Diffuser,diff));
    assert(shot.observe(c,drive::Halo,halo) && !shot.observe(c,drive::Halo,halo));
    assert(!shot.fit(c,at,true));
    Crossing partial=shot;
    assert(partial.observe(c,drive::Jet,jet) && partial.fit(c,at,true));
    partial=shot;
    const materials::Key thin{0x36b58b65c19a3e25ULL,palette,32,32,5};
    assert(tunnelview::identify(thin,12)==drive::Diffuser);
    assert(drive::identify(thin,palette,12)==drive::None);
    auto slice=diff;
    slice.points=36;
    slice.x={486,492};
    slice.dx={2.55,2.95};
    assert(partial.observe(c,drive::Diffuser,slice));
    partial=shot;
    slice.x.hi=524;
    assert(!partial.observe(c,drive::Diffuser,slice));
    assert(shot.observe(c,drive::Diffuser,diff));
    auto off=jet;
    off.edges=3;
    assert(!shot.observe(c,drive::Jet,off));
    off=jet;
    off.b={.2,.2};
    assert(!shot.observe(c,drive::Jet,off));
    off=jet;
    off.dx={-1,1};
    assert(!shot.observe(c,drive::Jet,off));
    assert(shot.observe(c,drive::Jet,jet) && !shot.observe(c,drive::Jet,jet));
    assert(!shot.fit(c,at,false) && shot.fit(c,at,true));
    assert(at.support==(Corridor|Edge) && at.forward.x>.999 &&
           (at.world(0,0,-6.75)-tail).length()<1e-8);
    assert(airframe::centerDepth(at,10.5));
    Candidate other=c;
    other.post.x0-=175;
    assert(!shot.fit(other,at,true));
    shot={};
    assert(!shot.ready && !shot.fit(c,at,true));

    // A complete centerline at the far end can resolve before the jet.
    Candidate q{};
    q.palette=palette;
    q.batches=27;
    q.envelope.add(391,187,1./43);
    q.envelope.add(639,288,1./21);
    q.envelope.points=1035;
    const Vec b{5.4,-.22,-29.5}, f{.495,.17,-std::sqrt(1-.495*.495-.17*.17)};
    const Vec raw=horizon(f), x=raw*(1/raw.length()), up=f.cross(x);
    q.drive=window(b,28,23,.95);
    q.drive.batches=2;
    q.drive.points=207;
    q.post=window(b+f*1.7-up*.18,44,25,1.1);
    q.post.batches=1;
    q.post.points=51;
    q.spine=sample(b+f*4.74+x*.26+up*.78);
    q.spine.points=18;
    q.crown=sample(b+f*4.18+x*.32+up*1.05);
    q.crown.points=12;
    q.nose=sample(b+f*11.10);
    q.nose.points=27;
    assert(!q.fit(at) && !bow(q,at,false) && bow(q,at,true));
    assert((at.forward-f).length()<1.e-8 && (at.support&Corridor));
    other=q;
    other.spine.x0-=40;
    assert(!bow(other,at,true));
    other=q;
    other.crown.edge=true;
    assert(!bow(other,at,true));
    other=q;
    other.post.points=9;
    assert(!bow(other,at,true));
    q.pod=sample(b-x*6.48+f*7.77);
    q.pod.x0-=639-q.pod.x1;
    q.pod.x1=639;
    q.pod.points=141;
    q.pod.edge=true;
    q.envelope.points=1191;
    q.brace=sample(b-x*3.1+f*7.4);
    q.brace.points=3;
    assert(bow(q,at,true));
    q.pod.q0=q.pod.q1=.028;
    assert(!bow(q,at,true));
}

void passingBounds() {
    Frame at{};
    at.across={.8,0,-.6};
    at.up={0,1,0};
    at.forward={.6,0,.8};
    const Vec center{.5,0,-8};
    at.support=Corridor;
    assert(airframe::centerDepth(at,8) && !airframe::centerDepth(at,7));
    at.view=personnel;
    assert(!airframe::centerDepth(at,8));
    at.view={};
    at.support=WithoutDrive;
    assert(!airframe::centerDepth(at,8));
    airframe::Slices slices{};
    Box empty{};
    assert(!slices.project(at,center,1,empty));
    // Combining the wide wing and the nose invents a point at z=+1.8.
    // Both parts themselves are safely in front of the near plane.
    const float marks[][3]={{-7,1,-1},{7,-1,-1},{0,1,7},{0,-1,7},{0,0,-7}};
    Box complete{};
    for (const auto& m:marks) slices.add(m);
    assert(slices.project(at,center,1,complete));
    for (const auto& m:marks) {
        const Vec p=center+at.across*m[0]+at.up*m[1]+at.forward*m[2];
        const double q=-1/p.z;
        const double x=centerX+focal*p.x*q, y=centerY-focal*p.y*q;
        assert(q>=complete.farQ && q<=complete.nearQ);
        assert(x>=complete.left && x<=complete.right && y>=complete.top && y<=complete.bottom);
    }
    // A real point approaching the camera still rejects the entire draw.
    const float nearPoint[3]={-3,0,7};
    slices.add(nearPoint);
    Box failed{};
    assert(!slices.project(at,center,1,failed));
}

void maskedLaunch() {
    using namespace launchmask;
    assert(opening(false,8,1,236,639,244));
    assert(!opening(true,8,1,236,639,244));
    assert(!opening(false,6,1,236,639,244));
    assert(!opening(false,8,1,235,639,245));
    int full[]={480,0,2880,2160}, bounds[]={0,0,3840,2160};
    assert(intersect(full,bounds));
    assert(bounds[0]==0 && bounds[1]==1063 && bounds[2]==3840 && bounds[3]==35);
    int near[]={640,1070,900,33};
    assert(intersect(full,near));
    assert(near[0]==640 && near[1]==1070 && near[2]==900 && near[3]==28);
    int far[]={480,1120,2800,240};
    assert(!intersect(full,far));
    int small[]={0,0,640,480};
    assert(intersect(small,small));
    assert(small[1]==236 && small[3]==8);

    const auto strip=[](double x,double depth,unsigned count,double width) {
        Region r{};
        const double mid=320+focal*x/depth;
        r.add(mid-width,236,1./(depth+.045));
        r.add(mid+width,244,1./(depth-.045));
        r.points=count;
        r.batches=1;
        return r;
    };
    Candidate c{};
    c.batches=20;
    c.palette=0x4d118319;
    c.envelope.add(184,236,1./42.2);
    c.envelope.add(545,244,1./34);
    c.envelope.points=525;
    c.drive=strip(-6.4,36,84,10);
    c.drive.batches=2;
    c.chin=strip(2.18,38,36,8);
    c.post=strip(-4.57,35.56,18,23);
    c.brace=strip(1.06,34.18,15,1.7);
    c.brace.y0=242.95;
    Frame f{};
    assert(!c.fit(f) && !fit(c,f,false) && fit(c,f,true));
    assert(f.support==Opening && (f.world(0,0,-6.75)-c.drive.estimate()).length()<1.e-7);
    Candidate q=c;
    q.nose=strip(5,32,6,11);
    assert(!fit(q,f,true));
    q=c;
    q.post.x1+=24;
    assert(!fit(q,f,true));
    q=c;
    q.chin.y1+=1;
    assert(!fit(q,f,true));
    q=c;
    q.drive.points-=3;
    assert(!fit(q,f,true));
    q=c;
    q.foregroundQ=.1;
    assert(!fit(q,f,true));

    const materials::Key halo{0x79babb1c74271c2eULL,c.palette,64,64,5};
    const materials::Key jet{0x8d91e5450354201cULL,c.palette,64,64,5};
    assert(drive::openingPass(halo,c.palette,19)==drive::Halo);
    assert(drive::openingPass(halo,c.palette,16)==drive::None);
    assert(drive::openingPass(jet,c.palette,22)==drive::Jet);
    assert(drive::openingPass(jet,0,22)==drive::None);
    drive::Sample light{};
    assert(!light.add(f,180,235,1./36,.5,.5,.5,1));
    for (int i=0;i<57;++i)
        assert(light.add(f,196-i%8,(i%2) ? 236 : 244,1./(36+i%2),.5,.5,.5,1));
    assert(light.opening(drive::Halo) && !light.opening(drive::Jet));
    light.edges=0;
    assert(!light.opening(drive::Halo));
}

void launchViews() {
    const auto facing=[](bool bank,double depth) {
        Candidate c{};
        c.palette=0x4d118319;
        c.batches=29;
        const Vec a=bank ? Vec{-std::sqrt(.84),0,-.4} : Vec{0,.1,std::sqrt(.99)};
        const Vec x=bank ? Vec{a.z,0,-a.x} : Vec{1,0,0};
        const Vec u=a.cross(x);
        const Vec center{bank ? -.25*depth : 0,0,-depth};
        const Vec b=center-a*(11.32*6.75/14.95);
        const double z=(11.32*11.32+10.17*10.17-7.31*7.31)/(2*11.32);
        const double width=std::sqrt(10.17*10.17-z*z);
        c.pod=sample(b-x*width+a*z);
        c.drive=sample(b);
        c.drive.points=bank ? 180 : 36;
        c.nose=sample(b+a*11.32);
        c.nose.points=bank ? 42 : 84;
        c.brace=sample(b-x*3.115+u*.281+a*7.423);
        c.brace.points=bank ? 9 : 30;
        c.post=sample(b+x*.032-u*.151+a*1.701);
        c.post.points=bank ? 48 : 18;
        c.chin=sample(center-u*.54+a*3.65);
        c.chin.points=bank ? 48 : 108;
        c.spine=sample(center+u*.805-a*.383);
        c.spine.points=18;
        c.crown=sample(center+u*1.055-a*.793);
        c.crown.points=12;
        c.envelope.add(bank ? 1 : 278,bank ? 218 : 232,1./(depth+(bank ? 10 : 6)));
        c.envelope.add(bank ? 247 : 361,bank ? 265 : 249,1./(depth+(bank ? -6 : -13)));
        c.envelope.points=bank ? 1224 : 1380;
        return c;
    };
    Candidate front=facing(false,143);
    Frame f{};
    front.backgroundQ=1./152;
    assert(!front.fit(f) && !front.launch(f,false) && front.launch(f,true));
    assert(f.support==Departure && f.backdropQ==front.backgroundQ);
    assert(f.clears(1./150) && !f.clears(1./152) && !f.clears(1./153));
    Candidate c=front;
    c.backgroundQ=1./149.2;
    assert(!c.launch(f,true));
    c=front;
    c.foregroundQ=.9;
    assert(!c.launch(f,true));
    c=front;
    c.crown={};
    assert(!c.launch(f,true));

    Candidate tip=facing(false,111);
    tip.drive.x0+=.92;
    tip.drive.x1-=.92;
    tip.drive.y0+=.95;
    tip.drive.y1-=.95;
    tip.drive.points=3;
    assert(!tip.fit(f) && !tip.launch(f,false) && tip.launch(f,true));
    assert(f.support==(Departure|WithoutDrive));
    c=tip;
    c.drive.x0+=8;
    c.drive.x1+=8;
    assert(!c.launch(f,true));
    c=tip;
    c.drive.points=4;
    assert(!c.launch(f,true));
    c=tip;
    c.drive.invalid=true;
    assert(!c.launch(f,true));

    Candidate bank=facing(true,42);
    assert(!bank.fit(f) && !bank.launch(f,false) && bank.launch(f,true));
    assert(f.support==(Departure|Edge));
    c=bank;
    c.envelope.x0=12;
    assert(!c.launch(f,true));
    c=bank;
    c.brace.add(1,240,.02);
    assert(!c.launch(f,true));
    c=bank;
    c.palette=0;
    assert(!c.launch(f,true));
    c=bank;
    c.batches++;
    assert(!c.launch(f,true));
}

void inclinedOrbit() {
    // Project a test rig through several pitches. The bow point is a
    // check only. Moving it within tolerance must not steer the ship.
    for (double pitch:{.52,.55,.58}) {
        const Vec forward={-.275,pitch,std::sqrt(1-.275*.275-pitch*pitch)};
        const Vec lateral=Vec{0,1,0}.cross(forward);
        const Vec across=lateral*(1/lateral.length());
        const Vec up=forward.cross(across), origin={.4,-.45,-38};
        const Vec b=origin-forward*(11.32/14.95*6.75);
        auto part=[&](double x,double y,double z,unsigned count) {
            Region r=sample(b+across*x+up*y+forward*z);
            r.points=count;
            return r;
        };
        Candidate c{};
        c.palette=0x4d118319;
        c.batches=27;
        c.nose=part(0,0,11.62,3);
        c.drive=part(0,0,0,102);
        c.drive.batches=2;
        c.pod=part(-6.60,0,7.75,69);
        c.brace=part(-3.32,0,7.28,12);
        c.post=part(0,-.62,1.73,9);
        c.spine=part(0,.883,4.81,18);
        c.chin=part(-.21,-.36,8.63,75);
        c.crown=part(.14,1.14,4.38,12);
        c.envelope={132,64,1./44,475,348,1./26,1071,27};
        Frame pose{};
        auto fits=[&](const Candidate& q) { return chaseview::inclined(q,pose); };
        assert(!c.fit(pose) && fits(c));
        assert(pose.support==Inclined && (pose.origin-origin).length()<1.e-6);
        assert((pose.forward-forward).length()<1.e-6 && (pose.up-up).length()<1.e-6);
        Candidate q=c;
        q.nose=part(-.14,.02,11.62,3);
        assert(fits(q) && (pose.origin-origin).length()<1.e-6 && pose.error>.01);
        q.nose=part(.3,.05,11.62,3);
        assert(!fits(q));
        q=c; q.envelope.edge=true; assert(!fits(q));
        q=c; q.nose.invalid=true; assert(!fits(q));
        q=c; q.nose.points=6; assert(!fits(q));
        q=c; q.pod.batches=2; assert(!fits(q));
        q=c; q.spine.x0+=4; assert(!fits(q));
        q=c; q.crown=part(.14,1.52,4.38,12); assert(!fits(q));
        q=c; q.chin.q0=c.envelope.q0-.0001; assert(!fits(q));
        q=c; q.brace=part(-2.84,0,7.28,12); assert(!fits(q));
        q=c; q.post=part(0,.1,1.73,9); assert(!fits(q));
        q=c; q.backgroundQ=1./45; assert(!fits(q));
        q=c; q.foregroundQ=.05; assert(!fits(q));
        q=c; q.palette=0; assert(!fits(q));
    }
}

void sternTransition() {
    chaseview::Context context;
    context.advance(true,true,false,false);
    assert(context.remaining==144);
    for (int n=0;n<144;++n) context.advance(true,false,false,false);
    assert(!context.remaining);
    context.advance(true,false,false,true);
    assert(context.remaining==36);
    context.advance(true,true,true,false);
    assert(!context.remaining);
    context.advance(false,true,false,true);
    assert(!context.remaining);

    // Synthetic centerline and side confirmations in a pitched close
    // view, unrelated to the screen bounds of any individual game frame.
    const Vec f{0,.28,-.96}, x{-1,0,0};
    const Vec u=f.cross(x), center{0,0,-11.6};
    const Vec b=center+u*.805-f*.383;
    const auto region=[](Vec at, unsigned points) {
        Region r=sample(at);
        r.points=points;
        return r;
    };
    Candidate c{};
    c.palette=0x4d118319;
    c.batches=28;
    c.spine=region(b,18);
    c.chin=region(b-u*1.3+f*3.95,42);
    c.nose=region(b-u*.805+f*6.185,21);
    c.brace=region(b-x*3.1-u*1.05+f*2.56,9);
    c.crown=region(b+u*.25-f*.41,12);
    const Vec tail=center-f*(11.32*6.75/14.95);
    c.drive=region(tail,186);
    c.drive.batches=2;
    c.post=region(tail+f*1.701-u*.151,54);
    c.pod=region({5,0,-12},138);
    c.pod.add(639,260,1./12);
    c.envelope.add(33,120,1./25);
    c.envelope.add(639,449,1./5.9);
    c.envelope.points=1110;
    Frame result{};
    const auto fits=[&](Candidate q) { return chaseview::fit(q,result,true,true); };
    Candidate wide=c;
    wide.pod=region({4.5,0,-16},147);
    wide.nose.points=9;
    wide.brace.points=3;
    Frame outward{};
    outward.origin={0,0,-44};
    outward.forward={0,.16,-std::sqrt(1-.16*.16)};
    outward.up=outward.forward.cross(x);
    assert(chaseview::zoom(wide,outward,true,true));
    assert(!chaseview::zoom(wide,outward,false,true));
    assert(!chaseview::zoom(wide,outward,true,false));
    Frame other=outward;
    other.support=Chase|Approach;
    assert(!chaseview::zoom(wide,other,true,true));
    other=outward;
    other.origin.x=.41;
    assert(!chaseview::zoom(wide,other,true,true));
    other=outward;
    other.origin.z=-86;
    assert(!chaseview::zoom(wide,other,true,true));
    wide.crown={};
    assert(!chaseview::zoom(wide,outward,true,true));
    assert(fits(c));
    assert((result.origin-center).length()<1e-7 && (result.forward-f).length()<1e-7);
    assert((result.up-u).length()<1e-7 && (result.support&Approach) && (result.support&Chase));
    assert(airframe::centerDepth(result,11.35) && !airframe::centerDepth(result,10.75));
    Frame plain=result;
    plain.support=Chase;
    assert(!airframe::centerDepth(plain,11.35) && airframe::centerDepth(plain,12.01));
    plain.support=Approach;
    assert(!airframe::centerDepth(plain,11.35));
    plain.support=Approach|Chase;
    plain.view=personnel;
    assert(!airframe::centerDepth(plain,11.35));
    assert(!chaseview::fit(c,result,false,true) && !chaseview::fit(c,result,true,false));
    Candidate q=c;
    q.spine.add(639,140,.08);
    assert(!fits(q));
    q=c;
    q.crown.x1+=50;
    assert(!fits(q));
    q=c;
    q.post=region(tail+u*1.3,51);
    assert(!fits(q));
    q=c;
    q.drive.batches=1;
    assert(!fits(q));
    q=c;
    q.brace.points=3;
    assert(!fits(q));
    q=c;
    q.chin=region(b+f*4,36);
    assert(!fits(q));
    q=c;
    q.foregroundQ=c.envelope.q1;
    assert(!fits(q));
    q=c;
    q.backgroundQ=c.envelope.q0;
    assert(!fits(q));
    q=c;
    q.palette=0;
    assert(!fits(q));
    q=c;
    q.nose.batches=2;
    assert(!fits(q));
    q=c;
    q.pod={};
    assert(!fits(q));
    q.pod.add(333,1,1./12);
    q.pod.add(444,39,1./12);
    q.pod.batches=1;
    q.pod.points=78;
    assert(fits(q));
    q.pod.y1=95;
    assert(!fits(q));
    q.pod.y1=39;
    q.batches=26;
    assert(!fits(q));

    // A steeper turn can leave just one emitter region at the bottom.
    q=c;
    const Vec high{0,.6,-.8}, top=high.cross(x);
    const Vec ridge=center+top*.805-high*.383;
    q.batches=26;
    q.spine=region(ridge,18);
    q.chin=region(ridge-top*1.3+high*3.95,42);
    q.nose=region(ridge-top*.805+high*6.185,21);
    q.brace=region(ridge-x*3.1-top*1.05+high*2.56,9);
    q.crown=region(ridge+top*.25-high*.41,12);
    const Vec exhaust=center-high*(11.32*6.75/14.95);
    q.post=region(exhaust+high*1.701-top*.151,54);
    q.post.add(320,479,q.post.q0);
    q.envelope.add(358,479,q.post.q0);
    q.drive={};
    q.drive.add(341,466,-1/exhaust.z);
    q.drive.add(358,479,-1/exhaust.z);
    q.drive.batches=1;
    q.drive.points=18;
    assert(fits(q) && (result.support&WithoutDrive));
    q.drive.points=9;
    assert(!fits(q));
    q.drive.y0=476;
    assert(!fits(q));
    q.pod=region(exhaust-x*6.28+high*8.04+top*.1,132);
    q.drive.points=6;
    assert(fits(q));
    q.pod=region(exhaust-x*5.1+high*8.04+top*.1,132);
    assert(!fits(q));
    q.drive.points=18;
    q.drive.x0+=22;
    q.drive.x1+=22;
    assert(!fits(q));

    // The nose just grazes the left edge before the sockets leave the
    // picture. A complete drive and the remote pod must agree with it.
    q=c;
    const Vec heading{-std::sqrt(.9),.3,-.1};
    const Vec partial=Vec{0,.48,.88}.cross(heading);
    const Vec across=partial*(1/partial.length()), up=heading.cross(across);
    const Vec pos{-.31,-.32,-13.75}, ridge2=pos+up*.805-heading*.383;
    const Vec sockets=pos-heading*(11.32*6.75/14.95);
    q.batches=26;
    q.spine=region(ridge2,18);
    q.chin=region(ridge2-up*1.36+heading*4.04,60);
    q.nose=region(ridge2-up*.805+heading*6.615,105);
    q.nose.x1+=q.nose.x0-1;
    q.nose.x0=1;
    q.nose.edge=true;
    q.brace=region(ridge2-across*3.1-up*.64+heading*2.62,24);
    q.crown=region(ridge2+up*.25-heading*.41,12);
    q.drive=region(sockets,132);
    q.drive.batches=2;
    q.post=region(sockets+heading*1.701-up*.151,30);
    q.pod=region(sockets-across*6.52+heading*7.37-up*.45,114);
    q.pod.y1+=q.pod.y0-1;
    q.pod.y0=1;
    q.pod.edge=true;
    q.envelope={};
    q.envelope.add(1,1,1./18.6);
    q.envelope.add(615,479,1./12.2);
    q.envelope.points=1221;
    assert(fits(q));
    q.drive.x0-=23;
    q.drive.x1-=23;
    assert(!fits(q));

    // A simultaneous cut across the top pod and both aft references.
    const Vec steep{-.55,.7,-std::sqrt(1-.55*.55-.7*.7)};
    const Vec axis=Vec{.19,.63,.76}.cross(steep);
    const Vec h=axis*(1/axis.length()), v=steep.cross(h);
    const Vec mid{-.48,-.1,-11.1}, highRidge=mid+v*.805-steep*.383;
    const Vec jets=mid-steep*(11.32*6.75/14.95);
    q.spine=region(highRidge,18);
    q.chin=region(highRidge-v*1.36+steep*4.09,60);
    q.nose=region(highRidge-v*.805+steep*6.615,90);
    q.brace=region(highRidge-h*3.12-v*.31+steep*2.8,21);
    q.crown=region(highRidge+v*.27-steep*.39,12);
    q.post=region(jets+steep*1.86+v*.08,72);
    q.drive=region(jets-h*.63+v*.37+steep*.5,123);
    q.drive.x0-=29;
    q.drive.x1+=29;
    q.drive.batches=2;
    for (Region* r:{&q.post,&q.drive}) {
        r->y0-=479-r->y1;
        r->y1=479;
        r->edge=true;
    }
    q.pod=region(jets-h*6.5+v*.38+steep*7.43,144);
    q.pod.y1+=q.pod.y0-1;
    q.pod.y0=1;
    q.pod.edge=true;
    q.envelope.q0=1./16.5;
    q.envelope.q1=1./8.1;
    assert(fits(q));
    q.pod.x0-=70;
    q.pod.x1-=70;
    assert(!fits(q));
}

void depthLimits() {
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Tri lights[9];
    for (auto& t : lights) t={297.,228.,.004,304.,241.,.01,305.,249.,.03};
    assert(depthBatch(lights,1) && depthBatch(lights,8));
    assert(!depthBatch(lights,0) && !depthBatch(lights,9));
    assert(!depthBatch<Tri>(nullptr,4));
    lights[7].bz=0;
    assert(!depthBatch(lights,8));
    lights[7].bz=1;
    assert(!depthBatch(lights,8));
    lights[7].bz=.008;
    lights[7].cx=641;
    assert(!depthBatch(lights,8));
    lights[7].cx=std::numeric_limits<double>::infinity();
    assert(!depthBatch(lights,8));
    DepthGrid g;
    assert(!g.active);
    Region hull = triangle(0).envelope;
    assert(g.behind(hull));
    assert(!g.mark(Box{}));
    Box invalid;
    assert(!invalid.add(0,1,0));
    assert(!invalid.add(0,INFINITY,.02));
    assert(!invalid.add(NAN,0,.02));
    assert(!invalid.project({0,0,-1}));
    assert(invalid.add(-.4,1,.01));
    assert(!g.mark(invalid));
    Box distant;
    assert(distant.add(0,0,.003));
    assert(distant.add(640,480,.004));
    assert(g.mark(distant));
    assert(g.active && g.behind(hull));
    Box front;
    assert(front.add(460,200,.04));
    assert(front.add(570,300,.01));
    assert(g.mark(front) && g.behind(hull));
    Box authored;
    assert(authored.project({-6,0,-30}));
    assert(authored.project({7,2,-30}));
    assert(!g.behind(authored));
    hull.add(461,240,.02);
    assert(!g.behind(hull));
    g.reset();
    assert(!g.active && g.behind(hull));
    Box tied;
    assert(tied.add(320,240,hull.q0));
    assert(g.mark(tied) && !g.behind(hull));
    g.reset();
    assert(g.mark(distant) && g.behind(hull));
    assert(!g.behind(Box{}));
    assert(DepthGrid::cell(640,160) == 159);
    assert(DepthGrid::cell(-1000,120) == 0);
    Box edge;
    assert(edge.add(640,480,.6) && g.mark(edge));
    assert(!g.behind(Box{635,471,639,479,.25,.5}));
    g.reset();
}

void fileWindow(double angle) {
    Candidate c = triangle(angle);
    Frame pose = {};
    assert(c.fit(pose) && pose.view.units == 1);
    assert(!c.inset(pose));
    c.batches = 30;
    c.palette = 0x4d118319;
    const Vec origin = {0,.15,-62.5};
    const Vec offset = origin - pose.origin;
    c.nose = sample(c.nose.estimate()+offset,personnel);
    c.drive = sample(c.drive.estimate()+offset,personnel);
    c.pod = sample(c.pod.estimate()+offset,personnel);
    c.envelope = {};
    for (int i = 0; i < 600; ++i) {
        c.envelope.add(310,327,1.0/146);
        c.envelope.add(578,354,1.0/103);
    }
    Frame p = {};
    assert(!c.fit(p) && c.inset(p));
    assert(p.view.x == personnel.x && p.view.y == personnel.y && p.view.units == 2);
    assert((p.origin-origin).length() < 1e-8 && (p.forward-pose.forward).length() < 1e-8);
    Box b;
    assert(b.project(p.origin, p.view));
    assert(std::fabs(b.left - 445) < .0001 && std::fabs(b.nearQ - 1.0/125) < .0001);
    c.palette = 0xa6e066fb;
    assert(!c.inset(p));
    c.palette = 0x4d118319;
    c.envelope.add(235,330,.008);
    assert(!c.inset(p));
}

void instrumentsInFlight() {
    using namespace instruments;
    struct Triangle { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Triangle t[] = {{10,10,0, 20,10,0, 10,25,0}, {20,10,0, 20,25,0, 10,25,0}};
    Rect r;
    assert(rectangle(t,r));
    assert(r.left == 10 && r.top == 10 && r.right() == 20 && r.bottom() == 25);
    t[1].bz = .01;
    assert(!rectangle(t,r));
    t[1].bz = 0;
    t[1].bx = 19;
    assert(!rectangle(t,r));
    t[1].bx = NAN;
    assert(!rectangle(t,r));
    t[1] = t[0];
    assert(!rectangle(t,r));
    materials::Key k{0xab5fbcbbfff3ed7aULL,0,128,128,2};
    assert(sheet(k) == Ship);
    k.palette = 1;
    assert(sheet(k) == None);
    k = {0x43f45f8b53b8e995ULL,0,256,256,2};
    assert(sheet(k) == Corners);
    k.width = 128;
    assert(sheet(k) == None);

    struct Color { double ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
    Color f{.5,0,.5,1, .5,0,.5,1, .5,0,.5,1};
    Color c[] = {f,f};
    Triangle q[] = {{301,223,0,338,223,0,301,260,0},{301,260,0,338,260,0,338,223,0}};
    Panel p[3] = {};
    assert(p->read(q,c));
    assert(identify(Corners,p,1) == Sight);
    assert(identify(Corners,p,2) == Skip && identify(Ship,p,1) == Skip);
    c[1].bb = .2;
    assert(!p->read(q,c));
    c[1] = f;
    c[0].ca = .98;
    assert(!p->read(q,c));
    for (auto& signal : c) signal.ca=signal.ba=signal.aa=200.0/255;
    assert(!p->read(q,c));
    assert(p->read(q,c,200.0/255));
    c[1].ba=1;
    assert(!p->read(q,c,200.0/255));
    c[1]=f;
    c[0] = f;
    c[0].ar = NAN;
    assert(!p->read(q,c));
    p[0] = {{301,223,37,37},{.5,0,0}};
    assert(identify(Corners,p,1) == Skip);
    p[0] = {{257,379,129,87},{0,0,0}};
    assert(identify(Dial,p,1) == Backing);
    for (int x=-3;x<=3;++x) for (int y=-3;y<=3;++y) {
        Offset shift;
        Panel base{{257+x,379+y,129,87},{0,0,0}};
        Panel ring{{301+x,223+y,37,37},{.5,0,.5}};
        assert(shift.normalize(Corners,&ring,1,false)==Skip);
        assert(shift.normalize(Dial,&base,1,false)==Backing);
        assert(shift.x==x && shift.y==y && shift.moved()==bool(x || y));
        assert(shift.normalize(Corners,&ring,1,true)==Sight);
        assert(ring.box.at(301,223,37,37));
        Panel bar{{227+x,392+y,21,31},{}};
        assert(shift.normalize(Marks,&bar,1,true)==Meters);
        Panel other{{302+x,223+y,37,37},{.5,0,.5}};
        assert(shift.normalize(Corners,&other,1,true)==Skip);
    }
    Offset anchor;
    for (Panel bad : {Panel{{261,379,129,87},{}},Panel{{257,375,129,87},{}},
                      Panel{{258,380,129,87},{.1,0,0}},Panel{{258,378,128,87},{}}})
        assert(anchor.normalize(Dial,&bad,1,false)==Skip && !anchor.moved());
    assert(anchor.normalize(Dial,p,2,false)==Skip);
    assert(anchor.normalize(Dial,nullptr,1,false)==Skip);
    assert(anchor.normalize(Marks,p,11,true)==Skip);
    p[0] = {{438,412,56,33},{0,.5,0}};
    p[1] = {{421,404,82,29},{.5,.25,0}};
    p[2] = {{421,425,85,33},{.45,0,0}};
    assert(identify(Ship,p,3) == Shields);
    assert(identify(Ship,p,2) == Skip);
    p[1].box.left -= 1;
    assert(identify(Ship,p,3) == Skip);
    p[0] = {{3,348,93,119},{.23,.01,.50}};
    p[1] = {{96,338,256,128},{.23,.01,.50}};
    assert(identify(Corners,p,2) == Port && identify(Dial,p,2) == Skip);
    p[1].signal.g = .2;
    assert(identify(Corners,p,2) == Skip);
    Panel qbar[10] = {};
    for (int i = 0; i < 4; ++i) {
        qbar[i].box = {526,413+14*i,102,8};
        qbar[i+6].box = {242+80*(i/2),346+16*(i%2),79,13};
    }
    qbar[4].box = {99,399,119,26};
    qbar[5].box = {99,439,119,26};
    assert(identify(Marks,qbar,10) == Fields);
    qbar[9].signal.g = .05;
    assert(identify(Marks,qbar,10) == Skip);
    qbar[0].box = {396,371,21,53};
    qbar[1].box = {227,363,21,60};
    for (int i = 2; i < 6; ++i) qbar[i].box = {577-8*i,414+14*(i-2),16*i,6};
    for (int i = 0; i < 6; ++i) assert(meter(qbar[i].box) == i);
    assert(identify(Marks,qbar,6) == Meters);
    assert(identify(Marks,qbar+2,4) == Meters);
    qbar[3].box.left++;
    assert(identify(Marks,qbar,6) == Skip);
    qbar[3].box = qbar[4].box;
    assert(identify(Marks,qbar,6) == Skip);
    for (Rect bar : {Rect{227,362,21,61}, Rect{396,423,21,0}, Rect{526,414,102,6},
                     Rect{566,415,22,6}, Rect{566,414,22,7}, Rect{566,470,22,6}})
        assert(meter(bar) < 0);
}

void courierInstruments() {
    using namespace instruments;
    using namespace instruments::courier;
    auto sheetFor=[](uint64_t tag) { return materials::Key{tag,0,256,256,2}; };
    const Paint green{0,.498,.035};
    const unsigned radar=1u<<Backing, panel=radar|(1u<<Port), ready=panel|(1u<<Fields);
    Offset shift;
    Panel base{{150,361,129,87},{}};
    assert(courier::identify(sheetFor(display),&base,1,shift,0)==Backing);
    assert(courier::identify(sheetFor(display),&base,1,shift,radar)==Skip);
    for (auto bad : {materials::Key{display,1,256,256,2}, materials::Key{display,0,128,256,2},
                     materials::Key{display,0,256,128,2}, materials::Key{display,0,256,256,5},
                     sheetFor(legend),sheetFor(0)}) {
        assert(courier::identify(bad,&base,1,shift,0)==Skip);
    }
    Panel backing[] = {{{25,338,256,128},green},{{281,338,256,128},green}};
    assert(courier::identify(sheetFor(legend),backing,2,shift,0)==Skip);
    assert(courier::identify(sheetFor(legend),backing,2,shift,radar)==Port);
    for (int x=-7;x<=7;++x) for (int y=-7;y<=7;++y) {
        Panel b{{150+x,361+y,129,87},{}};
        Panel twins[]={{{25+x,338+y,256,128},green},{{281+x,338+y,256,128},green}};
        assert(courier::identify(sheetFor(display),&b,1,shift,0)==Backing);
        assert(shift.x==x && shift.y==y);
        assert(courier::identify(sheetFor(legend),twins,2,shift,radar)==Port);
        assert(twins[1].box.at(281,338,256,128));
    }
    shift={};
    for (Panel b : {Panel{{158,361,129,87},{}},Panel{{150,353,129,87},{}},
                    Panel{{150,361,129,87},green},Panel{{150,361,128,87},{}}})
        assert(courier::identify(sheetFor(display),&b,1,shift,0)==Skip && !shift.moved());
    Panel in[]={
        {{537,346,96,120},green},{{240,340,41,12},{}},{{143,452,41,12},{}},
        {{25,382,103,7},{}},{{25,396,103,7},{}},{{25,410,103,7},{}},{{25,424,103,7},{}},
        {{392,362,121,26},{}},{{392,422,121,26},{}},{{288,340,83,13},{}},
        {{288,356,83,13},{}},{{288,437,83,13},{}},{{288,453,83,13},{}},{{539,348,92,116},{}}
    };
    auto inserts=[&](int n,unsigned state) {
        return courier::identify(sheetFor(display),in,n,shift,state);
    };
    assert(inserts(14,panel)==Fields && inserts(14,radar)==Skip);
    assert(inserts(13,panel)==Skip && inserts(15,panel)==Skip);
    for (auto& p:in) {
        p.box.top++;
        assert(inserts(14,panel)==Skip);
        p.box.top--;
        p.signal.r=.3;
        assert(inserts(14,panel)==Skip);
        p.signal.r=0;
    }
    struct T { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Panel empty{};
    for (int row : {386,400,414,428,462}) for (int end : {47,128}) {
        double x=(row==462 ? end : 25)+2, y=row-1;
        T v[]={{x,y,0,x,y+3,0,x,y+3,0},{x,y,0,x,y+3,0,x,y,0}};
        assert(courier::emptyBar(v,{2,-1},empty) && !courier::emptyBar(v,{},empty));
        assert(empty.box.at(int(x),int(y),0,3));
        assert(!courier::emptyBar(v,{2,0},empty));
        v[1].ay=NAN;
        assert(!courier::emptyBar(v,{2,-1},empty));
        v[1].ay=y; v[1].bx=x+.01;
        assert(!courier::emptyBar(v,{2,-1},empty));
        v[1].bx=x; v[0].cz=.01;
        assert(!courier::emptyBar(v,{2,-1},empty));
    }
    assert(courier::slot({48,462,0,3})<0 && courier::slot({25,401,0,3})<0);
    assert(courier::slot({25,400,-1,3})<0);
    Panel aiming[]={
        {{296,218,51,48},green},{{190,431,86,32},{}},{{25,400,51,3},{}},
        {{25,414,51,3},{}},{{25,428,103,3},{}},{{47,462,81,3},{}}
    };
    assert(courier::identify(sheetFor(display),aiming,6,shift,ready)==Sight);
    assert(courier::identify(sheetFor(display),aiming,1,shift,ready)==Sight);
    aiming[2].box.width=0;
    aiming[5].box.width=0;
    assert(courier::identify(sheetFor(display),aiming,6,shift,ready)==Sight);
    aiming[2].box.width=51;
    aiming[5].box.width=81;
    aiming[1].box={220,431,56,32};
    assert(courier::identify(sheetFor(display),aiming,6,shift,ready)==Sight);
    aiming[1].box.left++;
    assert(courier::identify(sheetFor(display),aiming,6,shift,ready)==Skip);
    aiming[1].box=aiming[2].box;
    assert(courier::identify(sheetFor(display),aiming,6,shift,ready)==Skip);
    aiming[0].box.top++;
    assert(courier::identify(sheetFor(display),aiming,1,shift,ready)==Skip);
    Panel hull[]={{{313,379,46,36},{0,.5,0}},{{286,373,84,26},{.5,.21,0}},{{290,394,96,38},{.4,0,0}}};
    assert(courier::identify(sheetFor(profile),hull,3,shift,panel)==Skip);
    assert(courier::identify(sheetFor(profile),hull,3,shift,ready)==Shields);
    assert(courier::identify(sheetFor(profile),hull,2,shift,ready)==Skip);
    Panel bars[]={{{392,385,1,3},green},{{392,445,121,3},green},{{519,368,5,61},{.498,0,0}}};
    assert(courier::identify(sheetFor(display),bars,3,shift,ready)==Meters);
    assert(courier::identify(sheetFor(display),bars,2,shift,ready)==Meters);
    bars[2].signal=green;
    assert(courier::identify(sheetFor(display),bars,3,shift,ready)==Skip);
    bars[2].signal={.498,0,0};
    for (int bad: {0,122}) {
        bars->box.width=bad;
        assert(courier::identify(sheetFor(display),bars,3,shift,ready)==Skip);
    }
    Panel pair[]={{{498,362,5,5},green},{{498,422,5,5},green}};
    assert(courier::identify(sheetFor(lamps),pair,2,shift,ready)==Starboard);
    assert(courier::identify(sheetFor(display),pair,2,shift,ready)==Skip);
    Paint grey{.039,.039,.039};
    Panel trim[]={{{266,357,15,15},grey},{{143,432,15,15},grey}};
    assert(courier::identify(sheetFor(corners),trim,2,shift,ready)==Rims);
    trim[0].signal.r=.1;
    assert(courier::identify(sheetFor(corners),trim,2,shift,ready)==Skip);
}

void commandOverlay() {
    using namespace keychart;
    const materials::Key k{0x0b23d3fd2f722a6dULL,0,64,64,2};
    assert(keychart::sheet(k) && !keychart::sheet({k.tag,1,64,64,2}) &&
           !keychart::sheet({k.tag,0,64,32,2}) && !keychart::sheet({k.tag,0,64,64,11}));
    Panel heading[6], rows[9];
    for (int j=0;j<6;++j) heading[j]={tab[j],{0,0,.251}};
    for (int j=0;j<9;++j) rows[j]={body[j],{0,0,.251}};
    Window w;
    assert(!w.accept(nullptr,6) && !w.accept(rows,9));
    assert(!w.accept(heading,5) && w.accept(heading,6)==Tab);
    assert(!w.accept(heading,6));
    for (auto& p:rows) {
        ++p.box.left;
        assert(!w.accept(rows,9));
        --p.box.left;
        p.signal.r=.05;
        assert(!w.accept(rows,9));
        p.signal.r=0;
    }
    assert(w.accept(rows,9)==Body && !w.accept(rows,9));
    w={};
    assert(!w.accept(rows,9));
    assert(role({128,24,13,17},false)==Title && role({130,26,13,17},true)==Title);
    assert(role({515,51,9,15},true)==Head && role({232,429,16,15},true)==Guide);
    assert(role({129,66,7,12},false)==Action && role({521,416,3,12},true)==Binding);
    assert(role({129,66,7,12},true)==Other && role({128,67,7,12},false)==Other);
    assert(role({524,416,3,12},true)==Other && role({130,428,7,12},true)==Other);
    for (const auto& p:lettering::bindingPages) {
        assert(lettering::bindingPage({p.tag,0,p.width,16,2})==&p);
        assert(!lettering::bindingPage({p.tag,1,p.width,16,2}));
        assert(!lettering::bindingPage({p.tag,0,p.width,32,2}));
        for (int j=0;j<8 && p.chars[j];++j) {
            assert(p.at(p.columns[j])==p.chars[j]);
            assert(p.columns[j]<p.width && p.columns[j]>0);
        }
    }
    Window prompt;
    for (int i=0;i<6;++i) heading[i].box=exitTab[i];
    assert(prompt.accept(heading,6)==ExitTab && prompt.confirmation());
    assert(!prompt.accept(rows,9));
    for (int i=0;i<9;++i) rows[i].box=exitBody[i];
    for (Panel& item:rows) {
        item.box.top++;
        assert(!prompt.accept(rows,9));
        item.box.top--;
    }
    assert(prompt.accept(rows,9)==ExitBody && prompt.confirmation());
    assert(!prompt.accept(heading,6) && !prompt.accept(rows,9));
    assert(exitRole({207,73,12,14},false)==Warning && exitRole({209,75,12,14},true)==Warning);
    assert(exitRole({210,98,8,12},false)==Message && exitRole({363,124,6,12},true)==Message);
    assert(exitRole({318,148,8,12},true)==Decision && exitRole({304,146,4,12},false)==Decision);
    assert(exitRole({305,146,4,12},false)==Unused && exitRole({326,148,8,12},false)==Unused);
    assert(exitRole({304,146,8,12},false)==Unused && exitRole({209,98,6,12},false)==Unused);
    for (const auto& p:lettering::exitPages) {
        assert(lettering::exitPage({p.tag,0,p.width,16,2})==&p);
        assert(!lettering::exitPage({p.tag,1,p.width,16,2}));
        assert(!lettering::exitPage({p.tag,0,p.width,16,11}));
        assert(!p.validBox({218,97,8,12}));
        for (int j=0;j<8 && p.chars[j];++j) assert(p.at(p.columns[j])==p.chars[j]);
    }
    const auto* keys=lettering::exitPage({0x3b5267e85c9b80d3ULL,0,64,16,2});
    assert(keys && keys->at(27)=='[' && keys->at(38)==']' && !keys->at(28));
    assert(!lettering::page({keys->tag,0,64,16,2})->at(27));
    const auto* separator=lettering::bindingPage({0xecb5ccaefb63c995ULL,0,64,16,2});
    assert(separator && separator->at(28)=='|');
    assert(!lettering::page({separator->tag,0,64,16,2})->at(28));
    assert(!lettering::bindingPage({0x9dde73d0c421b51cULL,0,64,16,2}));
}

void flightLetters() {
    using namespace lettering;
    for (const Page& p : pages) {
        assert(p.at(0) == 0 && p.at(-1) == 0 && p.at(128) == 0);
        for (int i = 0; i < 8 && p.chars[i]; ++i) {
            assert(p.columns[i] && p.columns[i] < p.width);
            assert(!i || p.columns[i] > p.columns[i-1]);
            assert(p.at(p.columns[i]) == p.chars[i]);
            assert(p.chars[i] >= 32 && p.chars[i] <= 126);
        }
        assert(page({p.tag,0,p.width,16,2}) == &p);
        assert(!page({p.tag,1,p.width,16,2}));
        assert(!page({p.tag,0,p.width,32,2}));
    }
    for (const auto& p : stationPages) {
        const auto key=materials::Key{p.tag,0,p.width,32,2};
        assert(stationPage(key)==&p && !page(key));
        assert(!stationPage({p.tag,1,p.width,32,2}));
        assert(!stationPage({p.tag,0,p.width,16,2}));
        assert(p.validBox({10,390,12,16}));
        assert(p.validBox({158,370,11,16}));
        assert(!p.validBox({10,410,12,16}));
        assert(!p.validBox({0,310,12,16}));
        assert(!p.validBox({10,310,12,15}));
        assert(!p.validBox({10,310,1,16}));
        for (int i=0;i<8 && p.chars[i];++i)
            assert(p.at(p.columns[i])==p.chars[i]);
    }
    const Page* semicolon=page({0x203eba1023957fe6ULL,0,64,16,2});
    const Page* apostrophe=page({0x31db39b440d25272ULL,0,64,16,2});
    assert(semicolon && semicolon->at(18)==';' && semicolon->at(15)==':');
    assert(apostrophe && apostrophe->at(46)==39 && apostrophe->at(1)==' ' && !apostrophe->at(2));
    const Page* weapon=page({0xf7b73bcf3bd0cdbfULL,0,64,16,2});
    assert(weapon && weapon->at(6)=='I' && weapon->at(19)=='L' && weapon->at(31)=='N');
    assert(weapon->validBox({420,366,4,7},true) && weapon->validBox({420,426,4,7},true));
    assert(!weapon->validBox({420,366,4,7}) && !weapon->validBox({420,367,4,7},true));
    assert(!weapon->validBox({392,366,4,8},true) && !weapon->validBox({510,366,4,7},true));
    const Page* digits = page({0x9dde73d0c421b51cULL,0,64,16,2});
    assert(digits && digits->at(1) == '0' && digits->at(29) == '4');
    assert(digits->at(50) == '7' && !digits->at(51));
    assert(page({0x3498f4a233dbd967ULL,0,64,16,2})->at(7)=='y');
    assert(page({0xafe416ee832a7b9bULL,0,64,16,2})->at(23)=='-');
    for (int x:{178,184,190}) {
        assert(digits->validBox({x,454,6,14}));
        assert(!digits->validBox({x,454,6,14},true));
        assert(!digits->validBox({x+1,454,6,14}));
        assert(!digits->validBox({x,453,6,14}));
    }
    assert(digits->validBox({426,362,6,14}) && !digits->validBox({426,363,6,14}));
    assert(digits->validBox({275,340,6,14},true) && digits->validBox({160,452,6,14},true));
    assert(!digits->validBox({275,340,6,14}) && !digits->validBox({426,362,6,14},true));
    assert(!digits->validBox({276,340,6,14},true) && !digits->validBox({159,451,6,14},true));
    assert(!digits->validBox({426,362,7,14}) && !digits->validBox({226,362,6,14}));
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    struct Tex { double as,at,aoow,bs,bt,boow,cs,ct,coow; };
    struct Color { double ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
    Tri v[] = {{426,362,0,432,362,0,426,376,0},{432,362,0,432,376,0,426,376,0}};
    Tex uv[] = {{1,4,64,7,4,64,1,60,64},{7,4,64,7,60,64,1,60,64}};
    Color a{.5,.25,0,1,.5,.25,0,1,.5,.25,0,1};
    Color c[] = {a,a};
    Glyph g{};
    assert(g.read(*digits,v,c,uv) && g.code == '0');
    const Page* small=page({0x665df5ab08816c2cULL,0,64,16,2});
    assert(small && small->style==Small);
    for (const auto& at:{instruments::Rect{-44,212,6,12},{-2,80,6,12},{638,260,6,12},
                        {651,81,6,12},{2,-3,6,12},{304,477,6,12}}) {
        const double x=at.left,y=at.top;
        Tri v2[]={{x,y,0,x+6,y,0,x,y+12,0},{x+6,y,0,x+6,y+12,0,x,y+12,0}};
        instruments::Rect clipped{};
        assert(!instruments::rectangle(v2,clipped));
        assert(!g.read(*small,v2,c,uv));
        assert(g.read(*small,v2,c,uv,{},false,false,true));
        assert(g.code=='P' && g.field.box.at(at.left,at.top,6,12));
        assert(!g.read(*digits,v2,c,uv,{},false,false,true));
        v2[0].ax+=.25;
        assert(!g.read(*small,v2,c,uv,{},false,false,true));
        v2[0].ax=x;
        v2[1].bz=.1;
        assert(!g.read(*small,v2,c,uv,{},false,false,true));
    }
    Tri stale[]={{-97,220,0,-91,220,0,-97,232,0},{-91,220,0,-91,232,0,-97,232,0}};
    assert(!g.read(*small,stale,c,uv,{},false,false,true));
    for (auto& t:v) { ++t.ax; ++t.bx; ++t.cx; --t.ay; --t.by; --t.cy; }
    assert(!g.read(*digits,v,c,uv));
    assert(g.read(*digits,v,c,uv,{1,-1}) && g.field.box.at(427,361,6,14));
    for (auto& t:v) { --t.ax; --t.bx; --t.cx; ++t.ay; ++t.by; ++t.cy; }
    uv[0].aoow = 0;
    assert(!g.read(*digits,v,c,uv));
    uv[0].aoow = 64;
    uv[1].cs = 7;
    assert(!g.read(*digits,v,c,uv));
    uv[1].cs = 1;
    uv[1].ct = NAN;
    assert(!g.read(*digits,v,c,uv));
    Tri rect[]={{10,390,0,22,390,0,10,406,0},{22,390,0,22,406,0,10,406,0}};
    Tex atlas[]={{1,4,128,13,4,128,1,68,128},{13,4,128,13,68,128,1,68,128}};
    Color green{.220,.941,.055,1,.220,.941,.055,1,.220,.941,.055,1};
    Color ink[]={green,green};
    const Page* hangar=stationPage({0x94858a8e6eccbb0eULL,0,128,32,2});
    assert(hangar && g.read(*hangar,rect,ink,atlas) && g.code=='H');
    assert(!g.read(*hangar,rect,c,atlas));
    Tri europa[]={{618,90,0,630,90,0,618,106,0},{630,90,0,630,106,0,618,106,0}};
    deck::Frame room;
    assert(!g.read(*hangar,europa,ink,atlas,room.directory()));
    room.room=deck::Europa;
    room.right=room.top=true;
    assert(g.read(*hangar,europa,ink,atlas,room.directory()));
    assert(g.code=='H' && g.field.box.at(618,90,12,16));
    assert(!g.read(*hangar,rect,ink,atlas,room.directory()));
    atlas[1].bt=62;
    assert(!g.read(*hangar,rect,ink,atlas));
}

void courierCabin(unsigned palette) {
    using namespace canopy;
    const materials::Key shelf{Courier::first,palette,64,64,5};
    const materials::Key trim{0xb812df04b351e2c7ULL,palette,64,64,5};
    const materials::Key window{0xc6e6683b63ddb32eULL,palette,64,64,5};
    const materials::Key base{0x603610d7db382b87ULL,palette,64,128,5};
    for (double x: {-4.,0.,4.}) for (double y: {-3.,-.9,0.,1.,3.6}) {
        Courier c;
        const Extent edges{65.9+x+1.75*y,371.2+y,577.9+x-1.75*y,479};
        assert(!c.accept(shelf,26,true,false,edges));
        assert(!c.accept(shelf,27,false,true,edges));
        assert(!c.accept({Courier::first,0x4d118319,64,64,5},27,true,false,edges));
        assert(c.accept(shelf,27,true,false,edges));
        unsigned other=palette==Courier::palette ? Courier::salvage : Courier::palette;
        const double corner=x< -2. ? -.52*x-1.72 : .53*x-.03;
        const double glass=x< -3. ? -.44*x-2.55 : .47*x-.05;
        assert(!c.accept({0x1e27f185a142e0c0ULL,other,32,32,5},45,true,false,
                         {1,1,639,453.7+1.24*y+corner}));
        assert(std::fabs(c.x-x)<1.e-5 && std::fabs(c.y-y)<1.e-5);
        assert(!c.accept(trim,3,true,false,{270,1,331,2.8}));
        assert(c.accept({0x1e27f185a142e0c0ULL,palette,32,32,5},45,true,false,
                        {1,1,639,453.7+1.24*y+corner}));
        assert(c.accept({0x89d3b9aa64951a51ULL,palette,64,32,5},44,true,false,{1,1,639,479}));
        const Extent side{1,1,639,440.6+1.17*y+glass};
        if (y>-1.) {
            assert(!c.accept(window,27,false,true,side));
            assert(c.accept(trim,y>2 ? 9 : 3,true,false,{270,1,331,2.8+1.44*y}));
        }
        assert(!c.accept(window,27,true,false,side));
        assert(!c.accept(window,27,false,true,{1,1,639,412.8}));
        assert(c.accept(window,27,false,true,side));
        assert(c.phase==Courier::Glass);
        const Extent deck{257.2+.93*x,369.6+.97*y,381.4+.93*x,479};
        assert(!c.accept(base,13,true,false,deck));
        assert(c.accept(base,12,true,false,deck));
        assert(c.phase==Courier::Base);
        assert(!c.accept(base,12,true,false,deck));
    }
    // Two sharp slides lost the frame on the old single-slope check.
    for (double second : {0.,1.}) {
        Courier c;
        assert(c.accept(shelf,27,true,false,{55.6-.9*second,368.1-.5*second,578.8+.9*second,479}));
        const materials::Key sides{0x1e27f185a142e0c0ULL,palette,32,32,5};
        assert(!c.accept(sides,42,true,false,{1,1,639,447.8-.6*second}));
        assert(c.accept(sides,42,true,false,{1,1,639,450.6-.6*second}));
        assert(c.accept({0x89d3b9aa64951a51ULL,palette,64,32,5},43,true,false,{1,1,639,479}));
        assert(!c.accept(window,26,false,true,{1,1,639,435.7-.7*second}));
        assert(c.accept(window,26,false,true,{1,1,639,436.6-.7*second}));
        assert(c.accept(base,12,true,false,{252.8-.1*second,366.4-.5*second,377.2-.1*second,479}));
        assert(c.phase==Courier::Base);
    }
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Tri v[27]={};
    for (auto& t:v) t={65.9,371.2,1.,577.9,371.2,1.,577.9,479.,1.};
    Courier c;
    v[5].az=.98;
    assert(!c.match(shelf,v,27,true,false));
    v[5].az=1.;
    assert(c.match(shelf,v,27,true,false));
}

void forwardView() {
    using namespace canopy;
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Tri v[15] = {};
    Motion m;
    assert(!m.moving());
    for (double x : {-6.,0.,6.}) for (double y : {-5.,0.,5.}) {
        assert(m.observe(Overhead,x-2.05*y,0,x+2.05*y,y));
        assert(m.moving() == (x!=0 || y!=0));
        assert(m.observe(Sill,0,.56*y,0,0));
        assert(m.observe(Console,.52*x,.53*y,.52*x,0));
        assert(m.observe(Window,0,0,0,.76*y-.16*x));
        assert(!m.observe(Window,0,24,0,.76*y-.16*x));
        assert(!m.observe(Console,.52*x+1,.53*y,.52*x,0));
        assert(!m.observe(Sill,0,.56*y,0,-1));
    }
    assert(!m.observe(Overhead,21,0,21,0));
    assert(!m.observe(Overhead,-14,0,14,7));
    assert(!m.observe(Overhead,-6,0,5,0));
    // The game's shake can translate both bands independently of pitch.
    for (double move : {-1.,1.}) {
        assert(m.observe(Overhead,-2.05*move,0,2.05*move,move));
        assert(m.observe(Sill,0,move,0,0));
        assert(!m.observe(Console,0,-move,0,0));
        assert(m.observe(Console,0,move,0,0));
        assert(m.shiftY==move && m.moving() && std::fabs(m.consoleY()-move)<.0001);
        assert(m.observe(Window,0,0,0,move));
    }
    assert(m.observe(Overhead,-2.2,0,1.9,1.));
    assert(m.observe(Sill,0,1.1,0,0));
    assert(m.observe(Console,-.1,1.,-.1,0));
    assert(m.shiftY==1 && m.observe(Window,0,0,0,1.2));
    assert(m.observe(Overhead,1.6,0,-1.9,-1.));
    assert(m.observe(Sill,0,-.9,0,0));
    assert(m.observe(Console,-.1,-1.,-.1,0));
    assert(m.shiftY==-1 && m.observe(Window,0,0,0,-.8));
    // A common displacement in the whole cockpit differs from steering.
    // Require independent agreement on the sill and both ends of the console.
    for (double dx : {-6.,-3.,0.,4.,6.}) for (double dy : {-5.,-3.,0.,2.,6.}) {
        if (!dx && !dy) continue;
        const bool exposed=dy<=-3;
        const double bottom=exposed ? dy+2.085 : 0;
        auto start=[&] {
            assert(m.observe(Overhead,dx-1.9*dy,0,dx+1.9*dy,dy));
            assert(m.topology(Sill,4,exposed ? 8 : 4));
            assert(m.observe(Sill,0,dy,0,0));
            assert(m.topology(Console,13,exposed ? 11 : 13));
        };
        start();
        assert(!m.observe(Console,dx,dy,dx+2,bottom));
        start();
        assert(m.observe(Console,dx,dy,dx,bottom));
        assert(m.kick && m.moving() && m.roll==0);
        assert(std::fabs(m.consoleX()-dx)<.0001 && std::fabs(m.consoleY()-dy)<.0001);
        if (exposed) {
            assert(m.next(Console)==Foot && m.topology(Foot,6,6));
            assert(!m.observe(Foot,dx,bottom-.6,dx,0));
            assert(m.observe(Foot,dx,bottom,dx,0));
        } else assert(m.next(Console)==Window);
        assert(m.observe(Window,0,0,0,dy-.275*dx));
        assert(!m.observe(Window,0,0,0,dy-.275*dx+1));
    }
    // The ship is moving when an impulse arrives. Validate independent
    // vertical parallax, horizontal translation, clipping and window depth.
    assert(m.observe(Overhead,7.7,0,-4.1,-3.1));
    assert(m.topology(Sill,4,8) && m.observe(Sill,0,-3,0,0));
    assert(m.topology(Console,13,11) && m.observe(Console,2,-3.1,1.9,-.9));
    assert(m.kick && m.shiftY==-3 && m.kickX==2);
    assert(m.topology(Foot,6,6) && m.observe(Foot,.9,-1,3.1,0));
    assert(m.observe(Window,0,0,0,-3.6));
    assert(!m.observe(Window,0,0,0,-2.6));
    assert(m.observe(Overhead,-1,0,7.6,2));
    assert(m.observe(Sill,0,1.2,0,0));
    assert(m.observe(Console,3.3,1.1,3.2,0) && m.kick && m.shiftY==0);
    assert(m.observe(Window,0,0,0,.7));
    assert(m.observe(Overhead,-10.3,0,13,5.7));
    assert(m.observe(Sill,0,4.1,0,0));
    assert(!m.observe(Console,1.9,3.6,1.8,0));
    assert(m.observe(Console,1.9,4,1.8,0) && m.kick && m.shiftY==2 && m.kickX==2);
    assert(m.observe(Window,0,0,0,4.4));
    assert(m.observe(Overhead,1.6,0,7.4,1.2));
    assert(m.observe(Sill,0,-.2,0,0));
    assert(m.observe(Console,1.6,-.4,1.5,0) && m.kick && m.shiftY==-2 && m.kickX==-2);
    assert(m.observe(Window,0,0,0,-.3));
    // Diagonal jolts during a pitch can move the trim across the clip
    // edge while the top of the console moves a different distance.
    assert(m.observe(Overhead,4.6,0,-13.4,-4.6));
    assert(m.topology(Sill,4,8) && m.observe(Sill,0,-3.5,0,0));
    assert(m.observe(Console,-3.2,-3.4,-3.2,-1.5));
    assert(m.kick && m.kickX==-2 && m.kickY==-2);
    assert(!m.observe(Foot,-5.6,-.7,-1,0));
    assert(m.observe(Foot,-5.6,-1.6,-1,0));
    assert(m.observe(Window,0,0,0,-3));
    assert(m.observe(Overhead,4.1,0,-5.6,-2.5));
    assert(m.topology(Sill,4,8) && m.observe(Sill,0,-2.2,0,0));
    assert(m.observe(Console,-1.3,-2.2,-1.3,-.2) && m.kick);
    assert(m.observe(Foot,-.5,-.2,-1.9,0));
    assert(m.observe(Window,0,0,0,-2));
    assert(m.observe(Overhead,-8.1,0,1.3,2.2));
    assert(m.observe(Sill,0,.8,0,0));
    assert(m.observe(Console,-2.6,.6,-2.7,0));
    assert(m.kick && m.kickX==-2 && m.kickY==-1);
    assert(m.observe(Window,0,0,0,2.3));
    assert(m.observe(Overhead,1.7,0,-7.1,-2.1));
    assert(m.observe(Sill,0,-.6,0,0));
    assert(m.observe(Console,-2.8,-.6,-2.7,0));
    assert(m.kick && m.kickX==-3 && m.kickY==1);
    assert(m.observe(Window,0,0,0,-.6));
    assert(m.observe(Overhead,2.4,0,-1.8,-1.3));
    assert(m.observe(Sill,0,-2,0,0));
    assert(m.observe(Console,1.6,-2.1,1.5,0));
    assert(m.kick && m.kickX==3 && m.kickY==-3);
    assert(m.observe(Window,0,0,0,-1.8));
    assert(m.observe(Overhead,-1.8,0,-.6,.4));
    assert(m.observe(Sill,0,0,0,0));
    assert(m.observe(Console,-1.4,.1,-1.5,0) && !m.kick);
    assert(m.observe(Window,0,0,0,1.4));
    // Lateral movement exactly when a corner of trim crosses the bottom.
    assert(m.observe(Overhead,11.31,0,-2.76,-3.45));
    assert(m.topology(Sill,4,6) && m.observe(Sill,0,-1.90,0,0));
    Motion clipped=m;
    assert(m.topology(Console,13,13) && m.observe(Console,4.05,-1.862,4.075,0));
    assert(m.partial && m.kick && m.kickX==4 && m.kickY==0);
    assert(m.topology(Foot,6,3) && m.observe(Foot,4.1,-.05,-150,0));
    assert(m.observe(Window,0,0,0,-3.71));
    clipped.y=-4.;
    assert(!clipped.observe(Console,4.05,-2.1,4.075,0));
    // A small pitch and vertical jolt can expose the same corner.
    assert(m.observe(Overhead,6.062,0,-1.825,-2.075));
    assert(m.topology(Sill,4,6) && m.observe(Sill,0,-2.025,0,0));
    assert(m.topology(Console,13,13) && m.observe(Console,2.112,-2.112,2.012,0));
    assert(m.partial && m.kick && m.kickX==2 && m.kickY==-2);
    assert(m.topology(Foot,6,3) && m.observe(Foot,1.9,-.03,-112,0));
    assert(m.observe(Window,0,0,0,-2.58));
    // A 4-unit kick can resemble 3 at the top during simultaneous pitch.
    assert(m.observe(Overhead,.564,0,11.612,2.987));
    assert(m.topology(Sill,4,4) && m.observe(Sill,0,3.475,0,0));
    assert(m.observe(Console,6.04,3.45,6.04,0) && m.kick);
    assert(m.kickX==6 && m.kickY==4);
    assert(m.observe(Window,0,0,0,1.58));
    assert(!m.observe(Window,0,0,0,2.58));
    // A bank can also appear to move both console ends to the right.
    assert(m.observe(Overhead,5.2,0,-1.1,-1.4));
    assert(m.observe(Sill,0,-1,0,0));
    assert(m.observe(Console,1.8,-.9,1.8,0) && !m.kick);
    assert(m.observe(Window,0,0,0,-2.2));
    assert(m.observe(Overhead,2.1,0,2,0));
    assert(m.observe(Sill,0,0,0,0));
    assert(m.observe(Console,1.1,0,1.1,0) && !m.kick);
    assert(m.observe(Overhead,-17.4,0,5.4,6));
    assert(!m.observe(Sill,0,5,0,0));
    // Rounded displacements from a firing view, including the clipped top.
    assert(m.observe(Overhead,5.4,0,-5.6,-2.7));
    assert(m.observe(Sill,0,-1.5,0,0));
    assert(m.observe(Console,-.1,-1.5,-.1,0));
    assert(m.observe(Window,0,0,0,-2.));
    assert(!m.observe(Console,0,0,0,0));
    assert(!m.topology(Sill,4,8));
    assert(m.next(Console)==Window);
    assert(!m.topology(Foot,6,6));
    assert(m.observe(Overhead,5.9,0,-13.3,-4.7));
    assert(m.topology(Sill,4,8));
    assert(m.observe(Sill,0,-2.6,0,0));
    assert(m.next(Sill)==Console);
    assert(!m.topology(Console,13,13));
    assert(m.topology(Console,13,11));
    assert(m.observe(Console,-2.1,-2.6,-2.2,-.8));
    assert(m.next(Console)==Foot);
    assert(m.topology(Foot,6,6));
    assert(!m.topology(Foot,6,4));
    assert(m.observe(Foot,-3.1,-.8,-1.7,0));
    assert(!m.observe(Foot,-3.1,-3.8,-1.7,0));
    assert(!m.observe(Foot,-13.1,-.8,-1.7,0));
    assert(m.next(Foot)==Window);
    assert(m.observe(Window,0,0,0,-2.8));
    assert(m.observe(Overhead,8.5,0,-5.4,-3.4));
    assert(m.topology(Sill,4,6));
    assert(m.partial && m.extended);
    assert(m.topology(Console,13,13));
    assert(!m.topology(Console,13,11));
    assert(m.topology(Foot,6,3));
    assert(m.observe(Foot,111.7,0,-.1,0));
    assert(m.observe(Foot,.2,-.15,-121,0));
    assert(m.observe(Foot,206.6,-.1,-4.1,0));
    assert(m.observe(Foot,4.1,-.6,-80.1,0));
    assert(!m.observe(Foot,70,-.2,-32,0));
    assert(!m.observe(Foot,76,-2,.1,0));
    assert(m.observe(Window,0,0,0,-3.0));
    // A simultaneous roll and pitch separates the two ends of the seam.
    assert(m.observe(Overhead,21.1,0,-.4,-4.9));
    assert(m.topology(Sill,4,8));
    assert(m.observe(Sill,0,-3.6,0,0));
    assert(m.observe(Console,3.4,-2.9,3.4,-.6));
    assert(m.topology(Foot,6,6));
    assert(m.observe(Foot,.6,-1.7,3.7,0));
    assert(!m.observe(Foot,.6,-.6,3.7,0));
    assert(m.observe(Window,0,0,0,-3.8));
    // At a steeper bank one corner is visible at shallower pitch.
    assert(m.observe(Overhead,-9.3,0,-17.3,-1.3));
    assert(m.topology(Sill,4,6));
    assert(m.observe(Sill,0,-2.2,0,0));
    assert(m.observe(Console,-3.3,-1.1,-3.4,0));
    assert(m.observe(Foot,206.6,-.1,-4.1,0));
    assert(!m.observe(Foot,206.6,-1.3,-4.1,0));
    assert(m.observe(Foot,217.5,-.01,-3.46,0));
    assert(!m.observe(Foot,218.,-.01,-3.46,0));
    assert(!m.observe(Foot,144.,-.01,12.,0));
    assert(m.observe(Overhead,0,0,0,.35));
    assert(m.observe(Sill,0,-.6,0,0));
    assert(m.observe(Console,-2,0,-2,0));
    assert(m.moving());
    for (double sign : {-1.,1.}) {
        assert(m.observe(Overhead,11.6*sign,0,11.6*sign,.7));
        assert(m.observe(Sill,0,-1.1,0,0));
        assert(!m.observe(Console,6*sign,0,6*sign,0));
        assert(m.observe(Console,2.4*sign,0,2.4*sign,0));
        assert(m.roll*sign>6.9 && m.roll*sign<7.1);
        assert(m.observe(Window,0,0,0,1.6*sign));
        assert(!m.observe(Window,0,0,0,-1.6*sign));
    }
    assert(m.observe(Overhead,0,0,0,0));
    assert(!m.extended && m.next(Console)==Window);
    for (unsigned i = 0; i < 4; ++i) {
        const auto& p = parts[i];
        const bool glass = i == 3;
        materials::Key k{p.tag,0x4d118319,p.width,p.height,5};
        for (auto& t : v) t = {p.left,p.top,1,p.right,p.bottom,1,p.left,p.bottom,1};
        assert(layer(k,v,p.triangles,!glass,glass) == i+1);
        assert(layer(k,v,p.triangles,glass,!glass) == NoLayer);
        assert(layer(k,v,p.triangles,!glass,!glass) == NoLayer);
        assert(layer(k,v,p.triangles-1,!glass,glass) == NoLayer);
        k.palette++;
        assert(layer(k,v,p.triangles,!glass,glass) == NoLayer);
        k.palette--;
        v[1].cy = NAN;
        assert(layer(k,v,p.triangles,!glass,glass) == NoLayer);
        v[1].cy = p.bottom;
        v[1].bz = .999;
        assert(layer(k,v,p.triangles,!glass,glass) == NoLayer);
        v[1].bz = 1;
        for (auto& t : v) t.bx -= 6;
        assert(layer(k,v,p.triangles,!glass,glass) == NoLayer);
    }
}

void roundWorld() {
    using namespace orbit;
    constexpr double pi=3.141592653589793;
    Samples s;
    Body body{};
    const Vec center{640,410,-17600};
    assert(!s.sphere(body));
    for (double u : {.12,.26,.38,.44,.61,.67,.76,.82,.88}) {
        for (double v : {.12,.23,.43,.54,.69,.85}) {
            const double a = 2*pi*u, b = pi*v;
            const Vec p = center+Vec{std::cos(a)*std::sin(b),std::cos(b),std::sin(a)*std::sin(b)}*3100;
            const double q = -1/p.z;
            const double w = q*4;
            const Vec n=(p-center)*(1./3100);
            assert(s.add(centerX+focal*p.x*q,centerY-focal*p.y*q,q,(1+n.x)*.5*w,(1-n.y)*.5*w,w));
        }
    }
    assert(s.add(1,130,.0001,.4,.1,1));
    assert(s.add(275,61,.0001,.4,.1,1));
    assert(s.add(160,419,.0001,.4,.1,1));
    assert(s.clipped == 3 && s.sphere(body));
    Samples sky;
    assert(sky.add(1,61,0,.1,.7,1,true));
    assert(sky.add(1,419,0,.106,.71,1,true));
    assert(sky.count==2 && !sky.clipped);
    assert(!sky.add(1,130,.05,.1,.1,1,true));
    assert(!sky.add(1,130,0,.8,.1,.75,true));
    assert(!sky.add(1,130,0,.5,-.5,1,true));
    assert((body.center-center).length() < .001 && std::fabs(body.radius-3100) < .001);
    assert(s.planar(body));
    assert(body.residual < 1e-6 && body.orientation < 1e-6 && body.polar < 1e-6);
    assert(body.north.y > .999 && body.east.x > .999 && body.prime.z > .999);
    // A second sector uses a larger set of triangles for the same material.
    // Exercise a 158-triangle draw, then the exact limit and an overflow.
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    struct Tex { double as,at,aoow,bs,bt,boow,cs,ct,coow; };
    constexpr int limit=Samples::capacity/3;
    static_assert(limit>=158 && limit<=512,"bounded world scratch buffer");
    Tri vertices[limit]{};
    Tex tex[limit]{};
    const auto set=[&](int i,double& x,double& y,double& q,double& a,double& b,double& w) {
        const auto& p=s.samples[i%s.count];
        q=-1/p.p.z;
        x=centerX+p.p.x*q*focal;
        y=centerY-p.p.y*q*focal;
        w=q*4; a=w*p.u; b=w*p.v;
    };
    for (int i=0;i<limit;++i) {
        auto& p=vertices[i]; auto& t=tex[i];
        set(i,p.ax,p.ay,p.az,t.as,t.at,t.aoow);
        set(i+5,p.bx,p.by,p.bz,t.bs,t.bt,t.boow);
        set(i+8,p.cx,p.cy,p.cz,t.cs,t.ct,t.coow);
    }
    Samples many;
    Body check{};
    assert(many.read(vertices,tex,158) && many.count==474);
    assert(many.sphere(check) && many.planar(check));
    assert((check.center-center).length()<.001 && check.orientation<1e-6);
    many={};
    assert(many.read(vertices,tex,limit) && many.count==Samples::capacity);
    assert(!many.add(320,240,.0001,.5,.5,1));
    many={};
    assert(!many.read(vertices,tex,limit+1) && many.count==0);
    for (int i=0;i<s.count;++i) s.samples[i].u=.5;
    assert(!s.planar(body));
    assert(!s.add(1,120,.012,0,0,1));
    assert(!s.add(2,85,.0001,0,0,0));
    assert(!s.add(32,80,.0001,NAN,0,1));
    Samples flat;
    for (int i=0;i<35;++i) assert(flat.add(200+i,150+(i%5),.0001,.42,.35,1));
    assert(!flat.sphere(body));
    assert(identify({0xd3aa842298348d4eULL,0x4a5c7aa0,256,256,5}) == Jovian);
    assert(!identify({0xd3aa842298348d4eULL,0x4a5c7aa1,256,256,5}));
    assert(!identify({0xd3aa842298348d4eULL,0x4a5c7aa0,128,128,5}));
    assert(identify({0xf3d629e48f19fe88ULL,0x0273f3c2,128,128,5}) == Night);
    assert(identify({0xdf42efd291f4bee7ULL,0x07ce7046,128,128,5}) == Belt);
    assert(identify({0x506dcb8b89cc83e5ULL,0xaddb58f5,256,256,5})==Earth);
    assert(identify({0x0091ea5965a819e1ULL,0x20c37f23,256,256,5})==Luna);
    assert(identify({0x8fad4fb62ad6388bULL,0x854a299a,128,128,5})==Cobalt);
    assert(identify({0x098ec6eff2b2e77aULL,0x68c69c46,128,128,5})==Spire);
    assert(identify({0x3050d3a0a0fecc28ULL,0xcdf93361,128,128,5})==Coronet);
    assert(identify({0xaff21b097f73b9c7ULL,0x8bcca761,128,128,5})==Furnace);
    assert(identify({0x82779dcfd1814ba7ULL,0xa995ffba,128,128,5})==Shoal);
    assert(identify({0x48ef3fb899e5846bULL,0x8a2c506f,128,128,5})==Cinder);
    assert(identify({0x48ef3fb899e5846bULL,0x8a2c506e,128,128,5})==Other);
    assert(identify({0x48ef3fb899e5846bULL,0x8a2c506f,64,64,5})==Other);
    assert(identify({0x82779dcfd1814ba7ULL,0xa995ffba,256,256,5})==Other);
    assert(identify({0x82779dcfd1814ba7ULL,0x8bcca761,128,128,5})==Other);
    assert(!identify({0x3050d3a0a0fecc28ULL,0x8bcca761,128,128,5}));
    assert(!identify({0xaff21b097f73b9c7ULL,0x8bcca761,128,64,5}));
    assert(identify({0x8fad4fb62ad6388bULL,0x854a299a,128,64,5})==Other);
    assert(identify({0xdf42efd291f4bee7ULL,0x0273f3c2,128,128,5}) == Other);
}

void combatLights() {
    using namespace aperture;
    // These are the two Rapier layers. Neither the shared palette nor a
    // projectile cap authorizes a new impact draw.
    const materials::Key shock{0xa38ab62dcf0575c0ULL,0x4921afa9,128,128,5};
    const materials::Key blast{0xc492de867c55c406ULL,shock.palette,128,128,5};
    assert(identify(shock,2,true).pass==Shock && radialLight(Shock));
    assert(identify(blast,2,true).pass==Blast && radialLight(Blast));
    assert(!radialLight(Flash) && !radialLight(Jet) && !radialLight(Shell));
    for (auto key : {shock,blast}) {
        assert(!bolts::identify(key,2).pass);
        assert(!identify(key,2,true,true).pass && !identify(key,2,false).pass);
        ++key.tag;
        assert(!identify(key,2,true).pass);
    }
    struct Position { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    struct Chart { double as,at,aoow,bs,bt,boow,cs,ct,coow; };
    struct Color { double ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
    Position v[]={{100,100,.02, 200,100,.02, 200,200,.02},
                  {100,100,.02, 200,200,.02, 100,200,.02}};
    Chart uv[]={{0,0,.5, .5,0,.5, .5,.5,.5},{0,0,.5, .5,.5,.5, 0,.5,.5}};
    const Color white{1,1,1,1,1,1,1,1,1,1,1,1};
    Color c[]={white,white};
    light::Bounds b;
    assert(b.collect(v,c,uv,2) && billboard(b,v,uv) && bolts::uniformTint(b));
    b.a.lo=.99;
    assert(!bolts::uniformTint(b));
    b.edges=1;
    assert(!billboard(b,v,uv));
    b.edges=0;
    b.points=3;
    assert(!billboard(b,v,uv));
    b.points=6;
    v[1].ax+=1;
    assert(!billboard(b,v,uv));
    v[1].ax-=1;
    uv[1].cs=.23;
    assert(!billboard(b,v,uv));
    uv[1].cs=0;
    b.q.hi=.04;
    assert(!billboard(b,v,uv));
    b.q.hi=.02;
    assert(billboard(b,v,uv));
    v[1]=v[0];
    uv[1]=uv[0];
    assert(!billboard(b,v,uv));

    struct Compiler {
        unsigned result=0, deleted=0;
        unsigned program(const char*,const char*) { return result; }
        void deleteProgram(unsigned id) { deleted=id; }
    } api;
    unsigned queried=0;
    auto prepare=[&](bool valid) {
        return impacts::prepare(api,impacts::boltVertex,impacts::boltBody,[&](unsigned id) {
            queried=id;
            return valid;
        });
    };
    assert(!prepare(true) && !queried && !api.deleted);
    api.result=7;
    assert(!prepare(false) && queried==7 && api.deleted==7);
    api.result=8;
    assert(prepare(true)==8 && queried==8 && api.deleted==7);
}

void pulses() {
    const materials::Key beam{0x7436fd0bc4ef5490ULL,0x5281eb61,16,16,5};
    assert(bolts::identify(beam,24).pass==bolts::Trail);
    assert(bolts::identify(beam,23).pass==bolts::Other);
    assert(bolts::identify({beam.tag,0,16,16,5},24).pass==bolts::Other);
    assert(bolts::identify({0x3bfda4cd1bde431bULL,beam.palette,16,16,5},2).pass==bolts::Tip);
    assert(bolts::identify({0x034753143388b413ULL,beam.palette,16,16,5},2).pass==bolts::Halo);
    for (auto family : {bolts::Cyan,bolts::Amber,bolts::Crimson,bolts::Violet,bolts::Green}) {
        const auto& f=bolts::profile[family];
        for (auto pass : {bolts::Trail,bolts::Tip,bolts::Halo}) {
            const auto tag=pass==bolts::Trail ? f.trail : pass==bolts::Tip ? f.tip : f.halo;
            const long n=pass==bolts::Trail ? 24 : 2;
            materials::Key k{tag,beam.palette,16,16,5};
            const auto shot=bolts::identify(k,n);
            assert(shot.pass==pass && shot.family==family);
            assert(!bolts::identify(k,n==24 ? 2 : 24).pass);
            k.height=32;
            assert(!bolts::identify(k,n).pass);
        }
    }
    light::Bounds b;
    assert(!b.add(120,13,0,.3,.4,1,1,1,1,1));
    assert(!b.add(300,190,.03,.1,.4,0,1,1,1,1));
    assert(!b.add(560,150,.03,.1,.4,1,1,1,NAN,1));
    assert(b.add(1,419,.03,.2,.3,1,1,1,1,1) && b.edges==1);
    assert(b.add(310,25,.02,.8,.9,1,1,1,1,1) && b.points==2);
    assert(std::fabs(b.u.width()-.6)<1e-10 && b.x.midpoint()==155.5);
    struct Triangle { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    Triangle triangles[24]{};
    bolts::Segment s;
    assert(!s.fit(triangles,24));
    for (int i=0;i<36;++i) {
        const double angle=.174532925199*i;
        const Vec dir{std::sin(angle),0,std::cos(angle)};
        const Vec right{dir.z,0,-dir.x}, up{0,1,0}, center{1.4,-3.1,-80-i*5.};
        const auto a=bolts::project(center-right*.25-up*.25);
        const auto b=bolts::project(center+right*.25-up*.25);
        const auto c=bolts::project(center-right*.25+up*.25);
        const auto d=bolts::project(center+right*.25+up*.25);
        Triangle cap[]={{a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z},
                        {c.x,c.y,c.z,b.x,b.y,b.z,d.x,d.y,d.z}};
        assert(bolts::flare(bolts::Tip,cap,2));
        assert(!bolts::flare(bolts::Halo,cap,2));
        assert(!bolts::flare(bolts::Tip,cap,1));
        cap[1]=Triangle{a.x,a.y,a.z,b.x,b.y,b.z,b.x,b.y,b.z};
        assert(!bolts::flare(bolts::Tip,cap,2));
        for (int j=0;j<24;++j) {
            const double theta=j*.5235987755983;
            const Vec offset=(right*std::cos(theta)+up*std::sin(theta))*.25;
            Vec p=bolts::project(center+offset-dir*12);
            Vec q=bolts::project(center+offset);
            Vec r=bolts::project(center+offset+dir*12);
            triangles[j]={p.x,p.y,p.z,q.x,q.y,q.z,r.x,r.y,r.z};
        }
        assert(!s.fit(triangles,23));
        assert(s.fit(triangles,24));
        const Vec first=bolts::camera(s.first.x,s.first.y,s.first.z);
        const Vec last=bolts::camera(s.last.x,s.last.y,s.last.z);
        assert(((first+last)*.5-center).length()<1e-6);
        assert(std::fabs((last-first).length()-24)<1e-6);
        assert((last-first).cross(dir).length()<1e-6);
        // Y is perpendicular for all orientations in this sweep. An X offset
        // could simply move a sample along the valid segment at 90 degrees.
        triangles[4].ay+=140;
        assert(!s.fit(triangles,24));
        for (auto family : {bolts::Amber,bolts::Crimson,bolts::Violet,bolts::Green}) {
            const bool small=family!=bolts::Crimson;
            const bool green=family==bolts::Green;
            const double len=green ? 17.92 : small ? 21.42 : 25.7;
            for (int j=0;j<24;++j) {
                const double theta=j*.5235987755983;
                const Vec off=(right*std::cos(theta)+up*std::sin(theta))*(small?.2:.32);
                const Vec p=bolts::project(center+off-dir*(len*.5));
                const Vec q=bolts::project(center+off);
                const Vec r=bolts::project(center+off+dir*(len*.5));
                triangles[j]={p.x,p.y,p.z,q.x,q.y,q.z,r.x,r.y,r.z};
            }
            assert(s.fit(triangles,24,family));
            assert(!s.fit(triangles,24,small?bolts::Crimson:bolts::Amber));
            const auto p=bolts::camera(s.first.x,s.first.y,s.first.z);
            const auto q=bolts::camera(s.last.x,s.last.y,s.last.z);
            assert(std::fabs((p-q).length()-len)<1.e-6);
            assert(((p+q)*.5-center).length()<1.e-6);
            for (auto pass : {bolts::Tip,bolts::Halo}) {
                const double side=pass==bolts::Tip ? (green?.83:small?.622:1.04)
                                                   : (green?2.046:small?2.447:2.92);
                const auto l=bolts::project(center);
                const auto m=bolts::project(center+right*side);
                const auto n=bolts::project(center+up*side);
                const auto o=bolts::project(center+right*side+up*side);
                const Triangle pair[]={{l.x,l.y,l.z,m.x,m.y,m.z,n.x,n.y,n.z},
                                       {n.x,n.y,n.z,m.x,m.y,m.z,o.x,o.y,o.z}};
                assert(bolts::flare(pass,pair,2,family));
                assert(!bolts::flare(pass,pair,2,small?bolts::Crimson:bolts::Amber));
            }
        }
    }
}

template<unsigned N>
void phases(const uint64_t (&keys)[N], aperture::Pass pass, unsigned palette, unsigned size, long count) {
    using namespace aperture;
    for (unsigned i=0;i<N;++i) {
        materials::Key k{keys[i],palette,size,size,5};
        const Effect fx=identify(k,count,true);
        assert(fx.pass==pass && std::fabs(fx.phase-6.28318530718*i/N)<1.e-6);
        assert(!identify(k,count,false).pass);
        assert(!identify(k,257,true).pass);
        assert(!identify(k,0,true).pass);
        ++k.width;
        assert(!identify(k,count,true).pass);
        --k.width;
        ++k.palette;
        assert(!identify(k,count,true).pass);
    }
}

void maskedSurfaces() {
    using light::Overlay;
    materials::Key particle{0xb1b0fc5c182a03a6ULL,0,16,16,11};
    materials::Key gantry{0xca3747489ab2480bULL,0,128,256,11};
    assert(light::overlay(particle)==Overlay::Particle);
    assert(light::overlay(gantry)==Overlay::Gantry);
    materials::Key lattice{0x947da682ba27a344ULL,0,128,128,11};
    assert(light::overlay(lattice)==Overlay::Lattice);
    assert(aperture::identify(lattice,38,true,true).pass==aperture::Lattice);
    assert(aperture::masked(aperture::Lattice) && aperture::canHold(aperture::Lattice));
    assert(!aperture::identify(lattice,1,false,true).pass);
    assert(!aperture::identify(lattice,1,true,false).pass);
    ++lattice.height;
    assert(!aperture::identify(lattice,1,true,true).pass);
    materials::Key flood{0x2f283b2b12a36b33ULL,0x5f9810d2,128,64,5};
    assert(aperture::identify(flood,8,true).pass==aperture::Flood);
    assert(aperture::canHold(aperture::Flood) && !aperture::masked(aperture::Flood));
    assert(!aperture::identify(flood,8,true,true).pass);
    assert(!aperture::identify(flood,33,true).pass);
    flood={0xca48d09a80219ec8ULL,0x5f9810d2,64,64,5};
    assert(aperture::identify(flood,5,true).pass==aperture::Flood);
    ++flood.palette;
    assert(!aperture::identify(flood,5,true).pass);
    assert(aperture::identify(particle,1,true,true).pass==aperture::Grain);
    assert(aperture::identify(gantry,24,true,true).pass==aperture::Girder);
    assert(!aperture::identify(particle,4,true,true).pass);
    assert(!aperture::identify(particle,1,false,true).pass);
    assert(!aperture::identify(particle,1,true,false).pass);
    assert(!aperture::identify(gantry,97,true,true).pass);
    assert(!aperture::identify(gantry,0,true,true).pass);
    assert(!aperture::identify(gantry,24,true,false).pass);
    assert(aperture::canHold(aperture::Grain) && aperture::canHold(aperture::Girder));
    assert(!aperture::masked(aperture::Mote) && !aperture::masked(aperture::Spark));
    light::Bounds dust;
    assert(dust.add(303,219,.1,0,-.145,1,.37,.37,.37,1));
    assert(dust.add(308,224,.1,.999,.854,1,.37,.37,.37,1));
    assert(aperture::chartFits(aperture::Grain,dust));
    dust.dx.add(3.);
    assert(!aperture::chartFits(aperture::Grain,dust));
    dust.v.add(-7.56);
    assert(aperture::chartFits(aperture::Girder,dust));
    dust.v.add(-32.1);
    assert(!aperture::chartFits(aperture::Girder,dust));
    ++gantry.palette;
    ++particle.height;
    assert(light::overlay(gantry)==Overlay::Unknown);
    assert(light::overlay(particle)==Overlay::Unknown);
}
void passage() {
    maskedSurfaces();
    bool covered[course::Count]={};
    for (const auto& s : course::surfaces) {
        materials::Key k{s.tag,course::paint,s.width,s.height,5};
        assert(course::identify(k,1)==s.role && course::identify(k,256)==s.role);
        assert(!course::identify(k,0) && !course::identify(k,257));
        assert(!architecture::identify(k,4) && !yard::identify(k,4));
        covered[s.role]=true;
        ++k.width; assert(!course::identify(k,2)); --k.width;
        ++k.height; assert(!course::identify(k,2)); --k.height;
        ++k.format; assert(!course::identify(k,2)); --k.format;
        ++k.palette; assert(!course::identify(k,2));
        for (const auto& t : course::surfaces) if (&s!=&t) assert(s.tag!=t.tag);
    }
    for (int i=1;i<course::Count;++i) assert(covered[i]);
    bool found[architecture::RoleCount]={};
    for (const auto& s : architecture::gate) {
        materials::Key k{s.tag,0xf43f6dde,s.w,s.h,5};
        assert(architecture::identify(k,1)==s.role);
        assert(architecture::identify(k,256)==s.role);
        assert(!architecture::identify(k,0) && !architecture::identify(k,257));
        ++k.palette;
        assert(!architecture::identify(k,2));
        --k.palette;
        ++k.width;
        assert(!architecture::identify(k,2));
        --k.width;
        ++k.format;
        assert(!architecture::identify(k,2));
        found[s.role]=true;
        for (const auto& other : architecture::gate)
            if (&other!=&s) assert(other.tag!=s.tag);
    }
    assert(!found[architecture::Unknown]);
    for (int i=1;i<architecture::RoleCount;++i) assert(found[i]);
    bool paints[yard::Count]={};
    auto finishes=[&](unsigned p,const auto& surfaces) {
        for (const auto& s : surfaces) {
            materials::Key k{s.tag,p,s.width,s.height,5};
            assert(yard::identify(k,1)==s.finish && yard::identify(k,512)==s.finish);
            assert(!yard::identify(k,0) && !yard::identify(k,513));
            assert(!architecture::identify(k,2));
            ++k.palette; assert(!yard::identify(k,2));
            --k.palette; ++k.height; assert(!yard::identify(k,2));
            --k.height; ++k.width; assert(!yard::identify(k,2));
            --k.width; ++k.format; assert(!yard::identify(k,2));
            --k.format; k.tag=0; assert(!yard::identify(k,2));
            for (const auto& other : surfaces)
                if (&other!=&s) assert(other.tag!=s.tag);
            paints[s.finish]=true;
        }
    };
    auto lighting=[&](unsigned p,const auto& surfaces,yard::Light light,unsigned expected) {
        unsigned covered=0;
        for (const auto& s : surfaces) {
            materials::Key k{s.tag,p,s.width,s.height,5};
            bool seen=(s.lights&light)!=0;
            assert(yard::identify(k,2)==(seen ? s.finish : yard::None));
            assert(!architecture::identify(k,2));
            ++k.width;
            assert(!yard::identify(k,2));
            if (seen) ++covered;
        }
        assert(covered==expected);
    };
    lighting(0x42828079,yard::set_c142eaa9,yard::Independence,27);
    lighting(0xc482ab0c,yard::set_3fc32118,yard::Independence,24);
    lighting(0x86cbfd76,yard::set_5f9810d2,yard::Independence,66);
    lighting(0x7c35cf48,yard::set_5f9810d2,yard::Scrap,27);
    assert(yard::identify({0x3017201a3568fd25ULL,0x86cbfd76,64,64,5},4)==yard::Mast);
    assert(!yard::identify({0x3017201a3568fd25ULL,0x7c35cf48,64,64,5},4));
    assert(yard::identify({0x99862385ed81949cULL,0x7c35cf48,128,128,5},4)==yard::Diffuser);
    finishes(0x5f9810d2,yard::set_5f9810d2);
    finishes(0x3fc32118,yard::set_3fc32118);
    finishes(0x5c64076b,yard::set_5c64076b);
    finishes(0x1331598d,yard::set_1331598d);
    finishes(0xdaf5d3c7,yard::set_daf5d3c7);
    finishes(0xc142eaa9,yard::set_c142eaa9);
    assert(yard::identify({0x9e27d9b71c536758ULL,0xc142eaa9,128,64,5},13)==yard::Freight);
    assert(yard::identify({0x069ca8961b59fb57ULL,0xc142eaa9,128,64,5},14)==yard::Coupler);
    // The same freight panels retain their finishes under Scrap Yards lighting.
    for (const auto& k : yard::set_c142eaa9)
        assert(yard::identify({k.tag,0x3991728c,k.width,k.height,5},1)==k.finish);
    finishes(0x84e3470c,yard::set_84e3470c);
    finishes(0x3991728c,yard::set_3991728c);
    finishes(0x1f4761ac,yard::set_1f4761ac);
    finishes(0x1ca01373,yard::set_1ca01373);
    finishes(0xf30cbfaf,yard::set_f30cbfaf);
    finishes(0x822e6927,yard::set_822e6927);
    finishes(0x8d1717b3,yard::set_8d1717b3);
    assert(!paints[yard::None]);
    for (int i=1;i<yard::Count;++i) assert(paints[i]);
    assert(yard::coordinates(yard::Deck,0,1,-8.523,.994));
    assert(yard::coordinates(yard::Lock,11.204,13.683,-.423,.999));
    assert(yard::coordinates(yard::Frame,1,9,-.999,.999));
    assert(yard::coordinates(yard::Bridge,.789,8.015,0,.999));
    assert(!yard::coordinates(yard::Frame,1,17,0,1));
    assert(!yard::coordinates(yard::Lock,11.,64.,-1.,.999));
    assert(!yard::coordinates(yard::None,11.,13.,-1.,.999));
    assert(!yard::coordinates(yard::Apron,0,1,-9,0));
    assert(!yard::coordinates(yard::Deck,1,0,-9,0));
    // The blended gantry needs different handling.
    assert(!yard::identify({0xca3747489ab2480bULL,0,128,256,11},58));
    // The translucent layer shares a palette with the gate housing.
    assert(!architecture::identify({0x133331f975df2ccaULL,0xf43f6dde,64,64,5},2));
    using namespace aperture;
    phases(fields,Veil,0xae191379,64,144);
    phases(beacons,Beacon,0xae191379,64,2);
    phases(outer,Tunnel,0x9c3414d7,32,76);
    phases(inner,Wake,0x9c3414d7,32,76);
    assert(!identify({0,0x9c3414d7,32,32,5},76,true).pass);
    assert(!identify({beacons[0],0xae191379,64,64,5},144,true).pass);
    assert(identify({0xd9531b017490d073ULL,0xa297b655,64,32,5},4,true).pass==Glint);
    assert(identify({0x3aa8babd9d1d864bULL,0xc3ede574,16,32,5},4,true).pass==Mote);
    const materials::Key dust{0x2ea1c6c1a6015fe8ULL,0x85d20256,8,32,5};
    assert(identify(dust,2,true).pass==Drift && !identify(dust,2,false).pass);
    {
        light::Bounds cropped;
        cropped.u={-.026,.91};
        cropped.v={.09,1.06};
        cropped.q={.024,.051};
        cropped.points=21;
        cropped.edges=6;
        assert(croppedStreak(Mote,cropped) && croppedStreak(Drift,cropped));
        assert(!croppedStreak(Wake,cropped));
        cropped.edges=0;
        assert(!croppedStreak(Mote,cropped));
        cropped.edges=6;
        cropped.points=27;
        assert(!croppedStreak(Drift,cropped));
        cropped.q={1,1};
        assert(croppedStreak(Mote,cropped));
        cropped.q.hi=1.001;
        assert(!croppedStreak(Mote,cropped));
        cropped.q={.024,.51};
        cropped.u.lo=-.55;
        assert(!croppedStreak(Mote,cropped));

        light::Bounds near;
        assert(!near.add(150,300,1.05,.5,.5,1,1,1,1,1));
        assert(near.add(150,300,1.05,.5,.5,1,1,1,1,1,true));
        assert(!near.add(150,300,1.51,.5,.5,1,1,1,1,1,true));
        near.q={.43,1.0595};
        near.u={.0005,.9995};
        near.v={.08369,.91629};
        near.points=6;
        assert(croppedStreak(Drift,near) && !croppedStreak(Mote,near));
        near.q.hi=.98;
        assert(croppedStreak(Drift,near));
        near.q.hi=1.452;
        near.u.lo=.0015;
        assert(!croppedStreak(Drift,near));
        near.edges=2;
        assert(croppedStreak(Drift,near));
        near.q.hi=1.51;
        assert(!croppedStreak(Drift,near));
        near.q={1.01,1.2};
        assert(!croppedStreak(Drift,near));
    }
    assert(!identify(dust,16,true).pass);
    auto transientTest=[](materials::Key k, Pass pass) {
        assert(identify(k,2,true).pass==pass && !canHold(pass));
        assert(!identify(k,2,false).pass && !identify(k,65,true).pass);
        assert(!identify(k,0,true).pass && identify(k,64,true).pass==pass);
        k.height/=2; assert(!identify(k,2,true).pass);
        k.width/=2; assert(!identify(k,2,true).pass);
        k.width*=2; k.height*=2;
        k.format=4; assert(!identify(k,2,true).pass);
        k.format=5; ++k.palette; assert(!identify(k,2,true).pass);
        --k.palette; k.tag=0; assert(!identify(k,2,true).pass);
    };
    for (auto f : transients) transientTest({f.tag,f.palette,f.extent,f.extent,5},f.pass);
    const materials::Key pressure={0xdd961d72f20c81d8ULL,0x4fb6b27c,64,64,5};
    assert(identify(pressure,95,true).pass==Shell);
    assert(!identify(pressure,31,true).pass && !identify(pressure,161,true).pass);
    assert(!identify(pressure,95,false).pass && !canHold(Shell));
    Effect surface={Shell};
    assert(radial(surface,180,80,420,320,113.,131.,0));
    assert(surface.centerX==300 && surface.centerY==200 && surface.radius==120);
    assert(!radial(surface,180,80,420,320,113.,113.,0));
    assert(!radial(surface,180,80,420,320,113.,131.,1));
    assert(!radial(surface,180,80,485,320,113.,131.,0));
    assert(!radial(surface,180,80,420,320,44.,131.,0));
    assert(!radial(surface,180,80,420,320,131.,113.,0));
    for (uint64_t tag : fronts) {
        materials::Key k{tag,0x4fb6b27c,64,64,5};
        assert(identify(k,8,true).pass==Front && !canHold(Front));
        assert(!identify(k,16,true).pass && !identify(k,8,false).pass);
        ++k.palette; assert(!identify(k,8,true).pass);
        Effect ring={Front};
        assert(radial(ring,180,80,420,320,131.,131.,0));
        assert(!radial(ring,180,80,420,320,113.,131.,0));
    }
    for (uint64_t key : embers) {
        transientTest({key,0x4921afa9,32,32,5},Cinder);
        assert(identify({key,0x4921afa9,32,32,5},2,true).phase==0);
    }
    for (auto p : {Mote,Drift,Veil,Glint,Beacon,Tunnel,Wake}) assert(canHold(p));
    for (auto p : {Other,Sun,Corona,Count}) assert(!canHold(p));
    const materials::Key disk{0x3cb6df30f3075f98ULL,0x24057737,128,128,5};
    const materials::Key rays{0x894f8343075a77b9ULL,0x24057737,128,128,5};
    assert(identify(disk,2,false).pass==Sun && !identify(disk,2,true).pass);
    assert(identify(rays,4,true).pass==Corona && !identify(rays,4,false).pass);
    struct Point { float ax,ay,az,bx,by,bz,cx,cy,cz; } v{20,70,0,40,50,0,40,70,0};
    struct Tint { float ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; } c{1,1,1,1,1,1,1,1,1,1,1,1};
    struct UV { float as,at,aoow,bs,bt,boow,cs,ct,coow; } t{0,0,2,2,0,2,2,2,2};
    light::Bounds b;
    assert(!b.collect(&v,&c,&t,1));
    assert(b.collect(&v,&c,&t,1,true));
    assert(b.u.width()==1 && b.v.width()==1 && b.x.width()==20);
    v.cz=.001f;
    assert(!b.collect(&v,&c,&t,1,true));
    v.cz=0;
    t.boow=0;
    assert(!b.collect(&v,&c,&t,1,true));
}

void softContact() {
    materials::Key key{0x4b77191f1ef2d154ULL,0,128,128,2};
    assert(yard::shadow(key,2) && yard::shadow(key,3));
    assert(!yard::shadow(key,1) && !yard::shadow(key,9));
    ++key.format; assert(!yard::shadow(key,2));
    --key.format; ++key.palette; assert(!yard::shadow(key,2));
    --key.palette; ++key.tag; assert(!yard::shadow(key,2));
    shape::Map map={};
    shape::Level level;
    assert(!contact::stamp(level,map));
    shape::Part part={};
    auto vertex=[](float x,float y,float z) {
        shape::Vertex v={};
        v.position[0]=x; v.position[1]=y; v.position[2]=z;
        return v;
    };
    part.vertices={vertex(-3,1,-2),vertex(3,4,-2),vertex(3,2,4),vertex(-3,0,4)};
    part.indices={0,1,2,0,3,2};  // Opposite winding.
    level.parts.push_back(part);
    assert(contact::stamp(level,map));
    assert(map.width==contact::side && map.height==contact::side);
    assert(map.rgba.size()==4*contact::pixels);
    auto at=[&](int x,int y,int channel) {
        return map.rgba[4*((contact::side/2+y)*contact::side+contact::side/2+x)+channel];
    };
    assert(at(0,0,0)==255 && at(0,0,1)==255 && !at(0,0,2) && at(0,0,3)==255);
    assert(at(0,39,0)==255 && at(0,-39,0)==0);
    assert(at(0,-32,0)==0 && at(0,-32,1)>0);
    assert(at(0,-25,0)>0 && at(0,-25,0)<255);
    assert(!at(0,100,1) && !at(0,-100,1) && !at(-159,0,1));
    auto initial=map.rgba;
    auto& src=level.parts[0];
    src.surface.blend=1; assert(!contact::stamp(level,map));
    src.surface.blend=0; src.indices.push_back(2); assert(!contact::stamp(level,map));
    src.indices.back()=99; src.indices.resize(9); assert(!contact::stamp(level,map));
    src.indices=part.indices; src.vertices[0].position[2]=32;
    assert(!contact::stamp(level,map));
    src.vertices[0].position[2]=std::numeric_limits<float>::infinity();
    assert(!contact::stamp(level,map));
    assert(map.rgba==initial);
}

void distantSweep() {
    using namespace sable;
    struct Viewpoint {
        unsigned mask, batches, points;
        double depth, heightAtCenter, width, height;
        Vec forward;
    };
    for (const Viewpoint& shot : {
        Viewpoint{farMask,8,516,177,.02,5.4,7.16,{-.51,-.65,.55}},
        Viewpoint{crossing,10,753,145,.08,6.9,5.55,{-.78,-.52,.35}},
        Viewpoint{farMask,8,516,177,.63,5.4,7.16,{-.51,-.65,.55}},
        Viewpoint{crossing,10,768,122,.65,5.5,7.11,{-.53,-.65,.54}},
        Viewpoint{broadside,11,702,109,.47,8.9,4.29,{-.99,.14,-.07}},
        Viewpoint{middleMask,10,696,97,.74,6.8,5.45,{-.69,.55,-.47}}
    }) {
        const Vec f=orbit::normalized(shot.forward);
        const Vec up=orbit::normalized({0,std::fabs(f.z),std::fabs(f.y)});
        const bool moving=shot.heightAtCenter>.60 && shot.forward.z>0;
        const Vec center={moving ? .05 : -.67,shot.heightAtCenter,-shot.depth};
        const Vec b=center-f*(size*nozzle-.08)+up*(size*height+.081);
        Candidate c{};
        c.palette=flight;
        c.batches=shot.batches;
        c.nose=sample(b+f*6.26);
        c.drive=sample(b);
        c.pod=sample(b+f*3.1-up*1.76);
        c.brace=sample(b+f*4.08);
        c.post=sample(b+f*4.15);
        const double z=focal/shot.depth;
        const double middle=moving ? -.08 : -.86;
        c.envelope.add(centerX+(middle-shot.width*.5)*z,centerY-shot.height*z*.5,1/(shot.depth+3.2));
        c.envelope.add(centerX+(middle+shot.width*.5)*z,centerY+shot.height*z*.5,1/(shot.depth-2.1));
        c.envelope.points=shot.points;
        Frame pose{};
        auto observe=[&](const Candidate& v) {
            return fit(v,shot.mask,false,pose,false,true,true);
        };
        assert(observe(c));
        assert((pose.origin-center).length()<.0001 && (pose.forward-f).length()<.0001);
        assert(pose.support==Handoff && pose.hull==Hull::Sable);
        assert(!fit(c,shot.mask,false,pose,false,true,false));
        assert(!fit(c,shot.mask,false,pose,false,false,true));
        assert(!fit(c,shot.mask,true,pose,false,true,true));
        assert(!fit(c,shot.mask,false,pose,true,true,true));
        assert(!fit(c,shot.mask|1,false,pose,false,true,true));
        Candidate other=c;
        other.envelope.edge=true;
        assert(!observe(other));
        other=c; other.envelope.x0-=25;
        assert(!observe(other));
        other=c; other.brace=sample(b+f*6.0);
        assert(!observe(other));
        other=c; other.drive.batches=2;
        assert(!observe(other));
        other=c; other.backgroundQ=c.envelope.q0;
        assert(!observe(other));
        other=c; other.palette=salvage;
        assert(!observe(other));
    }
}

// Project independent synthetic anchors. Never seed a pose from history.
void movingMako() {
    using namespace sable;
    Frame pose{};
    auto ship=[](Vec o,Vec f,Vec u,double span,double along,double drop,
                 double brace,double post,unsigned batches) {
        Candidate c{};
        c.palette=flight;
        c.batches=batches;
        const Vec b=o-f*(size*nozzle-.08)+u*(size*height+.081);
        c.drive=sample(b);
        c.nose=sample(b+f*span);
        c.pod=sample(b+f*along-u*drop);
        c.brace=sample(b+f*brace);
        c.post=sample(b+f*post);
        return c;
    };
    auto bounds=[](double d,double x,double y,double w,double h,double nearExtent,
                   double farExtent,unsigned points) {
        Region e;
        e.add(centerX+(x-w*.5)*focal/d,centerY+(y-h*.5)*focal/d,1/(d+farExtent));
        e.add(centerX+(x+w*.5)*focal/d,centerY+(y+h*.5)*focal/d,1/(d-nearExtent));
        e.points=points;
        return e;
    };
    auto tilt=[](Vec f){ return orbit::normalized({0,-f.z,f.y}); };
    const Vec f=orbit::normalized({.09,.05,-1});
    auto middle=ship({0,.31,-120},f,tilt(f),6.16,2.60,1.34,3.66,3.94,10);
    middle.nose.points=48; middle.drive.points=45; middle.brace.points=249;
    middle.post.points=81; middle.pod.points=48;
    middle.envelope=bounds(120,0,.18,4.8,2.64,4,5.25,672);
    RearView context{1};
    for (int i=0;i<16;++i) {
        assert(rear(middle,middleMask,pose,context.remaining!=0));
        assert(pose.scale==size && pose.support==RearZoom);
        context.advance(true,(pose.support&RearZoom)!=0);
    }
    assert(!rear(middle,middleMask,pose,false));
    middle.post.points=78;
    assert(!rear(middle,middleMask,pose,true));
    middle.post=sample(middle.drive.estimate()+f*3.44);
    middle.post.points=78;
    assert(rear(middle,middleMask,pose,true));
    middle.backgroundQ=middle.envelope.q0;
    assert(!rear(middle,middleMask,pose,true));

    const Vec z=orbit::normalized({-.08,.05,-1});
    auto nearShip=ship({-.14,.2,-70},z,tilt(z),6.28,4.12,1.3,6.66,-.18,13);
    nearShip.nose.points=72; nearShip.drive.points=36; nearShip.brace.points=15;
    nearShip.post.points=45; nearShip.pod.points=30;
    nearShip.envelope=bounds(70,-.18,.29,4.75,2.64,4.18,5.1,960);
    assert(fit(nearShip,0x1fff,false,pose,false,true));
    assert(!fit(nearShip,0x1fff,false,pose));
    nearShip.envelope.x0-=5;
    assert(!fit(nearShip,0x1fff,false,pose,false,true));

    const Vec axis=orbit::normalized({-.91,-.37,.17});
    const Vec top=orbit::normalized(axis.cross(Vec{-.09,.6,.8}).cross(axis));
    auto pass=ship({-.96,-.05,-100},axis,top,6.26,3.18,1.75,4.1,4.3,10);
    pass.envelope=bounds(100,-1.43,.56,8.4,5.2,1.1,2.7,798);
    assert(fit(pass,crossing,false,pose,false,true,true) && pose.support==Handoff);
    assert(!fit(pass,crossing,false,pose,false,true));
    pass.envelope.q1=1./97;
    assert(!fit(pass,crossing,false,pose,false,true,true));

    const Vec origin{-1.17,.42,-78};
    auto beam=ship(origin,{-1,0,0},orbit::normalized({0,.53,.85}),6.32,4.14,1.56,6.53,-.2,15);
    beam.envelope=bounds(78,-1.55,.3,9.15,4.25,.95,2.6,1035);
    assert(fit(beam,0x7fff,false,pose,false,true,true));
    assert(pose.support==Handoff && pose.scale==size && (pose.origin-origin).length()<1.e-6);
    assert(!fit(beam,0x7fff,false,pose,false,true));
    beam.envelope.x1-=8;
    assert(!fit(beam,0x7fff,false,pose,false,true,true));

    const Vec quarter=orbit::normalized({-.8,.45,-.4});
    const Vec vertical=orbit::normalized(quarter.cross(Vec{.02,.68,.73}).cross(quarter));
    auto rise=ship({-.91,1.1,-63},quarter,vertical,6.28,4.15,1.56,6.49,-.25,13);
    rise.envelope=bounds(63,-1,-.61,7.4,4.95,2.2,3.05,1020);
    assert(fit(rise,0x1fff,false,pose,false,true,true) && pose.support==Handoff);
    assert(!fit(rise,0x1fff,false,pose,false,true));
    rise.drive.edge=true;
    assert(!fit(rise,0x1fff,false,pose,false,true,true));

    const Vec aft=orbit::normalized({-.52,.16,-.84});
    const Vec up=orbit::normalized(aft.cross(Vec{.1,.99,.13}).cross(aft));
    auto crop=ship({.24,.16,-7.5},aft,up,6.27,4.29,1.47,6.62,0,13);
    crop.envelope.add(105,150,1./12);
    crop.envelope.add(639,479,1./4.05);
    crop.envelope.points=909;
    crop.nose.points=72; crop.drive.points=18; crop.brace.points=15;
    crop.pod.points=30;
    crop.post.add(639,260,crop.envelope.q1);
    crop.post.points=33;
    crop.post.q0=1/(-2*crop.drive.estimate().z-4.05);
    assert(fit(crop,0x1fff,false,pose,false,true) && pose.support==(RearZoom|Edge));
    assert(airframe::centerDepth(pose,-pose.origin.z));
    crop.drive.edge=true;
    assert(!fit(crop,0x1fff,false,pose,false,true));
}

void rearZoom() {
    using namespace sable;
    const materials::Key lamp{0xa3ad233b0d78ba2fULL,0x822e6927,64,64,5};
    assert(light::berthLight(lamp,2) && light::berthLight(lamp,3));
    assert(!light::berthLight(lamp,1) && !light::berthLight(lamp,4));
    DepthGrid grid{};
    assert(grid.mark({110,9,238,131,.0084,.0084}));
    assert(grid.behind(Box{302,218,335,259,.006,.0062}));
    assert(!grid.behind(Box{228,119,335,259,.006,.0062}));
    RearView recent;
    recent.advance(true,true);
    for (unsigned i=0;i<7;++i) recent.advance(true,false);
    assert(recent.remaining==1);
    recent.advance(true,false);
    assert(!recent.remaining);
    recent.advance(false,true);
    assert(!recent.remaining);
    for (unsigned mask:{farMask,middleMask,0x1fffu,0xfffu}) {
        const bool wide=mask>0xffff, close=mask==0x1fff;
        const double d=mask==farMask ? 250 : wide ? 125 : close ? 6.1 : 42;
        const double q=focal/d;
        const Vec f=orbit::normalized({0,.17,-1}), u{0,-f.z,f.y};
        const Vec origin{wide ? -.13 : 0,.22,-d};
        const Vec b=origin-f*(size*nozzle-.08)+u*(size*height+.081);
        Candidate c{};
        c.palette=flight;
        c.batches=mask==farMask ? 8 : wide ? 10 : close ? 13 : 12;
        c.nose=sample(b+f*(wide ? 6.14 : 6.28));
        c.drive=sample(b);
        c.brace=sample(b+f*(wide ? 4.03 : 6.65));
        c.post=sample(b+f*(wide ? 3.90 : -.16));
        c.pod=sample(b+f*(wide ? 2.78 : 4.10)-u*1.43);
        c.brace.points=wide ? 177 : 15;
        c.nose.points=wide ? 36 : 69;
        c.pod.points=mask==farMask ? 42 : wide ? 54 : 24;
        c.drive.points=36;
        c.post.points=mask==farMask ? 57 : wide ? 99 : 33;
        c.envelope.add(centerX+(origin.x-2.34)*q,close ? 130. : centerY-1.20*q,
                       1/(d+(wide ? 5.34 : 5.2)));
        c.envelope.add(centerX+(origin.x+2.34)*q,close ? 479. : centerY+1.62*q,
                       1/(d-(wide ? 4.02 : 4.18)));
        c.envelope.points=mask==farMask ? 474 : wide ? 630 : 906;
        Frame pose{};
        assert(rear(c,mask,pose,true) && (pose.support&RearZoom));
        assert((pose.origin-origin).length()<1.e-6 && pose.hull==Hull::Sable);
        assert(bool(pose.support&Chase)==!wide);
        assert(airframe::centerDepth(pose,d));
        assert(!airframe::centerDepth(pose,5.96));
        assert(!rear(c,mask,pose,false));
        assert(!rear(c,mask^1,pose,true));
        auto changed=c;
        changed.palette=salvage;
        assert(!rear(changed,mask,pose,true));
        changed=c; changed.post={};
        assert(!rear(changed,mask,pose,true));
        changed=c; changed.nose.edge=true;
        assert(!rear(changed,mask,pose,true));
        changed=c; changed.drive.batches=2;
        assert(!rear(changed,mask,pose,true));
        changed=c; changed.backgroundQ=c.envelope.q0;
        assert(!rear(changed,mask,pose,true));
        changed=c; changed.envelope.x0-=q*.65;
        assert(!rear(changed,mask,pose,true));
        if (mask==middleMask) {
            const Vec z=orbit::normalized({0,.02,-1}), y{0,-z.z,z.y};
            const Vec lampBase=origin-z*(size*nozzle-.08)+y*(size*height+.081);
            auto level=c;
            level.envelope.q0=1/(d+5.24);
            level.drive=sample(lampBase);
            level.nose=sample(lampBase+z*6.17);
            level.brace=sample(lampBase+z*3.67);
            level.pod=sample(lampBase+z*2.56-y*1.34);
            level.post=sample(lampBase+z*3.43);
            level.pod.points=48; level.post.points=72;
            assert(rear(level,mask,pose,true));
            level.post.points=75;
            level.envelope.q0=1/(d+4.56);
            assert(!rear(level,mask,pose,true));
            level.brace=sample(lampBase+z*3.34);
            assert(rear(level,mask,pose,true));
            level.post.points=99;
            assert(!rear(level,mask,pose,true));
        }
        if (!close) continue;
        materials::Key jet{0xe79f86553aef16c8ULL,flight,32,32,5};
        assert(drive::croppedBell(pose,jet,flight,18)==drive::Jet);
        assert(!drive::croppedBell(pose,jet,flight,24));
        auto plain=pose;
        plain.support=Chase;
        assert(!drive::croppedBell(plain,jet,flight,18));
        assert(!airframe::centerDepth(plain,d));
        drive::Sample s;
        s.points=54; s.edges=6; s.bottom=6;
        s.start=.12; s.end=1.68; s.closest=.24; s.farthest=1.77;
        s.radius=.66; s.lastEdge=1.61;
        assert(s.clippedBell(drive::Jet) && !s.clippedBell(drive::Halo));
        --s.bottom;
        assert(!s.clippedBell(drive::Jet));
        s.bottom=s.edges; s.points=39; s.end=.32; s.farthest=.97;
        assert(s.clippedBell(drive::Halo) && !s.clippedBell(drive::Jet));
    }
}

void clippedMako() {
    using namespace sablepass;
    const materials::Key jet{0xe79f86553aef16c8ULL,sable::passage,32,32,5};
    assert(identify(jet,18)==drive::Jet && !identify(jet,22));
    Candidate c{};
    c.batches=3;
    c.palette=sable::passage;
    c.envelope.add(515,210,1./9.9);
    c.envelope.add(639,329,1./8.1);
    c.envelope.points=99;
    c.drive=sample({3.7,-.44,-8.93});
    c.drive.points=18;
    c.post=sample({3.39,-.31,-8.83});
    c.post.points=30;
    assert(eligible(c,0x442,true));
    assert(!eligible(c,0x442,false) && !eligible(c,0x642,true));
    auto light=[](Vec center,Vec size,int n,int edges) {
        light::Bounds b{};
        b.dx={center.x-size.x*.5,center.x+size.x*.5};
        b.dy={center.y-size.y*.5,center.y+size.y*.5};
        b.dz={center.z-size.z*.5,center.z+size.z*.5};
        b.q={-1/b.dz.lo,-1/b.dz.hi};
        b.points=3*n;
        b.edges=edges;
        b.r=b.g=b.b={.87,.87};
        b.a={1,1};
        return b;
    };
    auto halo=light({3.4,-.34,-9.3},{1.07,1.05,.26},4,0);
    auto shaft=light({2.33,-.15,-9.58},{3.,.93,1.8},12,0);
    Flyby cross;
    Frame pose{};
    assert(cross.observe(drive::Halo,halo));
    assert(!cross.observe(drive::Halo,halo) && !cross.fit(c,0x442,true,pose));
    auto other=shaft; other.g={0,0};
    assert(!cross.observe(drive::Jet,other));
    assert(cross.observe(drive::Jet,shaft));
    assert(!cross.observe(drive::Jet,shaft));
    assert(!cross.fit(c,0x442,false,pose));
    assert(cross.fit(c,0x442,true,pose));
    assert(pose.hull==Hull::Sable && (pose.support&Corridor));
    assert(pose.forward.x>.86 && std::fabs(pose.up.length()-1)<1.e-6);
    assert(airframe::centerDepth(pose,7.85) && !airframe::centerDepth(pose,7.15));
    c.post={};
    assert(!cross.fit(c,0x442,true,pose));
    auto cut=light({4.42,-.4,-10.74},{1.7,.41,.82},18,30);
    cut.x={540,639}; cut.y={240,284};
    assert(trail(cut,true,true,pose));
    assert(!trail(cut,false,true,pose) && !trail(cut,true,false,pose));
    cut.x.hi=638;
    assert(!trail(cut,true,true,pose));
    cut.x.hi=639; cut.edges=0;
    assert(!trail(cut,true,true,pose));
}

void beforeTunnel() {
    Frame pose{};
    for (unsigned mask:{sable::approaching,sable::crossing,0x77ffu,0x7fffu,0x3fffu,0x1fffu}) {
        const bool wide=mask>=0x10000;
        const double d=wide ? 120 : 72;
        const Vec f=orbit::normalized(wide ? Vec{.35,-.05,.94} : Vec{.64,.04,-.77});
        const Vec up=orbit::normalized(f.cross(Vec{0,1,0}.cross(f)));
        const Vec b=Vec{-.46,wide ? .53 : .3,-d}-f*(sable::size*sable::nozzle-.08)+
                    up*(sable::size*sable::height+.081);
        Candidate c{};
        c.palette=sable::flight;
        c.batches=wide ? (mask==sable::approaching ? 9 : 10) :
                  mask==0x7fff ? 15 : mask==0x1fff ? 13 : 14;
        c.nose=sample(b+f*(wide ? 6.45 : 6.31));
        c.drive=sample(b);
        c.post=sample(b+f*(wide ? 4.4 : .21));
        c.brace=sample(b+f*(wide ? 3.92 : 6.39));
        c.pod=sample(b+f*(wide ? 3.82 : 4.16)-up*1.36);
        for (unsigned j=0;j<(wide ? 390u : 477u);++j) {
            c.envelope.add(wide ? 304 : 277,233,1./(d+4));
            c.envelope.add(wide ? 333 : 360,248,1./(d-4));
        }
        assert(sable::fit(c,mask,false,pose,true));
        assert(pose.hull==Hull::Sable && (pose.forward-f).length()<.0001);
        assert(!sable::fit(c,mask,false,pose));
        assert(!sable::fit(c,mask,true,pose,true));
        assert(!sable::fit(c,mask^1,false,pose,true));
        c.post={};
        assert(!sable::fit(c,mask,false,pose,true));
    }
    // Farpost, first nine-call view after the coarsest hull. Bounds only.
    Candidate c{};
    c.palette=sable::flight;
    c.batches=9;
    c.nose={320.188,237.500,.0060658744,324.062,238.750,.0061279307,42,1};
    c.drive={312.625,235.875,.0058389837,317.375,237.188,.0059095556,9,1};
    c.pod={309.375,241.750,.0059967875,329.688,245.000,.0060516703,57,1};
    c.brace={309.375,236.562,.0058706691,329.688,245.812,.0061604972,261,1};
    c.post={313.125,236.125,.0059551494,325.625,241.188,.0060965121,102,1};
    c.envelope={309.375,235.312,.0058389837,329.688,246.250,.0061604972,765,9};
    assert(sable::fit(c,sable::approaching,false,pose,true));
    assert(pose.forward.z>.955 && pose.forward.z<.965);
    assert(!sable::fit(c,sable::approaching,false,pose,false));
    c.brace.points-=3;
    assert(!sable::fit(c,sable::approaching,false,pose,true));
}

void throughTunnel() {
    Frame pose{};
    for (const unsigned mask:{0x73ffu,0x77ffu,0x1fffu,sable::middleMask}) {
        const bool near=mask==0x73ffu || mask==0x77ffu;
        const bool hidden=mask==0x73ffu, far=mask==sable::middleMask;
        const double d=near ? 28 : far ? 125 : 69;
        const Vec center=near ? Vec{0,.37,-d} : Vec{2.7,.64,-d};
        const Vec f=near ? orbit::normalized({.17,-.165,.97}) :
                         orbit::normalized({.14,.08,-.98});
        const Vec across=orbit::normalized(Vec{0,1,0}.cross(f));
        const Vec up=f.cross(across);
        const Vec b=center-f*(sable::size*sable::nozzle-(hidden ? 0 : .08))+
            up*(sable::size*sable::height+(hidden ? .189 : .081));
        Candidate ship{};
        ship.palette=sable::passage;
        ship.batches=far ? 10 : mask==0x77ffu ? 14 : 13;
        ship.nose=sample(b+f*(hidden ? 6.5 : far ? 6.15 : 6.32));
        ship.pod=sample(b+f*(far ? 2.64 : hidden ? 4.32 : 4.18)-up*1.37);
        ship.brace=far ? sample(center+f*.68) : ship.nose;
        ship.post=far ? sample(center-f*.86) : sample(b+up*(hidden ? 0. : .21));
        if (!hidden) ship.drive=sample(b);
        const double x=centerX+center.x*focal/d, y=centerY-center.y*focal/d;
        const double rx=(near ? 2.54 : 2.4)*focal/d, ry=(near ? 1.7 : 1.33)*focal/d;
        for (int j=0;j<(near ? 528 : far ? 330 : 475);++j) {
            ship.envelope.add(x-rx,y-ry,1./(d+4.2));
            ship.envelope.add(x+rx,y+ry,1./(d-5.1));
        }
        assert(sable::transit(ship,mask,pose));
        assert(pose.hull==Hull::Sable && (pose.origin-center).length()<.001);
        assert(!sable::fit(ship,mask,true,pose) && !sable::fit(ship,mask,false,pose,true));
        assert(!sable::transit(ship,mask^16,pose));
        Candidate other=ship;
        other.envelope.edge=true;
        assert(!sable::transit(other,mask,pose));
        other=ship; other.batches++;
        assert(!sable::transit(other,mask,pose));
        other=ship; other.palette=sable::flight;
        assert(!sable::transit(other,mask,pose));
        other=ship; other.backgroundQ=ship.envelope.q0;
        assert(!sable::transit(other,mask,pose));
        other=ship; other.post={};
        assert(!sable::transit(other,mask,pose));
        other=ship; other.pod=other.brace;
        assert(!sable::transit(other,mask,pose));
        if (mask==0x77ffu) {
            auto& drive=ship.drive;
            drive.points=3;
            drive.x0-=5; drive.x1+=5;
            assert(sable::transit(ship,mask,pose));
            drive.x0+=5;
            assert(!sable::transit(ship,mask,pose));
        }
    }
}

void sideClippedMako() {
    const materials::Key jet{0xe79f86553aef16c8ULL,sable::flight,32,32,5};
    const unsigned lit=drive::Halo|drive::fullSableHalo;
    for (int sign:{-1,1}) {
        const Vec f{-double(sign),0,0}, u{0,1,0};
        Frame pose{{0,0,-10},u.cross(f),u,f,sable::size,0,0,{},Hull::Sable};
        const auto p=drive::reference(pose);
        const auto accepts=[&](materials::Key k,long n,unsigned seen) {
            return drive::sideJet(pose,sable::flight,seen,k,n,false);
        };
        assert(!accepts(jet,14,lit) && !accepts(jet,19,lit));
        assert(!accepts(jet,18,drive::Halo) && !accepts(jet,18,lit|drive::Jet));
        for (auto bad:{materials::Key{jet.tag+1,sable::flight,32,32,5},
                       materials::Key{jet.tag,sable::passage,32,32,5},
                       materials::Key{jet.tag,sable::flight,16,16,5},
                       materials::Key{jet.tag,sable::flight,32,16,5},
                       materials::Key{jet.tag,sable::flight,32,32,11}})
            assert(!accepts(bad,18,lit));
        for (int n=15;n<=18;++n) {
            assert(accepts(jet,n,lit) && !drive::identify(jet,sable::flight,n));
            const double q=-1/p.z;
            const double root=centerX+focal*p.x*q, edge=centerX+sign*319.;
            auto sample=[&](double x,double y) {
                drive::Sample s;
                for (int i=0;i<n;++i) {
                    assert(s.add(pose,root,220,q,.6,.6,.6,1));
                    assert(s.add(pose,root,260,q,.6,.6,.6,1));
                    assert(s.add(pose,x,y,q,.6,.6,.6,1));
                }
                return s;
            };
            auto cut=sample(edge,240);
            assert(cut.clippedSideJet() && !cut.belongs(drive::Jet,false,true));
            assert(!cut.clippedBell(drive::Jet) && !cut.clippedOrbitJet());
            assert(!sample(edge-sign,240).clippedSideJet());
            assert(!sample(640-edge,240).clippedSideJet());
            assert(!sample(edge,479).clippedSideJet());
            assert(!sample(edge,340).clippedSideJet());
            cut.firstEdge=.01;
            assert(!cut.clippedSideJet());
            cut.firstEdge=cut.lastEdge;
            cut.end=cut.lastEdge+1;
            assert(!cut.clippedSideJet());
        }
        // On the move from F1 to F2, a verified handoff is valid
        // only inside the same short window as the original fit.
        pose.support=Handoff;
        assert(!accepts(jet,18,lit));
        assert(drive::sideJet(pose,sable::flight,lit,jet,18,true));
        pose.support=Chase|RearZoom;
        assert(!drive::sideJet(pose,sable::flight,lit,jet,18,true));
        assert(!accepts(jet,18,lit));
        pose.support=0;
        pose.hull=Hull::Kite;
        assert(!accepts(jet,18,lit));
        pose.hull=Hull::Sable;
        pose.origin.z=-30;
        assert(!accepts(jet,18,lit));
    }
}

void singleDriveStudy() {
    sideClippedMako();
    beforeTunnel();
    distantSweep();
    movingMako();
    rearZoom();
    clippedMako();
    throughTunnel();
    // A fictitious turntable with a central lamp, pilot mark and low support.
    Frame pose{};
    for (int i=0; i<72; ++i) {
        const double t=6.283185307179586*i/72;
        const Vec f{std::sin(t),0,std::cos(t)}, up{0,1,0};
        const Vec b=Vec{0,.3,-62.5}-f*3.1;
        Candidate card{};
        card.palette=sable::flight;
        card.batches=14;
        card.nose=sample(b+f*6.33,personnel);
        card.brace=sample(b+f*6.45,personnel);
        card.drive=sample(b,personnel);
        card.pod=sample(b+f*4.14-up*1.31,personnel);
        card.post=sample(b-f*.10+up*.16,personnel);
        for (unsigned n=0; n<500; ++n) {
            card.envelope.add(400,327,1./135);
            card.envelope.add(490,360,1./117);
        }
        const unsigned mask=(1u<<14)-1;
        assert(sable::fit(card,mask,true,pose));
        assert(pose.hull==Hull::Sable && pose.view.units==2 && pose.up.y>.999);
        assert((pose.forward-f).length()<.001);
        assert((pose.world(0,sable::height,-sable::nozzle)-b).length()<.14);
        assert(!sable::fit(card,mask,false,pose));
        for (int k=0; k<10; ++k) assert(!sable::fit(card,mask^(1u<<k),true,pose));
        card.drive={};
        assert(sable::fit(card,mask^(1u<<10),true,pose));
        card.pod=card.nose;
        assert(!sable::fit(card,mask,true,pose));
    }
    {
        sable::OpenSky sky;
        sky.sample(300,1,0);
        sky.sample(300,479,.03);
        sky.sample(640,479,0);
        assert(!sky.full());
        sky.sample(439,479,0);
        assert(sky.full());
        sky={};
        sky.sample(1,61,0);
        sky.sample(638,419,0);
        assert(!sky.full());
        sable::Bars bars;
        assert(!bars.valid());
        assert(bars.add(1,61,0) && bars.add(638,419,0) && bars.valid());
        assert(!bars.add(319,0,0) && !bars.add(32,92,.01));
        const materials::Key approach{0x098ec6eff2b2e77aULL,0x68c69c46,128,128,5};
        assert(!bars.add(1,1,0) && !bars.add(639,479,0));
        for (int y : {2,7,28,39,44,46,49,52,54,55,56,57,58,59}) {
            sable::Bars entering;
            assert(entering.add(1,y,0) && entering.add(639,480-y,0));
            assert(entering.transition(approach) && !entering.valid());
            assert(entering.transition({0xf3d629e48f19fe88ULL,0x0273f3c2,128,128,5}));
            auto unrelated=approach;
            unrelated.palette++;
            assert(!entering.transition(unrelated));
            entering.top-=1;
            assert(!entering.transition(approach));
        }
        assert(!bars.transition(approach));
        sable::Bars narrow;
        assert(narrow.add(101,61,0) && narrow.add(148,419,0) && !narrow.valid());
        unsigned seen=0;
        for (const auto& p:sable::outlying) {
            const materials::Key k{p.tag,sable::flight,p.w,p.h,5};
            const unsigned field=sable::outlyingBit(k);
            assert(field && !(seen&field) && !sable::bit(k));
            assert(!sable::outlyingBit({p.tag,sable::berth,p.w,p.h,5}));
            assert(!sable::outlyingBit({p.tag,sable::flight,p.w,p.h,11}));
            seen|=field;
        }
        assert(seen==(0x7ffu<<16));
        for (bool farLevel: {false,true}) {
            const unsigned mask=farLevel ? sable::farMask : sable::middleMask;
            const double d=farLevel ? 200 : 115;
            const Vec f{-.6,0,-.8}, u{0,1,0}, b=Vec{-3,.48,-d}-f*3;
            Candidate c{};
            c.batches=farLevel ? 8 : 10;
            c.palette=sable::flight;
            c.nose=sample(b+f*6.28);
            c.drive=sample(b);
            c.pod=sample(b+f*3.4-u*1.49);
            c.post=sample(b+f*4.12);
            c.brace=sample(b+f*3.97);
            for (int i=0;i<(farLevel ? 250 : 320);++i) {
                c.envelope.add(240,222,1/(d+4));
                c.envelope.add(330,256,1/(d-4));
            }
            assert(!sable::fit(c,mask,false,pose));
            assert(!sable::fit(c,mask,true,pose,true));
            assert(sable::fit(c,mask,false,pose,true));
            assert(pose.hull==Hull::Sable && pose.up.y>.99 && !pose.support);
            assert(!sable::fit(c,mask|4,false,pose,true));
            for (unsigned i=16;i<27;++i) assert(!sable::fit(c,mask^(1u<<i),false,pose,true));
            c.backgroundQ=1/d;
            assert(!sable::fit(c,mask,false,pose,true));
            c.backgroundQ=0;
            c.pod=c.post;
            assert(!sable::fit(c,mask,false,pose,true));
        }
        const materials::Key low{0x9db0e7769d6d25f9ULL,sable::flight,16,16,5};
        assert(drive::identify(low,sable::flight,6)==drive::Halo);
        assert(!drive::identify(low,sable::flight,6,true));
        assert(drive::identify(low,sable::flight,12)==drive::Halo);
        assert(!drive::identify(low,sable::flight,12,true));
        assert(!drive::identify(low,sable::flight,9));
        assert(!drive::identify(low,sable::salvage,6));
    }
    for (bool departing: {false,true}) {
        Candidate cut{};
        cut.palette=departing ? sable::flight : sable::salvage;
        cut.batches=14;
        const double d=departing ? 55 : 16;
        const Vec f=departing ? Vec{-.8,0,-.6} : Vec{.6,0,.8};
        const Vec u{0,1,0}, b=Vec{departing ? -6.5 : .1,0,-d}-f*3;
        cut.nose=sample(b+f*6.33);
        cut.drive=sample(b);
        cut.post=sample(b+u*.2);
        cut.brace=sample(b+f*6.45);
        cut.pod=sample(b+f*4.11-u*1.36);
        for (int i=0;i<490;++i) {
            cut.envelope.add(198,156,1/(d+5));
            cut.envelope.add(442,321,1/(d-4));
        }
        const unsigned fields=(1u<<14)-1;
        assert(!sable::fit(cut,fields,false,pose));
        assert(sable::fit(cut,fields,false,pose,true));
        assert(pose.hull==Hull::Sable && !pose.support && pose.up.y>.99);
        cut.envelope.edge=true;
        assert(!sable::fit(cut,fields,false,pose,true));
    }
    // The hangar camera moves from the far end of the apron to the front quarter.
    for (double d: {98.,84.,72.,54.,38.,32.}) {
        Candidate dock{};
        dock.palette=sable::berth;
        dock.batches=14;
        const Vec f{.6,0,.8}, u{0,1,0};
        const Vec b=Vec{-1.9,0,-d}-f*3;
        dock.nose=sample(b+f*6.33);
        dock.drive=sample(b);
        dock.post=sample(b+u*.2);
        dock.brace=sample(b+f*6.45);
        dock.pod=sample(b+f*4.11-u*1.36);
        for (int n=0;n<540;++n) {
            dock.envelope.add(262,190,1/(d+5));
            dock.envelope.add(374,302,1/(d-4));
        }
        const unsigned mask=0x7fff^(1u<<11);
        assert(sable::fit(dock,mask,false,pose));
        assert(pose.hull==Hull::Sable && !pose.support);
        assert(!sable::fit(dock,mask,true,pose));
        dock.palette=sable::flight;
        assert(!sable::fit(dock,mask,false,pose));
    }
    // A high pass across the beam only qualifies just after a Mako cabin.
    {
        sable::Departure d;
        d.advance(true,true,false,false);
        assert(d.budget==120);
        for (int i=0;i<119;++i) d.advance(true,false,false,false);
        assert(d.budget==1);
        d.advance(true,false,false,false);
        assert(!d.budget);
        d.advance(true,true,false,false);
        d.advance(true,false,true,false);
        assert(!d.budget);
        d.advance(true,true,false,false);
        d.advance(true,false,false,true);
        assert(!d.budget);
        d.advance(false,true,false,false);
        assert(!d.budget);
        const Vec f{-1,0,0}, u{0,.6,.8}, origin{-.84,.16,-58};
        const Vec b=origin-f*(sable::nozzle*sable::size-.08)+u*(sable::height*sable::size+.081);
        Candidate pass{};
        pass.palette=sable::flight;
        pass.batches=14;
        pass.nose=sample(b+f*6.31);
        pass.drive=sample(b);
        pass.post=sample(b+u*.22);
        pass.brace=sample(b+f*6.51);
        pass.pod=sample(b+f*4.19-u*1.48);
        for (int n=0;n<510;++n) {
            pass.envelope.add(258,220,1./60.8);
            pass.envelope.add(360,272,1./56.6);
        }
        auto valid=[&]{return sable::fit(pass,0x77ff,false,pose,false,true,true);};
        assert(valid() && (pose.support&Handoff) && (pose.origin-origin).length()<1e-7);
        assert(!sable::fit(pass,0x77ff,false,pose,false,true));
        assert(!sable::fit(pass,0x77ff,false,pose,false,false,true));
        assert(!sable::fit(pass,0x77ff,false,pose,true,true,true));
        assert(!sable::fit(pass,0x77ff,true,pose,false,true,true));
        pass.palette=sable::independence;
        assert(!valid());
        pass.palette=sable::flight;
        pass.envelope.edge=true;
        assert(!valid());
        pass.envelope.edge=false;
        pass.envelope.x1+=15;
        assert(!valid());
        pass.envelope.x1-=15;
        pass.drive={};
        assert(!valid());
    }
    // A high, moving switch has a centered bow and then a clipped aft post.
    for (const bool close:{false,true}) {
        const double d=close ? 7.9 : 60;
        const Vec f=orbit::normalized(close ? Vec{-.44,.68,-.59} : Vec{-.53,-.63,.56});
        const Vec u=orbit::normalized({0,std::fabs(f.z),std::fabs(f.y)});
        const Vec origin=close ? Vec{-.49,.47,-d} : Vec{.07,.39,-d};
        const Vec b=origin-f*(sable::nozzle*sable::size-.08)+u*(sable::height*sable::size+.081);
        Candidate c{};
        c.palette=sable::flight;
        c.batches=close ? 13 : 14;
        c.nose=sample(b+f*6.28);
        c.drive=sample(b);
        c.pod=sample(b+f*4.18-u*1.55);
        c.brace=sample(b+f*6.48);
        c.post=sample(b+u*.22);
        if (close) {
            c.envelope.add(86,23,1./12);
            c.envelope.add(531,479,1./5.1);
            c.envelope.points=1008;
            c.post.edge=true;
        } else {
            c.envelope.add(288,201,1./63);
            c.envelope.add(350,282,1./58);
            c.envelope.points=1104;
        }
        const unsigned mask=close ? 0x1fff : 0x77ff;
        auto valid=[&]{return sable::fit(c,mask,false,pose,false,true,true);};
        assert(valid() && pose.support==Handoff && (pose.origin-origin).length()<.001);
        assert(airframe::centerDepth(pose,d) && !airframe::centerDepth(pose,7.15));
        auto ordinary=pose;
        ordinary.support=0;
        assert(!airframe::centerDepth(ordinary,7.9));
        assert(!sable::fit(c,mask,false,pose,false,true,false));
        assert(!sable::fit(c,mask,false,pose,false,false,true));
        assert(!sable::fit(c,mask,true,pose,false,true,true));
        c.envelope.x1+=98;
        assert(!valid());
        c.envelope.x1-=98;
        c.drive.edge=true;
        assert(!valid());
        c.drive.edge=false;
        c.post={};
        assert(!valid());
    }
    // The same profile at the side of an F2 orbit. The rear camera,
    // personnel, hangar and letterbox predicates must reject this angle.
    {
        Candidate side{};
        side.palette=sable::independence;
        side.batches=14;
        const Vec f{1,0,0}, u{0,.9797959,.2}, b{-2.45,.35,-34};
        side.nose=sample(b+f*6.31);
        side.drive=sample(b);
        side.post=sample(b+u*.19);
        side.brace=sample(b+f*6.51);
        side.pod=sample(b+f*4.19-u*1.36);
        for (int n=0;n<480;++n) {
            side.envelope.add(249,218,1./37.7);
            side.envelope.add(393,277,1./30.5);
        }
        auto orbit=[&](unsigned m=0x77ff) {
            return sable::fit(side,m,false,pose,false,true);
        };
        assert(!sable::fit(side,0x77ff,false,pose));
        assert(!sable::fit(side,0x77ff,true,pose,false,true));
        assert(!sable::fit(side,0x77ff,false,pose,true,true));
        assert(orbit() && pose.hull==Hull::Sable && pose.forward.x>.99);
        assert(!orbit(0x7fff) && !orbit(0x7bfd));
        side.envelope.y1+=60;
        assert(!orbit());
        side.envelope.y1-=60;
        side.foregroundQ=side.envelope.q1;
        assert(!orbit());
        side.foregroundQ=0;
        side.drive.points=3;
        assert(orbit());
        side.post.edge=true;
        assert(!orbit());
        side.post.edge=false;
        side.drive={};
        assert(!orbit());
        side.batches=13;
        assert(orbit(0x73ff) && (pose.support&WithoutDrive));
        side.post.invalid=true;
        assert(!orbit(0x73ff));
    }
    {
        Frame flight{{.35,.27,-20},{1,0,0},{0,1,0},{0,0,-1},.485,0,0,{},Hull::Sable};
        glazing::Pane p;
        auto corner=[&](double x,double y,double z,double g) {
            const double d=20+z;
            return p.point(flight,centerX+focal*(.35+x)/d,centerY-focal*(.27+y)/d,
                           1/d,g,g,g,1);
        };
        assert(!corner(0,0,3.12,NAN));
        for (int i=0;i<16;++i) {
            assert(corner(-.32,.05,3.04,0));
            assert(corner(.32,.31,4.00,.5));
        }
        assert(!p.sableWindshield());
        assert(corner(0,.1,3.5,.25));
        assert(p.sableWindshield());
        auto bad=p;
        bad.tint=.021;
        assert(!bad.sableWindshield());
        bad=p; bad.opacity.low=.5;
        assert(!bad.sableWindshield());
        bad=p; bad.along.low-=1; bad.along.high-=1;
        assert(!bad.sableWindshield());
        bad=p; bad.across.high=.24;
        assert(!bad.sableWindshield());
        assert(corner(0,.1,3.5,.25) && !p.sableWindshield());
    }
    Candidate view{};
    view.palette=sable::flight;
    view.batches=13;
    const unsigned mask=(1u<<13)-1;
    const Vec b{0,-.265,-6.47}, f{0,.19,-.98178}, up{0,.98178,.19};
    view.nose=sample(b+f*6.28);
    view.pod=sample(b+f*4.10-up*1.42);
    view.brace=sample(b+f*6.47);
    view.drive=sample(b);
    view.post=sample(b-f*.14+up*.11);
    for (int i=0;i<430;++i) {
        view.envelope.add(152,162,1./14.5);
        view.envelope.add(484,403,1./5.5);
    }
    view.palette=sable::independence;
    assert(sable::fit(view,mask,false,pose));
    view.palette=sable::salvage;
    assert(sable::fit(view,mask,false,pose));
    view.palette=sable::flight;
    assert(sable::fit(view,mask,false,pose));
    assert(pose.hull==Hull::Sable && (pose.support&Chase));
    const Vec socket=pose.world(0,.11,-6.32);
    assert((drive::reference(pose)-socket).length()<1e-9);
    const Frame model=drive::modelFrame(pose);
    const auto engines=drive::cluster(pose);
    assert(engines.count==3);
    for (int i=0;i<3;++i) {
        const auto& n=engines.nozzles[i];
        const Vec expected=model.world((i-1)*.62928,.1652,-6.32);
        assert((n.mouth-expected).length()<1e-9);
        assert(n.bore>0 && n.bore<.5*.62928*model.scale);
        if (i==1) {
            assert((n.mouth-model.world(0,.11,-6.32)).length()<.25*n.bore);
            // The original light stays on the central bell axis even
            // though the new lip has moved along it.
            assert((n.mouth-socket).cross(engines.aft).length()<.25*n.bore);
        }
    }
    materials::Key flare{0x54a4f32953fa5df2ULL,sable::flight,32,32,5};
    assert(drive::identify(flare,sable::flight,12,true)==drive::Halo);
    assert(!drive::identify(flare,sable::flight,4,true));
    flare.palette=sable::salvage;
    assert(drive::identify(flare,sable::salvage,12,true)==drive::Halo);
    assert(!drive::identify(flare,sable::flight,12,true));
    flare.palette=sable::flight;
    assert(!drive::identify(flare,sable::berth,12,true));
    flare.tag=0xe79f86553aef16c8ULL;
    assert(drive::identify(flare,sable::flight,12,true)==drive::Jet);
    assert(!drive::identify(flare,sable::flight,10,true));
    drive::Sample pass;
    for (int i=0;i<36;++i) {
        auto p=socket+pose.across*(i%2 ? .45 : -.45) - pose.forward*(i%3 ? .12 : .01);
        assert(pass.add(pose,320-focal*p.x/p.z,240+focal*p.y/p.z,-1./p.z,.7,.7,.7,1));
    }
    assert(std::fabs(pass.start-.01)<1e-8 && std::fabs(pass.end-.12)<1e-8);
    assert(pass.belongs(drive::Halo,true,true));
    assert(!pass.belongs(drive::Jet,true,true));
    assert(!pass.belongs(drive::Halo,true,false));
    pass.end=3.2;
    pass.farthest=3.5;
    assert(pass.belongs(drive::Jet,true,true));
    assert(!pass.belongs(drive::Halo,true,true));
    pass.edges=1;
    assert(!pass.belongs(drive::Jet,true,true));
    assert(!sable::fit(view,mask,true,pose));
    view.envelope.edge=true;
    assert(!sable::fit(view,mask,false,pose));
    view.envelope.edge=false;
    view.envelope.q0=1./46;
    assert(!sable::fit(view,mask,false,pose));
    view.envelope.q0=1./14.5;
    view.nose.batches=2;
    assert(!sable::fit(view,mask,false,pose));
    unsigned seen=0;
    for (const auto& p:sable::patches) {
        const materials::Key good{p.tag,sable::berth,p.w,p.h,5};
        const unsigned field=sable::bit(good);
        assert(field && !(seen&field));
        seen|=field;
        assert(!sable::bit({p.tag,1,p.w,p.h,5}));
        assert(!sable::bit({p.tag,sable::berth,p.w*2,p.h,5}));
        assert(!sable::bit({p.tag,sable::flight,p.w,p.h,11}));
    }
    assert(seen==(1u<<15)-1);
    assert(yard::shadow({yard::singleShadow,0,128,128,2},2));
    assert(!yard::shadow({yard::singleShadow,0,128,64,2},2));
}

void alphaDeck() {
    auto key=[](const deck::RegionKey& r, unsigned phase=0) {
        return materials::Key{r.tag[phase],0,r.width,r.height,11};
    };
    deck::Frame frame;
    int phase=-2;
    const auto& door=deck::alpha[deck::Hangar];
    assert(frame.identify(key(door),door.rect,phase)==deck::Count);
    for (unsigned start=0;start<deck::Hangar;++start) {
        frame={};
        for (unsigned i=0;i<deck::Hangar;++i) {
            const auto& r=deck::alpha[i];
            auto shape=r.rect;
            if (i==start) ++shape.left;
            assert(!frame.background(key(r),shape));
        }
        assert(!frame.active);
    }
    frame={};
    for (unsigned i=0;i<deck::Hangar;++i) {
        const auto& r=deck::alpha[i];
        assert(frame.background(key(r),r.rect)==(i==deck::Wall6));
    }
    // A failed load leaves all application draws intact.
    assert(frame.identify(key(door,1),door.rect,phase)==deck::Count);
    frame.active=true;
    assert(!frame.complete());
    for (unsigned i=deck::Hangar;i<deck::Count;++i) {
        const auto& r=deck::alpha[i];
        assert(r.phases==(i<deck::Lamp ? 8u : 1u));
        auto k=key(r);
        ++k.palette;
        assert(frame.identify(k,r.rect,phase)==deck::Count);
        k=key(r); ++k.width;
        assert(frame.identify(k,r.rect,phase)==deck::Count);
        k=key(r); k.format=2;
        assert(frame.identify(k,r.rect,phase)==deck::Count);
        k=key(r); k.tag^=1;
        assert(frame.identify(k,r.rect,phase)==deck::Count);
        for (unsigned p=0;p<r.phases;++p) {
            deck::Frame test=frame;
            assert(test.identify(key(r,p),r.rect,phase)==i && phase==int(p));
            assert(test.identify(key(r,p),r.rect,phase)==deck::Count);
        }
        assert(frame.identify(key(r),r.rect,phase)==i && phase==0);
    }
    assert(frame.complete());
    frame={};
    assert(!frame.complete() && frame.identify(key(door),door.rect,phase)==deck::Count);
}

void europaDeck() {
    const auto key=[](const deck::RegionKey& r, unsigned phase=0) {
        return materials::Key{r.tag[phase],0,r.width,r.height,11};
    };
    for (unsigned wrong=0;wrong<deck::Hangar;++wrong) {
        // One foreign tile, even the first tile, cannot assemble a room.
        deck::Frame mixed;
        for (unsigned i=0;i<deck::Hangar;++i) {
            const auto& r=i==wrong ? deck::alpha[i] : deck::europa[i];
            assert(!mixed.background(key(r),r.rect));
        }
    }
    deck::Frame frame;
    int phase=-1;
    for (unsigned i=0;i<deck::Hangar;++i) {
        const auto& r=deck::europa[i];
        assert(frame.background(key(r),r.rect)==(i==deck::Wall6));
    }
    assert(frame.room==deck::Europa && !frame.complete());
    frame.active=true;
    constexpr unsigned phases[]={8,8,8,8,8,8,8,7,7,7,3,4};
    for (unsigned i=deck::Hangar;i<frame.end();++i) {
        const auto& r=deck::europa[i];
        const auto& other=deck::alpha[i];
        assert(frame.identify(key(other),other.rect,phase)==deck::Count);
        assert(r.phases==phases[i-deck::Hangar]);
        for (unsigned p=0;p<r.phases;++p) {
            auto candidate=frame;
            auto moved=r.rect;
            ++moved.top;
            assert(candidate.identify(key(r,p),moved,phase)==deck::Count);
            assert(candidate.identify(key(r,p),r.rect,phase)==i && phase==int(p));
            assert(candidate.identify(key(r,p),r.rect,phase)==deck::Count);
        }
        assert(!frame.complete());
        assert(frame.identify(key(r),r.rect,phase)==i && phase==0);
    }
    assert(frame.complete());
    const auto& lamp=deck::alpha[deck::Lamp];
    assert(frame.identify(key(lamp),lamp.rect,phase)==deck::Count);
    frame={};
    assert(frame.room==deck::Alpha && !frame.complete());
}

void sevenControlRoom(deck::Room room, const deck::RegionKey* regions, unsigned slot) {
    const auto key=[](const deck::RegionKey& r, unsigned phase=0) {
        return materials::Key{r.tag[phase],0,r.width,r.height,11};
    };
    const auto* other=room==deck::GalSpan ? deck::bora : deck::galspan;
    for (unsigned wrong=0;wrong<deck::Hangar;++wrong) {
        deck::Frame mixed, moved;
        for (unsigned i=0;i<deck::Hangar;++i) {
            const auto& r=regions[i];
            auto box=r.rect;
            if (i==wrong) ++box.top;
            assert(!mixed.background(key(i==wrong ? other[i] : r),r.rect));
            assert(!moved.background(key(r),box));
        }
    }
    deck::Frame frame;
    for (unsigned i=0;i<deck::Hangar;++i)
        assert(frame.background(key(regions[i]),regions[i].rect)==(i==deck::Wall6));
    assert(frame.room==room && frame.layout().slot==slot && frame.end()==deck::Signal);
    int phase=-1;
    const auto& first=regions[deck::Hangar];
    // A missing or invalid packet leaves the native controls and lights intact.
    assert(!frame.active && !frame.complete());
    assert(frame.identify(key(first),first.rect,phase)==deck::Count);
    if (frame.layout().lightCount) {
        const auto& light=frame.layout().lights[0];
        assert(frame.light(key(light),light.rect,phase)<0);
    }
    frame.active=true;
    const materials::Key gradient{0xf186f1da3da06325ULL,0,256,256,2};
    for (unsigned i=deck::Hangar;i<=deck::Board;++i) {
        const auto& r=regions[i];
        assert(!frame.panel(gradient,{0,300,256,180}));
        assert(frame.identify(key(other[i]),other[i].rect,phase)==deck::Count);
        auto bad=key(r);
        bad.tag^=1;
        assert(frame.identify(bad,r.rect,phase)==deck::Count);
        auto moved=r.rect;
        ++moved.left;
        assert(frame.identify(key(r),moved,phase)==deck::Count);
        assert(r.phases==8);
        for (unsigned p=0;p<8;++p) {
            auto candidate=frame;
            assert(candidate.identify(key(r,p),r.rect,phase)==i && phase==int(p));
            assert(candidate.identify(key(r,p),r.rect,phase)==deck::Count);
        }
        assert(frame.identify(key(r),r.rect,phase)==i);
    }
    assert(frame.complete());
    assert(!frame.panel(gradient,{384,0,256,180}));
    assert(!frame.panel(gradient,{0,100,256,180}));
    assert(frame.panel(gradient,{0,0,256,180}));
    assert(frame.directory().local({10,10,12,16}).at(10,310,12,16));
    assert(frame.panel({0xeffbd7744341d725ULL,0,256,256,2},{384,300,256,180}));
    assert(frame.directory().local({618,390,12,16}).at(157,390,12,16));
    for (unsigned i=0;i<frame.layout().lightCount;++i) {
        const auto& r=frame.layout().lights[i];
        for (unsigned p=0;p<r.phases;++p) {
            auto candidate=frame;
            assert(candidate.light(key(r,p),r.rect,phase)==int(i) && phase==int(p));
            assert(candidate.light(key(r,p),r.rect,phase)<0);
        }
    }
}

void terminalThemes() {
    using namespace navigation;
    const auto check=[](const auto& pages, const auto& foreign, unsigned index, Theme expected, uint64_t first) {
        const auto& page=pages[index];
        assert(page.tags[0]==first);
        for (int skip=-1;skip<6;++skip) {
            TileSequence seq;
            for (int i=0;i<6;++i) {
                if (i==skip) continue;
                const unsigned w=i%3==2 ? 128 : 256;
                const Rect box{256*(i%3),256*(i/3),int(w),i<3 ? 256 : 224};
                const materials::Key k{page.tags[i],0,w,256,11};
                auto invalid=seq;
                Rect shifted=box;
                ++shifted.left;
                assert(!invalid.accept(k,shifted,pages) && invalid.next==0);
                invalid=seq;
                assert(!invalid.accept(k,box,foreign) && invalid.next==0);
                for (auto bad:{materials::Key{0,0,w,256,11},materials::Key{k.tag,1,w,256,11},
                               materials::Key{k.tag,0,w,256,2},materials::Key{k.tag,0,w,128,11},
                               materials::Key{k.tag,0,w/2,256,11}}) {
                    invalid=seq;
                    assert(!invalid.accept(bad,box,pages) && invalid.next==0);
                }
                if (i>0) for (const auto& other:pages) if (&other!=&page) {
                    invalid=seq;
                    const materials::Key mixed{other.tags[i],0,w,256,11};
                    assert(!invalid.accept(mixed,box,pages) && invalid.next==0);
                }
                const auto* match=seq.accept(k,box,pages);
                if (i==5 && skip<0) assert(match==&page && match->theme==expected);
                else assert(!match);
            }
        }
    };
    check(contracts::sheets,sheets,0,Green,0x4a5865b6f23f8070ULL);
    check(contracts::sheets,sheets,1,Amber,0x78cfbd66890b3ec3ULL);
    check(contracts::sheets,sheets,2,Violet,0x721b386554e09d49ULL);
    check(sheets,contracts::sheets,0,Green,0xddfcb91456829879ULL);
    check(sheets,contracts::sheets,1,Amber,0xa2f5f8d351457a64ULL);
    check(sheets,contracts::sheets,2,Violet,0x77c169c0739029d9ULL);
    check(sheets,contracts::sheets,3,Violet,0xd68bd219c35acb30ULL);
    const auto* lower=lettering::chartPage({0xd51002d659e45daaULL,0,128,16,2});
    const auto* upper=lettering::chartPage({0x5c4ecd332f2d65e4ULL,0,128,16,2});
    assert(lower && lower->at(53)=='v' && upper && upper->at(1)=='X');
    const materials::Key revert{0xf17f91f35fc54d65ULL,0,256,32,11};
    const materials::Key exit{0xf041f7a6251f7a4fULL,0,256,32,11};
    assert(button(revert,{300,423,208,29},Violet)==Reset);
    assert(button(exit,{514,423,140,29},Violet)==BackFocus);
    assert(button(exit,{514,423,140,29},Amber)==None);
    assert(corner({0x05290f99aad15297ULL,0,16,16,11},{19,32,16,16},Amber)==0);
    assert(contracts::action({0x94e604d3020c5480ULL,0,256,32,11},{66,386,208,29},Amber)==ResetDown);
    assert(contracts::border({0x3216a61125fc1295ULL,0,128,128,11},Violet)==contracts::Hover);
    assert(contracts::scroll({0xfaaf8b813ecede0dULL,0,16,16,11},{299,240,13,16},Amber)==0);
    assert(contracts::bezel({0x366873b804bed45dULL,0,32,256,11},{279,0,32,204},Violet)==2);
}

void jobBoard() {
    using namespace contracts;
    for (unsigned i=0;i<sizeof(cards)/sizeof(cards[0]);++i) {
        materials::Key k{cards[i],0,128,128,11};
        assert(cardIndex(k)==(cards[i] ? i+1 : 0));
        k.palette=3;
        assert(!cardIndex(k));
        k.palette=0;
        k.height=256;
        assert(!cardIndex(k));
    }
    assert(position({340,62,126,94})==1 && position({340,187,126,94})==2);
    assert(position({340,311,126,94})==4 && !position({340,310,126,94}));
    assert(!position({339,61,128,96}) && !position({38,15,256,161}));
    const Rect window{38,15,256,161};
    assert(screen({0xd5c55308aea623a0ULL,0,256,256,11},window)==Course);
    assert(screen({0x6bd3896ed977ebf5ULL,0,256,256,11},window)==Union);
    assert(screen({0x5b573b133e562c68ULL,0,256,256,11},window)==Corporation);
    assert(!screen({0x3503754063d43787ULL,0,256,256,11},window)); // NWS_SOL belongs to MED1.
    assert(!screen({0xab7ca17593f4e6c7ULL,0,256,256,11},window)); // NWS_SG1 also belongs to MED1.
    assert(!screen({0xd5c55308aea623a0ULL,0,256,256,11},{38,15,256,160}));
    assert(!screen({0xd5c55308aea623a0ULL,0,256,256,11},{38,15,255,161}));
    assert(!screen({0xd5c55308aea623a0ULL,1,256,256,11},window));
    assert(!screen({0x6d8aa39e28076ca1ULL,0,256,256,11},window));
    assert(stillIndex({0x6d8aa39e28076ca1ULL,0,256,256,11},window)==10);
    assert(stillIndex({0x9162f33790c20b70ULL,0,256,256,11},window)==11);
    assert(cardIndex({0x2aa93aa666527aa4ULL,0,128,128,11})==4);
    assert(!stillIndex({0x2aa93aa666527aa4ULL,0,128,128,11},window));
    assert(!stillIndex({0x9162f33790c20b70ULL,0,256,256,11},{38,14,256,161}));
    assert(!stillIndex({0x6d8aa39e28076ca1ULL,0,128,128,11},window));
    assert(!stillIndex({0x6d8aa39e28076ca1ULL,0,256,256,11},{37,15,256,161}));
    assert(!stillIndex({0x6bd3896ed977ebf5ULL,0,256,256,11},window));
    struct Stripe { double ax,ay,az,bx,by,bz; };
    struct Tint { double ar,ag,ab,aa,br,bg,bb,ba; };
    Tint t{0,132./256,37./256,0,0,132./256,37./256,0};
    for (int i=0;i<=8;++i) {
        assert(railColumn(Stripe{606.+i,70,1,606.+i,264,1},t)==i);
        assert(railColumn(Stripe{301.+i,260,1,301.+i,361,1},t)==i);
    }
    assert(railColumn(Stripe{305,70,1,305,264,1},t)<0);
    assert(railColumn(Stripe{606,70,1,606,396,1},t)<0);
    assert(railColumn(Stripe{610,70,1,611,264,1},t)<0);
    assert(railColumn(Stripe{610,70,.2,610,264,1},t)<0);
    t.bg=.8;
    assert(railColumn(Stripe{610,70,1,610,264,1},t)<0);
    assert(row({339,61,128,96})==0 && row({339,186,128,96})==1 && row({339,310,128,96})==2);
    assert(row({339,311,128,96})<0 && row({340,62,126,94})<0);
    assert(border({0x2690475fc5836325ULL,0,128,128,11})==Plain);
    assert(border({0xcbac8418ecc55c55ULL,0,128,128,11})==Choice);
    assert(border({0xb29b924116be1d45ULL,0,128,128,11})==Hover);
    assert(border({0xb29b924116be1d45ULL,1,128,128,11})==Other);
    const materials::Key a{0xaa60db7282a2ac33ULL,0,16,16,11};
    const materials::Key b{0x9625c98f24211d58ULL,0,16,16,11};
    assert(scroll(a,{299,240,13,16})==0 && scroll(b,{299,363,13,16})==1);
    assert(scroll(a,{604,53,13,16})==2 && scroll(b,{604,394,13,16})==3);
    assert(scroll({0x113e1b0c952e8746ULL,0,16,16,11},{604,53,13,16})==2);
    assert(rockerFace({0xb4999f6e06841fe5ULL,0,16,16,11})==DownFocus);
    assert(scroll({0xae8e841a11b91e33ULL,0,16,16,11},{299,363,13,16})==1);
    assert(scroll({0xb13bfb14982c08adULL,0,16,16,11},{299,363,13,16})<0);
    assert(scroll(a,{604,394,13,16})<0 && scroll(b,{299,364,13,16})<0);
    const materials::Key left{0x526c66219d42903dULL,0,256,32,11};
    const materials::Key right{0x8cb709b739d48411ULL,0,256,32,11};
    assert(action(left,{66,386,208,29})==navigation::Reset);
    assert(action(right,{500,441,140,29})==navigation::Back);
    assert(!action(right,{66,386,208,29}) && !action(left,{300,423,208,29}));
    assert(bezel({0x8b2dfe8cc6c6b41dULL,0,256,256,11},{23,0,256,204})==1);
    assert(bezel({0x0cbde1e551ae7378ULL,0,32,256,11},{279,0,32,204})==2);
    assert(!bezel({0x8b2dfe8cc6c6b41dULL,0,256,256,11},{38,15,256,161}));
    using namespace lettering;
    for (const Page& p : offerPages) {
        assert(offerPage({p.tag,0,p.width,16,2})==&p);
        assert(!offerPage({p.tag,0,p.width,16,11}));
        for (int i=0;p.chars[i];++i) {
            assert(i<8 && p.columns[i]<p.width && p.at(p.columns[i])==p.chars[i]);
        }
    }
    assert(offerPage({0x5326a5b0d1571816ULL,0,64,16,2})->at(8)=='q');
    assert(offerPage({0x8f7d69217715e9f4ULL,0,128,16,2})->at(42)=='U');
    assert(offerPage({0xabe9cf4234fbc158ULL,0,64,16,2})->at(9)=='9');
    assert(offerPage({0xde1070fe81765fc3ULL,0,64,16,2})->at(7)=='!');
    assert(!chartPage({0x5326a5b0d1571816ULL,0,64,16,2})->at(8));
    assert(contractBox(Readout,{34,240,6,12}) && !contractBox(Readout,{34,241,6,12}));
    assert(contractBox(Readout,{504,334,6,12}) && !contractBox(Readout,{450,334,6,12}));
    assert(contractBox(Readout,{478,393,8,12}) && !contractBox(Readout,{478,392,8,12}));
    assert(contractBox(Heading,{443,32,10,14}) && !contractBox(Heading,{443,32,10,12}));
    assert(contractBox(Label,{124,219,8,12}) && !contractBox(Label,{172,240,8,12}));
    assert(contractBox(Label,{376,157,8,12}) && !contractBox(Label,{376,158,8,12}));
}

void mapGeometry() {
    using namespace navigation;
    for (int i=0;i<7;++i) {
        const auto& n=clouds[i];
        const materials::Key k{n.key,0,256,n.height,11};
        assert(cloud(k,n.box)==i && cloud(k,clouds[(i+1)%7].box)==-1);
    }
    struct Tri { double ax,ay,az,bx,by,bz,cx,cy,cz; };
    struct Color { double ar,ag,ab,aa,br,bg,bb,ba; };
    const Tri edge{23,60,1,110,160,1,0,0,0};
    constexpr double green=200./256, high=255./256;
    assert(track(edge,Color{0,green,0,0,0,green,0,0})==Path);
    assert(track(edge,Color{green,0,0,0,green,0,0,0})==Crossing);
    const Color gold{high,high,0,0,high,high,0,0};
    assert(track(edge,gold)==Selected);
    assert(track(edge,Color{0,green,0,0,green,0,0,0})==Unknown);
    assert(track(edge,Color{0,0,0,0,0,0,0,0})==Unknown);
    assert(track(edge,Color{0,green,0,0,0,green,0,1})==Unknown);
    Tri bad=edge;
    bad.ax=18;
    assert(track(bad,gold)==Unknown);
    bad=edge;
    bad.bz=0;
    assert(track(bad,gold)==Unknown);
    const materials::Key key{0x8be2874a9922109cULL,0,128,16,2};
    const auto label=lettering::chartPage(key);
    assert(label && label->at(1)=='H' && label->at(41)=='L');
    assert(label->at(13)=='I' && label->at(66)=='N');
    const auto caps=lettering::chartPage({0x5c25866e34863105ULL,0,128,16,2});
    const auto tail=lettering::chartPage({0x840be22d22958cf1ULL,0,128,16,2});
    assert(caps && caps->at(15)=='A' && caps->at(73)=='F');
    assert(tail && tail->at(1)=='P' && tail->at(81)=='W');
    assert(tail->validBox({480,292,34,27}) && !tail->validBox({480,292,35,27}));
    assert(!label->validBox({480,292,34,27}) && !tail->validBox({480,430,34,14}));
    assert(!lettering::page(key) && !lettering::stationPage(key));
    assert(label->validBox({165,14,14,14}) && label->validBox({236,116,20,27}));
    assert(!label->validBox({236,116,20,29}) && !label->validBox({282,432,17,13}));
    const auto info=lettering::chartPage({0x1916932f176172a7ULL,0,128,16,2});
    assert(info && info->at(37)=='M' && info->at(21)=='K');
    assert(info->validBox({28,420,8,12}) && !info->validBox({28,419,8,12}));
    for (const auto& page : lettering::chartPages) {
        const materials::Key k{page.tag,0,page.width,16,2};
        assert(lettering::chartPage(k)==&page);
        for (int i=0;page.chars[i];++i) {
            assert(i<8 && page.columns[i]<page.width);
            assert(page.at(page.columns[i])==page.chars[i]);
        }
    }
    Tri buttonVerts[]={{514,423,0,654,423,0,514,452,0},{654,423,0,654,452,0,514,452,0}};
    Rect b;
    assert(!instruments::rectangle(buttonVerts,b));
    assert(instruments::rectangle(buttonVerts,b,654));
    assert(button({0x8cb709b739d48411ULL,0,256,32,11},b)==Back);
    assert(button({0xc471f5cac965e443ULL,0,256,32,11},b)==BackFocus);
    assert(button({0x1eb4b2b2319b55f5ULL,0,256,32,11},b)==BackDown);
    assert(!resetButton(BackDown) && resetButton(ResetDown));
    assert(button({0x5fb02e5c76e6c66dULL,0,256,32,11},{300,423,208,29})==ResetDown);
    assert(button({0xc471f5cac965e443ULL,1,256,32,11},b)==None);
    assert(button({0x526c66219d42903dULL,0,256,32,11},b)==None);
    for (int i=0;i<360;++i) {
        Ring r;
        const double a=i*.0174532925199;
        const double u=16*std::cos(a),v=16*std::sin(a);
        const double x=274, y=194;
        Tri t[]={{x-u+v,y-v-u,0,x+u+v,y+v-u,0,x-u-v,y-v+u,0},
                 {x+u+v,y+v-u,0,x+u-v,y+v+u,0,x-u-v,y-v+u,0}};
        assert(r.read(t));
        assert(std::fabs(r.x-x)<.001 && std::fabs(r.y-y)<.001);
        assert(std::fabs(std::sin(4*(r.angle-a)))<.001);
        Tri reverse[]={t[1],t[0]};
        assert(r.read(reverse));
        for (Tri& z: reverse)
            for (double* n : {&z.ax,&z.ay,&z.bx,&z.by,&z.cx,&z.cy}) *n=std::floor(*n*16)/16;
        assert(r.read(reverse) && r.x==x && r.y==y);
        assert(!r.read(reverse,256));
        assert(!r.read(reverse,48));
        for (Tri& z: reverse) {
            for (double* n : {&z.ax,&z.bx,&z.cx}) *n=110+8*(*n-x);
            for (double* n : {&z.ay,&z.by,&z.cy}) *n=100+8*(*n-y);
        }
        if (i==0) assert(r.read(reverse,256) && r.x==110 && r.y==100);
        t[1].bz=.01;
        assert(!r.read(t));
        t[1].bz=0;
        t[1].by+=2;
        assert(!r.read(t));
        t[1]=t[0];
        assert(!r.read(t));
        t[1].bx=std::numeric_limits<double>::quiet_NaN();
        assert(!r.read(t));
    }
}

void textureSampling() {
    TextureSampling a, b;
    assert(a.update(1,2,3,4));
    assert(!a.update(1,2,3,4));
    assert(b.update(1,2,3,4));
    assert(a.update(5,2,3,4));
    assert(a.update(5,6,3,4));
    assert(a.update(5,6,7,4));
    assert(a.update(5,6,7,8));
    assert(!b.update(1,2,3,4));
    a = {}; // New record, even if OpenGL reuses both texture names.
    assert(a.update(5,6,7,8));
    assert(a.update(0,6,7,8));
    assert(a.update(0,6,7,8));
}

void stationLayout() {
    using namespace presentation;
    const Layout centered{}, wide{true};
    const auto nearValue = [](double a, double b) { assert(std::abs(a-b) < 1e-9); };
    const auto rect = [](Rect v, int x, int y, int w, int h) {
        assert(v.x == x && v.y == y && v.width == w && v.height == h);
    };
    const auto safe = Pass::Safe, world = Pass::Wide;
    const auto upper = Origin::UpperLeft, lower = Origin::LowerLeft;
    nearValue(Layout::s, 4.5);
    nearValue(Layout::r, (16./9)/(4./3));
    nearValue(Layout::W, 640*Layout::r);
    nearValue(Layout::L, 320-Layout::W/2);
    nearValue(Layout::R, 320+Layout::W/2);
    nearValue(Layout::producerX(0), Layout::L);
    nearValue(Layout::producerX(640), Layout::R);
    nearValue(Layout::producerX(320), 320);
    rect(wide.drawable(), 0, 0, 3840, 2160);
    rect(wide.safe(), 480, 0, 2880, 2160);
    rect(centered.drawable(), 0, 0, 2880, 2160);
    for (auto origin : {upper, lower}) {
        const Clip scene = wide.full(world, origin);
        rect(scene.viewport, 0, 0, 3840, 2160);
        nearValue(scene.ortho.left, Layout::L);
        nearValue(scene.ortho.right, Layout::R);
        nearValue(scene.ortho.bottom, origin == upper ? 480 : 0);
        nearValue(scene.ortho.top, origin == upper ? 0 : 480);
        for (auto child : {centered, wide}) {
            const int offset = child.wide ? 480 : 0;
            const Clip hud = child.full(safe, origin);
            rect(hud.viewport, offset, 0, 2880, 2160);
            nearValue(hud.ortho.left, 0);
            nearValue(hud.ortho.right, 640);
            nearValue(hud.ortho.bottom, scene.ortho.bottom);
            nearValue(hud.ortho.top, scene.ortho.top);
            // The two odd edges must be floored before subtraction.
            const Clip inset = child.clip(1, 3, 8, 10, origin);
            rect(inset.viewport, offset+4, origin == upper ? 2115 : 13, 32, 32);
            nearValue(inset.ortho.left, 1);
            nearValue(inset.ortho.right, 8);
            nearValue(inset.ortho.bottom, origin == upper ? 10 : 3);
            nearValue(inset.ortho.top, origin == upper ? 3 : 10);
            nearValue(child.ndc(0, 0, safe, origin).y, origin == upper ? 1 : -1);
        }
        rect(wide.clip(-1, 0, 1, 1, origin).viewport, 475, origin == upper ? 2156 : 0, 9, 4);
    }
    rect(centered.full(world).viewport, 0, 0, 2880, 2160);
    nearValue(centered.full(world).ortho.left, 0);
    nearValue(centered.full(world).ortho.right, 640);
    nearValue(wide.ndc(Layout::L, 0, world).x, -1);
    nearValue(wide.ndc(Layout::R, 480, world).x, 1);
    for (Point p : {Point{0,0}, {320,240}, {640,480}, {321.5,422.5}, {214.5,404.5}}) {
        const auto v = wide.raster(p.x, p.y);
        nearValue(v.x, 1920 + 4.5*(p.x-320));
        nearValue(v.y, 1080 + 4.5*(p.y-240));
        nearValue(centered.raster(p.x, p.y).x, v.x-480);
        nearValue(wide.ndc(p.x,p.y,world).x, .75*centered.ndc(p.x,p.y,world).x);
        nearValue(wide.ndc(p.x,p.y,safe).x, (p.x-320)/320);
        nearValue(wide.ndc(p.x,p.y,world).y, (240-p.y)/240);
    }
    for (double f : {focal, 464., 2*focal}) {
        const auto screen = Layout::project(2, 1, 10, f);
        nearValue(screen.x, 320 + f*.2);
        nearValue(screen.y, 240 - f*.1);
        const double old = 2*std::atan(320/f);
        nearValue(wide.horizontalFov(old, world), 2*std::atan((1280./3)/f));
        nearValue(wide.horizontalFov(old, safe), old);
        nearValue(centered.horizontalFov(old, world), old);
        nearValue(wide.ndc(screen.x,screen.y,world).y, f/2400);
    }
    Pixel p{17,42};
    const Rect desktop = wide.drawable();
    for (int x : {0,479,3360,3839}) assert(!wide.click(desktop,x,0,p));
    for (int y : {-1,2160}) assert(!wide.click(desktop,1920,y,p));
    assert(p.x == 17 && p.y == 42);
    assert(wide.click(desktop,480,0,p) && p.x == 0 && p.y == 0);
    assert(wide.click(desktop,3359,2159,p) && p.x == 639 && p.y == 479);
    assert(wide.click(desktop,1920,1080,p) && p.x == 320 && p.y == 240);
    const Rect scaled{11,23,1280,720};
    assert(!wide.click(scaled,170,23,p) && !wide.click(scaled,1131,23,p));
    assert(wide.click(scaled,171,23,p) && p.x == 0 && p.y == 0);
    assert(wide.click(scaled,1130,742,p) && p.x == 639 && p.y == 479);
    assert(centered.click({480,0,2880,2160},1920,1080,p) && p.x == 320 && p.y == 240);
    assert(!wide.click({},0,0,p));
    nearValue(wide.relative(scaled,1,-1).x, 2./3);
    nearValue(wide.relative(scaled,1,-1).y, -2./3);
    nearValue(centered.relative({0,0,640,480},1,-1).x, 1);
}

int main() {
    orionInterruptions();
    stationLayout();
    textureSampling();
    terminalThemes();
    jobBoard();
    mapGeometry();
    alphaDeck();
    europaDeck();
    sevenControlRoom(deck::GalSpan,deck::galspan,4);
    sevenControlRoom(deck::Bora,deck::bora,5);
    sevenControlRoom(deck::Vegas,deck::vegas,6);
    sevenControlRoom(deck::BoraDispatch,deck::bora_dispatch,7);
    sevenControlRoom(deck::GalSpanDispatch,deck::galspan_dispatch,8);
    sevenControlRoom(deck::Quarantine,deck::quarantine,9);
    formationDepth();
    orbitPlume();
    singleDriveStudy();
    courierCabin(canopy::Courier::palette);
    courierCabin(canopy::Courier::salvage);
    courierCabin(canopy::Courier::independence);
    softContact();
    passage();
    chaseView();
    tunnelCamera();
    passingBounds();
    maskedLaunch();
    launchViews();
    inclinedOrbit();
    sternTransition();
    combatLights();
    pulses();
    roundWorld();
    forwardView();
    flightLetters();
    commandOverlay();
    instrumentsInFlight();
    courierInstruments();
    depthLimits();
    Frame pose = {};
    for (int i = 0; i < 80; ++i) {
        const double angle = i * .08;
        Candidate c = triangle(angle);
        assert(c.fit(pose));
        exhaust(pose);
        missingLandmarks(c,pose);
        fileWindow(angle);
        assert(pose.error < 1e-8);
        assert(std::fabs(pose.up.y - 1) < 1e-8);
        assert(std::fabs(pose.forward.x - std::sin(angle)) < 1e-8);
        assert((pose.world(0,0,-6.75) - c.drive.estimate()).length() < 1e-8);
        assert((pose.world(0,0,8.2) - c.nose.estimate()).length() < 1e-8);
    }
    closeUp();
    Candidate c = triangle(0);
    assert(!Candidate{}.separated(.02, false));
    assert(!c.separated(-1, false));
    assert(!c.separated(std::numeric_limits<double>::infinity(), true));
    assert(!c.separated(c.envelope.q0, false));
    assert(!c.separated(c.envelope.q1, true));
    assert(c.separated(1.0/120, false));
    assert(c.separated(1.0/150, false));
    assert(c.backgroundQ == 1.0/120);
    assert(c.separated(c.envelope.q1*1.01, true));
    assert(c.separated(1.0, true));
    assert(c.foregroundQ == c.envelope.q1*1.01);
    assert(c.fit(pose));
    c.envelope.add(320, 240, c.foregroundQ);
    assert(!c.fit(pose));
    c = triangle(0);
    c.backgroundQ = 1.0/60;
    assert(!c.fit(pose));
    c = triangle(0);
    c.drive.batches = 2;
    assert(c.fit(pose));
    ++c.drive.batches;
    assert(!c.fit(pose));
    c = triangle(0);
    c.nose.batches = 2;
    assert(!c.fit(pose));
    c = triangle(0);
    c.envelope.add(320, 240, 1.0/90);
    assert(!c.fit(pose));
    c = triangle(0);
    c.envelope.add(20, 240, 1.0/55);
    assert(!c.fit(pose));
    c = triangle(0);
    c.envelope.add(1, 200, .02);
    assert(!c.fit(pose));
    c = triangle(0);
    c.nose.add(288, 280, std::numeric_limits<double>::quiet_NaN());
    assert(!c.fit(pose));
    c = triangle(0);
    c.pod = c.drive;
    assert(!c.fit(pose));
    c = triangle(0);
    c.pod.points = 3;
    assert(!c.fit(pose));
    c = triangle(0);
    c.envelope.points = 340;
    assert(!c.fit(pose));
    c = triangle(0);
    c.batches = 33;
    assert(!c.fit(pose));
    assert(!Candidate{}.fit(pose));
}
