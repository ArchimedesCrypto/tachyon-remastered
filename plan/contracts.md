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

## Card, preview and recovery checks

The independent [Blender briefing scenes](../tools/studio/briefing.py) use project models, procedural stars, planets and the [hazard and course kits](../tools/studio/course.py). The game remains responsible for the typewriter, focus, selected offer, list, fees and 3D objects. The card is a 768 × 576 opaque RGB still fitted into the 126 × 94 aperture. The larger still uses 1280 × 805 for an exact 256 × 161 aspect ratio. Each surface has a fixed slot, expected dimensions and checksum. Its code is independent of which row the game currently uses.

The private `rv18` surveys included the selected title and the preview layers. Two early short clicks hovered over the card and left the previous preview up. Holding the pointer down for 240 ms and checking the selected title before counting fixed the test. These results apply to the sampled selection intervals.

| Selection | Surveys | Observed foreground | Treatment |
| --- | ---: | --- | --- |
| Hub Escort | 72 | One flat picture | New wide still |
| The Blockade | 46 | Two moving parts with 37 distinct sets of projected limits | Amber background with name strip |
| GalSpan Escort | 46 | Two moving parts with 44 sets of limits | Blue background with name strip |
| Hospital Emergency | 45 | One flat picture | Wide still aperture |
| Ring Training Course | 45 | Five or six moving opaque parts plus lit components | Cyan grid behind the original object |

With `f845bba`, the first seven illustrations loaded in the 33-component study. In `rv19`, scroll the GalSpan job from the bottom of the list to the top, open Hospital Emergency, hold the detail arrow and select Ring Training. Through 2,400 board presentations the lab counted 4,795 new cards, 1,122 animated background panels, no missing image requests and 1,249,245 replaced cells of text. The two new Alpha pictures at the top of the list were Hub Escort and GalSpan Escort. The course was also new at the bottom. Two offers still used their original cards. The active job remained Hub Escort.

In `rv20`, change one low bit of the **local test copy** of the third packet after its checksum was written. Only `LabBrief3.pack` changed. The unmodified packet for Hub Escort displayed 479 times and the invalid GalSpan packet fell back 479 times by presentation 480. The refresh in `rv21` restored the original 33-component bundle digest. Across the first 240 presentations it showed 478 cards without fallback. The 4K screenshots taken with the pointer on The Blockade before damage and after recovery were byte-identical (SHA-256 prefix `61a50c26868c2e50cd14641d`). All three menu exits retained the same checkpoint and both local detail selections.

## Europa before and after Security Breach

The two Sol checkpoints put the same illustrations into different rows. In `ec2`, 121 consecutive surveys of Ring Training found an employer title in 35 samples and a different background with a rotating model in the other 86. The flat Sol title now has an independent orbital symbol. The game chooses when to replace that title with the moving ring or training drone. The AGT badge, spy probe and mine are moving game objects on the same new grid.

The repeat with `d22ee8c` used the RTX 3090 at 3840 × 2160. Select each listed offer and hold the briefing scroll control through the last line. Leave the current assignment unchanged and exit through the menus.

| Pilot | Offers tested | Reported frames | Card draws | New glyphs | Retained glyphs | Missing cards |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `ec3` | Security Breach, Ring Training Course and Combat Training | 1,680 | 5,037 | 869,348 | 0 | 0 |
| `ef2` | Investigate Mine Field, with training still available | 1,440 | 4,317 | 627,548 | 0 | 0 |

The title, objective text, punctuation at the end of Combat Training and the 4,900 payment were checked visually. Both original pilot checkpoints matched after exit. Counts are cumulative through the last reporting interval and include screen transitions. These are isolated test copies. The retail installation was unchanged.
