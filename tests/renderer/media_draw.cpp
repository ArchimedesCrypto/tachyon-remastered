// SPDX-License-Identifier: LGPL-2.1-or-later
#include "media_plates.cpp"
#include "check_plates.h"

int main() {
    using namespace media_plates;
    static_assert(slots==61, "MED1 inventory");
    auto lookup=[](unsigned slot) -> Plate {
        const auto tag=media_plates::index.tags[slot];
        if (slot<=44) return {{tag,0,128,128,11},768,576};
        return {{tag,0,256,256,11},512,512};
    };
    // First Story, Bora, GalSpan, News and finale records in the sparse pack.
    return checkPlates("LabMedia.pack",slots,{1,17,32,45,61},cache,lookup,draw,release,
                       jake_strip_keys::TNS_FINA_clear);
}
