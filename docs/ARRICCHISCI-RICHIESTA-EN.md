# Enrich request — 1.5.0

This optional feature proposes details and developments for the request. Open
**Enrich request** beside + Direction, select a level and press **Generate
proposal**. Opening the window or choosing a level never starts inference.
The draft does not need to be saved before opening or generating.

| Level | Proposal |
|---|---|
| Low | A few details supported by references, without new actions, lighting or atmosphere. |
| Medium, default | Compatible environment, lighting and material details, preserving the action. |
| High | A brief progression with two compatible visible changes. |
| Maximum | A guiding concept and a more extensive integrated creative proposal, also informed by active image descriptions. |

Original text and Direction/Shot blocks stay protected. Low, Medium and High
append additions to the original. Maximum places new developments around the
original passages, inserted exactly once and in the original order. New parts
are editable in the preview. **Highlight additions** affects presentation only.
Compare levels in the same window without applying intermediate proposals.
After changing levels, press Regenerate before applying.

## Constraints and review

All levels must respect identity, clothing, pose, sides, contacts, presence,
order, negations, timing, duration, direction, optics/focus, continuity, dialogue
words and sound settings. No new Shots, camera movements, dialogue or audio are
requested. Maximum reads dialogue as a constraint without rewriting or copying
its words into the additions.

High and Maximum review potential pose changes in the same model response.
Merely mentioning hands or feet is no longer an error. Possible conflicts show
an explanation and quotations; uncertain cases remain proposals with a warning.
This review comes from the generating model, not an independent semantic check.
Review adjectives, materials, metaphors and references to silence/whispering.
Warnings never change sound settings. A level is a creative instruction, not a
guarantee of quality or correctness of the added sentences.

## Apply and Discard

**Apply to request** updates only the local editor, in one undoable/redoable
step. Save draft and Compile remain separate explicit actions. **Discard**,
Cancel and closing the window leave the request unchanged. A running generation
may finish, but its result is not automatically applied after cancellation.
Local edits or changes from another browser prevent applying a proposal for an
older draft.

One call to the selected text model per Generate/Regenerate, using the shared
compilation/image/ASR queue. No cache, repair or automatic retry. Opening,
changing level, applying, discarding and saving never call models. Historical
receipts, versions and snapshots remain; generate fresh proposals to use the
updated review. No SQLite migration.

Italiano: [ARRICCHISCI RICHIESTA](ARRICCHISCI-RICHIESTA-IT.md).
