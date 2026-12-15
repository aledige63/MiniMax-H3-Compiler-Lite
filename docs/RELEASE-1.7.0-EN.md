# MiniMax H3 Compiler Lite 1.7.0

15 December 2026 · stable minor release.
MIT — Copyright (c) 2026 aledige

## Changes since 1.6.0

- **Aligned with Stage 0.11.0:** named groups import as one final prop, with explicit environment bindings and plural exporter declarations. Anonymous geometry and copies do not automatically become named scene objects.
- **Groups with moving parts:** validated limitations and persistent warnings. Affected additional-prop dimensions refer to the opening; part motion does not become a human action inferred from geometry.
- **Stage lighting:** optional light metadata is validated and retained with explicit conventions. It does not automatically add lighting instructions to the prompt.
- **Fact map:** source hashes, UTF-8 ranges and description parts are verified. With media and an unchanged camera-inclusive base imported together, whole guide lines may be omitted only when every fact is covered by retained description segments.
- **Approximate descriptions:** only verified segments provide coverage. Uncertain entries and relationships, unmodeled content and unsupported facts remain protected. Stage warnings persist in receipts and reopened guide controls; partial reimport preserves each guide’s warnings.
- Original sources, manual notes, edited-request priority and historical versions remain preserved. No new inference on import and no SQLite migration.

## Use, compatibility and limitations

[Quick guide](GUIDA-1.7.0-EN.md) · [Stage import](IMPORTAZIONE-STAGE-EN.md) · [Updates](AGGIORNAMENTI-EN.md) · [Stage 0.11.0](https://github.com/aledige63/Stage/releases/tag/v0.11.0).

This backward-compatible minor release keeps SQLite schema 8 and update protocol 1. Windows 11 x64 and Mac Apple Silicon require native Python 3.12 with pip; Windows also requires the py launcher. Extract the platform package to a new local folder and run Avvia.cmd or Avvia.command. Initial dependency installation requires Internet. Configure Ollama with installed models or OpenAI with an API key separately; models, weights and keys are not bundled. Linux is excluded.

From 1.5.0 use Settings → Updates or follow the manual procedure with a verified backup. Drafts, media, manual prompts, versions and snapshots remain preserved. Older imports without a recorded map require explicit media-and-base reimport with camera to use the new selection; provenance is never silently reconstructed.

Groups, light and the map are optional package extensions. Missing or unsupported maps keep conservative behavior; invalid optional maps warn without blocking valid media. Invalid asset checksums still reject the package. Incomplete descriptions remain excluded from the new selection even after missing information is supplied. Stage approximate classifications and limitations are never removed or promoted to complete.

Automatic checks: 767 runtime Python tests (766 passed, one Windows-only skip on Mac), 768 distributable tests (767 passed, one skipped), and 204 JavaScript. Schema, dependencies, privacy, manifests and reproducible ZIP builds are verified; import paths were exercised on temporary archives. An external real test confirmed the map was applied to an approximate description, with an encouraging overall result.

Full fresh native Windows/Mac installations were not repeated for this release. H3 timing, framing and camera paths remain approximate: fact coverage does not certify LLM translation or exact geometric reproduction. The new selection does not guarantee a shorter prompt. Photo matching and modelling belong to Stage; no automatic photo calibration in the Compiler, numerical guide-strength adjustment or built-in H3 generation.

SHA256SUMS.txt covers every attachment except itself; VERIFICA.json, SOURCE-MANIFEST.json, PACCHETTI.json and UPDATE-MANIFEST.json record checks and metadata. Data, credentials, models, private history and operational reports are excluded. Earlier releases remain unchanged.
