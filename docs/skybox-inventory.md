# Regional skies and planetary studies

[E11.1 and E11.2](../plan/epics.md#e11) · Refs #12 · [Art direction](art-direction.md)

In Steam build 19321, `TACHYON.PFF` contains **88 BDF definitions** and no SKY entries. Of 302 SPX headers, 87 name a backdrop. Of these, 84 point to 72 distinct archived definitions and three reference missing names. The other 16 definitions have no direct SPX link. Blank headers do not establish inheritance. None of these counts measures how often a backdrop is visible.

## Approval views

These are original 16:9 composition studies. The two dust stops and the limb tint are exact sRGB inputs to [skies.py](../tools/studio/skies.py). Lighting, extinction and the dithered output change individual pixels. The [palette references](#palette-references) below record retail metadata separately.

| Region and 3840 × 2160 plate | Dust / highlight / limb | Readability check |
| --- | --- | --- |
| [Sol](../assets/studies/skies/r01/sol.png) | `#13243a #43586c #a2caff` | Cold stars separate the rocky moon from the gas giant. Keep the Jovian arc out of the sight. |
| [The Hub](../assets/studies/skies/r01/hub.png) | `#223450 #6a889f #84bbef` | Check the ring gaps and the small blue-white sun against traffic and navigation lights. |
| [Bora / Fringe](../assets/studies/skies/r01/bora.png) | `#494429 #b96932 #ffad6d` | Check brown ore, warning stripes and mines against olive dust and the rusty limb. |
| [GalSpan Space](../assets/studies/skies/r01/galspan.png) | `#29285b #81548f #65c0ff` | Check teal hull markings against indigo gas and the cold ocean crescent. |
| [The Frontier](../assets/studies/skies/r01/frontier.png) | `#372128 #ab422a #ff8353` | Keep the dim fractures distinct from moving tracers and red threat markers. |
| [Mystery / Twilight / Ripstar](../assets/studies/skies/r01/twilight.png) | `#372547 #35846c #85eed4` | Check green radar marks against emerald cloud and the eclipse against the violet bank. |
| Multiplayer Arenas | Follow the actual sector binding below | No team-dependent tint or new glare. Check both spawn directions and pickup silhouettes. |

Rebuild with NumPy, Pillow, Blender 3.3.1 and OptiX into a fresh directory. The host generates cirrus with [terra](../tools/studio/terra.py) and [atmosphere](../tools/studio/atmosphere.py). Blender uses the [orbit maps](../assets/studies/orbit/r01) and [celestial](../tools/studio/celestial.py) helpers. The briefing scenes and packaged flight maps are unchanged.

```powershell
python -m tools.studio.skies .local/sky-review
python -m unittest tests.test_skies tests.test_tracker
```

## Offline review

The [plate tests](../tests/test_skies.py) measure 8-bit luma. More than 75% of each frame must stay below 40, with less than 1% at or above 180. In the central 960 × 540 area, more than 85% must stay below 80. The tests also compare a centered 180 × 276 [Orion](../assets/studies/kite/r01/loadout.png) against each sky. More than 70% of its three-pixel inner silhouette must differ from the background by at least 20 levels. This checks one ship pose and scale.

Across the six r01 renders, 80.5–94.9% of pixels were below 40. Orion passed the edge threshold on 74.6% of samples in the Hub and 77.7% in Bora, compared with 96.8–98.9% in the other four views. Prioritize crossings of the Hub rings and Bora dust in flight. Full-frame and native-resolution crop review found no conspicuous seams or banding.

## Flight constraints and coverage

- Keep the original per-sector fog start, end, density curve, color transitions and near/far clipping. The archive directory and SPX links do not establish numerical fog distances. The 88 CBIN headers do not expose readable layer names or distance units. Never derive distances from a sky texture, a palette index or a plate.
- Keep stars and nebulae behind geometry. Preserve radar range, target acquisition and loss, threat cues, damage volumes, mine activation and interaction distances. Leave the engine's local fog and hazard layers in control. Check Poranis Nebula, Ripping Fields, Draconis Ripstar Field, Dark Space and Twilight Field in both directions. The Ripstar sectors belong to the disputed region even though the anomaly plate covers their visual review.
- At fixed camera, heading and range, toggle art off/on and compare the first and last visible ship, fog fade, radar return and lock at the same simulation tick. Check a dark hull, a lit fighter and a pickup against the brightest rim and darkest span. Repeat at 4:3 and 16:9, then pan through the gate. Reject any visibility or sensor shift. [Offline checks](../tests/test_skies.py) bound luma and central glare. Live flight and sensor comparisons remain open.
- [worlds.cpp](../tools/glide/worlds.cpp) selects individual draws through [orbit.h](../tools/glide/orbit.h) and [17 map slots](../tools/glide/worlds.py). Only Sol and the Hub have [documented flight observations](../plan/world-tests.md). Sol slots 1–5 are Jovian, Ember, Ash, Rust and Ochre. Belt uses the veil map. Planet names describe studies. A successful match does not replace an entire BDF. Untextured Luna spans and rejected fits retain stock rendering. [Aurora](../tools/glide/aurora.h) handles separate solar disk and corona effects.
- A dash in the slots column means no specific flight evidence in that record. Bora, disputed space, GalSpan, Frontier, Mystery and multiplayer need independent checks even where they might reuse an existing material. The Hub plate proposes a common review palette. Keep the distinct Alpha, Farpost, Scrap Yards, Independence and Letzer variants.

## Definition index

Read the base PFF with the [read-only directory reader](../tachyon/archive.py). Match the NUL-terminated 16-byte field at SPX offset 120 to [registered BDF names](../plan/resources.csv). Sector labels follow QUAD numbers in the regional RTXT lists. These are metadata associations. The launch and route observations are separate evidence.

**Exceptions.** EARTH07, GALS07 and GALS08 reference absent EARTH07.BDF, GALSPA7.BDF and GALSPA8.BDF respectively. The GalSpan list labels both positions empty. EARTH09 and DISPUT12 have no direct references. All twelve BW-named definitions have matching sector stems but those sectors select NOVAWO entries instead. BW01_01, BW01_02 and BW01_03 borrow Sol skies. Six loose overlays exist for NOVAWO numbers 02, 07, 08, 09, 10 and 12. This index does not assume load priority. The two MNU names stay outside the seven regional groups pending menu confirmation.

### Sol (9)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `EARTH01.BDF` | BW01_02, BW01_03, EARTH01 | Earth | 7 Luna, 8 Earth |
| `EARTH02.BDF` | EARTH02 | Luna | — |
| `EARTH03.BDF` | BW01_01, EARTH03 | Europa | 1–5, 9 Night (launch) |
| `EARTH04.BDF` | EARTH04 | Ganymede | 1 Jovian (approach) |
| `EARTH05.BDF` | EARTH05 | Neptune | 12 Cobalt |
| `EARTH06.BDF` | EARTH06 | Kuiper | 11 Belt |
| `EARTH08.BDF` | EARTH08 | Venus Training Sector | 6 Ocean, 10 Violet |
| `EARTH09.BDF` | — | No direct link | — |
| `EARTH10.BDF` | EARTH10 | Saturn Training Sector | — |

### The Hub (10)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `NEUTRA1.BDF` | NEUT01 | Alpha | 13 Spire |
| `NEUTRA2.BDF` | NEUT02 | Honor | — |
| `NEUTRA3.BDF` | NEUT03 | Farsight | — |
| `NEUTRA4.BDF` | NEUT04 | Industrial | — |
| `NEUTRA5.BDF` | NEUT05 | Star Patrol Farpost | 14 Coronet |
| `NEUTRA6.BDF` | NEUT06 | Scrap Yards | 15 Furnace |
| `NEUTRA7.BDF` | NEUT07 | Independence | 16 Shoal |
| `NEUTRA8.BDF` | NEUT08 | Hera | — |
| `NEUTRA9.BDF` | NEUT09 | Letzer Training Sector | 17 Cinder |
| `NEUTRA10.BDF` | NEUT10 | Combat Training | — |

### Bora / Fringe (17)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `BORA1.BDF` | BORA01 | Freedom Base | — |
| `BORA2.BDF` | BORA02 | Champion Shipyards | — |
| `BORA3.BDF` | BORA03 | Portcullis | — |
| `BORA4.BDF` | BORA04 | Mercy | — |
| `BORA5.BDF` | BORA05 | New Dawn | — |
| `BORA6.BDF` | BORA06 | Poranis Nebula | — |
| `BORA7.BDF` | BORA07 | Forge | — |
| `BORA8.BDF` | BORA08 | Haven | — |
| `DISPUT1.BDF` | DISP01 | Disputed · Liberty Base | — |
| `DISPUT2.BDF` | DISP02 | Disputed · Ripping Fields | — |
| `DISPUT3.BDF` | DISP03 | Disputed · Draconis Ripstar Field | — |
| `DISPUT4.BDF` | DISP04 | Disputed · Canopus Research | — |
| `DISPUT6.BDF` | DISP06 | Disputed · Mercenary | — |
| `DISPUT7.BDF` | DISP07 | Disputed · Hephaestus | — |
| `DISPUT8.BDF` | DISP08 | Disputed · Hellas Starbase | — |
| `DISPUT9.BDF` | DISP09 | Disputed · Hephaestus | — |
| `DISPUT12.BDF` | — | No direct link | — |

### GalSpan Space (6)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `GALSPA1.BDF` | GALS01 | Olympus Base | — |
| `GALSPA2.BDF` | GALS02 | Ceriphilon Production | — |
| `GALSPA3.BDF` | GALS03 | Prometheus Production | — |
| `GALSPA4.BDF` | GALS04 | Arteris Fleet Array | — |
| `GALSPA5.BDF` | GALS05 | Apollo Research | — |
| `GALSPA6.BDF` | GALS06 | Nereus Research | — |

### The Frontier (12)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `FRONTI1.BDF` | FRON01 | New Vegas | — |
| `FRONTI2.BDF` | FRON02 | Dark Space | — |
| `FRONTI3.BDF` | FRON03 | Void Runners | — |
| `FRONTI4.BDF` | FRON04 | Skav Space | — |
| `FRONTI5.BDF` | FRON05 | Foothold | — |
| `FRONTI6.BDF` | FRON06 | Venture | — |
| `FRONTI7.BDF` | FRON07 | Onrald Barony | — |
| `FRONTI8.BDF` | FRON08 | Slaver Space | — |
| `FRONTI9.BDF` | FRON09 | Hajod Barony | — |
| `FRONTI10.BDF` | FRON10 | Malkar Barony | — |
| `FRONTI11.BDF` | FRON11 | The Arena | — |
| `FRONTI12.BDF` | FRON12 | Fury | — |

### Mystery / Twilight / Ripstar (8)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `MYSTER1.BDF` | MYST01 | Deep Fringe Array | — |
| `MYSTER2.BDF` | MYST02 | Twilight Field | — |
| `MYSTER3.BDF` | MYST03 | The Swarm | — |
| `MYSTER4.BDF` | MYST04 | Silicon Hive | — |
| `MYSTER5.BDF` | MYST05 | Cassitor Station | — |
| `MYSTER6.BDF` | MYST06 | Twilight Gateway | — |
| `MYSTER7.BDF` | MYST07 | Dusk | — |
| `MYSTER8.BDF` | MYST08 | Far Space | — |

### Multiplayer Arenas (24)

Comparing the full BDF records byte for byte gives **78 unique records across 88 names**. Ten BW entries duplicate another definition. Five match the NovaWorld definition selected by their namesake sector. Five match a campaign definition, even though the sector selects a different NovaWorld record. For example, BW2B3_01 duplicates Twilight Field but BW2B3_01.SPX selects NOVAWO02. Keep both the alias and the actual binding when testing variants.

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `NOVAWO01.BDF` | BW1A3_01, DM1A1_01 | NovaWorld | — |
| `NOVAWO02.BDF` | BW2B3_01 | NovaWorld | — |
| `NOVAWO03.BDF` | BW3A3_01, DM1A1_02 | NovaWorld | — |
| `NOVAWO04.BDF` | BW1A3_02 | NovaWorld | — |
| `NOVAWO05.BDF` | BW2A3_02 | NovaWorld | — |
| `NOVAWO06.BDF` | BW3A3_02, DM1A1_03 | NovaWorld | — |
| `NOVAWO07.BDF` | BW1B3_03, DM1B1_01 | NovaWorld | — |
| `NOVAWO08.BDF` | BW2B3_03, DM1B1_02 | NovaWorld | — |
| `NOVAWO09.BDF` | BW3B3_03, DM1B1_03 | NovaWorld | — |
| `NOVAWO10.BDF` | BW1B3_04 | NovaWorld | — |
| `NOVAWO11.BDF` | BW2A3_04, DM1A1_04, DM1A2_01 | NovaWorld | — |
| `NOVAWO12.BDF` | BW3B3_04, DM2B2_01 | NovaWorld | — |
| `BW1A3_01.BDF` | — | Same data as NOVAWO01 | — |
| `BW1A3_02.BDF` | — | Same data as NOVAWO04 | — |
| `BW1B3_03.BDF` | — | Same data as MYSTER1 | — |
| `BW1B3_04.BDF` | — | No direct link | — |
| `BW2A3_02.BDF` | — | No direct link | — |
| `BW2A3_04.BDF` | — | Same data as NOVAWO11 | — |
| `BW2B3_01.BDF` | — | Same data as MYSTER2 | — |
| `BW2B3_03.BDF` | — | Same data as MYSTER3 | — |
| `BW3A3_01.BDF` | — | Same data as NOVAWO03 | — |
| `BW3A3_02.BDF` | — | Same data as NOVAWO06 | — |
| `BW3B3_03.BDF` | — | Same data as BORA6 | — |
| `BW3B3_04.BDF` | — | Same data as DISPUT7 | — |

### Menu candidates (2)

| Definition | SPX stems | Sector or family | Observed slots |
| --- | --- | --- | --- |
| `MNU.BDF` | — | No direct link | — |
| `MNUS.BDF` | — | No direct link | — |

## Layer families

The archive also contains independently named resources. Use these names to identify candidates in draw logs before assigning layers to BDFs. They do not add to the 88 definitions.

| Layer | Base resource stems | Treatment |
| --- | --- | --- |
| Stellar background | SPACE03, 05, 07–20, GALAXY01–06, STAR_BLU, BL2, BL3, CAT, GRN, RED, YEL | Keep small stars behind target markers and check for crawling during rotation. Treat MOVESTAR and WRPSTAR separately during transit. |
| Sun | SUN, SUN_ADD, SUNFLARE, STARDISC | Preserve disk extent and additive falloff. Check for square sprite edges. |
| Planets and satellites | PLANET01, EARTH, EARTH1, EARTH2, EARTH03, JUPITER, JUPITERH, LUNA, EUROPA, GANY, GANYMEDE, NEPTUNE, SATURN, VENUS, MOON01–13 | Check disk fit at the frustum edge and keep the original transparent rim from doubling. |
| Nebulae | BLACKNEB, BLUENEB1–6, GREENEB1, ORNGNEB1–2, PURPNEB1–3, REDNEB1–2, FRONTNEB, NEB_1–7 | Retain the dark gaps between patches. Verify the local hazard independently of backdrop color. |
| Fog and anomalies | FOG1_01–32, named FOG variants below, RIPSTAR, RIPSTAR2 | All 32 numbered fog images share one grayscale palette. Their opacity and range cannot be inferred from that palette. |

## Palette references

These are exact RGB table samples, independent of the proposed lighting above. Read only the trailing 768-byte color table after marker 0C in each named resource. CRC32 identifies the complete table in original order. For the three samples, sort the 256 entries stably by 299R + 587G + 114B and take zero-based ranks 32, 128 and 224. Repeated black entries count. These ranks describe available colors. The frequency of each color on screen depends on the image and lighting. No image indices were decoded. A filename alone cannot bind a palette to a sector.

| Resource | Low / middle / high RGB | Table CRC32 |
| --- | --- | --- |
| `BLACKNEB.PAL` | `#140444 #1c1864 #6840d0` | `0abc182e` |
| `BLUENEB1.PAL` | `#000000 #000000 #5860b4` | `038a9a7f` |
| `BLUENEB2.PAL` | `#000000 #000000 #5c5cbc` | `e2f3dfc4` |
| `BLUENEB3.PAL` | `#000000 #000000 #243860` | `a5468604` |
| `BLUENEB4.PAL` | `#000000 #103054 #6cecf0` | `2afc1366` |
| `BLUENEB5.PAL` | `#000000 #10084c #645054` | `a36f1cec` |
| `BLUENEB6.PAL` | `#000000 #003000 #f04400` | `86544722` |
| `EARTH.PAL` | `#181424 #4c5484 #a4acc0` | `58cde6ef` |
| `EUROPA.PAL` | `#48271b #c57c3c #dda984` | `c7bfc4ab` |
| `FOG1_01–32.PCX` | `#202020 #808080 #e0e0e0` | `a4205de0` |
| `FOGBLUE.PCX` | `#380848 #3828b8 #b48ab3` | `a091d092` |
| `FOGCYAN.PCX` | `#08277e #087888 #62ceb1` | `c5cd7140` |
| `FOGDBLU.PCX` | `#180898 #085090 #f88858` | `9478f31d` |
| `FOGGREEN.PCX` | `#084808 #08889d #88cef1` | `6e3d4a27` |
| `FOGLORNG.PCX` | `#5c0800 #b85737 #ffc891` | `71993600` |
| `FOGLTGRN.PCX` | `#282838 #538d56 #f0d5c9` | `06f4b047` |
| `FOGRED.PCX` | `#780818 #b1514f #e8b884` | `5ea5c944` |
| `FOGTEST.PCX` | `#280868 #6d0891 #4d6ece` | `bf6cf2c6` |
| `FOGVIO.PCX` | `#181838 #5808f8 #7d81f6` | `deae55e9` |
| `FRONTNEB.PAL` | `#000000 #000068 #c80000` | `eed8722e` |
| `GANYMEDE.PAL` | `#100808 #a45c34 #dc946c` | `1a161bb0` |
| `GREENEB1.PAL` | `#001810 #183418 #489070` | `8dac5ec5` |
| `JUPITER.PAL` | `#282010 #c47844 #fccc94` | `af4ad717` |
| `JUPITERH.PAL` | `#342c2c #ac6838 #c8c4a4` | `65e84211` |
| `LUNA.PAL` | `#000000 #6c6c70 #b8b4b8` | `768cd6eb` |
| `MOON01.PAL` | `#1c1c18 #503c34 #807468` | `7f848100` |
| `MOON02.PAL` | `#3c3024 #74584c #9c8064` | `cce78565` |
| `MOON03.PAL` | `#343050 #685074 #98749c` | `16126eb2` |
| `MOON04.PAL` | `#444030 #646450 #8c886c` | `a34bebb7` |
| `MOON05.PAL` | `#000000 #000000 #5c5c5c` | `efef3b70` |
| `MOON06.PAL` | `#303034 #98645c #b8a4a8` | `aca595c1` |
| `MOON07.PAL` | `#3c3c2c #706858 #8c946c` | `10783a17` |
| `MOON08.PAL` | `#24242c #5c4848 #74605c` | `ca7a37c1` |
| `MOON09.PAL` | `#18647c #3498ac #74c8d4` | `0396f4b8` |
| `MOON10.PAL` | `#100c0c #6c5c58 #a48878` | `a670812f` |
| `MOON11.PAL` | `#303024 #848460 #aca078` | `9262ba37` |
| `MOON12.PAL` | `#8c643c #c0a880 #d8c8a8` | `cebe44ac` |
| `MOON13.PAL` | `#2c1c24 #3c4024 #845844` | `9893b9df` |
| `MOVESTAR.PAL` | `#000000 #000000 #808080` | `9fefc5bb` |
| `NEBULA_A.PAL` | `#0c100c #143824 #8d9d9d` | `0a0d4304` |
| `NEB_1.PCX` | `#141e04 #4e442e #c4a03c` | `2812844b` |
| `NEB_2.PCX` | `#010002 #42090f #6e5c8a` | `b0563955` |
| `NEB_3.PCX` | `#160a0e #46100e #fd5914` | `11a163ff` |
| `NEB_4.PCX` | `#000000 #272261 #7172be` | `23aa249b` |
| `NEB_5.PCX` | `#041c24 #113d5c #7474aa` | `cbfebddb` |
| `NEB_6.PCX` | `#140a03 #1b242a #8a7572` | `6a45336a` |
| `NEB_7.PCX` | `#150b01 #3b230a #8c521c` | `d9f2fd25` |
| `NEPTUNE.PAL` | `#20507c #4874b0 #5088e4` | `47854f37` |
| `ORNGNEB1.PAL` | `#000000 #380000 #7c4020` | `b5484451` |
| `ORNGNEB2.PAL` | `#000000 #38200c #d89860` | `39bd9769` |
| `PURPNEB1.PAL` | `#000000 #000000 #382cc4` | `eeed78f8` |
| `PURPNEB2.PAL` | `#000000 #18081c #342c38` | `d3b0da46` |
| `PURPNEB3.PAL` | `#000000 #201420 #5c3850` | `caf0e21d` |
| `REDNEB1.PAL` | `#000000 #000000 #bc8ca8` | `e3951603` |
| `REDNEB2.PAL` | `#000000 #000000 #d81c00` | `ae9fd28f` |
| `RIPSTAR.PAL` | `#0c0108 #3e080a #7b3029` | `5a2e7d93` |
| `RIPSTAR2.PAL` | `#000000 #400c0c #5c74ac` | `a1cd25aa` |
| `SATURN.PAL` | `#48342c #b89c74 #e0b054` | `94b6f434` |
| `SPACE03.PAL` | `#000000 #000000 #20040c` | `b24782b4` |
| `SPACE05.PAL` | `#000000 #0c0420 #1c0c60` | `b780a8c5` |
| `SPACE07.PAL` | `#000000 #04003c #341448` | `155c77af` |
| `SPACE08.PAL` | `#000000 #000000 #000000` | `1db60b08` |
| `SPACE09.PAL` | `#000000 #041814 #244c34` | `e93b4bf9` |
| `SPACE10.PAL` | `#000000 #181008 #7c4020` | `e7b2ae0f` |
| `SPACE11.PAL` | `#000000 #34200c #d89860` | `ae2ff810` |
| `SPACE12.PAL` | `#000000 #0c0c20 #5444d4` | `5868742e` |
| `SPACE13.PAL` | `#000000 #100c1c #441c54` | `a72aa51d` |
| `SPACE14.PAL` | `#000000 #000000 #bc8ca8` | `9154c7ef` |
| `SPACE15.PAL` | `#000000 #20141c #54385c` | `5154475c` |
| `SPACE16.PAL` | `#000000 #1c1830 #8c6064` | `bb8ef6a6` |
| `SPACE17.PAL` | `#000000 #000000 #283864` | `a2cda2d8` |
| `SPACE18.PAL` | `#000000 #000000 #d41c00` | `6a311706` |
| `SPACE19.PAL` | `#000000 #100848 #5448a4` | `55ca0033` |
| `SPACE20.PAL` | `#000000 #103054 #74e8f0` | `763cf957` |
| `STARDISC.PAL` | `#140c04 #642000 #ac9448` | `a3796af7` |
| `STAR_BL2.PAL` | `#000000 #0c1844 #4c88d4` | `def93d12` |
| `STAR_BL3.PAL` | `#000000 #1c3874 #4884d0` | `39a9146d` |
| `STAR_BLU.PAL` | `#000000 #1c3860 #64a8fc` | `4690aa2f` |
| `STAR_CAT.PAL` | `#080404 #281050 #683c3c` | `90d17fd7` |
| `STAR_GRN.PAL` | `#102400 #286c04 #d8d820` | `508f7daa` |
| `STAR_RED.PAL` | `#200400 #a01400 #d8600c` | `3489981a` |
| `STAR_YEL.PAL` | `#000000 #50340c #c8ac58` | `1264f2b6` |
| `SUN.PAL` | `#000000 #000000 #e4b83c` | `e85de581` |
| `SUNFLARE.PAL` | `#100404 #4c4c38 #8888b8` | `7c9371cd` |
| `SUN_ADD.PAL` | `#000000 #000000 #e4b83c` | `e85de581` |
| `VENUS.PAL` | `#243c2c #509878 #c4ece0` | `eebf3e01` |
| `WRPSTAR.PAL` | `#000000 #000000 #f4bcbc` | `5dd1667e` |
