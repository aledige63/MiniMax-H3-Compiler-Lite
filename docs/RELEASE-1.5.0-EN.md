# MiniMax H3 Compiler Lite 1.5.0

3 December 2026 · stable release.
MIT — Copyright (c) 2026 aledige.

## Changes since 1.1.1

- **Direction at the cursor**: + Direction popup and clickable blue blocks in
  the request. Blocks continue the Shot; + Shot introduces cuts. Explicit
  absolute/relative times include simple written IT/EN numbers. Notes are
  translated in the same call and inserted by the program; omissions are errors.
- **Three popup tabs**: Shot setup, Lens and rendering, Focus. Conditional controls for
  wide/normal/tele, optical character and rendering, optional focal length and
  aperture, depth of field, independent targets and focus transitions. A focus
  change ends on its destination without restarting on later camera movements.
- **Enrich request**: four levels, Generate proposal and original comparison.
  High develops a brief progression; Maximum offers a more extensive creative
  concept informed by image descriptions. Original text/blocks stay protected;
  additions are editable, Apply is local, Discard preserves the request. Fixed
  false rejection of body mentions; potential conflicts and doubts are reported.
- **Compilation**: requests 16,384 Ollama context tokens even without long
  guides; output maximum remains 1,200. Distinct space-exhaustion diagnostics.
  Performance directions are inserted beside dialogue; gestures/contact points
  receive more precise instructions without automatic text rewriting.
- **Library**: reuse handles unsaved slot changes while preserving local fields.
  Mandatory unique names per project and reference type, including renames,
  trash and concurrent access; historical duplicates remain intact.
- **Clothing sheets**: one item description from the entire original, preview,
  Use/Discard and dedicated cache. Use Outfit or Shoes; Appearance requires an
  explicit compatible category. Object does not enable this analysis mode.

## Workflow and upgrading

[1.5.0 quick guide](GUIDA-1.5.0-EN.md) ·
[Direction](REGIA-NELLA-RICHIESTA-EN.md) · [Optics and focus](OTTICA-FUOCO-EN.md) ·
[Enhance](ARRICCHISCI-RICHIESTA-EN.md) · [Clothing](OUTFIT-SHEET-EN.md).

Windows 11 x64 and Python 3.12 x64 with pip/py launcher. Extract into a new local
folder and run Avvia.cmd. First launch needs Internet for dependencies. Before
upgrading, save edits, wait for an empty queue, stop the server and create a
verified backup. Test a restored copy following WINDOWS-CHECK-EN.txt. Preserve
the original data path or --data-dir. Mac Apple Silicon has a dedicated package with native Python 3.12. Linux is outside supported targets.

AI features require local/remote Ollama with installed models or OpenAI with an
API key; configure text and vision. OpenAI charges are separate. Python, models
and keys are not included or automatically downloaded. Stage 0.9.0 onward remains
usable manually with MP4 and _compiler.txt.

## Checks and limitations

Runtime: 557 Python tests executed (556 passed, one Windows-only skip on Mac),
146 JavaScript tests passed; schema and dependencies verified. Earlier temporary
archive tests cover popup/editor interactions, apply/discard, mobile/English,
text compilation and analysis. Package/source checks are recorded in VERIFICA.json
with SHA256SUMS.txt checksums.
Distributable sources passed 558 Python tests (557 passed, one skipped)
and 146 JavaScript tests, including the standalone packaging check.
Fresh complete Windows/Mac installations of 1.5.0 still
require acceptance testing.

Optical settings are visual descriptions, not physical simulation. H3 video
results require external workflow testing. Enhancement and analysis may omit
details or propose inaccurate text: review previews. Pose review uses the same
generating model, not an independent semantic check. Dedicated atmosphere,
automatic Stage import and H3 execution are not included.

No SQLite migration: schema 8. Saved versions, manual prompts, snapshots, files
and persistent identities stay intact. New rules affect fresh operations.
Older tags/ZIPs are preserved; private history is excluded from distributable
sources. Release 1.5.0 is published on GitHub; earlier packages remain preserved.

## Updates from the interface

1.5.0 adds **Settings → Updates**. Explicit checks, release notes, verified
download, automatic backup and a copied-data startup test before restarting.
Keep using the same Avvia in the original folder. Available in Windows and
Mac Apple Silicon packages launched with Avvia/start.py; development checkouts
are not replaced. [Short procedure and recovery](AGGIORNAMENTI-EN.md).
Future releases must include UPDATE-MANIFEST.json, also attached to release 1.5.0.
