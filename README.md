# PES 6 Stealer

Takes squads and kits from **SP Football Life 2026/2027** (based on PES 2021) for **Pro Evolution Soccer 6**: squads go straight into your option file; kits are saved as PNG textures ready for PES Master's kit converter. Faces later.

> *Resumen en español:* PES 6 Stealer copia plantillas de Football Life 2026/2027 (base PES 2021) al option file de PES 6 y saca sus kits como PNG para el conversor de PES Master. Eliges el equipo de FL y el de PES 6, revisas el plantel y pulsas *Steal squad*; *Steal kits* guarda las camisetas. Más adelante, las caras. La documentación técnica en `docs/` está en español.

## Download
Get `PES6.Stealer.<version>.exe` from **[Releases](../../releases)** and double-click it. Nothing to install. Windows may warn that the program is not signed: *More info > Run anyway*.

## What you need
- Football Life's database tables, unpacked by **FL Mod Studio**: *5. Settings > The game's tables > Unpack the game's tables*. They go to `%APPDATA%\FL26ModStudio\tables27\common\etc\pesdb` (FL27), and the Stealer finds them there by itself. The `common\etc\pesdb` folder of a built Mod Studio world works too.
- Your PES 6 option file (`Documents\KONAMI\<patch>\save\folder1\KONAMI-WIN32PES6OPT`).
- For kits: Football Life's game folder (`D:\\SP Football Life 2027`...). It is taken from FL Mod Studio's settings when it is there.
- Optional: the patch's kitserver `GDB` folder. It is found by itself when the save folder is inside the game folder; otherwise choose it.

## Use
1. **Open...** your option file (it is remembered).
2. On the left, choose the league and the Football Life team. The PES 6 team with the same name is selected on the right (choose another one if you want).
3. Check the squad in the middle: the first 11 are the starters, placed for the PES 6 team's formation; the last column says which players are already in your option file.
4. **Steal squad**, then **Save option file**. The first save keeps a copy of the original (`KONAMI-WIN32PES6OPT.bak-<date>`).
5. **Steal kits** shows the FL team's kits and saves them as PNG (`Documents\\PES 6 Stealer\\kits\\<team>`). Open **PES Master's kit converter** (button), upload the PNG, choose *PES 6* and the size, and download the PES 6 kit for your kitserver `GDB\\uni` folder.

## What it does
- Players already in the option file are kept (matched by name, also with the patch's short or different spellings, checking age, shirt number, nationality and position): they keep their **face, hair and boots** and leave their old club. Importing a national team does not take players from their clubs. A kept player whose name in the patch is another one gets the FL name.
- New players get free ids. Their old face/hair/boots/skin lines in the GDB `map.txt` files are commented out (with a backup), so they do not show someone else's face.
- Shirt numbers, positions, foot, side, age, height, weight, nationality, weak foot, form, injury, the 26 abilities and the special abilities are converted from PES 2021 values (approximate).
- Optional: rename the PES 6 club to the FL name.

## Limits
- It reads FL's **base** database. Changes stored only in FL's save (`EDIT00000000`) are not read: that file uses its own encryption key.
- Kits: the Stealer extracts them; the conversion to the PES 6 layout is done with PES Master's converter (not inside the Stealer yet). Faces: not yet.

## Run from source
```
pip install -r requirements.txt
python -m pes6stealer
```
Python 3.9 or newer. Checks: `python tools/selftest.py` (no game files needed), `python tools/probe.py <option file> <FL tables> <PES 6 team> <FL team> [out]` (plan, apply, save), `python tools/shot.py ...` and `python tools/shot_kits.py ...` (window screenshots). See `AGENTS.md`.

## Releases
Every push to `main` runs `.github/workflows/release.yml` on Windows: when the version in `pes6stealer/__init__.py` has no release yet, it builds `PES6.Stealer.<version>.exe` with PyInstaller and publishes it with the notes of that version from `CHANGELOG.md`. Each new version adds 0.0.1.

## Credits and licence
- GPL v3. The option file code is a Python port of **PES Editor 6.1.1** (Compulsion) / [PES Editor AIo](https://github.com/javierchileno33/PES-6-Editor--AIo-2027-).
- The layout of FL's player record and competition tables was learned from **FL Mod Studio** (Matozanato and the FL Mod Studio team; free licence, parts MIT) and checked against the data.
- An AI (Claude, by Anthropic) wrote it together with javierchileno33.
