# Quick guide — MiniMax H3 Compiler Lite 1.8.0

## Changes since 1.7.0

- **+ Direction** lets you save a shot in the project and choose a side or three-quarter view. The renderer applies the framing, angle, movement and subject selected in direction blocks directly.
- **+ Shot** inserts a cut at the cursor. Choose its time and framing, then continue writing actions, references and dialogue in the main request.
- **+ Time** marks the start of an action within a shot. For example, insert a marker at 3.5 seconds and write the action immediately after it. The compiler checks order, duration and shot boundaries.
- The detailed description starts with `[Shot 1] From the first frame,` followed by the actual camera direction or the opening content. Later cuts keep their timestamps.
- Reduced repeated camera instructions and voice settings while preserving distinct additional directions.

## Stage 0.11.0 compatibility

Named groups, moving-part warnings, light metadata and semantic maps are supported. Maps also use safe segments of approximate descriptions while preserving warnings. Import media and the base with camera together, keep the base unchanged, and review guides before activation. Lighting remains metadata and historical versions are not rewritten.


In Stage media import, **Also prepare the base request** offers **Also include
camera instructions in the request**, off by default. It adds Stage's declared
camera instructions to the editable English base; the review shows Before/After
and reminds you to compare with + Direction. Changing the option requires
explicit regeneration, keeping the earlier preview visible until then.
[Procedure and limits](IMPORTAZIONE-STAGE-EN.md).

The Stage base request is editable: once changed, the current text takes precedence over the old imported sequence. The guide fills only compatible unspecified details; Subjects, props and + Direction are preserved.

## Backup rotation

Rotation is optional and applies only to an explicitly configured backup folder.
It retains **three complete copies**: a pinned checkpoint and the two newest
snapshots. After each successful full backup, retained copies are verified before
registered intermediate copies are removed. The newly created copy is always
retained, even when timestamps on earlier backups are anomalous.

Historical archives and unregistered folders are untouched. Corruption in a
retained copy, unexpected files, a different project or symbolic links stop
rotation. Backups continue to include the database, media, settings and local
models; restore still uses the verified manifest.

To configure a folder outside the project, explicitly register existing backup
names with `scripts.backup_workspace rotation`, repeating `--manage NAME` and
using `--pin NAME` for the checkpoint. `--keep 3` is the default. Normal `create`
commands then rotate automatically only within that folder. Without configuration,
backup behavior is unchanged. Copies and rotation configuration remain private.


## Startup and setup

Extract the Windows ZIP into a new writable local folder outside synchronized
storage. Install Python 3.12 x64 with pip and the py launcher, then run Avvia.cmd.
Keep the server window open and use the displayed address. In Settings configure
local/remote Ollama or OpenAI with an API key; choose/save text and vision models,
then verify vision. Models, weights and keys are not included. OpenAI requests
may incur charges. Follow WINDOWS-CHECK-EN.txt to upgrade and test restored data.

## Prepare a cut

Open a project, scene and cut. Images are references; Subjects are scene
identities explicitly linked to their sources. Adding a Picture never creates
a Subject. Name each new reference. Pictures and Subjects use distinct name
registries and may share a name. Reuse an existing reference through the library
instead of creating a new identity with the same name. Review role, description,
slot and associations; reconfirm after edits.

## Place direction where it applies

Position the cursor in the request and press **+ Direction**. Three tabs:

- **Shot setup**: framing, angle, movement, Subject and notes. Extent/speed appear
  only for actual movements.
- **Lens and rendering**: wide, normal or tele; optical character and rendering.
  Advanced options add equivalent focal length, aperture and camera/lens references.
- **Focus**: depth of field, tracking a target, a fixed plane or a focus change
  with source/destination and optional duration or speed.

Press Insert to create a blue block. Click it to edit/remove it. Direction
applies from that point: a new movement replaces the previous movement; framing
and angle persist until changed. **+ Shot** introduces a cut. Example: fixed
camera/medium close-up block, initial action, text “After two seconds”, pedestal
up block with a stop condition in the notes, next action. Put the time prefix
immediately before the block. A camera stop condition does not stop the character.

Focus target can differ from the framing Subject. A focus change stays on its
destination and does not restart with later movements. **Keep previous setting** retains
the previous field; **Clear instruction from here** ends that indication without
inventing a replacement. A new cut does not automatically inherit optics/focus.
Free-form notes are translated in the same compilation and inserted by the
program; review translation fidelity.

## Optionally enhance

Open **Enrich request**, choose Low/Medium/High/Maximum and press **Generate
proposal**. Compare against the original and edit additions. High develops a
brief progression; Maximum offers a more extensive concept around original
passages, also inspired by references. Original text and blocks stay protected.
Review constraints and warnings. Apply updates only the local editor; Discard
preserves the request. Compare levels on the same source without applying
intermediate proposals. Save/compile afterward.

## Analyze multiple garment views

In Images upload the complete original, choose **Outfit** or **Shoes** and
**Clothing · multiple views**. Object does not enable this mode. Choose a detail
level in the options and leave view unspecified to combine all visible surfaces.
Analyze proposes a single description. Review small details, then Use this
description and reconfirm, or Discard.

## Compile and preserve

Save the draft, review confirmations and press Compile. Dialogue performance
directions and camera notes are translated in the same call; dialogue words
stay exact. Editing a draft never rewrites historical versions. Analysis,
enhancement and compilation require explicit commands; opening menus or saving
never starts inference. The Compiler prepares text; H3 generation and video
verification remain external. Dedicated atmosphere controls are not included.

If compilation fails or is blocked by missing confirmations, the Proposal panel
turns red and displays **No new prompt generated**. Any text still visible is a
previous version: resolve the issues in the notice, reconfirm changed references
and compile again before using it.

More: [Direction](REGIA-NELLA-RICHIESTA-EN.md), [Optics/focus](OTTICA-FUOCO-EN.md),
[Enhance](ARRICCHISCI-RICHIESTA-EN.md), [Sheets](OUTFIT-SHEET-EN.md),
[Names](NOMI-RIFERIMENTI-EN.md), [Library](LIBRERIA-SLOT-EN.md), [Stage](STAGE-EN.md).

## Updates from the interface

Since 1.5.0, use **Settings → Updates**. Explicit checks, release notes, verified
download, automatic backup and a copied-data startup test before restarting.
Keep using the same Avvia in the original folder. Available in Windows and
Mac Apple Silicon packages launched with Avvia/start.py; development checkouts
are not replaced. [Short procedure and recovery](AGGIORNAMENTI-EN.md).
Future releases must include UPDATE-MANIFEST.json, also attached to release 1.8.0.

## Required choice for Videos

For each Video slot choose **Use in cut** or **Exclude from this cut**. Without
a choice, compilation stops before calling the model and displays a red warning.
Use enables the guide for the selected role and requires confirmations of file
presence, description/mapping and H3 connection, plus duration. A continuation
Video must also be selected as the continuity source. Exclude retains the Video
in the cut without including it in the prompt or requiring those confirmations.
An excluded Video cannot remain the continuation source or be referenced as an
active input. Previously explicitly activated Videos keep their use choice;
inactive ones require a decision. Historical versions and bindings are not rewritten.
