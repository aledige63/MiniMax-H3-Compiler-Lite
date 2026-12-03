# Direction in the request — 1.5.0

The + Direction popup inserts blue blocks at the cursor with three tabs:
Shot setup, Lens and rendering, Focus. [Optics and focus](OTTICA-FUOCO-EN.md). Atmosphere remains deferred.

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
and existing Shot boundaries. One model call receives ordered `request_segments`
and returns separate `segment_id` and action/event items.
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
