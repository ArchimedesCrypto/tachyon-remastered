// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <stdint.h>

// Public test interface. The staged driver builds the implementation directly
// in materials.cpp so it needs no additional deployed files.
namespace gamma_alias {
void buildLut(uint8_t setting, uint8_t lut[256]);
void rebuild(uint8_t setting, const char* pffPath);
uint64_t canonicalize(uint64_t tag, unsigned width, unsigned height);
}
