// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "media_plates.h"
#include "briefing_story_keys.h"
#include "briefing_bora_keys.h"
#include "briefing_galspan_keys.h"
#include "tns_news_keys.h"
#include "jake_strip_keys.h"

namespace media_plates {
namespace {
constexpr unsigned briefings = 44, slots = 61;
constexpr uint64_t shared = briefing_bora_keys::items[14].tag;
static_assert(shared==briefing_galspan_keys::cards[2].tag, "JOBBOR9T and JOBGAL9T");

// One-based MED1 order, independent of which PNGs were available at staging.
struct Index { uint64_t tags[slots+1]; };
constexpr Index makeIndex() {
    Index index = {};
    unsigned i = 0;
    for (auto tag : briefing_story::cards) index.tags[++i] = tag;
    for (auto card : briefing_bora_keys::items) index.tags[++i] = card.tag;
    for (auto card : briefing_galspan_keys::cards)
        if (card.tag!=shared) index.tags[++i] = card.tag;
    for (auto plate : tns_news_keys::plates) index.tags[++i] = plate.tag;
    index.tags[++i] = jake_strip_keys::TNS_FINA;
    return index;
}
constexpr Index index = makeIndex();
static_assert(index.tags[slots]==jake_strip_keys::TNS_FINA, "MED1 inventory");

struct Record {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        width = slot<=briefings ? 768 : 512;
        height = slot<=briefings ? 576 : 512;
        return tag==index.tags[slot];
    }
};
static_assert(sizeof(Record)==16, "MED1 layout");
streamed_plates::Cache<Record,slots,8> cache = {};
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count) {
    if (count!=2 || key.format!=11 || key.palette || key.width!=key.height ||
        (key.width!=128 && key.width!=256) || !plates::enabled()) return false;
    const auto tag = key.tag==jake_strip_keys::TNS_FINA_clear ? jake_strip_keys::TNS_FINA : key.tag;
    const unsigned last = key.width==128 ? briefings : slots;
    for (unsigned slot=key.width==128 ? 1 : briefings+1; slot<=last; ++slot) {
        if (tag!=index.tags[slot]) continue;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        return cache.draw(slot,box,"LabMedia.pack","MED1");
    }
    return false;
}

void release() { cache.release(); }
}
