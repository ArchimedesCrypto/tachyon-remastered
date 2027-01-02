// SPDX-License-Identifier: LGPL-2.1-or-later
// Compatibility GLSL for a glTF static study. Keep the driver's original projection and depth.
#pragma once
#include "engine_bridge.h"
#include <windows.h>
#include <GL/gl.h>
#include "scene.h"
namespace shading {
inline bool eligibleHull(const char* study) {
    if (!study) return false;
    static const char* const studies[]={
        "galspan_carrier","zeus_carrier","galspan_cruiser","galspan_destroyer","galspan_miner",
        "bora_carrier","bora_cruiser","bora_destroyer","bora_frigate","bora_minelayer","bora_miner",
        "heavy_freighter","light_freighter","luxury_liner","mineral_mining_vessel","sistine_barge",
        "science_vessel","tycho_brahe","deliverance","armon_patroli","star_patrol_capital",
        "haven","ibis","tern","minelayer_vessel",
        "FRGTRT.PAK","FRGTRTD.PAK","FRGTRTBA.PAK","FRGTRTBC.PAK","FRGTRTBD.PAK",
        "WGENTR.PAK","SGENTR.PAK","GENRTR.PAK","FRIGTWR.PAK"
    };
    for (auto name:studies) if (!std::strcmp(study,name)) return true;
    return false;
}
// Programs are shared with previews. Always write both enable masks.
struct SectorUniforms {
    GLint sun, response, fog, range, reflection;
    void locate(GLuint program) {
        auto& api=scene::api;
        sun=api.uniform(program,"sectorSun");
        response=api.uniform(program,"response");
        fog=api.uniform(program,"sectorFog");
        reflection=api.uniform(program,"hullReflection");
        range=api.uniform(program,"fogRange");
        api.setInt(api.uniform(program,"lightTable"),3);
    }
    void apply(const engine_bridge::SectorLight& s,bool eligible=false) const {
        auto& api=scene::api;
        const bool live=s.enabled && s.table;
        const auto& f=s.fog;
        api.setColor(sun,s.sun[0],s.sun[1],s.sun[2],live ? 1.f : 0.f);
        api.setColor(fog,f.rgb[0],f.rgb[1],f.rgb[2],live && f.enabled ? 1.f : 0.f);
        api.setVector(response,s.scaleQ16/65536.f,float(s.bias),live ? 1.f : 0.f);
        api.setFloat(reflection,live && eligible ? 1.f : 0.f);
        if (!live) return;
        api.setVector(range,f.nearEye,f.farEye,s.gain);
        api.activeTexture(GL_TEXTURE0+3);
        glBindTexture(GL_TEXTURE_2D,s.table);
    }
};
const char* const vertex = R"glsl(#version 120
attribute vec3 position;
attribute vec3 normal;
attribute vec2 texcoord;
uniform mat4 objectToCamera;
uniform vec3 lens;
varying vec3 eyePosition;
varying vec3 eyeNormal;
varying vec2 uv;
void main() {
    eyePosition = (objectToCamera * vec4(position, 1.0)).xyz;
    // Orthogonal columns, including reflections and nonuniform placement scales.
    mat3 m = mat3(objectToCamera);
    vec3 scale2 = vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]));
    eyeNormal = m * (normal / max(scale2,vec3(1e-12)));
    uv = texcoord;
    float w = -eyePosition.z;
    vec2 xy = lens.xy * w + lens.z * vec2(eyePosition.x, -eyePosition.y);
    gl_Position = gl_ModelViewProjectionMatrix * vec4(xy, 1.0, w);
}
)glsl";

const char* const fragment = R"glsl(#version 120
uniform vec4 tint;
uniform vec4 sectorSun, sectorColor, sectorFog;
uniform float hullReflection;
uniform vec3 response, fogRange;
uniform sampler2D lightTable;
uniform vec3 emission;
uniform vec3 attributes;
uniform vec3 enabledMaps;
uniform sampler2D paint;
uniform sampler2D surface;
uniform sampler2D lamps;
varying vec3 eyePosition;
varying vec3 eyeNormal;
varying vec2 uv;

vec3 decode(vec3 c) {
    return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(vec3(0.04045),c));
}
float fifth(float x) {
    return x*x*x*x*x;
}
vec3 illuminate(vec3 n, vec3 v, vec3 l, vec3 diffuse, vec3 f0, float rough, float area) {
    vec3 h = normalize(v+l);
    float nl = max(0.0, dot(n,l));
    float nv = max(0.001, dot(n,v));
    float nh = max(0.0, dot(n,h));
    float vh = max(0.0, dot(v,h));
    float a = min(1.0, rough*rough + area);
    float a2 = a*a;
    float t = nh*nh*(a2-1.0)+1.0;
    float distribution = a2 / (3.14159265*t*t);
    float k = 0.125 * (rough+1.0)*(rough+1.0);
    float visibility = 0.25 / ((nl*(1.0-k)+k)*(nv*(1.0-k)+k));
    vec3 fresnel = f0 + (1.0-f0)*fifth(1.0-vh);
    return nl * ((1.0-fresnel)*diffuse/3.14159265 + fresnel*distribution*visibility);
}

vec3 encode(vec3 c) {
    return mix(c*12.92,1.055*pow(c,vec3(1.0/2.4))-0.055,step(vec3(.0031308),c));
}
vec3 retail(float j) {
    return texture2D(lightTable,vec2((clamp(j,-256.0,510.0)+256.5)/1024.0,.5)).rgb;
}
void main() {
    vec3 base = tint.rgb;
    if (enabledMaps.x > 0.5) base *= decode(texture2D(paint,uv).rgb);
    vec2 mr = attributes.xy;
    if (enabledMaps.y > 0.5) mr *= texture2D(surface,uv).bg;
    vec3 light = emission;
    if (enabledMaps.z > 0.5) light *= decode(texture2D(lamps,uv).rgb);
    float metal = mr.x;
    float rough = clamp(mr.y, 0.075, 1.0);
    vec3 n = normalize(eyeNormal);
    vec3 v = normalize(-eyePosition);
    vec3 r = reflect(-v,n);
    vec3 diffuse = (1.0-metal)*base;
    vec3 f0 = mix(vec3(0.04), base, metal);
    if (response.z > .5) {
        // 4B4D70 / 4B4DF0 truncate twice, before and after storm scaling.
        float q = floor(128.0*max(dot(n,sectorSun.xyz),0.0));
        float j = 2.0*clamp(floor(q*response.x),0.0,127.0)+response.y;
        vec3 table = retail(j);
        vec3 shade = retail(response.y);
        vec3 key = max(table-shade,vec3(0.0));
        // Modulate encoded paint like Glide. Recover some shadow detail
        // on the remeshed surfaces using only the sector's own ambient.
        vec3 paintCode = encode(max(base,vec3(0.0)));
        vec3 bounce = .86*shade*(1.0-smoothstep(vec3(.06),vec3(.16),table));
        vec3 spec = illuminate(n,v,sectorSun.xyz,vec3(0.0),f0,rough,.03);
        vec3 hull = paintCode*(table+bounce)+key*metal*min(spec,vec3(.085));
        if (hullReflection > .5) {
            float fullJ = 2.0*clamp(floor(128.0*response.x),0.0,127.0)+response.y;
            vec3 spanRGB = max(retail(fullJ)-shade,vec3(0.0));
            float gloss = 1.0-rough;
            float grazing = fifth(1.0-clamp(dot(n,v),0.0,1.0));
            vec3 F = mix(f0,max(f0,vec3(gloss)),grazing);
            float facing = .5+.5*clamp(dot(r,sectorSun.xyz),-1.0,1.0);
            vec3 env = .32*shade + .075*spanRGB*mix(.15,facing*facing,gloss);
            hull += min(vec3(.035),metal*gloss*F*env);
        }
        if (sectorFog.a > .5) {
            float fade = clamp((-eyePosition.z-fogRange.x)/(fogRange.y-fogRange.x),0.0,1.0);
            hull = mix(hull,sectorFog.rgb,fade);
        }
        vec3 lamp = (light*(2.51*light+.03))/(light*(2.43*light+.59)+.14);
        gl_FragColor = vec4(clamp(fogRange.z*hull+encode(lamp),0.0,1.0),tint.a);
        return;
    }
    float edge = fifth(1.0-clamp(dot(n,v),0.0,1.0));
    // Low neutral skylight. Blur out the environment as the microsurface
    // gets rougher, retaining a grazing reflection on polished edges.
    vec3 floorLight = vec3(0.018,0.020,0.024);
    vec3 sky = vec3(0.065,0.073,0.085);
    bool sol = sectorSun.w > 0.5;
    if (sol) {
        floorLight = vec3(min(.08,.032*sectorColor.a));
        sky = vec3(min(.08,.048*sectorColor.a));
    }
    vec3 ambient = mix(floorLight,sky,0.5+0.5*n.y);
    vec3 environment = mix(floorLight,sky,0.5+0.5*r.y*(1.0-rough));
    vec3 fresnel = mix(f0,max(f0,vec3(1.0-rough)),edge);
    vec3 lit = ambient*(1.0-fresnel)*diffuse + environment*fresnel*(1.0-0.65*rough);
    if (sol) {
        lit += sectorColor.rgb*illuminate(n,v,sectorSun.xyz,diffuse,f0,rough,.03);
    } else {
        // Camera-space sun, aft rim and bounce for the compatibility pass.
        lit += vec3(2.35,2.20,2.00)*illuminate(n,v,normalize(vec3(-0.76,0.61,0.24)),diffuse,f0,rough,0.10);
        lit += vec3(0.86,1.16,1.35)*illuminate(n,v,normalize(vec3(0.46,0.64,-0.62)),diffuse,f0,rough,0.075);
        lit += vec3(0.12,0.14,0.17)*illuminate(n,v,normalize(vec3(0.51,-0.18,0.84)),diffuse,f0,rough,0.30);
    }

    // Reduce saturation slightly on reflective paint before the per-channel
    // curve. Keep the authored lamp colors independent of the rig.
    lit = mix(lit,vec3(dot(lit,vec3(0.2126,0.7152,0.0722))),0.085);
    // ACES fitted curve in linear light, followed by the sRGB transfer.
    vec3 x = max(vec3(0.0),(sol ? .80 : .92)*lit + light);
    vec3 c = (x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14);
    c = mix(c*12.92,1.055*pow(c,vec3(1.0/2.4))-0.055,step(vec3(0.0031308),c));
    gl_FragColor = vec4(attributes.z * clamp(c,0.0,1.0), tint.a);
}
)glsl";
} // namespace shading
