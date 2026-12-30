from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.release import installer, manifest
from tools.studio import scrub

ROOT = manifest.ROOT
MODEL = "assets/studies/kite/r01/"
SOURCE = MODEL + "source.blend"


class ReleaseManifest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(patch.object(manifest, "ROOT", self.root))
        self.git("init", "-q")
        self.inputs = {
            "README.md": b"abc",
            "README_DEV.md": b"Developer guide",
            "Play-Tachyon.cmd": b"@echo off\r\n",
            "tools/glide/test.h": b"// example",
            "tachyon/example.py": b"pass",
            "docs/example.md": b"Check TACHYON.PFF",
            "plan/example.csv": b"id,name",
            "art/kite.json": b"{}",
            MODEL + "near.glb": b"glTF",
            MODEL + "review.png": b"image",
            "assets/studies/cabin/r01/forward.png": b"cockpit",
        }
        for name, data in self.inputs.items():
            self.write(name, data)
        self.write(SOURCE, gzip.compress(b"BLENDER"))
        self.write(".gitignore", b"*.dll\n.local/\n")
        self.git("add", "-f", ".")
        self.output = self.root / "result.json"

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def reject(self, reason, *args):
        with patch("sys.stderr", new_callable=io.StringIO) as err:
            with self.assertRaises(SystemExit) as caught:
                manifest.main(list(map(str, args)))
        self.assertEqual(caught.exception.code, 1)
        self.assertIn(reason, err.getvalue())
        self.assertNotIn("private-name", err.getvalue())

    def test_world_runtime_sources(self):
        self.assertEqual(manifest.category("README_DEV.md"), "docs")
        for filename in ("world_packs.py", "world_hulls.h", "world_keys.h", "effect_keys.h",
                         "combat_vfx.h", "combat_vfx_keys.h", "fleet_drives.h",
                         "shipyard_views.py", "shipyard_views_keys.h", "comm_stills_keys.h"):
            self.assertEqual(manifest.category("tools/glide/" + filename), "code")
        self.assertEqual(manifest.category("docs/steam-world-runtime.md"), "docs")

    def test_multiplayer_inputs(self):
        paths = subprocess.check_output(
            ["git", "ls-files", "tools/multiplayer", "docs/multiplayer-guide.md"],
            cwd=ROOT, text=True,
        ).splitlines()
        self.assertIn("tools/multiplayer/stage.py", paths)
        self.assertIn("docs/multiplayer-guide.md", paths)
        for name in paths:
            self.write(name, (ROOT / name).read_bytes())
        self.git("add", "-f", "tools/multiplayer", "docs/multiplayer-guide.md")
        for sources in (False, True):
            files = manifest.build(self.root, include_blend=sources)["files"]
            for name in paths:
                kind = "docs" if name.startswith("docs/") else "code"
                self.assertEqual(files[name]["category"], kind, name)

    def test_runtime_inventory_and_determinism(self):
        self.write(".local/private.sav", b"excluded")
        self.write("tools/__pycache__/demo.pyc", b"cache")
        result = manifest.build(self.root)
        self.assertEqual(result, manifest.build(self.root))
        self.assertEqual(list(result["files"]), sorted(self.inputs))
        self.assertEqual(result["count"], len(self.inputs))
        self.assertEqual(result["bytes"], sum(map(len, self.inputs.values())))
        for name, data in self.inputs.items():
            row = result["files"][name]
            self.assertEqual(row["bytes"], len(data))
            self.assertEqual(row["sha256"], hashlib.sha256(data).hexdigest())
        totals = result["categories"]
        self.assertEqual(set(totals), set(manifest.CATEGORIES))
        self.assertEqual(totals["models"], {"count": 3, "bytes": 11})
        self.assertEqual(totals["cockpits"], {"count": 1, "bytes": 7})
        self.assertEqual(sum(t["bytes"] for t in totals.values()), result["bytes"])
        self.assertEqual(sum(t["count"] for t in totals.values()), result["count"])

    def test_output_and_verify_both_modes(self):
        for flags in ([], ["--include-blend"]):
            with self.subTest(flags=flags):
                paths = [self.root / f"copy-{len(flags)}-{i}.json" for i in range(2)]
                for path in paths:
                    manifest.main(["--output", str(path), *flags])
                self.assertEqual(paths[0].read_bytes(), paths[1].read_bytes())
                result = json.loads(paths[0].read_bytes())
                self.assertEqual(SOURCE in result["files"], bool(flags))
                if flags:
                    row = result["files"][SOURCE]
                    self.assertEqual(
                        row["sha256"], installer.digest(self.root / SOURCE)
                    )
                    self.assertEqual(row["bytes"], (self.root / SOURCE).stat().st_size)
                with patch("sys.stdout", new_callable=io.StringIO):
                    manifest.main(["--verify", str(paths[0]), *flags])
                    if flags:
                        manifest.main(["--verify", str(paths[0]), "--include-sources"])
                wrong = [] if flags else ["--include-blend"]
                self.reject("mismatch", "--verify", paths[0], *wrong)

    def test_tamper_detection(self):
        manifest.main(["--output", str(self.output)])
        original = self.output.read_bytes()
        self.write("README.md", b"abd")
        self.reject("mismatch", "--verify", self.output)
        self.write("README.md", b"abc")
        for key in ("files", "categories", "steam_build", "bytes"):
            result = json.loads(original)
            del result[key]
            self.output.write_text(json.dumps(result, sort_keys=True, indent=2))
            self.reject("mismatch", "--verify", self.output)
        (self.root / "README.md").unlink()
        self.reject("Unsafe file", "--verify", self.output)

    def test_banned_or_unlisted_paths(self):
        for name in (
            "TACHYON.PFF",
            "game.ExE",
            "Glide2x.DLL",
            "clip.bik",
            "model.pak",
            "image.PCX",
            "save.sav",
            "pilot.PlT",
            "audio.sbf",
            "voice.wav",
            "settings.cfg",
            ".LOCAL/note.py",
            "../secret.py",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                manifest.category("tools/" + name)
        for name in (
            MODEL + "extra.png",
            "art/extra.json",
            "tests/test.py",
            "assets/studies/unknown/r01/near.glb",
            "docs/screenshot.png",
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                manifest.category(name)
        self.write("tools/.local/note.py", b"pass")
        self.git("add", "-f", "tools/.local/note.py")
        self.reject("private directory", "--output", self.output)
        self.assertFalse(self.output.exists())

    def test_strays_including_gitignored_files(self):
        for name in ("docs/extra.md", "tools/ignored.dll", MODEL + "extra.png"):
            path = self.write(name, b"stray")
            self.reject("Untracked", "--output", self.output)
            path.unlink()
        self.reject("outside release inputs", "--output", self.root / "docs/out.json")

    def test_private_metadata_and_compressed_source(self):
        secret = "\\".join(("C:", "Users", "private-name"))
        self.write(SOURCE, gzip.compress(secret.encode()))
        manifest.build(self.root)
        self.reject("user path", "--include-blend", "--output", self.output)
        for encoding in ("utf-8", "utf-16le"):
            self.write(MODEL + "review.png", secret.encode(encoding))
            self.reject("user path", "--output", self.output)
        self.write(MODEL + "review.png", b"TACHYON.PFF")
        self.reject("retail path", "--output", self.output)
        self.assertFalse(self.output.exists())

    def test_installer_status_is_read_only(self):
        archive = self.write(Path("game") / "TACHYON.PFF", b"synthetic")
        game = archive.parent
        baseline = json.loads(installer.BASELINE.read_bytes())
        baseline["archive"]["sha256"] = installer.digest(archive)
        path = self.write("baseline.json", json.dumps(baseline).encode())
        with patch.object(installer, "BASELINE", path):
            manifest.main(["--game-dir", str(game), "--output", str(self.output)])
            self.assertEqual(
                json.loads(self.output.read_bytes())["steam_build"], "19321"
            )
            self.reject(
                "outside the game", "--game-dir", game, "--output", game / "out.json"
            )
            self.assertEqual(list(game.iterdir()), [archive])
            self.assertEqual(archive.read_bytes(), b"synthetic")
            backup = self.write("game/" + installer.BACKUP, b"unmanaged")
            self.reject("Unmanaged", "--game-dir", game)
            self.assertEqual(backup.read_bytes(), b"unmanaged")
            archive.write_bytes(b"changed")
            self.reject("Unsupported archive", "--game-dir", game)


class Reconciliation(unittest.TestCase):
    def rows(self, name):
        with (ROOT / "plan" / f"{name}.csv").open(
            encoding="utf-8", newline=""
        ) as stream:
            return list(csv.DictReader(stream))

    def test_register_totals_and_evidence(self):
        report = (ROOT / "docs/register-reconciliation.md").read_text(encoding="utf-8")
        for name, count in (
            ("fleet", 11),
            ("objects", 239),
            ("resources", 4825),
            ("coverage", 105),
        ):
            rows = self.rows(name)
            self.assertEqual(len(rows), count)
            self.assertIn(f"(../plan/{name}.csv) | {count:,} |", report)
            if name in {"objects", "resources"}:
                self.assertTrue(
                    all(
                        r["status"] == "candidate"
                        and not r["asset"]
                        and not r["evidence"]
                        for r in rows
                    )
                )
        coverage = self.rows("coverage")
        self.assertEqual(
            Counter(r["status"] for r in coverage), {"passed": 72, "pending": 33}
        )
        self.assertEqual(
            [r["scope"] for r in coverage[95:97]],
            ["Arena visuals", "Base Wars visuals"],
        )
        self.assertTrue(all(r["status"] == "pending" for r in coverage[95:97]))
        self.assertTrue(all(r["evidence"] for r in coverage if r["status"] == "passed"))
        models = (ROOT / "docs/model-coverage.md").read_text(encoding="utf-8")
        unmatched = set(
            re.findall(r"`([A-Z0-9_]+)`", models.split("## Remaining retail work")[1])
        )
        labels = {r["type"] for r in self.rows("objects")}
        self.assertEqual(len(unmatched), 90)
        self.assertEqual(len(labels - unmatched), 149)

    def test_resource_families_and_open_rows(self):
        report = (ROOT / "docs/register-reconciliation.md").read_text(encoding="utf-8")
        extensions = Counter(r["name"].split(".")[-1] for r in self.rows("resources"))
        families = {
            "Models and palettes": "PAK PAL",
            "Definitions": "DES OCF",
            "Backgrounds": "BDF",
            "HUD": "HUD",
            "Effects": "ANM",
            "Interface": "ITM MNU",
            "Pictures": "PCX BMP PIX PSD",
            "News": "NWS",
            "Scenes and audio": "SEN SBF BIK",
            "Routes and rules": "SPX JOB MPC",
        }
        for label, suffixes in families.items():
            count = sum(extensions.pop(suffix) for suffix in suffixes.split())
            self.assertIn(f"| {label} | {count:,} |", report)
        self.assertFalse(extensions)

        pending = [
            i
            for i, row in enumerate(self.rows("coverage"), 1)
            if row["status"] == "pending"
        ]
        documented = []
        for line in report.splitlines():
            if re.match(r"^\| E[0-9]", line):
                numbers = line.split("|")[4].split(".")[0].strip()
                for span in numbers.split(", "):
                    bounds = span.split("–")
                    documented.extend(range(int(bounds[0]), int(bounds[-1]) + 1))
        self.assertCountEqual(documented, pending)

    def test_study_inventory_and_fleet(self):
        self.assertEqual(len(manifest.REGISTRY), 146)
        names = subprocess.check_output(
            ["git", "ls-files", "assets/studies", "art/*.json"], cwd=ROOT, text=True
        ).splitlines()
        self.assertCountEqual(names, manifest.STUDIES)
        self.assertEqual(sum(n.endswith(".glb") for n in names), 292)
        self.assertEqual(sum(n.endswith(".png") for n in names), 1095)
        self.assertEqual(sum(n.endswith(".blend") for n in names), 160)
        for row in self.rows("fleet"):
            name = row["revision"].removesuffix("-r01")
            self.assertIn(name, manifest.GROUPS["flyable"])
            base = f"assets/studies/{name}/r01"
            for leaf in (
                "near.glb",
                "far.glb",
                "catalog.png",
                "plan.png",
                "loadout.png",
            ):
                self.assertIn(f"{base}/{leaf}", names)
            cabin = "assets/studies/cabin/r01" if name == "kite" else f"{base}/cabin"
            with (ROOT / cabin / "forward.png").open("rb") as stream:
                self.assertEqual(
                    struct.unpack(">II", stream.read(24)[16:]), (2880, 2160)
                )

    def test_relative_links_and_privacy(self):
        path = ROOT / "docs/register-reconciliation.md"
        data = path.read_bytes()
        self.assertFalse(list(scrub.findings(path.relative_to(ROOT), data)))
        text = data.decode()
        self.assertNotIn("file:" + "///", text.lower())
        links = re.findall(r"\]\(([^)]+)\)", text)
        self.assertTrue(links)
        for link in links:
            self.assertNotIn(":", link)
            self.assertFalse(link.startswith(("/", "\\")))
            target = (path.parent / link.split("#")[0]).resolve()
            self.assertTrue(target.is_relative_to(ROOT) and target.exists(), link)
