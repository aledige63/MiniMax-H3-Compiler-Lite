# Assisted updates — 1.5.0

## Everyday workflow

1. Open the Compiler on its host computer, then **Settings → Updates**.
2. Press **Check for updates**. If a new stable release is available, read its notes.
3. Press **Update to version…** and confirm. Save work in other browser windows
   first. The current page saves its draft and manual text; if saving fails,
   the update does not start.
4. Keep this page and the Avvia window open. The Compiler downloads and verifies
   the package, prepares dependencies, creates and verifies a backup, tests
   startup on copied data, then switches to the new version. The page reconnects.

Keep using **the same Avvia.cmd or Avvia.command in the original folder**. That
folder retains the launcher, versions and update state: do not delete it or move
individual subfolders. Backups are retained in a sibling folder ending in
`-backups`. Ordinary updates need no manual file copying, backup commands or
reselection of the data archive.

## Windows and Mac

The interface is identical on Windows 11 x64 and Mac Apple Silicon. For first
installation extract the appropriate package into a new writable local folder
outside synchronized storage. Install native Python 3.12 and run Avvia.cmd
(Windows) or Avvia.command (Mac). Guided startup preserves the chosen data path,
port and LAN options. Dependencies may need Internet access; the updater never
downloads AI models, weights or keys.

LAN browsers can view status, but checking and installing require a local
browser on the host computer. Computers using only a browser need no installation
update of their own.

## If an update is interrupted

A failed download or preparation leaves the current program usable. If the new
version fails startup checks, the previous code and data reopen. After a power
loss or closing Avvia during a switch, reopen the same Avvia: its transaction
journal supports recovery of an unfinished switch. Let operations finish; do
not rename or delete folders during an update.

The page may temporarily disconnect while the server restarts. If it keeps
waiting, check that Avvia is open and use **Retry connection**. This only looks
for the server; it does not install twice. Once an update is committed, old data
is never restored automatically over new work. Previous code, backups and data
from a failed trial are retained without automatic cleanup.

## Conditions and limits

- Compilation, image analysis, ASR and capability checks must finish first.
  Active jobs block updating without being cancelled.
- After confirmation, writes are suspended until completion or recovery.
  Startup checks never call a model.
- Only stable releases from the official repository, without previews or
  downgrades. The manifest/package must match GitHub's published SHA256 digests;
  individual file hashes are checked before extracting application code.
- This first updater accepts update protocol 1 and SQLite schema 8. A future
  release requiring another procedure is reported and left uninstalled.
- Direct scripts.serve launches, custom services and Git checkouts are not
  replaced through the interface. Use Avvia/start.py for distributed installs.
  Development installations remain separate from user packages.

1.5.0 introduces updating for future releases. Tests use a simulated future
release without publishing it. Publish future releases with UPDATE-MANIFEST.json
and packages for both platforms. [Release notes](RELEASE-1.5.0-EN.md).
Packages and guides are available in GitHub release 1.5.0.

Save or discard pending connection, model, API key and access edits before updating.
They are never applied automatically; updating is blocked while these fields
have unsaved changes.

Previously installed optional ASR support is prepared in the new environment
too. Installing its libraries does not download model weights or start
transcription; configuration and paths remain preserved.
