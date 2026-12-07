"""Official Ankama Wakfu GameData CDN fetcher, local cache, shards, sublimations, aptitudes & stat engine."""

from __future__ import annotations

import base64
import json
import math
import re
import unicodedata
import urllib.request
import zlib
from pathlib import Path
from typing import Any

from theorycraft import wakfu_res_rating_to_pct

ANKAMA_GAMEDATA_BASE = "https://wakfu.cdn.ankama.com/gamedata"
WAKFORGE_RAW_BASE = "https://raw.githubusercontent.com/Tmktahu/WakForge/main"
CATALOG_SCHEMA_VERSION = 3

# 14 official Wakfu equipment slots split into Left (7) & Right (7) character-sheet columns
LEFT_SLOTS: tuple[tuple[str, str], ...] = (
    ("HEAD", "slot_head"),
    ("NECK", "slot_neck"),
    ("CHEST", "slot_chest"),
    ("LEFT_HAND", "slot_ring1"),
    ("BELT", "slot_belt"),
    ("LEGS", "slot_legs"),
    ("ACCESSORY", "slot_emblem"),
)

RIGHT_SLOTS: tuple[tuple[str, str], ...] = (
    ("BACK", "slot_back"),
    ("SHOULDERS", "slot_shoulders"),
    ("FIRST_WEAPON", "slot_weapon1"),
    ("SECOND_WEAPON", "slot_weapon2"),
    ("RIGHT_HAND", "slot_ring2"),
    ("PET", "slot_pet"),
    ("MOUNT", "slot_mount"),
)

ALL_SLOTS: tuple[tuple[str, str], ...] = LEFT_SLOTS + RIGHT_SLOTS
VALID_SLOT_KEYS: frozenset[str] = frozenset(k for k, _ in ALL_SLOTS)

# Ankama numeric doubleBonusPosition ID -> slot key
_DOUBLE_BONUS_POS_MAP: dict[int, str] = {
    0: "HEAD",
    3: "SHOULDERS",
    4: "NECK",
    5: "CHEST",
    7: "LEFT_HAND",
    8: "RIGHT_HAND",
    10: "BELT",
    12: "LEGS",
    13: "BACK",
    15: "FIRST_WEAPON",
}

# Official Wakfu shard socket colors (1=Red, 2=Green, 3=Blue, 4=White wildcard)
SHARD_COLORS: dict[int, tuple[str, str]] = {
    1: ("shard_col_red", "#e85a5a"),
    2: ("shard_col_green", "#52cf76"),
    3: ("shard_col_blue", "#4fb4f2"),
    4: ("shard_col_white", "#eef2f8"),
}

# Official item level thresholds for shard levels 1..11 (from Ankama shardsParameters.shardLevelRequirement)
SHARD_LEVEL_REQUIREMENTS: tuple[int, ...] = (0, 36, 51, 66, 81, 96, 126, 141, 171, 186, 216)

# Built-in fallback table for all 15 active Wakfu 1.94 enchantment shards (exact Ankama values)
DEFAULT_SHARDS: tuple[dict[str, Any], ...] = (
    {"id": 27094, "col": 3, "stat": "elem_mastery", "val": 1, "dbl": ["CHEST", "BACK"], "t": {"es": "Dominio elemental", "en": "Elemental Mastery", "fr": "Maîtrise Élémentaire", "pt": "Domínio Elemental"}},
    {"id": 27097, "col": 1, "stat": "melee_mastery", "val": 1, "dbl": ["HEAD", "BACK"], "t": {"es": "Dominio de melé", "en": "Melee Mastery", "fr": "Maîtrise Mêlée", "pt": "Domínio Corpo a Corpo"}},
    {"id": 27098, "col": 1, "stat": "dist_mastery", "val": 1, "dbl": ["BELT", "FIRST_WEAPON"], "t": {"es": "Dominio distancia", "en": "Distance Mastery", "fr": "Maîtrise Distance", "pt": "Domínio Distância"}},
    {"id": 27099, "col": 1, "stat": "berserk_mastery", "val": 1, "dbl": ["NECK", "BACK"], "t": {"es": "Dominio berserker", "en": "Berserk Mastery", "fr": "Maîtrise Berserk", "pt": "Domínio Berserk"}},
    {"id": 27100, "col": 2, "stat": "crit_mastery", "val": 1, "dbl": ["SHOULDERS", "FIRST_WEAPON"], "t": {"es": "Dominio crítico", "en": "Critical Mastery", "fr": "Maîtrise Critique", "pt": "Domínio Crítico"}},
    {"id": 27101, "col": 2, "stat": "rear_mastery", "val": 1, "dbl": ["BELT", "LEGS"], "t": {"es": "Dominio espalda", "en": "Rear Mastery", "fr": "Maîtrise Dos", "pt": "Domínio Costas"}},
    {"id": 27110, "col": 3, "stat": "heal_mastery", "val": 1, "dbl": ["SHOULDERS", "NECK"], "t": {"es": "Dominio cura", "en": "Healing Mastery", "fr": "Maîtrise Soin", "pt": "Domínio Cura"}},
    {"id": 27109, "col": 3, "stat": "hp", "val": 4, "dbl": ["FIRST_WEAPON", "HEAD"], "t": {"es": "Vida (PdV)", "en": "Health (HP)", "fr": "Vie (PdV)", "pt": "Vida (PV)"}},
    {"id": 27105, "col": 2, "stat": "fire_res", "val": 2, "dbl": ["CHEST", "BELT"], "t": {"es": "Resistencia al fuego", "en": "Fire Resistance", "fr": "Résistance Feu", "pt": "Resistência a Fogo"}},
    {"id": 27106, "col": 3, "stat": "water_res", "val": 2, "dbl": ["SHOULDERS", "CHEST"], "t": {"es": "Resistencia al agua", "en": "Water Resistance", "fr": "Résistance Eau", "pt": "Resistência a Água"}},
    {"id": 27107, "col": 1, "stat": "earth_res", "val": 2, "dbl": ["CHEST", "LEGS"], "t": {"es": "Resistencia a la tierra", "en": "Earth Resistance", "fr": "Résistance Terre", "pt": "Resistência a Terra"}},
    {"id": 27108, "col": 3, "stat": "air_res", "val": 2, "dbl": ["CHEST", "BACK"], "t": {"es": "Resistencia al aire", "en": "Air Resistance", "fr": "Résistance Air", "pt": "Resistência a Ar"}},
    {"id": 27102, "col": 3, "stat": "lock", "val": 3, "dbl": ["LEFT_HAND", "RIGHT_HAND"], "t": {"es": "Placaje", "en": "Lock", "fr": "Tacle", "pt": "Bloqueio"}},
    {"id": 27103, "col": 2, "stat": "dodge", "val": 3, "dbl": ["LEFT_HAND", "RIGHT_HAND"], "t": {"es": "Esquiva", "en": "Dodge", "fr": "Esquive", "pt": "Esquiva"}},
    {"id": 27104, "col": 2, "stat": "init", "val": 2, "dbl": ["NECK", "BACK"], "t": {"es": "Iniciativa", "en": "Initiative", "fr": "Initiative", "pt": "Iniciativa"}},
)

# Official Wakfu Aptitude definitions: category -> list of (key, i18n_label_key, max_pts_or_None, effects_per_pt)
APTITUDE_DEFS: dict[str, tuple[tuple[str, str, int | None, dict[str, int]], ...]] = {
    "int": (
        ("int_res", "apt_int_res", 10, {"elem_res": 10}),
        ("int_hp_pct", "apt_int_hp_pct", None, {"hp_pct": 4}),
        ("int_barrier", "apt_int_barrier", 10, {"barrier": 1}),
        ("int_armor_recv", "apt_int_armor_recv", 10, {"armor_received": 4}),
    ),
    "str": (
        ("str_elem", "apt_str_elem", None, {"elem_mastery": 5}),
        ("str_dist", "apt_str_dist", 20, {"dist_mastery": 8}),
        ("str_melee", "apt_str_melee", 20, {"melee_mastery": 8}),
        ("str_hp", "apt_str_hp", None, {"hp": 20}),
    ),
    "agi": (
        ("agi_lock", "apt_agi_lock", None, {"lock": 6}),
        ("agi_dodge", "apt_agi_dodge", None, {"dodge": 6}),
        ("agi_init", "apt_agi_init", 20, {"init": 4}),
        ("agi_lock_dodge", "apt_agi_lock_dodge", None, {"lock": 4, "dodge": 4}),
        ("agi_will", "apt_agi_will", 20, {"willpower": 1}),
    ),
    "cha": (
        ("cha_crit_pct", "apt_cha_crit_pct", 20, {"crit_pct": 1}),
        ("cha_block", "apt_cha_block", 20, {"block": 1}),
        ("cha_crit_m", "apt_cha_crit_m", None, {"crit_mastery": 4}),
        ("cha_rear_m", "apt_cha_rear_m", None, {"rear_mastery": 6}),
        ("cha_berserk_m", "apt_cha_berserk_m", None, {"berserk_mastery": 8}),
        ("cha_heal_m", "apt_cha_heal_m", None, {"heal_mastery": 6}),
        ("cha_crit_res", "apt_cha_crit_res", 20, {"crit_res": 4}),
        ("cha_rear_res", "apt_cha_rear_res", 20, {"rear_res": 4}),
    ),
    "maj": (
        ("maj_ap", "apt_maj_ap", 1, {"ap": 1}),
        ("maj_mp", "apt_maj_mp", 1, {"mp": 1, "elem_mastery": 20}),
        ("maj_range", "apt_maj_range", 1, {"range": 1, "elem_mastery": 40}),
        ("maj_wp", "apt_maj_wp", 1, {"wp": 2}),
        ("maj_control", "apt_maj_control", 1, {"control": 2, "elem_mastery": 40}),
        ("maj_di", "apt_maj_di", 1, {"di": 10}),
        ("maj_res", "apt_maj_res", 1, {"elem_res": 50}),
    ),
}

# ActionId -> (stat_key, sign)
_ACTION_STAT_MAP: dict[int, tuple[str, int]] = {
    20: ("hp", 1),
    21: ("hp", -1),
    31: ("ap", 1),
    56: ("ap", -1),
    41: ("mp", 1),
    57: ("mp", -1),
    191: ("wp", 1),
    193: ("wp", 1),
    192: ("wp", -1),
    160: ("range", 1),
    161: ("range", -1),
    150: ("crit_pct", 1),
    168: ("crit_pct", -1),
    875: ("block", 1),
    876: ("block", -1),
    120: ("elem_mastery", 1),
    130: ("elem_mastery", -1),
    122: ("fire_mastery", 1),
    132: ("fire_mastery", -1),
    124: ("water_mastery", 1),
    123: ("earth_mastery", 1),
    125: ("air_mastery", 1),
    1052: ("melee_mastery", 1),
    1059: ("melee_mastery", -1),
    1053: ("dist_mastery", 1),
    1060: ("dist_mastery", -1),
    149: ("crit_mastery", 1),
    1056: ("crit_mastery", -1),
    180: ("rear_mastery", 1),
    181: ("rear_mastery", -1),
    1055: ("berserk_mastery", 1),
    1061: ("berserk_mastery", -1),
    26: ("heal_mastery", 1),
    80: ("elem_res", 1),
    90: ("elem_res", -1),
    100: ("elem_res", -1),
    82: ("fire_res", 1),
    97: ("fire_res", -1),
    83: ("water_res", 1),
    98: ("water_res", -1),
    84: ("earth_res", 1),
    96: ("earth_res", -1),
    85: ("air_res", 1),
    988: ("crit_res", 1),
    1062: ("crit_res", -1),
    71: ("rear_res", 1),
    1063: ("rear_res", -1),
    175: ("dodge", 1),
    176: ("dodge", -1),
    173: ("lock", 1),
    174: ("lock", -1),
    171: ("init", 1),
    172: ("init", -1),
    177: ("willpower", 1),
    166: ("wisdom", 1),
    162: ("prospecting", 1),
    183: ("armor_given", 1),
    185: ("armor_received", 1),
}

STAT_FILTER_KEYS: tuple[str, ...] = (
    "",
    "ap",
    "mp",
    "wp",
    "range",
    "crit_pct",
    "block",
    "elem_mastery",
    "dist_mastery",
    "melee_mastery",
    "crit_mastery",
    "rear_mastery",
    "berserk_mastery",
    "heal_mastery",
    "elem_res",
    "dodge",
    "lock",
    "willpower",
)


def max_shard_level_for_item(item_level: int) -> int:
    """Return official max enchantment shard level (1..11) allowed for an item of `item_level`."""
    lvl = max(0, int(item_level))
    best = 1
    for idx, req in enumerate(SHARD_LEVEL_REQUIREMENTS, start=1):
        if lvl >= req:
            best = idx
    return best


def sublimation_matches_sockets(pattern: list[int], socket_colors: list[int]) -> bool:
    """Return True if a 3-color sublimation pattern matches any contiguous slice (4 = White wildcard)."""
    if not pattern:
        return True
    plen = len(pattern)
    if len(socket_colors) < plen:
        return False
    for start in range(len(socket_colors) - plen + 1):
        ok = True
        for k in range(plen):
            sc = int(socket_colors[start + k])
            if sc != 4 and sc != int(pattern[k]):
                ok = False
                break
        if ok:
            return True
    return False


def aptitude_budgets(level: int) -> dict[str, int]:
    """Return official Wakfu aptitude point budgets by category for `level` (1..245)."""
    lvl = max(1, min(245, int(level)))
    return {
        "int": ((lvl - 2) // 4 + 1) if lvl >= 2 else 0,
        "str": ((lvl - 3) // 4 + 1) if lvl >= 3 else 0,
        "agi": ((lvl - 4) // 4 + 1) if lvl >= 4 else 0,
        "cha": ((lvl - 5) // 4 + 1) if lvl >= 5 else 0,
        "maj": sum(1 for m in (25, 75, 125, 175) if lvl >= m),
    }


def _norm_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _fetch_json(url: str, timeout: int = 25) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "KrosmoLens/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _eval_effect_val(params: list[Any], item_type_id: int, item_level: int) -> int:
    if not params:
        return 0
    base = float(params[0])
    step = float(params[1]) if len(params) >= 2 else 0.0
    if step != 0.0:
        scale_lvl = 50 if item_type_id in (582, 611) else (100 if item_level <= 1 else item_level)
        return int(math.floor(base + step * scale_lvl + 1e-6))
    return int(math.floor(base + 1e-6))


def render_wakforge_state_desc(
    state_entry: dict[str, Any], level: int, trans: dict[str, str]
) -> str:
    """Format a WakForge (MIT) state_data entry at `level` into readable localized text."""
    lvl = max(1, int(level))
    lines: list[str] = []
    for row in state_entry.get("descriptionData") or ():
        if not isinstance(row, dict):
            continue
        tkey = str(row.get("text") or "")
        txt = str(trans.get(tkey) or "").strip()
        if not txt:
            continue
        for k, v in row.items():
            if k.startswith("num_") and isinstance(v, dict):
                val = v.get(f"level_{lvl}")
                if val is None:
                    avail = sorted(
                        (int(lk.split("_", 1)[1]), lv)
                        for lk, lv in v.items()
                        if lk.startswith("level_") and lk.split("_", 1)[1].isdigit()
                    )
                    val = avail[-1][1] if avail else ""
                txt = txt.replace("{" + k + "}", str(val))
        prefix = "  • " if row.get("indented") else ""
        lines.append(prefix + txt)
    return "\n".join(lines).strip()


def fetch_wakforge_sublimation_descs(timeout: int = 15) -> dict[str, Any]:
    """Fetch MIT-licensed WakForge sublimation state descriptions in ES/EN/FR/PT (graceful fallback)."""
    try:
        sdata = _fetch_json(f"{WAKFORGE_RAW_BASE}/src/models/state_data.json", timeout=timeout)
        if not isinstance(sdata, list):
            return {}
        by_sid = {
            int(e["id"]): e
            for e in sdata
            if isinstance(e, dict) and str(e.get("id", "")).isdigit()
        }
        langs: dict[str, dict[str, str]] = {}
        for lc in ("es", "en", "fr", "pt"):
            td = _fetch_json(
                f"{WAKFORGE_RAW_BASE}/src/plugins/i18n/statesTranslations/{lc}_states.json",
                timeout=timeout,
            )
            if isinstance(td, dict):
                langs[lc] = td
        return {"states": by_sid, "langs": langs}
    except Exception:
        return {}


def parse_ankama_items(
    raw_items: list[dict[str, Any]],
    raw_etypes: list[dict[str, Any]],
    version: str,
    state_descs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert raw Ankama GameData items + equipmentItemTypes into a compact local builder catalog."""
    wf_states: dict[int, dict[str, Any]] = (
        dict(state_descs.get("states") or {}) if isinstance(state_descs, dict) else {}
    )
    wf_langs: dict[str, dict[str, str]] = (
        dict(state_descs.get("langs") or {}) if isinstance(state_descs, dict) else {}
    )
    type_map: dict[int, tuple[list[str], list[str]]] = {}
    for et in raw_etypes:
        ed = et.get("definition") or {}
        tid = int(ed.get("id", 0) or 0)
        pos = [p for p in (ed.get("equipmentPositions") or []) if p in VALID_SLOT_KEYS]
        dis = [p for p in (ed.get("equipmentDisabledPositions") or []) if p in VALID_SLOT_KEYS]
        if tid and pos:
            type_map[tid] = (pos, dis)

    compact_items: list[dict[str, Any]] = []
    compact_shards: list[dict[str, Any]] = []
    compact_subs: list[dict[str, Any]] = []

    for raw in raw_items:
        defn = raw.get("definition") or {}
        it = defn.get("item") or {}
        bp = it.get("baseParameters") or {}
        iid = int(it.get("id", 0) or 0)
        gfx = int((it.get("graphicParameters") or {}).get("gfxId", 0) or 0)
        titles_raw = raw.get("title") or {}
        titles = {
            lc: str(titles_raw.get(lc) or titles_raw.get("en") or titles_raw.get("fr") or "").strip()
            for lc in ("es", "en", "fr", "pt")
        }
        if not any(titles.values()):
            continue

        # 1. Enchantment Shards (Engarces)
        sp_sh = it.get("shardsParameters")
        if isinstance(sp_sh, dict):
            effs = defn.get("equipEffects") or []
            if effs:
                ed = (effs[0].get("effect") or {}).get("definition") or {}
                aid = int(ed.get("actionId", 0) or 0)
                if aid in _ACTION_STAT_MAP:
                    skey, sign = _ACTION_STAT_MAP[aid]
                    params = ed.get("params") or [1.0]
                    val = max(1, int(round(float(params[0]))) * sign)
                    dbl_slots = [
                        _DOUBLE_BONUS_POS_MAP[int(p)]
                        for p in (sp_sh.get("doubleBonusPosition") or ())
                        if int(p) in _DOUBLE_BONUS_POS_MAP
                    ]
                    compact_shards.append(
                        {
                            "id": iid,
                            "col": int(sp_sh.get("color", 1) or 1),
                            "stat": skey,
                            "val": val,
                            "dbl": dbl_slots,
                            "t": titles,
                        }
                    )
            continue

        # 2. Sublimation Scrolls (Normal / Epic / Relic)
        sp_sub = it.get("sublimationParameters")
        if isinstance(sp_sub, dict):
            is_epic = bool(sp_sub.get("isEpic"))
            is_relic = bool(sp_sub.get("isRelic"))
            kind = "epic" if is_epic else ("relic" if is_relic else "normal")
            pat = [int(c) for c in (sp_sub.get("slotColorPattern") or ()) if int(c) in (1, 2, 3, 4)]
            sid = 0
            slvl = 1
            for ef in defn.get("equipEffects") or ():
                ed = (ef.get("effect") or {}).get("definition") or {}
                if int(ed.get("actionId", 0) or 0) == 304:
                    p = ed.get("params") or []
                    if len(p) >= 1:
                        sid = int(round(float(p[0])))
                    if len(p) >= 3:
                        slvl = max(1, int(round(float(p[2]))))
                    break
            raw_desc = raw.get("description") or {}
            mlvl = 0
            m_cap = re.search(r"(\d+)\s*\.?$", str(raw_desc.get("en") or raw_desc.get("es") or "").strip())
            if m_cap and kind == "normal":
                mlvl = int(m_cap.group(1))
            sub_entry: dict[str, Any] = {
                "id": iid,
                "gfx": gfx,
                "kind": kind,
                "pat": pat,
                "t": titles,
            }
            if sid:
                sub_entry["sid"] = sid
                sub_entry["slvl"] = slvl
            if mlvl > 0:
                sub_entry["mlvl"] = mlvl
            if sid and sid in wf_states:
                st_obj = wf_states[sid]
                descs: dict[str, str] = {}
                for lc in ("es", "en", "fr", "pt"):
                    txt = render_wakforge_state_desc(st_obj, slvl, wf_langs.get(lc) or {})
                    if txt:
                        descs[lc] = txt
                if descs:
                    sub_entry["d"] = descs
            compact_subs.append(sub_entry)
            continue

        # 3. Equippable Items
        tid = int(bp.get("itemTypeId", 0) or 0)
        if tid not in type_map:
            continue
        pos, dis = type_map[tid]
        lvl = int(it.get("level", 0) or 0)
        rar = int(bp.get("rarity", 1) or 1)
        max_shards = int(bp.get("maximumShardSlotNumber", 0) or 0)

        stats: dict[str, int] = {}
        rand_elem: list[int] | None = None
        rand_res: list[int] | None = None

        for ef in defn.get("equipEffects") or []:
            ed = (ef.get("effect") or {}).get("definition") or {}
            aid = int(ed.get("actionId", 0) or 0)
            params = ed.get("params") or []
            if aid == 1068:
                val = _eval_effect_val(params, tid, lvl)
                n_el = int(round(float(params[2]))) if len(params) >= 3 else 1
                if val > 0:
                    if n_el >= 4:
                        stats["elem_mastery"] = stats.get("elem_mastery", 0) + val
                    else:
                        rand_elem = [val, max(1, n_el)]
            elif aid == 1069:
                val = _eval_effect_val(params, tid, lvl)
                n_el = int(round(float(params[2]))) if len(params) >= 3 else 1
                if val > 0:
                    if n_el >= 4:
                        stats["elem_res"] = stats.get("elem_res", 0) + val
                    else:
                        rand_res = [val, max(1, n_el)]
            elif aid in (39, 40):
                val = _eval_effect_val(params, tid, lvl)
                char_id = int(round(float(params[4]))) if len(params) >= 5 else 0
                sign = 1 if aid == 39 else -1
                if val and char_id == 120:
                    stats["armor_given"] = stats.get("armor_given", 0) + sign * val
                elif val and char_id == 121:
                    stats["armor_received"] = stats.get("armor_received", 0) + sign * val
            elif aid in _ACTION_STAT_MAP:
                skey, sign = _ACTION_STAT_MAP[aid]
                val = _eval_effect_val(params, tid, lvl)
                if val != 0:
                    stats[skey] = stats.get(skey, 0) + sign * val

        if not stats and rand_elem is None and rand_res is None and lvl == 0:
            continue

        entry: dict[str, Any] = {
            "id": iid,
            "lvl": lvl,
            "rar": rar,
            "tid": tid,
            "pos": pos,
            "gfx": gfx,
            "sh": max_shards,
            "t": titles,
            "s": stats,
        }
        if dis:
            entry["dis"] = dis
        if rand_elem is not None:
            entry["re"] = rand_elem
        if rand_res is not None:
            entry["rr"] = rand_res
        compact_items.append(entry)

    compact_items.sort(key=lambda x: (-x["lvl"], -x["rar"], x["t"]["es"].lower()))
    compact_subs.sort(key=lambda x: (x["kind"], x["t"]["es"].lower()))
    return {
        "schema": CATALOG_SCHEMA_VERSION,
        "version": version,
        "count": len(compact_items),
        "items": compact_items,
        "shards": compact_shards or list(DEFAULT_SHARDS),
        "sublimations": compact_subs,
    }


def catalog_cache_path(base_dir: Path) -> Path:
    return Path(base_dir) / "gamedata_cache" / "wakfu_equip_catalog.json"


def load_cached_catalog(base_dir: Path) -> dict[str, Any] | None:
    """Load preprocessed local Wakfu equipment catalog if present and matching current schema."""
    path = catalog_cache_path(base_dir)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if (
            isinstance(data, dict)
            and data.get("schema") == CATALOG_SCHEMA_VERSION
            and isinstance(data.get("items"), list)
            and data["items"]
        ):
            return data
    except Exception:
        return None
    return None


def fetch_and_cache_catalog(
    base_dir: Path, force_refresh: bool = False, timeout: int = 25
) -> dict[str, Any]:
    """Fetch official Ankama GameData JSON if version/schema changed, cache locally, and return."""
    cfg = _fetch_json(f"{ANKAMA_GAMEDATA_BASE}/config.json", timeout=timeout)
    version = str(cfg.get("version") or "").strip()
    if not version:
        raise ValueError("Ankama GameData config.json missing version")

    cached = load_cached_catalog(base_dir)
    if not force_refresh and cached is not None and cached.get("version") == version:
        return cached

    etypes = _fetch_json(
        f"{ANKAMA_GAMEDATA_BASE}/{version}/equipmentItemTypes.json", timeout=timeout
    )
    items = _fetch_json(f"{ANKAMA_GAMEDATA_BASE}/{version}/items.json", timeout=timeout)
    state_descs = fetch_wakforge_sublimation_descs(timeout=min(15, timeout))
    catalog = parse_ankama_items(items, etypes, version, state_descs=state_descs)

    out_path = catalog_cache_path(base_dir)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp")
    tmp_path.write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    tmp_path.replace(out_path)
    return catalog


class BuilderCatalog:
    """Fast in-memory query, validation, shard/sublimation, aptitude, and stat aggregation engine."""

    def __init__(self, data: dict[str, Any]) -> None:
        self.version: str = str(data.get("version") or "")
        self.items: list[dict[str, Any]] = list(data.get("items") or [])
        self.shards: list[dict[str, Any]] = list(data.get("shards") or DEFAULT_SHARDS)
        self.sublimations: list[dict[str, Any]] = list(data.get("sublimations") or [])

        self.by_id: dict[int, dict[str, Any]] = {}
        self.by_slot: dict[str, list[dict[str, Any]]] = {k: [] for k in VALID_SLOT_KEYS}
        self._norm_names: dict[int, str] = {}

        self.shards_by_id: dict[int, dict[str, Any]] = {int(s["id"]): s for s in self.shards}
        self.subs_by_id: dict[int, dict[str, Any]] = {int(s["id"]): s for s in self.sublimations}
        self.normal_subs: list[dict[str, Any]] = [s for s in self.sublimations if s.get("kind") == "normal"]
        self.epic_subs: list[dict[str, Any]] = [s for s in self.sublimations if s.get("kind") == "epic"]
        self.relic_subs: list[dict[str, Any]] = [s for s in self.sublimations if s.get("kind") == "relic"]

        for it in self.items:
            iid = int(it["id"])
            self.by_id[iid] = it
            titles = it.get("t") or {}
            self._norm_names[iid] = _norm_text(" ".join(str(v) for v in titles.values()))
            for pos in it.get("pos") or ():
                if pos in self.by_slot:
                    self.by_slot[pos].append(it)

    def item_name(self, entry: dict[str, Any], lang: str = "es") -> str:
        t = entry.get("t") or {}
        return str(t.get(lang) or t.get("es") or t.get("en") or t.get("fr") or f"#{entry.get('id', 0)}")

    def sublimation_desc(self, sub: dict[str, Any], lang: str = "es") -> str:
        """Return localized WakForge (MIT) effect description for a sublimation, or empty string."""
        d = sub.get("d") or {}
        if not isinstance(d, dict):
            return ""
        return str(d.get(lang) or d.get("es") or d.get("en") or d.get("fr") or "").strip()

    def sublimation_max_level(self, sub: dict[str, Any]) -> int:
        return int(sub.get("mlvl", 0) or 0)

    def is_two_handed(self, item: dict[str, Any]) -> bool:
        return "SECOND_WEAPON" in (item.get("dis") or ())

    def shards_for_color(self, color: int) -> list[dict[str, Any]]:
        """Return shards compatible with `color` (4 = White wildcard accepts every shard)."""
        if int(color) == 4:
            return list(self.shards)
        return [s for s in self.shards if int(s["col"]) == int(color)]

    def shard_value_on_slot(self, shard_id: int, shard_level: int, slot_key: str) -> tuple[str, int, bool]:
        """Return (stat_key, effective_value, is_doubled) for a shard on `slot_key`."""
        sh = self.shards_by_id.get(int(shard_id))
        if sh is None:
            return ("", 0, False)
        lvl = max(1, min(11, int(shard_level)))
        is_dbl = slot_key in (sh.get("dbl") or ())
        val = int(sh["val"]) * lvl * (2 if is_dbl else 1)
        return (str(sh["stat"]), val, is_dbl)

    def matching_sublimations(self, socket_colors: list[int]) -> list[dict[str, Any]]:
        """Return official normal sublimations whose color sequence matches `socket_colors`."""
        return [
            s for s in self.normal_subs if sublimation_matches_sockets(s.get("pat") or [], socket_colors)
        ]

    def search(
        self,
        slot: str,
        query: str = "",
        min_lvl: int = 0,
        max_lvl: int = 245,
        rarity: int | None = None,
        stat_filter: str = "",
        stat_filters: tuple[str, ...] | list[str] = (),
        lang: str = "es",
        limit: int = 120,
    ) -> list[dict[str, Any]]:
        """Filter items for a slot by text, level range, rarity, and positive stat presence."""
        pool = self.by_slot.get(slot, [])
        q_norm = _norm_text(query.strip())
        q_tokens = q_norm.split() if q_norm else []
        req_stats = [sf for sf in ([stat_filter] + list(stat_filters or ())) if sf]
        out: list[dict[str, Any]] = []

        for it in pool:
            lvl = int(it["lvl"])
            if slot not in ("PET", "MOUNT") and not (min_lvl <= lvl <= max_lvl):
                continue
            if rarity is not None and int(it["rar"]) != rarity:
                continue
            if req_stats:
                s = it.get("s") or {}
                ok_stats = True
                for sf in req_stats:
                    has_stat = int(s.get(sf, 0)) > 0
                    if sf == "elem_mastery" and it.get("re"):
                        has_stat = True
                    if sf == "elem_res" and it.get("rr"):
                        has_stat = True
                    if not has_stat:
                        ok_stats = False
                        break
                if not ok_stats:
                    continue
            if q_tokens:
                hay = self._norm_names.get(int(it["id"]), "")
                if not all(tok in hay for tok in q_tokens):
                    continue
            out.append(it)
            if len(out) >= limit:
                break
        return out

    def validate_and_equip(
        self,
        current_slots: dict[str, int],
        target_slot: str,
        item_id: int | None,
        lang: str = "es",
    ) -> tuple[dict[str, int], list[str]]:
        """Apply official Wakfu equipment constraints (1 Relic, 1 Epic, 2H lock, unique rings)."""
        new_slots = {k: int(v) for k, v in current_slots.items() if k in VALID_SLOT_KEYS and v}
        notes: list[str] = []

        if item_id is None:
            new_slots.pop(target_slot, None)
            return (new_slots, notes)

        item = self.by_id.get(int(item_id))
        if item is None or target_slot not in (item.get("pos") or ()):
            return (new_slots, notes)

        rar = int(item["rar"])
        if rar == 5:
            for sk, sid in list(new_slots.items()):
                if sk != target_slot:
                    other = self.by_id.get(sid)
                    if other and int(other["rar"]) == 5:
                        new_slots.pop(sk, None)
                        notes.append(f"Reliquia reemplazada: {self.item_name(other, lang)}")

        if rar == 7:
            for sk, sid in list(new_slots.items()):
                if sk != target_slot:
                    other = self.by_id.get(sid)
                    if other and int(other["rar"]) == 7:
                        new_slots.pop(sk, None)
                        notes.append(f"Épico reemplazado: {self.item_name(other, lang)}")

        if target_slot == "FIRST_WEAPON" and self.is_two_handed(item):
            if "SECOND_WEAPON" in new_slots:
                prev_off = self.by_id.get(new_slots.pop("SECOND_WEAPON"))
                if prev_off:
                    notes.append(f"Arma 2M retiró: {self.item_name(prev_off, lang)}")
        elif target_slot == "SECOND_WEAPON" and "FIRST_WEAPON" in new_slots:
            cur_main = self.by_id.get(new_slots["FIRST_WEAPON"])
            if cur_main and self.is_two_handed(cur_main):
                new_slots.pop("FIRST_WEAPON", None)
                notes.append(f"Mano secundaria retiró arma 2M: {self.item_name(cur_main, lang)}")

        if target_slot in ("LEFT_HAND", "RIGHT_HAND"):
            other_ring_slot = "RIGHT_HAND" if target_slot == "LEFT_HAND" else "LEFT_HAND"
            if new_slots.get(other_ring_slot) == int(item_id):
                new_slots.pop(other_ring_slot, None)
                notes.append("Anillo único movido a la otra ranura")

        new_slots[target_slot] = int(item_id)
        return (new_slots, notes)

    def compute_build_totals(
        self,
        level: int,
        slots: dict[str, int],
        enchants: dict[str, dict[str, Any]] | None = None,
        epic_sub_id: int | None = None,
        relic_sub_id: int | None = None,
        aptitudes: dict[str, int] | None = None,
        guild_bonus: bool = False,
    ) -> dict[str, Any]:
        """Compute base + gear + shards (with x2 bonus) + aptitudes + guild bonus totals."""
        lvl = max(1, min(245, int(level)))
        totals: dict[str, int] = {
            "hp": 50 + 10 * lvl,
            "ap": 6,
            "mp": 3,
            "wp": 6,
            "range": 0,
            "control": 1,
            "crit_pct": 3,
            "block": 0,
            "di": 0,
            "elem_mastery": 0,
            "fire_mastery": 0,
            "water_mastery": 0,
            "earth_mastery": 0,
            "air_mastery": 0,
            "melee_mastery": 0,
            "dist_mastery": 0,
            "crit_mastery": 0,
            "rear_mastery": 0,
            "berserk_mastery": 0,
            "heal_mastery": 0,
            "elem_res": 0,
            "fire_res": 0,
            "water_res": 0,
            "earth_res": 0,
            "air_res": 0,
            "crit_res": 0,
            "rear_res": 0,
            "dodge": 0,
            "lock": 0,
            "init": 0,
            "willpower": 0,
            "wisdom": 0,
            "prospecting": 0,
            "armor_given": 0,
            "armor_received": 0,
            "barrier": 0,
            "rand_elem_sum": 0,
            "rand_res_sum": 0,
        }

        equipped_count = 0
        has_relic = False
        has_epic = False
        two_handed = False
        total_shards_equipped = 0
        active_piece_subs = 0

        ench_map = enchants or {}

        for sk, sid in slots.items():
            if sk not in VALID_SLOT_KEYS or not sid:
                continue
            item = self.by_id.get(int(sid))
            if item is None:
                continue
            equipped_count += 1
            if int(item["rar"]) == 5:
                has_relic = True
            if int(item["rar"]) == 7:
                has_epic = True
            if sk == "FIRST_WEAPON" and self.is_two_handed(item):
                two_handed = True

            for k, v in (item.get("s") or {}).items():
                if k in totals:
                    totals[k] += int(v)

            slot_ench = ench_map.get(sk)
            re_spec = item.get("re")
            if re_spec:
                re_val = int(re_spec[0])
                re_cnt = max(1, min(3, int(re_spec[1])))
                chosen_re = _clean_elem_list(
                    slot_ench.get("re_elems") if isinstance(slot_ench, dict) else None,
                    re_cnt,
                )
                if chosen_re:
                    for el in chosen_re:
                        totals[f"{el}_mastery"] += re_val
                else:
                    totals["rand_elem_sum"] += re_val

            rr_spec = item.get("rr")
            if rr_spec:
                rr_val = int(rr_spec[0])
                rr_cnt = max(1, min(3, int(rr_spec[1])))
                chosen_rr = _clean_elem_list(
                    slot_ench.get("rr_elems") if isinstance(slot_ench, dict) else None,
                    rr_cnt,
                )
                if chosen_rr:
                    for el in chosen_rr:
                        totals[f"{el}_res"] += rr_val
                else:
                    totals["rand_res_sum"] += rr_val

            # Apply Enchantment Shards & piece Sublimation
            if isinstance(slot_ench, dict) and int(item.get("sh", 0)) > 0:
                max_sh_lvl = max_shard_level_for_item(int(item["lvl"]))
                max_slots = int(item.get("sh", 0))
                sockets = list(slot_ench.get("sockets") or [])[:max_slots]
                sock_colors: list[int] = []
                for sock in sockets:
                    if not isinstance(sock, dict):
                        continue
                    col = int(sock.get("color", 1) or 1)
                    sock_colors.append(col)
                    sh_id = int(sock.get("shard_id", 0) or 0)
                    sh_lvl = max(1, min(max_sh_lvl, int(sock.get("level", 1) or 1)))
                    if sh_id > 0:
                        sh_meta = self.shards_by_id.get(sh_id)
                        if sh_meta and (col == 4 or int(sh_meta["col"]) == col):
                            st_k, st_v, _is_dbl = self.shard_value_on_slot(sh_id, sh_lvl, sk)
                            if st_k in totals:
                                totals[st_k] += st_v
                                total_shards_equipped += 1
                sub_id = int(slot_ench.get("sub_id", 0) or 0)
                if sub_id > 0:
                    sub_meta = self.subs_by_id.get(sub_id)
                    if sub_meta and sublimation_matches_sockets(sub_meta.get("pat") or [], sock_colors):
                        active_piece_subs += 1

        # Apply Aptitudes (clamped per official category budgets & individual caps)
        apts = aptitudes or {}
        budgets = aptitude_budgets(lvl)
        hp_pct_bonus = 0
        apts_spent = 0
        for cat_key, defs in APTITUDE_DEFS.items():
            rem = budgets[cat_key]
            for akey, _lkey, cap, effects in defs:
                pts = max(0, int(apts.get(akey, 0) or 0))
                if cap is not None:
                    pts = min(pts, cap)
                pts = min(pts, rem)
                if pts <= 0:
                    continue
                rem -= pts
                apts_spent += pts
                for ek, ev in effects.items():
                    if ek == "hp_pct":
                        hp_pct_bonus += ev * pts
                    elif ek in totals:
                        totals[ek] += ev * pts

        if guild_bonus:
            for gk, gv in GUILD_BONUS_STATS.items():
                if gk in totals:
                    totals[gk] += gv

        if hp_pct_bonus > 0:
            totals["hp"] = int(round(totals["hp"] * (1.0 + hp_pct_bonus / 100.0)))

        base_el = totals["elem_mastery"] + totals["rand_elem_sum"]
        eff_mastery = {
            "fire": base_el + totals["fire_mastery"],
            "water": base_el + totals["water_mastery"],
            "earth": base_el + totals["earth_mastery"],
            "air": base_el + totals["air_mastery"],
        }
        base_res = totals["elem_res"] + totals["rand_res_sum"]
        eff_res_raw = {
            "fire": base_res + totals["fire_res"],
            "water": base_res + totals["water_res"],
            "earth": base_res + totals["earth_res"],
            "air": base_res + totals["air_res"],
        }
        eff_res_pct = {k: wakfu_res_rating_to_pct(v) for k, v in eff_res_raw.items()}

        top_elem_m = max(eff_mastery.values())
        sec_m = max(totals["dist_mastery"], totals["melee_mastery"]) + max(0, totals["rear_mastery"])
        calc_export = {
            "elem": top_elem_m,
            "sec": sec_m,
            "crit_m": totals["crit_mastery"],
            "di": totals["di"],
            "crit_pct": max(0, min(100, totals["crit_pct"])),
        }

        return {
            "level": lvl,
            "equipped_count": equipped_count,
            "has_relic": has_relic,
            "has_epic": has_epic,
            "two_handed": two_handed,
            "shards_count": total_shards_equipped,
            "piece_subs_count": active_piece_subs,
            "epic_sub_id": int(epic_sub_id) if (epic_sub_id and has_epic) else None,
            "relic_sub_id": int(relic_sub_id) if (relic_sub_id and has_relic) else None,
            "apts_spent": apts_spent,
            "apts_total": sum(budgets.values()),
            "guild_bonus": bool(guild_bonus),
            "totals": totals,
            "eff_mastery": eff_mastery,
            "eff_res_raw": eff_res_raw,
            "eff_res_pct": eff_res_pct,
            "calc_export": calc_export,
        }


_BUILD_CODE_PREFIX = "KRL1:"
_VALID_SLOT_KEYS: frozenset[str] = frozenset(sk for sk, _ in ALL_SLOTS)
VALID_ELEM_KEYS: tuple[str, ...] = ("fire", "water", "earth", "air")
GUILD_BONUS_STATS: dict[str, int] = {
    "hp": 55,
    "elem_res": 20,
    "di": 8,
    "lock": 20,
    "dodge": 20,
    "init": 10,
    "wisdom": 10,
    "prospecting": 10,
}


def _clean_elem_list(raw: Any, limit: int = 3) -> list[str]:
    if not isinstance(raw, (list, tuple)):
        return []
    out: list[str] = []
    for item in raw:
        k = str(item or "").strip().lower()
        if k in VALID_ELEM_KEYS and k not in out:
            out.append(k)
            if len(out) >= limit:
                break
    return out


def encode_build_code(build: dict[str, Any], name: str = "") -> str:
    """Serialize a BuilderView build snapshot into a compact shareable `KRL1:...` code."""
    ench_out: dict[str, dict[str, Any]] = {}
    for k, v in (build.get("enchants") or {}).items():
        if str(k) not in _VALID_SLOT_KEYS or not isinstance(v, dict):
            continue
        se: dict[str, Any] = {
            "sockets": [
                {
                    "color": max(0, min(4, int(s.get("color", 0) or 0))),
                    "shard_id": int(s.get("shard_id", 0) or 0),
                    "level": max(0, min(10, int(s.get("level", 0) or 0))),
                }
                for s in (v.get("sockets") or [])[:4]
                if isinstance(s, dict)
            ],
            "sub_id": max(0, int(v.get("sub_id", 0) or 0)),
        }
        re_el = _clean_elem_list(v.get("re_elems"), 3)
        rr_el = _clean_elem_list(v.get("rr_elems"), 3)
        if re_el:
            se["re_elems"] = re_el
        if rr_el:
            se["rr_elems"] = rr_el
        ench_out[str(k)] = se

    payload = {
        "v": 1,
        "name": str(name or "").strip()[:32],
        "level": max(1, min(245, int(build.get("level", 230)))),
        "breed": max(0, int(build.get("breed", 0) or 0)),
        "sex": build.get("sex") if build.get("sex") in (0, 1) else None,
        "slots": {
            str(k): int(v)
            for k, v in (build.get("slots") or {}).items()
            if str(k) in _VALID_SLOT_KEYS and int(v or 0) > 0
        },
        "enchants": ench_out,
        "epic_sub": int(build.get("epic_sub") or 0) or None,
        "relic_sub": int(build.get("relic_sub") or 0) or None,
        "aptitudes": {
            str(k): max(0, int(v))
            for k, v in (build.get("aptitudes") or {}).items()
            if int(v or 0) > 0
        },
        "guild_bonus": bool(build.get("guild_bonus", False)),
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    comp = zlib.compress(raw, level=9)
    b64 = base64.urlsafe_b64encode(comp).rstrip(b"=").decode("ascii")
    return f"{_BUILD_CODE_PREFIX}{b64}"


def decode_build_code(code: str) -> tuple[str, dict[str, Any]]:
    """Decode and strictly validate a `KRL1:...` build code into `(name, snapshot_dict)`."""
    clean = str(code or "").strip()
    if not clean.startswith(_BUILD_CODE_PREFIX) or len(clean) > 16384:
        raise ValueError("Invalid KrosmoLens build code prefix or length")
    b64 = clean[len(_BUILD_CODE_PREFIX):]
    pad = "=" * ((4 - len(b64) % 4) % 4)
    try:
        comp = base64.urlsafe_b64decode(b64 + pad)
        decomp = zlib.decompressobj()
        raw = decomp.decompress(comp, 65536)
        if decomp.unconsumed_tail:
            raise ValueError("Build code payload too large")
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Malformed KrosmoLens build code") from exc
    if not isinstance(data, dict) or data.get("v") != 1:
        raise ValueError("Unsupported KrosmoLens build code version")

    slots_in = data.get("slots") if isinstance(data.get("slots"), dict) else {}
    ench_in = data.get("enchants") if isinstance(data.get("enchants"), dict) else {}
    apt_in = data.get("aptitudes") if isinstance(data.get("aptitudes"), dict) else {}

    entry: dict[str, Any] = {
        "level": max(1, min(245, int(data.get("level", 230)))),
        "breed": max(0, int(data.get("breed", 0) or 0)),
        "sex": data.get("sex") if data.get("sex") in (0, 1) else None,
        "slots": {
            str(k): int(v)
            for k, v in slots_in.items()
            if str(k) in _VALID_SLOT_KEYS and int(v or 0) > 0
        },
        "enchants": {
            str(k): {
                "sockets": [
                    {
                        "color": max(0, min(4, int(s.get("color", 0) or 0))),
                        "shard_id": int(s.get("shard_id", 0) or 0),
                        "level": max(0, min(10, int(s.get("level", 0) or 0))),
                    }
                    for s in (v.get("sockets") or [])[:4]
                    if isinstance(s, dict)
                ],
                "sub_id": max(0, int(v.get("sub_id", 0) or 0)),
                **(
                    {"re_elems": _clean_elem_list(v.get("re_elems"), 3)}
                    if _clean_elem_list(v.get("re_elems"), 3)
                    else {}
                ),
                **(
                    {"rr_elems": _clean_elem_list(v.get("rr_elems"), 3)}
                    if _clean_elem_list(v.get("rr_elems"), 3)
                    else {}
                ),
            }
            for k, v in ench_in.items()
            if str(k) in _VALID_SLOT_KEYS and isinstance(v, dict)
        },
        "epic_sub": int(data.get("epic_sub") or 0) or None,
        "relic_sub": int(data.get("relic_sub") or 0) or None,
        "aptitudes": {
            str(k): max(0, int(v))
            for k, v in apt_in.items()
            if int(v or 0) > 0
        },
        "guild_bonus": bool(data.get("guild_bonus", False)),
    }
    name = str(data.get("name") or "").strip()[:32]
    return name, entry
