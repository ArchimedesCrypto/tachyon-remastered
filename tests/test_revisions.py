"""Tests for the all-or-nothing update of a temporary pilot's art."""

from hashlib import sha256
from io import BytesIO
from tarfile import TarFile
from unittest import TestCase
from unittest.mock import patch

from tools.lab import revisions, session


class RevisionTests(TestCase):
    def setUp(self):
        self.records = [(name, f"demo {i}".encode()) for i, name in enumerate(revisions.FILES)]

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_pinned_revision_must_load_before_touching_the_desktop(self, _docker):
        d = session.Desktop("sample")
        d.id = "a" * 64
        with patch.object(d, "run") as command, patch.object(session, "call") as setup:
            with self.assertRaisesRegex(ValueError, "shape"):
                d.start(kite_revision="bundled")
            with self.assertRaisesRegex(ValueError, "refresh-art"):
                d.launch(resume=True, sable_revision="bundled")
            with patch.object(revisions, "artwork", side_effect=ValueError("bad mesh")) as art:
                with self.assertRaisesRegex(ValueError, "bad mesh"):
                    d.launch(
                        resume=True,
                        refresh_art=True,
                        kite_revision="bundled",
                        sable_revision="candidate",
                    )
                art.assert_called_once_with(False, kite_revision="bundled", sable_revision="candidate")
            command.assert_not_called()
            setup.assert_not_called()

    def test_bundle_is_deterministic_and_flat(self):
        data, digest = revisions.bundle(iter(self.records))
        self.assertEqual(revisions.bundle(self.records), (data, digest))
        self.assertEqual(digest, sha256(data).hexdigest())
        with TarFile(fileobj=BytesIO(data)) as archive:
            self.assertEqual(tuple(archive.getnames()), revisions.FILES)
            for name, expected in self.records:
                item = archive.getmember(name)
                self.assertTrue(item.isfile())
                self.assertEqual(item.mode, 0o600)
                self.assertEqual(archive.extractfile(item).read(), expected)

    def test_stream_limits_and_refresh_order(self):
        for wide in (False, True):
            names = revisions.files(wide, include_portraits=True, include_icons=True,
                                    include_encyclopedia=True, include_media=True)
            self.assertEqual(names[-4:], tuple(m.FILENAME for m in revisions.STREAMS))
        for module in revisions.STREAMS:
            self.assertLess(module.MAX_BYTES, 2**31, module.FILENAME)

    def test_worlds_fit_together_and_archive_limit_includes_tar_padding(self):
        from tools.glide import worlds

        total = sum(worlds.HEADER.size + 3 * w * h for _, w, h in worlds.MAPS.values())
        self.assertIn("LabSable.pack", revisions.FILES)
        self.assertIn("LabSableCabin.pack", revisions.FILES)
        self.assertGreaterEqual(revisions.MAX_ARCHIVE, total + 4 * revisions.MAX_COMPONENT)
        expected = len(revisions.bundle(self.records)[0])
        with patch.object(revisions, "MAX_ARCHIVE", expected - 1):
            with self.assertRaisesRegex(ValueError, "Oversized"):
                revisions.bundle(self.records)
        with patch.object(revisions, "MAX_COMPONENT", 3):
            with self.assertRaisesRegex(ValueError, "Oversized"):
                revisions.bundle(self.records)

    def test_no_unknown_missing_duplicate_or_empty_component(self):
        bad = [
            self.records[1:],
            self.records + [self.records[-1]],
            self.records + [("some-pilot.sav", b"data")],
            self.records + [("../LabArt.pack", b"data")],
            [(revisions.FILES[0], b"")] + self.records[1:],
        ]
        for entries in bad:
            with self.assertRaises(ValueError):
                revisions.bundle(entries)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_upgrade_uses_a_clean_exit_and_digest_checked_transfer(self, _docker):
        d = session.Desktop("sample")
        d.id = "a" * 64
        d.viewer = True
        with (
            patch.object(revisions, "artwork", return_value=self.records) as art,
            patch.object(d, "run", side_effect=RuntimeError("busy")) as guard,
            patch.object(session, "call") as spawn,
        ):
            with self.assertRaisesRegex(ValueError, "relaunch"):
                d.launch(refresh_art=True)
            with self.assertRaisesRegex(ValueError, "includes"):
                d.launch(resume=True, refresh_driver=True, refresh_art=True)
            art.assert_not_called()
            guard.assert_not_called()
            with self.assertRaisesRegex(RuntimeError, "busy"):
                d.launch(resume=True, refresh_art=True)
            art.assert_called_once_with(True, kite_revision=None, sable_revision=None)
            args = guard.call_args.args
            archive = guard.call_args.kwargs["input_data"]
            self.assertEqual(args[4:7], ("resume", "", sha256(archive).hexdigest()))
            self.assertEqual(args[7:], (*revisions.FILES, "LabPortraits.pack", "LabIcons.pack",
                                        "LabEncyclopedia.pack", "LabMedia.pack"))
            script = args[2]
            self.assertLess(script.index("wineserver -w"), script.index("mktemp"))
            self.assertLess(script.index("sha256sum -c"), script.index("tar --no-same-owner"))
            self.assertLess(script.index("tar --no-same-owner"), script.index('mv -T "$name"'))
            self.assertIn('test -L "$name"', script)
            self.assertIn('cleanup_visuals "$@"', script)
            spawn.assert_not_called()
