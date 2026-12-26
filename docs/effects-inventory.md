# Weapons and effects inventory

[E12.2 and E12.3](../plan/epics.md#e12) · Refs #13 · [Art direction](art-direction.md)

The renderer can already replace five bolt signatures, two ship exhaust layouts and selected draws for gates, transit and short-lived effects. Everything else below stays on the original path until a matching draw is proven. A bolt tip is not evidence of a muzzle flash or a hit. [E12.1](../plan/epics.md#e12) still needs a synchronized firing, impact and audio trace.

## Evidence and scope

The read-only survey of the 382,410,709-byte TACHYON.PFF found 8,134 live entries using the [PFF3 directory reader](../tachyon/archive.py). It counted 49 ITMs and 254 DES records with CBIN headers, 1,595 PCXs and 1,160 PAKs with 3DPK headers. The tables use upper-case directory stems. To repeat the survey, open the archive in binary read mode, enumerate live entries with `directory`, check headers and use `image_size` for PCXs. Within each PAK, count distinct case-insensitive PCX name references in memory. No retail images, models or payloads are exported.

The ITM column covers all 49 items once. Each has the same stem in both PCX and PAK except `HELSRKTB` and `TRG`. Of the 47 matching images, 28 measure 64 × 32 and 19 measure 32 × 32. Equipment artwork, deployed geometry and in-flight lighting are separate candidates. CBIN headers do not establish item names in the UI, behavior, loadout slots or links to PAKs. Family groupings and cross-stem associations below are survey leads. A numbered reference counts a distinct image name, never a duration or proof of playback order.

## Equipment and flight draws

| Family | ITM stems | Additional PAK candidates and replacement plan |
| --- | --- | --- |
| Light, medium, heavy, industrial and combat lasers | GLINTLSR, CUTLASER, DEIMSLSR, INDUSLSR, XCMBTLSR | LASER01–05 each have base, C and G references. Compare LIGHTL, MEDL, HEAVYL and GLIGHTL, GMEDL, GHEAVYL. Use only the five measured profiles below. |
| Pulses, burst and blaster fire | PULSRLSR, TITBLAST | BURSTL, BLAST, BLAST01, FBLAST, GBLAST, GABLAST. Shade each existing pulse separately. Keep the source interval between bursts and use FBLAST_0–3 only on a matched flash. |
| Plasma cannons, charge and bombs | PLASBOLT, PLASCHRG, PLASBOMB | PLASMA shares RGBOLT references with RAIL_GUN. Fit the submitted envelope, with a hot central ellipsoid and mottled rim. Take charge intensity from modulation. Keep release and blast independent. |
| Gatlings, turret fire and special guns | TRG | GAT, SMARTG, BULLET, TURLASER, TURLASR2, BLAZA, BLAZH/L/M, GLAZH/L/M, BTLAZH/L, GTLAZH/L. TRG is unresolved. Draw BULLET and BLTTAIL as a short core and tapered streak only on their own passes. Preserve gaps, individual barrels and allied crossfire. |
| Rail and mining beams | RAIL_GUN, MNINGLSR | RAIL, RAILBEAM, RAILGUN, RAILP, RAILSWRL, BEAMEMIT, BEAM_A–D, BEAMHIT. See the beam plan below. |
| Helios, plasma and spiral rockets | HELOSRKT, HELSRKTB, PLASRCKT | HELOSMSL, ROKTHELOS, ROKTHLOS, ROKTPLAS, ROKTSPIR. Retain distinct HEIL, PROK and SROK flame/glow passes. HROKSMOK and SROKSMOK are smoke candidates. |
| Guided, heavy, swarm and disabling missiles | FISTMISL, MSLHEAVY, MSLSWARM, SLAGMISL, TESLADRT | MISSLE, MISSHEVY, MISSSWRM, MISSTIGR, MISSDISB, CMISSLE. Check Tiger, Sunspot and Tesla separately against [Sol training](../plan/sol-training.md) and [Mako checkpoints](../plan/mako.md). Track each body, flare and MISLSMOK, SMISSMOK or TMISSMOK draw independently. MISSDISB includes DISZAP. |
| Anti-capital and special torpedoes | SECOTORP, SHLDDIRP | SECO, GSECO, TORP01–03, TORPSECO, TORPFRTS, TORPBLST, TORPABST, TORPSHLD, SLDTRPDO. TORPSECO includes TORP01A/B/C, TORP1GLW and SECOMID. Compare the shield and electrical layers separately. |
| Sappers, power, shield, inert and remote mines | POWRMINE, SHLDMINE, INRTMINE, RMOTMINE | MINEPWER, MINESHLD, MINEINRT, MINEREMT, REMMINE. Distinguish attachment, drain, arming and remote detonation by original draw state. The multiplayer sapper label alone cannot select a mine type. |
| EMP, corona and tractor devices | EMPBURST, CRNADEVC, TRACWAVE | EMP, EMPPOD, CORONA, CORONAM, TRACTOR, TRACWV, SBEAM. Keep the PULSE001–030 envelope separate from lightning. TRACTOR has 64 texture references across TSMK and TSMG. Preserve beam endpoints and the target's original motion. |
| Countermeasures, lock defeat and jamming | EWJAMING, LOCKDEFN, RADSCREN | ECMFLARE uses ECMFL1/2. FLARE uses FLARE1/2. NPCFLARE contains ship textures and has a DES namesake. No dedicated CHAFF item was found. Only draw foil glints for confirmed chaff and a decaying radial flare on confirmed decoy sprites. Never create contacts or infer missile diversion. |
| Targeting, lead and alerts | PIPCARD, TARGCARD, TRCKENHN, LOCKWARN | LPIP, TARG, TARGET. Preserve exact screen-space anchors, lock transitions, blink and lead solution. Test occluded and off-screen arrows, friendly targets and subsystem cycling. |
| Scanning and fog radar | ENCMBSCN, ENFOGRDR, KYSIGSCN | KYSIGSC, SENSORBX and SENSORBX.DES are leads. Redraw just the revealed contact, range marks and scan sweep at the supplied bearing and phase. Respect jamming, loss of lock and hidden identities. |
| Shields, management and reserves | SHLDMNGT, SMRTSHLD, WEPNMGMT, AMMOHOLD | SMRTSLD, SMRTDF, GSHIELD. Preserve facing, depletion, recharge, selected bank, ammo and absence of feedback. The [cockpit dials](../tools/glide/dials.cpp) are separate from world impacts. |
| Thrust, speed and afterburner | BURNCARD, BURNDEVC, EXAFBURN, LATTHRST, SPEDINCR | AFTRBRN references EAFTRG08/07/05 and EXAFTERB references eight EAFTRG images. Treat boost, lateral jets and ordinary drive passes separately. |

### PCX registration checks

| Directory images | Dimensions in pixels | Keep separate during capture |
| --- | --- | --- |
| ICN_BLAST, ICN_HLASR, ICN_LLASR, ICN_RAIL, ICN_SECO, ICN_STNGR, ICN_TCANN | 64 × 32 each | Loadout and weapon selection icons. LASER at 128 × 128 is also distinct from the 16 × 16 shot signatures. |
| LPIP, TARG / LPIPB, TARGB / PIP_BTNS | 64 × 32 / 32 × 32 / 32 × 128 | Lead and targeting controls. Confirm the lead dot remains under game control with linked weapons and a turning target. |
| LRG_TRGT, MAP_TRGT | 256 × 256 each | Inspect map and flight layers separately. Do not enlarge the target selection area. |
| ORIOSHLD, MAKOSHLD | 128 × 128 / 256 × 256 | Ship-specific shield artwork. Match the changing quadrant and gauge independently of world ripples. |
| GATE1, GATE2 | 32 × 128 each | Verify which surfaces use these images separately from the light field and tunnel. |

### Existing 4K paths

[Flight observations](../plan/laser-tests.md) associate Glint with cyan and Flare with violet. Amber and green were observed in crossfire. Verify each remaining weapon in isolation before assigning a color. The five numeric LASER filenames have no proven ordinal correspondence to the [signature table](../tools/glide/bolts.h).

| Bolt profile | Accepted trail length in camera units | Radius multiplier |
| --- | ---: | ---: |
| Cyan | 22–27 | 0.78 |
| Amber | 20.2–22.5 | 0.79 |
| Crimson | 24.4–27.1 | 1.07 |
| Violet | 20.2–22.5 | 0.92 |
| Green | 16.9–19.5 | 0.97 |

[Bolts](../tools/glide/bolts.cpp) checks 16 × 16 format 5, palette `5281eb61`, per-pass material identity and shape. A complete 24-triangle trail supplies the principal axis and reciprocal depth. Two triangles each supply the tilted tip and facing halo. The additive shader tapers both ends, leaves depth untouched and rejects clipped or mixed geometry.

[Drive recognition](../tools/glide/drive.h) checks a same-frame hull pose, socket, pass geometry, palette and modulation. [Drive rendering](../tools/glide/drive.cpp) places two mouths on Orion/Kite and three on Mako/Sable. For measured power p the respective nominal jet lengths are 1.6 + 3.5p and 1.2 + 1.7p, clipped for camera safety. Gain scales with √p. [Plasma](../tools/glide/plasma.h) shades halo, diffuser and a 12-sample finite jet with radial limits of 5.2, 2.4 and 2.1 bore radii. Mako recognition covers halo and jet. Verify [idle, cruise and boost](../plan/drive-tests.md) for each new hull. Require separate socket fits for capital engines, e.g. BCRSJET, GFRGJET and HVYFRJET. Never infer boost from apparent plume length.

[Gate recognition](../tools/glide/aperture.h) and [aurora shading](../tools/glide/aurora.h) already cover the field, beacon, glint, passing particles and two tunnel layers on supported draws. [Gate trials](../plan/gate-tests.md) measured independent 32-phase outer and 16-phase inner progress, including double steps. Preserve both phases even during pause and skipped frames.

The same [pass table](../tools/glide/aperture.h) also recognizes specific Blast, Shock, Flash, Jet, Cinder, Spark, Stream, Fleck, Halo, Shell and Front draws. Reuse the [existing shader](../tools/glide/aurora.h) on those signatures. For example, the 128 × 128 blast, shock, flash and jet share palette `4921afa9` but have distinct tags. No one-to-one mapping of those tags to explosion, engine or shield packs is established by the archive.

## E12.3 draw and particle plan

**Timing contract.** Treat a submitted draw as the only authorization to shade that pass. Match material tag, dimensions, palette, blend, depth mode, triangle count, UV bounds and pose before substitution. Keep transform, scissor, depth, draw order, per-vertex color and alpha. Reject unknown, mixed, clipped or ambiguous draws before emitting any fragments. Restore state and let the original draw through on failure. Do not resimulate velocity, predict a collision, advance a clock, enqueue delayed particles or infer a hit from a missing projectile. Audio, damage, AI, lock, physics and event dispatch remain entirely in the game.

For each verified strip record the observed tag order and phase per layer. Let u be the current phase index divided by max(1, last index) on a one-shot strip. Use the supplied progress for nonuniform or reversed playback. Never interpolate across missing draws. Seed detail with the original particle identity or stable local UV coordinates. Keep its lifetime and footprint inside the parent pass. All proposed widths below are fractions of the submitted effect radius.

| PAK or PCX evidence | Shader and particle work still to verify |
| --- | --- |
| BEAMEMIT has EMITHAZ1–8 plus BEAMEMIT. BEAM_A–D have eight references each. BEAMHIT uses BHIT_00–15. SBEAM has two groups of eight. | Recover beam endpoints from original vertices. Use a Gaussian spine with width 0.12 and sheath 0.46 across the ribbon, retaining per-end depth. Modulate swirl by the rail pass UV. Center the muzzle disk on the emitter draw. Center sparks on BEAMHIT only, even when the beam crosses a shield. |
| MISSLE and MISSHEVY have 20 references each. MISSSWRM and MISSTIGR each have seven. ROKTPLAS and ROKTSPIR each have eight. | Preserve the solid body transform. Fit an additive amber cone inside the original flame mesh and a radial glow on the cap. Shade the smoke strip in its own blend mode with two octaves of UV noise and soft cross-section edges. Use the submitted segment vertices on turns, separation, interception and despawn. |
| SHIELD2/3 have four references each. SHIELD4/5/6/7 have 32/8/16/8. SHLD_2 and SHLD_3 each have eight. TARGET includes PSHLD_00–05. | Project the current hit patch onto its supplied shell. For normalized distance r from the observed center use exp(−((r−u)/0.065)²) for the traveling rim and exp(−18r²)(1−u) for the inner flash. Multiply by source color, facing and intensity. Preserve each simultaneous hit. Keep depletion, recharge and cockpit warnings independent. |
| EXPLODE has eight EX3 pairs. EXPLODE1 has EXP1_03 and EXP1_02. EXPLODE2 has EXP2_00–15. EXPLODE3 has EXP03_00–31. EXPLODE5 has EXPBAL1/2. EXPLODE7 has EXPPF_00–31. | Shade a compact white center, amber lobes and cooling soot on the respective source layers. Distort the radial edge with three octaves of bounded noise in local UV. Preserve the submitted flash peak, projected radius and fade. Keep HUDFLASH and WHTFLASH (16 × 16 PCX) outside the world pass. |
| BIGSHOCK and SHOCKWAV share SHOCK00–07. BLSTSPHR adds BLASTSPR. BLSTFLSH, BFLASH, BFLASH_A and FBLAST are separate candidates. | Shade an expanding annulus at the observed radius, width 0.045, with a soft falloff at the original quad edge. Separate the source blend for the bright center from the shock front. Do not stack a second flash on an existing transient replacement. |
| EXPLODE4 and EXPLODE4B pair EXPDEB and EXPDBX with 16 and 32 names per series respectively. EXPLODE6 uses DEBB00–31. DEBRIS1/2/3 combine DB1_H with ELEC_00–07, SPRK3_00–15 and ELEC2_00–15 respectively. | Preserve breakup order, per-piece spin, depth and visibility. Use scorched metal on opaque chunks and one local arc or spark per submitted sprite. Clip arcs at their original endpoints. Keep the parent hull until its own stage switch. |
| DBPNL1–3, DBMTLBR1–2, DBORING and DBSHARD1–4 share DEBRISMP. Also survey DBENGCR, XDBENGCR, XDBPNL1–3, RDEBRIS1–2, SDEBRIS1–2, BCHUN, ICHUN, PCHUN and XCHUN families. | Register each fragment independently. Shade torn edges with an ember mask only where an emitted layer exists. Retain the original removal frame, wreck and salvage behavior. |
| FIRE, FIRE2, SMOKE, WHT_SMK, SPRK2–4, LTNING, LTNING1–2, F2ZAP, R2ZAP, S5ZAP, GOLD4ZAP and SINZAP. SPRK2–4 each reference two groups of four. | Use short tapered streaks for sparks and a fine fractal edge on existing arcs. Reuse source UV scroll for flame tongues and soot. For repair, identify the actual service or pickup cue first. Modulate only that cue and the existing gauge update. No unique repair strip is confirmed. |
| GATE and MEGAGATE DES. GATE_WAY has 24 mist/flare names, MGATEWAY has 16. GATE_FLR and MGATEFLR share FLARE00. SGATOPEN/CLSD and MGATOPEN/CLSD are separate candidates. | Keep physical doors and travel triggers separate from aperture light. Match gate center and opening from the current mesh. Draw an annular field, radial flare and drifting motes inside its mask. Confirm small, mega and multiplayer GOALGWAY variants separately. |
| WRPTUBE has 48 references, WRPTUBE2 has 24, SWRPTUBE has 32 and SMWRPTUB has 16. WRPSTAR references SPECSTR1. CAPWARP has 32 nonconsecutive CAPW names. | Pass each tube its own phase and scroll, maintain near-plane clipping and source star streak length. Bind capital warp separately. Avoid extrapolating the known tunnel timing to other pack variants. |
| FOG1_01–32 PCXs, FOGBLUE, FOGCYAN, FOGDBLU, FOGGREEN, FOGLORNG, FOGLTGRN, FOGRED and FOGVIO. Compare NFX color packs including NFXGREY. | Recover the original fog factor at fragment depth. For additive light multiply radiance by transmittance once. For alpha smoke mix fog color into RGB before blending. Keep HUD passes unfogged. Bolts and drive disable fixed-function fog, so retain retail rendering until each fogged case is matched. |

## Deployment and pickups

These [static profile](art-workflow.md) studies use authored dimensions and procedural surfaces. Approval and game bindings remain open. No study changes hitboxes, pickup radius, faction colors, spawn rules or multiplayer state.

| Study | Registration evidence to collect |
| --- | --- |
| [Heavy torpedo](../assets/studies/space_torpedo/r01/review.png) | Fit the seeker and exhaust to a TORPSECO flight draw. SECOTORP.PCX is 64 × 32, PEG_TORP.PCX is 32 × 512 and TORP_MNT.PCX is 128 × 512. Check ATORPMNT and GTORPMNT separately. A mount image cannot establish projectile scale. |
| [Space mine](../assets/studies/space_mine/r01/review.png) | Compare deployed mine packs with DBMINE, GMINE1–3, PRTMINE2/3/F and TRNGMINE DES. Keep training and pirate mines distinct from mining structures. The source scene pulses for inspection. For flight, modulate the Drive material only with measured beacon brightness. |
| [Powerup core](../assets/studies/powerup_core/r01/review.png) | Match each pickup variant and its original tint, rotation and disappearance. Keep the preview's gold cell independent of the gameplay indicator. PWRUPCAN is an additional pack with no obvious matching multiplayer row. |

The [object ledger](../plan/objects.csv) has **119 type/file appearances** across nine MP_POWERUP_ rows. A read-only union of matching type tables across all 302 SPX entries gives **19 distinct sector files**. The four unprefixed POWERUP_ rows in BW01_01 are excluded. Candidate associations follow naming and shade references, with MIN especially in need of a live check.

| MP_POWERUP_ suffix | Files | DES | PAK | Shade family |
| --- | ---: | --- | --- | --- |
| LASERS | 16 | PUP_LSR | PWRUPLSR | Red |
| SHIELDS | 15 | PUP_SHLD | PWRUPSHL | Green |
| HULL | 14 | PUP_HUL | PWRUPHUL | Blue |
| BURNER | 13 | PUP_BRN | PWRUPBRN | Yellow |
| MISSILE_AMMO | 13 | PUP_MSL | PWRUPMIS | Red |
| PARTIAL_ENERGY | 12 | PUP_PRT | PWRUPENE | Green |
| ROCKET_AMMO | 12 | PUP_RKT | PWRUPROC | Red |
| SAPPER_AMMO | 12 | PUP_MIN | PWRUPMIN | Red |
| SUPER | 12 | PUP_SUP | PWRUPSPR | Orange |

## Acceptance for E12.1, E12.3 and E12.4

1. Capture a single Orion shot, miss, shield strike, hull strike and kill in the [isolated lab](compatibility-lab.md). Record the original frame, audio cue, material, geometry, blend, depth, modulation and first/last appearance of each pass. Require zero added or missing events and zero frame offset at fire, hit and removal.
2. Compare paused pairs at 640 × 480 and centered 2880 × 2160 on the UHD desktop, then verify motion at normal speed, pause, resume and frame skips. Include linked banks, occlusion, a swarm interception, mine detonation, simultaneous shield strikes, repair, idle to boost and gate entry/exit. Record shown and fallback counts alongside alignment and brightness.
3. Stress crossfire against fog, debris and cockpit glass. Check depth order, flash peaks and reticle readability. Low cost drops secondary noise octaves and uses a single analytic streak per source sprite. Keep every event, pass boundary and fallback rule identical.
