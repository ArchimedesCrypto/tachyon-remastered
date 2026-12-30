// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstdio>
// Optional timing at the end of one complete draw. No waits or queries
// on the graphics context. A driver restart discards a partial sample.
namespace cadence {
// Render thread only. Inline storage also serves the standalone GL fixtures.
struct Performance {
    unsigned hits,misses,evictions,pinnedExhausted,residentCount;
    unsigned long long residentGpuBytes;
    unsigned mfdHits,mfdSharedHits,mfdMisses,mfdEvictions,shaderCompiles;
    double readMs,crcMs,parseMs,uploadMs,maxLoadMs;
    unsigned legacySkippedBridgeOwned,legacyStaged,legacyRestored;

    void report(FILE* f) const {
        std::fprintf(f,"Bridge perf: hits=%u misses=%u evictions=%u pinnedExhausted=%u "
            "residentCount=%u residentGpuBytes=%llu mfdHits=%u mfdSharedHits=%u "
            "mfdMisses=%u mfdEvictions=%u readMs=%.3f crcMs=%.3f parseMs=%.3f "
            "uploadMs=%.3f shaderCompiles=%u maxLoadMs=%.3f legacySkippedBridgeOwned=%u "
            "legacyStaged=%u legacyRestored=%u\n",hits,misses,evictions,pinnedExhausted,
            residentCount,residentGpuBytes,mfdHits,mfdSharedHits,mfdMisses,mfdEvictions,
            readMs,crcMs,parseMs,uploadMs,shaderCompiles,maxLoadMs,
            legacySkippedBridgeOwned,legacyStaged,legacyRestored);
    }
};
inline Performance& performance() {
    static Performance stats{};
    return stats;
}

void present(bool enabled);
void beforeSwap();
void afterSwap();
void cancel();
}
