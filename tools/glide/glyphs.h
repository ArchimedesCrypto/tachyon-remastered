// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace lettering {
enum Style { Small, Label, Speed, Weapon, Concourse };

// Semantic associations only. Each entry names an observed drawing surface and
// its supported column starts. No original pixel data is needed or stored.
struct Page {
    uint64_t tag;
    unsigned width;
    Style style;
    const char* chars;
    unsigned char columns[8];
    char at(int column) const {
        for (unsigned i = 0; i < 8 && chars[i]; ++i) if (columns[i] == column) return chars[i];
        return 0;
    }
    bool validBox(const instruments::Rect& box, bool courier=false) const {
        if (box.width < 1 || box.width > 16) return false;
        if (style == Concourse) return box.width>=3 && box.left>=10 && box.right()<=169 &&
            box.height==16 && box.top>=310 && box.top<=450 &&
            (box.top-310)%20==0 && box.top!=410;
        if (style == Weapon) return courier && box.height==7 && box.left>=392 &&
            box.right()<=513 && (box.top==366 || box.top==426);
        if (style == Speed && courier) return box.width==6 && box.height==14 &&
            ((box.top==340 && box.left>=240 && box.right()<=281) ||
             (box.top==452 && box.left>=143 && box.right()<=184));
        if (style == Speed) return box.width == 6 && box.height == 14 && box.top == 362 &&
            ((box.left >= 183 && box.right() <= 224) || (box.left >= 419 && box.right() <= 460));
        return box.height == 12 || (style == Label && box.height == 15);
    }
};

constexpr Page pages[] = {
    {0x001bea856a4b88eeULL, 64, Speed, "89", {1,8}},
    {0x059c0dd3db6bfe03ULL, 64, Weapon, "RST", {12,17,22}},
    {0x060716c98d21068fULL, 64, Label, "XYZ[]", {1,11,20,28,39}},
    {0x0f013187786421e0ULL, 64, Label, "+-/", {17,28,37}},
    {0x12bcb5f457169746ULL, 64, Small, "XYZ", {1,9,16}},
    {0x1916932f176172a7ULL, 128, Label, "HILNO", {1,10,30,48,57}},
    {0x1d2a7c312927a94cULL, 128, Label, "HIJKLMNO", {1,10,14,21,30,38,49,58}},
    {0x1f7a3c5aa89ee4c0ULL, 64, Label, "hijklmno", {1,8,12,16,23,27,37,44}},
    {0x203eba1023957fe6ULL, 64, Small, "89:;", {1,8,15,18}},
    {0x31db39b440d25272ULL, 64, Small, " '", {1,46}},
    {0x222a73f981634c2aULL, 64, Weapon, "AE", {6,26}},
    {0x3b5267e85c9b80d3ULL, 64, Label, "Y", {10}},
    {0x3b58cdc4d39cc01bULL, 64, Label, "89", {1,10}},
    {0x4df57bb60cb1d67eULL, 64, Small, "01234567", {1,8,15,22,29,36,43,50}},
    {0x4e3c4d71345dab5eULL, 64, Small, "ABCDEFG", {9,17,24,31,38,44,50}},
    {0x665df5ab08816c2cULL, 64, Small, "PQRSTUVW", {1,8,16,23,30,37,44,52}},
    {0x6a5cb22040c895a5ULL, 64, Label, "pqrstuvw", {1,8,15,21,28,34,41,48}},
    {0x7a2a8161fd418398ULL, 64, Small, "abcdeg", {5,11,17,23,29,40}},
    {0x8315297d48451552ULL, 64, Label, "abcdefg", {6,13,20,27,34,41,47}},
    {0x8f7d69217715e9f4ULL, 128, Label, "PRSTUVW", {1,18,26,34,42,51,60}},
    {0x9dde73d0c421b51cULL, 64, Speed, "01234567", {1,8,15,22,29,36,43,50}},
    {0xaa5c205480ba2890ULL, 64, Small, "hijklmno", {1,7,10,14,20,23,31,37}},
    {0xafe416ee832a7b9bULL, 64, Small, "./", {28,31}},
    {0xbc8e627d9ecf7432ULL, 64, Small, "pqrstuv", {1,7,13,18,24,29,35}},
    {0xc38c42504725271dULL, 128, Label, "PQRSTUVW", {1,9,19,28,37,45,54,63}},
    {0xcca6ab140fdd6bd8ULL, 64, Small, "HIJKLMNO", {1,8,12,18,25,31,40,47}},
    {0xd2d617f08d6bd489ULL, 64, Weapon, "G", {38}},
    {0xe22ea67202ef14c7ULL, 128, Label, "ACE", {11,29,47}},
    {0xe8e92b06e3aa374cULL, 128, Label, "01234567", {1,10,19,28,37,46,55,64}},
    {0xea4d6af45b89eb37ULL, 128, Label, "ABCDEFG", {11,21,30,39,48,56,63}},
    {0xecb5ccaefb63c995ULL, 64, Label, "xyz", {1,9,16}},
    {0xf7b73bcf3bd0cdbfULL, 64, Weapon, "ILN", {6,19,31}},
};

// The control room sends each shortcut underline separately. Text and enabled
// states are still supplied by the game, including the optional Hangar row.
constexpr Page stationPages[] = {
    {0x57d50aa3cc324185ULL,128,Concourse,"ABCDEFG",{6,20,34,46,60,72,84}},
    {0x8c4a206d564cb9b5ULL,128,Concourse,"X_",{1,76}},
    {0x94858a8e6eccbb0eULL,128,Concourse,"HIJLMNO",{1,14,19,47,59,73,87}},
    {0x6daa136555ccde67ULL,128,Concourse,"PRSTW",{1,29,43,57,98}},
    {0xcc966dc1252996b1ULL,128,Concourse," ",{1}},
};
inline const Page* stationPage(const materials::Key& key) {
    if (key.format!=2 || key.palette || key.width!=128 || key.height!=32) return nullptr;
    for (const Page& p : stationPages) if (key.tag==p.tag) return &p;
    return nullptr;
}

inline const Page* page(const materials::Key& key) {
    if (key.palette || key.height != 16 || (key.width != 64 && key.width != 128) || key.format != 2)
        return nullptr;
    for (const Page& p : pages) if (p.tag == key.tag && p.width == key.width) return &p;
    return nullptr;
}

struct Glyph {
    instruments::Panel field;
    char code;
    template<class Triangle, class Color, class Tex>
    bool read(const Page& p, const Triangle* tri, const Color* color, const Tex* uv,
              instruments::Offset offset={}, bool courier=false) {
        // Text is already emitted in the observed screen position. Only
        // the bounds check for the two number displays needs normalization.
        if (!uv || !field.read(tri,color) || !p.validBox(offset.local(field.box),courier)) return false;
        const auto& b = field.box;
        const bool station=p.style==Concourse;
        if (station && !field.signal.same(.220,.941,.055) && !field.signal.same(.996,.996,.996))
            return false;
        const double rows=station ? 32 : 16;
        double start = -1, end = -1, bottom = -1;
        for (int i = 0; i < 2; ++i) {
            const auto& t = uv[i];
            const auto& v = tri[i];
            const double x[] = {v.ax,v.bx,v.cx}, y[] = {v.ay,v.by,v.cy};
            const double s[] = {t.as,t.bs,t.cs}, a[] = {t.at,t.bt,t.ct};
            const double w[] = {t.aoow,t.boow,t.coow};
            for (int j = 0; j < 3; ++j) {
                if (!(w[j] > 0 && w[j] == uv[0].aoow)) return false;
                const double u = p.width*s[j]/w[j], row = rows*a[j]/w[j];
                if (!(u >= 0 && u <= p.width && row >= 0 && row <= rows)) return false;
                double& edge = std::fabs(x[j]-b.left) < .01 ? start : end;
                if (edge < 0) edge = u;
                else if (std::fabs(edge-u) > .01) return false;
                if (std::fabs(y[j]-b.top) < .01) {
                    if (std::fabs(row-1) > .01) return false;
                } else if (bottom < 0) bottom = row;
                else if (std::fabs(bottom-row) > .01) return false;
            }
        }
        if (std::fabs(start-std::round(start)) > .01 || end <= start || end-start > 16 ||
            bottom < (p.style==Weapon ? 8 : station ? 16 : 10) || bottom > (station ? 17 : 16)) return false;
        code = p.at(int(start+.5));
        return code != 0;
    }
};
} // namespace lettering
