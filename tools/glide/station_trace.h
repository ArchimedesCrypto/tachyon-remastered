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
        registration::Vec center{};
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
        auto& e=events.back();
        unsigned points=0;
        auto add=[&](double x,double y,double q) {
            if (!e.box.add(x,y,q) || q<=1.e-7) return;
            e.center=e.center+world_hulls::Landmarks::camera(x,y,q);
            ++points;
        };
        if (v && n>0 && n<=4096) for (long i=0;i<n;++i) {
            const auto& t=v[i];
            add(t.ax,t.ay,t.az);
            add(t.bx,t.by,t.bz);
            add(t.cx,t.cy,t.cz);
        }
        if (points) e.center=e.center*(1./points);
    }

    void fit(const world_hulls::Station& kit,unsigned faces,unsigned primary,unsigned secondary,
             const world_hulls::Group::Coverage& c,bool valid,const char* boundary,
             const world_hulls::Landmarks& first,const world_hulls::Landmarks& alternate) {
        if (faces<100) return;
        const unsigned index=unsigned(&kit-world_hulls::stations);
        const unsigned kind=valid ? 4 : secondary ? 3 : primary ? 2 : faces>=1000 ? 1 : 0;
        const unsigned bit=1u<<kind;
        if ((seen[index]|pending[index])&bit) return;
        pending[index]|=bit;
        GlideMsg("Station trace fit: kit=%s end=%s after=%u faces=%u rigid=%u/%u hits=%06x/%06x live=%u valid=%d\n",
                 world_hulls::profiles[kit.index].label,boundary,unsigned(events.size())+skipped,
                 faces,primary,secondary,c.mask,c.expected,c.live,int(valid));
        for (const auto* set:{&first,&alternate}) for (unsigned j=0;j<set->matched;++j) {
            const auto& m=set->matches[j];
            GlideMsg("ST mark %s %u local=%.2f,%.2f,%.2f camera=%.2f,%.2f,%.2f\n",
                     set==&first ? "primary" : "alternate",m.mark,m.local.x,m.local.y,m.local.z,
                     m.camera.x,m.camera.y,m.camera.z);
        }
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
                GlideMsg("ST %u %016llx %08x %d %ux%u %02x %u %u %ld %.0f,%.0f,%.0f,%.0f %.1f..%.1f %.2f,%.2f,%.2f\n",
                         ++index,e.tag,e.palette,e.format,e.width,e.height,e.flags,e.active,e.parked,e.count,
                         b.left,b.top,b.right,b.bottom,b.valid()?1/b.nearQ:0.,b.valid()?1/b.farQ:0.,
                         e.center.x,e.center.y,e.center.z);
            }
        }
        events.clear();
        skipped=0;
        if (complete) enabled=false;
    }
};
}
