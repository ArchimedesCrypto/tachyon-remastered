"""Offline station sheet contracts. No game installation required."""

from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.test_renderer import INCLUDE, compile_fixture


NAMES = (
    "GSHIPBUY GIVNTBKG GBKGLOD2 GSTATBKG GNEWSBKG GWNGBKGD GOPTNBKG GDBFBKGD "
    "ASHIPBUY AIVNTBKG ABKGLOD2 ASTATBKG ANEWSBKG AWNGBKGD AOPTNBKG ADBFBKGD "
    "SHIP_BUY IVNT_BKG BKG_LOD2 STAT_BKG NEWS_BKG WNG_BKGD OPTN_BKG DBF_BKGD"
).split()
KEY = re.compile(r"0x[0-9a-fA-F]{16}ULL")


class TerminalTests(unittest.TestCase):
    def test_ordered_uploads(self):
        source = (INCLUDE / "terminal_keys.h").read_text("utf8")
        rows = re.findall(r"\{navigation::(\w+), \{ // (\w+)\.PCX\s+([^}]+)", source)
        self.assertEqual([name for _, name, _ in rows], NAMES)
        tags = []
        for i, (theme, name, values) in enumerate(rows):
            with self.subTest(name=name):
                self.assertEqual(theme, ("Green", "Amber", "Violet")[i // 8])
                row = KEY.findall(values)
                self.assertEqual(len(row), 6)
                tags.extend(row)
        self.assertEqual(len(set(tags)), 144)
        # Digest of the ordered 0x...ULL strings from an independent PFF scan.
        self.assertEqual(
            sha256("".join(tags).encode("ascii")).hexdigest(),
            "073e2c6e0a58eaf55ff8eb03043cb057911aee3d82cceea38b19dec004f3ffe2",
        )
        for header in ("job_board.h", "map_keys.h", "deck.h", "rooms.cpp"):
            with self.subTest(header=header):
                other = re.findall(r"0x([0-9a-fA-F]{1,16})(?:ULL)?\b", (INCLUDE / header).read_text("utf8"))
                self.assertTrue(other)
                self.assertFalse({int(t[2:-3], 16) for t in tags} & {int(t, 16) for t in other})

    def test_sequence(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "terminal.cpp"
            source.write_text(FIXTURE, encoding="ascii")
            exe = Path(work) / ("terminal.exe" if os.name == "nt" else "terminal")
            compile_fixture(source, exe)
            subprocess.run([str(exe)], cwd=work, check=True, timeout=10)


FIXTURE = r"""
#include <cassert>
#include <initializer_list>
#include "terminal_keys.h"
using namespace terminal_screens;

bool submit(Sequence& state,unsigned page,unsigned tile,int change=0) {
    const unsigned w=tile%3==2 ? 128 : 256;
    materials::Key k{sheets[page].tags[tile],0,w,256,11};
    instruments::Rect r{int(tile%3)*256,int(tile/3)*256,int(w),tile<3 ? 256 : 224};
    switch (change) {
    case 1: k.tag^=1; break;
    case 2: k.tag=sheets[(page+8)%24].tags[tile]; break;
    case 3: k.tag=sheets[(page+1)%24].tags[tile]; break;
    case 4: ++k.palette; break;
    case 5: --k.format; break;
    case 6: --k.width; break;
    case 7: --k.height; break;
    case 8: ++r.left; break;
    case 9: ++r.top; break;
    case 10: --r.width; break;
    case 11: --r.height; break;
    }
    return state.accept(k,r);
}

int main() {
    constexpr Screen expected[]={Screen::Shipyard,Screen::Inventory,Screen::Loadout,Screen::Personnel,
                                 Screen::News,Screen::Wingmen,Screen::Options,Screen::Debriefing};
    for (unsigned page=0;page<24;++page) {
        Sequence s;
        for (unsigned i=0;i<6;++i) assert(submit(s,page,i)==(i==5));
        assert(s.screen==expected[page%8] && s.theme==page/8);
        for (unsigned i=0;i<6;++i) assert(!submit(s,page,i));
        for (unsigned bad=0;bad<6;++bad) for (int change=1;change<=11;++change) {
            s={};
            for (unsigned i=0;i<6;++i) assert(!submit(s,page,i,i==bad ? change : 0));
            assert(s.screen==Screen::Count);
            for (unsigned i=0;i<6;++i) assert(submit(s,page,i)==(i==5));
        }
        s={};
        for (unsigned i:{0u,1u,3u,2u,4u,5u}) assert(!submit(s,page,i));
        assert(!submit(s,(page+1)%24,0));
        for (unsigned i=0;i<6;++i) assert(submit(s,page,i)==(i==5));
        s={};
        for (unsigned i=0;i<5;++i) assert(!submit(s,page,i));
        s={};
        assert(!submit(s,page,5));
    }
}
"""
