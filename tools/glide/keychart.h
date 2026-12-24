// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace keychart {
using instruments::Panel;
using instruments::Rect;
enum Part { Unknown, Tab, Body, ExitTab, ExitBody };

// This sheet also appears in other windows. Check the whole panel in
// rendering order, including all corners, before taking over its background.
inline bool sheet(const materials::Key& k) {
    return k.tag==0x0b23d3fd2f722a6dULL && k.width==64 && k.height==64 &&
           k.format==2 && !k.palette;
}

constexpr Rect tab[]={
    {132,32,96,11},{120,20,12,12},{228,20,12,12},
    {132,20,96,12},{120,32,12,11},{228,32,12,11}
};
constexpr Rect body[]={
    {132,55,386,380},{120,43,12,12},{518,43,12,12},
    {120,435,12,12},{518,435,12,12},{132,43,386,12},
    {132,435,386,12},{120,55,12,380},{518,55,12,380}
};

constexpr Rect exitTab[]={
    {212,82,84,6},{200,70,12,12},{296,70,12,12},
    {212,70,84,12},{200,82,12,6},{296,82,12,6}
};
constexpr Rect exitBody[]={
    {212,100,216,58},{200,88,12,12},{428,88,12,12},
    {200,158,12,12},{428,158,12,12},{212,88,216,12},
    {212,158,216,12},{200,100,12,58},{428,100,12,58}
};

struct Window {
    Part stage=Unknown;
    bool confirmation() const { return stage==ExitTab || stage==ExitBody; }
    Part accept(const Panel* p, long n) {
        const bool title=n==6 && stage==Unknown;
        if (!p || (!title && !(n==9 && (stage==Tab || stage==ExitTab)))) return Unknown;
        const bool prompt=title ? p[0].box.left==212 : stage==ExitTab;
        const Rect* layout=title ? (prompt ? exitTab : tab) : (prompt ? exitBody : body);
        for (long i=0;i<n;++i) {
            const auto& b=layout[i];
            if (!p[i].box.at(b.left,b.top,b.width,b.height) ||
                !p[i].signal.same(0,0,.251)) return Unknown;
        }
        return stage=title ? (prompt ? ExitTab : Tab) : (prompt ? ExitBody : Body);
    }
};

enum ExitRole { Unused, Warning, Message, Decision };
inline ExitRole exitRole(const Rect& b,bool shadow) {
    const int d=shadow ? 2 : 0;
    const int x=b.left-d, y=b.top-d, right=b.right()-d;
    if (b.width<1 || b.width>14) return Unused;
    if (b.height==14 && y==73 && x>=207 && right<=301) return Warning;
    if (b.height!=12) return Unused;
    if (x>=210 && right<=430 && (y==98 || y==110 || y==122)) return Message;
    if (y==146 && ((b.width==4 && (x==304 || x==332)) ||
                   (b.width==8 && (x==308 || x==316 || x==324)))) return Decision;
    return Unused;
}

// Match the two-pixel offset of the game's own shadows. Column text and
// assignments are dynamic, even when the cockpit is hidden or moving.
enum Role { Other, Title, Head, Action, Binding, Guide };
inline Role role(const Rect& b, bool shadow) {
    const int d=shadow ? 2 : 0;
    const int x=b.left-d, y=b.top-d;
    if (x<128 || b.right()-d>522 || b.width<1 || b.width>16) return Other;
    if (b.height==17 && y==24 && b.right()-d<=232) return Title;
    if (b.height==15 && y==49) return Head;
    if (b.height==15 && y==427) return Guide;
    if (b.height!=12 || y<66 || y>414 || (y-66)%12) return Other;
    return x>=346 ? Binding : Action;
}
} // namespace keychart
