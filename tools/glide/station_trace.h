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
    bool enabled=requested(),complete=false;
    unsigned seen[kits]{}, pending[kits]{}, skipped=0;
    std::vector<Event> events;

    // The full batch dump is one-shot. Keep a separate small summary for
    // the dominant group per kit so a long hold can still expose a swap.
    using Group=world_hulls::Group;
    enum Action { None, PriorStock, Repeat, Submit, Reject, DrawFailed, Blocked };
    struct Summary {
        unsigned frame=0,groups=0,faces=0,batches=0,tags=0,accepted=0,unstaged=0;
        unsigned marks=0,alternate=0,medium=0,strideMask=0,draws=0;
        Action action=None;
        const char* end="-";
        Group::StationFit fit{},other{};
    };
    struct Stream {
        Summary last{},current{},candidate{};
        unsigned lines=0,after=0,lastLine=~0u;
    } streams[kits];
    static constexpr unsigned lineLimit=2048;

    void inspect(const Group& group,const Group::Alternate& alt,const world_hulls::Landmarks& marks,
                 const Group::StationFit& fit,const Group::StationFit& other) {
        auto& row=streams[alt.kit-world_hulls::stations].candidate;
        row.marks=marks.matched;
        row.alternate=alt.matched;
        row.medium=alt.medium.matched;
        row.fit=fit;
        row.other=other;
        // Compare the old sampling phase at this exact pose, even on failure.
        const double span=world_hulls::geometry[alt.kit->index].span;
        const auto& pose=fit.pose;
        unsigned bit=1;
        for (const auto& a:alt.kit->anchors) {
            if (fit.coverage.expected&bit) {
                const auto p=pose.origin+(pose.across*a.x+pose.up*a.y+pose.forward*a.z)*(.01*span);
                for (size_t j=0;j<group.samples.size();j+=8)
                    if ((group.samples[j]-p).length()<.055*span) { row.strideMask|=bit; break; }
            }
            bit<<=1;
        }
    }

    void finish(const Group& group,Action action,const char* end,unsigned accepted,unsigned unstaged) {
        for (unsigned i=0;i<kits;++i) if (group.owners.has(world_hulls::stations[i].index)) {
            auto& stream=streams[i];
            auto& row=stream.current;
            ++row.groups;
            // A shared group can submit a different kit. Attribute actual
            // draws only to its one verified winner, including small groups.
            if (action==Submit && stream.candidate.fit.valid) ++row.draws;
            if (row.faces<group.triangles) {
                stream.candidate.groups=row.groups;
                stream.candidate.draws=row.draws;
                row=stream.candidate;
                row.faces=group.triangles;
                row.batches=group.batches;
                row.tags=group.distinct;
                row.action=action;
                row.end=end;
                row.accepted=accepted;
                row.unstaged=unstaged;
            }
            stream.candidate={};
        }
    }

    void summary(unsigned i,unsigned frame) {
        auto& stream=streams[i];
        auto& row=stream.current;
        const auto& last=stream.last;
        row.frame=frame;
        if (row.groups || last.groups) {
            const auto emit=[&](const Summary& r) {
                if (stream.lines>=lineLimit) return;
                ++stream.lines;
                stream.lastLine=r.frame;
                const char* names[]={"none","prior-stock","repeat","submit","reject","draw-failed","blocked"};
                const auto& f=r.fit;
                const auto& c=f.coverage;
                const auto& p=f.pose;
                const auto& o=r.other;
                const auto& kit=world_hulls::stations[i];
                const auto clears=[&](const Group::StationFit& fit) {
                    return (fit.primary || fit.secondary) && kit.clears(fit.pose,world_hulls::geometry[kit.index].span);
                };
                GlideMsg("ST decision frame=%u kit=%s groups=%u draws=%u end=%s action=%s accepted=%u "
                         "faces=%u batches=%u tags=%u marks=%u/%u/%u rigid=%u/%u medium=%d "
                         "xyz=%.1f,%.1f,%.1f reflected=%d ambiguous=%d modules=%u/%u "
                         "mask=%06x/%06x stride8=%06x live=%u:%06x unstaged=%u valid=%d clear=%d "
                         "otherRigid=%u otherMask=%06x/%06x otherLive=%06x otherClear=%d\n",
                         r.frame,world_hulls::profiles[world_hulls::stations[i].index].label,
                         r.groups,r.draws,r.end,names[r.action],r.accepted,r.faces,r.batches,r.tags,
                         r.marks,r.alternate,r.medium,f.primary,f.secondary,int(f.medium),
                         p.origin.x,p.origin.y,p.origin.z,int(p.reflected()),int(f.ambiguous),
                         c.hits,c.visible,c.mask,c.expected,r.strideMask,c.live,c.liveMask,r.unstaged,int(f.valid),
                         int(clears(f)),o.primary+o.secondary,o.coverage.mask,o.coverage.expected,
                         o.coverage.liveMask,int(clears(o)));
            };
            if (row.draws!=last.draws || row.action!=last.action || row.fit.valid!=last.fit.valid) {
                if (last.groups && last.frame!=stream.lastLine) emit(last);
                stream.after=3;
            }
            if (stream.after || !(frame%120)) emit(row);
            if (stream.after) --stream.after;
        } else stream.after=0;
        stream.last=row;
        row={};
    }

    void batch(const materials::Key& k,const TVertexStruct* v,long n,bool eligible,bool world,
               bool miniature,unsigned active,unsigned parked) {
        if (complete) return;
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
        bool emit=false;
        complete=true;
        for (unsigned i=0;i<kits;++i) {
            summary(i,frame);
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
    }
};
}
