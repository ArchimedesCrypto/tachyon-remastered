// SPDX-License-Identifier: LGPL-2.1-or-later
#include "engine_render.h"
#include "gate_rig.h"
#include "layout.h"
#include "drive.h"
#include "target_mfd_bridge.h"
#include "engine_catalog.h"
#include <algorithm>
#include <bcrypt.h>
#include <cstdio>
#include <cerrno>
#include <cstdlib>
#include <memory>

void RenderDrawTriangles();

namespace engine_bridge {
namespace {
using Word = unsigned;
static_assert(sizeof(void*)==4,"x86 only");
constexpr char pin[]="59f7a2a1fc362ee3ced8b7bacf9be7219fe6d39ca681f9b86d8ed994a12f14eb";
constexpr char steamPin[]="3bc4764c43adbebf29c9fe8cbfeb3557ffcfa98a900804a51fe5ff9f20e57170";
constexpr Word unwrappedLength=1454080;
constexpr Word steamLength=1806336;
struct CodeSpan { Word address, size; const char* digest; };
constexpr CodeSpan codeSpans[]={
    {0x00401000,0x0c756b,"076b6c19b6d3e6817bfe7639d15fac725cce209219ab59b83f47b27d6948b935"},
    {0x004c9000,0x0198ee,"69781680094d44617dd2fbc4137b5b28388d6224250ca01c561b15dc42539ef5"},
    {0x004e3000,0x04af03,"584535c31551985c7aefe63ec981ae2181fd9861461d25abad342d64f8913752"},
};
enum Event { Dispatch, Scene, Single, Model, Alternate, Basis, Multipart, Queue, Flush, MfdEnter, JobEnter, JobReturn, FogEnter, Leave, MfdLeave, FogLeave };
struct Site {
    Word address, length;
    const char* digest;
    BYTE saved[10];
};
Site sites[]={
    {0x45851e,9,"052e13a0ebfb97764f9d7a5ad3dc39b828a501a78e6da76a67e91b35008b1522"},
    {0x458600,9,"b02eb9efdfb2467f9640762def793a3b1bec767363662d0beb1449b7d748774f"},
    {0x40f270,5,"8be519dbac871349325654b864184c137617e27d87318d388ba6e194f06561a5"},
    {0x4b19f0,7,"9ef3c5aa6caa11e19aa3b43dc0276672f7d2e5465b2937b514d3ad8f9456c0fe"},
    {0x4b1ab0,7,"9ef3c5aa6caa11e19aa3b43dc0276672f7d2e5465b2937b514d3ad8f9456c0fe"},
    {0x4b4f92,5,"cd79280d6ec46274bf16afd25e4925e2198a8423458947fdf734d1cba8807b41"},
    {0x4b500c,6,"396182761064df33e4aaea2d92a92bb4b1f767eb4a928b0403a97c1b0ef16907"},
    {0x4b4f26,5,"03be7d8fbf4064517e8928aafadfa8f1155f2690789162e5fd95190ea4723659"},
    {0x4babf0,6,"f7e1ddc44f06446b342c0024edaa6a08964fca5ce4a8ed7e484f888c0ff81aa0"},
    // HUD call to 42AC10. Wrap the call so all early returns leave the scope.
    {0x42c74c,5,"b87474d60677f81d06a385c35ba35e9cef5aa39a1b021c2489ace835170169a1"},
    {0x46ded0,5,"bec173e0e4d745a0dd546e85db22475d6b995ce4f8fefecd98ff41b826f63788"},
    {0x46dff7,8,"d110603ec5fc12c86fc22155c218fee502ab1dcd6940d90efe1ac69d132e6a99"},
    // Wrap 425000, including its tail jump to 4B9250.
    {0x458574,5,"49502947d95475b1ba46d7ad34f814d5a390e231f58fb29cd664c2e865336144"}
};

bool hashHex(const void* data,Word size,char hex[65]) {
    BCRYPT_ALG_HANDLE alg=nullptr;
    BYTE hash[32];
    if (BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0) return false;
    auto status=BCryptHash(alg,nullptr,0,(PUCHAR)data,size,hash,sizeof hash);
    BCryptCloseAlgorithmProvider(alg,0);
    if (status<0) return false;
    for (int j=0;j<32;j++) sprintf_s(hex+2*j,65-2*j,"%02x",hash[j]);
    return true;
}

bool matches(const void* data,Word size,const char* expected) {
    char hex[65];
    return hashHex(data,size,hex) && !strcmp(hex,expected);
}

using File=std::unique_ptr<FILE,decltype(&fclose)>;
bool env(const char*,const char*);
bool compatible(Word base,const BYTE* data,Word length,const char* digest) {
    return base==0x400000 && !env("TACHYON_ENGINE_BRIDGE","0") && matches(data,length,digest);
}

bool matchesCodeSpans(const CodeSpan* spans,size_t count) {
    std::vector<BYTE> buf;
    for (size_t j=0;j<count;++j) {
        buf.resize(spans[j].size);
        SIZE_T n=0;
        if (!ReadProcessMemory(GetCurrentProcess(),(const void*)spans[j].address,buf.data(),spans[j].size,&n) ||
            n!=spans[j].size || !matches(buf.data(),spans[j].size,spans[j].digest))
            return false;
    }
    return true;
}

const char* verifyHost(Word* outBase=nullptr,Word* outLength=nullptr,char outHash[65]=nullptr) {
    if (outBase) *outBase=0;
    if (outLength) *outLength=0;
    if (outHash) outHash[0]=0;
    if (env("TACHYON_ENGINE_BRIDGE","0")) return nullptr;
    const Word base=Word(GetModuleHandleW(nullptr));
    if (outBase) *outBase=base;
    if (base!=0x400000) return nullptr;
    // The host reserves only 64 KiB for the entire thread stack.
    static wchar_t path[32768];
    DWORD n=GetModuleFileNameW(nullptr,path,_countof(path));
    if (n && n<_countof(path)) {
        File f(_wfopen(path,L"rb"),fclose);
        if (f) {
            constexpr Word maxLength=(unwrappedLength>steamLength ? unwrappedLength : steamLength);
            std::vector<BYTE> data(maxLength+1);
            const size_t read=fread(data.data(),1,data.size(),f.get());
            if (outLength) *outLength=Word(read);
            if (outHash && read<=maxLength) hashHex(data.data(),Word(read),outHash);
            if (read==unwrappedLength && compatible(base,data.data(),unwrappedLength,pin))
                return "disk-unwrapped";
            if (read==steamLength && compatible(base,data.data(),steamLength,steamPin))
                return "disk-steamstub";
        }
    }
    if (matchesCodeSpans(codeSpans,_countof(codeSpans))) return "memory-code";
    return nullptr;
}

bool verified() {
    return verifyHost()!=nullptr;
}

Resolver resolver=nullptr;
namespace catalog=engine_catalog;
struct Slot {
    const char* path;
    uint64_t used;
    bool pinned,mfdPinned;
    uint64_t bytes;
    Resident mesh;
};
Slot cache[32]{},miniatures[8]{};
static_assert(_countof(cache)==_countof(claims().paths),"claim capacity");
uint64_t tick=0;
struct Totals { Word singles,assemblies,shipyard,hangar,hangarRooms,jobs,suppressed,fallback,hulls,emitters,boost,npcPreserved,buoyPreserved,culledOffscreen,subsystems,cloudBatches; };
Totals totals{};
struct NpcTotals { Word eligible,authoritative,retailFallback,emitters,boost,capitalRoots; };
NpcTotals npcTotals{};
enum class DriveOwner { None, Authoritative, RetailFallback };

DriveOwner ownDrive(Propulsion& p,bool npc,bool capital=false) {
    p.valid=p.valid && drive::authoritativeReady();
    if (npc) {
        ++npcTotals.eligible;
        if (p.valid) ++npcTotals.authoritative;
        else ++npcTotals.retailFallback;
        if (capital) ++npcTotals.capitalRoots;
    }
    return p.valid ? DriveOwner::Authoritative : DriveOwner::RetailFallback;
}
struct Fallbacks {
    Word cbReject,partInvalid,noAssembly,dockProtected,loadFail,admitFail;
} reasons{};
bool reject(Word& reason) { ++reason; return false; }
Word swaps=0;

float lodScale() {
    static const float scale=[] {
        char buf[48];
        const DWORD n=GetEnvironmentVariableA("TACHYON_LOD_SCALE",buf,sizeof buf);
        if (!n || n>=sizeof buf) return 1.f;
        char* end=nullptr;
        const float value=std::strtof(buf,&end);
        if (*end || !std::isfinite(value)) return 1.f;
        return (std::max)(.5f,(std::min)(3.f,value));
    }();
    return scale;
}

// Bounded, allocation-free history. Reject stale identities after a missed
// frame, and compare both pointers even when their bucket hashes collide.
struct LodEntry { Word object,model,frame; int level; };
LodEntry lodHistory[512][4]{};
int worldLod(const Instance& i,float pixels,float limit) {
    const Word hash=(i.objectPtr*2654435761u) ^ (i.modelPtr*2246822519u);
    auto& bucket=lodHistory[hash>>23];
    auto* slot=&bucket[0];
    for (auto& e:bucket) {
        if (e.object==i.objectPtr && e.model==i.modelPtr) {
            if (swaps-e.frame<=1) limit*=e.level ? 1.12f : .88f;
            slot=&e;
            break;
        }
        if (!e.object || (slot->object && swaps-e.frame>swaps-slot->frame)) slot=&e;
    }
    *slot={i.objectPtr,i.modelPtr,swaps,int(pixels<limit)};
    return slot->level;
}

bool tracing=false;

target_mfd::Scope mfd{};
Instance miniatureInstance{};
std::vector<uint8_t> staging;
constexpr uint64_t gpuBudget=1024ull*1024*1024;

LONGLONG timestamp() {
    LARGE_INTEGER now{};
    QueryPerformanceCounter(&now);
    return now.QuadPart;
}
double milliseconds(LONGLONG ticks) {
    static const double scale=[] {
        LARGE_INTEGER rate{};
        QueryPerformanceFrequency(&rate);
        return 1000./double(rate.QuadPart);
    }();
    return double(ticks)*scale;
}

// Include failed admissions in the high-water mark and stage totals.
struct LoadTimer {
    LONGLONG start=timestamp(),last=start;
    double* stage=&cadence::performance().readMs;
    void next(double* dest) {
        const auto now=timestamp();
        *stage+=milliseconds(now-last);
        last=now;
        stage=dest;
    }
    ~LoadTimer() {
        next(nullptr);
        auto& peak=cadence::performance().maxLoadMs;
        peak=(std::max)(peak,milliseconds(last-start));
    }
};

void evict(Slot& slot,bool miniature) {
    auto& stats=cadence::performance();
    if (miniature) ++stats.mfdEvictions;
    else {
        ++stats.evictions;
        --stats.residentCount;
        stats.residentGpuBytes-=slot.bytes;
    }
    slot.mesh.release();
    slot.path=nullptr;
    slot.used=slot.bytes=0;
}

struct LoadFailure {
    char path[128];
    const char* stage;
    bool miniature,recovered;
};
LoadFailure failures[64]{};
unsigned failureCount=0,unrecovered=0;

Slot* failedLoad(const char* path,const char* source,bool miniature,const char* stage,
                 int code=0,GLenum error=0,long size=0) {
    for (unsigned j=0;j<failureCount;++j) {
        const auto& f=failures[j];
        if (f.miniature==miniature && !strcmp(f.path,path) && !strcmp(f.stage,stage)) return nullptr;
    }
    if (failureCount==_countof(failures)) return nullptr;
    auto& f=failures[failureCount++];
    ++unrecovered;
    strncpy_s(f.path,path,_TRUNCATE);
    f.stage=stage;
    f.miniature=miniature;
    File log(fopen("OpenGLid.log","a"),fclose);
    if (log) fprintf(log.get(),"Bridge load failure: frame=%u pak/ocf=%s packFile=%s cache=%s stage=%s errno=%d glError=0x%x size=%ld context=%p\n",
        swaps,source,path,miniature ? "mfd" : "main",stage,code,error,size,wglGetCurrentContext());
    return nullptr;
}

Slot* loaded(Slot* slot,const char* source,bool miniature) {
    if (!unrecovered) return slot;
    for (unsigned j=0;j<failureCount;++j) {
        auto& f=failures[j];
        if (f.recovered || f.miniature!=miniature || strcmp(f.path,slot->path)) continue;
        f.recovered=true;
        --unrecovered;
        File log(fopen("OpenGLid.log","a"),fclose);
        if (log) fprintf(log.get(),"Bridge retry success: frame=%u pak/ocf=%s packFile=%s cache=%s stage=%s\n",
            swaps,source,slot->path,miniature ? "mfd" : "main",f.stage);
    }
    return slot;
}

Slot* load(const char* path,bool miniature=false,uint64_t budget=gpuBudget,const char* source="-") {
    auto& stats=cadence::performance();
    if (miniature) for (auto& slot:cache) {
        if (slot.path && !strcmp(slot.path,path)) {
            ++stats.mfdSharedHits;
            slot.used=++tick;
            return loaded(&slot,source,miniature);
        }
    }
    Slot* victim=nullptr;
    Slot* pool=miniature ? miniatures : cache;
    for (unsigned j=0;j<(miniature ? _countof(miniatures) : _countof(cache));++j) {
        auto& slot=pool[j];
        if (slot.path && !strcmp(slot.path,path)) {
            ++(miniature ? stats.mfdHits : stats.hits);
            slot.used=++tick;
            return loaded(&slot,source,miniature);
        }
        if (!slot.pinned && !slot.mfdPinned && (!victim || slot.used<victim->used)) victim=&slot;
    }
    ++(miniature ? stats.mfdMisses : stats.misses);
    if (!victim) {
        if (!miniature) ++stats.pinnedExhausted;
        return failedLoad(path,source,miniature,"pinned");
    }
    LoadTimer timer;
    shape::Model model{};
    size_t size;
    {
        File f(fopen(path,"rb"),fclose);
        if (!f) return failedLoad(path,source,miniature,"open",errno);
        if (fseek(f.get(),0,SEEK_END)) return failedLoad(path,source,miniature,"size",errno);
        long n=ftell(f.get());
        if (n<=0 || n>long(shape::limit+sizeof(shape::Header)))
            return failedLoad(path,source,miniature,"size",n<0 ? errno : 0,0,n);
        if (fseek(f.get(),0,SEEK_SET)) return failedLoad(path,source,miniature,"read",errno);
        size=size_t(n);
        if (staging.size()<size) staging.resize(size);
        if (fread(staging.data(),1,size,f.get())!=size)
            return failedLoad(path,source,miniature,"read",errno,0,n);
    }
    timer.next(&stats.parseMs);
    bool badCrc=false;
    if (!shape::parse(staging.data(),size,model,[&](const uint8_t* data,size_t n) {
        timer.next(&stats.crcMs);
        const auto crc=transport::checksum(data,n);
        shape::Header header;
        memcpy(&header,staging.data(),sizeof header);
        badCrc=crc!=header.checksum;
        timer.next(&stats.parseMs);
        return crc;
    })) return failedLoad(path,source,miniature,badCrc ? "crc" : "parse",0,0,long(size));
    timer.next(&stats.uploadMs);
    const auto bytes=shape::gpuBytes(model);
    if (victim->path) evict(*victim,miniature);
    // The main cache budget is soft: queued draws always take precedence.
    while (!miniature && stats.residentGpuBytes+bytes>budget) {
        Slot* oldest=nullptr;
        for (auto& slot:cache)
            if (slot.path && !slot.pinned && !slot.mfdPinned &&
                (!oldest || slot.used<oldest->used)) oldest=&slot;
        if (!oldest) break;
        evict(*oldest,false);
    }
    GLenum error=0;
    if (!victim->mesh.upload(model,&error,path))
        return failedLoad(path,source,miniature,"upload",0,error,long(size));
    victim->path=path;
    victim->used=++tick;
    victim->bytes=bytes;
    if (!miniature) {
        ++stats.residentCount;
        stats.residentGpuBytes+=bytes;
    }
    return loaded(victim,source,miniature);
}

void unpinMfd() {
    for (auto& slot:cache) slot.mfdPinned=false;
    for (auto& slot:miniatures) slot.mfdPinned=false;
}

bool single(const catalog::Entry& e,Asset& result,bool miniature=false) {
    auto slot=load(e.packFile,miniature,gpuBudget,e.pak);
    if (!slot) return false;
    result={};
    result.mesh=&slot->mesh;
    result.study=e.study;
    for (int j=0;j<9;++j) result.axes[j]=e.basis[3*(j%3)+j/3];
    memcpy(result.offset,e.offset,sizeof result.offset);
    return true;
}

enum RenderContext { Unknown,MainWorld,SingleObject,DirectModel,Shipyard,Assembly,TargetMfd,HangarRoom,JobPreview };
using Context=RenderContext;
struct Capture {
    Context context;
    Word object,category,descriptor;
    char name[32];
    Instance instance;
    bool ready,decided,accepted,termite,jetModule;
    DriveOwner owner;
    bool resolved,attempted;
    gate_rig::GatePose gatePose;
    Word backgroundPtr;
    float rotation[6];
    bool hasCamera;
};
Capture current{};
Word jobGeneration=0;
GLint jobClip[4];
Instance pending[512];
Context contexts[512];
struct PartClaim { Word root,index; };
PartClaim children[_countof(pending)]{};
gate_rig::GatePose pendingGates[512];
Word count=0,drawn=0,generation=0,owner=0,traceBudget=0;
bool world=false,claimed=false;
HGLRC context=nullptr;

// Verified 19321 Model call only. The companion and the five Alternate
// calls share this camera but have independent retail descriptors.
constexpr Word roomDescriptor=0x56e340;
constexpr Word yardFirst=0x587b7c,yardStride=0x1b4;
// Keep only changes in outcome. A rotating camera changes the matrix every
// frame and must never consume the budget before the other slots appear.
struct YardEvent {
    Word slot,draws;
    char name[32];
    bool ready,matched,accepted;
    int loaded; // -1 when model resolution was never attempted
    float det;
};
YardEvent yardSeen[40]{}, yardPending[5]{};
Word yardCount=0,yardMask=0;

void recordYard(const Capture& c) {
    if (yardCount==_countof(yardSeen)) return;
    const Word slot=(c.descriptor-yardFirst)/yardStride;
    if (slot>=5) return;
    auto& e=yardPending[slot];
    e={};
    e.slot=slot;
    memcpy(e.name,c.name,sizeof e.name-1);
    e.ready=c.ready;
    e.matched=catalog::find(e.name)!=nullptr;
    e.loaded=c.attempted ? int(c.resolved) : -1;
    e.det=determinant(c.instance.mat);
    e.accepted=c.accepted;
    yardMask|=1u<<slot;
}

void flushYard(Word first) {
    if (!yardMask) return;
    for (Word slot=0;slot<5;++slot) {
        auto& e=yardPending[slot];
        if (!(yardMask&(1u<<slot)) || yardCount==_countof(yardSeen)) continue;
        for (Word i=first;i<drawn;++i)
            if (contexts[i]==Shipyard && pending[i].objectPtr==yardFirst+e.slot*yardStride-0x118)
                ++e.draws;
        Word j=0;
        for (;j<yardCount;++j) {
            const auto& old=yardSeen[j];
            if (old.slot==e.slot && !strcmp(old.name,e.name) && old.ready==e.ready &&
                old.matched==e.matched && old.loaded==e.loaded && old.accepted==e.accepted &&
                old.draws==e.draws) break;
        }
        if (j<yardCount) continue;
        yardSeen[yardCount++]=e;
        File f(fopen("OpenGLid.log","a"),fclose);
        if (f) fprintf(f.get(),"Shipyard: slot=%u pak=%.31s ready=%d catalog=%d load=%d det=%g admit=%d onFlush=%u\n",
            e.slot,e.name,e.ready,e.matched,e.loaded,e.det,e.accepted,e.draws);
    }
    yardMask=0;
}

bool admit(const Instance& i,Context kind,const gate_rig::GatePose& gate={}) {
    for (Word j=0;j<count;j++) {
        const auto& p=pending[j];
        if (kind!=Assembly && contexts[j]==kind && p.viewGen==i.viewGen && p.objectPtr==i.objectPtr) return p.modelPtr==i.modelPtr;
    }
    if (count==_countof(pending) || !valid(i)) return false;
    contexts[count]=kind;
    pendingGates[count]=gate;
    children[count]={};
    pending[count++]=i;
    for (auto& slot:cache) if (&slot.mesh==i.asset.mesh) {
        if (!slot.pinned) claims().paths[claims().count++]=slot.path;
        slot.pinned=true;
    }
    if (kind==HangarRoom) {
        ++totals.hangarRooms;
        presentation::roomSubmitted()=true;
    }
    else if (kind==Shipyard) ++totals.shipyard;
    else if (kind==SingleObject) ++totals.hangar;
    else if (kind==MainWorld) ++totals.singles;
    else ++totals.assemblies;
    claimed=true;
    return true;
}

template<class T> T read(Word addr) { return *reinterpret_cast<const T*>(addr); }

// 19321: 4B1940 stores the inverse camera sine/cosine pairs at 666AC8.
// 52D9CD interpolates a 512-step sine table. Keep all scratch local so
// even a culled root cannot disturb the queued child's transform.
float sine(Word angle) {
    Word addr=0x52cbe4+4*((angle>>16)&511);
    double a=read<float>(addr);
    return float(a+(read<float>(addr+4)-a)*double(angle&65535)/65536);
}
struct Vector { double x,y,z; };
void camera(Vector v,const float* r,float* out) {
    // 4B2410: yaw, pitch, roll, with two single-precision temporaries.
    float z=float(v.z*r[1]-v.x*r[0]), x=float(v.x*r[1]+v.z*r[0]);
    double y=z*double(r[2])+v.y*r[3];
    out[0]=float(std::nearbyint(x*double(r[5])-y*r[4])/65536);
    out[1]=float(std::nearbyint(x*double(r[4])+y*r[5])/65536);
    out[2]=float(std::nearbyint(z*double(r[3])-v.y*r[2])/65536);
}
void rootPose(Word obj,Instance& i) {
    Word d=obj+0x18, flags=read<Word>(d);
    float cam[6], rot[6];
    memcpy(cam,(void*)0x666ac8,sizeof cam);
    auto delta=[&](Word k) { return double(int(read<Word>(obj+0x34+k)-read<Word>(0x666ab0+k))); };
    camera({delta(0),delta(4),delta(8)},cam,i.pos);
    for (int k=0;k<3;++k) {
        Word a=read<Word>(obj+0x4c+4*k);
        rot[2*k]=sine(a);
        rot[2*k+1]=sine(a+(128<<16));
    }
    // 4B3D30 scales each basis vector, applies 4B24D0 in reverse
    // axis order, then sends each fixed-point column through 4B2410.
    for (int k=0;k<3;++k) {
        double scale=flags&16 ? read<int>(d+4+(flags&512 ? 4*k : 0)) : 65536;
        float* column=i.mat+3*k;
        if (flags&4) {
            column[0]=column[1]=column[2]=0;
            column[k]=float(scale/65536);
            continue;
        }
        double x=k==0 ? scale : 0,y=k==1 ? scale : 0,z=k==2 ? scale : 0;
        float u=float(x*rot[5]-y*rot[4]), v=float(y*rot[5]+x*rot[4]);
        double w=z*rot[3]-v*double(rot[2]);
        Vector axis={std::nearbyint(u*double(rot[1])+w*rot[0]),
                     std::nearbyint(v*double(rot[3])+z*rot[2]),
                     std::nearbyint(w*rot[1]-u*double(rot[0]))};
        if (flags&256) {
            column[0]=float(axis.x/65536);
            column[1]=float(axis.y/65536);
            column[2]=float(axis.z/65536);
        } else camera(axis,cam,column);
    }
}

struct Module {
    Word root,definition,model;
    const catalog::Assembly* study;
    bool direct,scaled;
};
// Only memoize the catalog search. Validate the live object, part, root and
// model on every invocation, including negative hits and recycled pointers.
struct AssemblyLookup {
    Word definition,ocf,array,parts;
    char name[32];
    const catalog::Assembly* study;
};
AssemblyLookup lookups[128]{};
const catalog::Assembly* lookupAssembly(Word def,Word ocf,Word array,Word n) {
    auto& row=lookups[((def>>4)^(ocf>>7))%_countof(lookups)];
    const char* name=reinterpret_cast<const char*>(ocf+0x14);
    if (row.definition==def && row.ocf==ocf && row.array==array && row.parts==n &&
        !strncmp(row.name,name,sizeof row.name)) return row.study;
    const catalog::Assembly* match=nullptr;
    for (const auto& a:catalog::assemblies)
        if (Word(a.count)==n && !_strnicmp(name,a.ocf,strlen(a.ocf)+1)) { match=&a; break; }
    const size_t length=strnlen(name,sizeof row.name);
    if (length<sizeof row.name) {
        AssemblyLookup next{def,ocf,array,n,{},match};
        memcpy(next.name,name,length+1);
        row=next;
    }
    return match;
}
bool resolveModule(const Capture& c,Module& m) {
    __try {
        Word cb=read<Word>(c.object+0x70);
        bool station=cb==0x40acb0 || cb==0x40ac80;
        if (!station && cb!=0x411d80 && cb!=0x411dc0 && cb!=0x411e00 &&
            cb!=0x412a30 && cb!=0x411e30) return reject(reasons.cbReject);
        Word obj=c.descriptor-0x18;
        if (obj!=c.object && cb!=0x411e30) return reject(reasons.partInvalid);
        Word def=read<Word>(obj+0x8c);
        if (!def) return reject(reasons.partInvalid);
        Word ocf=read<Word>(def+(station ? 0x94 : 0x154));
        if (!ocf) return reject(reasons.partInvalid);
        Word n=read<Word>(ocf), array=read<Word>(ocf+4);
        Word partOffset=station ? 0xd4 : 0xe0, link=station ? 0xdc : 0xd4;
        Word part=read<Word>(obj+partOffset), index=(part-array)/0x80;
        if (!array || part<array || (part-array)%0x80 || index>=n ||
            read<Word>(part+0x44)!=index || read<Word>(part)!=c.instance.modelPtr) return reject(reasons.partInvalid);
        Word root=read<Word>(obj+link);
        if (!root) root=obj;
        if ((root==obj)!=(index==0) || read<Word>(root+0x8c)!=def ||
            read<Word>(root+partOffset)!=array || !read<Word>(array) ||
            (obj!=c.object && root!=c.object)) return reject(reasons.partInvalid);
        if (const auto* a=lookupAssembly(def,ocf,array,n)) {
            m={root,def,read<Word>(array),a,obj==root,(read<Word>(root+0x18)&16)!=0};
            return true;
        }
    } __except(EXCEPTION_EXECUTE_HANDLER) { return reject(reasons.partInvalid); }
    return reject(reasons.noAssembly);
}
bool derive(Word root,Instance& i) {
    __try {
        rootPose(root,i);
        if (i.sector.enabled) {
            const Word desc=root+0x18;
            const int target=(read<Word>(desc)&0x40) ? read<int>(desc+0x10) : i.sector.ambientLevel;
            if (unsigned(target)>256) return false;
            i.sector.bias=(std::max)(-255,target-i.sector.ambientLevel);
        }
        return true;
    }
    __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}

struct AssemblyTrack { Module module; Word viewGen,slot; bool accepted; DriveOwner owner; };
AssemblyTrack tracks[512]{};
Word tracked=0;
// 412B07..412B1F copies part+0xC into descriptor+4 with flag 0x10.
// 4B3D30 incorporates it in each column. SHP1 already spans the scaled OCF.
void assemblyScale(Instance& i,const Module& m) {
    if (!m.scaled || m.study->rootScale==1) return;
    for (float& v:i.mat) v/=m.study->rootScale;
}

Asset assemblyAsset(const catalog::Assembly& a,const Resident* mesh) {
    auto v=a.scale;
    Asset asset={0,{v[0],0,0,0,v[1],0,0,0,v[2]},{},mesh};
    memcpy(asset.offset,a.offset,sizeof asset.offset);
    asset.study=a.study;
    return asset;
}

// Persist only corridor occupancy across views. The per-view tracks below
// freeze the first decision even when a culled root appears after its children.
struct Occupancy { Word root,definition; const catalog::Assembly* study; };
Occupancy occupied[512]{};
// Distances in unscaled station coordinates from each catalog bay mouth.
// The camera follows the runway and can pan well off its centerline.
struct Envelope { const char* study; double axial,radial; };
constexpr Envelope envelopes[]={
    {"sol_starbase",600,256},       // Includes the 95-unit lateral taxi.
    {"alpha_starbase",512,320},
    {"frontier_starbase",864,320},  // 720-unit approach.
    {"galspan_station",480,288},    // 319.7-unit departure.
    {"bora_station",512,320},
    {"liberty_starbase",512,320},
    {"hellas_starbase",480,288},
    {"mystery_starbase",640,576},   // 418.7-unit lateral approach.
    {"mira_vista_shipyard",512,320},
    {"ganymede_station",640,384},
    {"atlantic_casino",640,384},
};
// Collect through the last flush, including views where retail never
// dispatched the player. Do not query GL or read game globals when disabled.
struct PlayerView {
    Word player=0,dispatch=0,category=0,accepted=0,suppressed=0,fallback=0,root=0;
    const char* station="-";
    bool dockProtected=false;
    float eye[3]{},distance=1e30f;
    char pak[32]{};
    Instance pose{};
    DrawTrace draw{};
};
PlayerView playerView;
Word cutsceneBudget=0;
void finishView() {
    auto& v=playerView;
    if (!v.player) { v={}; return; }
    --cutsceneBudget;
    const auto& i=v.pose;
    const auto& d=v.draw;
    File log(fopen("OpenGLid.log","a"),fclose);
    if (log) fprintf(log.get(),"Cutscene: frame=%u view=%u player=%08x pak=%.31s dispatch=%u category=%u "
        "accepted=%u suppressed=%u fallback=%u culled=%d cornersLRBTNF=%02x,%02x,%02x,%02x,%02x,%02x "
        "camera=%g,%g,%g pos=%g,%g,%g near=%g far=%g focal=%g lod=%d triangles=%u "
        "station=%s root=%08x dockProtected=%d\n",
        swaps,generation,v.player,v.pak,v.dispatch,v.category,v.accepted,v.suppressed,v.fallback,
        d.level==-1,d.left,d.right,d.bottom,d.top,d.nearMask,d.farMask,
        v.eye[0],v.eye[1],v.eye[2],i.pos[0],i.pos[1],i.pos[2],i.nearZ,i.farZ,i.focal,
        d.level,d.triangles,v.station,v.root,v.dockProtected);
    v={};
}
// A cockpit looking away from the base may dispatch no station parts.
// 4682B8 passes background+DC and its PCX name at +124 to 424EE0.
bool cloudBackground() {
    __try {
        const Word background=read<Word>(0x5b9084);
        if (!background || !read<Word>(background+0xdc)) return false;
        return read<Word>(0x564ae4) && read<Word>(0x5b8f48);
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
void beginView() {
    auto& v=playerView;
    v.player=read<Word>(0x5b3300);
    if (!v.player) return;
    if (auto pak=playerShipPak()) strncpy_s(v.pak,pak,_TRUNCATE);
    for (Word j=0;j<3;++j) v.eye[j]=float(read<int>(0x666ab0+j*4))/65536;
    v.pose.nearZ=float(read<int>(0x666ae4))/65536;
    v.pose.farZ=float(read<int>(0x666ae8))/65536;
    v.pose.focal=float(read<int>(0x6b0834));
}

// Until init has verified the host, retain the conservative corridor policy.
bool forceDockProtect=true;
void configureDocks() {
    forceDockProtect=env("TACHYON_FORCE_DOCK_PROTECT","1") || env("TACHYON_CERTIFIED_DOCK_4K","0");
}
bool useDockGuard(const catalog::Assembly& station) {
    return station.dockCount && (forceDockProtect || !catalog::certifiedDock(station));
}
bool protectedDock(const Module& m,const Instance& i) {
    const auto& a=*m.study;
    if (!a.dockCount) return false;
    using registration::Vec;
    auto column=[&](int k) { return Vec{i.mat[k],i.mat[k+1],i.mat[k+2]}; };
    auto dot=[](Vec u,Vec v) { return u.x*v.x+u.y*v.y+u.z*v.z; };
    Vec x=column(0),y=column(3),z=column(6),p={-i.pos[0],-i.pos[1],-i.pos[2]};
    double det=dot(x,y.cross(z));
    if (!(std::abs(det)>1e-12)) return true;
    Vec eye=Vec{dot(p,y.cross(z)),dot(p,z.cross(x)),dot(p,x.cross(y))}*(1/det);
    Occupancy *prior=nullptr,*empty=nullptr;
    for (auto& o:occupied) {
        if (!o.root) empty=&o;
        if (o.root==m.root && o.definition==m.definition && o.study==m.study) prior=&o;
    }
    const Envelope* path=nullptr;
    for (const auto& e:envelopes) if (!strcmp(e.study,a.study)) { path=&e; break; }
    if (!path) return true;
    // Lock retail across views until outside every bay and transfer corridor.
    const double depth=path->axial+(prior ? 160 : 0), radius=path->radial+(prior ? 128 : 0);
    const bool transfer=!strcmp(a.study,"ganymede_station") || !strcmp(a.study,"atlantic_casino");
    for (int k=0;k<a.dockCount;++k) {
        const auto& d=catalog::docks[a.firstDock+k];
        Vec delta=eye-Vec{d.point[0],d.point[1],d.point[2]};
        Vec axis={d.outward[0],d.outward[1],d.outward[2]};
        bool inside=std::abs(dot(delta,axis))<=depth && delta.cross(axis).length()<=radius;
        // The separate arrival and launch bays share a single occupancy lock.
        for (int j=0;transfer && !inside && j<k;++j) {
            const auto& b=catalog::docks[a.firstDock+j];
            Vec line={b.point[0]-d.point[0],b.point[1]-d.point[1],b.point[2]-d.point[2]};
            double along=dot(delta,line);
            if (along>0 && along<dot(line,line)) inside=delta.cross(line).length()<=radius*line.length();
        }
        if (inside) {
            if (!prior && empty) *empty={m.root,m.definition,m.study};
            return true;
        }
    }
    if (prior) *prior={};
    return false;
}

int capitalIntensity(const Capture& c) {
    __try {
        Word obj=c.descriptor-0x18;
        if (read<Word>(obj+0x70)!=0x411e00) return 0;
        int value=read<int>(c.descriptor+0x14);
        return value>=190 && value<=252 ? value : 0;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return 0; }
}

// Freeze ownership at the first thruster batch. Once retail has passed
// through, no later sibling can also enable the root's volume.
void capitalDrive(Capture& c,AssemblyTrack& t,const catalog::Entry& entry) {
    if (!t.accepted || !(entry.flags&catalog::RetailDrive)) return;
    c.jetModule=true;
    auto& p=pending[t.slot].propulsion;
    int intensity=capitalIntensity(c);
    if (t.owner==DriveOwner::None) {
        auto hull=npc_drives::find(t.module.study->study);
        p={0,0,130,intensity,false,hull && intensity && t.slot>=drawn,hull,true};
        t.owner=ownDrive(p,true,true);
    } else if (p.valid && intensity>p.intensity) p.intensity=intensity;
    c.owner=t.owner;
}

// Hold every distinct RGB version until its view drains. Flash scale,
// direction and descriptor bias are uniforms and never cause an upload.
struct LightTable {
    Word view, texture;
    BYTE rgb[1024*3];
};
LightTable lightTables[32]{};
FogCheck fogCheck=nullptr;
bool verifiedWorld=false;

Word shareTable(const BYTE* rgb) {
    LightTable* freeSlot=nullptr;
    for (auto& t:lightTables) {
        if (t.texture && !memcmp(t.rgb,rgb,767*3)) {
            t.view=generation;
            return t.texture;
        }
        if (!t.texture || (t.view!=generation && !freeSlot)) freeSlot=&t;
    }
    if (!freeSlot) return 0;
    auto& t=*freeSlot;
    if (t.texture) glDeleteTextures(1,&t.texture);
    glGenTextures(1,&t.texture);
    if (!t.texture) return 0;
    memcpy(t.rgb,rgb,767*3);
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glBindTexture(GL_TEXTURE_2D,t.texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,1024,1,0,GL_RGB,GL_UNSIGNED_BYTE,t.rgb);
    GLint width=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
    glPopClientAttrib();
    glPopAttrib();
    if (width!=1024) {
        glDeleteTextures(1,&t.texture);
        t.texture=0;
    }
    t.view=generation;
    return t.texture;
}

Word background() { return *reinterpret_cast<const volatile Word*>(0x5b9084); }
SectorLight sectorLight(const Capture* capture=nullptr) {
    SectorLight s{};
    BYTE rgb[767*3];
    __try {
        s.background=capture ? background() : 0;
        if (capture && capture->backgroundPtr!=s.background) return {};
        s.mode=read<Word>(0x55ed18);
        if (s.mode!=0x4b4d70 && s.mode!=0x4b4df0 && (capture || s.mode)) return {};
        s.scaleQ16=s.mode==0x4b4df0 ? read<int>(0x668f8c) : 65536;
        s.bias=read<int>(0x666afc);
        s.gain=1.f;
        if (capture) {
            for (int j=0;j<3;++j) s.grade[j]=read<int>(0x6691f4+4*j);
            // 5B2C9C is a separate driver ramp. Apply its approximation
            // only when the CPU light table still has a neutral transfer.
            const int slider=read<int>(0x5b2c9c);
            if (unsigned(slider)<=255 && s.grade[0]==128 && read<int>(0x5b2ca0)==128)
                s.gain=1.f+(slider*.5f-64.f)*53.f/16384.f;
        }
        s.ambientLevel=read<int>(0x666b00);
        if (s.scaleQ16<0 || s.scaleQ16>65536 || s.bias< -256 || s.bias>256 ||
            s.ambientLevel<0 || s.ambientLevel>255) return {};
        camera({double(read<int>(0x55ecac)),double(read<int>(0x55ecb0)),double(read<int>(0x55ecb4))},
               capture ? capture->rotation : reinterpret_cast<const float*>(0x666ac8),s.sun);
        s.sun[2]=-s.sun[2];
        const float length=std::sqrt(s.sun[0]*s.sun[0]+s.sun[1]*s.sun[1]+s.sun[2]*s.sun[2]);
        if (!(length>.25f && length<.75f)) return {};
        for (int j=0;j<3;++j) {
            s.directional[j]=read<int>(0x6691e8+4*j);
            s.ambientRGB[j]=read<int>(0x669200+4*j);
            if (unsigned(s.directional[j])>1024 || unsigned(s.ambientRGB[j])>1024) return {};
            s.rgb[j]=.01f*s.directional[j];
            s.sun[j]/=length;
        }
        s.ambient=s.ambientLevel/37.f;
        if (!capture) {
            s.enabled=true;
            return s;
        }
        auto& f=s.fog;
        if (read<int>(0x668fc8)) {
            f.nearEye=read<int>(0x668fb8)/65536.f;
            f.farEye=read<int>(0x668fb4)/65536.f;
            if (!(f.nearEye>=0 && f.farEye>f.nearEye)) return {};
            const int shift=read<int>(0x60f874) ? 1 : 0;
            for (int j=0;j<3;++j) {
                const int channel=read<int>(0x60f864+4*j);
                if (unsigned(channel)>255) return {};
                f.rgb[j]=(channel>>shift)/255.f;
            }
            f.enabled=!fogCheck || fogCheck(f);
        }
        for (int j=0;j<767;++j)
            for (int k=0;k<3;++k) rgb[3*j+k]=read<BYTE>(0x610480+4*j+2-k);
        if (background()!=s.background) return {};
    } __except(EXCEPTION_EXECUTE_HANDLER) { return {}; }
    if (!context || context!=wglGetCurrentContext()) return {};
    s.owner=uintptr_t(context);
    s.table=shareTable(rgb);
    s.enabled=s.table!=0;
    return s;
}

bool prepareLight(Capture& c) {
    if (c.context!=MainWorld || !verifiedWorld) return true;
    if (!c.hasCamera || c.instance.viewGen!=generation) return false;
    auto& s=c.instance.sector;
    s=sectorLight(&c);
    if (!s.enabled) { flightLight()={}; return false; }
    flightLight()=s;
    flightLight().bias=0;
    return true;
}

// A targetable child has its own queue and lifetime. Validate the live OCF
// record even on capitals with no whole-hull study. Do not derive a root pose.
bool targetChild(const Capture& c) {
    __try { return read<Word>(c.object+0x70)==0x412a30; }
    __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
bool targetRecord(const Capture& c,Word& root,Word& index) {
    __try {
        const Word obj=c.object, def=read<Word>(obj+0x8c);
        root=read<Word>(obj+0xd4);
        if (c.descriptor!=obj+0x18 || !root || root==obj || !def || read<Word>(root+0x8c)!=def) return false;
        const Word ocf=read<Word>(def+0x154), array=read<Word>(ocf+4), part=read<Word>(obj+0xe0);
        index=(part-array)/0x80;
        if (!array || read<Word>(root+0xe0)!=array || part<=array || (part-array)%0x80 ||
            index>=read<Word>(ocf) || read<Word>(part+0x44)!=index || read<Word>(part)!=c.instance.modelPtr)
            return false;
        // 412B96 tests the drive bit first, then 412BB6 tests the
        // packed OCF flags. +38 is not the callback selection mask.
        const Word flags=read<Word>(part+0x34);
        return !(flags&0x20) && (flags&0x91e)!=0;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
bool subsystemAsset(const catalog::Entry& entry,Asset& asset,bool miniature) {
    for (const auto& kit:catalog::subsystems) if (!strcmp(kit.pak,entry.pak)) {
        auto* slot=load(kit.packFile,miniature,gpuBudget,kit.pak);
        if (!slot) return reject(reasons.loadFail);
        asset={0,{1,0,0,0,1,0,0,0,1},{},&slot->mesh,kit.pak};
        return true;
    }
    return false;
}
bool subsystem(Capture& c,const catalog::Entry& entry) {
    Word root,index;
    if (!targetRecord(c,root,index)) return reject(reasons.partInvalid);
    auto& i=c.instance;
    for (Word j=0;j<count;++j)
        if (contexts[j]==MainWorld && pending[j].viewGen==i.viewGen &&
            children[j].root==root && children[j].index==index)
            return pending[j].objectPtr==i.objectPtr && pending[j].modelPtr==i.modelPtr;
    if (!subsystemAsset(entry,i.asset,false)) return false;
    const Word before=count;
    if (!admit(i,MainWorld)) return reject(reasons.admitFail);
    if (count>before) {
        children[before]={root,index};
        ++totals.subsystems;
    }
    return true;
}

bool assembly(Capture& c,const catalog::Entry& entry) {
    Module m{};
    if (!resolveModule(c,m)) return false;
    const auto& source=c.instance;
    for (Word j=0;j<tracked;++j) {
        auto& t=tracks[j];
        if (t.viewGen!=generation || t.module.root!=m.root ||
            t.module.definition!=m.definition || t.module.study!=m.study) continue;
        if (t.accepted && m.direct && t.slot>=drawn) {
            auto exact=source;
            assemblyScale(exact,m);
            exact.asset=pending[t.slot].asset;
            exact.sector=pending[t.slot].sector;
            exact.propulsion=pending[t.slot].propulsion;
            if (valid(exact)) pending[t.slot]=exact;
        }
        capitalDrive(c,t,entry);
        return t.accepted;
    }
    if (tracked==_countof(tracks)) return reject(reasons.admitFail);
    auto& t=tracks[tracked++];
    t={m,generation,count,false};
    Instance i=source;
    i.objectPtr=m.root;
    i.modelPtr=m.model;
    if (!m.direct && !derive(m.root,i)) return reject(reasons.partInvalid);
    assemblyScale(i,m);
    const bool protect=useDockGuard(*m.study) && protectedDock(m,i);
    if (cutsceneBudget && m.study->dockCount) {
        const auto p=i.pos;
        const float distance=p[0]*p[0]+p[1]*p[1]+p[2]*p[2];
        if (distance<playerView.distance) {
            playerView.distance=distance;
            playerView.root=m.root;
            playerView.station=m.study->ocf;
            playerView.dockProtected=protect;
        }
    }
    if (protect) {
        claims().protectDock(m.study->packFile);
        return reject(reasons.dockProtected);
    }
    auto slot=load(m.study->packFile,false,gpuBudget,m.study->ocf);
    if (!slot) return reject(reasons.loadFail);
    i.asset=assemblyAsset(*m.study,&slot->mesh);
    t.accepted=admit(i,Assembly);
    if (!t.accepted) ++reasons.admitFail;
    else if (i.farZ==1500 && !strcmp(m.study->ocf,"SBASE_M.OCF")) twilightView()=true;
    capitalDrive(c,t,entry);
    return t.accepted;
}

// Validate the callback's complete linked list before suppressing its first
// queue entry. Never accept an unrelated child or a cyclic/incomplete chain.
bool linkedParts(const Module& root) {
    __try {
        Word object=root.root;
        for (int n=1;(object=read<Word>(object+0xd8))!=0;++n) {
            if (n>=root.study->count || mfd.count==_countof(mfd.children)) return false;
            Capture child{};
            // 411E30 is the alternate MFD routine. The live root keeps
            // 411D80 at +70 and each child has its own world callback.
            child.object=object;
            child.descriptor=object+0x18;
            child.instance.modelPtr=read<Word>(object+0x58);
            Module part{};
            if (!child.instance.modelPtr || !resolveModule(child,part) ||
                part.root!=root.root || part.study!=root.study) return false;
            mfd.children[mfd.count++]=child.descriptor;
        }
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}

bool admitMfd(const Capture& c) {
    if (c.descriptor!=mfd.descriptor) return false;
    auto i=c.instance;
    const auto* e=catalog::find(c.name);
    if (!e) return false;
    if (e->kind<=catalog::SingleWorld) {
        if (mfd.linked) return false;
        if (!single(*e,i.asset,true)) {
            for (const auto& v:catalog::variants)
                if (!strcmp(v.pak,e->pak) && single(v,i.asset,true)) break;
        }
    } else if (!mfd.linked && targetChild(c)) {
        Word root,index;
        if (!targetRecord(c,root,index) || !subsystemAsset(*e,i.asset,true)) return false;
    } else {
        Module module{};
        if (!resolveModule(c,module) || !module.direct || (mfd.linked && !linkedParts(module))) return false;
        const auto& a=*module.study;
        if (e!=&catalog::entries[catalog::parts[a.first].pak]) return false;
        auto slot=load(a.packFile,true,gpuBudget,a.ocf);
        if (!slot) return false;
        for (int j=0;j<3;++j) i.asset.axes[4*j]=a.scale[j];
        i.asset.mesh=&slot->mesh;
    }
    if (!target_mfd::fit(i)) return false;
    // Sharing a resident must never create a world geometry claim.
    for (auto& slot:cache) if (&slot.mesh==i.asset.mesh) slot.mfdPinned=true;
    for (auto& slot:miniatures) if (&slot.mesh==i.asset.mesh) slot.mfdPinned=true;
    miniatureInstance=i;
    return true;
}

bool hangar(const Instance& i) {
    if (!(i.focal>=160 && i.focal<=2048 && std::abs(i.cx-320)<=96 &&
          std::abs(i.cy-240)<=80 && i.nearZ>0 && i.farZ>i.nearZ)) return false;
    GLint box[4];
    glGetIntegerv(GL_VIEWPORT,box);
    if (!presentation::active.coversSafe(box)) return false;
    if (!glIsEnabled(GL_SCISSOR_TEST)) return true;
    glGetIntegerv(GL_SCISSOR_BOX,box);
    return presentation::active.coversSafe(box);
}

Propulsion playerDrive(Word obj,Word cb,unsigned hull,int flicker) {
    if (read<Word>(0x5b3300)!=obj || read<Word>(obj+0x5c)!=0x452e40 ||
        !(cb==0x452d10 || (cb==0x42e3b0 && read<Word>(0x5b00b8)==0x452d10))) return {};
    int level=read<int>(obj+0x100), throttle=read<int>(0x5b1ee0);
    if (unsigned(level)>255 || unsigned(throttle)>1024) return {};
    bool boost=read<int>(0x5b1ee8)!=0 || read<int>(0x5b9094)!=0;
    // The packet's signed byte is NPC-only. Never narrow the player throttle.
    return {hull,0,level,flicker,boost,true};
}

Propulsion npcDrive(Word obj,unsigned hull,int flicker) {
    if (read<Word>(obj+0x5c)!=0x462fd0) return {};
    int8_t cmd=read<int8_t>(obj+0xc1);
    int level=read<int>(obj+0xd4);
    if (unsigned(level)>130 && level!=255) return {};
    return {hull,cmd,level,flicker,cmd==-1 || level==255,true,nullptr,true};
}

Propulsion snapshot(Word obj,Word desc,unsigned hull,bool npcOnly=false) {
    __try {
        if (!obj || desc!=obj+0x18 || read<Word>(obj+0x60)!=obj) return {};
        int flicker=read<int>(desc+0x14);
        if (unsigned(flicker)>255) return {};
        Word cb=read<Word>(obj+0x70);
        if (cb==0x4634e0) return npcDrive(obj,hull,flicker);
        return npcOnly ? Propulsion{} : playerDrive(obj,cb,hull,flicker);
    } __except(EXCEPTION_EXECUTE_HANDLER) { return {}; }
}

bool buoyCard(const Capture& c,Word material) {
    if (c.context!=MainWorld || !material) return false;
    const auto* e=catalog::find(c.name);
    if (!e || strcmp(e->pak,"BOUY.PAK") || strcmp(e->study,"nav_buoy")) return false;
    __try {
        const char* name=reinterpret_cast<const char*>(material);
        // 4AFD93..9B maps the file's FF to FE. 4B0339 translates flags
        // on the texture (+34), not on this 28-byte queue material.
        const BYTE intensity=read<BYTE>(material+15);
        return read<uint16_t>(material+0x16)==0x4048 && (intensity==0xfe || intensity==0xff) &&
            (!_strnicmp(name,"BCNWHT_H.PCX",12) || !_strnicmp(name,"BCNWHT_H",9));
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}

bool propulsionMaterial(Word material,bool termite,bool jetModule=false) {
    // 4B4EFE resolves the animated 28-byte material into EBX.
    __try {
        if (!material) return false;
        unsigned flags=read<uint16_t>(material+0x16);
        const char* name=reinterpret_cast<const char*>(material);
        if (termite && flags==8)
            return !_strnicmp(name,"ITHRH.PCX",10) || !_strnicmp(name,"FGLOWGRN.PCX",12);
        if (!(flags&0x2000)) return false;
        // Dedicated jet PAKs can submit unnamed additive faces. Never
        // accept an unnamed batch from a mixed hull or a station.
        if (!name[0]) return jetModule;
        for (auto stem:npc_drives::materials) {
            size_t n=strlen(stem);
            if (!_strnicmp(name,stem,n) && (!name[n] || name[n]=='.')) return true;
        }
        // Animated cards may be resolved to a bare stem or another frame.
        for (auto stem:{"DCLAWE","DCLAWG","DCLAWF","DCORVE","DCORVG","SCTH1_","THST1_"}) {
            size_t n=strlen(stem);
            if (_strnicmp(name,stem,n)) continue;
            if (name[n]>='0' && name[n]<='9' && name[n+1]>='0' && name[n+1]<='9') n+=2;
            return !name[n] || name[n]=='.';
        }
        return false;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}

bool resolveModel(const char* name,const catalog::Entry* e,Asset& result) {
    if (!name || !*name) return false;
    if (resolver) { result={}; return resolver(name,result); }
    if (!e || e->kind>catalog::SingleWorld) return false;
    if (!context || context!=wglGetCurrentContext()) {
        failedLoad(e->packFile,e->pak,false,"context");
        return false;
    }
    if (single(*e,result)) return true;
    for (auto& v:catalog::variants) if (!strcmp(v.pak,e->pak) && single(v,result)) return true;
    return false;
}

LogicalView logicalView=nullptr;
bool panelClip() {
    __try {
        const int l=read<int>(0x5a67c0), t=read<int>(0x5a67c4);
        const int r=read<int>(0x5a67c8), b=read<int>(0x5a67cc);
        if (!(l>=0 && l<r && r<=640 && t>=0 && t<b && b<=480)) return false;
        const auto rect=presentation::active.clip(l,t,r,b,presentation::Origin::UpperLeft).viewport;
        jobClip[0]=rect.x; jobClip[1]=rect.y; jobClip[2]=rect.width; jobClip[3]=rect.height;
        for (int pass=0;pass<2;++pass) {
            if (pass && !glIsEnabled(GL_SCISSOR_TEST)) break;
            GLint box[4];
            glGetIntegerv(pass ? GL_SCISSOR_BOX : GL_VIEWPORT,box);
            for (int k=0;k<2;++k) {
                const int end=(std::min)(box[k]+box[k+2],jobClip[k]+jobClip[k+2]);
                jobClip[k]=(std::max)(box[k],jobClip[k]);
                jobClip[k+2]=end-jobClip[k];
                if (jobClip[k+2]<=0) return false;
            }
        }
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}

void finishJob() {
    if (current.context!=JobPreview) return;
    const auto preview=current;
    current={}; // Disarm before draining Glide, including recursive flushes.
    if (!preview.accepted || !context || context!=wglGetCurrentContext()) return;
    RenderDrawTriangles();
    glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT);
    glEnable(GL_SCISSOR_TEST);
    glScissor(jobClip[0],jobClip[1],jobClip[2],jobClip[3]);
    const auto area=presentation::active.safe();
    glViewport(area.x,area.y,area.width,area.height);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    draw(preview.instance,true);
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glPopAttrib();
    ++totals.jobs;
}

bool replace(Capture& c) {
    auto& i=c.instance;
    if (c.context==HangarRoom) {
        const auto* room=catalog::findRoom(c.name);
        if (!room || c.descriptor!=roomDescriptor || c.object!=roomDescriptor) return false;
        auto* slot=load(room->packFile,false,gpuBudget,room->pak);
        if (!slot) return reject(reasons.loadFail);
        const float u=room->scale;
        i.asset={0,{u,0,0,0,u,0,0,0,u},{},&slot->mesh,room->pak};
        return admit(i,HangarRoom) || reject(reasons.admitFail);
    }
    const auto e=catalog::find(c.name);
    if (c.context==JobPreview) {
        if (!logicalView || !logicalView() || !e || e->kind>catalog::SingleWorld || !(i.pos[2]>0) || !panelClip()) return false;
        i.viewGen=++jobGeneration;
        // The panel has no world object or drive. Only a fully uploaded
        // packet can own this queue, never an external display list.
        if (!single(*e,i.asset)) return reject(reasons.loadFail);
        return valid(i) && i.asset.mesh->program && i.asset.mesh->levels[0].count;
    }
    if (c.context==SingleObject && (!e || e->kind!=catalog::SingleFlyable || !hangar(i))) return false;
    if (c.context==Shipyard && (!e || e->kind!=catalog::SingleFlyable)) return false;
    if (c.context!=MainWorld && c.context!=SingleObject && c.context!=Shipyard) return false;
    c.owner=DriveOwner::None;
    c.jetModule=false;
    c.termite=e && !strcmp(e->pak,"TERMITE.PAK");
    if (e && e->kind>=catalog::MultiPartUnique) {
        if (targetChild(c)) return subsystem(c,*e);
        return assembly(c,*e);
    }
    c.attempted=true;
    c.resolved=resolveModel(c.name,e,i.asset);
    if (!c.resolved) return reject(e ? reasons.loadFail : reasons.noAssembly);
    if (i.sector.enabled && !i.asset.mesh) return false;
    const bool worldNpc=c.context==MainWorld && e && (e->flags&catalog::RetailDrive);
    if (c.context!=Shipyard && e && (worldNpc || e->kind==catalog::SingleFlyable)) {
        for (Word j=0;j<count;++j) {
            const auto& prev=pending[j];
            if (contexts[j]==c.context && prev.viewGen==i.viewGen && prev.objectPtr==i.objectPtr) {
                c.owner=prev.propulsion.valid ? DriveOwner::Authoritative : DriveOwner::RetailFallback;
                return prev.modelPtr==i.modelPtr;
            }
        }
        if (worldNpc) {
            i.propulsion=snapshot(c.object,c.descriptor,0,true);
            i.propulsion.sockets=npc_drives::find(i.asset.study ? i.asset.study : e->study);
            if (!i.propulsion.sockets) i.propulsion.valid=false;
        } else {
            for (unsigned k=0;k<_countof(fleet_drives::hulls);++k)
                if (!strcmp(e->study,fleet_drives::hulls[k].name))
                    i.propulsion=snapshot(c.object,c.descriptor,k);
        }
        c.owner=ownDrive(i.propulsion,worldNpc || i.propulsion.npc);
    }
    if (c.gatePose.kind!=gate_rig::Kind::None && !gate_rig::compatible(c.gatePose,i))
        return reject(reasons.partInvalid);
    if (!valid(i) || (!i.asset.mesh && !glIsList(i.asset.list)) || !admit(i,c.context,c.gatePose)) return reject(reasons.admitFail);
    return true;
}

void capture(Word desc,Word part,Word ebp=0) {
    auto& c=current;
    c.ready=false;
    c.gatePose={};
    c.hasCamera=false;
    if (!desc || desc!=c.descriptor) return;
    __try {
        auto& i=c.instance;
        i.objectPtr=c.object;
        i.viewGen=generation;
        if (verifiedWorld && c.context==MainWorld) {
            c.backgroundPtr=background();
            memcpy(c.rotation,(const void*)0x666ac8,sizeof c.rotation);
            c.hasCamera=true;
        }
        i.modelPtr=read<Word>(desc+0x40);
        if (!i.modelPtr) return;
        for (Word j=0;j<sizeof c.name;j++) {
            char ch=read<char>(i.modelPtr+0x70+j);
            if (!ch) { c.name[j]=0; break; }
            if (j==31 || ch<32 || ch>126) return;
            c.name[j]=ch;
        }
        if (c.context==HangarRoom) {
            const auto* room=catalog::findRoom(c.name);
            if (!room || room!=catalog::findRoom(reinterpret_cast<const char*>(0x587a44))) return;
        }
        const auto gateKind=gate_rig::classify(c.name);
        if (gateKind!=gate_rig::Kind::None && c.context==MainWorld) {
            if (!ebp || !gate_rig::capturePose(gateKind,desc,part,ebp,c.gatePose)) return;
        }
        float unit=read<float>(0x666aec);
        if (unit!=1.f/65536 || read<float>(0x55f238)!=65536) return;
        for (int j=0;j<3;j++) i.pos[j]=read<int>(desc+0x28+4*j)*unit;
        memcpy(i.mat,(void*)0x62c100,sizeof i.mat);
        // Billboard overrides are not joint transforms. Keep the exact
        // captured basis on a live, independently aimed subsystem.
        if (((read<Word>(desc)&4) || (part && (read<Word>(part+0x10)&0x40))) &&
            !((c.context==MainWorld || c.context==TargetMfd) && targetChild(c)))
            i.mat[1]=i.mat[2]=i.mat[3]=i.mat[5]=i.mat[6]=i.mat[7]=0;
        i.cx=read<float>(0x6b082c);
        i.cy=read<float>(0x6b0830);
        i.focal=float(read<int>(0x6b0834));
        i.nearZ=unit*read<int>(0x666ae4);
        i.farZ=unit*read<int>(0x666ae8);
        c.ready=(c.context==MainWorld && c.category<3) || c.context==TargetMfd || c.context==SingleObject || c.context==Shipyard || c.context==HangarRoom || c.context==JobPreview;
    } __except(EXCEPTION_EXECUTE_HANDLER) { c.ready=false; }
}

void trace(const Capture& c) {
    if (!traceBudget) return;
    --traceBudget;
    File f(fopen("OpenGLid.log","a"),fclose);
    if (!f) return;
    const auto& i=c.instance;
    const char* names[]={"Unknown","MainWorld","SingleObject","DirectModel","Shipyard","Assembly","TargetMfd","HangarRoom","JobPreview"};
    fprintf(f.get(),"Bridge: ctx=%s obj=%08x pak=%.31s model=%08x suppress=%d view=%u lens=%g,%g,%g\n",
        names[c.context],c.object,c.name,i.modelPtr,c.accepted,i.viewGen,i.cx,i.cy,i.focal);
}

// pushad order, then saved flags, event slot and original stack.
struct Registers { Word edi,esi,ebp,esp,ebx,edx,ecx,eax,flags,event,stack[18]; };
bool jobCaller(const Registers& r) {
    // Original ESP follows the saved event. 20h locals, four saved registers,
    // two arguments and the Alternate return put the outer caller at +3Ch.
    __try {
        return r.event==Alternate && r.stack[0]==0x46dff7 && r.stack[1]==0x587880 &&
            !r.stack[2] && r.stack[16]==0x583420 &&
            ((r.stack[15]==0x479091 && r.stack[17]==0x552160) ||
             (r.stack[15]==0x479f4c && r.stack[17]==0x55227c)) &&
            read<Word>(0x5635c4) && read<Word>(0x5635c4)==read<Word>(0x5878c0) &&
            context && context==wglGetCurrentContext() && logicalView && logicalView();
    } __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
bool sameJobModel(const Capture& c) {
    __try { return c.instance.modelPtr && read<Word>(0x5878c0)==c.instance.modelPtr &&
                   read<Word>(0x5635c4)==c.instance.modelPtr; }
    __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
bool shipyardDescriptor(Word desc) {
    constexpr Word first=yardFirst,stride=yardStride;
    if (desc<first || desc>=first+5*stride || (desc-first)%stride) return false;
    __try { return read<Word>(desc-0x118)!=0; }
    __except(EXCEPTION_EXECUTE_HANDLER) { return false; }
}
bool readyContext(const Capture& c) {
    if (context && context==wglGetCurrentContext()) return true;
    const bool mini=c.context==TargetMfd;
    if (const auto* room=catalog::findRoom(c.name))
        failedLoad(room->packFile,room->pak,mini,"context");
    else if (const auto* e=catalog::find(c.name)) {
        if (e->kind<=catalog::SingleWorld) failedLoad(e->packFile,e->pak,mini,"context");
        else {
            Module m{};
            if (resolveModule(c,m)) failedLoad(m.study->packFile,m.study->ocf,mini,"context");
        }
    }
    return false;
}

bool observe(const Registers& r) {
    if (!presentation::remastered()) return false;
    auto& c=current;
    switch (r.event) {
    case JobEnter:
        if (c.context==JobPreview) c={};
        break;
    case JobReturn:
        finishJob();
        break;
    case FogEnter:
        if (active() && !mfdScope() && cloudBackground()) {
            RenderDrawTriangles();
            lateFog()=true;
        }
        break;
    case FogLeave:
        if (lateFog()) {
            RenderDrawTriangles();
            lateFog()=false;
        }
        break;
    case MfdEnter:
        c={};
        mfdScope()=true;
        mfd.begin(r.stack[0],r.stack[1]);
        break;
    case MfdLeave:
        unpinMfd();
        mfdScope()=false;
        c={};
        break;
    case Scene:
        onFlush();
        if (cutsceneBudget) finishView();
        memset(lookups,0,sizeof lookups);
        count=drawn=0;
        ++generation;
        flightLight()={};
        tracked=0;
        twilightView()=active() && cloudBackground();
        world=true;
        if (cutsceneBudget) beginView();
        c={};
        break;
    case Dispatch:
        c={};
        c.context=world ? MainWorld : Unknown;
        c.object=r.eax;
        c.category=r.ebp;
        if (cutsceneBudget && c.object && c.object==playerView.player) {
            ++playerView.dispatch;
            playerView.category=c.category;
        }
        break;
    case Leave: c={}; break;
    case Single:
        // This call establishes its own camera, even if the shipyard
        // reuses the physical object for a different selection.
        onFlush();
        if (cutsceneBudget) finishView();
        count=drawn=0;
        ++generation;
        flightLight()={};
        c={};
        tracked=0;
        c.context=SingleObject;
        c.object=r.stack[1];
        break;
    case Model: case Alternate:
        if (r.stack[0]==0x46dff7 || r.stack[0]==0x46dcf4 || r.stack[1]==0x587880) {
            c={};
            if (mfdScope() || !jobCaller(r)) return false;
            flightLight()={};
            c.context=JobPreview;
            c.object=r.stack[1];
        } else if (mfdScope()) {
            c={};
            if (r.event!=Alternate || !mfd.dispatch(r.stack[0],r.stack[1])) return false;
            c.context=TargetMfd;
            c.object=mfd.target;
        } else if (r.event==Model && r.stack[0]==0x4860d5 && r.stack[1]==roomDescriptor) {
            c={};
            flightLight()={};
            c.context=HangarRoom;
            c.object=roomDescriptor;
        } else if (r.event==Alternate && r.stack[0]==0x486119 && shipyardDescriptor(r.stack[1])) {
            flightLight()={};
            c.context=Shipyard;
            c.object=r.stack[1]-0x118;
        } else if (!c.object || c.context==JobPreview || c.context==Shipyard || c.context==HangarRoom || r.stack[0]==0x4860d5 ||
                   r.stack[0]==0x4860fb || r.stack[0]==0x48348d ||
                   r.stack[0]==0x486119) c.context=DirectModel;
        c.descriptor=r.stack[1];
        c.attempted=c.resolved=false;
        c.ready=c.decided=c.accepted=false;
        c.instance={};
        c.name[0]=0;
        break;
    case Basis: case Multipart:
        if (!c.decided) capture(r.edi,r.esi,r.event==Multipart ? r.ebp : 0);
        break;
    case Queue:
        // The previous argument block still contains the descriptor. A
        // single PAK may have many internal parts, all sharing this root.
        if (!c.descriptor || r.stack[5]!=c.descriptor) return false;
        if (c.context==JobPreview && !sameJobModel(c)) return false;
        if (!c.decided) {
            c.decided=true;
            if (c.context==TargetMfd) {
                if (!mfd.decided) {
                    mfd.decided=true;
                    mfd.accepted=active() && c.ready && readyContext(c) && admitMfd(c);
                    if (!mfd.accepted) ++mfd.fallback;
                }
                c.accepted=mfd.accepted && !mfd.flushed;
                if (!c.accepted) ++mfd.rejected;
                trace(c);
                return c.accepted;
            }
            const bool ready=c.ready && readyContext(c) && prepareLight(c);
            c.accepted=active() && ready && replace(c);
            if (cutsceneBudget && c.context==MainWorld && c.object==playerView.player) {
                if (*c.name) strcpy_s(playerView.pak,c.name);
                if (c.ready) playerView.pose=c.instance;
                ++(c.accepted ? playerView.accepted : playerView.fallback);
            }
            if (c.context==Shipyard) recordYard(c);
            if (!c.accepted) ++totals.fallback;
            trace(c);
        }
        if (c.accepted && (c.name[0]=='B' || c.name[0]=='b') && buoyCard(c,r.ebx)) {
            ++totals.buoyPreserved;
            return false;
        }
        if (c.accepted && c.context!=TargetMfd && c.owner==DriveOwner::RetailFallback &&
            propulsionMaterial(r.ebx,c.termite,c.jetModule)) {
            ++totals.npcPreserved;
            return false;
        }
        if (c.accepted && c.context!=TargetMfd) {
            ++totals.suppressed;
            if (cutsceneBudget && c.context==MainWorld && c.object==playerView.player) ++playerView.suppressed;
        }
        return c.accepted;
    case Flush:
        if (mfdScope()) {
            if (r.stack[0]==0x42ae14 && mfd.accepted && !mfd.flushed && context==wglGetCurrentContext()) {
                target_mfd::render(miniatureInstance);
                mfd.flushed=true;
                ++mfd.ok;
            }
            break;
        }
        onFlush();
        if (c.context==SingleObject) c={};
        break;
    }
    return false;
}

BYTE* code=nullptr;
Word installed=0, resume[FogLeave+1];
void __cdecl route(Registers* r) {
    Word next=resume[r->event];
    if (GetCurrentThreadId()==owner) {
        try {
            if (observe(*r)) next=sites[Queue].address+sites[Queue].length;
        } catch (...) { current.accepted=false; }
    }
    r->event=next;
}

__declspec(naked) void gateway() {
    __asm {
        pushfd
        pushad
        cld
        mov ebx,esp
        sub esp,528
        and esp,-16
        fxsave [esp]
        fninit
        mov dword ptr [esp+512],1f80h
        ldmxcsr [esp+512]
        sub esp,12
        push ebx
        call route
        add esp,16
        fxrstor [esp]
        mov esp,ebx
        popad
        popfd
        lea esp,[esp+4]
        jmp dword ptr [esp-4]
    }
}

void branch(BYTE* out,Word target,BYTE op=0xe9) {
    out[0]=op;
    Word rel=target-Word(out)-5;
    memcpy(out+1,&rel,4);
}
void enter(BYTE* out,BYTE event) {
    out[0]=0x6a;
    out[1]=event;
    branch(out+2,Word(gateway));
}
bool patch(Site& s,BYTE* destination) {
    auto p=(BYTE*)s.address;
    DWORD old,ignored;
    if (!VirtualProtect(p,s.length,PAGE_EXECUTE_READWRITE,&old)) return false;
    if (destination) branch(p,Word(destination));
    else memcpy(p,s.saved,s.length);
    FlushInstructionCache(GetCurrentProcess(),p,s.length);
    VirtualProtect(p,s.length,old,&ignored);
    return true;
}

bool attach() {
    int failedSite=-1;
    for (size_t j=0;j<_countof(sites);++j) {
        auto& s=sites[j];
        SIZE_T n=0;
        if (!ReadProcessMemory(GetCurrentProcess(),(void*)s.address,s.saved,s.length,&n) ||
            n!=s.length || !matches(s.saved,s.length,s.digest)) {
            failedSite=int(j);
            break;
        }
    }
    if (failedSite>=0) {
        File f(fopen("OpenGLid.log","a"),fclose);
        if (f) fprintf(f.get(),"Bridge init: attach failed site=%d addr=0x%08x\n",failedSite,sites[failedSite].address);
        return false;
    }
    constexpr DWORD size=32*_countof(sites);
    code=(BYTE*)VirtualAlloc(nullptr,size,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    if (!code) return false;
    for (BYTE j=0;j<_countof(sites);j++) {
        auto& s=sites[j];
        BYTE* p=code+32*j;
        enter(p,j);
        p+=7;
        resume[j]=Word(p);
        if (j==Queue || j==MfdEnter || j==FogEnter) {
            // Caller owns all arguments and discards the result. Only the
            // stock path should reserve queue space or count submitted faces.
            Word delta;
            memcpy(&delta,s.saved+1,4);
            branch(p,s.address+5+delta,0xe8);
            p+=5;
            if (j==MfdEnter || j==FogEnter) {
                const BYTE endEvent=j==MfdEnter ? MfdLeave : FogLeave;
                enter(p,endEvent);
                p+=7;
                resume[endEvent]=Word(p);
            }
        } else if (j==Dispatch) {
            memcpy(p,s.saved,3);
            enter(p+3,Leave);
            p+=10;
            resume[Leave]=Word(p);
            memcpy(p,s.saved+3,s.length-3);
            p+=s.length-3;
        } else {
            memcpy(p,s.saved,s.length);
            p+=s.length;
        }
        branch(p,s.address+s.length);
    }
    DWORD old;
    if (!VirtualProtect(code,size,PAGE_EXECUTE_READ,&old) ||
        !FlushInstructionCache(GetCurrentProcess(),code,size)) return false;
    while (installed<_countof(sites)) {
        if (!patch(sites[installed],code+32*installed)) return false;
        ++installed;
    }
    return true;
}
bool env(const char* key,const char* value) {
    char buf[32];
    DWORD n=GetEnvironmentVariableA(key,buf,sizeof buf);
    return n && n<sizeof buf && !strcmp(buf,value);
}
}

void setResolver(Resolver f) { resolver=f; }
bool resolveModel(const char* name,Asset& result) {
    return name && *name && resolveModel(name,catalog::find(name),result);
}

void init(LogicalView view,FogCheck check) {
    if (code) return;
    try {
        if (env("TACHYON_ENGINE_BRIDGE","0")) return;
        Word base=0, length=0;
        char digest[65]{};
        const char* mode=verifyHost(&base,&length,digest);
        if (!mode) {
            File f(fopen("OpenGLid.log","a"),fclose);
            if (f) fprintf(f.get(),"Bridge init: verified failed base=0x%08x size=%u sha256=%.16s\n",
                base,length,digest[0] ? digest : "unknown");
            return;
        }
        cutsceneBudget=env("TACHYON_TRACE_CUTSCENE","1") ? 8192 : 0;
        logicalView=view;
        fogCheck=check;
        verifiedWorld=true;
        configureDocks();
        owner=GetCurrentThreadId();
        context=wglGetCurrentContext();
        claims().enabled=!env("TACHYON_ENGINE_BRIDGE","observe");
        traceBudget=(!active() || env("TACHYON_BRIDGE_TRACE","1") ||
            GetFileAttributesA("LabBridge.trace")!=INVALID_FILE_ATTRIBUTES) ? 512 : 0;
        if (!attach()) {
            File f(fopen("OpenGLid.log","a"),fclose);
            if (f) fprintf(f.get(),"Bridge init: attach failed mode=%s\n",mode);
            shutdown();
            return;
        }
        tracing=traceBudget!=0;
        File f(fopen("OpenGLid.log","a"),fclose);
        if (f) fprintf(f.get(),"Bridge init: active=%d mode=%s\n",active(),mode);
    } catch (...) { shutdown(); }
}

// Preserve the animated cloud layers on clear sky, including in 4:3.
// Never let a late fog sheet cover nearer world depth or seed the next sheet.
CloudDepth::CloudDepth(bool apply,bool finiteBody,bool translucent):enabled(apply) {
    if (!enabled) return;
    if (!finiteBody && !translucent) ++totals.cloudBatches;
    glPushAttrib(GL_DEPTH_BUFFER_BIT|GL_VIEWPORT_BIT|GL_POLYGON_BIT);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDepthMask(finiteBody && !translucent ? GL_TRUE : GL_FALSE);
    glDepthRange(finiteBody ? 31.0/32.0 : 1.0,1.0);
}
CloudDepth::~CloudDepth() {
    if (enabled) glPopAttrib();
}

void onFlush() {
    static bool draining=false;
    if (draining) return;
    const Word before=drawn;
    if (!presentation::remastered() || drawn==count || context!=wglGetCurrentContext()) {
        flushYard(before);
        return;
    }
    while (drawn<count) {
        const bool singleView=contexts[drawn]==SingleObject;
        const bool panel=contexts[drawn]==Shipyard || contexts[drawn]==HangarRoom;
        if (singleView || panel) {
            // Commit ALWAYS-depth shadows with Glide's original camera and clip.
            draining=true;
            RenderDrawTriangles();
            draining=false;
        }
        if (!panel) {
            presentation::WorldView view(false,true);
            Word first=drawn;
            auto sameView=[&] {
                return drawn<count && contexts[drawn]!=Shipyard && contexts[drawn]!=HangarRoom &&
                    (contexts[drawn]==SingleObject)==singleView;
            };
            do {
                const Word idx=drawn++;
                if (pendingGates[idx].kind!=gate_rig::Kind::None)
                    gate_rig::draw(pendingGates[idx],pending[idx]);
                else if (!pending[idx].asset.mesh) draw(pending[idx]);
                else {
                    BatchScope batch(pending[idx]);
                    auto submit=[&](Word j) {
                        const bool worldMesh=contexts[j]==MainWorld || contexts[j]==Assembly;
                        auto* diagnostic=cutsceneBudget && worldMesh && pending[j].objectPtr==playerView.player
                            ? &playerView.draw : nullptr;
                        if (!batch.submit(pending[j],contexts[j]==TargetMfd,worldMesh,diagnostic))
                            ++totals.culledOffscreen;
                    };
                    submit(idx);
                    while (sameView() && pendingGates[drawn].kind==gate_rig::Kind::None &&
                           pending[drawn].asset.mesh) submit(drawn++);
                }
            } while (sameView());
            drive::AuthoritativeBatch drives;
            for (Word j=first;j<drawn;++j) if (pending[j].propulsion.valid) {
                unsigned n=drives.submit(pending[j]);
                if (!n) continue;
                ++totals.hulls;
                totals.emitters+=n;
                totals.boost+=pending[j].propulsion.boost;
                if (pending[j].propulsion.npc) {
                    npcTotals.emitters+=n;
                    npcTotals.boost+=pending[j].propulsion.boost;
                }
            }
            continue;
        }
        // The room and its five slots share the flight pitch. Keep
        // standalone previews and genuine sub-clips in the safe area.
        glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT);
        GLint box[4],clip[4];
        glGetIntegerv(GL_VIEWPORT,box);
        // Glide can leave the panel clip in the viewport alone.
        if (glIsEnabled(GL_SCISSOR_TEST)) {
            glGetIntegerv(GL_SCISSOR_BOX,clip);
            for (int k=0;k<2;++k) {
                int end=(std::min)(box[k]+box[k+2],clip[k]+clip[k+2]);
                box[k]=(std::max)(box[k],clip[k]);
                box[k+2]=(std::max)(0,end-box[k]);
            }
        }
        const auto& layout=presentation::active;
        const bool wide=layout.wide && presentation::roomSubmitted() && layout.coversSafe(box);
        const auto pass=layout.full(wide ? presentation::Pass::Wide : presentation::Pass::Safe);
        const auto& area=pass.viewport;
        glEnable(GL_SCISSOR_TEST);
        if (wide) {
            if (contexts[drawn]==HangarRoom) {
                // Glide clears only its safe clip. Discard last frame's wing depth.
                glPushAttrib(GL_DEPTH_BUFFER_BIT|GL_COLOR_BUFFER_BIT);
                glDepthMask(GL_TRUE);
                glClearDepth(1);
                glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
                glClearColor(0,0,0,1);
                for (int x:{0,layout.safeX()+layout.safeWidth()}) {
                    glScissor(x,0,layout.safeX(),area.height);
                    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
                }
                glPopAttrib();
            }
            glScissor(0,0,area.width,area.height);
        } else glScissor(box[0],box[1],box[2],box[3]);
        glViewport(area.x,area.y,area.width,area.height);
        glMatrixMode(GL_PROJECTION);
        glPushMatrix();
        glLoadIdentity();
        glOrtho(pass.ortho.left,pass.ortho.right,480,0,-1,0);
        // Keep the room in its original slot ahead of the preview shadows.
        // Each Instance retains its captured room or flyable pose and lens.
        if (contexts[drawn]==HangarRoom) draw(pending[drawn++],true);
        else do draw(pending[drawn++],true); while (drawn<count && contexts[drawn]==Shipyard);
        glMatrixMode(GL_PROJECTION);
        glPopMatrix();
        glPopAttrib();
    }
    flushYard(before);
}
void summary(bool detailed=true,bool performance=true) {
    File f(fopen("OpenGLid.log","a"),fclose);
    if (f && performance) cadence::performance().report(f.get());
    if (!detailed) return;
    if (f) fprintf(f.get(),"Bridge summary: active=%d singles=%u assemblies=%u shipyard=%u hangar=%u suppressed=%u fallback=%u mfd_ok=%u mfd_fallback=%u mfd_rejected=%u culledOffscreen=%u hangarRooms=%u jobs=%u subsystems=%u cloudBatches=%u\n",
        active(),totals.singles,totals.assemblies,totals.shipyard,totals.hangar,totals.suppressed,totals.fallback,
        mfd.ok,mfd.fallback,mfd.rejected,totals.culledOffscreen,totals.hangarRooms,totals.jobs,totals.subsystems,totals.cloudBatches);
    if (f) fprintf(f.get(),"Bridge fallback: cbReject=%u partInvalid=%u noAssembly=%u dockProtected=%u loadFail=%u admitFail=%u\n",
        reasons.cbReject,reasons.partInvalid,reasons.noAssembly,reasons.dockProtected,reasons.loadFail,reasons.admitFail);
    if (f) fprintf(f.get(),"Bridge NPC drives: eligible=%u authoritative=%u retailFallback=%u emitters=%u boost=%u capitalRoots=%u\n",
        npcTotals.eligible,npcTotals.authoritative,npcTotals.retailFallback,npcTotals.emitters,npcTotals.boost,npcTotals.capitalRoots);
    if (f) fprintf(f.get(),"Bridge buoy cards: preserved=%u\n",totals.buoyPreserved);
    if (f) fprintf(f.get(),"Bridge thrusters: hulls=%u emitters=%u boost=%u npcPreserved=%u\n",
        totals.hulls,totals.emitters,totals.boost,totals.npcPreserved);
}
bool replaced() { return claimed; }
const char* playerShipPak() {
    static char pak[32]{};
    if (!code || !active()) return nullptr;
    __try {
        const Word obj=read<Word>(0x5b3300);
        if (obj<0x10000 || read<Word>(obj+0x60)!=obj || read<Word>(obj+0x5c)!=0x452e40) return nullptr;
        const Word model=read<Word>(obj+0x58);
        if (model<0x10000) return nullptr;
        for (Word j=0;j<sizeof pak;++j) {
            const char ch=read<char>(model+0x70+j);
            if (!ch) { pak[j]=0; return j ? pak : nullptr; }
            if (j==31 || ch<32 || ch>126) return nullptr;
            pak[j]=ch;
        }
    } __except(EXCEPTION_EXECUTE_HANDLER) {}
    return nullptr;
}
void onSwap() {
    flightLight()={};
    if (!code) return;
    onFlush();
    if (cutsceneBudget) finishView();
    ++generation;
    current={};
    count=drawn=0;
    tracked=claims().count=claims().protectedCount=0;
    for (auto& slot:cache) slot.pinned=false;
    unpinMfd();
    ++swaps;
    const bool detailed=swaps%240==0 || (tracing && swaps%120==0);
    if (detailed) summary(true,swaps%240==0);
    mfdScope()=false;
    twilightView()=false;
    claimed=world=false;
}
void shutdown() {
    onSwap();
    if (code) summary();
    claims()={};
    tracing=false;
    logicalView=nullptr;
    fogCheck=nullptr;
    verifiedWorld=false;
    forceDockProtect=true;
    cutsceneBudget=0;
    playerView={};
    yardCount=yardMask=0;
    totals={};
    npcTotals={};
    reasons={};
    for (auto& o:occupied) o={};
    mfd={};
    mfdScope()=false;
    miniatureInstance={};
    memset(lookups,0,sizeof lookups);
    failureCount=unrecovered=0;
    memset(failures,0,sizeof failures);
    swaps=0;
    memset(lodHistory,0,sizeof lodHistory);
    while (installed) {
        if (!patch(sites[installed-1],nullptr)) return;
        --installed;
    }
    if (code) VirtualFree(code,0,MEM_RELEASE);
    code=nullptr;
    const bool currentContext=context && context==wglGetCurrentContext();
    auto clear=[currentContext](Slot& slot) {
        if (slot.path && currentContext) slot.mesh.release();
        slot={};
    };
    for (auto& t:lightTables) {
        if (currentContext && t.texture) glDeleteTextures(1,&t.texture);
        t={};
    }
    for (auto& slot:cache) clear(slot);
    for (auto& slot:miniatures) clear(slot);
    meshProgram.release();
    std::vector<uint8_t>().swap(staging);
    tick=0;
    cadence::performance()={};
    context=nullptr;
    owner=0;
}
}
