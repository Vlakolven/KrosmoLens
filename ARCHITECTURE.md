# KrosmoLens — Architecture & Technical Guide for AI Agents

> **Purpose:** Quick-reference document so any new AI agent can understand the full architecture, modules, data flows, persistence, testing and build process of **KrosmoLens** without reading the entire source code.

**Language:** [English](ARCHITECTURE.md) · [Español](ARCHITECTURE.es.md) · [Français](ARCHITECTURE.fr.md) · [Português](ARCHITECTURE.pt.md)

---

## 1. Design Principles & Legal Boundaries

- **100% passive read-only:** KrosmoLens only reads the public text file `wakfu.log` (and read-only static resources from the local Wakfu client when present, such as `gui.jar`, `i18n_*.jar` and `bdata`).
- **Forbidden:** RAM memory reading, DLL/graphics-hook injection, network packet inspection, game file modification, input automation/macros, redistribution of Ankama assets, or impersonating the native Wakfu HUD.
- **Mandatory guardrail for AI-assisted forks:** Any AI agent working on this repository or a fork **must never violate [Wakfu's Terms of Use (CGU)](https://www.wakfu.com/en/cgu) or [Ankama's Terms of Use](https://www.ankama.com/en/tou)**. Keep all features strictly passive and log-based, and preserve the Ankama takedown/contact links (`get_official_legal_urls()`: `ankama_takedown` GitHub issue + `ankama_takedown_email` direct email in `LegalNoticeDialog`, Dashboard footer and Hub).
- **External data:**
  - Item, enchant and sublimation catalog: official public Ankama CDN (`https://wakfu.cdn.ankama.com/gamedata/`).
  - Localized sublimation descriptions: open data from **WakForge** (MIT license), cached locally in `gamedata_cache/wakfu_equip_catalog.json` (schema v3).
- **User data that must never be overwritten:** `config.json`, `history.json`, `dist/config.json`, `dist/history.json`.

---

## 2. Module Map (`*.py`)

| File | Main responsibility |
| :--- | :--- |
| `krosmolens.py` | Entry point (`main()`), single-instance guard (`_SingleInstanceGuard` via `QLocalServer`/`QLocalSocket`), `OverlayWindow` (main controller, `wakfu.log` tailer, `QSystemTrayIcon`, manual update check, Wakfu folder picker, onboarding), `DofusOrbWindow`, `WakfuHubWindow`, `SplitsView` (Records & Bestiary with animated 3-card coverflow carousel `_BestiaryCarouselWidget`), `FightDetailView` (auto-switching `_LiveTacticalStage` vs Post-Combat Summary with `_ElementBarWidget`, native `_MiniMetricChart` per turn and Tabbed Inspector), `HistoryView` (search, outcome/build-tag filters and `FightCompareDialog` A vs B), `SessionTabView` (with native DPS trend chart), `PartyView` and `StatesView`. Re-exports `ui_common`, `pills_hud` and `dialogs`. |
| `ui_common.py` | Cycle-free shared UI module: `APP_VERSION`, `_UpdateCheckWorker` (manual-only), `DungeonStopwatch`, constants/formatters (`ELEM_COLORS`, `fmt_int`, `fmt_compact`, `fmt_duration`), i18n/Qt helpers (`_bind_i18n`, `_retranslate_tree`, `_WakfuShellFrame`, `_WakfuHeaderBar`, `_WakfuAnimatedTabBar`, `_WakfuAnimatedStack`, `_FitWidthScrollArea`), spell hover tooltip (`_SpellTipPopup`/`_SpellTipRow`), combat PNG exporter (`render_fight_card_png`, 780×470) and `get_official_legal_urls()` (incl. Ankama takedown GitHub/email links). |
| `pills_hud.py` | `PillHudWindow` (click-through floating cards: `_WakfuRankingPillCard`, `_WakfuLootBundleCard`, `_WakfuStatPill`, `_CountdownCardBase`), `NarratorToastWindow` and `NarratorTickerView`. |
| `dialogs.py` | Wakfu-styled modal dialogs (`WakfuDialog`): `NoticeDialog` / `_notify()`, `RunSplitDialog`, `ClearHistoryDialog`, `LegalNoticeDialog`, `LanguagePickerDialog` and `DofusPickerDialog`. |
| `dashboard.py` | `DashboardWindow` — main frameless 16:9 cockpit for second monitor / full window. Contains the streamlined top bar, `36 px` telemetry ribbon, `28 px` announcer bar, left hero rail (portrait + non-truncating XP/h pill + unified `[States | Party]` drawer `rail_tactical_card`), 8 tabs (`Combat`, `Character & Loot`, `Global Session`, `History`, `Party & Alerts`, `Records & Notes`, `Theorycraft`, `Modes / Hub` with Wakfu folder picker and manual update check), `v{APP_VERSION}` + legal/takedown footer links and `_TutorialOverlay` (focus mode). |
| `parser.py` | `WakfuState`, `FightStats`, `SessionStats`, `PartyMemberStats`, `SpellStats`, `ActiveState`. Parses `wakfu.log` lines in ES/EN/FR/PT: fights, turns, spells, damage/heals/armor per actor (allies and monsters), crits, KOs, XP/level-up ETA, loot, kamas, challenges, states and whispers/alerts. Includes disconnect/world-enter/bootstrap guards (`awaiting_character`, `_is_disconnect_line`, `suppress_events=True`) to prevent phantom kills or audio on login/reconnect. `FightStats` also tracks per-enemy damage (`enemy_damage_dealt`/`enemy_damage_taken`) and `bestiary_summary()` aggregates encounters, W/L, best clear, max hit, damage, kills, first/last seen and drops per monster. |
| `narrator.py` | `NarratorEngine` — flat milestone announcer (`start_combat`, `first_blood`, `multikill` with 3-kill `MULTIKILL_WINDOW_S = 15.0` rolling window, `damage_leader`, `best_crit`, `best_hit`, `best_heal`, `best_armor`, `ally_ko`, `player_ko`, `challenge_won/lost`, `level_up`, `pb_record`, `placement`, `victory`, `defeat`). Includes local clip resolution (`voices/spells > mobs > elements > events`) with sequential `_01 → _02 → _03` variant playback, `"my narration only"` filter (`narrator_only_self`), non-destructive real-time DSP engine (`process_voice_wav_fx`, `play_voice_wav`) with 7 presets (`none`, `arena`, `deep`, `bass`, `echo`, `titan`, `radio`), master volume scaling and prioritized playback queue (`_VoicePlaybackQueue`). |
| `theorycraft.py` | `TheorycraftView` (dashboard tab 6) with 4 sub-tabs: `0=Builder` (`BuilderView`), `1=Empirical Analysis`, `2=A/B Comparator`, `3=Wakfu Calculator` (official damage formula and resistance-rating conversion `wakfu_res_rating_to_pct`). Imports shared primitives from `ui_common` without cycles. |
| `wakfu_builder_data.py` | Builder data engine (schema v3): downloads and caches the Ankama catalog + WakForge descriptions (`fetch_and_cache_catalog`), `BuilderCatalog`, 14-slot rules (Relic 1/1, Epic 1/1, 2H weapon, unique rings), 15 active enchants + `×2` bonuses per slot, 477 sublimations (398 normal with 3-color pattern + white wildcard `4`, 32 epics, 47 relics), level aptitudes (`1..245`), `compute_build_totals()` and validated shareable `KRL1:` build codes (`encode_build_code`/`decode_build_code`). |
| `builder_ui.py` | Builder visual interface (`BuilderView`): 14-slot mannequin, direct class (19 classes) and gender (`♂/♀`) selector, `_ItemPickerDialog`, `_EnchantDialog`, `_AptitudesDialog`, totals sheet, Discord PNG exporter (`render_build_card_png`, `1160×660` + clipboard) and `KRL1:` build code copy/import. |
| `art.py` | Read-only loader for `gui.jar` / `bdata` with auto-detection (Ankama/Zaap/Steam) and manual override (`discover_wakfu_contents_dir`, `set_wakfu_dir`), idle-closing `ZipFile` & namelist cache (4 s idle release via `close_jar_caches`), thread-safe async warmup (`warmup_game_indices_async`), the custom **`WakfuDialog`** base class (frameless) and the multi-language i18n index (`spell_description`, `spell_display_name`, `state_description`, `load_*_qpixmap`). |
| `audio.py` | `DEFAULT_CONFIG`, `load_config` (`copy.deepcopy` + corrupt JSON recovery with `.corrupt` backup), `save_config` (atomic `.tmp` + `replace`), `ensure_defaults` and temp-cached synthesized chimes (`%TEMP%/krosmolens_chimes/`, `SND_FILENAME \| SND_ASYNC`: `play_alert_chime`, `play_state_expire_chime`, `play_vip_loot_chime`). |
| `i18n.py` | Translation dictionary in **4 languages** (`es`, `en`, `fr`, `pt`) with strict key parity (919 keys). Initial default language: `en`. |
| `test_krosmolens.py` | Suite of **51 unit tests** (`unittest`) covering parser, multi-language, states, narrator (volume + priority queue), Windows chimes, atomic `config.json` persistence, reconnect phantom-audio suppression, DSP voices, pills, bestiary carousel, live vs post-combat combat tab, history filters/comparator, `KRL1:` build codes, native charts, single-instance guard, `gui.jar` cache/warmup, legal/takedown links, theorycraft, builder, `WakfuDialog` dialogs, onboarding and PNG export. |

---

## 3. Startup Flow & Lifecycle

1. `main()` in `krosmolens.py` creates `QApplication`, acquires `_SingleInstanceGuard` (focusing any already-running instance and exiting), determines `base_dir` (the `.exe` folder if `sys.frozen`, otherwise the workspace), instantiates `OverlayWindow(base_dir=frozen_base)` (setting up `QSystemTrayIcon` and scheduling `warmup_game_indices_async` after 50 ms) and calls `win.launch(window_mode=mode_override)`.
2. In window mode (`--window`, default), `open_dashboard(hide_overlay=True)` opens `DashboardWindow`.
3. `QTimer.singleShot(250, win.run_first_launch_onboarding)` runs first-launch onboarding:
   - If `not cfg["first_run_language_chosen"]`: opens `LanguagePickerDialog` (initial language `en`), applies `self.set_language(...)` and saves `first_run_language_chosen = True`.
   - If `not cfg["tutorial_completed"]`: opens `_TutorialOverlay` over `DashboardWindow` (12-step guided tour with focus/spotlight and automatic tab switching).
4. A periodic `QTimer` in `OverlayWindow` reads new `wakfu.log` lines (`WakfuState.feed_line`), emits combat events to `NarratorEngine`, and refreshes `DashboardWindow`, `PillHudWindow` and `NarratorToastWindow`.

---

## 4. Key Details per Subsystem

### 4.1. Floating Pills (`PillHudWindow` in `pills_hud.py`)
Four configurable channels in `cfg["pills_metrics"]` (`["states", "farm", "alerts", "turns"]`):
- **`states` (Combat Ranking):** `_WakfuRankingPillCard` shows in real time the Top 3 accumulated damage plus Crit, Hit, Heal and Armor records of the current fight, **including allies and monsters** (`☠`). The `T{n}` badge shows `round_turn` (round inferred from the local player's turns, not the per-combatant counter). With `cfg["pills_ranking_only_self"]` enabled the card filters to the player's own stats (useful for streams). In `combat_fixed` mode it stays pinned during the fight; in `reactive` it appears for 12 s when the ranking changes.
- **`turns` (Turn pass):** 6 s card each time a turn closes ("N seconds returned") with who passed turn, the player's round and a `T{n}` badge.
- **`farm` (Loot + XP/ETA):** `_WakfuLootBundleCard` groups drops by rarity, kamas, PB splits and an XP progress bar with fights/minutes remaining estimate (`WakfuState.level_up_eta()`).
- **`alerts` (Whispers & Chat):** private message and keyword cards (capped at 2 so they never evict other pills).
- Position is configurable via `cfg["pills_position"]` (`left` default, plus `bottom_right`, `top_right`, `bottom_left`); `flip_x` mirrors card orientation on left-side placements.

### 4.2. Voices, Milestones & DSP Effects (`narrator.py`, `parser.py`)
- `NarratorEngine.resolve_voice_clip()` searches `.wav` files in the user `voices/` folder first, then in the bundle shipped inside the exe (`sys._MEIPASS/voices/`) — user recordings always take precedence (`voices/spells/`, `voices/mobs/`, `voices/elements/`, `voices/events/`). Multi-variant clips (`*_01.wav`, `*_02.wav`, `*_03.wav`) play **sequentially in order** (wrapping around) rather than randomly.
- Milestones include `start_combat` on fight entry and a 3-kill rolling `multikill` window (`NarratorEngine.MULTIKILL_WINDOW_S = 15.0`).
- **Phantom-audio suppression on connect/reconnect:** `WakfuState._emit_combat_event` skips events while `bootstrap` or `awaiting_character` is active; disconnect and world-enter lines (`_is_disconnect_line`, `_WORLD_ENTER_MARKER`) set `awaiting_character = True`, finalize any open fight with `suppress_events=True` (without counting remaining enemies as kills) and clear `combat_events`; `LogTailer.bootstrap` clears `combat_events` after reconstructing an in-progress fight; `OverlayWindow.tick` syncs `narrator.last_event_seq = state.combat_event_seq` on character switch.
- `NarratorEngine` also supports a **"my narration only"** mode (`narrator_only_self`) that filters ally damage/heals/KOs so streams only announce the local player's feats.
- **Important on Windows:** `winsound.PlaySound` **fails** with `SND_MEMORY | SND_ASYNC` (`RuntimeError`). That is why `play_voice_wav()` applies the DSP filter and master volume with `numpy` (or stdlib fallback for volume) via `process_voice_wav_fx()`, caches the WAV in `%TEMP%/krosmolens_voice_fx/*.wav` and enqueues it on `_VoicePlaybackQueue` (sequential prioritized playback on a daemon thread using `SND_FILENAME | SND_NODEFAULT`); similarly `audio.py` caches synthesized chimes in `%TEMP%/krosmolens_chimes/*.wav` with `SND_FILENAME | SND_ASYNC`.

### 4.3. Custom Dialogs (`WakfuDialog` in `art.py`)
- All app `QDialog`s (`builder_ui.py` and `krosmolens.py`) inherit from `WakfuDialog` to avoid the native Windows title bar.
- Child widgets must be added to `self.body_layout` (not to `QVBoxLayout(self)`).
- `NoticeDialog` + `_notify()` provide Wakfu-styled confirmation/warning popups that replaced all native `QMessageBox` calls.

### 4.4. Theorycraft & Builder (`wakfu_builder_data.py`, `builder_ui.py`)
- `CATALOG_SCHEMA_VERSION = 3`. The cache lives in `gamedata_cache/wakfu_equip_catalog.json`.
- `BuilderView` persists sets in `cfg["builder_builds"]` (`level`, `breed`, `sex`, `slots`, `enchants`, `epic_sub`, `relic_sub`, `aptitudes`).
- `export_build_png()` generates a `1160×660` PNG with `render_build_card_png()`, copies it to the clipboard (`QApplication.clipboard().setPixmap`) and offers to save it.

### 4.5. Spell/State/Item Name Localization (`art.py`)
- The i18n jars index names and descriptions in all 4 languages for spells (`_SPELL_ID_TO_NAME`, `_SPELL_ID_TO_DESC`), states (`_STATE_ID_TO_NAME`, `_STATE_ID_TO_DESC`), monsters (`_MONSTER_ID_TO_NAME`) and items (`_ITEM_ID_TO_NAME`).
- `spell_display_name()`, `monster_display_name()`, `item_display_name()`, `state_display_name()`, `spell_description()` and `state_description()` resolve log-reported names (always in the game client's language) to the app language via their Wakfu IDs, so History, Loot, Bestiary, Combat, States, Pills, Narrator, Theorycraft and PNG cards display translated names/descriptions while internal stats and save keys keep the raw log keys.
- Duplicate spell names across classes (e.g. "Céfiro" for Cuerbax and Belie) are disambiguated by `_SPELL_NAME_TO_DESC_CANDIDATES` (every name → `(id, desc)` pair per language) plus `_SPELL_BREED_SID_PREF` (breed → preferred spell IDs); `spell_description(..., breed_id=...)` picks the variant matching `FightStats.local_player_breed_id()`.
- `_SpellTipPopup` (shared borderless card with a manually painted rounded background) appears on `_SpellTipRow` hover in the spell table; it is clamped to the screen containing the anchor via `QApplication.screenAt`, so it never jumps to the primary monitor.
- Crash diagnostics: `main()` enables `faulthandler` + an `excepthook` writing to `krosmolens_crash.log` next to the exe for native Qt crashes.

### 4.6. Records, Splits & Bestiary (`SplitsView` in `krosmolens.py`)
- Two sub-modes toggled by `btn_mode_records`/`btn_mode_bestiary`: **Records** (auto fight PBs + manual dungeon splits) and **Bestiary** (personal monster codex with search).
- The records list is split into `MAZMORRAS`/`DUNGEONS` (dungeon icon, `kind="dungeon"`, room-split tooltip) and `COMBATES`/`LOOSE FIGHTS` (monster portrait, `kind="fight"`), capped at 15/25 entries.
- `_save_dungeon_split` opens `RunNameDialog` (Wakfu-styled `QLineEdit` prompt pre-filled with enemies or `#protector`) so each saved run gets a manual name; cancelling saves nothing.
- Bestiary renders as an **animated 3-card coverflow carousel** (`_BestiaryCarouselWidget`): a central `_BestiaryHeroCard` (128 px framed monster art, fights, W/L, best hit, damage dealt/taken, kills, first→last seen, PB badge and `_bestiary_drops_row` top 8 drops) flanked by interactive dimmed/blurred `_BestiaryPeekCard` neighbors (auto-hidden on narrow widths), a `_BestiaryDotBar` indicator and `_BestiaryTransitionOverlay` slide transitions. Supports `◀`/`▶` buttons, clicking side peek cards, mouse wheel and Left/Right arrow keys (`_best_nav`, wraps around); search filters and resets to index 0.
- Bestiary data comes from `WakfuState.bestiary_summary("all")` over `fight_history` (per-character scope supported); `FightStats` serializes the new per-enemy damage dicts in `history.json` (`fight_to_dict`/`fight_from_dict`), so old records simply show fewer stats.
- History JSON/CSV exports live as buttons inside `HistoryView` (removed from the actions dropdown, along with the PNG card button which stays in the combat header).

### 4.7. Dashboard Cockpit & Live vs Post-Combat Split (`dashboard.py`, `krosmolens.py`)
- **Streamlined chrome & Left Hero Rail:** Compact `36 px` telemetry ribbon (borderless) and `28 px` narrator bar free vertical space for the cockpit. Below the character portrait, a compact non-truncating XP/h pill (full stats in tooltip) sits above `rail_tactical_card`, a unified `[States | Party]` `QStackedWidget` drawer with live counters and an ally-alert cue.
- **Live vs Post-Combat Combat Tab (`FightDetailView`):** In landscape cockpit mode (`show_session_compare=True`), a `[ ● Live | Summary ]` mode bar drives `_view_stack`, automatically switching to **Live** when a fight starts and back to **Summary** once the fight ends (with manual toggle override at any time):
  - **`● Live` (`_LiveTacticalStage`):** Designed for second-screen glances during combat — live pulse banner (status pill, timer, live PB split delta from `records`, live damage/DPS, enemy chips with dealt damage & KO state), current-turn 4 large KPI tiles + spells cast **this turn only** + live control strip, and a right column with Live Party status (`⚠`/`K.O.`) and Recent Incoming Danger feed (last 3 hits).
  - **`Summary` (Post-Combat):** Unified Hero Header (status, duration/turns, `Save PNG`, enemy chips, proportional `_ElementBarWidget`, 3 KPIs), left column (full spell table, 1-line survival/XP strip, control banner) and right column Tabbed Inspector (`Turns` | `Autopsy & Details` | `Rewards`).
- **Ankama Takedown & Direct Contact:** `get_official_legal_urls()` provides `ankama_takedown` (GitHub issue template) and `ankama_takedown_email` (`mailto:vladimirkolven@gmail.com`), surfaced in `LegalNoticeDialog`, the Dashboard footer and `HubWindow`.

---

## 5. Verification & Build Commands

### Run tests (headless/offscreen mode in PowerShell)
```powershell
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QPA_FONTDIR="C:\Windows\Fonts"
$env:PYTHONPATH="."
python test_krosmolens.py
```

### Check i18n parity (4 languages)
```powershell
python -c "import i18n; print({k: len(v) for k, v in i18n._TRANSLATIONS.items()})"
```

### Build `dist/KrosmoLens.exe` (PyInstaller)
> Make sure `KrosmoLens.exe` is not running before building.
```powershell
python -m PyInstaller KrosmoLens.spec --noconfirm
```

The spec bundles `voices/` via `datas` so narrator voice lines ship inside the exe; `narrator.py` resolves user `voices/` first, then `sys._MEIPASS`.
