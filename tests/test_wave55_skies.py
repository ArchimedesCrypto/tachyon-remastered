"""Exercise the sector upload classifier and the actual staged RGB studies."""

from importlib.util import find_spec
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from zlib import crc32

from tests.test_renderer import compile_fixture
from tools.glide import worlds
from tools.release import installer


# Format-5 top-level P8 tag, neutral PAL, slider-67 PAL, square width.
# PAL signatures include the external palette for both index variants.
UPLOADS = """
d3aa842298348d4e 4a5c7aa0 1ba6603f 256
55d06311fc488db7 74ae5bff 64e02e47 64
63a858ef74553856 311e1ddf f9fc2912 64
e8d4f920a24839e4 1a54b832 b7787a8d 128
1c6fa18ebcee03b2 03fc2741 080ce0ef 64
c0d8a728722ac6e1 450e315c 5388f691 256
0091ea5965a819e1 20c37f23 04fa55f6 256
506dcb8b89cc83e5 addb58f5 c26cf35e 256
f3d629e48f19fe88 0273f3c2 e487026b 128
92beb27d37de2d84 233c8d19 333ed9b7 128
df42efd291f4bee7 07ce7046 ebaee0d1 128
8fad4fb62ad6388b 854a299a 7494e44e 128
098ec6eff2b2e77a 68c69c46 bd764de1 128
3050d3a0a0fecc28 cdf93361 01dae2a6 128
aff21b097f73b9c7 8bcca761 29a25b1e 128
82779dcfd1814ba7 a995ffba fdd93abb 128
48ef3fb899e5846b 8a2c506f 24c86fbe 128
68358ea4dbd0b67d 3ac1a3ee ebf1ec20 128
5bb56b2f59fc19cf cee73720 372d60a7 128
bdf74052859d187e dd758f5a c5e1e13c 128
3f93766f7e9b202a 03c59aad 811a4634 128
31f724663b5a829d cbe85a3d 7828532b 128
7d2073d2e27e55cd,1c22ea99ce27a149 28cbdc41 b1339951 64
34d5e9733aad0b13,649989e7f30d03cd 94b94811 d68da72f 64
043a1d3d54957a98 06711777 175951cd 128
f491c6d7704f777a 81f599f1 e28e8834 128
"""

# Neutral PAL fraction below Y=5, mean, p95, p99.
LEVELS = {
    16: (.8679, 3.632, 22.893, 68.493),
    18: (.7775, 6.900, 34.856, 110.466),
    19: (.6737, 8.093, 38.856, 98.840),
    20: (.6533, 13.062, 65.265, 97.579),
    25: (.6677, 13.605, 81.197, 117.758),
}


class SectorTests(TestCase):
    def test_format_five_keys(self):
        rows = []
        keys = set()
        for slot, line in enumerate(UPLOADS.strip().splitlines(), 1):
            tags, neutral, dim, width = line.split()
            for tag in tags.split(","):
                for palette in (neutral, dim):
                    key = tag, palette, width
                    self.assertNotIn(key, keys)
                    keys.add(key)
                    rows.append(f"{{0x{tag}ULL,0x{palette}u,{width},{slot}}}")
        self.assertEqual(len(keys), 56)
        fixture = r"""
#include "orbit.h"
int main() {
    static_assert(orbit::Count==27, "SKY1 slot count");
    struct Row { uint64_t tag; unsigned pal, side, slot; };
    const Row keys[] = { ROWS };
    for (const auto& row : keys) {
        const unsigned n=row.side;
        if (orbit::identify({row.tag,row.pal,n,n,5})!=row.slot) return 1;
        if (orbit::isVault(row.slot)!=((row.slot>=9 && row.slot<=20) || row.slot==25)) return 2;
        if (orbit::identify({row.tag,row.pal,n,n,11}) ||
            orbit::identify({row.tag,row.pal,n,2*n,5}) ||
            orbit::identify({row.tag,row.pal,2*n,2*n,5}) ||
            orbit::identify({row.tag,0,n,n,5}) ||
            orbit::identify({row.tag^1,row.pal,n,n,5})) return 3;
        for (const auto& other : keys)
            if (row.slot!=other.slot && orbit::identify({row.tag,other.pal,n,n,5})) return 4;
    }
}
"""
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "keys.cpp"
            source.write_text(fixture.replace("ROWS", ",\n".join(rows)), encoding="ascii")
            exe = Path(tmp) / "keys.exe"
            compile_fixture(source, exe)
            subprocess.run([exe], cwd=tmp, check=True, timeout=10)

    @skipUnless(find_spec("PIL"), "Install Pillow to check SKY1 packets")
    def test_release_packets(self):
        self.assertEqual(set(worlds.MAPS), set(range(1, 27)))
        checksums = set()
        for slot, (name, w, h) in worlds.MAPS.items():
            with self.subTest(slot=slot):
                packet = worlds.pack(slot, worlds.ROOT / (name + ".png"))
                installer.check_pack(f"LabWorld{slot}.pack", packet)
                self.assertLess(len(packet), installer.MAX_COMPONENT)
                checksum = crc32(memoryview(packet)[worlds.HEADER.size:])
                self.assertEqual(worlds.HEADER.unpack_from(packet), (b"SKY1", slot, w, h, checksum))
                self.assertNotIn(checksum, checksums)
                checksums.add(checksum)
                if slot == 16 or slot >= 18:
                    self.assertEqual((w, h), (2048 if slot in LEVELS else 4096, 2048))

    @skipUnless(find_spec("PIL") and find_spec("numpy"), "Install Pillow and NumPy for photometry")
    def test_vault_levels_and_wrap(self):
        import numpy as np
        from PIL import Image

        for slot, (dark, mean, high, peak) in LEVELS.items():
            with self.subTest(slot=slot):
                with Image.open(worlds.ROOT / (worlds.MAPS[slot][0] + ".png")) as image:
                    y = np.asarray(image, dtype=np.float32) @ np.array([.2126, .7152, .0722], np.float32)
                median, p95, p99 = np.percentile(y, [50, 95, 99])
                self.assertLessEqual(median, 1)
                self.assertAlmostEqual(float((y < 5).mean()), dark, delta=.003)
                self.assertAlmostEqual(float(y.mean()), mean, delta=.2)
                self.assertAlmostEqual(p95, high, delta=1)
                self.assertAlmostEqual(p99, peak, delta=1)
                for axis in (y, y.T):
                    seam = np.abs(axis[0] - axis[-1]).mean()
                    near = np.abs(np.diff(axis[:10], axis=0)).mean()
                    self.assertLess(seam, 2 * near + .5)
