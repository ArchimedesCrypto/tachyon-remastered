// SPDX-License-Identifier: LGPL-2.1-or-later
#include "media_plates.cpp"
#include "check_plates.h"

int main() {
    using namespace media_plates;
    static_assert(slots==194, "MED1 inventory");
    auto lookup=[](unsigned slot) -> Plate {
        const auto tag=media_plates::index.entries[slot].tag;
        if (slot<=44 || (slot>=62 && slot<=77)) return {{tag,0,128,128,11},768,576};
        if (slot>=78 && slot<=93) return {{tag,0,256,256,11},636,400};
        return {{tag,0,256,256,11},512,512};
    };
    // Exercise a corrupt payload from every family and both finale uploads.
    return checkPlates("LabMedia.pack",slots,{1,17,32,45,61,62,78,94,109,129,146,163,179},
                       cache,lookup,draw,release,61,jake_strip_keys::TNS_FINA_clear);
}
