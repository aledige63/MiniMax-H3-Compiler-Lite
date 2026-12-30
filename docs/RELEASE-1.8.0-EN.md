# MiniMax H3 Compiler Lite 1.8.0

30 December 2026 · stable minor release.
MIT — Copyright (c) 2026 aledige

## Changes since 1.7.0

- **+ Direction** lets you save a shot in the project and choose a side or three-quarter view. The renderer applies the framing, angle, movement and subject selected in direction blocks directly.
- **+ Shot** inserts a cut at the cursor. Choose its time and framing, then continue writing actions, references and dialogue in the main request.
- **+ Time** marks the start of an action within a shot. For example, insert a marker at 3.5 seconds and write the action immediately after it. The compiler checks order, duration and shot boundaries.
- The detailed description starts with `[Shot 1] From the first frame,` followed by the actual camera direction or the opening content. Later cuts keep their timestamps.
- Reduced repeated camera instructions and voice settings while preserving distinct additional directions.

## Compatibility and verification

[Quick guide](GUIDA-1.8.0-EN.md) · [Updates](AGGIORNAMENTI-EN.md) · [Stage](IMPORTAZIONE-STAGE-EN.md)

Windows 11 x64 and Apple Silicon Macs require native Python 3.12 with pip. Windows also needs the py launcher. Extract the platform ZIP to a new local folder and run Avvia.cmd or Avvia.command. The first launch needs Internet access for dependencies. Configure Ollama with local models or OpenAI with an API key separately.

From 1.5.0 onward use Settings → Updates or the manual procedure with a verified backup. SQLite schema 8 and update protocol 1 are unchanged. Saved versions remain intact. Recompile to use the new format.

H3 generation is external. Video timing and framing may differ from the prompt. The filter keeps wording it cannot reliably identify as redundant. Full fresh native Windows and Mac installs were not repeated for this release. See VERIFICA.json and SHA256SUMS.txt for checks and digests.
