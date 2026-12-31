// SPDX-License-Identifier: LGPL-2.1-or-later
// A compact emitting volume for each nozzle. No sampled pictures or game art.
#pragma once
namespace plasma {
// Outer limits in nozzle radii. The fragment shader fades to zero at each one.
constexpr double haloReach=5.2, ringReach=2.4, jetReach=2.1;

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
uniform vec3 settings; // length, intensity, pass
uniform float bore;    // clear radius of this nozzle
varying vec2 pixel;

void main() {
    vec3 ray = normalize(vec3((pixel-lens.xy)*vec2(1.0,-1.0)/lens.z, -1.0));
    float gain = settings.y;
    float w = -source.z;
    vec3 radiance;
    if (settings.z < 3.0) {
        // Bloom at each exit and a tight hot ring viewed from the rear.
        vec3 offset = ray*dot(ray,source)-source;
        float r2 = dot(offset,offset)/(bore*bore);
        float r = sqrt(r2);
        if (settings.z < 1.5) {
            if (r > 5.2) discard;
            radiance = vec3(1.0,.83,.46)*(1.05*exp(-1.45*r2)) +
                       vec3(1.0,.43,.055)*(.36*exp(-.46*r2)) +
                       vec3(.86,.17,.015)*(.13*exp(-.13*r2));
            radiance *= 1.0-smoothstep(3.6,5.2,r);
            w -= .17;
        } else {
            if (r > 2.4) discard;
            float ring = (r-.88)*5.0;
            radiance = vec3(1.0,.80,.40)*(.55*exp(-2.2*r2)) +
                       vec3(1.0,.50,.09)*(.42*exp(-ring*ring));
            radiance *= 1.0-smoothstep(1.7,2.4,r);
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
        float bb = dot(b,b)-4.41*bore*bore;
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
        // Large projected mouths dominate fill. Preserve the full budget
        // for small jets and long boost plumes with many shock diamonds.
        int steps = 12;
        // Use six samples through the bright core, three through the
        // diffuse fringe only when the entire chord misses the bore.
        if (lens.z*bore > -source.z*30.0 && len < 8.0*bore) {
            float closest = clamp(ab/max(aa,1.e-8),lo,hi);
            vec3 radial = closest*a-b;
            steps = dot(radial,radial) > bore*bore ? 3 : 6;
        }
        float stepSize = (hi-lo)/float(steps);
        float invBore = 1.0/bore;
        float invLength = 1.0/len;
        float t = lo + .5*stepSize;
        vec3 energy = vec3(0.0);
        for (int block = 0; block < steps; block += 3) {
            for (int i = 0; i < 3; ++i) {
                float z = max(0.0,t*cosine-axial);
                float u = clamp(z*invLength,0.0,1.0);
                vec3 radial = t*a-b;
                float r2 = dot(radial,radial)*(invBore*invBore);
                float wave = sin(z*(2.2*invBore) - u*u*5.9 - gain*.7);
                float radius = (.98 + .06*wave)*(1.0-.50*u);
                float f = r2/(radius*radius);
                float arc = u*(1.0-u);
                // Symmetric fit to .31*sin(pi*u), zero at both caps.
                float falloff = (1.0-u)*(1.0-u) + .31*arc*(3.14159+3.43*arc);
                // White-gold inside, amber around it, then orange-red toward the tail.
                vec3 sheath = mix(vec3(1.0,.41,.040),vec3(.78,.105,.008),smoothstep(.10,.85,u));
                vec3 core = mix(vec3(1.55,1.18,.60),vec3(1.30,.42,.035),smoothstep(.02,.55,u));
                float knot = .81+.19*wave;
                energy += (sheath*(.80*exp(-1.05*f)+.14*exp(-.50*f)) + core*knot*exp(-3.6*f)) *
                          falloff * (1.0-smoothstep(1.9,4.41,r2));
                t += stepSize;
            }
        }
        radiance = vec3(1.0)-exp(-energy*(stepSize*1.05/bore));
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
