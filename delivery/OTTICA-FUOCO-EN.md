# Optics, look and focus in + Direction — 1.5.0

Atmosphere remains deferred.

## Workflow

One **+ Direction** dialog and one clickable blue block, with three tabs:
**Shot setup**, **Lens and rendering**, **Focus**. The page remembers the last
tab. Clicking a block reopens its saved settings; Cancel leaves the draft
unchanged. Conditional controls appear only when needed; notes and advanced
options can be collapsed.

- Shot setup retains framing, angle, movement and Subject. Motion amplitude
  and speed are shown for moving cameras rather than static shots.
- Lens choices: wide-angle, normal or telephoto; neutral, soft vintage or
  anamorphic optical character; clean digital, soft cinematic or fine-grain
  film rendering. Advanced options add initial 35 mm-equivalent focal length,
  optional aperture and a camera/lens model name as a visual reference.
- Focus offers deep, moderate, shallow or very shallow depth of field,
  following a subject in focus, a fixed plane at the target's initial depth,
  or a focus transition between two targets.

Focus targets are independent of framing targets. Face/eyes require Character
Subjects. Objects/environments use the whole Subject or the detail described
in the notes/request. Free notes retain their required translation in the
same model call, inserted by the program.

A focus transition requires distinct starting and destination targets (which
can be different details of one Subject). Choose duration or speed, or follow
the request. Afterward, the destination remains in focus. Later camera moves
do not restart the transition. Static shots can change focus. Only **+ Shot**
creates a cut.

**Keep previous setting** retains the prior instruction. **Clear instruction
from here** ends only that field's prior instruction, without inventing a
replacement. Choices persist within the cut until changed. New cuts retain
their existing defaults, without automatic lens/focus inheritance. Focal length
is initial; an explicitly selected zoom can subsequently change it.

## Contract and limits

Additive `CameraDirection.optics` and `.focus` fields omit empty/default objects
to preserve historical input hashes. No SQLite migration. New versions retain
settings in their snapshots; later draft edits never rewrite saved versions.

The renderer inserts selected settings in English at the block boundary, with
no model paraphrase or additional inference. Existing explicit timing prefixes
remain programmatically inserted. Instructions express persistence and the
focus transition's ending without replaying it at later blocks.

Removed/excluded targets, non-character face/eyes, incomplete/identical
transitions, simultaneous duration and speed, incompatible lens category/focal
length and reserved markup in model names are rejected. Compiler limits are
8–600 mm equivalent focal length, f/0.7–f/64 and >0–15 s transitions, with a
smaller menu subset. These are internal limits, not certified H3 parameters.
A known transition ending beyond declared duration is rejected before inference;
ending beyond the model estimate preserves the proposal but blocks confirmation.
Action durations are never inferred to calculate timestamps.

Scene renumbering updates draft focus targets; clipboard guards prevent binding
equal numbers to different identities across scenes. Shared presets may retain
lens/depth settings; scene-specific focus targets belong in cut blocks. Legacy
general-direction settings and presets remain compatible.

Camera models and numeric optics are visual descriptions, not physical camera
simulation. Verify actual H3 video results externally. No H3 generation,
atmosphere or semantic video analysis is added. Saving, changing tabs and
reopening a block never invoke models.
