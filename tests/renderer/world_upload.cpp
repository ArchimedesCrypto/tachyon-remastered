// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
#include "GlOgl.h"
#include "layout.h"
#include "materials.h"
#include "world_hulls.h"

namespace presentation { Layout active{}; }
// The upload path uses no window or survey. Stub the frame callbacks
// referenced by the rest of the materials translation unit.
OpenGLStruct OpenGL{};
void GlideMsg(const char*,...) {}
namespace cadence { void present(bool) {} void cancel() {} }
namespace plates {
bool requested() { return true; }
bool enabled() { return true; }
void present() {}
void release() {}
}
namespace comm_portraits { void release() {} }
namespace ui_icons { void release() {} }
namespace encyclopedia_plates { void release() {} }
namespace media_plates { void release() {} }
namespace dials { void present() {} void release() {} }
namespace rooms {
void observe(const materials::Key&,const TVertexStruct*,const TColorStruct*,long) {}
void present() {} void release() {}
}
namespace navigation { void present() {} void release() {} }
namespace contracts { void present() {} void release() {} }
namespace terminal_screens { void reset() {} }
namespace frontend_screens { void present() {} void release() {} }
namespace driver_effects { void release() {} }

int main() {
    static_assert(sizeof(void*)==4 && GR_TEXFMT_P_8==5,"x86 P8 uploads");
    _setmode(_fileno(stdin),_O_BINARY);
    unsigned owner,n=0;
    while (fread(&owner,4,1,stdin)==1) {
        uint64_t tag;
        unsigned w,h;
        assert(fread(&tag,8,1,stdin)==1 && fread(&w,4,1,stdin)==1 && fread(&h,4,1,stdin)==1);
        // Append junk representing lower mips. Reuse the same GL name
        // and vary the palette hash for every new index plane.
        std::vector<unsigned char> data(w*h+256,0xfe);
        assert(fread(data.data(),1,w*h,stdin)==w*h);
        materials::upload(7,w,h,GR_TEXFMT_P_8,++n,data.data(),unsigned(data.size()));
        materials::select(7);
        const auto& k=materials::selected();
        const auto* s=world_hulls::identify(k);
        assert(k.tag==tag && k.palette==n && s && s->owners.has(owner));
        materials::forget(7);
        materials::select(7);
        assert(!materials::selected().tag);
    }
    printf("%u x86 P8 uploads verified\n",n);
    assert(n>200);
}
