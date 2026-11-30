# Changelog

Every new version adds 0.0.1.

## 0.0.2 (2026-11-29)
- PES 6 Stealer is now a Python program (PySide6 window, one `.exe` for Windows, built by GitHub Actions). Same results as 0.0.1: for the same teams it writes byte-identical option files and map.txt changes.
- Settings are kept in `%APPDATA%\PES6Stealer\settings.json`.

## 0.0.1 (2026-11-29)
- First version (Java, not released here): squads from SP Football Life 2026/2027 (FL Mod Studio's unpacked tables) into a PES 6 option file.
  - FL teams by league; the PES 6 team with the same name is selected by itself.
  - Starting eleven placed for the PES 6 formation; FL shirt numbers.
  - Players already in the option file kept (face, hair, boots); others get free ids and their old GDB lines are commented out.
  - Abilities, positions and the rest converted from PES 2021.
  - Save with a backup of the original option file.
