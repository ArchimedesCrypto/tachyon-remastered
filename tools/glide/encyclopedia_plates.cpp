// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "encyclopedia_plates.h"
#include "encyclopedia_keys.h"

namespace encyclopedia_plates {
namespace {
using encyclopedia_keys::entries;
constexpr unsigned slots = sizeof(entries)/sizeof(entries[0]);

struct Record {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        width = height = 512;
        return tag==entries[slot-1].tag;
    }
};
static_assert(sizeof(Record)==16, "ENC1 layout");
streamed_plates::Cache<Record,slots,8> cache = {};
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count) {
    if (key.width!=256 || key.height!=256 || key.format!=11 || key.palette ||
        count!=2 || !plates::enabled()) return false;
    for (unsigned slot=1; slot<=slots; ++slot) {
        if (key.tag!=entries[slot-1].tag) continue;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        return cache.draw(slot,box,"LabEncyclopedia.pack","ENC1");
    }
    return false;
}

void release() { cache.release(); }
}
