// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "ui_icons.h"
#include "shipyard_views_keys.h"
#include "terminal_keys.h"
#include "ui_widgets_keys.h"
#include "icon_keys.h"
#include "wire_keys.h"
#include "wingmen_keys.h"
#include "cargo_keys.h"
#include "misc_2d_keys.h"
#include "equip_extra_keys.h"

namespace ui_icons {
namespace {
template<class T, size_t N> constexpr unsigned length(const T (&)[N]) { return N; }
constexpr unsigned icons = length(icon_keys::icons);
constexpr unsigned wires = length(wire_keys::wires);
constexpr unsigned squares = icons + wires + length(wingmen_keys::wingmen) + length(cargo_keys::items) + 1;
constexpr unsigned slots = squares + length(equip_extra_keys::icons) - 2;

// One-based in the same order as ui_icons.py, including missing plates.
struct Source { uint64_t tag; unsigned width, height; };
struct Catalog {
    Source entries[slots+1];
    constexpr Catalog() : entries{} {
        unsigned i = 1;
        for (const auto& e : icon_keys::icons) entries[i++] = {e.tag,e.width,e.height};
        for (const auto& e : wire_keys::wires) entries[i++] = {e.tag,256,256};
        for (const auto& e : wingmen_keys::wingmen) entries[i++] = {e.tag,128,128};
        for (const auto& e : cargo_keys::items) entries[i++] = {e.tag,128,128};
        entries[i++] = {misc_2d_keys::plates[15].tag,128,128}; // CL1B
        for (const auto& e : equip_extra_keys::icons) {
            // CORONAM shares CORONA (immediately preceding), EMPMENU shares EMPBURST.
            if (e.tag==entries[i-1].tag || e.tag==icon_keys::icons[22].tag) continue;
            entries[i++] = {e.tag,e.width,e.height};
        }
    }
};
constexpr Catalog catalog{};
static_assert(squares==123 && slots==171 && catalog.entries[slots].tag, "ICN1 inventory");

struct Record {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        const auto& source = catalog.entries[slot];
        const unsigned scale = source.width==256 ? 2 : 4;
        width = source.width*scale;
        height = source.height*scale;
        return tag==source.tag; // Reject stale packs if a table changes order.
    }
};
static_assert(sizeof(Record)==16, "ICN1 layout");
// Cache::texture uploads before eviction. Reserve one MiB for that incoming square.
streamed_plates::Cache<Record,slots,15> cache = {};
}

namespace shipyard {
using shipyard_views_keys::entries;
struct ViewRecord {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        const auto& tile=entries[slot-1];
        width=tile.width*4;
        height=tile.height*(slot>11 ? 8 : 4);
        return tag==tile.tag;
    }
};
static_assert(sizeof(ViewRecord)==16 && length(entries)==16, "SYV1 inventory");
streamed_plates::Cache<ViewRecord,16,4> views{};
}

namespace widgets {
using ui_widgets_keys::entries;
struct Record {
    uint64_t tag;
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        const auto& tile=entries[slot-1];
        width=tile.width*4;
        height=tile.height*4;
        return tag==tile.tag;
    }
};
static_assert(sizeof(Record)==16 && length(entries)==99, "WGT1 inventory");
// Two 1024-square textures at most (8 MiB), plus 4 MiB during replacement.
streamed_plates::Cache<Record,length(entries),2> cache{};

bool draw(const materials::Key& key, const TVertexStruct* v, const TTextureStruct* uv) {
    unsigned slot=0;
    for (const auto& tile:entries) {
        ++slot;
        if (key.tag!=tile.tag || key.width!=tile.width || key.height!=tile.height) continue;
        instruments::Rect box;
        if (!instruments::rectangle(v,box,Glide.WindowWidth)) return false;
        station::Draw state;
        if (!cache.bind(slot,"LabWidgets.pack","WGT1")) return false;
        // Keep the game's frame window within a sheet or padded upload.
        glBegin(GL_TRIANGLES);
        for (int i=0; i<2; ++i) {
            glTexCoord4fv(&uv[i].as); glVertex2fv(&v[i].ax);
            glTexCoord4fv(&uv[i].bs); glVertex2fv(&v[i].bx);
            glTexCoord4fv(&uv[i].cs); glVertex2fv(&v[i].cx);
        }
        glEnd();
        return true;
    }
    return false;
}
}

bool draw(const materials::Key& key, const TVertexStruct* vertices, long count,
          const TTextureStruct* uv) {
    if (count!=2 || key.format!=11 || key.palette || !plates::enabled()) return false;
    // The terminal consumes the backdrop before plates::begin sees it.
    // Recognize the unique first tile for each theme without consuming it here.
    if (key.width==256 && key.height==256) {
        for (unsigned i=unsigned(terminal_screens::Screen::Shipyard);
             i<length(terminal_screens::sheets); i+=terminal_screens::count) {
            if (key.tag!=terminal_screens::sheets[i].tags[0]) continue;
            instruments::Rect box;
            if (instruments::rectangle(vertices,box,Glide.WindowWidth) && box.at(0,0,256,256))
                plates::shipyardFrame()=true;
            return false;
        }
    }
    if (uv && widgets::draw(key,vertices,uv)) return true;
    if (key.height==256 && (key.width==128 || key.width==256)) {
        unsigned slot=0;
        for (const auto& tile:shipyard::entries) {
            ++slot;
            if (key.tag!=tile.tag || key.width!=tile.width) continue;
            instruments::Rect box;
            if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
            // Loadout submits only the occupied rectangle (e.g. Orion
            // 156x239). Restore the clear padding at native logical scale.
            if (box.width>int(tile.width) || box.height>int(tile.height)) return false;
            box.width=tile.width;
            box.height=tile.height;
            // The last five canvases include the clear lower Glide tile.
            return shipyard::views.draw(slot,box,"LabShipyard.pack","SYV1",slot>11 ? .5f : 1.f);
        }
    }
    unsigned first, last;
    if (key.height==32 && (key.width==32 || key.width==64)) {
        first = 1;
        last = slots;
    } else if (key.width==256 && key.height==256) {
        first = icons+1;
        last = icons+wires;
    } else if (key.width==128 && key.height==128) {
        first = icons+wires+1;
        last = squares;
    } else return false;
    for (unsigned slot=first; slot<=last; ++slot) {
        const auto& source = catalog.entries[slot];
        if (key.tag!=source.tag || key.width!=source.width || key.height!=source.height) continue;
        instruments::Rect box;
        if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
        return cache.draw(slot,box,"LabIcons.pack","ICN1");
    }
    return false;
}

void warm() {
    if (!plates::enabled()) return;
    shipyard::views.open("LabShipyard.pack","SYV1");
    cache.open("LabIcons.pack","ICN1");
}

void release() { cache.release(); shipyard::views.release(); widgets::cache.release(); }
}
