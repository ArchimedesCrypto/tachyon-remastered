// SPDX-License-Identifier: LGPL-2.1-or-later
// Test placement within the driver's normal scene pass, with the application's depth buffer.
#include <algorithm>
#include <initializer_list>
#include "registration.h"
#include "engine_bridge.h"
#include "engine_catalog.h"
#include "cadence.h"
#include "chaseview.h"
#include "orion.h"
#include "launchmask.h"
#include "tunnelview.h"
#include "formation.h"
#include "sable.h"
#include "fleet_hulls.h"
#include "sable_zoom.h"
#include "sable_pass.h"
#include "sable_trace.h"
#include "glazing.h"
#include "drive.h"
#include "light.h"
#include "bolts.h"
#include "aperture.h"
#include "architecture.h"
#include "airframe.h"
#include "placement.h"
#include "canopy.h"
#include "worlds.h"
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "scene.h"
#include "world_hulls.h"
#include "station_trace.h"
#include "layout.h"

namespace placement {
namespace {
using namespace registration;
Candidate candidate, wing, parkedBrace;
bool splitMako=false;
unsigned candidateSourcePalette=0;
unsigned orionGaps=0;
orion::Trace orionTrace;
const char* orionStop=nullptr;
bool tracingOrion() {
    static const bool enabled=GetFileAttributesA("LabOrion.trace")!=INVALID_FILE_ATTRIBUTES;
    return enabled && orionTrace.records<orion::Trace::limit;
}
fleet::Group exterior;
world_hulls::Group scenery, parkedStation;
station_trace::Trace stationTrace;
static const char* boundary="flush";
world_hulls::History history;
world_hulls::MiniatureHistory miniatureHistory;
std::vector<world_hulls::Group> course;
struct WorldStats {
    unsigned groups=0, ambiguous=0, geometry=0, blocked=0, drawFailed=0, drawn=0, staging=0;
    unsigned key=0, landmarks=0, held=0, miniature=0;
} worldStats;
// A scratch restore commits real pixels. A later group in the same frame
// cannot undo them. Keep this decision separate from cross-frame tracking.
struct StationPass {
    struct Entry { Box box; world_hulls::Mask owners; int drawn; Vec origin; };
    Entry entries[32];
    unsigned count=0;
    std::vector<Vec> unstaged;

    void record(const world_hulls::Group& group,int drawn=-1,Vec origin={}) {
        if (group.miniature || !world_hulls::stationKit(group.owners)) return;
        if (count<32) entries[count++]={group.box,group.owners,drawn,origin};
    }

    enum Decision { Inspect, Stock, Covered };
    Decision prior(const world_hulls::Group& group,const Frame* verified) const {
        const auto& b=group.box;
        bool found=false;
        for (unsigned i=0;i<count;++i) {
            const auto& e=entries[i];
            const auto& a=e.box;
            if (!world_hulls::stationKit(e.owners.intersect(group.owners)) ||
                b.left>a.right+2 || b.right<a.left-2 || b.top>a.bottom+2 || b.bottom<a.top-2 ||
                b.nearQ<a.farQ*.98 || b.farQ>a.nearQ*1.02) continue;
            if (e.drawn<0) return Stock;
            if (!group.owners.has(e.drawn)) continue;
            // Two independently verified assemblies can overlap on screen.
            // A second observation of the same pose is a repeat even if
            // clipping or draw order changed the measured rectangle.
            if (verified) {
                if (int(verified->worldIndex)!=e.drawn ||
                    (verified->origin-e.origin).length()>.01*world_hulls::geometry[e.drawn].span) continue;
                return Covered;
            }
            // Never discard an adjacent hull based on overlap alone.
            if (found || b.left<a.left-2 || b.right>a.right+2 || b.top<a.top-2 ||
                b.bottom>a.bottom+2 || b.nearQ>a.nearQ*1.02 || b.farQ<a.farQ*.98) return Stock;
            found=true;
        }
        if (found) return Covered;
        return count==32 ? Stock : Inspect;
    }
} stationPass;
struct StationStats {
    unsigned stock=0,covered=0,failed=0,drawn=0,bridged=0;
    unsigned reports[sizeof(world_hulls::stations)/sizeof(world_hulls::Station)][3]{};
    unsigned decisions[4]{};
} stationStats;
bool wingOriginal=false;
unsigned wingChecked=0, wingRestored=0, wingDrawn=0, doubleDrawn=0;
unsigned interruptedPairs=0, sampledPairs=0;
unsigned clippedJets=0, clippedMisses=0;
Frame wingPose{};
unsigned wingPalette=0, wingSeen=0;
formation::Traffic traffic;
formation::DepthTrial depthTrial;
unsigned retainedFront=0;
drive::PendingHalo early;
tunnelview::Crossing crossing;
sablepass::Flyby flyby;
unsigned edgeShips=0, edgeLights=0, edgeJets=0, trails=0, edgeDeclined=0;
unsigned trailing=0;
bool drewTrail=false;
unsigned turns=0, turnLights=0, turnJets=0, turnMisses=0;
unsigned delayed=0, mounted=0, declined=0, haloReports=0;
unsigned kept=0, split=0, grouped=0, uncertain=0, paired=0, tailLights=0, swaps=0;
unsigned sablePatches=0;
unsigned makoRecords=0, skippedMako=0, lateMako=0, makoSummaries=0;
bool tracingMako() {
    static const bool enabled=GetFileAttributesA("LabMako.trace")!=INVALID_FILE_ATTRIBUTES;
    return enabled && makoRecords<sabletrace::limit;
}
// A world key can flush before nextMaterial is updated. An explicit
// flush outside batch() has no interrupting texture at all.
uint64_t batchTag=0;
struct BatchScope {
    explicit BatchScope(uint64_t tag) { batchTag=tag; }
    ~BatchScope() { batchTag=0; orionStop=nullptr; }
};
bool bars=false, opening=false;
sable::OpenSky sky;
sable::Departure departure;
sable::RearView rear;
unsigned rearNear=0, rearMiddle=0, rearFar=0, rearLights=0, rearJets=0, rearMisses=0;
chaseview::Context cockpit;
bool zoomed=false;
unsigned approaches=0, rimOnly=0, narrowSupports=0;
unsigned handoffs=0, transits=0, receding=0;
unsigned launchBank=0, launchFront=0, launchTip=0;
bool sawSweep=false;
unsigned wideSeen=0, wideDrawn=0, sweepReports=0;
GLfloat shotBias=0;
unsigned fullShots=0, middleShots=0, farShots=0;
bool earlyBorder=false;
unsigned borderViews=0,borderDraws=0;
unsigned windshields=0;
DepthGrid background;
unsigned backgrounds = 0, overlaps = 0, unresolved = 0;
unsigned filePanels = 0, previews = 0;
Frame live{};
unsigned livePalette = 0, seen = 0, observed = 0;
unsigned frameNumber = 0;
unsigned appeared = 0, accepted = 0, clusters = 0, largest = 0;
unsigned fitted = 0;
unsigned restored = 0, replaced = 0, interleaved = 0;
unsigned effects = 0;
unsigned briefs=0, corridorPasses=0, transitLogs=0;
unsigned guardedMotes=0, guardedFlat=0;
unsigned directDepth=0;
unsigned recovered[5] = {};
struct Miss {
    unsigned blocked, incomplete, clipped, inconsistent, unsupported;
    uint64_t interruption;
};
Miss misses = {};
uint64_t nextMaterial = 0;
bool staged = false, rejected = false;
bool lateFragment=false;
bool targetClip=false;

// Leave a margin inside the Target dial brackets. The observed batch may
// cover just a few pixels of a much larger target, especially on a drone.
constexpr Box targetPane{10,372,89,441};

void clipRetailTarget() {
    const auto r=presentation::active.clip(targetPane.left,targetPane.top,targetPane.right,
        targetPane.bottom,presentation::Origin::UpperLeft).viewport;
    GLint x=r.x,y=r.y,right=x+r.width,top=y+r.height;
    glPushAttrib(GL_SCISSOR_BIT);
    if (glIsEnabled(GL_SCISSOR_TEST)) {
        GLint prior[4];
        glGetIntegerv(GL_SCISSOR_BOX,prior);
        x=(std::max)(x,prior[0]);
        y=(std::max)(y,prior[1]);
        right=(std::min)(right,prior[0]+prior[2]);
        top=(std::min)(top,prior[1]+prior[3]);
    }
    glEnable(GL_SCISSOR_TEST);
    glScissor(x,y,(std::max)(0,right-x),(std::max)(0,top-y));
    targetClip=true;
}
double worst = 0;
enum Mode { Disabled, Marker, Roundtrip, Solid, Kite };

bool targetMfd(const TVertexStruct* v,long count) {
    return Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
           Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT &&
           world_hulls::targetMfd(Glide.State,v,count,canopy::cockpitDrawn());
}

// Index complete MainWorld models once. A multipart PAK alone doesn't
// certify an assembly, and a shared upload doesn't identify an instance.
world_hulls::Mask bridgeCatalog() {
    world_hulls::Mask mask{};
    auto include=[&](const char* path) {
        if (!path) return;
        for (unsigned i=0;i<world_hulls::count;++i)
            if (!std::strcmp(path,world_hulls::profiles[i].path))
                mask.words[i/64]|=uint64_t(1)<<(i%64);
    };
    for (const auto& e:engine_catalog::entries)
        if (e.kind==engine_catalog::SingleWorld) include(e.packFile);
    for (const auto& v:engine_catalog::variants) include(v.packFile);
    for (const auto& a:engine_catalog::assemblies) include(a.packFile);
    return mask;
}

// Sol shares uploads with the tower even when no tower is in view. Both
// are bridge-managed, but any legacy-only candidate still needs staging.
bool bridgeOwnsWorld(const world_hulls::Surface& s) {
    if (!engine_bridge::active() || !s.owners.any()) return false;
    static const auto managed=bridgeCatalog();
    auto remaining=s.owners;
    for (unsigned j=0;j<_countof(remaining.words);++j) remaining.words[j]&=~managed.words[j];
    if (!remaining.any()) return true;
    for (unsigned i=0;i<world_hulls::count;++i) if (remaining.has(i)) {
        const auto path=world_hulls::profiles[i].path;
        if (!engine_bridge::replacedThisFrame(path) && !engine_bridge::claims().dockProtected(path))
            return false;
    }
    return true;
}

// A course may be sorted by material, with many instances inside one
// Glide draw. Split by camera-space distance, including overlapping rings
// along the line of sight. Keep just aggregate measurements per instance.
bool addWorld(const world_hulls::Surface& s,const TVertexStruct* v,long n) {
    using world_hulls::Group;
    static const unsigned ring=[] {
        for (unsigned i=0;i<world_hulls::count;++i)
            if (!std::strcmp(world_hulls::profiles[i].label,"accelerator_ring")) return i;
        return world_hulls::count;
    }();
    if (ring==world_hulls::count || !s.owners.has(ring) || scenery.miniature || !v || n<1 || n>4096)
        return scenery.add(s,v,n);
    for (long i=0;i<n;++i) {
        const auto& t=v[i];
        const Vec p=(Group::camera(t.ax,t.ay,t.az)+Group::camera(t.bx,t.by,t.bz)+
                     Group::camera(t.cx,t.cy,t.cz))*(1./3);
        Group* closest=nullptr;
        double limit=world_hulls::geometry[ring].span*.8;
        auto consider=[&](Group& g) {
            const double d=(p-(g.lo+g.hi)*.5).length();
            if (d<limit) { limit=d; closest=&g; }
        };
        if (!scenery.triangles) closest=&scenery;
        else {
            consider(scenery);
            for (auto& g:course) consider(g);
            if (!closest) {
                if (course.size()>=127) return false;
                course.emplace_back();
                closest=&course.back();
            }
        }
        if (!closest->add(s,v+i,1)) return false;
    }
    return true;
}

Mode requested() {
    if (GetFileAttributesA("LabShape.roundtrip") != INVALID_FILE_ATTRIBUTES) return Roundtrip;
    if (GetFileAttributesA("LabShape.solid") != INVALID_FILE_ATTRIBUTES) return Solid;
    if (GetFileAttributesA("LabShape.kite") != INVALID_FILE_ATTRIBUTES) return Kite;
    if (GetFileAttributesA("LabShape.marker") != INVALID_FILE_ATTRIBUTES) return Marker;
    return Disabled;
}

Mode mode() {
    static const Mode m = requested();
    return presentation::remastered() ? m : Disabled;
}

void vertex(Vec v) {
    const double w = -v.z;
    glVertex4d(centerX*w + v.x*focal, centerY*w - v.y*focal, 1.0, w);
}

void marker(const Frame& at, bool solid) {
    // An independent asymmetric survey vane, or a full-length octahedral gauge.
    const Vec front = solid ? at.world(0, 0, 8.2) : at.world(0, 2.75, 5.50);
    const Vec left = solid ? at.world(5.9, 0, -2.0) : at.world(2.6, 2.75, -1.75);
    const Vec right = solid ? at.world(-5.9, 0, -2.0) : at.world(-1.55, 2.75, -1.75);
    const Vec ridge = solid ? at.world(0, 2.1, .5) : at.world(0, 4.4, -1.20);
    const Vec keel = solid ? at.world(0, -1.7, .5) : at.world(0, .6, -1.20);
    const Vec tail = at.world(0, 0, -6.75);

    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_LIGHTING);
    glDisable(GL_FOG);
    glDisable(GL_BLEND);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDisable(GL_COLOR_SUM);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDepthMask(GL_TRUE);
    glBegin(GL_TRIANGLES);
    glColor3ub(0, 238, 226);
    vertex(front); vertex(left); vertex(ridge);
    glColor3ub(255, 120, 32);
    vertex(front); vertex(right); vertex(ridge);
    glColor3ub(28, 96, 162);
    if (solid) {
        vertex(left); vertex(tail); vertex(ridge);
        glColor3ub(118, 165, 198);
        vertex(right); vertex(tail); vertex(ridge);
    } else {
        vertex(left); vertex(right); vertex(ridge);
    }
    glColor3ub(245, 231, 202);
    vertex(front); vertex(left); vertex(keel);
    glColor3ub(91, 57, 169);
    vertex(front); vertex(right); vertex(keel);
    glColor3ub(20, 59, 89);
    if (solid) {
        vertex(left); vertex(tail); vertex(keel);
        glColor3ub(155, 51, 82);
        vertex(right); vertex(tail); vertex(keel);
    } else {
        vertex(left); vertex(right); vertex(keel);
    }
    glEnd();
    glPopAttrib();
}

void add(Region& region, const TVertexStruct* v, long count) {
    ++region.batches;
    for (long i = 0; i < count; ++i) {
        const auto& t = v[i];
        region.add(t.ax, t.ay, t.az);
        region.add(t.bx, t.by, t.bz);
        region.add(t.cx, t.cy, t.cz);
    }
}

// The second layer is optional. All or none of a fully detailed second
// ship must be present before it can be replaced. A clipped effect, low
// detail material or unsupported state keeps its original appearance.
void keepDistant() {
    if (wing.batches) {
        scene::restore(true);
        wing={};
        ++wingRestored;
    }
    wingOriginal=true;
}

void distantSurface(const materials::Key& key, const TVertexStruct* v, long count) {
    if (wingOriginal || !staged || !candidate.batches || formation::lowerDetail(key) ||
        !scene::begin(!wing.batches,true)) {
        keepDistant();
        return;
    }
    wing.palette=key.palette;
    ++wing.batches;
    add(wing.envelope,v,count);
    if (auto* region=wing.region(key.tag)) add(*region,v,count);
}

// Background structures and near particles may occur between the main and forward
// surfaces. All of them still draw on the live scene, never into the hull layer.
bool intervening(const materials::Key& k, const TVertexStruct* v, long count) {
    if (!candidate.batches ||
        Glide.State.DepthBufferMode != GR_DEPTHBUFFER_WBUFFER || !v || count < 1) return false;
    const bool write = Glide.State.DepthBufferWritting != 0;
    // The Luna gate includes untextured, depth-writing background polygons.
    // With textures disabled the cached material key is stale.
    const bool flat = !OpenGL.Texture && !OpenGL.Blend && write;
    if (traffic.distant && staged && OpenGL.Texture && OpenGL.Blend && !write &&
        k.palette==candidate.palette && count<=32 &&
        OpenGL.SrcBlend==GL_SRC_ALPHA && OpenGL.DstBlend==GL_ONE) {
        Region span;
        add(span,v,count);
        if (traffic.backlight(k,count,span,candidate)) {
            keepDistant();
            ++tailLights;
            return true;
        }
    }
    if (!flat && (!OpenGL.Texture || !OpenGL.Blend ||
                  k.palette == candidate.palette || !k.tag)) return false;
    const bool streak = !flat && k.tag == 0x2ea1c6c1a6015fe8ULL && k.palette == 0x85d20256 &&
        k.format == 5 && k.width == 8 && k.height == 32 && !write;
    const auto overlay = flat || !write ? light::Overlay::Unknown : light::overlay(k);
    const bool point = overlay == light::Overlay::Particle;
    const bool panel = overlay == light::Overlay::Gantry || overlay == light::Overlay::Lattice;
    const bool tunnel = !flat && k.tag == 0x3aa8babd9d1d864bULL && k.palette == 0xc3ede574 &&
        k.format == 5 && k.width == 16 && k.height == 32 && !write;
    // Alpha's lamp can fall between medium-detail surfaces. It stays
    // live. Check its screen coverage against both old and new bounds.
    const bool lamp=!write && !flat && (sablePatches>>16) && candidate.palette==sable::flight &&
        !bars && !filePanels && sky.full() && light::berthLight(k,count);
    // The launch gantry and the lights in a jump tunnel span a wide depth range.
    // Guard the partially observed envelope before drawing any of this batch.
    // A clipped dust streak may miss the light queue at the closest
    // zoom. Only retain it early when both hulls clear the covered cells.
    const bool rearDust=streak && rear.remaining && candidate.palette==sable::flight &&
        !bars && !filePanels && sky.full() && count<=8;
    if (mode() == Kite && (panel || tunnel || lamp || rearDust || flat)) {
        if (flat && staged && depthBatch(v,count) && scene::opaqueDepth()) {
            // Stay on the live target. The original layer and new hull both
            // compare against these depth writes at actual fragment positions.
            ++directDepth;
            return true;
        }
        if (tunnel) ++guardedMotes;
        if (flat) ++guardedFlat;
        for (long i = 0; i < count; ++i) {
            const auto& t = v[i];
            Box b;
            if (!b.add(t.ax,t.ay,t.az) || !b.add(t.bx,t.by,t.bz) ||
                !b.add(t.cx,t.cy,t.cz) || !background.mark(b)) {
                ++unresolved;
                return false;
            }
        }
        if (!background.behind(candidate.envelope)) {
            ++overlaps;
            return false;
        }
        return true;
    }
    for (long i = 0; i < count; ++i) {
        for (float z : {v[i].az, v[i].bz, v[i].cz}) {
            if (!candidate.separated(z, streak || point)) return false;
        }
    }
    return true;
}
} // namespace

// Current-frame evidence only. A failed lamp must not leave the sky half lit.
bool sableExterior() {
    return livePalette==sable::flight && live.hull==Hull::Sable && live.view.units==1 &&
           !bars && !filePanels && sky.full() && !plates::shipyardFrame() && !canopy::cockpitDrawn();
}

bool allowPlate(const TVertexStruct* v,long count) { return !targetMfd(v,count); }

static bool paint() { return mode() == Disabled || mode() == Marker; }

// Classify opaque ORION.PAK uploads independently of the paint resolver.
// In particular, shipyardFrame disables plate overrides on miniatures.
static bool orionSurface(const materials::Key& key) {
    if (key.format!=5 || !key.palette) return false;
    static constexpr struct { uint64_t tag; unsigned width,height; } surfaces[] = {
        {0x0e5d12471648bf95ULL,128,256}, {0x11dde3335d26d562ULL,128, 32},
        {0x1dede9ff6a2433dfULL, 64,128},
        {0x2261e699987dfbc5ULL,128, 64}, {0x2af5fa5d51e8f2eaULL,128, 64},
        {0x2bf3e6d51ff9ed13ULL, 16, 16}, {0x567074d460099229ULL,128, 64},
        {0x5766048ec317e13eULL, 64,128}, {0x5e8d0d20f063ceadULL, 32, 16},
        {0x6b2d59c002cddcb9ULL,256,128}, {0x78fc2876d4907f3bULL,  8, 32},
        {0x7e477c88ce53bda3ULL, 16, 32}, {0x8777f86bd2239893ULL, 64,128},
        {0x95e8e2f2a2f2db2aULL, 64,128}, {0x98526882b910e360ULL, 64, 32},
        {0x9a4a0beca1c36518ULL,128, 64}, {0xab6d1f82ebb034f5ULL, 64,128},
        {0xb7777635340881c3ULL, 32, 32}, {0xbad4fcc14fc2245aULL, 32,  8},
        {0xbd50ce5f03e9e2c7ULL, 32,128}, {0xc3dfa748604f1401ULL,128, 16},
        {0xc5aff3a0c8907177ULL,128,128}, {0xc880afa422f0b0d2ULL, 32,  8},
        {0xd112e98dbb0896e2ULL, 64, 32}, {0xeb6837404713fdaaULL, 64, 32},
        {0xed7d990deab0f086ULL, 32,  8}, {0xf5690d030f7bb0c6ULL, 16, 32},
        {0xf6ddca9943f41eabULL, 16, 16}, {0xf9253a3d03b07774ULL, 32, 64},
        {0xf999d9de015f294dULL,128,256}, {0xff0bd792818904d0ULL, 64, 64},
    };
    for (const auto& s:surfaces)
        if (s.tag==key.tag && s.width==key.width && s.height==key.height) return true;
    return false;
}

// Select a calibrated camera profile only for matching hull materials.
// Keep the original upload identity for grouping and temporal continuity.
static materials::Key flightKey(const materials::Key& raw,long count,bool opaque) {
    if (!raw.palette || raw.format!=5 || mode()!=Kite || !plates::enabled() ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return raw;
    auto key=raw;
    if (opaque) {
        if (orionSurface(raw)) {
            // Preserve the two campaign camera profiles across the entire
            // group, even for materials without a corresponding paint alias.
            if (raw.palette!=0x031d2a4e && raw.palette!=0xa6e066fb) key.palette=0x4d118319;
        } else if (!sable::family(raw.palette) && (sable::surfaceBit(raw) || sable::detailBit(raw))) {
            key.palette=sable::flight;
        }
        return key;
    }
    // Only the measured Windows flight effects share the drive profile.
    if (raw.palette!=orion::windows || filePanels || plates::shipyardFrame()) return raw;
    key.palette=0x4d118319;
    if (!OpenGL.Texture || !OpenGL.Blend || Glide.State.DepthBufferWritting ||
        Glide.State.DepthBufferMode!=GR_DEPTHBUFFER_WBUFFER ||
        (key.tag!=0x79babb1c74271c2eULL && key.tag!=0x36b58b65c19a3e25ULL &&
         key.tag!=0x8d91e5450354201cULL)) return raw;
    // The final pass still validates pose, clipping, blend and power.
    return drive::identify(key,key.palette,count,true) || drive::openingPass(key,key.palette,count)
            ? key : raw;
}

bool collectLight(const materials::Key& raw, const TVertexStruct* v, const TColorStruct* color,
                  const TTextureStruct* uv, long count) {
    // When almost the entire ship has left the frame, a clipped drive
    // can outlast the final opaque region. Keep the two observations
    // distinct, including frames with no hull. Only the survey requests it.
    if (exterior.palette || targetMfd(v,count)) return false;
    // Replay supported lights after the final hull depth is available.
    if (scenery.triangles) return staged && aperture::hold(raw,v,color,uv,count);
    const auto key=flightKey(raw,count,false);
    if (transitLogs<64 && key.palette==sable::passage && !Glide.State.DepthBufferWritting &&
        (key.tag==0x54a4f32953fa5df2ULL || key.tag==0xe79f86553aef16c8ULL) &&
        count>0 && count<=24) {
        static const bool survey=GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES;
        light::Bounds b;
        if (survey && b.collect(v,color,uv,count) && b.q.hi>1./29 && b.x.lo>292) {
            ++transitLogs;
            GlideMsg("Transit light: at=%u hull=%u wall=%d pass=%u n=%ld edge=%d "
                     "mid=%.5f,%.5f,%.5f span=%.5f,%.5f,%.5f power=%.3f\n",
                     frameNumber,candidate.batches,int(aperture::hasTunnel()),
                     key.tag==0x54a4f32953fa5df2ULL ? 1u : 4u,count,b.edges,
                     b.dx.midpoint(),b.dy.midpoint(),b.dz.midpoint(),
                     b.dx.width(),b.dy.width(),b.dz.width(),b.r.midpoint());
        }
    }
    if (corridorPasses && key.palette==0xa6e066fb && count>0 && count<=72 &&
        !Glide.State.DepthBufferWritting && drive::identify(key,key.palette,count,true)) {
        --corridorPasses;
        light::Bounds span;
        if (span.collect(v,color,uv,count))
            GlideMsg("Gap drive: at=%u pass=%u n=%ld edge=%d mid=%.4f,%.4f,%.4f "
                     "span=%.4f,%.4f,%.4f power=%.3f\n",frameNumber,
                     unsigned(drive::identify(key,key.palette,count,true)),count,span.edges,
                     span.dx.midpoint(),span.dy.midpoint(),span.dz.midpoint(),
                     span.dx.width(),span.dy.width(),span.dz.width(),span.r.midpoint());
    }
    if (mode()==Kite && !filePanels && !sky.full() && !bars && !traffic.distant && !wing.batches &&
        !Glide.State.DepthBufferWritting && OpenGL.SrcBlend==GL_SRC_ALPHA &&
        OpenGL.DstBlend==GL_ONE && key.palette==sable::passage) {
        const auto pass=sablepass::identify(key,count);
        if (trailing && pass==drive::Jet && !candidate.batches && !livePalette && !drewTrail) {
            light::Bounds b;
            Frame plume{};
            if (b.collect(v,color,uv,count) &&
                sablepass::trail(b,true,aperture::paintedTunnel(),plume) &&
                drive::draw(plume,pass,tunnelview::power(b))) {
                ++trails;
                drewTrail=true;
                return true;
            }
            ++edgeDeclined;
            return false;
        }
        if (pass && staged && !rejected && sablepass::eligible(candidate,sablePatches,
                                                              aperture::hasTunnel())) {
            auto next=flyby;
            light::Bounds b;
            if (!b.collect(v,color,uv,count) || !next.observe(pass,b)) {
                ++edgeDeclined;
                return false;
            }
            if (pass==drive::Halo) {
                if (!aperture::hold(key,v,color,uv,count,unsigned(pass))) return false;
                flyby=next;
                return true;
            }
            // Resolve the opaque group and the queued halo first. Preserve
            // the original shaft if either the pose or submission fails.
            flyby=next;
            BatchScope current(raw.tag);
            flush();
            return livePalette==sable::passage && (live.support&Corridor) && (seen&drive::Jet);
        }
    }
    if (mode()!=Kite || !staged || rejected || !candidate.batches || filePanels) return false;
    // The first glow and optional diffuser precede the shaft. Defer
    // those two only in a clipped tunnel pass, never in a formation.
    if (candidate.palette==tunnelview::palette && key.palette==candidate.palette &&
        !traffic.distant && !wing.batches && !sablePatches && !bars && !sky.full() &&
        !Glide.State.DepthBufferWritting && OpenGL.SrcBlend==GL_SRC_ALPHA &&
        OpenGL.DstBlend==GL_ONE && tunnelview::eligible(candidate,aperture::hasTunnel())) {
        const auto pass=tunnelview::identify(key,count);
        Frame plain{};
        if (pass && (crossing.halo || (pass==drive::Halo && !candidate.fit(plain) &&
                                        !tunnelview::bow(candidate,plain,true)))) {
            auto measured=crossing;
            light::Bounds span;
            if (!span.collect(v,color,uv,count) || !measured.observe(candidate,pass,span)) {
                ++turnMisses;
                return false;
            }
            if (pass==drive::Jet) {
                // The normal batch boundary resolves the opaque layer.
                // Submit the new plume only after a successful model draw.
                crossing=measured;
                return false;
            }
            if (!aperture::hold(key,v,color,uv,count,unsigned(pass))) return false;
            crossing=measured;
            return true;
        }
    }
    if (!traffic.distant || !traffic.separate(candidate) || Glide.State.DepthBufferWritting ||
        !early.accepts(key,count,candidate)) return aperture::hold(key,v,color,uv,count);
    light::Bounds box;
    drive::PendingHalo measured;
    if (!box.collect(v,color,uv,count) || !measured.measure(box,candidate.drive) ||
        !aperture::hold(key,v,color,uv,count,drive::Halo)) {
        ++declined;
        static const bool study=GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES;
        if (study && haloReports<12) {
            ++haloReports;
            GlideMsg("Early gap: frame=%u q=%.5f..%.5f size=%.2f,%.2f,%.2f rgba=%.3f,%.3f,%.3f,%.3f "
                     "uv=%.3f..%.3f,%.3f..%.3f samples=%d edge=%d contact=%.2f\n",
                     frameNumber,box.q.lo,box.q.hi,box.dx.width(),box.dy.width(),box.dz.width(),
                     box.r.midpoint(),box.g.midpoint(),box.b.midpoint(),box.a.midpoint(),
                     box.u.lo,box.u.hi,box.v.lo,box.v.hi,box.points,box.edges,
                     (Vec{box.dx.midpoint(),box.dy.midpoint(),box.dz.midpoint()}-candidate.drive.estimate()).length());
        }
        return false;
    }
    early=measured;
    ++delayed;
    return true;
}

static void flushActive();

// The distant layer is otherwise idle during world draws. Suspend only
// across depth-tested opaque material changes. Explicit flushes (including
// clip, LFB and camera changes) must drain both layers in the current view.
static void resumeStation() {
    if (!parkedStation.triangles) return;
    flushActive();
    scene::exchangeLayers();
    scenery=std::move(parkedStation);
    parkedStation={};
    staged=true;
}

static void resumeBrace() {
    if (!parkedBrace.batches) return;
    scene::resumeBrace();
    candidate=parkedBrace;
    parkedBrace={};
    sablePatches=1;
    staged=true;
    splitMako=true;
}

static void closeGroup(const char* reason) {
    boundary=reason;
    resumeStation();
    flushActive();
    boundary="flush";
}

// Material boundaries can end a world group inside the Mako. Explicit
// camera, buffer and presentation boundaries always drain all layers.
static void flushAll(const char* reason) {
    closeGroup(reason);
    if (parkedBrace.batches) {
        resumeBrace();
        closeGroup(reason);
    }
}

void flush() { if (presentation::remastered()) flushAll("flush"); }

// Keep exact, depth-separated interruptions on the live target. None
// of their vertices or materials can contribute to the fighter pose.
static bool orionGap(const materials::Key& raw,const TVertexStruct* v,long count,bool relay) {
    if (sablePatches || candidateSourcePalette!=orion::windows || !candidate.batches ||
        candidate.nose.batches || !OpenGL.Texture) return false;
    const auto gap=orion::identify(raw,count,OpenGL.Blend,Glide.State.DepthBufferWritting);
    if (!gap || relay!=(gap==orion::Relay)) return false;
    orionStop="context";
    if (!staged || rejected || bars || filePanels || traffic.distant || wing.batches ||
        parkedStation.triangles || scenery.triangles || exterior.palette ||
        !v || !orion::prefix(candidate,candidateSourcePalette) ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 || plates::shipyardFrame() ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        Glide.State.DepthBufferMode!=GR_DEPTHBUFFER_WBUFFER) return false;
    orionStop=relay ? "depth-state" : "blend-state";
    if (relay) {
        if (!scene::opaqueDepth()) return false;
    } else if (OpenGL.SrcBlend!=GL_SRC_ALPHA ||
               OpenGL.DstBlend!=(gap==orion::Streak ? GL_ONE : GL_ONE_MINUS_SRC_ALPHA)) return false;
    Region span;
    add(span,v,count);
    orionStop=span.invalid ? "invalid" : "depth";
    if (!orion::separate(candidate,gap,span)) return false;
    orionStop=nullptr;
    orionGaps|=gap;
    return true;
}

void batch(const materials::Key& raw, const TVertexStruct* v, long count, bool eligible) {
    if (mode()==Disabled) return;
    if (engine_bridge::ownsMfd()) return;
    BatchScope current(OpenGL.Texture ? raw.tag : 0);
    const bool miniature=targetMfd(v,count);
    if (scenery.triangles && scenery.miniature!=miniature) flushAll("camera");
    // World objects and fighters normally share the scratch layer.
    const bool worldPass=mode()==Kite && eligible && plates::enabled() && !filePanels && Glide.WindowWidth==640 &&
        Glide.WindowHeight==480 && Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT;
    const auto key=flightKey(raw,count,eligible);
    const bool orionHull=eligible && key.format==5 && key.palette &&
        ((mode()==Kite && plates::enabled() && orionSurface(key)) || plates::mapped(key));
    const auto* surface=worldPass ? world_hulls::identify(raw) : nullptr;
    const bool station=surface && world_hulls::stationKit(surface->owners);
    // The bridge already removed admitted exteriors before queuing.
    // Remaining station batches are intentional retail (including bays).
    if (station && !miniature && bridgeOwnsWorld(*surface)) {
        if (scenery.triangles) flush();
        return;
    }
    const bool depthWrite=!miniature && !OpenGL.Blend && Glide.State.DepthBufferWritting &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER;
    const bool opaque=worldPass && depthWrite;
    // Alpha can sort distant scenery between the first Mako material
    // and the rest. Keep the original brace pixels until the entire
    // current-frame hull is verified. Never borrow another fighter's pass.
    if (parkedBrace.batches) {
        const bool continuation=opaque && key.palette==sable::flight && sable::bit(key)==2;
        const bool detail=!OpenGL.Texture || (opaque && !parkedBrace.region(key.tag) && !fleet::identify(key) &&
            !orionHull && !sable::family(key.palette));
        if (!(surface || continuation || detail) || !depthWrite ||
            !depthBatch(v,count,4096) || !scene::opaqueDepth()) flush();
    }
    // The letterboxed launch also sorts scenery after the forward brace.
    // Only park the intact five-triangle flight detail in the ramp shot.
    const auto& brace=candidate.brace;
    const bool ramp=bars && !filePanels && brace.points==15 &&
        sable::centered(brace,190,300,225,245) && brace.q0>1./80 && brace.q1<1./44;
    if (surface && opaque && staged && !rejected && (ramp || (!bars && sky.full())) &&
        candidate.palette==sable::flight && candidate.batches==1 && sablePatches==1 &&
        candidate.brace.complete() && !traffic.distant && !wing.batches &&
        !background.active && depthBatch(v,count,4096) && scene::opaqueDepth() && scene::parkBrace()) {
        parkedBrace=candidate;
        candidate={};
        sablePatches=0;
        staged=false;
    }
    if (stationTrace.enabled)
        stationTrace.batch(raw,v,count,eligible,worldPass,miniature,scenery.triangles,parkedStation.triangles);
    const bool unknown=worldPass && !surface && !fleet::identify(key) && !orionHull &&
        !sable::family(key.palette);
    if (unknown) {
        ++worldStats.key;
        // Unknown P8 uploads (including palette remaps) remain live. Sample
        // only opaque world geometry, never discard it based on proximity.
        if (!engine_bridge::claimsStations() && !miniature && key.format==5 && v && count>=8 && count<=4096)
            for (long i=0;i<count && stationPass.unstaged.size()<1024;i+=16) {
                const auto& t=v[i];
                if (t.az>1.e-7 && t.az<1)
                    stationPass.unstaged.push_back(world_hulls::Group::camera(t.ax,t.ay,t.az));
            }
    }
    // The light freighter and relay interleave unknown opaque P8 details
    // with known materials. Preserve those draws on the live buffer without
    // committing either scratch layer. They still count towards the veto.
    if (parkedStation.triangles && depthWrite &&
        ((!OpenGL.Texture && !eligible) || (unknown && key.format==5 && key.palette)) &&
        depthBatch(v,count,4096) && scene::opaqueDepth()) return;
    // A shared drive texture cannot open an independent fleet group.
    const bool separate=surface || (opaque && key.tag!=0xb7777635340881c3ULL && fleet::identify(key));
    if (parkedStation.triangles) {
        if (!opaque || !separate || !scene::opaqueDepth()) closeGroup("state");
        else if (station) {
            if (world_hulls::stationKit(parkedStation.owners.intersect(surface->owners)))
                ++stationStats.bridged;
            resumeStation();
        } else if ((exterior.palette && surface) ||
                   (scenery.triangles && (!surface || !scenery.owners.intersect(surface->owners).any()))) {
            // Several independent objects can occur between two modules.
            flushActive();
        }
    }
    if (!parkedStation.triangles && opaque && !station && separate &&
        scenery.triangles && !scenery.miniature && world_hulls::stationKit(scenery.owners) &&
        (!surface || !scenery.owners.intersect(surface->owners).any()) &&
        !traffic.distant && !wing.batches && course.empty() && depthBatch(v,count,4096) &&
        scene::opaqueDepth() && scene::moveDistant()) {
        parkedStation=std::move(scenery);
        scenery={};
        staged=false;
    }
    if (miniature && !surface) {
        if (scenery.triangles) flush();
        // Flyables retain their retail projection. Never clip 2D HUD text.
        if (worldPass && depthBatch(v,count,4096) &&
            (fleet::identify(key) || orionHull || sable::family(key.palette)))
            clipRetailTarget();
        return;
    }
    // World dispatch precedes nextMaterial and would close the fighter
    // before its last five surfaces, including the only nose landmark.
    if (opaque && surface && !station && orionGap(raw,v,count,true)) return;
    // Finish the preceding fighter without dropping the first world material.
    if (surface && (exterior.palette || candidate.batches)) flushAll("world");
    // scene::end has returned to the live buffer. A short sprite pass
    // can draw there without splitting the opaque hull on the scratch layer.
    if ((scenery.triangles || exterior.palette) && !eligible &&
        OpenGL.Texture && OpenGL.Blend && !Glide.State.DepthBufferWritting &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER && depthBatch(v,count,4096)) return;
    // Untextured station modules can exceed the eight-triangle light
    // budget. Unclassified opaque details have independent hardware
    // depth. Keep their pixels on the live buffer and collect the remaining
    // hull materials across them. Never bridge another known fighter.
    if ((scenery.triangles || exterior.palette) && !surface && Glide.State.DepthBufferWritting &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER && !OpenGL.Blend &&
        (!OpenGL.Texture || (eligible && !fleet::identify(key) && !orionHull &&
         !sable::family(key.palette))) && depthBatch(v,count,4096) && scene::opaqueDepth()) return;
    if (scenery.triangles && (!surface || !scenery.owners.intersect(surface->owners).any()))
        closeGroup(surface ? "owners" : eligible ? "material" : "pass");
    if (surface) {
        const bool first=!scenery.triangles;
        // Keep group boundaries, fighter handoffs and the MFD camera intact.
        // Never split an already staged group when a claim arrives mid-pass.
        if (first && opaque && !station && bridgeOwnsWorld(*surface)) {
            ++cadence::performance().legacySkippedBridgeOwned;
            return;
        }
        scenery.miniature=miniature;
        if (addWorld(*surface,v,count) && scene::begin(first)) {
            staged=true;
            if (first) ++cadence::performance().legacyStaged;
        } else {
            ++worldStats.staging;
            stationPass.record(scenery);
            if (staged) {
                scene::restore();
                ++cadence::performance().legacyRestored;
            }
            aperture::finish();
            scenery={};
            course.clear();
            staged=false;
        }
        return;
    }
    resumeBrace();
    nextMaterial = OpenGL.Texture ? key.tag : 0;
    if (!bars && !candidate.batches && mode()==Kite && v && count>=2 && count<=48 &&
        !OpenGL.Blend && !Glide.State.DepthBufferWritting &&
        Glide.State.DepthBufferMode==GR_DEPTHBUFFER_WBUFFER &&
        Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
        Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT) {
        sable::Bars bounds;
        bool ok=true;
        for (long i=0;i<count;++i) {
            const auto& t=v[i];
            sky.sample(t.ax,t.ay,t.az);
            sky.sample(t.bx,t.by,t.bz);
            sky.sample(t.cx,t.cy,t.cz);
            ok=ok && bounds.add(t.ax,t.ay,t.az) && bounds.add(t.bx,t.by,t.bz) &&
               bounds.add(t.cx,t.cy,t.cz);
        }
        const bool entering=ok && OpenGL.Texture && bounds.arriving(key,count);
        bars=ok && (bounds.valid() || entering);
        earlyBorder=entering;
        if (ok && launchmask::opening(OpenGL.Texture,count,bounds.left,bounds.top,
                                      bounds.right,bounds.bottom)) opening=true;
    }
    if (!candidate.batches && mode() == Kite && OpenGL.Texture && OpenGL.Blend &&
        Glide.State.DepthBufferWritting && Glide.State.DepthBufferMode == GR_DEPTHBUFFER_WBUFFER &&
        key.width == 256 && key.height == 256 && !key.palette && key.format == 11 && count == 2 && v) {
        bool backdrop = true;
        for (long i = 0; i < count; ++i)
            if (v[i].az != 0 || v[i].bz != 0 || v[i].cz != 0) backdrop = false;
        if (backdrop) {
            if (key.tag == 0x0c609f442a526583ULL) filePanels |= 1;
            if (key.tag == 0x4d98bbcb0218017aULL) filePanels |= 2;
            if (key.tag == 0xa553e5f62dfdbfdfULL) filePanels |= 4;
        }
    }
    // Use the existing opaque staging layer exclusively. A common Orion
    // engine can accompany a fighter but must never start a fleet group.
    // A drive-only prefix is already staged by Kite. Adopt it only after
    // a specific Poseidon or Pegasus material arrives on the same palette.
    const bool driveOnly=candidate.batches && candidate.drive.batches==candidate.batches &&
        candidateSourcePalette==raw.palette && !sablePatches && staged;
    const auto* fleetSurface=eligible ? fleet::identify(key) : nullptr;
    // Preserve the mixed-owner veto inside fleet::Group::add. Only a
    // different pass can close the group before handling its first key.
    if (exterior.palette && !fleetSurface) flush();
    if (mode()==Kite && plates::enabled() && (!candidate.batches || driveOnly) && !wing.batches &&
        !traffic.distant && eligible && v && count>0 && Glide.WindowWidth==640 &&
        Glide.WindowHeight==480 && Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT &&
        (!filePanels || filePanels==7)) {
        const auto* surface=fleetSurface;
        if (surface && (exterior.palette || key.tag!=0xb7777635340881c3ULL) &&
            (!driveOnly || surface->owners==1 || surface->owners==2)) {
            if (driveOnly) {
                exterior.palette=candidateSourcePalette;
                exterior.envelope=candidate.envelope;
                candidate={};
            }
            const bool first=!exterior.palette;
            if (filePanels==7) exterior.view=personnel;
            if (!exterior.add(*surface,raw.palette,v,count) || !scene::begin(first)) {
                exterior.envelope.invalid=true;
                flush();
                return;
            }
            staged=true;
            return;
        }
    }
    if (exterior.palette) {
        flush();
        return;
    }
    if (rejected) {
        if (worldPass && sable::family(key.palette) && tracingMako())
            lateMako|=sable::bit(key) | sable::outlyingBit(key);
        // A flush closes the pair solver for this frame, but does not end
        // the game's material stream. Keep late skin draws off the live
        // buffer only when the same ship has actually been submitted.
        if (worldPass && livePalette && raw.palette==candidateSourcePalette && !traffic.distant &&
            (live.hull==Hull::Kite ? orionHull && !fleetSurface :
             live.hull==Hull::Sable && (sable::bit(key) || sable::outlyingBit(key))) &&
            depthBatch(v,count,4096)) {
            Region r;
            add(r,v,count);
            if (!r.invalid && history.covered(live.hull,{r.x0,r.y0,r.x1,r.y1,r.q0,r.q1},frameNumber))
                lateFragment=scene::begin(true);
        }
        return;
    }
    if (!eligible && (orionGap(raw,v,count,false) ||
                      (!orionStop && intervening(key, v, count)))) {
        ++effects;
        return;
    }
    if (traffic.distant && staged && !eligible && v && count>0 && count<=128 &&
        interruptedPairs<48 && !candidate.nose.batches &&
        GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
        Region span;
        add(span,v,count);
        ++interruptedPairs;
        GlideMsg("Pair gap: frame=%u next=%016llx n=%ld q=%.5f..%.5f invalid=%d "
                 "write=%d blend=%x/%x local=%u distant=%u\n",frameNumber,nextMaterial,count,
                 span.q0,span.q1,int(span.invalid),int(Glide.State.DepthBufferWritting),
                 OpenGL.SrcBlend,OpenGL.DstBlend,candidate.batches,traffic.distant);
    }
    if (!eligible || !v || count < 1 || Glide.WindowWidth != 640 ||
        Glide.WindowHeight != 480 || Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT) {
        flush();
        return;
    }
    const bool second = mode()==Kite && plates::enabled() && sable::family(key.palette);
    unsigned patch = second ? sable::bit(key) : 0;
    if (second && !patch) {
        const unsigned wide=sable::outlyingBit(key);
        if (wide && key.palette==sable::flight && !bars && !filePanels && (departure.budget || rear.remaining)) {
            sawSweep=true;
            if (sky.full()) patch=wide;
        } else if (bars || key.palette==sable::passage) patch=wide;
        if (wide && !patch && tracingMako()) skippedMako|=wide;
    }
    // Unrelated materials cannot open a group. Lower-detail formation
    // draws still need the depth router even when they have no plate.
    if (second && !candidate.batches && !patch) return;
    if (!second && !orionHull && !formation::lowerDetail(key) &&
        (!candidate.batches || raw.palette!=candidateSourcePalette)) {
        if (candidate.batches) ++interleaved;
        return;
    }
    const bool known = second ? patch && !(sablePatches & patch) : orionHull;
    // Reject a different upload before even routing distant landmarks.
    if (candidate.batches && (second!=bool(sablePatches) ||
        candidateSourcePalette!=raw.palette || candidate.palette!=key.palette)) {
        rejected=true;
        flushAll("palette");
        return;
    }
    // A distant or medium-detail Orion may be drawn before and between
    // the foreground surfaces. Keep their depth tests independent.
    if (mode()==Kite && plates::enabled() && !filePanels && !bars && !second &&
        traffic.possible(key)) {
        Region span;
        add(span,v,count);
        auto route=traffic.route(key,known,span,candidate);
        const bool move=route==formation::MoveAndKeep || route==formation::MoveAndStage;
        if (staged && (move || route==formation::Distant) && !scene::opaqueDepth())
            route=formation::Ambiguous;
        if (move && route!=formation::Ambiguous) {
            // The first surfaces belonged to the more distant ship. Retain
            // a separate original when both have enough detail for a fit.
            if (route==formation::MoveAndStage && !wingOriginal && !wing.batches &&
                !guardedMotes && !guardedFlat && scene::moveDistant()) {
                wing=candidate;
            } else {
                scene::restore();
                aperture::finish();
                keepDistant();
            }
            kept+=candidate.batches;
            ++swaps;
            candidate={};
            staged=false;
            guardedMotes=guardedFlat=0;
            background.reset();
            if (route==formation::MoveAndKeep) route=formation::Distant;
        }
        if (route==formation::Distant) {
            distantSurface(key,v,count);
            ++kept;
            return;
        }
        if (route==formation::Ambiguous) {
            ++uncertain;
            rejected=true;
            flush();
            return;
        }
    }
    if (!known || (!paint() && !scene::begin(!candidate.batches))) {
        rejected = true;
        flushAll(!known ? "patch" : "stage");
        return;
    }
    if (!candidate.batches) {
        // Fleet adoption of the shared drive requires the actual upload palette.
        candidateSourcePalette=raw.palette;
        orionGaps=0;
        shotBias=0;
        if ((bars || key.palette==sable::passage) && second && key.palette!=sable::berth &&
            glIsEnabled(GL_POLYGON_OFFSET_FILL))
            glGetFloatv(GL_POLYGON_OFFSET_UNITS,&shotBias);
    }
    staged = !paint();
    candidate.palette = key.palette;
    ++candidate.batches;
    add(candidate.envelope, v, count);
    sablePatches |= patch;
    Region* region = second ? sable::region(candidate,patch) : candidate.region(key.tag);
    if (region) add(*region, v, count);
}

void end() {
    if (targetClip) {
        glPopAttrib();
        targetClip=false;
    }
    if (staged || lateFragment) scene::end();
    lateFragment=false;
}

static bool sideEffect(const Frame& pose,unsigned palette,unsigned used,const materials::Key& key,long count) {
    return drive::sideJet(pose,palette,used,key,count,departure.budget!=0) &&
           !bars && !filePanels && sky.full() && presentation::active.wide;
}

static bool sampleEffect(drive::Sample& s,const Frame& pose,const TVertexStruct* v,
                         const TColorStruct* color,long count) {
    for (long i = 0; i < count; ++i) {
        const auto& t = v[i];
        const auto& c = color[i];
        if (!s.add(pose, t.ax, t.ay, t.az, c.ar, c.ag, c.ab, c.aa) ||
            !s.add(pose, t.bx, t.by, t.bz, c.br, c.bg, c.bb, c.ba) ||
            !s.add(pose, t.cx, t.cy, t.cz, c.cr, c.cg, c.cb, c.ca)) return false;
    }
    return true;
}

static bool engineEffect(const Frame& pose, unsigned palette, unsigned& used,
                         const materials::Key& key, const TVertexStruct* v, const TColorStruct* color, long count) {
    if (!palette || !v || !color) return false;
    const bool chase=(pose.support & registration::Chase)!=0;
    const bool tip=drive::orbitJet(pose,palette,used,key,count);
    const bool side=sideEffect(pose,palette,used,key,count);
    const bool masked=(pose.support&Opening)!=0;
    const auto cropped=drive::croppedBell(pose,key,palette,count);
    const auto pass = cropped!=drive::None ? cropped : masked ? drive::openingPass(key,palette,count) :
                      (tip || side ? drive::Jet : drive::identify(key,palette,count,chase));
    if (!pass || (used & pass)) return false;
    drive::Sample s;
    if (!sampleEffect(s,pose,v,color,count)) return false;
    if (OpenGL.SrcBlend != GL_SRC_ALPHA || OpenGL.DstBlend != GL_ONE)
        return false;
    static const bool study = GetFileAttributesA("LabSurvey.enabled") != INVALID_FILE_ATTRIBUTES;
    if (study && (masked || !(observed & pass) || frameNumber % 120 == 0)) {
        observed |= pass;
        const Vec mean = s.rgb * (1.0/s.points);
        GlideMsg("Drive: frame=%u pass=%u blend=%x/%x span=%.2f..%.2f axial=%.2f..%.2f radius=%.2f rgba=%.3f,%.3f,%.3f,%.3f\n",
            frameNumber, unsigned(pass), OpenGL.SrcBlend, OpenGL.DstBlend,
            s.closest, s.farthest, s.start, s.end, s.radius, mean.x, mean.y, mean.z, s.alpha/s.points);
    }
    const bool rearView=(pose.support&RearZoom)!=0;
    const bool valid=side ? s.clippedSideJet() : (rearView && s.edges) ? s.clippedBell(pass) :
        cropped!=drive::None ? false : masked ? s.opening(pass) :
        (tip ? s.clippedOrbitJet() : s.belongs(pass,chase,pose.hull==Hull::Sable));
    if (!valid || !drive::draw(pose,pass,s.power(),side)) {
        if (tip) ++clippedMisses;
        if (rearView) ++rearMisses;
        return false;
    }
    if (tip) ++clippedJets;
    if (rearView) {
        if (pass==drive::Jet) ++rearJets;
        else ++rearLights;
    }
    if (pose.support&Corridor) {
        if (pass==drive::Jet) ++turnJets;
        else ++turnLights;
    }
    if (pass==drive::Halo && pose.hull==Hull::Sable && palette==sable::flight &&
        key.width==32 && !s.edges) used|=drive::fullSableHalo;
    used |= pass;
    return true;
}

bool effect(const materials::Key& raw, const TVertexStruct* v, const TColorStruct* color, long count) {
    if (targetMfd(v,count)) return false;
    const auto key=flightKey(raw,count,false);
    const unsigned before=seen;
    const bool handled=engineEffect(live,livePalette,seen,key,v,color,count) ||
                       engineEffect(wingPose,wingPalette,wingSeen,key,v,color,count);
    // The fit trace ends before these batches. Include rejected counts and
    // clipped lamps without admitting them to the replacement path.
    static unsigned lights=0;
    if (livePalette==sable::flight && live.hull==Hull::Sable && key.palette==livePalette &&
        (key.tag==0x54a4f32953fa5df2ULL || key.tag==0xe79f86553aef16c8ULL) &&
        v && color && count>0 && count<=24 && lights<sabletrace::limit && tracingMako()) {
        drive::Sample s;
        const bool valid=sampleEffect(s,live,v,color,count);
        const bool jet=key.tag==0xe79f86553aef16c8ULL;
        const bool side=sideEffect(live,livePalette,before,key,count);
        GlideMsg("Mako light: frame=%u pass=%s n=%ld used=%x blend=%x/%x valid=%d "
                 "edges=%u/%u first=%.2f last=%.2f span=%.2f..%.2f axial=%.2f..%.2f "
                 "radius=%.2f power=%.3f side=%d cut=%d result=%s\n",
                 frameNumber,jet ? "jet" : "halo",count,before,unsigned(OpenGL.SrcBlend),
                 unsigned(OpenGL.DstBlend),int(valid),s.outgoing,s.edges,
                 s.edges ? s.firstEdge : 0.,s.edges ? s.lastEdge : 0.,
                 s.points ? s.closest : 0.,s.farthest,s.points ? s.start : 0.,s.points ? s.end : 0.,s.radius,
                 s.power(),int(side),int(valid && jet && s.clippedSideJet()),
                 !handled ? "stock" : before==seen ? "wing" : side ? "side" : "drawn");
        if (++lights==sabletrace::limit) GlideMsg("Mako light trace limit reached\n");
    }
    return handled;
}

bool glazingPass(const TVertexStruct* v, const TColorStruct* color, long count) {
    constexpr unsigned windshield=8;
    if (!livePalette || live.hull!=Hull::Sable || (seen&windshield) || targetMfd(v,count) ||
        !v || !color || count!=11 || !plates::enabled() ||
        OpenGL.SrcBlend!=GL_SRC_ALPHA || OpenGL.DstBlend!=GL_ONE) return false;
    glazing::Pane p;
    for (long i=0;i<count;++i) {
        const auto& t=v[i];
        const auto& c=color[i];
        if (!p.point(live,t.ax,t.ay,t.az,c.ar,c.ag,c.ab,c.aa) ||
            !p.point(live,t.bx,t.by,t.bz,c.br,c.bg,c.bb,c.ba) ||
            !p.point(live,t.cx,t.cy,t.cz,c.cr,c.cg,c.cb,c.ca)) return false;
    }
    if (!p.sableWindshield()) return false;
    seen|=windshield;
    ++windshields;
    return true;
}

static bool fitKite(Frame& result,bool preview) {
    if (preview) return candidate.inset(result);
    if (candidate.fit(result)) return true;
    if (mode()!=Kite || filePanels || traffic.distant || wing.batches) return false;
    if (bars) return candidate.launch(result,bars);
    if (sky.full()) return chaseview::fit(candidate,result,true,cockpit.remaining!=0) ||
                           chaseview::inclined(candidate,result);
    if (opening) return launchmask::fit(candidate,result,opening);
    const bool wall=aperture::hasTunnel();
    return crossing.ready ? crossing.fit(candidate,result,wall) : tunnelview::bow(candidate,result,wall);
}

// Keep the tracked rigid frame orthonormal. Apply profile corrections only
// to the submitted copy, including a retry from the previous frame.
static bool bridgeOwns(const Frame& pose) {
    // A mixed legacy group can resolve to a protected dock after staging.
    if (pose.hull==Hull::World && engine_bridge::active() &&
        engine_bridge::claims().dockProtected(world_hulls::profiles[pose.worldIndex].path)) return true;
    if (!engine_bridge::claims().count) return false;
    static const char* const packs[]={
        "LabShape.pack","LabSable.pack","LabPoseidonHull.pack","LabPegasusHull.pack",
        "LabPhoenixHull.pack","LabArchangelHull.pack","LabCutlassHull.pack","LabBattleaxeHull.pack",
        "LabMaceHull.pack","LabClaymoreHull.pack","LabWarhammerHull.pack"
    };
    static_assert(_countof(packs)==unsigned(Hull::World),"fleet order");
    return engine_bridge::replacedThisFrame(pose.hull==Hull::World ?
        world_hulls::profiles[pose.worldIndex].path : packs[unsigned(pose.hull)]);
}

static bool drawStudy(Frame pose,const Box* miniature=nullptr) {
    if (!miniature && bridgeOwns(pose)) return false;
    if (pose.hull==Hull::World) {
        const auto& axes=world_hulls::profiles[pose.worldIndex].axes;
        pose.across=pose.across*axes.x;
        pose.up=pose.up*axes.y;
        pose.forward=pose.forward*axes.z;
    } else pose=fleet::study(pose);
    return airframe::draw(pose,background,false,miniature);
}

// Test identity and placement together. A platform can win the raw
// landmark vote for Atlantic while the remaining geometry is Ganymede.
static bool drawStation(const world_hulls::Group& group) {
    Frame chosen{};
    unsigned accepted=0;
    const auto& b=group.box;
    const bool measurable=b.valid() && group.nearest<=40*group.farthest &&
        b.right-b.left>=1 && b.bottom-b.top>=1;
    if (measurable) for (const auto& alt:group.alternate) {
        const auto& kit=*alt.kit;
        if (!group.owners.has(kit.index)) continue;
        const auto& g=world_hulls::geometry[kit.index];
        const auto* marks=group.landmarks(kit.index);
        if (!marks || group.triangles>2*g.faces) continue;
        world_hulls::Group::StationFit other;
        const auto fit=group.stationFit(alt,*marks,stationPass.unstaged,stationTrace.enabled ? &other : nullptr);
        const auto& trial=fit.pose;
        const auto& coverage=fit.coverage;
        const unsigned primary=fit.primary,secondary=fit.secondary;
        const bool valid=fit.valid;
        const unsigned category=valid ? 2 : (primary || secondary ? 1 : 0);
        if (stationTrace.enabled) {
            stationTrace.inspect(group,alt,*marks,fit,other);
            stationTrace.fit(kit,group.triangles,primary,secondary,coverage,valid,boundary,*marks,alt);
        }
        auto& reports=stationStats.reports[&kit-world_hulls::stations][category];
        if (reports<6) {
            ++reports;
            GlideMsg("Station: frame=%u group=%u end=%s %s batches=%u faces=%u tags=%u first=%016llx "
                     "marks=%u/%u rigid=%u/%u depth=%.1f modules=%u/%u mask=%06x/%06x live=%u valid=%d "
                     "xy=%.1f,%.1f up=%.3f,%.3f,%.3f fwd=%.3f,%.3f,%.3f reflected=%d\n",
                     frameNumber,stationPass.count,boundary,world_hulls::profiles[kit.index].label,
                     group.batches,group.triangles,group.distinct,group.tags[0],marks->matched,alt.matched,
                     primary,secondary,-trial.origin.z,coverage.hits,coverage.visible,coverage.mask,
                     coverage.expected,coverage.live,int(valid),trial.origin.x,trial.origin.y,
                     trial.up.x,trial.up.y,trial.up.z,trial.forward.x,trial.forward.y,trial.forward.z,int(trial.reflected()));
        }
        if (!valid) continue;
        ++accepted;
        chosen=trial;
        chosen.hull=Hull::World;
        chosen.worldIndex=kit.index;
        chosen.scale=world_hulls::profiles[kit.index].unit;
    }
    const auto decision=stationPass.prior(group,accepted==1 ? &chosen : nullptr);
    const unsigned outcome=decision==StationPass::Stock ? 0 : decision==StationPass::Covered ? 1 : accepted==1 ? 2 : 3;
    if (stationStats.decisions[outcome]<8) {
        ++stationStats.decisions[outcome];
        const char* action[]={"prior-stock","repeat","submit","reject"};
        GlideMsg("Station group: frame=%u group=%u end=%s action=%s validKits=%u owners=%016llx "
                 "box=%.1f,%.1f,%.1f,%.1f depth=%.1f..%.1f faces=%u\n",
                 frameNumber,stationPass.count,boundary,action[outcome],accepted,group.owners.words[0],
                 b.left,b.top,b.right,b.bottom,1/b.nearQ,1/b.farQ,group.triangles);
    }
    using Trace=station_trace::Trace;
    const auto report=[&](Trace::Action action) {
        if (stationTrace.enabled)
            stationTrace.finish(group,action,boundary,accepted,unsigned(stationPass.unstaged.size()));
    };
    if (decision==StationPass::Covered) { ++stationStats.covered; report(Trace::Repeat); return true; }
    if (decision==StationPass::Stock) { ++stationStats.stock; report(Trace::PriorStock); return false; }
    if (accepted!=1) { ++stationStats.failed; report(Trace::Reject); return false; }
    if (!drawStudy(chosen)) { ++worldStats.drawFailed; report(Trace::DrawFailed); return false; }
    report(Trace::Submit);
    stationPass.record(group,chosen.worldIndex,chosen.origin);
    ++stationStats.drawn;
    ++worldStats.drawn;
    ++replaced;
    return true;
}

static bool drawWorld(const world_hulls::Group& group) {
    ++worldStats.groups;
    if (!plates::enabled() || !background.behind(group.box)) {
        if (stationTrace.enabled && !group.miniature && world_hulls::stationKit(group.owners))
            stationTrace.finish(group,station_trace::Trace::Blocked,boundary,0,unsigned(stationPass.unstaged.size()));
        ++worldStats.blocked;
        return false;
    }
    Frame pose{};
    const int resolved=group.resolve();
    if (!group.miniature && resolved>=0) for (const auto& kit:world_hulls::stations)
        if (resolved==int(kit.index)) return drawStation(group);
    bool oriented=false;
    const bool fit=group.fit(pose,&oriented);
    int index=fit ? int(pose.worldIndex) : resolved;
    if (index<0 && !group.miniature) {
        if (auto* prior=history.shared(group,frameNumber)) index=int(prior->pose.worldIndex);
    }
    if (!group.miniature && world_hulls::stationKit(group.owners)) {
        if (index<0) return drawStation(group);
        for (const auto& kit:world_hulls::stations)
            if (index==int(kit.index)) return drawStation(group);
    }
    // The launch corridor shares Sol exterior uploads. Keep the staged
    // architecture pass when inside the bay, even with a previous lock or
    // a rigid hub fit. The near-plane LOD shortcut cannot prove clearance.
    if (!group.miniature && index>=0 && !std::strcmp(world_hulls::profiles[index].label,"sol_starbase") &&
        (group.nearest>1./500 || (fit && -pose.origin.z<=.5*pose.worldExtent.length()+1))) {
        ++worldStats.blocked;
        return false;
    }
    if (!fit && !group.miniature && course.empty() &&
        history.covered(Hull::World,group.box,frameNumber,&group.owners)) return true;
    if (index<0) { ++worldStats.ambiguous; return false; }
    const auto& g=world_hulls::geometry[world_hulls::profiles[index].source];
    const bool track=!group.miniature && g.faces>2;
    auto* lock=track ? history.find(Hull::World,index,group.box,frameNumber) : nullptr;
    // A repeated module has no unique correspondence until the current
    // separation vote succeeds. Never translate or replay an old yard.
    if (g.repeated && !fit) { ++worldStats.landmarks; return false; }
    // Losing the last rigid landmarks can also produce a nominal fit
    // using the axes and size of a much smaller visible fragment.
    const bool wobble=lock && fit && !g.repeated && group.matched<3 &&
        (pose.worldExtent.length()<.7*lock->pose.worldExtent.length() ||
         pose.worldExtent.length()>1.4*lock->pose.worldExtent.length() ||
         (pose.forward-lock->pose.forward).length()>.5);
    bool held=lock && (!fit || wobble);
    bool translated=false;
    if (held) {
        pose=lock->pose;
        const auto* marks=group.landmarks(world_hulls::profiles[index].source);
        // Only a rigid solution uses the calibrated longitudinal extent.
        if (!fit && marks && pose.worldExtent.z==g.span && pose.worldExtent.x==0 &&
            pose.worldExtent.y==0 && group.nearest<=40*group.farthest &&
            group.triangles<=2*g.faces && marks->translate(pose,g.span)) {
            translated=true;
            held=false;
        }
    }
    else if (!fit) {
        if (group.nearest>40*group.farthest || group.box.right-group.box.left<1 ||
            group.box.bottom-group.box.top<1) ++worldStats.blocked;
        else if (group.matched<3) ++worldStats.landmarks;
        else ++worldStats.geometry;
        return false;
    }
    // Preserve measured depth but use the entire dial as the optical frame.
    if (group.miniature) held=miniatureHistory.update(pose,oriented,frameNumber);
    Box pane=targetPane;
    pane.nearQ=group.box.nearQ;
    pane.farQ=group.box.farQ;
    if (!drawStudy(pose,group.miniature ? &pane : nullptr)) {
        // The asset can still fail projection when its rotated bounds
        // touch the eye. Retry only a previously submitted matching pose.
        if (!lock || held || g.repeated || !drawStudy(lock->pose)) {
            ++worldStats.drawFailed;
            return false;
        }
        held=true;
    }
    if (track) history.record(lock,pose,translated ? lock->moved(pose) : group.box,frameNumber,held);
    if (held) ++worldStats.held;
    if (group.miniature) ++worldStats.miniature;
    ++worldStats.drawn;
    ++replaced;
    return true;
}

static bool drawFighter(Frame& pose,bool fit,Hull hull,const Region& r,bool track) {
    if (!plates::enabled() || !background.behind(r)) return false;
    const Box box{r.x0,r.y0,r.x1,r.y1,r.q0,r.q1};
    const unsigned palette=exterior.palette ? exterior.palette : candidateSourcePalette;
    auto* lock=track ? history.find(hull,-1,box,frameNumber,palette,bars) : nullptr;
    // Record a successful new fit normally, but never carry a lock
    // through an interrupted assembly or retry its old transform.
    const bool fresh=hull==Hull::Kite && (orionGaps || orionStop);
    bool translated=false;
    if (!fit) {
        if (fresh || !lock) return false;
        pose=lock->pose;
        // Compare independent material centres, never the midpoint of a
        // clipped silhouette. Only coherent motion renews the deadline.
        if (hull==Hull::Kite && lock->sockets && candidate.nose.complete() &&
            candidate.drive.complete() && !candidate.foregroundQ && !candidate.backgroundQ) {
            const Vec a=candidate.nose.estimate()-lock->nose;
            const Vec b=candidate.drive.estimate()-lock->drive;
            if ((a-b).length()<.08 && a.length()<1) {
                pose.origin=pose.origin+(a+b)*.5;
                translated=fit=true;
            }
        }
    }
    if (!drawStudy(pose)) {
        if (fresh || !fit || !lock || !drawStudy(lock->pose)) return false;
        fit=false;
        pose=lock->pose;
    }
    if (track) history.record(lock,pose,translated ? lock->moved(pose) : box,frameNumber,
                              !fit,palette,bars,hull==Hull::Kite ? &candidate : nullptr);
    if (!fit) ++worldStats.held;
    return true;
}

static void flushActive() {
    canopy::flush();
    // Cabin submission can also flush a pending hull before GLRender has
    // opened its per-batch projection. An already wide viewport is a no-op.
    presentation::WorldView view;
    if (scenery.triangles) {
        end();
        // A distant or clipped ring may be unrecognizable while its
        // neighbours are locked. Only recover that part of the layer.
        auto submit=[](const world_hulls::Group& group) {
            if (drawWorld(group)) return;
            stationPass.record(group);
            const auto& b=group.box;
            if (group.miniature) scene::restoreRegion(targetPane.left,targetPane.top,targetPane.right,targetPane.bottom);
            else if (course.empty()) scene::restore();
            else scene::restoreRegion(b.left,b.top,b.right,b.bottom);
            ++cadence::performance().legacyRestored;
            ++restored;
        };
        submit(scenery);
        for (const auto& ring:course) submit(ring);
        course.clear();
        if (!parkedStation.triangles) aperture::finish();
        scenery={};
        staged=false;
        return;
    }
    if (exterior.palette) {
        end();
        Frame pose{};
        if (staged) {
            ++clusters;
            const bool fittedHull=plates::enabled() && exterior.fit(pose);
            const int variant=world_hulls::preference();
            if (fittedHull && pose.hull==Hull::Poseidon && variant>=0 &&
                world_hulls::profiles[variant].source==-1) {
                pose.hull=Hull::World;
                pose.worldIndex=variant;
                pose.worldExtent={0,0,2*exterior.selected().radius};
                pose.scale=world_hulls::profiles[variant].unit;
            }
            const bool identified=exterior.owners && !(exterior.owners&(exterior.owners-1));
            const Hull hull=identified ? exterior.selected().hull : Hull::World;
            const auto& r=exterior.envelope;
            const bool covered=!fittedHull && identified && !filePanels && !r.invalid &&
                history.covered(hull,{r.x0,r.y0,r.x1,r.y1,r.q0,r.q1},frameNumber);
            if (!covered && drawFighter(pose,fittedHull,hull,exterior.envelope,
                            identified && !filePanels && variant<0)) {
                // These exteriors have a verified pose but no measured throttle
                // pass. Use a steady cruise setting only on flight cameras.
                char flag[2];
                if (pose.hull!=Hull::World && pose.view.units==1 &&
                    !(GetEnvironmentVariableA("TACHYON_VFX",flag,sizeof(flag))==1 && flag[0]=='0')) {
                    const auto study=fleet::study(pose);
                    drive::draw(study,drive::Halo,.55);
                    drive::draw(study,drive::Jet,.55);
                }
                ++fitted;
                ++replaced;
            } else if (!covered) {
                scene::restore();
                ++restored;
            }
        }
        exterior={};
        staged=false;
        if (!parkedStation.triangles) background.reset();
        return;
    }
    if (!candidate.batches) {
        if (wing.batches) {
            keepDistant();
            aperture::finish();
        }
        return;
    }
    end();
    ++clusters;
    if (candidate.batches > largest) largest = candidate.batches;
    Frame result = {};
    const bool preview = filePanels == 7;
    // On unlisted Mako uploads the berth and close chase have disjoint
    // depth ranges. The selected solver still checks every pose constraint.
    if (sablePatches && !sable::family(candidateSourcePalette) && !filePanels &&
        !bars && !sky.full() && candidate.envelope.q1<1./21)
        candidate.palette=sable::berth;
    // A few shared details can precede a station draw. Restore their
    // pixels without consulting history or consuming this frame's fit.
    const bool prefix=!rejected && !splitMako && !traffic.distant && !wing.batches &&
        candidate.batches<=3 && !std::strcmp(boundary,"world") &&
        sabletrace::classify(candidate,false)==sabletrace::Miss::Incomplete;
    const bool pairedView=traffic.distant && !sablePatches && !preview;
    if (pairedView) {
        ++grouped;
        if (traffic.nearest>candidate.backgroundQ) candidate.backgroundQ=traffic.nearest;
    }
    // A clipped stern changes the box even at constant attitude. Never
    // record or retry a lock across this loss of the drive landmark.
    const bool croppedStern=sablePatches && candidate.palette==sable::flight &&
        candidate.envelope.edge && candidate.post.edge && candidate.post.x1>=638.875;
    const bool trace=sablePatches && tracingMako();
    double peak=0;
    const bool clear=background.behind(candidate.envelope,trace ? &peak : nullptr);
    const sabletrace::Gates gates{sablePatches,filePanels,rear.remaining,departure.budget,
        sky.top,sky.bottom,bars,candidate.palette==sable::passage && aperture::hasTunnel(),
        rejected,shotBias};
    sabletrace::Decision decision;
    if (sablePatches) decision=sabletrace::solve(candidate,gates,flyby,clear,result);
    const bool pose=sablePatches ? decision.pose :
        !rejected && (!pairedView || traffic.separate(candidate)) && fitKite(result,preview);
    const bool fit=sablePatches ? decision.fit : pose && clear && std::isfinite(result.biasUnits);
    const unsigned heldBefore=worldStats.held, replacedBefore=replaced;
    if (!fit) {
        switch (sablePatches ? decision.fallback : sabletrace::classify(candidate,rejected)) {
        case sabletrace::Miss::Blocked: ++misses.blocked; break;
        case sabletrace::Miss::Clipped: ++misses.clipped; break;
        case sabletrace::Miss::Incomplete: ++misses.incomplete; break;
        case sabletrace::Miss::Inconsistent: ++misses.inconsistent; break;
        case sabletrace::Miss::None: break;
        }
        misses.interruption = nextMaterial;
    }
    if (fit) {
        ++fitted;
        for (int i = 0; i < 5; ++i) if (result.support & (1u << i)) ++recovered[i];
        if (result.error > worst) worst = result.error;
        if (mode() == Marker) marker(result, false);
    }
    if (wing.batches) {
        Frame other{};
        ++wingChecked;
        const bool solved=fit && pairedView && traffic.solve(candidate,wing,other);
        if (sampledPairs<48 && GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
            ++sampledPairs;
            GlideMsg("Pair pose: frame=%u front=%d other=%d at=%.2f,%.2f "
                     "groups=%u,%u support=%u,%u,%u edge=%d\n",frameNumber,int(fit),int(solved),
                     -result.origin.z,-other.origin.z,candidate.batches,wing.batches,
                     wing.nose.batches,wing.drive.batches,wing.pod.batches,int(wing.envelope.edge));
        }
        if (solved && !bridgeOwns(other) && background.behind(wing.envelope) && airframe::draw(other,background,true)) {
            wingPose=other;
            wingPalette=wing.palette;
            wing={};
            ++wingDrawn;
        } else keepDistant();
    }
    if (staged) {
        // Survey only. Never suppress either candidate in order to take a
        // measurement. The distant model has to have drawn successfully.
        const bool originalFront=fit && pairedView && wingPalette && mode()==Kite &&
            GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES &&
            GetFileAttributesA("LabPair.original")!=INVALID_FILE_ATTRIBUTES;
        if (originalFront) {
            const bool sample=depthTrial.sample();
            const int before=sample ? airframe::visibleSamples(wingPose,background) : -1;
            scene::restore();
            ++retainedFront;
            if (sample) {
                const int after=airframe::visibleSamples(wingPose,background);
                GlideMsg("Depth trial: frame=%u front=%.3f rear=%.3f before=%d after=%d hidden=%d\n",
                         frameNumber,-result.origin.z,-wingPose.origin.z,before,after,
                         formation::DepthTrial::hidden(before,after));
            }
        } else if (fit && mode() == Solid) {
            marker(result, true);
            ++replaced;
        } else if (mode()==Kite && drawFighter(result,fit,sablePatches ? Hull::Sable : Hull::Kite,
                    candidate.envelope,!prefix && !filePanels && !pairedView && !rejected && (!splitMako || fit) &&
                    !croppedStern &&
                    (sablePatches || candidate.drive.batches!=candidate.batches))) {
            live = result;
            zoomed=chaseview::zoom(candidate,live,sky.full(),!pairedView && !preview &&
                                   !bars && !filePanels && !sablePatches);
            if (pairedView) ++paired;
            if (wingPalette) ++doubleDrawn;
            if (live.support&Opening)
                GlideMsg("Sol opening: frame=%u strip=8\n",frameNumber);
            if (live.support&Departure) {
                if (live.support&Edge) ++launchBank;
                else if (live.support&WithoutDrive) ++launchTip;
                else ++launchFront;
            }
            if (live.support&Approach) {
                ++approaches;
                if (candidate.drive.batches==1) ++rimOnly;
                if (candidate.brace.points==3) ++narrowSupports;
            }
            if (live.support&Handoff) {
                ++handoffs;
                if (sablePatches>>16) ++wideDrawn;
            }
            if (live.support&RearZoom) {
                if (sablePatches==sable::farMask) ++rearFar;
                else if (sablePatches==sable::middleMask) ++rearMiddle;
                else ++rearNear;
                if (sablePatches>>16) ++wideDrawn;
            }
            if (candidate.palette==sable::passage) {
                ++transits;
                if (sablePatches==sable::middleMask) ++receding;
            }
            livePalette = preview ? 0 : candidate.palette;
            if (preview) ++previews;
            if (bars && sablePatches && !preview && candidate.palette!=sable::berth) {
                if (sablePatches==sable::farMask) ++farShots;
                else if (sablePatches==sable::middleMask) ++middleShots;
                else ++fullShots;
            }
            if (background.active) ++backgrounds;
            ++replaced;
        } else {
            if (fit && mode() == Kite) ++misses.unsupported;
            static const bool study=GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES;
            if (mode()==Kite && study && briefs<192) {
                ++briefs;
                auto bits=[](const Region& r) {
                    return !r.batches ? '-' : r.invalid ? '!' : r.edge ? 'x' : r.complete() ? '+' : '?';
                };
                GlideMsg("Hull gap: at=%u next=%016llx state=%c%c%c%c%c pose=%d clear=%d "
                         "blocked=%d groups=%u samples=%u q=%.5f..%.5f limit=%.5f "
                         "edge=%d motes=%u flat=%u\n",frameNumber,nextMaterial,
                         bits(candidate.nose),bits(candidate.drive),bits(candidate.pod),
                         bits(candidate.brace),bits(candidate.post),int(pose),int(clear),
                         int(rejected),candidate.batches,candidate.envelope.points,
                         candidate.envelope.q0,candidate.envelope.q1,candidate.backgroundQ,
                         int(candidate.envelope.edge),guardedMotes,guardedFlat);
                // Bound the diagnostics to the same 192 survey failures. These
                // are region extents only, with no per-vertex data or pixels.
                const bool passing=candidate.palette==0xa6e066fb && candidate.batches>=4 &&
                    candidate.envelope.edge && candidate.drive.points && candidate.post.points;
                if (!pose && (candidate.batches>=8 || passing || candidate.palette==sable::passage)) {
                    GlideMsg("Gap view: at=%u palette=%08x parts=%08x sky=%d bars=%d "
                             "budget=%u file=%u near=%.8g\n",frameNumber,candidate.palette,
                             sablePatches,int(sky.full()),int(bars),departure.budget,
                             filePanels,candidate.foregroundQ);
                    if (passing) {
                        GlideMsg("Gap corridor: at=%u queued=%d\n",frameNumber,int(aperture::hasTunnel()));
                        corridorPasses=3;
                    }
                    if (!sablePatches && cockpit.remaining)
                        GlideMsg("Stern gap: at=%u remaining=%u\n",frameNumber,cockpit.remaining);
                    unsigned id=0;
                    for (const Region* r:{&candidate.nose,&candidate.drive,&candidate.pod,
                         &candidate.brace,&candidate.post,&candidate.envelope,&candidate.spine,
                         &candidate.chin,&candidate.crown}) {
                        if (r->points && !r->invalid)
                            GlideMsg("Gap region: at=%u id=%u n=%u points=%u box=%.3f,%.3f,%.3f,%.3f "
                                     "q=%.8g,%.8g\n",frameNumber,id,r->batches,r->points,
                                     r->x0,r->y0,r->x1,r->y1,r->q0,r->q1);
                        ++id;
                    }
                }
            }
            scene::restore();
            ++restored;
        }
    }
    if (!sablePatches && candidateSourcePalette==orion::windows && tracingOrion()) {
        const bool held=worldStats.held!=heldBefore, drawn=replaced!=replacedBefore;
        const unsigned flags=orionGaps | (unsigned(pose)<<3) | (unsigned(clear)<<4) |
            (unsigned(rejected)<<5) | (unsigned(held)<<6) | (unsigned(drawn)<<7) |
            (unsigned(candidate.nose.complete())<<8) | (candidate.batches<<9);
        if (orionTrace.take(frameNumber,batchTag,flags)) {
            GlideMsg("Orion: frame=%u end=%s trigger=%016llx last=%016llx gaps=%u stop=%s "
                     "batches=%u nose=%u drive=%u edge=%d q=%.6g..%.6g bg=%.6g fg=%.6g "
                     "write=%d blend=%d/%x/%x blocked=%d pose=%d clear=%d result=%s\n",
                     frameNumber,boundary,batchTag,nextMaterial,orionGaps,orionStop ? orionStop : "-",
                     candidate.batches,candidate.nose.points,candidate.drive.points,int(candidate.envelope.edge),
                     candidate.envelope.q0,candidate.envelope.q1,candidate.backgroundQ,candidate.foregroundQ,
                     int(Glide.State.DepthBufferWritting),int(OpenGL.Blend),unsigned(OpenGL.SrcBlend),
                     unsigned(OpenGL.DstBlend),int(rejected),int(pose),int(clear),
                     held ? "held" : drawn ? "drawn" : fit ? "draw-failed" : "stock");
        }
    }
    if (trace) {
        sabletrace::Record record{frameNumber,candidateSourcePalette,batchTag,splitMako,
                                  background.active,clear,peak,gates,flyby,candidate};
        const char* outcome=worldStats.held!=heldBefore ? "held" : replaced!=replacedBefore ?
            "drawn" : !staged ? "unstaged" : fit ? "draw-failed" : "stock";
        GlideMsg("%s\n",sabletrace::encode(record,decision,boundary,outcome).c_str());
        if (++makoRecords==sabletrace::limit) GlideMsg("Mako trace limit reached\n");
    }
    // Resolve the queued lights, dust and gantry against whichever hull
    // actually reached the back buffer, including on a failed fit.
    const bool emitted=early.power && livePalette==candidate.palette && early.fits(live) &&
        drive::draw(live,drive::Halo,early.power);
    if (emitted) {
        seen|=drive::Halo;
        ++mounted;
    }
    unsigned delivered=emitted ? unsigned(drive::Halo) : 0;
    if (livePalette==sable::passage && livePalette==candidate.palette && (live.support&Corridor)) {
        ++edgeShips;
        if (candidate.envelope.x0>460 && candidate.envelope.q1>1./12.8) trailing=9;
        for (const auto pass:{drive::Halo,drive::Jet}) {
            const double power=pass==drive::Halo ? flyby.halo : flyby.powerJet;
            if (!power) continue;
            if (!drive::draw(live,pass,power)) {
                ++edgeDeclined;
                continue;
            }
            delivered|=pass;
            seen|=pass;
            if (pass==drive::Jet) ++edgeJets;
            else ++edgeLights;
        }
    } else if (livePalette==candidate.palette && (live.support&Corridor)) {
        ++turns;
        for (const auto pass:{drive::Halo,drive::Diffuser}) {
            const double power=pass==drive::Halo ? crossing.halo : crossing.diffuser;
            if (power && drive::draw(live,pass,power)) {
                seen|=pass;
                delivered|=pass;
                ++turnLights;
            }
        }
    }
    aperture::finish(delivered);
    flyby={};
    crossing={};
    early={};
    staged = false;
    rejected = !prefix || fit; // at most one verified pair per display frame
    splitMako=false;
    orionGaps=0;
    candidate = {};
    sablePatches = 0;
    guardedMotes=guardedFlat=0;
    background.reset();
}

void present() {
    aperture::endFrame();
    if (mode() == Disabled) return;
    flushAll("present");
    if (stationTrace.enabled) stationTrace.present(frameNumber);
    // A gated sweep can leave no candidate at all. Late bits can explain
    // why an earlier group was incomplete. Never feed either into the fit.
    if ((skippedMako || lateMako) && makoSummaries<sabletrace::limit) {
        GlideMsg("Mako extras: frame=%u gated=%08x late=%08x sky=%d%d bars=%d panels=%u rear=%u departure=%u\n",
                 frameNumber,skippedMako,lateMako,int(sky.top),int(sky.bottom),int(bars),
                 filePanels,rear.remaining,departure.budget);
        ++makoSummaries;
    }
    skippedMako=lateMako=0;
    drewTrail=false;
    if (bars || sky.full() || filePanels || (livePalette && livePalette!=sable::passage))
        trailing=0;
    else if (trailing) --trailing;
    if (earlyBorder) {
        ++borderViews;
        if (livePalette==sable::flight && live.hull==Hull::Sable) ++borderDraws;
        earlyBorder=false;
    }
    if (sawSweep && (!livePalette || !(live.support&(Handoff|RearZoom))) &&
        sweepReports<32 && GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES) {
        ++sweepReports;
        GlideMsg("Sweep context: at=%u sky=%d bars=%d cockpit=%d file=%u rear=%u launch=%u "
                 "groups=%u fits=%u palette=%08x support=%x\n",frameNumber,int(sky.full()),int(bars),
                 int(canopy::courierView()),filePanels,rear.remaining,departure.budget,
                 clusters,fitted,livePalette,livePalette ? live.support : 0);
    }
    rear.advance(mode()==Kite && plates::enabled() && !bars && !filePanels && sky.full() &&
                 !canopy::courierView() && !canopy::kiteView() && (!livePalette || livePalette==sable::flight),
                 livePalette==sable::flight && (live.support&(Chase|RearZoom)) &&
                 !(live.support&Edge));
    departure.advance(mode()==Kite && plates::enabled(),canopy::courierView(),
        bars || filePanels || (livePalette && live.hull!=Hull::Sable),
        livePalette && (live.support&Chase));
    cockpit.advance(mode()==Kite && plates::enabled(),canopy::kiteView(),
        bars || filePanels || canopy::courierView() || (livePalette && live.hull!=Hull::Kite),
        livePalette && (zoomed || ((live.support&Chase) && !(live.support&Approach))));
    zoomed=false;
    canopy::present();
    airframe::endFrame();
    if (traffic.distant) ++split;
    if (sawSweep) ++wideSeen;
    sawSweep=false;
    ++frameNumber;
    stationPass.count=0;
    stationPass.unstaged.clear();
    history.advance(frameNumber);
    if (clusters) ++appeared;
    if (fitted) ++accepted;
    if (frameNumber == 1 || (appeared == 1 && clusters) || (accepted == 1 && fitted) || frameNumber % 120 == 0) {
        GlideMsg("Placement: frame=%u candidates=%u fitted=%u batches=%u gaps=%u effects=%u matches=%u error=%.4f restored=%u replaced=%u "
                 "rej(key=%u,ambig=%u,lm=%u,fit=%u,clip=%u,pack=%u,stage=%u) held=%u mfd=%u\n",
                 frameNumber, appeared, accepted, largest, interleaved, effects, fitted, worst, restored, replaced,
                 worldStats.key,worldStats.ambiguous,worldStats.landmarks,worldStats.geometry,worldStats.blocked,
                 worldStats.drawFailed,worldStats.staging,worldStats.held,worldStats.miniature);
        if (worldStats.groups || worldStats.staging)
            GlideMsg("World hulls: groups=%u drawn=%u unresolved=%u geometry=%u blocked=%u drawFailed=%u staging=%u\n",
                     worldStats.groups,worldStats.drawn,worldStats.ambiguous,worldStats.geometry,
                     worldStats.blocked,worldStats.drawFailed,worldStats.staging);
        if (stationStats.drawn || stationStats.failed || stationStats.stock || stationStats.covered)
            GlideMsg("Stations: drawn=%u rejected=%u priorStock=%u covered=%u bridged=%u\n",
                     stationStats.drawn,stationStats.failed,stationStats.stock,stationStats.covered,stationStats.bridged);
        if (recovered[0] || recovered[1] || recovered[2] || recovered[3]) {
            GlideMsg("Support: through=%u drive=%u pod=%u close=%u edge=%u chase=%u\n",
                     frameNumber, recovered[0], recovered[1], recovered[2], recovered[3], recovered[4]);
            for (auto& total : recovered) total = 0;
        }
        if (backgrounds || overlaps || unresolved || directDepth) {
            GlideMsg("Depth: through=%u disjoint=%u overlap=%u invalid=%u opaque=%u\n",
                     frameNumber, backgrounds, overlaps, unresolved, directDepth);
            backgrounds = overlaps = unresolved = directDepth = 0;
        }
        if (split || uncertain || grouped) {
            GlideMsg("Formation: through=%u distant=%u batches=%u candidates=%u drawn=%u ambiguous=%u\n",
                frameNumber,split,kept,grouped,paired,uncertain);
            kept=split=grouped=uncertain=paired=0;
        }
        if (clippedJets || clippedMisses) {
            GlideMsg("Clipped jets: through=%u drawn=%u original=%u\n",frameNumber,clippedJets,clippedMisses);
            clippedJets=clippedMisses=0;
        }
        if (delayed || declined) {
            GlideMsg("Early lights: through=%u held=%u mounted=%u refused=%u\n",
                     frameNumber,delayed,mounted,declined);
            delayed=mounted=declined=0;
        }
        if (swaps || tailLights) {
            GlideMsg("Contacts: through=%u farFirst=%u distantGlows=%u\n",frameNumber,swaps,tailLights);
            swaps=tailLights=0;
        }
        if (retainedFront) {
            GlideMsg("Original front: through=%u drawn=%u\n",frameNumber,retainedFront);
            retainedFront=0;
        }
        if (wingChecked || wingRestored || wingDrawn || doubleDrawn) {
            GlideMsg("Wing: through=%u fitsTried=%u original=%u distant=%u both=%u\n",
                     frameNumber,wingChecked,wingRestored,wingDrawn,doubleDrawn);
            wingChecked=wingRestored=wingDrawn=doubleDrawn=0;
        }
        if (fullShots || middleShots || farShots) {
            GlideMsg("Cinema: through=%u full=%u middle=%u far=%u\n",
                frameNumber,fullShots,middleShots,farShots);
            fullShots=middleShots=farShots=0;
        }
        if (previews) {
            GlideMsg("Personnel: through=%u drawn=%u\n", frameNumber, previews);
            previews = 0;
        }
        if (transits) {
            GlideMsg("Sable transit: through=%u drawn=%u middle=%u\n",frameNumber,transits,receding);
            transits=receding=0;
        }
        if (borderViews) {
            GlideMsg("Approach bars: through=%u screens=%u hulls=%u\n",frameNumber,borderViews,borderDraws);
            borderViews=borderDraws=0;
        }
        if (wideSeen || wideDrawn) {
            GlideMsg("Sable sweep: through=%u observed=%u drawn=%u\n",frameNumber,wideSeen,wideDrawn);
            wideSeen=wideDrawn=0;
        }
        if (rearNear || rearMiddle || rearFar || rearMisses) {
            GlideMsg("Sable zoom: through=%u near=%u middle=%u far=%u lights=%u jets=%u rejected=%u\n",
                     frameNumber,rearNear,rearMiddle,rearFar,rearLights,rearJets,rearMisses);
            rearNear=rearMiddle=rearFar=rearLights=rearJets=rearMisses=0;
        }
        if (edgeShips || trails || edgeDeclined) {
            GlideMsg("Sable flyby: through=%u hulls=%u flares=%u jets=%u trails=%u rejected=%u\n",
                     frameNumber,edgeShips,edgeLights,edgeJets,trails,edgeDeclined);
            edgeShips=edgeLights=edgeJets=trails=edgeDeclined=0;
        }
        if (turns || turnMisses) {
            GlideMsg("Gate flyby: through=%u models=%u flares=%u jets=%u rejected=%u\n",
                     frameNumber,turns,turnLights,turnJets,turnMisses);
            turns=turnLights=turnJets=turnMisses=0;
        }
        if (launchBank || launchFront || launchTip) {
            GlideMsg("Sol launch: through=%u front=%u tip=%u bank=%u\n",
                     frameNumber,launchFront,launchTip,launchBank);
            launchFront=launchTip=launchBank=0;
        }
        if (approaches) {
            GlideMsg("Stern: through=%u drawn=%u rim=%u narrow=%u remaining=%u\n",
                     frameNumber,approaches,rimOnly,narrowSupports,cockpit.remaining);
            approaches=rimOnly=narrowSupports=0;
        }
        if (handoffs) {
            GlideMsg("Sable departure: through=%u drawn=%u remaining=%u\n",frameNumber,handoffs,departure.budget);
            handoffs=0;
        }
        if (windshields) {
            GlideMsg("Sable glazing: through=%u matched=%u\n",frameNumber,windshields);
            windshields=0;
        }
        if (misses.blocked || misses.incomplete || misses.clipped || misses.inconsistent || misses.unsupported) {
            GlideMsg("Fallback: through=%u blocked=%u incomplete=%u clipped=%u inconsistent=%u asset=%u last=%016llx\n",
                     frameNumber, misses.blocked, misses.incomplete, misses.clipped,
                     misses.inconsistent, misses.unsupported, misses.interruption);
            misses = {};
        }
    }
    rejected = false;
    traffic={};
    wing={};
    wingPalette=wingSeen=0;
    wingOriginal=false;
    bars=opening=false;
    corridorPasses=transitLogs=0;
    sky={};
    filePanels = 0;
    livePalette = seen = 0;
    nextMaterial = 0;
    clusters = largest = fitted = interleaved = effects = 0;
    worst = 0;
}

// Called after present() has drained the outgoing frame. Invalidate only
// multi-frame observations, leaving loaded models and staging surfaces alive.
void resetContinuity() {
    canopy::leaveView();
    departure={};
    rear={};
    cockpit={};
    crossing={};
    flyby={};
    trailing=0;
    history={};
    miniatureHistory={};
    early={};
}

void release() {
    orionGaps=0;
    skippedMako=lateMako=0;
    canopy::release();
    worlds::release();
    bolts::release();
    aperture::release();
    architecture::release();
    filePanels = previews = 0;
    bars=opening=false;
    corridorPasses=transitLogs=0;
    sky={};
    fullShots=middleShots=farShots=windshields=handoffs=transits=receding=0;
    departure={};
    rear={};
    rearNear=rearMiddle=rearFar=rearLights=rearJets=rearMisses=0;
    cockpit={};
    zoomed=false;
    crossing={};
    turns=turnLights=turnJets=turnMisses=0;
    flyby={};
    trailing=edgeShips=edgeLights=edgeJets=trails=edgeDeclined=0;
    drewTrail=false;
    launchBank=launchFront=launchTip=0;
    approaches=rimOnly=narrowSupports=0;
    sawSweep=false;
    wideSeen=wideDrawn=sweepReports=0;
    earlyBorder=false;
    borderViews=borderDraws=0;
    livePalette = seen = observed = 0;
    briefs=guardedMotes=guardedFlat=0;
    nextMaterial = 0;
    misses = {};
    for (auto& total : recovered) total = 0;
    drive::release();
    airframe::release();
    scene::release();
    restored = replaced = interleaved = effects = 0;
    staged = rejected = lateFragment = false;
    scenery={};
    worldStats={};
    parkedStation={};
    parkedBrace={};
    splitMako=false;
    stationPass={};
    stationStats={};
    history={};
    miniatureHistory={};
    course.clear();
    exterior={};
    traffic={};
    wing={};
    wingPalette=wingSeen=0;
    wingOriginal=false;
    wingChecked=wingRestored=wingDrawn=doubleDrawn=0;
    interruptedPairs=sampledPairs=0;
    depthTrial={};
    retainedFront=0;
    clippedJets=clippedMisses=0;
    early={};
    delayed=mounted=declined=haloReports=0;
    kept=split=grouped=uncertain=paired=tailLights=swaps=0;
    frameNumber = appeared = accepted = clusters = largest = fitted = 0;
    candidate = {};
    sablePatches = 0;
    background.reset();
    backgrounds = overlaps = unresolved = directDepth = 0;
    worst = 0;
}
} // namespace placement
