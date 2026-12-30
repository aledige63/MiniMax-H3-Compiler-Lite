# Direction in the request — 1.5.0

The + Direction popup inserts blue blocks at the cursor with three tabs:
Shot setup, Lens and rendering, Focus. [Optics and focus](OTTICA-FUOCO-EN.md). Atmosphere remains deferred.

## Camera wording — local change, 10 December 2026

New compilations combine framing, angle and movement into natural prose built
by the program using only the explicit popup choices. For example:
`The camera holds a static, eye-level medium shot.` With movement:
`In a low-angle close-up of <Subject 1>, the camera pushes in with small amplitude
at slow speed.` Amplitude, speed and target appear only when selected. The
American shot explicitly retains knees-up framing; Dutch angle and roll remain
distinct choices.

Shot presets use the same wording while keeping their cuts and times. Direction
blocks continue the current Shot. Absolute/relative timing, duration, notes
translated in the single model call, optics, focus and their resets are unchanged.
There is no implicit static camera, framing or target and no free model rewrite.

Drafts, popup settings and input hashes do not change. Previously saved compiled
versions and manual text retain their original wording; only a new compilation
uses the new phrasing. Tests use synthetic examples and temporary archives,
without compiling real cuts or generating H3 videos. More fluent wording alone
does not guarantee improved video adherence.


## Workflow

Place the caret in the request and press **+ Direction**, next to **+ Shot**.
Choose framing, angle, movement, Subject and optional notes in the dialog.
Amplitude and speed appear only for a moving camera. The text excerpt shows
the insertion point. Changing menus or cancelling does not modify the draft.
Insert creates a blue block. Click the block to reopen its choices; Apply
changes keeps its position and Remove deletes only the block.

The editor supports copy/cut/paste with block settings and undo/redo. Copies
receive new local IDs. A plain-text marker pasted from another application
without its settings remains unresolved and prevents compilation. Missing
settings are never inferred from a block label.
Clipboard transfer does not equate Subject numbers between different scenes,
or Picture/Video/Audio slots between cuts. Such blocks must be inserted again
with explicit references from the destination context.

Direction blocks continue the current shot. **+ Shot** still creates cuts at
explicit absolute times. Framing and angle persist until changed. A new
movement replaces the previous one; its start, duration and end come from
the request. No automatic zooms, stops or additional shots are invented.

Existing drafts with general direction retain their controls and phases.
When applicable, the dialog explicitly warns that Insert will replace general
direction with a block at the caret; Cancel preserves it. Saved shot setups
can supply dialog choices, copied into the cut's block. Existing versions,
snapshots and drafts are not automatically converted.

## Contract

`CompileInput.camera_blocks` holds local cN IDs and `CameraDirection` values
using `as_requested` without dialogue bindings. Request markers `[[regia:cN]]`
are displayed as interactive blocks. Empty defaults are omitted to preserve
historical hashes. No SQLite migration. New version snapshots retain the
exact request and settings.

For requests with blocks, the program splits source text at direction blocks
and existing Shot boundaries. One model call receives ordered `request_segments`.
The local fix of 4 December 2026 (not yet published) returns `narrative_parts`
as a required field for each source span (`r1`, `r2`, …), each containing its own
action/event array. Nonempty source spans require content. The program inserts
`segment_id` boundaries in source order; missing text is never filled or moved.
Historical flat plans remain readable. Requests without blocks keep their flat format.
Adjacent Shot/direction boundaries share the same segment's ordered `events`;
all source instructions are retained without artificial empty source spans.
The renderer checks
segment identity, count and order, and rejects nonempty source spans without
output. Standard camera choices and Shot boundaries are inserted from source
data by the program. Notes use a separate `camera_notes_en` map in the same
call: every direction block with notes (cN), general direction (main), and
Shot cue with preset notes (sN) requires its own translation. The renderer
inserts it next to the matching camera event. Action prose must not repeat it;
notes-only blocks need no invented action. Missing/empty translations, extra
notes or invalid markers/references produce explicit errors and block the
proposal. No retries or additional inference. Historical plans without the
field remain readable; new compilations with notes require all translations.
Stored versions are never rewritten. These checks verify presence and structure, not a semantic certification
of translated prose. Camera instructions written only as prose still depend
on model interpretation.

Missing/duplicate IDs, removed/excluded Subjects, unavailable references in
notes and movement conflicting with a camera Video guide are explicit errors.
Scene renumbering updates draft block Subjects and notes, preserving historical
versions and snapshots. Editing is locked for closed scenes and navigation.
Late dialog responses cannot modify another cut or an independently changed
request. Saving and editor interactions do not invoke models.
