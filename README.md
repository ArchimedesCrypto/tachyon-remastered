<img src="assets/icon.svg" width="64" height="64" alt="">

# Tachyon: The Fringe — 4K Remastered

**Strap back into the Orion.** Watch Alpha Starbase fill your canopy, punch through a hypergate and pick up Jake Logan’s story right where you left it.

This complete, reversible visual remaster runs on your Steam copy of *Tachyon: The Fringe*. The original game still handles **100% of the gameplay**. Flight physics, missions, saves, music, sound effects and Bruce Campbell’s voice acting stay untouched.

**[Join our development Discord](https://discord.gg/ZZjtRbU9t)** for dev updates, playtesting, multiplayer coordination and contributing.

## A closer look at the Fringe

### Side-by-side visual upgrades

| Early 4K Study → Current 4K Remaster | Starbase Hangars & Sol Lateral Taxiway |
| :---: | :---: |
| ![Fleet upgrade comparison](docs/images/fleet-upgrade-comparison.png) | ![Sol Starbase lateral taxiway before and after](docs/images/sol-taxiway-before-after.png)<br><br>![Sol and Alpha hangar shader upgrades](docs/images/hangar-materials-before-after.png)<br><br>![New Tier-1 capital and NPC vessels](docs/images/tier1-npc-capital-fleet.png) |

### 4K cockpit & hero studies

| Orion · Kite 07 | Alpha Starbase |
| :---: | :---: |
| ![Orion exterior study](assets/studies/kite/r01/review.png) | ![Alpha Starbase exterior study](assets/studies/alpha_starbase/r01/review.png) |
| **Malkar · Sistine Chapel** | **Inside the Orion (16:9 Widescreen)** |
| ![Malkar Sistine Chapel study](assets/studies/malkar_sistine_chapel/r01/review.png) | ![Forward view from the widescreen Orion cockpit](assets/studies/cabin/r01/wide/forward.png) |

> All public showcase images are clean-room 4K studio renders and shader readbacks generated strictly from project sources. Press **`Ctrl+Q`** in-game to toggle between 4K Remastered and original 1999 Glide instantaneously, or **`Ctrl+W`** to switch between **16:9 Widescreen** and **4:3 Classic**.

## What’s upgraded?

- **146 rebuilt 3D models**. Fly all 11 ships, approach six major starbases with carved launch bays, runways and arrival taxiways, and spot Ganymede Station, Mira Vista Shipyard, Mineral Mining Vessels (Burkhart 4192), the Malkar Sistine Barge, Independent Piranhas, Hajod Barracudas, explosion debris, asteroid fields, drifting wreckage, deployed mines, capital fleets, specialty casinos, TCG Hypergates and the Mega-Gate. Look up inside the Sistine Chapel for a full 4K ceiling fresco.
- **11 cockpits and nine starbase rooms** in crisp original 4:3 or 16:9 widescreen (live **`Ctrl+W`** toggle).
- **100% of the catalogued 2D art** — 172 Job Board briefings, 117 TNS News plates, 171 equipment and HUD icons including 35 cargo icons, 125 comm portraits with faction-accurate helmet logos, 64 encyclopedia pages, 26 animated widgets and 16 shipyard views.
- **New skies and combat effects** — 4K procedural nebulae and planets (with brightness-invariant format-5 palette matching) are on by default. Live effects bring lasers, plasma, shields, explosions, shockwaves and both hypergate jump tunnels (`WRPTUBE` & `WRPTUBE2`) to life. All 11 flyable ships feature live volumetric player & NPC exhaust, with 39 plumes across the fleet.
- **Optional 4K, 60 fps opening** restored locally from your own `tachyon.bik`. Skip instantly with **Esc**, **Space** or a **click**.
- **From 1080p to ultrawide** — the game renders at 4K detail and scales to fit 3840×2160, 2560×1440, 1920×1080, ultrawide and Windows DPI-scaled displays. Some views keep the original framing or artwork when a replacement can’t be matched.

## Install and play in three steps

You’ll need a legal **Windows Steam copy (build 19321)**, a modern OpenGL graphics card, Python 3.12 and this project’s files.

1. **Get ready.** Close the game. Open PowerShell in the project folder. Have your prepared remaster folder handy. It contains `Glide2x.dll` and the art packs. If you downloaded the source alone, [build the package first](README_DEV.md#build-the-steam-package).
2. **Install and verify.** Paste these commands and enter the full remaster folder path when prompted. The first line finds your Steam game automatically.

   ```powershell
   $game = python -c "from tachyon.inventory import locate; print(locate())"
   $package = Read-Host "Remaster folder"
   python -m tools.release.installer --game-dir "$game" --source "$package" install
   python -m tools.release.installer --game-dir "$game" verify
   ```

3. **Just click Play in Steam.** Select **3dfx Glide** in the game’s video setup so `Tachyon.cfg` uses that mode. Once you see `Steam 19321 verified`, you’re ready to fly.

## Plug-and-Play P2P Multiplayer & Community NovaWorld Browser

Ready for **Base Wars** or an **Arena Match**? Install a package with the optional multiplayer DLLs, then run `python -m tools.multiplayer` before launching Tachyon. Use the same community server address as your friends.

- **Host** a room, share the code and create the matching game under **Multiplayer → TCPIP**.
- **Join** with a code, or start the **NovaWorld browser** in **Setup / Diagnostics** and pick a public room in-game. Open **TCPIP → Join → Sessions Found** to fly.

Keep the companion open. It tries a direct connection first and uses the server’s relay if needed. See the [multiplayer guide](docs/multiplayer-guide.md) for setup, LAN play and running your own server.

## Make it yours

Close the game before changing settings. For the first three options, set the Windows user environment variable shown to `0`, then fully exit and restart Steam. Remove the variable to reset it.

| Option | What changes |
| --- | --- |
| `TACHYON_SKY=0` | Bring back the original nebulae and fog. |
| `TACHYON_VFX=0` | Turn off automatic gate and combat effects and the nine extra ships’ exhaust effects. |
| `TACHYON_INTRO=0` | Use the original player for the opening movie. |
| `LabWidescreen.enabled` | Opt into 16:9 where supported. The full Steam package includes this flag. [Choose 4:3 before installing](README_DEV.md#customize-a-private-package). |
| `python -m tools.release.installer --game-dir "$game" disable` | Go back to stock without removing the packs. |
| `python -m tools.release.installer --game-dir "$game" enable` | Turn the remaster back on. |

### 100% reversible uninstall

Quit the game and run this in the same PowerShell window. If you opened a new one, repeat the `$game` line first. The installer restores the original files it managed **byte for byte** and leaves your pilots and saves alone.

```powershell
python -m tools.release.installer --game-dir "$game" uninstall
```

**Clean-room fan project.** You must own *Tachyon: The Fringe*. This repository includes no retail binaries, models, textures or audio. Keep your restored movie private.

## Want to build, mod or contribute?

**[Join the development Discord](https://discord.gg/ZZjtRbU9t)** · **[Read the developer and AI agent guide](README_DEV.md)** · [Roadmap — 18 epics and 75 tasks](plan/epics.md)
