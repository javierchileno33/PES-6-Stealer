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
| `pes6stealer/cpk.py` | CRI CPK archives (table of contents, reading, CRILAYLA). |
| `pes6stealer/ftex.py` | Fox Engine FTEX textures -> PIL image. |
| `pes6stealer/kits.py` | FL kits: per-team kit configs, file lookup like the game (Sider livecpk, download/*.cpk, Data/*.cpk), PNG export. |
| `pes6stealer/gui.py` | The window (and the kits dialog). |
| `tools/` | `selftest.py`, `probe.py`, `shot.py`, `shot_kits.py`, `notes.py`. |
| `docs/` | Knowledge (Spanish). |

## Rules
- **Option file writes must stay byte-compatible with PES Editor**: same field order and masks (`OptionFile.set` writes 16 bits at offset-1/offset). When you change `optionfile.py`, compare a saved file with one saved by PES Editor (see `docs/02-verificacion.md`).
- Never write the option file until the user presses Save; the first save keeps `<file>.bak-<date>`.
- GDB `map.txt`: comment old lines out (`#... # replaced on import <stamp>`), never delete; keep the file's encoding and BOM; backup `map.txt.bak-<stamp>`.
- UI strings in English, short. The maintainer writes in Spanish: answer him in Spanish.
- Every release adds 0.0.1 to `__version__` in `pes6stealer/__init__.py` and gets a `CHANGELOG.md` section; pushing to `main` builds and publishes it.
- No game files (option files, FL tables, textures) in the repository.

## Open items
1. **Kits to PES 6 inside the Stealer**: today the PNG (PES 2021 layout) is converted with PES Master's web converter. An own converter needs a mapping of the PES 2021 texture regions (front, back, sleeves, shorts, socks) to the PES 6 kitserver layout (`docs/01-football-life-tablas.md` and PES Editor AIo's `docs/02-kitserver-gdb.md`), then writing `GDB/uni/<team>/pa`, `pb`, `ga`... with `config.txt` and the `uni/map.txt` line. Do not copy PES Master's code or data (not licensed).
2. **Read the database tables from FL's `.cpk` files** (they are in `download/data_s*.cpk`) so FL Mod Studio is not needed for squads either.
3. **A whole league at once.**
4. **Faces** (FL has PES 2021 3D faces; PES 6 needs its own `.bin` faces).
5. FL's save (`EDIT00000000`) uses a key of its own (not PES 16-21's): not read.
6. CRILAYLA decompression follows the reference algorithm but was not tested on real data (FL's `.cpk` files are not compressed).
