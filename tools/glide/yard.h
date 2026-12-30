// SPDX-License-Identifier: LGPL-2.1-or-later
// Opaque finish choices for hangars, docking structures and hulls.
// These are material keys. Several vessels can share the same finish.
#pragma once
#include "plates.h"

namespace yard {
enum Finish { None, Apron, WallSlope, Beam, GrayEdge, DoorFrame, Bridge, Deck, Bay, Lock,
              Frame, Habitat, Truss, Vault, Armor, Promenade, Service, Shell, Trim, Inset,
              Pad, BayMetal, BayWindow, Crate, EdgeTop, EdgeTrim, PillarBase,
              Slipway, Gantry, Lightwell, Tenement, Casement, Radiator, Girder, Wreck, Salvage, Casing,
              Freight, Coupler, Stanchion, Mast, Diffuser,
              DoorLeaf, DoorEdge, TankCap, TankSide, LowerWall, LowerHatch, RoundVent,
              PadEdge, Pylon, RampPanel, Lamp, Stair, Shaft,
              PillarLamp, HubTank, HubCap, BayDoor, ShaftCross, ShaftEnd,
              RoundRamp, Screen, Count };
// Each table has one base palette. Other light sources must have been
// observed on that particular surface before they can use its finish.
enum Light { Base=0, Independence=1, Scrap=2 };
struct Key {
    uint64_t tag;
    unsigned width,height;
    Finish finish;
    unsigned lights=Base;
};
constexpr uint64_t singleShadow=0x0830fccd8dbde9f1ULL;
inline bool shadow(const materials::Key& k,long n) {
    return n>=2 && n<=8 && k.format==2 &&
           (k.tag==0x4b77191f1ef2d154ULL || k.tag==singleShadow) &&
           !k.palette && k.width==128 && k.height==128;
}
// Europa's long deck and lock use many repeats on a single span. During
// launch the visible interval alone can run from 11.2 to 13.7.
inline bool coordinates(Finish finish,double u0,double u1,double v0,double v1) {
    const bool wide=(finish>=Pad && finish<=Diffuser) || finish>=RoundVent;
    double bound=(finish==Deck || finish==Lock || wide) ? 32. :
                 (finish==Frame || finish==Bridge) ? 16. : 8.;
    return u0>=-bound && u1<=bound && v0>=-bound && v1<=bound && u0<=u1 && v0<=v1;
}
// HUBHANG. These surfaces are independent of the selected airframe.
constexpr Key set_84e3470c[]={
    {0xd4eec5be6be805beULL,128,128,BayMetal},
    {0x1982bfd6616bcb6fULL,256,256,Pad},
    {0xe5d6ca93e2c14f35ULL,128,128,BayWindow},
    {0xf6bcd101b0ae295aULL,128,64,EdgeTop},
    {0x4bade00e2b20d3ccULL,128,64,EdgeTrim},
    {0x2c75f583a1cf27ebULL,64,64,PillarBase},
    {0xb46799767eee43feULL,64,64,RoundVent},
    {0xbcd34042ae7056b4ULL,32,32,PadEdge},
    {0x91ed54e80923e4a8ULL,32,32,Crate},
    {0x830a20a8405352eaULL,64,64,Pylon},
    {0x9326e95accc47850ULL,32,32,RampPanel},
    {0xa815b2566cb3b62aULL,64,64,Lamp},
    {0x49416a2d7160d17aULL,32,32,Stair},
    {0x4a6c2b1323a9f1f9ULL,128,128,Shaft},
    {0x75e3b722059651a5ULL,64,128,PillarLamp},
    {0x836011000b1cc580ULL,64,64,HubTank},
    {0x2e35afb72a8cdd4aULL,64,64,HubCap},
    {0x4ebc5d36f4e309e8ULL,128,128,BayDoor},
    {0x3c1c1b8d2e549cc9ULL,128,64,ShaftCross},
    {0x83089b8bab777877ULL,32,64,ShaftEnd},
    {0x5e197f9a57aa0bebULL,128,128,RoundRamp},
    {0x20e0c71865eba30eULL,128,64,Screen}
};
constexpr Key set_3991728c[]={
    // Additional freighter surfaces seen on the Venetian near Farpost.
    {0x9e27d9b71c536758ULL,128,64,Freight},
    {0x069ca8961b59fb57ULL,128,64,Coupler},
    {0x3efb5649f4cabd67ULL,128,64,Freight},
    {0x88e702923a121365ULL,64,128,Freight},
    {0x995483344b1b0263ULL,64,64,Freight},
    {0x4fd5fcd77fdcde01ULL,128,128,Freight},
    {0x01e50deb5e8c2069ULL,128,64,Freight},
    {0xcc0373882399638eULL,64,32,Coupler},
    {0x91c5df2b22944032ULL,32,64,Coupler},
    {0xc1e9eed10835da36ULL,64,64,Coupler},
    {0xa97b3d0d0e93ca52ULL,32,32,Coupler},
    {0x5b332aef33564417ULL,32,32,Coupler},
    {0xdc49b98ea53c5b05ULL,64,32,Coupler},
    {0xf81cd842931a5a6aULL,64,32,Coupler},
    {0x00635b043299505cULL,64,32,Coupler},
    {0x7c17ab0daf7a7a1aULL,8,8,Stanchion},
    {0x5d319e07adb5f15fULL,16,8,Stanchion},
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
// AGTHANG. Keep the launch tunnel on its separate palette.
constexpr Key set_8d1717b3[]={
    {0x12eedd36de9508e1ULL,256,256,Apron},
    {0xa44b7ac47305c944ULL,64,128,WallSlope},
    {0xd68cdd016c68ff3dULL,64,128,Beam},
    {0xebe5a1f0e33e6a02ULL,128,128,GrayEdge},
    {0xa0731daa7e04319aULL,128,128,DoorFrame},
    {0xdf4368a5ec5f1e69ULL,128,128,DoorLeaf},
    {0x34a6b808766f5334ULL,64,32,DoorEdge},
    {0x044572a36dd2a408ULL,64,64,TankCap},
    {0x42d4412a6a4d95feULL,64,64,TankSide},
    {0xbc05c3a2d5392a3eULL,32,32,Crate},
    {0x563fc1e69e85ed42ULL,128,64,LowerWall},
    {0x991c3ca4233ad556ULL,128,64,LowerHatch}
};
// Alpha Starbase, Star Patrol Farpost and hard surfaces among the drifting
// machinery in Scrap Yards. Art applies only to opaque draws. Gas, wires,
// transparent wreckage and landing directions stay under game control.
constexpr Key set_5f9810d2[]={
    {0x47a2d6d4f4b61a5aULL,16,32,Gantry},
    {0x9a804d9f25abf5d0ULL,8,8,Lightwell},
    {0xb9de69f39964f4dfULL,16,16,Casement},
    {0x6014a29caa387cd9ULL,32,8,Radiator},
    {0xa45f722d529c6bf9ULL,8,16,Girder},
    {0x2c0352dd7e86bf09ULL,16,32,Gantry},
    {0x209a95020c411358ULL,16,32,Gantry},
    {0x39f7d1fae2ae896bULL,128,128,Diffuser,Scrap},
    {0x99862385ed81949cULL,128,128,Diffuser,Scrap},
    {0x082fd1f20ce6cae1ULL,64,64,Tenement},
    {0xe1af3914d7275e97ULL,32,32,Radiator},
    {0xb14e9695419cc719ULL,32,32,Casement},
    {0x44a9005b088042c7ULL,64,64,Tenement},
    {0xe252f54fc24c4d58ULL,32,32,Girder},
    {0x804f792d29171ee6ULL,128,128,Tenement},
    {0x2a4ac5e29c34fa74ULL,256,256,Casement},
    {0xe8af6aedfe0dab22ULL,32,32,Gantry,Independence},
    {0xa8dfc64ddb09fc38ULL,32,32,Girder,Independence},
    {0x33768374fa94f8f6ULL,32,32,Radiator},
    {0xf923614b3f32c6c2ULL,32,16,Girder,Independence},
    {0x3017201a3568fd25ULL,64,64,Mast,Independence},
    {0xd13f7604d0a5c95eULL,16,32,Gantry,Independence},
    {0x399490f1e456183dULL,32,32,Radiator,Independence},
    {0x5f146cf5c89ab683ULL,64,32,Lightwell,Independence},
    {0x67c9d5c4500afa33ULL,256,256,Slipway},
    {0xe977f4e67b3948e9ULL,32,64,Gantry,Independence},
    {0xad7a78b78abd4fdaULL,32,64,Gantry,Independence|Scrap},
    {0x81a05795a3d7f51aULL,32,64,Gantry,Independence},
    {0xbc3275050f54a6e1ULL,128,128,Gantry},
    {0x7d7eb28348c6caa2ULL,16,64,Gantry,Independence},
    {0xc355e54dee9b8c49ULL,64,64,Gantry},
    {0x443bb99d23748207ULL,64,64,Gantry},
    {0xe2fcc5f08c7dea98ULL,16,16,Gantry},
    {0x1eb930a09997c757ULL,16,64,Gantry},
    {0x8b03d2d69bb71974ULL,128,64,Gantry},
    {0x26bb3a71a7e22c7fULL,16,32,Gantry,Independence},
    {0x2eedfa17755d9d2bULL,32,64,Gantry,Independence},
    {0x5ccf88b8e62d7bc8ULL,16,64,Gantry},
    {0xd72261a86bb53494ULL,32,64,Gantry,Independence},
    {0x5faf10d6c2b22593ULL,16,16,Lightwell,Independence|Scrap},
    {0x1e2107658ddbfc14ULL,32,32,Lightwell},
    {0x3a5ee3ea966a824eULL,16,16,Lightwell,Independence},
    {0x858cf4bb51862490ULL,8,8,Lightwell,Independence},
    {0x600a89249ef9152cULL,4,8,Lightwell,Independence},
    {0x9589ab6506637fb6ULL,32,16,Lightwell,Independence},
    {0x40b3e214e2aeff9dULL,16,16,Lightwell,Independence|Scrap},
    {0xb328276d23fb0c8dULL,16,8,Lightwell,Independence|Scrap},
    {0x3c9ce1620a01b1b4ULL,32,32,Lightwell,Independence},
    {0x2dfa26bdadfc7163ULL,128,128,Lightwell},
    {0x00a32b75cf401e4cULL,16,4,Lightwell,Independence|Scrap},
    {0x3000b56bad4d3a5eULL,32,32,Lightwell},
    {0x1a7e9aa9616ca978ULL,4,16,Lightwell,Independence|Scrap},
    {0xf125fa1156b6ce34ULL,8,16,Lightwell,Independence},
    {0x87f0b34beab05101ULL,128,128,Lightwell},
    {0x5e2923a0c7f69aa1ULL,64,16,Lightwell,Independence},
    {0x65bd2b51186fa4a5ULL,32,8,Lightwell,Independence},
    {0x4beafd92b9902a35ULL,16,8,Lightwell},
    {0x3238a482970c2a2cULL,16,16,Lightwell},
    {0x245dc67be5e2719dULL,32,16,Lightwell,Independence},
    {0xef81eeb5279d687bULL,32,16,Lightwell,Independence},
    {0x25173e31e038c210ULL,8,8,Lightwell},
    {0x76945254376409d8ULL,256,256,Tenement},
    {0x5ebf334ad4482297ULL,256,256,Tenement},
    {0xa67f5c1abb090db9ULL,128,128,Tenement},
    {0x6f8bc917b33151dfULL,256,256,Tenement},
    {0x886edd0ce95fa89cULL,256,256,Tenement,Independence|Scrap},
    {0xdb2552b674e1bf66ULL,256,256,Tenement,Independence|Scrap},
    {0x48b6fdadbb86c1d6ULL,256,256,Tenement},
    {0x1398194f1fd5cf3bULL,128,128,Tenement},
    {0xe912d4c1f0549430ULL,128,128,Tenement},
    {0x4f4ac87d5ff1013cULL,128,128,Tenement,Independence},
    {0xb0f49508470fe6dcULL,32,32,Casement,Independence|Scrap},
    {0x0c2952e286e08ae6ULL,64,64,Casement},
    {0xf28520a305e0937aULL,64,64,Casement,Independence},
    {0x3d9bb9db03c44163ULL,32,64,Casement,Independence},
    {0x390e74e346250168ULL,64,64,Casement,Independence|Scrap},
    {0x6624b6a3b999ad76ULL,32,32,Casement,Independence},
    {0x259cd4555bbadec9ULL,64,64,Casement},
    {0x12556a1fc6638c38ULL,64,64,Casement,Independence},
    {0x0cd70235ef3f1cd8ULL,64,64,Casement,Independence},
    {0x2b528033e990d765ULL,32,32,Casement,Independence|Scrap},
    {0x0df8b28f8427601eULL,64,64,Casement,Scrap},
    {0xd2e5f4fe45e1c898ULL,64,64,Casement},
    {0xb1fda8cdce718cc5ULL,32,32,Casement,Independence|Scrap},
    {0xf094131293cb4b38ULL,64,64,Casement},
    {0xa45b83ae2cc21391ULL,64,64,Casement},
    {0x739ad476c82fa05fULL,32,32,Casement},
    {0xe55f9c61480cd1b5ULL,32,32,Casement},
    {0xcac3ea09753613d3ULL,64,64,Casement,Independence},
    {0x954ed5fd73f48569ULL,32,32,Casement},
    {0x932489c2d2e56e34ULL,32,32,Casement,Independence},
    {0xbc4292cf7158dde9ULL,64,16,Radiator,Independence|Scrap},
    {0x20dc0eea72d6a935ULL,16,32,Radiator,Independence|Scrap},
    {0x7c7f80756c58dabcULL,128,64,Radiator},
    {0x5db7609b0434194cULL,16,8,Radiator,Independence},
    {0x4c0e7fc8c2e6fd37ULL,128,32,Radiator,Independence},
    {0x5e8b5169895a6172ULL,64,16,Radiator,Independence|Scrap},
    {0x887c8c6d64fa4cbcULL,64,32,Radiator,Independence|Scrap},
    {0x9ebf4e3a26642eb7ULL,128,64,Radiator,Independence},
    {0xeb83677dbf8595a6ULL,32,16,Radiator,Independence|Scrap},
    {0xff82bd876764233bULL,32,8,Radiator,Independence|Scrap},
    {0x2b62a9893576f739ULL,32,16,Radiator,Independence},
    {0x0f4ad509618c89d4ULL,64,32,Radiator,Independence},
    {0x1e24c7dfd805d757ULL,64,32,Radiator,Independence},
    {0xb2c5f8b581c280c1ULL,8,8,Girder},
    {0x89a90bdab85f40c0ULL,8,4,Girder},
    {0x464064fd25f6aeedULL,16,16,Girder,Independence|Scrap},
    {0xfc820f03f8403240ULL,8,32,Girder,Independence|Scrap},
    {0x96c19bbfc2345112ULL,16,16,Girder,Independence|Scrap},
    {0xd1bd39f1153515e9ULL,32,16,Girder,Independence},
    {0xe8d2f9297a8c9f40ULL,32,32,Girder,Independence},
    {0x768fdfdbbb7b3b45ULL,32,32,Girder},
    {0x0df2ca211820a1ecULL,16,16,Girder},
    {0x5c78b5f0b7c67f31ULL,16,16,Girder,Independence|Scrap},
    {0x8a5a19fd650f2b24ULL,16,16,Girder,Independence|Scrap},
    {0x716208c60dda01ceULL,16,16,Girder,Independence},
    {0xdf4e83f225cd4ad1ULL,16,8,Girder,Independence},
    {0x189c499fbd4466c5ULL,16,16,Girder,Independence},
    {0x9052bad51f0a6f4eULL,8,16,Girder,Scrap},
    {0x17827fcc69109b18ULL,16,16,Girder},
    {0x06bea94ebb516a40ULL,16,16,Girder,Independence},
};
constexpr Key set_3fc32118[]={
    {0x1cba4a79a0af1e07ULL,128,64,Gantry},
    {0xd6c0419501f8f0e4ULL,64,64,Gantry},
    {0x0f951c34654fe0aaULL,64,64,Gantry},
    {0x3e8d7e7570a2c61fULL,32,32,Gantry,Independence},
    {0x2283cf4f78945853ULL,16,8,Gantry,Independence},
    {0x23eadf266e9ca002ULL,128,256,Gantry},
    {0x9f0bb9fb197d0ea1ULL,64,32,Gantry,Independence},
    {0x267f0c72a00786b0ULL,64,32,Gantry,Independence},
    {0x1f1721e575e4a5aaULL,64,32,Gantry,Independence},
    {0x65f443ccce7de041ULL,128,128,Gantry},
    {0x4aed6682743903f1ULL,64,32,Gantry,Independence},
    {0x034187f8f47e7242ULL,16,32,Gantry},
    {0xe40d4ab01bc7b566ULL,32,64,Gantry,Independence},
    {0x3d7c1e4c889e0c9cULL,16,4,Lightwell,Independence},
    {0xba4eba583a96d237ULL,32,8,Lightwell,Independence},
    {0x6c0f1860b28ffe59ULL,16,16,Lightwell},
    {0xe297228aacc3d4ccULL,16,8,Lightwell,Independence},
    {0x61be694ae00d653dULL,16,8,Lightwell,Independence},
    {0xa161d657830a0412ULL,16,16,Lightwell,Independence},
    {0x94a51a655af05344ULL,16,8,Lightwell,Independence},
    {0x6c35a20bc69d726aULL,32,32,Lightwell,Independence},
    {0xb72c7195c32fc306ULL,32,16,Lightwell,Independence},
    {0x1bf6d950d08bc8e7ULL,8,16,Lightwell,Independence},
    {0xba2f8b0adf593c1cULL,256,128,Tenement},
    {0xfcf55707a524a32dULL,128,256,Tenement},
    {0x1a1a179d4ccc842cULL,128,256,Tenement},
    {0x1938699eb44cc70dULL,256,128,Tenement},
    {0x4fedf7aef94ee555ULL,256,256,Tenement},
    {0xe741e4190a989995ULL,128,128,Tenement,Independence},
    {0xb85bb72d4e4e57bfULL,128,128,Tenement},
    {0xe00db7f5bb3abc5cULL,128,128,Tenement},
    {0x28f2f9e2503c0975ULL,256,128,Casement},
    {0xa549d16dd3e53ab9ULL,256,128,Casement},
    {0x0720554c12b80b71ULL,128,256,Casement},
    {0x46da2a6613835fb8ULL,64,64,Casement,Independence},
    {0x4ce9b990773685a4ULL,64,64,Casement,Independence},
    {0x182bd1dfbc6a5a10ULL,16,8,Radiator,Independence},
    {0x287092ae6a12cf96ULL,32,16,Radiator,Independence},
    {0xcaf4533e82a98271ULL,32,16,Radiator,Independence},
    {0x90e99e9df7f7678dULL,32,16,Radiator,Independence},
    {0x65b79e822ef74e44ULL,32,16,Radiator,Independence},
};
constexpr Key set_5c64076b[]={
    {0x768b30545eec96d5ULL,128,128,Wreck},
    {0x26fb1bdfd2cf54f3ULL,128,128,Salvage},
    {0x6fcc6f1bbfda9681ULL,64,64,Salvage},
    {0x359955b699cf5d7aULL,64,64,Salvage},
    {0x50526890331ca11aULL,64,64,Casing},
};
constexpr Key set_1331598d[]={
    {0x0a240a927dc25c04ULL,64,64,Casing},
    {0x20053a01a4f4717bULL,32,32,Casing},
    {0x9c0195ec9432cac8ULL,32,32,Casing},
    {0x027181aae0172921ULL,64,32,Salvage},
    {0x93e8f7c02cfafe51ULL,64,32,Salvage},
    {0x5e0bf33c1b21bee7ULL,64,32,Salvage},
};
constexpr Key set_daf5d3c7[]={
    {0x89022beeabf91984ULL,128,128,Wreck},
    {0x8e6a62e20c54ac47ULL,128,128,Wreck},
    {0x3eb1a3443edbd7dbULL,128,128,Salvage},
};
// Scrap Yards light on the Venetian. Keep the same coatings for the matching
// parts and retain the smaller set of observed surfaces for this sector.
constexpr Key set_c142eaa9[]={
    {0xf430d6a826b9a1b2ULL,64,64,Armor,Independence},
    {0x6f58f5b0944f6b0dULL,8,16,Service,Independence},
    {0x09f1b1cb2888b8e7ULL,16,16,Armor,Independence},
    {0xa98f387dd604e460ULL,16,16,Armor,Independence},
    {0x6bb77f26007e196eULL,16,16,Armor,Independence},
    {0x041aa13b6274f720ULL,64,64,Armor,Independence},
    {0x6c98cf9b3aa8a2a3ULL,32,32,Armor,Independence},
    {0x69fe0ebd4f620edbULL,16,8,Promenade,Independence},
    {0xa3f186a741d9a088ULL,64,32,Promenade,Independence},
    {0x9b800add5b4a9332ULL,32,16,Promenade,Independence},
    {0x5ac71b9eeaa98cf8ULL,16,8,Promenade,Independence},
    {0x5a2e0ae72a5e5898ULL,16,8,Promenade,Independence},
    {0x9e27d9b71c536758ULL,128,64,Freight,Independence},
    {0x069ca8961b59fb57ULL,128,64,Coupler,Independence},
    {0x3efb5649f4cabd67ULL,128,64,Freight,Independence},
    {0x88e702923a121365ULL,64,128,Freight,Independence},
    {0x995483344b1b0263ULL,64,64,Freight,Independence},
    {0x4fd5fcd77fdcde01ULL,128,128,Freight,Independence},
    {0x01e50deb5e8c2069ULL,128,64,Freight,Independence},
    {0xcc0373882399638eULL,64,32,Coupler,Independence},
    {0xc1e9eed10835da36ULL,64,64,Coupler,Independence},
    {0x91c5df2b22944032ULL,32,64,Coupler,Independence},
    {0xa97b3d0d0e93ca52ULL,32,32,Coupler,Independence},
    {0x5b332aef33564417ULL,32,32,Coupler,Independence},
    {0xdc49b98ea53c5b05ULL,64,32,Coupler},
    {0xf81cd842931a5a6aULL,64,32,Coupler,Independence},
    {0x00635b043299505cULL,64,32,Coupler,Independence},
    {0x7c17ab0daf7a7a1aULL,8,8,Stanchion,Independence},
    {0x5d319e07adb5f15fULL,16,8,Stanchion},
};
template<unsigned N>
inline Finish match(const materials::Key& k,const Key (&keys)[N],Light light=Base) {
    for (const auto& key : keys)
        if (key.tag==k.tag && key.width==k.width && key.height==k.height &&
            (light==Base || (key.lights&light))) return key.finish;
    return None;
}
// AHUBC2.PAK in SBASE_E.OCF. The P8 index plane can change when the game
// translates reserved colours. These additional planes have the same sole
// owner in world_keys.h. Keep the blended lamp overlays out of this list.
constexpr Key solVariants[]={
    {0xb2d792e829ce15eeULL,128,128,Deck},
    {0x4957c140b30c6bb2ULL,128,128,Deck},
    {0x10b02f42144dcc7fULL,128,64,Bridge},
    {0xcef2f15a7171f996ULL,64,64,Bay},
    {0x00bbca85d8b27252ULL,256,256,Lock},
    {0x1628adec3ceb6995ULL,256,256,Lock},
    {0x95837294e6f965c7ULL,128,256,Lock},
    {0xbb5d6341e9065a36ULL,128,256,Lock},
    {0x0786dc2f9f49b2cbULL,128,256,Lock},
    {0x6559d7f6c8cf3974ULL,128,256,Lock},
    {0x86fd2cb4a61492f8ULL,128,256,Lock},
    {0x1d18b0abbdeff25bULL,256,256,Lock},
    {0x80f087ca6ccef193ULL,256,256,Lock},
    {0x600642ab607994fdULL,256,256,Lock},
    {0xcab32acc4ff8255fULL,256,256,Lock},
    {0x7f1db7fd8b1f5ea1ULL,256,256,Lock},
};
inline Finish launchFinish(const materials::Key& k,long n) {
    if (k.format!=5 || !k.palette || n<1 || n>512) return None;
    const Finish f=match(k,set_1ca01373);
    if (f==Bridge || f==Deck || f==Bay || f==Lock) return f;
    return match(k,solVariants);
}
inline Finish identify(const materials::Key& k,long n) {
    if (k.format!=5 || n<1 || n>512) return None;
    switch(k.palette) {
    case 0x42828079: return match(k,set_c142eaa9,Independence);
    case 0xc482ab0c: return match(k,set_3fc32118,Independence);
    case 0x86cbfd76: return match(k,set_5f9810d2,Independence);
    case 0x7c35cf48: return match(k,set_5f9810d2,Scrap);
    case 0xc142eaa9: return match(k,set_c142eaa9);
    case 0x5f9810d2: return match(k,set_5f9810d2);
    case 0x3fc32118: return match(k,set_3fc32118);
    case 0x5c64076b: return match(k,set_5c64076b);
    case 0x1331598d: return match(k,set_1331598d);
    case 0xdaf5d3c7: return match(k,set_daf5d3c7);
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
