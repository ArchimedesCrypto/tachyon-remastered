// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
#include "airframe.cpp"
#undef near
#undef far
#include "placement.cpp"
#include "layout.h"

OpenGLStruct OpenGL{};
GlideStruct Glide{};
void GlideMsg(const char*,...) {}
namespace presentation {
Layout active{};
bool widePlate=false;
WorldView::WorldView(bool,bool) {}
WorldView::~WorldView() {}
}
bool art=true;
namespace plates {
bool enabled() { return art; }
bool mapped(const materials::Key&) { return false; }
}
namespace canopy {
void flush() {}
void present() {}
bool courierView() { return false; }
bool kiteView() { return false; }
bool inCockpit=false;
bool cockpitDrawn() { return inCockpit; }
}
namespace worlds { void release() {} }
namespace architecture { void release() {} }
namespace canopy { void release() {} }
namespace aperture {
void release() {}
bool hold(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long,unsigned) { return false; }
bool paintedTunnel() { return false; }
bool hasTunnel() { return false; }
void finish(unsigned) {}
void endFrame() {}
}

using namespace registration;
using namespace airframe;

struct Batch {
    materials::Key key{};
    std::vector<TVertexStruct> triangles;
};
