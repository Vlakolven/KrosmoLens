<p align="center">
  <img src="docs/screenshots/krosmolens-logo.png" alt="KrosmoLens" width="760"/>
</p>

# KrosmoLens

**Language:** [English](README.md) · [Español](README.es.md) · [Français](README.fr.md) · [Português](README.pt.md)

**KrosmoLens** (*Krosmoz + Lens*) is a passive combat analytics and session telemetry companion for **Wakfu**, designed to deliver clear real-time metrics without interfering with the official client or impersonating any of its UI elements.

## Screenshots

> Official screenshots will be added to `docs/screenshots/`. This is the general idea of the app for now:

| View | What it shows |
|---|---|
| ![Dashboard](docs/screenshots/Dashboard.png) | Command center: live combat, session, loot, history and the tactical party board |
| ![Pills HUD](docs/screenshots/Pills%20HUD.png) | Floating cards on any of the 4 screen corners (ranking, loot, states, turn passed) |
| ![Theorycraft](docs/screenshots/Theorycraft.png) | Wakfu damage calculator, empirical analysis and build comparator |
| ![Shared Combat PNG](docs/screenshots/Shared%20Combat%20PNG.png) | Shareable combat card exported as PNG (Discord, screenshots, social) |
| ![Shared Theorycraft PNG](docs/screenshots/Shared%20Theorycraft%20PNG.png) | Shareable theorycraft build comparison card exported as PNG |

## 100% Passive Architecture

- **Passive log reading**: only reads new lines from `wakfu.log` (and queries Wakfu's local `.jar`/`bdata` files in read-only mode for icons, descriptions and rarities).
- **Zero memory reading / zero injection**: never reads Wakfu's RAM, injects DLLs or hooks, or intercepts network packets.
- **Zero automation**: sends no input to the game and performs no actions on your behalf.
- **No native HUD impersonation**: does not display live HP, AP, MP, WP or armor, nor replace official client windows.
- **100% local**: sends no telemetry or data to any server. Everything stays in `config.json` and `history.json` on your machine.

## Main features

- **Live combat & autopsy**: total damage, DPS, per-element breakdown (including Light sub-elements), spell table with official descriptions and game icons, interactive turn-by-turn timeline and incoming damage autopsy.
- **Tactical party board**: each ally's status (alive/KO, active states, damage taken, healing received, armor) with automatic tank/support/DPS tips — always visible on the side rail without switching tabs.
- **Floating pills HUD**: cards on any of the 4 screen corners with damage ranking, loot with official rarity, critical states and turn-passed alerts. Individually toggleable channels, automatic mirrored layout, "my damage only" mode for streams.
- **Combat narrator**: voice and subtitle announcements for events (first blood, multikill, crits, KOs, victory/defeat, PB), with a "my narration only" switch and anti-spam.
- **Loot & rarities**: drops grouped with official icons and real rarity looked up in the game's static data, minimum-rarity filter and a farming goal with XP ETA.
- **Persistent history**: completed fights saved between sessions per character, with date-range or full clearing.
- **Multi-character & Global Session**: automatic character switching, per-character stats and account-wide totals (Kamas, drops, challenges, personal bestiary).
- **Theorycraft**: damage calculator using the official Wakfu formula, empirical analysis of your real fights, build comparator and custom labels.
- **4 full languages (ES / EN / FR / PT)**: live-translated UI and log parsing in all four client languages.
- **Customizable Dofus emblem**: all 6 Primordial Dofuses for the floating button, taskbar and Windows shortcut.
- **Guided tutorial**: a 12-step walkthrough explaining every tab and feature on first launch.

## How to run KrosmoLens

### Option A — No `.exe` (from source with Python)

Requirements: Python 3.10+ (`pip install -r requirements.txt`).

- **Double-click, no console**: open `KrosmoLens.pyw` or run `Start_KrosmoLens.bat`.
- **From terminal**:

```powershell
pip install -r requirements.txt
python krosmolens.py            # Starts in Overlay / HUB mode
python krosmolens.py --window   # Opens directly in Command Center mode (2nd screen)
```

### Option B — Windows executable (`.exe`)

Download `KrosmoLens.exe` from [Releases](../../releases) (no Python required).

To build it yourself:

```powershell
pip install -r requirements.txt
pip install pyinstaller
python -m PyInstaller KrosmoLens.spec --noconfirm
```

### Automated tests

```powershell
python test_krosmolens.py
```

## Project structure

| File | Role |
|---|---|
| `krosmolens.py` | Main window, overlay, pills HUD, all UI modules |
| `parser.py` | `wakfu.log` parser: fights, turns, damage, states, drops |
| `dashboard.py` | Command center (full window / 2nd screen) |
| `art.py` | Icons, portraits and official texts read from Wakfu jars |
| `theorycraft.py` | Damage calculator and empirical analysis |
| `narrator.py` / `audio.py` | Voice/subtitle narrator and sound alerts |
| `i18n.py` | UI translations (ES/EN/FR/PT) |
| `builder_ui.py` + `wakfu_builder_data.py` | Build equipper |
| `test_krosmolens.py` | Test suite |

## Legal Notice

**Wakfu**, **Dofus**, the **Krosmoz** universe and all of their icons, illustrations, flags, class emblems, portraits and graphic assets are the exclusive property of **Ankama Games**. KrosmoLens is an external, free, open-source community tool, **with no official affiliation** to Ankama.

KrosmoLens is **100% passive and read-only**: it never reads game memory, injects code, modifies client files, automates input, or sends data to any server. Game graphics are read exclusively from the user's own local Wakfu installation, in read-only mode, without redistribution.

Use of third-party tools is the user's own responsibility under the current [Wakfu Terms of Use (CGU)](https://www.wakfu.com/en/cgu) and [Ankama Terms](https://www.ankama.com/en/tou). If Ankama requests changes or disapproves any feature, users must always follow Ankama's official guidelines.

> [!IMPORTANT]
> **Forking or modifying with AI agents:** If you fork, extend or maintain KrosmoLens using an AI coding agent, make sure the agent strictly respects the [Wakfu Terms of Use (CGU)](https://www.wakfu.com/en/cgu) and [Ankama Terms](https://www.ankama.com/en/tou). Do **not** let an AI add RAM/memory reading, DLL/graphics injection, network packet sniffing, client file modification, input automation/macros, redistribution of Ankama assets, or impersonation of Wakfu's native HUD. Have the agent read [ARCHITECTURE.md](ARCHITECTURE.md) and [LEGAL.md](LEGAL.md) first so every new feature remains 100% passive and log-based.

See the full legal notice in [LEGAL.md](LEGAL.md).

---

*Made with ❤️ for the Wakfu community.*
