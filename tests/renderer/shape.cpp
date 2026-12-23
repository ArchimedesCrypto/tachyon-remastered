// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdio>
#include <cstdlib>
#include "shape.h"

// Test the identical loader with and without the graphics driver.
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    FILE* file = std::fopen(argv[1], "rb");
    if (!file || std::fseek(file, 0, SEEK_END)) return 2;
    const long n = std::ftell(file);
    if (n <= 0 || n > 33554444 || std::fseek(file, 0, SEEK_SET)) return 2;
    std::vector<uint8_t> bytes(n);
    if (std::fread(bytes.data(), 1, n, file) != size_t(n)) return 2;
    std::fclose(file);
    shape::Model model = {};
    if (!shape::parse(bytes.data(), bytes.size(), model)) return 1;
    std::printf("%u %u %u %u\n", unsigned(model.maps.size()), model.threshold,
                model.levels[0].triangles, model.levels[1].triangles);
    // A failed second load must preserve the accepted revision.
    const uint32_t original = model.crc;
    bytes.back() ^= 1;
    if (shape::parse(bytes.data(), bytes.size(), model) || model.crc != original ||
        model.maps.empty() || model.levels[0].parts.empty()) return 3;
    return 0;
}
