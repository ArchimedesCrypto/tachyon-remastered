// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "map_keys.h"

namespace frontend {
enum class Screen {
    Wait, Splash, Credits, Cabinet, Face, Connect, Watermark, Lobby, List,
    Login, Ipx, Host, HostAlt, BaseWar, Deathmatch, Count
};

// FNV-1a of little-endian opaque ARGB1555, zero-padded to 256 rows.
// MULTI2 and MP_IPX share both centre tiles. The first tile selects the page.
constexpr navigation::Sheet sheets[]={
    {navigation::Green, { // PLWAIT.PCX
        0xab5fa1a7f1fad31cULL,0x28d9f89ad1f3267fULL,0x7ac1dc3a05bec81fULL,
        0x1f64d8fc76957274ULL,0x59f23a15889b505aULL,0x8e00db918a0909d1ULL}},
    {navigation::Amber, { // SPLASH.PCX
        0xca77d0cdc6592c24ULL,0xece0fb985a6ba6a9ULL,0xdd4dd93c31ed5450ULL,
        0x7a7e3bbd3a11226fULL,0x993d3c497c2ba8f5ULL,0x03df9109bfb3df82ULL}},
    {navigation::Violet, { // CREDITS.PCX
        0x3282a51fea9a0ae9ULL,0x42684cfcfbaaaf1bULL,0x30d66e24477ab85cULL,
        0x217d0e3b4fcc8e9eULL,0xb3bf8f39052d5232ULL,0xc388f557a4957b5dULL}},
    {navigation::Violet, { // SLOT_BKG.PCX
        0x895832596950a21bULL,0x2b6e9dc443190e6bULL,0x10471285b283faa4ULL,
        0x60e3104f08bfc53fULL,0xf71f0e10722c6534ULL,0x255e47f19437f4acULL}},
    {navigation::Violet, { // SLT_BKGD.PCX
        0xc6d1728687c27042ULL,0xc7ebc08669ffe36cULL,0xc3f96eedb3e41388ULL,
        0xff037eed2ca844cbULL,0x7fafb702804d99a4ULL,0x1fd1ac619c6bef30ULL}},
    {navigation::Green, { // M_CNNCT.PCX
        0x9d32801527ddcbb7ULL,0xd57e6585b9c2caa4ULL,0xb062d2a9db25b3edULL,
        0x4251ff59f7249a36ULL,0xa5557f1ef4c52e01ULL,0xaa94cc9d21657686ULL}},
    {navigation::Green, { // MULTI1.PCX
        0x2085d96c34cfff5fULL,0x2ca8d14a7b0a2a60ULL,0xa7bb5ca67f559c1bULL,
        0xe75cf4052f0c8feeULL,0x617915687c44aff9ULL,0x3b4fe569b48579acULL}},
    {navigation::Green, { // MULTI2.PCX
        0x3494c97e13b0c675ULL,0x4dc5cc44b7211d45ULL,0x8d236e68c3efa451ULL,
        0xb3788c73cfd01451ULL,0xa44ad077bcabfbb9ULL,0x913270eb3a35c426ULL}},
    {navigation::Green, { // MULTI3A.PCX
        0x1cb6c292160e2c22ULL,0xd411159a5a0d222dULL,0x9be7b5f8546dcaafULL,
        0x7e53bb66de0d35cdULL,0x7eca679ded228af1ULL,0x1c5a969e56e2de98ULL}},
    {navigation::Green, { // MP_LOG.PCX
        0x73a023032c24fa8dULL,0x276fc983cad75926ULL,0xb109de3ebe9deb69ULL,
        0xf953ba6b8766dceaULL,0xd7a27188def9209aULL,0x316296f12a917309ULL}},
    {navigation::Green, { // MP_IPX.PCX
        0xe136d09ae75cbf65ULL,0x4dc5cc44b7211d45ULL,0xde43f7c266450590ULL,
        0x927f8f0d4902fb71ULL,0xa44ad077bcabfbb9ULL,0x667d6d0711b40cdaULL}},
    {navigation::Green, { // MP_HOST.PCX
        0x7768d541aee64b14ULL,0x5a95fea543084cbdULL,0x8cc145f6a9a90fdeULL,
        0xf9fc56a1d0694b7bULL,0xb85c3ff4fc3d51d1ULL,0xc5acb84fed270e11ULL}},
    {navigation::Green, { // MP_HOST2.PCX
        0xa3e6881f1f9bc459ULL,0xcde46cee98d95b57ULL,0xa14398d3fbbe04d9ULL,
        0xf1e534278e2a06dbULL,0x9be0b55706db03c4ULL,0xc00afd09e7ea370cULL}},
    {navigation::Green, { // MP_BW.PCX
        0x5f116f5447e498ecULL,0xcd9b87dd9f2b8c78ULL,0x346d3ba852cd747fULL,
        0xf28d2a632963f337ULL,0x02ba94b00687a9f6ULL,0x8096f135b7e972efULL}},
    {navigation::Green, { // MP_DM.PCX
        0xcdd28271f06a266dULL,0xe0f914d972e7386aULL,0x83bb5e36e97a6c84ULL,
        0xd8efc2b3a5edbaccULL,0x12a8c2ae7c221a73ULL,0xf0fc35a9f4e47782ULL}},
};
constexpr unsigned count=static_cast<unsigned>(Screen::Count);
static_assert(sizeof(sheets)/sizeof(*sheets)==count,"Incomplete front end");

struct Sequence {
    navigation::TileSequence tiles;
    Screen screen=Screen::Count;

    bool accept(const materials::Key& key,const instruments::Rect& box) {
        if (screen!=Screen::Count) return false;
        const auto* sheet=tiles.accept(key,box,sheets);
        if (!sheet) return false;
        screen=static_cast<Screen>(sheet-sheets);
        return true;
    }
};
} // namespace frontend
