// SPDX-License-Identifier: LGPL-2.1-or-later
// Opaque finish choices for hangars, docking structures and hulls.
// These are material keys. Several vessels can share the same finish.
#pragma once
#include "plates.h"

namespace yard {
enum Finish { None, Apron, Flank, Workshop, Line, Hatch, Bridge, Deck, Bay, Lock,
              Frame, Habitat, Truss, Vault, Armor, Promenade, Service, Shell, Trim, Inset,
              Pad, Bulkhead, Rail, Crate, Shutter, Conduit, Scaffold, Count };
struct Key { uint64_t tag; unsigned width,height; Finish finish; };
constexpr uint64_t singleShadow=0x0830fccd8dbde9f1ULL;
inline bool shadow(const materials::Key& k,long n) {
    return n>=2 && n<=8 && k.format==2 &&
           (k.tag==0x4b77191f1ef2d154ULL || k.tag==singleShadow) &&
           !k.palette && k.width==128 && k.height==128;
}
// Europa's long deck and lock use many repeats on a single span. During
// launch the visible interval alone can run from 11.2 to 13.7.
inline bool coordinates(Finish finish,double u0,double u1,double v0,double v1) {
    double bound=(finish==Deck || finish==Lock || finish>=Pad) ? 32. :
                 (finish==Frame || finish==Bridge) ? 16. : 8.;
    return u0>=-bound && u1<=bound && v0>=-bound && v1<=bound && u0<=u1 && v0<=v1;
}
// First Fringe berth. These surfaces are independent of the selected airframe.
constexpr Key set_84e3470c[]={
    {0xd4eec5be6be805beULL,128,128,Scaffold},
    {0x1982bfd6616bcb6fULL,256,256,Pad},
    {0xe5d6ca93e2c14f35ULL,128,128,Bulkhead},
    {0xf6bcd101b0ae295aULL,128,64,Bulkhead},
    {0x4bade00e2b20d3ccULL,128,64,Scaffold},
    {0x2c75f583a1cf27ebULL,64,64,Shutter},
    {0xb46799767eee43feULL,64,64,Shutter},
    {0xbcd34042ae7056b4ULL,32,32,Rail},
    {0x91ed54e80923e4a8ULL,32,32,Crate},
    {0x830a20a8405352eaULL,64,64,Crate},
    {0x9326e95accc47850ULL,32,32,Rail},
    {0xa815b2566cb3b62aULL,64,64,Conduit},
    {0x49416a2d7160d17aULL,32,32,Conduit},
    {0x4a6c2b1323a9f1f9ULL,128,128,Scaffold},
    {0x75e3b722059651a5ULL,64,128,Shutter},
    {0x836011000b1cc580ULL,64,64,Shutter},
    {0x2e35afb72a8cdd4aULL,64,64,Shutter},
    {0x4ebc5d36f4e309e8ULL,128,128,Bulkhead},
    {0x3c1c1b8d2e549cc9ULL,128,64,Bulkhead},
    {0x83089b8bab777877ULL,32,64,Conduit},
    {0x5e197f9a57aa0bebULL,128,128,Scaffold},
    {0x20e0c71865eba30eULL,128,64,Conduit}
};
constexpr Key set_3991728c[]={
    {0xf430d6a826b9a1b2ULL,64,64,Armor},
    {0x016d9ea774ee2e43ULL,64,32,Promenade},
    {0x1d018c680c3a9165ULL,32,32,Armor},
    {0x6b7ceb302b68fff7ULL,32,32,Armor},
    {0x530b0aa9f39a9a0fULL,32,32,Armor},
    {0x80997f964c21aa27ULL,64,16,Service},
    {0x74eabe9d0d18009aULL,64,16,Service},
    {0x988421ded6027263ULL,32,8,Service},
    {0xb510369987ea88a5ULL,32,16,Armor},
    {0xab0a652eee17ec09ULL,32,8,Service},
    {0xe6ac2f83ae5da6fbULL,32,8,Service},
    {0x73cd669da1bc7af9ULL,32,16,Armor},
    {0x0b37deb0ac96c76aULL,64,32,Promenade},
    {0x1a0ba607b3d9bea7ULL,64,32,Promenade},
    {0xc197ba6f351e8d28ULL,32,8,Service},
    {0x807ed0a0b1bdeef4ULL,4,16,Service},
    {0xdadcc43dd3bd926eULL,8,4,Service},
    {0x6bb77f26007e196eULL,16,16,Armor},
    {0x471b66b12b75897dULL,16,16,Armor},
    {0x4d12e3bf23723d58ULL,16,8,Armor},
    {0x45c01da9a4da9072ULL,16,4,Service},
    {0x1d4f27469e6eca9eULL,64,16,Service},
    {0x66b7a8426ba86a1eULL,128,64,Promenade},
    {0x9ee40079c259cc0fULL,64,32,Promenade},
    {0x2c5b330183061465ULL,64,32,Promenade},
    {0xe5c4cb67cbc625d7ULL,64,64,Armor},
    {0x5cf5c1b085a5faefULL,64,32,Promenade},
    {0x95a76dd9f0571045ULL,32,128,Service},
    {0x16630f8870a95dc7ULL,64,32,Promenade},
    {0xf854b90040580cf0ULL,128,64,Promenade},
    {0xaca506adba3f6e78ULL,64,16,Service},
    {0x041aa13b6274f720ULL,64,64,Armor},
    {0xaec2c6675a3774beULL,16,4,Service},
    {0x09f1b1cb2888b8e7ULL,16,16,Armor},
    {0xa3f186a741d9a088ULL,64,32,Promenade},
    {0x9b800add5b4a9332ULL,32,16,Promenade},
    {0x5ac71b9eeaa98cf8ULL,16,8,Promenade},
    {0xa98f387dd604e460ULL,16,16,Armor},
    {0x6f58f5b0944f6b0dULL,8,16,Service},
    {0x5a2e0ae72a5e5898ULL,16,8,Promenade},
    {0x69fe0ebd4f620edbULL,16,8,Promenade},
    {0xaecf6d4e0a529685ULL,32,32,Armor},
    {0x5dc81b04181cbe70ULL,32,16,Promenade},
    {0x6c98cf9b3aa8a2a3ULL,32,32,Armor},
    {0x8912fad9fa9a105aULL,8,8,Armor},
    {0x7f3764ea0792f411ULL,8,8,Armor},
    {0x30b1b28ff56fe4e1ULL,32,16,Promenade},
    {0xb26458a6981b9258ULL,4,8,Service},
    {0xda3778aa51e10606ULL,8,8,Armor},
    {0x659d63b06f92e807ULL,8,8,Armor},
    {0x0d2a06276c2d56f7ULL,8,8,Armor},
    {0x35ea3d960f425cd9ULL,4,8,Service},
    {0xb398e00db78a5690ULL,16,64,Service},
    {0x50a9f4ddbe9cb46bULL,32,16,Promenade}
};
constexpr Key set_1f4761ac[]={
    {0x253d07628b005d49ULL,16,32,Shell},
    {0x4a600d3102ed5ee3ULL,32,8,Trim},
    {0xbe4031c69d9a2d01ULL,16,32,Shell},
    {0xe9b6c538f96d0a1eULL,16,16,Inset},
    {0xe59f8af8ca9ee7cfULL,16,32,Shell},
    {0x6cfb604a7fd2be98ULL,32,32,Shell},
    {0x4886427de529dd4aULL,16,16,Inset},
    {0xbe5ebc934e1ded05ULL,16,16,Inset},
    {0x21e53807528b5afaULL,16,16,Inset},
    {0xdb08c8fbce3847fcULL,8,16,Shell},
    {0xdce8974c0e647601ULL,16,4,Trim},
    {0xc79c6a0c736c2cb4ULL,32,64,Shell},
    {0xe7436a9fa41e3a3dULL,32,32,Inset},
    {0x4a796d73ea6ae9f9ULL,128,128,Shell},
    {0xc2286bdb5fa95c85ULL,32,32,Inset},
    {0x4183c27a3b6c2f71ULL,32,32,Inset},
    {0x9b5f06042ac53219ULL,32,32,Inset},
    {0x02848d1c8011c75bULL,16,32,Shell},
    {0xd8d05185d8f95544ULL,32,8,Trim},
    {0x3d2c99520dbbf2d3ULL,32,64,Shell},
    {0xf5cad12988dd1124ULL,64,16,Trim},
    {0x7a8671e9d5e87059ULL,64,128,Shell}
};
constexpr Key set_1ca01373[]={
    {0xb5b36c55ab92608aULL,64,128,Frame},
    {0xcab68d8cc4924c1dULL,32,32,Frame},
    {0x5e4e35feb60cec2cULL,64,64,Frame},
    {0x774f57be09d20fb1ULL,64,128,Frame},
    {0xf9c5ed9ddb9e589cULL,64,128,Frame},
    {0xdd28e48d6b8462bcULL,128,64,Bridge},
    {0xfc9aed9ac7d12a16ULL,128,64,Bridge},
    {0xc954e67e13bf903dULL,256,256,Lock},
    {0x7a62be18b74052e8ULL,128,128,Bay},
    {0xc38512191660de88ULL,128,128,Bay},
    {0x31051525c0699c5eULL,64,64,Bay},
    {0x7d0ec9e8fcffeb0fULL,128,128,Bay},
    {0x95f1bfc945f77a0cULL,128,128,Deck},
    {0x8f753f01719953e1ULL,128,256,Lock},
    {0x86dedb16bd144140ULL,128,128,Deck},
    {0xfb925e033c8916a0ULL,128,256,Lock},
    {0x8a789118348366dcULL,64,64,Bay},
    {0xf05c36ae246a69f1ULL,256,256,Lock},
    {0x524c2ea8a31cae43ULL,128,256,Lock},
    {0x94865b4f95e7d4f1ULL,256,256,Lock}
};
constexpr Key set_f30cbfaf[]={
    {0xaf5ff974c0cc639fULL,64,128,Vault},
    {0xd8e688ad386e64bfULL,32,32,Vault},
    {0x64ec439a49ad594eULL,64,256,Truss},
    {0x1075cdde9b60ff66ULL,64,64,Truss},
    {0x9fb813b1d572965bULL,128,64,Habitat},
    {0xdc9bcc755ee5aeabULL,64,128,Habitat},
    {0x7be297e40364db24ULL,32,128,Truss},
    {0x745d101dc1b63270ULL,64,64,Truss},
    {0xa9e9e14e61866ee2ULL,128,256,Truss},
    {0xa342d6e72edbb5f5ULL,256,256,Habitat},
    {0x41a2c8435198d0baULL,128,256,Habitat},
    {0xa6bd7e0758f1f718ULL,256,128,Habitat},
    {0x4ab0451ffe3995bcULL,256,128,Habitat},
    {0x01a78962d5239effULL,64,64,Vault},
    {0x90fab139eb90f506ULL,128,128,Vault},
    {0xda03d6b923d695d4ULL,128,256,Vault},
    {0xb834edf87414efdcULL,256,256,Vault},
    {0xec459f40849e1d99ULL,128,128,Vault}
};
constexpr Key set_822e6927[]={
    {0x22bfbdc703c10f8cULL,128,16,Frame},
    {0xa82dcf3eae77ac43ULL,128,64,Frame},
    {0x5cc0d430cf836d1cULL,32,32,Frame}
};
constexpr Key set_8d1717b3[]={
    {0x12eedd36de9508e1ULL,256,256,Apron},
    {0xa44b7ac47305c944ULL,64,128,Flank},
    {0xd68cdd016c68ff3dULL,64,128,Flank},
    {0xebe5a1f0e33e6a02ULL,128,128,Workshop},
    {0xa0731daa7e04319aULL,128,128,Workshop},
    {0xdf4368a5ec5f1e69ULL,128,128,Workshop},
    {0x34a6b808766f5334ULL,64,32,Line},
    {0x044572a36dd2a408ULL,64,64,Line},
    {0x42d4412a6a4d95feULL,64,64,Line},
    {0xbc05c3a2d5392a3eULL,32,32,Line},
    {0x563fc1e69e85ed42ULL,128,64,Hatch},
    {0x991c3ca4233ad556ULL,128,64,Hatch}
};
template<unsigned N>
inline Finish match(const materials::Key& k,const Key (&keys)[N]) {
    for (const auto& key : keys)
        if (key.tag==k.tag && key.width==k.width && key.height==k.height) return key.finish;
    return None;
}
inline Finish identify(const materials::Key& k,long n) {
    if (k.format!=5 || n<1 || n>512) return None;
    switch(k.palette) {
    case 0x84e3470c: return match(k,set_84e3470c);
    case 0x3991728c: return match(k,set_3991728c);
    case 0x1f4761ac: return match(k,set_1f4761ac);
    case 0x1ca01373: return match(k,set_1ca01373);
    case 0xf30cbfaf: return match(k,set_f30cbfaf);
    case 0x822e6927: return match(k,set_822e6927);
    case 0x8d1717b3: return match(k,set_8d1717b3);
    default: return None;
    }
}
} // namespace yard
