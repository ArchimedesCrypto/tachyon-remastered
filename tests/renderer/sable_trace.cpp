// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <iostream>
#include <limits>
#include "sable_trace.h"

using namespace sabletrace;

static void emit(Record& r,const char* expected,const char* outcome) {
    Frame pose{};
    assert(r.clear==r.behind());
    auto d=solve(r.candidate,r.gates,r.flyby,r.clear,pose);
    assert(signature(d)==expected);
    if (d.fit) assert(pose.scale==sable::size);
    auto line=encode(r,d,"pass",outcome);
    std::istringstream input(line);
    std::string word;
    for (int i=0;i<4;++i) input>>word;
    Record copy{};
    copy.fields([&](auto&... values){ (input>>...>>values); });
    assert(input && encode(copy,d,"pass",outcome)==line);
    assert(copy.candidate.backgroundQ==r.candidate.backgroundQ && copy.peak==r.peak);
    std::cout<<line<<'\n';
}

int main() {
    Record r{};
    r.frame=1080;
    r.source=sable::flight;
    r.interruption=0x54a4f32953fa5df2ULL;
    r.split=true;
    auto& g=r.gates;
    g.mask=0xfff;
    g.top=g.bottom=true;
    g.rear=8;
    auto& c=r.candidate;
    c.palette=sable::flight;
    c.batches=12;
    // Synthetic rear view at the full-detail end of the zoom.
    auto sample=[](Vec v,unsigned n) {
        Region r;
        const double q=-1/v.z,x=centerX+v.x*focal*q,y=centerY-v.y*focal*q;
        r.add(x-1,y-1,q);
        r.add(x+1,y+1,q);
        r.points=n;
        r.batches=1;
        return r;
    };
    const Vec b={0,.35,-57};
    c.nose=sample(b+Vec{0,0,-6.29},69);
    c.drive=sample(b,36);
    c.pod=sample(b+Vec{0,-1.44,-4.1},24);
    c.brace=sample(b+Vec{0,0,-6.68},15);
    c.post=sample(b+Vec{0,0,.16},39);
    c.envelope.add(293,228,1./65.06);
    c.envelope.add(347,258,1./55.84);
    c.envelope.points=903;
    c.envelope.batches=12;
    c.backgroundQ=std::nextafter(c.envelope.q0,0.);
    c.foregroundQ=std::nextafter(c.envelope.q1,1.);
    DepthGrid grid{};
    grid.mark({310,230,314,240,.001,c.backgroundQ});
    grid.mark({50,20,60,30,.1,.2});
    r.active=grid.active;
    r.clear=grid.behind(c.envelope,&r.peak);
    assert(r.peak==c.backgroundQ && r.clear);
    emit(r,"chase-range/ok/-/fit/-/1040","drawn");
    grid.mark({315,238,317,241,.001,c.envelope.q0});
    r.clear=grid.behind(c.envelope,&r.peak);
    assert(!r.clear && !grid.behind(c.envelope));
    emit(r,"chase-range/ok/-/background/inconsistent/1040","stock");
    g.blocked=true;
    emit(r,"blocked/-/-/blocked/blocked/0","stock");
    g.blocked=false;
    g.rear=0;
    emit(r,"chase-range/untracked/chase-range/geometry/inconsistent/0","held");
    g.top=false;
    c.pod.invalid=true;
    c.post.edge=true;
    emit(r,"landmarks/-/-/geometry/incomplete/0","stock");
    g.top=true;
    g.rear=8;
    c.pod.invalid=c.post.edge=false;
    r.active=false;
    r.peak=0;
    r.clear=true;
    g.bias=std::numeric_limits<float>::infinity();
    emit(r,"chase-range/ok/-/bias/inconsistent/1040","stock");
    c.palette=sable::passage;
    g.top=false;
    g.tunnel=true;
    r.flyby.glow={.1,.2,-8};
    r.flyby.jet={.3,.4,-9};
    r.flyby.edge=true;
    r.flyby.powerJet=.875;
    emit(r,"transit+flyby/-/-/geometry/inconsistent/0","stock");
}
