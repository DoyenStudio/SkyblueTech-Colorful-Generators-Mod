// __multiversion__
precision highp float;

#include "vertexVersionCentroidUV.h"
#include "uniformWorldConstants.h"
#include "uniformPerFrameConstants.h"
#ifdef USE_SKINNING
#include "uniformAnimationConstants.h"
#ifdef MCPE_PLATFORM_NX
attribute uint BONEID_0;
#else
attribute float BONEID_0;
#endif
#endif

attribute vec4 POSITION;
attribute vec2 TEXCOORD_0;
uniform vec4 EXTRA_ACTOR_UNIFORM1;
varying vec4 rayColor;

const float TAU = 6.28318530718;

// Position-seeded phases. Keep the hash inputs small on mobile GPUs.
vec3 randomTriple(float index) {
    vec3 p = fract((index + EXTRA_ACTOR_UNIFORM1.x)
                   * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yzz) * p.zyx);
}

mat2 rotation(float angle) {
    float c = cos(angle);
    float s = sin(angle);
    return mat2(c, s, -s, c);
}

vec3 rotateXYZ(vec3 p, vec3 angles) {
    // Apply Rz, Ry, Rx to the column vector (matrix product Rx * Ry * Rz).
    p.xy = rotation(angles.z) * p.xy;
    p.zx = rotation(angles.y) * p.zx;
    p.yz = rotation(angles.x) * p.yz;
    return p;
}

void main() {
    float strip = TEXCOORD_0.x * 32.0;
    float ray = floor(strip);
    vec2 corner = step(vec2(0.5), vec2(fract(strip), TEXCOORD_0.y));
    float root = (1.0 - corner.x) * (1.0 - corner.y);
    float tip = corner.x * corner.y;
    float r = 5.0 + 12.5 * randomTriple(3.0 * ray + 2.0).x;
    vec3 p = r * vec3(0.0, 0.126 * (corner.x - corner.y),
                      0.5 * (1.0 - root) + 0.1 * tip);

    // NetEase TIME wraps after 210 s. Two revolutions avoid a jump at wrap.
    float phase = TIME * (2.0 * TAU / 210.0);
    // EU2 carries its rotation matrix from ray to ray. Apply those factors
    // in reverse order so the later rays inherit the motion of earlier ones.
    for (int i = 0; i < 32; ++i) {
        float j = ray - float(i);
        if (j < 0.0) break;
        p.zx = rotation(2.0 * phase) * p.zx;
        p = rotateXYZ(p, TAU * randomTriple(3.0 * j + 1.0) + phase);
        p = rotateXYZ(p, TAU * randomTriple(3.0 * j) + phase);
    }

    mat4 bone = mat4(1.0);
#ifdef USE_SKINNING
#ifdef NETEASE_SKINNING
    bone = GetBoneMatForNetease(int(BONEID_0));
#elif defined(LARGE_VERTEX_SHADER_UNIFORMS)
    bone = BONES[int(BONEID_0)];
#else
    bone = BONE;
#endif
#endif
    // Carrier spans one block, centered at zero, in the engine's model units.
    gl_Position = WORLDVIEWPROJ * bone * vec4(p * (2.0 * abs(POSITION.y)), 1.0);
    vec3 hue = fract(ray / 16.0 + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0));
    rayColor = vec4(clamp(abs(hue * 6.0 - 3.0) - 1.0, 0.0, 1.0),
                    mix(0.01, 0.9, root));
}
