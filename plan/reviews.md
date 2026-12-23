# Reviewing one asset at a time

A model is ready when the artist accepts how it looks and it passes the relevant flight tests. Keep the source editable and the last approved revision available. Iterate as many times as the design needs. The plan estimates time for revisions, without setting a cap.

Open the [GitHub review for the selected design](issues.md#design-reviews) to discuss revisions. Record each acceptance in the local register with its issue number and reviewed revision.

## Find the work

Run from the repository root. No game or Blender installation is needed for these commands.

```powershell
python -m tachyon status
python -m tachyon find E06
python -m tachyon find Mako
python -m tachyon find HYPER_GATE
```

An epic ID filters by owner. Other terms are case-insensitive literal searches across the four CSVs. Ownership is provisional. Move an item to the right epic as its use becomes clear. Keep the original identifier so future scans can still match the record.

| Register | What one row represents | How to update it |
| --- | --- | --- |
| [Fleet](fleet.csv) | One playable ship. The Orion and Mako are first in story order. | Track exterior, cockpit and flight separately. Record the reviewed revision and a reference to its decision. |
| [Objects](objects.csv) | One distinct type label in the base sector tables. | Keep the file counts and example sector IDs. Confirm the visible instance, then assign a project asset ID or explain its disposition. |
| [Resources](resources.csv) | One observed base filename or known external media container. | Keep name and location. Classify its role, identify its owner and link evidence for reuse or exclusion. |
| [Coverage](coverage.csv) | One family of tests. | Expand a family in a linked run sheet for each route, branch, variant or device. Pass the row only when all required children pass. |

Use a UTF-8 CSV editor that preserves quoting and identifiers. The first column is the key. If a cell contains a comma, quote it. Use `base` for an archive entry, `both` for the same name in the archive and loose on disk, and `loose` for an external container. File counts measure presence once per base SPX file. `bw_dm_files` counts filenames starting with BW or DM as a multiplayer hint. The example column holds a short sample without the extension.

A resource may serve many objects. One visible object may also need several models, a cockpit, a portrait, a HUD and an effect. Use the same stable project ID in related rows, for instance `ship.orion.exterior`. Give an assembly its own record listing the pieces, variants, settings and shared parts. Do not total the four registers to estimate the number of designs.

## State changes

- Fleet fields use `pending`, `research`, `building`, `review`, `approved` or `blocked`. Approval of any one field needs a revision and evidence. Keep the other fields open until they pass independently.
- Objects and resources start at `candidate`. Use `mapped` for a verified relationship and `review` for an active revision. Both need an asset ID. Use `blocked` for an unresolved issue.
- Terminal outcomes are `approved` for new art, `shared` for reuse of an approved asset, `preserved` for intentionally unchanged data such as a job definition, and `unused` for confirmed unused content. Each needs evidence. Approved and shared rows also need an asset ID. Missing observations remain open.
- Coverage uses `pending`, `passed`, `failed` or `blocked`. Every result other than pending needs evidence. A failed test needs reproduction steps, the affected revision and a retest.
- Use the `evidence` cell for a repository-relative review or run record with a stable heading or ID. The tool checks required fields. A reviewer still needs to inspect the underlying evidence.

## Make a revision

1. Choose one row and identify its epic and story checkpoint. Start with the [opening Orion](orion.md). Establish scale, orientation, required clearances, screen coverage and attachment behavior from permitted references. List uncertainties before modeling.
2. Sketch broad forms. Review an untextured blockout first at gameplay distance, then in a close view. Check recognition, openings and lines of sight. Save a numbered revision. Avoid spending days on surface detail before the proportions work.
3. Add the components, UVs, materials, lights and distance variants. Record the source of each original or licensed component. Keep collision, hardpoints and other game data under the original game's control.
4. Compare the revision in the intended lighting, camera and motion. Have the artist choose accept or revise. Record what changed and why. Changing one component reopens the affected views and tests.
5. Log actual hours, capture IDs and decisions in the record. Update only the fields that passed, then run `python -m tachyon status` and `python -m unittest discover`. Revisit estimates after the Orion, the Mako and the first gate.

## Review record template

Create a short Markdown record for each design. Use separate rows for visual and in-game decisions. Never put original game media, raw captures, save data or private paths in the record.

| Revision | Scope and checkpoint | Change and evidence ID | Artist decision | Flight result | Hours |
| --- | --- | --- | --- | --- | ---: |
| Pending | Choose an asset ID and view | Describe the change and tested build | Pending | Pending | — |

Include author, source and use permissions, editor version, source revision, target export, dependent parts, material and geometry budgets, visible variants, unresolved questions and the next revision goal. Track active time separately from unattended renders. Mark rework explicitly so it can be estimated from experience.
