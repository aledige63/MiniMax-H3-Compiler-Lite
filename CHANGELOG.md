# Changelog

## 1.8.0 — 30 December 2026

- **+ Direction** lets you save a shot in the project and choose a side or three-quarter view. The renderer applies the framing, angle, movement and subject selected in direction blocks directly.
- **+ Shot** inserts a cut at the cursor. Choose its time and framing, then continue writing actions, references and dialogue in the main request.
- **+ Time** marks the start of an action within a shot. For example, insert a marker at 3.5 seconds and write the action immediately after it. The compiler checks order, duration and shot boundaries.
- The detailed description starts with `[Shot 1] From the first frame,` followed by the actual camera direction or the opening content. Later cuts keep their timestamps.
- Reduced repeated camera instructions and voice settings while preserving distinct additional directions.

[Release 1.8.0](docs/RELEASE-1.8.0-EN.md)


## 1.7.0 — 15 December 2026

- **Aligned with Stage 0.11.0:** named groups import as one final prop, with explicit environment bindings and plural exporter declarations. Anonymous geometry and copies do not automatically become named scene objects.
- **Groups with moving parts:** validated limitations and persistent warnings. Affected additional-prop dimensions refer to the opening; part motion does not become a human action inferred from geometry.
- **Stage lighting:** optional light metadata is validated and retained with explicit conventions. It does not automatically add lighting instructions to the prompt.
- **Fact map:** source hashes, UTF-8 ranges and description parts are verified. With media and an unchanged camera-inclusive base imported together, whole guide lines may be omitted only when every fact is covered by retained description segments.
- **Approximate descriptions:** only verified segments provide coverage. Uncertain entries and relationships, unmodeled content and unsupported facts remain protected. Stage warnings persist in receipts and reopened guide controls; partial reimport preserves each guide’s warnings.
- Original sources, manual notes, edited-request priority and historical versions remain preserved. No new inference on import and no SQLite migration.

[Release 1.7.0](docs/RELEASE-1.7.0-EN.md)


## 1.6.0 — 14 December 2026

- **Import from Stage**: verified ZIPs and checksums, media preview, explicit Subject/environment mappings, protected draft application and reimport comparison. Guides start inactive; no automatic analysis or compilation.
- **Stage request**: description-only import or an editable base request alongside media. Cursor insertion and protected replacement of the earlier imported passage. Optional camera instructions, off by default.
- **Guides and environment**: compact descriptions, existing props mapped to an Environment Picture, and an explicit choice to adapt the Stage layout. Edited requests take priority over the old base; human actions are not automatically inferred from geometry alone.
- **Timeline**: when a complete camera-inclusive imported base remains unchanged and its provenance is verified, recognized timed clauses already in the request are not repeated in the guide. Different details, unknown instructions and manual notes remain preserved.
- **Direction and compilation**: tighter narrative segments, camera prose from explicit selections only, consistent guide tokens, persistent error diagnostics and an explicit Video usage choice.
- **Management**: protected permanent library-trash deletion, controlled UI restart, LAN fixes and optional backup rotation retaining a checkpoint and three verified copies.

[Release 1.6.0](docs/RELEASE-1.6.0-EN.md)


## 1.5.0 — 2 December 2026, prepared and unpublished

- Assisted updates in Settings: verification, backup, copied-data trial, restart and recovery; dedicated Mac and Windows packages.


- + Direction popup with blue cursor blocks, absolute/relative timing and
  same-call translated notes; missing notes are reported.
- Shot setup, Lens and rendering, Focus tabs with conditional controls, depth
  of field, independent targets and non-repeating focus transitions.
- Enrich request with four levels, more developed High and integrated creative
  Maximum; protected originals, editable additions, Apply/Discard. Fixed false
  rejection of body mentions; potential conflicts and doubts are reported.
- More output space for long text requests and distinct limit diagnostics.
  Dialogue performance directions and gesture precision preserved.
- Library reuse handles unsaved slot changes.
- Required unique Picture/Subject names, including renames; historical
  duplicates remain intact.
- Clothing sheets analyze the complete original as one item with Use/Discard.
- Updated IT/EN guides, upgrade instructions and Windows acceptance checklist.

531 Python tests executed (530 passed, one skip on Mac), 146 JavaScript passed.
Fresh native Windows ZIP acceptance and external H3 results still need testing.
No SQLite migration; prompts, snapshots, versions and media preserved.

## 1.1.1 — 2026-11-28

- Guide prompts: raised the Compiler limit from 2,500 to 10,000 characters for
  direct Stage output, with a live counter and validation naming the field and
  limit. No truncation or automatic changes to stored text. Active guides
  totalling over 2,500 characters request 16,384 Ollama context tokens instead
  of 8,192, with the response budget unchanged.
- Fixed false rejections of environment/background additions with motion guides.
  Summaries may faithfully recap the opening; the structural duplicate-opening
  check only targets direct action statements about mapped Subjects.
- Preserved requested text or Picture/Subject environments, verbatim guides,
  stored prompts and the single-call path without automatic rewriting or retries.

## 1.1.0 — 2026-11-26

- Added object-sheet analysis for multiple views of the same object.
- Added explicit appearance/motion bindings and in-place proxy replacement for Video guides.
- Made declared guide openings authoritative; recognized duplicate openings are rejected.
- Documented use of **Stage output from version 0.9.0 onward**: MP4 plus the
  `_compiler.txt` export, with manual mappings and paste into the guide field.
  No automatic MP4/TXT/JSON importer is included.
- Clarified Ollama/OpenAI prerequisites in English and Italian launch guides.
- Preserved saved prompts, manual versions, snapshots, media and earlier releases.

See [release notes](docs/RELEASE-1.1.0-EN.md), [Stage usage](docs/STAGE-EN.md)
and [Italian changelog](CHANGELOG-IT.md).

## 1.0.0 — 2026-11-22

First numbered stable release: persistent Discard, unified character-sheet
descriptions, one Analyze action and shared descriptions in compatible scene drafts.
