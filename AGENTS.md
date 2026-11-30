# AGENTS.md — guide for AI agents and new maintainers

PES 6 Stealer copies squads (later kits and faces) from SP Football Life 2026/2027 (PES 2021 based) into a PES 6 option file. Python 3, PySide6. Written by an AI (Claude) with the maintainer (javierchileno33).

> **Fork first.** This repository is the maintainer's. Do not push, tag, release or rewrite history here; work in a fork and send a pull request. The exception is an agent working for the maintainer, at his request, in his own sessions.

## Layout
| Path | What |
|---|---|
| `pes6stealer/optionfile.py` | PES 6 PC option file: decrypt/encrypt/checksums, player fields, squads, formations, clubs, team names. Port of PES Editor 6.1.1 / PES Editor AIo (`OptionFile`, `Stats`, `Player`, `Squads`, `Formations`, `Clubs`, `TeamNames`). |
| `pes6stealer/pes6data.py` | Constant tables (encryption keys, nationality list). |
| `pes6stealer/gdb.py` | Kitserver GDB `map.txt` read and edit (comment old lines, backup). |
| `pes6stealer/fl.py` | Football Life tables (WESYS + record layouts). |
| `pes6stealer/steal.py` | Plan (starting eleven, bench, numbers, matching players by name) and apply (write into the option file). |
| `pes6stealer/gui.py` | The window. |
| `tools/` | `selftest.py`, `probe.py`, `shot.py`, `notes.py`. |
| `docs/` | Knowledge (Spanish). |

## Rules
- **Option file writes must stay byte-compatible with PES Editor**: same field order and masks (`OptionFile.set` writes 16 bits at offset-1/offset). When you change `optionfile.py`, compare a saved file with one saved by PES Editor (see `docs/02-verificacion.md`).
- Never write the option file until the user presses Save; the first save keeps `<file>.bak-<date>`.
- GDB `map.txt`: comment old lines out (`#... # replaced on import <stamp>`), never delete; keep the file's encoding and BOM; backup `map.txt.bak-<stamp>`.
- UI strings in English, short. The maintainer writes in Spanish: answer him in Spanish.
- Every release adds 0.0.1 to `__version__` in `pes6stealer/__init__.py` and gets a `CHANGELOG.md` section; pushing to `main` builds and publishes it.
- No game files (option files, FL tables, textures) in the repository.

## Open items
1. **Kits**: FL kits are `UniColor.bin` / `UniformParameter.bin` (FL Mod Studio unpacks them to `tables27/common/character0/model/character/uniform/team`) plus `uXXXXp1.ftex` textures inside FL's `.cpk` files; convert them to kitserver kits (PES 6 `GDB/uni/<team>/pa`, `pb`, `ga`... with `config.txt`). The CPK format (CRI, `@UTF` tables, CRILAYLA) is described in `docs/01-football-life-tablas.md`.
2. **Read FL's `.cpk` files directly** so FL Mod Studio is not needed.
3. **A whole league at once.**
4. **Faces** (FL has PES 2021 3D faces; PES 6 needs its own `.bin` faces).
5. FL's save (`EDIT00000000`) uses a key of its own (not PES 16-21's): not read.
