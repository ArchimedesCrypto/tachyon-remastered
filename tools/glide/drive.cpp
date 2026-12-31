// SPDX-License-Identifier: LGPL-2.1-or-later
#include <initializer_list>
#include "drive.h"
#include "engine_catalog.h"
#include "engine_bridge.h"
#include <string>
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

// Conservative screen bounds for spherical glow and capped jet volumes.
struct Bounds {
    double x0 = 640, y0 = 480, x1 = 0, y1 = 0;
    bool include(Vec p, double radius, double centerX=registration::centerX,
                 double centerY=registration::centerY, double focal=registration::focal,
                 double nearPlane=0) {
        if (!nearPlane && !(p.z < -1.0-radius)) return false;
        // Slopes of the two tangent rays in each axial plane. A projected
        // cube overestimates close halos badly, especially near the lens.
        const double d=-p.z, denom=d*d-radius*radius;
        if (d>radius) {
            const double scale=focal/denom;
            const double x=centerX+p.x*d*scale, y=centerY-p.y*d*scale;
            const double rx=radius*scale*std::sqrt(denom+p.x*p.x);
            const double ry=radius*scale*std::sqrt(denom+p.y*p.y);
            x0=std::fmin(x0,x-rx); x1=std::fmax(x1,x+rx);
            y0=std::fmin(y0,y-ry); y1=std::fmax(y1,y+ry);
            return true;
        }
        for (int i = 0; i < 8; ++i) {
            const double scale = focal / std::fmax(nearPlane,-p.z + ((i&1) ? radius : -radius));
            const double x = centerX + (p.x + ((i&2) ? radius : -radius))*scale;
            const double y = centerY - (p.y + ((i&4) ? radius : -radius))*scale;
            if (x < x0) x0 = x;
            if (x > x1) x1 = x;
            if (y < y0) y0 = y;
            if (y > y1) y1 = y;
        }
        return true;
    }
    // The cap disks have depth extent r*sin(theta). Use a tighter
    // projected box for nearly end-on cylinders.
    bool jet(Vec mouth, Vec axisDir, double length, double radius,
             double cx=registration::centerX, double cy=registration::centerY,
             double focal=registration::focal, double nearPlane=0) {
        Vec tip=mouth+axisDir*length;
        if (!nearPlane && !(mouth.z < -1.-radius && tip.z < -1.-radius)) return false;
        Vec start=mouth-axisDir*.13;
        const double dz=radius*std::sqrt(axisDir.x*axisDir.x+axisDir.y*axisDir.y);
        // A clipped side can reach its extremum between the caps.
        // Bound both endpoints at the clip plane too in that case.
        const bool clipped=std::fmin(-start.z,-tip.z)-dz<nearPlane;
        for (Vec p:{start,tip}) {
            for (double z:{clipped ? nearPlane : -p.z-dz,-p.z+dz}) {
                const double scale=focal/std::fmax(nearPlane,z);
                x0=std::fmin(x0,cx+(p.x-radius)*scale);
                x1=std::fmax(x1,cx+(p.x+radius)*scale);
                y0=std::fmin(y0,cy-(p.y+radius)*scale);
                y1=std::fmax(y1,cy-(p.y-radius)*scale);
            }
        }
        return true;
    }
    void emit(bool sideCut, bool full=false) const {
        const double left=std::fmax(sideCut ? presentation::Layout::L : full ? 0. : 1.,x0);
        const double right=std::fmin(sideCut ? presentation::Layout::R : full ? 640. : 639.,x1);
        const double top=std::fmax(full ? 0. : 1.,y0);
        const double bottom=std::fmin(full ? 480. : 479.,y1);
        if (left>=right || top>=bottom) return;
        glBegin(GL_QUADS);
        glVertex2d(left,top);
        glVertex2d(right,top);
        glVertex2d(right,bottom);
        glVertex2d(left,bottom);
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
        if (pass==Jet) {
            if (!bounds[i].jet(n.mouth,aft,length,reach*n.bore)) return false;
        } else if (!bounds[i].include(n.mouth,reach*n.bore)) return false;
    }
    if (!scene::backBuffer() || !prepare()) return false;

    glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_POLYGON_BIT|GL_SCISSOR_BIT);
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

Cluster authoritativeCluster(const engine_bridge::Instance& i) {
    Cluster result{};
    auto mul=[](const float* m,Vec v) {
        return Vec{m[0]*v.x+m[3]*v.y+m[6]*v.z,m[1]*v.x+m[4]*v.y+m[7]*v.z,
                   m[2]*v.x+m[5]*v.y+m[8]*v.z};
    };
    auto eye=[](Vec v) { return Vec{v.x,v.y,-v.z}; };
    auto direction=[&](Vec v) { return eye(mul(i.mat,mul(i.asset.axes,v))); };
    Vec aft=direction({0,0,-1});
    if (!(aft.length()>0)) return result;
    result.aft=aft*(1/aft.length());
    double scale=std::fmin(direction({1,0,0}).length(),direction({0,1,0}).length());
    Vec origin=eye(mul(i.mat,{i.asset.offset[0],i.asset.offset[1],i.asset.offset[2]})+
                   Vec{i.pos[0],i.pos[1],i.pos[2]});
    if (const auto* npc=i.propulsion.sockets) {
        if (npc->count>_countof(result.nozzles)) return {};
        for (unsigned k=0;k<npc->count;++k) {
            const auto& s=npc->sockets[k];
            Vec axis{s.dx,s.dy,s.dz};
            Vec side=axis.cross(std::abs(axis.y)<.9 ? Vec{0,1,0} : Vec{1,0,0});
            side=side*(1/side.length());
            double transverse=std::fmin(direction(side).length(),direction(axis.cross(side)).length());
            Vec along=direction(axis);
            double axial=along.length();
            if (!(axial>0 && transverse>0)) return {};
            result.nozzles[result.count++]={origin+direction({s.x,s.y,s.z}),s.bore*transverse,
                along*(1/axial),s.idleLength*axial,s.travelLength*axial};
        }
        return result;
    }
    if (i.propulsion.hullId>=_countof(fleet_drives::hulls)) return {};
    const auto& hull=fleet_drives::hulls[i.propulsion.hullId];
    for (unsigned k=0;k<hull.count;++k) {
        const auto& s=hull.sockets[k];
        result.nozzles[result.count++]={origin+direction({s.x,s.up,-s.aft}),s.bore*scale,
                                        result.aft,hull.idle,hull.travel};
    }
    return result;
}

namespace {
struct LiveShader {
    GLuint program;
    GLint axis,lens,limits,source,bore,settings;
};
LiveShader live{};
// The legacy shader uses ONE/ONE and an unclipped integration interval.
// Specialize only the interval and output for the bridge. A quad at a
// clamped depth lets a jet cross either plane even if its mouth is outside.
bool prepareLive() {
    if (live.program) return true;
    const char* vert=R"glsl(#version 120
uniform vec3 source;
uniform vec3 limits;
varying vec2 pixel;
void main() {
    pixel=gl_Vertex.xy;
    float w=clamp(-source.z,limits.x,limits.y);
    gl_ClipVertex=vec4(0,0,w,1);
    gl_Position=gl_ModelViewProjectionMatrix*vec4(pixel*w,1,w);
}
)glsl";
    std::string frag=plasma::fragment;
    auto change=[&](const char* key,const char* value) {
        auto at=frag.find(key);
        if (at==std::string::npos) return false;
        frag.replace(at,strlen(key),value);
        return true;
    };
    if (!change("uniform vec3 source;", "uniform vec3 source, limits;") ||
        !change("float lo = 0.0, hi = 100000.0;", "float lo=limits.x/-ray.z, hi=limits.y/-ray.z;") ||
        !change("vec4(pixel*(-source.z),1.0,-source.z)",
                "vec4(pixel*clamp(-source.z,limits.x,limits.y),1.0,clamp(-source.z,limits.x,limits.y))") ||
        !change("gl_FragColor = vec4(radiance*gain,0.0);",
                "if(w<limits.x || w>limits.y) discard; gl_FragColor=vec4(radiance*gain,1.0);"))
        return false;
    live.program=api.program(vert,frag.c_str());
    if (!live.program) return false;
    live.axis=api.uniform(live.program,"axis");
    live.lens=api.uniform(live.program,"lens");
    live.limits=api.uniform(live.program,"limits");
    live.source=api.uniform(live.program,"source");
    live.bore=api.uniform(live.program,"bore");
    live.settings=api.uniform(live.program,"settings");
    return true;
}
}

bool authoritativeReady() { return api.createShader && prepareLive(); }

unsigned AuthoritativeBatch::submit(const engine_bridge::Instance& i) {
    const auto& p=i.propulsion;
    if (!p.valid || (!p.boost && p.brightness<=0)) return 0;
    Cluster c=authoritativeCluster(i);
    if (!c.count || !authoritativeReady()) return 0;
    double power=p.boost ? 1. : std::fmin(1.,p.brightness/129.);
    double gain=std::sqrt(power)*(.75+.25*p.intensity/255.)*(p.boost ? 1.45 : .85);
    if (!active) {
        active=true;
        srgb=glIsEnabled(GL_FRAMEBUFFER_SRGB);
        glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
        glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_TRANSFORM_BIT);
        glMatrixMode(GL_MODELVIEW);
        glPushMatrix();
        glLoadIdentity();
        glEnable(GL_CLIP_PLANE0);
        glEnable(GL_CLIP_PLANE1);
        glDisable(GL_CULL_FACE);
        glDisable(GL_ALPHA_TEST);
        glDisable(GL_POLYGON_OFFSET_FILL);
        glDisable(GL_COLOR_SUM);
        glDisable(GL_FRAMEBUFFER_SRGB);
        glEnable(GL_DEPTH_TEST);
        glDepthFunc(GL_LEQUAL);
        glDepthMask(GL_FALSE);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        api.use(live.program);
    }
    GLdouble front[]={0,0,1,-i.nearZ},back[]={0,0,-1,i.farZ};
    glClipPlane(GL_CLIP_PLANE0,front);
    glClipPlane(GL_CLIP_PLANE1,back);
    set(live.lens,{i.cx,i.cy,i.focal});
    set(live.limits,{i.nearZ,i.farZ,0});
    unsigned submitted=0;
    for (unsigned j=0;j<c.count;++j) {
        const auto& n=c.nozzles[j];
        double length=(n.idle+n.travel*power)*(p.boost ? 1.65 : 1.);
        set(live.axis,n.axis);
        Vec tip=n.mouth+n.axis*length;
        double radius=plasma::jetReach*n.bore;
        if (std::fmax(-tip.z,-n.mouth.z)+radius<i.nearZ ||
            std::fmin(-tip.z,-n.mouth.z)-radius>i.farZ) continue;
        set(live.source,n.mouth);
        api.setFloat(live.bore,GLfloat(n.bore));
        for (Pass pass:{Halo,Jet}) {
            Bounds b;
            if (pass==Jet) b.jet(n.mouth,n.axis,length,radius,i.cx,i.cy,i.focal,i.nearZ);
            else b.include(n.mouth,plasma::haloReach*n.bore,i.cx,i.cy,i.focal,i.nearZ);
            set(live.settings,{length,gain,double(pass)});
            b.emit(presentation::active.wide,true);
        }
        ++submitted;
    }
    return submitted;
}

AuthoritativeBatch::~AuthoritativeBatch() {
    if (!active) return;
    api.use(previous);
    glPopMatrix();
    glPopAttrib();
    if (srgb) glEnable(GL_FRAMEBUFFER_SRGB);
}

unsigned drawAuthoritative(const engine_bridge::Instance& i) {
    AuthoritativeBatch batch;
    return batch.submit(i);
}

void release() {
    if (live.program) api.deleteProgram(live.program);
    live.program=0;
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
