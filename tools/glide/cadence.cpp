// SPDX-License-Identifier: LGPL-2.1-or-later
#include "cadence.h"
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#pragma comment(lib,"psapi.lib")

namespace cadence {
namespace {
constexpr unsigned capacity=3600;
struct Memory {
    unsigned long long working,peak,committed,available,space;
    void measure() {
        PROCESS_MEMORY_COUNTERS_EX stats{};
        stats.cb=sizeof(stats);
        if (GetProcessMemoryInfo(GetCurrentProcess(),
                reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&stats),stats.cb)) {
            working=stats.WorkingSetSize;
            peak=stats.PeakWorkingSetSize;
            committed=stats.PrivateUsage;
        }
        MEMORYSTATUSEX system{};
        system.dwLength=sizeof(system);
        if (GlobalMemoryStatusEx(&system)) {
            available=system.ullAvailVirtual;
            space=system.ullTotalVirtual;
        }
    }
    void print(FILE* file,const char* name) const {
        std::fprintf(file,"%s\t%llu\t%llu\t%llu\t%llu\t%llu\n",
                     name,working,peak,committed,available,space);
    }
};

struct Capture {
    unsigned size=0, used=0;
    char token[17]{};
    Memory initial{};
    LARGE_INTEGER previous{},rate{},submitted{};
    LONGLONG swapTicks=-1;
} sample;
struct Interval { LONGLONG ticks,swap; bool enabled; };
Interval intervals[capacity]{};

bool start() {
    if (GetFileAttributesA("LabCadence.request")==INVALID_FILE_ATTRIBUTES) return false;
    auto* file=std::fopen("LabCadence.request","rb");
    if (!file) return false;
    char request[32]{};
    const size_t n=std::fread(request,1,sizeof(request),file);
    std::fclose(file);
    if (!DeleteFileA("LabCadence.request") || n<19 || n>21 || request[16]!=' ') return false;
    for (int i=0;i<16;++i)
        if (!request[i] || !std::strchr("0123456789abcdef",request[i])) return false;
    unsigned count=0;
    for (size_t i=17;i<n;++i) {
        if (request[i]<'0' || request[i]>'9') return false;
        count=count*10+unsigned(request[i]-'0');
    }
    if (count<30 || count>capacity) return false;
    std::memcpy(sample.token,request,16);
    sample.size=count;
    sample.initial.measure();
    return true;
}

void finish(const char* failure=nullptr) {
    char temp[56]{},ready[56]{};
    std::snprintf(temp,sizeof(temp),"LabCadence-%s.writing",sample.token);
    std::snprintf(ready,sizeof(ready),"LabCadence-%s.ready",sample.token);
    Memory last{};
    last.measure();
    FILE* file=std::fopen(temp,"wbx");
    if (file) {
        if (failure) std::fprintf(file,"failed\t%s\n",failure);
        else {
            std::fprintf(file,"cadence-2\t%u\t%lld\n",sample.size,sample.rate.QuadPart);
            sample.initial.print(file,"start");
            last.print(file,"end");
            for (unsigned i=0;i<sample.used;++i)
                std::fprintf(file,"%u\t%lld\t%u\t%lld\n",i+1,intervals[i].ticks,
                             unsigned(intervals[i].enabled),intervals[i].swap);
        }
        const int failed=std::ferror(file);
        if (std::fclose(file) || failed || !MoveFileA(temp,ready)) DeleteFileA(temp);
    }
    // Keep the strict cadence-2 interval file unchanged. Publish accumulated
    // renderer costs alongside the capture, outside the timed interval.
    if (!failure) if (auto* log=std::fopen("OpenGLid.log","a")) {
        performance().report(log);
        std::fclose(log);
    }
    sample={};
}
} // namespace

void cancel() {
    if (sample.size) finish("reset");
}

void beforeSwap() {
    if (sample.size && !QueryPerformanceCounter(&sample.submitted)) finish("clock");
}

void afterSwap() {
    if (!sample.size) return;
    LARGE_INTEGER returned{};
    if (!QueryPerformanceCounter(&returned) || sample.submitted.QuadPart<sample.previous.QuadPart ||
        returned.QuadPart<sample.submitted.QuadPart) {
        finish("clock");
        return;
    }
    sample.swapTicks=returned.QuadPart-sample.submitted.QuadPart;
}

void present(bool enabled) {
    if (!sample.size) {
        // Keep an idle laboratory driver free of per-frame file operations
        // for timing. The regular viewer never calls this survey path.
        static unsigned poll=0;
        if (poll++%8 || !start()) return;
        if (!QueryPerformanceFrequency(&sample.rate) || sample.rate.QuadPart<=0 ||
            !QueryPerformanceCounter(&sample.previous)) finish("clock");
        return;
    }
    LARGE_INTEGER now{};
    if (!QueryPerformanceCounter(&now) || now.QuadPart<=sample.previous.QuadPart) {
        finish("clock");
        return;
    }
    const auto elapsed=now.QuadPart-sample.previous.QuadPart;
    if (sample.swapTicks<0 || sample.swapTicks>elapsed) {
        finish("clock");
        return;
    }
    intervals[sample.used++]={elapsed,sample.swapTicks,enabled};
    sample.swapTicks=-1;
    sample.previous=now;
    if (sample.used==sample.size) finish();
}
} // namespace cadence
