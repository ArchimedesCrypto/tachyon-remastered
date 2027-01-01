// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "map_keys.h"

namespace terminal_screens {
enum class Screen { Shipyard, Inventory, Loadout, Personnel, News, Wingmen, Options, Debriefing, Count };

// Theme blocks in Screen order. FNV-1a over row-major little-endian
// 0x8000 | R5<<10 | G5<<5 | B5, with 32 zero rows on the lower tiles.
constexpr navigation::Sheet sheets[]={
    {navigation::Green, { // GSHIPBUY.PCX
        0x723332a22fb2fd8cULL,0x4ca692e47e04e9ddULL,0xc5e89d02f332ba56ULL,
        0x71af27aaa712e487ULL,0xf08b7e768a195900ULL,0xd8532595e9fb8180ULL}},
    {navigation::Green, { // GIVNTBKG.PCX
        0xaba65de5bf70a3b5ULL,0xdbdd6bdac24e4912ULL,0xe232642056167664ULL,
        0x56e9146ee69bf53dULL,0x87f7ed248769570dULL,0xa0da424d29728693ULL}},
    {navigation::Green, { // GBKGLOD2.PCX
        0xcc7077a5d8920b57ULL,0x48ee2cd751a209e6ULL,0xfe39b06be0b75431ULL,
        0x952eae98f873868eULL,0xb1d1b8e58f1998efULL,0x366a9287a10181bdULL}},
    {navigation::Green, { // GSTATBKG.PCX
        0x0c609f442a526583ULL,0x4d98bbcb0218017aULL,0xe9da002867d03623ULL,
        0x695efc471b80617aULL,0xa553e5f62dfdbfdfULL,0x8e99e454b38fbdb6ULL}},
    {navigation::Green, { // GNEWSBKG.PCX
        0x5c1b55d969b2880cULL,0x0f0e65dca5015116ULL,0x070641ce6974e418ULL,
        0x533707ea2c4bad7fULL,0x1852c4e854858f87ULL,0x76f5c0fc2cf54df0ULL}},
    {navigation::Green, { // GWNGBKGD.PCX
        0xca0211bee7c168caULL,0x7c264d4710be45b2ULL,0xf6acb527f3910024ULL,
        0x82bf137a9e4fa4afULL,0x2179bd44cdeef18bULL,0x9f352e617bca6d2eULL}},
    {navigation::Green, { // GOPTNBKG.PCX
        0x637ec990286a3b56ULL,0x97a2b92f0d04c417ULL,0x5efbe7c92383841bULL,
        0xc0a30917e66621cbULL,0xa805bda8ad69e7feULL,0x34895fae46a25895ULL}},
    {navigation::Green, { // GDBFBKGD.PCX
        0xba16e32aee137c69ULL,0x80ccec57d45d1f38ULL,0xa6ed7d48290a2257ULL,
        0xd115da4f3a03e88fULL,0x5d8fc3e504d07b80ULL,0x12e4e5a4a05aaf46ULL}},
    {navigation::Amber, { // ASHIPBUY.PCX
        0x0e37484617ed8b81ULL,0x1e88f559ba4ccfe4ULL,0xfb49efb4ee43dc79ULL,
        0x8c6edc63d3492445ULL,0xb2b0a26717a4c1acULL,0xad36f56b8ebf27bcULL}},
    {navigation::Amber, { // AIVNTBKG.PCX
        0xca1e1dc007578a6aULL,0x5052e905cc49a44aULL,0x130e74b4608ce2bfULL,
        0x9ea9f30a925dda06ULL,0x803a6f325b03a4c7ULL,0x4da1632ca8630333ULL}},
    {navigation::Amber, { // ABKGLOD2.PCX
        0x87afab507f820bd4ULL,0x5fe9a47b3fc39a6fULL,0x1a6b94bdfe68765dULL,
        0xba037834f4c69fe8ULL,0x3f55528150c083c9ULL,0xfebcb9df7493844aULL}},
    {navigation::Amber, { // ASTATBKG.PCX
        0x04b9b1e389890d71ULL,0x26087888955d15f6ULL,0xdfd44b4e8e4f32c3ULL,
        0x5bfdf4a0e84c1110ULL,0x1284eb2f43e52b94ULL,0xcf1a1541ad8bbfdaULL}},
    {navigation::Amber, { // ANEWSBKG.PCX
        0x6aa2eb933c0d586fULL,0xdd7f2a889eb9fd79ULL,0xd5105f1b4e1c49d4ULL,
        0x7a76acdf3fea07b7ULL,0x11bf49d9e902ab8fULL,0x35da853b5de29f15ULL}},
    {navigation::Amber, { // AWNGBKGD.PCX
        0x882f9beb21459d58ULL,0xcf4e8da9068ad18dULL,0x1d70748f2a073602ULL,
        0x0ec5e9c481853d7bULL,0xdc4c4216fbae5dc5ULL,0xe459c2d1693c510dULL}},
    {navigation::Amber, { // AOPTNBKG.PCX
        0xfbb15ae015148361ULL,0xaa17807834ad873aULL,0x5caf62d61a11747aULL,
        0x7838864c5741576bULL,0xd7157e45f9a5256eULL,0x3e8275781f1f2ff6ULL}},
    {navigation::Amber, { // ADBFBKGD.PCX
        0xf8fdd94c46309bacULL,0xcf1a40b629e73bdaULL,0x400cd9a74f39db77ULL,
        0x947fe6b6b0fc0947ULL,0xedc11217ba14b40aULL,0xc33f5793fee61d70ULL}},
    {navigation::Violet, { // SHIP_BUY.PCX
        0xc797152dc6ff5726ULL,0xdcf4f7129f321c30ULL,0xdd73b8fdc01704f7ULL,
        0xe1d5a85c47e8dccaULL,0xe0442c7b697f440aULL,0x8abd883599c043aeULL}},
    {navigation::Violet, { // IVNT_BKG.PCX
        0x54555a2332347641ULL,0x00fda37aa306c9daULL,0x3d75a0849cea45d6ULL,
        0xacce93c7ed646323ULL,0x570f4587ef4f94caULL,0xc6cdcef418b8133bULL}},
    {navigation::Violet, { // BKG_LOD2.PCX
        0x406d6f85501bddafULL,0xf5aa620f55b92323ULL,0xa962106b5f07bed0ULL,
        0xe6a60cd7cd3c8f1eULL,0x3c85bec15e9464d3ULL,0xad7c420243729a82ULL}},
    {navigation::Violet, { // STAT_BKG.PCX
        0x2c1f03cd70f0ddd4ULL,0x685eaf0dbf070eafULL,0x9ff5664ca7eea5a9ULL,
        0x5a1eddb39cfe8782ULL,0x12bbec250d7cd258ULL,0xfa9a2b4377e27669ULL}},
    {navigation::Violet, { // NEWS_BKG.PCX
        0xb8ac53a240917d60ULL,0xba1332e7af0136fdULL,0xe3c1a9bfcca7e072ULL,
        0x342c130217defc6cULL,0x8434a93a80c3d4faULL,0xc413e15486b82ff0ULL}},
    {navigation::Violet, { // WNG_BKGD.PCX
        0x9c0130064106f5dcULL,0x3a1120e595227df9ULL,0xeecd78bf985f71e9ULL,
        0x3ef422c754388ec0ULL,0xaa8480ae804e1a7bULL,0x2d15848c613a3615ULL}},
    {navigation::Violet, { // OPTN_BKG.PCX
        0x9f356fae167ac890ULL,0xb52368425850e526ULL,0x4eb3aa8818ca691aULL,
        0x14cf0b9927462400ULL,0x4bd9fa3e94e058dcULL,0x9cc5f5b4916e206aULL}},
    {navigation::Violet, { // DBF_BKGD.PCX
        0xc7fc2e7a254d25c9ULL,0x7f63fdfb42413b43ULL,0xab6aa71728a4d4ddULL,
        0xe7e3931852d60071ULL,0xd4ed98e3e14ee73bULL,0x92f0149b295ae30eULL}},
};
constexpr unsigned count=static_cast<unsigned>(Screen::Count);
static_assert(sizeof(sheets)/sizeof(*sheets)==3*count, "Incomplete terminal theme");

// ARGB1555, transparent index zero. Normal, hover, pressed, disabled.
struct Control { int left, top, width, height; uint64_t tags[3][4]; };
constexpr Control controls[]={
    {423,441,140,29,{
        {0xede7ad582c42d171ULL,0xd2c68d1c0fda206bULL,0x8d29ef5c88a23a0dULL,0xede7ad582c42d171ULL}, // GNAVBTN7
        {0x4930ca611da660fdULL,0x26b62cc7f036d8d6ULL,0xb3797ab6d9b4fe6eULL,0x4930ca611da660fdULL}, // ANAVBTN7
        {0x7901a2b041d320cdULL,0xd18982e3d61ae6c9ULL,0x011299277375df3dULL,0x7901a2b041d320cdULL}, // NAV_BTN7
    }},
    {584,441,140,29,{
        {0x8cb709b739d48411ULL,0xc471f5cac965e443ULL,0x1eb4b2b2319b55f5ULL,0x8cb709b739d48411ULL}, // GNAVBTN3
        {0x594c0e9be282b75dULL,0x42236231f61f1552ULL,0x7f54f5955927d20eULL,0x594c0e9be282b75dULL}, // ANAVBTN3
        {0x2058e984fa53679fULL,0xf041f7a6251f7a4fULL,0x4ad63dd213d2c27dULL,0x284d204184155435ULL}, // NAV_BTN3
    }},
    {325,43,13,16,{
        {0xaa60db7282a2ac33ULL,0xb13bfb14982c08adULL,0x113e1b0c952e8746ULL,0x945d297797a46b8dULL}, // GUPARRW
        {0xfaaf8b813ecede0dULL,0x9cd40af7b4675c9bULL,0x4bad1498abb5b4d8ULL,0x7e9329d0d488fb89ULL}, // AUPARRW
        {0xa6bc3523e44dbb33ULL,0xc7db805306e70789ULL,0x0866589227c8e389ULL,0x56f3607ff17451ccULL}, // UP_ARRW
    }},
    {325,217,13,16,{
        {0x9625c98f24211d58ULL,0xb4999f6e06841fe5ULL,0xae8e841a11b91e33ULL,0xc82bd1d293e1665cULL}, // GDNARRW
        {0x7705193c5919b529ULL,0xdd70673dc35aed6fULL,0x53b339cede3637a8ULL,0x894532032a3abe5eULL}, // ADNARRW
        {0x85d8df929e918ac2ULL,0xcfcf75e4be44e959ULL,0x95448efd24bfd101ULL,0xa7e4b390c4c3fd04ULL}, // DN_ARRW
    }},
};

struct Sequence {
    navigation::TileSequence tiles;
    Screen screen=Screen::Count;
    navigation::Theme theme=navigation::Green;

    bool accept(const materials::Key& k,const instruments::Rect& box) {
        if (screen!=Screen::Count) return false;
        const auto* sheet=tiles.accept(k,box,sheets);
        if (!sheet) return false;
        screen=static_cast<Screen>((sheet-sheets)%count);
        theme=sheet->theme;
        return true;
    }
};
} // namespace terminal_screens
