// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <initializer_list>
#include "instruments.h"
#include "keychart.h"

namespace lettering {
enum Style { Small, Label, Speed, Weapon, Concourse, Readout, Heading, KeyTitle, ExitCell, HangarCell, TerminalCell };

// Keep station text tied to the live item or button that owns it. The
// preview, both scroll tracks and the footer have independent draw calls.
inline bool contractBox(Style style, const instruments::Rect& b) {
    if (b.width<1 || b.width>16) return false;
    if (style==Heading)
        return b.height==14 && ((b.top==32 && b.left>=339 && b.right()<=617) ||
               (b.top==393 && b.left>=66 && b.right()<=274) ||
               (b.top==448 && b.left>=500 && b.right()<=640));
    if (b.height!=12) return false;
    if (style==Label)
        return (b.top==219 && b.left>=23 && b.right()<=314) ||
               ((b.top==157 || b.top==282 || b.top==406) && b.left>=339 && b.right()<=468);
    if (style!=Readout) return false;
    if (b.left>=34 && b.right()<=299 && b.top>=240 && b.bottom()<=380)
        return (b.top-240)%12==0;
    if (b.left<474 || b.right()>604) return false;
    for (const int start:{61,186,310}) {
        const int y=b.top-start;
        if ((y>=0 && y<=84 && y%12==0) || y==83) return true;
    }
    return false;
}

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
    bool validBox(const instruments::Rect& box, bool courier=false, bool bora=false) const {
        if (box.width<1) return false;
        if (style==HangarCell) return box.height==14 && box.width<=18 && box.top>=425 && box.bottom()<=454;
        if (style==TerminalCell)
            return box.width<=34 && (box.height==10 || box.height==12 || box.height==14 ||
                box.height==15 || box.height==16 || box.height==18 || box.height==20);
        if (style==ExitCell)
            return keychart::exitRole(box,false)!=keychart::Unused ||
                   keychart::exitRole(box,true)!=keychart::Unused;
        if (style==KeyTitle)
            return keychart::role(box,false)==keychart::Title ||
                   keychart::role(box,true)==keychart::Title;
        if (style==Heading && box.top>=32 && box.bottom()<=413)
            return box.width<=(tag==0x840be22d22958cf1ULL ? 34 : 28) &&
                   box.height>=1 && box.height<=28 && box.left>=19 && box.right()<=620;
        if (box.width>16) return false;
        if (style==Readout)
            return box.height==12 && ((box.left>=28 && box.top>=420 && box.top<=456 &&
                (box.top-420)%12==0) || (box.left>=19 && box.right()<=620 &&
                box.top>=32 && box.bottom()<=413));
        if (style==Heading)
            return box.height==14 && ((box.top==14 && box.left>=102 && box.right()<=195) ||
                (box.top==430 && box.left>=300 && box.right()<=638));
        if (style == Concourse) return box.width>=3 && box.left>=10 && box.right()<=169 &&
            box.height==16 && box.top>=310 && box.top<=450 &&
            (box.top-310)%20==0 && box.top!=410;
        if (bora && style==Weapon)
            return box.height==7 && box.left>=121 && box.right()<=238 && (box.top==387 || box.top==428);
        if (bora && style==Speed)
            return box.width==6 && box.height==14 &&
                   ((box.top==458 && box.left>=412 && box.right()<=495) ||
                    ((box.top==377 || box.top==437) && box.left>=130 && box.right()<=162) ||
                    (box.top==443 && box.left>=551 && box.right()<=588));
        if (style == Weapon) return courier && box.height==7 && box.left>=392 &&
            box.right()<=513 && (box.top==366 || box.top==426);
        if (style == Speed && courier) return box.width==6 && box.height==14 &&
            ((box.top==340 && box.left>=240 && box.right()<=281) ||
             (box.top==452 && box.left>=143 && box.right()<=184));
        if (style == Speed) {
            if (box.width!=6 || box.height!=14) return false;
            // The Orion reserves three cells for the active launcher's rounds.
            if (box.top==454) return box.left==178 || box.left==184 || box.left==190;
            return box.top==362 && ((box.left>=183 && box.right()<=224) ||
                (box.left>=419 && box.right()<=460));
        }
        return box.height == 12 || (style == Label && box.height == 15);
    }
};

constexpr Page pages[] = {
    {0x001bea856a4b88eeULL, 64, Speed, "89", {1,8}},
    {0x059c0dd3db6bfe03ULL, 64, Weapon, "RST", {12,17,22}},
    {0x060716c98d21068fULL, 64, Label, "XYZ[]", {1,11,20,28,39}},
    {0x0f013187786421e0ULL, 64, Label, "*+-./", {11,17,28,33,37}},
    {0x12bcb5f457169746ULL, 64, Small, "XYZ", {1,9,16}},
    {0x1916932f176172a7ULL, 128, Label, "HIKLMNO", {1,10,21,30,37,48,57}},
    {0x1d2a7c312927a94cULL, 128, Label, "HIJKLMNO", {1,10,14,21,30,38,49,58}},
    {0x1f7a3c5aa89ee4c0ULL, 64, Label, "hijklmno", {1,8,12,16,23,27,37,44}},
    {0x203eba1023957fe6ULL, 64, Small, "89:;", {1,8,15,18}},
    {0x31db39b440d25272ULL, 64, Small, " '", {1,46}},
    {0x3498f4a233dbd967ULL, 64, Small, "y", {7}},
    {0x222a73f981634c2aULL, 64, Weapon, "AE", {6,26}},
    {0x3b5267e85c9b80d3ULL, 64, Label, "YZ[]", {10,19,27,38}},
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
    {0xafe416ee832a7b9bULL, 64, Small, "-./", {23,28,31}},
    {0xbc8e627d9ecf7432ULL, 64, Small, "pqrstuv", {1,7,13,18,24,29,35}},
    {0xc38c42504725271dULL, 128, Label, "PQRSTUVW", {1,9,19,28,37,45,54,63}},
    {0xcca6ab140fdd6bd8ULL, 64, Small, "HIJKLMNO", {1,8,12,18,25,31,40,47}},
    {0xd2d617f08d6bd489ULL, 64, Weapon, "G", {38}},
    {0xe22ea67202ef14c7ULL, 128, Label, "ABCDEFG", {11,20,29,38,47,54,61}},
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

// The stations draw chart buttons with a medium face, sector readouts with
// a small one and region names with a doubled medium face. Keep these pages
// scoped to an active chart, even where identifiers overlap the flight HUD.
constexpr Page chartPages[] = {
    {0x1916932f176172a7ULL,128,Readout,"HIKLMNO",{1,10,21,30,37,48,57}},
    {0xf429ef0c42e3c913ULL,64,Readout,"hijklmno",{1,8,12,16,23,27,37,44}},
    {0x05a6a8f32c201633ULL,64,Readout,"abcdefg",{6,13,20,27,34,41,46}},
    {0x5326a5b0d1571816ULL,64,Readout,"pqrstuvw",{1,8,15,21,28,35,42,49}},
    {0xde1070fe81765fc3ULL,64,Readout," ",{1}},
    {0x8f7d69217715e9f4ULL,128,Readout,"PRSTVW",{1,18,26,34,51,60}},
    {0xabe9cf4234fbc158ULL,64,Readout,":",{17}},
    {0xe22ea67202ef14c7ULL,128,Readout,"ABCDEFG",{11,20,29,38,47,54,61}},
    {0xbef288144f6e967fULL,64,Readout,"yz",{8,15}},
    {0x3b5267e85c9b80d3ULL,64,Readout,"YZ",{10,19}},
    {0x5c25866e34863105ULL,128,Heading,"ABCDEFG",{15,28,40,51,63,73,83}},
    {0x9dff014f384d59c0ULL,128,Heading,"abcdefg",{6,15,25,34,43,52,59}},
    {0xacbd1e644c6aeb19ULL,64,Heading,"hijlmno",{1,10,14,28,32,46,55}},
    {0xd51002d659e45daaULL,128,Heading,"prstuv",{1,19,27,36,44,53}},
    {0xfe22909d8c493468ULL,128,Heading," ",{1}},
    {0x8be2874a9922109cULL,128,Heading,"HIJKLMNO",{1,13,20,29,41,51,66,78}},
    {0x840be22d22958cf1ULL,128,Heading,"PQRSTUW",{1,12,25,36,47,58,81}},
    {0x5c4ecd332f2d65e4ULL,128,Heading,"XY_",{1,14,66}},
    {0x47ca91cec3bcd1b8ULL,64,Heading,"y",{11}},
};
inline const Page* chartPage(const materials::Key& key) {
    if (key.format!=2 || key.palette || key.height!=16) return nullptr;
    for (const Page& p : chartPages) if (key.tag==p.tag && key.width==p.width) return &p;
    return nullptr;
}

inline const Page* page(const materials::Key& key) {
    if (key.palette || key.height != 16 || (key.width != 64 && key.width != 128) || key.format != 2)
        return nullptr;
    for (const Page& p : pages) if (p.tag == key.tag && p.width == key.width) return &p;
    return nullptr;
}

// Additional verified punctuation and larger title cells from the control
// overlay. No default assignments, localized strings or input state live here.
constexpr Page bindingPages[] = {
    {0x8be2874a9922109cULL,128,KeyTitle,"HK",{1,29}},
    {0x5c25866e34863105ULL,128,KeyTitle,"ACE",{15,40,63}},
    {0x5c4ecd332f2d65e4ULL,128,KeyTitle,"Y",{14}},
    {0x840be22d22958cf1ULL,128,KeyTitle,"RT",{25,47}},
    {0x62fb1f6b33e3a24aULL,128,KeyTitle,":",{23}},
    {0xdc9196d9a24e2796ULL,64,Label," '",{1,54}},
    {0x0f013187786421e0ULL,64,Label,"*+-./",{11,17,28,33,37}},
    {0x3b58cdc4d39cc01bULL,64,Label,"89;<>",{1,10,23,27,41}},
    {0x8315297d48451552ULL,64,Label,"`abcdefg",{1,6,13,20,27,34,41,47}},
    {0xecb5ccaefb63c995ULL,64,Label,"xyz|",{1,9,16,28}},
};

inline const Page* bindingPage(const materials::Key& key) {
    if (key.format!=2 || key.palette || key.height!=16) return nullptr;
    for (const Page& p:bindingPages) if (key.tag==p.tag && key.width==p.width) return &p;
    const Page* p=page(key);
    return p && p->style==Label ? p : nullptr;
}

// Flight confirmation text is selected by the game, including the two
// available input keys. Keep the punctuation local to this exact layout.
constexpr Page exitPages[] = {
    {0x840be22d22958cf1ULL,128,ExitCell,"QTU",{12,47,58}},
    {0x8be2874a9922109cULL,128,ExitCell,"IM",{13,51}},
    {0xfe22909d8c493468ULL,128,ExitCell," ",{1}},
    {0x5c25866e34863105ULL,128,ExitCell,"AEG",{15,63,83}},
    {0x62fb1f6b33e3a24aULL,128,ExitCell,":",{23}},
    {0xe22ea67202ef14c7ULL,128,ExitCell,"A",{11}},
    {0xf429ef0c42e3c913ULL,64,ExitCell,"hilmno",{1,8,23,27,37,44}},
    {0x05a6a8f32c201633ULL,64,ExitCell,"abcdefg",{6,13,20,27,34,41,46}},
    {0x5326a5b0d1571816ULL,64,ExitCell,"pqrstuw",{1,8,15,21,28,35,49}},
    {0xde1070fe81765fc3ULL,64,ExitCell," ",{1}},
    {0xbef288144f6e967fULL,64,ExitCell,"y",{8}},
    {0x6bec09cbeb4689eaULL,64,ExitCell,"./",{33,37}},
    {0xabe9cf4234fbc158ULL,64,ExitCell,"?",{46}},
    {0x3b5267e85c9b80d3ULL,64,ExitCell,"Y[]",{10,27,38}},
    {0x1916932f176172a7ULL,128,ExitCell,"N",{48}}
};
inline const Page* exitPage(const materials::Key& key) {
    if (key.format!=2 || key.palette || key.height!=16) return nullptr;
    for (const Page& p:exitPages) if (key.tag==p.tag && key.width==p.width) return &p;
    return nullptr;
}

// Additional observed columns for the station. Separate these from the
// map so a new letter on one screen cannot change the other's coverage.
constexpr Page offerPages[] = {
    {0x9dff014f384d59c0ULL,128,Heading,"abcdefg",{6,15,25,34,43,52,59}},
    {0xd51002d659e45daaULL,128,Heading,"prstu",{1,19,27,36,44}},
    {0x8be2874a9922109cULL,128,Heading,"HIJLMNO",{1,13,20,41,51,66,78}},
    {0xdc9196d9a24e2796ULL,64,Label," ",{1}},
    {0x05a6a8f32c201633ULL,64,Readout,"abcdefg",{6,13,20,27,34,41,46}},
    {0x5326a5b0d1571816ULL,64,Readout,"pqrstuvw",{1,8,15,21,28,35,42,49}},
    {0x8f7d69217715e9f4ULL,128,Readout,"PRSTUVW",{1,18,26,34,42,51,60}},
    {0xf429ef0c42e3c913ULL,64,Readout,"hijklmno",{1,8,12,16,23,27,37,44}},
    {0xe22ea67202ef14c7ULL,128,Readout,"ABCDEFG",{11,20,29,38,47,54,61}},
    {0xbef288144f6e967fULL,64,Readout,"xyz",{1,8,15}},
    {0xabe9cf4234fbc158ULL,64,Readout,"89:",{1,9,17}},
    {0xde566c3b46413411ULL,64,Readout,"0124567",{1,9,15,31,39,47,55}},
    {0x6bec09cbeb4689eaULL,64,Readout,"-,-.",{11,24,28,33}},
    {0xa11f53c0399a972dULL,64,Readout,"'",{8}},
    {0xde1070fe81765fc3ULL,64,Readout," !'",{1,7,55}},
    {0x2ed114f197fe7defULL,64,Readout,".",{25}}
};
inline const Page* offerPage(const materials::Key& key) {
    if (key.format!=2 || key.palette || key.height!=16) return nullptr;
    for (const Page& p:offerPages) if (key.tag==p.tag && key.width==p.width) return &p;
    const auto* chart=chartPage(key);
    if (chart) return chart;
    const auto* detail=page(key);
    return detail && detail->style==Label ? detail : nullptr;
}

// A page may have different subsets of its eight columns recorded by
// different screens. Merge only observed columns with the same upload key.
inline Page terminalPage(const materials::Key& key,char (&chars)[9]) {
    Page result{key.tag,key.width,TerminalCell,chars,{}};
    if (key.format!=2 || key.palette || (key.height!=16 && key.height!=32)) return result;
    unsigned used=0;
    auto merge=[&](const auto& table) {
        for (const Page& p:table) {
            if (p.tag!=key.tag || p.width!=key.width || p.style==Speed || p.style==Weapon) continue;
            for (unsigned i=0;i<8 && p.chars[i];++i) {
                if (result.at(p.columns[i]) || used==8) continue;
                result.columns[used]=p.columns[i];
                chars[used++]=p.chars[i];
            }
        }
    };
    if (key.height==32) merge(stationPages);
    else {
        merge(offerPages);
        merge(chartPages);
        merge(bindingPages);
        merge(exitPages);
        merge(pages);
    }
    return result;
}

struct Glyph {
    instruments::Panel field;
    char code=0;
    double opacity=1;
    unsigned copies=1;
    template<class Triangle, class Color, class Tex>
    bool read(const Page& p, const Triangle* tri, const Color* color, const Tex* uv,
              instruments::Offset offset={}, bool courier=false, bool job=false, bool flight=false, bool bora=false, unsigned pageHeight=16) {
        // Text is already emitted in the observed screen position. Only
        // the bounds check for the two number displays needs normalization.
        if (!uv || !color) return false;
        const bool chart=p.style==Heading || p.style==Readout;
        opacity=flight || chart || job || p.style==TerminalCell || p.style==HangarCell ? color->aa : 1;
        // Names over distant contacts can straddle the view. The driver
        // clips the complete triangles in the same viewport as the world.
        // Never relax the bounds of counters, controls or menu captions.
        const int margin=flight && !job && p.style==Small ? 96 : 0;
        if (!(opacity>=0 && opacity<=1) || !field.read(tri,color,opacity,p.style==HangarCell ? 654 : 640,margin)) return false;
        if (job ? !contractBox(p.style,field.box) : !p.validBox(offset.local(field.box),courier,bora)) return false;
        const auto& b = field.box;
        const bool station=p.style==Concourse;
        // The region name grows in place. It then holds its size as the
        // game fades out the foreground and shadow in separate batches.
        if (!job && p.style==Heading && b.top>=32 && b.bottom()<=413 &&
            !field.signal.same(0,0,0) && !field.signal.same(.996,.996,.996)) return false;
        if (station && !field.signal.same(.220,.941,.055) && !field.signal.same(.996,.996,.996))
            return false;
        const double rows=station ? 32 : pageHeight;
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
        // The W in the southeast region name spans 34 logical pixels
        // at full size and has an 18-wide source cell.
        const bool wide=(p.style==TerminalCell || (!job && p.style==Heading && b.top>=32 && b.bottom()<=413)) &&
                        p.at(int(start+.5))=='W';
        if ((b.width>28 && !wide) || std::fabs(start-std::round(start)) > .01 ||
            end <= start || end-start > (wide ? 18 : 16) ||
            bottom < (p.style==Weapon ? 8 : station ? 16 : 10) || bottom > (station || rows==32 ? 17 : 16)) return false;
        code = p.at(int(start+.5));
        // The ellipsis arrives as one cell. Render three regular periods.
        copies=(job || p.style==TerminalCell) && p.tag==0x2ed114f197fe7defULL && code=='.' ? 3 : 1;
        return code!=0 && (copies==1 || b.width==9);
    }
};
} // namespace lettering
