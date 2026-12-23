# Interactive desktop checks

Use [the local viewer](../docs/play.md) to play with your installed client. These observations cover the Steam game under Wine with software OpenGL and a Windows SDL client. The tests used dummy SDL video and audio devices with programmatically supplied events inside that client. They did not move the Windows pointer, type in other applications or play through the user's speakers.

## Screen, input and sound

- Both desktops mounted the original inputs read-only. The optional image used the same unprivileged user, no added capabilities and no external network. The viewer connected to the private Xvfb display and to the output of a local stereo sink. The default lab image stayed silent.
- PulseAudio reported a stream owned by the game's client. At the idle title one second of monitor data was silent. Monitoring across menu clicks and pilot creation showed nonzero stereo levels during selections and during the opening sequence. These checks kept only counts and levels.
- **view-a**, at 640 × 480, accepted a job through window coordinates, switched the equipment plate off and on and launched. The driver recorded both transitions. In flight the pilot could stop, steer and change external and cockpit views. After simulated focus loss, a full-throttle key was ignored and the ship stayed stopped.
- **view-b**, at 2880 × 2160, accepted a click in the first slot and a name from SDL key events, played the opening and displayed Kite. Two window size switches followed by clicks on Exit Game and Exit ended the session normally. The bridge and monitor clients both returned zero. Opening the launcher again with `--original --probe 3` started the client, and reconnecting showed the existing test name in slot one.
- A pre-release viewer mixed audio on the frame thread. One four-second UHD check queued just 143 blocks of 1,024 stereo samples. A separate output worker, 2,048-sample blocks and a capped UHD presentation rate improved delivery. The viewer retains at most one pending image and six pending sound blocks. A prolonged stall can still discard old data.

## Playback measurements

A 60.02-second `--probe 60` trial with the 2160p image submitted 987 frames and 1,283 stereo blocks. The monitor returned 1,289 blocks with six still buffered. The application counted no dropped blocks or idle channel restarts in this run. An earlier windowed run before the final rate and buffer changes dropped 17 of 405 blocks. The smaller image also worked with `--volume 0`.

These numbers describe transfer and output to virtual devices. They do not establish unique rendered frames, native Windows GPU performance, the time from input to display, real output quality or synchronization with specific dialogue. The original simulator controls audio playback and pilot state. Audio and visual review on physical hardware remain open.

## Private campaign recovery

The [checkpoint code](../tools/lab/pilots.py) stores only the offline client's save index and numbered campaign and profile files. It never reads a personal Steam save directory. It verifies a bounded transfer, stores it privately under `.local/pilots` and publishes a new file only after a complete write. The client, checkpoint and restore commands share an exclusive launch guard. Restore checks all records before placing any on a new desktop. A partially published set is rolled back if a link fails.

- The first `return-a` trial copied `space.sav` and `player00.sav` exactly, but the slot list was empty. Both files survived launch unchanged. A byte comparison alone was inadequate.
- The second `return-b` trial included the matching 184-byte `tachyon0.dat` slot record along with the 448-byte index and 24,092-byte campaign file. All three arrived unchanged. A second restore into that destination was refused. A live checkpoint was also refused while the pilot was in use.
- Personnel File showed an Orion, 28 kills, two jobs, 2,871 shots, 1,310 hits, zero missiles fired or hit, zero courses and 3,600 credits. Naming a second slot and exiting produced `tachyon1.dat` before the second campaign existed. The transfer permits unplayed slots.
- After a clean exit, removing this disposable desktop and starting a new viewer desktop under the same name restored both slot names. Personnel File repeated all eight readings for the first pilot. A normal game quit with the viewer attached to virtual SDL devices saved checkpoint 2 and returned zero.

The pilot can still lose recent progress on an unclean shutdown. A checkpoint only captures the state the original game has written. It does not preserve an in-flight moment. Test deletion, all ten occupied slots, extended play, upgrades and both campaign branches before relying on the feature for long-term storage.

## WSL GPU playback

The [GPU option](../docs/gpu.md) used the same 2880 × 2160 player surface on a 3840 × 2160 private desktop, with automatic checkpoint writes off and dummy SDL video and audio devices. Driver `3be3ff03d4187f899ccf50e8ed38049515513b51c61ef04f8c18bfa41ee70df7` reported Mesa D3D12 on the RTX 3090. The test pilot had no personal data.

| Probe | Viewer frames | Submitted audio blocks | Received | Pending | Dropped | Idle restarts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial menu, 15.00 s | 350 | 319 | 321 | 2 | 0 | 0 |
| After starting the opening, 60.00 s | 1,341 | 1,286 | 1,290 | 4 | 0 | 0 |

The second sample delivered about 22.35 frames per second. The viewer can send the same image more than once. The probe has no measure of physical latency. A separate 44.1 kHz signed 16-bit monitor check found silence at an idle menu and signal on both channels when selecting Single Player. During the opening flight, 88,187 left and 88,196 right samples were nonzero out of 88,200 per channel. No recording was retained. This verifies a stereo signal. Identifying voices, music, positional balance and lip synchronization requires listening on a physical output.
