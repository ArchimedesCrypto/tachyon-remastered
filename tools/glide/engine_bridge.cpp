// SPDX-License-Identifier: LGPL-2.1-or-later
#include "engine_render.h"
#include "layout.h"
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
struct Builtin {
    const char *name,*path;
    float axes[9], offset[3];
    Resident mesh;
};
// Standalone subset of the studio catalog, transposed for GL columns.
Builtin ships[]={
    {"ORION.PAK","LabShape.pack",
        {1.07431781f,0.00246715802f,0.00589166163f,
         -0.00581209036f,-0.0499589741f,1.08072877f,
         0.00276791491f,-1.08548796f,-0.0501640886f},
        {0.987181664f,-0.465023845f,-0.226983175f},{}},
    {"WASP.PAK","LabSable.pack",
        {0.604827821f,0,-0.0010374944f,
         0.00100073696f,-0.00509919366f,0.583399296f,
         -9.09371465e-06f,-0.606530905f,-0.00530136004f},
        {-0.00554598356f,-0.331525207f,0.137796998f},{}},
    {"BLADE.PAK","LabPegasusHull.pack",
        {0.765757978f,0,0,
         0,-0.0352644399f,1.15146375f,
         0,-0.766952038f,-0.0234884806f},
        {-0.00186157227f,-0.634447098f,0.325338632f},{}}
};
void load(Builtin& ship) {
    File f(fopen(ship.path,"rb"),fclose);
    if (!f || fseek(f.get(),0,SEEK_END)) return;
    long n=ftell(f.get());
    if (n<=0 || n>long(shape::limit+sizeof(shape::Header))) return;
    rewind(f.get());
    std::vector<BYTE> bytes(n);
    shape::Model model;
    if (fread(bytes.data(),1,n,f.get())==size_t(n) && shape::parse(bytes.data(),n,model))
        ship.mesh.upload(model);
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
    claimed=true;
    return true;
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
        c.ready=c.context==MainWorld && c.category<3;
    } __except(EXCEPTION_EXECUTE_HANDLER) { c.ready=false; }
}

void trace(const Capture& c) {
    if (!traceBudget) return;
    --traceBudget;
    File f(fopen("OpenGLid.log","a"),fclose);
    if (!f) return;
    const auto& i=c.instance;
    auto m=i.mat;
    const char* names[]={"Unknown","MainWorld","SingleObject","DirectModel"};
    fprintf(f.get(),"Bridge: ctx=%s obj=%08x pak=%.31s pos=%g,%g,%g mat=%g,%g,%g,%g,%g,%g,%g,%g,%g suppress=%d view=%u category=%u\n",
        names[c.context],c.object,c.name,i.pos[0],i.pos[1],i.pos[2],m[0],m[1],m[2],m[3],
        m[4],m[5],m[6],m[7],m[8],c.accepted,generation,c.category);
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
        c={};
        c.context=SingleObject;
        c.object=r.stack[1];
        break;
    case Model: case Alternate:
        if (!c.object || r.stack[0]==0x486119) c.context=DirectModel;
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
            auto& i=c.instance;
            c.accepted=active && c.ready && context && context==wglGetCurrentContext() &&
                resolveModel(c.name,i.asset) && valid(i) && glIsList(i.asset.list) && admit(i);
            trace(c);
        }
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
    if (resolver) return resolver(name,result);
    if (!_stricmp(name,"SABLE.PAK")) name="WASP.PAK";
    for (auto& ship:ships) if (!_stricmp(ship.name,name) && ship.mesh.list) {
        result.list=ship.mesh.list;
        memcpy(result.axes,ship.axes,sizeof result.axes);
        memcpy(result.offset,ship.offset,sizeof result.offset);
        return true;
    }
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
        if (active && context && !resolver) for (auto& ship:ships) load(ship);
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
    claimed=world=false;
}
void shutdown() {
    active=false;
    onSwap();
    while (installed) {
        if (!patch(sites[installed-1],nullptr)) return;
        --installed;
    }
    if (code) VirtualFree(code,0,MEM_RELEASE);
    code=nullptr;
    for (auto& ship:ships) ship.mesh.release();
    context=nullptr;
    owner=0;
}
}
