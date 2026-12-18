"""Read-only character artwork loader from Wakfu's local gui.jar or custom images."""

from __future__ import annotations

import atexit
import base64
import ctypes
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from PIL import Image
from PyQt5.QtCore import QPoint, QRectF, Qt
from PyQt5.QtGui import (
    QColor,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizeGrip,
    QVBoxLayout,
    QWidget,
)

import i18n

BREED_NAMES: dict[int, str] = {
    1: "Feca",
    2: "Osamodas",
    3: "Anutrof",
    4: "Sram",
    5: "Xelor",
    6: "Zurcarák",
    7: "Aniripsa",
    8: "Yopuka",
    9: "Ocra",
    10: "Sadida",
    11: "Sacrógrito",
    12: "Pandawa",
    13: "Tymador",
    14: "Zobal",
    15: "Uginak",
    16: "Steamer",
    18: "Selotrop",
    19: "Hipermago",
    20: "Belíade",
}

BREED_ROLES: dict[int, tuple[str, ...]] = {
    1: ("Tanque", "Protección", "Glifos"),
    2: ("Invocación", "Apoyo", "Daños"),
    3: ("Botín", "Traba", "Posicionamiento"),
    4: ("Asesino", "Invisibilidad", "Daños"),
    5: ("Control PA", "Teleportación", "Daños"),
    6: ("Daños", "Curas", "Azar"),
    7: ("Curas", "Apoyo", "Marcas"),
    8: ("Daños Melé", "Combos", "Ofensiva"),
    9: ("Distancia", "Alcance", "Control"),
    10: ("Invocación", "Curas", "Protección"),
    11: ("Berserker", "Tanque", "Posicionamiento"),
    12: ("Posicionamiento", "Tanque", "Daños"),
    13: ("Bombas", "Zona", "Movilidad"),
    14: ("Daños", "Curas", "Colisión"),
    15: ("Melé", "Persecución", "Traba"),
    16: ("Stasis", "Torretas", "Zona"),
    18: ("Portales", "Movilidad", "Daños"),
    19: ("Runas", "Versátil", "Control"),
    20: ("Daños", "Belaura", "Linajes"),
}

BREED_ELEMENTS: dict[int, tuple[str, ...]] = {
    1: ("Fuego", "Agua", "Tierra"),
    2: ("Fuego", "Tierra", "Aire"),
    3: ("Agua", "Tierra", "Fuego"),
    4: ("Fuego", "Agua", "Aire"),
    5: ("Fuego", "Agua", "Aire"),
    6: ("Fuego", "Agua", "Tierra"),
    7: ("Fuego", "Agua", "Aire"),
    8: ("Fuego", "Tierra", "Aire"),
    9: ("Fuego", "Tierra", "Aire"),
    10: ("Agua", "Tierra", "Aire"),
    11: ("Fuego", "Tierra", "Aire"),
    12: ("Fuego", "Agua", "Tierra"),
    13: ("Fuego", "Tierra", "Aire"),
    14: ("Fuego", "Agua", "Aire"),
    15: ("Agua", "Tierra", "Aire"),
    16: ("Fuego", "Tierra", "Stasis"),
    18: ("Agua", "Tierra", "Aire"),
    19: ("Fuego", "Agua", "Tierra", "Aire", "Luz"),
    20: ("Fuego", "Agua", "Tierra", "Aire", "Luz"),
}

_ART_CACHE: dict[tuple[AnyKey, ...], Image.Image | None] = {}
_QPIXMAP_CACHE: dict[tuple[str, int, str | None], QPixmap | None] = {}
_TEXTURE_QPIXMAP_CACHE: dict[tuple[str, str | None, str], QPixmap | None] = {}
_DATA_URI_CACHE: dict[tuple[str, int, str | None], str] = {}
_I18N_INDEX_KEY: tuple[str, str] | None = None
_SPELL_NAME_TO_ID: dict[str, str] = {}
_SPELL_NAME_TO_SID: dict[str, str] = {}
_SPELL_ID_TO_NAME: dict[str, dict[str, str]] = {}
_SPELL_ID_TO_DESC: dict[str, dict[str, str]] = {}
_SPELL_NAME_TO_DESC: dict[str, dict[str, str]] = {}
_SPELL_NAME_TO_DESC_CANDIDATES: dict[str, dict[str, list[tuple[str, str]]]] = {}
# Per-breed preferred spell IDs for names shared across classes (breed_id -> sids).
_SPELL_BREED_SID_PREF: dict[int, frozenset[str]] = {
    20: frozenset({"8655"}),  # Belie: prefer its own "Céfiro" over Cuerbax's
}
_STATE_NAME_TO_ID: dict[str, str] = {}
_STATE_ID_TO_NAME: dict[str, dict[str, str]] = {}
_STATE_ID_TO_DESC: dict[str, dict[str, str]] = {}
_STATE_NAME_TO_DESC: dict[str, dict[str, str]] = {}
_MONSTER_NAME_TO_ID: dict[str, int] = {}
_MONSTER_NAME_TO_IDS: dict[str, list[int]] = {}
_MONSTER_ID_TO_NAME: dict[str, dict[int, str]] = {}
_ITEM_NAME_TO_IDS: dict[str, list[int]] = {}
_ITEM_ID_TO_NAME: dict[str, dict[int, str]] = {}
_BREED_NAMES_BY_LANG: dict[str, dict[int, str]] = {}
_BREED_TITLES_BY_LANG: dict[str, dict[int, str]] = {}
_BREED_DESCS_BY_LANG: dict[str, dict[int, str]] = {}
_BDATA_INDEX_KEY: tuple[str, str] | None = None
_MONSTER_ID_TO_ICON_PATH: dict[int, str] = {}
_MONSTER_ID_TO_GFX: dict[int, int] = {}
_MONSTER_ID_TO_TIER: dict[int, str] = {}
_ITEM_ID_TO_GFX: dict[int, int] = {}
_ITEM_ID_TO_RARITY: dict[int, int] = {}
_MONSTER_CDN_URL_TMPL = "https://static.ankama.com/wakfu/portal/game/monster/200/{gfx}.png"
_MONSTER_CDN_MAX_BYTES = 512 * 1024
_MONSTER_CDN_ENABLED: bool = True
_MONSTER_CACHE_DIR: Path | None = None
_MONSTER_CDN_LOCK = threading.RLock()
_MONSTER_CDN_INFLIGHT: set[int] = set()
_MONSTER_CDN_FAILED: set[int] = set()
_MONSTER_CDN_POOL: ThreadPoolExecutor | None = None
_MONSTER_CDN_LISTENERS: list[Callable[[int], None]] = []
_MONSTER_CDN_FETCHER: Callable[[int], bytes | None] | None = None
AnyKey = str | int | None

# Official Wakfu ItemBinaryData rarity codes -> (i18n key, Wakfu rarity hex color)
ITEM_RARITY_META: dict[int, tuple[str, str]] = {
    0: ("rarity_0", "#9ea6b0"),
    1: ("rarity_1", "#dedad0"),
    2: ("rarity_2", "#4cd45c"),
    3: ("rarity_3", "#f28c28"),
    4: ("rarity_4", "#f2d144"),
    5: ("rarity_5", "#d966ff"),
    6: ("rarity_6", "#4bd6f0"),
    7: ("rarity_7", "#ff6ec7"),
    10: ("rarity_10", "#b0b7c2"),
}

LANG_FLAG_PATHS: dict[str, str] = {
    "es": "lang/ES.tga",
    "en": "lang/EN.tga",
    "fr": "lang/FR.tga",
    "pt": "lang/PT.tga",
}

_GAME_ICONS: dict[str, tuple[str, bool]] = {
    "elem_fuego": ("miscellaneous/elements/FIRE.tga", False),
    "elem_agua": ("miscellaneous/elements/WATER.tga", False),
    "elem_tierra": ("miscellaneous/elements/EARTH.tga", False),
    "elem_aire": ("miscellaneous/elements/AIR.tga", False),
    "elem_luz": ("miscellaneous/elements/LIGHT.tga", False),
    "elem_stasis": ("miscellaneous/elements/STASIS.tga", False),
    "elem_neutral": ("miscellaneous/elements/PHYSICAL.tga", False),
    "hp": ("miscellaneous/characteristics/HP.tga", False),
    "armor": ("miscellaneous/characteristics/ARMOR.tga", False),
    "heal": ("miscellaneous/characteristics/HEAL_IN_PERCENT.tga", False),
    "block": ("miscellaneous/characteristics/BLOCK.tga", False),
    "damage": ("miscellaneous/characteristics/FINAL_DMG_IN_PERCENT.tga", False),
    "crit": ("miscellaneous/characteristics/CRITICAL_BONUS.tga", False),
    "stat_ap": ("miscellaneous/characteristics/AP.tga", False),
    "stat_mp": ("miscellaneous/characteristics/MP.tga", False),
    "stat_wp": ("miscellaneous/characteristics/WP.tga", False),
    "stat_range": ("miscellaneous/characteristics/RANGE.tga", False),
    "stat_crit_pct": ("miscellaneous/characteristics/FEROCITY.tga", False),
    "stat_control": ("miscellaneous/characteristics/LEADERSHIP.tga", False),
    "stat_elem": ("miscellaneous/characteristics/DMG_IN_PERCENT.tga", False),
    "stat_dist": ("miscellaneous/characteristics/RANGED_DMG.tga", False),
    "stat_melee": ("miscellaneous/characteristics/MELEE_DMG.tga", False),
    "stat_rear": ("miscellaneous/characteristics/BACKSTAB_BONUS.tga", False),
    "stat_berserk": ("miscellaneous/characteristics/BERSERK_DMG.tga", False),
    "stat_res": ("miscellaneous/characteristics/RES_IN_PERCENT.tga", False),
    "stat_res_fire": ("miscellaneous/characteristics/RES_FIRE_PERCENT.tga", False),
    "stat_res_water": ("miscellaneous/characteristics/RES_WATER_PERCENT.tga", False),
    "stat_res_earth": ("miscellaneous/characteristics/RES_EARTH_PERCENT.tga", False),
    "stat_res_air": ("miscellaneous/characteristics/RES_AIR_PERCENT.tga", False),
    "stat_res_crit": ("miscellaneous/characteristics/CRITICAL_RES.tga", False),
    "stat_res_rear": ("miscellaneous/characteristics/RES_BACKSTAB.tga", False),
    "stat_dodge": ("miscellaneous/characteristics/DODGE.tga", False),
    "stat_lock": ("miscellaneous/characteristics/TACKLE.tga", False),
    "stat_init": ("miscellaneous/characteristics/INIT.tga", False),
    "stat_will": ("miscellaneous/characteristics/WILLPOWER.tga", False),
    "stat_wis": ("miscellaneous/characteristics/WISDOM.tga", False),
    "stat_pp": ("miscellaneous/characteristics/PROSPECTION.tga", False),
    "stat_armor_given": ("miscellaneous/characteristics/ARMOR_GIVEN.tga", False),
    "stat_armor_recv": ("miscellaneous/characteristics/ARMOR_RECEIVED.tga", False),
    "sword": ("theme/images/pictos/Icon-Sword.tga", True),
    "hourglass": ("theme/images/pictos/Icon-Hourglass.tga", True),
    "dungeon": ("theme/images/pictos/Icon-Dungeon.tga", True),
    "kamas": ("theme/images/pictos/Icon-Kamas.tga", True),
    "xp": ("theme/images/pictos/Icon-XP.tga", True),
    "skull": ("theme/images/pictos/Icon-MonsterSkull.tga", True),
    "trophy": ("theme/images/pictos/Icon-Exploits.tga", True),
    "challenge": ("miscellaneous/monstersDifficulty/challenge.tga", False),
    "recycle": ("theme/images/pictos/Icon-Recycle.tga", True),
    "book": ("theme/images/pictos/Icon-Book.tga", True),
    "spell": ("theme/images/pictos/Icon-Spell.tga", True),
    "timeline": ("theme/images/pictos/Icon-Timeline.tga", True),
    "lock": ("theme/images/pictos/Icon-Locked.tga", True),
    "unlock": ("theme/images/pictos/Icon-Unlocked.tga", True),
    "plus": ("theme/images/pictos/Icon-Plus.tga", True),
    "minus": ("theme/images/pictos/Icon-Minus.tga", True),
    "reset": ("theme/images/pictos/Icon-Reset.tga", True),
    "close": ("theme/images/pictos/X-1.tga", True),
    "bell": ("theme/images/pictos/Icon-Star.tga", True),
    "battle": ("theme/images/pictos/Icon-Battle.tga", True),
    "history": ("theme/images/pictos/Icon-History.tga", True),
    "chest": ("theme/images/pictos/Icon-Chest.tga", True),
    "chat": ("theme/images/pictos/Icon-DialogBubble.tga", True),
    "flag": ("theme/images/pictos/Icon-Flag.tga", True),
    "compass": ("theme/images/pictos/Icon-Compass.tga", True),
    "cog": ("theme/images/pictos/Icon-Cog.tga", True),
    "edit": ("theme/images/pictos/Icon-Edited.tga", True),
    "male": ("theme/images/pictos/Icon-Male.tga", True),
    "female": ("theme/images/pictos/Icon-Female.tga", True),
    "collect": ("theme/images/pictos/Icon-Collect.tga", True),
    "eye": ("theme/images/pictos/Icon-Eye.tga", True),
    "menu": ("theme/images/pictos/Icon-Menu.tga", True),
    "hud_btn_bg": ("theme/images/textures/HudButtonBackground.tga", False),
    "header_small": ("theme/images/textures/HeaderSmall.tga", False),
    "header_medium": ("theme/images/textures/HeaderMedium.tga", False),
    "header_large": ("theme/images/textures/HeaderLarge.tga", False),
    "header_copper": ("theme/images/textures/HeaderMediumCopper.tga", False),
    "header_copper_sm": ("theme/images/textures/HeaderSmallCopper.tga", False),
    "np_window": ("theme/images/textures/NP-window-1.tga", False),
    "np_window_small": ("theme/images/textures/NP-window-DarkSmall.tga", False),
    "ornate_frame": ("theme/images/textures/ornateFrame1.tga", False),
    "preview_base": ("theme/images/textures/PreviewBase.tga", False),
    "timeline_sep": ("theme/images/textures/TimelineSeparator.tga", False),
    "line_sep": ("theme/images/textures/Tex-LineSeparator-1.tga", False),
    "resize_angle": ("theme/images/textures/Resize-Angle.tga", False),
    "win_min": ("appSkin/BtnMinimizeDefault.png", False),
    "win_max": ("appSkin/BtnMaximizeDefault.png", False),
    "win_restore": ("appSkin/BtnRestoreDefault.png", False),
    "win_close": ("appSkin/BtnCloseDefault.png", False),
    "role_damage": ("theme/images/pictos/IconRolesDamage.tga", False),
    "role_heal": ("theme/images/pictos/IconRolesHeal.tga", False),
    "role_protection": ("theme/images/pictos/IconRolesProtection.tga", False),
    "role_support": ("theme/images/pictos/IconRolesSupport.tga", False),
    "role_placement": ("theme/images/pictos/IconRolesPlacement.tga", False),
    "role_movement": ("theme/images/pictos/IconRolesMovement.tga", False),
    "laurels": ("theme/images/pictos/Laurels.tga", False),
    "crown": ("theme/images/pictos/Crown.tga", False),
    "fancy_ornament": ("theme/images/pictos/FancyOrnament.tga", False),
    "dialogue_ornament": ("theme/images/textures/DialogueOrnament.tga", False),
    "dialogue_title": ("theme/images/textures/DialogueTitle.tga", False),
    "achievement_ornament": ("theme/images/textures/AchievementOrnament.tga", False),
    "hero_border": ("theme/images/textures/HeroBorder.tga", False),
    "endturn_engraving": ("theme/images/textures/EndTurnWidgetEngraving.tga", False),
    "eq_ornament": ("theme/images/textures/EQOrnament.tga", False),
    "enchant_deco": ("theme/images/pictos/Enchantment-Decoration-1.tga", False),
    "enchant_deco_2": ("theme/images/pictos/Enchantment-Decoration-2.tga", False),
    "blue_slot_ornament": ("theme/images/textures/BlueSlotOrnament.tga", False),
    "guild_deco": ("theme/images/guildHavenWorldDecorator.tga", False),
    "ally_border": ("theme/images/textures/Ally-Border.tga", False),
    "enemy_border": ("theme/images/textures/Enemy-Border.tga", False),
    "border_spell": ("theme/images/pictos/BorderSpell.tga", False),
    "bellaphone_emeraude": ("theme/images/textures/BellaphoneBorderEmeraude.tga", False),
    "bellaphone_turquoise": ("theme/images/textures/BellaphoneBorderTurquoise.tga", False),
    "bellaphone_pourpre": ("theme/images/textures/BellaphoneBorderPourpre.tga", False),
    "bellaphone_ocre": ("theme/images/textures/BellaphoneBorderOcre.tga", False),
    "bellaphone_ivoire": ("theme/images/textures/BellaphoneBorderIvoire.tga", False),
    "bellaphone_ebene": ("theme/images/textures/BellaphoneBorderEbene.tga", False),
}

_DOFUS_BELLAPHONE_ICON: dict[str, str] = {
    "emeraude": "bellaphone_emeraude",
    "turquoise": "bellaphone_turquoise",
    "pourpre": "bellaphone_pourpre",
    "ocre": "bellaphone_ocre",
    "ivoire": "bellaphone_ivoire",
    "ebene": "bellaphone_ebene",
}

# Strictly the 6 authentic Primordial Dofus textures shipped in gui.jar.
DOFUS_CATALOG: list[tuple[str, str, str, str]] = [
    ("emeraude", "Dofus Esmeralda", "theme/images/textures/Dofus-Emeraude.tga", "#49b879"),
    ("turquoise", "Dofus Turquesa", "theme/images/textures/Dofus-Turquoise.tga", "#35c0d6"),
    ("pourpre", "Dofus Púrpura", "theme/images/textures/Dofus-Pourpre.tga", "#d95c53"),
    ("ocre", "Dofus Ocre", "theme/images/textures/Dofus-Ocre.tga", "#e5b54a"),
    ("ivoire", "Dofus Marfil", "theme/images/textures/Dofus-ivoire.tga", "#ece4cc"),
    ("ebene", "Dofus Ébano", "theme/images/textures/Dofus-Ebene.tga", "#9b6dd8"),
]

_DOFUS_MAP: dict[str, tuple[str, str, str]] = {
    k: (label, rel_path, accent) for k, label, rel_path, accent in DOFUS_CATALOG
}


_CUSTOM_WAKFU_DIR: Path | None = None
_AUTO_WAKFU_CONTENTS_CACHE: Path | None = None


def _normalize_wakfu_contents(candidate: Path | None) -> Path | None:
    """Resolve a user or auto-detected Wakfu path to its `contents` directory containing `gui_jar/gui.jar`."""
    if candidate is None:
        return None
    try:
        p = Path(candidate).expanduser()
    except Exception:
        return None
    probes = (
        p.parent.parent if p.name.lower() == "gui.jar" else p,
        p.parent if p.name.lower() == "gui_jar" else p,
        p,
        p / "contents",
        p / "game" / "contents",
        p / "Wakfu" / "contents",
    )
    seen: set[str] = set()
    for probe in probes:
        key = str(probe).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            if (probe / "gui_jar" / "gui.jar").is_file():
                return probe
        except OSError:
            continue
    return None


def _scan_json_for_wakfu_paths(node: Any, out: list[Path]) -> None:
    stack: list[Any] = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, str) and "wakfu" in cur.lower() and (":\\" in cur or cur.startswith("/")):
            out.append(Path(cur))


def _zaap_candidate_dirs() -> list[Path]:
    """Read Ankama Launcher (Zaap 1 `zaap` / Launcher 2 `zaap2`) settings read-only to discover custom Wakfu install folders."""
    out: list[Path] = []
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return out
    for launcher in ("zaap2", "zaap"):
        base = Path(appdata) / launcher
        if not base.is_dir():
            continue
        cfg_files: list[Path] = [base / "settings", base / "games.json"]
        try:
            cfg_files.extend(sorted(base.glob("repositories/**/release.json")))
        except OSError:
            pass
        for cfg_file in cfg_files:
            if not cfg_file.is_file():
                continue
            try:
                raw = json.loads(cfg_file.read_text(encoding="utf-8", errors="ignore"))
            except Exception:
                continue
            _scan_json_for_wakfu_paths(raw, out)
            # Launcher 2 keeps per-game install folders in games.json -> gameReleases
            releases = raw.get("gameReleases") if isinstance(raw, dict) else None
            if isinstance(releases, dict):
                for key, info in releases.items():
                    if "wakfu" in str(key).lower() and isinstance(info, dict):
                        loc = info.get("installLocation")
                        if isinstance(loc, str) and loc.strip():
                            out.append(Path(loc.strip()))
    return out


def discover_wakfu_contents_dir(custom_dir: str | Path | None = None) -> Path:
    """Locate Wakfu's `contents` directory (custom > Ankama default > Zaap > Steam/common drives)."""
    if custom_dir is not None and str(custom_dir).strip():
        norm = _normalize_wakfu_contents(Path(str(custom_dir).strip()))
        if norm is not None:
            return norm
    if _CUSTOM_WAKFU_DIR is not None:
        return _CUSTOM_WAKFU_DIR

    global _AUTO_WAKFU_CONTENTS_CACHE
    if _AUTO_WAKFU_CONTENTS_CACHE is not None and (
        _AUTO_WAKFU_CONTENTS_CACHE / "gui_jar" / "gui.jar"
    ).is_file():
        return _AUTO_WAKFU_CONTENTS_CACHE

    default_contents = Path(os.path.expandvars(r"%LOCALAPPDATA%\Ankama\Wakfu\contents"))
    candidates: list[Path] = [default_contents]
    candidates.extend(_zaap_candidate_dirs())
    pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    pf64 = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    candidates.extend(
        [
            Path(pf86) / "Steam" / "steamapps" / "common" / "Wakfu",
            Path(pf64) / "Steam" / "steamapps" / "common" / "Wakfu",
            Path(os.path.expandvars(r"%LOCALAPPDATA%\Ankama\zaap\wakfu")),
        ]
    )
    for drive in ("C:", "D:", "E:", "F:"):
        candidates.extend(
            [
                Path(f"{drive}\\Ankama\\Wakfu"),
                Path(f"{drive}\\Games\\Wakfu"),
                Path(f"{drive}\\SteamLibrary\\steamapps\\common\\Wakfu"),
                Path(f"{drive}\\Steam\\steamapps\\common\\Wakfu"),
            ]
        )

    for cand in candidates:
        norm = _normalize_wakfu_contents(cand)
        if norm is not None:
            _AUTO_WAKFU_CONTENTS_CACHE = norm
            return norm
    return default_contents


def set_wakfu_dir(path: str | Path | None) -> Path | None:
    """Set (or clear) a custom Wakfu install folder and reset art caches if it changed."""
    global _CUSTOM_WAKFU_DIR, _AUTO_WAKFU_CONTENTS_CACHE, _I18N_INDEX_KEY, _BDATA_INDEX_KEY
    new_dir: Path | None = None
    if path is not None and str(path).strip():
        new_dir = _normalize_wakfu_contents(Path(str(path).strip()))
    if new_dir == _CUSTOM_WAKFU_DIR:
        return _CUSTOM_WAKFU_DIR
    with _INDEX_LOCK:
        _CUSTOM_WAKFU_DIR = new_dir
        _AUTO_WAKFU_CONTENTS_CACHE = None
        _I18N_INDEX_KEY = None
        _BDATA_INDEX_KEY = None
        _LOADED_I18N_JARS.clear()
        _GUI_ICON_IDS_CACHE.clear()
        _ART_CACHE.clear()
        _QPIXMAP_CACHE.clear()
        _TEXTURE_QPIXMAP_CACHE.clear()
        _DATA_URI_CACHE.clear()
        close_jar_caches(clear_names=True)
    return _CUSTOM_WAKFU_DIR


def default_gui_jar_path() -> Path:
    """Return Wakfu's gui.jar path (custom > auto-detected Ankama/Zaap/Steam > Windows default)."""
    return discover_wakfu_contents_dir() / "gui_jar" / "gui.jar"


def default_i18n_jar_path(lang: str | None = None) -> Path:
    """Return the Wakfu i18n_<lang>.jar path on Windows, falling back to i18n_es.jar."""
    code = i18n.normalize_lang(lang or i18n.get_language())
    i18n_dir = default_gui_jar_path().parent.parent / "i18n"
    cand = i18n_dir / f"i18n_{code}.jar"
    if cand.is_file():
        return cand
    return i18n_dir / "i18n_es.jar"


def default_i18n_es_jar_path() -> Path:
    """Return the default Ankama Wakfu i18n_es.jar path on Windows."""
    return default_i18n_jar_path("es")


def default_bdata_dir() -> Path:
    """Return the default Ankama Wakfu static bdata directory on Windows."""
    return default_gui_jar_path().parent.parent / "bdata"


def breed_name(breed_id: int | None, lang: str | None = None) -> str:
    """Return localized class name for a Wakfu breed ID."""
    if breed_id is None:
        return ""
    code = i18n.normalize_lang(lang or i18n.get_language())
    names_for_lang = _BREED_NAMES_BY_LANG.get(code)
    if names_for_lang and breed_id in names_for_lang:
        return names_for_lang[breed_id]
    g_jar = default_gui_jar_path()
    i_jar = default_i18n_jar_path(code)
    if g_jar.is_file() and i_jar.is_file():
        _ensure_i18n_index(g_jar, i_jar)
        names_for_lang = _BREED_NAMES_BY_LANG.get(code)
        if names_for_lang and breed_id in names_for_lang:
            return names_for_lang[breed_id]
    return BREED_NAMES.get(breed_id, i18n.tr("class_fallback_title", name=f"#{breed_id}"))


_JAR_LOCK = threading.RLock()
_INDEX_LOCK = threading.RLock()
_JAR_HANDLES: dict[str, tuple[int, zipfile.ZipFile]] = {}
_JAR_NAMES_CACHE: dict[tuple[str, int], frozenset[str]] = {}
_JAR_IDLE_TIMER: threading.Timer | None = None
_JAR_IDLE_CLOSE_S = 4.0
_JAR_MAX_OPEN = 6


def _is_temp_path(p: Path) -> bool:
    try:
        return str(p.resolve()).lower().startswith(str(Path(tempfile.gettempdir()).resolve()).lower())
    except OSError:
        return False


def close_jar_caches(clear_names: bool = False) -> None:
    """Close any cached read-only ZipFile handles so Wakfu updates never hit file locks."""
    global _JAR_IDLE_TIMER
    with _JAR_LOCK:
        if _JAR_IDLE_TIMER is not None:
            _JAR_IDLE_TIMER.cancel()
            _JAR_IDLE_TIMER = None
        for _mtime, zf in _JAR_HANDLES.values():
            try:
                zf.close()
            except Exception:
                pass
        _JAR_HANDLES.clear()
        if clear_names:
            _JAR_NAMES_CACHE.clear()


atexit.register(close_jar_caches)


def _schedule_jar_idle_close() -> None:
    global _JAR_IDLE_TIMER
    if _JAR_IDLE_TIMER is not None:
        _JAR_IDLE_TIMER.cancel()
    t = threading.Timer(_JAR_IDLE_CLOSE_S, close_jar_caches)
    t.daemon = True
    t.start()
    _JAR_IDLE_TIMER = t


def _get_open_jar(jar: Path) -> tuple[zipfile.ZipFile, int, bool] | None:
    """Return `(ZipFile, mtime_ns, close_after)` reusing cached handles for non-temp jars."""
    try:
        mtime = int(jar.stat().st_mtime_ns)
    except OSError:
        return None
    if _is_temp_path(jar):
        return zipfile.ZipFile(jar, "r"), mtime, True
    key = str(jar)
    cur = _JAR_HANDLES.get(key)
    if cur is not None:
        cur_mtime, cur_zf = cur
        if cur_mtime == mtime and cur_zf.fp is not None:
            _schedule_jar_idle_close()
            return cur_zf, mtime, False
        try:
            cur_zf.close()
        except Exception:
            pass
        _JAR_HANDLES.pop(key, None)
    if len(_JAR_HANDLES) >= _JAR_MAX_OPEN:
        old_key, (_old_m, old_zf) = next(iter(_JAR_HANDLES.items()))
        _JAR_HANDLES.pop(old_key, None)
        try:
            old_zf.close()
        except Exception:
            pass
    zf = zipfile.ZipFile(jar, "r")
    _JAR_HANDLES[key] = (mtime, zf)
    _schedule_jar_idle_close()
    return zf, mtime, False


def _jar_namelist(jar: Path) -> frozenset[str]:
    """Return cached frozenset of archive entry names for `jar` (validated by mtime)."""
    if not jar.is_file():
        return frozenset()
    try:
        mtime = int(jar.stat().st_mtime_ns)
    except OSError:
        return frozenset()
    nkey = (str(jar), mtime)
    with _JAR_LOCK:
        cached = _JAR_NAMES_CACHE.get(nkey)
        if cached is not None:
            return cached
        res = _get_open_jar(jar)
        if res is None:
            return frozenset()
        zf, _m, close_after = res
        try:
            names = frozenset(zf.namelist())
        except Exception:
            names = frozenset()
        finally:
            if close_after:
                zf.close()
        if not close_after:
            _JAR_NAMES_CACHE[nkey] = names
        return names


def _read_jar_entry(jar: Path, entry: str) -> bytes | None:
    """Read raw bytes of a single archive entry using the idle-closing ZipFile cache."""
    if not jar.is_file():
        return None
    with _JAR_LOCK:
        res = _get_open_jar(jar)
        if res is None:
            return None
        zf, _m, close_after = res
        try:
            return zf.read(entry)
        except Exception:
            return None
        finally:
            if close_after:
                zf.close()


def _read_jar_image(jar: Path, candidates: tuple[str, ...]) -> Image.Image | None:
    if not jar.is_file():
        return None
    try:
        names = _jar_namelist(jar)
        for entry in candidates:
            if entry in names:
                raw = _read_jar_entry(jar, entry)
                if raw is not None:
                    return Image.open(io.BytesIO(raw)).convert("RGBA")
    except Exception:
        return None
    return None


def _read_custom_image(custom_path: str, base_dir: Path | None) -> Image.Image | None:
    clean_custom = (custom_path or "").strip()
    if not clean_custom:
        return None
    p = Path(clean_custom)
    if not p.is_absolute() and base_dir is not None:
        p = Path(base_dir) / p
    cache_key = ("custom", str(p))
    if cache_key not in _ART_CACHE:
        if p.is_file():
            try:
                _ART_CACHE[cache_key] = Image.open(p).convert("RGBA")
            except Exception:
                _ART_CACHE[cache_key] = None
        else:
            _ART_CACHE[cache_key] = None
    return _ART_CACHE[cache_key]


def load_character_art(
    breed_id: int | None,
    sex: int = 0,
    custom_path: str = "",
    base_dir: Path | None = None,
    jar_path: Path | None = None,
) -> Image.Image | None:
    """Load character illustration from a custom image or Wakfu's gui.jar (read-only)."""
    custom_img = _read_custom_image(custom_path, base_dir)
    if custom_img is not None:
        return custom_img

    if breed_id is None:
        return None

    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    sex_bit = 1 if sex else 0
    cache_key = ("jar_sheet", str(jar), int(breed_id), sex_bit)
    if cache_key not in _ART_CACHE:
        primary = f"breeds/characterSheetIllustrations/{breed_id * 10 + sex_bit}.tga"
        fallback = f"breeds/characterSheetIllustrations/{breed_id * 10}.tga"
        _ART_CACHE[cache_key] = _read_jar_image(jar, (primary, fallback))
    return _ART_CACHE[cache_key]


def _crop_rgba_bbox(img: Image.Image, pad: int = 2) -> Image.Image:
    """Trim transparent margins while preserving a small safety margin."""
    bbox = img.getbbox()
    if bbox is None:
        return img
    left, top, right, bottom = bbox
    return img.crop(
        (
            max(0, left - pad),
            max(0, top - pad),
            min(img.width, right + pad),
            min(img.height, bottom + pad),
        )
    )


def load_full_character_art(
    breed_id: int | None,
    sex: int = 0,
    custom_path: str = "",
    base_dir: Path | None = None,
    jar_path: Path | None = None,
) -> Image.Image | None:
    """Load full-body character illustration from custom image or Wakfu's gui.jar (read-only)."""
    custom_img = _read_custom_image(custom_path, base_dir)
    if custom_img is not None:
        return custom_img

    if breed_id is None:
        return None

    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    sex_bit = 1 if sex else 0
    cache_key = ("jar_full", str(jar), int(breed_id), sex_bit)
    if cache_key not in _ART_CACHE:
        candidates = (
            f"breeds/illustrations/solo/{breed_id * 10 + sex_bit}.tga",
            f"breeds/illustrations/solo/{breed_id * 10}.tga",
            f"breeds/characterChoiceIllustrations/{breed_id * 10 + sex_bit}.tga",
            f"breeds/characterChoiceIllustrations/{breed_id * 10}.tga",
            f"breeds/characterSheetIllustrations/{breed_id * 10 + sex_bit}.tga",
            f"breeds/characterSheetIllustrations/{breed_id * 10}.tga",
        )
        img = _read_jar_image(jar, candidates)
        _ART_CACHE[cache_key] = _crop_rgba_bbox(img, pad=2) if img is not None else None
    return _ART_CACHE[cache_key]


def load_breed_background(
    breed_id: int | None,
    jar_path: Path | None = None,
) -> Image.Image | None:
    """Load official class backdrop mural from Wakfu's gui.jar (read-only)."""
    if breed_id is None:
        return None
    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    cache_key = ("jar_bg", str(jar), int(breed_id))
    if cache_key not in _ART_CACHE:
        candidates = (
            f"breeds/backgrounds/big/{int(breed_id)}.tga",
            f"breeds/backgrounds/small/{int(breed_id)}.tga",
        )
        _ART_CACHE[cache_key] = _read_jar_image(jar, candidates)
    return _ART_CACHE[cache_key]


def load_breed_icon(
    breed_id: int | None,
    jar_path: Path | None = None,
    tint: str | None = None,
) -> Image.Image | None:
    """Load small breed crest icon from Wakfu's gui.jar (read-only), optionally tinted."""
    if breed_id is None:
        return None
    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    norm_tint = tint.lower() if tint else None
    cache_key = ("jar_icon", str(jar), int(breed_id), norm_tint)
    if cache_key not in _ART_CACHE:
        candidates = (
            f"breeds/icons/Hud/{breed_id}.tga",
            f"breeds/icons/small/{breed_id}.tga",
            f"breeds/icons/{breed_id}.tga",
        )
        img = _read_jar_image(jar, candidates)
        if img is not None and norm_tint:
            img = _tint_rgba(img, norm_tint)
        _ART_CACHE[cache_key] = img
    return _ART_CACHE[cache_key]


def pil_to_qpixmap(img: Image.Image) -> QPixmap:
    """Convert a PIL Image cleanly into a detached QPixmap."""
    rgba = img.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimg = QImage(
        data, rgba.width, rgba.height, rgba.width * 4, QImage.Format_RGBA8888
    ).copy()
    return QPixmap.fromImage(qimg)


_LOADED_I18N_JARS: set[tuple[str, str]] = set()
_GUI_ICON_IDS_CACHE: dict[str, tuple[set[str], set[str]]] = {}


def _jar_lang_code(i18n_jar: Path) -> str:
    stem = i18n_jar.stem.lower()
    if stem.startswith("i18n_") and len(stem) >= 7:
        return i18n.normalize_lang(stem[5:7])
    return "es"


def _ensure_i18n_index(gui_jar: Path, i18n_jar: Path) -> None:
    """Index spell/state/monster/item IDs and localized class lore from read-only jars."""
    global _I18N_INDEX_KEY, _SPELL_NAME_TO_ID, _SPELL_NAME_TO_SID, _SPELL_ID_TO_NAME, _SPELL_ID_TO_DESC
    global _SPELL_NAME_TO_DESC, _SPELL_NAME_TO_DESC_CANDIDATES
    global _STATE_NAME_TO_ID, _STATE_ID_TO_NAME, _STATE_ID_TO_DESC, _STATE_NAME_TO_DESC
    global _MONSTER_NAME_TO_ID, _MONSTER_NAME_TO_IDS, _MONSTER_ID_TO_NAME, _ITEM_NAME_TO_IDS, _ITEM_ID_TO_NAME
    global _BREED_NAMES_BY_LANG, _BREED_TITLES_BY_LANG, _BREED_DESCS_BY_LANG
    pair_key = (str(gui_jar), str(i18n_jar))
    if pair_key in _LOADED_I18N_JARS:
        return
    with _INDEX_LOCK:
        if pair_key in _LOADED_I18N_JARS:
            return
        if _I18N_INDEX_KEY is not None and _I18N_INDEX_KEY[0] != str(gui_jar):
            _LOADED_I18N_JARS.clear()
            _SPELL_NAME_TO_ID = {}
            _SPELL_NAME_TO_SID = {}
            _SPELL_ID_TO_NAME = {}
            _SPELL_ID_TO_DESC = {}
            _SPELL_NAME_TO_DESC = {}
            _SPELL_NAME_TO_DESC_CANDIDATES = {}
            _STATE_NAME_TO_ID = {}
            _STATE_ID_TO_NAME = {}
            _STATE_ID_TO_DESC = {}
            _STATE_NAME_TO_DESC = {}
            _MONSTER_NAME_TO_ID = {}
            _MONSTER_NAME_TO_IDS = {}
            _MONSTER_ID_TO_NAME = {}
            _ITEM_NAME_TO_IDS = {}
            _ITEM_ID_TO_NAME = {}
            _BREED_NAMES_BY_LANG = {}
            _BREED_TITLES_BY_LANG = {}
            _BREED_DESCS_BY_LANG = {}
        _I18N_INDEX_KEY = pair_key
        if not gui_jar.is_file() or not i18n_jar.is_file():
            _LOADED_I18N_JARS.add(pair_key)
            return
        lang_code = _jar_lang_code(i18n_jar)
        try:
            g_key = str(gui_jar)
            if g_key not in _GUI_ICON_IDS_CACHE:
                names = _jar_namelist(gui_jar)
                spell_ids = {
                    n[16:-4]
                    for n in names
                    if n.startswith("icons/spells/64/") and n.endswith(".tga")
                }
                state_ids = {
                    n[13:-4]
                    for n in names
                    if n.startswith("icons/states/") and n.endswith(".tga")
                }
                _GUI_ICON_IDS_CACHE[g_key] = (spell_ids, state_ids)
            spell_icon_ids, state_icon_ids = _GUI_ICON_IDS_CACHE[g_key]

            with zipfile.ZipFile(i18n_jar, "r") as z_i18n:
                z_names = z_i18n.namelist()
                preferred = f"texts_{lang_code}.properties"
                prop_name = (
                    preferred
                    if preferred in z_names
                    else next(
                        (
                            n
                            for n in z_names
                            if n.startswith("texts_")
                            and n.endswith(".properties")
                            and "cleaned" not in n
                        ),
                        None,
                    )
                )
                if prop_name is None:
                    _LOADED_I18N_JARS.add(pair_key)
                    return
                raw = z_i18n.read(prop_name).decode("utf-8", errors="replace")

            _index_i18n_properties(raw, lang_code, spell_icon_ids, state_icon_ids)
        except Exception:
            pass
        _LOADED_I18N_JARS.add(pair_key)


def _index_i18n_properties(
    raw: str, lang_code: str, spell_icon_ids: set[str], state_icon_ids: set[str]
) -> None:
    """Populate spell/state/monster/item/breed lookup tables from a decoded properties file."""
    state_pairs: list[tuple[str, str]] = []
    state_descs: dict[str, str] = {}
    spell_names: dict[str, str] = {}
    spell_descs: dict[str, str] = {}
    b_names = _BREED_NAMES_BY_LANG.setdefault(lang_code, {})
    b_titles = _BREED_TITLES_BY_LANG.setdefault(lang_code, {})
    b_descs = _BREED_DESCS_BY_LANG.setdefault(lang_code, {})
    lang_state_desc = _STATE_NAME_TO_DESC.setdefault(lang_code, {})
    lang_spell_desc = _SPELL_NAME_TO_DESC.setdefault(lang_code, {})
    lang_spell_desc_cands = _SPELL_NAME_TO_DESC_CANDIDATES.setdefault(lang_code, {})
    lang_spell_id_desc = _SPELL_ID_TO_DESC.setdefault(lang_code, {})
    lang_state_id_name = _STATE_ID_TO_NAME.setdefault(lang_code, {})
    lang_state_id_desc = _STATE_ID_TO_DESC.setdefault(lang_code, {})
    lang_monster_id_name = _MONSTER_ID_TO_NAME.setdefault(lang_code, {})
    lang_item_id_name = _ITEM_ID_TO_NAME.setdefault(lang_code, {})

    for ln in raw.splitlines():
        if ln.startswith("content.3."):
            eq = ln.find("=")
            if eq > 10:
                sid = ln[10:eq]
                raw_name = ln[eq + 1 :].strip()
                sname = raw_name.lower()
                if sname:
                    spell_names[sid] = sname
                    _SPELL_ID_TO_NAME.setdefault(lang_code, {}).setdefault(sid, raw_name)
                    _SPELL_NAME_TO_SID.setdefault(sname, sid)
                    if sid in spell_icon_ids:
                        _SPELL_NAME_TO_ID.setdefault(sname, sid)
        elif ln.startswith("content.4."):
            eq = ln.find("=")
            if eq > 10:
                sid = ln[10:eq]
                sdesc = ln[eq + 1 :].strip().replace("\\n", " ")
                if sdesc:
                    spell_descs[sid] = sdesc
                    lang_spell_id_desc.setdefault(sid, sdesc)
        elif ln.startswith("content.7."):
            eq = ln.find("=")
            if eq > 10:
                mid = ln[10:eq]
                if mid.isdigit():
                    raw_mname = ln[eq + 1 :].strip()
                    mname = raw_mname.lower()
                    if mname:
                        mid_i = int(mid)
                        _MONSTER_NAME_TO_ID.setdefault(mname, mid_i)
                        mids_list = _MONSTER_NAME_TO_IDS.setdefault(mname, [])
                        if mid_i not in mids_list:
                            mids_list.append(mid_i)
                        lang_monster_id_name.setdefault(mid_i, raw_mname)
        elif ln.startswith("content.8."):
            eq = ln.find("=")
            if eq > 10:
                sid = ln[10:eq]
                raw_st = ln[eq + 1 :].strip()
                st_name = raw_st.lower()
                if st_name:
                    state_pairs.append((sid, st_name))
                    lang_state_id_name.setdefault(sid, raw_st)
        elif ln.startswith("content.9."):
            eq = ln.find("=")
            if eq > 10:
                sid = ln[10:eq]
                desc = ln[eq + 1 :].strip()
                if desc:
                    state_descs[sid] = desc
                    lang_state_id_desc.setdefault(sid, desc)
        elif ln.startswith("content.15."):
            eq = ln.find("=")
            if eq > 11:
                iid = ln[11:eq]
                if iid.isdigit():
                    raw_iname = ln[eq + 1 :].strip()
                    iname = raw_iname.lower()
                    if iname:
                        iid_i = int(iid)
                        _ITEM_NAME_TO_IDS.setdefault(iname, []).append(iid_i)
                        lang_item_id_name.setdefault(iid_i, raw_iname)
        elif ln.startswith("breed."):
            eq = ln.find("=")
            if eq > 6:
                bid_s = ln[6:eq]
                if bid_s.isdigit():
                    b_names[int(bid_s)] = ln[eq + 1 :].strip()
        elif ln.startswith("breedLongName."):
            eq = ln.find("=")
            if eq > 14:
                bid_s = ln[14:eq]
                if bid_s.isdigit():
                    b_titles[int(bid_s)] = ln[eq + 1 :].strip()
        elif ln.startswith("breedLongDesc."):
            eq = ln.find("=")
            if eq > 14:
                bid_s = ln[14:eq]
                if bid_s.isdigit():
                    b_descs[int(bid_s)] = ln[eq + 1 :].strip().replace("\\n", " ")

    for sid, st_name in state_pairs:
        if sid in state_icon_ids and _STATE_NAME_TO_ID.get(st_name) not in state_icon_ids:
            _STATE_NAME_TO_ID[st_name] = sid
        elif st_name not in _STATE_NAME_TO_ID:
            _STATE_NAME_TO_ID[st_name] = sid
        if st_name not in lang_state_desc and sid in state_descs:
            lang_state_desc[st_name] = state_descs[sid]
    for sid, sname in spell_names.items():
        sdesc = spell_descs.get(sid)
        if not sdesc:
            continue
        if sname not in lang_spell_desc:
            lang_spell_desc[sname] = sdesc
        cands = lang_spell_desc_cands.setdefault(sname, [])
        if all(csid != sid for csid, _cd in cands):
            cands.append((sid, sdesc))


def _ensure_all_i18n_langs(gui_jar: Path) -> None:
    for code in i18n.LANGS:
        jpath = default_i18n_jar_path(code)
        if jpath.is_file():
            _ensure_i18n_index(gui_jar, jpath)


_ensure_spell_index = _ensure_i18n_index


def load_spell_icon(
    spell_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
) -> Image.Image | None:
    """Load spell icon image from Wakfu's i18n_*.jar + gui.jar (read-only)."""
    clean = (spell_name or "").strip().lower()
    if not clean:
        return None
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    if i18n_jar is not None:
        _ensure_i18n_index(g_jar, Path(i18n_jar))
    else:
        _ensure_all_i18n_langs(g_jar)
    sid = _SPELL_NAME_TO_ID.get(clean)
    if not sid:
        return None
    cache_key = ("jar_spell", str(g_jar), sid)
    if cache_key not in _ART_CACHE:
        _ART_CACHE[cache_key] = _read_jar_image(g_jar, (f"icons/spells/64/{sid}.tga",))
    return _ART_CACHE[cache_key]


def load_spell_qpixmap(spell_name: str, size: int = 16) -> QPixmap | None:
    """Return cached scaled QPixmap for a Wakfu spell name, or None."""
    clean = (spell_name or "").strip().lower()
    if not clean:
        return None
    cache_key = (f"spell:{clean}", size, None)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_spell_icon(clean)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_state_icon(
    state_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
) -> Image.Image | None:
    """Load state icon image from gui.jar (with spell icon fallback)."""
    clean = (state_name or "").strip().lower()
    if not clean:
        return None
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    if i18n_jar is not None:
        _ensure_i18n_index(g_jar, Path(i18n_jar))
    else:
        _ensure_all_i18n_langs(g_jar)
    sid = _STATE_NAME_TO_ID.get(clean)
    if sid:
        cache_key = ("jar_state", str(g_jar), sid)
        if cache_key not in _ART_CACHE:
            _ART_CACHE[cache_key] = _read_jar_image(g_jar, (f"icons/states/{sid}.tga",))
        if _ART_CACHE[cache_key] is not None:
            return _ART_CACHE[cache_key]
    return load_spell_icon(clean, gui_jar=g_jar, i18n_jar=i18n_jar)


def load_state_qpixmap(state_name: str, size: int = 18) -> QPixmap | None:
    """Return cached scaled QPixmap for a Wakfu state name, or None."""
    clean = (state_name or "").strip().lower()
    if not clean:
        return None
    cache_key = (f"state:{clean}", size, None)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_state_icon(clean)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def state_description(
    state_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    lang: str | None = None,
) -> str:
    """Return official localized state description from Wakfu i18n jar, or empty string."""
    clean = (state_name or "").strip().lower()
    if not clean:
        return ""
    code = i18n.normalize_lang(lang or i18n.get_language())
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    if i18n_jar is not None:
        i_jar = Path(i18n_jar)
        _ensure_i18n_index(g_jar, i_jar)
        code = _jar_lang_code(i_jar)
    else:
        _ensure_all_i18n_langs(g_jar)
    direct = _STATE_NAME_TO_DESC.get(code, {}).get(clean)
    if direct:
        return direct
    sid = _STATE_NAME_TO_ID.get(clean)
    if sid:
        by_id = _STATE_ID_TO_DESC.get(code, {}).get(sid)
        if by_id:
            return by_id
    return next((m[clean] for m in _STATE_NAME_TO_DESC.values() if clean in m), "")


def spell_description(
    spell_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    lang: str | None = None,
    breed_id: int | None = None,
) -> str:
    """Return official localized spell description from Wakfu i18n jar, or empty string."""
    clean = (spell_name or "").strip().lower()
    if not clean:
        return ""
    code = i18n.normalize_lang(lang or i18n.get_language())
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    if i18n_jar is not None:
        i_jar = Path(i18n_jar)
        _ensure_i18n_index(g_jar, i_jar)
        code = _jar_lang_code(i_jar)
    else:
        _ensure_all_i18n_langs(g_jar)
    pref = _SPELL_BREED_SID_PREF.get(int(breed_id)) if breed_id is not None else None
    target_by_id = _SPELL_ID_TO_DESC.get(code, {})
    maps = [_SPELL_NAME_TO_DESC_CANDIDATES.get(code, {})]
    maps.extend(m for m in _SPELL_NAME_TO_DESC_CANDIDATES.values() if m is not maps[0])
    for m in maps:
        cands = m.get(clean)
        if not cands:
            continue
        if pref:
            for sid, sdesc in cands:
                if sid in pref:
                    return target_by_id.get(sid) or sdesc
        sid0, sdesc0 = cands[0]
        return target_by_id.get(sid0) or sdesc0
    return ""


def spell_display_name(spell_name: str, lang: str | None = None) -> str:
    """Return the spell name localized to the app language, or the raw name if unknown."""
    raw = (spell_name or "").strip()
    clean = raw.lower()
    if not clean:
        return raw
    code = i18n.normalize_lang(lang or i18n.get_language())
    _ensure_all_i18n_langs(default_gui_jar_path())
    sid = _SPELL_NAME_TO_SID.get(clean) or _SPELL_NAME_TO_ID.get(clean)
    if sid:
        return _SPELL_ID_TO_NAME.get(code, {}).get(sid) or raw
    return raw


def state_display_name(state_name: str, lang: str | None = None) -> str:
    """Return the state name localized to the app language, or the raw name if unknown."""
    raw = (state_name or "").strip()
    clean = raw.lower()
    if not clean:
        return raw
    code = i18n.normalize_lang(lang or i18n.get_language())
    _ensure_all_i18n_langs(default_gui_jar_path())
    sid = _STATE_NAME_TO_ID.get(clean)
    if sid:
        return _STATE_ID_TO_NAME.get(code, {}).get(sid) or raw
    return raw


def monster_display_name(
    monster_name: str,
    breed_id: int | None = None,
    lang: str | None = None,
) -> str:
    """Return the monster name localized to the app language, or the raw name if unknown."""
    raw = (monster_name or "").strip()
    clean = raw.lower()
    if not clean and breed_id is None:
        return raw
    code = i18n.normalize_lang(lang or i18n.get_language())
    _ensure_all_i18n_langs(default_gui_jar_path())
    by_id = _MONSTER_ID_TO_NAME.get(code, {})
    if breed_id is not None:
        bid = int(breed_id)
        if not clean or any(
            (m.get(bid) or "").strip().lower() == clean
            for m in _MONSTER_ID_TO_NAME.values()
        ):
            hit = by_id.get(bid)
            if hit:
                return hit
    mid = _MONSTER_NAME_TO_ID.get(clean) if clean else None
    if mid is not None:
        hit = by_id.get(mid)
        if hit:
            return hit
    return raw


def item_display_name(item_name: str, lang: str | None = None) -> str:
    """Return the item name localized to the app language, or the raw name if unknown."""
    raw = (item_name or "").strip()
    clean = raw.lower()
    if not clean:
        return raw
    code = i18n.normalize_lang(lang or i18n.get_language())
    _ensure_all_i18n_langs(default_gui_jar_path())
    by_id = _ITEM_ID_TO_NAME.get(code, {})
    for iid in _ITEM_NAME_TO_IDS.get(clean, ()):
        hit = by_id.get(iid)
        if hit:
            return hit
    return raw


def _tint_rgba(img: Image.Image, hex_color: str) -> Image.Image:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return img
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    out = Image.new("RGBA", img.size, (r, g, b, 255))
    out.putalpha(img.getchannel("A"))
    return out


def load_game_icon(
    name: str,
    tint: str | None = None,
    jar_path: Path | None = None,
) -> Image.Image | None:
    """Load a built-in Wakfu element/characteristic/picto icon from gui.jar."""
    spec = _GAME_ICONS.get(name)
    if spec is None:
        return None
    rel_path, slice_square = spec
    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    norm_tint = tint.lower() if tint else None
    cache_key = ("game_icon", str(jar), name, norm_tint)
    if cache_key not in _ART_CACHE:
        img = _read_jar_image(jar, (rel_path,))
        if img is not None:
            if slice_square and img.height > img.width:
                img = img.crop((0, 0, img.width, img.width))
            if norm_tint:
                img = _tint_rgba(img, norm_tint)
        _ART_CACHE[cache_key] = img
    return _ART_CACHE[cache_key]


def load_game_qpixmap(
    name: str,
    size: int = 14,
    tint: str | None = None,
) -> QPixmap | None:
    """Return cached scaled QPixmap for a built-in Wakfu icon, or None."""
    norm_tint = tint.lower() if tint else None
    cache_key = (f"game:{name}", size, norm_tint)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_game_icon(name, tint=norm_tint)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_texture_qpixmap(
    name: str,
    tint: str | None = None,
    jar_path: Path | None = None,
) -> QPixmap | None:
    """Return full-resolution cached QPixmap for an ornamental Wakfu texture."""
    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    norm_tint = tint.lower() if tint else None
    cache_key = (name, norm_tint, str(jar))
    if cache_key not in _TEXTURE_QPIXMAP_CACHE:
        img = load_game_icon(name, tint=norm_tint, jar_path=jar)
        _TEXTURE_QPIXMAP_CACHE[cache_key] = pil_to_qpixmap(img) if img is not None else None
    return _TEXTURE_QPIXMAP_CACHE[cache_key]


def load_class_info(
    breed_id: int | None,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    lang: str | None = None,
) -> dict[str, Any]:
    """Return localized class title, lore description, roles, and elements (read-only)."""
    code = i18n.normalize_lang(lang or i18n.get_language())
    if breed_id is None:
        return {
            "name": i18n.tr("adventurer"),
            "title": i18n.tr("adventurer_title"),
            "description": i18n.tr("adventurer_desc"),
            "roles": (),
            "elements": (),
        }
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    i_jar = Path(i18n_jar) if i18n_jar is not None else default_i18n_jar_path(code)
    _ensure_i18n_index(g_jar, i_jar)
    jar_code = _jar_lang_code(i_jar) if i18n_jar is not None else code
    name = breed_name(breed_id, lang=jar_code)
    raw_title = _BREED_TITLES_BY_LANG.get(jar_code, {}).get(breed_id, "")
    if raw_title == "[#1]'s Rune" and code == "es":
        title = f"La Runa de {name}"
    elif raw_title:
        title = raw_title.replace("[#1]", name)
    else:
        title = i18n.tr("class_fallback_title", name=name)
    desc = _BREED_DESCS_BY_LANG.get(jar_code, {}).get(breed_id, "") or i18n.tr(
        "class_fallback_desc", name=name
    )
    roles = tuple(i18n.tr_role(r) for r in BREED_ROLES.get(breed_id, ()))
    return {
        "name": name,
        "title": title,
        "description": desc,
        "roles": roles,
        "elements": BREED_ELEMENTS.get(breed_id, ()),
    }


def game_icon_data_uri(
    name: str,
    size: int = 13,
    tint: str | None = None,
) -> str:
    """Return base64 PNG data URI for embedding a native Wakfu icon in QLabel RichText."""
    norm_tint = tint.lower() if tint else None
    cache_key = (name, size, norm_tint)
    if cache_key not in _DATA_URI_CACHE:
        img = load_game_icon(name, tint=norm_tint)
        if img is None:
            _DATA_URI_CACHE[cache_key] = ""
        else:
            scaled = img.resize((size, size), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            scaled.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            _DATA_URI_CACHE[cache_key] = f"data:image/png;base64,{b64}"
    return _DATA_URI_CACHE[cache_key]


def dofus_accent(dofus_key: str) -> str:
    """Return hex accent color for a catalog Dofus key."""
    return _DOFUS_MAP.get(dofus_key, _DOFUS_MAP["emeraude"])[2]


def dofus_label(dofus_key: str) -> str:
    """Return localized display label for a catalog Dofus key."""
    return i18n.tr_dofus(dofus_key)


def load_lang_flag_qpixmap(
    lang: str,
    width: int = 22,
    height: int = 15,
    jar_path: Path | None = None,
) -> QPixmap | None:
    """Load official Wakfu language flag pixmap (ES/EN/FR/PT) from gui.jar."""
    code = i18n.normalize_lang(lang)
    rel_path = LANG_FLAG_PATHS.get(code)
    if not rel_path:
        return None
    cache_key = (f"langflag:{code}:{width}x{height}", height, None)
    if cache_key not in _QPIXMAP_CACHE:
        jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
        img = _read_jar_image(jar, (rel_path,))
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def save_dofus_ico(
    dofus_key: str = "emeraude",
    dest_path: Path | None = None,
    jar_path: Path | None = None,
) -> Path | None:
    """Export one of the 6 authentic Dofus eggs as a multi-size square Windows .ico file."""
    img = load_dofus_icon(dofus_key, jar_path=jar_path)
    if img is None:
        return None
    side = max(img.width, img.height, 64)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.alpha_composite(img, ((side - img.width) // 2, (side - img.height) // 2))
    out = Path(dest_path) if dest_path is not None else Path("krosmolens_icon.ico")
    out.parent.mkdir(parents=True, exist_ok=True)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    square.resize((256, 256), Image.Resampling.LANCZOS).save(out, format="ICO", sizes=sizes)
    return out


def default_shortcut_path(app_dir: Path | None = None) -> Path:
    """Return the user's Desktop KrosmoLens.lnk path if Desktop exists, else app_dir."""
    desktop = Path(os.path.expandvars(r"%USERPROFILE%\Desktop"))
    if desktop.is_dir():
        return desktop / "KrosmoLens.lnk"
    return (Path(app_dir) if app_dir is not None else Path(".")) / "KrosmoLens.lnk"


def resolve_launch_target(base_dir: Path) -> tuple[Path, str, Path]:
    """Return (executable, arguments, working_dir) for both .exe and source (.pyw) launches."""
    base = Path(base_dir).resolve()
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable).resolve()
        return (exe, "", exe.parent)
    py_exe = Path(sys.executable)
    pyw = py_exe.with_name("pythonw.exe")
    launcher = pyw if pyw.exists() else py_exe
    script = base / "KrosmoLens.pyw"
    if not script.exists():
        script = base / "krosmolens.py"
    return (launcher, f'"{script}"', base)


_WINDOWS_RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_windows_startup_enabled(
    app_name: str = "KrosmoLens",
    reg_path: str = _WINDOWS_RUN_REG_PATH,
) -> bool:
    """Return True when KrosmoLens is registered in HKCU Run startup entries (Windows only)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, app_name)
            return bool(str(val or "").strip())
    except OSError:
        return False


def set_windows_startup_enabled(
    enabled: bool,
    base_dir: Path,
    app_name: str = "KrosmoLens",
    reg_path: str = _WINDOWS_RUN_REG_PATH,
) -> bool:
    """Register or remove KrosmoLens from current-user Windows startup (HKCU Run, no admin)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        if enabled:
            exe, args, _wd = resolve_launch_target(base_dir)
            cmd = f'"{exe}" {args}'.strip() if args else f'"{exe}"'
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, reg_path) as key:
                winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, cmd)
            return True
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass
        return True
    except OSError:
        return False


def update_windows_shortcut_icon(
    target_path: Path,
    ico_path: Path,
    shortcut_path: Path | None = None,
    create_if_missing: bool = False,
    arguments: str = "",
    working_dir: Path | None = None,
    description: str = "",
) -> Path | None:
    """Set the selected Dofus .ico on the Windows .lnk shortcut without altering the .exe."""
    lnk = Path(shortcut_path) if shortcut_path is not None else default_shortcut_path(target_path.parent)
    if not lnk.exists() and not create_if_missing:
        return None
    if os.name != "nt":
        return None

    def _ps_quote(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    wd = Path(working_dir) if working_dir is not None else Path(target_path).parent
    ps_script = (
        "$sh = New-Object -ComObject WScript.Shell; "
        f"$sc = $sh.CreateShortcut({_ps_quote(str(lnk))}); "
        f"$sc.TargetPath = {_ps_quote(str(target_path))}; "
        f"$sc.WorkingDirectory = {_ps_quote(str(wd))}; "
        f"$sc.IconLocation = {_ps_quote(str(ico_path) + ',0')}; "
        + (f"$sc.Arguments = {_ps_quote(arguments)}; " if arguments else "")
        + (f"$sc.Description = {_ps_quote(description)}; " if description else "")
        + "$sc.Save()"
    )
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            check=False,
            capture_output=True,
            creationflags=creation_flags,
            timeout=10,
        )
        if res.returncode == 0 and lnk.exists():
            try:
                ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
            except Exception:
                pass
            return lnk
    except Exception:
        pass
    return None


def load_dofus_icon(
    dofus_key: str = "emeraude",
    custom_path: str = "",
    base_dir: Path | None = None,
    jar_path: Path | None = None,
) -> Image.Image | None:
    """Load Dofus orb icon from custom image or read-only Wakfu gui.jar."""
    custom_img = _read_custom_image(custom_path, base_dir)
    if custom_img is not None:
        return custom_img

    rel_path = _DOFUS_MAP.get(dofus_key, _DOFUS_MAP["emeraude"])[1]
    jar = Path(jar_path) if jar_path is not None else default_gui_jar_path()
    cache_key = ("jar_dofus", str(jar), rel_path)
    if cache_key not in _ART_CACHE:
        _ART_CACHE[cache_key] = _read_jar_image(jar, (rel_path,))
    return _ART_CACHE[cache_key]


def load_dofus_qpixmap(
    dofus_key: str = "emeraude",
    size: int = 28,
    custom_path: str = "",
    base_dir: Path | None = None,
) -> QPixmap | None:
    """Return cached scaled QPixmap for the selected or custom Dofus icon."""
    clean_custom = (custom_path or "").strip()
    if clean_custom:
        img = load_dofus_icon(dofus_key, custom_path=clean_custom, base_dir=base_dir)
        return (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    key = dofus_key if dofus_key in _DOFUS_MAP else "emeraude"
    cache_key = (f"dofus:{key}", size, None)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_dofus_icon(key)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_bellaphone_border_qpixmap(
    dofus_key: str = "emeraude",
    jar_path: Path | None = None,
) -> QPixmap | None:
    """Return ornate Wakfu Bellaphone dragon frame matching the selected Dofus accent."""
    icon_key = _DOFUS_BELLAPHONE_ICON.get(dofus_key, "bellaphone_emeraude")
    return load_texture_qpixmap(icon_key, jar_path=jar_path)


def _sb(x: int) -> int:
    return ((x + 128) & 0xFF) - 128


class _BDataReader:
    """Minimal read-only binary decoder matching Wakfu static bdata signed-byte stream."""

    def __init__(
        self,
        buf: bytes,
        mul: int,
        add: int,
        pos: int = 0,
        seed: int | None = None,
    ) -> None:
        self.buf = buf
        self.mul = mul & 0xFF
        self.add = add & 0xFF
        self.pos = pos
        self.seed = _sb(self.mul ^ self.add) if seed is None else _sb(seed)

    def _inc(self) -> None:
        self.seed = _sb(self.seed + self.mul * self.pos + self.add)

    def r_i8(self) -> int:
        self._inc()
        v = struct.unpack_from("<b", self.buf, self.pos)[0] - self.seed
        self.pos += 1
        return _sb(v)

    def r_i16(self) -> int:
        self._inc()
        v = struct.unpack_from("<h", self.buf, self.pos)[0] - self.seed
        self.pos += 2
        return ((v + 32768) & 0xFFFF) - 32768

    def r_i32(self) -> int:
        self._inc()
        v = struct.unpack_from("<i", self.buf, self.pos)[0] - self.seed
        self.pos += 4
        return ((v + 2147483648) & 0xFFFFFFFF) - 2147483648

    def r_i64(self) -> int:
        self._inc()
        v = struct.unpack_from("<q", self.buf, self.pos)[0] - self.seed
        self.pos += 8
        return ((v + (1 << 63)) & ((1 << 64) - 1)) - (1 << 63)

    def r_f32(self) -> float:
        self._inc()
        v = struct.unpack_from("<f", self.buf, self.pos)[0]
        self.pos += 4
        return float(v)

    def r_str(self) -> str:
        n = self.r_i32()
        s = self.buf[self.pos : self.pos + n].decode("utf-8", errors="replace")
        self.pos += n
        return s


def _parse_bdata_table(
    jar_path: Path, jar_id: int
) -> tuple[int, list[tuple[int, int, int, int]], bytes] | None:
    if not jar_path.is_file():
        return None
    with zipfile.ZipFile(jar_path, "r") as zf:
        raw = zf.read(f"{jar_id}.bin")
    ver = struct.unpack_from("<i", raw, 0)[0] + 756423
    r = _BDataReader(raw, jar_id, ver, pos=4)
    cnt = r.r_i32()
    rows = [(r.r_i64(), r.r_i32(), r.r_i32(), r.r_i8()) for _ in range(cnt)]
    idx_cnt = r.r_i8()
    for _ in range(idx_cnt):
        unique = r.r_i8()
        r.r_str()
        cnt2 = r.r_i32()
        for _ in range(cnt2):
            r.r_i64()
            if unique:
                r.r_i32()
            else:
                vc = r.r_i32()
                for _ in range(vc):
                    r.r_i32()
    return ver, rows, raw[r.pos :]


def _ensure_bdata_index(gui_jar: Path, bdata_dir: Path) -> None:
    """Lazy-index item gfxIds, rarities, monster portraits and boss tiers from read-only static Wakfu jars."""
    global _BDATA_INDEX_KEY, _MONSTER_ID_TO_ICON_PATH, _MONSTER_ID_TO_GFX, _MONSTER_ID_TO_TIER
    global _ITEM_ID_TO_GFX, _ITEM_ID_TO_RARITY
    key = (str(gui_jar), str(bdata_dir))
    if _BDATA_INDEX_KEY == key:
        return
    with _INDEX_LOCK:
        if _BDATA_INDEX_KEY == key:
            return
        mon_map: dict[int, str] = {}
        mon_gfx: dict[int, int] = {}
        mon_tier: dict[int, str] = {}
        item_gfx: dict[int, int] = {}
        item_rar: dict[int, int] = {}
        if not gui_jar.is_file() or not bdata_dir.is_dir():
            _MONSTER_ID_TO_ICON_PATH = mon_map
            _MONSTER_ID_TO_GFX = mon_gfx
            _MONSTER_ID_TO_TIER = mon_tier
            _ITEM_ID_TO_GFX = item_gfx
            _ITEM_ID_TO_RARITY = item_rar
            _BDATA_INDEX_KEY = key
            return
        try:
            names = _jar_namelist(gui_jar)
            _populate_bdata_maps(names, bdata_dir, mon_map, item_gfx, item_rar, mon_tier, mon_gfx)
        except Exception:
            mon_map, mon_gfx, mon_tier, item_gfx, item_rar = {}, {}, {}, {}, {}
        _MONSTER_ID_TO_ICON_PATH = mon_map
        _MONSTER_ID_TO_GFX = mon_gfx
        _MONSTER_ID_TO_TIER = mon_tier
        _ITEM_ID_TO_GFX = item_gfx
        _ITEM_ID_TO_RARITY = item_rar
        _BDATA_INDEX_KEY = key


def _populate_bdata_maps(
    names: frozenset[str],
    bdata_dir: Path,
    mon_map: dict[int, str],
    item_gfx: dict[int, int],
    item_rar: dict[int, int],
    mon_tier: dict[int, str] | None = None,
    mon_gfx: dict[int, int] | None = None,
) -> None:
    monster_illus = {
        int(n[27:-4])
        for n in names
        if n.startswith("icons/monsterIllustrations/")
        and n.endswith(".tga")
        and n[27:-4].isdigit()
    }
    monster_fams = {
        int(n[21:-4])
        for n in names
        if n.startswith("icons/monstersFamily/")
        and n.endswith(".tga")
        and n[21:-4].isdigit()
    }
    item_icons = {
        int(n[15:-4])
        for n in names
        if n.startswith("icons/items/64/")
        and n.endswith(".tga")
        and n[15:-4].isdigit()
    }

    items_tbl = _parse_bdata_table(bdata_dir / "35.jar", 35)
    if items_tbl is not None:
        ver35, rows35, data35 = items_tbl
        data35_len = len(data35)
        for _rid, off, sz, seed in rows35:
            if off >= 0 and sz >= 10 and off + 10 <= data35_len:
                dr = _BDataReader(data35, 35, ver35, pos=off, seed=seed)
                iid = dr.r_i32()
                dr.r_i16()
                gfx_id = dr.r_i32()
                if gfx_id in item_icons:
                    item_gfx[iid] = gfx_id
                if sz >= 36 and off + sz <= data35_len:
                    try:
                        dr.r_i32()  # femaleGfxId
                        dr.r_i32()  # floorGfxId
                        dr.r_i16()  # level
                        c_cnt = dr.r_i32()
                        if 0 <= c_cnt <= 50:
                            for _ in range(c_cnt):
                                dr.r_str()
                            dr.r_i32()  # itemTypeId
                            dr.r_i16()  # maxStackHeight
                            dr.r_i8()  # useCostAP
                            dr.r_i8()  # useCostMP
                            dr.r_i8()  # useCostWP
                            dr.r_i32()  # useRangeMin
                            dr.r_i32()  # useRangeMax
                            dr.r_i8()  # useTestFreeCell
                            dr.r_i8()  # useTestNotBorderCell
                            dr.r_i8()  # useTestLos
                            dr.r_i8()  # useTestOnlyLine
                            rar = dr.r_i16()
                            if rar in ITEM_RARITY_META:
                                item_rar[iid] = rar
                    except Exception:
                        pass

    monsters_tbl = _parse_bdata_table(bdata_dir / "42.jar", 42)
    if monsters_tbl is not None:
        ver42, rows42, data42 = monsters_tbl
        data_len = len(data42)
        for _rid, off, sz, seed in rows42:
            if off < 0 or sz < 16 or off + sz > data_len:
                continue
            dr = _BDataReader(data42, 42, ver42, pos=off, seed=seed)
            mid = dr.r_i32()
            fam_id = dr.r_i32()
            if mon_tier is not None and sz >= 280:
                try:
                    lv_min = dr.r_i16()
                    dr.r_i16()  # lv_max
                    xp_m = dr.r_f32()
                    dr.r_f32()  # arcade_m
                    base_hp = dr.r_i32()
                    for _ in range(12):
                        dr.r_i32()
                    for _ in range(12):
                        dr.r_f32()
                    for _ in range(16):
                        dr.r_i32()
                    for _ in range(14):
                        dr.r_f32()
                    can_catch = dr.r_i8()
                    dr.r_i16()
                    dr.r_i16()
                    dr.r_i16()
                    big_boss_flag = dr.r_i16()
                    # Dominants (>=2x XP), Archmonsters (3x), Dungeon Bosses (4-16x), UBs (20x / giant / scripted)
                    if (
                        xp_m >= 2.0
                        or (big_boss_flag > 0 and can_catch == 0)
                        or (base_hp >= 50000 and base_hp != 999999 and can_catch == 0 and lv_min >= 100)
                    ):
                        mon_tier[mid] = "epic"
                except Exception:
                    pass
            found: int | None = None
            cdn_gfx: int | None = None

            # Pass 1: exact 16-byte tail checksum when trailing arrays are empty
            p1 = off + sz - 16
            r0, r1, r2, r3 = struct.unpack_from("<4i", data42, p1)
            if -128 <= r2 <= 127 and -128 <= r3 <= 127 and _sb(r2 + 42 * (p1 + 12) + ver42) == r3:
                s2 = _sb(r2 - (42 * (p1 + 8) + ver42))
                s1 = _sb(s2 - (42 * (p1 + 4) + ver42))
                gfx = r0 - s1
                tgfx = r1 - s2
                if gfx >= 10000:
                    cdn_gfx = gfx
                elif tgfx >= 10000:
                    cdn_gfx = tgfx
                if tgfx in monster_illus:
                    found = tgfx
                elif gfx in monster_illus:
                    found = gfx

            # Pass 2: fallback scan before non-empty trailing arrays (timelineGfx == -1 check)
            if found is None:
                start_rel = max(8, sz - 160)
                for rel in range(sz - 12, start_rel - 1, -1):
                    p_scan = off + rel
                    scan_r1, scan_r2 = struct.unpack_from("<2i", data42, p_scan)
                    s2 = scan_r2 + 1
                    if -128 <= s2 <= 127:
                        s1 = _sb(s2 - (42 * (p_scan + 4) + ver42))
                        cand = scan_r1 - s1
                        if cand in monster_illus and cand >= 10000:
                            found = cand
                            break

            if mon_gfx is not None:
                chosen_gfx = cdn_gfx or found
                if chosen_gfx is not None and chosen_gfx > 0:
                    mon_gfx[mid] = chosen_gfx
            if found is not None:
                mon_map[mid] = f"icons/monsterIllustrations/{found}.tga"
            elif fam_id in monster_fams:
                mon_map[mid] = f"icons/monstersFamily/{fam_id}.tga"


_WARMUP_THREAD: threading.Thread | None = None


def warmup_game_indices_async(
    on_ready: Callable[[], None] | None = None,
) -> threading.Thread | None:
    """Pre-warm gui.jar, i18n_*.jar, and bdata indices in a background daemon thread."""
    global _WARMUP_THREAD
    if _WARMUP_THREAD is not None and _WARMUP_THREAD.is_alive():
        return _WARMUP_THREAD
    g_jar = default_gui_jar_path()
    if not g_jar.is_file():
        return None
    b_dir = default_bdata_dir()

    def _job() -> None:
        try:
            _jar_namelist(g_jar)
            _ensure_all_i18n_langs(g_jar)
            _ensure_bdata_index(g_jar, b_dir)
        except Exception:
            pass
        if on_ready is not None:
            try:
                on_ready()
            except Exception:
                pass

    t = threading.Thread(target=_job, name="KrosmoLensArtWarmup", daemon=True)
    _WARMUP_THREAD = t
    t.start()
    return t


_BOSS_NAME_HINTS: tuple[str, ...] = (
    "jefe",
    "boss",
    "royal",
    " real",
    "archimonst",
    "archmonst",
    "dominan",
    "supremo",
    "ultimate",
    "ogrest",
    "excarnus",
    "milkar",
    "nogord",
    "dragocerdo",
    "tal kasha",
    "rushu",
    "toross",
    "cire momore",
    "kontatrás",
    "harebourg",
    "roble blando",
    "soft oak",
    "wa wabbit",
    "cuervo negro",
    "black crow",
    "magmog",
    "aguabrial",
    "steel beak",
    "garra púrpura",
    "shadofang",
    "kali",
    "nox",
    "sombra",
)


def monster_ko_tier(
    breed_id: int | None = None,
    name: str = "",
    gui_jar: Path | None = None,
    bdata_dir: Path | None = None,
) -> str:
    """Return 'epic' for Dungeon Bosses, Archmonsters, Dominants and Ultimate Bosses; else 'normal'."""
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    b_dir = Path(bdata_dir) if bdata_dir is not None else default_bdata_dir()
    _ensure_bdata_index(g_jar, b_dir)
    mid = breed_id
    low = (name or "").strip().lower()
    if mid is None and low:
        _ensure_all_i18n_langs(g_jar)
        mid = _MONSTER_NAME_TO_ID.get(low)
    if mid is not None and int(mid) in _MONSTER_ID_TO_TIER:
        return _MONSTER_ID_TO_TIER[int(mid)]
    if mid is not None and _MONSTER_ID_TO_TIER:
        return "normal"
    if low and any(h in low for h in _BOSS_NAME_HINTS):
        return "epic"
    return "normal"


def get_monster_cache_dir() -> Path:
    """Return local user disk cache directory for on-demand official Wakfu CDN monster portraits."""
    if _MONSTER_CACHE_DIR is not None:
        return _MONSTER_CACHE_DIR
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "KrosmoLens" / "monster_cache"


def set_monster_cache_dir(path: str | Path | None) -> Path:
    """Override the local cache directory for official Wakfu CDN monster portraits."""
    global _MONSTER_CACHE_DIR
    with _MONSTER_CDN_LOCK:
        _MONSTER_CACHE_DIR = Path(path) if path is not None else None
        _clear_monster_pixmap_caches()
    return get_monster_cache_dir()


def set_monster_cdn_enabled(enabled: bool) -> None:
    """Enable or disable on-demand full-body monster portraits from Wakfu's official static CDN."""
    global _MONSTER_CDN_ENABLED
    flag = bool(enabled)
    with _MONSTER_CDN_LOCK:
        if flag == _MONSTER_CDN_ENABLED:
            return
        _MONSTER_CDN_ENABLED = flag
        _clear_monster_pixmap_caches()


def is_monster_cdn_enabled() -> bool:
    return bool(_MONSTER_CDN_ENABLED)


def monster_cache_count() -> int:
    """Count cached full-body monster PNGs stored locally on disk."""
    cdir = get_monster_cache_dir()
    try:
        if not cdir.is_dir():
            return 0
        return sum(1 for p in cdir.iterdir() if p.suffix.lower() == ".png" and p.is_file())
    except OSError:
        return 0


def register_monster_art_listener(cb: Callable[[int], None]) -> None:
    """Register a callback fired (from worker thread) when an official CDN monster portrait finishes caching."""
    with _MONSTER_CDN_LOCK:
        if cb not in _MONSTER_CDN_LISTENERS:
            _MONSTER_CDN_LISTENERS.append(cb)


def unregister_monster_art_listener(cb: Callable[[int], None]) -> None:
    with _MONSTER_CDN_LOCK:
        if cb in _MONSTER_CDN_LISTENERS:
            _MONSTER_CDN_LISTENERS.remove(cb)


def _clear_monster_pixmap_caches() -> None:
    for k in [k for k in list(_QPIXMAP_CACHE.keys()) if isinstance(k[0], str) and k[0].startswith("monster:")]:
        _QPIXMAP_CACHE.pop(k, None)
    for k in [k for k in list(_ART_CACHE.keys()) if k and k[0] == "cdn_monster"]:
        _ART_CACHE.pop(k, None)


def _fetch_official_monster_png(gfx_id: int) -> bytes | None:
    """Fetch a single 200x200 RGBA monster PNG from Wakfu's official static CDN (on-demand only)."""
    gid = int(gfx_id)
    if gid <= 0:
        return None
    if _MONSTER_CDN_FETCHER is not None:
        return _MONSTER_CDN_FETCHER(gid)
    # Keep automated offscreen test suites deterministic and zero-network unless mocked.
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        return None
    url = _MONSTER_CDN_URL_TMPL.format(gfx=gid)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "KrosmoLens/1.0 (+https://github.com/Vlakolven/KrosmoLens)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            if getattr(resp, "status", 200) != 200:
                return None
            data = resp.read(_MONSTER_CDN_MAX_BYTES + 1)
            if not data or len(data) > _MONSTER_CDN_MAX_BYTES:
                return None
            return data
    except Exception:
        return None


def _read_cached_cdn_monster(gfx_id: int) -> Image.Image | None:
    gid = int(gfx_id)
    if gid <= 0:
        return None
    cdir = get_monster_cache_dir()
    cache_key = ("cdn_monster", str(cdir), gid)
    if cache_key in _ART_CACHE:
        return _ART_CACHE[cache_key]
    fp = cdir / f"{gid}.png"
    if not fp.is_file():
        return None
    try:
        with Image.open(fp) as raw_im:
            im = _crop_rgba_bbox(raw_im.convert("RGBA"), pad=2)
        _ART_CACHE[cache_key] = im
        return im
    except Exception:
        try:
            fp.unlink(missing_ok=True)
        except OSError:
            pass
        return None


def _schedule_monster_cdn_fetch(candidates: tuple[int, ...]) -> None:
    global _MONSTER_CDN_POOL
    if not _MONSTER_CDN_ENABLED or not candidates:
        return
    if _MONSTER_CDN_FETCHER is None and os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        return
    with _MONSTER_CDN_LOCK:
        pending = tuple(
            g for g in candidates
            if g > 0 and g not in _MONSTER_CDN_INFLIGHT and g not in _MONSTER_CDN_FAILED
        )
        if not pending:
            return
        for g in pending:
            _MONSTER_CDN_INFLIGHT.add(g)
        if _MONSTER_CDN_POOL is None:
            _MONSTER_CDN_POOL = ThreadPoolExecutor(max_workers=3, thread_name_prefix="KrosmoLensCdn")
        pool = _MONSTER_CDN_POOL

    def _job() -> None:
        loaded_gid: int | None = None
        cdir = get_monster_cache_dir()
        try:
            for gid in pending:
                raw = _fetch_official_monster_png(gid)
                if raw:
                    try:
                        with Image.open(io.BytesIO(raw)) as test_im:
                            rgba = test_im.convert("RGBA")
                        cdir.mkdir(parents=True, exist_ok=True)
                        tmp_fp = cdir / f"{gid}.{threading.get_ident()}.tmp"
                        dst_fp = cdir / f"{gid}.png"
                        tmp_fp.write_bytes(raw)
                        os.replace(tmp_fp, dst_fp)
                        cropped = _crop_rgba_bbox(rgba, pad=2)
                        with _MONSTER_CDN_LOCK:
                            _ART_CACHE[("cdn_monster", str(cdir), gid)] = cropped
                            for k in [
                                k for k in list(_QPIXMAP_CACHE.keys())
                                if isinstance(k[0], str) and k[0].startswith("monster:")
                            ]:
                                _QPIXMAP_CACHE.pop(k, None)
                        loaded_gid = gid
                        break
                    except Exception:
                        with _MONSTER_CDN_LOCK:
                            _MONSTER_CDN_FAILED.add(gid)
                else:
                    with _MONSTER_CDN_LOCK:
                        _MONSTER_CDN_FAILED.add(gid)
        finally:
            with _MONSTER_CDN_LOCK:
                for g in pending:
                    _MONSTER_CDN_INFLIGHT.discard(g)
                listeners = list(_MONSTER_CDN_LISTENERS)
        if loaded_gid is not None:
            for cb in listeners:
                try:
                    cb(loaded_gid)
                except Exception:
                    pass

    try:
        pool.submit(_job)
    except Exception:
        with _MONSTER_CDN_LOCK:
            for g in pending:
                _MONSTER_CDN_INFLIGHT.discard(g)


def _monster_gfx_candidates(breed_id: int | None, clean_name: str) -> tuple[int, ...]:
    out: list[int] = []
    if breed_id is not None:
        g = _MONSTER_ID_TO_GFX.get(int(breed_id))
        if g and g > 0:
            out.append(g)
    if clean_name:
        for mid in _MONSTER_NAME_TO_IDS.get(clean_name, ()):
            g = _MONSTER_ID_TO_GFX.get(int(mid))
            if g and g > 0 and g not in out:
                out.append(g)
                if len(out) >= 4:
                    break
    return tuple(out)


def load_monster_icon(
    breed_id: int | None = None,
    name: str = "",
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    bdata_dir: Path | None = None,
    use_cdn: bool | None = None,
) -> Image.Image | None:
    """Load monster full-body render (official Wakfu CDN cached locally) with instant gui.jar fallback."""
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    b_dir = Path(bdata_dir) if bdata_dir is not None else default_bdata_dir()
    _ensure_bdata_index(g_jar, b_dir)
    clean_name = (name or "").strip().lower()
    if clean_name:
        if i18n_jar is not None:
            _ensure_i18n_index(g_jar, Path(i18n_jar))
        else:
            _ensure_all_i18n_langs(g_jar)
    mid = breed_id
    if mid is None and clean_name:
        mid = _MONSTER_NAME_TO_ID.get(clean_name)
    if mid is None and not clean_name:
        return None

    allow_cdn = _MONSTER_CDN_ENABLED if use_cdn is None else bool(use_cdn)
    if allow_cdn:
        cands = _monster_gfx_candidates(mid, clean_name)
        for gid in cands:
            cdn_im = _read_cached_cdn_monster(gid)
            if cdn_im is not None:
                return cdn_im
        if cands:
            _schedule_monster_cdn_fetch(cands)

    rel_path = _MONSTER_ID_TO_ICON_PATH.get(int(mid)) if mid is not None else None
    if not rel_path and clean_name:
        for cand_mid in _MONSTER_NAME_TO_IDS.get(clean_name, ()):
            rp = _MONSTER_ID_TO_ICON_PATH.get(int(cand_mid))
            if rp:
                rel_path = rp
                break
    if not rel_path:
        return None
    cache_key = ("jar_monster", str(g_jar), rel_path)
    if cache_key not in _ART_CACHE:
        img = _read_jar_image(g_jar, (rel_path,))
        if img is not None and rel_path.startswith("icons/monsterIllustrations/"):
            img = _crop_rgba_bbox(img, pad=1)
        _ART_CACHE[cache_key] = img
    return _ART_CACHE[cache_key]


def load_monster_qpixmap(
    breed_id: int | None = None,
    name: str = "",
    size: int = 32,
    width: int | None = None,
    height: int | None = None,
) -> QPixmap | None:
    """Return cached scaled QPixmap for a Wakfu monster breed or name, or None."""
    clean = (name or "").strip().lower()
    if breed_id is None and not clean:
        return None
    w = max(8, int(width or size))
    h = max(8, int(height or size))
    key_id = f"id:{breed_id}" if breed_id is not None else f"nm:{clean}"
    cache_key = (f"monster:{key_id}:{w}x{h}", h, None)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_monster_icon(breed_id=breed_id, name=clean)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_item_icon(
    item_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    bdata_dir: Path | None = None,
) -> Image.Image | None:
    """Load official dropped item icon from static Wakfu gui.jar + bdata (read-only)."""
    clean = (item_name or "").strip().lower()
    if not clean:
        return None
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    b_dir = Path(bdata_dir) if bdata_dir is not None else default_bdata_dir()
    if i18n_jar is not None:
        _ensure_i18n_index(g_jar, Path(i18n_jar))
    else:
        _ensure_all_i18n_langs(g_jar)
    _ensure_bdata_index(g_jar, b_dir)
    gfx_id: int | None = None
    for iid in _ITEM_NAME_TO_IDS.get(clean, ()):
        if iid in _ITEM_ID_TO_GFX:
            gfx_id = _ITEM_ID_TO_GFX[iid]
            break
    if gfx_id is None:
        return None
    cache_key = ("jar_item", str(g_jar), gfx_id)
    if cache_key not in _ART_CACHE:
        _ART_CACHE[cache_key] = _read_jar_image(g_jar, (f"icons/items/64/{gfx_id}.tga",))
    return _ART_CACHE[cache_key]


def load_item_qpixmap_by_gfx(gfx_id: int, size: int = 32) -> QPixmap | None:
    """Return cached scaled QPixmap directly by Wakfu item gfxId from gui.jar (read-only)."""
    gid = int(gfx_id or 0)
    if gid <= 0:
        return None
    cache_key = (f"item_gfx:{gid}", size, None)
    if cache_key not in _QPIXMAP_CACHE:
        g_jar = default_gui_jar_path()
        art_key = ("jar_item", str(g_jar), gid)
        if art_key not in _ART_CACHE:
            _ART_CACHE[art_key] = _read_jar_image(g_jar, (f"icons/items/64/{gid}.tga",))
        img = _ART_CACHE[art_key]
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_item_qpixmap(item_name: str, size: int = 24) -> QPixmap | None:
    """Return cached scaled QPixmap for a Wakfu item name, or None."""
    clean = (item_name or "").strip().lower()
    if not clean:
        return None
    cache_key = (f"item:{clean}", size, None)
    if cache_key not in _QPIXMAP_CACHE:
        img = load_item_icon(clean)
        _QPIXMAP_CACHE[cache_key] = (
            pil_to_qpixmap(img).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if img is not None
            else None
        )
    return _QPIXMAP_CACHE[cache_key]


def load_item_rarity(
    item_name: str,
    gui_jar: Path | None = None,
    i18n_jar: Path | None = None,
    bdata_dir: Path | None = None,
) -> tuple[int, ...]:
    """Return sorted live Wakfu rarity codes for an item name from read-only static bdata."""
    clean = (item_name or "").strip().lower()
    if not clean:
        return ()
    g_jar = Path(gui_jar) if gui_jar is not None else default_gui_jar_path()
    b_dir = Path(bdata_dir) if bdata_dir is not None else default_bdata_dir()
    if i18n_jar is not None:
        _ensure_i18n_index(g_jar, Path(i18n_jar))
    else:
        _ensure_all_i18n_langs(g_jar)
    _ensure_bdata_index(g_jar, b_dir)
    rars = sorted(
        {
            _ITEM_ID_TO_RARITY[iid]
            for iid in _ITEM_NAME_TO_IDS.get(clean, ())
            if iid in _ITEM_ID_TO_RARITY
        }
    )
    if not rars:
        return ()
    # Drop legacy rarity 0 (old/pre-revamp item) when live rarities exist for the same name.
    live = [r for r in rars if 1 <= r <= 7]
    return tuple(live if live else rars)


def format_item_rarity(
    rarities: tuple[int, ...],
    tr_fn: Any,
) -> tuple[str, str]:
    """Format Wakfu rarity tuple into (localized label, official hex color).

    Wakfu logs never record the rolled rarity of multi-rarity gear (e.g. a chestplate
    that exists in Normal/Rare/Mythic/Legendary under the exact same name). To avoid
    false hype or misleading colors, ONLY items with a single unambiguous rarity return
    a badge and rarity color; ambiguous/unknown items return ("", neutral slate).
    """
    if len(rarities) != 1:
        return ("", "#c8d4de")
    key, color = ITEM_RARITY_META.get(rarities[0], ("rarity_1", "#dedad0"))
    return (str(tr_fn(key)), color)


class _WakfuDialogShell(QFrame):
    """Frameless dark obsidian slate shell with beveled teal-gold filigree matching Dashboard."""

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        rect = QRectF(self.rect()).adjusted(0.75, 0.75, -0.75, -0.75)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 7.0, 7.0)
        p.setClipPath(clip)

        bg = QLinearGradient(0, 0, 0, rect.height())
        bg.setColorAt(0.0, QColor(20, 25, 34, 252))
        bg.setColorAt(0.55, QColor(14, 18, 26, 254))
        bg.setColorAt(1.0, QColor(10, 13, 20, 255))
        p.fillPath(clip, bg)

        p.setClipping(False)
        p.setPen(QPen(QColor(68, 174, 188, 195), 1.2))
        p.drawPath(clip)
        p.setPen(QPen(QColor(246, 220, 126, 165), 1.0))
        p.drawRoundedRect(rect.adjusted(1.0, 1.0, -1.0, -1.0), 6.0, 6.0)


class _WakfuDialogHeader(QFrame):
    """Draggable KrosmoLens Smash obsidian-gold titlebar for frameless dialogs."""

    def __init__(self, dialog: QDialog, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._dialog = dialog
        self._drag_pos: QPoint | None = None
        self.setFixedHeight(34)
        self.setCursor(Qt.OpenHandCursor)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w = float(self.width())
        h = float(self.height())
        path = QPainterPath()
        r = 6.0
        path.moveTo(0.0, h)
        path.lineTo(0.0, r)
        path.quadTo(0.0, 0.0, r, 0.0)
        path.lineTo(w - r, 0.0)
        path.quadTo(w, 0.0, w, r)
        path.lineTo(w, h)
        path.closeSubpath()
        p.setClipPath(path)

        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0.0, QColor(24, 96, 108, 250))
        grad.setColorAt(0.35, QColor(18, 66, 78, 250))
        grad.setColorAt(0.72, QColor(22, 34, 48, 250))
        grad.setColorAt(1.0, QColor(16, 22, 31, 252))
        p.fillPath(path, grad)

        # Signature Smash Ultimate diagonal teal & champagne-gold speed-slashes
        p.setPen(Qt.NoPen)
        for x_frac, width_px, col_s in (
            (0.0, 12.0, QColor(246, 220, 126, 235)),
            (0.28, 64.0, QColor(72, 206, 218, 34)),
            (0.36, 16.0, QColor(246, 220, 126, 42)),
            (0.70, 88.0, QColor(72, 206, 218, 22)),
            (0.78, 12.0, QColor(246, 220, 126, 36)),
        ):
            sl = QPainterPath()
            x0 = w * x_frac
            sl.moveTo(x0, 0.0)
            sl.lineTo(x0 + width_px, 0.0)
            sl.lineTo(x0 + width_px - h * 0.55, h)
            sl.lineTo(x0 - h * 0.55, h)
            sl.closeSubpath()
            p.fillPath(sl, col_s)

        p.setPen(QPen(QColor(216, 248, 252, 80), 1.0))
        p.drawLine(8, 1, max(8, self.width() - 8), 1)

        gold = QLinearGradient(0, h - 1, w, h - 1)
        gold.setColorAt(0.0, QColor(246, 220, 126, 240))
        gold.setColorAt(0.35, QColor(72, 206, 218, 200))
        gold.setColorAt(0.75, QColor(246, 220, 126, 210))
        gold.setColorAt(1.0, QColor(72, 206, 218, 130))
        p.setPen(QPen(gold, 1.8))
        p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self._dialog.frameGeometry().topLeft()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and (event.buttons() & Qt.LeftButton):
            self._dialog.move(event.globalPos() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        self.setCursor(Qt.OpenHandCursor)
        super().mouseReleaseEvent(event)


class WakfuDialog(QDialog):
    """Shared frameless Wakfu-themed dialog base with draggable titlebar & custom close chrome."""

    def __init__(
        self,
        parent: QWidget | None = None,
        title: str = "",
        icon_name: str = "",
        on_top: bool = True,
        resizable: bool = False,
    ) -> None:
        super().__init__(parent)
        flags = Qt.Dialog | Qt.FramelessWindowHint
        if on_top:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._dialog_shell = _WakfuDialogShell(self)
        outer.addWidget(self._dialog_shell)

        shell_l = QVBoxLayout(self._dialog_shell)
        shell_l.setContentsMargins(2, 2, 2, 2)
        shell_l.setSpacing(0)

        self._dialog_header = _WakfuDialogHeader(self, self._dialog_shell)
        hl = QHBoxLayout(self._dialog_header)
        hl.setContentsMargins(10, 3, 7, 3)
        hl.setSpacing(7)

        self._dialog_icon_lbl = QLabel()
        self._dialog_icon_lbl.setFixedSize(16, 16)
        self._dialog_icon_lbl.setStyleSheet("background: transparent; border: none;")
        if icon_name:
            pm = load_game_qpixmap(icon_name, 16, "#f5e3a4")
            if pm is None or pm.isNull():
                pm = load_dofus_qpixmap(icon_name, 16)
            if pm is not None and not pm.isNull():
                self._dialog_icon_lbl.setPixmap(pm)
            else:
                self._dialog_icon_lbl.setVisible(False)
        else:
            self._dialog_icon_lbl.setVisible(False)
        hl.addWidget(self._dialog_icon_lbl)

        self._dialog_title_lbl = QLabel(title)
        self._dialog_title_lbl.setStyleSheet(
            "color: #fbf4e4; font-family: 'Segoe UI'; font-size: 11px; "
            "font-weight: bold; background: transparent; border: none;"
        )
        hl.addWidget(self._dialog_title_lbl, 1)

        self._dialog_close_btn = QPushButton()
        self._dialog_close_btn.setFixedSize(22, 22)
        self._dialog_close_btn.setCursor(Qt.PointingHandCursor)
        self._dialog_close_btn.setFocusPolicy(Qt.NoFocus)
        close_pm = load_game_qpixmap("win_close", 12)
        if close_pm is not None and not close_pm.isNull():
            self._dialog_close_btn.setIcon(QIcon(close_pm))
            self._dialog_close_btn.setIconSize(close_pm.size())
        else:
            self._dialog_close_btn.setText("✕")
        self._dialog_close_btn.setStyleSheet(
            "QPushButton { background: rgba(16, 30, 36, 165); color: #f0e6d2; "
            "border: 1px solid rgba(232, 209, 137, 110); border-radius: 4px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(185, 52, 52, 225); border-color: #ff9c9c; color: #ffffff; }"
        )
        self._dialog_close_btn.clicked.connect(self.reject)
        hl.addWidget(self._dialog_close_btn)
        shell_l.addWidget(self._dialog_header)

        self._dialog_body = QWidget(self._dialog_shell)
        self._dialog_body.setObjectName("wakfuDialogBody")
        self._dialog_body.setStyleSheet("QWidget#wakfuDialogBody { background: transparent; }")
        self.body_layout = QVBoxLayout(self._dialog_body)
        self.body_layout.setContentsMargins(11, 10, 11, 10)
        self.body_layout.setSpacing(8)
        shell_l.addWidget(self._dialog_body, 1)

        self._size_grip: QSizeGrip | None = None
        if resizable:
            grip_row = QHBoxLayout()
            grip_row.setContentsMargins(0, 0, 2, 2)
            grip_row.addStretch(1)
            self._size_grip = QSizeGrip(self._dialog_shell)
            self._size_grip.setFixedSize(12, 12)
            self._size_grip.setStyleSheet("background: transparent;")
            grip_row.addWidget(self._size_grip)
            shell_l.addLayout(grip_row)

        if title:
            super().setWindowTitle(title)

    def setWindowTitle(self, title: str) -> None:  # noqa: N802
        super().setWindowTitle(title)
        if hasattr(self, "_dialog_title_lbl"):
            self._dialog_title_lbl.setText(str(title or ""))

    def setStyleSheet(self, qss: str) -> None:  # noqa: N802
        # Apply caller styles to inner body so outer translucent frameless corners remain clean.
        patched = str(qss or "").replace("QDialog", "QWidget#wakfuDialogBody")
        patched += "\nQWidget#wakfuDialogBody { background: transparent; }"
        self._dialog_body.setStyleSheet(patched)
