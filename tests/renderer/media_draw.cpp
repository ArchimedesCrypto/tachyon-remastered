// SPDX-License-Identifier: LGPL-2.1-or-later
#include "media_plates.cpp"
#include "check_plates.h"

int main() {
    using namespace media_plates;
    static_assert(slots==290, "MED1 inventory");
    auto lookup=[](unsigned slot) -> Plate {
        const auto tag=media_plates::index.entries[slot].tag;
        if (slot<=44 || (slot>=62 && slot<=77) || (slot>=195 && slot<=224))
            return {{tag,0,128,128,11},768,576};
        if ((slot>=78 && slot<=93) || (slot>=225 && slot<=275))
            return {{tag,0,256,256,11},636,400};
        if (slot>=276 && slot<=285) return {{tag,0,256,128,11},636,448};
        if (slot==288) return {{tag,0,128,128,11},504,376};
        return {{tag,0,256,256,11},512,512};
    };
    // Exercise a corrupt payload from every family and both finale uploads.
    return checkPlates("LabMedia.pack",slots,{1,17,32,45,61,62,78,94,109,129,146,163,179,
                       195,209,225,244,260,276,286,288,289,290},
                       cache,lookup,draw,release,61,jake_strip_keys::TNS_FINA_clear);
}
