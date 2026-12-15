# Importing a Stage package

You can refer to an active guide as `<Video 1>` in the request. For recognized
Stage motion Videos, the program inserts the full-cut guide instruction once
at the opening, including when there are no + Direction blocks. You do not need
technical placeholders or an extra Direction block to compile. The model
translates actions; other guide types retain their declared phase. The current
request still takes precedence over the imported starting text.

## Base request alongside media

For new compilations, a complete unchanged base including camera avoids repeated
recognized timed instructions in the compact guide. The request is translated
in full and model prose remains intact. Non-equivalent instructions, final
details and manual notes are preserved. [Conditions and limits](GUIDE-MAPPING-EN.md).

When the package includes an autonomous v1 description, **Also prepare the
base request** adds it while importing images and Video. It starts on for a
first import and off for reimports, preserving the existing request. You can
also turn it off on the first import.

Choose guides, Subject mappings and scene objects, then click **Prepare base
request**. The Compiler uses declared composition, actions and timing from the
Stage JSON, without analyzing the video or calling a model. The camera section
stays in the guides and **+ Direction** by default. **Also include camera
instructions in the request** starts off for every loaded package. When enabled,
it also adds the camera sections already present in the JSON: movement, framing,
lens and timing. The option appears while preparing a base whose source contains
camera instructions. It does not change the Video role or activation, or invent
camera moves. The base is English, like the source;
enrich or edit it in the preview before applying. Only the exact known seated
proxy preset for human motion guides drops incidental arm/knee articulation.
Custom poses, contacts, presence and timing remain. Standard proxy dimensions
do not resize furniture declared already present in the background.

Choose **Append** or **Insert at cursor**. Existing text is never deleted and
whole-request replacement is unavailable. Insertion uses the cursor at dialog
opening and cannot split Direction/Shot blocks or references. The **Before/After**
review shows the full request. Only **Apply import** saves the draft, guides and
addition together. + Direction, dialogue, Subjects, manual output and versions
are preserved.

Changing mappings, guide selections, object relations or camera inclusion requires **Regenerate
base**. Earlier edits stay visible until explicit regeneration replaces that
preview. Blocking composition/action limitations require concrete missing
information; camera limitations apply only when that section is selected too.
Subjects or objects mentioned only in camera instructions also require explicit
mapping. The review states whether camera instructions are included and flags
possible overlaps with other direction settings without changing them.

The checkbox supports comparisons with the same Video guide, with or without
explicit camera text. It does not change request/guide priority, guide strength
or H3 generation, and does not guarantee visual results. **Description-only**
import retains its separate camera choice.

Reimporting with request changes requires a separate **Replace only the Stage
passage already imported into the request** confirmation. Only that unique,
unchanged passage is replaced; surrounding text stays intact. If edited by
hand or no longer locatable, replacement is blocked. Disable the base request
to reimport guides alone. Provenance is also recognized across import modes,
preventing an automatic second copy.

Check that added details agree with guide timing, motion and + Direction.
The review reminds you to check this; it does not certify every semantic
constraint or silently resolve conflicts. Without a valid description, normal
media import remains available and no request is invented from the frames.
No new mandatory Stage fields or changes to historical receipts/versions.

When the imported base is unchanged, new Video compilations check compatibility of known initial facts rather
than banning phrases such as “The scene opens”. A faithful Stage opening can
remain in action prose unchanged. Recognizable conflicts report the Subject
and the incompatible presence, pose, frame position, support, orientation or
declared prop environment.

Opening state is separate from later actions, exits and final composition:
a Subject can be initially visible and finally out of frame. Delayed entries
remain constraints. New imports retain structured Stage initial states in
the receipt; existing guides work without reimport, using recognizable explicit
facts from the guide and base request. The model and renderer share the same
view of known initial constraints.

The check cannot resolve pronouns, every paraphrase or free geometry. Unknown
wording is not rejected merely for its phrasing. Faithful translation and
essential semantic conflicts remain the responsibility of the same model
call, with clarification when needed. The program does not rewrite Video
prose or add retries. Timing, + Direction, contacts, details and saved versions
are preserved.

The base request is an editable starting point. When you edit or replace it,
the current text takes precedence over the imported description's actions,
initial state, manner of movement and timing. The Compiler does not append
the old Stage sequence after your text: the Video supplies only compatible
details left unspecified. Subject identities and mappings, prop relationships
and **+ Regia** choices are preserved. No additional switch is required.
Compilation does not change the saved request or earlier versions.

## Environment image layout

In the media preview, choose the background image for an object **Already in
the environment**. **Background layout** keeps the photo layout by default,
or allows **Adapt layout to the Stage guide** while retaining furnishings,
materials and lighting. The choice remains editable in the guide’s **Props and
background…** dialog. Use consistent choices when several active guides share
a photo. Alignment is not automatically verified: check contacts and output in
the video generator. Description-only import does not apply this option.
[Details and limits](GUIDE-MAPPING-EN.md).

Local implementation dated 11 December 2026, under testing; not included in public release 1.5.0. Package contract: `stage-compiler-package`, version 1. Importing never starts AI analysis or generation.

## Preparation

Open the destination cut and add the Subjects you want to map, including from the project library. Stage mannequin names are aliases: typing “Subject 1” in Stage does not automatically select Subject 1 in the Compiler.

Stage exports a ZIP containing a consistent manifest and files. Supported combinations are a complete-action Video, opening image, closing image, both images, or all three. Images containing mannequins are composition guides; actual frame anchors require an explicit role, endpoint and workflow.

## Import dialog

1. Click **Import from Stage** beside the request controls and choose the ZIP. A PC connected to the Compiler on the Mac can upload it through its browser.
2. Review video, images, timing, original texts and declared poses. Choose guides, names and slots. Slots occupied in the saved draft remain reserved even if a reference was removed locally without saving.
3. Map each figure to an included Subject. Distinct figures require distinct Subjects. No placeholder Subjects are created and existing Subjects are not renumbered. Previous mappings may be suggested only for the same source and Subject identity.
4. Clarify whether scene objects are additional, already present in the environment, or used without separate environment references. Identify existing elements in English. Additional/existing-object clarifications appear in the final guide text, alongside the original text preserved in full.
5. For a `full_action` Video, explicitly adopt its duration or retain an already matching cut duration. Images alone do not set the cut duration. No automatic looping, trimming or retiming takes place.
6. Click **Review import**. Check additions/replacements and any duration change. Expand Before/After texts when replacing a guide.
7. Click **Apply import**. Only this command saves the draft, including current local fields. The request, dialogue and direction are preserved; manual text stays separate. Saving the draft before opening the preview is not required.

**Cancel** discards the preview without saving the cut. Changes made while the dialog is open invalidate application: reopen it against the current draft. A lost Apply response can be retried with the same command without duplicating the import.

## Importing the description only

When the package includes an autonomous v1 description, enable **Import scene and action description only**. This option starts off on every new upload. No Stage images, Video or H3 slots are added. Figures are mapped explicitly by ID to the cut’s existing Subjects; scene objects stay in the text. The Compiler treats the result as scene instructions independently of Stage media. Existing guides remain unchanged.

You can exclude the complete Stage camera section to keep your own Direction controls. Actions and timing remain; only figures in retained sections require mappings. The current request appears beside an editable proposal. Changing mappings or the camera filter regenerates that proposal. Object clarifications and missing-information additions appear in the final review.

Explicitly choose **Insert at cursor**, **Append to request** or **Replace request**. Insertion uses the cursor position at dialog opening without deleting selected text. Complete replacement requires confirmation and is blocked when dialogue or Direction/Shot blocks are present. Manual output stays separate. Adopting the Stage duration is optional and explicit.

Stage declares completeness and limitations. Nonblocking limitations are shown; blocking limitations in retained sections require actual missing information written in English, which is added to the proposal. A generic checkbox is insufficient. The Compiler validates structure, references and limits, without certifying the meaning of corrections. Camera-only limitations do not block import when that section is excluded.

**Review import** displays the entire request Before/After. Only **Apply import** saves. Provenance retains the source text, edits and mappings without sending that metadata to the model. Reimporting the same export requires explicit replacement consent without duplicating its passage. Switching between media and description requires confirmation after comparison. Replacement can target just the previous imported passage when uniquely identifiable. An edited passage requires comparison and explicit replacement, without implicitly overwriting other text.

Limits: 256 KiB JSON, 512 parts and 10,000 composed characters, checked again after mappings, edits and additions. Incompatible formats and unknown part types disable text mode with an explanation; valid media import remains available. Packages without media are not yet supported.

## Enabling guides

Imported files are stored on the Compiler host; they are not automatically linked to H3. Guides start **inactive**, with description and linking confirmations still required.

In **Images** and **Video**, check descriptions, mappings and slots; confirm the actual workflow links and enable the guides you want to use. A message beside the request reminds you while Stage guides still need review. Compile the prompt explicitly afterward.

A camera Video guide and a + Direction movement are alternative camera sources, including “Static camera”. Existing direction is never deleted to resolve a conflict. Frame anchors in a seamless workflow retain their separate compatibility confirmation.

If the cut duration changes later, an enabled Stage `full_action` guide still linked to the same Video must continue to cover it within one frame. The Compiler reports a conflict rather than retiming the guide.

## New exports of the same shot

- Same `export_id` and content: the dialog reports the earlier import and allows reimport after selecting **Replace guides previously imported from this shot**. Restore a Video or image removed from the cut, or overwrite selected guides. Unselected guides are retained. Recompressing the ZIP alone, with identical manifest and assets, follows the same procedure.
- Same `export_id` with different content: rejected; Stage must export again with a new ID.
- New `export_id`, same project/shot origin: comparison and explicit confirmation to replace selected guides. Unselected guides are retained.

Manual edits to selected guides also require **Allow replacing manual edits…**.
The Before/After review shows name, slot, role, description, Subject mappings,
props/background and guide text. Restoring an image also compares its retained
shared library entry: replacing library corrections requires the same consent.
Imported guides are inactive and require confirmation. Media import does not
replace the request, + Direction, compiled prompts or historical versions.
- Manual edits to guide texts, mappings, names, slots or files require a further confirmation after comparison. Changes from another cut first require reloading from the library.

Existing generated/manual versions and their snapshots remain unchanged. Provenance receipts, hashes and identity-based mappings are stored in the new input and later snapshots; they are not sent to the model as narrative content.

## Limits and checks

Preview checks paths, inventory, byte counts, SHA-256, JSON, roles, references, actual dimensions, fps, frames and durations. It does not execute attached Stage projects, scripts, GLB files or URLs. Auxiliary files remain in temporary staging and do not become H3 references automatically.

Container limits: 1 GiB compressed and extracted, 64 files and a 1 MiB manifest. Existing individual media and guide-text limits also apply; Video verification is limited to 30 seconds per file, 240 fps and 3,600 frames. Up to four previews may be open for one hour each; service shutdown clears them. A cut retains up to 128 Stage receipts without automatically removing earlier ones.

A Picture without a dedicated TXT may receive deterministic text assembled solely from its declared English metadata, visible in the preview. Missing poses are not invented and images are not analyzed to fill gaps.

Checks do not certify semantic fidelity or H3 execution. Stage presence describes reference geometry and does not prove lack of occlusion. Checking one package does not validate every exporter edge case.

Local validation used the actual **1B** package in a separate synthetic archive, including the browser flow preview → mappings → review → apply and duplicate detection, plus automated concurrency, rollback, reimport, slot, duration and text-preservation checks. No real cuts, models or H3 generation were used.

For roles and limitations: [guide mapping](GUIDE-MAPPING-EN.md).

## Compact guides and props in the background

New compilations use compact wording for recognized Stage guides: the finished scene is already present at the opening, and figures use the assigned Subject appearances from their first visible appearance. Framing, pose, custom notes and Video timing/trajectories remain. Original guide text, saved prompts and historical snapshots do not change. Only recognized exporter scaffolding authenticated against the import receipt is compacted. Edited or unrecognized source text retains verbatim handling.

Image guides follow five steps: Subjects and environment already in place at the opening, composition mapping, framing and pose, action, then exclusions at the end of the same Shot. Mapping uses an environment Subject only when it actually sources the selected image; otherwise it retains the Picture. Standard pose wording is shortened while preserving angles, contact points and arm positions. An equivalent initial seated-state sentence may be merged into the guide pose, retaining requested naturalness; timed actions, different details and free notes stay intact. Additional constraints can make the result longer than the minimal example.

A single-image guide does not impose a stationary camera throughout the cut. **Direction** choices remain explicit; an empty movement choice does not mean static. Movement and stops declared in an active Video guide remain instructions from that guide. Actual frame anchors keep their behavior and are not converted into previews.

A sofa, table or lamp does not require a separate Subject. During import choose **Already present in the environment** and its **Prop background image**, with the Environment role. English clarification is optional with an image, and required for text-only identification. The Compiler refers to the existing object without adding a duplicate or imposing Stage block dimensions on background furniture. Additional objects retain explicitly exported dimensions.

For an existing imported guide, open **Props and background…** in Images or Video. **Apply changes** updates only the local draft; then save the draft. Cancel leaves the guide unchanged. The link uses image identity: changed slots resolve in new prompts, while absent, excluded or unconfirmed images are reported. The background can be used directly without a prop Subject. H3 generation remains a separate external check; automatic tests do not certify visual output.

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
# Stage object groups — local update after 1.6.0

A named group exported with version 1 of `stage.object_structure` is imported
as one prop, using the overall dimensions declared by Stage. Its parts remain
receipt metadata: they do not create Subjects, image slots or separate props.
Member IDs, dimensions and transforms survive description-only import and
explicit reimport. Import validates unit count, distinct identities, positive
dimensions and transform conventions; invalid structures reject the package
before changing the draft.

The known phrases “The gray blocks represent a sofa” and “The simple 3D blocks
represent a sofa” support compact rendering: several blocks represent one
piece of furniture. “Already in the background” continues to select the
existing object in the Environment Picture, without duplicating it or imposing
proxy dimensions. Edited or unverified guide sources retain verbatim handling.
Legacy packages remain supported without new required fields.

Unnamed copies and anonymous groups shown only in the Video do not become
Compiler props. Repeated-object counting is not implemented. Group structure
describes the declared scene time; it does not certify animation or contacts.
Semantic maps remain a separate integration.

## Stage lighting as optional metadata

Version 1 of `stage.light` is validated and preserved in new import receipts,
including description-only import and explicit reimport. A missing field does
not create default lighting or modify previous receipts. Angles, direction
toward the source, axis conventions and provenance must agree; the three
shadow points must use normalized UV coordinates. An invalid declaration
rejects the package before changing the draft; numbers are not silently fixed.

Lighting metadata is not inserted into model context or generated prompts.
It does not override the Environment Picture, the request or direction choices.
`photo_shadow` records Stage's declared provenance, not an independent image
verification. The Compiler does not recover lighting from the photo or shadow
points, and importing them never calls a model.

## Groups with moving parts

When Stage declares `parts_move_during_shot`, group dimensions and transforms
describe the opening only. A nonblocking warning appears in preview and review,
including media-only import without a prepared request. It is preserved in the
receipt; imported media also show it in their guide controls after reopening.
Description-only import preserves the warning in its receipt without adding
it as an action in the request.

The `group_part_moves` limitation must match the declared group and composition
section. If the optional description is missing or invalid, the structured
group flag still supplies a caution in the media path. No extra acknowledgement
checkbox is required for a nonblocking limitation. The group remains one prop;
no character actions or textual part animation are inferred.

Additional-prop dimensions in a recognized and verified guide are explicitly
scoped to time zero. Existing furniture in an Environment Picture keeps its
previous dimension handling. Manual notes, edited guides and historical
versions are not rewritten. Partial reimport preserves warnings belonging to
guides that were not replaced.

## Optional semantic map

A package may declare `stage.semantic_map` version 1. The Compiler checks both
source hashes, fact identities and times, and contiguous selectors spanning
whole UTF-8 lines and description parts. The map only avoids repetition in new
compilations; it is never sent to the model.

Import **media and the base request together**, including camera instructions,
with a `complete` or `approximate` description without blocking limitations.
Keep the base unchanged, then review and activate
the relevant Video guide. Only whole guide lines whose facts are all covered
by retained description sentences may be omitted from the working copy.
Sentences changed by the existing pose or dimension transformations cannot
provide coverage. Unknown topics, properties or spatial references, and
`unmodeled` / `unmodeled_content`, remain protected.

Edited or augmented requests, camera exclusion, changed mappings or media,
insufficient provenance and media-only imports do not enable this optimization.
Current-request priority and the previous conservative behavior still apply.
Appended manual guide notes are preserved; editing the original source disables
its use. Missing maps are allowed. Invalid or unsupported optional maps produce
a warning and do not prevent importing valid media. Invalid asset checksums
still reject the package.

Existing imports, receipts and saved versions remain unchanged. To test the new
optimization on an existing cut, explicitly reimport the mapped package with a
base including camera, review replacement choices and compile a new version.
Source coverage does not certify translation fidelity or H3 timing and geometry.

Descriptions marked `approximate` keep their classification and all original
Stage warnings. Segments about camera-dependent entries or uncertain spatial
relationships cannot provide coverage; independent explicit facts can.
Unknown limitations protect matching sentences by section and figure/object;
when identity cannot be distinguished, the check remains conservative. A
single protected fact retains the whole guide line. Descriptions marked
`incomplete` stay excluded even after missing information has been supplied.

Nonblocking warnings are saved in new receipts and individual guide bindings,
shown in media-only import and again when reopening guide controls. Partial
reimport preserves warnings for guides that were not replaced. Warnings do
not become actions or text to translate into the prompt. Older `approximate`
imports without a recorded map require explicit media-and-base reimport with
camera; compilation does not reconstruct missing provenance automatically.
