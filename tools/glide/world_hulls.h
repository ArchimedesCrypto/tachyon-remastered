// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstring>
#include <limits>
#include <vector>
#include "depth_grid.h"
#include "fleet_hulls.h"

namespace world_hulls {
using namespace registration;

struct Profile { const char *label, *path; unsigned unit; int source; double metres; Vec axes{1,1,1}; };
struct Mask {
    uint64_t words[3];
    bool has(unsigned i) const { return (words[i/64]>>(i%64))&1; }
    Mask intersect(Mask other) const {
        for (unsigned i=0;i<3;++i) other.words[i]&=words[i];
        return other;
    }
    bool any() const { return words[0] || words[1] || words[2]; }
};
struct Surface { uint64_t tag; unsigned width,height; Mask owners; };
struct Mark { int shortest,middle,longest,x,y,z; };
struct Geometry { unsigned faces; double span; unsigned count; Mark marks[32]; bool repeated=false; };
struct Station {
    unsigned index;
    Vec anchors[24];
    Geometry alternate;
    Vec half;
    Geometry medium{};

    bool clears(const Frame& pose,double span) const {
        if (-pose.origin.z>.5*span+1) return true;
        // A long yard viewed broadside can straddle the camera with its
        // bounding sphere while all eight corners are safely in front.
        const double reach=std::fabs(pose.across.z)*half.x+std::fabs(pose.up.z)*half.y+
                           std::fabs(pose.forward.z)*half.z;
        return pose.reflected() && -pose.origin.z>reach+1;
    }
};
#include "world_keys.h"
constexpr unsigned count=sizeof(profiles)/sizeof(Profile);
static_assert(count<=sizeof(Mask)*8,"World mask overflow");

inline bool stationKit(Mask owners) {
    for (const auto& s:stations) if (owners.has(s.index)) return true;
    return false;
}

inline const Surface* identify(const materials::Key& key) {
    if (key.format!=5 || !key.palette) return nullptr;
    unsigned first=0, last=sizeof(surfaces)/sizeof(Surface);
    while (first<last) {
        const unsigned i=(first+last)/2;
        const auto& s=surfaces[i];
        if (key.tag==s.tag)
            return key.width==s.width && key.height==s.height ? &s : nullptr;
        if (key.tag<s.tag) last=i; else first=i+1;
    }
    return nullptr;
}

inline int preference() {
    char name[64];
    const auto n=GetEnvironmentVariableA("TACHYON_WORLD_VARIANT",name,sizeof(name));
    if (n && n<sizeof(name))
        for (unsigned i=0;i<count;++i)
            if (!std::strcmp(name,profiles[i].label)) return int(i);
    return -1;
}

// Some cockpit passes leave the full flight clip in place. A small clip
// or a completed cockpit is camera evidence, never sufficient by itself.
template<class State,class Triangle>
bool targetMfd(const State& clip,const Triangle* batch,long n,bool cockpit) {
    const bool inset=clip.ClipMaxX>clip.ClipMinX && clip.ClipMaxY>clip.ClipMinY &&
        clip.ClipMaxX-clip.ClipMinX<320 && clip.ClipMaxY-clip.ClipMinY<240;
    if (!batch || n<=0 || (!inset && !cockpit)) return false;
    auto inside=[](double x,double y) { return x>=0 && x<=155 && y>=335 && y<=480; };
    for (long i=0;i<n;++i) {
        const auto& t=batch[i];
        if (!inside(t.ax,t.ay) || !inside(t.bx,t.by) || !inside(t.cx,t.cy)) return false;
    }
    return true;
}

struct Landmarks {
    struct Match { Vec local, camera; unsigned mark; };
    Match matches[32]{};
    unsigned matched=0,seen=0;

    // Two separated centroids can measure translation with a known
    // orientation. They cannot establish identity or recover roll.
    bool translate(Frame& pose,double span) const {
        if (matched!=2 || (matches[0].local-matches[1].local).length()<.05*span) return false;
        auto offset=[&](const Match& m) {
            return m.camera-(pose.across*m.local.x+pose.up*m.local.y+pose.forward*m.local.z);
        };
        const Vec a=offset(matches[0]),b=offset(matches[1]);
        if ((a-b).length()>.001*span || (a-pose.origin).length()>.1*span) return false;
        pose.origin=(a+b)*.5;
        return true;
    }
    static Vec camera(double x,double y,double q) {
        return {(x-centerX)/(q*focal),(centerY-y)/(q*focal),-1/q};
    }

    void observe(const Geometry& g,Vec a,Vec b,Vec c) {
        const double k=50000/g.span;
        const double ab=(a-b).length()*k,bc=(b-c).length()*k,ca=(c-a).length()*k;
        const double shortEdge=std::fmin(ab,std::fmin(bc,ca)),large=std::fmax(ab,std::fmax(bc,ca));
        for (unsigned i=0;i<g.count;++i) {
            const auto& m=g.marks[i];
            if ((seen&(1u<<i)) || std::fabs(m.shortest-shortEdge)>1.5 ||
                std::fabs(m.longest-large)>1.5 || std::fabs(m.middle-(ab+bc+ca-shortEdge-large))>1.5) continue;
            const auto center=(a+b+c)*(1./3);
            // A repeated material pass must not use up another module's slot.
            if (g.repeated) for (unsigned j=0;j<matched;++j)
                if ((matches[j].camera-center).length()<.00001*g.span) return;
            seen|=1u<<i;
            matches[matched++]={{m.x/k,m.y/k,m.z/k},center,i};
            return;
        }
    }

    // A repeated edge triple identifies a set of modules, never a particular
    // copy. Assign the observed centroids by their distances to other modules
    // before solving rotation. This is independent of material and draw order.
    unsigned rigid(Frame& pose,const Geometry& g,bool reflected=false,bool distributed=false) const {
        if (!g.repeated) return orient(pose,g.span,false,reflected);
        if (matched<4) return 0;
        auto same=[](const Mark& a,const Mark& b) {
            return a.shortest==b.shortest && a.middle==b.middle && a.longest==b.longest;
        };
        Vec local[32];
        unsigned options[32][8],sizes[32]{};
        for (unsigned i=0;i<g.count;++i) {
            const auto& m=g.marks[i];
            local[i]=Vec{double(m.x),double(m.y),double(m.z)}*(g.span/50000);
            for (unsigned j=0;j<matched;++j) if (same(m,g.marks[matches[j].mark])) {
                if (sizes[j]==8) return 0;
                options[j][sizes[j]++]=i;
            }
        }
        Landmarks resolved;
        for (unsigned i=0;i<matched;++i) {
            unsigned best=0,selected=0;
            bool tied=false;
            for (unsigned a=0;a<sizes[i];++a) {
                const unsigned candidate=options[i][a];
                unsigned votes=0;
                for (unsigned j=0;j<matched;++j) {
                    const double d=(matches[j].camera-matches[i].camera).length();
                    if (d<.08*g.span) continue;
                    for (unsigned b=0;b<sizes[j];++b)
                        if (std::fabs((local[candidate]-local[options[j][b]]).length()-d)<.0004*g.span) {
                            ++votes;
                            break;
                        }
                }
                if (votes<best) continue;
                tied=votes==best;
                best=votes;
                selected=candidate;
            }
            if (tied || best<2 || (resolved.seen&(1u<<selected))) continue;
            resolved.seen|=1u<<selected;
            resolved.matches[resolved.matched++]={local[selected],matches[i].camera,selected};
        }
        return resolved.orient(pose,g.span,false,reflected,distributed);
    }

    // The shard cards and mover have just one or two triangles. Require
    // every isolated edge triple and, for a pair, its centroid separation.
    bool completeCard(const Geometry& g,unsigned triangles) const {
        if (g.faces>2 || !g.count || g.count!=g.faces || matched!=g.faces || triangles!=g.faces)
            return false;
        return matched==1 || std::fabs((matches[0].local-matches[1].local).length()-
                                      (matches[0].camera-matches[1].camera).length())<g.span*.002;
    }

    unsigned orient(Frame& pose,double span,bool unique=false,bool reflected=false,bool distributed=false) const {
        // A clipped, independently identified hull can lose its fourth
        // landmark. Three non-collinear centroids determine a rigid pose.
        // Require a wide baseline and tighter agreement in this case.
        const bool triple=unique && matched==3;
        if (!triple && matched<4) return 0;
        // At most 32 landmarks. Prefer the largest-area triangle among
        // poses with maximum support. Once all points agree only a wider
        // triangle can improve conditioning. Never accept two competing hulls.
        const double k=1000/span;
        unsigned best=0;
        double widest=0;
        for (unsigned i=0;i+2<matched;++i) {
            const auto& a=matches[i];
            for (unsigned j=i+1;j+1<matched;++j) {
                const Vec axis=(matches[j].local-a.local)*k;
                for (unsigned l=j+1;l<matched;++l) {
                    const Vec side=(matches[l].local-a.local)*k;
                    const double area=axis.cross(side).length();
                    if (triple && (axis.length()<10 || area<axis.length()*10)) continue;
                    // A medium yard needs a broad triangle even after the
                    // separation vote. Use its longest side for an order-
                    // independent altitude test (units per thousand).
                    if (distributed) {
                        const double longest=std::fmax(axis.length(),std::fmax(side.length(),(side-axis).length()));
                        if (longest<80 || area<longest*20) continue;
                    }
                    if (best==matched && area<=widest) continue;
                    fleet::Basis local,live;
                    if (!local.make(axis,side) ||
                        !live.make((matches[j].camera-a.camera)*k,(matches[l].camera-a.camera)*k)) continue;
                    // Three points define a plane but cannot tell which side
                    // of it holds the rest of a station. Test the opposite
                    // normal against the same correspondences and tolerances.
                    if (reflected) live.z=live.z*(-1);
                    const fleet::Basis r{live.apply({local.x.x,local.y.x,local.z.x}),
                                         live.apply({local.x.y,local.y.y,local.z.y}),
                                         live.apply({local.x.z,local.y.z,local.z.z})};
                    const auto center=a.camera-r.apply(a.local);
                    if (distributed &&
                        ((center+r.apply(matches[j].local)-matches[j].camera).length()>=span*.002 ||
                         (center+r.apply(matches[l].local)-matches[l].camera).length()>=span*.002)) continue;
                    unsigned inliers=0;
                    for (unsigned m=0;m<matched;++m)
                        if ((center+r.apply(matches[m].local)-matches[m].camera).length()<span*(triple ? .0002 : .002))
                            ++inliers;
                    if (inliers<(triple ? 3u : 4u) || inliers+1<matched || inliers<best ||
                        (inliers==best && area<=widest)) continue;
                    best=inliers;
                    widest=area;
                    pose.origin=center;
                    pose.across=r.x;
                    pose.up=r.y;
                    pose.forward=r.z;
                    pose.worldExtent={0,0,span};
                }
            }
        }
        return best;
    }
};

// The inset has one target, independent of exterior tracks or screen overlap.
struct MiniatureHistory {
    Frame last{};
    unsigned seen=0;
    bool valid=false;

    bool update(Frame& pose,bool oriented,unsigned frame) {
        if (pose.worldIndex!=last.worldIndex || frame-seen>3) valid=false;
        seen=frame;
        if (oriented) {
            last=pose;
            valid=true;
        } else if (valid) {
            pose.across=last.across;
            pose.up=last.up;
            pose.forward=last.forward;
            return true;
        }
        return false;
    }
};

struct Group : Landmarks {
    bool miniature=false;
    Mask owners{};
    unsigned triangles=0,distinct=0;
    int preferred=-1;
    uint64_t tags[3]{};
    Box box;
    Vec lo{1e10,1e10,1e10},hi{-1e10,-1e10,-1e10};

    struct Owner : Landmarks { unsigned index; };
    std::vector<Owner> shared;
    struct Alternate : Landmarks { const Station* kit; Landmarks medium; };
    std::vector<Alternate> alternate;
    std::vector<Vec> samples;
    unsigned batches=0;

    static bool interior(double x,double y) {
        return x>2 && x<638 && y>2 && y<478;
    }

    double nearest=0, farthest=1.e10;
    bool point(double x,double y,double q) {
        if (!(std::isfinite(x) && std::isfinite(y) && std::isfinite(q) && q>1.e-7)) return false;
        // DepthGrid bounds cover visible pixels only. Keep raw depths for
        // the perspective test, even for vertices beyond the near plane.
        nearest=std::fmax(nearest,q);
        farthest=std::fmin(farthest,q);
        box.add(std::fmax(0.,std::fmin(640.,x)),std::fmax(0.,std::fmin(480.,y)),
                std::fmin(q,1.-std::numeric_limits<double>::epsilon()));
        const Vec v=camera(x,y,q);
        lo={std::fmin(lo.x,v.x),std::fmin(lo.y,v.y),std::fmin(lo.z,v.z)};
        hi={std::fmax(hi.x,v.x),std::fmax(hi.y,v.y),std::fmax(hi.z,v.z)};
        return true;
    }

    template<class Triangle>
    bool add(const Surface& s,const Triangle* batch,long n) {
        if (!batch || n<1 || n>4096 || triangles+n>150000) return false;
        if (!triangles) preferred=preference();
        owners=triangles ? owners.intersect(s.owners) : s.owners;
        const bool sample=!miniature && stationKit(owners);
        if (!triangles && sample) for (const auto& kit:stations) if (owners.has(kit.index)) {
            alternate.emplace_back();
            alternate.back().kit=&kit;
        }
        ++batches;
        triangles+=n;
        if (distinct<3 && s.tag!=tags[0] && s.tag!=tags[1]) tags[distinct++]=s.tag;
        const int selected=resolve();
        // The mask only narrows. Preserve early shared-kit landmarks
        // when a later material finally identifies a single assembly.
        if (selected<0) {
            if (shared.empty()) {
                for (unsigned i=0;i<count;++i) if (owners.has(i) && geometry[i].count) {
                    shared.emplace_back();
                    shared.back().index=i;
                }
            } else {
                for (auto it=shared.begin();it!=shared.end();)
                    if (!owners.has(it->index)) it=shared.erase(it);
                    else ++it;
            }
        } else if (!shared.empty()) {
            for (const auto& owner:shared) if (owner.index==unsigned(profiles[selected].source))
                static_cast<Landmarks&>(*this)=owner;
            shared.clear();
        }
        const auto* g=selected<0 ? nullptr : &geometry[profiles[selected].source];
        for (long i=0;i<n;++i) {
            const auto& t=batch[i];
            if (!point(t.ax,t.ay,t.az) || !point(t.bx,t.by,t.bz) || !point(t.cx,t.cy,t.cz)) return false;
            // A clipped module can contribute just one face. Striding across
            // batches made its evidence depend on unrelated earlier culling.
            // Bound storage above twice the largest station face count.
            if (sample && samples.size()<32768)
                samples.push_back((camera(t.ax,t.ay,t.az)+camera(t.bx,t.by,t.bz)+camera(t.cx,t.cy,t.cz))*(1./3));
            if (!interior(t.ax,t.ay) || !interior(t.bx,t.by) || !interior(t.cx,t.cy)) continue;
            const Vec a=camera(t.ax,t.ay,t.az),b=camera(t.bx,t.by,t.bz),c=camera(t.cx,t.cy,t.cz);
            if (sample) for (auto& alt:alternate) if (owners.has(alt.kit->index)) {
                alt.observe(alt.kit->alternate,a,b,c);
                if (alt.kit->medium.count) alt.medium.observe(alt.kit->medium,a,b,c);
            }
            if (g && g->count) observe(*g,a,b,c);
            for (auto& owner:shared) owner.observe(geometry[owner.index],a,b,c);
        }
        return owners.any();
    }

    int resolve(bool usePreference=true) const {
        int selected=-1;
        if (usePreference && preferred>=0 && profiles[preferred].source>=0 && owners.has(profiles[preferred].source))
            selected=preferred;
        else for (unsigned i=0;i<count;++i) if (owners.has(i)) {
            if (selected>=0) return -1;
            selected=int(i);
        }
        return selected;
    }

    const Landmarks* landmarks(unsigned source) const {
        const int selected=resolve();
        if (selected>=0 && profiles[selected].source==int(source)) return this;
        for (const auto& owner:shared) if (owner.index==source) return &owner;
        return nullptr;
    }

    // A platform can give a precise rigid fit for the wrong station. Check
    // independent modules in the original logical camera before submitting
    // the exterior. Count only centres actually inside the game's clip.
    struct Coverage { unsigned visible=0,hits=0,live=0,mask=0,expected=0,liveMask=0; };
    bool exterior(const Station& s,const Frame& pose,const std::vector<Vec>& unstaged,Coverage& coverage) const {
        const auto& g=geometry[s.index];
        if (pose.worldExtent.x || pose.worldExtent.y || pose.worldExtent.z!=g.span ||
            !s.clears(pose,g.span) || distinct<2) return false;
        // The casino shares Earth kit pieces. Preserve its original
        // acceptance and ambiguity tests, including the sampling phase.
        const unsigned step=std::strcmp(profiles[s.index].label,"atlantic_casino")==0 ? 8 : 1;
        for (const auto& a:s.anchors) {
            const Vec p=pose.origin+(pose.across*a.x+pose.up*a.y+pose.forward*a.z)*(.01*g.span);
            if (!interior(centerX-focal*p.x/p.z,centerY+focal*p.y/p.z)) continue;
            ++coverage.visible;
            // Allow for module radius, quantization and back-face culling.
            auto present=[&](const std::vector<Vec>& points,unsigned stride) {
                for (size_t i=0;i<points.size();i+=stride) {
                    const Vec d=points[i]-p;
                    if (d.x*d.x+d.y*d.y+d.z*d.z<.055*.055*g.span*g.span) return true;
                }
                return false;
            };
            const unsigned bit=1u<<(&a-s.anchors);
            coverage.expected|=bit;
            if (present(samples,step)) { ++coverage.hits; coverage.mask|=bit; }
            if (present(unstaged,1)) { ++coverage.live; coverage.liveMask|=bit; }
        }
        // A small detail can touch two nearby probes. Distributed kit
        // geometry already on the live buffer cannot be replaced safely.
        return coverage.live<3 && coverage.hits>=6 && coverage.hits*5>=coverage.visible*4;
    }

    struct StationFit {
        Frame pose{};
        Coverage coverage{};
        unsigned primary=0,secondary=0;
        bool valid=false,medium=false,ambiguous=false;
    };

    StationFit stationFit(const Alternate& alt,const Landmarks& marks,const std::vector<Vec>& unstaged,
                          StationFit* other=nullptr) const {
        const auto& kit=*alt.kit;
        const auto& g=geometry[kit.index];
        StationFit fits[2];
        for (unsigned i=0;i<2;++i)
            fits[i].primary=marks.rigid(fits[i].pose,g,i!=0);
        // A secondary fingerprint can supply a missing pose, never
        // contradict a primary fit by moving the entire assembly.
        if (!fits[0].primary && !fits[1].primary)
            for (unsigned i=0;i<2;++i)
                fits[i].secondary=alt.rigid(fits[i].pose,kit.alternate,i!=0);
        // Only an independently identified yard with no established pose
        // may use the medium-detail family. Keep both normals in contention.
        if (kit.medium.count && resolve(false)==int(kit.index) &&
            !fits[0].primary && !fits[1].primary && !fits[0].secondary && !fits[1].secondary)
            for (unsigned i=0;i<2;++i) {
                fits[i].secondary=alt.medium.rigid(fits[i].pose,kit.medium,i!=0,true);
                fits[i].medium=true;
            }
        for (auto& fit:fits)
            fit.valid=(fit.primary || fit.secondary) && exterior(kit,fit.pose,unstaged,fit.coverage);
        // Off-plane landmark agreement takes precedence. Do not use a
        // weaker pose to bypass a clearance or live-geometry rejection.
        const unsigned a=fits[0].primary+fits[0].secondary,b=fits[1].primary+fits[1].secondary;
        const auto select=[&](unsigned i) {
            if (other) *other=fits[1-i];
            return fits[i];
        };
        if (a!=b) return select(b>a);
        // A flat deck can fit both ways. Require the rest of the staged
        // assembly to distinguish the two normals, otherwise keep stock.
        if (fits[0].valid!=fits[1].valid) return select(fits[1].valid);
        fits[0].ambiguous=fits[0].valid;
        fits[0].valid=false;
        return select(0);
    }

    bool fit(Frame& pose,bool* oriented=nullptr) const {
        if (oriented) *oriented=false;
        const auto width=box.right-box.left, height=box.bottom-box.top;
        if (!box.valid() || nearest>40*farthest || width<=0 || height<=0) return false;
        // A narrow fragment still needs a rigid landmark fit. Never extend
        // envelope-only matching to such small projections.
        const bool narrow=width<2 || height<2;
        int selected=resolve();
        // A different inset lens scales X/Y but leaves the depth interval
        // intact. For shared textures require a single plausible owner and
        // substantial coverage in both depth and visible faces.
        if (miniature && selected<0 && distinct>=2 && triangles>2) {
            const double depth=hi.z-lo.z;
            int candidate=-1;
            for (unsigned i=0;i<count;++i) if (owners.has(i)) {
                const auto& g=geometry[i];
                if (depth<.5*g.span || depth>1.01*g.span) continue;
                if (candidate>=0) { candidate=-1; break; }
                candidate=int(i);
            }
            if (candidate>=0) {
                const auto& g=geometry[candidate];
                if (!g.repeated && 3*triangles>=g.faces && triangles<=.61*g.faces)
                    selected=candidate;
            }
        }
        // A complete small mine can project to less than one legacy pixel.
        // Keep the exterior cutoff and reject sparse subpixel fragments.
        if ((width<1 || height<1) && (!miniature || selected<0 ||
            4*triangles<geometry[profiles[selected].source].faces)) return false;
        // The inset has its own lens. World-space edge lengths and depth
        // ratios need not survive that projection. Retain a valid rotation
        // when available, otherwise fit the identified art in screen space.
        if (miniature && selected>=0 && triangles>=2 && geometry[profiles[selected].source].faces>2) {
            const auto& p=profiles[selected];
            pose={(lo+hi)*.5,{1,0,0},{0,1,0},{0,0,1},double(p.unit),0,0,{},Hull::World};
            pose.worldIndex=selected;
            pose.worldExtent=hi-lo;
            const auto& g=geometry[p.source];
            const unsigned support=g.repeated ? rigid(pose,g) : orient(pose,g.span,true);
            if (oriented) *oriented=support!=0;
            return true;
        }
        const Landmarks* card=this;
        if (selected<0 && triangles<=2) {
            for (const auto& owner:shared) if (owner.completeCard(geometry[owner.index],triangles)) {
                if (selected>=0) return false;
                selected=int(owner.index);
                card=&owner;
            }
            if (selected<0) return false;
        }
        if (selected<0) {
            // A unique rigid fit outranks a partial envelope. Shared modules
            // can fit more than one kit, so require a unique best consensus.
            unsigned best=0;
            bool tied=false;
            for (const auto& owner:shared) {
                const auto& g=geometry[owner.index];
                Frame trial{};
                if (triangles>2*g.faces || owner.matched<best) continue;
                const unsigned support=owner.rigid(trial,g);
                if (!support || support<best) continue;
                tied=support==best;
                best=support;
                trial.hull=Hull::World;
                trial.scale=profiles[owner.index].unit;
                trial.worldIndex=owner.index;
                pose=trial;
            }
            if (best && !tied) return true;
            // Shared station kits require both geometric and material evidence.
            // An incomplete or ambiguous assembly stays on the stock layer.
            // The frigate and Valiant can agree on every visible landmark.
            // When rigid poses tie, require at least a third of the complete
            // assembly before trusting its envelope and face count.
            const double measured=(hi-lo).length();
            for (unsigned i=0;i<count;++i) if (owners.has(i)) {
                const auto& g=geometry[i];
                if (measured<.65*g.span || measured>1.45*g.span ||
                    (tied ? 3*triangles<g.faces : triangles<.29*g.faces) || triangles>.61*g.faces) continue;
                // A plausible yard blocks a competing envelope, but only
                // the rigid check above can select it.
                if (g.repeated || selected>=0) return false;
                selected=int(i);
            }
        }
        if (selected<0) return false;
        const auto& p=profiles[selected];
        const auto& g=geometry[p.source];
        if (triangles>2*g.faces) return false;
        pose={(lo+hi)*.5,{1,0,0},{0,1,0},{0,0,1},double(p.unit),0,0,{},Hull::World};
        pose.worldIndex=selected;
        pose.worldExtent=hi-lo;
        if (g.faces<=2 && g.count)
            return !narrow && nearest<=2.5*farthest && card->completeCard(g,triangles);
        if (triangles<2) return false;
        if (g.faces==2) {
            // The authored Mars disc faces -Z.
            pose.across={-1,0,0};
            pose.forward={0,0,-1};
        }
        if (g.repeated || matched>=4) return triangles>=4 && rigid(pose,g);
        if (matched==3 && distinct>=2 && resolve()==selected && orient(pose,g.span,true)) return true;
        // A single-map asteroid cannot produce two material tags. Require
        // substantial coverage and an independently consistent physical span.
        const double ratio=(hi-lo).length()/g.span;
        const bool single=distinct==1 && triangles*4>=g.faces && ratio>.7 && ratio<1.35;
        if (narrow || nearest>2.5*farthest || triangles*10<g.faces || triangles>g.faces ||
            (distinct<2 && g.faces>100 && !single)) return false;
        // Repeated symmetric modules have no isolated landmarks.
        // Their envelope gives size and centre but cannot recover roll.
        return !g.count || distinct>=2 || single;
    }
};

// Retain only successful submissions. A held frame cannot renew its own
// deadline. The caller must still have a current, depth-tested observation.
struct History {
    struct Lock {
        Frame pose;
        Box box;
        unsigned clean,seen;
        unsigned palette;
        bool bars;
        Vec nose{},drive{};
        bool sockets=false;

        // Keep the full search window when only two patches survive.
        Box moved(const Frame& next) const {
            const Vec delta=next.origin-pose.origin;
            Box result;
            for (double x:{box.left,box.right}) for (double y:{box.top,box.bottom})
                for (double q:{box.farQ,box.nearQ})
                    if (!result.project(Landmarks::camera(x,y,q)+delta)) return box;
            return result;
        }
    };
    std::vector<Lock> locks;

    // A later material can arrive after a flush in the same display frame.
    // Only discard a fragment inside one already submitted instance. The
    // looser motion search below must never suppress a neighbouring hull.
    bool covered(Hull hull,const Box& box,unsigned frame,const Mask* owners=nullptr) const {
        if (!box.valid()) return false;
        bool found=false;
        for (const auto& item:locks) {
            if (item.seen!=frame || item.pose.hull!=hull ||
                (owners && !owners->has(item.pose.worldIndex))) continue;
            const auto& b=item.box;
            if (box.left<b.left-2 || box.right>b.right+2 || box.top<b.top-2 ||
                box.bottom>b.bottom+2 || box.farQ<b.farQ*.98 || box.nearQ>b.nearQ*1.02) continue;
            if (found) return false;
            found=true;
        }
        return found;
    }

    void advance(unsigned frame) {
        for (auto it=locks.begin();it!=locks.end();)
            if (frame-it->seen>1 || frame-it->clean>10) it=locks.erase(it);
            else ++it;
    }

    Lock* find(Hull hull,int index,const Box& box,unsigned frame,unsigned palette=0,bool bars=false) {
        if (!box.valid()) return nullptr;
        Lock* best=nullptr;
        double score=1;
        for (auto& item:locks) {
            if (item.pose.hull!=hull || (hull==Hull::World && int(item.pose.worldIndex)!=index) ||
                item.palette!=palette || item.bars!=bars || item.seen==frame || frame-item.clean>10) continue;
            const auto& b=item.box;
            const double dx=(box.left+box.right-b.left-b.right)*.5;
            const double dy=(box.top+box.bottom-b.top-b.bottom)*.5;
            const double radius=8+.55*std::fmax(b.right-b.left,b.bottom-b.top);
            const double depth=std::fmax(box.farQ/b.nearQ,b.farQ/box.nearQ);
            if (depth>1.18) continue;
            const double distance=(dx*dx+dy*dy)/(radius*radius)+
                .3*std::fabs(std::log((box.nearQ+box.farQ)/(b.nearQ+b.farQ)));
            if (distance<score) { score=distance; best=&item; }
        }
        return best;
    }

    // A shared station module or asteroid map is sufficient to continue
    // exactly one nearby lock, never to create or choose between two.
    Lock* shared(const Group& group,unsigned frame) {
        Lock* result=nullptr;
        for (unsigned i=0;i<count;++i) {
            if (!group.owners.has(i) || geometry[i].faces<=2) continue;
            if (auto* lock=find(Hull::World,int(i),group.box,frame)) {
                if (result) return nullptr;
                result=lock;
            }
        }
        return result;
    }

    void record(Lock* lock,const Frame& pose,const Box& box,unsigned frame,bool held,
                unsigned palette=0,bool bars=false,const Candidate* ship=nullptr) {
        if (held) { lock->seen=frame; return; }
        Lock next{pose,box,frame,frame,palette,bars};
        if (ship && ship->nose.complete() && ship->drive.complete()) {
            next.nose=ship->nose.estimate();
            next.drive=ship->drive.estimate();
            next.sockets=true;
        }
        if (lock) *lock=next;
        else if (locks.size()<256) locks.push_back(next);
    }
};
}
