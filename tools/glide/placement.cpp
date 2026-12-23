// SPDX-License-Identifier: LGPL-2.1-or-later
// Test placement within the driver's normal scene pass, with the application's depth buffer.
#include "registration.h"
#include "placement.h"
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"

namespace placement {
namespace {
using namespace registration;
Candidate candidate;
unsigned frameNumber = 0;
unsigned appeared = 0, accepted = 0, clusters = 0, largest = 0;
unsigned fitted = 0;
double worst = 0;
bool enabled() {
    static const bool marker = GetFileAttributesA("LabShape.marker") != INVALID_FILE_ATTRIBUTES;
    return marker;
}

void vertex(Vec v) {
    const double w = -v.z;
    glVertex4d(centerX*w + v.x*focal, centerY*w - v.y*focal, 1.0, w);
}

void marker(const Frame& at) {
    // An independent three-dimensional survey vane, raised off the craft's center.
    const Vec front = at.world(0, 2.75, 5.50);
    const Vec left = at.world(2.6, 2.75, -1.75);
    const Vec right = at.world(-1.55, 2.75, -1.75);
    const Vec ridge = at.world(0, 4.4, -1.20);
    const Vec keel = at.world(0, .6, -1.20);

    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_LIGHTING);
    glDisable(GL_FOG);
    glDisable(GL_BLEND);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDisable(GL_COLOR_SUM);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDepthMask(GL_TRUE);
    glBegin(GL_TRIANGLES);
    glColor3ub(0, 238, 226);
    vertex(front); vertex(left); vertex(ridge);
    glColor3ub(255, 120, 32);
    vertex(front); vertex(right); vertex(ridge);
    glColor3ub(28, 96, 162);
    vertex(left); vertex(right); vertex(ridge);
    glColor3ub(245, 231, 202);
    vertex(front); vertex(left); vertex(keel);
    glColor3ub(91, 57, 169);
    vertex(front); vertex(right); vertex(keel);
    glColor3ub(20, 59, 89);
    vertex(left); vertex(right); vertex(keel);
    glEnd();
    glPopAttrib();
}
} // namespace

void batch(const materials::Key& key, const TVertexStruct* v, long count, bool eligible) {
    if (!enabled()) return;
    if (!eligible || !plates::mapped(key) || !v || count < 1 || Glide.WindowWidth != 640 ||
        Glide.WindowHeight != 480 || Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT) {
        flush();
        return;
    }
    if (candidate.batches && candidate.palette != key.palette) flush();
    candidate.palette = key.palette;
    ++candidate.batches;
    Region* region = candidate.region(key.tag);
    if (region) {
        ++region->batches;
        for (long i = 0; i < count; ++i) {
            const auto& t = v[i];
            region->add(t.ax,t.ay,t.az);
            region->add(t.bx,t.by,t.bz);
            region->add(t.cx,t.cy,t.cz);
        }
    }
}

void flush() {
    if (!candidate.batches) return;
    ++clusters;
    if (candidate.batches > largest) largest = candidate.batches;
    Frame result = {};
    if (candidate.fit(result)) {
        ++fitted;
        if (result.error > worst) worst = result.error;
        marker(result);
    }
    candidate = {};
}

void present() {
    if (!enabled()) return;
    flush();
    ++frameNumber;
    if (clusters) ++appeared;
    if (fitted) ++accepted;
    if (frameNumber == 1 || (appeared == 1 && clusters) || (accepted == 1 && fitted) || frameNumber % 120 == 0) {
        GlideMsg("Placement: frame=%u candidates=%u fitted=%u runs=%u longest=%u matches=%u error=%.4f\n",
                 frameNumber, appeared, accepted, clusters, largest, fitted, worst);
    }
    clusters = largest = fitted = 0;
    worst = 0;
}

void release() {
    frameNumber = appeared = accepted = clusters = largest = fitted = 0;
    candidate = {};
    worst = 0;
}
} // namespace placement
