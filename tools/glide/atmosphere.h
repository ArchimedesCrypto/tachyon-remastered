// SPDX-License-Identifier: LGPL-2.1-or-later
// Positional inputs use the application's camera. All surface and atmospheric
// shading comes from this study and its own independent weather maps.
#pragma once
namespace atmosphere {
// Extended orbit catalogs interleave square vaults and 2:1 bodies.
// Argument-dependent lookup also keeps the original contiguous catalog usable.
template<class Kind> constexpr auto vaultSlot(Kind k,int) -> decltype(isVault(k)) {
    return isVault(k);
}
template<class Kind> constexpr bool vaultSlot(Kind k,long) { return k>=Kind::Night; }
template<class Kind> constexpr bool vault(Kind k) { return vaultSlot(k,0); }

// The painted patch occupies only part of the sky. Its outside edges meet
// clear space, even when the camera clips it to a very narrow strip.
const char* const vaultVertex = R"glsl(#version 120
varying vec3 chart, modulation;
void main() {
    modulation = gl_Color.rgb;
    chart = gl_MultiTexCoord0.stq;
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
)glsl";
const char* const vaultFragment = R"glsl(#version 120
uniform sampler2D vault;
uniform float repeats, blackPoint;
varying vec3 chart, modulation;
void main() {
    vec2 uv = chart.xy / chart.z;
    vec2 edge = min(uv, 1.0-uv);
    vec2 fade = smoothstep(vec2(.002), vec2(.062), edge);
    vec3 field = texture2D(vault, repeats*uv).rgb;
    // Compress only the foot of the curve, with one multiplier for RGB.
    // At twice the source median the original nebula and stars are intact.
    float y = dot(field,vec3(.2126,.7152,.0722));
    float toe = smoothstep(.82*blackPoint,2.0*blackPoint,y);
    gl_FragColor = vec4(.5*fade.x*fade.y*modulation*field*toe, 1.0);
}
)glsl";

const char* const vertex = R"glsl(#version 120
uniform vec4 globe;
uniform vec3 axisX, axisY, axisZ;
uniform vec3 lens;
uniform float shell;
varying vec2 surface;
varying vec3 radial;
varying vec3 toEye;
void main() {
    vec3 n = gl_Vertex.xyz;
    surface = gl_MultiTexCoord0.st;
    radial = axisX*n.x + axisY*n.y + axisZ*n.z;
    vec3 pos = globe.xyz + (globe.w*shell)*radial;
    float w = -pos.z;
    toEye = -pos;
    gl_Position = gl_ModelViewProjectionMatrix *
        vec4(lens.x*w+lens.z*pos.x, lens.y*w-lens.z*pos.y, 1.0, w);
}
)glsl";

const char* const fragment = R"glsl(#version 120
uniform sampler2D albedo;
uniform vec3 axisX, axisY, axisZ;
uniform vec4 air;
uniform float shell;
varying vec2 surface;
varying vec3 radial;
varying vec3 toEye;
void main() {
    vec3 n = normalize(radial);
    vec3 eye = normalize(toEye);
    float mu = dot(n,eye);
    if (mu < 0.0) discard;
    vec3 sun = normalize(.685*axisX+.683*axisY+.34*axisZ);
    float direct = dot(n,sun);
    float lit = smoothstep(-.18,.68,direct);
    vec3 scatter = air.rgb*(.09+.91*lit);
    if (shell > 1.0) {
        // Fade continuously from the opaque limb into space.
        float a = clamp(mu*mu/(1.0-1.0/(shell*shell)),0.0,1.0);
        float strength = a*a*a;
        gl_FragColor = vec4(.5*scatter,air.a*strength);
        return;
    }
    vec3 base = texture2D(albedo,surface).rgb;
    float day = smoothstep(-.065,.13,direct) * (.06+.94*max(0.0,direct));
    vec3 light = vec3(.005,.008,.017)+vec3(1.26,1.14,1.05)*day;
    vec3 result = sqrt(base*base*light);
    float haze = pow(1.0-mu,3.7);
    result = mix(result,scatter,air.a*haze);
    result += vec3(.073,.037,.008)*(1.0-smoothstep(0.0,.17,abs(direct)));
    gl_FragColor = vec4(.5*clamp(result,0.0,1.0),1.0);
}
)glsl";
} // namespace atmosphere
