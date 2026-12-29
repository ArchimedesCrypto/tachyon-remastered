import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tachyon.inventory import Inventory
from tools.lab import session
from tools.lab.__main__ import main


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.game = Path(self.temp.name).resolve()
        for name in (
            "Tachyon.pff",
            "space.exe",
            "TEST.PAK",
            "unrelated.pak",
            "player00.sav",
            "Tachyon.cfg",
            "player00.cfg",
            "account.vdf",
            "notes.txt",
            "other.dll",
        ):
            (self.game / name).write_bytes(b"unit test")
        self.inv = Inventory(
            {}, {}, {"TEST.PAK": {"loose_bytes": 9}, "unrelated.pak": {"base_bytes": 7}}
        )
        self.files = session.pick_files(self.game, self.inv)
        self.name = session.session_name("test")
        self.info = {
            "Id": "4" * 64,
            "Name": "/" + self.name,
            "Config": {"Image": session.IMAGE, "User": "pilot", "Labels": {session.LABEL: self.name}},
            "HostConfig": {
                "NetworkMode": "none",
                "Privileged": False,
                "CapDrop": ["ALL"],
                "SecurityOpt": ["no-new-privileges"],
            },
            "Mounts": [{"Type": "bind", "Destination": name, "RW": False} for name in self.files],
        }

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_retaining_a_foreground_hull_is_an_isolated_survey_request(self, _docker):
        desk = session.Desktop("case")
        with patch.object(desk, "run", return_value="Requested study") as cmd:
            with self.assertRaisesRegex(ValueError, "Choose original"):
                desk.foreground("other")
            cmd.assert_not_called()
            for state in ("original", "study", "status"):
                self.assertEqual(desk.foreground(state), "Requested study")
                self.assertEqual(cmd.call_args.args[-2:], ("foreground", state))
                script = cmd.call_args.args[2]
                for marker in ("LabSurvey.enabled", "LabShape.kite", "LabArt.enabled", "LabPair.original"):
                    self.assertIn(marker, script)
                self.assertNotIn("LabArt.disabled", script)
                self.assertNotIn("LabShape.pack", script)

    def test_only_selected_files_in_private_session(self):
        self.assertEqual({p.name for p in self.files.values()}, {"space.exe", "Tachyon.pff", "TEST.PAK"})
        self.assertEqual(session.check_isolation(self.info, self.name, self.files), "4" * 64)
        args = session.start_args(["docker"], self.name, self.files)
        self.assertIn("--network=none", args)
        self.assertIn("640x480x24", args)
        self.assertIn("640x480x16", session.start_args(["docker"], self.name, self.files, False))
        self.assertIn("--pull=never", args)
        self.assertEqual(args.count("--mount"), 3)
        self.assertEqual(sum(value.endswith(",ro") for value in args), 3)
        self.assertNotIn("player00", " ".join(args))
        self.assertNotIn("Tachyon.cfg", " ".join(args))

    def test_accidental_personal_file_in_inventory_is_refused(self):
        self.inv.catalog["PLAYER00.SAV"] = {"loose_bytes": 9}
        with self.assertRaisesRegex(ValueError, "Private"):
            session.pick_files(self.game, self.inv)

    def test_optional_graphics_device_and_driver_paths_are_exact(self):
        args = session.start_args(["docker"], self.name, self.files, gpu=True, viewer=True)
        self.assertIn(session.GPU_IMAGE, args)
        self.assertIn("--device=/dev/dxg:/dev/dxg:rw", args)
        self.assertIn("--network=none", args)
        self.assertIn(session.LABEL + ".viewer=1", args)
        self.assertEqual(args.count("--mount"), len(self.files) + 2)
        for p in session.GPU_DIRS:
            self.assertIn(f"type=bind,src={p},dst={p},ro", args)
        default = session.start_args(["docker"], self.name, self.files)
        self.assertFalse(any("dxg" in arg or "/usr/lib/wsl" in arg for arg in default))
        self.info["HostConfig"]["Devices"] = [dict(session.GPU_DEVICE)]
        with self.assertRaisesRegex(ValueError, "device"):
            session.check_isolation(self.info, self.name, self.files)
        self.info["Config"]["Image"] = session.GPU_IMAGE
        with self.assertRaisesRegex(ValueError, "libraries"):
            session.check_isolation(self.info, self.name, self.files)
        for path in session.GPU_DIRS:
            self.info["Mounts"].append(
                {"Type": "bind", "Destination": path, "Source": path, "RW": False}
            )
        self.assertEqual(session.check_isolation(self.info, self.name, self.files), self.info["Id"])
        for change in (
            lambda info: info["Mounts"][-1].update(RW=True),
            lambda info: info["Mounts"][-1].update(Source="/unrelated"),
            lambda info: info["Mounts"].append(info["Mounts"][-1]),
            lambda info: info["HostConfig"].update(Devices=[]),
            lambda info: info["HostConfig"]["Devices"][0].update(PathOnHost="/other"),
            lambda info: info["HostConfig"]["Devices"][0].update(CgroupPermissions="rwm"),
            lambda info: info["HostConfig"].update(DeviceRequests=[{}]),
        ):
            info = copy.deepcopy(self.info)
            change(info)
            with self.assertRaises(ValueError):
                session.check_isolation(info, self.name, self.files)

    def test_interactive_lab_keeps_the_same_isolation_and_display_limits(self):
        args = session.start_args(["docker"], self.name, self.files, viewer=True)
        self.assertIn(session.VIEWER_IMAGE, args)
        self.assertIn("--cap-drop=ALL", args)
        self.assertIn("--network=none", args)
        with self.assertRaisesRegex(ValueError, "24-bit"):
            session.start_args(["docker"], self.name, self.files, False, viewer=True)
        self.info["Config"]["Image"] = session.VIEWER_IMAGE
        self.assertEqual(session.check_isolation(self.info, self.name, self.files), self.info["Id"])
        self.info["Mounts"][0]["RW"] = True
        with self.assertRaisesRegex(ValueError, "writable"):
            session.check_isolation(self.info, self.name, self.files)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_audio_is_only_enabled_for_the_private_monitor(self, _docker):
        desk = session.Desktop("case")
        with self.assertRaisesRegex(ValueError, "interactive"):
            desk.start_audio()
        desk.id = self.info["Id"]
        with self.assertRaisesRegex(ValueError, "interactive"):
            desk.start_audio()
        with patch.object(desk, "run") as cmd:
            desk.viewer = True
            desk.start_audio()
            script = cmd.call_args.args[2]
            self.assertIn("module-null-sink sink_name=flight", script)
            self.assertIn("flight[.]monitor", script)
            self.assertNotIn("tcp", script)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_mako_trace_is_separate_from_survey(self, _docker):
        with patch.object(session.Desktop, "start") as start:
            args = ["start", "--glide", "--study", "enamel", "--shape", "kite"]
            self.assertEqual(main(args + ["--survey"]), 0)
            self.assertFalse(start.call_args.kwargs["mako_trace"])
            self.assertEqual(main(args + ["--mako-trace"]), 0)
            self.assertTrue(start.call_args.kwargs["mako_trace"])
            self.assertFalse(start.call_args.kwargs["survey"])
        with self.assertRaisesRegex(ValueError, "Mako replay needs"):
            session.Desktop("case").start(glide=True, mako_trace=True)

    def test_uhd_only_applies_to_the_glide_control(self):
        args = session.start_args(["docker"], self.name, self.files, True, True)
        self.assertIn("3840x2160x24", args)
        self.assertIn("--cap-drop=ALL", args)
        self.assertIn(b"HW_TYPE=1\r\n", session.video_settings(True, 0, True, True))
        self.assertIn(b"HW_TYPE=2\r\n", session.video_settings(True, 0, False, False))
        self.assertIn(b"USE_HARDWARE=0\r\n", session.video_settings(False, 0, False, False))
        for options in [(True, 0, False, True), (False, 0, True, False), (True, 1, True, True)]:
            with self.assertRaises(ValueError):
                session.video_settings(*options)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_format_probe_runs_in_fresh_direct3d_desktop_only(self, _docker):
        desk = session.Desktop("case")
        desk.id = "a" * 64
        with patch.object(desk, "run") as run, patch.object(session, "call") as spawn:
            for hardware, glide in ((False, False), (True, True)):
                run.return_value = session.video_settings(hardware, 0, glide, False).decode("ascii")
                with self.assertRaisesRegex(ValueError, "Direct3D"):
                    desk.launch(formats=True)
            with self.assertRaisesRegex(ValueError, "fresh"):
                desk.launch(formats=True, resume=True)
            desk.viewer = True
            with self.assertRaisesRegex(ValueError, "fresh"):
                desk.launch(formats=True)
            spawn.assert_not_called()
            desk.viewer = False
            cfg = session.video_settings(True, 0, False, False).decode("ascii")
            run.side_effect = [cfg, "", "", ""]
            desk.launch(formats=True)
            command, label, summary = spawn.call_args.args[0][-3:]
            self.assertIn("trace+ddraw", command)
            self.assertIn('awk "$1"', command)
            self.assertEqual(label, "formats")
            self.assertEqual(summary, session.draw_formats.SUMMARY)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_station_studies_require_placement_and_stage_every_competitor(self, _docker):
        desk = session.Desktop("case")
        with self.assertRaisesRegex(ValueError, "shape kite"):
            desk.start(station_studies=True)
        with patch.object(desk, "run") as run, patch("tools.glide.registry.pack_study", side_effect=str.encode):
            desk.stage_station_studies()
            names = ("mira_vista_shipyard", "atlantic_casino", "ganymede_station")
            self.assertEqual([(c.args[-1], c.kwargs["input_data"]) for c in run.call_args_list],
                             [(f"Lab_{name}.pack", name.encode()) for name in names])

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_station_trace_is_scoped_to_one_glide_launch(self, _docker):
        desk = session.Desktop("case")
        desk.id = "a" * 64
        with patch.object(desk, "run", return_value="") as run, patch.object(session, "call") as spawn, \
                patch.object(desk, "check_glide"):
            with self.assertRaisesRegex(ValueError, "Glide"):
                desk.launch(station_trace=True)
            run.return_value = "glide"
            with self.assertRaisesRegex(ValueError, "Glide"):
                desk.launch(station_trace=True, formats=True)
            spawn.assert_not_called()
            for resume in (False, True):
                desk.launch(station_trace=True, resume=resume)
                self.assertEqual(spawn.call_args.args[0][3:6], ["-e", "TACHYON_STATION_TRACE=1", desk.id])
            desk.launch(resume=True)
            self.assertEqual(spawn.call_args.args[0][3], desk.id)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_startup_window_disappears_during_focus(self, _docker):
        desk = session.Desktop("case")
        with patch.object(desk, "run", side_effect=[RuntimeError("X Error: BadWindow"), ""]) as run:
            desk.focus_input()
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args.args[-3:], ("--name", "^Tachyon:", "windowfocus"))
        for message in ("Docker stopped", "X Error: BadAccess", "timed out"):
            with patch.object(desk, "run", side_effect=RuntimeError(message)) as run:
                with self.assertRaisesRegex(RuntimeError, message):
                    desk.focus_input()
                run.assert_called_once()

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_relaunch_waits_for_quit_and_rechecks_glide(self, _docker):
        desk = session.Desktop("case")
        with self.assertRaisesRegex(ValueError, "Connect"):
            desk.launch(resume=True)
        desk.id = "a" * 64
        with (
            patch.object(desk, "run", side_effect=RuntimeError("Quit normally first")) as guard,
            patch.object(session, "call") as spawn,
        ):
            with self.assertRaisesRegex(RuntimeError, "Quit normally"):
                desk.launch(resume=True)
            self.assertEqual(guard.call_args.args[-2:], ("resume", ""))
            self.assertIn("timeout 4 wineserver -w", guard.call_args.args[2])
            spawn.assert_not_called()
        for resume in (True, False):
            with (
                patch.object(desk, "run", side_effect=["", "", "glide"]) as guard,
                patch.object(session, "call") as spawn,
                patch.object(desk, "check_glide") as verify,
            ):
                desk.launch(resume=resume)
                self.assertEqual(guard.call_args_list[0].args[-2], "resume" if resume else "first")
                self.assertIsNone(guard.call_args_list[0].kwargs["input_data"])
                self.assertIn("mkdir /tmp/flight-active", guard.call_args_list[0].args[2])
                self.assertIn("windowfocus", guard.call_args_list[1].args)
                self.assertEqual(spawn.call_args.args[0][:4], ["docker", "exec", "-d", desk.id])
                self.assertIn("wine ./space.exe", spawn.call_args.args[0][-1])
                verify.assert_called_once_with()

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_refresh_limits_the_update_to_a_quiet_glide_desktop(self, _docker):
        desk = session.Desktop("test")
        desk.id = "a" * 64
        driver = b"local driver"
        with (
            patch.object(
                session.renderer, "load_build", return_value={session.renderer.DRIVER: driver}
            ) as load,
            patch.object(desk, "run", side_effect=RuntimeError("busy")) as guard,
            patch.object(session, "call") as spawn,
        ):
            with self.assertRaisesRegex(ValueError, "relaunch"):
                desk.launch(refresh_driver=True)
            load.assert_not_called()
            with self.assertRaisesRegex(RuntimeError, "busy"):
                desk.launch(resume=True, refresh_driver=True)
            load.assert_called_once_with(playback=False)
            script = guard.call_args.args[2]
            self.assertLess(script.index("wineserver -w"), script.index("mktemp"))
            self.assertLess(script.index("mkdir /tmp/flight-active"), script.index("mktemp"))
            driver_update = script[script.index('elif test -n "$2"') :]
            self.assertLess(driver_update.index("sha256sum -c"), driver_update.index("mv -fT"))
            self.assertIn("test -f Glide2x.dll", script)
            self.assertEqual(guard.call_args.args[-1], session.sha256(driver).hexdigest())
            self.assertEqual(guard.call_args.kwargs["input_data"], driver)
            spawn.assert_not_called()
            load.side_effect = ValueError("stale driver")
            desk.viewer = True
            guard.reset_mock()
            with self.assertRaisesRegex(ValueError, "stale driver"):
                desk.launch(resume=True, refresh_driver=True)
            guard.assert_not_called()
            load.assert_called_with(playback=True)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_glide_verification_checks_actual_stage_and_size(self, _docker):
        desk = session.Desktop("case")
        logical = "WINDOW=99\nX=0\nY=0\nWIDTH=640\nHEIGHT=480\nSCREEN=0\n"
        desktop = "WINDOW=10\nX=0\nY=0\nWIDTH=3840\nHEIGHT=2160\nSCREEN=0\n"
        with patch.object(desk, "run", side_effect=["3840 2160", "ready", logical, desktop, ""]) as cmd:
            with patch("sys.stdout", io.StringIO()):
                desk.check_glide()
            self.assertIn("^Presentation: 2880x2160+480+0", cmd.call_args_list[-1].args)
        with patch.object(desk, "run", side_effect=["3840 2160", "ready", desktop]):
            with self.assertRaisesRegex(ValueError, "misaligned"):
                desk.check_glide()
        with patch.object(desk, "run", side_effect=["3840 2160", "ready", logical, logical]):
            with self.assertRaisesRegex(ValueError, "backdrop"):
                desk.check_glide()
        with (
            patch.object(desk, "run", side_effect=["640 480", ""]),
            patch("tools.lab.session.monotonic", side_effect=[1, 2, 32]),
            patch("tools.lab.session.sleep"),
        ):
            with self.assertRaisesRegex(RuntimeError, "active renderer"):
                desk.check_glide()

    def test_refuse_writable_or_foreign_desktop(self):
        for edit in (
            lambda d: d["HostConfig"].update(NetworkMode="bridge"),
            lambda d: d["HostConfig"].update(Privileged=True),
            lambda d: d["HostConfig"].update(CapDrop=[]),
            lambda d: d["HostConfig"].update(CapAdd=["SYS_ADMIN"]),
            lambda d: d["HostConfig"].update(SecurityOpt=[]),
            lambda d: d["HostConfig"].update(SecurityOpt=["no-new-privileges=false"]),
            lambda d: d["Mounts"][0].update(RW=True),
            lambda d: d["Mounts"][0].update(Destination="/other/test"),
            lambda d: d["Mounts"].pop(),
            lambda d: d["Config"].update(Image="unrelated"),
            lambda d: d["Config"].update(User="root"),
            lambda d: d["Config"].update(Labels={}),
            lambda d: d.update(Name="/other"),
        ):
            info = copy.deepcopy(self.info)
            edit(info)
            with self.assertRaises(ValueError):
                session.check_isolation(info, self.name, self.files)

    def test_no_remote_docker(self):
        with (
            patch("tools.lab.session.shutil.which", return_value="docker"),
            patch.dict("os.environ", {}, clear=True),
            patch("tools.lab.session.call", side_effect=["test", "tcp://example.invalid"]),
        ):
            with self.assertRaisesRegex(ValueError, "Remote"):
                session.local_docker()

    def test_refuse_unsafe_session_input(self):
        for value in ("../test", "n/ew", "", "test\n", "--name", "abc x"):
            with self.assertRaises(ValueError):
                session.session_name(value)
        with (
            patch("tools.lab.session.local_docker", return_value=["docker"]),
            patch.object(session.Desktop, "connect"),
            patch.object(session.Desktop, "run") as run,
            patch("sys.stderr", io.StringIO()),
        ):
            for args in (
                ["click", "-1", "10"],
                ["move", "640", "0"],
                ["click", "0", "480"],
                ["key", "--hold", "5000", "a"],
                ["key", "A+B"],
                ["look", "320", "0"],
                ["look", "0", "-241"],
                ["look", "0", "0", "--steps", "61"],
            ):
                self.assertEqual(main(args), 1)
            run.assert_not_called()
            self.assertEqual(main(["look", "-10", "2", "--steps", "2"]), 0)
            run.assert_called_once_with(
                "xdotool", *(["mousemove_relative", "--", "-10", "2", "sleep", "0.12"] * 2)
            )
            run.reset_mock()
            self.assertEqual(main(["click", "320", "208"]), 0)
            run.assert_called_once_with(
                "xdotool",
                "mousemove",
                "320",
                "208",
                "sleep",
                "0.12",
                "mousedown",
                "1",
                "sleep",
                "0.14",
                "mouseup",
                "1",
            )

    def test_screen_export_is_local_and_never_overwrites(self):
        with (
            patch("tools.lab.session.local_docker", return_value=["docker"]),
            patch("tools.lab.session.CAPTURES", self.game / "out"),
        ):
            desktop = session.Desktop("case")
            with patch.object(desktop, "run", return_value=b"\x89PNG\r\n\x1a\nexample"):
                path = desktop.screenshot("launch")
                self.assertEqual(path.parent.name, "ttf-lab-case")
                with self.assertRaises(FileExistsError):
                    desktop.screenshot("launch")
                with self.assertRaises(ValueError):
                    desktop.screenshot("../other")
