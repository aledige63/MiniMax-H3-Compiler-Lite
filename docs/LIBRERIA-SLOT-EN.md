# Library reuse and local slot edits

Local correction after 1.1.1, unpublished.

Reuse runs on the server before merging its result with unsaved local fields.
An image removed only in the browser still occupies its saved slot on the
server. Offering that slot to a different image caused the explicit-free-slot
validation error.

Planning now reserves both local and saved layouts. New references use slots
free in both. A saved Picture removed locally is restored to its saved slot
unless that conflicts with another local image. Explicit slot choices are
checked against fresh server state before sending the command; they are not
silently moved to other slots.

When pending removals must be saved to free capacity, the dialog says so.
It does not force a save or prevent useful reference reloads during conflicts.
Local text, removals/moves and manual edits are preserved. Reusing a Picture
alone does not create a Subject. UUIDs and historical versions are unchanged.

Verification: nine new regressions, all 132 JavaScript tests passed. A temporary
archive reproduced the old occupied-slot rejection, then successfully reused
both a Subject and a Picture using a valid slot. Unsaved text and removal
survived until explicit save, with zero inference calls. The real case was
inspected read-only with all mutation requests blocked before transmission;
the corrected interface offers a genuinely free slot after a simulated local
removal. No real-project references added during verification. No publication.
