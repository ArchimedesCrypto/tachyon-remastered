// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <initializer_list>
#include "instruments.h"

namespace deck {
using instruments::Rect;
enum Region : unsigned {
    Wall1, Wall2, Wall3, Wall4, Wall5, Wall6, Hangar, Transit, File, Options, News, Chart, Board,
    Signal, Scope, Station, Fuel, Link, Lamp, Count
};
struct RegionKey {
    Rect rect;
    unsigned width, height, phases;
    uint64_t tag[8];

    int resolve(const materials::Key& key, const Rect& b) const {
        if (key.format!=11 || key.palette || key.width!=width || key.height!=height ||
            !b.at(rect.left,rect.top,rect.width,rect.height)) return -1;
        for (unsigned i=0;i<phases;++i) if (tag[i]==key.tag) return int(i);
        return -1;
    }
};

// Keys are material identifiers and hit regions. All visible artwork is independent.
// The seven controls are ordered from idle to focused. The monitors cycle
// through eight states, including variable pauses at phase zero.
constexpr RegionKey alpha[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0xeb30d65a171bd455ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0xd4ff81318146dbb3ULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0xe7376928ecb61dcaULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x264a782bb55c2149ULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0x936500b4d18e7697ULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0xc2c585e9bbdcdd34ULL}},
    // Hangar
    {{411,188,163,97},256,128,8,{0x7513119c0b822f9eULL,0xeeca1680cca91c0cULL,0x20f3be871a26d535ULL,0x8cdad36fb9d3a9eeULL,
      0xf6d5deb9b9775215ULL,0x78396507b9bca9b9ULL,0x77c482c428bea5d6ULL,0xa580a46faf670c96ULL}},
    // Transit
    {{61,174,145,120},256,128,8,{0xa0ae7210c602537aULL,0x367e448e5a1b9931ULL,0x1a38fee30c52ac85ULL,0x72635039d4db93f4ULL,
      0x222e25186a869422ULL,0xaf936e333ccfd817ULL,0x9c6feeff21014e6fULL,0xe9d3c7bc74d77df3ULL}},
    // File
    {{555,327,85,86},128,128,8,{0xddaa116392a1f2caULL,0x7990fbed45921d29ULL,0xf899d82cc4646f43ULL,0x2b88557a01a72f9eULL,
      0xe19c88b774219b96ULL,0x2fe82498f816bb1aULL,0xb198c2721365ec43ULL,0xe4f3b6a1f3cf8696ULL}},
    // Options
    {{0,199,65,57},128,64,8,{0xa029ccc9e4373ac0ULL,0x5ddbbc1c198c2133ULL,0x3e0b1295f37b0907ULL,0x23568bc45e7c1c3eULL,
      0xf59dbed4b63b0359ULL,0xb909c0e798045f04ULL,0xffcf00942155af8dULL,0x8bfc63a3954b0cdaULL}},
    // News
    {{70,202,44,48},64,64,8,{0x13bdc72546d7f6edULL,0x8c141a468fea1bd1ULL,0x2304c71a9af384f2ULL,0xb227a8a989c2b129ULL,
      0x2951730614fec4c8ULL,0x0951e93bb3ffd878ULL,0xa03c04a39b7bd6a2ULL,0x9ca59c424f103ea7ULL}},
    // Chart
    {{223,153,142,128},256,128,8,{0x6ca8bdd6b7525e6dULL,0x5162caf4d6d68d87ULL,0xe6c618a31540e547ULL,0x618d369fbe9a3485ULL,
      0xcc3352eb1fa40210ULL,0x56babd6d48e1a872ULL,0x749a2d17a2505dacULL,0x36487f0fb94b1f9eULL}},
    // Board
    {{466,320,85,78},128,128,8,{0xc3b96710534abf1bULL,0xb02d5ae67b00b92fULL,0x8b9500a31676a78bULL,0x38de9f5980c7de53ULL,
      0xef505149d1e411fcULL,0xe398ac10a89a7e27ULL,0x484f5109752f79efULL,0x1d68708651333831ULL}},
    // Signal
    {{266,287,76,53},128,64,8,{0x1102330bd31a33c4ULL,0x99dd3c3aba73ad1aULL,0xdfe0471117dc3f92ULL,0x039f42c709ea1e40ULL,
      0x09becf3a8308e728ULL,0xc2622a51fb3b039aULL,0xd3a9baa44d39aef8ULL,0x7c024256b6e420b1ULL}},
    // Scope
    {{186,284,58,59},64,64,8,{0x36cdb5324b9c6a65ULL,0x72828bd59313907dULL,0x717bf461480a90beULL,0xb8499105605281caULL,
      0x569e60aef6780811ULL,0x3f1b44901c426e26ULL,0xb0fa37a7f5a8753eULL,0xde1246c7f826b90aULL}},
    // Station
    {{0,0,153,94},256,128,8,{0xbf3f1456144648f1ULL,0x6a30323d223b2b50ULL,0x55c6b6f7b0e9075fULL,0xe280ac982b66f716ULL,
      0x3e9272fb433c74d2ULL,0x9dee16ff9488a8c5ULL,0x56b1d476eb87d680ULL,0x67be53d48d25d598ULL}},
    // Fuel
    {{387,70,84,52},128,64,8,{0x0930bd97a943691aULL,0xbddd684cba7cc6a4ULL,0x6ffe06bd1206cfadULL,0xe005082cef61c6afULL,
      0x90bc5b907e38189cULL,0xa5726484020506d2ULL,0xb74a548abe295f99ULL,0xaaa3eda024ecf7d6ULL}},
    // Link
    {{554,32,86,74},128,128,8,{0xb7303b368e12ba91ULL,0x50d12452788bbafdULL,0xe19d1c02984b8587ULL,0xa20439be44c4063dULL,
      0xbae28e39044bc6dfULL,0x3901c50a62bf2aadULL,0x2c78fd27ebce94e8ULL,0xd791108b339fef69ULL}},
    // Lamp
    {{484,43,63,25},64,32,1,{0x6e5fdd4f8b4e2d60ULL}},
};
static_assert(sizeof(alpha)/sizeof(*alpha)==Count,"missing Alpha region");

// Europa has its own wall sequence, mirrored menu and five shorter display loops.
constexpr RegionKey europa[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0xa2fd822480a593d9ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0x1fde9324464dca33ULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0xccf9722aae3c0a8bULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x57dfe0c7946fcd23ULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0x2fe3227d44afc05aULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0xc42aab36f9e832a9ULL}},
    // Hangar
    {{118,121,200,103},256,128,8,{0xd2b653c25e1b674dULL,0x6488cf0d7edc6ccfULL,0xaea353452c16feb7ULL,0x16d2a364fe9a3d87ULL,
      0xdee9e877d2af3000ULL,0x91c874543c93055cULL,0x423de86c36c3b0c8ULL,0x812c0aafed940c22ULL}},
    // Transit
    {{39,156,119,147},128,256,8,{0xd9aaed5b853a152fULL,0x5c2849da10658e9fULL,0xdf862297357190d5ULL,0x04e4b6b560659057ULL,
      0x79637f8c4351416bULL,0x1e738667fe7abaa8ULL,0xff5ef96a9598d198ULL,0x3b6a28cf22f31aacULL}},
    // File
    {{164,326,106,116},128,128,8,{0xc954f8082b4c611cULL,0x5cd365c9af31c810ULL,0xaea6b947488d0767ULL,0xad7b77493686a0cbULL,
      0x5a7d03517bf34891ULL,0x82bb692326235365ULL,0xd95ca18404f21e4dULL,0x90712084e04f37c3ULL}},
    // Options
    {{385,31,50,54},64,64,8,{0xf4d2c2d1cbead91cULL,0x88c362a6fb602aa0ULL,0x394bb8196bbfdd89ULL,0x085debeb93bc6d76ULL,
      0x87079308f7e70d4dULL,0x53cb496eba402fb7ULL,0x945644519a6370d8ULL,0xc2fee8a1ceafb2c7ULL}},
    // News
    {{262,19,60,63},64,64,8,{0x3ff5d7543e5fb656ULL,0xb640da39fbd9a564ULL,0xe7a8e28d92b35248ULL,0x03f35ad65e64711aULL,
      0xda7f2cbe0fea0bbdULL,0x9eab1f0a1931655bULL,0x87aa35672b597c65ULL,0x3c8415c33cf0bd89ULL}},
    // Chart
    {{222,209,96,72},128,128,8,{0x58145224923f53c3ULL,0xb4534a10c482f414ULL,0x36e1dfdd5eeba077ULL,0xdf5edfb3b855d2b8ULL,
      0x8c71e26b4bcd09b4ULL,0x18c543a9da86c51eULL,0xc9db8a1a4fd74442ULL,0x88400ff2094c39b7ULL}},
    // Board
    {{353,285,91,85},128,128,8,{0xdfc01679e1b077f5ULL,0x80e1f57dc977a723ULL,0xc6b6f2888e91dad1ULL,0xe79bf49d72743e46ULL,
      0x47332c0bafd939feULL,0x44dbe81edc3e2fe0ULL,0x4a166ac8d59a7ddcULL,0xa9352313b97f924dULL}},
    // Signal
    {{338,29,38,44},64,64,7,{0xb6ce6beb522ae0e9ULL,0x9e8825e79e42a85cULL,0x84c9d868f7053fc7ULL,0xc8f311f40dda0f0fULL,
      0xe5a94fefe2d976acULL,0xbf15bae63753a797ULL,0x399fcd25ec1aa97dULL}},
    // Scope
    {{370,161,30,44},32,64,7,{0xea7d76f446f19050ULL,0xf1045671b1671a83ULL,0x86744b99a54f067dULL,0x2825405217957a7dULL,
      0x796b4198dc018d0cULL,0x1f62e452b6f335fdULL,0xc98c2c3aace6f36eULL}},
    // Station
    {{541,149,27,39},32,64,7,{0xff8c9fc0b64cac64ULL,0x6b64ce1e4c5720fbULL,0xe631f6876e345b33ULL,0x01db224c8bf863a2ULL,
      0x2b9ca436c674dfa0ULL,0xda2dabb22701d37fULL,0x4f4c92684e6c5cebULL}},
    // Fuel
    {{347,201,34,42},64,64,3,{0x264bdd6b108dd032ULL,0x52f2c001d004db97ULL,0x9813f7d209dc7e6eULL}},
    // Link
    {{425,205,38,55},64,64,4,{0x3531f3c378729f63ULL,0xa87fef5be805a2e4ULL,0xd8e944516bfe89bbULL,0xe761ad62a5299005ULL}},
};
static_assert(sizeof(europa)/sizeof(*europa)==Lamp,"missing Europa region");

// HQ keys from the retail PCX sheets, using the same ARGB1555 conversion as
// Alpha and Europa (transparent magenta, zero padding to powers of two).
// Each control strip stacks eight tightly cropped frames. The smaller lamp
// and keypad animations are optional and never gate the seven menu controls.
constexpr RegionKey galspan[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0x501e5213876ed3b5ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0xc896f6c69fbbda2dULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0x8072c4d9463d53f1ULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x54e8d1262cf744ceULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0x48006f4f786e9eb6ULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0x3891ac537dceeb69ULL}},
    // Hangar
    {{162,212,134,190},256,256,8,{0x3ebcc7407e9eef57ULL,0x9eb8cebb3985a16dULL,0xdbaca8b980f422b8ULL,0xd4afd213ff4e489fULL,
      0x0349b0c00c34d22dULL,0x5b8759187c774122ULL,0xc6712c5430777649ULL,0x87ae6bac3216674aULL}},
    // Transit
    {{324,223,118,94},128,128,8,{0x6dc58fce814791a4ULL,0x08009d5b2ada625dULL,0xfa530d552557e297ULL,0x95d59df587a24fd4ULL,
      0xaf82fc537a880dc1ULL,0xfda8773105dec386ULL,0x538914288f58f7aaULL,0x45f87292409bbf11ULL}},
    // File
    {{44,287,76,70},128,128,8,{0x030e73dc65d2d46aULL,0x62dba8b65654a7b2ULL,0x091bafdc29ac325eULL,0xc9ae18a3a7db96b2ULL,
      0xdddebc6022ab7c5eULL,0x325313ebdfc65232ULL,0x120f1aa41dacdb53ULL,0x140d64d2f639a6b6ULL}},
    // Options
    {{140,250,30,110},32,128,8,{0x65bf962d470e2a7aULL,0xff608c0b5bc17fcaULL,0xa32a42b845affe0aULL,0x8402e17749d248b2ULL,
      0x48aec3730eee858dULL,0x7561f33a4ca1dfa2ULL,0x57e032ec5bfe66dfULL,0x7f7bcee762f49fa5ULL}},
    // News
    {{404,17,53,73},64,128,8,{0x17eef5924f958956ULL,0x2c77d171934fe225ULL,0x5cf55e1951c04851ULL,0x55ea243f07469c63ULL,
      0xd02300c94687df7cULL,0xceddc5623a7122e7ULL,0x58800580fbb471ddULL,0x417d7d42a13f4a78ULL}},
    // Chart
    {{438,285,82,66},128,128,8,{0x541d1db8236d41a2ULL,0x702bcdc6e82d65f3ULL,0x85cdfcf6a0a82479ULL,0x233bf217feaefe7bULL,
      0x9ba3789b9e81e4a0ULL,0x57c56fbb19c8921aULL,0x61e0d724b98fce1aULL,0x05c8444b5f218a9fULL}},
    // Board
    {{419,355,85,63},128,64,8,{0x9a5574c7b5f70a49ULL,0x08e6c118e6355f27ULL,0x7759758a142f0c67ULL,0xe21626ea2644365eULL,
      0xdc8474957dcfd172ULL,0x549a422e426b54eaULL,0x7c17c9f1471fbfc6ULL,0x93ed01ebc9187f64ULL}},
};
static_assert(sizeof(galspan)/sizeof(*galspan)==Signal,"missing galspan control");
constexpr RegionKey galspanLights[] = {
    // GALAN1
    {{52,363,57,13},64,16,2,{0xa375ba266b5b16f3ULL,0x9d17a5997a65a84aULL}},
    // GALAN2
    {{594,313,21,9},32,16,2,{0x7d9ab6fe93b5a68dULL,0x9fa997ab057e6d48ULL}},
    // GALAN3
    {{323,337,30,39},32,64,3,{0xe93a72b780ff9d8eULL,0xbea8f3ab496b3724ULL,0xb248a0784e190156ULL}},
    // GALAN4
    {{388,339,30,39},32,64,3,{0xd2c76134da7706a5ULL,0x08ab7adca8e01b10ULL,0x6a3679a202fb619eULL}},
    // GALAN5
    {{570,371,38,49},64,64,3,{0xb650a30416938257ULL,0x83a650d8e8aeb3aaULL,0x24f833efe47086ddULL}},
    // GALAN6
    {{608,383,32,56},32,64,3,{0x4ecdf440e31cc975ULL,0x236e7561063c70f8ULL,0x37d7c0966a6b665fULL}},
};

constexpr RegionKey bora[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0x14924e5b4aa3d647ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0x70dbbefefbb0bee8ULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0x0328cd4a469af254ULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x4585bac90d0df7dfULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0xf969480f62cebde7ULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0x1362f0ce7440167cULL}},
    // Hangar
    {{544,193,96,89},128,128,8,{0xf5c10a7f4e3620aaULL,0x3efbd8556ed02157ULL,0x593ee8b272d2c42bULL,0x50280db4e7846f8eULL,
      0x5ff65d1b4f801382ULL,0x9fc8cd1bd6f08668ULL,0x1fda81c0dcacf589ULL,0x7474e1d7b71e7658ULL}},
    // Transit
    {{0,196,77,92},128,128,8,{0xbde980324233d651ULL,0xb5ef462eaa4fa442ULL,0x114fdabd07c8970cULL,0xd23514b63cb23085ULL,
      0x3fcaf235d7270884ULL,0xd89eafd9b829bc1bULL,0x836508e73a1d99b5ULL,0x91013c2e3a53c1a2ULL}},
    // File
    {{197,223,61,55},64,64,8,{0xad401792535cc968ULL,0x797a06a6d596e0cdULL,0x562257e9a220cd09ULL,0x21e93a4cdacd213eULL,
      0x71ec4bde1ae4fa68ULL,0x1d737d2f575e45b6ULL,0x0d1b51fe5e7f9a36ULL,0x179c53200ac8bb79ULL}},
    // Options
    {{203,3,55,46},64,64,8,{0xb94e66f825aed79dULL,0xdfa4de77e2385d74ULL,0x81a68824cdeba493ULL,0x51b2ba2cc170508bULL,
      0xd8c49133d7f9f14fULL,0xc1a7a06340a36377ULL,0xc583056cc34e4323ULL,0xeee2c9d1ab47133dULL}},
    // News
    {{383,224,59,55},64,64,8,{0x40f003fd48926ac3ULL,0x1bb4363cc7ba54fcULL,0x60c1db829d02fd09ULL,0xa8b8082bdb54fabaULL,
      0xbf200cd40b965b36ULL,0xd4bb65c6621358a0ULL,0x0859984c29a6774cULL,0xb1740a7a2768c09dULL}},
    // Chart
    {{258,112,137,157},256,256,8,{0xf2757fa817cc2f21ULL,0xc12a5cd2adf9c73dULL,0xa164dea822b1e376ULL,0x3c9e66f9d3332cefULL,
      0xf3decd9c488db362ULL,0x1380534d6145a7d1ULL,0x98f703dbc0672564ULL,0x5b20958d1e92f0faULL}},
    // Board
    {{320,270,78,69},128,128,8,{0x5d8d4d70d6152831ULL,0x4b55bc199ecdd31dULL,0x655a9600cce2c0b3ULL,0xcc471416e097a6f6ULL,
      0x2f168c0ad90e17bdULL,0x084e5fdcd9a91937ULL,0xc107606b5d4dce70ULL,0x6b8103236662d2c0ULL}},
};
static_assert(sizeof(bora)/sizeof(*bora)==Signal,"missing bora control");
constexpr RegionKey boraLights[] = {
    // BOR_AN1
    {{238,366,122,55},128,64,7,{0x5fb8bf4fc4c17b3aULL,0x6ecd263886764e56ULL,0x85321f47e6f31574ULL,0x95692592429732f2ULL,
      0xaf42fc1d5cbc89a1ULL,0xf7946134c612de65ULL,0x34642f3000401ea4ULL}},
    // BOR_AN2
    {{241,294,35,38},64,64,8,{0xc22e7edf9c2e0ad9ULL,0x29bb5a0f168f9a0dULL,0x5fda1d200a302cebULL,0x30dcfc38cbe5e826ULL,
      0xb2ed2e653981fef2ULL,0xee4ea6bade9badeeULL,0xc38f15a288c5fdb9ULL,0x1e72c8f61785256cULL}},
    // BOR_AN3 and BOR_AN4 repeat identical frames. Store only distinct uploads.
    {{211,90,36,23},64,32,7,{0x86aec5054b76cae8ULL,0x2df08c10034f27abULL,0x7500ce6de882c233ULL,0x11e5b9f54c6db0b2ULL,
      0xb1e8f6803cb7d4edULL,0xaee11b7350ecbb0eULL,0x9b283f6c2d4bfd00ULL}},
    // BOR_AN4
    {{407,77,31,34},32,64,6,{0x66673d7c9e9c9377ULL,0x9f6cca4faff371f6ULL,0xdce53702aa2d4d99ULL,0x520226f2a5c85fa5ULL,
      0x4e43f2520c9f7083ULL,0x80962a3df9023ecdULL}},
    // BOR_AN5
    {{375,40,44,26},64,32,8,{0x9f64e314fe95243bULL,0xf9a09367e37a0f46ULL,0x425a9546d7c798e6ULL,0xdd8f8eee05498afbULL,
      0x2ce8b2036269bd94ULL,0x45693464b5a896dcULL,0xb8c28f5ec1e3f6adULL,0x542b9f7575fe4117ULL}},
    // BOR_AN6
    {{359,42,20,12},32,16,2,{0x86ace7c27cfbb78eULL,0x93ac746dc080c54fULL}},
    // BOR_AN7
    {{379,288,10,11},16,16,2,{0x5a3c456e60c85f7dULL,0x1a4556f4f6cebfafULL}},
    // BOR_AN8
    {{388,215,36,9},64,16,5,{0x5305d6f0e5c0cc40ULL,0x95d2a9f45eb1c181ULL,0x305eb286cd6b9181ULL,0xe7372f260bef1bb2ULL,
      0x92b8a3a7ce4105caULL}},
    // BOR_AN9
    {{404,281,34,14},64,16,2,{0xa04faf7a70bc7158ULL,0x87d9ad912a2f89aeULL}},
    // BOR_AN10
    {{201,281,41,22},64,32,3,{0x549710f208b093e6ULL,0x7b98b211f561662aULL,0x0a6f3eee2409252dULL}},
};

enum Room { Alpha, Europa, GalSpan, Bora };
struct Layout {
    const char* name;
    unsigned slot;
    const RegionKey* regions;
    Region end;
    const RegionKey* lights;
    unsigned lightCount;
};
constexpr Layout layouts[]={
    {"alpha",1,alpha,Count,nullptr,0},
    {"europa",3,europa,Lamp,nullptr,0},
    {"galspan",4,galspan,Signal,galspanLights,sizeof(galspanLights)/sizeof(*galspanLights)},
    {"bora",5,bora,Signal,boraLights,sizeof(boraLights)/sizeof(*boraLights)},
};

struct Frame {
    unsigned next=0, seen=0, lights=0;
    bool active=false;
    Room room=Alpha;
    bool right=false, top=false;

    const Layout& layout() const { return layouts[room]; }
    Region end() const { return layout().end; }
    bool hq() const { return room==GalSpan || room==Bora; }

    // Validate the game's gradient and anchor together. HQ layouts can
    // place the same directory at either edge, above or below the glass.
    bool panel(const materials::Key& key, const Rect& b) {
        if (!complete() || key.format!=2 || key.palette || key.width!=256 || key.height!=256)
            return false;
        const bool mirrored=key.tag==0xeffbd7744341d725ULL;
        if (!mirrored && key.tag!=0xf186f1da3da06325ULL) return false;
        if (!hq() && (mirrored!=(room==Europa) || b.top!=(mirrored ? 0 : 300))) return false;
        if ((b.top!=0 && b.top!=300) || !b.at(mirrored ? 384 : 0,b.top,256,180)) return false;
        right=mirrored;
        top=b.top==0;
        return true;
    }
    instruments::Offset directory() const {
        return {right ? 461 : 0,top ? -300 : 0};
    }

    // Leave the native tiles in place until all six match one layout.
    bool background(const materials::Key& key, const Rect& box) {
        if (active) return false;
        if (next && next<=Wall6 && layout().regions[next].resolve(key,box)==0)
            return ++next==Hangar;
        next=0;
        for (Room candidate : {Alpha,Europa,GalSpan,Bora}) {
            if (layouts[candidate].regions[Wall1].resolve(key,box)==0) {
                room=candidate;
                next=1;
                break;
            }
        }
        return false;
    }

    int light(const materials::Key& key, const Rect& box, int& phase) {
        if (!active) return -1;
        for (unsigned i=0;i<layout().lightCount;++i) {
            if (lights&(1u<<i)) continue;
            int p=layout().lights[i].resolve(key,box);
            if (p>=0) {
                lights|=1u<<i;
                phase=p;
                return int(i);
            }
        }
        return -1;
    }

    Region identify(const materials::Key& key, const Rect& box, int& phase) {
        if (!active) return Count;
        for (unsigned i=Hangar;i<end();++i) {
            if (seen&(1u<<i)) continue;
            int p=layout().regions[i].resolve(key,box);
            if (p>=0) {
                phase=p;
                seen|=1u<<i;
                return Region(i);
            }
        }
        return Count;
    }

    bool complete() const {
        return active && seen==((1u<<end())-(1u<<Hangar));
    }
};
} // namespace deck
