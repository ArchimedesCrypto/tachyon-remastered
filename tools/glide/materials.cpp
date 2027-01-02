// SPDX-License-Identifier: LGPL-2.1-or-later
// Optional, single-frame material survey. No source pixels or vertex streams leave the renderer.
#include <stdint.h>
#include <stdio.h>
#include <map>
#include <cmath>
#include "GlOgl.h"
#include "GLRender.h"
#include "materials.h"
#include "combat_vfx_keys.h"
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

#include <atomic>
#include <system_error>
#include <unordered_set>
#include <thread>
#include <unordered_map>
#include <vector>

namespace gamma_alias {
void buildLut(uint8_t setting, uint8_t lut[256]) {
    // The slider first halves its range. The engine truncates the
    // magnitude before applying the sign, including on the dark side.
    const int delta=int(setting/2)-64;
    for (int i=0;i<256;++i) {
        const int curve=int(std::sqrt(255.0*i)+.5)-i;
        const int shift=curve*std::abs(delta)/128;
        lut[i]=uint8_t((std::max)(0,i+(delta<0 ? -shift : shift)));
    }
}

namespace {
struct Tile {
    uint64_t tag;
    unsigned width,height;
    bool operator==(const Tile& b) const {
        return tag==b.tag && width==b.width && height==b.height;
    }
};
struct Hash {
    size_t operator()(const Tile& t) const { return size_t(t.tag)^t.width^(t.height<<16); }
};
using Table=std::unordered_map<Tile,uint64_t,Hash>;
Table aliases;
using Palettes=std::unordered_map<unsigned,unsigned>;
Palettes palettes;

void indexPalette(Palettes& out,const uint8_t* rgb,const uint8_t* lut,bool interior=true) {
    // Interior lighting scales the channels before the slider. Bays and
    // world textures also use the unscaled palette. P8 is opaque ARGB.
    for (unsigned gain : {256u,200u}) {
        if (!interior && gain!=256) continue;
        unsigned normal=0,adjusted=0;
        for (unsigned i=0;i<768;i+=3) {
            const unsigned r=rgb[i]*gain/256,g=rgb[i+1]*gain/256,b=rgb[i+2]*gain/256;
            normal=((normal<<5)|(normal>>27))+(0xff000000u|(r<<16)|(g<<8)|b);
            adjusted=((adjusted<<5)|(adjusted>>27))+
                (0xff000000u|(unsigned(lut[r])<<16)|(unsigned(lut[g])<<8)|lut[b]);
        }
        // Placement uses the measured Windows GALSPAL identity to distinguish
        // camera profiles, then normalizes only confirmed Orion hull draws.
        if (adjusted==0x52ce5c3b && normal==0x4d118319) continue;
        auto result=out.emplace(adjusted,normal);
        if (!result.second && result.first->second!=normal) result.first->second=0;
    }
}
int activeSetting=-1;

unsigned read16(const uint8_t* p) { return p[0]+256u*p[1]; }
unsigned read32(const uint8_t* p) { return read16(p)+(read16(p+2)<<16); }
unsigned power(unsigned n) {
    unsigned p=1;
    while (p<n) p*=2;
    return p;
}
uint64_t append(uint64_t tag,unsigned word) {
    constexpr uint64_t prime=1099511628211ULL;
    return (((tag^(word&255))*prime)^(word>>8))*prime;
}

// Index a small grid first. An upload only triggers full FNV computation
// for candidate PCXs, and only a full hash can select a replacement.
struct Source { unsigned start,size; char name[17]; };
using Index=std::unordered_multimap<Tile,Source,Hash>;
Index candidates;
std::unordered_set<unsigned> loaded;
uint8_t curve[256];

template<class Pixel>
Tile sample(unsigned w,unsigned h,Pixel pixel) {
    uint64_t tag=14695981039346656037ULL;
    // Stay inside the valid portion of a power-of-two padded upload.
    for (unsigned j=0;j<8;++j)
        for (unsigned i=0;i<8;++i)
            tag=append(tag,pixel(i*w/16,j*h/16));
    return {tag,w,h};
}

struct Image {
    Index* index=nullptr;
    Source source{};
    std::vector<uint8_t> pixels;
    unsigned stride;
    unsigned neutral[256],adjusted[256];

    // Index zero may be transparent, palette coloured, or forced opaque black.
    unsigned packed(unsigned k,int mode) const {
        return k ? adjusted[k] : mode==0 ? 0 : mode==1 ? adjusted[0] : 0x8000;
    }

    void tile(Table& out,unsigned x,unsigned y,unsigned cols,unsigned rows) const {
        const unsigned w=(std::max)(power(cols),power(rows)/8);
        const unsigned h=(std::max)(power(rows),power(cols)/8);
        if (index) {
            Tile previous{};
            for (int opaque=0;opaque<=2;++opaque) {
                const auto key=sample(w,h,[&](unsigned i,unsigned j) {
                    if (i>=cols || j>=rows) return 0u;
                    const auto k=pixels[(y+j)*stride+x+i];
                    return packed(k,opaque);
                });
                if (!opaque || !(key==previous)) index->emplace(key,source);
                previous=key;
            }
            return;
        }
        bool zero=false;
        for (int opaque=0;opaque<=2;++opaque) {
            uint64_t normal=14695981039346656037ULL,gamma=normal;
            for (unsigned j=0;j<rows;++j) {
                const auto* line=pixels.data()+(y+j)*stride+x;
                for (unsigned i=0;i<cols;++i) {
                    const unsigned k=line[i];
                    zero|=!k;
                    normal=append(normal,k || opaque ? neutral[k] : 0);
                    gamma=append(gamma,packed(k,opaque));
                }
                for (unsigned i=cols;i<w;++i) {
                    normal=append(normal,0);
                    gamma=append(gamma,0);
                }
            }
            const auto valid=gamma;
            for (unsigned i=rows*w;i<h*w;++i) {
                normal=append(normal,0);
                gamma=append(gamma,0);
            }
            // Quantization can collapse distinct images. Never guess when
            // a single upload could select two unrelated replacements.
            auto add=[&](uint64_t key) {
                auto result=out.emplace(Tile{key,w,h},normal);
                if (!result.second && result.first->second!=normal) result.first->second=0;
            };
            add(gamma);
            if (rows<h) add(valid);
            if (!zero) break;
        }
    }

    void decode(Table& out,const uint8_t* data,unsigned size,const char* name,const uint8_t* lut) {
        if (data[0]!=10 || data[2]!=1 || data[3]!=8 || data[65]!=1 || data[size-769]!=12) return;
        const unsigned w=read16(data+8)+1-read16(data+4),h=read16(data+10)+1-read16(data+6);
        stride=read16(data+66);
        if (!w || !h || w>2048 || h>10240 || stride<w || stride>2048 || stride*h>2621440) return;
        const auto* pal=data+size-768;
        for (unsigned i=0;i<256;++i) {
            const auto* c=pal+i*3;
            neutral[i]=0x8000|((c[0]>>3)<<10)|((c[1]>>3)<<5)|(c[2]>>3);
            adjusted[i]=0x8000|((lut[c[0]]>>3)<<10)|((lut[c[1]]>>3)<<5)|(lut[c[2]]>>3);
        }
        pixels.resize(stride*h);
        auto* p=data+128;
        for (unsigned pos=0;pos<pixels.size();) {
            if (p>=pal-1) return;
            unsigned value=*p++,run=1;
            if (value>=192) {
                run=value&63;
                if (!run || p>=pal-1 || run>pixels.size()-pos) return;
                value=*p++;
            }
            if (run==1) pixels[pos]=uint8_t(value);
            else memset(pixels.data()+pos,value,run);
            pos+=run;
        }
        for (unsigned y=0;y<h;y+=256)
            for (unsigned x=0;x<w;x+=256)
                tile(out,x,y,(std::min)(256u,w-x),(std::min)(256u,h-y));

        // Station control strips have eight equally spaced animation frames.
        if (w<=256 && h>=256 && h<=2048 && h%8==0 &&
            (!strncmp(name,"FRNT_",5) || !strncmp(name,"AGT_",4) || !strncmp(name,"GAL",3) ||
             !strncmp(name,"BOR_",4) || !strncmp(name,"HUB_",4) || !strncmp(name,"QUAR_",5) ||
             !strncmp(name,"GDIS_",5) || !strncmp(name,"BDIS_",5)))
            for (unsigned i=0;i<8;++i) tile(out,0,i*(h/8),w,h/8);

        // Individual sprite cells are also uploaded independently of the sheet.
        struct Strip { const char* name; unsigned step,count; };
        static const Strip strips[]={
            {"GNAVBTN3",29,4},{"GNAVBTN5",29,4},{"GNAVBTN7",29,4},
            {"AGLDSPR7",60,4},{"GGLDSPR7",60,4},{"GLD_SPR7",60,4},
            {"GLD_SPR1",50,4},{"GLD_SPR2",22,4},{"GLD_SPR3",40,4},{"GLD_SPR4",66,4},
            {"SCR1_SPR",48,4},{"SCR2_SPR",48,2},{"SCR3_SPR",48,4},{"SCR4_SPR",32,4},
            {"SCR5_SPR",24,4},{"SCR6_SPR",24,2},{"BSC1_SPR",44,8},{"BSC2_SPR",42,8},
            {"SLT_SPR4",76,4},{"SLT_SPR5",76,4},{"LGT1_SPR",5,2},{"LGT2_SPR",3,2},
            {"LGT3_SPR",3,2},{"LGT4_SPR",3,2},{"LGT5_SPR",6,2},{"LGT6_SPR",3,2}
        };
        for (auto s:strips) if (!_stricmp(name,s.name) && w<=256 && s.step*s.count<=h)
            for (unsigned i=0;i<s.count;++i) tile(out,0,i*s.step,w,s.step);
    }
};

void scanPackage(FILE* file,unsigned start,unsigned size,const char* name) {
    bool effect=false;
    for (const char* package:combat_vfx::packages)
        if (!_stricmp(name,package)) { effect=true; break; }
    if (!effect) return;
    uint8_t field[28],rgb[768];
    auto read=[&](unsigned offset,uint8_t* dst,unsigned n) {
        return offset<=size && n<=size-offset && !fseek(file,start+offset,SEEK_SET) &&
               fread(dst,1,n,file)==n;
    };
    if (!read(60,field,4)) return;
    unsigned pos=read32(field);
    if (pos<64 || !read(pos,field,4)) return;
    const unsigned count=read32(field);
    if (count>1024) return;
    pos+=4;
    for (unsigned i=0;i<count;++i) {
        if (!read(pos,field,sizeof(field))) return;
        pos+=sizeof(field);
        const unsigned encoded=read32(field+24);
        if (encoded>size-pos) return;
        pos+=encoded;
        if (read16(field+12)) {
            if (!read(pos,rgb,sizeof(rgb))) return;
            indexPalette(palettes,rgb,curve,false);
            pos+=sizeof(rgb);
        }
    }
}

void scan(const char* path,bool eager) {
    FILE* file=fopen(path,"rb");
    if (!file) return;
    unsigned header[5];
    if (fread(header,1,20,file)!=20 || memcmp(header+1,"PFF3",4) ||
        header[2]>65536 || (header[3]!=32 && header[3]!=36) || header[4]>INT_MAX ||
        fseek(file,header[4],SEEK_SET)) { fclose(file); return; }
    std::vector<uint8_t> directory(header[2]*header[3]);
    const auto bytes=fread(directory.data(),1,directory.size(),file);
    if (bytes!=directory.size()) { fclose(file); return; }
    // Skip compressed index planes. Read only descriptors and palettes.
    for (unsigned i=0;i<header[2];++i) {
        const auto* entry=directory.data()+i*header[3];
        char name[17]={};
        memcpy(name,entry+16,16);
        const auto dot=strrchr(name,'.');
        if (!dot || read32(entry)) continue;
        const unsigned start=read32(entry+4),size=read32(entry+8);
        uint8_t trailer[769];
        if (start<20 || start>header[4] || size>header[4]-start || size<sizeof(trailer)) continue;
        if (!_stricmp(dot,".PAK")) {
            scanPackage(file,start,size,name);
            continue;
        }
        if (!_stricmp(dot,".PAL") && !fseek(file,start+size-sizeof(trailer),SEEK_SET) &&
            fread(trailer,1,sizeof(trailer),file)==sizeof(trailer) && trailer[0]==12) {
            indexPalette(palettes,trailer+1,curve);
            // These two runtime uploads blacken transparent index zero.
            // At neutral they yield 4921afa9 and b76be45c respectively.
            if (!_stricmp(name,"EXPLODE.PAL") || !_stricmp(name,"FIRE.PAL")) {
                memset(trailer+1,0,3);
                indexPalette(palettes,trailer+1,curve,false);
            }
        }
    }
    fclose(file);
    std::atomic<unsigned> next{0};
    auto worker=[&](Table& table,Index& index) {
        FILE* input=fopen(path,"rb");
        if (!input) return;
        Image image;
        if (!eager) image.index=&index;
        std::vector<uint8_t> buffer;
        for (;;) {
            unsigned i=next++;
            if (i>=header[2]) break;
            const auto* entry=directory.data()+i*header[3];
            char name[17]={};
            memcpy(name,entry+16,16);
            auto dot=strrchr(name,'.');
            if (!dot || _stricmp(dot,".PCX") || read32(entry)) continue;
            *dot=0;
            const unsigned start=read32(entry+4),size=read32(entry+8);
            if (start<20 || start>header[4] || size>header[4]-start || size<898 || size>4194304) continue;
            image.source.start=start;
            image.source.size=size;
            memcpy(image.source.name,name,17);
            buffer.resize(size);
            if (!fseek(input,start,SEEK_SET) && fread(buffer.data(),1,size,input)==size)
                image.decode(table,buffer.data(),size,name,curve);
        }
        fclose(input);
    };
    const unsigned count=(std::min)(16u,(std::max)(1u,std::thread::hardware_concurrency()));
    std::vector<Table> tables(count);
    std::vector<Index> indices(count);
    std::vector<std::thread> threads;
    threads.reserve(count);
    try {
        for (unsigned i=1;i<count;++i)
            threads.emplace_back(worker,std::ref(tables[i]),std::ref(indices[i]));
    } catch (const std::system_error&) {
        // Existing workers and the calling thread can finish the queue.
    }
    worker(tables[0],indices[0]);
    for (auto& t:threads) t.join();
    for (const auto& index:indices) candidates.insert(index.begin(),index.end());
    for (const auto& table:tables) for (auto& entry:table) {
        auto result=aliases.insert(entry);
        if (!result.second && result.first->second!=entry.second) result.first->second=0;
    }
}

int saved() {
    unsigned b=128;
    if (FILE* file=fopen("space.sav","rb")) {
        if (fseek(file,0xdc,SEEK_SET) || fread(&b,4,1,file)!=1 || b>255) b=128;
        fclose(file);
    }
    return b;
}

bool pinned() {
    auto base=GetModuleHandleW(nullptr);
    if (uintptr_t(base)!=0x400000) return false;
    const auto* dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    const auto* nt=reinterpret_cast<const IMAGE_NT_HEADERS*>(uintptr_t(base)+dos->e_lfanew);
    return nt->FileHeader.TimeDateStamp==0x63732172 && nt->OptionalHeader.SizeOfImage==0x2cb000;
}
const volatile unsigned*& slider() {
    static const volatile unsigned* address=pinned()
        ? reinterpret_cast<const volatile unsigned*>(0x5b2c9c) : nullptr;
    return address;
}

int live(const volatile unsigned* address) {
    __try {
        unsigned b=*address;
        return b<=255 ? int(b) : -1;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return -1; }
}
} // namespace

void load(uint8_t setting,const char* path,bool eager) {
    aliases.clear();
    palettes.clear();
    candidates.clear();
    loaded.clear();
    activeSetting=setting;
    if (setting/2!=64) {
        buildLut(setting,curve);
        scan(path,eager);
    }
    GlideMsg("Gamma alias: setting=%u aliases=%u\n",unsigned(setting),
             unsigned(eager ? aliases.size() : candidates.size()));
}

// Tag-only callers have no pixel samples, so populate every full hash.
void rebuild(uint8_t setting,const char* path) {
    load(setting,path,true);
}

void refresh() {
    const auto address=slider();
    int setting=address ? live(address) : -1;
    // The pinned build's settings block is zero-filled before save loading.
    // Once initialized, zero is an ordinary live slider value.
    static bool waiting=false;
    if (activeSetting<0) waiting=address && setting<=0;
    if (setting>0) waiting=false;
    if (setting<0 || waiting) {
        if (activeSetting>=0) return;
        setting=saved();
    }
    if (setting!=activeSetting) load(uint8_t(setting),"Tachyon.pff",false);
}

void resolve(const uint8_t* pixels,unsigned width,unsigned height) {
    if (candidates.empty()) return;
    const auto key=sample(width,height,[&](unsigned x,unsigned y) {
        return read16(pixels+2*(y*width+x));
    });
    const auto range=candidates.equal_range(key);
    for (auto it=range.first;it!=range.second;++it) {
        const auto& src=it->second;
        if (loaded.count(src.start)) continue;
        std::vector<uint8_t> data(src.size);
        FILE* input=fopen("Tachyon.pff","rb");
        if (!input) return;
        const bool ok=!fseek(input,src.start,SEEK_SET) && fread(data.data(),1,src.size,input)==src.size;
        fclose(input);
        if (ok) {
            Image image;
            image.decode(aliases,data.data(),src.size,src.name,curve);
            loaded.insert(src.start);
        }
    }
}

uint64_t canonicalize(uint64_t tag,unsigned width,unsigned height) {
    const auto it=aliases.find({tag,width,height});
    return it!=aliases.end() && it->second ? it->second : tag;
}
} // namespace gamma_alias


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
struct Record { Key key; uint64_t raw; unsigned palette; };
unsigned currentPalette=0;
std::map<unsigned, Record> identifiers;
uint64_t currentRaw=0;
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
    // A clipped lower row of a 640x480 sheet may omit the 32 padding rows.
    const bool clipped=format==11 && !palette && height==256 && (width==128 || width==256)
                       && available==width*224*2;
    if (bytes > available && !clipped) return;
    // FNV-1a over the largest level only, independent of cache address and draw order.
    uint64_t tag = 14695981039346656037ULL;
    for (unsigned p = 0; p < (clipped ? available : bytes); ++p) {
        tag ^= pixels[p];
        tag *= 1099511628211ULL;
    }
    Key key{tag,palette,width,height,format};
    if ((format==5 || format==14) && palette) {
        gamma_alias::refresh();
        const auto it=gamma_alias::palettes.find(palette);
        if (it!=gamma_alias::palettes.end() && it->second) key.palette=it->second;
        // Legacy world tables include MOVROIDH as a whole asteroid. Leave
        // this unique dust card unregistered even with an older table.
        if (width==16 && height==16 && tag==0xf0be4a3cd3269d51ULL) return;
    }
    if (format==11 && !palette) {
        gamma_alias::refresh();
        gamma_alias::resolve(pixels,width,height);
        key.tag=gamma_alias::canonicalize(tag,width,height);
        if (clipped && key.tag==tag) {
            for (unsigned p=available;p<bytes;++p) key.tag*=1099511628211ULL;
        }
    }
    identifiers.emplace(texture,Record{key,tag,palette});
}

// Retire identifiers with TexDB records. GL names need not be recycled,
// so counting historical uploads against the live limit loses later art.
void forget(unsigned texture) { identifiers.erase(texture); }

void select(unsigned texture) {
    if (!enabled() && !plates::requested() && !presentation::active.wide) return;
    const auto it = identifiers.find(texture);
    current = it == identifiers.end() ? Key{} : it->second.key;
    currentPalette = it == identifiers.end() ? 0 : it->second.palette;
    currentRaw = it == identifiers.end() ? 0 : it->second.raw;
    // Cached pixels retain the identity established at upload across slider changes.
    if (current.format==5 || current.format==14 || (current.format==11 && !current.palette)) gamma_alias::refresh();
}

void batch(const TVertexStruct* triangles, const TColorStruct* colors, const TTextureStruct* uv,
           long count, bool textured, int depthMode,
           bool depthWrite, bool blended) {
    // Observe the original batch before survey, art and replacement gates.
    if (textured && presentation::wideView() && triangles && count>=2)
        rooms::observe(current,triangles,colors,count);
    if (!collecting || !triangles || count < 1) return;
    Key key = textured ? current : Key{};
    if (textured) key.tag=currentRaw;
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
PaletteIdentity selectedPalette() { return {currentPalette,current.palette}; }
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
    gamma_alias::activeSetting=-1;
    currentPalette=0;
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
