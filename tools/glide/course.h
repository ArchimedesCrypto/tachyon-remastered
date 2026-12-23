// SPDX-License-Identifier: LGPL-2.1-or-later
// Training hardware. Identify the housing separately from the active lights.
#pragma once
#include "plates.h"

namespace course {
enum Role { None, Joint, Liner, Rail, Socket, PulseA, PulseB, PulseC, Rest, Count };
struct Surface {
    uint64_t tag;
    unsigned width,height;
    Role role;
};
constexpr unsigned paint=0x52f78938;
constexpr Surface surfaces[]={
    {0x01b06334db7da61eULL,64,64,Joint}, {0x4aeb2d10c42b2148ULL,64,64,Joint},
    {0x17c9f76078df808cULL,32,32,Joint},
    {0xaef3c307b84ebcf1ULL,64,128,Liner}, {0xaa34d7af5854ccddULL,32,64,Liner},
    {0x0b20924158aea7dcULL,8,32,Liner},
    {0x4ae459fcc50ac010ULL,64,64,Rail}, {0x226219a2641fa4c5ULL,8,32,Rail},
    {0x3852a4199f4e50d0ULL,128,32,Socket}, {0xd46c23c7ee1fbd02ULL,64,16,Socket},
    {0x6aa17c57dc77654dULL,32,8,Socket},
    // Three sizes for each illuminated phase, plus a shared dark interval.
    {0xa31433679e5f67c2ULL,128,128,PulseA}, {0xa2db945e85b7f665ULL,64,64,PulseA},
    {0x738f113e9911f4c9ULL,32,32,PulseA},
    {0x3b1cf28f9e981154ULL,128,128,PulseB}, {0x98a7dd5036082e43ULL,64,64,PulseB},
    {0x4633789563d2d5b2ULL,32,32,PulseB},
    {0x5544d4316ee6f76cULL,128,128,PulseC}, {0x4d451fdf8cc25c76ULL,64,64,PulseC},
    {0x31adabaae19d7558ULL,32,32,PulseC},
    {0x215c98bbd3e34825ULL,8,8,Rest}
};
inline Role identify(const materials::Key& k,long count) {
    if (k.palette!=paint || k.format!=5 || count<1 || count>256) return None;
    for (const auto& s:surfaces)
        if (k.tag==s.tag && k.width==s.width && k.height==s.height) return s.role;
    return None;
}
} // namespace course
