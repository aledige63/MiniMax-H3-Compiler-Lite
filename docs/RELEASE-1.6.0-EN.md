# MiniMax H3 Compiler Lite 1.6.0

14 December 2026 · stable release.
MIT — Copyright (c) 2026 aledige

## Changes since 1.5.0

- **Import from Stage**: verified ZIPs and checksums, media preview, explicit Subject/environment mappings, protected draft application and reimport comparison. Guides start inactive; no automatic analysis or compilation.
- **Stage request**: description-only import or an editable base request alongside media. Cursor insertion and protected replacement of the earlier imported passage. Optional camera instructions, off by default.
- **Guides and environment**: compact descriptions, existing props mapped to an Environment Picture, and an explicit choice to adapt the Stage layout. Edited requests take priority over the old base; human actions are not automatically inferred from geometry alone.
- **Timeline**: when a complete camera-inclusive imported base remains unchanged and its provenance is verified, recognized timed clauses already in the request are not repeated in the guide. Different details, unknown instructions and manual notes remain preserved.
- **Direction and compilation**: tighter narrative segments, camera prose from explicit selections only, consistent guide tokens, persistent error diagnostics and an explicit Video usage choice.
- **Management**: protected permanent library-trash deletion, controlled UI restart, LAN fixes and optional backup rotation retaining a checkpoint and three verified copies.

## Use, compatibility and limitations

[Quick guide](GUIDA-1.6.0-EN.md) · [Stage import](IMPORTAZIONE-STAGE-EN.md) · [Updates](AGGIORNAMENTI-EN.md).

Windows 11 x64 and Mac Apple Silicon require native Python 3.12 with pip; Windows also requires the py launcher. Extract the platform ZIP to a new local folder and run Avvia.cmd or Avvia.command. Internet is required for initial dependencies. Configure Ollama with installed models or OpenAI with an API key separately; models, weights and keys are not included. Linux is excluded.

From 1.5.0 use Settings → Updates or follow the manual procedure with a verified backup. No SQLite migration: schema 8. Drafts, versions, manual prompts, snapshots and persistent identities remain preserved; new rules apply to new operations.

Validation: 728 runtime Python tests (727 passed, one Windows-only skip on Mac), 729 distributable tests (728 passed, one skipped), and 193 JavaScript tests in both; schema, dependencies, privacy, manifests and checksums verified. Both platform ZIPs rebuild byte-for-byte from the source ZIP.

Full fresh native Windows/Mac installations of 1.6.0 have not been repeated. External guide tests were encouraging, but timing, camera paths and framing remain approximate; exact scene reconstruction is not guaranteed. Guides do not replace explicit action instructions. No automatic photo/Stage calibration, no external workflow guide-strength control and no built-in H3 generation. ComfyUI Bridge and further Shot/timing UI remain deferred.

SHA256SUMS.txt covers all attachments except itself; VERIFICA.json, SOURCE-MANIFEST.json, PACCHETTI.json and UPDATE-MANIFEST.json record validation, sources and updater metadata. Private history, data, credentials and operational reports are excluded. Earlier releases remain unchanged.
