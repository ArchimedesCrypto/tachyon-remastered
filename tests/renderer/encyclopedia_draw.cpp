// SPDX-License-Identifier: LGPL-2.1-or-later
#include "encyclopedia_plates.cpp"
#include "check_plates.h"

int main() {
    using namespace encyclopedia_plates;
    static_assert(slots==64, "ENC1 inventory");
    auto lookup=[](unsigned slot) -> Plate {
        return {{entries[slot-1].tag,0,256,256,11},512,512};
    };
    return checkPlates("LabEncyclopedia.pack",slots,{1,49},cache,lookup,draw,release);
}
