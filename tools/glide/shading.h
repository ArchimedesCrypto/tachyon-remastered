// SPDX-License-Identifier: LGPL-2.1-or-later
// Compatibility GLSL for a glTF static study. Keep the driver's original projection and depth.
#pragma once
namespace shading {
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
    eyeNormal = mat3(objectToCamera) * normal;
    uv = texcoord;
    float w = -eyePosition.z;
    vec2 xy = lens.xy * w + lens.z * vec2(eyePosition.x, -eyePosition.y);
    gl_Position = gl_ModelViewProjectionMatrix * vec4(xy, 1.0, w);
}
)glsl";

const char* const fragment = R"glsl(#version 120
uniform vec4 tint;
uniform vec4 sectorSun, sectorColor;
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
