// SPDX-License-Identifier: LGPL-2.1-or-later
#include "frontend_screens.h"
#include "terminal.h"

namespace frontend {
namespace {
using namespace terminal;
constexpr Paint dark{.001,.003,.004}, violet{.66,.24,.88}, gold{.96,.62,.22};
constexpr Paint teal{.06,.85,.53}, green{.13,.87,.17};
constexpr Corners tight{3,3,3,3};

void field(Paint lamp,double left=0,double right=640) {
    const Paint edge=mix(dark,lamp,.046);
    const Paint center=mix(dark,lamp,.24);
    gradient(left,0,right,255,edge,center);
    gradient(left,255,right,480,center,edge);
    shimmer(314,219,310,218,lamp,.09);
    color(lamp,.095);
    for (int x=left<0 ? -104 : 4;x<right;x+=6) {
        // Fade the fine vertical grid outside the network watermark.
        if (x>=640) color(lamp,.035);
        tile(x,0,.32,480);
    }
    for (int x:{32,373,475,538}) {
        const int y=x==373 ? 274 : 90;
        line(x,0,x,y,.54);
        line(x,y,x+119,y,.54);
    }
    arc(567,437,99,99,0,360,.6);
    for (int j=0;j<38;++j) {
        for (int i=0;i<10;++i) {
            const int bits=(i*37+j*13+i*j)%23;
            if (bits<6) continue;
            tile(628-i*5,60+j*9,3,bits%4+1);
            if (j<16) tile(9+i*5,101+j*9,3,bits%3+1);
        }
    }

    // Four elliptical nodes in the network watermark.
    glPushMatrix();
    glTranslated(307,227,0);
    glRotated(-12,0,0,1);
    for (double width:{13.,7.,1.}) {
        color(width==7 ? dark : lamp,width==7 ? .44 : .105);
        arc(0,-20,128,54,180,360,width);
        arc(0,-20,128,82,0,180,width);
        line(-109,-29,34,55,width);
        line(-109,-29,79,-55,width);
        line(79,-55,58,56,width);
        for (Point p: {Point{-107,-26},Point{80,-55},Point{56,56},Point{125,1}}) {
            disk(p.x,p.y,37,16);
            arc(p.x,p.y,38,17,0,360,width);
        }
    }
    glPopMatrix();
    raster(left,0,right,480,.34);
}

void panel(double l,double t,double r,double b,double shade=.94,Paint lamp=green,
           Corners corners=rounded) {
    slab(l,t,r,b,corners,dark,dark,shade);
    glowFrame(l,t,r,b,lamp,1.16,corners,false,.21);
}

void settings(bool deathmatch) {
    const int x=deathmatch ? 477 : 324;
    glowFrame(x,18,x+142,49,green,1.1,rounded,true);
    panel(3,48,636,431,.47);
    if (deathmatch) {
        panel(465,87,625,399,.16,green,tight);
        glowLine(479,87,479,399,green,.86);
        panel(-12,214,145,354,.92);
        glowLine(0,230,145,230,green);
        panel(-12,354,363,431,.23);
        glowLine(349,354,349,431,green);
        color(dark);
        tile(164,322,146,19);
    } else {
        glowLine(4,237,635,237,green,.82);
        for (int y:{81,273}) {
            panel(178,y,469,y+103);
            color(green,.055);
            for (int u=202;u<452;u+=18) tile(u,y+17,.45,69);
            for (int v=30;v<83;v+=17) tile(202,y+v,244,.45);
        }
    }
}

void lobby(Screen id) {
    const bool blue=id==Screen::Connect || id==Screen::Watermark;
    Canvas canvas;
    field(blue ? teal : green,canvas.left,canvas.right);
    switch (id) {
    case Screen::Connect:
        panel(76,30,565,399,.33,teal);
        panel(196,411,447,435,.96,green,tight);
        break;
    case Screen::Watermark:
        for (int y=48;y<340;y+=31) panel(-12,y,41,y+25,.95,teal,tight);
        break;
    case Screen::Lobby:
    case Screen::Ipx:
        panel(id==Screen::Lobby ? 3 : 7,48,id==Screen::Lobby ? 636 : 633,431,1);
        if (id==Screen::Lobby) glowLine(621,49,621,430,green,.9);
        break;
    case Screen::List:
    case Screen::Host:
        panel(3,48,636,431,id==Screen::Host ? .62 : 1);
        if (id==Screen::Host) {
            color(dark);
            tile(352,50,282,147);
            tile(352,365,282,64);
        }
        glPushMatrix();
        glTranslated(13,59,0);
        glScaled(.526,id==Screen::Host ? .755 : .645,1);
        field(green);
        glPopMatrix();
        glowFrame(13,59,350,id==Screen::Host ? 421 : 369,green,1.1);
        for (int y:{67,121}) {
            panel(27,y,331,y+46,.48);
            panel(32,y+20,326,y+44,1);
        }
        if (id==Screen::Host) {
            panel(417,63,579,176,1,green,tight);
            panel(372,199,649,363,.2);
            glowLine(387,200,387,362,green,.85);
        }
        break;
    case Screen::Login:
        panel(312,44,657,212,1);
        panel(419,59,548,188,1);
        for (int y=43;y<340;y+=31) panel(-18,y,9,y+25,.9,green,tight);
        break;
    case Screen::HostAlt:
        panel(3,48,636,431,.2);
        glowFrame(13,59,626,421,green,.85);
        break;
    case Screen::BaseWar: case Screen::Deathmatch:
        settings(id==Screen::Deathmatch);
        break;
    default: break;
    }
}

void casino(bool face) {
    const int y=face ? 147 : 138;
    if (face) {
        // The second cabinet has its own counter bank and reel spacing.
        for (int inset=0;inset<8;++inset) {
            const double t=inset/7.;
            band(45,53,598,459,{21,21,21,21},false,inset,inset+1,
                 mix(slate,white,1-std::abs(2*t-1)),.7,.7);
        }
        for (int x:{94,262}) glowFrame(x,105,x+105,130,violet,.85,tight);
        for (int y:{175,256,337}) glowFrame(466,y,568,y+23,gold,.8,tight);
        glowFrame(45,53,598,459,violet,2,{21,21,21,21});
        glowFrame(49,57,594,455,gold,.75,{17,17,17,17});
    }
    for (int x:{141,269,397}) {
        const int left=x-(face ? 46 : 0);
        glowFrame(left-1,y-1,left+104,y+242,violet,1,tight);
        for (int row=1;row<=2;++row) {
            const int v=y+row*80;
            color(gold,.51);
            line(left-16,v,left-10,v,.8);
            facet({{left-10.,v-3.},{left-2.,double(v)},{left-10.,v+3.}});
        }
    }
}

} // namespace

void render(Screen screen,unsigned texture) {
    if (screen==Screen::Count) return;
    station::Draw state;
    if (screen>Screen::Face) {
        lobby(screen);
        return;
    }
    const Paint lamp=screen==Screen::Wait ? ice : violet;
    station::picture(texture,0,0,640,480);
    extend({.004,.006,.012},mix(dark,lamp,.022),lamp,0,0,true);
    Canvas canvas;
    switch (screen) {
    case Screen::Wait:
        for (int side:{0,1}) {
            const int start=side ? 565 : 14;
            falloff(start,344,start+61,345,ice,side ? .56 : 0,side ? 0 : .56);
            for (int i=0;i<9;++i) {
                color(ice,.12+.05*i);
                tile(side ? 613-i*5 : 27+i*5,349,1,2+i%3);
            }
        }
        shimmer(319,321,322,42,ice,.095);
        glowLine(82,365,562,365,ice,.56);
        break;
    case Screen::Splash:
        glowFrame(11,11,629,469,violet,1.05,{20,20,20,20});
        panel(-18,134,371,418,.39,violet,{0,19,19,0});
        break;
    case Screen::Credits:
        for (int y:{78,257}) panel(13,y,267,y+160,.97,violet,tight);
        glowLine(canvas.left,44,canvas.right,44,slate,.52);
        break;
    case Screen::Cabinet: case Screen::Face:
        casino(screen==Screen::Face);
        break;
    case Screen::Count: break;
    default: break;
    }
}
} // namespace frontend
