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
    vec3 ambient = mix(vec3(0.092,0.123,0.17),vec3(0.39,0.44,0.5),0.5+0.5*n.y);
    vec3 reflections = mix(vec3(0.035,0.047,0.071), vec3(0.38,0.5,0.63),0.5+0.5*r.y);
    // Broad reflection bands suggest the two studio soft lights in the glass and trim.
    float band = abs(r.y - 0.32*r.x - 0.36);
    reflections += vec3(0.58,0.71,0.84)*(1.0-smoothstep(0.02,0.06+rough*0.38,band));
    reflections += vec3(0.74,0.44,0.22)*pow(max(0.0,dot(r,normalize(vec3(-0.6,-0.4,0.65)))),10.0);
    vec3 lit = ambient*diffuse + reflections*mix(f0,vec3(1.0-0.6*rough),edge);
    lit += vec3(3.7,3.43,3.0)*illuminate(n,v,normalize(vec3(-0.53,0.73,0.55)),diffuse,f0,rough,0.18);
    lit += vec3(0.79,1.12,1.4)*illuminate(n,v,normalize(vec3(0.86,0.1,0.51)),diffuse,f0,rough,0.26);
    lit += vec3(1.96,2.24,2.95)*illuminate(n,v,normalize(vec3(0.26,0.31,-0.92)),diffuse,f0,rough,0.09);
    vec3 c = max(vec3(0.0),lit + light);
    // Soft shoulder for metal and emission, then compensate the lab's display ramp.
    c = c*(1.0+0.22*c)/(1.0+c);
    c = mix(c*12.92,1.055*pow(c,vec3(1.0/2.4))-0.055,step(vec3(0.0031308),c));
    gl_FragColor = vec4(attributes.z * clamp(c,0.0,1.0), tint.a);
}
)glsl";
} // namespace shading
