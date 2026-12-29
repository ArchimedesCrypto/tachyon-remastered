// SPDX-License-Identifier: LGPL-2.1-or-later
#include "engine_render.h"
#include "layout.h"
#include "engine_catalog.h"
#include <bcrypt.h>
#include <cstdio>
#include <cstdlib>
#include <memory>

namespace engine_bridge {
namespace {
using Word = unsigned;
static_assert(sizeof(void*)==4,"x86 only");
constexpr char pin[]="59f7a2a1fc362ee3ced8b7bacf9be7219fe6d39ca681f9b86d8ed994a12f14eb";
enum Event { Dispatch, Scene, Single, Model, Alternate, Basis, Multipart, Queue, Flush, Leave };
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
    {0x4babf0,6,"f7e1ddc44f06446b342c0024edaa6a08964fca5ce4a8ed7e484f888c0ff81aa0"}
};

bool matches(const void* data,Word size,const char* expected) {
    BCRYPT_ALG_HANDLE alg=nullptr;
    BYTE hash[32];
    if (BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)<0) return false;
    auto status=BCryptHash(alg,nullptr,0,(PUCHAR)data,size,hash,sizeof hash);
    BCryptCloseAlgorithmProvider(alg,0);
    if (status<0) return false;
    char hex[65];
    for (int j=0;j<32;j++) sprintf_s(hex+2*j,65-2*j,"%02x",hash[j]);
    return !strcmp(hex,expected);
}

using File=std::unique_ptr<FILE,decltype(&fclose)>;
bool env(const char*,const char*);
bool compatible(Word base,const BYTE* data,Word length,const char* digest) {
    return base==0x400000 && !env("TACHYON_ENGINE_BRIDGE","0") && matches(data,length,digest);
}

bool verified() {
    // The host reserves only 64 KiB for the entire thread stack.
    static wchar_t path[32768];
    DWORD n=GetModuleFileNameW(nullptr,path,_countof(path));
    if (env("TACHYON_ENGINE_BRIDGE","0") || !n || n>=_countof(path) || Word(GetModuleHandleW(nullptr))!=0x400000) return false;
    File f(_wfopen(path,L"rb"),fclose);
    constexpr Word length=1454080;
    std::vector<BYTE> data(length+1);
    return f && fread(data.data(),1,data.size(),f.get())==length &&
        compatible(Word(GetModuleHandleW(nullptr)),data.data(),length,pin);
}

Resolver resolver=nullptr;
namespace catalog=engine_catalog;
struct Slot {
    const char* path;
    uint64_t used;
    bool pinned;
    Resident mesh;
};
Slot cache[12]{};
static_assert(_countof(cache)==_countof(claims().paths),"claim capacity");
uint64_t tick=0;
Word replacements=0,suppressed=0,fallback=0,summaries=0;


// Match the near packet bounds to the assembled OCF bounds, using the
// same RAW axes and binary divisor as engine_catalog.calibrate. The
// packet origin is not generally the centre of the assembly.
struct Calibration { const char* study; float scale[3],offset[3]; };
constexpr Calibration frames[]={
    {"atlantic_casino",{159.681697f,159.920052f,160.210922f},{0.000597067261f,-1.88665955f,-1.15909264f}},
    {"asteroid_city_tunnel",{49.3728295f,50.0775779f,49.8918244f},{-1.47922138f,-1.63670699f,-0.312575768f}},
    {"bora_destroyer",{16.000066f,16.0001535f,16.0000336f},{-9.67377551e-06f,-1.3011544e-05f,5.90660622e-05f}},
    {"bora_frigate",{16.0000753f,16.0001641f,16.0000514f},{4.42857977e-06f,1.21655916e-05f,-0.000142228609f}},
    {"bora_carrier",{32.0000772f,32.0002515f,32.0000427f},{7.43879378e-07f,-1.67721206e-06f,-5.06778737e-06f}},
    {"bora_cruiser",{32.0002885f,32.000146f,32.0000426f},{-1.04263234e-05f,-4.68420157e-06f,1.87481781e-05f}},
    {"bora_minelayer",{16.0001158f,16.0001927f,16.0000484f},{-1.28210906e-06f,5.66107136e-06f,0.000160533949f}},
    {"singularity_array",{160.029276f,159.562429f,160.026074f},{0.0108041842f,0.0716902697f,-0.403886146f}},
    {"cassitor_station",{160.000001f,159.775281f,156.350836f},{-0.00226395067f,0.000572377265f,-3.02716494f}},
    {"colony_station",{159.607006f,159.564965f,158.973479f},{0.0216660771f,5.03909673f,-1.12539372f}},
    {"deliverance",{16.0000753f,16.0001641f,16.0000514f},{4.42857977e-06f,1.21655916e-05f,-0.000142228609f}},
    {"armon_patroli",{8.0000064f,8.00001009f,8.0000025f},{-1.52038757e-09f,123.499977f,-1.85406472e-05f}},
    {"galspan_carrier",{32.0000843f,32.0002415f,32.0000473f},{-2.3853786e-05f,3.04575101e-06f,0.000490564358f}},
    {"zeus_carrier",{24.035265f,17.6464834f,21.9947559f},{6.33800016f,-1.59749935f,-117.680782f}},
    {"galspan_cruiser",{32.0000884f,32.0002063f,32.0000494f},{5.30640494e-06f,1.44444317e-05f,2.07770161e-05f}},
    {"galspan_destroyer",{16.0000754f,16.0001522f,16.000033f},{-5.79169143e-06f,-1.02961132e-05f,5.05034467e-05f}},
    {"ibis",{16.000142f,16.0002078f,16.0000443f},{3.85700238e-06f,-1.50739593e-05f,5.05505551e-05f}},
    {"galspan_miner",{8.00010375f,8.00016684f,8.00003278f},{-2.18510126e-06f,5.68611107e-06f,0.000263057235f}},
    {"ganymede_station",{160.147635f,159.896252f,160.183265f},{-0.000197649889f,-1.44247745f,-1.00518311f}},
    {"minelayer_vessel",{9.99999991f,10.1019784f,10.053907f},{1.91351376e-06f,-1.61254463f,-9.5744749e-07f}},
    {"credit_dropoff",{4.97409438f,4.03407615f,4.97409438f},{-0.00622558594f,-0.914398193f,-0.0229784596f}},
    {"gun_platform",{20.6569054f,8.31993746f,20.1567119f},{-14.1859741f,252.004245f,-9.94557305f}},
    {"baron_hajod_station",{159.372202f,159.904935f,161.113733f},{2.30374616f,-24.8638931f,-1.08596085f}},
    {"halley_research",{159.564593f,160.004367f,159.66185f},{6.36996497f,5.94843875f,-1.6980488f}},
    {"heavy_freighter",{4.00015941f,4.00022808f,4.00003693f},{-1.8090127e-07f,-5.16283916e-07f,-8.43216795e-05f}},
    {"light_freighter",{2.0000844f,2.0002021f,2.00004528f},{-3.9214115e-06f,-8.71683773e-05f,0.000335844911f}},
    {"tern",{4.60799253f,2.2096716f,2.96886418f},{0.0974761977f,3.87360577f,-3.36429104f}},
    {"luxury_liner",{16.00025f,16.0000892f,16.0000579f},{-2.14221649e-06f,-0.000138036902f,-4.14964833e-05f}},
    {"haven",{16.0002284f,16.0002063f,16.0000553f},{0,-4.19014969e-06f,3.23656154e-05f}},
    {"medical_facility",{158.442455f,158.292322f,161.409195f},{-4.92770229f,-3.00962227f,1.00783768f}},
    {"mira_vista_shipyard",{159.776613f,159.790349f,159.34704f},{-0.0392529737f,7.92269695f,-0.721198791f}},
    {"mad_pirate_station",{158.752096f,159.948832f,160.025474f},{-0.682942687f,0.0468342654f,-0.000416503415f}},
    {"redship_casino",{159.386122f,160.000003f,160.014682f},{5.00558668f,0.208971871f,-1.71941636e-06f}},
    {"tunnel_asteroid",{31.5292365f,20.1134109f,39.6249197f},{5.39828585f,89.8094788f,50.8188139f}},
    {"bora_station",{128.092833f,128.331629f,128.20283f},{2.3402739f,-0.641067567f,-3.27355376f}},
    {"sol_starbase",{31.9782779f,31.9782784f,31.9509573f},{1.52380732e-05f,0.728896899f,-1.52795044e-05f}},
    {"frontier_starbase",{159.3957f,159.876576f,159.999996f},{-0.203607572f,3.00748664e-05f,-0.270037389f}},
    {"galspan_station",{32.0255212f,31.9716168f,32.0880664f},{2.30828952e-05f,-1.68729286f,1.76054676f}},
    {"mystery_starbase",{159.881235f,159.989378f,157.858251f},{-0.0762537805f,33.6167576f,0.319213803f}},
    {"alpha_starbase",{166.610195f,166.67276f,166.548892f},{1.70947302f,-0.184653223f,0.000959114968f}},
    {"science_vessel",{8.00013108f,8.00007741f,8.00003777f},{-2.5001074e-10f,7.6399153e-06f,0.000142883077f}},
    {"orbital_shipyard",{159.743504f,159.98746f,159.966291f},{1.57525376f,-0.420103986f,0.0366214756f}},
    {"starbase_tower",{159.443075f,159.910467f,159.443074f},{-0.000289645655f,-0.00026689084f,-0.456807509f}},
    {"star_patrol_capital",{32.0000098f,32.0000137f,32.0000011f},{3.09531888e-06f,8.10662911e-07f,-4.61630967e-07f}},
    {"tycho_brahe",{8.00012904f,8.00011239f,8.00003518f},{-1.34138563e-08f,-1.66911354e-05f,1.05285432e-05f}},
    {"valiant_fighter",{16.0000041f,16.0000079f,16.0000022f},{2.0439508e-07f,6.56869043e-06f,-7.76492992e-06f}},
};
static_assert(_countof(frames)==catalog::MULTI_PAK_COUNT,"assembly calibration");

Slot* load(const char* path) {
    Slot* victim=nullptr;
    for (auto& slot:cache) {
        if (slot.path && !strcmp(slot.path,path)) {
            slot.used=++tick;
            return &slot;
        }
        if (!slot.pinned && (!victim || slot.used<victim->used)) victim=&slot;
    }
    if (!victim) return nullptr;
    shape::Model model{};
    {
        File f(fopen(path,"rb"),fclose);
        if (!f || fseek(f.get(),0,SEEK_END)) return nullptr;
        long n=ftell(f.get());
        if (n<=0 || n>long(shape::limit+sizeof(shape::Header))) return nullptr;
        rewind(f.get());
        std::vector<BYTE> bytes(n);
        if (fread(bytes.data(),1,n,f.get())!=size_t(n) ||
            !shape::parse(bytes.data(),n,model)) return nullptr;
    }
    if (victim->path) victim->mesh.release();
    victim->path=nullptr;
    victim->used=0;
    if (!victim->mesh.upload(model)) return nullptr;
    victim->path=path;
    victim->used=++tick;
    return victim;
}

bool single(const catalog::Entry& e,Asset& result) {
    auto slot=load(e.packFile);
    if (!slot) return false;
    result={};
    result.mesh=&slot->mesh;
    for (int j=0;j<9;++j) result.axes[j]=e.basis[3*(j%3)+j/3];
    memcpy(result.offset,e.offset,sizeof result.offset);
    return true;
}

enum Context { Unknown,MainWorld,SingleObject,DirectModel };
struct Capture {
    Context context;
    Word object,category,descriptor;
    char name[32];
    Instance instance;
    bool ready,decided,accepted;
};
Capture current{};
Instance pending[512];
Word count=0,drawn=0,generation=0,owner=0,traceBudget=0;
bool active=false,world=false,claimed=false;
HGLRC context=nullptr;

bool admit(const Instance& i) {
    for (Word j=0;j<count;j++) {
        const auto& p=pending[j];
        if (p.viewGen==i.viewGen && p.objectPtr==i.objectPtr) return p.modelPtr==i.modelPtr;
    }
    if (count==_countof(pending) || !valid(i)) return false;
    pending[count++]=i;
    for (auto& slot:cache) if (&slot.mesh==i.asset.mesh) {
        if (!slot.pinned) claims().paths[claims().count++]=slot.path;
        slot.pinned=true;
    }
    ++replacements;
    claimed=true;
    return true;
}

// A shared root must complete a retail discovery pass before takeover.
// Retain only identity evidence across consecutive frames of the same
// view. Never cache camera transforms or use a child as the assembly pose.
struct AssemblyTrack {
    Word object,model;
    catalog::OwnerMask mask;
    int selected;
    bool accepted;
    Instance root;
    const catalog::Entry* entry;
};
AssemblyTrack tracks[512]{},previous[512]{};
Word tracked=0,prior=0,view=0;

int identify(const catalog::OwnerMask& mask) {
    int found=-1;
    for (int j=0;j<catalog::OCF_COUNT;++j) if (mask.bits[j/64]&(uint64_t(1)<<(j%64))) {
        if (found>=0) return -1;
        found=j;
    }
    return found;
}

bool submitAssembly(AssemblyTrack& t) {
    auto& i=t.root;
    const auto& e=*t.entry;
    for (const auto& a:catalog::assemblies) {
        if (strcmp(a.ocf,catalog::ocfs[t.selected]) ||
            catalog::parts[a.first].pak!=&e-catalog::entries) continue;
        for (auto& frame:frames) if (!strcmp(frame.study,a.study)) {
            auto slot=load(a.packFile);
            if (!slot) break;
            auto v=frame.scale;
            i.asset={0,{v[0],0,0,0,0,v[1],0,-v[2],0},{},&slot->mesh};
            memcpy(i.asset.offset,frame.offset,sizeof frame.offset);
            t.accepted=admit(i);
            return t.accepted;
        }
    }
    return false;
}

bool assembly(Capture& c,const catalog::Entry& e) {
    auto& i=c.instance;
    const auto mask=catalog::owners[&e-catalog::entries];
    for (Word j=0;j<tracked;++j) {
        auto& t=tracks[j];
        if (t.object!=i.objectPtr) continue;
        for (int k=0;k<2;++k) t.mask.bits[k]&=mask.bits[k];
        if (t.selected<0 || !(t.mask.bits[t.selected/64]&(uint64_t(1)<<(t.selected%64)))) {
            t.selected=-1;
            return false;
        }
        if (e.kind==catalog::LaunchBay) return false;
        if (!t.accepted && t.entry->kind==catalog::LaunchBay) {
            if (!submitAssembly(t)) t.selected=-1;
        }
        return t.accepted;
    }
    if (tracked==_countof(tracks)) return false;
    auto& t=tracks[tracked++];
    t={i.objectPtr,i.modelPtr,mask,-1,false,i,&e};
    if (!(e.flags&catalog::Root)) return false;
    t.selected=identify(mask);
    if (t.selected<0) for (Word j=0;j<prior;++j) {
        const auto& old=previous[j];
        if (old.object==t.object && old.model==t.model) {
            int id=identify(old.mask);
            if (id>=0 && (mask.bits[id/64]&(uint64_t(1)<<(id%64)))) {
                t.selected=id;
                t.mask=old.mask;
            }
            break;
        }
    }
    if (t.selected<0 || e.kind==catalog::LaunchBay) return false;
    return submitAssembly(t);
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

bool replace(Capture& c) {
    auto& i=c.instance;
    const auto e=catalog::find(c.name);
    if (c.context==SingleObject && (!e || e->kind!=catalog::SingleFlyable || !hangar(i))) return false;
    if (c.context!=MainWorld && c.context!=SingleObject) return false;
    if (e && e->kind>=catalog::MultiPartUnique) return assembly(c,*e);
    return resolveModel(c.name,i.asset) && valid(i) &&
        (i.asset.mesh || glIsList(i.asset.list)) && admit(i);
}

template<class T> T read(Word addr) { return *reinterpret_cast<const T*>(addr); }
void capture(Word desc) {
    auto& c=current;
    c.ready=false;
    if (!desc || desc!=c.descriptor) return;
    __try {
        auto& i=c.instance;
        i.objectPtr=c.object;
        i.viewGen=generation;
        i.modelPtr=read<Word>(desc+0x40);
        if (!i.modelPtr) return;
        for (Word j=0;j<sizeof c.name;j++) {
            char ch=read<char>(i.modelPtr+0x70+j);
            if (!ch) { c.name[j]=0; break; }
            if (j==31 || ch<32 || ch>126) return;
            c.name[j]=ch;
        }
        float unit=read<float>(0x666aec);
        if (unit!=1.f/65536 || read<float>(0x55f238)!=65536) return;
        for (int j=0;j<3;j++) i.pos[j]=read<int>(desc+0x28+4*j)*unit;
        memcpy(i.mat,(void*)0x62c100,sizeof i.mat);
        i.cx=read<float>(0x6b082c);
        i.cy=read<float>(0x6b0830);
        i.focal=float(read<int>(0x6b0834));
        i.nearZ=unit*read<int>(0x666ae4);
        i.farZ=unit*read<int>(0x666ae8);
        c.ready=(c.context==MainWorld && c.category<3) || c.context==SingleObject;
    } __except(EXCEPTION_EXECUTE_HANDLER) { c.ready=false; }
}

void trace(const Capture& c) {
    if (!traceBudget) return;
    --traceBudget;
    File f(fopen("OpenGLid.log","a"),fclose);
    if (!f) return;
    const auto& i=c.instance;
    const char* names[]={"Unknown","MainWorld","SingleObject","DirectModel"};
    fprintf(f.get(),"Bridge: ctx=%s obj=%08x pak=%.31s model=%08x suppress=%d view=%u lens=%g,%g,%g\n",
        names[c.context],c.object,c.name,i.modelPtr,c.accepted,generation,i.cx,i.cy,i.focal);
}

// pushad order, then saved flags, event slot and original stack.
struct Registers { Word edi,esi,ebp,esp,ebx,edx,ecx,eax,flags,event,stack[6]; };
bool observe(const Registers& r) {
    auto& c=current;
    switch (r.event) {
    case Scene:
        onFlush();
        count=drawn=0;
        ++generation;
        tracked=0;
        if (++view>1) prior=0;
        world=true;
        c={};
        break;
    case Dispatch:
        c={};
        c.context=world ? MainWorld : Unknown;
        c.object=r.eax;
        c.category=r.ebp;
        break;
    case Leave: c={}; break;
    case Single:
        // This call establishes its own camera, even if the shipyard
        // reuses the physical object for a different selection.
        onFlush();
        count=drawn=0;
        ++generation;
        c={};
        c.context=SingleObject;
        c.object=r.stack[1];
        break;
    case Model: case Alternate:
        if (!c.object || (r.stack[0]==0x486119 && c.context!=SingleObject)) c.context=DirectModel;
        c.descriptor=r.stack[1];
        c.ready=c.decided=c.accepted=false;
        c.instance={};
        c.name[0]=0;
        break;
    case Basis: case Multipart:
        if (!c.decided) capture(r.edi);
        break;
    case Queue:
        // The previous argument block still contains the descriptor. A
        // single PAK may have many internal parts, all sharing this root.
        if (!c.descriptor || r.stack[5]!=c.descriptor) return false;
        if (!c.decided) {
            c.decided=true;
            c.accepted=active && c.ready && context && context==wglGetCurrentContext() &&
                replace(c);
            if (!c.accepted) ++fallback;
            trace(c);
        }
        if (c.accepted) ++suppressed;
        return c.accepted;
    case Flush:
        onFlush();
        if (c.context==SingleObject) c={};
        break;
    }
    return false;
}

BYTE* code=nullptr;
Word installed=0, resume[Leave+1];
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
    for (auto& s:sites) {
        SIZE_T n=0;
        if (!ReadProcessMemory(GetCurrentProcess(),(void*)s.address,s.saved,s.length,&n) ||
            n!=s.length || !matches(s.saved,s.length,s.digest)) return false;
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
        if (j==Queue) {
            // Caller owns all arguments and discards the result. Only the
            // stock path should reserve queue space or count submitted faces.
            Word delta;
            memcpy(&delta,s.saved+1,4);
            branch(p,s.address+5+delta,0xe8);
            p+=5;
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
    if (!name || !*name) return false;
    if (resolver) { result={}; return resolver(name,result); }
    const auto e=catalog::find(name);
    if (!e || e->kind>catalog::SingleWorld || !context || context!=wglGetCurrentContext()) return false;
    if (single(*e,result)) return true;
    for (auto& v:catalog::variants) if (!strcmp(v.pak,e->pak) && single(v,result)) return true;
    return false;
}

void init() {
    if (code) return;
    try {
        if (!verified()) return;
        owner=GetCurrentThreadId();
        context=wglGetCurrentContext();
        active=!env("TACHYON_ENGINE_BRIDGE","observe");
        traceBudget=(!active || env("TACHYON_BRIDGE_TRACE","1") ||
            GetFileAttributesA("LabBridge.trace")!=INVALID_FILE_ATTRIBUTES) ? 512 : 0;
        if (!attach()) { shutdown(); return; }
        summaries=traceBudget;
    } catch (...) { shutdown(); }
}

void onFlush() {
    if (drawn==count || context!=wglGetCurrentContext()) return;
    presentation::WorldView view(false,true);
    while (drawn<count) draw(pending[drawn++]);
}
bool replaced() { return claimed; }
void onSwap() {
    if (!code) return;
    onFlush();
    ++generation;
    current={};
    count=drawn=0;
    prior=view==1 ? tracked : 0;
    memcpy(previous,tracks,prior*sizeof(AssemblyTrack));
    view=tracked=claims().count=0;
    Word residents=0;
    for (auto& slot:cache) {
        slot.pinned=false;
        if (slot.path) ++residents;
    }
    if (summaries && (replacements || fallback)) {
        --summaries;
        File f(fopen("OpenGLid.log","a"),fclose);
        if (f) fprintf(f.get(),"Bridge: active=%d replaced=%u suppressed=%u fallback=%u lru=%u\n",
            active,replacements,suppressed,fallback,residents);
    }
    replacements=suppressed=fallback=0;
    claimed=world=false;
}
void shutdown() {
    onSwap();
    active=false;
    while (installed) {
        if (!patch(sites[installed-1],nullptr)) return;
        --installed;
    }
    if (code) VirtualFree(code,0,MEM_RELEASE);
    code=nullptr;
    for (auto& slot:cache) {
        if (slot.path && context==wglGetCurrentContext()) slot.mesh.release();
        slot.path=nullptr;
        slot.used=0;
    }
    prior=0;
    context=nullptr;
    owner=0;
}
}
