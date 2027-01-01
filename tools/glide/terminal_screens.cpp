// SPDX-License-Identifier: LGPL-2.1-or-later
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "terminal.h"
#include "terminal_keys.h"
#include "job_board.h"
#include "terminal_screens.h"

namespace terminal_screens {
namespace {
using namespace terminal;
constexpr Paint black{0,0,0};
Sequence frame;
bool loading=false;
const Tube* retained=nullptr;
bool sky=false;

// Profiles are composed from PLR_BTN1..5. Both keyed and opaque uploads
// occur in the interface. Never consume a button or move its hit target.
bool pilotButton(const materials::Key& k) {
    if (k.width!=256 || k.height!=128) return false;
    switch (k.tag) {
    case 0x67d3c89778920164ULL: case 0xb8fae53fe0fc8e4cULL:
    case 0x2b551711dba89bc0ULL: case 0xad9d956a500336c0ULL:
    case 0x1d42d3cf29f749d4ULL: case 0x6d39280da2b807dcULL:
    case 0xbc2eb341aa27f6a6ULL: case 0x5607bb4cf76266e6ULL:
    case 0xa9946da4ec149051ULL: case 0xef097e85979e5551ULL:
        return true;
    default: return false;
    }
}

// Alternate static sheets outside the 24 live console sequences.
const Tube* original(uint64_t tag) {
    switch (tag) {
    case 0x81451cd5be1688fcULL: // GLOADING
    case 0x0b02c707b147083eULL: // OPTNBKGG
    case 0x6e2f51d1d7f325c4ULL: // BKGLOD2G
        return &greenTube;
    case 0xa9a04da4401d4a92ULL: // ALOADING
    case 0x1216ddcdb7b4b573ULL: // DEBRIEF2
    case 0xe373ac009a9a2ce9ULL: // AGALMAP
        return &amberTube;
    case 0x5bed6ca051548c76ULL: // LOADING
    case 0x7f732bf6b3a6c55bULL: // GPR_BKGD
    case 0xad00e485ad7ba910ULL: // GHW_BKGD / HWR_BKGD
    case 0x5c50fd618a156c5dULL: // BKG_STAT
    case 0x1fb45e6f7ec350cbULL: // GAL_BKGD
    case 0xbf2f701562e8cbb2ULL: // GNW_BKGD
    case 0x420fe3382c907f1dULL: // GJB_BKGD
    case 0xd68bd219c35acb30ULL: // MAP_BKGD
        return &violetTube;
    default: return nullptr;
    }
}
constexpr instruments::Rect aspect{16,432,266,26};

// Top-left 256-square ARGB1555 uploads from GLOADING, ALOADING and LOADING.
// The game owns the illustration, progress and actual mission strings.
bool loadingTile(const materials::Key& k,const instruments::Rect& b) {
    return k.width==256 && k.height==256 && b.at(0,0,256,256) &&
        (k.tag==0x81451cd5be1688fcULL || k.tag==0xa9a04da4401d4a92ULL ||
         k.tag==0x5bed6ca051548c76ULL);
}

// Coordinates are logical pixel boundaries. Keep open contours open where
// the retail frame continues into a neighbouring panel or off the screen.
struct Console {
    const Tube& p;

    void field(navigation::Theme theme,const Canvas& canvas) const {
        const Paint center=mix(p.field,p.line,theme==navigation::Amber ? .19 : .07);
        const double l=canvas.left,r=canvas.right;
        gradient(l,0,r,220,p.edge,center);
        gradient(l,220,r,480,center,p.edge);
        shimmer(295,245,400,260,p.key,.11);
        color(p.line,.032);
        for (int x=canvas.wide ? -100 : 4;x<r;x+=8) tile(x,0,.32,480);
        // Ghosted docking schematic and conduit runs behind the scan lines.
        color(p.line,.14);
        glPushMatrix();
        glTranslated(300,245,0);
        glRotated(-20,0,0,1);
        for (double x:{-95.,75.}) {
            arc(x,0,37,26,0,360,3);
            arc(x,0,44,32,0,360,.7);
        }
        for (double y:{-29.,29.}) line(-95,y,75,y,2);
        line(-78,27,48,90,2);
        line(-58,7,65,69,2);
        arc(95,104,50,32,0,360,3);
        arc(95,104,56,38,0,360,.7);
        line(89,32,101,70,2);
        line(110,19,127,79,2);
        glPopMatrix();
        color(p.line,.1);
        arc(565,438,98,98,0,360,.52);
        line(372,50,372,172,.5);
        line(464,222,534,222,.5);
        line(534,222,534,345,.5);
        line(235,320,235,408,.5);
        line(92,408,235,408,.5);
        raster(l,0,r,480,.36);
    }

    void path(std::initializer_list<Point> points,double radius=8) const {
        // Trim the two legs of each orthogonal elbow by one radius.
        for (double width:{7.,4.,1.42,.44}) {
            color(width<1 ? mix(p.line,white,.46) : p.line,
                  width>5 ? .055 : width>2 ? .13 : 1.);
            Point from=*points.begin();
            for (auto it=points.begin()+1;it!=points.end();++it) {
                const Point b=*it;
                if (it+1==points.end()) {
                    line(from.x,from.y,b.x,b.y,width);
                    break;
                }
                const Point a=it[-1],c=it[1];
                const double dx=a.x-b.x,dy=a.y-b.y,ex=c.x-b.x,ey=c.y-b.y;
                const double u=radius/(std::abs(dx)+std::abs(dy));
                const double v=radius/(std::abs(ex)+std::abs(ey));
                const double x=b.x+dx*u,y=b.y+dy*u;
                line(from.x,from.y,x,y,width);
                const double start=dx+ex>0 ? (dy+ey>0 ? 180 : 90) : (dy+ey>0 ? 270 : 0);
                arc(x+ex*v,y+ey*v,radius,radius,start,start+90,width);
                from={b.x+ex*v,b.y+ey*v};
            }
        }
    }

    void panel(double l,double t,double r,double b,Corners corners=rounded) const {
        slab(l,t,r,b,corners,black,black,.34);
        glowFrame(l,t,r,b,p.line,1.42,corners);
    }

    void tab(double l,double t,double r,double b) const {
        slab(l,t,r,b,{8,8,0,0},black,black,.56);
        glowFrame(l,t,r,b,p.line,1.42,rounded,true);
    }

    void rail(double x,double t,double b) const {
        color(black,.85);
        tile(x,t,13.5,b-t);
        glowLine(x,t,x,b,p.key,.8);
    }

    void recess(double l,double t,double r,double b,double radius=1) const {
        const Corners c{radius,radius,radius,radius};
        band(l,t,r,b,c,false,0,5,p.key,.29,0);
        band(l,t,r,b,c,false,0,.68,p.line,.57,.57);
        slab(l,t,r,b,c,black,black,1);
    }

    void shipyard(const Canvas& canvas) const {
        // Continuous horizontal panels also cover the wide preview redraw.
        const double l=canvas.left,r=canvas.right;
        const Paint rim=mix(black,p.line,.74), face=mix(black,p.line,.42);
        const Paint bed=mix(p.edge,p.field,.38);
        gradient(l,0,r,35,mix(black,face,.72),face);
        gradient(l,35,r,144,p.edge,bed);
        gradient(l,144,r,162,face,bed);
        gradient(l,162,r,470,bed,p.edge);
        gradient(l,470,r,480,face,mix(black,face,.72));
        raster(l,0,r,480,.065);

        slab(392,12,611,35,{8,8,0,0},bed,p.edge,1);
        band(392,12,611,35,rounded,true,-1,0,rim,1,1);
        color(rim);
        tile(10,35,620,1);
        tile(10,36,1,434);
        tile(629,36,1,308);
        tile(362,343,267,1);
        tile(361,343,1,127);
        tile(11,469,350,1);

        // Bevels grow outwards, leaving the full model viewport clear.
        const Corners cut{7,7,7,7};
        auto window=[&](int x,int y,int w,int h) {
            band(x,y,x+w,y+h,cut,false,1,3,black,.52,0);
            band(x,y,x+w,y+h,cut,false,0,1,rim,1,1);
            slab(x,y,x+w,y+h,cut,black,black,1);
        };
        for (int x:{32,152,271,391,511}) window(x,61,96,73);
        window(17,162,335,260);
        const Corners detail{0,8,8,0};
        slab(362,162,624,334,detail,p.edge,bed,1);
        band(362,162,624,334,detail,false,-1,0,rim,1,1);
        // Keep the text rectangle (370,170)-(596,322) free of decoration.
        color(black,.8);
        tile(610,163,12,170);
        color(rim);
        tile(609,163,1,170);
    }

    void inventory() const {
        panel(21,60,262,265,{8,0,0,0});
        rail(247.5,61,264);
        tab(272,16,503,43);
        rail(604.5,44,264);
        panel(272,43,619,265,{0,8,8,0});
        for (int y:{60,160}) for (int x:{290,390,490}) recess(x,y,x+88,y+88);
        tab(21,278,360,308);
        panel(21,308,619,418,{0,8,8,8});
        for (int x:{28,147,265,383,502}) recess(x,314,x+88,402);
    }

    void loadout() const {
        for (int side:{0,1}) {
            glPushMatrix();
            if (side) { glTranslated(640,0,0); glScaled(-1,1,1); }
            panel(-16,39,160,323,{0,11,0,0});
            glowLine(0,64.5,160,64.5,p.line);
            rail(145.5,65,322);
            path({{150,39},{189,0}});
            slab(186,19,316,38,rounded,black,black,.46);
            glPopMatrix();
        }
        slab(168,36,472,325,rounded,black,black,.68);
        recess(185,294,330,313);
        rail(445.5,376,457);
        panel(-16,334,460,458,{0,12,12,0});
        recess(-2,335,142,457);
        color(p.key,.15);
        for (int x=16;x<=124;x+=9) tile(x,350,.35,90);
        for (int y=350;y<=440;y+=9) tile(16,y,108,.35);
        glowLine(143,334,143,458,p.line);
        glowLine(143,375.5,460,375.5,p.line,.85);
    }

    void personnel() const {
        tab(40,66,271,93);
        path({{362,93},{21,93},{21,417},{291,417}});
        glowLine(21,277,362,277,p.line);
        slab(362,21,618,277,rounded,black,black,.72);
        glowFrame(362,21,618,277,p.line);
        recess(272,277,618,417,8);
        glowFrame(272,277,618,417,p.line);
        color(p.line,.14);
        for (int x=319;x<=571;x+=36) tile(x,296,.4,104);
        for (int y=324;y<=396;y+=36) tile(287,y,317,.4);
        brackets(282,286,608,396,5,.7);
    }

    void news() const {
        const double end=presentation::active.wide ? presentation::Layout::R : 640;
        path({{12,-1},{12,52},{presentation::active.wide ? end : 650,52}});
        path({{12,5},{235,5},{235,43}},8);
        glowLine(235,43,end,43,p.line);
        // The TNS masthead is part of the backdrop. Draw its strokes at
        // presentation resolution without changing the game's font state.
        color(p.line);
        arc(28,21,10,10,0,360,.9);
        facet({{28,13},{35,26},{21,26}});
        glPushMatrix();
        glTranslated(46,13,0);
        const double italic[]={1,0,0,0,-.26,1,0,0,0,0,1,0,0,0,0,1};
        glMultMatrixd(italic);
        tile(0,0,17,2.4); tile(7,0,3,16);
        tile(23,0,3,16); line(24,1,39,15,2.7); tile(38,0,3,16);
        for (int y:{0,7,14}) tile(47,y,17,2.3);
        tile(47,1,3,7); tile(61,8,3,7);
        glPopMatrix();
        recess(20,101,310,285);
        path({{12,490},{12,55},{314,55},{314,100},{19,100},{19,286},{314,286},{314,490}});
        glowLine(12,89,314,89,p.line);
        glowLine(12,304,302,304,p.line);
        rail(287.5,305,465);
        glowLine(302,304,302,480,p.line);
        glowLine(287,465,302,465,p.key,.8);
        tab(355,103,654,126);
        panel(328,126,623,397,{8,0,0,8});
        rail(608.5,127,396);
        glowLine(623,397,end,397,p.line);
    }

    void wingmen() const {
        path({{332,-5},{332,32},{627,32},{627,265},{652,265}});
        path({{627,52},{332,52},{332,265},{621,265},{621,81}});
        glowLine(332,81,627,81,p.line);
        glowLine(332,224,621,224,p.line);
        rail(606.5,82,223);
        path({{-8,224},{14,224},{14,455},{283,455},{283,496}});
    }

    void options() const {
        const auto& b=aspect;
        gradient(b.left,b.top,b.right(),b.bottom(),p.field,p.edge,.95);
        glowLine(b.left,b.top,b.right(),b.top,p.line,.85);
        glowLine(b.left,b.bottom(),b.right(),b.bottom(),p.key,.85);
        color(p.hot);
        caption(presentation::active.wide ? "ASPECT: 16:9 WIDESCREEN  (CTRL+W)" :
                                           "ASPECT: 4:3 CLASSIC  (CTRL+W)",
                b.left+b.width*.5,b.top+b.height*.5,9,b.width-18);
        path({{216,38},{25,38},{25,65}},12);
        path({{216,65},{7,65},{7,412},{216,412}},12);
        path({{216,89},{216,21},{632,21},{632,423},{216,423},{216,387}},12);
        for (int y=89;y<=354;y+=53) {
            slab(25,y,216,y+33,{13,0,0,13},p.edge,black,.65);
            path({{216,double(y)},{25,double(y)},{25,y+33.},{216,y+33.}},13);
            if (y<354) glowLine(216,y+33,216,y+53,p.line,1.42);
        }
    }

    void debriefing() const {
        tab(19,17,339,41);
        panel(19,41,618,330,{0,8,8,8});
        glowLine(339,41,339,330,p.line,1.42);
        glowLine(19,236,339,236,p.line);
        rail(324.5,42,235);
        recess(350,100,606,261);
        panel(19,345,339,464);
        panel(352,345,655,464);
    }
};

void paintScreen(Screen screen,navigation::Theme theme,double fade,const Canvas& canvas) {
    // GalSpan's purchase console stays violet at both aspect ratios.
    Console console{screen==Screen::Shipyard && theme==navigation::Violet ? violetTube : tube(theme)};
    if (screen!=Screen::Shipyard) console.field(theme,canvas);
    switch (screen) {
    case Screen::Shipyard: console.shipyard(canvas); break;
    case Screen::Inventory: console.inventory(); break;
    case Screen::Loadout: console.loadout(); break;
    case Screen::Personnel: console.personnel(); break;
    case Screen::News: console.news(); break;
    case Screen::Wingmen: console.wingmen(); break;
    case Screen::Options: console.options(); break;
    case Screen::Debriefing: console.debriefing(); break;
    case Screen::Count: break;
    }
    if (fade>.001) {
        color(black,fade);
        tile(canvas.left,0,canvas.right-canvas.left,480);
    }
}
} // namespace

void reset() {
    loadingPlate()=false;
    previewBackdrop()=nullptr;
    if (presentation::active.wide && (frame.screen==Screen::Shipyard || frame.screen==Screen::Loadout)) {
        static Screen screen;
        static navigation::Theme theme;
        screen=frame.screen;
        theme=frame.theme;
        previewBackdrop()=[](const Canvas& canvas,double fade) { paintScreen(screen,theme,fade,canvas); };
    }
    // All six original tiles (including the bottom right) have now landed.
    if (presentation::active.wide && loading && retained) {
        presentation::widePlate=false;
        extend(retained->edge,retained->field,retained->line,.36,0,false,true,{1,1,1},true);
        loadingPlate()=presentation::widePlate;
    } else if (presentation::active.wide && !presentation::widePlate) {
        if (sky) extend({.006,.009,.022},midnight,ice,0,0,true);
        else if (retained) extend(retained->edge,retained->field,retained->line,.36,0,false);
    }
    retained=nullptr;
    sky=loading=false;
    frame={};
}

bool debriefReject(const materials::Key& k,const char* reason) {
    static unsigned reports=0;
    if (reports>=16 || k.height!=256) return false;
    for (unsigned n=count-1;n<3*count;n+=count)
        for (auto tag:sheets[n].tags) if (tag==k.tag) {
            ++reports;
            if (FILE* log=fopen("OpenGLid.log","a")) {
                fprintf(log,"Debrief tile reject: %s next=%u tag=%016llx size=%ux%u blend=%d src=%x dst=%x depth=%d\n",
                        reason,frame.tiles.next,k.tag,unsigned(k.width),unsigned(k.height),
                        int(OpenGL.Blend),unsigned(OpenGL.SrcBlend),unsigned(OpenGL.DstBlend),
                        int(Glide.State.DepthBufferMode));
                fclose(log);
            }
            return false;
        }
    return false;
}

bool control(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv) {
    instruments::Panel panel;
    if (!panel.read(v,c,150./255,724)) return false;
    const auto& b=panel.box;
    for (const auto& item:controls) {
        const bool arrow=item.width==13;
        if (!contracts::sprite(k,arrow ? 16 : 256,arrow ? 16 : 32) ||
            b.left!=item.left || b.top!=item.top || b.height!=item.height ||
            (b.width!=item.width && !(item.left==584 && b.right()==640)) ||
            !contracts::pictureUV(v,uv,b,k.width,k.height,b.height)) continue;
        for (int j=0;j<4;++j) if (item.tags[frame.theme][j]==k.tag) {
            Draw state;
            const auto& theme=tube(frame.theme);
            const auto p=j==2 ? white : j==1 ? theme.hot : j==3 ? theme.key : theme.line;
            const Paint tint{p.r*c->ar,p.g*c->ag,p.b*c->ab};
            const double alpha=panel.alpha*(j==3 ? .48 : 1.);
            const double y=b.top+b.height*.5+(j==2 ? 1. : 0.);
            if (arrow) {
                const double x=b.left+6.5,d=b.top==43 ? -1. : 1.;
                color(tint,alpha);
                facet({{x,y+d*5.4},{x-4.3,y+d*.2},{x+4.3,y+d*.2}});
                tile(x-2.2,d>0 ? y-4.6 : y-.2,4.4,4.8);
            } else {
                const double l=b.left+1.,r=b.left+item.width-1.;
                const Corners corners{13,13,13,13};
                slab(l,y-13.5,r,y+13.5,corners,j==2 ? theme.edge : theme.field,
                     j==2 ? theme.field : theme.edge,alpha);
                band(l,y-13.5,r,y+13.5,corners,false,-1.5,0,tint,alpha,alpha);
            }
            return true;
        }
    }
    return false;
}

bool textScreen() {
    return loading || frame.screen==Screen::Debriefing || frame.screen==Screen::Shipyard || frame.screen==Screen::Loadout ||
           frame.screen==Screen::Inventory || frame.screen==Screen::Options;
}

bool draw(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    instruments::Panel panel;
    constexpr double full=240./255;
    if (!v || !c || !uv || count<2 || k.palette ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        !plates::enabled()) {
        debriefReject(k,"view or batch");
        frame.tiles.next=0;
        return false;
    }
    if (k.format==2 && textScreen())
        return lettering::draw(k,v,c,uv,count,{},false,lettering::Terminal);
    if (count!=2 || k.format!=11 || (OpenGL.Blend && OpenGL.DstBlend!=GL_ONE_MINUS_SRC_ALPHA))
        return debriefReject(k,"format or blend");
    if (frame.screen==Screen::Debriefing) {
        if (k.height==16 || k.height==32) return control(k,v,c,uv);
        if (k.height==256 && panel.read(v,c)) {
            const auto face=contracts::completionFace(k,panel.box);
            if (face && (contracts::pictureUV(v,uv,panel.box,256,256,161) ||
                         contracts::pictureUV(v,uv,panel.box,256,256,256)))
                return contracts::completion(face,frame.theme,panel.box);
        }
    }
    if (presentation::active.wide && pilotButton(k) && instruments::rectangle(v,panel.box)) sky=true;
    if (frame.screen==Screen::Options && k.width==32 && k.height==32 &&
        (k.tag==0xf745085d9fee787bULL || k.tag==0x89556260e1598118ULL) &&
        panel.read(v,c) && panel.box.width==22 && panel.box.height==22) {
        const auto& b=panel.box;
        presentation::aspectHover=b.left>=aspect.left && b.left<aspect.right() &&
                                  b.top>=aspect.top && b.top<aspect.bottom();
        return false; // Keep the original pointer above the button.
    }
    if (k.height==256) {
        if (!(c->aa>=0 && c->aa<=1) || !panel.read(v,c,c->aa) ||
            !panel.signal.same(c->ar,c->ar,c->ar)) {
            debriefReject(k,"geometry or tint");
            frame.tiles.next=0;
            return false;
        }
        const auto& b=panel.box;
        if (b.left==0 && b.top==0) {
            loading=loadingTile(k,b);
            if (k.width==256 && b.at(0,0,256,256)) {
                retained=original(k.tag);
                sky=k.tag==0x03b0cd98b6c7db33ULL; // FACE
            }
            frame={};
        }
        if (loading) return false;
        // These tiles are unique across all 24 sheets. Replace the first
        // exact tile immediately, then consume only matching continuations.
        if (frame.screen==Screen::Count || frame.screen==Screen::Shipyard || frame.screen==Screen::Debriefing) {
            const auto* sheet=frame.tiles.accept(k,b,sheets);
            if (!sheet && !frame.tiles.next) return debriefReject(k,"sequence");
            const auto screen=static_cast<Screen>(frame.tiles.candidate%terminal_screens::count);
            if (screen==Screen::Shipyard || screen==Screen::Debriefing) {
                if (frame.tiles.next!=1) return frame.screen==screen;
            } else if (!sheet || !panel.signal.same(full,full,full) || c->aa!=1) return false;
            frame.screen=screen;
            frame.theme=sheets[frame.tiles.candidate].theme;
            const double fade=1-c->aa*std::fmin(1.,c->ar/full);
            Draw state;
            Canvas canvas;
            paintScreen(screen,frame.theme,fade,canvas);
            return true;
        }
        return false;
    }
    if (frame.screen==Screen::Count) return false;
    // Only NAV4 pills and right-edge NAV3 returns share the known faces.
    // Leave all content, scroll controls and other sprites to the application.
    if (k.width!=256 || k.height!=32 || !panel.read(v,c,150./255,654) ||
        !panel.signal.same(full,full,full)) return false;
    const auto& b=panel.box;
    const bool primary=b.width==208 && b.right()<=640;
    if (b.height!=29 || (!primary && (b.width!=140 || b.right()<640))) return false;
    const auto face=navigation::buttonFace(k,primary,frame.theme);
    if (!face) return false;
    key(b,face,tube(frame.theme));
    return true;
}
} // namespace terminal_screens
