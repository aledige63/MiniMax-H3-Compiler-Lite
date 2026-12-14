# Project library trash — local extension, 4 December 2026

Open **From the project library → Library trash** from Images or Subjects.
The library trash belongs to the project and is shared by its scenes.
Each row offers **Restore** and **Delete permanently**. The latter opens a
preview with the reference name, affected files and blockers. Enter **ELIMINA**,
check the confirmation and use the final button. Cancel returns to the trash.
No deletion happens merely by opening the preview.

Local draft/manual edits are saved before preparing the plan. A save error keeps
those edits and prevents deletion. Uses in cuts (including trashed cuts and other
scenes), saved versions, jobs/analysis history, Subject sources and scale links
block deletion. Subject numbers are resolved within each scene to persistent
UUIDs, including prose, dialogue, camera, guides and focus. Incomplete historical
snapshots fail conservatively. Dependent cuts and versions are never deleted
implicitly. Resolve only the uses you deliberately no longer want to retain.

Deleting an unused Subject removes obsolete number reservations, preserving
other Subjects, draft text and all Picture entries. Deleting a reference frees
its catalogue name; moving it to reversible trash continues to reserve the name.
Shared/protected files and historical receipts remain preserved. Only managed
files verified unused by ID/hash can be removed; external originals, backups
and models are untouched. Failed file cleanup is queued for retry without
restoring the deleted reference. Plans are checked again transactionally;
concurrent changes invalidate a preview. Commands remain idempotent and active
inference queues block deletion. No model calls or database migration.

API: the existing POST /api/trash/preview and /api/trash/purge endpoints accept
scope=library_picture or library_unit with project_id and resource_id UUIDs.
Purge also requires plan_hash, confirmed=true and confirmation=ELIMINA.
Earlier project/scene/cut/trash scopes and their request hashes stay compatible.

Tests use disposable archives only. This feature is local and is not included
in the already published 1.5.0 packages. [Italian details](LIBRERIA-CESTINO.md).
