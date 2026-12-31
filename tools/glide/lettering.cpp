// SPDX-License-Identifier: LGPL-2.1-or-later
// A high resolution type mask with placements, values and timing from the live HUD.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "glyphs.h"
#include "materials.h"
#include "lettering.h"
#include "station.h"
#include "terminal.h"

namespace lettering {
namespace {
#include "face.inc"
GLuint face = 0;
bool tried = false;
unsigned drawn = 0, original = 0, frames = 0, uses = 0;
using instruments::Paint;
unsigned missedPages=0;
uint64_t misses[16]{};

// Bound diagnostics per context, even with LabSurvey disabled. Never log strings.
void rejected(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
              const TTextureStruct* t,instruments::Offset offset,long count) {
    if (missedPages>=16 || key.format!=2 || key.palette || !key.tag ||
        (key.width!=64 && key.width!=128) || (key.height!=16 && key.height!=32)) return;
    for (unsigned i=0;i<missedPages;++i) if (misses[i]==key.tag) return;
    misses[missedPages++]=key.tag;
    instruments::Panel panel{};
    const bool flat=panel.read(v,c,c->aa,640,96);
    const auto box=flat ? offset.local(panel.box) : instruments::Rect{};
    const double s=t->aoow>0 ? key.width*std::fmin(t->as,std::fmin(t->bs,t->cs))/t->aoow : -1;
    GlideMsg("Type miss: page=%016llx size=%ux%u column=%.2f count=%ld flat=%d local=%d,%d,%d,%d "
             "alpha=%.3f offset=%d,%d\n",key.tag,key.width,key.height,s,count/2,int(flat),box.left,box.top,
             box.width,box.height,c->aa,offset.x,offset.y);
}

bool available() {
    if (tried) return face != 0;
    tried = true;
    glGenTextures(1,&face);
    if (!face) return false;
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glBindTexture(GL_TEXTURE_2D,face);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_ALPHA8,1024,512,0,GL_ALPHA,GL_UNSIGNED_BYTE,alpha);
    GLint width = 0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
    glPopClientAttrib();
    glPopAttrib();
    if (width != 1024) {
        glDeleteTextures(1,&face);
        face = 0;
    }
    GlideMsg("Type: Barlow Semi Condensed width=%d\n",width);
    return face != 0;
}

Paint light(Paint p) {
    // Lift the violet Orion captions clear of the console. Retain the hue and the
    // intensity differences of alerts, team colors, inactive items and timers.
    if (p.same(.235,0,.314)) return {.305,.080,.470};
    if (p.r < .04 && p.g > .06 && p.b < .01) return {.10*p.g,1.2*p.g,.19*p.g};
    if (p.r > .20 && p.g < .01 && p.b < .01) return {p.r,.075*p.r,.06*p.r};
    if (p.same(.384,.384,.498)) return {.439,.47,.495};
    return p;
}

void point(double x, double y, double s, double t) {
    glTexCoord2d(s/1024,t/512);
    glVertex2d(x,y);
}

Paint offerTone(const Glyph& glyph, Style style) {
    const auto& box=glyph.field.box;
    const auto p=glyph.field.signal;
    constexpr Paint title{1,.44,.1};
    if (p.same(0,0,0)) return {0,.012,.004};
    if (p.same(.392,.392,.392)) return {.36,.47,.37};
    if (style==Heading) {
        if (box.top==32) return title;
        if (p.r>.85 && p.g>.52 && p.b<.17) return {.94,1,.4};
        if (glyph.code=='_') return {.45,1,.42};
        return {.95,1,.94};
    }
    if (style==Label) return box.top==219 ? title : Paint{1,.6,.17};
    if (box.left<300) return box.top==240 ? Paint{1,.72,.27} : Paint{.8,.94,.78};
    const int start=box.top>=310 ? 310 : box.top>=186 ? 186 : 61;
    if (p.same(.996,.361,.016)) return title;
    if (box.top==start) return {.98,1,.96};
    return {.8,.94,.78};
}

double snap(double position) {
    const double pitch=presentation::active.scale();
    return std::round(position*pitch)/pitch;
}

double scaleFor(const Glyph& glyph, Style style, Context context) {
    const auto& box=glyph.field.box;
    const bool job=context==Offers, bindings=context==Bindings, station=style==Concourse;
    const bool chart=style==Heading || style==Readout;
    const bool region=!job && style==Heading && box.top>=32 && box.bottom()<=413;
    const double cap = box.height*(job ? (style==Heading ? .738 : .676) : bindings ? .64 : region ? .51 : chart ? .683 : station ? .68 :
                                      style==Weapon ? .87 : style==Speed ? .67 : .63);
    return cap/36.;
}

void letter(const Glyph& glyph, Style style, bool shadow, Context context, navigation::Theme theme,
            double pen,double scale) {
    const bool bindings=context==Bindings, job=context==Offers;
    const auto& box = glyph.field.box;
    if (style==HangarCell) {
        const unsigned sides=presentation::camera().buttons;
        if (((sides&1) && box.right()<=140) || ((sides&2) && box.left>=514)) return;
    }
    // The game's black text pass sits two pixels below the foreground. The
    // overlay uses a single fine shadow in its place at both resolutions.
    if ((bindings || context==ExitPrompt) && glyph.field.signal.same(0,0,0)) return;
    const bool station=style==Concourse;
    const bool chart=style==Heading || style==Readout;
    const bool region=!job && style==Heading && box.top>=32 && box.bottom()<=413;
    if (glyph.code==' ') return;
    const unsigned id = static_cast<unsigned char>(glyph.code);
    const auto m=metrics[id];
    const double left=pen+bearing[id]*scale+(shadow ? snap(.31) : 0);
    const double base=snap(box.top+box.height*(region ? .74 : style==Weapon ? .93 : .81))
                     +(shadow ? snap(.69) : 0);
    const double x0=left-scale, x1=left+scale*(m[2]-m[0]+1);
    const double drop=station && glyph.code=='_' ? snap(1.35) : 0;
    const double y0=base+drop+scale*(m[1]-48), y1=base+drop+scale*(m[3]-46);
    const double s0 = 64*(id%16)+m[0]-1, t0 = 64*(id/16)+m[1]-1;
    const double s1 = 64*(id%16)+m[2]+1, t1 = 64*(id/16)+m[3]+1;
    const bool hot=glyph.field.signal.same(.996,.996,.996);
    Paint p = station ? (hot ? Paint{.92,1,.6} :
                      glyph.code=='_' ? Paint{.56,1,.3} : Paint{.18,.94,.24}) :
                      light(glyph.field.signal);
    if (context==BoraFlight && (p.same(.441,.246,0) || p.same(.498,.316,0)))
        p={.5,.332,.064};
    if (context==SpanDeck || context==BoraDeck) {
        const auto& roomTube=context==SpanDeck ? station::spanRoomPalette : station::boraRoomPalette;
        p=hot ? roomTube.hot : glyph.code=='_' ? station::mix(roomTube.ink,roomTube.hot,.55) : roomTube.ink;
    }
    const auto& tube=terminal::tube(theme);
    const bool themed=theme!=navigation::Green;
    if (context==ExitPrompt) {
        switch (keychart::exitRole(box,false)) {
        case keychart::Warning: p={254./510,0,0}; break;
        case keychart::Decision: p={254./510,54./510,32./510}; break;
        default: p=glyph.field.signal; break;
        }
    } else if (job && themed) {
        const auto tone=glyph.field.signal;
        if (tone.same(0,0,0)) p={0,0,0};
        else if (tone.same(.392,.392,.392)) p=station::mix(tube.edge,station::white,.44);
        else if (style==Heading && box.top>=393)
            p=(tone.r>.85 && tone.g>.52 && tone.b<.17) || glyph.code=='_' ? tube.hot : station::white;
        else if (style==Heading || style==Label || box.top==240 || tone.same(.996,.361,.016))
            p=tube.hot;
        else p=station::mix(station::white,tube.hot,.19);
    } else if (job) p=offerTone(glyph,style);
    else if (chart) {
        const auto tone=glyph.field.signal;
        if (tone.same(0,0,0)) p={.003,.011,.024};
        else if (region) p={.806,.931,.99};
        else if (style==Readout && box.top<413) p={1,.82,.44};
        else if (style==Readout) {
            const int split=box.top==420 ? 128 : box.top==432 ? 143 : box.top==444 ? 136 : 127;
            p=box.left<split ? (themed ? tube.hot : Paint{.46,.92,.52}) : Paint{.95,.995,.96};
        }
        else if (themed)
            p=(tone.r>.85 && tone.g>.55 && tone.b<.1) || glyph.code=='_' ? tube.hot : station::white;
        else if (tone.r>.85 && tone.g>.55 && tone.b<.1) p={1,.79,.296};
        else p=glyph.code=='_' ? Paint{.22,.96,.30} : Paint{.92,.99,.94};
    }
    if (bindings) {
        switch (keychart::role(box,false)) {
        case keychart::Title: p={.47,.49,.5}; break;
        case keychart::Head: p={.34,.427,.47}; break;
        case keychart::Binding: p={254./510,54./510,32./510}; break;
        case keychart::Guide: p={254./510,0,0}; break;
        default: p={.445,.465,.485}; break;
        }
    }
    if (context==Terminal) p=glyph.field.signal;
    if (shadow) glColor4d(0,.004,.008,(region ? 0 : .94)*glyph.opacity);
    else glColor4d(p.r,p.g,p.b,glyph.opacity);
    for (unsigned i=0;i<glyph.copies;++i) {
        const double dx=i*advance[id]*em*scale;
        point(x0+dx,y0,s0,t0); point(x1+dx,y0,s1,t0);
        point(x1+dx,y1,s1,t1); point(x0+dx,y1,s0,t1);
    }
}
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, const instruments::Offset& offset, bool courier, Context context,
          navigation::Theme theme) {
    if (!presentation::remastered()) return false;
    const bool bindings=context==Bindings;
    const bool deck=context==Deck || context==SpanDeck || context==BoraDeck;
    char chars[9]{};
    Page terminal{};
    if (context==Terminal) {
        terminal=terminalPage(key,chars);
        if (presentation::camera().hangar) terminal.style=HangarCell;
    }
    const Page* p = context==Terminal ? &terminal : context==ExitPrompt ? exitPage(key) :
                    bindings ? bindingPage(key) : deck ? stationPage(key) :
                    context==Chart ? chartPage(key) : context==Offers ? offerPage(key) : page(key);
    if (!v || !c || !uv || count < 2 || count > 384 || count % 2) return false;
    if (!p || (context==Terminal && !chars[0])) {
        rejected(key,v,c,uv,offset,count);
        return false;
    }
    const bool flight=context==Flight || context==BoraFlight;
    Glyph run[192]{};
    unsigned valid=0;
    uses += unsigned(count/2);
    for (int i = 0; i < count/2; ++i) {
        Glyph cell{};
        if (!cell.read(*p,v+2*i,c+2*i,uv+2*i,offset,courier,context==Offers,flight,
                         context==BoraFlight,key.height) ||
            (bindings && keychart::role(cell.field.box,cell.field.signal.same(0,0,0))==keychart::Other) ||
            (context==ExitPrompt &&
             keychart::exitRole(cell.field.box,cell.field.signal.same(0,0,0))==keychart::Unused)) {
            rejected(key,v+2*i,c+2*i,uv+2*i,offset,count);
            if ((flight || context==Terminal) && cell.field.box.width>0) {
                cell.code=0;
                run[i]=cell;
                continue;
            }
            original += unsigned(count/2);
            return false;
        }
        run[i]=cell;
        ++valid;
    }
    if (!valid || !available()) {
        original+=unsigned(count/2);
        return false;
    }
    // Keep independent lines and counters in submission order. An unknown
    // column makes the whole contiguous word retail, including its shadow.
    for (int first=0,last;first<count/2;first=last) {
        const auto& start=run[first].field.box;
        bool known=run[first].code!=0;
        last=first+1;
        while (last<count/2) {
            const auto& prev=run[last-1].field.box;
            const auto& next=run[last].field.box;
            const int gap=next.left-prev.right();
            if (next.top!=start.top || next.height!=start.height || gap < -1 || gap>1 ||
                next.left<=prev.left) break;
            known=known && run[last].code!=0;
            ++last;
        }
        if (!known) {
            original+=last-first;
            glPushAttrib(GL_CURRENT_BIT);
            glBegin(GL_TRIANGLES);
            for (int i=2*first;i<2*last;++i) {
                glColor4fv(&c[i].ar); glTexCoord4fv(&uv[i].as); glVertex3fv(&v[i].ax);
                glColor4fv(&c[i].br); glTexCoord4fv(&uv[i].bs); glVertex3fv(&v[i].bx);
                glColor4fv(&c[i].cr); glTexCoord4fv(&uv[i].cs); glVertex3fv(&v[i].cx);
            }
            glEnd();
            glPopAttrib();
            continue;
        }
        // Retail submits a word as several texture batches. Its cell
        // positions already include the complete line's advances. Use
        // those anchors and a single em per style/height, independent
        // of page breaks, even for isolated punctuation or narrow i's.
        const double scale=scaleFor(run[first],p->style,context);
        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT |
                     GL_FOG_BIT | GL_TEXTURE_BIT);
        glDisable(GL_CULL_FACE);
        glDisable(GL_DEPTH_TEST);
        glDepthMask(GL_FALSE);
        glDisable(GL_ALPHA_TEST);
        glDisable(GL_FOG);
        glDisable(GL_LIGHTING);
        glDisable(GL_COLOR_SUM);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D,face);
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
        glBegin(GL_QUADS);
        for (int pass=context==Terminal ? 1 : 0;pass<2;++pass) {
            for (int i=first;i<last;++i) {
                const auto& cell=run[i];
                const auto& box=cell.field.box;
                const double width=em*advance[unsigned(cell.code)]*cell.copies*scale;
                const double pen=snap(box.left+.5*(box.width-width));
                letter(cell,p->style,pass==0,context,theme,pen,scale);
            }
        }
        glEnd();
        glPopAttrib();
        drawn+=last-first;
    }
    return true;
}

// Caller supplies the current tint and a flat, blended drawing context.
// Draw the ink centered on (x,y), constraining width without stretching shorter words.
void caption(const char* label, double x, double y, double height, double width, double tracking) {
    if (!label || !*label || height<=0 || width<=0 || tracking<0 || !available()) return;
    double span=0;
    unsigned previous=0;
    for (auto p=label;*p;++p) {
        const unsigned code=static_cast<unsigned char>(*p);
        if (code<32 || code>126) return;
        span+=em*(advance[code]+kern[previous][code])+(previous ? tracking*36 : 0);
        previous=code;
    }
    const double scale=std::fmin(height/36,width/span);
    double pen=snap(x-.5*span*scale);
    const double base=snap(y+18*scale);
    previous=0;
    glPushAttrib(GL_TEXTURE_BIT | GL_ENABLE_BIT);
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,face);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glBegin(GL_QUADS);
    for (auto p=label;*p;++p) {
        const unsigned id=static_cast<unsigned char>(*p);
        if (previous) pen+=scale*(em*(advance[previous]+kern[previous][id])+tracking*36);
        previous=id;
        if (id==32) continue;
        const auto m=metrics[id];
        const double s=64*(id%16), t=64*(id/16);
        const double left=pen+scale*(bearing[id]-1), right=left+scale*(m[2]-m[0]+2);
        const double top=base+scale*(m[1]-48), bottom=base+scale*(m[3]-46);
        point(left,top,s+m[0]-1,t+m[1]-1);
        point(right,top,s+m[2]+1,t+m[1]-1);
        point(right,bottom,s+m[2]+1,t+m[3]+1);
        point(left,bottom,s+m[0]-1,t+m[3]+1);
    }
    glEnd();
    glPopAttrib();
}

unsigned retainedCells() { return original; }

void present() {
    if (uses && (++frames == 1 || frames % 240 == 0))
        GlideMsg("Type: displays=%u cells=%u fallback=%u last=%u\n",frames,drawn,original,uses);
    uses = 0;
}

void release() {
    if (face) glDeleteTextures(1,&face);
    face = 0;
    tried = false;
    frames = drawn = original = uses = missedPages = 0;
}
} // namespace lettering
