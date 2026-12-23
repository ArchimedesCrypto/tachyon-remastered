// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cmath>
#include <limits>
#include "registration.h"
#include "drive.h"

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

void exhaust(const Frame& pose) {
    const Vec base = pose.world(0, 0, -6.75);
    const Vec port = drive::socket(pose, -1), starboard = drive::socket(pose, 1);
    assert(((port+starboard)*.5-base).length() < 1e-9);
    assert(std::fabs((port-starboard).length()-4.24*drive::modelScale) < 1e-9);
    materials::Key tag{0x8d91e5450354201cULL, 1, 64, 64, 5};
    assert(drive::identify(tag, 1, 32) == drive::Jet);
    assert(!drive::identify(tag, 0, 32));
    assert(!drive::identify(tag, 2, 32));
    assert(!drive::identify(tag, 1, 31));
    tag.width = 32;
    assert(!drive::identify(tag, 1, 32));
    tag = {0x36b58b65c19a3e25ULL, 1, 32, 32, 5};
    assert(drive::identify(tag, 1, 24) == drive::Diffuser);
    tag = {0x79babb1c74271c2eULL, 1, 64, 64, 5};
    assert(drive::identify(tag, 1, 16) == drive::Halo);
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

int main() {
    Frame pose = {};
    for (int i = 0; i < 80; ++i) {
        const double angle = i * .08;
        Candidate c = triangle(angle);
        assert(c.fit(pose));
        exhaust(pose);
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
