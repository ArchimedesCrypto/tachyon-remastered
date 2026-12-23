// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cmath>
#include <limits>
#include "registration.h"

using namespace registration;

Region sample(Vec v) {
    Region r;
    r.batches = 1;
    const double q = -1/v.z;
    const double x = centerX + focal*v.x*q;
    const double y = centerY - focal*v.y*q;
    for (int i = 0; i < 3; ++i) {
        r.add(x-1, y-1, q);
        r.add(x+1, y+1, q);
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

int main() {
    Frame pose = {};
    for (int i = 0; i < 80; ++i) {
        const double angle = i * .08;
        Candidate c = triangle(angle);
        assert(c.fit(pose));
        assert(pose.error < 1e-8);
        assert(std::fabs(pose.up.y - 1) < 1e-8);
        assert(std::fabs(pose.forward.x - std::sin(angle)) < 1e-8);
        assert((pose.world(0,0,-6.75) - c.drive.estimate()).length() < 1e-8);
        assert((pose.world(0,0,8.2) - c.nose.estimate()).length() < 1e-8);
    }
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
