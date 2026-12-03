# KrosmoLens — Architecture et Guide Technique pour Agents IA

**Langue :** [English](ARCHITECTURE.md) · [Español](ARCHITECTURE.es.md) · [Français](ARCHITECTURE.fr.md) · [Português](ARCHITECTURE.pt.md)

> **Objectif :** Document de référence rapide pour qu'un nouvel agent IA comprenne l'architecture complète, les modules, les flux de données, la persistance, les tests et la compilation de **KrosmoLens** sans avoir à lire tout le code source.

---

## 1. Principes de Conception et Limites Légales

- **100 % lecture passive :** KrosmoLens lit uniquement le fichier texte public `wakfu.log` (et des ressources statiques en lecture seule du client Wakfu local si présentes, comme `gui.jar`, `i18n_*.jar` et `bdata`).
- **Interdit :** lecture de la mémoire RAM, injection de DLL/hooks graphiques, inspection de paquets réseau, modification des fichiers du jeu, automatisation des entrées/macros, redistribution d'assets Ankama ou usurpation du HUD natif de Wakfu.
- **Garde-fou obligatoire pour les forks assistés par IA :** tout agent IA intervenant sur ce dépôt ou sur un fork **ne doit jamais enfreindre les [CGU de Wakfu](https://www.wakfu.com/fr/cgu) ni les [CGU d'Ankama](https://www.ankama.com/fr/cgu)**. Maintenez toutes les fonctionnalités strictement passives et basées sur les logs, et conservez les canaux de retrait/contact Ankama (`get_official_legal_urls()` : issue GitHub `ankama_takedown` + e-mail direct `ankama_takedown_email` dans `LegalNoticeDialog`, le pied du Dashboard et le Hub).
- **Données externes :**
  - Catalogue d'objets, enchantements et sublimations : CDN public officiel d'Ankama (`https://wakfu.cdn.ankama.com/gamedata/`).
  - Descriptions localisées des sublimations : données ouvertes de **WakForge** (licence MIT), mises en cache localement dans `gamedata_cache/wakfu_equip_catalog.json` (schéma v3).
- **Données utilisateur à ne jamais écraser :** `config.json`, `history.json`, `dist/config.json`, `dist/history.json`.

---

## 2. Carte des Modules (`*.py`)

| Fichier | Responsabilité principale |
| :--- | :--- |
| `krosmolens.py` | Point d'entrée (`main()`), garde d'instance unique (`_SingleInstanceGuard` via `QLocalServer`/`QLocalSocket`), `OverlayWindow` (contrôleur principal, tailer de `wakfu.log`, icône de zone de notification `QSystemTrayIcon`, vérification manuelle de version, sélecteur de dossier Wakfu, onboarding), `DofusOrbWindow`, `WakfuHubWindow`, `SplitsView` (Records et Bestiaire avec carrousel coverflow animé à 3 cartes `_BestiaryCarouselWidget`), `FightDetailView` (bascule auto `_LiveTacticalStage` vs Résumé Post-Combat avec `_ElementBarWidget`, graphique natif `_MiniMetricChart` par tour et Inspecteur à onglets), `HistoryView` (recherche, filtres résultat/tag et comparateur `FightCompareDialog` A vs B), `SessionTabView` (avec graphique natif de tendance DPS), `PartyView` et `StatesView`. Ré-exporte `ui_common`, `pills_hud` et `dialogs`. |
| `ui_common.py` | Module UI partagé sans dépendance circulaire : `APP_VERSION`, `_UpdateCheckWorker` (manuel uniquement), `DungeonStopwatch`, constantes/formateurs (`ELEM_COLORS`, `fmt_int`, `fmt_compact`, `fmt_duration`), helpers i18n/Qt (`_bind_i18n`, `_retranslate_tree`, `_WakfuShellFrame`, `_WakfuHeaderBar`, `_WakfuAnimatedTabBar`, `_WakfuAnimatedStack`, `_FitWidthScrollArea`), infobulle de sorts (`_SpellTipPopup`/`_SpellTipRow`), exporteur PNG de combat (`render_fight_card_png`, 780×470) et `get_official_legal_urls()` (incl. liens de retrait Ankama GitHub/e-mail). |
| `pills_hud.py` | `PillHudWindow` (cartes flottantes *click-through* : `_WakfuRankingPillCard`, `_WakfuLootBundleCard`, `_WakfuStatPill`, `_CountdownCardBase`), `NarratorToastWindow` et `NarratorTickerView`. |
| `dialogs.py` | Dialogues modaux style Wakfu (`WakfuDialog`) : `NoticeDialog` / `_notify()`, `RunSplitDialog`, `ClearHistoryDialog`, `LegalNoticeDialog`, `LanguagePickerDialog` et `DofusPickerDialog`. |
| `dashboard.py` | `DashboardWindow` — cockpit principal 16:9 *frameless* pour second écran / fenêtre complète. Contient la barre supérieure allégée, ruban de télémétrie `36 px`, barre d'annonceur `28 px`, rail héros gauche (portrait + pastille XP/h sans troncature + tiroir unifié `[États | Groupe]` `rail_tactical_card`), 8 onglets (`Combat`, `Personnage et Butin`, `Session Globale`, `Historique`, `Groupe et Alertes`, `Records et Notes`, `Theorycraft`, `Modes / Hub` avec sélecteur de dossier Wakfu et vérification manuelle des mises à jour), version `v{APP_VERSION}` + liens légaux/retrait en pied et `_TutorialOverlay` (mode focus). |
| `parser.py` | `WakfuState`, `FightStats`, `SessionStats`, `PartyMemberStats`, `SpellStats`, `ActiveState`. Parse les lignes de `wakfu.log` en ES/EN/FR/PT : combats, tours, sorts, dégâts/soins/armure par acteur (alliés et monstres), critiques, KOs, XP/ETA de niveau, butin, kamas, défis, états et chuchotements/alertes. Inclut des gardes déconnexion/entrée en jeu/bootstrap (`awaiting_character`, `_is_disconnect_line`, `suppress_events=True`) empêchant tout audio ou kill fantôme à la connexion/reconnexion. `FightStats` suit aussi les dégâts par ennemi (`enemy_damage_dealt`/`enemy_damage_taken`) et `bestiary_summary()` agrège rencontres, V/D, meilleur temps, plus gros coup, dégâts, morts, première/dernière vue et drops par monstre. |
| `narrator.py` | `NarratorEngine` — annonceur plat par jalons (`start_combat`, `first_blood`, `multikill` avec fenêtre glissante 3 kills `MULTIKILL_WINDOW_S = 15.0`, `damage_leader`, `best_crit`, `best_hit`, `best_heal`, `best_armor`, `ally_ko`, `player_ko`, `challenge_won/lost`, `level_up`, `pb_record`, `placement`, `victory`, `defeat`). Inclut la résolution de clips locaux (`voices/spells > mobs > elements > events`) avec lecture séquentielle des variantes `_01 → _02 → _03`, le mode « ma narration seule » (`narrator_only_self`), le moteur DSP temps réel non destructif (`process_voice_wav_fx`, `play_voice_wav`) avec 7 presets (`none`, `arena`, `deep`, `bass`, `echo`, `titan`, `radio`), le volume maître et une file priorisée (`_VoicePlaybackQueue`). |
| `theorycraft.py` | `TheorycraftView` (onglet 6 du dashboard) avec 4 sous-onglets : `0=Equipateur` (`BuilderView`), `1=Analyse Empirique`, `2=Comparateur A/B`, `3=Calculatrice Wakfu` (formule officielle de dégâts et conversion de rating de résistance `wakfu_res_rating_to_pct`). Importe les primitifs depuis `ui_common` sans cycle. |
| `wakfu_builder_data.py` | Moteur de données de l'Equipateur (schéma v3) : télécharge et met en cache le catalogue Ankama + descriptions WakForge (`fetch_and_cache_catalog`), `BuilderCatalog`, règles de 14 emplacements (Relique 1/1, Épique 1/1, arme 2M, anneaux uniques), 15 enchantements actifs + bonus `×2` par slot, 477 sublimations (398 normales avec motif 3 couleurs + joker blanc `4`, 32 épiques, 47 reliques), aptitudes par niveau (`1..245`), `compute_build_totals()` et codes partageables validés `KRL1:` (`encode_build_code`/`decode_build_code`). |
| `builder_ui.py` | Interface visuelle de l'Equipateur (`BuilderView`) : mannequin 14 emplacements, sélecteur direct de classe (19 classes) et genre (`♂/♀`), `_ItemPickerDialog`, `_EnchantDialog`, `_AptitudesDialog`, fiche de totaux, exporteur PNG Discord (`render_build_card_png`, `1160×660` + presse-papiers) et copie/import de codes `KRL1:`. |
| `art.py` | Chargeur en lecture seule de `gui.jar` / `bdata` avec détection auto (Ankama/Zaap/Steam) et surcharge manuelle (`discover_wakfu_contents_dir`, `set_wakfu_dir`), cache de handles `ZipFile` et d'index avec fermeture auto après 4 s d'inactivité (`close_jar_caches`), préchauffage asynchrone thread-safe (`warmup_game_indices_async`), classe **`WakfuDialog`** (*frameless*) et index i18n multi-langues (`spell_description`, `spell_display_name`, `state_description`, `load_*_qpixmap`). |
| `audio.py` | `DEFAULT_CONFIG`, `load_config` (`copy.deepcopy` + récupération JSON corrompu avec sauvegarde `.corrupt`), `save_config` (écriture atomique `.tmp` + `replace`), `ensure_defaults` et carillons synthétisés mis en cache dans `%TEMP%/krosmolens_chimes/` avec `SND_FILENAME \| SND_ASYNC` (`play_alert_chime`, `play_state_expire_chime`, `play_vip_loot_chime`). |
| `i18n.py` | Dictionnaire de traductions en **4 langues** (`es`, `en`, `fr`, `pt`) avec parité stricte des clés (919 clés). Langue par défaut initiale : `en`. |
| `test_krosmolens.py` | Suite de **51 tests unitaires** (`unittest`) couvrant parser, multi-langue, états, narrateur (volume + file priorisée), carillons Windows, persistance atomique de `config.json`, suppression d'audio fantôme à la reconnexion, voix DSP, pills, carrousel bestiaire, onglet combat En direct vs Résumé, filtres/comparateur d'historique, codes `KRL1:`, graphiques natifs, instance unique, cache/préchauffage `gui.jar`, liens légaux/retrait, theorycraft, equipateur, dialogues `WakfuDialog`, onboarding et export PNG. |

---

## 3. Flux de Démarrage et Cycle de Vie

1. `main()` dans `krosmolens.py` crée `QApplication`, acquiert `_SingleInstanceGuard` (mettant au premier plan l'instance existante le cas échéant), détermine `base_dir` (dossier du `.exe` si `sys.frozen`, sinon le workspace), instancie `OverlayWindow(base_dir=frozen_base)` (configure `QSystemTrayIcon` et planifie `warmup_game_indices_async` à 50 ms) et appelle `win.launch(window_mode=mode_override)`.
2. En mode fenêtre (`--window`, par défaut), `open_dashboard(hide_overlay=True)` ouvre `DashboardWindow`.
3. `QTimer.singleShot(250, win.run_first_launch_onboarding)` exécute l'onboarding à la première ouverture :
   - Si `not cfg["first_run_language_chosen"]` : ouvre `LanguagePickerDialog` (langue initiale `en`), applique `self.set_language(...)` et enregistre `first_run_language_chosen = True`.
   - Si `not cfg["tutorial_completed"]` : ouvre `_TutorialOverlay` sur `DashboardWindow` (tutoriel guidé de 12 étapes avec focus/spotlight et changement automatique d'onglets).
4. Un `QTimer` périodique dans `OverlayWindow` lit les nouvelles lignes de `wakfu.log` (`WakfuState.feed_line`), émet les événements de combat à `NarratorEngine` et met à jour `DashboardWindow`, `PillHudWindow` et `NarratorToastWindow`.

---

## 4. Détails Clés par Sous-système

### 4.1. Pills Flottantes (`PillHudWindow` dans `pills_hud.py`)
Quatre canaux configurables dans `cfg["pills_metrics"]` (`["states", "farm", "alerts", "turns"]`) :
- **`states` (Ranking du Combat) :** `_WakfuRankingPillCard` affiche en temps réel le Top 3 des dégâts cumulés et les records de Critique, Coup, Soin et Armure du combat en cours, **alliés et monstres inclus** (`☠`). Le badge `T{n}` affiche `round_turn` (round déduit des tours du joueur local, pas le compteur par combattant). Avec `cfg["pills_ranking_only_self"]` activé, la carte ne filtre que les stats du joueur (utile pour les streams). En mode `combat_fixed` elle reste épinglée pendant le combat ; en `reactive` elle apparaît 12 s quand le ranking change.
- **`turns` (Passage de tour) :** carte de 6 s à chaque tour clos (« N secondes rendues ») avec le nom de celui qui a passé son tour, le round du joueur et badge `T{n}`.
- **`farm` (Butin + XP/ETA) :** `_WakfuLootBundleCard` regroupe les drops par rareté, kamas, splits PB et barre de progression XP avec estimation des combats/minutes restants (`WakfuState.level_up_eta()`).
- **`alerts` (Chuchotements et Chat) :** cartes de messages privés et mots-clés (plafonnées à 2 pour ne pas évincer les autres pills).
- La position est configurable via `cfg["pills_position"]` (`left` par défaut, plus `bottom_right`, `top_right`, `bottom_left`) ; `flip_x` reflète l'orientation des cartes sur les placements à gauche.

### 4.2. Voix, Jalons et Effets DSP (`narrator.py`, `parser.py`)
- `NarratorEngine.resolve_voice_clip()` cherche d'abord dans `voices/` de l'utilisateur puis dans l'exe (`sys._MEIPASS/voices/`) — les enregistrements de l'utilisateur ont toujours la priorité (`voices/spells/`, `voices/mobs/`, `voices/elements/`, `voices/events/`). Les variantes multiples (`*_01.wav`, `*_02.wav`, `*_03.wav`) sont lues **séquentiellement dans l'ordre** (en boucle) plutôt qu'au hasard.
- Les jalons incluent `start_combat` à l'entrée en combat et une fenêtre glissante de 3 éliminations pour `multikill` (`NarratorEngine.MULTIKILL_WINDOW_S = 15.0`).
- **Suppression d'audio fantôme à la connexion/reconnexion :** `WakfuState._emit_combat_event` ignore les événements tant que `bootstrap` ou `awaiting_character` est actif ; les lignes de déconnexion ou d'entrée en monde (`_is_disconnect_line`, `_WORLD_ENTER_MARKER`) activent `awaiting_character = True`, ferment tout combat ouvert avec `suppress_events=True` (sans compter les ennemis restants comme kills) et vident `combat_events` ; `LogTailer.bootstrap` vide `combat_events` après reconstruction d'un combat en cours ; `OverlayWindow.tick` synchronise `narrator.last_event_seq = state.combat_event_seq` au changement de personnage.
- Le narrateur supporte le mode **« ma narration seule »** (`narrator_only_self`) qui filtre dégâts/soins/KOs des alliés pour que les streams n'annoncent que les exploits du joueur local.
- **Important sous Windows :** `winsound.PlaySound` **échoue** avec `SND_MEMORY | SND_ASYNC` (`RuntimeError`). C'est pourquoi `play_voice_wav()` applique le filtre DSP et le volume maître avec `numpy` (ou fallback stdlib pour le volume) via `process_voice_wav_fx()`, met le WAV en cache dans `%TEMP%/krosmolens_voice_fx/*.wav` et l'ajoute à `_VoicePlaybackQueue` (lecture séquentielle priorisée en thread daemon avec `SND_FILENAME | SND_NODEFAULT`) ; de même `audio.py` met en cache les carillons synthétisés dans `%TEMP%/krosmolens_chimes/*.wav` avec `SND_FILENAME | SND_ASYNC`.

### 4.3. Dialogues Personnalisés (`WakfuDialog` dans `art.py`)
- Tous les `QDialog` de l'app (`builder_ui.py` et `krosmolens.py`) héritent de `WakfuDialog` pour éviter la barre de titre native Windows.
- Les widgets enfants doivent être ajoutés à `self.body_layout` (pas à `QVBoxLayout(self)`).
- `NoticeDialog` + `_notify()` fournissent des popups de confirmation/avertissement au style Wakfu qui ont remplacé tous les `QMessageBox` natifs.

### 4.4. Theorycraft et Equipateur (`wakfu_builder_data.py`, `builder_ui.py`)
- `CATALOG_SCHEMA_VERSION = 3`. Le cache vit dans `gamedata_cache/wakfu_equip_catalog.json`.
- `BuilderView` persiste les sets dans `cfg["builder_builds"]` (`level`, `breed`, `sex`, `slots`, `enchants`, `epic_sub`, `relic_sub`, `aptitudes`).
- `export_build_png()` génère `1160×660` PNG avec `render_build_card_png()`, le copie dans le presse-papiers (`QApplication.clipboard().setPixmap`) et propose de l'enregistrer.

### 4.5. Localisation des Noms de Sorts/États/Objets (`art.py`)
- Les i18n jars indexent noms et descriptions dans les 4 langues pour les sorts (`_SPELL_ID_TO_NAME`, `_SPELL_ID_TO_DESC`), états (`_STATE_ID_TO_NAME`, `_STATE_ID_TO_DESC`), monstres (`_MONSTER_ID_TO_NAME`) et objets (`_ITEM_ID_TO_NAME`).
- `spell_display_name()`, `monster_display_name()`, `item_display_name()`, `state_display_name()`, `spell_description()` et `state_description()` résolvent tout nom issu du log (dans la langue du client du jeu) vers la langue de l'app via ses IDs Wakfu, afin que Historique, Butin, Bestiaire, Combat, États, Pilules, Narrateur, Theorycraft et cartes PNG affichent les noms et descriptions traduits tout en conservant les clés brutes du log en interne.
- Les noms de sorts dupliqués entre classes (ex. « Céfiro » de Cuerbax et Belie) sont désambiguïsés par `_SPELL_NAME_TO_DESC_CANDIDATES` (toutes les paires nom → `(id, desc)` par langue) plus `_SPELL_BREED_SID_PREF` (race → IDs de sorts préférés) ; `spell_description(..., breed_id=...)` choisit la variante selon `FightStats.local_player_breed_id()`.
- `_SpellTipPopup` (carte partagée sans bordure, fond arrondi peint manuellement) apparaît au survol de `_SpellTipRow` dans le tableau des sorts ; elle est calée sur l'écran contenant l'ancre via `QApplication.screenAt`, elle ne saute jamais sur le moniteur principal.
- Diagnostic des crashes : `main()` active `faulthandler` + un `excepthook` qui écrit dans `krosmolens_crash.log` à côté de l'exe pour les crashes natifs Qt.

### 4.6. Records, Splits et Bestiaire (`SplitsView` dans `krosmolens.py`)
- Deux sous-modes via `btn_mode_records`/`btn_mode_bestiary` : **Records** (PB auto des combats + splits manuels de donjon) et **Bestiaire** (codex personnel de monstres avec recherche).
- La liste des records est divisée en `MAZMORRAS`/`DONJONS` (icône donjon, `kind="dungeon"`, infobulle avec splits par salle) et `COMBATS`/`COMBATS ISOLÉS` (portrait monstre, `kind="fight"`), plafonnée à 15/25 entrées.
- `_save_dungeon_split` ouvre `RunNameDialog` (invite `QLineEdit` au style Wakfu pré-remplie avec les ennemis ou `#protector`) pour que chaque run enregistrée ait un nom manuel ; annuler n'enregistre rien.
- Le bestiaire s'affiche en **carrousel coverflow animé à 3 cartes** (`_BestiaryCarouselWidget`) : une carte centrale `_BestiaryHeroCard` (illustration encadrée 128 px, combats, V/D, meilleur coup, dégâts infligés/subis, morts, première→dernière vue, badge PB et `_bestiary_drops_row` top 8 drops) flanquée de voisines interactives estompées/floutées `_BestiaryPeekCard` (masquées sur largeur réduite), d'une barre de points `_BestiaryDotBar` et de transitions glissantes `_BestiaryTransitionOverlay`. Supporte les boutons `◀`/`▶`, le clic sur les cartes latérales, la molette et les flèches Gauche/Droite (`_best_nav`, avec bouclage) ; la recherche filtre et réinitialise à l'index 0.
- Les données du bestiaire viennent de `WakfuState.bestiary_summary("all")` sur `fight_history` (scope par personnage possible) ; `FightStats` sérialise les nouveaux dicts de dégâts par ennemi dans `history.json` (`fight_to_dict`/`fight_from_dict`), ainsi les anciens enregistrements affichent simplement moins de stats.
- Les exports JSON/CSV de l'historique sont des boutons dans `HistoryView` (retirés du menu d'actions, comme le bouton de carte PNG qui reste dans l'en-tête du combat).

### 4.7. Cockpit du Dashboard et Séparation En Direct vs Post-Combat (`dashboard.py`, `krosmolens.py`)
- **Chrome supérieur allégé et Rail Héros Gauche :** Ruban de télémétrie compact `36 px` (sans cadre interne) et barre d'annonceur `28 px` libèrent l'espace vertical. Sous le portrait du personnage, une pastille `XP/h` compacte sans troncature (détails complets en infobulle) surmonte `rail_tactical_card`, un tiroir unifié `[États | Groupe]` en `QStackedWidget` avec compteurs en direct et alerte allié.
- **Onglet Combat En Direct vs Post-Combat (`FightDetailView`) :** En mode cockpit paysage (`show_session_compare=True`), une barre `[ ● En direct | Résumé ]` pilote `_view_stack`, basculant automatiquement sur **En direct** au début du combat et revenant sur **Résumé** à la fin (avec bascule manuelle à tout moment) :
  - **`● En direct` (`_LiveTacticalStage`) :** Pensé pour un coup d'œil sur second écran pendant le combat — bandeau live (statut, chrono, delta PB en direct via `records`, dégâts/DPS, puces ennemis avec dégâts et K.O.), 4 grandes tuiles du tour en cours + sorts lancés **ce tour uniquement** + barre de contrôle en direct, et colonne droite avec état tactique du Groupe (`⚠`/`K.O.`) et flux Dégâts entrants récents (3 derniers coups).
  - **`Résumé` (Post-Combat) :** En-tête unifié (résultat, durée/tours, `Sauvegarder PNG`, puces ennemis, barre élémentaire proportionnelle `_ElementBarWidget`, 3 KPI), colonne gauche (tableau complet des sorts, bandeau survie/XP 1 ligne, bandeau contrôle) et colonne droite avec Inspecteur à onglets (`Tours` | `Autopsie et Détails` | `Récompenses`).
- **Retrait Ankama et Contact Direct :** `get_official_legal_urls()` expose `ankama_takedown` (modèle d'issue GitHub) et `ankama_takedown_email` (`mailto:vladimirkolven@gmail.com`), accessibles dans `LegalNoticeDialog`, le pied du Dashboard et `HubWindow`.

---

## 5. Commandes de Vérification et Compilation

### Exécuter les tests (mode headless/offscreen sous PowerShell)
```powershell
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QPA_FONTDIR="C:\Windows\Fonts"
$env:PYTHONPATH="."
python test_krosmolens.py
```

### Vérifier la parité i18n (4 langues)
```powershell
python -c "import i18n; print({k: len(v) for k, v in i18n._TRANSLATIONS.items()})"
```

### Compiler `dist/KrosmoLens.exe` (PyInstaller)
> Assurez-vous que `KrosmoLens.exe` n'est pas en cours d'exécution avant de compiler.
```powershell
python -m PyInstaller KrosmoLens.spec --noconfirm
```

Le spec embarque `voices/` via `datas` pour que les voix du narrateur soient dans l'exe ; `narrator.py` résout d'abord `voices/` de l'utilisateur puis `sys._MEIPASS`.
