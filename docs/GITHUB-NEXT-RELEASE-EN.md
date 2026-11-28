# MiniMax H3 Compiler Lite 1.1.1

November 28, 2026 · stable release · MIT, copyright (c) 2026 aledige.

## Fixes since 1.1.0

- Requested environments/backgrounds and environment Pictures/Subjects can extend
  motion guides without false summary rejections. Summaries may faithfully recap
  the declared opening. The structural duplicate-opening check only targets
  actions directly naming mapped Subjects; it is not full semantic/geometric validation.
- Guide prompts accept **10,000 characters per guide**, up from 2,500. This is
  a Compiler limit, not a MiniMax requirement. Live Unicode counter, editing
  warning and IT/EN validation identify the field and limit.
- Active guides totalling over 2,500 characters request 16,384 Ollama context
  tokens instead of 8,192. Response budget is unchanged: the program assembles
  each verbatim guide once rather than regenerating its text.

## Stage output from v0.9.0 onward

Manually use the MP4 and **Prompt for MiniMax Compiler** (`_compiler.txt`). Add
and enable the Video guide, select its role, map every figure using its actual
proxy name (for example `blue vehicle blockout`), and paste the narrative into
Guide prompt. Replacing the file or text does not rename mappings automatically:
review and confirm them before compiling. An Environment Subject can use a
separate Picture. See [STAGE-EN](STAGE-EN.md). No joint MP4/TXT/JSON importer or
H3 execution is included. An external trial using a recognizable vehicle blockout
worked well; this does not guarantee universal trajectory fidelity.

## Preservation and validation

No SQLite migration. Saved prompts, manual versions, snapshots and media stay
intact; fixes apply to new compilations. Older tags, releases and ZIPs are
preserved; private history remains separate.

Runtime checks: 443 Python tests (one skipped on Mac), 116 JavaScript tests,
schema, dependencies and integrity after a Mac restart. The public copy adds an
independent packaging check. Simulated responses include 2,512- and 10,000-character
guides; no real inference was run for the release. A fresh native Windows
installation of this ZIP has not been repeated.

## Installation and upgrading

Windows 11 x64 requires Python **3.12 x64** with pip and the `py` launcher.
Extract into a new writable local folder and run `Avvia.cmd`. Save edits, stop
the old server and create a verified backup first. Retain the data archive or
exact `--data-dir`; do not overwrite the old code folder. Mac Apple Silicon
runs from source with Python 3.12; no new Mac ZIP. Local/remote Ollama with
installed models or an OpenAI API key is required; configure text and vision.
Python, Ollama, models and API keys are not bundled. Linux is excluded.
Verify downloads against `SHA256SUMS.txt`.
