// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "media_plates.h"
#include "job_board.h"
#include "briefing_story_keys.h"
#include "briefing_bora_keys.h"
#include "briefing_galspan_keys.h"
#include "tns_news_keys.h"
#include "briefing_arena_keys.h"
#include "briefing_large_keys.h"
#include "briefing_small_a_keys.h"
#include "briefing_small_b_keys.h"
#include "briefing_large_a_keys.h"
#include "briefing_large_b_keys.h"
#include "briefing_large_c_keys.h"
#include "misc_2d_keys.h"
#include "tns_news_charts_keys.h"
#include "tns_news_fleet_keys.h"
#include "tns_news_extra_a_keys.h"
#include "tns_news_extra_b_keys.h"
#include "tns_news_bulletins_keys.h"
#include "tns_news_story_keys.h"
#include "jake_strip_keys.h"

namespace media_plates {
namespace {
constexpr unsigned slots = 290;
constexpr uint64_t shared = briefing_bora_keys::items[14].tag;
static_assert(shared==briefing_galspan_keys::cards[2].tag, "JOBBOR9T and JOBGAL9T");

// One-based MED1 order, independent of which PNGs were available at staging.
enum Kind { Briefing, Large, News, Preview, Gate };
struct PlateKey { uint64_t tag; Kind kind; };
struct Index {
    PlateKey entries[slots+1];
    unsigned count;

    constexpr void add(uint64_t tag, Kind kind) { entries[++count] = {tag,kind}; }

    template<class Table>
    constexpr void news(const Table& table) {
        for (auto& plate : table) add(plate.tag,News);
    }
};
constexpr Index makeIndex() {
    Index index = {};
    for (auto tag : briefing_story::cards) index.add(tag,Briefing);
    for (auto card : briefing_bora_keys::items) index.add(card.tag,Briefing);
    for (auto card : briefing_galspan_keys::cards)
        if (card.tag!=shared) index.add(card.tag,Briefing);
    index.news(tns_news_keys::plates);
    index.add(jake_strip_keys::TNS_FINA,News);
    for (auto tag : briefing_arena::cards) index.add(tag,Briefing);
    for (auto tag : briefing_large::cards) index.add(tag,Large);
    index.news(tns_news_charts_keys::plates);
    index.news(tns_news_fleet_keys::plates);
    index.news(tns_news_extra_a_keys::plates);
    index.news(tns_news_extra_b_keys::plates);
    index.news(tns_news_bulletins_keys::bulletins);
    index.news(tns_news_story_keys::stories);
    // Keep the original owners of JOBFR26T, JOBMYS9T and JPC_I06.
    for (auto tag : briefing_small_a::cards)
        if (tag!=briefing_arena::cards[9] && tag!=briefing_galspan_keys::cards[1].tag)
            index.add(tag,Briefing);
    for (auto tag : briefing_small_b::cards) index.add(tag,Briefing);
    for (auto tag : briefing_large_a::cards) index.add(tag,Large);
    for (auto tag : briefing_large_b::cards) index.add(tag,Large);
    for (auto tag : briefing_large_c::cards)
        if (tag!=briefing_large::cards[1]) index.add(tag,Large);
    // Ten padded MP previews, four news-format cards and the smaller MEGAGATE.
    // CL1B (last in misc_2d_keys) belongs to ICN1.
    for (unsigned i=0; i<15; ++i)
        index.add(misc_2d_keys::plates[i].tag,i<10 ? Preview : i==12 ? Gate : News);
    return index;
}
constexpr Index index = makeIndex();
static_assert(index.count==slots && index.entries[61].tag==jake_strip_keys::TNS_FINA, "MED1 inventory");

struct Record {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        const auto& entry = index.entries[slot];
        switch (entry.kind) {
        case Briefing: width=768; height=576; break;
        case Large: width=636; height=400; break;
        case News: width=512; height=512; break;
        case Preview: width=636; height=448; break;
        case Gate: width=504; height=376; break;
        }
        return tag==entry.tag;
    }
};
static_assert(sizeof(Record)==16, "MED1 layout");
streamed_plates::Cache<Record,slots,8> cache = {};
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count) {
    if (count!=2 || key.format!=11 || key.palette ||
        (key.width!=128 && key.width!=256) ||
        (key.height!=128 && key.height!=256) || !plates::enabled()) return false;
    // Completion ART1 and procedural backdrops belong to the themed
    // terminal pass, which also has access to the original UVs and tint.
    instruments::Rect aperture;
    if (key.width==256 && instruments::rectangle(vertices,aperture,Glide.WindowWidth) &&
        contracts::completionFace(key,aperture)) return false;
    const auto tag = key.tag==jake_strip_keys::TNS_FINA_clear ? jake_strip_keys::TNS_FINA : key.tag;
    for (unsigned slot=1; slot<=slots; ++slot) {
        const auto& entry = index.entries[slot];
        if (tag!=entry.tag) continue;
        const unsigned width = entry.kind==Briefing || entry.kind==Gate ? 128 : 256;
        if (key.width!=width || key.height!=(entry.kind==Preview ? 128 : width)) return false;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        return cache.draw(slot,box,"LabMedia.pack","MED1");
    }
    return false;
}

void release() { cache.release(); }
}
