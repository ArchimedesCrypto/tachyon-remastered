// SPDX-License-Identifier: LGPL-2.1-or-later
// A presentation surface for the local OpenGLide build. Input stays with the game.
#pragma once
#include <algorithm>
#include "layout.h"
#include "scene.h"
#include "GLRender.h"
#include "orbit.h"
#include "atmosphere.h"
#include "sky_keys.h"
#include "sable.h"
#include "launchmask.h"
#include "engine_bridge.h"
#include "instruments.h"
#include "yard.h"

namespace presentation {
Layout active{};
bool widePlate=false;
bool aspectHover=false, flight=false;
static HWND backdrop = nullptr;
static HWND drawable = nullptr;
static const char surfaceClass[] = "LocalGlidePresentation1";

static LRESULT CALLBACK surfaceProc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    if (message == WM_NCHITTEST) return HTTRANSPARENT;
    if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
    return DefWindowProcA(window, message, wp, lp);
}

static Rect display{};
static int preference=-1;
static bool keyHeld=false, buttonHeld=false, debouncing=false;
static DWORD lastKey=0, lastQ=0;
static bool qHeld=false, qDebouncing=false;
bool remasterNotice=false;
DWORD aspectStarted=0;
bool aspectNotice=false;

static int renderHeight(int nativeHeight) {
    char value[16]={};
    const DWORD length=GetEnvironmentVariableA("TACHYON_RENDER_HEIGHT",value,sizeof(value));
    if (length && length<sizeof(value)) {
        int h=0;
        for (DWORD i=0;i<length;++i) {
            if (value[i]<'0' || value[i]>'9' || h>2160) return Layout::snapHeight(nativeHeight);
            h=h*10+value[i]-'0';
        }
        if (h>=720 && h<=2160) return Layout::snapHeight(h);
    }
    return Layout::snapHeight(nativeHeight);
}

static Rect fit(int screenW,int screenH,bool wide) {
    const int units=wide ? 16 : 12;
    const int w=MulDiv(screenH,units,9), h=MulDiv(screenW,9,units);
    const int dw=w<screenW ? w : screenW, dh=h<screenH ? h : screenH;
    return {(screenW-dw)/2,(screenH-dh)/2,dw,dh};
}

// A CPU-clipped camera can still have an ordinary full Glide clip. Only
// commit its evidence after WorldView has rejected previews and subviews.
static bool cameraBatch=false, openingBatch=false, fullHeightBatch=false;
static bool& cameraFrame=camera().cinematic;
bool fullFlight() { return wideView() && flight && !cameraFrame; }

// The moving berth is CPU-clipped to the legacy raster. Identify its
// indexed level-zero textures before choosing a projection for the frame.
static bool& hangarFrame=camera().hangar;
static bool hangarBatch=false, interfaceBatch=false, shadowBatch=false;
static void cropEarlyWorld();
// HUD draws invalidate camera history, never work already submitted to this target.
struct Picture {
    bool emittedCinematicWorld=false, croppedThisFrame=false;
    int launch=0, edge=0;
    bool opening=false, closing=false;
    Rect raster{};
    void advance() {
        launch=hangarFrame || roomSubmitted() || opening ? 2 : (std::max)(0,launch-1);
        roomSubmitted()=false;
        closing=(camera().bars || emittedCinematicWorld) && !launch;
        if (!launch && !closing) edge=0;
        opening=emittedCinematicWorld=croppedThisFrame=false;
        raster={};
    }
};
static Picture picture;
static unsigned expandedDepth=0;
static instruments::Rect fadeBatch{};

// The cockpit return can leave a uniform brightness/fade quad clipped to
// the central 4:3 rectangle. Only the tint spans the picture. Instrument
// vertices retain their own viewport and the original logical pitch.
static bool transitionFade(const TVertexStruct* v,const TColorStruct* colors,bool flat) {
    TVertexStruct pair[2];
    if (flat) {
        if (!instruments::stationPair(v,pair)) return false;
        v=pair;
    }
    instruments::Rect box;
    if (!colors || !instruments::rectangle(v,box) || box.left>1 || box.right()<639) return false;
    const int y=int(Glide.State.ClipMinY);
    if (!(box.top<=1 && box.bottom()>=479) &&
        !(y>0 && y<=60 && box.top>=y && box.top<=y+1 &&
          box.bottom()>=479-y && box.bottom()<=480-y)) return false;
    for (int i=0;i<2;++i)
        for (auto c:{&colors[i].ar,&colors[i].br,&colors[i].cr})
            if (memcmp(c,&colors[0].ar,4*sizeof(float))) return false;
    fadeBatch=box;
    return true;
}
static bool hangarMaterial(const materials::Key& k) {
    if (k.format!=5 || !k.palette) return false;
    switch (k.tag) {
    // AGTHANG.PAK
    case 0x12eedd36de9508e1ULL: case 0x2e45109004eae845ULL: case 0xa44b7ac47305c944ULL:
    case 0x7fc108d6cf4ca9f9ULL: case 0x5cad2254046f6bfdULL: case 0x32a59fa4675c8a1cULL:
    case 0xd68cdd016c68ff3dULL: case 0xebe5a1f0e33e6a02ULL: case 0x089f4ba349f46bc4ULL:
    case 0xa0731daa7e04319aULL: case 0xdf4368a5ec5f1e69ULL: case 0x34a6b808766f5334ULL:
    case 0xf28b45b563618c3dULL: case 0x044572a36dd2a408ULL: case 0x42d4412a6a4d95feULL:
    case 0xf27d195e7731fd87ULL: case 0x13c28eb42c30cf05ULL: case 0xfa7e9e728138b208ULL:
    case 0xfe5740cbd64efc05ULL: case 0x64f91bc8843c7916ULL: case 0xf94f9d93253347d3ULL:
    case 0x329740cd8509d5c3ULL: case 0xe4972ac0bda7b29aULL: case 0x04d2cabb016ed025ULL:
    case 0x2e3b3c348a481bbcULL: case 0xb39146ae8cd61b75ULL: case 0x013f5e3bfc7dacf3ULL:
    case 0xb36f66c6af1d0f61ULL: case 0xbc05c3a2d5392a3eULL: case 0x563fc1e69e85ed42ULL:
    case 0x991c3ca4233ad556ULL: case 0x7e5dde396d794390ULL: case 0xd2c81de95319985bULL:
    case 0xddb9e16b451326c9ULL: case 0xe732e8b4a74e96adULL:
    // HUBHANG.PAK
    case 0xd4eec5be6be805beULL: case 0x1982bfd6616bcb6fULL: case 0x041b7459b7a5171dULL:
    case 0xe5d6ca93e2c14f35ULL: case 0xf6bcd101b0ae295aULL: case 0x4bade00e2b20d3ccULL:
    case 0x2c75f583a1cf27ebULL: case 0xb46799767eee43feULL: case 0xbcd34042ae7056b4ULL:
    case 0x91ed54e80923e4a8ULL: case 0x830a20a8405352eaULL: case 0x9326e95accc47850ULL:
    case 0xa815b2566cb3b62aULL: case 0x49416a2d7160d17aULL: case 0x4a6c2b1323a9f1f9ULL:
    case 0x75e3b722059651a5ULL: case 0x836011000b1cc580ULL: case 0x2e35afb72a8cdd4aULL:
    case 0xf9a3c68ed7953bd1ULL: case 0x4ebc5d36f4e309e8ULL: case 0x3c1c1b8d2e549cc9ULL:
    case 0x83089b8bab777877ULL: case 0x5e197f9a57aa0bebULL: case 0xfc11782ac4d15db5ULL:
    case 0xab744aecfd357043ULL: case 0x96e750f82e5affc2ULL: case 0x20e0c71865eba30eULL:
    case 0xba99bf63b0d69abdULL:
    // FRNTHANG.PAK
    case 0xfea18923db9e326dULL: case 0xa924bac95d540da8ULL: case 0x30aabd98cd8005b9ULL:
    case 0xc2b1378f552b8afbULL: case 0x7c89dd2e67f38b3fULL: case 0x929a5bcf82ffc22dULL:
    case 0x1ce6f13444c54de1ULL: case 0xde30137571a8272dULL: case 0x93f00185132f368bULL:
    case 0x269e4a3c0bd31694ULL: case 0xef3c5248495579f7ULL: case 0xc2ac9c2cf3cce04cULL:
    case 0x150a160380bdd600ULL: case 0xe6723d3c202ab1f5ULL: case 0xdecab759019f95b9ULL:
    case 0x8ec0bbd90f00d239ULL: case 0x9ee47180f1621f38ULL: case 0x91d0b14692e843d5ULL:
    case 0x7d5f6a39714f0c13ULL: case 0x4150326b528b7224ULL:
    // GALHNGA.PAK
    case 0x41306376159b2f93ULL: case 0x1c3018433d51048fULL: case 0x2b4f3e59ee443b43ULL:
    case 0xefe74202253e9d9aULL: case 0x7a3441ee2fffe249ULL: case 0xe2bc8803ddefde1fULL:
    case 0xf23442c61eca942fULL: case 0xd14b0ecfdc9f6640ULL: case 0x7acfaa2393c842a2ULL:
    case 0xe1a39067506f14ffULL: case 0x0957c01a81b25d4dULL: case 0xf4e7c0bcffa500f5ULL:
    case 0x0c760a40bb456aa0ULL: case 0xfa0ff166a139c8d4ULL: case 0xaf6cb8727c207d5dULL:
    case 0x1677a814338104caULL: case 0xcefa454462ba89a6ULL: case 0x6678655bc37068e9ULL:
    // GALHNGB.PAK
    case 0xd32527aba5543660ULL: case 0x3e51cdca91b0111eULL: case 0x4ed905882b66375aULL:
    case 0xb5f5c4d0941688a4ULL: case 0x9290b8f7ca665f3cULL: case 0x2fa291156461f11fULL:
    case 0x8bb420d38aa27622ULL: case 0x467f26b00051c530ULL: case 0x20bb9d4c50b9e506ULL:
    case 0x12d7928fd363d686ULL: case 0xc4df69f58c1462cdULL: case 0x559ede8e90b2879eULL:
    case 0xd6357d7ccb367b69ULL: case 0xea4e5325327eed76ULL: case 0xdecb6abaa89d989fULL:
    case 0x2bd1edc2f777469eULL: case 0x51370d3305e176c1ULL: case 0x28bd3130733b1cb7ULL:
    case 0xabd4bf69900084b0ULL: case 0xa063241a87c2f973ULL:
    // BHANGA.PAK
    case 0x45871cb311ae29ffULL: case 0xcf31178724d294ffULL: case 0x8380d35591a077dbULL:
    case 0x8373fc2ef4765814ULL: case 0xd9cc20780714af63ULL: case 0xa4bb42a5fce2c741ULL:
    case 0xcead3e742936ed90ULL: case 0x23af9e111802ae98ULL: case 0x805b904f580789acULL:
    case 0x4de5eea7291a3a4aULL: case 0x550fdd9ab4ad4d4aULL: case 0x130acc3afa6585fcULL:
    case 0x8efb7dfe5a0563abULL: case 0x7e66439aa44c7090ULL: case 0x6cb0f4ba82e49c4dULL:
    case 0xdd9f5406dbd257ccULL: case 0xd344202b743a10c3ULL: case 0x3ea78ca3c95a81b0ULL:
    case 0xf7bb0f8ba7178bc5ULL: case 0x840d8e3fb221f29fULL: case 0xf23960bcb934a3a8ULL:
    case 0xc90f883f6ab2a3a8ULL: case 0xe6b74b480f50a97dULL: case 0x91291a1176927592ULL:
    case 0x68f2bd49dec1dad7ULL: case 0xe036fba41174def5ULL: case 0x911dd0ad908a58efULL:
    case 0x65965e48eaa0017fULL: case 0xe226a4a1cc547588ULL: case 0xedbb9a55cd535be2ULL:
    case 0x4b487679d34a8c4eULL: case 0xe6ae5a6b9a850616ULL: case 0x0ed700e0af01b1a6ULL:
    case 0x1da7ae0483f24decULL: case 0x91fc13347dd9eaf6ULL:
    // BHANGB.PAK
    case 0x1d64e4f2d7f74c9fULL: case 0x81eee309f37621b1ULL: case 0x713f922711ba0713ULL:
    case 0x663c91a6de0c5881ULL: case 0xb2db6621cf8ac831ULL: case 0x1692d4018e08b64cULL:
    case 0x2521d3ec6e5d217eULL: case 0xc9b8596294dd74cfULL: case 0x22068d472dc6c68fULL:
    case 0x964bb587593f0820ULL: case 0xc38c78a247cc2c8bULL: case 0xbdc05113d45e752cULL:
    case 0x58ab4842b125d894ULL: case 0x734dafbcede234c3ULL: case 0xf293f46f1a025b83ULL:
    case 0x8dbc519bc8448f78ULL: case 0xa88e9e16edd466bdULL: case 0xfa98ff15e50468c6ULL:
    case 0xaacf88478b99cab3ULL: case 0x4fa097ef29025fb3ULL: case 0x01aa3c6a3ef56a41ULL:
    case 0x0a5ffe42ddac74f9ULL: case 0x26f98f8216ecdfaaULL: case 0x075067bc06b2de52ULL:
    case 0xda908c182672059aULL: case 0x0d43d409c021752cULL: case 0x73a6daae13392eefULL:
    case 0x22962bfb7e2e7e24ULL:
    // MYSTHANG.PAK
    case 0x66ec201648fb1760ULL: case 0xa53eb804056b8b48ULL: case 0x0109263c603a89cfULL:
    case 0x584444f0b4cc6c1cULL: case 0x8aa943f10d13b5e0ULL: case 0x1c8eaac5633ca680ULL:
    case 0x4a3fd2b7995c7459ULL: case 0xce48fd3c8ea0daa2ULL: case 0x28cf7671912e01f7ULL:
    case 0xff2882831f3ae09dULL: case 0x6038a66bab2fc22cULL: case 0x8609443180ee5229ULL:
    case 0x5cffaa08461b7739ULL: case 0xd73b73c946a4ed00ULL: case 0x2322c9b3493d31d3ULL:
    case 0x943900ec9fa1294fULL: case 0xf855c90842cba04dULL: case 0xc0ac46a65b09bc0bULL:
    case 0xa887f9db73dd92a0ULL: case 0x6fb8cd7b5bcd37cfULL: case 0x0d9929f7802cb7b5ULL:
    case 0x93d38717bbf8ce0cULL: case 0x20116ef97ab02f42ULL: case 0x7b3bd4e00b6e78cbULL:
    case 0x96a7c33486f4204cULL: case 0xccb8f8c2ffdce5e3ULL: case 0xc1f236b1ea8eb407ULL:
    // HANGER.PAK
    case 0xe68ec9eb785080caULL: case 0xb898f554ddb0b213ULL: case 0x4f8b942077550c2fULL:
    case 0xc73d42977f3fd370ULL: case 0x6296b8f48e025fb1ULL: case 0xc3641852eaf45352ULL:
    case 0xbbb4e9a3d30905daULL: case 0xb7f4b154fb3110edULL: case 0x2a84d75c0b92ab36ULL:
    case 0x93e117f9ffe6e1b7ULL: case 0x6dd1607b28fe638bULL: case 0x09a337c46910c89bULL:
    case 0xfc906bbc69b80341ULL: case 0x4ae0eec233526938ULL: case 0xa61421341a1de533ULL:
    case 0x52d1362c0f4c72a1ULL: case 0x2bec0f12f3040347ULL: case 0xd76aaed58bb60775ULL:
    case 0x049fd531665c7439ULL: case 0x241bc1f78e5c1a7cULL: case 0xccef8ae4d27f8e2eULL:
    case 0xe3dde0ae26f62a16ULL: case 0x37fcfe36f703b97eULL: case 0x6c6d28bc52fdf215ULL:
        return true;
    default: return false;
    }
}

// 4B9250 submits an already clipped screen fan, sometimes with two TMUs.
// It needs the dome projection even when Glide reports constant W.
static bool fogSheet(const materials::Key& material,const TVertexStruct* v,long count,unsigned sprite) {
    if (!remastered() || !OpenGL.Texture || !v || count<1 || engine_bridge::mfdScope() ||
        sprite==0x5b0100 || roomSubmitted() || hangarFrame) return false;
    // Both boundaries drain Glide, so even a single clipped triangle is
    // unambiguous inside the verified 425000 call.
    if (engine_bridge::lateFog()) return true;
    if (!engine_bridge::twilightView()) return false;
    if (engine_bridge::twilightFan(v,count)) return true;
    if (count!=2 || !v) return false;
    const auto role=sky::identify(material);
    if (role!=sky::FogField && role!=sky::FogFrame) return false;
    unsigned corners=0;
    auto corner=[&](float x,float y,float z) {
        if (z!=v->az || (std::abs(x)>1 && std::abs(x-639)>1) ||
            (std::abs(y)>1 && std::abs(y-479)>1)) return false;
        corners|=1u<<((x>320)+2*(y>240));
        return true;
    };
    for (int i=0;i<2;++i) {
        const auto& t=v[i];
        if (!corner(t.ax,t.ay,t.az) || !corner(t.bx,t.by,t.bz) || !corner(t.cx,t.cy,t.cz)) return false;
    }
    return corners==15;
}

// Recognized space textures can arrive in fragments wholly inside the
// cinematic bars. A cockpit or a screen-edge vertex is unnecessary there.
bool worldBatch(const materials::Key& material,const TVertexStruct* v,long count,
                bool multi,bool cockpit,bool& sky,const TColorStruct* colors=nullptr,unsigned sprite=0,
                bool* sheet=nullptr) {
    fadeBatch={};
    sky=false;
    hangarBatch=interfaceBatch=cameraBatch=openingBatch=fullHeightBatch=false;
    shadowBatch=false;
    const bool clouds=fogSheet(material,v,count,sprite);
    if (sheet) *sheet=clouds;
    if (!wideView() || !v || count<1 || Glide.WindowWidth!=640 || Glide.WindowHeight!=480) return false;
    if (clouds) { sky=true; return false; }
    if (roomSubmitted() && OpenGL.Texture && OpenGL.Blend && !multi && yard::shadow(material,count)) {
        shadowBatch=true;
        return true;
    }
    // 45BEDD -> 427910 selects WHTFLASH.PCX (5364B4). 427820 sets
    // the full raster, even while grClipWindow is still opening. 4AC971
    // and 4AC99A emit the two textured triangles with the same W.
    const bool flash=OpenGL.Texture && sprite==0x5b0100;
    const bool room=roomSubmitted() || hangarFrame;
    if (OpenGL.Blend && count==2 &&
        (flash || (!multi && !OpenGL.Texture && (flight || cockpit || room))) &&
        transitionFade(v,colors,flash || room)) return false;
    if (Glide.State.DepthBufferMode!=GR_DEPTHBUFFER_WBUFFER ||
        (widePlate && !flight && !cockpit)) return false;
    if (!Glide.State.DepthBufferWritting && !multi) {
        // The painted patch and its untextured black surround share edges
        // (e.g. BLUGRN1 faces 21 and 56). Projecting the surround at world
        // pitch cuts diagonally into the stretched patch on a wide display.
        if (!OpenGL.Texture && !OpenGL.Blend && colors && !room && (flight || cockpit)) {
            sky=dome(v,count,cockpit,&fullHeightBatch);
            for (long j=0;sky && j<count;++j) {
                const auto& c=colors[j];
                sky=c.ar==0 && c.ag==0 && c.ab==0 && c.br==0 && c.bg==0 && c.bb==0 &&
                    c.cr==0 && c.cg==0 && c.cb==0;
            }
        }
        if (OpenGL.Texture && ((!OpenGL.Blend &&
            (atmosphere::vault(orbit::identify(material)) || spaceMap(material) ||
             (cockpit && material.format==5 && material.width==material.height))) ||
            (OpenGL.Blend && sky::identify(material)==sky::Nebula))) {
            sky=dome(v,count,true,&fullHeightBatch);
        }
        const bool mask=!OpenGL.Blend && count<=48 &&
            (!OpenGL.Texture || (material.format==5 && material.width==material.height));
        if (count>=2 && (sky || mask)) {
            // Match the same zero-depth launch masks as placement::batch.
            sable::Bars bounds;
            for (long i=0;i<count;++i) {
                const auto& t=v[i];
                if (!bounds.add(t.ax,t.ay,t.az) || !bounds.add(t.bx,t.by,t.bz) ||
                    !bounds.add(t.cx,t.cy,t.cz)) return false;
            }
            openingBatch=launchmask::opening(OpenGL.Texture,count,bounds.left,bounds.top,
                                             bounds.right,bounds.bottom);
            cameraBatch=bounds.valid() || (OpenGL.Texture && bounds.transition(material)) ||
                        openingBatch;
            sky=sky || cameraBatch;
        }
    }
    if (flight && (hangarFrame || cockpit) && OpenGL.Texture && (material.format==11 || material.format==2)) {
        // Keep screen-aligned buttons, gauges and labels at input pitch.
        interfaceBatch=true;
        for (long i=0;i<count;++i) {
            const auto& t=v[i];
            if (t.az!=t.bz || t.az!=t.cz) { interfaceBatch=false; break; }
        }
    }
    if (sky || (flight && (camera().bars || hangarFrame))) return false;
    const bool forward=cockpit && !flight && v[0].az>0 && v[0].az<1;
    if (multi || OpenGL.Blend || !Glide.State.DepthBufferWritting) return forward;
    // A menu can write a constant W, even at different depths per quad.
    // Require perspective within a triangle, not just across the batch.
    bool slope=false;
    float top=480, bottom=0, left=640, right=0;
    for (long i=0;i<count;++i) {
        const auto& t=v[i];
        if (!(t.az>0 && t.az<1 && t.bz>0 && t.bz<1 && t.cz>0 && t.cz<1)) return forward;
        slope|=t.az!=t.bz || t.az!=t.cz;
        top=(std::min)({top,t.ay,t.by,t.cy});
        bottom=(std::max)({bottom,t.ay,t.by,t.cy});
        left=(std::min)({left,t.ax,t.bx,t.cx});
        right=(std::max)({right,t.ax,t.bx,t.cx});
    }
    // An opaque bay can precede the dome. Match the same clipping planes
    // as orbit::Samples, never a constant-depth movie or menu rectangle.
    hangarBatch=slope && OpenGL.Texture && hangarMaterial(material);
    const bool spans=left>=.875 && left<=1.125 && right>=638.875 && right<=639.125;
    fullHeightBatch=slope && spans && std::abs(top-1)<.125 && std::abs(bottom-479)<.125;
    const bool moving=!hangarBatch && !cockpit && spans &&
        top>=2 && top<60 && std::abs(top-std::round(top))<.125;
    cameraBatch=slope && (moving || std::abs(top-61)<.125 || std::abs(top-60)<.125) &&
        std::abs(top+bottom-480)<.25;
    return forward || (slope && (!flight || camera().opening));
}

// Geometry already arrives projected. Ordinary flight widens its clip
// volume at the original pixel pitch. A cinematic has its own 16:9 crop.
WorldView::WorldView(bool sky,bool spatial):WorldView(sky,spatial,false) {}
WorldView::WorldView(bool sky,bool spatial,bool glideRaster) {
    const bool opening=openingBatch, inset=cameraBatch, berth=hangarBatch, overlay=interfaceBatch;
    const bool fullHeight=fullHeightBatch;
    const auto fade=fadeBatch;
    fadeBatch={};
    hangarBatch=interfaceBatch=cameraBatch=openingBatch=fullHeightBatch=false;
    const bool roomShadow=shadowBatch && glideRaster && spatial;
    shadowBatch=false;
    // The bridge submits the whole berth before the UI. Its final flat
    // brightness pass must follow the room even with the shipyard flag set.
    const bool roomTint=fade.width && roomSubmitted();
    if (overlay || (plates::shipyardFrame() && !roomShadow && !roomTint) || engine_bridge::mfdScope()) return;
    if (!wideView() || Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return;
    const auto safe=active.safe();
    // Only GLRender's outer triangle loop owns the Glide viewport. Validate
    // once per contiguous clip and frame. External, nested and scissored
    // draws always consult GL, including after a clipped clear.
    const auto& state=Glide.State;
    const int y=int(state.ClipMinY);
    if ((state.ClipMinX || state.ClipMaxX) && state.ClipMaxX<=state.ClipMinX) return;
    if ((state.ClipMaxY || state.ClipMinY) && state.ClipMaxY<=state.ClipMinY) return;
    const bool slit=state.ClipMinX==0 && state.ClipMaxX==639 && y>60 && y<=239 &&
                    int(state.ClipMaxY)==479-y;
    if (!fade.width && !sky && !flight && !spatial && !(glideRaster && slit && picture.closing)) return;
    const bool scissored=glIsEnabled(GL_SCISSOR_TEST)!=0;
    GLint view[4];
    const Rect expected={safe.x+int(OpenGL.ClipMinX),safe.height-int(OpenGL.ClipMaxY),
        int(OpenGL.ClipMaxX)-int(OpenGL.ClipMinX),int(OpenGL.ClipMaxY)-int(OpenGL.ClipMinY)};
    auto& cached=picture.raster;
    const bool owned=glideRaster && !expandedDepth && !scissored && !slit && expected.width>0;
    if (owned && !memcmp(&cached,&expected,sizeof expected)) {
        memcpy(view,&cached,sizeof view);
    } else {
        glGetIntegerv(GL_VIEWPORT,view);
        cached=owned && !memcmp(view,&expected,sizeof view) ? expected : Rect{};
    }
    if (view[2]<=0 || view[3]<=0) return;
    bool reveal=false;
    if (slit) {
        const auto box=active.clip(0,y,639,479-y,Origin::UpperLeft).viewport;
        if (Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
            view[0]!=box.x || view[1]!=box.y || view[2]!=box.width || view[3]!=box.height ||
            !(picture.closing || picture.launch || camera().berth || roomSubmitted() ||
              hangarFrame || camera().opening || opening) ||
            (picture.edge && (picture.closing ? y<picture.edge : y>picture.edge))) return;
        GLint targetId=0;
        glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&targetId);
        if (GLuint(targetId)!=defaultFbo()) return;
        reveal=true;
    }
    // Cinematic clips can occupy the full width between symmetric bars.
    // The last edge may be inclusive (one logical pixel plus raster rounding).
    const auto cinematic=[&](const GLint* box) {
        return active.symmetricInset(box) && box[1]<=int(std::ceil(81*active.scale()));
    };
    // A real eight-row grClipWindow must reveal only its strip. Accept
    // that exact clip as evidence, never an arbitrary inset or MFD.
    const auto strip=[&](const GLint* box) {
        return opening && active.symmetricInset(box) &&
               std::abs(box[1]-236*active.scale())<=1 &&
               std::abs(box[1]+box[3]-244*active.scale())<=1;
    };
    bool narrow=strip(view), masked=cinematic(view);
    bool moving=active.letterboxClip(view);
    if (view[0]<safe.x || view[1]<0 || (!active.coversSafe(view) && !masked && !narrow && !reveal)) return;
    // grBufferClear disables scissoring after a clipped clear. The viewport
    // still holds grClipWindow's integer raster edges (1..639 -> 484..3355).
    int left=view[0], right=(std::min)(view[0]+view[2],safe.x+safe.width);
    int bottom=view[1], top=(std::min)(view[1]+view[3],safe.height);
    GLint clip[4]{};
    if (scissored) {
        glGetIntegerv(GL_SCISSOR_BOX,clip);
        if (clip[2]<=0 || clip[3]<=0) return;
        if (!reveal && !active.coversSafe(clip) && !cinematic(clip) && !strip(clip)) return;
        narrow|=strip(clip);
        masked|=cinematic(clip);
        moving|=active.letterboxClip(clip);
        if (!reveal) {
            left=(std::max)(left,clip[0]);
            right=(std::min)(right,clip[0]+clip[2]);
            bottom=(std::max)(bottom,clip[1]);
            top=(std::min)(top,clip[1]+clip[3]);
            if (right<=left || top<=bottom) return;
        }
    }
    // A scissor installed by grClipWindow moves with the lens. Preserve
    // independent restrictions (for example a nested render pass).
    const bool restricted=scissored && memcmp(clip,view,sizeof clip)!=0;
    auto& history=camera();
    if (narrow) {
        picture.opening=history.opening=true;
        return;
    }
    const auto pass=active.full(Pass::Wide);
    // The submitted picture ends at x=1..639, y=61..419. Merely opening
    // the sides cannot recover triangles clipped by the game. Inscribe
    // 16:9 in that picture, using one pitch for sky, hulls and later flushes.
    if ((fade.width || roomShadow) && !reveal) {
        if (masked && !moving) return;
        glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT);
        glDisable(GL_SCISSOR_TEST);
        glViewport(0,0,pass.viewport.width,pass.viewport.height);
        glMatrixMode(GL_PROJECTION);
        glPushMatrix();
        glLoadIdentity();
        if (roomShadow) glOrtho(pass.ortho.left,pass.ortho.right,480,0,OpenGL.ZNear,OpenGL.ZFar);
        else glOrtho(fade.left,fade.right(),fade.bottom(),fade.top,OpenGL.ZNear,OpenGL.ZFar);
        glMatrixMode(GL_MODELVIEW);
        expanded=true;
        ++expandedDepth;
        return;
    }
    const bool bars=reveal || inset || ((moving || history.opening) && (sky || spatial)) ||
        (masked && bottom>=int(59*active.scale()) && bottom<=int(62*active.scale()));
    if (bars) {
        // A deferred hull can already be on the back buffer when the
        // first CPU-clipped dome arrives. Bring its depth along with it.
        if (!reveal && flight && !cameraFrame && !hangarFrame &&
            !picture.emittedCinematicWorld && !picture.croppedThisFrame) {
            picture.croppedThisFrame=true;
            cropEarlyWorld();
        }
        if (reveal) {
            picture.edge=y;
            if (!picture.closing) {
                picture.opening=true;
                picture.launch=2;
            }
        }
        history.opening=false;
        history.bars=cameraFrame=true;
        hangarFrame=false;
    } else if (berth && !masked && !history.bars) {
        hangarFrame=true;
        cameraFrame=false;
        history.hold=0;
    } else if (!flight) {
        // A full-height world on the restored clip ends even a short cut immediately.
        if (fullHeight && !masked) history.hold=0;
        cameraFrame=history.hold || history.berth;
    }
    glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT);
    if (reveal) {
        const auto edge=[&](int row) {
            return (std::max)(0,(std::min)(safe.height,MulDiv(row,safe.height,358)));
        };
        int x=0,r=pass.viewport.width,b=safe.height-edge(418-y),t=safe.height-edge(y-61);
        if (restricted) {
            x=(std::max)(x,clip[0]); r=(std::min)(r,clip[0]+clip[2]);
            b=(std::max)(b,clip[1]); t=(std::min)(t,clip[1]+clip[3]);
        }
        glEnable(GL_SCISSOR_TEST);
        glScissor(x,b,(std::max)(0,r-x),(std::max)(0,t-b));
    } else if (masked && !cameraFrame) {
        glEnable(GL_SCISSOR_TEST);
        glScissor(0,bottom,pass.viewport.width,top-bottom);
    } else if (scissored) glScissor(0,0,pass.viewport.width,pass.viewport.height);
    glViewport(0,0,pass.viewport.width,pass.viewport.height);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    const auto& o=pass.ortho;
    if (cameraFrame) {
        constexpr double half=179.*16/9;
        glOrtho(320-half,320+half,419,61,OpenGL.ZNear,OpenGL.ZFar);
    } else if (hangarFrame) {
        // Inscribe 16:9 inside x=1..639 without stretching circular pads.
        constexpr double half=319.*9/16;
        glOrtho(1,639,240+half,240-half,OpenGL.ZNear,OpenGL.ZFar);
    } else if (sky) glOrtho(1,639,479,1,OpenGL.ZNear,OpenGL.ZFar);
    else glOrtho(o.left,o.right,o.bottom,o.top,OpenGL.ZNear,OpenGL.ZFar);
    glMatrixMode(GL_MODELVIEW);
    expanded=true;
    ++expandedDepth;
    if (cameraFrame && (sky || spatial || inset || reveal)) picture.emittedCinematicWorld=true;
    if (!flight) {
        // Clear the complement of the actual Glide clip once. Stale depth
        // even just inside the nominal safe area can reject the entire dome.
        glPushAttrib(GL_SCISSOR_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
        glDepthMask(GL_TRUE);
        if (reveal && picture.closing) glClearColor(0,0,0,1);
        const auto clear=[&](int x,int y,int w,int h) {
            if (reveal && restricted) {
                const int r=(std::min)(x+w,clip[0]+clip[2]), t=(std::min)(y+h,clip[1]+clip[3]);
                x=(std::max)(x,clip[0]); y=(std::max)(y,clip[1]);
                w=r-x; h=t-y;
                if (w<=0 || h<=0) return;
            }
            glScissor(x,y,w,h);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        };
        clear(0,0,left,safe.height);
        clear(right,0,pass.viewport.width-right,safe.height);
        if (bottom>0) clear(left,0,right-left,bottom);
        if (top<safe.height) clear(left,top,right-left,safe.height-top);
        glPopAttrib();
        flight=widePlate=true;
    }
}
WorldView::~WorldView() {
    if (!expanded) return;
    --expandedDepth;
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glPopAttrib();
}

// Context-local entry points. Native presentation needs none of these.
struct Target {
    GLuint buffers[2]{};
    PFNGLBINDFRAMEBUFFERPROC bind{};
    PFNGLDELETEFRAMEBUFFERSPROC deleteFbo{};
    PFNGLDELETERENDERBUFFERSPROC deleteBuffers{};
    PFNGLBLITFRAMEBUFFERPROC blit{};

    bool create(int w, int h, GLuint& framebuffer=active.framebuffer) {
        PFNGLGENFRAMEBUFFERSPROC gen;
        PFNGLGENRENDERBUFFERSPROC genBuffers;
        PFNGLBINDRENDERBUFFERPROC bindBuffer;
        PFNGLRENDERBUFFERSTORAGEPROC storage;
        PFNGLFRAMEBUFFERRENDERBUFFERPROC attach;
        PFNGLCHECKFRAMEBUFFERSTATUSPROC check;
        using scene::entry;
        if (!entry(gen,"glGenFramebuffers") || !entry(bind,"glBindFramebuffer") ||
            !entry(deleteFbo,"glDeleteFramebuffers") || !entry(blit,"glBlitFramebuffer") ||
            !entry(genBuffers,"glGenRenderbuffers") || !entry(bindBuffer,"glBindRenderbuffer") ||
            !entry(deleteBuffers,"glDeleteRenderbuffers") || !entry(storage,"glRenderbufferStorage") ||
            !entry(attach,"glFramebufferRenderbuffer") || !entry(check,"glCheckFramebufferStatus"))
            return false;
        GLint limit=0;
        glGetIntegerv(GL_MAX_RENDERBUFFER_SIZE,&limit);
        if (w>limit || h>limit) return false;
        gen(1,&framebuffer);
        genBuffers(2,buffers);
        if (!framebuffer || !buffers[0] || !buffers[1]) return false;
        bind(GL_FRAMEBUFFER,framebuffer);
        for (int i=0;i<2;++i) {
            bindBuffer(GL_RENDERBUFFER,buffers[i]);
            storage(GL_RENDERBUFFER,i ? GL_DEPTH_COMPONENT24 : GL_RGBA8,w,h);
            attach(GL_FRAMEBUFFER,i ? GL_DEPTH_ATTACHMENT : GL_COLOR_ATTACHMENT0,
                   GL_RENDERBUFFER,buffers[i]);
        }
        bindBuffer(GL_RENDERBUFFER,0);
        return check(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE && glGetError()==GL_NO_ERROR;
    }

    void release(GLuint& framebuffer=active.framebuffer) {
        if (framebuffer) {
            bind(GL_FRAMEBUFFER,0);
            deleteFbo(1,&framebuffer);
            framebuffer=0;
        }
        if (buffers[0] || buffers[1]) deleteBuffers(2,buffers);
        *this={};
    }
};
static Target target;

// The presentation owns one WGL context at a time. Keep the non-overlap
// copy alive until its raster changes or before detaching that context.
static Target scratch;
static GLuint cropFbo=0;
static int cropHeight=0;
static void releaseTargets() {
    scratch.release(cropFbo);
    cropHeight=0;
    target.release();
}

static void cropEarlyWorld() {
    GLint read=0,draw=0,buffer=0,depth=0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
    glGetIntegerv(GL_DEPTH_BITS,&depth);
    if (GLuint(draw)!=defaultFbo() || depth!=24 || !scene::api.bindFramebuffer) return;
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
    glGetIntegerv(GL_RENDERBUFFER_BINDING,&buffer);
    const auto raster=active.drawable();
    const int w=MulDiv(358*16,raster.height,480*9), h=MulDiv(358,raster.height,480);
    const int x=(raster.width-w+1)/2, y=(raster.height-h+1)/2;
    glPushAttrib(GL_SCISSOR_BIT);
    glDisable(GL_SCISSOR_TEST);
    if (cropHeight!=raster.height) {
        scratch.release(cropFbo);
        cropHeight=raster.height;
    }
    if (cropFbo || scratch.create(w,h,cropFbo)) {
        const GLbitfield mask=GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT;
        scratch.bind(GL_READ_FRAMEBUFFER,draw);
        scratch.bind(GL_DRAW_FRAMEBUFFER,cropFbo);
        scratch.blit(x,y,x+w,y+h,0,0,w,h,mask,GL_NEAREST);
        scratch.bind(GL_READ_FRAMEBUFFER,cropFbo);
        scratch.bind(GL_DRAW_FRAMEBUFFER,draw);
        scratch.blit(0,0,w,h,0,0,raster.width,raster.height,mask,GL_NEAREST);
    } else scratch.release(cropFbo);
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,read);
    scene::api.bindFramebuffer(GL_DRAW_FRAMEBUFFER,draw);
    PFNGLBINDRENDERBUFFERPROC bindBuffer;
    if (scene::entry(bindBuffer,"glBindRenderbuffer")) bindBuffer(GL_RENDERBUFFER,buffer);
    glPopAttrib();
}

static void resolve(HDC dc) {
    if (!defaultFbo()) {
        SwapBuffers(dc);
        return;
    }
    const auto raster=active.drawable();
    GLint read=0,draw=0;
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
    const bool scissor=glIsEnabled(GL_SCISSOR_TEST);
    if (scissor) glDisable(GL_SCISSOR_TEST);
    target.bind(GL_READ_FRAMEBUFFER,defaultFbo());
    target.bind(GL_DRAW_FRAMEBUFFER,0);
    target.blit(0,0,raster.width,raster.height,0,0,display.width,display.height,
                GL_COLOR_BUFFER_BIT,GL_LINEAR);
    SwapBuffers(dc);
    if (read==draw) target.bind(GL_FRAMEBUFFER,draw);
    else {
        target.bind(GL_READ_FRAMEBUFFER,read);
        target.bind(GL_DRAW_FRAMEBUFFER,draw);
    }
    if (scissor) glEnable(GL_SCISSOR_TEST);
}

// Change only presentation resources between frames. Glide's safe
// LFB, logical input window, texture objects and WGL context stay alive.
static bool toggle() {
    if (!drawable || int(OpenGL.WindowWidth)!=active.safeWidth() || int(OpenGL.WindowHeight)!=active.height) return false;
    const Layout old=active;
    active={!old.wide,0,old.height};
    const int width=active.drawable().width;
    const auto next=fit(GetSystemMetrics(SM_CXSCREEN),GetSystemMetrics(SM_CYSCREEN),active.wide);
    Target pending{};
    const bool scaled=next.width!=width || next.height!=active.height;
    GLint limit=0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE,&limit);
    if (limit<width || (scaled && !pending.create(width,active.height)) ||
        !SetWindowPos(drawable,nullptr,next.x,next.y,next.width,next.height,SWP_NOZORDER|SWP_NOACTIVATE)) {
        pending.release();
        active=old;
        if (defaultFbo()) target.bind(GL_FRAMEBUFFER,defaultFbo());
        return false;
    }
    const Layout replacement=active;
    active=old;
    const auto api=scene::api;
    scene::release();
    scene::api=api;
    releaseTargets();
    target=pending;
    active=replacement;
    if (defaultFbo()) target.bind(GL_FRAMEBUFFER,defaultFbo());
    display=next;
    const int dx=offset()-old.safe().x;
    GLint v[4],s[4];
    glGetIntegerv(GL_VIEWPORT,v);
    glGetIntegerv(GL_SCISSOR_BOX,s);
    glViewport(v[0]+dx,v[1],v[2],v[3]);
    glScissor(s[0]+dx,s[1],s[2],s[3]);
    camera()={};
    roomSubmitted()=false;
    picture={};
    preference=int(active.wide);
    remasterNotice=false;
    aspectStarted=GetTickCount();
    aspectNotice=true;
    return true;
}

static void input(bool chord,bool click,bool focused,bool wDown=false,DWORD now=GetTickCount(),
                  bool qChord=false,bool qDown=false) {
    const bool toggleQ=qChord && !qHeld && (!qDebouncing || now-lastQ>=180);
    qHeld=qChord || (qHeld && qDown);
    const bool key=chord && !keyHeld && (!debouncing || now-lastKey>=180);
    keyHeld=chord || (keyHeld && wDown);
    const bool change=key || (aspectHover && click && !buttonHeld);
    buttonHeld=click;
    aspectHover=false;
    if (!focused) return;
    // The outgoing frame has already drained every staged draw and swapped.
    if (toggleQ) {
        lastQ=aspectStarted=now;
        qDebouncing=remasterNotice=aspectNotice=true;
        remastered()=!remastered();
        camera()={};
        roomSubmitted()=false;
        picture={};
        widePlate=flight=false;
        GlideMsg("Remaster toggle: enabled=%d aspect=%s\n",int(remastered()),wideView() ? "16:9" : "4:3");
        return;
    }
    if (!remastered() || !change) return;
    if (key) { lastKey=now; debouncing=true; }
    const bool requested=!active.wide;
    const bool ok=toggle();
    GlideMsg("Presentation aspect: requested=%s committed=%s drawable=%dx%d%s\n",
             requested ? "16:9" : "4:3",active.wide ? "16:9" : "4:3",
             display.width,display.height,ok ? "" : " unavailable");
}

// After the last slit even a deferred scene restore must leave a black
// picture. The empty Glide viewport alone cannot erase the previous frame.
static void finishWipe() {
    const auto& s=Glide.State;
    if (!closedWipe(s.ClipMinX,s.ClipMinY,s.ClipMaxX,s.ClipMaxY) ||
        s.OriginInformation!=GR_ORIGIN_UPPER_LEFT || Glide.WindowWidth!=640 || Glide.WindowHeight!=480) return;
    GLint draw=0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
    if (GLuint(draw)!=defaultFbo()) return;
    glPushAttrib(GL_SCISSOR_BIT|GL_COLOR_BUFFER_BIT);
    glDisable(GL_SCISSOR_TEST);
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glClearColor(0,0,0,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glPopAttrib();
}

static void swap(HDC dc) {
    finishWipe();
    resolve(dc);
    picture.advance();
    camera().advance();
    hangarFrame=hangarBatch=interfaceBatch=openingBatch=cameraBatch=fullHeightBatch=cameraFrame=flight=false;
    if (!drawable) return;
    DWORD process=0;
    GetWindowThreadProcessId(GetForegroundWindow(),&process);
    const bool wDown=(GetAsyncKeyState('W')&0x8000)!=0;
    const bool qDown=(GetAsyncKeyState('Q')&0x8000)!=0;
    const bool ctrl=(GetAsyncKeyState(VK_CONTROL)&0x8000)!=0;
    input(wDown && ctrl,(GetAsyncKeyState(VK_LBUTTON)&0x8000)!=0,
          process==GetCurrentProcessId(),wDown,GetTickCount(),qDown && ctrl,qDown);
}

static void close() {
    camera()={};
    roomSubmitted()=false;
    picture={};
    qHeld=qDebouncing=remasterNotice=false;
    aspectNotice=debouncing=hangarFrame=hangarBatch=interfaceBatch=false;
    openingBatch=cameraBatch=cameraFrame=flight=aspectHover=keyHeld=buttonHeld=false;
    releaseTargets();
    display={};
    active={};
    widePlate=false;
    if (backdrop != nullptr) DestroyWindow(backdrop);
    backdrop = nullptr;
    drawable = nullptr;
    UnregisterClassA(surfaceClass, GetModuleHandleA(nullptr));
}

static HWND open(HWND owner, int width) {
    const int screenW=GetSystemMetrics(SM_CXSCREEN), screenH=GetSystemMetrics(SM_CYSCREEN);
    const Layout requested{};
    if ((width!=requested.safeWidth() && width!=requested.wideWidth()) || screenW<640 || screenH<480)
        return nullptr;
    const bool wide=width==requested.wideWidth();
    display=fit(screenW,screenH,wide);
    WNDCLASSA wc = {};
    wc.style = CS_OWNDC;
    wc.hInstance = GetModuleHandleA(nullptr);
    wc.lpfnWndProc = surfaceProc;
    wc.lpszClassName = surfaceClass;
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    if (!RegisterClassA(&wc)) return nullptr;

    // The black backing window covers the logical client and both pillarboxes.
    const DWORD flags = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE;
    backdrop = CreateWindowExA(flags, surfaceClass, "Glide presentation",
        WS_POPUP | WS_CLIPCHILDREN | WS_CLIPSIBLINGS, 0, 0, screenW, screenH,
        owner, nullptr, wc.hInstance, nullptr);
    if (!backdrop) {
        close();
        return nullptr;
    }
    drawable = CreateWindowExA(WS_EX_NOACTIVATE, surfaceClass, "Glide viewport",
        WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS,
        display.x, display.y, display.width, display.height,
        backdrop, nullptr, wc.hInstance, nullptr);
    if (!drawable) {
        close();
        return nullptr;
    }
    ShowWindow(backdrop, SW_SHOWNOACTIVATE);
    UpdateWindow(backdrop);
    RECT rect = {};
    if (!GetWindowRect(drawable, &rect) || rect.left != display.x || rect.top != display.y ||
        rect.right != display.x+display.width || rect.bottom != display.y+display.height) {
        close();
        return nullptr;
    }
    active.wide=wide;
    // Fullscreen Glide requests the reference raster. Fit its actual child
    // before InitWindow computes the safe clip, pixel count and LFB stride.
    active.height=UserConfig.InitFullScreen ? renderHeight(display.height) : requested.height;
    OpenGL.WindowWidth=active.safeWidth();
    OpenGL.WindowHeight=active.height;
    return drawable;
}
static bool initializeTarget() {
    const auto raster=active.drawable();
    const bool scaled=display.width!=raster.width || display.height!=raster.height;
    if (!scaled && !active.wide) return true;
    GLint texture=0, viewport[2]={}, depth=0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE,&texture);
    glGetIntegerv(GL_MAX_VIEWPORT_DIMS,viewport);
    glGetIntegerv(GL_DEPTH_BITS,&depth);
    if (texture>=raster.width && viewport[0]>=raster.width && viewport[1]>=raster.height &&
        depth>=16 && (!scaled || target.create(raster.width,raster.height))) {
        if (scaled) {
            glViewport(0,0,raster.width,raster.height);
            glScissor(0,0,raster.width,raster.height);
        }
        return true;
    }
    target.release();
    if (active.wide) return false; // Retry the safe raster in a fresh context.
    // Glide derives clips, scratch allocation and LFB stride after InitWindow.
    GlideMsg("Presentation: supersampling unavailable, using native 4:3 raster (GL %x)\n",glGetError());
    active.height=display.height;
    OpenGL.WindowWidth=display.width;
    OpenGL.WindowHeight=display.height;
    return true;
}

static decltype(&CreateThread) driverCreateThread = nullptr;

static HANDLE WINAPI paddedDriverThread(
    LPSECURITY_ATTRIBUTES attrs, SIZE_T stack, LPTHREAD_START_ROUTINE start,
    LPVOID param, DWORD flags, LPDWORD tid) {
    constexpr SIZE_T floor = 2u * 1024u * 1024u;
    if (stack < floor) {
        stack = floor;
        flags |= STACK_SIZE_PARAM_IS_A_RESERVATION;
    }
    auto fn = driverCreateThread ? driverCreateThread : &CreateThread;
    return fn(attrs, stack, start, param, flags, tid);
}

static bool hostNeedsDriverStack() {
    auto* base = reinterpret_cast<const BYTE*>(GetModuleHandleA(nullptr));
    if (!base) return false;
    auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return false;
    auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return false;
    return nt->OptionalHeader.SizeOfStackReserve < 1024u * 1024u;
}

static void patchModuleCreateThread(HMODULE mod) {
    if (!mod) return;
    auto* base = reinterpret_cast<BYTE*>(mod);
    auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return;
    auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return;
    if (nt->OptionalHeader.NumberOfRvaAndSizes <= IMAGE_DIRECTORY_ENTRY_IMPORT) return;
    const auto dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!dir.VirtualAddress) return;
    auto* imp = reinterpret_cast<const IMAGE_IMPORT_DESCRIPTOR*>(base + dir.VirtualAddress);
    const ULONG_PTR target = reinterpret_cast<ULONG_PTR>(&paddedDriverThread);
    for (; imp->Name; ++imp) {
        const char* dll = reinterpret_cast<const char*>(base + imp->Name);
        if (lstrcmpiA(dll, "KERNEL32.dll") != 0 && lstrcmpiA(dll, "KERNELBASE.dll") != 0) continue;
        if (!imp->OriginalFirstThunk || !imp->FirstThunk) continue;
        auto* oft = reinterpret_cast<const IMAGE_THUNK_DATA*>(base + imp->OriginalFirstThunk);
        auto* iat = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imp->FirstThunk);
        for (; oft->u1.AddressOfData && iat->u1.Function; ++oft, ++iat) {
            if (IMAGE_SNAP_BY_ORDINAL(oft->u1.Ordinal)) continue;
            auto* byName = reinterpret_cast<const IMAGE_IMPORT_BY_NAME*>(base + oft->u1.AddressOfData);
            if (lstrcmpA(reinterpret_cast<const char*>(byName->Name), "CreateThread") != 0) continue;
            if (iat->u1.Function == target) return;
            DWORD oldProt = 0;
            if (VirtualProtect(&iat->u1.Function, sizeof(iat->u1.Function), PAGE_READWRITE, &oldProt)) {
                if (!driverCreateThread) {
                    driverCreateThread = reinterpret_cast<decltype(&CreateThread)>(iat->u1.Function);
                }
                iat->u1.Function = target;
                VirtualProtect(&iat->u1.Function, sizeof(iat->u1.Function), oldProt, &oldProt);
            }
            return;
        }
    }
}

// Legacy x86 hosts like space.exe declare a 64 KiB PE stack reserve, which causes
// modern OpenGL ICD worker threads (e.g. nvoglv32.dll) to hit STATUS_STACK_OVERFLOW.
static void guardDriverStack() {
    if (!hostNeedsDriverStack()) return;
    static const char* const icds[] = {
        "nvoglv32.dll", "atioglxx.dll", "ig7icd32.dll", "ig8icd32.dll",
        "ig9icd32.dll", "ig11icd32.dll", "igxelpicd32.dll", "opengl32.dll",
    };
    for (const char* name : icds) patchModuleCreateThread(GetModuleHandleA(name));
}

static bool tryContext(HWND owner, int width, HWND& window, HDC& dc, HGLRC& context) {
    HWND child=open(owner,width);
    if (!child) return false;
    HDC candidate=GetDC(child);
    PIXELFORMATDESCRIPTOR format={};
    format.nSize=sizeof(format);
    format.nVersion=1;
    format.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    format.iPixelType=PFD_TYPE_RGBA;
    format.cColorBits=format.cDepthBits=candidate ? GetDeviceCaps(candidate,BITSPIXEL) : 0;
    guardDriverStack();
    const int id=candidate ? ChoosePixelFormat(candidate,&format) : 0;
    guardDriverStack();
    const BOOL pixelOk=id && SetPixelFormat(candidate,id,&format);
    guardDriverStack();
    HGLRC rc=pixelOk ? wglCreateContext(candidate) : nullptr;
    guardDriverStack();
    if (rc && wglMakeCurrent(candidate,rc)) {
        if (initializeTarget()) {
            GLint depth=0;
            glGetIntegerv(GL_DEPTH_BITS,&depth);
            if (depth>16) UserConfig.PrecisionFix=false;
            window=child;
            dc=candidate;
            context=rc;
            GlideMsg("Presentation: %dx%d+%d+%d (internal %dx%d, scale=%.3f)\n",
                     display.width,display.height,display.x,display.y,
                     active.drawable().width,active.height,active.scale());
            return true;
        }
        wglMakeCurrent(nullptr,nullptr);
    }
    if (rc) wglDeleteContext(rc);
    if (candidate) ReleaseDC(child,candidate);
    close();
    return false;
}

static bool tryWide(HWND owner, HWND& window, HDC& dc, HGLRC& context) {
    const DWORD flags=GetFileAttributesA("LabWidescreen.enabled");
    return (preference>=0 ? preference!=0 : flags!=INVALID_FILE_ATTRIBUTES && !(flags&FILE_ATTRIBUTE_DIRECTORY)) &&
           tryContext(owner,Layout{}.wideWidth(),window,dc,context);
}
} // namespace presentation
