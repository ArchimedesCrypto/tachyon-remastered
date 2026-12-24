# Station Job Board

The game supplies the current contract, employer, objectives, available jobs, wingman restriction, fees and actions. The [board renderer](../tools/glide/job_board.cpp) draws a dark briefing panel, three contract cards, two independent scroll controls, live lettering and the pointer. It checks a complete sequence of six background panels in a 640 × 480 station view. Unknown widgets, text runs and incomplete or altered batches continue through the original renderer. Ctrl+R switches the art for comparison. The renderer reads no pilot data and issues no clicks.

## Alpha interaction test

On the isolated RTX 3090 desktop use the saved Alpha pilot with Hub Escort active. The 4K desktop contains a centered 2880 × 2160 play area. Open the Job Board on the observation deck.

1. Leave Hub Escort selected. Hover over The Blockade. In `rv13-bora-before` and `rv13-bora-hover` the active job and the 5,460 payment stay fixed, with separate cyan and amber indicators on the new board. Hover over the action. Do not accept a new job.
2. Hold the right arrow down. The list scrolls. Pick Hospital Emergency and hold the down control on the left. Check that the briefing advances while the offers stay fixed. The private views are `rv14-down-held`, `rv14-medic` and `rv14-detail-held`.
3. Select Ring Training Course and check 100 and No Wingman. Return up the list and inspect The Blockade and GalSpan Escort. Check 8,750 and 4,060. The pilot is still assigned to Hub Escort. Watch the 3D course model turn inside the briefing window.
4. Select the original job, then Continue Job. The game opens the Mako berth. Launch, fly to Star Patrol Farpost, return to the station and exit through the game menu. Check the disposable pilot against its initial 24,827-byte checkpoint.

The initial pass (`9b9090e`) exposed punctuation that still used the original type. In `rv14` (`fe0d7e5`) all 1,128,966 submitted board glyphs used the new lettering through 2,160 reported presentations. The cursor drew on each one. The renderer saw all four arrows, both frames and both briefing bezel pieces on 2,158. The count includes repeated and transitional views. It does not establish that every possible letter is covered. The test reached the berth and Farpost.

The next pass (`71c7d2d`) kept the nine individual strokes of the right scroll thumb at game-selected positions. The first 240-frame interval of `rv15` contained 2,151 matching strokes, 108,069 new glyphs, no retained glyphs and 235 complete control sets. The held and long-detail states still need a repeat with the new thumb. Both sessions retained the same checkpoint after exit.

## Artwork inventory

The two station samples have nine distinct 126 × 94 card illustrations in three positions. A different 256 × 161 image appears behind the briefing. The upper image can carry a moving badge, ship, course object or other game layer. Map these independently of the card and preserve the timing and depth of anything in front. The board test above retained all game pictures. No game pictures or private saves are in the repository.

| Board | Observed cards | Local evidence |
| --- | --- | --- |
| Alpha | Hub Escort, The Blockade, GalSpan Escort, Hospital Emergency, Ring Training Course | `rv14-jobs`, `rv14-medic`, `rv14-ring` |
| Europa | Security Breach, Ring Training Course, Combat Training, Investigate Mine Field | `eu3-jobs-00`, `df1-job-preview` |

The two training courses use different art. Other locations, alternate languages, changes in eligible jobs and campaign branches remain open. See [the room](room-tests.md), [the map](chart-tests.md) and [the Mako](mako.md) for adjacent screens. The original materials are compared only inside the offline study.
