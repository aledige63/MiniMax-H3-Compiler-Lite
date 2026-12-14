# Stage guides: human dynamics and background composition

## Timeline in a complete base with camera

When the request matches the complete imported Stage base **including camera**,
new compilations omit recognized timed clauses from the compact guide when
those instructions are already present in the base. The model translates the
request once; the program retains mappings, environment relationships, lens,
final composition, naturalness and manual notes. Model prose is never cut or
rewritten to remove repetitions.

Comparison uses provenance and finite Stage templates. Unknown wording,
different timing/direction/contacts and instructions absent from the base stay
in the guide. A base without camera or without a complete receipt keeps the
previous rendering; an edited request keeps its precedence. This is not a
universal semantic check or a change to guide strength. Saved versions retain
their exact text; recompile to obtain the new rendering.

## Use and precedence

You can refer to an active guide as `<Video 1>` in the request. For recognized
Stage motion Videos, the program inserts the full-cut guide instruction once
at the opening, including when there are no + Direction blocks. You do not need
technical placeholders or an extra Direction block to compile. The model
translates actions; other guide types retain their declared phase. The current
request still takes precedence over the imported starting text.

The base request is an editable starting point. When you edit or replace it,
the current text takes precedence over the imported description's actions,
initial state, manner of movement and timing. The Compiler does not append
the old Stage sequence after your text: the Video supplies only compatible
details left unspecified. Subject identities and mappings, prop relationships
and **+ Regia** choices are preserved. No additional switch is required.
Compilation does not change the saved request or earlier versions.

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

New compilations retain guide paths, orientation, action order and timing
separately from mannequin joint mechanics. Camera constraints apply only to
roles that include camera guidance. For characters, proxy joint angles and
transition mechanics are weak references: reconstruct human balance,
coordination and weight transfer while preserving explicit contacts, custom
poses and + Direction. Only the exact recognized standard seated Video preset
is shortened to its seated state and feet on the floor, without fixed resting
arms or right-angle knees. Image guides and custom poses keep their constraints.
When natural movement is requested, translation may describe physical preparation
inherent in the action within its existing interval, without adding a separate
action or an unrequested hand support. Natural video output is not guaranteed.

In **Props and background…**, select an existing prop and its Environment image.
**Background layout** then offers:

- **Keep the photo layout**: the previous and default behavior. Check that the
  furniture placement and perspective are compatible with Stage.
- **Adapt layout to the Stage guide**: keep the photo’s furnishings, materials
  and lighting while allowing placement and perspective to follow the guide
  and character support contacts. Do not duplicate the furniture.

Adaptation is explicit, reversible and also available in the media import
preview. It is never selected automatically. Use the same choice for a photo
across all active guides; conflicting choices must be corrected before compiling.
The Compiler does not automatically measure photo/video alignment. Adaptation
still needs external video testing, especially for substantially different layouts.

For a text-only environment trial, describe the setting in the request, use no
Environment Picture or environment Subject dependent on that photo, and choose
**Scene without a background image** for the props. Disconnect that photo from
the actual H3 workflow inputs as well: removing a text reference does not remove
the input image. Existing cut references are never excluded automatically.

Stage guidance keeps the `reference generation` task label: comparisons have not
demonstrated a specific benefit from adding `video editing` to the summary.
Original Stage files, snapshots and historical prompts are not rewritten.

# Stage guides and natural movement — local development, 12 December 2026

New compilations also compact Stage exports containing a single character.
The video supplies action timing, overall paths, orientation and camera within
its selected role. Human balance, weight transfer and joint movement remain
natural; proxy articulation is approximate. Explicit poses, contacts and user
instructions remain constraints. The program does not impose hand support or
extra gestures. Verify the effect in the external video generator.

Source-request prose is translated even when it includes motion already covered
by the guide. Hand/foot contacts, gaze and naturalness belong in the actions,
not only in the summary. Replacing source prose with only a guide event produces
a visible error without automatic retries. This detects missing content; it
does not certify every translation's semantic fidelity. + Regia blocks retain
their order, timing, selections and translated notes.
A note such as “until the Subject stops” retains its limit without introducing
camera movement that has not been requested.
With multiple blocks, the program inserts the full-cut Stage guide only in the first
source span; later blocks do not repeat it or move its start.
For short speech-free requests, the summary reuses the translated action
sentences when they fit entirely within 700 characters, avoiding a second
interpretation that might add camera motion.
A seated opening equivalent to the known Stage pose and prop can become direct
body direction while retaining its details. Different openings and delayed
entries retain the existing checks.

Compaction requires a matching import receipt and known exporter wording. Custom
notes, instructions, entry/exit events and timing remain intact. Compact guides
do not receive generic delayed-entry boilerplate. Block dimensions do not resize
existing furniture associated with an environment image. Stored sources and
historical prompts are not rewritten.

# Guide tokens and floor-grid exclusion — local, 7 December 2026

New summaries use exact active-guide H3 tokens (<Video N>/<Picture N>).
Recognized internal video_N/picture_N IDs are resolved using the cut's guide
slots; unknown IDs fail instead of being guessed. Existing saved text stays
unchanged. Camera/motion Video-guide retention explicitly excludes the source
floor grid. This does not suppress floors/backgrounds from the declared target
scene or change continuation-video scope. Verbatim guide text appears once.
This is a generation instruction; verify its effect in the external H3 workflow.
No new real inference or publication was performed for this verification.

# Video guide bindings and a consistent opening

Fixes included in release **1.1.1**, November 28, 2026;
earlier ZIPs, tags and saved prompts are unchanged. [Italiano](GUIDE-MAPPING-IT.md).

The Testing 3d Stage/H3 experiment retained a white box beside the vehicle.
The original prompt had a mapping focused on motion and a generated sentence
that introduced a second opening with the character already present. The user’s
trial with a corrected prompt removed the box. This was not a comparison with
controlled seed/settings and does not establish universal H3 fidelity.

## New compilations

- Mapped Subject definitions separate sources: appearance and identity come from
  Pictures or confirmed continuity context; position, orientation and motion
  come from the declared Video figure. Proxies do not create new Subjects.
- Guide instructions replace each proxy in place from its first appearance,
  using the assigned Subject’s appearance. Proxy shapes are not extra scene
  objects. The application does not semantically analyze the video.
- The English guide text stays verbatim and appears once; the model does not
  rewrite it. Subject numbers and Video slots come from the cut’s mappings.
- An explicit `Opening:`, `Opening frame:` or `Opening composition:` line in
  a Subject-motion/combined guide is provided to the model as authoritative.
  No narrative parser infers presence or timestamps; proxy appearance is not
  transferred.
- The model must not invent a different opening for mapped Subjects. The summary
  may faithfully recap the opening and subsequent development. Requested setting
  details and environment Pictures/Subjects remain available in their declared
  roles; a street, sidewalk and roadway do not establish an actor's initial presence.
  Only when the request contains nothing beyond motion already covered by the
  guide can its event be the entire plan. Additional settings, actions, dialogues
  and shots remain explicit events. Essential
  conflicts require a question without a partial proposal.
- Compatible action openings are allowed. The check compares recognizable
  explicit initial facts; final absence does not determine initial presence.
  Detected conflicts have specific diagnostics. Prose, dialogue and references
  remain unchanged, with no retry.

Camera-only guides, Picture guides, inactive guides and Videos without an
opening line retain their paths. Motion bindings receive explicit source
instructions; second-opening checks apply only when a motion guide declares
its own opening.

## Preservation and checks

No SQLite migration is required. Rendering applies to new versions; reading,
copying and exporting earlier prompts uses their stored text. Snapshots, manual
versions, associations and files are not recomputed from the current state.
Opening a cut does not compile it automatically.

Tests use synthetic inputs and simulated responses, nonconsecutive Subject/slot
numbers, inactive guides, delayed entry, additional actions/dialogue and exact
preservation of earlier prompts. The saved Testing 3d case is checked read-only
with a simulated guide-only plan: no new version and no model call. A fresh
real-model generation remains to be tested.

Regression after the environment fix: 441 Python tests (440 passed, one skipped),
114 JavaScript tests passed; schema and dependencies checked. The Mac backend
was aligned after a verified backup, preserving all 24 tables and 128 media files.
The saved cut with its text environment was also checked read-only using a
simulated plan; no real inference or new saved version was created by the check.

To obtain a new proposal, open the cut and select **Compile/Recompile**. Review
the result before H3 testing; the earlier version remains in history.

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
