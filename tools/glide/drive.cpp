// SPDX-License-Identifier: LGPL-2.1-or-later
#include <initializer_list>
#include "drive.h"
#include "driver_effects.h"
#include "layout.h"
#include "plasma.h"
#include "scene.h"

namespace drive {
namespace {
using scene::api;
GLuint program = 0;
GLint source, axis, lens, settings, bore;
bool tried = false;
unsigned drawn[5] = {}, tripled[5] = {}, sideJets = 0;

bool prepare() {
    if (tried) return program != 0;
    tried = true;
    program = api.program(plasma::vertex, plasma::fragment);
    if (!program) return false;
    source = api.uniform(program, "source");
    axis = api.uniform(program, "axis");
    lens = api.uniform(program, "lens");
    settings = api.uniform(program, "settings");
    bore = api.uniform(program, "bore");
    if (source < 0 || axis < 0 || lens < 0 || settings < 0 || bore < 0) {
        api.deleteProgram(program);
        program = 0;
        return false;
    }
    return true;
}

// Conservative screen bounds of a sphere swept along each nozzle axis.
struct Bounds {
    double x0 = 640, y0 = 480, x1 = 0, y1 = 0;
    bool include(Vec p, double radius) {
        using namespace registration;
        if (!(p.z < -1.0-radius)) return false;
        for (int i = 0; i < 8; ++i) {
            const double scale = focal / (-p.z + ((i&1) ? radius : -radius));
            const double x = centerX + (p.x + ((i&2) ? radius : -radius))*scale;
            const double y = centerY - (p.y + ((i&4) ? radius : -radius))*scale;
            if (x < x0) x0 = x;
            if (x > x1) x1 = x;
            if (y < y0) y0 = y;
            if (y > y1) y1 = y;
        }
        return true;
    }
    void emit(bool sideCut) const {
        const double left=std::fmax(sideCut ? presentation::Layout::L : 1.,x0);
        const double right=std::fmin(sideCut ? presentation::Layout::R : 639.,x1);
        glBegin(GL_QUADS);
        glVertex2d(left,std::fmax(1.,y0));
        glVertex2d(right,std::fmax(1.,y0));
        glVertex2d(right,std::fmin(479.,y1));
        glVertex2d(left,std::fmin(479.,y1));
        glEnd();
    }
};

void set(GLint id, Vec v) {
    api.setVector(id, GLfloat(v.x), GLfloat(v.y), GLfloat(v.z));
}
} // namespace

// BURNCARD has its own animated source. Keep the measured intensity
// and use it to offset the shock pattern on consecutive power settings.
bool boostCard(const light::Bounds& b,float& phase) {
    if (b.points<6 || b.q.hi>2*b.q.lo || b.x.width()<.25 || b.y.width()<.25) return false;
    phase=float(std::fmod(phase+.25*std::fmin(1.,b.a.hi),1.));
    return true;
}

bool draw(const Frame& at, Pass pass, double power, bool sideCut) {
    if (!(power > .001 && power <= 1.001) ||
        (pass != Halo && pass != Diffuser && pass != Jet)) return false;
    const auto* hull=enginesFor(at.hull);
    if (!hull || at.view.units!=1) return false;
    const bool single=at.hull==registration::Hull::Sable;
    if (sideCut) {
        // Wide mode also contains safe, cinematic and inset projections.
        // Require the actual full WorldView before taking over this pass.
        if (!single || pass!=Jet || !presentation::active.wide) return false;
        GLdouble m[16];
        glGetDoublev(GL_PROJECTION_MATRIX,m);
        if (!(std::fabs(m[0]*presentation::Layout::W-2)<1e-5 &&
              std::fabs(m[12]+registration::centerX*m[0])<1e-5 &&
              std::fabs(m[5]*480+2)<1e-5 && std::fabs(m[13]-1)<1e-5)) return false;
    }
    const Cluster engines = cluster(at);
    const Vec aft = engines.aft;
    const bool fleet=!single && at.hull!=registration::Hull::Kite;
    double length = (hull->idle+hull->travel*power)*(fleet ? at.scale : 1.);
    const double gain = (single ? .82 : ((at.support & registration::Chase) ? .82 : 1.15))*std::sqrt(power);
    const bool closeBell=single && (at.support&registration::RearZoom);
    // Extent of each pass in nozzle radii. Match the limits in the shader.
    const double reach = pass == Jet ? plasma::jetReach :
                         pass == Halo ? plasma::haloReach : plasma::ringReach;
    if (pass==Jet && (at.support & registration::Chase) && aft.z>.9) {
        for (unsigned i = 0; i < engines.count; ++i) {
            const Nozzle& n = engines.nozzles[i];
            length=std::fmin(length,(-n.mouth.z-reach*n.bore-1.05)/aft.z);
        }
        if (!(length>(closeBell ? .84 : single ? 1. : 1.5))) return false;
    }
    Bounds bounds[4];
    for (unsigned i = 0; i < engines.count; ++i) {
        const Nozzle& n = engines.nozzles[i];
        if (!bounds[i].include(n.mouth, reach*n.bore) ||
            (pass == Jet && !bounds[i].include(n.mouth + aft*length, reach*n.bore))) return false;
    }
    if (!scene::backBuffer() || !prepare()) return false;

    glPushAttrib(GL_ALL_ATTRIB_BITS);
    if ((at.support&registration::Opening) && !scene::clipOpening()) {
        glPopAttrib();
        return false;
    }
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_LIGHTING);
    glDisable(GL_FOG);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_COLOR_SUM);
    scene::hullOffset(at.biasUnits);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_FALSE);
    glDepthFunc(GL_LEQUAL);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE);
    api.use(program);
    set(axis, aft);
    set(lens, {registration::centerX,registration::centerY,registration::focal});
    set(settings, {length, gain, double(pass)});
    for (unsigned i = 0; i < engines.count; ++i) {
        set(source, engines.nozzles[i].mouth);
        api.setFloat(bore, GLfloat(engines.nozzles[i].bore));
        bounds[i].emit(sideCut);
    }
    api.use(0);
    glPopAttrib();
    if (sideCut) ++sideJets;
    if (single && !tripled[pass]++)
        GlideMsg("Drive: triple emitters active pass=%u power=%.3f\n", unsigned(pass), power);
    if (!single && !fleet && !drawn[pass]++)
        GlideMsg("Drive: twin emitters active pass=%u power=%.3f\n", unsigned(pass), power);
    return true;
}

void release() {
    if (program) api.deleteProgram(program);
    if (tried) GlideMsg("Drive: submitted halo=%u diffuser=%u jet=%u\n", drawn[Halo], drawn[Diffuser], drawn[Jet]);
    if (tripled[Halo] || tripled[Jet])
        GlideMsg("Drive: triple halo=%u jet=%u\n", tripled[Halo], tripled[Jet]);
    if (sideJets) GlideMsg("Drive: Sable side jets=%u\n", sideJets);
    sideJets = 0;
    for (auto& count : tripled) count = 0;
    for (auto& count : drawn) count = 0;
    tried = false;
    program = 0;
}
} // namespace drive
