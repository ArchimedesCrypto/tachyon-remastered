# Sol training and pilot controls

This log concerns the unmodified mission in the installed Steam edition, in the private [offline lab](../docs/compatibility-lab.md). All pilot data stays in the running disposable desktop. Results here cannot establish Windows parity, multiplayer support, audio timing or full campaign preservation.

## Menu restart control

**reopen** used a 640 × 480 virtual desktop with `--glide --study enamel --shape kite --survey` and the twin-drive build. The original client reported version 1.00.00.36r.

1. With the first game open, both an accidental second `launch` and an early `relaunch` were refused. The game remained playable.
2. A new test pilot reached the Sol base. Exit Game returned to the title, and Exit closed the client normally. The two temporary save files were 448 and 24,092 bytes. The desktop stayed active.
3. With `art off` requested, `relaunch` started the game again. The renderer reported a fresh frame one. The same pilot appeared in the first slot. Play returned directly to the base.
4. Taking the training job showed the original Orion in the hangar. No replacement had been submitted through frame 2,160. Requesting `art on` restored Kite in the same hangar. The first successful draw registered on frame 2,653.
5. Launch proceeded into the first lesson. The same 207 fallbacks occurred as in the previous 640 × 480 control. [Placement coverage](placement.md) is a separate test.

No save importing, editing or file copying is needed. This checks an initial pilot and a clean client restart only. Test contract credit, post-flight saves, branch choices and restoration on a second machine separately.
