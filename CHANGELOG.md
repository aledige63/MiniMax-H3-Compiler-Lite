# Changelog

## 1.1.1 — 2026-11-28

- Guide prompts: raised the Compiler limit from 2,500 to 10,000 characters for
  direct Stage output, with a live counter and validation naming the field and
  limit. No truncation or automatic changes to stored text. Active guides
  totalling over 2,500 characters request 16,384 Ollama context tokens instead
  of 8,192, with the response budget unchanged.
- Fixed false rejections of environment/background additions with motion guides.
  Summaries may faithfully recap the opening; the structural duplicate-opening
  check only targets direct action statements about mapped Subjects.
- Preserved requested text or Picture/Subject environments, verbatim guides,
  stored prompts and the single-call path without automatic rewriting or retries.

## 1.1.0 — 2026-11-26

- Added object-sheet analysis for multiple views of the same object.
- Added explicit appearance/motion bindings and in-place proxy replacement for Video guides.
- Made declared guide openings authoritative; recognized duplicate openings are rejected.
- Documented use of **Stage output from version 0.9.0 onward**: MP4 plus the
  `_compiler.txt` export, with manual mappings and paste into the guide field.
  No automatic MP4/TXT/JSON importer is included.
- Clarified Ollama/OpenAI prerequisites in English and Italian launch guides.
- Preserved saved prompts, manual versions, snapshots, media and earlier releases.

See [release notes](docs/RELEASE-1.1.0-EN.md), [Stage usage](docs/STAGE-EN.md)
and [Italian changelog](CHANGELOG-IT.md).

## 1.0.0 — 2026-11-22

First numbered stable release: persistent Discard, unified character-sheet
descriptions, one Analyze action and shared descriptions in compatible scene drafts.
