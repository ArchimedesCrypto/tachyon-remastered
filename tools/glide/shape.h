// SPDX-License-Identifier: LGPL-2.1-or-later
// Bounded reader for the studio's own two-level, little-endian SHP1 transport.
#pragma once
#include <cmath>
#include <cstring>
#include <utility>
#include <vector>
#include "checksum.h"

namespace shape {
constexpr size_t limit = 32 * 1024 * 1024;
struct Header {
    char magic[4];
    uint32_t size, checksum;
};
struct Surface {
    uint32_t vertices, indices, colorMap, metalMap, lightMap, blend;
    float tint[4], metallic, roughness, emission[3];
};
struct Vertex {
    float position[3], normal[3], uv[2];
};
static_assert(sizeof(Header) == 12 && sizeof(Surface) == 60 && sizeof(Vertex) == 32,
              "SHP1 layout mismatch");

struct Map {
    uint32_t width, height;
    std::vector<uint8_t> rgba;
};
struct Part {
    Surface surface;
    std::vector<Vertex> vertices;
    std::vector<uint32_t> indices;
};
struct Level {
    std::vector<Part> parts;
    uint32_t triangles = 0;
};
struct Model {
    uint32_t threshold, crc;
    std::vector<Map> maps;
    Level levels[2];
};

struct Input {
    const uint8_t* cursor;
    size_t remaining;

    bool read(void* data, size_t bytes) {
        if (!bytes || bytes > remaining) return false;
        std::memcpy(data, cursor, bytes);
        cursor += bytes;
        remaining -= bytes;
        return true;
    }

    template<typename T>
    bool array(std::vector<T>& dest, size_t count) {
        if (!count || count > remaining / sizeof(T)) return false;
        dest.resize(count);
        return read(dest.data(), sizeof(T)*count);
    }
};

inline bool inRange(float value, float low, float high) {
    return value >= low && value <= high;
}

inline bool material(const Surface& m, size_t maps) {
    if (m.colorMap > maps || m.metalMap > maps || m.lightMap > maps || m.blend > 1 ||
        !inRange(m.metallic, 0, 1) || !inRange(m.roughness, 0, 1)) return false;
    if (m.blend ? !(m.tint[3] > 0 && m.tint[3] < 1) : m.tint[3] != 1) return false;
    for (float c : m.tint) if (!inRange(c, 0, 1)) return false;
    for (float c : m.emission) if (!inRange(c, 0, 100)) return false;
    return true;
}

inline bool geometry(Input& input, Level& level, uint32_t budget, size_t maps) {
    uint32_t count = 0, vertices = 0, glass = 0;
    if (!input.read(&count, 4) || count == 0 || count > 32) return false;
    level.parts.resize(count);
    for (Part& part : level.parts) {
        Surface& m = part.surface;
        if (!input.read(&m, sizeof(m)) || !material(m, maps) || m.vertices < 3 ||
            m.vertices > 3*budget - vertices || m.indices < 3 || m.indices % 3 != 0 ||
            m.indices / 3 > budget - level.triangles) return false;
        vertices += m.vertices;
        glass += m.blend;
        level.triangles += m.indices/3;
        if (!input.array(part.vertices, m.vertices) || !input.array(part.indices, m.indices)) return false;
        for (const Vertex& v : part.vertices) {
            for (float x : v.position) if (!inRange(x, -32, 32)) return false;
            for (float x : v.uv) if (!inRange(x, -4096, 4096)) return false;
            float length2 = 0;
            for (float x : v.normal) length2 += x*x;
            if (!inRange(length2, .997f, 1.003f)) return false;
        }
        for (size_t i = 0; i < m.indices; i += 3) {
            const uint32_t a = part.indices[i], b = part.indices[i+1], c = part.indices[i+2];
            if (a >= m.vertices || b >= m.vertices || c >= m.vertices || a == b || a == c || b == c)
                return false;
        }
    }
    return glass <= 1 && glass < count;
}

template<class Checksum>
inline bool parse(const uint8_t* bytes, size_t size, Model& result, Checksum checksum) {
    if (!bytes || size <= sizeof(Header) || size > sizeof(Header) + limit) return false;
    Input input{bytes, size};
    Header h;
    if (!input.read(&h, sizeof(h)) || std::memcmp(h.magic, "SHP1", 4) ||
        h.size != input.remaining || checksum(input.cursor, h.size) != h.checksum) return false;
    Model next = {};
    next.crc = h.checksum;
    uint32_t count = 0;
    if (!input.read(&count, 4) || !count || count > 16 ||
        !input.read(&next.threshold, 4) || !next.threshold || next.threshold > 4096) return false;
    next.maps.resize(count);
    for (Map& map : next.maps) {
        if (!input.read(&map.width, 4) || !input.read(&map.height, 4) ||
            map.width > 1024 || map.height > 1024 ||
            !input.array(map.rgba, 4*map.width*map.height)) return false;
    }
    if (!geometry(input, next.levels[0], 120000, count) ||
        !geometry(input, next.levels[1], 9000, count) ||
        next.levels[0].triangles <= next.levels[1].triangles ||
        next.levels[0].parts.size() != next.levels[1].parts.size() || input.remaining) return false;
    result = std::move(next);
    return true;
}

inline bool parse(const uint8_t* bytes, size_t size, Model& result) {
    return parse(bytes,size,result,transport::checksum);
}

// Logical RGBA8 mip chains plus both levels of vertex and index buffers.
inline uint64_t gpuBytes(const Model& model) {
    uint64_t total=0;
    for (const auto& map:model.maps) {
        unsigned w=map.width,h=map.height;
        for (;;) {
            total+=4ull*w*h;
            if (w==1 && h==1) break;
            w=w>1 ? w/2 : 1;
            h=h>1 ? h/2 : 1;
        }
    }
    for (const auto& level:model.levels) for (const auto& part:level.parts)
        total+=part.vertices.size()*sizeof(Vertex)+part.indices.size()*sizeof(uint32_t);
    return total;
}
} // namespace shape
