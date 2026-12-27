// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "comm_portraits.h"
#include "portrait_keys.h"

namespace comm_portraits {
namespace {
struct Record {
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        width = height = 512;
        return true;
    }
};
static_assert(sizeof(Record)==8, "PRT1 layout");
streamed_plates::Cache<Record,portrait_keys::slots,6> cache = {};
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count) {
    if (key.width!=128 || key.height!=128 || key.format!=11 || key.palette ||
        count!=2 || !plates::enabled()) return false;
    for (const auto& entry : portrait_keys::keys) {
        if (entry.tag!=key.tag) continue;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        return cache.draw(entry.slot,box,"LabPortraits.pack","PRT1");
    }
    return false;
}

void release() { cache.release(); }
}
