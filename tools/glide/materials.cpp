// SPDX-License-Identifier: LGPL-2.1-or-later
// Optional, single-frame material survey. No source pixels or vertex streams leave the renderer.
#include <stdint.h>
#include <stdio.h>
#include <map>
#include <cmath>
#include "GlOgl.h"
#include "GLRender.h"
#include "materials.h"
#include "layout.h"
#include "cadence.h"
#include "plates.h"
#include "comm_portraits.h"
#include "ui_icons.h"
#include "encyclopedia_plates.h"
#include "media_plates.h"
#include "instruments.h"
#include "dials.h"
#include "rooms.h"
#include "map_ui.h"
#include "job_board.h"
#include "terminal_screens.h"
#include "driver_effects.h"
#include "orbit.h"
#include "light.h"

namespace materials {
namespace {
struct Group {
    Key key;
    int depth;
    bool write, blend;
    unsigned batches, triangles;
    float left, top, right, bottom, nearZ, farZ;

    void point(float x, float y, float z) {
        if (!std::isfinite(x) || !std::isfinite(y) || !std::isfinite(z)) return;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        if (y > bottom) bottom = y;
        if (z < nearZ) nearZ = z;
        if (z > farZ) farZ = z;
    }
};

bool enabled() {
    static const bool value = GetFileAttributesA("LabSurvey.enabled") != INVALID_FILE_ATTRIBUTES;
    return value;
}

// Store only an identifier, format and dimensions for each texture in the renderer cache.
std::map<unsigned, Key> identifiers;
Key current = {};
bool collecting = false;
Group groups[768];
unsigned used = 0;
unsigned panels = 0;
struct Cell {
    uint64_t tag;
    int u, v, height;
    bool opaque;
};
Cell cells[192];
unsigned letters = 0;
bool overflow = false;

bool same(const Key& a, const Key& b) {
    return a.tag == b.tag && a.width == b.width && a.height == b.height &&
           a.format == b.format && a.palette == b.palette;
}

void finish() {
    FILE* out = fopen("LabSurvey.writing", "wx");
    if (!out) return;
    fprintf(out, "material\tpalette\twidth\theight\tformat\tdepth\twrite\tblend\tbatches\ttriangles"
                 "\tleft\ttop\tright\tbottom\tmin_z\tmax_z\n");
    for (unsigned i = 0; i < used; ++i) {
        const Group& g = groups[i];
        fprintf(out, "%016llx\t%08x\t%u\t%u\t%d\t%d\t%d\t%d\t%u\t%u"
                     "\t%.1f\t%.1f\t%.1f\t%.1f\t%.8g\t%.8g\n",
                g.key.tag, g.key.palette, g.key.width, g.key.height, g.key.format,
                g.depth, int(g.write), int(g.blend), g.batches, g.triangles,
                g.left, g.top, g.right, g.bottom, g.nearZ, g.farZ);
    }
    if (overflow) fprintf(out, "truncated\n");
    const int failed = ferror(out);
    if (fclose(out) == 0 && !failed) MoveFileA("LabSurvey.writing", "LabSurvey.ready");
}
} // namespace

void upload(unsigned texture, unsigned width, unsigned height, int format,
            unsigned palette, const unsigned char* pixels, unsigned available) {
    if (!enabled() && !plates::requested() && !presentation::active.wide) return;
    identifiers.erase(texture);
    if (!pixels || !width || !height || width > 256 || height > 256 ||
        format < 0 || format > 15 || identifiers.size() >= 16384) return;
    const unsigned bytes = width * height * (format >= GR_TEXFMT_16BIT ? 2 : 1);
    if (bytes > available) return;
    // FNV-1a over the largest level only, independent of cache address and draw order.
    uint64_t tag = 14695981039346656037ULL;
    for (unsigned p = 0; p < bytes; ++p) {
        tag ^= pixels[p];
        tag *= 1099511628211ULL;
    }
    identifiers.emplace(texture, Key{tag, palette, width, height, format});
}

// Retire identifiers with TexDB records. GL names need not be recycled,
// so counting historical uploads against the live limit loses later art.
void forget(unsigned texture) { identifiers.erase(texture); }

void select(unsigned texture) {
    if (!enabled() && !plates::requested() && !presentation::active.wide) return;
    const auto it = identifiers.find(texture);
    current = it == identifiers.end() ? Key{} : it->second;
}

void batch(const TVertexStruct* triangles, const TColorStruct* colors, const TTextureStruct* uv,
           long count, bool textured, int depthMode,
           bool depthWrite, bool blended) {
    // Observe the original batch before survey, art and replacement gates.
    if (textured && presentation::active.wide && triangles && count>=2)
        rooms::observe(current,triangles,colors,count);
    if (!collecting || !triangles || count < 1) return;
    const Key key = textured ? current : Key{};
    unsigned i = 0;
    for (; i < used; ++i) {
        const Group& g = groups[i];
        if (same(g.key, key) && g.depth == depthMode && g.write == depthWrite && g.blend == blended)
            break;
    }
    if (i == used) {
        if (used >= sizeof(groups) / sizeof(groups[0])) {
            overflow = true;
            return;
        }
        groups[used++] = {key, depthMode, depthWrite, blended, 0, 0, 1e6f, 1e6f, -1e6f, -1e6f, 1e6f, -1e6f};
    }
    Group& g = groups[i];
    ++g.batches;
    if (blended && g.batches==1 &&
        (depthWrite ? light::overlay(key)!=light::Overlay::Unknown : light::survey(key))) {
        light::Bounds b;
        const bool valid=b.collect(triangles,colors,uv,count);
        GlideMsg("Light: %016llx/%08x blend=%x/%x triangles=%ld valid=%d edge=%d "
            "rect=%.1fx%.1f dim=%.3f,%.3f,%.3f depth=%.3f..%.3f "
            "uv=%.3f..%.3f/%.3f..%.3f rgb=%.2f..%.2f/%.2f..%.2f/%.2f..%.2f a=%.2f..%.2f\n",
            key.tag,key.palette,OpenGL.SrcBlend,OpenGL.DstBlend,count,int(valid),b.edges,
            b.x.width(),b.y.width(),b.dx.width(),b.dy.width(),b.dz.width(),-b.dz.hi,-b.dz.lo,
            b.u.lo,b.u.hi,b.v.lo,b.v.hi,b.r.lo,b.r.hi,b.g.lo,b.g.hi,b.b.lo,b.b.hi,b.a.lo,b.a.hi);
    }
    if (const auto body = orbit::identify(key)) {
        orbit::Body state;
        orbit::Samples samples;
        const bool sky = body >= orbit::Night;
        const bool read = samples.read(triangles,uv,count,sky);
        const bool known = read && !sky && samples.sphere(state);
        const bool aligned = known && samples.planar(state);
        const auto& a = state;
        const auto tone = colors ? colors->ar : 0;
        GlideMsg("Orbit: body=%u tris=%ld points=%d/%d ok=%d/%d/%d center=%.1f,%.1f,%.1f size=%.1f "
            "error=%.6f axes=%.5f pole=%.5f north=%.3f,%.3f,%.3f front=%.3f,%.3f,%.3f uv=%.3f..%.3f/%.3f..%.3f gain=%.3f\n",
            unsigned(body),count,samples.count,samples.clipped,int(read),int(known),int(aligned),
            a.center.x,a.center.y,a.center.z,a.radius,a.residual,a.orientation,a.polar,
            a.north.x,a.north.y,a.north.z,a.prime.x,a.prime.y,a.prime.z,
            samples.u0,samples.u1,samples.v0,samples.v1,tone);
    }
    // One tint and blend measurement per flat menu surface in a requested survey.
    if (colors && g.batches==1 && count>=2 && key.format==11 && blended && depthMode==2 &&
        triangles[0].az==0 && triangles[0].bz==0 && triangles[0].cz==0) {
        instruments::Panel field;
        const bool flat=field.read(triangles,colors,colors->aa);
        GlideMsg("Menu: surface=%016llx flat=%d tone=%.3f,%.3f,%.3f,%.3f blend=%x/%x size=%d,%d\n",
            key.tag,int(flat),colors->ar,colors->ag,colors->ab,colors->aa,OpenGL.SrcBlend,OpenGL.DstBlend,
            flat ? field.box.width : 0,flat ? field.box.height : 0);
    }
    // For a requested layout survey log one example per visible type cell.
    // Do not retain atlas pixels or reproduce a string of text.
    if (colors && uv && depthWrite && blended && depthMode == 2 && key.format == 2 &&
        !key.palette && (key.height == 16 || key.height == 32) && count % 2 == 0) {
        for (long j = 0; j < count && letters < 192; j+=2) {
            instruments::Panel p;
            const bool opaque=colors[j].aa==1;
            if (!p.read(triangles+j,colors+j,colors[j].aa) || p.box.width > 34 || p.box.height > 32)
                continue;
            const auto& t = uv[j];
            if (!(t.aoow > 0) || t.aoow != t.boow || t.aoow != t.coow) continue;
            const double sx = key.width/t.aoow, sy = key.height/t.aoow;
            const double x = sx*std::fmin(t.as,std::fmin(t.bs,t.cs));
            const double y = sy*std::fmin(t.at,std::fmin(t.bt,t.ct));
            if (!(x >= 0 && x < key.width && y >= 0 && y < key.height)) continue;
            const int u = int(x+.01), v = int(y+.01);
            bool seen = false;
            for (unsigned m = 0; m < letters; ++m)
                if (cells[m].tag == key.tag && cells[m].u == u && cells[m].v == v &&
                    cells[m].height==p.box.height && cells[m].opaque==opaque) seen = true;
            if (seen) continue;
            cells[letters++] = {key.tag,u,v,p.box.height,opaque};
            GlideMsg("Cell: %016llx %ux%u %.2f,%.2f at=%d,%d %dx%d tone=%.3f,%.3f,%.3f alpha=%.3f\n",
                     key.tag,key.width,key.height,x,y,p.box.left,p.box.top,p.box.width,p.box.height,
                     p.signal.r,p.signal.g,p.signal.b,colors[j].aa);
        }
    }
    // For a requested layout check, distinguish flat overlay panels that use
    // one sheet at multiple sizes. Log at most 96 rectangles and no texels.
    const bool overlay=key.format==2 && !key.palette && key.width==64 && key.height==64;
    if (overlay && colors && depthWrite && blended && depthMode==2 && count%2==0) {
        for (long j=0; j<count && panels<96; j+=2) {
            const auto& c=colors[j];
            instruments::Panel p;
            if (!p.read(triangles+j,colors+j,c.aa)) continue;
            const auto& b=p.box;
            GlideMsg("Overlay: sheet=%016llx batch=%u part=%ld/%ld box=%d,%d,%d,%d "
                     "color=%.3f,%.3f,%.3f,%.3f blend=%x/%x\n",
                     key.tag,g.batches,1+j/2,count/2,b.left,b.top,b.width,b.height,
                     c.ar,c.ag,c.ab,c.aa,OpenGL.SrcBlend,OpenGL.DstBlend);
            ++panels;
        }
    }
    const auto sheet = instruments::sheet(key);
    if (colors && sheet && depthWrite && blended && depthMode == 2 && count % 2 == 0) {
        for (long j = 0; j < count && panels < 96; j += 2) {
            instruments::Rect box;
            if (!instruments::rectangle(triangles+j, box)) continue;
            const auto& c = colors[j];
            GlideMsg("Instrument: sheet=%u batch=%u part=%ld/%ld box=%d,%d,%d,%d color=%.2f,%.2f,%.2f,%.2f blend=%x/%x\n",
                     unsigned(sheet), g.batches, 1+j/2, count/2, box.left, box.top, box.width, box.height,
                     c.ar,c.ag,c.ab,c.aa,OpenGL.SrcBlend,OpenGL.DstBlend);
            ++panels;
        }
    }
    g.triangles += unsigned(count);
    for (long index = 0; index < count; ++index) {
        const auto& t = triangles[index];
        g.point(t.ax, t.ay, t.az);
        g.point(t.bx, t.by, t.bz);
        g.point(t.cx, t.cy, t.cz);
    }
}

const Key& selected() { return current; }
bool surveyFrame() { return collecting; }

void release() {
    cadence::cancel();
    terminal_screens::reset();
    frontend_screens::release();
    driver_effects::release();
    comm_portraits::release();
    ui_icons::release();
    encyclopedia_plates::release();
    media_plates::release();
    contracts::release();
    navigation::release();
    rooms::release();
    dials::release();
    plates::release();
    identifiers.clear();
    current = {};
    collecting = false;
}

void present() {
    if (enabled()) cadence::present(plates::enabled());
    terminal_screens::reset();
    frontend_screens::present();
    contracts::present();
    navigation::present();
    rooms::present();
    dials::present();
    plates::present();
    if (!enabled()) return;
    if (collecting) {
        finish();
        collecting = false;
        return;
    }
    if (GetFileAttributesA("LabSurvey.request") != INVALID_FILE_ATTRIBUTES &&
        DeleteFileA("LabSurvey.request")) {
        used = 0;
        panels = 0;
        letters = 0;
        overflow = false;
        collecting = true;
    }
}
} // namespace materials
