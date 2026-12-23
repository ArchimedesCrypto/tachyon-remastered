# Research and prior work

Reviewed 2026-12-23 UTC. This is an index of useful evidence and open questions for a removable visual add-on. Public sources are linked to their authors. No third-party source tree, utility, model, dialogue, music or game data is bundled here.

**Conclusion.** The strongest head start is the NovaHQ format research. It lets us estimate scope and plan an art workflow. The biggest unknown is access to a stable object and camera transform in the running game. None of the projects reviewed establishes that capability on our installation. The next experiment is [the live Orion test](flight-test.md).

## What to trust

1. For the tested copy, use [repeatable local measurements](baseline.md) for counts and version differences. Treat appearance, animation, selection and override order as open until checked in play.
2. For the player sequence, use the project owner's correction. Jake starts in the Orion in Sol. The Mako is the second checkpoint, after he is framed and exiled. [Spockjr's walkthrough](https://gamefaqs.gamespot.com/pc/250555-tachyon-the-fringe/faqs/33090) helps cross-check the post-exile Mako and the playable roster. The installed manual `TACHMAN.PDF` identifies the two faction fleets on printed pages 18–19 and 24–25 and describes flight controls on pages 40–45.
3. Use community reverse-engineering notes as hypotheses. Record the exact version and compare against multiple inputs. A label in a sector table can refer to another craft. An unused object can still ship on disk.
4. Use compatibility reports to select tests. Results from another edition, wrapper or GPU need to be repeated. A display mode alone cannot establish model replacement.

## NovaHQ references

The [NovaResearch snapshot](https://github.com/Novahq-net/NovaResearch/tree/6413caa5def19c0885e38f77d28454348ab54e69) pins the field descriptions used for E01. Our [metadata reader](../tachyon/archive.py) is independent. It does not require their software.

| Source | Value to the project | Limit or action |
| --- | --- | --- |
| [PFF directory format](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/PFF%20File%20Format.md) | Container layout, identifiers and deleted slots | The measured archive has 36-byte entries. Read the actual stride even if a title table suggests 32. |
| [PAK packages](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/PAK%20File%20Format.md) | Levels of detail, texture records, flags and part relationships | The notes discuss 2001 and 2003 layouts. Keep ten `0x2002` files separate until understood. |
| [3DO records](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/3DO%20File%20Format.md) | Embedded model header counts | Cross-check the Orion measurements. Attachment roles and coordinate conventions still require observation. |
| [OCF assemblies](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/OCF%20File%20Format.md) | Explains why one object can refer to many components | Prioritize station and gate assembly, moving parts and damage states in E10. |
| [SPX mission format](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/SPX%20File%20Format/SPX%20File%20Format.md) | Sector type tables and references | Useful for coverage, without attributing a label to the player or assuming a reference is visible. |
| [SPX mission index](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/SPX%20File%20Format/SPX%20Mission%20Index.md) | Links job and multiplayer records to possible sectors | Cross-check below. It is a partial guide to this build. |
| [Nova3di](https://github.com/Novahq-net/Nova3di/tree/a3a46e454c5c5fbd0ac10546b4ebe6b5555a51a8) | Prior work on model families, composite objects, transparency and viewer conversion | Read as an interoperability reference. Its OBJ viewer workflow can change texture treatment and does not establish a lossless runtime round trip. |
| [NovaPff](https://github.com/Novahq-net/NovaPff/tree/7fc0aad7752cba033f0b7d898d23fb3f2a6ab0a9) and [NHQTools](https://github.com/Novahq-net/NHQTools) | Archive editor and related libraries | The current inventory can run without an editor, external binaries or archive writes. |

The three pinned repositories had no clear top-level reuse license in the metadata and root listings checked. Keep them as references. Verify applicable terms and obtain any required permission before incorporating third-party code or content. A tool's license and the game's terms are separate questions.

## Cross-check of campaign coverage

Compared case-insensitive filename identifiers on the [index page](https://github.com/Novahq-net/NovaResearch/blob/6413caa5def19c0885e38f77d28454348ab54e69/Shared/SPX%20File%20Format/SPX%20Mission%20Index.md) with the [resource register](../plan/resources.csv). This comparison covers the index page itself, excluding linked subpages. Recheck after changing the source revision or reference build.

- All 85 indexed JOB names occur among the 93 in this archive. The eight additional local names are `EARTH01.JOB`, `EARTH02.JOB`, `EARTH04.JOB`, `EARTH05.JOB`, `EARTH06.JOB`, `FRONTI10.JOB`, `FRONTI11.JOB` and `FRONTI12.JOB`. Check the Sol opening and training paths directly.
- Of the indexed rows, 16 describe regional passes and six refer to news. These 22 have no root sector in the index. The remaining 63 rows cannot be assumed to be 63 distinct playable missions.
- All 14 MPC names matched. Of 190 distinct SPX names on the page, 186 match the 302 base entries. The four absent names are `QB01_01.SPX`, `BORA00.SPX`, `DISP05.SPX` and `FRON00.SPX`. The 116 base files outside this page's list need further checking. None of these gaps proves a broken mission.
- Use E16 to connect each observed route, branch, variant, outcome and dialogue cue to a local test run. Keep unreachable, news, travel and unused entries distinct. The resource register already tracks each JOB, SPX and MPC once.

## Earlier projects and community leads

| Lead | What to carry forward |
| --- | --- |
| [FringeSpace](https://www.moddb.com/mods/fringespace), [2007 project account](https://razorskiss.net/2007/02/where-the-heck-have-i-been/) and [Hard Light project forum](https://www.hard-light.net/forums/index.php?board=195.0) | Earlier conversion work, art production and multiplayer experience. Its FreeSpace and later engine work had a different integration goal. No assumption of compatible assets or permissions. |
| [Conversion discussion](https://www.hard-light.net/forums/index.php?topic=42168.0), [follow-up](https://www.hard-light.net/forums/index.php?topic=42168.20) and [Steam modding discussion](https://steamcommunity.com/app/32760/discussions/0/1736588252403023452/) | First-hand accounts of repeated art work, historical tooling and difficulty carrying HUD and weapon behavior between engines. Prove two ships and one gate before starting the fleet. |
| [Research Monger](https://blog.researchmonger.com/?m=0) and [Game Extractor PFF3 notes](https://www.watto.org/specs.html?specs=Archive_PFF_PFF3) | Independent historical background on archive layout and version differences. Use the actual headers for this build. |
| [DevilsClaw utilities](https://www.devilsclaws.net/download/category-novalogic) and [Game Extractor](https://www.watto.org/extract) | Historical format support leads, including separate containers. Verify versions and provenance before considering third-party tools. Nothing installed. |
| [Freelancer ship pack](https://www.moddb.com/games/freelancer/addons/tachyon-the-fringe-ship-pack-no-1) and [localization project](https://www.nexusmods.com/tachyonthefringe/mods/1?tab=description) | Leads for presentation and text coverage. No third-party artwork, fonts or conversions adopted. |

## Display and renderer evidence

| Source | What it changes in the plan |
| --- | --- |
| [PCGamingWiki](https://www.pcgamingwiki.com/wiki/Tachyon%3A_The_Fringe) and [nGlide compatibility](https://www.zeus-software.com/downloads/nglide/compatibility) | 4K output is reported through Glide translation. Verify actual internal dimensions, nebula blending and aspect ratio on the Steam edition before drawing conclusions. |
| [Widescreen Gaming Forum](https://www.wsgf.org/dr/tachyon-fringe/en) | Reported HUD, off-screen menus and mouse aiming problems make these first-order acceptance tests. Test both default framing and 16:9. |
| [PC Gamer compatibility history](https://www.pcgamer.com/how-to-run-tachyon-the-fringe-on-windows-78/) and [a GOG setup report](https://www.tales-from-darkenedroom.com/post/tachyon-on-the-fringe-and-in-the-re-shade) | Old Windows and GOG wrapper results depend on configuration. Record edition, driver, path and settings independently. |
| [D7VK 1.1](https://github.com/WinterSnowfall/d7vk/releases/tag/v1.1) and [1.2](https://github.com/WinterSnowfall/d7vk/releases/tag/v1.2) | Tachyon appears in early Direct3D 6 compatibility work. This is useful renderer evidence from another environment. It establishes no object-level interface on Windows. |
| [NVIDIA RTX Remix compatibility](https://docs.omniverse.nvidia.com/kit/docs/rtx_remix/1.6.0/docs/introduction/intro-compatibility.html) and [ModDB game listing](https://www.moddb.com/games/tachyon-the-fringe) | Treat Remix as unverified for this build. Investigate coordinate space, fixed-function usage and supported interfaces before spending time on setup. |
| [Direct3D vertex formats](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dfvf) | A drawing interface may receive pretransformed vertices. If camera and object information are unavailable there, the E02 decision changes. |
| [Windows memory limits](https://learn.microsoft.com/en-us/windows/win32/memory/memory-limits-for-windows-releases), [Direct3D 11 device creation](https://learn.microsoft.com/en-us/windows/win32/api/d3d11/nf-d3d11-d3d11createdevice) and [WARP](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/directx-warp) | Basis for the small 32-bit hardware and software test. Measure actual memory behavior before committing to a full renderer. |

## Authoring and distribution

- [Blender 3.3 glTF export](https://docs.blender.org/manual/en/3.3/addons/import_export/scene_gltf2.html), the [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) and [Khronos validator](https://github.com/KhronosGroup/glTF-Validator) provide a starting point for GLB interchange. E01 validates only our original fixture. E04 needs a complete export contract for artist-made models. Another editor can join once it passes the same tests.
- The [Steam listing](https://store.steampowered.com/app/32760/Tachyon_The_Fringe/) identifies the title and edition. [Depot 32761](https://steamdb.info/depot/32761/) is an external file-list comparison. Use local hashes for test identity. A manifest ID by itself does not verify all local files.
- [THQ Nordic's NovaLogic acquisition announcement](https://thqnordic.com/news/thq-nordic-acquires-all-of-novalogic-s-franchises) and [publisher terms](https://eula.thqnordic.com/) are starting points for E18. Confirm the applicable edition, terms, rights holder and intended use before distribution. No release permission is assumed and no outreach has been sent.

## Still unresolved

The active renderer, effective loose-file priority, opening cockpit association, Mako hull identifier, usable visual interface, actual cinematic inventory, timing of embedded audio and multiplayer coverage all need direct evidence. The [epics](../plan/epics.md) keep those questions open. Revisit community links when a decision depends on current versions.
