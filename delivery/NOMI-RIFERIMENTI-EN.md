# Required and unique image and Subject names

Local development on 30 November 2026, after 1.1.1, unpublished.

**+ Image** and **+ Subject** open a small name dialog. Creation requires explicit
confirmation; Cancel preserves unsaved local edits. Empty and whitespace-only
names are rejected. Dropping/selecting multiple images proposes each filename
for confirmation or editing. Cancel stops the remaining batch without creating
that reference or uploading that file.

Names are unique within each project's image registry and Subject registry,
including references from other scenes. The two registries remain separate:
an image and a Subject may both be named Alex. Reusing the same reference
from the library in another cut preserves its UUID and is allowed.

Comparison uses Unicode NFKC/casefold and collapses whitespace, ignoring case
and leading/trailing spaces. Saved spelling remains as entered. Trashed
references reserve their names so restoration cannot introduce new collisions.
Reuse an existing reference or choose another name when a conflict is reported.

Renaming inside a cut follows the same rules. Rejected saves preserve the server
data and leave local edits available for correction. Required name fields are
labeled explicitly. Batch renames validate the final state, allowing an explicit
swap of two existing names.

Pre-existing duplicates and unnamed references remain readable, reusable and
saveable while their names stay unchanged. No automatic merging, renaming or
deletion occurs. Assigning unique names to existing identities keeps UUIDs,
associations and historical versions intact.

The dialog prechecks names with GET
`/api/projects/{id}/library/name-check?kind=picture|unit&name=...`.
Authoritative checks run inside the cut command's SQLite transaction, including
save and compile, preventing concurrent duplicates and partial writes. HTTP 422
codes are `reference_name_required` and `reference_name_duplicate`.
`AddItemCommand.name` is required for new images/Subjects; it remains omitted in
historical commands and other addition types. No SQLite migration or inference;
schema 8, snapshots, past receipts and historical hashes remain unchanged.

Regression coverage: `tests/test_reference_names.py`, JS creation/cancellation
and upload tests, plus browser checks in a separate temporary archive for empty
and duplicate names, in-dialog correction, renaming, preserved local edits,
English and narrow screens. No actual user data changed during testing.
