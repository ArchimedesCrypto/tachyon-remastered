// SPDX-License-Identifier: LGPL-2.1-or-later
#include "bolts.h"
#include "airframe.h"
#include "scene.h"
#include "GLRender.h"

namespace bolts {
namespace {
using scene::api;
GLuint program=0;
bool tried=false;
GLint endpoint0, endpoint1, settings;
unsigned submitted[4]={}, missed[4]={};

const char* const vertex=R"glsl(#version 120
varying vec2 pixel;
varying vec4 chart;
void main() {
    pixel=gl_Vertex.xy;
    chart=vec4(gl_MultiTexCoord0.stq,gl_Vertex.z);
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

const char* const fragment=R"glsl(#version 120
varying vec2 pixel;
varying vec4 chart;
uniform vec3 startPoint, endPoint;
uniform vec4 pulse; // effect, width multiplier, light gain, minimum radius
void main() {
    float q=startPoint.z;
    vec3 light;
    if (pulse.x<1.5) {
        vec2 path=endPoint.xy-startPoint.xy;
        float len2=dot(path,path);
        float t=clamp(dot(pixel-startPoint.xy,path)/max(.00001,len2),0.0,1.0);
        q=mix(startPoint.z,endPoint.z,t);
        // Interpolate reciprocal depth in screen space. The closed light volume
        // tapers near both ends so a pulse can be seen from either direction.
        vec2 delta=pixel-(startPoint.xy+path*t);
        float edge=min(t,1.0-t);
        float taper=mix(1.0,.29+.71*smoothstep(0.0,.22,edge),smoothstep(.3,4.0,len2));
        float fullWidth=174.0*q*pulse.y;
        float radius=max(fullWidth*taper,pulse.w);
        float a2=dot(delta,delta)/(radius*radius);
        if (a2>13.0) discard;
        float spine=exp(-12.7*a2);
        float field=exp(-2.90*a2);
        float glow=exp(-.56*a2);
        float coil=.76+.24*cos(43.9823*t);
        vec3 core=vec3(1.1,1.18,1.2)*spine;
        vec3 sheath=vec3(.018,.74,1.0)*field;
        vec3 corona=vec3(.075,.21,.68)*glow*coil;
        float distant=clamp(fullWidth/pulse.w,.16,1.0);
        light=(core+sheath+corona)*distant;
    } else {
        // Preserve the camera tilt of the small end cap and its true depth.
        vec2 p=2.0*chart.xy/chart.z-1.0;
        q=chart.w;
        float d=dot(p,p);
        if (d>1.0) discard;
        if (pulse.x<2.5) {
            light=vec3(.84,1.18,1.24)*exp(-3.6*d);
        } else {
            float ring=(sqrt(d)-.27)*22.0;
            vec3 bloom=vec3(.035,.48,1.0)*(.45*exp(-12.0*d)+.12*exp(-4.4*d));
            light=bloom+vec3(.126,.48,.85)*.072*exp(-ring*ring);
        }
        light*=1.0-smoothstep(.64,1.0,d);
    }
    vec4 clip=gl_ModelViewProjectionMatrix*vec4(pixel,q,1.0);
    gl_FragDepth=gl_DepthRange.near+gl_DepthRange.diff*(.5+.5*clip.z/clip.w);
    gl_FragColor=vec4(light*(.5*pulse.z),0.0);
}
)glsl";

bool prepare() {
    if (tried) return program!=0;
    if (!api.programInfo) return false;
    tried=true;
    program=api.program(vertex,fragment);
    if (!program) return false;
    endpoint0=api.uniform(program,"startPoint");
    endpoint1=api.uniform(program,"endPoint");
    settings=api.uniform(program,"pulse");
    if (endpoint0<0 || endpoint1<0 || settings<0) {
        api.deleteProgram(program);
        program=0;
        return false;
    }
    return true;
}

void set(GLint id,Vec v) {
    api.setVector(id,float(v.x),float(v.y),float(v.z));
}

bool render(Pass pass,const light::Bounds& b,const TVertexStruct* v,const TTextureStruct* uv,long count) {
    if (b.edges || b.q.hi>.49 || b.q.lo<.0001 || b.u.width()<.94 || b.v.width()<.94 ||
        b.a.lo<.98 || b.r.lo<.95 || b.g.lo<.95 || b.b.lo<.95) return false;
    const double minimum=.79*480/OpenGL.WindowHeight;
    Segment line;
    double pad=0;
    if (pass==Trail) {
        if (!line.fit(v,count)) return false;
        pad=std::fmax(minimum,174*b.q.hi)*3.66;
    } else {
        if (!flare(pass,v,count) || b.x.width()>180 || b.y.width()>180) return false;
    }
    // Do not draw outside the logical viewport or turn a near-plane
    // degeneracy into a very large flash.
    const double x0=std::fmax(1.,b.x.lo-pad), x1=std::fmin(639.,b.x.hi+pad);
    const double y0=std::fmax(1.,b.y.lo-pad), y1=std::fmin(479.,b.y.hi+pad);
    if (pad>88 || !(x1>x0 && y1>y0)) return false;
    GLint current=0, framebuffer=0, target=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&framebuffer);
    glGetIntegerv(GL_DRAW_BUFFER,&target);
    if (current || framebuffer || target!=GL_BACK || !prepare()) return false;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE,GL_ONE);
    api.use(program);
    set(endpoint0,line.first);
    set(endpoint1,line.last);
    api.setColor(settings,float(pass),.78f,float(b.r.midpoint()),float(minimum));
    if (pass==Trail) {
        glBegin(GL_QUADS);
        glVertex3d(x0,y0,line.first.z);
        glVertex3d(x1,y0,line.first.z);
        glVertex3d(x1,y1,line.first.z);
        glVertex3d(x0,y1,line.first.z);
        glEnd();
    } else {
        glBegin(GL_TRIANGLES);
        for (long i=0;i<count;++i) {
            const auto& p=v[i];
            const auto& t=uv[i];
            glTexCoord4f(t.as,t.at,0,t.aoow); glVertex3f(p.ax,p.ay,p.az);
            glTexCoord4f(t.bs,t.bt,0,t.boow); glVertex3f(p.bx,p.by,p.bz);
            glTexCoord4f(t.cs,t.ct,0,t.coow); glVertex3f(p.cx,p.cy,p.cz);
        }
        glEnd();
    }
    api.use(0);
    glPopAttrib();
    return true;
}
} // namespace

bool draw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    const Pass pass=identify(key,count);
    if (!pass || !plates::enabled() || !airframe::available() || !OpenGL.WindowHeight ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        OpenGL.SrcBlend!=GL_SRC_ALPHA || OpenGL.DstBlend!=GL_ONE) return false;
    light::Bounds b;
    const bool ok=b.collect(v,c,uv,count) && render(pass,b,v,uv,count);
    if (ok) ++submitted[pass]; else ++missed[pass];
    const unsigned seen=submitted[pass]+missed[pass];
    if (seen==1 || (ok && submitted[pass]==1) || seen%1000==0) {
        GlideMsg("Pulse: pass=%u shown=%u fallback=%u width=%.3f height=%.3f length=%.3f\n",
                 unsigned(pass),submitted[pass],missed[pass],b.dx.width(),b.dy.width(),b.dz.width());
    }
    return ok;
}

void release() {
    if (program) api.deleteProgram(program);
    program=0;
    tried=false;
    for (int i=0;i<4;++i) submitted[i]=missed[i]=0;
}
} // namespace bolts
