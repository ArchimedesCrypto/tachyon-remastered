// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once

// Owned by one OpenGLide TexDB record, including its optional second texture.
// Never key this by GL name alone. Eviction can recycle either name.
struct TextureSampling {
    unsigned s = 0, t = 0, minFilter = 0, magFilter = 0;

    bool update(unsigned wrapS, unsigned wrapT, unsigned minMode, unsigned magMode) {
        if (s == wrapS && t == wrapT && minFilter == minMode && magFilter == magMode &&
            s && t && minFilter && magFilter) return false;
        s = wrapS;
        t = wrapT;
        minFilter = minMode;
        magFilter = magMode;
        return true;
    }
};
