# Kulturspiel

A single-player, turn-based **cult-management card game** built in Python with
[pygame](https://www.pygame.org/). You lead a secret cult: draw cards each round,
spend and convert resources, keep public **suspicion** low, survive police raids
and other dangers, and gather what you need to summon your dark god — all rendered
with hand-written procedural graphics (no image assets).

> ⚠️ **Unofficial, non-commercial fan project.** Kulturspiel is an original
> reimplementation *inspired by* the mobile game **Underhand**. It is **not**
> affiliated with, endorsed by, or connected to Underhand's creators or
> publishers. It shares only the general *idea and mechanics* of a solo
> cult-management card game — game mechanics are not protected by copyright.
> It contains **no assets, artwork, or text from Underhand**: every graphic is
> generated procedurally in code and every line of text is original. See
> [LICENSE](LICENSE) for the full terms and a good-faith takedown notice.

---

## Features

- **Solo card game** with resource conversion, escalating dangers, and a god to summon.
- **Seven resources** — Money, Cultist, Supplies, Knowledge, Contacts, Relic, and the ever-present **Suspicion**.
- **Multiple playable characters**, each with their own starting conditions and twists.
- **Fully procedural rendering** — cards, effects, shatter/particle animations, and UI are all drawn in code; no external image or font files are bundled.
- **Trilingual** — the whole game can be switched between **German, English, and Spanish** at runtime.
- **Interactive tutorial**, highscores (tamper-checked), and save/load.

## Run it

### Windows (no Python needed)

Download and run [`dist/Kulturspiel.exe`](dist/Kulturspiel.exe). It is a single,
self-contained file. Player data (saves, highscores, settings) is created under
`%APPDATA%\Kulturspiel` — nothing is written next to the executable.

### From source (any platform)

Requires **Python 3.9+**.

```bash
pip install -r requirements.txt
python kulturspiel.py
```

When run as a script, saves and settings live next to the source files. The
default language can also be changed in the in-game **Options** menu.

## Build the executable (Windows)

The simplest way: **double-click `build.bat`**. (One-time setup: `pip install pyinstaller`.)

Or from a terminal:

```powershell
pip install pyinstaller
./build.ps1
```

Either way this rebuilds `dist/Kulturspiel.exe` from all source files. The build
bundles only imported Python modules — no player data and nothing from the
`_dev/` folder.

## Project structure

| Path | What it is |
|------|------------|
| `kulturspiel.py` | Entry point: window, main loop, menus, save/load, highscores. |
| `gamestate.py` | Core game logic and turn state (the largest module). |
| `cards.py` | Card construction and the danger / flag system. |
| `carddata.py` | All card, character, god and resource **data**. |
| `carddata_test.py` | Alternate "TESTVERSION" balance data (only used when `config.TESTVERSION = True`). Despite the name, **not** a unit test. |
| `renderer.py` | All procedural drawing of cards, UI and effects. |
| `sprite.py` / `shatter.py` | Card sprites and the shatter/particle animation. |
| `tutorial.py` | The interactive tutorial. |
| `lang.py` | Translation tables and the `T()` lookup (DE / EN / ES). |
| `config.py` | Constants: colors, layout, card types, debug switches. |
| `settings.py` / `paths.py` | Runtime settings and per-user data locations. |
| `build.bat` / `build.ps1` | Windows one-file build via PyInstaller (`build.bat` = double-click wrapper). |
| `_dev/` | Developer-only tools: smoke test, translation checks, PDF card export, probes. Not needed to play. |

## License

Copyright © 2026. **All rights reserved — non-commercial use only.**
You may run, study and modify the game for private use; commercial use and
publishing derivative works require permission. See [LICENSE](LICENSE).
