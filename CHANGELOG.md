# Changelog

Every new version adds 0.0.1.

## 0.0.3 (2026-11-30)
- New: **Steal kits**. For the Football Life team you choose, it finds its kits (home, away, third, goalkeeper) in FL's own `.cpk` files (and Sider's livecpk folders), shows them and saves the textures as PNG (PES 2021 format, 2048x2048) in `Documents\PES 6 Stealer\kits\<team>`. Upload them to PES Master's kit converter (button in the window) and choose PES 6.
  - The FL game folder is taken from FL Mod Studio's settings; the `.cpk` tables of contents are read once and cached.
  - Option: also the extra textures (back, chest, shorts and name numbers).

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
