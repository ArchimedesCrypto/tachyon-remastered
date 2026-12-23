// SPDX-License-Identifier: LGPL-2.1-or-later
// A compact emitting volume for each nozzle. No sampled pictures or game art.
#pragma once
namespace plasma {
const char* const vertex = R"glsl(#version 120
uniform vec3 source;
varying vec2 pixel;
void main() {
    pixel = gl_Vertex.xy;
    float w = -source.z;
    gl_Position = gl_ModelViewProjectionMatrix * vec4(pixel*w, 1.0, w);
}
)glsl";

const char* const fragment = R"glsl(#version 120
uniform vec3 source;
uniform vec3 axis;
uniform vec3 lens;
uniform vec3 settings; // length, intensity, signed pass (negative for the central bell)
varying vec2 pixel;

void main() {
    vec3 ray = normalize(vec3((pixel-lens.xy)*vec2(1.0,-1.0)/lens.z, -1.0));
    float gain = settings.y;
    float w = -source.z;
    vec3 radiance;
    bool central = settings.z < 0.0;
    float pass = abs(settings.z);
    if (pass < 3.0) {
        // Bloom at the two exits and a tight hot ring viewed from the rear.
        vec3 offset = ray*dot(ray,source)-source;
        float r2 = dot(offset,offset);
        if (central) {
            if (r2 > 2.25) discard;
            float corona=(sqrt(r2)-.483)*12.;
            radiance=vec3(.067,.64,.84)*(.48*exp(-2.55*r2)+.22*exp(-corona*corona));
            w-=.158;
        } else if (pass < 1.5) {
            if (r2 > 4.0) discard;
            radiance = vec3(.035,.40,.88) * (.37*exp(-2.4*r2)+.14*exp(-1.2*r2));
            w -= .18;
        } else {
            if (r2 > .56) discard;
            float ring = (sqrt(r2)-.41)*10.0;
            radiance = vec3(.50,.93,1.0) * (.67*exp(-6.8*r2)+.43*exp(-ring*ring));
            w -= .08;
        }
    } else {
        // Intersect the eye ray with a finite circular cylinder in camera space.
        // Radial emission then tapers inside it. This also works looking down the axis.
        float len = settings.x;
        float cosine = dot(ray,axis);
        float axial = dot(source,axis);
        vec3 a = ray - axis*cosine;
        vec3 b = source - axis*axial;
        float aa = dot(a,a);
        float ab = dot(a,b);
        float bb = dot(b,b)-.7744;
        float lo = 0.0, hi = 100000.0;
        if (aa > .0000001) {
            float det = ab*ab-aa*bb;
            if (det <= 0.0) discard;
            float root = sqrt(det);
            lo = max(lo,(ab-root)/aa);
            hi = min(hi,(ab+root)/aa);
        } else if (bb >= 0.0) discard;
        if (abs(cosine) > .00001) {
            float along0 = (axial-.13)/cosine;
            float along1 = (axial+len)/cosine;
            lo = max(lo,min(along0,along1));
            hi = min(hi,max(along0,along1));
        } else if (axial > .13 || axial < -len) discard;
        if (lo >= hi || hi-lo > len+2.0) discard;
        float stepSize = (hi-lo)/12.0;
        float t = lo + .5*stepSize;
        vec3 energy = vec3(0.0);
        for (int i = 0; i < 12; ++i) {
            float z = max(0.0,t*cosine-axial);
            float u = clamp(z/len,0.0,1.0);
            vec3 radial = t*a-b;
            float r2 = dot(radial,radial);
            float wave = sin(z*7.9 - u*u*5.9 - gain*.7);
            float radius = (.42 + .042*wave)*(1.0-.69*u);
            float f = r2/(radius*radius);
            float falloff = (1.0-u)*(1.0-u);
            vec3 outer = mix(vec3(.014,.65,.96),vec3(.045,.085,.82),smoothstep(.04,.78,u));
            if (central) {
                // A warm exhaust sheath and a blue core under the two concentric rings.
                outer=mix(vec3(.085,.61,.74),vec3(.93,.24,.037),smoothstep(.16,.89,u));
                float sheath=(sqrt(r2)-.52*(1.0-.8*u))*10.;
                energy+=vec3(.57,.31,.082)*exp(-sheath*sheath)*(.38+.23*wave)*(1.-u);
            }
            float knot = .81+.19*wave;
            energy += (outer*(.75*exp(-.95*f)+.17*exp(-.46*f)) +
                       vec3(.92,1.4,1.24)*knot*exp(-3.8*f)) *
                       (falloff+.31*sin(3.14159*u)) * (1.0-smoothstep(.43,.77,r2));
            t += stepSize;
        }
        radiance = vec3(1.0)-exp(-energy*(stepSize*2.12));
        w = -ray.z*(lo+.20*(hi-lo));
    }
    // Project directly into the same depth range as the visible ship. Never write depth.
    vec4 clip = gl_ModelViewProjectionMatrix * vec4(pixel*w,1.0,w);
    // The quad lies at the socket. Add only the depth change along the ray
    // to its hardware depth, which may include the camera's polygon offset.
    vec4 base = gl_ModelViewProjectionMatrix * vec4(pixel*(-source.z),1.0,-source.z);
    gl_FragDepth = gl_FragCoord.z + .5*gl_DepthRange.diff*(clip.z/clip.w-base.z/base.w);
    gl_FragColor = vec4(radiance*gain,0.0);
}
)glsl";
} // namespace plasma
