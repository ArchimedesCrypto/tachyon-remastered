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
#ifdef TEST_PLACEMENT_LOG
void GlideMsg(const char* format,...) {
    va_list args;
    va_start(args,format);
    vprintf(format,args);
    va_end(args);
}
#else
void GlideMsg(const char*,...) {}
#endif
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
