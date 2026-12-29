// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "world_hulls.h"

// Opt-in summaries of the draws around a station flush. Never record
// vertices, pixels or texture payloads. Sample each fit outcome once.
namespace station_trace {
inline bool requested() {
    char flag[2]{};
    return GetEnvironmentVariableA("TACHYON_STATION_TRACE",flag,sizeof(flag))==1 && flag[0]=='1';
}

struct Trace {
    static constexpr unsigned kits=sizeof(world_hulls::stations)/sizeof(world_hulls::Station);
    static constexpr unsigned outcomes=5, limit=1536;
    struct Event {
        uint64_t tag;
        unsigned palette;
        int format;
        unsigned width,height,flags,active,parked;
        long count;
        registration::Box box;
    };
    bool enabled=requested();
    unsigned seen[kits]{}, pending[kits]{}, skipped=0;
    std::vector<Event> events;

    void batch(const materials::Key& k,const TVertexStruct* v,long n,bool eligible,bool world,
               bool miniature,unsigned active,unsigned parked) {
        if (events.size()>=limit) { ++skipped; return; }
        const unsigned flags=(eligible ? 1u : 0u) | (world ? 2u : 0u) | (miniature ? 4u : 0u) |
            (OpenGL.Texture ? 8u : 0u) | (OpenGL.Blend ? 16u : 0u) |
            (Glide.State.DepthBufferWritting ? 32u : 0u) |
            (Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER ? 64u : 0u);
        events.push_back({k.tag,k.palette,k.format,k.width,k.height,flags,active,parked,n,{}});
        auto& b=events.back().box;
        if (v && n>0 && n<=4096) for (long i=0;i<n;++i) {
            const auto& t=v[i];
            b.add(t.ax,t.ay,t.az);
            b.add(t.bx,t.by,t.bz);
            b.add(t.cx,t.cy,t.cz);
        }
    }

    void fit(const world_hulls::Station& kit,unsigned faces,unsigned primary,unsigned secondary,
             const world_hulls::Group::Coverage& c,bool valid,const char* boundary) {
        if (faces<100) return;
        const unsigned index=unsigned(&kit-world_hulls::stations);
        const unsigned kind=valid ? 4 : secondary ? 3 : primary ? 2 : faces>=1000 ? 1 : 0;
        const unsigned bit=1u<<kind;
        if ((seen[index]|pending[index])&bit) return;
        pending[index]|=bit;
        GlideMsg("Station trace fit: kit=%s end=%s after=%u faces=%u rigid=%u/%u hits=%06x/%06x live=%u valid=%d\n",
                 world_hulls::profiles[kit.index].label,boundary,unsigned(events.size())+skipped,
                 faces,primary,secondary,c.mask,c.expected,c.live,int(valid));
    }

    void present(unsigned frame) {
        bool emit=false,complete=true;
        for (unsigned i=0;i<kits;++i) {
            if (pending[i]) emit=true;
            seen[i]|=pending[i];
            pending[i]=0;
            if (seen[i]!=(1u<<outcomes)-1) complete=false;
        }
        if (emit) {
            GlideMsg("Station trace frame=%u events=%u skipped=%u\n",frame,unsigned(events.size()),skipped);
            unsigned index=0;
            for (const auto& e:events) {
                const auto& b=e.box;
                GlideMsg("ST %u %016llx %08x %d %ux%u %02x %u %u %ld %.0f,%.0f,%.0f,%.0f %.1f..%.1f\n",
                         ++index,e.tag,e.palette,e.format,e.width,e.height,e.flags,e.active,e.parked,e.count,
                         b.left,b.top,b.right,b.bottom,b.valid()?1/b.nearQ:0.,b.valid()?1/b.farQ:0.);
            }
        }
        events.clear();
        skipped=0;
        if (complete) enabled=false;
    }
};
}
