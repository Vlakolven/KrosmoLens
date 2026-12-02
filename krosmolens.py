"""KrosmoLens: 100% passive read-only Wakfu-styled modular combat & session companion."""

from __future__ import annotations

import ctypes
import faulthandler
import html
import os
import re
import sys
import time
import traceback
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from PyQt5.QtCore import (
    QBuffer,
    QDate,
    QIODevice,
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    QUrl,
    QVariantAnimation,
)
from PyQt5.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QGuiApplication,
    QIcon,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
    QRegion,
    QTransform,
)
from PyQt5.QtWidgets import (
    QAbstractButton,
    QAction,
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from art import (
    BREED_ROLES,
    DOFUS_CATALOG,
    WakfuDialog,
    breed_name,
    default_shortcut_path,
    dofus_accent,
    dofus_label,
    format_item_rarity,
    game_icon_data_uri,
    item_display_name,
    load_bellaphone_border_qpixmap,
    load_breed_background,
    load_breed_icon,
    load_character_art,
    load_class_info,
    load_dofus_qpixmap,
    load_full_character_art,
    load_game_qpixmap,
    load_item_qpixmap,
    load_item_rarity,
    load_lang_flag_qpixmap,
    load_monster_qpixmap,
    load_spell_qpixmap,
    load_state_qpixmap,
    load_texture_qpixmap,
    monster_display_name,
    pil_to_qpixmap,
    resolve_launch_target,
    save_dofus_ico,
    spell_description,
    spell_display_name,
    state_description,
    state_display_name,
    update_windows_shortcut_icon,
)
from narrator import (
    VALID_VOICE_FX,
    NarrationBeat,
    NarratorEngine,
    build_rich_subtitle_html,
    ensure_voice_folders,
    generate_voice_script_markdown,
    play_voice_wav,
)
from audio import (
    ensure_defaults,
    play_alert_chime,
    play_state_expire_chime,
    play_vip_loot_chime,
    save_config,
)
from i18n import (
    LANG_LABELS,
    LANGS,
    get_language,
    has_key,
    set_language as set_i18n_language,
    tr,
    tr_chars_count,
    tr_dofus,
    tr_element,
    tr_role,
)
from parser import (
    ActiveState,
    ChatAlert,
    FightStats,
    GlobalSessionSummary,
    LogTailer,
    PartyMemberStats,
    SessionStats,
    SpellStats,
    TurnStats,
    WakfuState,
    default_log_path,
    export_session_csv,
    export_session_json,
    load_persisted_history,
    save_persisted_history,
)

ELEM_COLORS: dict[str, str] = {
    "Fuego": "#d96b43",
    "Agua": "#35a7d8",
    "Tierra": "#7ab839",
    "Aire": "#a864c9",
    "Luz": "#f2dc7e",
    "Stasis": "#c864b8",
    "Neutral": "#b0bcc2",
    "Otro": "#9aa5ad",
}

ELEM_ICON_NAMES: dict[str, str] = {
    "Fuego": "elem_fuego",
    "Agua": "elem_agua",
    "Tierra": "elem_tierra",
    "Aire": "elem_aire",
    "Luz": "elem_luz",
    "Stasis": "elem_stasis",
    "Neutral": "elem_neutral",
}

CUSTOM_METRICS: list[tuple[str, str]] = [
    ("art", "Arte del personaje"),
    ("turn_stats", "Turno actual: daño y hechizos"),
    ("timers", "Cronómetro: combate y mazmorra"),
    ("states", "Estados: activos propios y enemigos"),
    ("combat_dmg", "Combate: Daño y DPS"),
    ("combat_def", "Combate: Daño recibido, curas y armadura"),
    ("combat_crit", "Combate: Críticos, anticipación y mejor golpe"),
    ("combat_kills_turns", "Combate: Bajas, duración y turnos"),
    ("combat_elements", "Combate: Daño por elementos"),
    ("combat_spells", "Combate: Tabla de hechizos usados"),
    ("autopsy", "Autopsia: daño recibido por hechizo"),
    ("xp", "Sesión/Combate: XP y XP/hora"),
    ("next_lvl", "Progreso: XP para próximo nivel"),
    ("kamas", "Economía: Kamas (combate y sesión)"),
    ("economy", "Economía: kamas/h, reciclaje y logros"),
    ("rewards_drops", "Botín: Retos, misiones y drops"),
]

DETACH_TREE: list[tuple[str, str | None, Any]] = [
    (
        "Personaje y Arte",
        "book",
        [
            ("art", "Panel completo (Arte + clase + XP)"),
            ("art_portrait", "Solo retrato / arte"),
            ("art_xp", "Solo barra de progreso XP"),
        ],
    ),
    (
        "Cronómetro",
        "hourglass",
        [
            ("timer", "Completo (Combate + Mazmorra)"),
            ("timer_combat", "Solo reloj de combate"),
            ("timer_dungeon", "Solo cronómetro de mazmorra"),
        ],
    ),
    (
        "Combate en vivo",
        "sword",
        [
            ("combat", "Panel completo de combate"),
            ("combat_kpi", "Cabecera y KPIs (Daño / DPS / Mejor golpe)"),
            ("turn", "Turno actual (con navegación < >)"),
            ("combat_stats", "Resumen defensivo (Recibido / Curas / Armadura)"),
            ("combat_elements", "Daño por elementos"),
            ("combat_spells", "Tabla de hechizos usados"),
            ("combat_rewards", "Recompensas del combate"),
            ("combat_autopsy", "Autopsia de daño recibido"),
        ],
    ),
    (
        "Estados",
        "spell",
        [
            ("states", "Panel completo (Propios + Enemigos)"),
            ("states_player", "Solo mis estados"),
            ("states_enemies", "Solo estados en enemigos"),
        ],
    ),
    (
        "Sesión",
        "timeline",
        [
            ("session", "Panel completo de sesión"),
            ("session_kpi", "KPIs de sesión (Daño / XP / Balance)"),
            ("session_combat", "Resumen de combate acumulado"),
            ("session_economy", "Economía y progreso (Kamas/h, Logros, Drops)"),
            ("session_spells", "Hechizos y elementos de sesión"),
        ],
    ),
    ("global_session", "compass", "Sesión global (cuenta)"),
    ("loot", "collect", "Botín / Drops"),
    ("party", "battle", "Grupo / Aliados"),
    ("splits", "trophy", "Récords / Splits"),
    ("history", "book", "Historial de combates"),
    ("alerts", "bell", "Alertas de chat"),
    ("narrator", "sword", "Narrador en vivo (subtítulo + voz)"),
]

_CAT_I18N_KEYS: dict[str, str] = {
    "Personaje y Arte": "cat_art",
    "Cronómetro": "cat_timer",
    "Combate en vivo": "cat_combat",
    "Estados": "cat_states",
    "Sesión": "cat_session",
}

_MOD_I18N_KEYS: dict[str, str] = {
    k: f"mod_{k}"
    for k in (
        "art",
        "art_portrait",
        "art_xp",
        "timer",
        "timer_combat",
        "timer_dungeon",
        "combat",
        "combat_kpi",
        "turn",
        "combat_stats",
        "combat_elements",
        "combat_spells",
        "combat_rewards",
        "combat_autopsy",
        "states",
        "states_player",
        "states_enemies",
        "session",
        "session_kpi",
        "session_combat",
        "session_economy",
        "session_spells",
        "global_session",
        "loot",
        "party",
        "splits",
        "history",
        "alerts",
        "narrator",
    )
}


def localized_module_title(kind: str, fallback: str = "") -> str:
    mkey = _MOD_I18N_KEYS.get(kind)
    return tr(mkey) if mkey else fallback


def _bind_i18n(
    widget: QWidget,
    key: str = "",
    prefix: str = "",
    upper: bool = False,
    tip_key: str | None = None,
) -> QWidget:
    if key:
        widget.setProperty("_i18n_key", key)
        widget.setProperty("_i18n_prefix", prefix)
        widget.setProperty("_i18n_upper", upper)
    if tip_key:
        widget.setProperty("_i18n_tip_key", tip_key)
    return widget


def _retranslate_tree(root: QWidget) -> None:
    for child in root.findChildren(QWidget):
        k = child.property("_i18n_key")
        if k:
            val = tr(str(k))
            if child.property("_i18n_upper"):
                val = val.upper()
            prefix = str(child.property("_i18n_prefix") or "")
            txt = f"{prefix}{val}"
            if isinstance(child, (QLabel, QAbstractButton)):
                child.setText(txt)
            elif hasattr(child, "setPlaceholderText"):
                child.setPlaceholderText(txt)
        tk = child.property("_i18n_tip_key")
        if tk:
            child.setToolTip(tr(str(tk)))


_REC_MONSTER_SUFFIX_RE = re.compile(r"^(.*?)(?:\s+(x\d+|\+\d+))?$")


def localized_enemy_summary(fight: FightStats, lang: str | None = None) -> str:
    """Return fight enemy summary localized to the active app language."""
    names = fight.initial_enemy_names or sorted(fight.enemies)
    if not names:
        return tr("scope_fight")
    code = lang or get_language()
    counts = Counter(names)
    items = [
        (monster_display_name(nm, breed_id=fight.enemy_breeds.get(nm), lang=code), cnt)
        for nm, cnt in counts.items()
    ]
    if len(items) == 1:
        name, cnt = items[0]
        return f"{name} x{cnt}" if cnt > 1 else name
    if len(items) == 2:
        return ", ".join(f"{n} x{c}" if c > 1 else n for n, c in items)
    first_n, first_c = items[0]
    head = f"{first_n} x{first_c}" if first_c > 1 else first_n
    extra = sum(c for _, c in items[1:])
    return f"{head} +{extra}"


def localized_source_label(
    src: str,
    enemy_breeds: dict[str, int] | None = None,
    lang: str | None = None,
) -> str:
    """Localize 'Monster · Spell' incoming-damage source labels for display."""
    raw = (src or "").strip()
    if not raw:
        return raw
    code = lang or get_language()
    if " · " in raw:
        left, right = raw.split(" · ", 1)
        left_s, right_s = left.strip(), right.strip()
        bid = enemy_breeds.get(left_s) if enemy_breeds else None
        return f"{monster_display_name(left_s, breed_id=bid, lang=code)} · {spell_display_name(right_s, lang=code)}"
    bid = enemy_breeds.get(raw) if enemy_breeds else None
    return monster_display_name(raw, breed_id=bid, lang=code)


def localized_record_label(
    label: str,
    kind: str = "fight",
    primary_enemy: str = "",
    breed_id: int | None = None,
    lang: str | None = None,
) -> str:
    """Localize saved fight-record enemy summaries without touching custom dungeon run names."""
    raw = (label or "").strip()
    if not raw:
        return tr("scope_fight") if kind == "fight" else raw
    if kind != "fight":
        return raw
    if raw == "Combate":
        return tr("scope_fight")
    code = lang or get_language()
    p_low = (primary_enemy or "").strip().lower()
    parts: list[str] = []
    for piece in raw.split(", "):
        m = _REC_MONSTER_SUFFIX_RE.match(piece.strip())
        if not m:
            parts.append(piece)
            continue
        base = m.group(1).strip()
        suf = m.group(2) or ""
        bid = breed_id if (breed_id is not None and base.lower() == p_low) else None
        disp = monster_display_name(base, breed_id=bid, lang=code)
        parts.append(f"{disp} {suf}".strip())
    return ", ".join(parts)

_SCROLLBAR_QSS = (
    "QScrollArea { background: transparent; border: none; }"
    "QScrollArea > QWidget > QWidget { background: transparent; }"
    "QScrollBar:vertical { background: #14171c; width: 6px; margin: 0; border-radius: 3px; }"
    "QScrollBar::handle:vertical { background: #5a5242; min-height: 20px; border-radius: 3px; }"
    "QScrollBar::handle:vertical:hover { background: #8c7e62; }"
    "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
    "QScrollBar:horizontal { background: #14171c; height: 6px; margin: 0; border-radius: 3px; }"
    "QScrollBar::handle:horizontal { background: #5a5242; min-width: 20px; border-radius: 3px; }"
    "QScrollBar::handle:horizontal:hover { background: #8c7e62; }"
    "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }"
)

# Authentic Wakfu Neo-UI surfaces (sampled from gui.jar NP-window-1 / NP-BG-1 / HeaderMediumCopper)
_PANEL_QSS = (
    "QFrame { background: rgba(31, 35, 42, 232); border: 1px solid #353b45; border-radius: 5px; }"
)

_DOCK_CARD_QSS = (
    "QFrame { background: rgba(26, 29, 36, 234); border: 1px solid #383e48; border-radius: 6px; }"
)

_WAKFU_BTN_HERO_TEAL = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #267c8a, stop:0.55 #1d6470, stop:1 #164e58); "
    "color: #f6f3e8; border: 1px solid #3b9aa9; border-top-color: #6bc8d6; border-radius: 4px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; text-align: left; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2d92a2, stop:0.55 #237786, stop:1 #1b5c68); "
    "border-color: #e8d189; color: #ffffff; }"
)

_WAKFU_BTN_HERO_GOLD = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #776a52, stop:0.55 #5a503d, stop:1 #443c2d); "
    "color: #faf2dc; border: 1px solid #a89670; border-top-color: #e8d189; border-radius: 4px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #8d7e62, stop:0.55 #6e614a, stop:1 #524836); "
    "border-color: #f5e2a8; color: #ffffff; }"
)

_WAKFU_BTN_HERO_DANGER = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #632c32, stop:0.55 #492025, stop:1 #331619); "
    "color: #fae0e0; border: 1px solid #964850; border-top-color: #c96c74; border-radius: 4px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #7a373f, stop:0.55 #5c282e, stop:1 #411c20); "
    "border-color: #ef99a0; color: #ffffff; }"
)

_WAKFU_PILL_ON = (
    "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(108, 97, 74, 215), stop:1 rgba(54, 49, 40, 215)); color: #fff6dc; "
    "border: 1px solid #cbb67c; border-left: 3px solid #e8d189; border-radius: 4px; "
    "font-size: 10px; font-weight: bold; text-align: left; padding: 4px 7px; }"
    "QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(126, 113, 86, 235), stop:1 rgba(68, 61, 49, 235)); }"
)

_WAKFU_PILL_OFF = (
    "QPushButton { background: #1c2027; color: #c4c8cf; border: 1px solid #2e343e; "
    "border-left: 2px solid #4d483d; border-radius: 4px; font-size: 10px; "
    "text-align: left; padding: 4px 7px; }"
    "QPushButton:hover { background: #262b34; border-color: #8c7e62; color: #f6efe0; }"
)

_SECTION_TITLE_QSS = (
    "color: #dfd6c1; font-size: 10px; font-weight: bold; "
    "background: transparent; border: none; padding-top: 2px;"
)

_HDR_BTN_QSS = (
    "QPushButton { background: rgba(16, 26, 30, 140); color: #ece7da; "
    "border: 1px solid rgba(224, 214, 186, 85); border-radius: 3px; "
    "font-size: 11px; font-weight: bold; padding: 0px 4px; }"
    "QPushButton:hover { background: rgba(114, 102, 78, 215); border-color: #e8d189; color: #ffffff; }"
)

_HEADER_BAR_QSS = (
    "QFrame { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
    "stop:0 #2594a6, stop:0.55 #1d7484, stop:1 #165966); "
    "border-bottom: 1px solid #3fa7b8; "
    "border-top-left-radius: 5px; border-top-right-radius: 5px; }"
)

_MENU_QSS = (
    "QMenu { background: #1d2128; color: #eee8da; border: 1px solid #6b614d; "
    "border-radius: 5px; padding: 4px; font-family: 'Segoe UI'; font-size: 11px; }"
    "QMenu::item { padding: 5px 22px 5px 10px; border-radius: 3px; }"
    "QMenu::item:selected { background: #4a4334; color: #fff7df; }"
    "QMenu::separator { height: 1px; background: #303640; margin: 4px 6px; }"
)

_WAKFU_DIALOG_QSS = """
    QDialog { background: #1a1d24; color: #eee8da; font-family: 'Segoe UI'; font-size: 12px; }
    QLabel { color: #d5cfc0; }
    QLineEdit, QComboBox, QSpinBox { background: #12151a; color: #f2ead9; border: 1px solid #564f40; border-radius: 4px; padding: 4px 6px; }
    QComboBox QAbstractItemView { background: #1c2027; color: #f2ead9; selection-background-color: #4d4536; }
    QCheckBox { color: #e2dccd; spacing: 6px; padding: 2px; }
    QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #6c614c; border-radius: 3px; background: #12151a; }
    QCheckBox::indicator:checked { background: #228797; border-color: #e8d189; }
    QPushButton { background: #36332c; color: #f0e8d4; border: 1px solid #6e634c; border-radius: 4px; padding: 5px 9px; }
    QPushButton:hover { background: #4b4539; border-color: #e8d189; }
    QPushButton#saveBtn { background: #228797; color: #ffffff; font-weight: bold; border: 1px solid #5bc0d0; }
    QPushButton#saveBtn:hover { background: #2b9eb0; }
"""


def fmt_int(value: int | float) -> str:
    """Format integer with dot thousands separators."""
    return f"{int(round(value)):,}".replace(",", ".")


def fmt_compact(value: int | float) -> str:
    """Format large numbers compactly (e.g. 1,2M or 4,5k)."""
    num = float(value)
    abs_num = abs(num)
    if abs_num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M".replace(".", ",")
    if abs_num >= 1_000:
        return f"{num / 1_000:.1f}k".replace(".", ",")
    return fmt_int(num)


def fmt_duration(seconds: float) -> str:
    """Format duration as Xs or MmSs."""
    sec = max(0, int(round(seconds)))
    if sec < 60:
        return f"{sec}s"
    mins, rem = divmod(sec, 60)
    return f"{mins}m{rem:02d}s"


def fmt_stopwatch(seconds: float, include_hours: bool = False) -> str:
    """Format duration as MM:SS or HH:MM:SS."""
    sec = max(0, int(seconds))
    mins, s = divmod(sec, 60)
    hrs, m = divmod(mins, 60)
    if include_hours or hrs > 0:
        return f"{hrs:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _make_monster_portrait_label(
    breed_id: int | None,
    name: str,
    width: int = 38,
    height: int = 22,
    ko: bool = False,
) -> QLabel:
    lbl = QLabel()
    lbl.setFixedSize(width, height)
    lbl.setAlignment(Qt.AlignCenter)
    border_col = "#963b42" if ko else "#346e78"
    bg_col = "rgba(38, 16, 18, 200)" if ko else "rgba(12, 24, 30, 210)"
    lbl.setStyleSheet(
        f"background: {bg_col}; border: 1px solid {border_col}; border-radius: 3px;"
    )
    pm = load_monster_qpixmap(
        breed_id=breed_id, name=name, width=width - 2, height=height - 2
    )
    if pm is None or pm.isNull():
        pm = load_game_qpixmap("skull", min(width, height) - 6, "#d97a70")
    if pm is not None and not pm.isNull():
        if ko:
            dim = QPixmap(pm.size())
            dim.fill(Qt.transparent)
            p = QPainter(dim)
            p.setOpacity(0.45)
            p.drawPixmap(0, 0, pm)
            p.end()
            pm = dim
        lbl.setPixmap(pm)
    return lbl


def _make_item_icon_label(item_name: str, size: int = 24) -> QLabel:
    lbl = QLabel()
    lbl.setFixedSize(size + 4, size + 4)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        "background: rgba(13, 22, 28, 210); border: 1px solid #486e75; border-radius: 4px;"
    )
    pm = load_item_qpixmap(item_name, size=size) or load_game_qpixmap("collect", size - 8, "#9be0b0")
    if pm is not None and not pm.isNull():
        lbl.setPixmap(pm)
    return lbl


def _render_autopsy_html(fight: FightStats | None) -> str:
    if fight is None or fight.damage_taken <= 0:
        return f'<span style="color:#76868f;">{html.escape(tr("no_dmg_taken"))}</span>'
    lines: list[str] = []
    ordered = sorted(
        fight.incoming_by_source.items(),
        key=lambda kv: kv[1].damage,
        reverse=True,
    )[:4]
    for src, sp in ordered:
        dom = sp.dominant_element()
        dmg_html = _format_damage_html(fmt_int(sp.damage), dom)
        lines.append(
            f'<span style="color:#e5d8d5;">{html.escape(src)}</span> '
            f'<span style="color:#8fa0a8;">({sp.hits}x)</span>: {dmg_html}'
        )
    if fight.last_hits_taken:
        tail = " · ".join(
            _format_damage_html(f"-{fmt_int(amt)}", ek, show_light_badge=False)
            for amt, _src, ek, _clk in fight.last_hits_taken[-3:]
        )
        prefix = tr("ko_hits") if fight.player_ko else tr("last_hits")
        lines.append(f'<span style="color:#9eb0b8;">{html.escape(prefix)}</span>{tail}')
    return "<br/>".join(lines)


def _format_stat_mods_line(mods: dict[str, int]) -> str:
    order = ("dmg_pct", "crit_pct", "res_elem", "heal_res", "mastery", "dodge", "lock", "range")
    chips: list[str] = []
    for k in order:
        val = int(mods.get(k, 0))
        if val == 0:
            continue
        sign = "+" if val > 0 else ""
        col = "#7ab839" if val > 0 else "#e06c6e"
        lbl = tr(f"stat_mod_{k}")
        chips.append(f'<b style="color:{col};">{sign}{val}</b> <span style="color:#cfd6df;">{html.escape(lbl)}</span>')
    return " · ".join(chips)


def _render_control_mods_html(fight: FightStats | None) -> str:
    """Format PA/PM/PW control totals and peak stat modifiers for FightDetailView."""
    if fight is None:
        return ""
    lines: list[str] = []
    rem = [
        f'<b style="color:{c};">-{v} {k}</b>'
        for v, k, c in (
            (fight.ap_removed, "PA", "#5cc8f0"),
            (fight.mp_removed, "PM", "#88c959"),
            (fight.wp_removed, "PW", "#b884e6"),
        )
        if v > 0
    ]
    if rem:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_removed_lbl"))}:</span> '
            + " · ".join(rem)
        )
    gain = [
        f'<b style="color:{c};">+{v} {k}</b>'
        for v, k, c in (
            (fight.ap_gained, "PA", "#5cc8f0"),
            (fight.mp_gained, "PM", "#88c959"),
            (fight.wp_gained, "PW", "#b884e6"),
        )
        if v > 0
    ]
    if gain:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_gained_lbl"))}:</span> '
            + " · ".join(gain)
        )
    lost = [
        f'<b style="color:#e06c6e;">-{v} {k}</b>'
        for v, k in ((fight.ap_lost, "PA"), (fight.mp_lost, "PM"), (fight.wp_lost, "PW"))
        if v > 0
    ]
    if lost:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_lost_lbl"))}:</span> '
            + " · ".join(lost)
        )
    pj_mods = _format_stat_mods_line(fight.stat_mods_player)
    if pj_mods:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_mods_pj"))}:</span> {pj_mods}'
        )
    en_mods = _format_stat_mods_line(fight.stat_mods_enemies)
    if en_mods:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_mods_enem"))}:</span> {en_mods}'
        )
    return "<br/>".join(lines)


def render_fight_card_png(
    fight: FightStats,
    player_name: str,
    player_breed: int | None,
    player_sex: int,
    custom_img: str,
    base_dir: Path,
    dofus_key: str = "emeraude",
) -> QPixmap:
    """Render an authentic 780x470 Wakfu Neo-UI summary card QPixmap ready to save for Discord."""
    W, H = 780, 470
    pm = QPixmap(W, H)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    accent = dofus_accent(dofus_key)
    acc_c = QColor(accent)

    # Outer obsidian chamfered card
    outer = QPainterPath()
    cut = 14.0
    outer.moveTo(cut, 1.0)
    outer.lineTo(W - cut, 1.0)
    outer.lineTo(W - 1.0, cut)
    outer.lineTo(W - 1.0, H - cut)
    outer.lineTo(W - cut, H - 1.0)
    outer.lineTo(cut, H - 1.0)
    outer.lineTo(1.0, H - cut)
    outer.lineTo(1.0, cut)
    outer.closeSubpath()

    p.save()
    p.setClipPath(outer)
    bg = QLinearGradient(0, 0, W, H)
    bg.setColorAt(0.0, QColor(24, 29, 38, 255))
    bg.setColorAt(0.55, QColor(17, 20, 27, 255))
    bg.setColorAt(1.0, QColor(12, 15, 21, 255))
    p.fillPath(outer, bg)

    # Subtle top warm Wakfu header glow
    top_bar = QLinearGradient(0, 0, W, 0)
    top_bar.setColorAt(0.0, QColor(74, 64, 46, 215))
    top_bar.setColorAt(0.5, QColor(52, 46, 35, 195))
    top_bar.setColorAt(1.0, QColor(34, 38, 46, 215))
    p.fillRect(QRectF(0, 0, W, 44), top_bar)
    p.setPen(QPen(QColor(232, 209, 137, 170), 1.0))
    p.drawLine(0, 44, W, 44)

    # --- LEFT HERO PANEL (x=14..220, y=56..390) ---
    hero_rect = QRectF(14, 56, 206, 334)
    p.save()
    hp_path = QPainterPath()
    hp_path.addRoundedRect(hero_rect, 8.0, 8.0)
    p.setClipPath(hp_path)
    p.fillRect(hero_rect, QColor(16, 20, 26, 240))

    bg_img = load_breed_background(player_breed)
    if bg_img is not None:
        bg_pm = pil_to_qpixmap(bg_img)
        if not bg_pm.isNull():
            scaled_bg = bg_pm.scaled(
                int(hero_rect.width()),
                int(hero_rect.height()),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            p.drawPixmap(int(hero_rect.left()), int(hero_rect.top()), scaled_bg)
            p.fillRect(hero_rect, QColor(12, 16, 22, 125))

    hero_img = load_full_character_art(
        player_breed, player_sex, custom_img, base_dir=base_dir
    )
    if hero_img is not None:
        hpm = pil_to_qpixmap(hero_img)
        if not hpm.isNull():
            sh = hpm.scaled(
                int(hero_rect.width() - 12),
                int(hero_rect.height() - 62),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            hx = int(hero_rect.left() + (hero_rect.width() - sh.width()) / 2)
            hy = int(hero_rect.top() + 8)
            p.drawPixmap(hx, hy, sh)

    # Bottom scrim inside hero frame for player name & class
    scrim = QLinearGradient(0, hero_rect.bottom() - 96, 0, hero_rect.bottom())
    scrim.setColorAt(0.0, QColor(12, 15, 20, 0))
    scrim.setColorAt(0.45, QColor(12, 15, 20, 215))
    scrim.setColorAt(1.0, QColor(12, 15, 20, 248))
    p.fillRect(QRectF(hero_rect.left(), hero_rect.bottom() - 96, hero_rect.width(), 96), scrim)

    info = load_class_info(player_breed, lang=get_language())
    cls_name = info["name"] if player_breed is not None else tr("adventurer")
    f_name = QFont("Segoe UI", 13, QFont.Bold)
    p.setFont(f_name)
    p.setPen(QColor("#fbf4e2"))
    p.drawText(
        QRectF(hero_rect.left() + 10, hero_rect.bottom() - 62, hero_rect.width() - 20, 24),
        Qt.AlignLeft | Qt.AlignVCenter,
        player_name or tr("adventurer"),
    )
    f_cls = QFont("Segoe UI", 9)
    p.setFont(f_cls)
    p.setPen(QColor("#d9cca6"))
    p.drawText(
        QRectF(hero_rect.left() + 10, hero_rect.bottom() - 40, hero_rect.width() - 20, 18),
        Qt.AlignLeft | Qt.AlignVCenter,
        cls_name,
    )

    won = not fight.player_ko
    res_col = QColor("#7ab839") if won else QColor("#e06c6e")
    res_txt = tr("victory").upper() if won else tr("defeat").upper()
    badge_r = QRectF(hero_rect.left() + 10, hero_rect.bottom() - 22, 82, 16)
    p.setPen(QPen(res_col, 1.0))
    p.setBrush(QColor(res_col.red(), res_col.green(), res_col.blue(), 48))
    p.drawRoundedRect(badge_r, 3.0, 3.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(res_col)
    p.drawText(badge_r, Qt.AlignCenter, res_txt)
    p.restore()

    p.setPen(QPen(QColor(acc_c.red(), acc_c.green(), acc_c.blue(), 170), 1.4))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(hero_rect, 8.0, 8.0)

    # --- TOP HEADER BAR CONTENT ---
    dpm = load_dofus_qpixmap(dofus_key, 26)
    if dpm is not None and not dpm.isNull():
        p.drawPixmap(16, 9, dpm)
    dur = fight.duration(None if not fight.active else time.monotonic())
    dps = fight.dps(None if not fight.active else time.monotonic())
    p.setFont(QFont("Segoe UI", 12, QFont.Bold))
    p.setPen(QColor("#fbf4e2"))
    loc_enemies = localized_enemy_summary(fight)
    hdr_title = f"#{fight.number} · {loc_enemies}" if fight.number else loc_enemies
    p.drawText(QRectF(50, 6, 510, 32), Qt.AlignLeft | Qt.AlignVCenter, hdr_title)

    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(
        QRectF(565, 6, 198, 32),
        Qt.AlignRight | Qt.AlignVCenter,
        f"⏱ {fmt_duration(dur)}  ·  {fight.turns} {tr('turns_word')}",
    )

    # --- RIGHT STAGE: 3 BIG KPI CARDS (x=234..764, y=56..126) ---
    dom = fight.dominant_element()
    dom_col = ELEM_COLORS.get(dom, "#f0c869")
    kpi_specs = [
        (tr("kpi_dmg_total").upper(), fmt_int(fight.damage_dealt), tr_element(dom) if dom else "", dom_col),
        (tr("kpi_dps").upper(), f"{fmt_int(dps)}/s", f"{fight.hits} hits", "#5cc8f0"),
        (
            tr("kpi_best_hit").upper(),
            fmt_int(fight.best_hit[0]) if fight.best_hit[0] > 0 else "—",
            spell_display_name(fight.best_hit[1])[:20] if fight.best_hit[0] > 0 else "",
            "#f2d144",
        ),
    ]
    kw = 170
    for idx, (klbl, kval, ksub, kcol) in enumerate(kpi_specs):
        kr = QRectF(234 + idx * (kw + 10), 56, kw, 70)
        p.setPen(QPen(QColor(92, 86, 68, 175), 1.0))
        p.setBrush(QColor(24, 29, 37, 236))
        p.drawRoundedRect(kr, 6.0, 6.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(kcol))
        p.drawRect(QRectF(kr.left() + 1, kr.top() + 1, kr.width() - 2, 2.5))

        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#9ea8b4"))
        p.drawText(QRectF(kr.left() + 10, kr.top() + 8, kr.width() - 20, 14), Qt.AlignLeft, klbl)
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.setPen(QColor(kcol))
        p.drawText(QRectF(kr.left() + 10, kr.top() + 23, kr.width() - 20, 26), Qt.AlignLeft, kval)
        if ksub:
            p.setFont(QFont("Segoe UI", 8))
            p.setPen(QColor("#c7ced6"))
            p.drawText(QRectF(kr.left() + 10, kr.top() + 50, kr.width() - 20, 15), Qt.AlignLeft, ksub)

    # --- MIDDLE LEFT: TOP 4 SPELLS (x=234..526, y=138..304) ---
    sp_box = QRectF(234, 138, 292, 166)
    p.setPen(QPen(QColor(64, 72, 84, 190), 1.0))
    p.setBrush(QColor(20, 24, 31, 232))
    p.drawRoundedRect(sp_box, 6.0, 6.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(QRectF(sp_box.left() + 10, sp_box.top() + 7, sp_box.width() - 20, 16), Qt.AlignLeft, tr("sec_spells").upper())

    top_spells = sorted(
        fight.spells.items(), key=lambda kv: (kv[1].damage, kv[1].uses), reverse=True
    )[:4]
    total_d = max(1, fight.damage_dealt)
    for idx, (sname, sp) in enumerate(top_spells):
        ry = sp_box.top() + 28 + idx * 33
        spm = load_spell_qpixmap(sname, size=22)
        if spm is not None and not spm.isNull():
            p.drawPixmap(int(sp_box.left() + 10), int(ry), spm)
        el = sp.dominant_element()
        ecol = QColor(ELEM_COLORS.get(el, "#e8d189"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor("#f4efe2"))
        disp_sn = spell_display_name(sname, lang=get_language())
        if len(disp_sn) > 22:
            disp_sn = disp_sn[:21] + "…"
        p.drawText(QRectF(sp_box.left() + 38, ry - 1, 175, 16), Qt.AlignLeft | Qt.AlignVCenter, disp_sn)
        p.setPen(ecol)
        p.drawText(QRectF(sp_box.right() - 78, ry - 1, 68, 16), Qt.AlignRight | Qt.AlignVCenter, fmt_int(sp.damage))
        frac = min(1.0, sp.damage / total_d)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(40, 46, 56, 220))
        p.drawRoundedRect(QRectF(sp_box.left() + 38, ry + 18, 244, 5), 2.0, 2.0)
        p.setBrush(ecol)
        p.drawRoundedRect(QRectF(sp_box.left() + 38, ry + 18, max(3.0, 244.0 * frac), 5), 2.0, 2.0)

    # --- MIDDLE RIGHT: COMBAT & CONTROL STATS (x=536..764, y=138..304) ---
    st_box = QRectF(536, 138, 228, 166)
    p.setPen(QPen(QColor(64, 72, 84, 190), 1.0))
    p.setBrush(QColor(20, 24, 31, 232))
    p.drawRoundedRect(st_box, 6.0, 6.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(QRectF(st_box.left() + 10, st_box.top() + 7, st_box.width() - 20, 16), Qt.AlignLeft, tr("sec_combat").upper())

    crit_pct = int(round((fight.crits * 100) / fight.casts)) if fight.casts else 0
    stat_rows = [
        (tr("stat_dmg_taken"), fmt_int(fight.damage_taken), "#e06c6e"),
        (tr("stat_heals"), fmt_int(fight.healing), "#7ab839"),
        (tr("stat_armor"), fmt_int(fight.armor), "#4fc2ad"),
        (tr("stat_crits"), f"{fight.crits}/{fight.casts} ({crit_pct}%)", "#f2d144"),
        (tr("stat_kills"), str(fight.kills), "#f4efe2"),
    ]
    rem_txt = " ".join(
        f"-{v}{k}"
        for v, k in ((fight.ap_removed, "PA"), (fight.mp_removed, "PM"), (fight.wp_removed, "PW"))
        if v > 0
    )
    if rem_txt:
        stat_rows.append((tr("ctrl_removed_lbl"), rem_txt, "#5cc8f0"))
    for idx, (slbl, sval, scol) in enumerate(stat_rows[:6]):
        ry = st_box.top() + 28 + idx * 22
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#a9b3be"))
        p.drawText(QRectF(st_box.left() + 10, ry, 122, 18), Qt.AlignLeft | Qt.AlignVCenter, slbl)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(scol))
        p.drawText(QRectF(st_box.right() - 102, ry, 92, 18), Qt.AlignRight | Qt.AlignVCenter, sval)

    # --- BOTTOM STRIP: RARE DROPS / REWARDS (x=234..764, y=314..390) ---
    bot_box = QRectF(234, 314, 530, 76)
    p.setPen(QPen(QColor(64, 72, 84, 190), 1.0))
    p.setBrush(QColor(20, 24, 31, 232))
    p.drawRoundedRect(bot_box, 6.0, 6.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#9be0b0"))
    rew_hdr = f"+{fmt_compact(fight.xp)} XP  ·  {'+' if fight.kamas >= 0 else ''}{fmt_compact(fight.kamas)} K"
    p.drawText(QRectF(bot_box.left() + 10, bot_box.top() + 7, 250, 16), Qt.AlignLeft, tr("sec_rewards").upper())
    p.setPen(QColor("#e8d189"))
    p.drawText(QRectF(bot_box.right() - 250, bot_box.top() + 7, 240, 16), Qt.AlignRight, rew_hdr)

    drop_entries = []
    for dnm, dqty in fight.drops_by_item.items():
        rars = load_item_rarity(dnm)
        rlbl, rcol = format_item_rarity(rars, tr)
        drop_entries.append((-(max(rars) if rars else 1), dnm, dqty, rlbl, rcol))
    drop_entries.sort()

    if drop_entries:
        dx = bot_box.left() + 10
        dy = bot_box.top() + 30
        for _rk, dnm, dqty, rlbl, rcol in drop_entries[:3]:
            ipm = load_item_qpixmap(dnm, size=20)
            if ipm is not None and not ipm.isNull():
                p.drawPixmap(int(dx), int(dy + 4), ipm)
            disp_d = item_display_name(dnm)
            short_d = disp_d if len(disp_d) <= 18 else disp_d[:17] + "…"
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#f4efe2"))
            p.drawText(QRectF(dx + 24, dy, 144, 14), Qt.AlignLeft, f"{dqty}x {short_d}")
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor(rcol))
            p.drawText(QRectF(dx + 24, dy + 14, 144, 14), Qt.AlignLeft, rlbl)
            dx += 172
    else:
        el_parts = [
            f"{tr_element(e)} {int(round(v * 100 / total_d))}%"
            for e, v in sorted(fight.by_element.items(), key=lambda kv: -kv[1])[:4]
            if v > 0
        ]
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#b8c2cc"))
        p.drawText(
            QRectF(bot_box.left() + 10, bot_box.top() + 34, bot_box.width() - 20, 22),
            Qt.AlignLeft | Qt.AlignVCenter,
            "   ·   ".join(el_parts) if el_parts else tr("loot_empty_fight"),
        )

    # --- ENEMIES DEFEATED STRIP (x=234..764, y=398..438) ---
    foes = sorted(fight.enemy_ko_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    foe_box = QRectF(234, 398, 530, 40)
    p.setPen(QPen(QColor(64, 72, 84, 190), 1.0))
    p.setBrush(QColor(20, 24, 31, 232))
    p.drawRoundedRect(foe_box, 6.0, 6.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(
        QRectF(foe_box.left() + 10, foe_box.top() + 6, 96, 14),
        Qt.AlignLeft,
        tr("metric_enemies").upper(),
    )
    if foes:
        pitch = (foe_box.width() - 112) / 5.0
        fx = foe_box.left() + 108
        fy = foe_box.top() + 5
        shown = foes[:5]
        for ename, ecnt in shown:
            fpm = load_monster_qpixmap(name=ename, size=24)
            if fpm is not None and not fpm.isNull():
                p.drawPixmap(int(fx), int(fy + 2), fpm)
            disp_en = monster_display_name(ename, breed_id=fight.enemy_breeds.get(ename))
            short_en = disp_en if len(disp_en) <= 15 else disp_en[:14] + "…"
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#f4efe2"))
            p.drawText(
                QRectF(fx + 28, fy + 1, pitch - 30, 13),
                Qt.AlignLeft | Qt.AlignVCenter,
                short_en,
            )
            p.setFont(QFont("Segoe UI", 8))
            p.setPen(QColor("#e8d189"))
            p.drawText(
                QRectF(fx + 28, fy + 14, pitch - 30, 12),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"×{ecnt}",
            )
            fx += pitch
        if len(foes) > 5:
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#9ea8b4"))
            p.drawText(
                QRectF(fx, fy + 9, foe_box.right() - fx - 6, 14),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"+{len(foes) - 5}",
            )
    else:
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#8ea0a8"))
        p.drawText(
            QRectF(foe_box.left() + 10, foe_box.top() + 12, foe_box.width() - 20, 16),
            Qt.AlignLeft | Qt.AlignVCenter,
            "—",
        )

    # Footer watermark
    p.setFont(QFont("Segoe UI", 8))
    p.setPen(QColor("#7e8792"))
    stamp = fight.recorded_at[:16].replace("T", " ") if fight.recorded_at else fight.start_clock
    p.drawText(
        QRectF(16, H - 24, W - 32, 18),
        Qt.AlignLeft | Qt.AlignVCenter,
        "KrosmoLens · 100% Pasivo · Wakfu",
    )
    p.drawText(QRectF(16, H - 24, W - 32, 18), Qt.AlignRight | Qt.AlignVCenter, stamp)
    p.restore()

    # Double brushed metallic gold frame
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(232, 209, 137, 215), 1.6))
    p.drawPath(outer)
    p.end()
    return pm


def _clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())


class _FitWidthScrollArea(QScrollArea):
    """Scroll area clamping child width to viewport while preserving full comfortable height."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fitting = False

    def setWidget(self, widget: QWidget) -> None:  # type: ignore[override]
        super().setWidget(widget)
        if widget is not None:
            widget.installEventFilter(self)
        self._fit_child()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_child()

    def eventFilter(self, obj, event) -> bool:
        if (
            not self._fitting
            and obj is self.widget()
            and event.type() == QEvent.LayoutRequest
        ):
            self._fit_child()
        return super().eventFilter(obj, event)

    def _fit_child(self) -> None:
        if self._fitting:
            return
        w = self.widget()
        if w is not None and self.viewport() is not None:
            vw = self.viewport().width()
            if vw > 40:
                self._fitting = True
                try:
                    if w.minimumWidth() != vw or w.maximumWidth() != vw:
                        w.setMinimumWidth(vw)
                        w.setMaximumWidth(vw)
                    lay = w.layout()
                    if lay is not None:
                        lay.activate()
                        h = lay.heightForWidth(vw) if lay.hasHeightForWidth() else lay.sizeHint().height()
                        if h > 0 and w.minimumHeight() != h:
                            w.setMinimumHeight(h)
                finally:
                    self._fitting = False


def _animations_enabled() -> bool:
    return os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"


def get_official_legal_urls(lang: str | None = None) -> dict[str, str]:
    """Return official Ankama & Wakfu legal/CGU URLs localized to ES/EN/FR/PT."""
    lc = (lang or get_language() or "es").lower()
    if lc not in ("es", "en", "fr", "pt"):
        lc = "es"
    ankama_cgu = {
        "es": "https://www.ankama.com/es/cgu",
        "en": "https://www.ankama.com/en/tou",
        "fr": "https://www.ankama.com/fr/cgu",
        "pt": "https://www.ankama.com/en/tou",
    }[lc]
    wakfu_legal = {
        "es": "https://www.wakfu.com/es/mentions-legales",
        "en": "https://www.wakfu.com/en/legal",
        "fr": "https://www.wakfu.com/fr/mentions-legales",
        "pt": "https://www.wakfu.com/en/legal",
    }[lc]
    return {
        "wakfu_cgu": f"https://www.wakfu.com/{lc}/cgu",
        "ankama_cgu": ankama_cgu,
        "wakfu_legal": wakfu_legal,
        "ankama_privacy": "https://account.ankama.com/en/privacy-policy",
        "ankama_takedown": (
            "https://github.com/Vlakolven/KrosmoLens/issues/new"
            "?title=%5BAnkama%20Notice%5D%20Content%20%2F%20Compliance%20Request"
            "&labels=ankama-legal"
        ),
        "ankama_takedown_email": (
            "mailto:vladimirkolven@gmail.com"
            "?subject=KrosmoLens%20-%20Ankama%20Content%20%2F%20Compliance%20Request"
        ),
    }


def open_external_url(url: str) -> bool:
    """Open an official external web URL or local file path safely in the OS default handler."""
    if not url:
        return False
    qurl = QUrl.fromLocalFile(url) if os.path.exists(url) else QUrl(url)
    return bool(QDesktopServices.openUrl(qurl))


class _WakfuCopperBar(QFrame):
    """Authentic Wakfu brushed-bronze card header textured with HeaderMediumCopper.tga."""

    def __init__(self, parent: QWidget | None = None, height: int = 28) -> None:
        super().__init__(parent)
        self.setFixedHeight(height)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w, h = float(self.width()), float(self.height())
        path = QPainterPath()
        r = 5.0
        path.moveTo(0.0, h)
        path.lineTo(0.0, r)
        path.quadTo(0.0, 0.0, r, 0.0)
        path.lineTo(w - r, 0.0)
        path.quadTo(w, 0.0, w, r)
        path.lineTo(w, h)
        path.closeSubpath()
        p.setClipPath(path)

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(92, 82, 66, 236))
        grad.setColorAt(0.55, QColor(68, 61, 49, 240))
        grad.setColorAt(1.0, QColor(48, 43, 35, 244))
        p.fillPath(path, grad)

        tex = load_texture_qpixmap("header_copper" if self.width() > 360 else "header_copper_sm")
        if tex is not None and not tex.isNull():
            p.setOpacity(0.68)
            p.drawPixmap(
                0,
                0,
                tex.scaled(
                    max(1, self.width()),
                    max(1, self.height()),
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation,
                ),
            )
            p.setOpacity(1.0)

        p.setPen(QPen(QColor(232, 209, 137, 130), 1.0))
        p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)


class _WakfuAnimatedTabBar(QFrame):
    """Horizontal Wakfu Neo-UI tab bar with smooth gliding champagne-gold indicator."""

    def __init__(
        self,
        on_changed: Callable[[int], None],
        compact: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_changed = on_changed
        self._compact = compact
        self._current_idx = 0
        self._buttons: list[QPushButton] = []
        self._keys: list[str] = []
        self._i18n_keys: list[str] = []
        self._ind_x: float = 0.0
        self._ind_w: float = 0.0
        self._ind_ready: bool = False

        self.setObjectName("wakfuTabBar")
        self.setStyleSheet(
            "QFrame#wakfuTabBar { background: rgba(20, 23, 29, 235); "
            "border: 1px solid #353b45; border-radius: 5px; }"
        )
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(3, 3, 3, 4)
        self._lay.setSpacing(2 if compact else 3)

        self._anim_x = QVariantAnimation(self)
        self._anim_x.setDuration(175)
        self._anim_x.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_x.valueChanged.connect(self._on_anim_x)

        self._anim_w = QVariantAnimation(self)
        self._anim_w.setDuration(175)
        self._anim_w.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_w.valueChanged.connect(self._on_anim_w)

    def _on_anim_x(self, val: Any) -> None:
        self._ind_x = float(val)
        self.update()

    def _on_anim_w(self, val: Any) -> None:
        self._ind_w = float(val)
        self.update()

    def add_tab(
        self,
        tab_key: str,
        icon_name: str | None,
        label_key_or_text: str,
    ) -> QPushButton:
        idx = len(self._buttons)
        is_k = has_key(label_key_or_text)
        txt = tr(label_key_or_text) if is_k else label_key_or_text
        btn = QPushButton(txt)
        tip_k = f"tip_{label_key_or_text}" if is_k and has_key(f"tip_{label_key_or_text}") else None
        if is_k or tip_k:
            _bind_i18n(btn, label_key_or_text if is_k else "", tip_key=tip_k)
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(24 if self._compact else 27)
        if icon_name:
            pm = load_game_qpixmap(icon_name, 12 if self._compact else 13, "#dfd5bc")
            if pm is not None and not pm.isNull():
                btn.setIcon(QIcon(pm))
                btn.setIconSize(pm.size())
        btn.clicked.connect(lambda _c=False, i=idx: self.set_current(i, animate=True))
        self._buttons.append(btn)
        self._keys.append(tab_key)
        self._i18n_keys.append(label_key_or_text if is_k else "")
        self._lay.addWidget(btn)
        self._apply_btn_styles()
        return btn

    def add_right_widget(self, widget: QWidget) -> None:
        self._lay.addWidget(widget)

    def add_stretch(self) -> None:
        self._lay.addStretch(1)

    def current_index(self) -> int:
        return self._current_idx

    def current_key(self) -> str:
        if 0 <= self._current_idx < len(self._keys):
            return self._keys[self._current_idx]
        return ""

    def index_of_key(self, tab_key: str) -> int:
        try:
            return self._keys.index(tab_key)
        except ValueError:
            return -1

    def button(self, index: int) -> QPushButton:
        return self._buttons[index]

    def set_tab_visible(self, index: int, visible: bool) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setVisible(visible)
            QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def set_tab_text(self, index: int, text: str) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setText(text)
            QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def _apply_btn_styles(self) -> None:
        fs = "9px" if self._compact else "10px"
        pad = "2px 4px" if self._compact else "3px 10px"
        for i, btn in enumerate(self._buttons):
            active = i == self._current_idx
            if btn.isChecked() != active:
                btn.setChecked(active)
            btn.setStyleSheet(
                f"QPushButton {{ background: rgba(108, 96, 72, 130); color: #fbf4e2; "
                f"border: 1px solid rgba(232, 209, 137, 135); border-radius: 4px; "
                f"font-size: {fs}; font-weight: bold; padding: {pad}; }}"
                if active
                else f"QPushButton {{ background: transparent; color: #a7acb4; "
                f"border: 1px solid transparent; border-radius: 4px; "
                f"font-size: {fs}; font-weight: bold; padding: {pad}; }}"
                "QPushButton:hover { background: rgba(66, 62, 53, 140); color: #f0e8d4; }"
            )

    def _snap_indicator(self, animate: bool) -> None:
        if not (0 <= self._current_idx < len(self._buttons)):
            return
        btn = self._buttons[self._current_idx]
        if not btn.isVisible() or btn.width() <= 0:
            return
        tx = float(btn.x() + 4)
        tw = float(max(12, btn.width() - 8))
        if (not self._ind_ready) or (not animate) or (not _animations_enabled()) or (not self.isVisible()):
            self._anim_x.stop()
            self._anim_w.stop()
            self._ind_x = tx
            self._ind_w = tw
            self._ind_ready = True
            self.update()
            return
        self._anim_x.stop()
        self._anim_x.setStartValue(self._ind_x)
        self._anim_x.setEndValue(tx)
        self._anim_x.start()
        self._anim_w.stop()
        self._anim_w.setStartValue(self._ind_w)
        self._anim_w.setEndValue(tw)
        self._anim_w.start()

    def set_current(self, index: int, animate: bool = True, emit: bool = True) -> None:
        if not (0 <= index < len(self._buttons)):
            return
        self._current_idx = index
        self._apply_btn_styles()
        self._snap_indicator(animate=animate)
        if emit:
            self._on_changed(index)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._snap_indicator(animate=False)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._ind_w <= 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        y = float(self.height()) - 2.5
        bar_grad = QLinearGradient(self._ind_x, y, self._ind_x + self._ind_w, y)
        bar_grad.setColorAt(0.0, QColor(232, 209, 137, 140))
        bar_grad.setColorAt(0.5, QColor(248, 228, 162, 255))
        bar_grad.setColorAt(1.0, QColor(232, 209, 137, 140))
        p.setPen(Qt.NoPen)
        p.setBrush(bar_grad)
        p.drawRoundedRect(QRectF(self._ind_x, y - 0.5, self._ind_w, 2.4), 1.2, 1.2)


class _WakfuAnimatedStack(QStackedWidget):
    """QStackedWidget with crisp 140ms OutCubic opacity reveal (bypassed offscreen)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fade_anim: QVariantAnimation | None = None
        self._fade_widget: QWidget | None = None
        self._fade_eff: QGraphicsOpacityEffect | None = None

    def switch_to(self, index: int, animate: bool = True) -> None:
        if not (0 <= index < self.count()):
            return
        prev = self.currentIndex()
        self._cleanup_fade()
        self.setCurrentIndex(index)
        if prev == index or (not animate) or (not _animations_enabled()) or (not self.isVisible()):
            return
        w = self.currentWidget()
        if w is None:
            return
        eff = QGraphicsOpacityEffect(w)
        eff.setOpacity(0.18)
        w.setGraphicsEffect(eff)
        anim = QVariantAnimation(self)
        anim.setDuration(140)
        anim.setStartValue(0.18)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda v: eff.setOpacity(float(v)) if self._fade_eff is eff else None)
        anim.finished.connect(self._cleanup_fade)
        self._fade_widget = w
        self._fade_eff = eff
        self._fade_anim = anim
        anim.start()

    def _cleanup_fade(self) -> None:
        if self._fade_anim is not None:
            self._fade_anim.stop()
            self._fade_anim = None
        if self._fade_widget is not None:
            self._fade_widget.setGraphicsEffect(None)
            self._fade_widget = None
        self._fade_eff = None


def _make_section_header(
    title: str,
    icon_name: str | None = None,
    icon_tint: str | None = "#e8d189",
) -> QWidget:
    row_w = QWidget()
    row_w.setStyleSheet("background: transparent; border: none;")
    row = QHBoxLayout(row_w)
    row.setContentsMargins(2, 3, 2, 2)
    row.setSpacing(6)

    line_l = QFrame()
    line_l.setFrameShape(QFrame.HLine)
    line_l.setFixedHeight(1)
    line_l.setStyleSheet(
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        "stop:0 rgba(124, 111, 90, 22), stop:1 rgba(212, 188, 128, 145)); border: none;"
    )
    row.addWidget(line_l, 1)

    if icon_name:
        pm = load_game_qpixmap(icon_name, 12, tint=icon_tint)
        if pm is not None and not pm.isNull():
            ico = QLabel()
            ico.setPixmap(pm)
            ico.setFixedSize(12, 12)
            ico.setStyleSheet("background: transparent; border: none;")
            row.addWidget(ico)

    is_key = has_key(title)
    disp = tr(title) if is_key else title
    lbl = QLabel(disp.upper())
    if is_key:
        _bind_i18n(lbl, title, upper=True)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        "color: #e6dac0; font-size: 9px; font-weight: bold; "
        "letter-spacing: 0.7px; background: transparent; border: none;"
    )
    row.addWidget(lbl)

    line_r = QFrame()
    line_r.setFrameShape(QFrame.HLine)
    line_r.setFixedHeight(1)
    line_r.setStyleSheet(
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        "stop:0 rgba(212, 188, 128, 145), stop:1 rgba(124, 111, 90, 22)); border: none;"
    )
    row.addWidget(line_r, 1)

    return row_w


def _mini_pill(label: str, value: str, color: str = "#f2ead9") -> str:
    lbl_esc = html.escape(label)
    val_esc = html.escape(value)
    return f'<span style="color:#8fa0a8;">{lbl_esc}</span> <b style="color:{color};">{val_esc}</b>'


def _parse_element_key(elem_key: str) -> tuple[str, str | None]:
    if elem_key.startswith("Luz (") and elem_key.endswith(")"):
        return "Luz", elem_key[5:-1]
    return elem_key, None


def _element_color(elem_key: str) -> str:
    base, _ = _parse_element_key(elem_key)
    return ELEM_COLORS.get(base, "#f2ead9")


def _apply_game_icon(
    btn: QPushButton,
    icon_name: str,
    fallback: str,
    size: int = 12,
    tint: str | None = "#e8f2f4",
) -> None:
    pm = load_game_qpixmap(icon_name, size=size, tint=tint)
    if pm is not None and not pm.isNull():
        btn.setIcon(QIcon(pm))
        btn.setIconSize(pm.size())
        btn.setText("")
    else:
        btn.setIcon(QIcon())
        btn.setText(fallback)


def _inline_icon_html(
    icon_name: str,
    alt: str = "",
    size: int = 12,
    tint: str | None = None,
) -> str:
    uri = game_icon_data_uri(icon_name, size=size, tint=tint)
    if uri:
        alt_attr = f' alt="{html.escape(alt)}"' if alt else ""
        return f'<img src="{uri}" width="{size}" height="{size}"{alt_attr}/>'
    return html.escape(alt)


def _element_badge_html(elem_key: str, compact: bool = False) -> str:
    if not elem_key:
        return ""
    base, sub = _parse_element_key(elem_key)
    ico_name = ELEM_ICON_NAMES.get(base)
    ico = f"{_inline_icon_html(ico_name, size=12)} " if ico_name else ""
    base_disp = tr_element(base)
    if base == "Luz" and sub:
        sub_col = ELEM_COLORS.get(sub, "#e5c86b")
        sub_ico_name = ELEM_ICON_NAMES.get(sub)
        sub_ico = _inline_icon_html(sub_ico_name, size=11) if sub_ico_name else ""
        sub_disp = tr_element(sub)
        if compact:
            return (
                f'{ico}<span style="color:#f2dc7e;">✦{html.escape(base_disp)}</span>'
                f'{sub_ico}<b style="color:{sub_col};">({html.escape(sub_disp)})</b>'
            )
        return (
            f'{ico}<b style="color:#f2dc7e;">✦ {html.escape(base_disp)}</b> '
            f'{sub_ico}<b style="color:{sub_col};">({html.escape(sub_disp)})</b>'
        )
    if base == "Luz":
        return f'{ico}<b style="color:#f2dc7e;">✦ {html.escape(base_disp)}</b>'
    return f'{ico}<b style="color:{_element_color(elem_key)};">{html.escape(tr_element(elem_key))}</b>'


def _format_damage_html(
    amount_txt: str, elem_key: str, show_light_badge: bool = True
) -> str:
    base, sub = _parse_element_key(elem_key)
    col = _element_color(elem_key) if elem_key else "#f2ead9"
    base_disp = tr_element(base)
    if base == "Luz" and sub and show_light_badge:
        sub_col = ELEM_COLORS.get(sub, "#e5c86b")
        luz_ico = _inline_icon_html("elem_luz", size=11)
        sub_ico_name = ELEM_ICON_NAMES.get(sub)
        sub_ico = _inline_icon_html(sub_ico_name, size=11) if sub_ico_name else ""
        luz_pfx = f"{luz_ico} " if luz_ico else ""
        return (
            f'<b style="color:#f2dc7e;">{html.escape(amount_txt)}</b> '
            f'{luz_pfx}<span style="color:#f2dc7e;font-size:9px;">✦{html.escape(base_disp)}</span>'
            f'{sub_ico}<b style="color:{sub_col};font-size:9px;">({html.escape(tr_element(sub))})</b>'
        )
    if base == "Luz" and show_light_badge:
        luz_ico = _inline_icon_html("elem_luz", size=11)
        luz_pfx = f"{luz_ico} " if luz_ico else ""
        return (
            f'<b style="color:#f2dc7e;">{html.escape(amount_txt)}</b> '
            f'{luz_pfx}<span style="color:#f2dc7e;font-size:9px;">✦{html.escape(base_disp)}</span>'
        )
    return f'<b style="color:{col};">{html.escape(amount_txt)}</b>'


def _make_kpi_tile(
    title: str,
    accent_color: str,
    icon_name: str | None = None,
    icon_tint: str | None = None,
) -> tuple[QFrame, QLabel, QLabel]:
    tile = QFrame()
    tile.setProperty("hud_role", "kpi")
    tile.setProperty("kpi_accent", accent_color)
    tile.setStyleSheet(
        f"QFrame {{ background: rgba(29, 33, 40, 236); "
        f"border-top: 2px solid {accent_color}; "
        "border-left: 1px solid #353b45; border-right: 1px solid #353b45; "
        "border-bottom: 1px solid #353b45; border-radius: 4px; }"
    )
    vbox = QVBoxLayout(tile)
    vbox.setContentsMargins(6, 4, 6, 4)
    vbox.setSpacing(1)

    hdr_row = QHBoxLayout()
    hdr_row.setContentsMargins(0, 0, 0, 0)
    hdr_row.setSpacing(3)
    hdr_row.addStretch()
    if icon_name:
        pm = load_game_qpixmap(icon_name, 11, tint=icon_tint)
        if pm is not None and not pm.isNull():
            ico_lbl = QLabel()
            ico_lbl.setPixmap(pm)
            ico_lbl.setFixedSize(11, 11)
            ico_lbl.setStyleSheet("background: transparent; border: none;")
            hdr_row.addWidget(ico_lbl)
    is_key = has_key(title)
    top_lbl = QLabel((tr(title) if is_key else title).upper())
    if is_key:
        _bind_i18n(top_lbl, title, upper=True)
    top_lbl.setAlignment(Qt.AlignCenter)
    top_lbl.setStyleSheet(
        "color: #8fa0a8; font-size: 8px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    hdr_row.addWidget(top_lbl)
    hdr_row.addStretch()

    val_lbl = QLabel("—")
    val_lbl.setAlignment(Qt.AlignCenter)
    val_lbl.setTextFormat(Qt.RichText)
    val_lbl.setStyleSheet(
        "color: #f2ead9; font-size: 13px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    sub_lbl = QLabel("")
    sub_lbl.setAlignment(Qt.AlignCenter)
    sub_lbl.setTextFormat(Qt.RichText)
    sub_lbl.setStyleSheet(
        "color: #9eb0b8; font-size: 9px; background: transparent; border: none;"
    )
    vbox.addLayout(hdr_row)
    vbox.addWidget(val_lbl)
    vbox.addWidget(sub_lbl)
    return tile, val_lbl, sub_lbl


def _make_stat_pair(
    grid: QGridLayout,
    row: int,
    col_pair: int,
    label_text: str,
    val_color: str = "#f2ead9",
    span_value: bool = False,
    font_px: int = 10,
    icon_name: str | None = None,
    icon_tint: str | None = None,
) -> QLabel:
    base_col = col_pair * 2
    pm = load_game_qpixmap(icon_name, 12, tint=icon_tint) if icon_name else None
    is_key = has_key(label_text)
    disp_label = tr(label_text) if is_key else label_text
    if pm is not None and not pm.isNull():
        key_w = QWidget()
        key_w.setStyleSheet("background: transparent; border: none;")
        kh = QHBoxLayout(key_w)
        kh.setContentsMargins(0, 0, 0, 0)
        kh.setSpacing(4)
        ico_lbl = QLabel()
        ico_lbl.setPixmap(pm)
        ico_lbl.setFixedSize(12, 12)
        ico_lbl.setStyleSheet("background: transparent; border: none;")
        lbl_txt = QLabel(disp_label)
        if is_key:
            _bind_i18n(lbl_txt, label_text)
        lbl_txt.setMinimumWidth(0)
        lbl_txt.setStyleSheet(
            "color: #8fa0a8; font-size: 10px; background: transparent; border: none;"
        )
        kh.addWidget(ico_lbl)
        kh.addWidget(lbl_txt, 1)
        grid.addWidget(key_w, row, base_col)
    else:
        key_lbl = QLabel(disp_label)
        if is_key:
            _bind_i18n(key_lbl, label_text)
        key_lbl.setMinimumWidth(0)
        key_lbl.setStyleSheet(
            "color: #8fa0a8; font-size: 10px; background: transparent; border: none;"
        )
        grid.addWidget(key_lbl, row, base_col)

    val_lbl = QLabel("—")
    val_lbl.setMinimumWidth(0)
    val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    val_lbl.setStyleSheet(
        f"color: {val_color}; font-size: {font_px}px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    grid.addWidget(val_lbl, row, base_col + 1, 1, 3 if span_value else 1)
    return val_lbl


def _render_elements_html(by_element: dict[str, int], total_damage: int) -> str:
    entries = [
        (elem, dmg)
        for elem, dmg in sorted(by_element.items(), key=lambda kv: kv[1], reverse=True)
        if dmg > 0
    ]
    if not entries:
        return f'<span style="color:#76868f;">{html.escape(tr("no_elements"))}</span>'
    parts: list[str] = []
    for elem, dmg in entries:
        col = _element_color(elem)
        pct = int(round((dmg * 100) / total_damage)) if total_damage > 0 else 0
        parts.append(
            f'{_element_badge_html(elem)} '
            f'<span style="color:{col};">{fmt_compact(dmg)}</span> '
            f'<span style="color:#8fa0a8;">({pct}%)</span>'
        )
    return '<span style="color:#586770;"> · </span>'.join(parts)


class _SpellTipPopup(QWidget):
    """Borderless rich hover card for spell rows: icon, official description and measured stats."""

    _instance: "_SpellTipPopup | None" = None
    _filter: "_SpellTipFilter | None" = None

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setObjectName("spellTipPopup")
        self.setStyleSheet(
            "QWidget#spellTipPopup { background: rgba(15, 19, 26, 250); "
            "border: 1px solid #6b5f45; border-radius: 8px; }"
        )
        self._body = QLabel()
        self._body.setWordWrap(True)
        self._body.setTextFormat(Qt.RichText)
        self._body.setStyleSheet(
            "QLabel { background: transparent; border: none; color: #e8e2d2; font-size: 10px; }"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 9)
        lay.setSpacing(5)
        lay.addWidget(self._body)
        self.hide()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 8.0, 8.0)
        p.fillPath(path, QColor(15, 19, 26, 250))
        p.setPen(QPen(QColor("#6b5f45"), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        super().paintEvent(event)

    @classmethod
    def shared(cls) -> "_SpellTipPopup":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def show_for(self, anchor: QWidget, payload: dict[str, Any]) -> None:
        name = str(payload.get("name", ""))
        desc = str(payload.get("desc", ""))
        stats_html = str(payload.get("stats_html", ""))
        elem_col = str(payload.get("elem_col", "#e8d189"))
        icon_pm = load_spell_qpixmap(name, 40)
        icon_uri = ""
        if icon_pm is not None and not icon_pm.isNull():
            import base64

            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            icon_pm.toImage().save(buf, "PNG")
            buf.close()
            icon_uri = "data:image/png;base64," + base64.b64encode(bytes(buf.data())).decode()
        icon_html = (
            f'<img src="{icon_uri}" width="40" height="40"/><br/>' if icon_uri else ""
        )
        desc_html = (
            f'<div style="color:#aab6bd; font-size:9.5px; margin-top:2px;">{html.escape(desc)}</div>'
            if desc
            else ""
        )
        self._body.setText(
            f'<div style="text-align:center;">{icon_html}'
            f'<b style="color:#f2dc7e; font-size:11px;">{html.escape(name)}</b></div>'
            f'{desc_html}'
            f'<div style="color:{elem_col}; font-size:9px; margin-top:3px;">{stats_html}</div>'
        )
        self.adjustSize()
        self.setFixedWidth(300)
        self.adjustSize()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        screen = QApplication.screenAt(anchor.mapToGlobal(anchor.rect().center()))
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            if pos.x() + self.width() > geo.right():
                pos.setX(max(geo.left(), anchor.mapToGlobal(QPoint(0, 0)).x() - self.width() + anchor.width()))
            if pos.y() + self.height() > geo.bottom():
                pos.setY(anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 6)
            pos.setX(max(geo.left() + 4, min(pos.x(), geo.right() - self.width() - 4)))
            pos.setY(max(geo.top() + 4, min(pos.y(), geo.bottom() - self.height() - 4)))
        self.move(pos)
        if not self.isVisible():
            self.show()
        self.raise_()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)


class _SpellTipRow(QWidget):
    """Spell table row that shows the shared artistic tooltip card on hover."""

    def __init__(self, payload: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tip_payload = payload
        self.setCursor(Qt.WhatsThisCursor)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        _SpellTipPopup.shared().show_for(self, self._tip_payload)

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        _SpellTipPopup.shared().hide()


def _seal_spell_row(row_w: QWidget) -> None:
    """Make row children mouse-transparent so hover enter/leave reach the row."""
    for ch in row_w.findChildren(QWidget):
        ch.setAttribute(Qt.WA_TransparentForMouseEvents, True)


def _create_spell_table_widget(
    scroll_min_height: int = 86,
) -> tuple[QWidget, QVBoxLayout]:
    container = QFrame()
    container.setStyleSheet(_PANEL_QSS)
    container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    outer = QVBoxLayout(container)
    outer.setContentsMargins(6, 5, 6, 5)
    outer.setSpacing(3)

    hdr = QHBoxLayout()
    hdr.setContentsMargins(2, 0, 6, 2)
    hdr.setSpacing(4)
    hdr_css = (
        "color: #7c8e96; font-size: 9px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    for text, width, align in (
        ("col_spell", 0, Qt.AlignLeft),
        ("col_uses", 32, Qt.AlignRight),
        ("col_crit", 28, Qt.AlignRight),
        ("col_dmg", 54, Qt.AlignRight),
        ("%", 32, Qt.AlignRight),
    ):
        is_key = has_key(text)
        lbl = QLabel(tr(text) if is_key else text)
        if is_key:
            _bind_i18n(lbl, text)
        lbl.setStyleSheet(hdr_css)
        lbl.setAlignment(align | Qt.AlignVCenter)
        if width:
            lbl.setFixedWidth(width)
            hdr.addWidget(lbl)
        else:
            hdr.addWidget(lbl, 1)
    outer.addLayout(hdr)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setMinimumHeight(scroll_min_height)
    scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    scroll.setStyleSheet(_SCROLLBAR_QSS)

    inner = QWidget()
    rows_layout = QVBoxLayout(inner)
    rows_layout.setContentsMargins(0, 0, 2, 0)
    rows_layout.setSpacing(4)
    rows_layout.addStretch()
    scroll.setWidget(inner)
    outer.addWidget(scroll, 1)
    return container, rows_layout


def _populate_spell_table(
    rows_layout: QVBoxLayout,
    spells: dict[str, SpellStats],
    total_damage: int,
    breed_id: int | None = None,
) -> None:
    _clear_layout(rows_layout)
    if not spells:
        empty = QLabel(tr("no_dmg_spells"))
        empty.setStyleSheet(
            "color: #76868f; font-size: 10px; background: transparent; border: none;"
        )
        empty.setAlignment(Qt.AlignCenter)
        rows_layout.addWidget(empty)
        rows_layout.addStretch()
        return

    ordered = sorted(
        spells.items(),
        key=lambda kv: (kv[1].damage, kv[1].uses, kv[1].hits),
        reverse=True,
    )
    max_dmg = max((sp.damage for _, sp in ordered), default=0)

    for name, sp in ordered:
        dom = sp.dominant_element()
        base_elem, sub_elem = _parse_element_key(dom)
        dmg_col = _element_color(dom) if (sp.damage > 0 and dom) else "#f2ead9"

        disp_name = spell_display_name(name, lang=get_language())
        sp_desc = spell_description(
            disp_name, lang=get_language(), breed_id=breed_id
        )
        stat_bits = [
            f"{tr('col_uses')}: {sp.uses}",
            f"{tr('col_crit')}: {sp.crits}",
            f"{tr('kpi_best_hit')}: {fmt_int(sp.max_hit)}",
            f"{tr('col_dmg')}: {fmt_int(sp.damage)}",
        ]
        if sp.by_element:
            stat_bits.append(
                " · ".join(
                    f"{tr_element(ek)} {fmt_int(ev)}"
                    for ek, ev in sorted(
                        sp.by_element.items(), key=lambda kv: kv[1], reverse=True
                    )
                    if ev > 0
                )
            )
        row_w = _SpellTipRow(
            {
                "name": disp_name,
                "desc": sp_desc,
                "stats_html": html.escape("  ·  ".join(stat_bits)),
                "elem_col": dmg_col,
            }
        )
        row_w.setMinimumHeight(28)
        row_w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row_w.setStyleSheet("background: transparent; border: none;")
        avg_dmg = sp.avg_damage()
        elem_tip = (
            " · ".join(
                f"{tr_element(ek)} {fmt_int(ev)}"
                for ek, ev in sorted(
                    sp.by_element.items(), key=lambda kv: kv[1], reverse=True
                )
                if ev > 0
            )
            if sp.by_element
            else tr("no_dmg_lbl")
        )
        vbox = QVBoxLayout(row_w)
        vbox.setContentsMargins(2, 1, 2, 1)
        vbox.setSpacing(2)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(4)

        sp_pm = load_spell_qpixmap(disp_name, 16)
        if sp_pm is not None:
            icon_lbl = QLabel()
            icon_lbl.setFixedSize(16, 16)
            icon_lbl.setPixmap(sp_pm)
            icon_lbl.setStyleSheet("background: transparent; border: none;")
            top.addWidget(icon_lbl)

        name_html = f'<span style="color:#eae4d5;">{html.escape(disp_name)}</span>'
        if base_elem == "Luz" and sub_elem:
            sub_col = ELEM_COLORS.get(sub_elem, "#e5c86b")
            name_html += (
                f' <span style="color:#f2dc7e;font-size:9px;">✦Luz</span>'
                f'<b style="color:{sub_col};font-size:9px;">({html.escape(sub_elem)})</b>'
            )
        elif base_elem == "Luz":
            name_html += ' <span style="color:#f2dc7e;font-size:9px;">✦Luz</span>'

        name_lbl = QLabel(name_html)
        name_lbl.setTextFormat(Qt.RichText)
        name_lbl.setMinimumHeight(16)
        name_lbl.setStyleSheet(
            "color: #eae4d5; font-size: 10px; background: transparent; border: none;"
        )
        top.addWidget(name_lbl, 1)

        uses_txt = str(sp.uses) if sp.uses > 0 else "—"
        crit_txt = str(sp.crits) if sp.uses > 0 else "—"
        dmg_txt = fmt_int(sp.damage) if sp.damage > 0 else "—"
        pct_val = (
            int(round((sp.damage * 100) / total_damage))
            if (total_damage > 0 and sp.damage > 0)
            else 0
        )
        pct_txt = f"{pct_val}%" if sp.damage > 0 else "—"

        for txt, width, color in (
            (uses_txt, 32, "#b5c2c9"),
            (crit_txt, 28, "#d8b35a" if sp.crits > 0 else "#6e7d85"),
            (dmg_txt, 54, dmg_col if sp.damage > 0 else "#6e7d85"),
            (pct_txt, 32, "#35a7d8" if sp.damage > 0 else "#6e7d85"),
        ):
            val = QLabel(txt)
            val.setFixedWidth(width)
            val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            val.setStyleSheet(
                f"color: {color}; font-size: 10px; font-weight: {'bold' if width == 54 and sp.damage > 0 else 'normal'}; "
                "background: transparent; border: none;"
            )
            top.addWidget(val)

        vbox.addLayout(top)

        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setFixedHeight(3)
        bar.setRange(0, max(1, max_dmg))
        bar.setValue(sp.damage if max_dmg > 0 else 0)
        if base_elem == "Luz" and sub_elem:
            sub_col = ELEM_COLORS.get(sub_elem, "#e5c86b")
            chunk_bg = (
                f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f2dc7e, stop:1 {sub_col})"
            )
        elif sp.damage > 0 and dom:
            chunk_bg = dmg_col
        else:
            chunk_bg = "#2ca8b8"
        bar.setStyleSheet(
            "QProgressBar { background: #1e262c; border: none; border-radius: 1px; }"
            f"QProgressBar::chunk {{ background: {chunk_bg}; border-radius: 1px; }}"
        )
        vbox.addWidget(bar)
        _seal_spell_row(row_w)
        rows_layout.addWidget(row_w)

    rows_layout.addStretch()


def _choose_custom_image_path(
    parent: QWidget,
    base_dir: Path,
    title: str = "Seleccionar imagen",
) -> str | None:
    """Open file picker and return path normalized relative to base_dir when inside it."""
    path, _ = QFileDialog.getOpenFileName(
        parent,
        title,
        str(base_dir),
        "Imágenes (*.png *.jpg *.jpeg *.webp *.tga);;Todos (*.*)",
    )
    if not path:
        return None
    p = Path(path)
    try:
        return str(p.resolve().relative_to(base_dir.resolve())).replace("\\", "/")
    except ValueError:
        return str(p)


def _get_player_art_prefs(
    cfg: dict[str, Any],
    player_name: str | None,
    fallback_sex: int = 0,
) -> tuple[str, int, str]:
    """Return (player_key, effective_sex, custom_image_path)."""
    key = player_name or "default"
    art_map = cfg.get("character_art", {})
    entry = art_map.get(key) if isinstance(art_map, dict) else {}
    if not isinstance(entry, dict):
        entry = {}
    eff_sex = int(entry["sex"]) if "sex" in entry else int(fallback_sex)
    return key, eff_sex, str(entry.get("custom_image", ""))


def _save_player_art_pref(
    cfg: dict[str, Any],
    cfg_path: Path,
    player_key: str,
    **updates: Any,
) -> None:
    """Persist per-character sex or custom artwork override in config.json."""
    art_map = cfg.setdefault("character_art", {})
    entry = dict(art_map.get(player_key, {}))
    entry.update(updates)
    art_map[player_key] = entry
    save_config(cfg_path, cfg)


def snap_widget_position(
    moving_size: tuple[int, int],
    proposed_pos: QPoint,
    sibling_rects: list[QRect],
    screen_rect: QRect | None = None,
    threshold: int = 12,
    gap: int = 6,
) -> QPoint:
    """Magnetically snap proposed top-left position to sibling widgets and screen edges."""
    w = max(1, int(moving_size[0]))
    h = max(1, int(moving_size[1]))
    px, py = proposed_pos.x(), proposed_pos.y()

    cand_x: list[int] = []
    cand_y: list[int] = []
    if screen_rect is not None and screen_rect.isValid():
        cand_x.extend((screen_rect.x() + 8, screen_rect.x() + screen_rect.width() - w - 8))
        cand_y.extend((screen_rect.y() + 8, screen_rect.y() + screen_rect.height() - h - 8))

    for sb in sibling_rects:
        if not sb.isValid():
            continue
        sx, sy, sw, sh = sb.x(), sb.y(), sb.width(), sb.height()
        cand_x.extend((sx + sw + gap, sx - w - gap, sx, sx + sw - w))
        cand_y.extend((sy + sh + gap, sy - h - gap, sy, sy + sh - h))

    best_x = min(cand_x, key=lambda cx: abs(cx - px)) if cand_x else px
    best_y = min(cand_y, key=lambda cy: abs(cy - py)) if cand_y else py
    out_x = best_x if abs(best_x - px) <= threshold else px
    out_y = best_y if abs(best_y - py) <= threshold else py
    return QPoint(out_x, out_y)


class _WakfuHeaderBar(QFrame):
    """Ornate Wakfu header banner textured with HeaderSmall/Medium and gold filigree."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._transparent_mode = False
        self._hovered = False

    def set_transparent_mode(self, enabled: bool) -> None:
        self._transparent_mode = bool(enabled)
        self.update()

    def set_hovered(self, hovered: bool) -> None:
        self._hovered = bool(hovered)
        self.update()

    def paintEvent(self, event) -> None:
        if self._transparent_mode and not self._hovered:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w = float(self.width())
        h = float(self.height())
        path = QPainterPath()
        r = 5.5
        path.moveTo(0.0, h)
        path.lineTo(0.0, r)
        path.quadTo(0.0, 0.0, r, 0.0)
        path.lineTo(w - r, 0.0)
        path.quadTo(w, 0.0, w, r)
        path.lineTo(w, h)
        path.closeSubpath()
        p.setClipPath(path)

        if self._transparent_mode:
            glass = QLinearGradient(0, 0, 0, h)
            glass.setColorAt(0.0, QColor(14, 34, 42, 185))
            glass.setColorAt(1.0, QColor(9, 18, 24, 165))
            p.fillPath(path, glass)
            p.setPen(QPen(QColor(238, 206, 124, 155), 1.0))
            p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)
            return

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(36, 132, 144, 248))
        grad.setColorAt(0.52, QColor(20, 88, 97, 248))
        grad.setColorAt(1.0, QColor(13, 58, 66, 250))
        p.fillPath(path, grad)

        tex = load_texture_qpixmap("header_medium" if self.width() > 420 else "header_small")
        if tex is not None and not tex.isNull():
            p.setOpacity(0.76)
            scaled = tex.scaled(
                max(1, self.width()),
                max(1, self.height()),
                Qt.IgnoreAspectRatio,
                Qt.SmoothTransformation,
            )
            p.drawPixmap(0, 0, scaled)
            p.setOpacity(1.0)

        # Top specular sheen
        p.setPen(QPen(QColor(206, 248, 252, 65), 1.0))
        p.drawLine(6, 1, max(6, self.width() - 7), 1)

        # Bottom golden-teal ornamental hairline with center pip
        gold_line = QLinearGradient(0, h - 1, w, h - 1)
        gold_line.setColorAt(0.0, QColor(58, 162, 174, 95))
        gold_line.setColorAt(0.5, QColor(244, 212, 132, 220))
        gold_line.setColorAt(1.0, QColor(58, 162, 174, 95))
        p.setPen(QPen(gold_line, 1.4))
        p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)


class _WakfuShellFrame(QFrame):
    """Dark Wakfu slate shell with beveled teal-gold filigree, or soft feathered scrim when borderless."""

    def __init__(self, parent: QWidget | None = None, opacity: float = 0.92) -> None:
        super().__init__(parent)
        self._opacity = opacity
        self._transparent_mode = False
        self._scrim_top_offset = 0

    def set_transparent_mode(self, enabled: bool) -> None:
        self._transparent_mode = bool(enabled)
        self.update()

    def set_scrim_top_offset(self, offset_px: int) -> None:
        val = max(0, int(offset_px))
        if val != self._scrim_top_offset:
            self._scrim_top_offset = val
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        if self._transparent_mode:
            # Feathered smoked gradient mist hugging only visible widgets (zero hard boxes)
            rect = QRectF(self.rect()).adjusted(0.0, float(self._scrim_top_offset), 0.0, 0.0)
            if rect.width() <= 12 or rect.height() <= 12:
                return
            p.setPen(Qt.NoPen)
            for inset, alpha, rad in (
                (0.0, 8, 16.0),
                (2.5, 16, 14.0),
                (5.0, 24, 12.0),
                (7.5, 32, 10.0),
                (10.0, 42, 8.0),
            ):
                r_in = rect.adjusted(inset, inset, -inset, -inset)
                if r_in.width() > 8 and r_in.height() > 8:
                    mist = QLinearGradient(0, r_in.top(), 0, r_in.bottom())
                    mist.setColorAt(0.0, QColor(8, 12, 17, max(4, alpha - 6)))
                    mist.setColorAt(0.18, QColor(8, 12, 17, alpha))
                    mist.setColorAt(0.85, QColor(8, 12, 17, alpha))
                    mist.setColorAt(1.0, QColor(8, 12, 17, max(4, alpha - 8)))
                    p.setBrush(mist)
                    p.drawRoundedRect(r_in, rad, rad)
            return

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 6.0, 6.0)
        p.setClipPath(clip)

        alpha = int(round(max(0.25, min(1.0, self._opacity)) * 246))
        bg = QLinearGradient(0, 0, 0, rect.height())
        bg.setColorAt(0.0, QColor(28, 32, 39, alpha))
        bg.setColorAt(0.55, QColor(23, 26, 33, alpha))
        bg.setColorAt(1.0, QColor(18, 21, 27, min(255, alpha + 8)))
        p.fillPath(clip, bg)

        # Authentic Wakfu Neo-UI hand-textured obsidian slate surface (NP-window-1.tga)
        win_tex = load_texture_qpixmap("np_window" if self.width() > 360 else "np_window_small")
        if win_tex is not None and not win_tex.isNull():
            p.setOpacity(min(0.45, self._opacity * 0.48))
            p.drawPixmap(
                0,
                0,
                win_tex.scaled(
                    max(1, self.width()),
                    max(1, self.height()),
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation,
                ),
            )
            p.setOpacity(1.0)

        if self.height() > 140:
            engraving = load_texture_qpixmap("endturn_engraving")
            if engraving is not None and not engraving.isNull():
                p.setOpacity(0.05)
                p.drawPixmap(
                    max(0, self.width() - engraving.width() - 6),
                    max(0, self.height() - engraving.height() - 6),
                    engraving,
                )
                p.setOpacity(1.0)

        p.setClipping(False)
        # Matte stone outer border + delicate warm bronze-gold inner bevel (authentic Wakfu Neo-UI)
        p.setPen(QPen(QColor("#3d434e"), 1.0))
        p.drawRoundedRect(rect, 6.0, 6.0)
        p.setPen(QPen(QColor(218, 194, 132, 46), 1.0))
        p.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 5.0, 5.0)

        # Subtle warm-gold Wakfu corner brackets
        p.setPen(QPen(QColor(224, 198, 128, 145), 1.2))
        x1, y1, x2, y2 = int(rect.left()) + 3, int(rect.top()) + 3, int(rect.right()) - 3, int(rect.bottom()) - 3
        pin = 6
        for cx, cy, dx, dy in (
            (x1, y1, pin, pin),
            (x2, y1, -pin, pin),
            (x1, y2, pin, -pin),
            (x2, y2, -pin, -pin),
        ):
            p.drawLine(cx, cy, cx + dx, cy)
            p.drawLine(cx, cy, cx, cy + dy)
        p.setBrush(QColor(238, 206, 126, 145))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(self.width() // 2, y2 + 1), 2, 2)


class WakfuWindow(QWidget):
    """Base frameless translucent Wakfu window with drag, snap, 8-way resize, collapse, and lock."""

    _EDGE_MARGIN = 7
    _HEADER_HEIGHT = 30

    def __init__(
        self,
        title: str = "KrosmoLens",
        min_size: tuple[int, int] = (220, 96),
        opacity: float = 0.92,
        on_geometry_changed: Callable[[dict[str, int]], None] | None = None,
        on_user_close: Callable[[], None] | None = None,
        compact_header: bool = False,
        snap_provider: Callable[[], list[QRect]] | None = None,
        allow_collapse: bool = True,
        allow_click_through: bool = True,
        clamp_to_screen: bool = False,
    ) -> None:
        super().__init__()
        self._opacity = opacity
        self._on_geometry_changed = on_geometry_changed
        self._on_user_close = on_user_close
        self._snap_provider = snap_provider
        self._allow_collapse = allow_collapse
        self._allow_click_through = allow_click_through
        self._clamp_to_screen = clamp_to_screen
        self._transparent_mode = False
        self._click_through_when_locked = False
        self._click_through_active = False
        self._hovered = False
        self._closing_app = False
        self._header_h = 26 if compact_header else self._HEADER_HEIGHT

        self._locked = False
        self._collapsed = False
        self._min_w, self._min_h = min_size
        self._expanded_height = max(self._min_h, 240)
        self._drag_offset: QPoint | None = None
        self._resize_origin: QPoint | None = None
        self._resize_start_geo: QRect | None = None
        self._resize_edges: str = ""

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_Hover, True)
        self.setMouseTracking(True)
        self.setMinimumSize(self._min_w, self._min_h)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.card = _WakfuShellFrame(self, opacity=opacity)
        self.card.setObjectName("wakfuCard")
        self.card.setMouseTracking(True)
        self.card.setStyleSheet("#wakfuCard { background: transparent; border: none; font-family: 'Segoe UI'; }")
        root.addWidget(self.card)

        self._card_layout = QVBoxLayout(self.card)
        self._card_layout.setContentsMargins(1, 1, 1, 4 if compact_header else 5)
        self._card_layout.setSpacing(0)

        # Ornate Wakfu Header Bar (wraps inner widget so transparent mode can hide chrome on leave)
        self.header_frame = _WakfuHeaderBar()
        self.header_frame.setFixedHeight(self._header_h)
        self.header_frame.setStyleSheet("background: transparent; border: none;")
        hdr_shell = QHBoxLayout(self.header_frame)
        hdr_shell.setContentsMargins(0, 0, 0, 0)
        hdr_shell.setSpacing(0)
        self._header_inner = QWidget(self.header_frame)
        self._header_inner.setStyleSheet("background: transparent; border: none;")
        self.header_layout = QHBoxLayout(self._header_inner)
        self.header_layout.setContentsMargins(6 if compact_header else 7, 2, 6 if compact_header else 7, 2)
        self.header_layout.setSpacing(3 if compact_header else 4)
        hdr_shell.addWidget(self._header_inner, 1)

        self.header_title_lbl = QLabel(title)
        self.header_title_lbl.setAlignment(Qt.AlignCenter)
        title_px = 10 if compact_header else 11
        self.header_title_lbl.setStyleSheet(
            f"color: #efeae0; font-size: {title_px}px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        self.header_layout.addWidget(self.header_title_lbl, 1)

        btn_sz = 18 if compact_header else 21
        ico_sz = 10 if compact_header else 11
        self.lock_btn = QPushButton("◈")
        self.lock_btn.setToolTip("Fijar / desbloquear posición y tamaño")
        self.lock_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.lock_btn, "unlock", "◈", ico_sz)
        self.lock_btn.clicked.connect(self._toggle_lock)

        self.collapse_btn = QPushButton("−")
        self.collapse_btn.setToolTip("Minimizar / expandir")
        self.collapse_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.collapse_btn, "minus", "−", ico_sz)
        self.collapse_btn.clicked.connect(self._toggle_collapse)

        self.close_btn = QPushButton("×")
        self.close_btn.setToolTip("Cerrar ventana")
        self.close_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.close_btn, "close", "×", ico_sz - 1)
        self.close_btn.clicked.connect(self.close)

        for b in (self.lock_btn, self.collapse_btn, self.close_btn):
            b.setFixedSize(btn_sz, btn_sz)
            self.header_layout.addWidget(b)
        if not self._allow_collapse:
            self.collapse_btn.setVisible(False)

        self._card_layout.addWidget(self.header_frame)

        # Mini-view container (collapsed state)
        self.mini_container = QWidget()
        self.mini_container.setStyleSheet("background: transparent;")
        self.mini_layout = QVBoxLayout(self.mini_container)
        self.mini_layout.setContentsMargins(7, 5, 7, 2)
        self.mini_layout.setSpacing(4)

        self.mini_lbl = QLabel("")
        self.mini_lbl.setWordWrap(True)
        self.mini_lbl.setTextFormat(Qt.RichText)
        self.mini_lbl.setStyleSheet(
            "color: #c7d3d8; font-size: 10px; background: transparent; border: none;"
        )
        self.mini_layout.addWidget(self.mini_lbl)
        self.mini_container.setVisible(False)
        self._card_layout.addWidget(self.mini_container)

        # Main content body
        self.content_widget = QWidget()
        self.content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(8, 6, 8, 2)
        self.content_layout.setSpacing(5)
        self._card_layout.addWidget(self.content_widget, 1)

        # Authentic Wakfu bottom-right resize grip (Resize-Angle.tga)
        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 3, 0)
        grip_row.addStretch()
        self._grip_lbl = QLabel("◢")
        grip_pm = load_texture_qpixmap("resize_angle")
        if grip_pm is not None and not grip_pm.isNull():
            self._grip_lbl.setPixmap(
                grip_pm.scaled(11, 11, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
            self._grip_lbl.setText("")
            self._grip_lbl.setFixedSize(11, 11)
        else:
            self._grip_lbl.setStyleSheet(
                "color: rgba(188, 174, 140, 130); font-size: 9px; "
                "background: transparent; border: none;"
            )
            self._grip_lbl.setFixedHeight(10)
        grip_row.addWidget(self._grip_lbl)
        self._card_layout.addLayout(grip_row)

    def add_header_left(self, widget: QWidget) -> None:
        """Insert a status badge/widget at the left side of the header bar."""
        self.header_layout.insertWidget(0, widget)

    def add_header_button(self, btn: QPushButton) -> None:
        """Insert a tool button before lock/collapse/close in the header bar."""
        idx = self.header_layout.indexOf(self.lock_btn)
        self.header_layout.insertWidget(max(0, idx), btn)

    def _visible_screen_rect(self) -> QRect | None:
        scr = (
            QGuiApplication.screenAt(self.frameGeometry().center())
            or self.screen()
            or QApplication.primaryScreen()
        )
        return scr.availableGeometry() if scr is not None else None

    def clamp_to_visible_screen(
        self,
        screen_rect: QRect | None = None,
        center_if_default: bool = False,
    ) -> None:
        """Keep window size and position strictly inside the visible screen work area."""
        avail = screen_rect if screen_rect is not None else self._visible_screen_rect()
        if avail is None or not avail.isValid():
            return
        lay = self.layout()
        if lay is not None:
            lay.activate()
        msh = self.minimumSizeHint()
        eff_min_w = max(self._min_w, msh.width())
        eff_min_h = max(self._min_h, msh.height())
        max_w = max(eff_min_w, avail.width() - 16)
        max_h = max(eff_min_h, avail.height() - 16)
        w = min(max(eff_min_w, self.width()), max_w)
        h = min(max(eff_min_h, self.height()), max_h)
        if w != self.width() or h != self.height():
            self.resize(w, h)
            if not self._collapsed:
                self._expanded_height = h
        if center_if_default:
            x = avail.left() + max(8, (avail.width() - w) // 2)
            y = avail.top() + max(8, (avail.height() - h) // 2)
        else:
            x = max(avail.left() + 8, min(self.x(), avail.right() - w - 8))
            y = max(avail.top() + 8, min(self.y(), avail.bottom() - h - 8))
        self.move(x, y)

    def apply_saved_geometry(
        self,
        geom: dict[str, Any] | None,
        default_size: tuple[int, int],
        default_pos: tuple[int, int] | None = None,
    ) -> None:
        """Restore saved (x, y, w, h) clamped safely to minimum size (and screen if enabled)."""
        w, h = default_size
        if isinstance(geom, dict):
            w = max(self._min_w, int(geom.get("w", w)))
            h = max(self._min_h, int(geom.get("h", h)))
        self._expanded_height = h
        self.resize(w, h)
        has_pos = isinstance(geom, dict) and "x" in geom and "y" in geom
        if has_pos:
            self.move(int(geom["x"]), int(geom["y"]))
        elif default_pos is not None:
            self.move(default_pos[0], default_pos[1])
        if self._clamp_to_screen:
            self.clamp_to_visible_screen(center_if_default=not (has_pos or default_pos is not None))

    def current_geometry_dict(self) -> dict[str, int]:
        """Return persisted (x, y, w, h) preserving expanded height if collapsed."""
        return {
            "x": self.x(),
            "y": self.y(),
            "w": self.width(),
            "h": self._expanded_height if self._collapsed else self.height(),
        }

    def _emit_geometry(self) -> None:
        if self._on_geometry_changed is not None:
            self._on_geometry_changed(self.current_geometry_dict())

    def _sync_chrome_visibility(self) -> None:
        show_chrome = (not self._transparent_mode) or self._hovered
        self.header_frame.set_hovered(self._hovered)
        self._header_inner.setVisible(show_chrome)
        self._grip_lbl.setVisible(show_chrome and (not self._locked) and (not self._collapsed))
        top_off = (
            max(0, self.header_frame.height() - 6)
            if (self._transparent_mode and not self._hovered and not self._collapsed)
            else 0
        )
        self.card.set_scrim_top_offset(top_off)

    def set_transparent_mode(self, enabled: bool) -> None:
        """Toggle borderless/transparent shell & hover-only header bar."""
        self._transparent_mode = bool(enabled)
        self.card.set_transparent_mode(self._transparent_mode)
        self.header_frame.set_transparent_mode(self._transparent_mode)
        self._sync_chrome_visibility()
        self._apply_transparent_children()

    def _apply_transparent_children(self) -> None:
        for root_w in (self.content_widget, self.mini_container):
            for banner in root_w.findChildren(CharacterBanner):
                banner.set_transparent_mode(self._transparent_mode)
            for frame in root_w.findChildren(QFrame):
                if isinstance(frame, (CharacterBanner, QLabel, QScrollArea, NarratorTickerView)):
                    continue
                if frame.frameShape() in (QFrame.HLine, QFrame.VLine):
                    continue
                if frame.property("_solid_qss") is None:
                    frame.setProperty("_solid_qss", frame.styleSheet())
                if self._transparent_mode:
                    role = frame.property("hud_role")
                    if role == "kpi":
                        acc = QColor(frame.property("kpi_accent") or "#35a7d8")
                        frame.setStyleSheet(
                            f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                            f"stop:0 rgba(8, 13, 18, 152), stop:0.65 rgba(8, 13, 18, 112), stop:1 rgba(8, 13, 18, 52)); "
                            f"border: none; border-top: 2px solid rgba({acc.red()}, {acc.green()}, {acc.blue()}, 155); "
                            f"border-radius: 5px; }}"
                        )
                    elif role == "dock_bar":
                        frame.setStyleSheet(
                            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                            "stop:0 rgba(14, 34, 42, 130), stop:1 rgba(14, 34, 42, 35)); "
                            "border: none; border-bottom: 1px solid rgba(216, 180, 96, 85); }"
                        )
                    elif isinstance(frame, QPlainTextEdit):
                        frame.setStyleSheet(
                            "QPlainTextEdit { background: rgba(8, 12, 17, 130); color: #f2ead9; "
                            "border: 1px solid rgba(90, 165, 178, 75); border-radius: 4px; padding: 6px; "
                            "font-family: 'Segoe UI'; font-size: 11px; }"
                            + _SCROLLBAR_QSS
                        )
                    else:
                        frame.setStyleSheet(
                            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                            "stop:0 rgba(8, 13, 19, 138), stop:0.85 rgba(8, 13, 19, 105), stop:1 rgba(8, 13, 19, 28)); "
                            "border: none; border-radius: 5px; }"
                        )
                else:
                    frame.setStyleSheet(str(frame.property("_solid_qss") or ""))

    def _sync_click_through(self) -> None:
        should_ghost = bool(
            self._allow_click_through and self._locked and self._click_through_when_locked
        )
        if should_ghost != self._click_through_active:
            self._click_through_active = should_ghost
            was_vis = self.isVisible()
            self.setWindowFlag(Qt.WindowTransparentForInput, should_ghost)
            if was_vis:
                self.show()

    def set_click_through_when_locked(self, enabled: bool) -> None:
        """Enable or disable pass-through mouse events whenever this window is locked."""
        self._click_through_when_locked = bool(enabled)
        self._sync_click_through()

    def set_locked(self, locked: bool) -> None:
        """Lock or unlock widget drag/resize and update ghost click-through flag."""
        self._locked = bool(locked)
        if self._locked:
            _apply_game_icon(self.lock_btn, "lock", "◉", 11, tint="#f2dc7e")
            self.unsetCursor()
        else:
            _apply_game_icon(self.lock_btn, "unlock", "◈", 11)
        self._sync_chrome_visibility()
        self._sync_click_through()

    def _toggle_lock(self) -> None:
        self.set_locked(not self._locked)

    def set_mini_banner(self, banner: QWidget) -> None:
        """Insert a compact artwork banner at the top of the collapsed mini-view."""
        self.mini_layout.insertWidget(0, banner)

    def _compute_collapsed_height(self) -> int:
        if self.mini_container.layout() is not None:
            self.mini_container.layout().activate()
        content_h = max(24, self.mini_container.sizeHint().height())
        return self._header_h + content_h + 10

    def _sync_collapsed_height(self) -> None:
        if not self._collapsed:
            return
        compact_h = self._compute_collapsed_height()
        if self.minimumHeight() != compact_h or self.maximumHeight() != compact_h:
            self.setMinimumHeight(compact_h)
            self.setMaximumHeight(compact_h)
            self.resize(self.width(), compact_h)

    def _toggle_collapse(self) -> None:
        if not self._allow_collapse:
            return
        if not self._collapsed:
            self._expanded_height = max(self._min_h, self.height())
            self._collapsed = True
            _apply_game_icon(self.collapse_btn, "plus", "+", 11)
            self.content_widget.setVisible(False)
            self._grip_lbl.setVisible(False)
            self.mini_container.setVisible(True)
            compact_h = self._compute_collapsed_height()
            self.setMinimumHeight(compact_h)
            self.setMaximumHeight(compact_h)
            self.resize(self.width(), compact_h)
        else:
            self._collapsed = False
            _apply_game_icon(self.collapse_btn, "minus", "−", 11)
            self.mini_container.setVisible(False)
            self.content_widget.setVisible(True)
            self._sync_chrome_visibility()
            self.setMinimumHeight(self._min_h)
            self.setMaximumHeight(16777215)
            self.resize(self.width(), max(self._min_h, self._expanded_height))

    def _hit_edges(self, pos: QPoint) -> str:
        if self._locked or self._collapsed:
            return ""
        m = self._EDGE_MARGIN
        edges = ""
        if pos.y() <= m:
            edges += "T"
        elif pos.y() >= self.height() - m:
            edges += "B"
        if pos.x() <= m:
            edges += "L"
        elif pos.x() >= self.width() - m:
            edges += "R"
        return edges

    @staticmethod
    def _cursor_for_edges(edges: str) -> Qt.CursorShape | None:
        if edges in ("TL", "BR"):
            return Qt.SizeFDiagCursor
        if edges in ("TR", "BL"):
            return Qt.SizeBDiagCursor
        if edges in ("L", "R"):
            return Qt.SizeHorCursor
        if edges in ("T", "B"):
            return Qt.SizeVerCursor
        return None

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.HoverEnter:
            self._hovered = True
            self._sync_chrome_visibility()
        elif ev.type() == QEvent.HoverLeave:
            self._hovered = False
            self._sync_chrome_visibility()
        elif ev.type() == QEvent.HoverMove and not self._resize_edges and self._drag_offset is None:
            edges = self._hit_edges(ev.pos())
            shape = self._cursor_for_edges(edges)
            if shape is not None:
                self.setCursor(shape)
            else:
                self.unsetCursor()
        return super().event(ev)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._locked and event.button() == Qt.LeftButton:
            edges = self._hit_edges(event.pos())
            if edges:
                self._resize_edges = edges
                self._resize_origin = event.globalPos()
                self._resize_start_geo = self.geometry()
                event.accept()
                return
            if event.pos().y() <= self._header_h + 2:
                self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._locked and (event.buttons() & Qt.LeftButton):
            if self._resize_edges and self._resize_origin is not None and self._resize_start_geo is not None:
                delta = event.globalPos() - self._resize_origin
                g = QRect(self._resize_start_geo)
                min_w = max(self.minimumWidth(), self.minimumSizeHint().width())
                min_h = max(self.minimumHeight(), self.minimumSizeHint().height())
                if "R" in self._resize_edges:
                    g.setRight(max(g.left() + min_w - 1, g.right() + delta.x()))
                if "B" in self._resize_edges:
                    g.setBottom(max(g.top() + min_h - 1, g.bottom() + delta.y()))
                if "L" in self._resize_edges:
                    new_left = min(g.right() - min_w + 1, g.left() + delta.x())
                    g.setLeft(new_left)
                if "T" in self._resize_edges:
                    new_top = min(g.bottom() - min_h + 1, g.top() + delta.y())
                    g.setTop(new_top)
                if self._clamp_to_screen:
                    avail = self._visible_screen_rect()
                    if avail is not None and avail.isValid():
                        g = g.intersected(avail.adjusted(4, 4, -4, -4))
                        if g.width() < min_w:
                            g.setWidth(min_w)
                        if g.height() < min_h:
                            g.setHeight(min_h)
                self.setGeometry(g)
                self._expanded_height = self.height()
                event.accept()
                return
            if self._drag_offset is not None:
                target = event.globalPos() - self._drag_offset
                scr = self._visible_screen_rect()
                if self._clamp_to_screen and scr is not None and scr.isValid():
                    tx = max(scr.left() + 6, min(target.x(), scr.right() - self.width() - 6))
                    ty = max(scr.top() + 6, min(target.y(), scr.bottom() - self.height() - 6))
                    target = QPoint(tx, ty)
                elif self._snap_provider is not None and not (event.modifiers() & Qt.AltModifier):
                    target = snap_widget_position(
                        (self.width(), self.height()),
                        target,
                        self._snap_provider(),
                        screen_rect=scr,
                    )
                self.move(target)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        changed = self._resize_edges != "" or self._drag_offset is not None
        self._resize_edges = ""
        self._resize_origin = None
        self._resize_start_geo = None
        self._drag_offset = None
        if changed:
            if self._clamp_to_screen:
                self.clamp_to_visible_screen()
            self._emit_geometry()
        super().mouseReleaseEvent(event)

    def closeEvent(self, event) -> None:
        if not self._closing_app and self._on_user_close is not None:
            self._on_user_close()
        super().closeEvent(event)


def _open_character_image_menu(
    parent: QWidget,
    anchor: QWidget,
    cfg: dict[str, Any],
    cfg_path: Path,
    base_dir: Path,
    player_key: str,
    on_updated: Callable[[], None] | None = None,
) -> None:
    """Open popup menu to pick or reset custom artwork for the active character."""
    menu = QMenu(parent)
    menu.setStyleSheet(_MENU_QSS)
    pick_act = menu.addAction("Elegir imagen personalizada...")
    reset_act = menu.addAction("Restaurar arte oficial de Wakfu")
    chosen = menu.exec_(anchor.mapToGlobal(QPoint(0, anchor.height())))
    if chosen == pick_act:
        rel = _choose_custom_image_path(parent, base_dir, "Seleccionar imagen del personaje")
        if rel:
            _save_player_art_pref(cfg, cfg_path, player_key, custom_image=rel)
            if on_updated is not None:
                on_updated()
    elif chosen == reset_act:
        _save_player_art_pref(cfg, cfg_path, player_key, custom_image="")
        if on_updated is not None:
            on_updated()


class CharacterBanner(QFrame):
    """Wakfu Personaje-style hero banner displaying class artwork, icon, and live XP."""

    def __init__(
        self,
        cfg: dict[str, Any],
        cfg_path: Path,
        base_dir: Path,
        on_art_changed: Callable[[], None] | None = None,
        standalone: bool = False,
        compact: bool = False,
        mode: str = "full",
    ) -> None:
        super().__init__()
        self.cfg = cfg
        self.cfg_path = cfg_path
        self.base_dir = base_dir
        self._on_art_changed = on_art_changed
        self._standalone = standalone
        self._compact = compact
        self._mode = mode

        self._art_key: tuple[Any, ...] = ()
        self._art_pm: QPixmap | None = None
        self._icon_breed: int | None = None
        self._icon_pm: QPixmap | None = None
        self._last_player_key: str = "default"
        self._last_breed: int | None = None
        self._last_sex: int = 0
        self._transparent_mode: bool = False

        if mode == "xp_only":
            self.setFixedHeight(44)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        elif compact:
            self.setFixedHeight(66)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        elif standalone:
            self.setMinimumHeight(94)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        else:
            self.setMinimumHeight(80)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet(
            "CharacterBanner { border: 1px solid #2b6870; border-radius: 5px; background: transparent; }"
        )

        outer = QVBoxLayout(self)
        if compact or mode == "xp_only":
            outer.setContentsMargins(8, 4, 8, 4)
            outer.setSpacing(2)
        else:
            outer.setContentsMargins(9, 6, 8, 6)
            outer.setSpacing(3)

        top_row = QHBoxLayout()
        top_row.setSpacing(5)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        self.icon_lbl.setVisible(False)
        top_row.addWidget(self.icon_lbl)

        self.class_lbl = QLabel(tr("adventurer"))
        self.class_lbl.setStyleSheet(
            "color: #9ad0d8; font-size: 10px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        top_row.addWidget(self.class_lbl)

        self.status_badge = QLabel(tr("status_exploration_short"))
        self.status_badge.setStyleSheet(
            "background: rgba(15, 42, 47, 175); color: #e8dfc6; "
            "border: 1px solid #358c96; border-radius: 3px; "
            "padding: 1px 5px; font-size: 9px; font-weight: bold;"
        )
        top_row.addWidget(self.status_badge)
        top_row.addStretch()

        mini_btn_css = (
            "QPushButton { background: rgba(16, 22, 27, 185); color: #dce8ea; "
            "border: 1px solid rgba(90, 155, 165, 120); border-radius: 3px; "
            "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { background: rgba(40, 158, 176, 180); color: #ffffff; }"
        )
        self.sex_btn = QPushButton("♂")
        self.sex_btn.setFixedSize(21, 19)
        _bind_i18n(self.sex_btn, tip_key="sex_tip")
        self.sex_btn.setToolTip(tr("sex_tip"))
        self.sex_btn.setStyleSheet(mini_btn_css)
        _apply_game_icon(self.sex_btn, "male", "♂", 11, "#9ed8e4")
        self.sex_btn.clicked.connect(self._toggle_sex)

        self.img_btn = QPushButton("Img")
        self.img_btn.setFixedSize(24, 19)
        _bind_i18n(self.img_btn, tip_key="custom_img_tip")
        self.img_btn.setToolTip(tr("custom_img_tip"))
        self.img_btn.setStyleSheet(mini_btn_css)
        _apply_game_icon(self.img_btn, "edit", "Img", 11, "#e8dfc6")
        self.img_btn.clicked.connect(self._open_image_menu)

        top_row.addWidget(self.sex_btn)
        top_row.addWidget(self.img_btn)
        if compact:
            self.sex_btn.setVisible(False)
            self.img_btn.setVisible(False)
        outer.addLayout(top_row)

        self.name_lbl = QLabel("Esperando personaje...")
        name_px = 13 if compact else 15
        self.name_lbl.setStyleSheet(
            f"color: #f4efe2; font-size: {name_px}px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        outer.addWidget(self.name_lbl)

        outer.addStretch()

        self.xp_lbl = QLabel("XP +0 · Sig. niv —")
        self.xp_lbl.setStyleSheet(
            "color: #c9d6dc; font-size: 10px; background: transparent; border: none;"
        )
        outer.addWidget(self.xp_lbl)

        self.xp_bar = QProgressBar()
        self.xp_bar.setTextVisible(False)
        self.xp_bar.setFixedHeight(4)
        self.xp_bar.setRange(0, 100)
        self.xp_bar.setValue(0)
        self.xp_bar.setStyleSheet(
            "QProgressBar { background: rgba(15, 22, 26, 200); border: 1px solid #244b52; border-radius: 2px; }"
            "QProgressBar::chunk { background: #2ca8b8; border-radius: 1px; }"
        )
        outer.addWidget(self.xp_bar)

        if self._mode == "art_only":
            self.xp_lbl.setVisible(False)
            self.xp_bar.setVisible(False)
        elif self._mode == "xp_only":
            for w in (
                self.icon_lbl,
                self.class_lbl,
                self.status_badge,
                self.sex_btn,
                self.img_btn,
                self.name_lbl,
            ):
                w.setVisible(False)

    def _apply_art_pref(self, **updates: Any) -> None:
        _save_player_art_pref(self.cfg, self.cfg_path, self._last_player_key, **updates)
        self._art_key = ()
        if self._on_art_changed is not None:
            self._on_art_changed()

    def _toggle_sex(self) -> None:
        _key, cur_sex, _img = _get_player_art_prefs(
            self.cfg, self._last_player_key, self._last_sex
        )
        self._apply_art_pref(sex=0 if cur_sex else 1)

    def _open_image_menu(self) -> None:
        _open_character_image_menu(
            self,
            self.img_btn,
            self.cfg,
            self.cfg_path,
            self.base_dir,
            self._last_player_key,
            on_updated=self._apply_art_pref,
        )

    def update_state(self, state: WakfuState, now_wall: float) -> None:
        """Refresh character name, class artwork, combat badge, and XP progress."""
        self._last_breed = state.player_breed
        self._last_player_key, eff_sex, custom_img = _get_player_art_prefs(
            self.cfg, state.player_name, state.player_sex
        )
        self._last_sex = eff_sex

        if eff_sex:
            _apply_game_icon(self.sex_btn, "female", "♀", 11, "#f2b8d4")
        else:
            _apply_game_icon(self.sex_btn, "male", "♂", 11, "#9ed8e4")
        cls_txt = breed_name(state.player_breed) or tr("adventurer")
        self.class_lbl.setText(cls_txt)
        self.name_lbl.setText(state.player_name or tr("waiting_wakfu"))

        if state.in_fight:
            self.status_badge.setText(tr("status_combat_short"))
            self.status_badge.setStyleSheet(
                "background: rgba(224, 108, 83, 185); color: #fff0ec; "
                "border: 1px solid #f08973; border-radius: 3px; "
                "padding: 1px 5px; font-size: 9px; font-weight: bold;"
            )
        else:
            self.status_badge.setText(tr("status_exploration_short"))
            self.status_badge.setStyleSheet(
                "background: rgba(15, 42, 47, 175); color: #e8dfc6; "
                "border: 1px solid #358c96; border-radius: 3px; "
                "padding: 1px 5px; font-size: 9px; font-weight: bold;"
            )

        ses = state.session
        next_txt = (
            fmt_compact(ses.xp_to_next_level)
            if ses.xp_to_next_level is not None
            else "—"
        )
        fight = state.active_or_last_fight
        if state.in_fight and fight is not None:
            dps_txt = f"DPS {fmt_int(fight.dps(now_wall))}/s"
            self.xp_lbl.setText(f"{dps_txt} · XP ses +{fmt_compact(ses.xp)}")
        else:
            self.xp_lbl.setText(
                f"XP ses +{fmt_compact(ses.xp)} ({fmt_compact(ses.xp_per_hour(now_wall))}/h) · Sig. niv {next_txt}"
            )

        if ses.xp_to_next_level and ses.xp > 0:
            ratio = min(100, int(round((ses.xp * 100) / (ses.xp + ses.xp_to_next_level))))
            self.xp_bar.setValue(max(4, ratio))
        elif ses.xp > 0:
            self.xp_bar.setValue(35)
        else:
            self.xp_bar.setValue(0)

        new_key = (state.player_breed, eff_sex, custom_img)
        if self._mode != "xp_only" and new_key != self._art_key:
            self._art_key = new_key
            img = load_character_art(
                state.player_breed, eff_sex, custom_img, base_dir=self.base_dir
            )
            self._art_pm = pil_to_qpixmap(img) if img is not None else None
            self.update()

        if self._mode != "xp_only" and state.player_breed != self._icon_breed:
            self._icon_breed = state.player_breed
            icon_img = load_breed_icon(state.player_breed, tint="#f6e092")
            if icon_img is not None:
                pm = pil_to_qpixmap(icon_img).scaled(
                    18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self._icon_pm = pm
                self.icon_lbl.setPixmap(pm)
                self.icon_lbl.setVisible(True)
            else:
                self._icon_pm = None
                self.icon_lbl.setVisible(False)

    def set_transparent_mode(self, enabled: bool) -> None:
        self._transparent_mode = bool(enabled)
        if self._transparent_mode:
            self.setStyleSheet("CharacterBanner { border: none; background: transparent; }")
        else:
            self.setStyleSheet(
                "CharacterBanner { border: 1px solid #2b6870; border-radius: 5px; background: transparent; }"
            )
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 5.0, 5.0)
        painter.setClipPath(clip)

        if not self._transparent_mode:
            bg = QLinearGradient(0, 0, rect.width(), rect.height())
            bg.setColorAt(0.0, QColor(16, 22, 27, 235))
            bg.setColorAt(1.0, QColor(20, 61, 68, 235))
            painter.fillPath(clip, bg)
        else:
            scrim_soft = QLinearGradient(0, 0, rect.width(), 0)
            scrim_soft.setColorAt(0.0, QColor(8, 13, 19, 150))
            scrim_soft.setColorAt(0.7, QColor(8, 13, 19, 95))
            scrim_soft.setColorAt(1.0, QColor(8, 13, 19, 24))
            painter.fillPath(clip, scrim_soft)

        if self._mode != "xp_only" and self._art_pm is not None and not self._art_pm.isNull():
            target_h = max(1, int(rect.height()))
            scaled = self._art_pm.scaledToHeight(target_h, Qt.SmoothTransformation)
            draw_x = int(rect.width() - scaled.width())
            if self._transparent_mode:
                painter.setOpacity(0.84)
            painter.drawPixmap(draw_x, 0, scaled)
            painter.setOpacity(1.0)

        if self._mode != "xp_only":
            scrim = QLinearGradient(0, 0, rect.width(), 0)
            if self._transparent_mode:
                scrim.setColorAt(0.0, QColor(8, 13, 19, 158))
                scrim.setColorAt(0.55, QColor(8, 13, 19, 90))
                scrim.setColorAt(1.0, QColor(8, 13, 19, 10))
            else:
                scrim.setColorAt(0.0, QColor(14, 19, 24, 235))
                scrim.setColorAt(0.42, QColor(14, 19, 24, 165))
                scrim.setColorAt(0.78, QColor(14, 19, 24, 45))
                scrim.setColorAt(1.0, QColor(14, 19, 24, 10))
            painter.fillPath(clip, scrim)

        if not self._transparent_mode:
            painter.setClipping(False)
            painter.setPen(QPen(QColor("#2b6870"), 1.0))
            painter.drawRoundedRect(rect, 5.0, 5.0)


class DungeonStopwatch:
    """Independent stopwatch for dungeons/runs with optional combat auto-start and per-room splits."""

    def __init__(self, auto_start: bool = True) -> None:
        self.running: bool = False
        self.accumulated: float = 0.0
        self.started_wall: float | None = None
        self.auto_start: bool = auto_start
        self.manual_started: bool = False
        self.zone_name: str = ""
        self.room_splits: list[dict[str, Any]] = []

    def start(self, now_wall: float | None = None, manual: bool = True) -> None:
        if not self.running:
            self.started_wall = time.monotonic() if now_wall is None else now_wall
            self.running = True
        if manual:
            self.manual_started = True

    def pause(self, now_wall: float | None = None) -> None:
        if self.running:
            now = time.monotonic() if now_wall is None else now_wall
            if self.started_wall is not None:
                self.accumulated += max(0.0, now - self.started_wall)
            self.started_wall = None
            self.running = False

    def toggle(self, now_wall: float | None = None) -> None:
        if self.running:
            self.pause(now_wall)
        else:
            self.start(now_wall, manual=True)

    def reset(self) -> None:
        self.running = False
        self.accumulated = 0.0
        self.started_wall = None
        self.manual_started = False
        self.room_splits.clear()

    def record_room_clear(
        self,
        label: str,
        fight_dur: float,
        now_wall: float | None = None,
        fight_num: int | None = None,
    ) -> None:
        """Record a completed room split while the dungeon stopwatch is active (deduped by fight_num)."""
        if not self.running and self.accumulated <= 0.0:
            return
        if fight_num is not None and any(r.get("fight_num") == fight_num for r in self.room_splits):
            return
        self.room_splits.append(
            {
                "room": len(self.room_splits) + 1,
                "fight_num": fight_num,
                "label": str(label or "").strip() or f"Sala {len(self.room_splits) + 1}",
                "room_s": round(max(0.0, float(fight_dur)), 2),
                "split_s": round(max(0.0, float(self.elapsed(now_wall))), 2),
            }
        )
        if len(self.room_splits) > 20:
            del self.room_splits[:-20]

    def elapsed(self, now_wall: float | None = None) -> float:
        now = time.monotonic() if now_wall is None else now_wall
        if self.running and self.started_wall is not None:
            return self.accumulated + max(0.0, now - self.started_wall)
        return self.accumulated

    def on_combat_started(self, now_wall: float | None = None) -> None:
        if self.auto_start and not self.running and self.accumulated == 0.0:
            self.start(now_wall, manual=False)


class TimerStripWidget(QFrame):
    """Compact Wakfu strip showing post-placement combat timer and dungeon stopwatch."""

    def __init__(
        self,
        stopwatch: DungeonStopwatch,
        on_toggle_dungeon: Callable[[], None],
        on_reset_dungeon: Callable[[], None],
        on_toggle_auto: Callable[[bool], None],
        mode: str = "full",
    ) -> None:
        super().__init__()
        self.stopwatch = stopwatch
        self._mode = mode
        self.setStyleSheet(_PANEL_QSS)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        row.setSpacing(5)

        self.combat_lbl = QLabel("⚔ 00:00")
        self.combat_lbl.setTextFormat(Qt.RichText)
        self.combat_lbl.setStyleSheet(
            "color: #d6dfe3; font-size: 10px; background: transparent; border: none;"
        )
        row.addWidget(self.combat_lbl, 1 if mode != "dungeon_only" else 0)

        self.dungeon_lbl = QLabel("🏰 00:00:00")
        self.dungeon_lbl.setTextFormat(Qt.RichText)
        self.dungeon_lbl.setStyleSheet(
            "color: #e5c86b; font-size: 10px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        row.addWidget(self.dungeon_lbl, 1 if mode == "dungeon_only" else 0)

        btn_css = (
            "QPushButton { background: #22292f; color: #d4dfe3; "
            "border: 1px solid #35434c; border-radius: 3px; "
            "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { background: #2d3840; border-color: #2fa8b8; }"
        )
        self.run_btn = QPushButton("▶")
        self.run_btn.setFixedSize(20, 18)
        _bind_i18n(self.run_btn, tip_key="tip_timer_play")
        self.run_btn.setToolTip(tr("tip_timer_play"))
        self.run_btn.setStyleSheet(btn_css)
        self.run_btn.clicked.connect(on_toggle_dungeon)

        self.reset_btn = QPushButton("↺")
        self.reset_btn.setFixedSize(20, 18)
        _bind_i18n(self.reset_btn, tip_key="tip_timer_reset")
        self.reset_btn.setToolTip(tr("tip_timer_reset"))
        self.reset_btn.setStyleSheet(btn_css)
        _apply_game_icon(self.reset_btn, "reset", "↺", 10, tint="#d4dfe3")
        self.reset_btn.clicked.connect(on_reset_dungeon)

        self.auto_btn = QPushButton(tr("btn_auto"))
        _bind_i18n(self.auto_btn, "btn_auto", tip_key="tip_auto")
        self.auto_btn.setCheckable(True)
        self.auto_btn.setChecked(stopwatch.auto_start)
        self.auto_btn.setFixedHeight(18)
        self.auto_btn.setToolTip(tr("tip_auto"))
        self.auto_btn.clicked.connect(lambda chk: on_toggle_auto(chk))
        self._style_auto_btn(stopwatch.auto_start)

        row.addWidget(self.run_btn)
        row.addWidget(self.reset_btn)
        row.addWidget(self.auto_btn)

        if mode == "combat_only":
            for w in (self.dungeon_lbl, self.run_btn, self.reset_btn, self.auto_btn):
                w.setVisible(False)
        elif mode == "dungeon_only":
            self.combat_lbl.setVisible(False)

    def _style_auto_btn(self, active: bool) -> None:
        if active:
            self.auto_btn.setStyleSheet(
                "QPushButton { background: rgba(40, 158, 176, 80); color: #bdf1f7; "
                "border: 1px solid #2fa8b8; border-radius: 3px; "
                "font-size: 9px; font-weight: bold; padding: 0px 5px; }"
            )
        else:
            self.auto_btn.setStyleSheet(
                "QPushButton { background: #1d2328; color: #7e8f96; "
                "border: 1px solid #313d45; border-radius: 3px; "
                "font-size: 9px; padding: 0px 5px; }"
            )

    def update_timers(
        self,
        state: WakfuState,
        stopwatch: DungeonStopwatch,
        now_wall: float,
        records: dict[str, Any] | None = None,
        last_pb_fight_num: int | None = None,
    ) -> None:
        fight = state.active_or_last_fight
        hg_ico = _inline_icon_html("hourglass", "⏳", 12, "#e5b55c")
        sw_ico = _inline_icon_html("sword", "⚔", 12, "#ffb9aa")
        dg_ico = _inline_icon_html("dungeon", "🏰", 12, "#e5c86b")
        if state.in_fight and fight is not None:
            if fight.placement_phase:
                self.combat_lbl.setText(
                    f'{hg_ico} <span style="color:#e5b55c;">{html.escape(tr("status_placement"))} · 00:00</span>'
                )
            else:
                dur = fight.combat_duration(now_wall)
                delta_html = ""
                skey = fight.split_key()
                rec = records.get(skey) if (records and skey) else None
                if isinstance(rec, dict) and rec.get("best_s"):
                    diff = dur - float(rec["best_s"])
                    d_col = "#7ab839" if diff <= 0 else "#e06c53"
                    sign = "-" if diff <= 0 else "+"
                    delta_html = (
                        f' <b style="color:{d_col};font-size:9px;">'
                        f'({sign}{fmt_stopwatch(abs(diff))})</b>'
                    )
                self.combat_lbl.setText(
                    f'{sw_ico} <span style="color:#ffb9aa;">{html.escape(tr("timer_combat_prefix"))}</span> '
                    f'<b style="color:#f2ead9;">{fmt_stopwatch(dur)}</b>{delta_html}'
                )
        elif fight is not None:
            dur = fight.combat_duration(None)
            pb_html = (
                ' <b style="color:#f2dc7e;font-size:9px;">★ PB</b>'
                if (last_pb_fight_num and fight.number == last_pb_fight_num)
                else ""
            )
            last_lbl = f"{tr('timer_last_prefix')} {tr('timer_combat_prefix').lower()}"
            self.combat_lbl.setText(
                f'{sw_ico} <span style="color:#7ab839;">{html.escape(last_lbl)}</span> '
                f'<b style="color:#d6dfe3;">{fmt_stopwatch(dur)}</b>{pb_html}'
            )
        else:
            self.combat_lbl.setText(
                f'{sw_ico} <span style="color:#8fa0a8;">{html.escape(tr("timer_combat_prefix"))} 00:00</span>'
            )

        d_el = stopwatch.elapsed(now_wall)
        d_col = "#e5c86b" if stopwatch.running else "#9eb0b8"
        self.dungeon_lbl.setText(
            f'{dg_ico} <span style="color:{d_col};">{fmt_stopwatch(d_el, include_hours=True)}</span>'
        )
        self.run_btn.setText("⏸" if stopwatch.running else "▶")
        if self.auto_btn.isChecked() != stopwatch.auto_start:
            self.auto_btn.setChecked(stopwatch.auto_start)
        self._style_auto_btn(stopwatch.auto_start)


class TurnCardWidget(QFrame):
    """Tactical Wakfu per-turn card with timeline pips, 4-tile telemetry, and spell icons."""

    def __init__(self, compact_standalone: bool = False) -> None:
        super().__init__()
        self._compact_standalone = compact_standalone
        self._fight: FightStats | None = None
        self._fight_ref_id: int | None = None
        self._pinned_idx: int | None = None
        self._render_sig: tuple[Any, ...] = ()

        self.setStyleSheet(
            "QFrame#turnCardRoot { "
            "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(33, 37, 45, 236), stop:1 rgba(22, 25, 31, 242)); "
            "border: 1px solid #383e48; border-top: 2px solid #c9b37a; border-radius: 6px; }"
        )
        self.setObjectName("turnCardRoot")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(9, 6, 9, 7)
        outer.setSpacing(5)

        # 1. Tactical Header: hourglass crest, turn badge, EN VIVO pill, and < > Live nav
        hdr = QHBoxLayout()
        hdr.setSpacing(5)

        self.turn_icon_lbl = QLabel()
        self.turn_icon_lbl.setFixedSize(15, 15)
        self.turn_icon_lbl.setStyleSheet("background: transparent; border: none;")
        t_pm = load_game_qpixmap("hourglass", 14, "#e8d189")
        if t_pm is not None and not t_pm.isNull():
            self.turn_icon_lbl.setPixmap(t_pm)
        hdr.addWidget(self.turn_icon_lbl)

        self.turn_title = QLabel(tr("turn_lbl", idx=1, total=1))
        self.turn_title.setStyleSheet(
            "color: #f6efde; font-size: 11px; font-weight: bold; "
            "background: rgba(74, 66, 51, 180); border: 1px solid #8c7d5e; "
            "border-radius: 4px; padding: 1px 7px;"
        )
        hdr.addWidget(self.turn_title)

        self.live_badge = QLabel(f"● {tr('turn_live_pill')}")
        self.live_badge.setStyleSheet(
            "color: #9ef0be; font-size: 9px; font-weight: bold; "
            "background: rgba(26, 74, 48, 200); border: 1px solid #59be7a; "
            "border-radius: 4px; padding: 1px 6px;"
        )
        self.live_badge.setVisible(False)
        hdr.addWidget(self.live_badge)
        hdr.addStretch()

        nav_css = (
            "QPushButton { background: #262a32; color: #ddd9ce; "
            "border: 1px solid #484e59; border-radius: 4px; "
            "font-size: 10px; font-weight: bold; padding: 0px 6px; }"
            "QPushButton:hover { background: #3c372d; border-color: #e8d189; color: #ffffff; }"
            "QPushButton:disabled { color: #545a63; border-color: #292d35; }"
        )
        self.prev_btn = QPushButton("<")
        self.prev_btn.setFixedSize(22, 20)
        self.prev_btn.setCursor(Qt.PointingHandCursor)
        self.prev_btn.setStyleSheet(nav_css)
        self.prev_btn.clicked.connect(lambda: self._step(-1))

        self.next_btn = QPushButton(">")
        self.next_btn.setFixedSize(22, 20)
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.setStyleSheet(nav_css)
        self.next_btn.clicked.connect(lambda: self._step(1))

        self.live_btn = _bind_i18n(QPushButton(tr("btn_current")), "btn_current")
        self.live_btn.setFixedHeight(20)
        self.live_btn.setCursor(Qt.PointingHandCursor)
        self.live_btn.setStyleSheet(nav_css)
        self.live_btn.clicked.connect(self._jump_live)

        hdr.addWidget(self.prev_btn)
        hdr.addWidget(self.next_btn)
        hdr.addWidget(self.live_btn)
        outer.addLayout(hdr)

        # 2. Interactive Turn Timeline Pips Strip
        self.pips_widget = QWidget()
        self.pips_widget.setStyleSheet("background: transparent; border: none;")
        self.pips_layout = QHBoxLayout(self.pips_widget)
        self.pips_layout.setContentsMargins(0, 0, 0, 0)
        self.pips_layout.setSpacing(3)
        self.pips_widget.setVisible(False)
        outer.addWidget(self.pips_widget)

        # 3. 4-Tile Compact Metric Grid (with fight-peak comparison bar)
        self.kpi_container = QWidget()
        self.kpi_container.setStyleSheet("background: transparent; border: none;")
        kpi_grid = QGridLayout(self.kpi_container)
        kpi_grid.setContentsMargins(0, 0, 0, 0)
        kpi_grid.setSpacing(5)

        def _make_tile(
            icon_name: str,
            caption_key: str,
            accent: str,
            with_bar: bool = False,
        ) -> tuple[QFrame, QLabel, QLabel, QLabel, QProgressBar | None]:
            tile = QFrame()
            tile.setProperty("hud_role", "kpi")
            tile.setProperty("kpi_accent", accent)
            tile.setStyleSheet(
                f"QFrame {{ background: rgba(21, 24, 30, 228); border: 1px solid #333944; "
                f"border-top: 2px solid {accent}; border-radius: 5px; }}"
            )
            tv = QVBoxLayout(tile)
            tv.setContentsMargins(6, 4, 6, 4)
            tv.setSpacing(1)
            top = QHBoxLayout()
            top.setSpacing(4)
            ico_lbl = QLabel()
            ico_lbl.setFixedSize(12, 12)
            ico_lbl.setStyleSheet("background: transparent; border: none;")
            pm = load_game_qpixmap(icon_name, 12, accent)
            if pm is not None and not pm.isNull():
                ico_lbl.setPixmap(pm)
            top.addWidget(ico_lbl)
            cap = _bind_i18n(QLabel(tr(caption_key)), caption_key)
            cap.setStyleSheet(
                "color: #8ca5ad; font-size: 9px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            top.addWidget(cap, 1)
            tv.addLayout(top)
            val = QLabel("0")
            val.setTextFormat(Qt.RichText)
            val.setStyleSheet(
                "color: #f3ede0; font-size: 12px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            tv.addWidget(val)
            bar: QProgressBar | None = None
            if with_bar:
                bar = QProgressBar()
                bar.setTextVisible(False)
                bar.setFixedHeight(3)
                bar.setRange(0, 100)
                bar.setValue(0)
                bar.setStyleSheet(
                    "QProgressBar { background: rgba(25, 36, 42, 200); border: none; border-radius: 1px; }"
                    f"QProgressBar::chunk {{ background: {accent}; border-radius: 1px; }}"
                )
                tv.addWidget(bar)
            return tile, ico_lbl, cap, val, bar

        self._tile_dmg, self._dmg_ico, _, self._dmg_val, self._dmg_bar = _make_tile(
            "damage", "dmg_word", "#f2dc7e", with_bar=True
        )
        self._tile_rec, _, _, self._rec_val, _ = _make_tile("hp", "rec_word", "#d95d67")
        self._tile_heal, _, _, self._heal_val, _ = _make_tile("heal", "stat_heals", "#7ab839")
        self._tile_crit, _, _, self._crit_val, _ = _make_tile("crit", "col_crit", "#e5b55c")

        tiles = (self._tile_dmg, self._tile_rec, self._tile_heal, self._tile_crit)
        for i, t_w in enumerate(tiles):
            if compact_standalone:
                kpi_grid.addWidget(t_w, i // 2, i % 2)
            else:
                kpi_grid.addWidget(t_w, 0, i)
                kpi_grid.setColumnStretch(i, 1)
        self.kpi_container.setVisible(False)
        outer.addWidget(self.kpi_container)

        # Compatibility summary label (shown in empty state)
        self.stats_lbl = QLabel(tr("no_actions_turn"))
        self.stats_lbl.setWordWrap(True)
        self.stats_lbl.setTextFormat(Qt.RichText)
        self.stats_lbl.setStyleSheet(
            "color: #889aa2; font-size: 10px; background: transparent; border: none; padding: 3px 2px;"
        )
        outer.addWidget(self.stats_lbl)

        # 4. Structured Spell Sequence Tray with official Wakfu spell icons
        self.spells_box = QFrame()
        self.spells_box.setStyleSheet(
            "QFrame { background: rgba(17, 20, 25, 215); border: 1px solid #2e343e; border-radius: 5px; }"
        )
        sb_l = QVBoxLayout(self.spells_box)
        sb_l.setContentsMargins(7, 5, 7, 5)
        sb_l.setSpacing(3)
        self._spells_hdr_lbl = _bind_i18n(
            QLabel(tr("turn_spells_hdr").upper()), "turn_spells_hdr"
        )
        self._spells_hdr_lbl.setStyleSheet(
            "color: #7d9aa3; font-size: 8px; font-weight: bold; letter-spacing: 0.5px; "
            "background: transparent; border: none;"
        )
        sb_l.addWidget(self._spells_hdr_lbl)
        self.spells_rows_layout = QVBoxLayout()
        self.spells_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.spells_rows_layout.setSpacing(3)
        sb_l.addLayout(self.spells_rows_layout)
        self.spells_box.setVisible(False)
        outer.addWidget(self.spells_box)

        # Hidden RichText mirror preserved for API compatibility
        self.spells_lbl = QLabel("")
        self.spells_lbl.setWordWrap(True)
        self.spells_lbl.setTextFormat(Qt.RichText)
        self.spells_lbl.setVisible(False)
        outer.addWidget(self.spells_lbl)

    def _turns_list(self, fight: FightStats) -> list[TurnStats]:
        turns = list(fight.turn_history)
        if fight.active and (
            fight.current_turn not in turns
            and (
                fight.current_turn.has_player_activity()
                or fight.current_turn.damage_taken > 0
                or not turns
            )
        ):
            turns.append(fight.current_turn)
        return turns

    def _select_turn(self, index: int) -> None:
        if self._fight is None:
            return
        turns = self._turns_list(self._fight)
        if not turns:
            return
        nxt = max(0, min(len(turns) - 1, index))
        self._pinned_idx = None if nxt == len(turns) - 1 else nxt
        self.update_turn(self._fight)

    def _step(self, delta: int) -> None:
        if self._fight is None:
            return
        turns = self._turns_list(self._fight)
        if not turns:
            return
        cur = len(turns) - 1 if self._pinned_idx is None else self._pinned_idx
        self._select_turn(cur + delta)

    def _jump_live(self) -> None:
        self._pinned_idx = None
        self.update_turn(self._fight)

    def _rebuild_pips(self, turns: list[TurnStats], active_idx: int) -> None:
        _clear_layout(self.pips_layout)
        total = len(turns)
        if total <= 1:
            self.pips_widget.setVisible(False)
            return
        max_pips = 6 if self._compact_standalone else 9
        start = max(0, min(total - max_pips, active_idx - max_pips // 2))
        end = min(total, start + max_pips)
        if start > 0:
            dots_l = QLabel("…")
            dots_l.setStyleSheet("color: #6b8088; font-size: 9px; background: transparent;")
            self.pips_layout.addWidget(dots_l)
        for i in range(start, end):
            t_item = turns[i]
            t_col = _element_color(t_item.dominant_element())
            sel = i == active_idx
            pip = QPushButton(f"T{t_item.number}")
            pip.setCursor(Qt.PointingHandCursor)
            pip.setFixedHeight(17)
            pip.setToolTip(
                f"T{t_item.number}: {fmt_int(t_item.damage_dealt)} {tr('dmg_lower')} · "
                f"{fmt_int(t_item.damage_taken)} {tr('rec_word')} · "
                f"{fmt_int(t_item.healing)} {tr('stat_heals')}"
            )
            if sel:
                pip.setStyleSheet(
                    f"QPushButton {{ background: rgba(34, 88, 98, 225); color: #fff6dc; "
                    f"border: 1px solid #f2dc7e; border-bottom: 2px solid {t_col}; "
                    "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 0px 5px; }"
                )
            else:
                pip.setStyleSheet(
                    f"QPushButton {{ background: rgba(16, 24, 30, 200); color: #9db1b8; "
                    f"border: 1px solid #283c44; border-bottom: 2px solid {t_col}; "
                    "border-radius: 3px; font-size: 9px; padding: 0px 5px; }"
                    "QPushButton:hover { background: #22353f; color: #f2ead9; border-color: #48b9c7; }"
                )
            pip.clicked.connect(lambda _c=False, idx_i=i: self._select_turn(idx_i))
            self.pips_layout.addWidget(pip)
        if end < total:
            dots_r = QLabel("…")
            dots_r.setStyleSheet("color: #6b8088; font-size: 9px; background: transparent;")
            self.pips_layout.addWidget(dots_r)
        self.pips_layout.addStretch()
        self.pips_widget.setVisible(True)

    def _rebuild_spell_rows(self, turn: TurnStats) -> None:
        _clear_layout(self.spells_rows_layout)
        if not turn.spells:
            self.spells_box.setVisible(False)
            self.spells_lbl.setText("")
            return
        self._spells_hdr_lbl.setText(tr("turn_spells_hdr").upper())
        ordered = sorted(
            turn.spells.items(),
            key=lambda kv: (kv[1].damage, kv[1].uses),
            reverse=True,
        )
        max_sp_dmg = max((sp.damage for _, sp in ordered), default=1) or 1
        sp_chunks: list[str] = []
        for sname, sp in ordered[:6]:
            sp_dom = sp.dominant_element()
            sp_col = _element_color(sp_dom)
            _disp_sname = spell_display_name(sname, lang=get_language())
            if sp.damage > 0:
                sp_chunks.append(
                    f'<span style="color:#eae4d5;">{html.escape(_disp_sname)}</span> '
                    f'({_format_damage_html(fmt_int(sp.damage), sp_dom, show_light_badge=False)})'
                )
            else:
                sp_chunks.append(
                    f'<span style="color:#b5c2c9;">{html.escape(_disp_sname)} x{sp.uses}</span>'
                )

            _sp_desc = spell_description(
                _disp_sname,
                lang=get_language(),
                breed_id=self._fight.local_player_breed_id() if self._fight else None,
            )
            row_w = _SpellTipRow(
                {
                    "name": _disp_sname,
                    "desc": _sp_desc,
                    "stats_html": html.escape(
                        f"{tr('col_uses')}: {sp.uses}  ·  {tr('col_crit')}: {sp.crits}"
                        f"  ·  {tr('col_dmg')}: {fmt_int(sp.damage)}"
                    ),
                    "elem_col": sp_col,
                }
            )
            row_w.setStyleSheet("background: transparent; border: none;")
            rv = QVBoxLayout(row_w)
            rv.setContentsMargins(0, 0, 0, 0)
            rv.setSpacing(2)
            top = QHBoxLayout()
            top.setContentsMargins(0, 0, 0, 0)
            top.setSpacing(5)

            sp_pm = load_spell_qpixmap(_disp_sname, 15)
            if sp_pm is not None and not sp_pm.isNull():
                il = QLabel()
                il.setPixmap(sp_pm)
                il.setFixedSize(15, 15)
                il.setStyleSheet("background: transparent; border: none;")
                top.addWidget(il)

            nl = QLabel(_disp_sname)
            nl.setStyleSheet(
                "color: #ede6d4; font-size: 10px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            top.addWidget(nl, 1)

            crit_tag = f" · ★{sp.crits}" if sp.crits > 0 else ""
            uses_lbl = QLabel(f"x{sp.uses}{crit_tag}")
            uses_lbl.setStyleSheet(
                "color: #9cb2ba; font-size: 9px; background: rgba(20, 32, 39, 190); "
                "border: 1px solid #2b454f; border-radius: 3px; padding: 0px 4px;"
            )
            top.addWidget(uses_lbl)

            dmg_lbl = QLabel(
                _format_damage_html(fmt_int(sp.damage), sp_dom, show_light_badge=False)
                if sp.damage > 0
                else '<span style="color:#788c94;">—</span>'
            )
            dmg_lbl.setTextFormat(Qt.RichText)
            dmg_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            top.addWidget(dmg_lbl)
            rv.addLayout(top)

            if sp.damage > 0:
                bar = QProgressBar()
                bar.setTextVisible(False)
                bar.setFixedHeight(2)
                bar.setRange(0, 100)
                bar.setValue(max(4, int(round(sp.damage * 100.0 / max_sp_dmg))))
                bar.setStyleSheet(
                    "QProgressBar { background: rgba(22, 32, 38, 175); border: none; }"
                    f"QProgressBar::chunk {{ background: {sp_col}; }}"
                )
                rv.addWidget(bar)
            _seal_spell_row(row_w)
            self.spells_rows_layout.addWidget(row_w)

        self.spells_lbl.setText('<span style="color:#586770;"> · </span>'.join(sp_chunks))
        self.spells_box.setVisible(True)

    def update_turn(self, fight: FightStats | None) -> None:
        """Render the selected or active turn of the fight."""
        fid = id(fight) if fight is not None else None
        if fid != self._fight_ref_id:
            self._fight_ref_id = fid
            self._pinned_idx = None
        self._fight = fight

        if fight is None:
            sig = ("empty", get_language())
            if sig == self._render_sig:
                return
            self._render_sig = sig
            self.turn_title.setText(tr("turn_lbl", idx="—", total="—").replace("/—", ""))
            self.live_badge.setVisible(False)
            self.pips_widget.setVisible(False)
            self.kpi_container.setVisible(False)
            self.stats_lbl.setText(
                f'<span style="color:#76868f;">{html.escape(tr("no_actions_turn"))}</span>'
            )
            self.stats_lbl.setVisible(True)
            self.spells_box.setVisible(False)
            self.spells_lbl.setText("")
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
            self.live_btn.setEnabled(False)
            return

        turns = self._turns_list(fight)
        if not turns:
            turns = [fight.display_turn]

        if self._pinned_idx is not None and 0 <= self._pinned_idx < len(turns):
            idx = self._pinned_idx
            is_latest = idx == len(turns) - 1
        else:
            idx = len(turns) - 1
            is_latest = True

        turn = turns[idx]
        peak_dmg = max((t.damage_dealt for t in turns), default=0)
        spells_sig = tuple(
            (sn, sp.uses, sp.crits, sp.damage, sp.dominant_element())
            for sn, sp in sorted(turn.spells.items())
        )
        sig = (
            fid,
            idx,
            len(turns),
            bool(fight.active),
            turn.number,
            turn.damage_dealt,
            turn.damage_taken,
            turn.healing,
            turn.armor,
            turn.casts,
            turn.crits,
            turn.best_hit,
            peak_dmg,
            spells_sig,
            get_language(),
        )
        if sig == self._render_sig:
            return
        self._render_sig = sig

        tag = tr("turn_current") if (fight.active and is_latest) else ""
        self.turn_title.setText(
            f'{tr("turn_lbl", idx=turn.number, total=len(turns))}{tag}'
        )
        self.live_badge.setText(f"● {tr('turn_live_pill')}")
        self.live_badge.setVisible(bool(fight.active and is_latest))
        self.prev_btn.setEnabled(idx > 0)
        self.next_btn.setEnabled(idx < len(turns) - 1)
        self.live_btn.setEnabled(not is_latest)
        self._rebuild_pips(turns, idx)

        dom = turn.dominant_element()
        dom_col = _element_color(dom)
        dmg_ico_name = ELEM_ICON_NAMES.get(dom, "damage")
        d_pm = load_game_qpixmap(dmg_ico_name, 12, dom_col)
        if d_pm is not None and not d_pm.isNull():
            self._dmg_ico.setPixmap(d_pm)
        self._dmg_val.setText(
            _format_damage_html(fmt_int(turn.damage_dealt), dom, show_light_badge=False)
        )
        if self._dmg_bar is not None:
            pct_peak = int(round((turn.damage_dealt * 100.0) / peak_dmg)) if peak_dmg > 0 else 0
            self._dmg_bar.setValue(max(0, min(100, pct_peak)))
            self._dmg_bar.setStyleSheet(
                "QProgressBar { background: rgba(25, 36, 42, 200); border: none; border-radius: 1px; }"
                f"QProgressBar::chunk {{ background: {dom_col}; border-radius: 1px; }}"
            )
        pct_fight = (
            int(round((turn.damage_dealt * 100.0) / fight.damage_dealt))
            if fight.damage_dealt > 0
            else 0
        )
        self._tile_dmg.setToolTip(
            tr("turn_peak_tip", peak=fmt_int(peak_dmg), pct=pct_fight)
        )

        self._rec_val.setText(
            f'<span style="color:#df6972;">{fmt_int(turn.damage_taken)}</span>'
        )
        arm_part = (
            f' <span style="color:#3bb89e; font-size:9px;">+{fmt_compact(turn.armor)}</span>'
            if turn.armor > 0
            else ""
        )
        self._heal_val.setText(
            f'<span style="color:#84c644;">{fmt_int(turn.healing)}</span>{arm_part}'
        )
        if turn.casts > 0:
            cpct = int(round((turn.crits * 100.0) / turn.casts))
            self._crit_val.setText(
                f'<span style="color:#ebd084;">{turn.crits}/{turn.casts}</span>'
                f' <span style="color:#9db2ba; font-size:9px;">({cpct}%)</span>'
            )
        else:
            self._crit_val.setText('<span style="color:#788c94;">0/0</span>')
        self._tile_crit.setToolTip(
            tr("turn_best_hit", dmg=fmt_int(turn.best_hit[0]), spell=turn.best_hit[1])
            if turn.best_hit[0] > 0
            else ""
        )

        self.stats_lbl.setVisible(False)
        self.kpi_container.setVisible(True)
        dmg_html = _format_damage_html(fmt_int(turn.damage_dealt), dom)
        parts = [
            f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> {dmg_html}',
            _mini_pill(tr("rec_word"), fmt_int(turn.damage_taken), "#c94f59"),
            _mini_pill(tr("stat_heals"), fmt_int(turn.healing), "#7ab839"),
        ]
        if turn.armor > 0:
            parts.append(_mini_pill(tr("stat_armor"), fmt_int(turn.armor), "#3bb89e"))
        if turn.casts > 0:
            parts.append(_mini_pill(tr("col_crit"), f"{turn.crits}/{turn.casts}", "#d8b35a"))
        self.stats_lbl.setText('<span style="color:#586770;"> · </span>'.join(parts))

        self._rebuild_spell_rows(turn)


class _ElementBarWidget(QWidget):
    """Sleek proportional multi-element damage bar for the unified Combat Hero header."""

    def __init__(self) -> None:
        super().__init__()
        self._segments: list[tuple[str, float]] = []
        self.setFixedHeight(6)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setVisible(False)

    def set_elements(self, by_element: dict[str, int], total_dmg: int) -> None:
        if total_dmg <= 0 or not by_element:
            self._segments = []
            self.setVisible(False)
            return
        ordered = sorted(
            ((k, int(v)) for k, v in by_element.items() if int(v) > 0),
            key=lambda kv: kv[1],
            reverse=True,
        )
        tot = float(sum(v for _, v in ordered))
        if tot <= 0:
            self._segments = []
            self.setVisible(False)
            return
        self._segments = [(_element_color(k), v / tot) for k, v in ordered]
        self.setVisible(True)
        self.update()

    def paintEvent(self, _event: Any) -> None:
        if not self._segments:
            return
        w, h = float(self.width()), float(self.height())
        if w <= 2.0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        track = QPainterPath()
        track.addRoundedRect(QRectF(0.0, 0.0, w, h), h * 0.5, h * 0.5)
        p.setClipPath(track)
        p.fillRect(QRectF(0.0, 0.0, w, h), QColor(14, 18, 25, 220))
        gap = 2.0 if len(self._segments) > 1 else 0.0
        usable = max(1.0, w - gap * (len(self._segments) - 1))
        x = 0.0
        for idx, (col, frac) in enumerate(self._segments):
            sw = (w - x) if idx == len(self._segments) - 1 else max(4.0, usable * frac)
            p.fillRect(QRectF(x, 0.0, sw, h), QColor(col))
            x += sw + gap
        p.end()


class _LiveTacticalStage(QWidget):
    """Glanceable second-screen tactical cockpit shown automatically during active combat."""

    def __init__(self) -> None:
        super().__init__()
        self._enemy_sig: Any = None
        self._spells_sig: Any = None
        self._party_sig: Any = None
        self._danger_sig: Any = None
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        # --- TOP TACTICAL PULSE CARD: Live Status + Timer/PB Delta + Fight DPS + Enemy Roster ---
        pulse_card = QFrame()
        pulse_card.setObjectName("livePulseCard")
        pulse_card.setStyleSheet(
            "QFrame#livePulseCard { "
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(26, 36, 44, 236), stop:1 rgba(17, 22, 29, 242)); "
            "border: 1px solid rgba(98, 178, 176, 130); border-radius: 8px; }"
        )
        pl = QVBoxLayout(pulse_card)
        pl.setContentsMargins(12, 10, 12, 10)
        pl.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(10)

        self._status_pill = QLabel("")
        self._status_pill.setStyleSheet(
            "color: #f6e296; background: rgba(62, 48, 22, 225); "
            "border: 1px solid #e5b55c; border-radius: 4px; "
            "padding: 2px 9px; font-size: 11px; font-weight: bold;"
        )
        top_row.addWidget(self._status_pill, 0)

        self._timer_pb_lbl = QLabel("")
        self._timer_pb_lbl.setTextFormat(Qt.RichText)
        self._timer_pb_lbl.setStyleSheet(
            "color: #e6eef2; font-size: 12px; font-weight: bold; background: transparent; border: none;"
        )
        top_row.addWidget(self._timer_pb_lbl, 1)

        self._totals_lbl = QLabel("")
        self._totals_lbl.setTextFormat(Qt.RichText)
        self._totals_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._totals_lbl.setStyleSheet(
            "color: #d6e2e8; font-size: 11px; background: rgba(13, 18, 24, 195); "
            "border: 1px solid rgba(82, 96, 112, 115); border-radius: 5px; padding: 3px 10px;"
        )
        top_row.addWidget(self._totals_lbl, 0)
        pl.addLayout(top_row)

        self._enemies_wrap = QWidget()
        self._enemies_wrap.setStyleSheet("background: transparent;")
        self._enemies_lay = QGridLayout(self._enemies_wrap)
        self._enemies_lay.setContentsMargins(0, 0, 0, 0)
        self._enemies_lay.setSpacing(6)
        pl.addWidget(self._enemies_wrap)
        outer.addWidget(pulse_card, 0)

        # --- MAIN 2-COLUMN LIVE STAGE: Current Turn Action | Live Party + Incoming Hits ---
        cols = QHBoxLayout()
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(12)

        # Left Column: Current Turn Action (big legible tiles + spells THIS turn + control)
        turn_box = QFrame()
        turn_box.setObjectName("liveTurnBox")
        turn_box.setStyleSheet(
            "QFrame#liveTurnBox { background: rgba(16, 20, 27, 215); "
            "border: 1px solid rgba(74, 86, 102, 120); border-radius: 8px; }"
        )
        tl = QVBoxLayout(turn_box)
        tl.setContentsMargins(12, 10, 12, 10)
        tl.setSpacing(9)

        thdr = QHBoxLayout()
        thdr.setContentsMargins(0, 0, 0, 0)
        thdr.setSpacing(7)
        t_ico = QLabel()
        t_ico.setFixedSize(15, 15)
        t_ico.setStyleSheet("background: transparent; border: none;")
        t_pm = load_game_qpixmap("hourglass", 14, "#e8d189")
        if t_pm is not None and not t_pm.isNull():
            t_ico.setPixmap(t_pm)
        thdr.addWidget(t_ico)
        self._turn_title = QLabel("")
        self._turn_title.setStyleSheet(
            "color: #f6e296; font-size: 13px; font-weight: bold; background: transparent; border: none;"
        )
        thdr.addWidget(self._turn_title, 1)
        self._turn_carry_pill = QLabel("")
        self._turn_carry_pill.setVisible(False)
        self._turn_carry_pill.setStyleSheet(
            "color: #8ee0be; background: rgba(18, 38, 34, 220); "
            "border: 1px solid rgba(94, 184, 152, 130); border-radius: 4px; "
            "padding: 1px 7px; font-size: 10px; font-weight: bold;"
        )
        thdr.addWidget(self._turn_carry_pill)
        tl.addLayout(thdr)

        # 4 Large Glanceable Turn KPI Tiles
        tk_row = QHBoxLayout()
        tk_row.setContentsMargins(0, 0, 0, 0)
        tk_row.setSpacing(7)
        self._tk_dmg = self._make_live_tile("col_dmg", "#f29d52", "damage")
        self._tk_rec = self._make_live_tile("rec_word", "#e0767e", "hp")
        self._tk_sup = self._make_live_tile("stat_heals", "#7ee08f", "heal")
        self._tk_crit = self._make_live_tile("col_crit", "#f2dc7e", "crit")
        for tile_w, _tlbl, _vlbl in (self._tk_dmg, self._tk_rec, self._tk_sup, self._tk_crit):
            tk_row.addWidget(tile_w, 1)
        tl.addLayout(tk_row)

        self._turn_sp_hdr = _bind_i18n(
            QLabel(tr("live_turn_spells").upper()), "live_turn_spells", upper=True
        )
        self._turn_sp_hdr.setStyleSheet(
            "color: #8ca0aa; font-size: 9px; font-weight: bold; letter-spacing: 0.9px; "
            "background: transparent; border: none; padding-top: 2px;"
        )
        tl.addWidget(self._turn_sp_hdr)

        sp_wrap = QFrame()
        sp_wrap.setStyleSheet(
            "QFrame { background: rgba(12, 15, 21, 185); "
            "border: 1px solid rgba(64, 74, 88, 95); border-radius: 6px; }"
        )
        sp_outer = QVBoxLayout(sp_wrap)
        sp_outer.setContentsMargins(9, 7, 9, 7)
        sp_outer.setSpacing(5)
        self._turn_spells_lay = QVBoxLayout()
        self._turn_spells_lay.setContentsMargins(0, 0, 0, 0)
        self._turn_spells_lay.setSpacing(5)
        sp_outer.addLayout(self._turn_spells_lay)
        sp_outer.addStretch(1)
        tl.addWidget(sp_wrap, 1)

        self._ctrl_frame = QFrame()
        self._ctrl_frame.setStyleSheet(
            "QFrame { background: rgba(20, 28, 38, 210); border: 1px solid rgba(98, 126, 150, 120); "
            "border-left: 3px solid #6ec7d8; border-radius: 5px; }"
        )
        cf_l = QHBoxLayout(self._ctrl_frame)
        cf_l.setContentsMargins(9, 5, 9, 5)
        self._ctrl_lbl = QLabel("")
        self._ctrl_lbl.setTextFormat(Qt.RichText)
        self._ctrl_lbl.setWordWrap(True)
        self._ctrl_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
        cf_l.addWidget(self._ctrl_lbl, 1)
        self._ctrl_frame.setVisible(False)
        tl.addWidget(self._ctrl_frame, 0)

        # Right Column: Live Party Tactical Status + Recent Incoming Hits
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(10)

        party_box = QFrame()
        party_box.setObjectName("livePartyBox")
        party_box.setStyleSheet(
            "QFrame#livePartyBox { background: rgba(16, 20, 27, 215); "
            "border: 1px solid rgba(74, 86, 102, 120); border-radius: 8px; }"
        )
        ptl = QVBoxLayout(party_box)
        ptl.setContentsMargins(11, 9, 11, 9)
        ptl.setSpacing(7)

        phdr = QHBoxLayout()
        phdr.setContentsMargins(0, 0, 0, 0)
        phdr.setSpacing(6)
        p_ico = QLabel()
        p_ico.setFixedSize(13, 13)
        p_ico.setStyleSheet("background: transparent; border: none;")
        p_pm = load_game_qpixmap("flag", 12, "#e8d189")
        if p_pm is not None and not p_pm.isNull():
            p_ico.setPixmap(p_pm)
        phdr.addWidget(p_ico)
        self._party_hdr = _bind_i18n(
            QLabel(tr("live_party_title").upper()), "live_party_title", upper=True
        )
        self._party_hdr.setStyleSheet(
            "color: #8ca0aa; font-size: 9px; font-weight: bold; letter-spacing: 0.9px; "
            "background: transparent; border: none;"
        )
        phdr.addWidget(self._party_hdr, 1)
        ptl.addLayout(phdr)

        self._party_lay = QVBoxLayout()
        self._party_lay.setContentsMargins(0, 0, 0, 0)
        self._party_lay.setSpacing(6)
        ptl.addLayout(self._party_lay)
        ptl.addStretch(1)
        right_col.addWidget(party_box, 1)

        danger_box = QFrame()
        danger_box.setObjectName("liveDangerBox")
        danger_box.setStyleSheet(
            "QFrame#liveDangerBox { background: rgba(22, 17, 21, 210); "
            "border: 1px solid rgba(138, 72, 78, 115); border-radius: 8px; }"
        )
        dl = QVBoxLayout(danger_box)
        dl.setContentsMargins(11, 8, 11, 8)
        dl.setSpacing(5)

        dhdr = QHBoxLayout()
        dhdr.setContentsMargins(0, 0, 0, 0)
        dhdr.setSpacing(6)
        d_ico = QLabel()
        d_ico.setFixedSize(13, 13)
        d_ico.setStyleSheet("background: transparent; border: none;")
        d_pm = load_game_qpixmap("hp", 12, "#e0767e")
        if d_pm is not None and not d_pm.isNull():
            d_ico.setPixmap(d_pm)
        dhdr.addWidget(d_ico)
        self._danger_hdr = _bind_i18n(
            QLabel(tr("live_incoming_danger").upper()), "live_incoming_danger", upper=True
        )
        self._danger_hdr.setStyleSheet(
            "color: #d8989e; font-size: 9px; font-weight: bold; letter-spacing: 0.9px; "
            "background: transparent; border: none;"
        )
        dhdr.addWidget(self._danger_hdr, 1)
        dl.addLayout(dhdr)

        self._danger_lay = QVBoxLayout()
        self._danger_lay.setContentsMargins(0, 0, 0, 0)
        self._danger_lay.setSpacing(4)
        dl.addLayout(self._danger_lay)
        right_col.addWidget(danger_box, 0)

        cols.addWidget(turn_box, 12)
        cols.addLayout(right_col, 10)
        outer.addLayout(cols, 1)

    @staticmethod
    def _make_live_tile(title_key: str, accent: str, icon_key: str) -> tuple[QFrame, QLabel, QLabel]:
        tile = QFrame()
        tile.setStyleSheet(
            f"QFrame {{ background: rgba(12, 16, 22, 210); border: 1px solid rgba(78, 90, 106, 105); "
            f"border-top: 2px solid {accent}; border-radius: 6px; }}"
        )
        lay = QVBoxLayout(tile)
        lay.setContentsMargins(8, 6, 8, 7)
        lay.setSpacing(3)
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(4)
        ic = QLabel()
        ic.setFixedSize(12, 12)
        ic.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap(icon_key, 11, accent)
        if pm is not None and not pm.isNull():
            ic.setPixmap(pm)
        hdr.addWidget(ic)
        tlbl = _bind_i18n(QLabel(tr(title_key).upper()), title_key, upper=True)
        tlbl.setStyleSheet(
            "color: #8ca0aa; font-size: 8px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(tlbl, 1)
        lay.addLayout(hdr)
        vlbl = QLabel("0")
        vlbl.setTextFormat(Qt.RichText)
        vlbl.setStyleSheet(
            f"color: {accent}; font-size: 16px; font-weight: bold; background: transparent; border: none;"
        )
        lay.addWidget(vlbl)
        return tile, tlbl, vlbl

    def refresh_language(self) -> None:
        self._enemy_sig = None
        self._spells_sig = None
        self._party_sig = None
        self._danger_sig = None

    def update_live(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        now_wall: float,
        records: dict[str, Any] | None = None,
        rebuild: bool = False,
    ) -> None:
        if rebuild:
            self._enemy_sig = None
            self._spells_sig = None
            self._party_sig = None
            self._danger_sig = None

        if fight is None:
            self._status_pill.setText(tr("no_combat"))
            self._timer_pb_lbl.setText(
                f'<span style="color:#8fa0a8;">{html.escape(tr("start_combat_hint"))}</span>'
            )
            self._totals_lbl.setText("—")
            self._turn_title.setText(tr("turn_lbl", idx=1, total=1))
            self._turn_carry_pill.setVisible(False)
            for _tw, _tl, vl in (self._tk_dmg, self._tk_rec, self._tk_sup, self._tk_crit):
                vl.setText("—")
            _clear_layout(self._enemies_lay)
            _clear_layout(self._turn_spells_lay)
            _clear_layout(self._party_lay)
            _clear_layout(self._danger_lay)
            self._ctrl_frame.setVisible(False)
            return

        dur = fight.duration(now_wall if fight.active else None)
        dps = fight.dps(now_wall if fight.active else None)
        if fight.active and fight.placement_phase:
            st_txt, st_col, st_bg = f"⏳ {tr('status_placement')}", "#72dde8", "rgba(18, 46, 54, 225)"
        elif fight.active:
            num_p = f"#{session.fights + 1} · " if session else ""
            st_txt, st_col, st_bg = f"● {num_p}{tr('in_progress')}", "#f5d378", "rgba(62, 48, 22, 225)"
        elif fight.player_ko:
            st_txt, st_col, st_bg = f"#{fight.number} · {tr('defeat')}", "#e0767e", "rgba(64, 24, 28, 225)"
        else:
            st_txt, st_col, st_bg = f"#{fight.number} · {tr('victory')}", "#84d974", "rgba(24, 52, 32, 225)"

        self._status_pill.setText(st_txt)
        self._status_pill.setStyleSheet(
            f"color: {st_col}; background: {st_bg}; border: 1px solid {st_col}; "
            "border-radius: 4px; padding: 2px 9px; font-size: 11px; font-weight: bold;"
        )

        # Live Timer + PB Split Delta
        skey = fight.split_key()
        rec = records.get(skey) if (records and skey) else None
        pb_html = ""
        if isinstance(rec, dict) and rec.get("best_s") and not fight.placement_phase:
            best_s = float(rec["best_s"])
            cur_s = fight.combat_duration(now_wall if fight.active else None)
            diff = cur_s - best_s
            d_col = "#84d974" if diff <= 0 else "#e0767e"
            sign = "-" if diff <= 0 else "+"
            pb_html = (
                f'  <span style="color:#586770;">·</span>  '
                f'<span style="color:#b8c6ce;font-size:11px;">PB {fmt_stopwatch(best_s)}</span> '
                f'<b style="color:{d_col};font-size:11px;">({sign}{fmt_stopwatch(abs(diff))})</b>'
            )
        self._timer_pb_lbl.setText(
            f'<span style="color:#f4efe2;">⏱ {fmt_duration(dur)}</span>'
            f'  <span style="color:#8ea0aa;font-size:11px;">· {fight.turns} {html.escape(tr("turns_word"))}</span>'
            f"{pb_html}"
        )

        dom = fight.dominant_element()
        dmg_h = _format_damage_html(fmt_int(fight.damage_dealt), dom, show_light_badge=False)
        self._totals_lbl.setText(
            f'<span style="color:#8ea0aa;">{html.escape(tr("col_dmg"))}</span> {dmg_h}'
            f'  <span style="color:#4d5966;">|</span>  '
            f'<span style="color:#8ea0aa;">DPS</span> <b style="color:#5ec6f2;">{fmt_int(dps)}/s</b>'
        )

        # Enemy Roster Chips (with live damage dealt or KO)
        roster = fight.enemy_roster()
        cur_lang = get_language()
        esig = (
            cur_lang,
            tuple((nm, bid, cnt, ko, int(fight.enemy_damage_taken.get(nm, 0))) for nm, bid, cnt, ko in roster[:4]),
        )
        if esig != self._enemy_sig:
            self._enemy_sig = esig
            _clear_layout(self._enemies_lay)
            for idx, (nm, bid, cnt, ko_cnt) in enumerate(roster[:4]):
                all_ko = ko_cnt >= cnt
                chip = QFrame()
                chip.setMinimumHeight(30)
                disp_nm = monster_display_name(nm, breed_id=bid, lang=cur_lang)
                chip.setToolTip(disp_nm)
                bcol = "#7e383d" if all_ko else "#387582"
                bgcol = "rgba(42, 18, 22, 190)" if all_ko else "rgba(14, 26, 33, 210)"
                chip.setStyleSheet(f"QFrame {{ background: {bgcol}; border: 1px solid {bcol}; border-radius: 5px; }}")
                cl = QHBoxLayout(chip)
                cl.setContentsMargins(6, 3, 8, 3)
                cl.setSpacing(6)
                cl.addWidget(_make_monster_portrait_label(bid, nm, width=30, height=20, ko=all_ko))
                short_nm = disp_nm if len(disp_nm) <= 22 else (disp_nm[:21] + "…")
                cnt_s = f" ×{cnt}" if cnt > 1 else ""
                e_dmg = int(fight.enemy_damage_taken.get(nm, 0))
                if all_ko:
                    tail = '<b style="color:#ff9b90;">KO</b>'
                elif ko_cnt > 0:
                    tail = f'<b style="color:#e8c772;">{cnt - ko_cnt}/{cnt}</b>'
                elif e_dmg > 0:
                    tail = f'<span style="color:#f0a875;">-{fmt_compact(e_dmg)}</span>'
                else:
                    tail = ""
                nm_col = "#9ca2a6" if all_ko else "#f2ece0"
                lbl = QLabel(
                    f'<b style="color:{nm_col};font-size:10px;">{html.escape(short_nm)}{cnt_s}</b>'
                )
                lbl.setTextFormat(Qt.RichText)
                lbl.setStyleSheet("background: transparent; border: none;")
                cl.addWidget(lbl, 1)
                if tail:
                    tlbl = QLabel(tail)
                    tlbl.setTextFormat(Qt.RichText)
                    tlbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                    cl.addWidget(tlbl, 0)
                self._enemies_lay.addWidget(chip, idx // 2, idx % 2)
            self._enemies_wrap.setVisible(bool(roster))

        # Current Turn Action
        turn = fight.current_turn
        t_idx = turn.number if turn is not None else max(1, fight.turns)
        self._turn_title.setText(tr("turn_lbl", idx=t_idx, total=max(t_idx, fight.turns)))
        if fight.last_turn_carry_s:
            self._turn_carry_pill.setText(f"+{int(fight.last_turn_carry_s)}s")
            self._turn_carry_pill.setVisible(True)
        else:
            self._turn_carry_pill.setVisible(False)

        t_dmg = turn.damage_dealt if turn else 0
        t_rec = turn.damage_taken if turn else 0
        t_heal = turn.healing if turn else 0
        t_arm = turn.armor if turn else 0
        t_crits = turn.crits if turn else 0
        t_casts = turn.casts if turn else 0
        t_cpct = int(round((t_crits * 100) / t_casts)) if t_casts else 0

        self._tk_dmg[2].setText(fmt_int(t_dmg))
        self._tk_rec[2].setText(fmt_int(t_rec))
        sup_txt = f"{fmt_int(t_heal)}" + (
            f' <span style="color:#52c7b0;font-size:11px;">+{fmt_int(t_arm)}</span>' if t_arm > 0 else ""
        )
        self._tk_sup[2].setText(sup_txt)
        self._tk_crit[2].setText(
            f'{t_crits}/{t_casts} <span style="color:#9eb0b8;font-size:11px;">({t_cpct}%)</span>'
        )

        # Spells Cast THIS Turn Only
        t_spells = list(turn.spells.items()) if turn else []
        t_spells.sort(key=lambda kv: (kv[1].damage, kv[1].uses), reverse=True)
        ssig = (
            t_idx,
            get_language(),
            tuple((sn, sp.uses, sp.crits, sp.damage, sp.dominant_element()) for sn, sp in t_spells[:6]),
        )
        if ssig != self._spells_sig:
            self._spells_sig = ssig
            _clear_layout(self._turn_spells_lay)
            if not t_spells:
                emp = QLabel(tr("live_no_turn_casts"))
                emp.setAlignment(Qt.AlignCenter)
                emp.setStyleSheet(
                    "color: #748690; font-size: 10px; background: transparent; border: none; padding: 14px;"
                )
                self._turn_spells_lay.addWidget(emp)
            else:
                max_sd = max((sp.damage for _, sp in t_spells), default=0)
                for sn, sp in t_spells[:6]:
                    disp = spell_display_name(sn, lang=get_language())
                    ecol = _element_color(sp.dominant_element()) if sp.damage > 0 else "#a8b8c0"
                    row_w = QWidget()
                    row_w.setStyleSheet("background: transparent; border: none;")
                    rl = QVBoxLayout(row_w)
                    rl.setContentsMargins(0, 1, 0, 1)
                    rl.setSpacing(2)
                    top = QHBoxLayout()
                    top.setContentsMargins(0, 0, 0, 0)
                    top.setSpacing(6)
                    spm = load_spell_qpixmap(disp, 18)
                    if spm is not None and not spm.isNull():
                        il = QLabel()
                        il.setFixedSize(18, 18)
                        il.setPixmap(spm)
                        il.setStyleSheet("background: transparent; border: none;")
                        top.addWidget(il)
                    nl = QLabel(f'<b style="color:#f0eadb;">{html.escape(disp)}</b>')
                    nl.setTextFormat(Qt.RichText)
                    nl.setStyleSheet("font-size: 11px; background: transparent; border: none;")
                    top.addWidget(nl, 1)
                    crit_tag = f' · <b style="color:#f5d378;">★{sp.crits}</b>' if sp.crits > 0 else ""
                    ul = QLabel(
                        f'<span style="color:#93a6b0;">×{max(1, sp.uses)}{crit_tag}</span>'
                    )
                    ul.setTextFormat(Qt.RichText)
                    ul.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                    top.addWidget(ul)
                    dl = QLabel(
                        f'<b style="color:{ecol};">{fmt_int(sp.damage)}</b>'
                        if sp.damage > 0
                        else '<span style="color:#6d7f8a;">—</span>'
                    )
                    dl.setTextFormat(Qt.RichText)
                    dl.setMinimumWidth(52)
                    dl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    dl.setStyleSheet("font-size: 11px; background: transparent; border: none;")
                    top.addWidget(dl)
                    rl.addLayout(top)
                    if max_sd > 0 and sp.damage > 0:
                        bar = QProgressBar()
                        bar.setRange(0, max_sd)
                        bar.setValue(sp.damage)
                        bar.setTextVisible(False)
                        bar.setFixedHeight(3)
                        bar.setStyleSheet(
                            "QProgressBar { background: rgba(25, 31, 40, 180); border: none; border-radius: 1px; }"
                            f"QProgressBar::chunk {{ background: {ecol}; border-radius: 1px; }}"
                        )
                        rl.addWidget(bar)
                    self._turn_spells_lay.addWidget(row_w)

        # Live Control / Debuffs Strip
        ctrl_html = _render_control_mods_html(fight)
        self._ctrl_lbl.setText(ctrl_html)
        self._ctrl_frame.setVisible(bool(ctrl_html))

        # Live Party Tactical Snapshot
        members = fight.party_ranking()
        psig = (
            get_language(),
            tuple(
                (m.name, m.breed_id, m.is_local_player, m.ko, m.damage_taken, m.healing_received, m.armor)
                for m in members[:6]
            ),
        )
        if psig != self._party_sig:
            self._party_sig = psig
            _clear_layout(self._party_lay)
            if not members:
                ep = QLabel(tr("party_no_allies"))
                ep.setAlignment(Qt.AlignCenter)
                ep.setStyleSheet("color: #748690; font-size: 10px; background: transparent; border: none; padding: 10px;")
                self._party_lay.addWidget(ep)
            else:
                for m in members[:6]:
                    needs_heal = (not m.ko) and m.damage_taken > 0 and m.healing_received == 0
                    bdr = "#a8444b" if m.ko else ("#c98c46" if needs_heal else "rgba(74, 86, 100, 110)")
                    bg = "rgba(44, 18, 22, 185)" if m.ko else "rgba(12, 16, 22, 185)"
                    card = QFrame()
                    card.setStyleSheet(f"QFrame {{ background: {bg}; border: 1px solid {bdr}; border-radius: 6px; }}")
                    cl = QHBoxLayout(card)
                    cl.setContentsMargins(8, 6, 8, 6)
                    cl.setSpacing(8)
                    b_img = load_breed_icon(m.breed_id) if m.breed_id else None
                    bpm = (
                        pil_to_qpixmap(b_img).scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        if b_img is not None
                        else load_game_qpixmap("battle", 16, "#9ed0d8")
                    )
                    if bpm is not None and not bpm.isNull():
                        il = QLabel()
                        il.setFixedSize(22, 22)
                        il.setAlignment(Qt.AlignCenter)
                        il.setPixmap(bpm)
                        il.setStyleSheet("background: transparent; border: none;")
                        cl.addWidget(il)
                    info_l = QVBoxLayout()
                    info_l.setContentsMargins(0, 0, 0, 0)
                    info_l.setSpacing(1)
                    cls_s = f' <span style="color:#8396a0;font-size:9px;">({html.escape(breed_name(m.breed_id))})</span>' if m.breed_id else ""
                    nm_col = "#f6e296" if m.is_local_player else "#e8e2d4"
                    n_lbl = QLabel(f'<b style="color:{nm_col};">{html.escape(m.name)}</b>{cls_s}')
                    n_lbl.setTextFormat(Qt.RichText)
                    n_lbl.setStyleSheet("font-size: 11px; background: transparent; border: none;")
                    info_l.addWidget(n_lbl)
                    vitals = []
                    if m.damage_taken > 0:
                        vitals.append(f'<span style="color:#e0767e;">-{fmt_compact(m.damage_taken)}</span>')
                    if m.armor > 0:
                        vitals.append(f'<span style="color:#52c7b0;">+{fmt_compact(m.armor)} arm</span>')
                    if m.healing_received > 0:
                        vitals.append(f'<span style="color:#84d974;">+{fmt_compact(m.healing_received)}</span>')
                    v_lbl = QLabel(" · ".join(vitals) if vitals else '<span style="color:#738690;">—</span>')
                    v_lbl.setTextFormat(Qt.RichText)
                    v_lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                    info_l.addWidget(v_lbl)
                    cl.addLayout(info_l, 1)
                    if m.ko:
                        badge = QLabel("K.O.")
                        badge.setStyleSheet(
                            "color: #ffd0d4; background: rgba(130, 36, 42, 220); border: 1px solid #e06c75; "
                            "border-radius: 4px; padding: 1px 6px; font-size: 9px; font-weight: bold;"
                        )
                        cl.addWidget(badge, 0)
                    elif needs_heal:
                        badge = QLabel("⚠")
                        badge.setToolTip(tr("party_need_heal"))
                        badge.setStyleSheet(
                            "color: #ffe2a8; background: rgba(112, 68, 22, 220); border: 1px solid #e0a652; "
                            "border-radius: 4px; padding: 1px 6px; font-size: 9px; font-weight: bold;"
                        )
                        cl.addWidget(badge, 0)
                    self._party_lay.addWidget(card)

        # Recent Incoming Danger Feed (last 3 hits received)
        hits = list(reversed(fight.last_hits_taken[-3:]))
        dsig = (get_language(), tuple(hits))
        if dsig != self._danger_sig:
            self._danger_sig = dsig
            _clear_layout(self._danger_lay)
            if not hits:
                ed = QLabel(tr("no_dmg_taken"))
                ed.setStyleSheet("color: #748690; font-size: 10px; background: transparent; border: none;")
                self._danger_lay.addWidget(ed)
            else:
                for amt, src, ek, clk in hits:
                    hrow = QHBoxLayout()
                    hrow.setContentsMargins(0, 0, 0, 0)
                    hrow.setSpacing(6)
                    enemy_nm = src.split(" · ", 1)[0].strip() if src else ""
                    bid = fight.enemy_breeds.get(enemy_nm)
                    hrow.addWidget(_make_monster_portrait_label(bid, enemy_nm, width=24, height=16))
                    disp_src = localized_source_label(src, fight.enemy_breeds) if src else "—"
                    slbl = QLabel(html.escape(disp_src))
                    slbl.setStyleSheet("color: #dfd6d2; font-size: 10px; background: transparent; border: none;")
                    hrow.addWidget(slbl, 1)
                    dlbl = QLabel(_format_damage_html(f"-{fmt_int(amt)}", ek, show_light_badge=False))
                    dlbl.setTextFormat(Qt.RichText)
                    dlbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                    hrow.addWidget(dlbl, 0)
                    if clk:
                        clbl = QLabel(clk)
                        clbl.setStyleSheet("color: #7a8a94; font-size: 9px; background: transparent; border: none;")
                        hrow.addWidget(clbl, 0)
                    self._danger_lay.addLayout(hrow)


class FightDetailView(QWidget):
    """Reusable detailed fight breakdown widget supporting both compact vertical and 16:9 landscape."""

    def __init__(
        self,
        show_session_compare: bool = False,
        section: str = "all",
        landscape: bool = False,
        on_export_png: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.show_session_compare = show_session_compare
        self._section = section
        self._landscape = bool(landscape and section == "all")
        self._insp_idx = 0
        self._view_mode = "summary"  # "live" | "summary"
        self._last_auto_active: bool | None = None
        self._last_records: dict[str, Any] | None = None
        self._last_session_ref: SessionStats | None = None
        self._last_now_wall: float = 0.0
        self.export_png_btn: QPushButton | None = None
        self._elem_bar: _ElementBarWidget | None = None
        self._quick_strip_lbl: QLabel | None = None
        self._insp_stack: QStackedWidget | None = None
        self._btn_insp_turns: QPushButton | None = None
        self._btn_insp_details: QPushButton | None = None
        self._btn_insp_rewards: QPushButton | None = None
        self._view_stack: QStackedWidget | None = None
        self.live_stage: _LiveTacticalStage | None = None
        self.btn_mode_live: QPushButton | None = None
        self.btn_mode_summary: QPushButton | None = None
        self._last_fight_ref: FightStats | None = None
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(7 if self._landscape else 5)

        hidden_bin = QWidget(self)
        hidden_bin.hide()
        hb_lay = QVBoxLayout(hidden_bin)

        # Shared widgets (created once, arranged cleanly per landscape vs compact vertical mode)
        self.title_lbl = QLabel(tr("no_combat_selected"))
        self.title_lbl.setStyleSheet(
            "color: #f0eadc; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        self.clock_lbl = QLabel("")
        self.clock_lbl.setStyleSheet(
            "color: #82949e; font-size: 10px; background: transparent; border: none;"
        )
        self.sub_lbl = QLabel(tr("start_combat_hint"))
        self.sub_lbl.setWordWrap(True)
        self.sub_lbl.setStyleSheet(
            "color: #9eb0b8; font-size: 10px; background: transparent; border: none;"
        )
        self.enemy_strip_widget = QWidget()
        self.enemy_strip_widget.setStyleSheet("background: transparent;")
        self.enemy_strip_layout = QGridLayout(self.enemy_strip_widget)
        self.enemy_strip_layout.setContentsMargins(0, 2, 0, 0)
        self.enemy_strip_layout.setSpacing(5)
        self.enemy_strip_widget.setVisible(False)
        self._enemy_strip_sig: Any = None
        self._autopsy_sig: Any = None

        kpi_w = QWidget()
        kpi_w.setStyleSheet("background: transparent;")
        kpi_row = QHBoxLayout(kpi_w)
        kpi_row.setContentsMargins(0, 0, 0, 0)
        kpi_row.setSpacing(7 if self._landscape else 5)
        t_dmg, self.dmg_val, self.dmg_sub = _make_kpi_tile("kpi_dmg_total", "#2fa8b8", icon_name="damage")
        t_dps, self.dps_val, self.dps_sub = _make_kpi_tile("kpi_dps", "#35a7d8", icon_name="sword", icon_tint="#35a7d8")
        t_best, self.best_val, self.best_sub = _make_kpi_tile("kpi_best_hit", "#e8d189", icon_name="crit")
        for tile in (t_dmg, t_dps, t_best):
            if self._landscape:
                tile.setMinimumHeight(74)
            kpi_row.addWidget(tile, 1)

        self.turn_card = TurnCardWidget()

        cmb_panel = QFrame()
        cmb_panel.setStyleSheet("background: transparent; border: none;" if self._landscape else _PANEL_QSS)
        cmb_grid = QGridLayout(cmb_panel)
        cmb_grid.setContentsMargins(4 if self._landscape else 8, 4 if self._landscape else 6, 4 if self._landscape else 8, 6)
        cmb_grid.setHorizontalSpacing(14 if self._landscape else 10)
        cmb_grid.setVerticalSpacing(7 if self._landscape else 3)

        self.taken_val = _make_stat_pair(cmb_grid, 0, 0, "stat_dmg_taken", "#c94f59", icon_name="hp")
        self.heal_val = _make_stat_pair(cmb_grid, 0, 1, "stat_heals", "#7ab839", icon_name="heal")
        self.armor_val = _make_stat_pair(cmb_grid, 1, 0, "stat_armor", "#3bb89e", icon_name="armor")
        self.kills_val = _make_stat_pair(cmb_grid, 1, 1, "stat_kills", "#e5b55c", icon_name="skull", icon_tint="#e5b55c")
        self.crit_val = _make_stat_pair(cmb_grid, 2, 0, "stat_crits", "#d8b35a", icon_name="crit")
        self.parry_val = _make_stat_pair(cmb_grid, 2, 1, "stat_block", "#7ab839", icon_name="block")

        self.elem_lbl = QLabel()
        self.elem_lbl.setWordWrap(True)
        self.elem_lbl.setTextFormat(Qt.RichText)
        self.elem_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")

        spell_box, self.spell_rows_layout = _create_spell_table_widget(
            158 if self._landscape else (128 if show_session_compare else 108)
        )
        if section == "all":
            spell_box.setMinimumHeight(
                162 if self._landscape else (136 if show_session_compare else 112)
            )

        rew_panel = QFrame()
        rew_panel.setStyleSheet("background: transparent; border: none;" if self._landscape else _PANEL_QSS)
        rew_grid = QGridLayout(rew_panel)
        rew_grid.setContentsMargins(4 if self._landscape else 8, 6, 4 if self._landscape else 8, 6)
        rew_grid.setHorizontalSpacing(14 if self._landscape else 10)
        rew_grid.setVerticalSpacing(8 if self._landscape else 5)

        if show_session_compare:
            self.rew_xp_fight = _make_stat_pair(rew_grid, 0, 0, "rew_xp_fight", "#7ab839", icon_name="xp", icon_tint="#7ab839")
            self.rew_xp_ses = _make_stat_pair(rew_grid, 0, 1, "rew_xp_ses", "#7ab839", icon_name="xp", icon_tint="#7ab839")
            self.rew_next_lvl = _make_stat_pair(rew_grid, 1, 0, "rew_next_lvl", "#35a7d8", icon_name="timeline", icon_tint="#35a7d8")
            self.rew_lvl_up = _make_stat_pair(rew_grid, 1, 1, "rew_lvl_up", "#e5c86b", icon_name="flag", icon_tint="#e5c86b")
            self.rew_kamas_fight = _make_stat_pair(rew_grid, 2, 0, "rew_kamas_fight", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
            self.rew_kamas_ses = _make_stat_pair(rew_grid, 2, 1, "rew_kamas_ses", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
            self.rew_chal_fight = _make_stat_pair(rew_grid, 3, 0, "rew_chal_fight", "#b8c9d1", icon_name="trophy", icon_tint="#b8c9d1")
            self.rew_chal_ses = _make_stat_pair(rew_grid, 3, 1, "rew_chal_ses", "#b8c9d1", icon_name="trophy", icon_tint="#b8c9d1")
            self.rew_drop_fight = _make_stat_pair(rew_grid, 4, 0, "rew_drop_fight", "#9be0b0", icon_name="collect", icon_tint="#9be0b0")
            self.rew_drop_ses = _make_stat_pair(rew_grid, 4, 1, "rew_drop_ses", "#9be0b0", icon_name="collect", icon_tint="#9be0b0")
        else:
            self.rew_xp_fight = _make_stat_pair(rew_grid, 0, 0, "rew_xp_fight", "#7ab839", icon_name="xp", icon_tint="#7ab839")
            self.rew_lvl_up = _make_stat_pair(rew_grid, 0, 1, "rew_lvl_up", "#e5c86b", icon_name="flag", icon_tint="#e5c86b")
            self.rew_kamas_fight = _make_stat_pair(rew_grid, 1, 0, "rew_kamas_fight", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
            self.rew_chal_fight = _make_stat_pair(rew_grid, 1, 1, "rew_chal", "#b8c9d1", icon_name="trophy", icon_tint="#b8c9d1")
            self.rew_quests_fight = _make_stat_pair(rew_grid, 2, 0, "rew_quests", "#d8b35a", icon_name="book", icon_tint="#d8b35a")
            self.rew_drop_fight = _make_stat_pair(rew_grid, 2, 1, "rew_drop", "#9be0b0", icon_name="collect", icon_tint="#9be0b0")

        self.rew_extra_lbl = QLabel("")
        self.rew_extra_lbl.setWordWrap(True)
        self.rew_extra_lbl.setStyleSheet(
            "color: #9be0b0; font-size: 10px; background: transparent; border: none; padding-top: 4px;"
        )
        self.rew_extra_lbl.setVisible(False)
        next_row = 5 if show_session_compare else 3
        rew_grid.addWidget(self.rew_extra_lbl, next_row, 0, 1, 4)

        self.autopsy_panel = QFrame()
        self.autopsy_panel.setStyleSheet(
            "QFrame { background: rgba(12, 16, 22, 165); border: 1px solid rgba(74, 84, 98, 95); border-radius: 6px; }"
            if self._landscape
            else _PANEL_QSS
        )
        ap_lay = QVBoxLayout(self.autopsy_panel)
        ap_lay.setContentsMargins(9, 7, 9, 7)
        ap_lay.setSpacing(4)
        self.autopsy_rows_layout = QVBoxLayout()
        self.autopsy_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.autopsy_rows_layout.setSpacing(4)
        ap_lay.addLayout(self.autopsy_rows_layout)
        self.autopsy_lbl = QLabel()
        self.autopsy_lbl.setWordWrap(True)
        self.autopsy_lbl.setTextFormat(Qt.RichText)
        self.autopsy_lbl.setStyleSheet(
            "font-size: 10px; background: transparent; border: none;"
        )
        ap_lay.addWidget(self.autopsy_lbl)

        self.control_panel = QFrame()
        self.control_panel.setStyleSheet(
            "QFrame { background: rgba(20, 26, 35, 200); border: 1px solid rgba(98, 126, 150, 110); "
            "border-left: 3px solid #6ec7d8; border-radius: 5px; }"
            if self._landscape
            else _PANEL_QSS
        )
        cp_lay = QVBoxLayout(self.control_panel)
        cp_lay.setContentsMargins(9, 5, 9, 5)
        cp_lay.setSpacing(2)
        self.control_lbl = QLabel("")
        self.control_lbl.setWordWrap(True)
        self.control_lbl.setTextFormat(Qt.RichText)
        self.control_lbl.setStyleSheet(
            "font-size: 10px; background: transparent; border: none;"
        )
        cp_lay.addWidget(self.control_lbl)
        self.control_header: QLabel | None = None
        self.autopsy_header: QLabel | None = None

        if self._landscape:
            summary_page = QWidget()
            summary_page.setStyleSheet("background: transparent;")
            sum_lay = QVBoxLayout(summary_page)
            sum_lay.setContentsMargins(0, 0, 0, 0)
            sum_lay.setSpacing(8)

            # --- LEVEL 1: Unified Airy Combat Hero Card (Status + Enemies + Element Bar | 3 Hero KPIs) ---
            hero_card = QFrame()
            hero_card.setObjectName("combatHeroCard")
            hero_card.setStyleSheet(
                "QFrame#combatHeroCard { "
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                "stop:0 rgba(29, 34, 43, 232), stop:1 rgba(18, 22, 29, 240)); "
                "border: 1px solid rgba(88, 98, 114, 120); border-radius: 8px; }"
            )
            hero_lay = QHBoxLayout(hero_card)
            hero_lay.setContentsMargins(12, 10, 12, 10)
            hero_lay.setSpacing(14)

            hero_left = QVBoxLayout()
            hero_left.setContentsMargins(0, 0, 0, 0)
            hero_left.setSpacing(6)

            meta_row = QHBoxLayout()
            meta_row.setContentsMargins(0, 0, 0, 0)
            meta_row.setSpacing(8)
            meta_row.addWidget(self.title_lbl, 0)
            meta_row.addWidget(self.sub_lbl, 1)
            meta_row.addWidget(self.clock_lbl, 0)
            if on_export_png is not None:
                self.export_png_btn = _bind_i18n(
                    QPushButton(tr("btn_export_png")),
                    "btn_export_png",
                    tip_key="btn_export_png_tip",
                )
                self.export_png_btn.setCursor(Qt.PointingHandCursor)
                self.export_png_btn.setFixedHeight(21)
                self.export_png_btn.setMaximumWidth(112)
                self.export_png_btn.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
                self.export_png_btn.setStyleSheet(
                    "QPushButton { background: rgba(98, 86, 56, 215); color: #fff6dc; "
                    "border: 1px solid #d9be76; border-radius: 4px; font-size: 9px; font-weight: bold; padding: 0px 9px; }"
                    "QPushButton:hover { background: rgba(128, 112, 72, 240); border-color: #f6e296; }"
                )
                self.export_png_btn.clicked.connect(on_export_png)
                meta_row.addWidget(self.export_png_btn, 0)
            hero_left.addLayout(meta_row)
            hero_left.addWidget(self.enemy_strip_widget)

            self._elem_bar = _ElementBarWidget()
            hero_left.addWidget(self._elem_bar)
            hero_left.addWidget(self.elem_lbl)

            hero_lay.addLayout(hero_left, 12)
            hero_lay.addWidget(kpi_w, 10, Qt.AlignVCenter)
            sum_lay.addWidget(hero_card, 0)

            # --- LEVEL 2: Balanced 2-Column Body (Spells + Quick Strip | Tabbed Combat Inspector) ---
            cols = QHBoxLayout()
            cols.setContentsMargins(0, 0, 0, 0)
            cols.setSpacing(12)

            left_col = QVBoxLayout()
            left_col.setContentsMargins(0, 0, 0, 0)
            left_col.setSpacing(7)

            sp_hdr = _bind_i18n(QLabel(tr("sec_spells").upper()), "sec_spells", upper=True)
            sp_hdr.setStyleSheet(
                "color: #8ca0aa; font-size: 9px; font-weight: bold; letter-spacing: 1px; "
                "background: transparent; border: none; padding-left: 2px;"
            )
            left_col.addWidget(sp_hdr)
            spell_box.setStyleSheet(
                "QFrame { background: rgba(15, 19, 25, 200); "
                "border: 1px solid rgba(70, 82, 96, 105); border-radius: 7px; }"
            )
            left_col.addWidget(spell_box, 1)

            quick_frame = QFrame()
            quick_frame.setStyleSheet(
                "QFrame { background: rgba(15, 19, 25, 185); "
                "border: 1px solid rgba(68, 78, 92, 95); border-radius: 6px; }"
            )
            qf_lay = QHBoxLayout(quick_frame)
            qf_lay.setContentsMargins(10, 5, 10, 5)
            self._quick_strip_lbl = QLabel("")
            self._quick_strip_lbl.setTextFormat(Qt.RichText)
            self._quick_strip_lbl.setWordWrap(True)
            self._quick_strip_lbl.setStyleSheet(
                "color: #cfd9df; font-size: 10px; background: transparent; border: none;"
            )
            qf_lay.addWidget(self._quick_strip_lbl, 1)
            left_col.addWidget(quick_frame, 0)

            self.control_panel.setVisible(False)
            left_col.addWidget(self.control_panel, 0)

            # Right Column: Tabbed Inspector [Turnos | Autopsia y Detalles | Recompensas]
            insp_frame = QFrame()
            insp_frame.setObjectName("combatInspectorCard")
            insp_frame.setStyleSheet(
                "QFrame#combatInspectorCard { background: rgba(17, 21, 28, 215); "
                "border: 1px solid rgba(72, 84, 98, 115); border-radius: 8px; }"
            )
            insp_lay = QVBoxLayout(insp_frame)
            insp_lay.setContentsMargins(10, 9, 10, 9)
            insp_lay.setSpacing(8)

            tab_bar = QHBoxLayout()
            tab_bar.setContentsMargins(0, 0, 0, 0)
            tab_bar.setSpacing(5)
            self._btn_insp_turns = QPushButton(tr("combat_tab_turns"))
            self._btn_insp_details = QPushButton(tr("combat_tab_details"))
            self._btn_insp_rewards = QPushButton(tr("sec_rewards"))
            for idx, (btn, ico_nm) in enumerate(
                (
                    (self._btn_insp_turns, "hourglass"),
                    (self._btn_insp_details, "hp"),
                    (self._btn_insp_rewards, "trophy"),
                )
            ):
                btn.setCursor(Qt.PointingHandCursor)
                btn.setFixedHeight(24)
                pm = load_game_qpixmap(ico_nm, 11, "#e8d189")
                if pm is not None and not pm.isNull():
                    btn.setIcon(QIcon(pm))
                    btn.setIconSize(pm.size())
                btn.clicked.connect(lambda _c=False, i=idx: self._set_insp_tab(i))
                tab_bar.addWidget(btn)
            tab_bar.addStretch(1)
            insp_lay.addLayout(tab_bar)

            # Divider hairline under inspector tabs
            insp_sep = QFrame()
            insp_sep.setFixedHeight(1)
            insp_sep.setStyleSheet("background: rgba(74, 84, 98, 110); border: none;")
            insp_lay.addWidget(insp_sep)

            self._insp_stack = QStackedWidget()
            self._insp_stack.setStyleSheet("background: transparent;")

            # Page 0: TurnCardWidget (borderless inside inspector card, top-anchored so header/pills stay tight)
            self.turn_card.setStyleSheet(
                "QFrame#turnCardRoot { background: transparent; border: none; }"
            )
            p_turns = QWidget()
            p_turns.setStyleSheet("background: transparent;")
            pt_l = QVBoxLayout(p_turns)
            pt_l.setContentsMargins(0, 0, 0, 0)
            pt_l.setSpacing(0)
            pt_l.addWidget(self.turn_card, 0)
            pt_l.addStretch(1)
            self._insp_stack.addWidget(p_turns)

            # Page 1: Combat Metrics + Incoming Autopsy
            p_det = QWidget()
            p_det.setStyleSheet("background: transparent;")
            pd_l = QVBoxLayout(p_det)
            pd_l.setContentsMargins(2, 2, 2, 2)
            pd_l.setSpacing(9)
            pd_l.addWidget(cmb_panel)
            self.autopsy_header = _bind_i18n(
                QLabel(tr("sec_autopsy").upper()), "sec_autopsy", upper=True
            )
            self.autopsy_header.setStyleSheet(
                "color: #8ca0aa; font-size: 9px; font-weight: bold; letter-spacing: 0.8px; "
                "background: transparent; border: none; padding-top: 2px;"
            )
            pd_l.addWidget(self.autopsy_header)
            self.autopsy_panel.setVisible(True)
            pd_l.addWidget(self.autopsy_panel)
            pd_l.addStretch(1)
            self._insp_stack.addWidget(p_det)

            # Page 2: Combat & Session Rewards
            p_rew = QWidget()
            p_rew.setStyleSheet("background: transparent;")
            pr_l = QVBoxLayout(p_rew)
            pr_l.setContentsMargins(2, 2, 2, 2)
            pr_l.setSpacing(6)
            pr_l.addWidget(rew_panel)
            pr_l.addStretch(1)
            self._insp_stack.addWidget(p_rew)

            self._insp_stack.setCurrentIndex(0)
            self._sync_insp_tab_styles()
            insp_lay.addWidget(self._insp_stack, 1)

            cols.addLayout(left_col, 12)
            cols.addWidget(insp_frame, 10)
            sum_lay.addLayout(cols, 1)

            if self.show_session_compare:
                # Top compact mode switcher: [● En vivo | Resumen] (auto-switches on combat start/end)
                mode_row = QHBoxLayout()
                mode_row.setContentsMargins(0, 0, 0, 0)
                mode_row.setSpacing(6)
                self.btn_mode_live = QPushButton(f"● {tr('combat_mode_live')}")
                self.btn_mode_summary = QPushButton(tr("combat_mode_summary"))
                for btn, md, ico_nm in (
                    (self.btn_mode_live, "live", "battle"),
                    (self.btn_mode_summary, "summary", "book"),
                ):
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.setFixedHeight(23)
                    pm = load_game_qpixmap(ico_nm, 11, "#e8d189")
                    if pm is not None and not pm.isNull():
                        btn.setIcon(QIcon(pm))
                        btn.setIconSize(pm.size())
                    btn.clicked.connect(lambda _c=False, m=md: self.set_view_mode(m))
                    mode_row.addWidget(btn)
                mode_row.addStretch(1)
                outer.addLayout(mode_row)

                self._view_stack = QStackedWidget()
                self._view_stack.setStyleSheet("background: transparent;")
                self.live_stage = _LiveTacticalStage()
                self._view_stack.addWidget(summary_page)
                self._view_stack.addWidget(self.live_stage)
                self._view_stack.setCurrentWidget(summary_page)
                self._sync_mode_buttons()
                outer.addWidget(self._view_stack, 1)
            else:
                outer.addWidget(summary_page, 1)
        else:
            # --- COMPACT VERTICAL MODE (Detached overlays & History narrow pane) ---
            def place_block(
                w: QWidget,
                sec_key: str,
                header_title: str | None = None,
                stretch: int = 0,
            ) -> QLabel | None:
                hdr_lbl: QLabel | None = None
                if section == "all" or section == sec_key:
                    if header_title and section == "all":
                        hdr_lbl = _make_section_header(header_title)
                        outer.addWidget(hdr_lbl)
                    if section == "all":
                        w.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
                        outer.addWidget(w, 0)
                    else:
                        outer.addWidget(w, stretch)
                else:
                    hb_lay.addWidget(w)
                return hdr_lbl

            banner = QFrame()
            banner.setStyleSheet(_PANEL_QSS)
            b_layout = QVBoxLayout(banner)
            b_layout.setContentsMargins(8, 6, 8, 6)
            b_layout.setSpacing(2)
            b_top = QHBoxLayout()
            b_top.setSpacing(6)
            b_top.addWidget(self.title_lbl, 1)
            b_top.addWidget(self.clock_lbl)
            b_layout.addLayout(b_top)
            b_layout.addWidget(self.sub_lbl)
            b_layout.addWidget(self.enemy_strip_widget)
            place_block(banner, "kpi")
            place_block(kpi_w, "kpi")
            place_block(self.turn_card, "turn")
            place_block(cmb_panel, "stats", "sec_combat")

            elem_panel = QFrame()
            elem_panel.setStyleSheet(_PANEL_QSS)
            elem_layout = QVBoxLayout(elem_panel)
            elem_layout.setContentsMargins(8, 5, 8, 5)
            elem_layout.addWidget(self.elem_lbl)
            place_block(elem_panel, "elements", "sec_elements")
            place_block(spell_box, "spells", "sec_spells", stretch=1)
            place_block(rew_panel, "rewards", "sec_rewards")

            self.autopsy_header = place_block(self.autopsy_panel, "autopsy", "sec_autopsy")
            if self.autopsy_header is not None:
                self.autopsy_header.setVisible(False)
            self.autopsy_panel.setVisible(section == "autopsy")

            self.control_header = place_block(self.control_panel, "stats", "sec_control_mods")
            if self.control_header is not None:
                self.control_header.setVisible(False)
            self.control_panel.setVisible(False)

            if section not in ("all", "spells"):
                outer.addStretch()

    def view_mode(self) -> str:
        return self._view_mode

    def set_view_mode(self, mode: str) -> None:
        if self._view_stack is None or self.live_stage is None:
            return
        norm = "live" if mode == "live" else "summary"
        self._view_mode = norm
        self._view_stack.setCurrentIndex(1 if norm == "live" else 0)
        self._sync_mode_buttons()
        if norm == "live":
            self.live_stage.update_live(
                self._last_fight_ref,
                self._last_session_ref,
                self._last_now_wall,
                records=self._last_records,
                rebuild=True,
            )

    def _sync_mode_buttons(self) -> None:
        if self.btn_mode_live is None or self.btn_mode_summary is None:
            return
        is_live = self._view_mode == "live"
        self.btn_mode_live.setStyleSheet(_make_segmented_pill_css(is_live))
        self.btn_mode_summary.setStyleSheet(_make_segmented_pill_css(not is_live))

    def _set_insp_tab(self, idx: int) -> None:
        if self._insp_stack is None:
            return
        self._insp_idx = max(0, min(int(idx), 2))
        self._insp_stack.setCurrentIndex(self._insp_idx)
        self._sync_insp_tab_styles()

    def _sync_insp_tab_styles(self) -> None:
        if self._btn_insp_turns is None or self._btn_insp_details is None or self._btn_insp_rewards is None:
            return
        for idx, btn in enumerate(
            (self._btn_insp_turns, self._btn_insp_details, self._btn_insp_rewards)
        ):
            btn.setStyleSheet(_make_segmented_pill_css(idx == self._insp_idx))

    def refresh_language(self) -> None:
        if self.btn_mode_live is not None and self.btn_mode_summary is not None:
            self.btn_mode_live.setText(f"● {tr('combat_mode_live')}")
            self.btn_mode_summary.setText(tr("combat_mode_summary"))
        if self.live_stage is not None:
            self.live_stage.refresh_language()
        if self._btn_insp_turns is not None:
            f = self._last_fight_ref
            t_cnt = f.turns if f is not None else 0
            self._btn_insp_turns.setText(
                f"{tr('combat_tab_turns')} ({t_cnt})" if t_cnt > 0 else tr("combat_tab_turns")
            )
            self._btn_insp_details.setText(tr("combat_tab_details"))
            d_cnt = f.drops_count if f is not None else 0
            self._btn_insp_rewards.setText(
                f"{tr('sec_rewards')} ({d_cnt})" if d_cnt > 0 else tr("sec_rewards")
            )

    def _sync_enemy_strip(self, fight: FightStats | None) -> None:
        roster = fight.enemy_roster() if fight is not None else []
        cur_lang = get_language()
        sig = (cur_lang, tuple(roster))
        if sig == self._enemy_strip_sig:
            return
        self._enemy_strip_sig = sig
        _clear_layout(self.enemy_strip_layout)
        if not roster:
            self.enemy_strip_widget.setVisible(False)
            return
        for idx, (name, breed_id, cnt, ko_cnt) in enumerate(roster[:4]):
            all_ko = ko_cnt >= cnt
            disp_name = monster_display_name(name, breed_id=breed_id, lang=cur_lang)
            chip = QFrame()
            chip.setMinimumHeight(26)
            chip.setToolTip(disp_name)
            bcol = "#7e383d" if all_ko else "#2f6470"
            bgcol = "rgba(38, 18, 20, 190)" if all_ko else "rgba(13, 25, 31, 205)"
            chip.setStyleSheet(
                f"QFrame {{ background: {bgcol}; border: 1px solid {bcol}; border-radius: 4px; }}"
            )
            cl = QHBoxLayout(chip)
            cl.setContentsMargins(4, 2, 5, 2)
            cl.setSpacing(4)
            cl.addWidget(
                _make_monster_portrait_label(breed_id, name, width=28, height=18, ko=all_ko)
            )
            max_nm = 24 if self._landscape else 15
            short_nm = disp_name if len(disp_name) <= max_nm else (disp_name[: max_nm - 1] + "…")
            count_tag = f" x{cnt}" if cnt > 1 else ""
            if all_ko:
                ko_tag = ' <span style="color:#ff9b90;font-weight:bold;">KO</span>'
            elif ko_cnt > 0:
                ko_tag = f' <span style="color:#e5b55c;">({cnt - ko_cnt}/{cnt})</span>'
            else:
                ko_tag = ""
            txt_col = "#9ca2a6" if all_ko else "#ece5d5"
            lbl = QLabel(
                f'<span style="color:{txt_col};font-size:9px;font-weight:bold;">'
                f'{html.escape(short_nm)}{count_tag}</span>{ko_tag}'
            )
            lbl.setTextFormat(Qt.RichText)
            lbl.setStyleSheet("background: transparent; border: none;")
            cl.addWidget(lbl, 1)
            self.enemy_strip_layout.addWidget(chip, idx // 2, idx % 2)
        self.enemy_strip_widget.setVisible(True)

    def _sync_autopsy_rows(self, fight: FightStats | None) -> None:
        if fight is None or fight.damage_taken <= 0 or not fight.incoming_by_source:
            if self._autopsy_sig is not None:
                self._autopsy_sig = None
                _clear_layout(self.autopsy_rows_layout)
            return
        ordered = sorted(
            fight.incoming_by_source.items(),
            key=lambda kv: kv[1].damage,
            reverse=True,
        )[:4]
        cur_lang = get_language()
        sig = (
            cur_lang,
            tuple((src, sp.damage, sp.hits, sp.dominant_element()) for src, sp in ordered),
        )
        if sig == self._autopsy_sig:
            return
        self._autopsy_sig = sig
        _clear_layout(self.autopsy_rows_layout)
        for src, sp in ordered:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(5)
            enemy_name = src.split(" · ", 1)[0].strip()
            breed_id = fight.enemy_breeds.get(enemy_name)
            row.addWidget(_make_monster_portrait_label(breed_id, enemy_name, width=28, height=17))
            dom = sp.dominant_element()
            dmg_html = _format_damage_html(fmt_int(sp.damage), dom)
            disp_src = localized_source_label(src, fight.enemy_breeds, lang=cur_lang)
            lbl = QLabel(
                f'<span style="color:#e5d8d5;">{html.escape(disp_src)}</span> '
                f'<span style="color:#8fa0a8;">({sp.hits}x)</span>: {dmg_html}'
            )
            lbl.setTextFormat(Qt.RichText)
            lbl.setWordWrap(True)
            lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
            row.addWidget(lbl, 1)
            self.autopsy_rows_layout.addLayout(row)

    def update_fight(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        rebuild_lists: bool,
        now_wall: float,
        records: dict[str, Any] | None = None,
    ) -> None:
        """Refresh fight labels, auto-switching between Live Tactical and Post-Combat Summary."""
        self._last_fight_ref = fight
        self._last_session_ref = session
        self._last_now_wall = now_wall
        if records is not None:
            self._last_records = records
        if self._view_stack is not None and self.live_stage is not None:
            is_active = bool(fight is not None and fight.active)
            if self._last_auto_active is None or is_active != self._last_auto_active:
                self._last_auto_active = is_active
                self._view_mode = "live" if is_active else "summary"
                self._view_stack.setCurrentIndex(1 if is_active else 0)
                self._sync_mode_buttons()
            if self._view_mode == "live" or rebuild_lists:
                self.live_stage.update_live(
                    fight, session, now_wall, records=self._last_records, rebuild=rebuild_lists
                )
        self.turn_card.update_turn(fight)
        self._sync_enemy_strip(fight)
        self._sync_autopsy_rows(fight)
        if fight is None:
            self.title_lbl.setText(tr("no_combat_selected"))
            self.title_lbl.setStyleSheet(
                "color: #c7cfd4; font-size: 11px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            self.clock_lbl.setText("")
            self.sub_lbl.setText(tr("start_combat_hint"))
            for lbl in (
                self.dmg_val,
                self.dps_val,
                self.taken_val,
                self.heal_val,
                self.armor_val,
                self.kills_val,
                self.crit_val,
                self.parry_val,
                self.best_val,
            ):
                lbl.setText("—")
            self.dmg_sub.setText("0")
            self.dps_sub.setText("0s · 0t")
            self.best_sub.setText("—")
            self.elem_lbl.setText(_render_elements_html({}, 0))
            if self._elem_bar is not None:
                self._elem_bar.set_elements({}, 0)
            self.autopsy_lbl.setText(_render_autopsy_html(None))
            if self.autopsy_header is not None:
                self.autopsy_header.setVisible(self._landscape)
            self.autopsy_panel.setVisible(self._landscape or self._section == "autopsy")
            if self.control_header is not None:
                self.control_header.setVisible(False)
            self.control_panel.setVisible(False)
            if self._quick_strip_lbl is not None:
                self._quick_strip_lbl.setText(
                    f'<span style="color:#788994;">{html.escape(tr("start_combat_hint"))}</span>'
                )
            if rebuild_lists:
                _populate_spell_table(self.spell_rows_layout, {}, 0)
        else:
            dur = fight.duration(now_wall if fight.active else None)
            dps = fight.dps(now_wall if fight.active else None)
            if fight.active:
                status_txt = tr("in_progress")
                status_col = "#e5b55c"
                pill_bg = "rgba(62, 48, 22, 220)"
                num_prefix = f"#{session.fights + 1} · " if session else ""
            elif fight.player_ko:
                status_txt = tr("defeat")
                status_col = "#e0767e"
                pill_bg = "rgba(64, 24, 28, 220)"
                num_prefix = f"#{fight.number} · " if fight.number else ""
            else:
                status_txt = tr("victory")
                status_col = "#84d974"
                pill_bg = "rgba(24, 52, 32, 220)"
                num_prefix = f"#{fight.number} · " if fight.number else ""

            self.title_lbl.setText(f"{num_prefix}{status_txt}")
            if self._landscape:
                self.title_lbl.setStyleSheet(
                    f"color: {status_col}; font-size: 11px; font-weight: bold; "
                    f"background: {pill_bg}; border: 1px solid {status_col}; "
                    "border-radius: 4px; padding: 2px 8px;"
                )
            else:
                self.title_lbl.setStyleSheet(
                    f"color: {status_col}; font-size: 11px; font-weight: bold; "
                    "background: transparent; border: none;"
                )
            self.clock_lbl.setText(fight.start_clock)
            has_enemy_chips = self._landscape and self.enemy_strip_widget.isVisible()
            loc_enemies = localized_enemy_summary(fight)
            if fight.active and fight.placement_phase:
                self.sub_lbl.setText(
                    f"⏳ {tr('status_placement')} · {fight.turns}t"
                    if has_enemy_chips
                    else f"{loc_enemies}  ·  ⏳ {tr('status_placement')} · {fight.turns}t"
                )
            else:
                self.sub_lbl.setText(
                    f"⏱ {fmt_duration(dur)} · {fight.turns} {tr('turns_word')}"
                    if has_enemy_chips
                    else f"{loc_enemies}  ·  ⏱ {fmt_duration(dur)} · {fight.turns} {tr('turns_word')}"
                )

            dom = fight.dominant_element()
            self.dmg_val.setText(
                _format_damage_html(fmt_int(fight.damage_dealt), dom, show_light_badge=False)
            )
            self.dmg_sub.setText(
                _element_badge_html(dom, compact=True) if dom else f"{fight.hits}"
            )

            if fight.active and fight.placement_phase:
                self.dps_val.setText('<b style="color:#e5b55c;">0/s</b>')
                self.dps_sub.setText(f"⏳ {tr('timer_placement')} · {fight.turns}t")
            else:
                self.dps_val.setText(f'<b style="color:#35a7d8;">{fmt_int(dps)}/s</b>')
                self.dps_sub.setText(f"⏱ {fmt_duration(dur)} · {fight.turns}t")

            if fight.best_hit[0] > 0:
                self.best_val.setText(
                    _format_damage_html(
                        fmt_int(fight.best_hit[0]),
                        fight.best_hit_element,
                        show_light_badge=False,
                    )
                )
                b_elem = (
                    f" {_element_badge_html(fight.best_hit_element, compact=True)}"
                    if fight.best_hit_element.startswith("Luz")
                    else ""
                )
                self.best_sub.setText(f"{html.escape(spell_display_name(fight.best_hit[1]))}{b_elem}")
            else:
                self.best_val.setText("—")
                self.best_sub.setText("—")

            self.taken_val.setText(fmt_int(fight.damage_taken))
            self.heal_val.setText(fmt_int(fight.healing))
            self.armor_val.setText(fmt_int(fight.armor))
            self.kills_val.setText(str(fight.kills))
            crit_pct = int(round((fight.crits * 100) / fight.casts)) if fight.casts else 0
            self.crit_val.setText(f"{fight.crits}/{fight.casts} ({crit_pct}%)")
            self.parry_val.setText(
                f"{fight.player_parries} {tr('rec_word').lower()} · "
                f"{fight.enemy_parries} {tr('enemies_short')}"
            )
            self.elem_lbl.setText(_render_elements_html(fight.by_element, fight.damage_dealt))
            if self._elem_bar is not None:
                self._elem_bar.set_elements(fight.by_element, fight.damage_dealt)

            if self._quick_strip_lbl is not None:
                sep = '  <span style="color:#4a5460;">·</span>  '
                parts = [
                    f'<span style="color:#8ea0aa;">{html.escape(tr("rec_word"))}</span> <b style="color:#e0767e;">{fmt_int(fight.damage_taken)}</b>',
                    f'<span style="color:#8ea0aa;">{html.escape(tr("stat_heals"))}</span> <b style="color:#84d974;">{fmt_int(fight.healing)}</b>',
                    f'<span style="color:#8ea0aa;">{html.escape(tr("stat_armor"))}</span> <b style="color:#52c7b0;">{fmt_int(fight.armor)}</b>',
                    f'<span style="color:#8ea0aa;">{html.escape(tr("col_crit"))}</span> <b style="color:#e8c772;">{fight.crits}/{fight.casts} ({crit_pct}%)</b>',
                    f'<span style="color:#8ea0aa;">{html.escape(tr("stat_kills"))}</span> <b style="color:#f0c272;">{fight.kills}</b>',
                ]
                if fight.xp > 0:
                    parts.append(
                        f'<span style="color:#8ea0aa;">XP</span> <b style="color:#8ce88a;">+{fmt_compact(fight.xp)}</b>'
                    )
                self._quick_strip_lbl.setText(sep.join(parts))

            if fight.last_hits_taken:
                tail = " · ".join(
                    _format_damage_html(f"-{fmt_int(amt)}", ek, show_light_badge=False)
                    for amt, _src, ek, _clk in fight.last_hits_taken[-3:]
                )
                prefix = tr("ko_hits") if fight.player_ko else tr("last_hits")
                self.autopsy_lbl.setText(f'<span style="color:#9eb0b8;">{html.escape(prefix)}</span>{tail}')
                self.autopsy_lbl.setVisible(True)
            elif fight.damage_taken <= 0:
                self.autopsy_lbl.setText(_render_autopsy_html(None))
                self.autopsy_lbl.setVisible(True)
            else:
                self.autopsy_lbl.setText(_render_autopsy_html(fight))
                self.autopsy_lbl.setVisible(False)
            has_inc = fight.damage_taken > 0 or bool(fight.incoming_by_source)
            if self.autopsy_header is not None:
                self.autopsy_header.setVisible(self._landscape or has_inc)
            self.autopsy_panel.setVisible(self._landscape or has_inc or self._section == "autopsy")

            ctrl_html = _render_control_mods_html(fight)
            has_ctrl = bool(ctrl_html)
            self.control_lbl.setText(ctrl_html)
            if self.control_header is not None:
                self.control_header.setVisible(has_ctrl)
            self.control_panel.setVisible(has_ctrl)
            if rebuild_lists:
                _populate_spell_table(
                    self.spell_rows_layout,
                    fight.spells,
                    fight.damage_dealt,
                    breed_id=fight.local_player_breed_id(),
                )

        if self._landscape:
            self.refresh_language()

        if self.show_session_compare and session is not None:
            f_xp = fight.xp if fight else 0
            f_k = fight.kamas if fight else 0
            f_cw = fight.challenges_won if fight else 0
            f_ct = fight.challenges_total if fight else 0
            f_drops = fight.drops_count if fight else 0
            f_lvls = fight.level_ups if fight else 0

            self.rew_xp_fight.setText(f"+{fmt_compact(f_xp)}")
            self.rew_xp_ses.setText(
                f"+{fmt_compact(session.xp)} ({fmt_compact(session.xp_per_hour(now_wall))}/h)"
            )
            self.rew_next_lvl.setText(
                fmt_compact(session.xp_to_next_level)
                if session.xp_to_next_level is not None
                else "—"
            )
            self.rew_lvl_up.setText(f"+{f_lvls} (ses +{session.level_ups})")
            self.rew_kamas_fight.setText(("+" if f_k >= 0 else "") + fmt_int(f_k))
            self.rew_kamas_ses.setText(("+" if session.kamas >= 0 else "") + fmt_int(session.kamas))
            self.rew_chal_fight.setText(f"{f_cw}/{f_ct}")
            self.rew_chal_ses.setText(f"{session.challenges_won}/{session.challenges_total}")
            self.rew_drop_fight.setText(f"{f_drops} {tr('obj_short')}")
            self.rew_drop_ses.setText(f"{session.drops_count} {tr('obj_short')}")

            if fight and fight.drops:
                preview = ", ".join(f"{q}x {item_display_name(n)}" for q, n in fight.drops[:3])
                self.rew_extra_lbl.setText(f"{tr('rew_fight_loot_lbl')}{preview}")
                self.rew_extra_lbl.setVisible(True)
            elif session.recent_drops:
                q, n = session.recent_drops[0]
                self.rew_extra_lbl.setText(f"{tr('rew_last_drop_lbl')}{q}x {item_display_name(n)}")
                self.rew_extra_lbl.setVisible(True)
            else:
                self.rew_extra_lbl.setVisible(False)
        elif not self.show_session_compare and fight is not None:
            self.rew_xp_fight.setText(f"+{fmt_int(fight.xp)}")
            self.rew_lvl_up.setText(f"+{fight.level_ups}")
            self.rew_kamas_fight.setText(("+" if fight.kamas >= 0 else "") + fmt_int(fight.kamas))
            self.rew_chal_fight.setText(f"{fight.challenges_won}/{fight.challenges_total}")
            self.rew_quests_fight.setText(str(fight.quests_done))
            self.rew_drop_fight.setText(f"{fight.drops_count} {tr('obj_short')}")

            extras: list[str] = []
            if fight.challenge_names:
                ch_str = ", ".join(
                    f"{'✓' if ok else '✗'} {cname}" for cname, ok in fight.challenge_names
                )
                extras.append(f"{tr('rew_challenges_lbl')}: {ch_str}")
            if fight.drops:
                dr_str = ", ".join(f"{q}x {item_display_name(n)}" for q, n in fight.drops[:5])
                extras.append(f"{tr('metric_drops')}: {dr_str}")
            if extras:
                self.rew_extra_lbl.setText("  |  ".join(extras))
                self.rew_extra_lbl.setVisible(True)
            else:
                self.rew_extra_lbl.setVisible(False)


class SessionTabView(QWidget):
    """Wakfu-styled session summary, progress, and cumulative spell usage view."""

    def __init__(
        self,
        on_export_json: Callable[[], None] | None = None,
        on_export_csv: Callable[[], None] | None = None,
        section: str = "all",
    ) -> None:
        super().__init__()
        self._section = section
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        hidden_bin = QWidget(self)
        hidden_bin.hide()
        hb_lay = QVBoxLayout(hidden_bin)

        def place_sec(
            w: QWidget,
            sec_key: str,
            header_title: str | None = None,
            stretch: int = 0,
        ) -> None:
            if section == "all" or section == sec_key:
                if header_title and section == "all":
                    outer.addWidget(_make_section_header(header_title))
                outer.addWidget(w, stretch)
            else:
                hb_lay.addWidget(w)

        # Hero KPI Strip for SessionTabView
        ses_kpi_w = QWidget()
        ses_kpi_w.setStyleSheet("background: transparent;")
        ses_kpi = QHBoxLayout(ses_kpi_w)
        ses_kpi.setContentsMargins(0, 0, 0, 0)
        ses_kpi.setSpacing(5)
        st_dmg, self.dmg_val, self.dmg_sub = _make_kpi_tile("kpi_ses_dmg", "#2fa8b8", icon_name="damage")
        st_xp, self.xp_val, self.xp_sub = _make_kpi_tile("kpi_xp_ses", "#7ab839", icon_name="xp", icon_tint="#7ab839")
        st_bal, self.fights_val, self.bal_sub = _make_kpi_tile("kpi_balance", "#e5b55c", icon_name="trophy", icon_tint="#e5b55c")
        for tile in (st_dmg, st_xp, st_bal):
            ses_kpi.addWidget(tile, 1)
        place_sec(ses_kpi_w, "kpi")

        ses_panel = QFrame()
        ses_panel.setStyleSheet(_PANEL_QSS)
        sg = QGridLayout(ses_panel)
        sg.setContentsMargins(8, 6, 8, 6)
        sg.setHorizontalSpacing(10)
        sg.setVerticalSpacing(3)

        self.kills_val = _make_stat_pair(sg, 0, 0, "stat_kills", "#e5b55c", icon_name="skull", icon_tint="#e5b55c")
        self.dps_val = _make_stat_pair(sg, 0, 1, "stat_avg_dps", "#35a7d8", icon_name="sword", icon_tint="#35a7d8")
        self.taken_val = _make_stat_pair(sg, 1, 0, "stat_dmg_taken", "#c94f59", icon_name="hp")
        self.heal_val = _make_stat_pair(sg, 1, 1, "stat_total_heals", "#7ab839", icon_name="heal")
        self.armor_val = _make_stat_pair(sg, 2, 0, "stat_total_armor", "#3bb89e", icon_name="armor")
        self.time_val = _make_stat_pair(sg, 2, 1, "stat_turns_time", "#b8c9d1", icon_name="hourglass", icon_tint="#b8c9d1")
        self.crit_val = _make_stat_pair(sg, 3, 0, "stat_crits", "#d8b35a", icon_name="crit")
        self.parry_val = _make_stat_pair(sg, 3, 1, "stat_block", "#7ab839", icon_name="block")
        self.best_val = _make_stat_pair(sg, 4, 0, "kpi_best_hit", "#e5c86b", span_value=True, icon_name="damage")
        self.best_val.setTextFormat(Qt.RichText)
        place_sec(ses_panel, "combat", "sec_ses_summary")

        prog_panel = QFrame()
        prog_panel.setStyleSheet(_PANEL_QSS)
        pg = QGridLayout(prog_panel)
        pg.setContentsMargins(8, 6, 8, 6)
        pg.setHorizontalSpacing(10)
        pg.setVerticalSpacing(3)

        self.xph_val = _make_stat_pair(pg, 0, 0, "stat_xp_rate", "#7ab839", icon_name="xp", icon_tint="#7ab839")
        self.next_val = _make_stat_pair(pg, 0, 1, "stat_next_lvl", "#35a7d8", icon_name="timeline", icon_tint="#35a7d8")
        self.lvl_val = _make_stat_pair(pg, 1, 0, "stat_lvl_ups", "#e5c86b", icon_name="flag", icon_tint="#e5c86b")
        self.kamas_val = _make_stat_pair(pg, 1, 1, "stat_net_kamas", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
        self.kph_val = _make_stat_pair(pg, 2, 0, "stat_kph", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
        self.chal_val = _make_stat_pair(pg, 2, 1, "rew_chal", "#b8c9d1", icon_name="trophy", icon_tint="#b8c9d1")
        self.quests_val = _make_stat_pair(pg, 3, 0, "rew_quests", "#d8b35a", icon_name="book", icon_tint="#d8b35a")
        self.ach_val = _make_stat_pair(pg, 3, 1, "stat_ach", "#e5c86b", icon_name="bell", icon_tint="#e5c86b")
        self.recycle_val = _make_stat_pair(pg, 4, 0, "stat_recycle", "#8bc7d1", icon_name="recycle", icon_tint="#8bc7d1")
        self.trades_val = _make_stat_pair(pg, 4, 1, "stat_trades", "#d4b678", icon_name="chat", icon_tint="#d4b678")
        self.drops_val = _make_stat_pair(pg, 5, 0, "rew_drop", "#9be0b0", span_value=True, icon_name="collect", icon_tint="#9be0b0")

        self.recent_drops_lbl = QLabel("")
        self.recent_drops_lbl.setWordWrap(True)
        self.recent_drops_lbl.setStyleSheet(
            "color: #9be0b0; font-size: 9px; background: transparent; border: none;"
        )
        self.recent_drops_lbl.setVisible(False)
        pg.addWidget(self.recent_drops_lbl, 6, 0, 1, 4)
        place_sec(prog_panel, "economy", "sec_prog_loot")

        elem_panel = QFrame()
        elem_panel.setStyleSheet(_PANEL_QSS)
        el = QVBoxLayout(elem_panel)
        el.setContentsMargins(8, 5, 8, 5)
        self.elem_lbl = QLabel()
        self.elem_lbl.setWordWrap(True)
        self.elem_lbl.setTextFormat(Qt.RichText)
        self.elem_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
        el.addWidget(self.elem_lbl)
        place_sec(elem_panel, "spells", "sec_ses_spells")

        spell_box, self.spell_rows_layout = _create_spell_table_widget(110)
        place_sec(spell_box, "spells", stretch=1)

        if on_export_json is not None or on_export_csv is not None:
            exp_w = QWidget()
            exp_w.setStyleSheet("background: transparent;")
            exp_row = QHBoxLayout(exp_w)
            exp_row.setContentsMargins(0, 0, 0, 0)
            exp_row.setSpacing(6)
            exp_css = (
                "QPushButton { background: #1c2429; color: #c7d5da; "
                "border: 1px solid #30414a; border-radius: 4px; "
                "font-size: 10px; font-weight: bold; padding: 3px 8px; }"
                "QPushButton:hover { background: #26353d; border-color: #2fa8b8; color: #f2ead9; }"
            )
            if on_export_json is not None:
                self.export_json_btn = _bind_i18n(
                    QPushButton(tr("btn_export_json")), "btn_export_json"
                )
                self.export_json_btn.setStyleSheet(exp_css)
                self.export_json_btn.clicked.connect(on_export_json)
                exp_row.addWidget(self.export_json_btn, 1)
            if on_export_csv is not None:
                self.export_csv_btn = _bind_i18n(
                    QPushButton(tr("btn_export_csv")), "btn_export_csv"
                )
                self.export_csv_btn.setStyleSheet(exp_css)
                self.export_csv_btn.clicked.connect(on_export_csv)
                exp_row.addWidget(self.export_csv_btn, 1)
            place_sec(exp_w, "economy")

        if section not in ("all", "spells"):
            outer.addStretch()

    def update_session(
        self, session: SessionStats, rebuild_lists: bool, now_wall: float
    ) -> None:
        """Update cumulative session dashboard."""
        dom = session.dominant_element()
        self.dmg_val.setText(
            _format_damage_html(fmt_int(session.total_damage), dom, show_light_badge=False)
        )
        self.dmg_sub.setText(f"{tr('stat_avg_dps')}: {fmt_int(session.avg_dps())}/s")

        self.xp_val.setText(f'<b style="color:#7ab839;">+{fmt_compact(session.xp)}</b>')
        self.xp_sub.setText(f"{fmt_compact(session.xp_per_hour(now_wall))}/h")

        k_sign = "+" if session.kamas >= 0 else ""
        self.fights_val.setText(
            f'<b style="color:#7ab839;">{session.wins}{tr("win_short")}</b>'
            f'<span style="color:#8fa0a8;"> / </span>'
            f'<b style="color:#c94f59;">{session.defeats}{tr("loss_short")}</b>'
        )
        self.bal_sub.setText(f"{tr('rew_kamas')} {k_sign}{fmt_int(session.kamas)}")

        self.kills_val.setText(str(session.kills))
        self.dps_val.setText(f"{fmt_int(session.avg_dps())}/s")
        self.taken_val.setText(fmt_int(session.total_damage_taken))
        self.heal_val.setText(fmt_int(session.total_healing))
        self.armor_val.setText(fmt_int(session.total_armor))
        self.time_val.setText(
            f"{session.total_turns}t · {fmt_duration(session.total_fight_duration)}"
        )
        crit_pct = (
            int(round((session.total_crits * 100) / session.total_casts))
            if session.total_casts
            else 0
        )
        self.crit_val.setText(f"{session.total_crits}/{session.total_casts} ({crit_pct}%)")
        self.parry_val.setText(
            f"{session.total_player_parries} {tr('rec_word').lower()} · "
            f"{session.total_enemy_parries} {tr('enemies_short')}"
        )
        if session.best_hit[0] > 0:
            self.best_val.setText(
                f"{_format_damage_html(fmt_int(session.best_hit[0]), session.best_hit_element)} "
                f'<span style="color:#b8c4c9;">· {html.escape(spell_display_name(session.best_hit[1]))}</span>'
            )
        else:
            self.best_val.setText("—")

        self.xph_val.setText(f"{fmt_compact(session.xp_per_hour(now_wall))}/h")
        self.next_val.setText(
            fmt_compact(session.xp_to_next_level)
            if session.xp_to_next_level is not None
            else "—"
        )
        self.lvl_val.setText(f"+{session.level_ups}")
        self.kamas_val.setText(f"{k_sign}{fmt_int(session.kamas)}")
        kph = session.kamas_per_hour(now_wall)
        kph_sign = "+" if kph >= 0 else ""
        self.kph_val.setText(f"{kph_sign}{fmt_compact(kph)}/h")
        self.chal_val.setText(f"{session.challenges_won}/{session.challenges_total}")
        self.quests_val.setText(str(session.quests_done))
        self.ach_val.setText(str(len(session.achievements)))
        self.recycle_val.setText(
            f"{session.recycled_items} {tr('obj_short')} → "
            f"{session.recycled_resources} {tr('res_short')}"
            if (session.recycled_items or session.recycled_resources)
            else "0"
        )
        self.trades_val.setText(str(len(session.trades)))
        self.drops_val.setText(str(session.drops_count))

        if session.recent_drops:
            lines = ", ".join(f"{q}x {item_display_name(n)}" for q, n in session.recent_drops[:5])
            self.recent_drops_lbl.setText(f"{tr('recent_prefix')}: {lines}")
            self.recent_drops_lbl.setVisible(True)
        else:
            self.recent_drops_lbl.setVisible(False)

        self.elem_lbl.setText(_render_elements_html(session.by_element, session.total_damage))
        if rebuild_lists:
            _populate_spell_table(
                self.spell_rows_layout, session.spells, session.total_damage
            )


def _format_fight_stamp(f: FightStats) -> str:
    """Format fight DD/MM and clock string cleanly for persisted history cards."""
    rec = (f.recorded_at or "").strip()
    if len(rec) >= 10 and rec[4] == "-" and rec[7] == "-":
        d_part = f"{rec[8:10]}/{rec[5:7]}"
        clk = f.start_clock or (rec[11:19] if len(rec) >= 19 else "")
        return f"{d_part} · {clk}" if clk else d_part
    return f.start_clock or ""


class HistoryView(QStackedWidget):
    """Reusable fight history list <-> fight detail stack (or Master-Detail when external_detail is given)."""

    def __init__(
        self,
        on_clear_history: Callable[[], None] | None = None,
        external_detail: FightDetailView | None = None,
        on_export_json: Callable[[], None] | None = None,
        on_export_csv: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._selected_idx: int | None = None
        self._rendered_lang: str = ""
        self._on_clear_history = on_clear_history
        self._external_detail = external_detail
        self._last_history: list[FightStats] = []
        self._card_frames: dict[int, QFrame] = {}

        list_page = QWidget()
        list_page.setStyleSheet("background: transparent;")
        lp_outer = QVBoxLayout(list_page)
        lp_outer.setContentsMargins(0, 0, 0, 0)
        lp_outer.setSpacing(4)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(2, 0, 2, 0)
        top_bar.setSpacing(6)
        self.count_lbl = QLabel(tr("hist_count", n=0))
        self.count_lbl.setStyleSheet(
            "color: #9cb2ba; font-size: 9px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        top_bar.addWidget(self.count_lbl, 1)

        exp_css = (
            "QPushButton { background: #1c2429; color: #c7d5da; "
            "border: 1px solid #30414a; border-radius: 4px; "
            "font-size: 9px; font-weight: bold; padding: 1px 7px; }"
            "QPushButton:hover { background: #26353d; border-color: #2fa8b8; color: #f2ead9; }"
        )
        for key, ico, cb in (
            ("btn_export_json", "book", on_export_json),
            ("btn_export_csv", "collect", on_export_csv),
        ):
            if cb is None:
                continue
            eb = _bind_i18n(QPushButton(tr(key)), key)
            eb.setCursor(Qt.PointingHandCursor)
            eb.setFixedHeight(20)
            eb.setStyleSheet(exp_css)
            epm = load_game_qpixmap(ico, 10, "#c7d5da")
            if epm is not None and not epm.isNull():
                eb.setIcon(QIcon(epm))
                eb.setIconSize(epm.size())
            eb.clicked.connect(cb)
            top_bar.addWidget(eb)

        self.clear_btn = _bind_i18n(
            QPushButton(tr("btn_clear_history")), "btn_clear_history"
        )
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setFixedHeight(20)
        self.clear_btn.setStyleSheet(
            "QPushButton { background: rgba(74, 24, 24, 185); color: #f4d6d6; "
            "border: 1px solid #964147; border-radius: 4px; "
            "font-size: 9px; font-weight: bold; padding: 1px 7px; }"
            "QPushButton:hover { background: rgba(110, 34, 34, 220); border-color: #f2dc7e; color: #ffffff; }"
            "QPushButton:disabled { background: #171d22; color: #54646c; border-color: #243038; }"
        )
        clr_pm = load_game_qpixmap("close", 10, "#f4c2c2")
        if clr_pm is not None and not clr_pm.isNull():
            self.clear_btn.setIcon(QIcon(clr_pm))
            self.clear_btn.setIconSize(clr_pm.size())
        if on_clear_history is not None:
            self.clear_btn.clicked.connect(on_clear_history)
        else:
            self.clear_btn.setVisible(False)
        top_bar.addWidget(self.clear_btn)
        lp_outer.addLayout(top_bar)

        list_scroll = QScrollArea()
        list_scroll.setWidgetResizable(True)
        list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        list_scroll.setStyleSheet(_SCROLLBAR_QSS)
        hist_inner = QWidget()
        self.list_layout = QVBoxLayout(hist_inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(5)
        self.list_layout.addStretch()
        list_scroll.setWidget(hist_inner)
        lp_outer.addWidget(list_scroll, 1)
        self.addWidget(list_page)

        detail_page = QWidget()
        detail_page.setStyleSheet("background: transparent;")
        hd_outer = QVBoxLayout(detail_page)
        hd_outer.setContentsMargins(0, 0, 0, 0)
        hd_outer.setSpacing(5)

        back_btn = _bind_i18n(QPushButton(tr("btn_back_hist")), "btn_back_hist")
        back_btn.setStyleSheet(
            "QPushButton { background: #20282e; color: #dbe5e8; border: 1px solid #2b6870; "
            "border-radius: 4px; padding: 4px 8px; font-size: 10px; font-weight: bold; text-align: left; }"
            "QPushButton:hover { background: #26363d; border-color: #35a7d8; }"
        )
        back_btn.clicked.connect(self.close_detail)
        hd_outer.addWidget(back_btn)

        self.detail_view = FightDetailView(show_session_compare=False)
        hd_scroll = QScrollArea()
        hd_scroll.setWidgetResizable(True)
        hd_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        hd_scroll.setStyleSheet(_SCROLLBAR_QSS)
        hd_scroll.setWidget(self.detail_view)
        hd_outer.addWidget(hd_scroll, 1)
        self.addWidget(detail_page)

    def update_history(
        self, state: WakfuState, rebuild: bool, now_wall: float
    ) -> None:
        """Refresh history list cards and active detail view if open."""
        total_any = state.total_history_count("all")
        self.clear_btn.setEnabled(total_any > 0)
        if not rebuild and self._rendered_lang == get_language():
            return
        self._rendered_lang = get_language()
        self._last_history = list(state.fight_history)
        self.count_lbl.setText(tr("hist_count", n=len(state.fight_history)))
        if (
            self._external_detail is not None
            and state.fight_history
            and (self._selected_idx is None or not (0 <= self._selected_idx < len(state.fight_history)))
        ):
            self._selected_idx = len(state.fight_history) - 1
        self._rebuild_list(state.fight_history)
        target_detail = self._external_detail or self.detail_view
        if (
            self._selected_idx is not None
            and 0 <= self._selected_idx < len(state.fight_history)
        ):
            target_detail.update_fight(
                state.fight_history[self._selected_idx],
                state.session if self._external_detail is not None else None,
                True,
                now_wall,
            )
        elif self._external_detail is not None:
            self._selected_idx = None
            self._external_detail.update_fight(None, state.session, True, now_wall)
        elif self._selected_idx is not None:
            self.close_detail()

    def _card_qss(self, active: bool) -> str:
        if active:
            return (
                "QFrame { background: rgba(54, 48, 38, 232); border: 1px solid #d5bc78; "
                "border-left: 3px solid #e8d189; border-radius: 5px; }"
            )
        return (
            "QFrame { background: rgba(25, 29, 36, 224); border: 1px solid #353b45; "
            "border-radius: 5px; }"
            "QFrame:hover { border-color: #9e8d66; background: rgba(36, 40, 48, 234); }"
        )

    def _rebuild_list(self, history: list[FightStats]) -> None:
        _clear_layout(self.list_layout)
        self._card_frames.clear()
        if not history:
            empty = QLabel(tr("empty_history"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #8b929d; font-size: 10px; padding: 18px 8px; background: transparent;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        for idx in range(len(history) - 1, -1, -1):
            f = history[idx]
            outcome = tr("defeat") if f.player_ko else tr("victory")
            outcome_col = "#e06c6e" if f.player_ko else "#88c959"
            card = QFrame()
            card.setCursor(Qt.PointingHandCursor)
            card.setStyleSheet(
                self._card_qss(self._external_detail is not None and idx == self._selected_idx)
            )
            self._card_frames[idx] = card
            hbox = QHBoxLayout(card)
            hbox.setContentsMargins(7, 6, 8, 6)
            hbox.setSpacing(7)
            p_name, p_bid = f.primary_enemy()
            hbox.addWidget(
                _make_monster_portrait_label(p_bid, p_name, width=38, height=24, ko=f.player_ko)
            )
            vbox = QVBoxLayout()
            vbox.setContentsMargins(0, 0, 0, 0)
            vbox.setSpacing(2)

            top = QHBoxLayout()
            top.setSpacing(6)
            stamp = _format_fight_stamp(f)
            clock_part = f" · {stamp}" if stamp else ""
            title = QLabel(f"#{f.number}{clock_part} · {localized_enemy_summary(f)}")
            title.setStyleSheet(
                "color: #eee8d9; font-size: 10px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            badge = QLabel(outcome)
            badge.setStyleSheet(
                f"color: {outcome_col}; font-size: 10px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            top.addWidget(title, 1)
            top.addWidget(badge)
            vbox.addLayout(top)

            bottom = QHBoxLayout()
            bottom.setSpacing(6)
            k_sign = "+" if f.kamas >= 0 else ""
            dmg_html = _format_damage_html(
                f"{fmt_int(f.damage_dealt)} {tr('dmg_lower')}",
                f.dominant_element(),
                show_light_badge=False,
            )
            metrics = QLabel(
                f"{dmg_html} · {fmt_int(f.dps())}/s · "
                f"{fmt_duration(f.duration())} · +{fmt_compact(f.xp)} XP · "
                f"{k_sign}{fmt_int(f.kamas)} K"
            )
            metrics.setTextFormat(Qt.RichText)
            metrics.setStyleSheet(
                "color: #96a8b0; font-size: 9px; background: transparent; border: none;"
            )
            open_btn = QPushButton(tr("btn_view"))
            open_btn.setFixedHeight(18)
            open_btn.setCursor(Qt.PointingHandCursor)
            open_btn.setStyleSheet(
                "QPushButton { background: #262b33; color: #e8dfc6; border: 1px solid #595244; "
                "border-radius: 3px; padding: 0px 6px; font-size: 9px; font-weight: bold; }"
                "QPushButton:hover { background: #463f31; border-color: #e8d189; color: #ffffff; }"
            )
            open_btn.clicked.connect(lambda _chk=False, i=idx: self.open_detail(i, history))
            bottom.addWidget(metrics, 1)
            bottom.addWidget(open_btn)
            vbox.addLayout(bottom)
            hbox.addLayout(vbox, 1)

            card.mousePressEvent = (
                lambda ev, i=idx, h=history: self.open_detail(i, h)
                if ev.button() == Qt.LeftButton
                else None
            )
            self.list_layout.addWidget(card)

        self.list_layout.addStretch()

    def open_detail(self, index: int, history: list[FightStats]) -> None:
        if not (0 <= index < len(history)):
            return
        self._selected_idx = index
        if self._external_detail is not None:
            for c_idx, frm in self._card_frames.items():
                frm.setStyleSheet(self._card_qss(c_idx == index))
            self._external_detail.update_fight(history[index], None, True, time.monotonic())
            return
        self.detail_view.update_fight(history[index], None, True, time.monotonic())
        self.setCurrentIndex(1)

    def close_detail(self) -> None:
        self._selected_idx = None
        if self._external_detail is None:
            self.setCurrentIndex(0)


def _custom_metric_label(key: str, fallback: str) -> str:
    if key in _MOD_I18N_KEYS:
        return tr(_MOD_I18N_KEYS[key])
    static_map = {
        "turn_stats": tr("mod_turn"),
        "timers": tr("mod_timer"),
        "combat_dmg": tr("mod_combat_kpi"),
        "combat_def": tr("mod_combat_stats"),
        "combat_crit": f"{tr('stat_crits')} / {tr('kpi_best_hit')}",
        "combat_kills_turns": f"{tr('stat_kills')} / {tr('stat_turns_time')}",
        "autopsy": tr("mod_combat_autopsy"),
        "xp": f"{tr('rew_xp_fight')} / {tr('stat_xp_rate')}",
        "next_lvl": tr("stat_next_lvl"),
        "kamas": f"{tr('rew_kamas_fight')} / {tr('rew_kamas_ses')}",
        "economy": tr("mod_session_economy"),
        "rewards_drops": f"{tr('rew_chal')} / {tr('rew_drop')}",
    }
    return static_map.get(key, fallback)


class CustomPanelDialog(WakfuDialog):
    """Dialog to choose a title and any combination of live metrics for a custom panel."""

    def __init__(
        self,
        parent: QWidget,
        title: str | None = None,
        selected: list[str] | None = None,
    ) -> None:
        super().__init__(parent, title=tr("custom_dlg_title"), icon_name="compass", on_top=True)
        self.setMinimumWidth(360)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        chosen = set(selected if selected is not None else ["art", "combat_dmg", "xp"])

        layout = self.body_layout

        row = QHBoxLayout()
        row.addWidget(QLabel(tr("custom_dlg_label")))
        self.title_edit = QLineEdit(title or tr("custom_panel"))
        self.title_edit.setPlaceholderText(tr("custom_dlg_ph"))
        row.addWidget(self.title_edit, 1)
        layout.addLayout(row)

        hint = QLabel(tr("custom_dlg_hint"))
        hint.setStyleSheet("color: #8eb5bd; font-size: 11px;")
        layout.addWidget(hint)

        self.checks: dict[str, QCheckBox] = {}
        box = QFrame()
        box.setStyleSheet(_PANEL_QSS)
        vbox = QVBoxLayout(box)
        vbox.setContentsMargins(8, 6, 8, 6)
        vbox.setSpacing(3)
        for key, label in CUSTOM_METRICS:
            cb = QCheckBox(_custom_metric_label(key, label))
            cb.setChecked(key in chosen)
            self.checks[key] = cb
            vbox.addWidget(cb)
        layout.addWidget(box)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("dialog_cancel"))
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton(tr("dialog_save"))
        save_btn.setObjectName("saveBtn")
        save_btn.clicked.connect(self._on_accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def _on_accept(self) -> None:
        if not any(cb.isChecked() for cb in self.checks.values()):
            _notify(
                self,
                tr("custom_dlg_empty_title"),
                tr("custom_dlg_empty_msg"),
                icon_name="bell",
                warning=True,
            )
            return
        self.accept()

    def panel_title(self) -> str:
        return self.title_edit.text().strip() or tr("custom_panel")

    def selected_metrics(self) -> list[str]:
        return [key for key, _ in CUSTOM_METRICS if self.checks[key].isChecked()]


class AlertConfigDialog(WakfuDialog):
    """Dialog to configure passive chat keyword and private message alerts."""

    def __init__(self, parent: QWidget, cfg: dict[str, Any]) -> None:
        super().__init__(parent, title=tr("alert_dlg_title"), icon_name="bell", on_top=True)
        self.cfg = cfg
        self.setMinimumWidth(370)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        layout = self.body_layout

        hint = QLabel(tr("alert_dlg_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #8eb5bd; font-size: 11px;")
        layout.addWidget(hint)

        layout.addWidget(QLabel(tr("alert_dlg_kw")))
        self.kw_edit = QLineEdit(", ".join(str(k) for k in cfg.get("alert_keywords", [])))
        self.kw_edit.setPlaceholderText(tr("alert_dlg_ph"))
        layout.addWidget(self.kw_edit)

        layout.addWidget(QLabel(tr("alert_dlg_friends")))
        self.friends_edit = QLineEdit(
            ", ".join(str(f) for f in cfg.get("friend_watchlist", []))
        )
        self.friends_edit.setPlaceholderText(tr("alert_dlg_friends_ph"))
        layout.addWidget(self.friends_edit)

        self.priv_cb = QCheckBox(tr("alert_dlg_priv"))
        self.priv_cb.setChecked(bool(cfg.get("alert_on_private", True)))
        layout.addWidget(self.priv_cb)

        self.sound_cb = QCheckBox(tr("alert_dlg_sound"))
        self.sound_cb.setChecked(bool(cfg.get("alert_sound", True)))
        layout.addWidget(self.sound_cb)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("dialog_cancel"))
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton(tr("dialog_save"))
        save_btn.setObjectName("saveBtn")
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def _on_save(self) -> None:
        raw = self.kw_edit.text()
        self.cfg["alert_keywords"] = [t.strip() for t in raw.split(",") if t.strip()]
        raw_fr = self.friends_edit.text()
        self.cfg["friend_watchlist"] = [t.strip() for t in raw_fr.split(",") if t.strip()]
        self.cfg["alert_on_private"] = self.priv_cb.isChecked()
        self.cfg["alert_sound"] = self.sound_cb.isChecked()
        self.accept()


class AlertsView(QWidget):
    """Scrollable feed of chat keyword alerts, grouped [Private] whisper threads, and friend presence radar."""

    def __init__(
        self,
        on_configure: Callable[[], None],
        on_clear: Callable[[], None],
        on_add_friend: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._on_add_friend = on_add_friend
        self._mode = "all"  # "all" | "whispers" | "friends"
        self._render_sig: Any = None
        self._last_args: tuple[WakfuState | None, dict[str, Any] | None] = (None, None)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        self.summary_lbl = QLabel(tr("summary_no_alerts"))
        self.summary_lbl.setStyleSheet(
            "color: #8fa0a8; font-size: 10px; background: transparent; border: none;"
        )
        hdr.addWidget(self.summary_lbl, 1)

        btn_css = (
            "QPushButton { background: #1c2429; color: #c7d5da; "
            "border: 1px solid #30414a; border-radius: 3px; "
            "font-size: 9px; font-weight: bold; padding: 2px 6px; }"
            "QPushButton:hover { background: #26353d; border-color: #2fa8b8; color: #f2ead9; }"
        )
        cfg_btn = _bind_i18n(QPushButton(tr("btn_cfg")), "btn_cfg")
        cfg_btn.setStyleSheet(btn_css)
        cfg_btn.clicked.connect(on_configure)
        clr_btn = _bind_i18n(QPushButton(tr("btn_clear")), "btn_clear")
        clr_btn.setStyleSheet(btn_css)
        clr_btn.clicked.connect(on_clear)
        hdr.addWidget(cfg_btn)
        hdr.addWidget(clr_btn)
        outer.addLayout(hdr)

        # 3-mode social sub-tabs: All Alerts | Grouped Whispers | Friends Radar
        mode_row = QHBoxLayout()
        mode_row.setSpacing(4)
        self.btn_mode_all = QPushButton(tr("alerts_tab_all"))
        self.btn_mode_whispers = QPushButton(tr("alerts_tab_whispers", n=0))
        self.btn_mode_friends = QPushButton(tr("alerts_tab_friends", n=0))
        for b, m in (
            (self.btn_mode_all, "all"),
            (self.btn_mode_whispers, "whispers"),
            (self.btn_mode_friends, "friends"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(21)
            b.clicked.connect(lambda _c=False, md=m: self._set_mode(md))
            mode_row.addWidget(b)
        mode_row.addStretch(1)
        outer.addLayout(mode_row)

        # Quick watch-friend bar (visible only inside the Friends tab)
        self.friend_bar = QFrame()
        self.friend_bar.setStyleSheet(
            "QFrame { background: rgba(18, 22, 28, 200); border: 1px solid #353d47; border-radius: 4px; }"
        )
        fb_root = QVBoxLayout(self.friend_bar)
        fb_root.setContentsMargins(6, 5, 6, 5)
        fb_root.setSpacing(4)
        fb_row = QHBoxLayout()
        fb_row.setSpacing(5)
        self.friend_input = QLineEdit()
        self.friend_input.setPlaceholderText(tr("alerts_friends_ph"))
        self.friend_input.setStyleSheet(
            "QLineEdit { background: #14181f; color: #f2ead9; border: 1px solid #3e4752; "
            "border-radius: 3px; padding: 2px 6px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #e8d189; }"
        )
        self.friend_input.returnPressed.connect(self._submit_friend)
        fb_row.addWidget(self.friend_input, 1)
        self.friend_add_btn = _bind_i18n(
            QPushButton(tr("alerts_friends_add")), "alerts_friends_add"
        )
        self.friend_add_btn.setCursor(Qt.PointingHandCursor)
        self.friend_add_btn.setStyleSheet(btn_css)
        self.friend_add_btn.clicked.connect(self._submit_friend)
        fb_row.addWidget(self.friend_add_btn)
        fb_root.addLayout(fb_row)
        self.friend_watch_lbl = QLabel(tr("alerts_friends_none_watch"))
        self.friend_watch_lbl.setWordWrap(True)
        self.friend_watch_lbl.setStyleSheet(
            "color: #9bb5be; font-size: 9px; background: transparent; border: none;"
        )
        fb_root.addWidget(self.friend_watch_lbl)
        self.friend_bar.setVisible(False)
        outer.addWidget(self.friend_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        self._sync_mode_buttons()

    def _sync_mode_buttons(self) -> None:
        self.btn_mode_all.setStyleSheet(_make_segmented_pill_css(self._mode == "all"))
        self.btn_mode_whispers.setStyleSheet(_make_segmented_pill_css(self._mode == "whispers"))
        self.btn_mode_friends.setStyleSheet(_make_segmented_pill_css(self._mode == "friends"))
        self.friend_bar.setVisible(self._mode == "friends")

    def _set_mode(self, mode: str) -> None:
        if mode == self._mode:
            return
        self._mode = mode
        self._sync_mode_buttons()
        self._render_sig = None
        if self._last_args[0] is not None and self._last_args[1] is not None:
            self.update_alerts(self._last_args[0], self._last_args[1], force=True)

    def _submit_friend(self) -> None:
        name = self.friend_input.text().strip()
        if not name:
            return
        self.friend_input.clear()
        if self._on_add_friend is not None:
            self._on_add_friend(name)

    def update_alerts(
        self, state: WakfuState, cfg: dict[str, Any], force: bool = False
    ) -> None:
        self._last_args = (state, cfg)
        kws = [str(k) for k in cfg.get("alert_keywords", []) if str(k).strip()]
        watch = [str(f) for f in cfg.get("friend_watchlist", []) if str(f).strip()]
        kw_txt = (
            ", ".join(kws[:4])
            if kws
            else (
                tr("alerts_only_priv")
                if cfg.get("alert_on_private", True)
                else tr("alerts_disabled")
            )
        )
        count = len(state.chat_alerts)
        self.summary_lbl.setText(tr("alerts_summary", n=count, kw=kw_txt))
        self.btn_mode_all.setText(tr("alerts_tab_all"))
        self.btn_mode_whispers.setText(
            tr("alerts_tab_whispers", n=len(state.private_threads))
        )
        online_n = sum(1 for st, _c, _m in state.friend_presence.values() if st == "online")
        self.btn_mode_friends.setText(tr("alerts_tab_friends", n=online_n))
        self.friend_input.setPlaceholderText(tr("alerts_friends_ph"))
        self.friend_watch_lbl.setText(
            tr("alerts_friends_watching", names=", ".join(watch))
            if watch
            else tr("alerts_friends_none_watch")
        )

        cur_lang = get_language()
        sig = (
            cur_lang,
            self._mode,
            state.alert_seq,
            count,
            state.private_seq,
            state.friend_seq,
            tuple(watch),
        )
        if not force and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)

        if self._mode == "whispers":
            if not state.private_threads:
                empty = QLabel(tr("alerts_whispers_empty"))
                empty.setWordWrap(True)
                empty.setAlignment(Qt.AlignCenter)
                empty.setStyleSheet(
                    "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
                )
                self.list_layout.addWidget(empty)
                self.list_layout.addStretch()
                return
            threads = sorted(
                state.private_threads.items(),
                key=lambda kv: kv[1][-1][0] if kv[1] else "",
                reverse=True,
            )
            for peer, msgs in threads:
                card = QFrame()
                card.setStyleSheet(
                    "QFrame { background: rgba(24, 22, 34, 225); border: 1px solid #4e3d66; "
                    "border-left: 3px solid #c78cf5; border-radius: 5px; }"
                )
                lay = QVBoxLayout(card)
                lay.setContentsMargins(8, 6, 8, 6)
                lay.setSpacing(3)
                last_clk = msgs[-1][0][:5] if msgs and msgs[-1][0] else ""
                hdr_lbl = QLabel(
                    f'<b style="color:#e2c4ff;">{html.escape(peer)}</b> '
                    f'<span style="color:#8fa0a8;">({len(msgs)})</span> '
                    f'<span style="color:#7c8e96;">{html.escape(last_clk)}</span>'
                )
                hdr_lbl.setTextFormat(Qt.RichText)
                hdr_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                lay.addWidget(hdr_lbl)
                for clk, direction, txt in msgs[-6:]:
                    arrow = "←" if direction == "in" else "→"
                    col = "#f2ead9" if direction == "in" else "#9bb5be"
                    pad = 2 if direction == "in" else 10
                    line_lbl = QLabel(
                        f'<span style="color:#788890;">{html.escape(clk[:5])}</span> '
                        f'<b style="color:{"#c78cf5" if direction == "in" else "#6fc2e8"};">{arrow}</b> '
                        f'<span style="color:{col};">{html.escape(txt)}</span>'
                    )
                    line_lbl.setWordWrap(True)
                    line_lbl.setTextFormat(Qt.RichText)
                    line_lbl.setStyleSheet(
                        f"font-size: 10px; background: transparent; border: none; padding-left: {pad}px;"
                    )
                    lay.addWidget(line_lbl)
                self.list_layout.addWidget(card)
            self.list_layout.addStretch()
            return

        if self._mode == "friends":
            if not state.friend_presence:
                empty = QLabel(tr("alerts_friends_empty"))
                empty.setWordWrap(True)
                empty.setAlignment(Qt.AlignCenter)
                empty.setStyleSheet(
                    "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
                )
                self.list_layout.addWidget(empty)
                self.list_layout.addStretch()
                return
            ordered_fr = sorted(
                state.friend_presence.items(),
                key=lambda kv: (0 if kv[1][0] == "online" else 1, kv[1][1]),
            )
            for nm, (status, clk, meta) in ordered_fr:
                is_on = status == "online"
                acc = "#4ec98c" if is_on else "#6b7480"
                card = QFrame()
                card.setStyleSheet(
                    f"QFrame {{ background: rgba(22, 26, 32, 225); border: 1px solid #353d47; "
                    f"border-left: 3px solid {acc}; border-radius: 4px; }}"
                )
                rl = QHBoxLayout(card)
                rl.setContentsMargins(8, 5, 8, 5)
                rl.setSpacing(6)
                meta_html = (
                    f' <span style="color:#8c95a0;">{html.escape(meta)}</span>' if meta else ""
                )
                who_lbl = QLabel(
                    f'<b style="color:#f2ead9;">{html.escape(nm)}</b>{meta_html}'
                )
                who_lbl.setWordWrap(True)
                who_lbl.setTextFormat(Qt.RichText)
                who_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                rl.addWidget(who_lbl, 1)
                clk_lbl = QLabel(clk[:5] if clk else "")
                clk_lbl.setStyleSheet("color: #7c8e96; font-size: 9px; background: transparent; border: none;")
                rl.addWidget(clk_lbl)
                st_lbl = QLabel(
                    f"● {tr('alerts_friends_online') if is_on else tr('alerts_friends_offline')}"
                )
                st_lbl.setStyleSheet(
                    f"color: {acc}; font-size: 9px; font-weight: bold; background: transparent; border: none;"
                )
                rl.addWidget(st_lbl)
                self.list_layout.addWidget(card)
            self.list_layout.addStretch()
            return

        if not state.chat_alerts:
            empty = QLabel(tr("alerts_empty_hint"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        for alert in state.chat_alerts:
            card = QFrame()
            ch_col, _bcol, _blbl = _chat_channel_style(alert.channel, alert.reason)
            card.setStyleSheet(
                f"QFrame {{ background: rgba(24, 28, 34, 224); border: 1px solid #353d47; "
                f"border-left: 3px solid {ch_col}; border-radius: 4px; }}"
            )
            lay = QVBoxLayout(card)
            lay.setContentsMargins(7, 5, 7, 5)
            lay.setSpacing(2)

            top = QLabel(
                f'<span style="color:#7c8e96;">{html.escape(alert.clock)}</span> '
                f'<b style="color:{ch_col};">[{html.escape(alert.channel)}]</b> '
                f'<b style="color:#f2ead9;">{html.escape(alert.sender or "—")}</b> '
                f'<span style="color:#7ab839;">({html.escape(alert.reason)})</span>'
            )
            top.setWordWrap(True)
            top.setTextFormat(Qt.RichText)
            top.setStyleSheet("font-size: 10px; background: transparent; border: none;")

            msg = QLabel(alert.message)
            msg.setWordWrap(True)
            msg.setStyleSheet(
                "color: #d6dfe3; font-size: 10px; background: transparent; border: none;"
            )
            lay.addWidget(top)
            lay.addWidget(msg)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()


class _ClickableStateCard(QFrame):
    """Clickable Wakfu card for one active state (opens turn/infinite rule on click)."""

    def __init__(self, on_click: Callable[[], None]) -> None:
        super().__init__()
        self._on_click = on_click
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._on_click()
            event.accept()
            return
        super().mousePressEvent(event)


class StateRuleDialog(WakfuDialog):
    """Dialog to configure optional turn countdown or infinite marking for a state."""

    def __init__(
        self,
        parent: QWidget,
        state_name: str,
        rule: dict[str, Any] | None,
    ) -> None:
        super().__init__(
            parent,
            title=tr("state_dlg_title", name=state_display_name(state_name)),
            icon_name="timer",
            on_top=True,
        )
        self.state_name = state_name
        self.setMinimumWidth(340)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        layout = self.body_layout

        desc = state_description(state_name, lang=get_language())
        if desc:
            desc_lbl = QLabel(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color: #9ec4cc; font-size: 11px;")
            layout.addWidget(desc_lbl)

        note = QLabel(tr("state_dlg_note"))
        note.setWordWrap(True)
        note.setStyleSheet("color: #8fa0a8; font-size: 10px;")
        layout.addWidget(note)

        layout.addWidget(QLabel(tr("state_dlg_mode")))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem(tr("state_mode_auto"), "auto")
        self.mode_combo.addItem(tr("state_mode_inf"), "infinite")
        self.mode_combo.addItem(tr("state_mode_turns"), "turns")
        layout.addWidget(self.mode_combo)

        turn_row = QHBoxLayout()
        turn_lbl = QLabel(tr("state_dlg_dur"))
        self.turns_spin = QSpinBox()
        self.turns_spin.setRange(1, 30)
        self.turns_spin.setValue(int(rule.get("turns", 2)) if isinstance(rule, dict) else 2)
        turn_row.addWidget(turn_lbl, 1)
        turn_row.addWidget(self.turns_spin)
        layout.addLayout(turn_row)

        cur_mode = str(rule.get("mode", "auto")) if isinstance(rule, dict) else "auto"
        idx = self.mode_combo.findData(cur_mode)
        self.mode_combo.setCurrentIndex(max(0, idx))

        def _sync_spin() -> None:
            is_t = self.mode_combo.currentData() == "turns"
            turn_lbl.setEnabled(is_t)
            self.turns_spin.setEnabled(is_t)

        self.mode_combo.currentIndexChanged.connect(lambda _: _sync_spin())
        _sync_spin()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("dialog_cancel"))
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton(tr("dialog_save"))
        save_btn.setObjectName("saveBtn")
        save_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

    def result_rule(self) -> dict[str, Any]:
        mode = str(self.mode_combo.currentData() or "auto")
        if mode == "turns":
            return {"mode": "turns", "turns": int(self.turns_spin.value())}
        if mode == "infinite":
            return {"mode": "infinite"}
        return {"mode": "auto"}


class StatesView(QWidget):
    """Live player/enemy buff & debuff tracker with optional turn bars and icons."""

    def __init__(
        self,
        scope: str = "all",
        on_edit_rule: Callable[[str], None] | None = None,
        on_toggle_sound: Callable[[bool], None] | None = None,
    ) -> None:
        super().__init__()
        self.scope = scope
        self._on_edit_rule = on_edit_rule
        self._on_toggle_sound = on_toggle_sound
        self._render_sig: tuple[Any, ...] | None = None
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)

        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        self.summary_lbl = QLabel(tr("summary_no_states"))
        self.summary_lbl.setStyleSheet(
            "color: #93a7b0; font-size: 10px; background: transparent; border: none;"
        )
        hdr.addWidget(self.summary_lbl, 1)

        self.sound_btn = _bind_i18n(
            QPushButton(tr("btn_sound_end")), "btn_sound_end", tip_key="tip_sound_end"
        )
        self.sound_btn.setCheckable(True)
        self.sound_btn.setFixedHeight(19)
        self.sound_btn.clicked.connect(
            lambda chk: self._on_toggle_sound(chk) if self._on_toggle_sound else None
        )
        hdr.addWidget(self.sound_btn)
        outer.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

        self.expired_lbl = QLabel("")
        self.expired_lbl.setWordWrap(True)
        self.expired_lbl.setStyleSheet(
            "color: #8fa0a8; font-size: 9px; background: transparent; border: none;"
        )
        self.expired_lbl.setVisible(False)
        outer.addWidget(self.expired_lbl)

    def _style_sound_btn(self, enabled: bool) -> None:
        if enabled:
            self.sound_btn.setStyleSheet(
                "QPushButton { background: rgba(40, 158, 176, 75); color: #cdeff4; "
                "border: 1px solid #2fa8b8; border-radius: 3px; font-size: 9px; font-weight: bold; padding: 0px 6px; }"
            )
        else:
            self.sound_btn.setStyleSheet(
                "QPushButton { background: #1c2227; color: #7e8f96; "
                "border: 1px solid #303c44; border-radius: 3px; font-size: 9px; padding: 0px 6px; }"
            )

    def _build_state_card(
        self,
        st: ActiveState,
        enemy_breeds: dict[str, int] | None = None,
        current_turn: int = 0,
    ) -> QFrame:
        def _clicked() -> None:
            if self._on_edit_rule is not None:
                self._on_edit_rule(st.name)

        card = _ClickableStateCard(_clicked)
        if st.duration_mode == "turns" and st.remaining_turns == 1:
            card.setStyleSheet(
                "QFrame { background: rgba(42, 23, 21, 226); border: 1px solid #c95d47; border-radius: 4px; }"
            )
        elif st.duration_mode == "infinite":
            card.setStyleSheet(
                "QFrame { background: rgba(16, 26, 28, 226); border: 1px solid #276468; border-radius: 4px; }"
            )
        else:
            card.setStyleSheet(_PANEL_QSS)

        desc = state_description(st.name, lang=get_language())
        elapsed = (
            max(1, current_turn - st.applied_turn + 1)
            if current_turn > 0 and st.applied_turn > 0
            else 0
        )
        tip = f"{desc}\n\n" if desc else ""
        if elapsed:
            tip += tr("state_elapsed_tip", applied=st.applied_turn, n=elapsed) + "\n\n"
        card.setToolTip(f"{tip}{tr('state_card_tip')}")

        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(6, 4, 6, 4)
        vbox.setSpacing(3)

        row = QHBoxLayout()
        row.setSpacing(6)
        if not st.is_player:
            bid = enemy_breeds.get(st.target) if enemy_breeds else None
            row.addWidget(_make_monster_portrait_label(bid, st.target, width=26, height=16))
        ico_lbl = QLabel()
        ico_lbl.setFixedSize(20, 20)
        ico_lbl.setAlignment(Qt.AlignCenter)
        ico_lbl.setStyleSheet("background: transparent; border: none;")
        pm = load_state_qpixmap(st.name, 20) or load_game_qpixmap("spell", 16, "#9ed0d8")
        if pm is not None and not pm.isNull():
            ico_lbl.setPixmap(pm)
        row.addWidget(ico_lbl)

        txt_col = QVBoxLayout()
        txt_col.setContentsMargins(0, 0, 0, 0)
        txt_col.setSpacing(0)
        disp_state = state_display_name(st.name)
        disp_target = (
            monster_display_name(st.target, breed_id=enemy_breeds.get(st.target) if enemy_breeds else None)
            if not st.is_player
            else st.target
        )
        sub_part = f" · <span style='color:#d88c7a;'>{html.escape(disp_target)}</span>" if not st.is_player else ""
        aura_part = f" <span style='color:#7bc7d4;'>{html.escape(tr('state_aura'))}</span>" if st.is_aura else ""
        title_lbl = QLabel(
            f"<b style='color:#f2ead9;'>{html.escape(disp_state)}</b>"
            f" <span style='color:#e5b55c;'>{html.escape(tr('state_lvl', lvl=st.level))}</span>"
            f"{aura_part}{sub_part}"
        )
        title_lbl.setWordWrap(True)
        title_lbl.setTextFormat(Qt.RichText)
        title_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
        txt_col.addWidget(title_lbl)
        if desc:
            desc_lbl = QLabel(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet(
                "color: #93a7b0; font-size: 8.5px; background: transparent; border: none;"
            )
            txt_col.addWidget(desc_lbl)
        row.addLayout(txt_col, 1)

        badge = QLabel()
        badge.setAlignment(Qt.AlignCenter)
        if st.duration_mode == "turns" and st.remaining_turns is not None:
            col = "#ffb9aa" if st.remaining_turns <= 1 else ("#f2dc7e" if st.remaining_turns == 2 else "#7ad4e4")
            bg = "rgba(180, 72, 54, 90)" if st.remaining_turns <= 1 else "rgba(35, 112, 126, 95)"
            badge.setText(f"{st.remaining_turns}t")
            badge.setStyleSheet(
                f"color: {col}; background: {bg}; border: 1px solid {col}; "
                "border-radius: 3px; font-size: 10px; font-weight: bold; padding: 1px 6px;"
            )
        elif st.duration_mode == "infinite":
            badge.setText("∞")
            badge.setStyleSheet(
                "color: #6ee0c8; background: rgba(25, 84, 76, 95); border: 1px solid #3bb89e; "
                "border-radius: 3px; font-size: 11px; font-weight: bold; padding: 0px 6px;"
            )
        else:
            badge.setText(f"+{elapsed}t" if elapsed else f"T{st.applied_turn}")
            badge.setToolTip(
                tr("state_elapsed_tip", applied=st.applied_turn, n=elapsed)
                if elapsed
                else ""
            )
            badge.setStyleSheet(
                "color: #9bb0b8; background: rgba(28, 36, 42, 180); border: 1px solid #35454e; "
                "border-radius: 3px; font-size: 9px; padding: 1px 5px;"
            )
        row.addWidget(badge)
        vbox.addLayout(row)

        if st.duration_mode == "turns" and st.max_turns and st.remaining_turns is not None:
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(3)
            bar.setRange(0, max(1, st.max_turns))
            bar.setValue(max(0, min(st.max_turns, st.remaining_turns)))
            chunk = "#e06c53" if st.remaining_turns <= 1 else ("#e5b55c" if st.remaining_turns == 2 else "#2fa8b8")
            bar.setStyleSheet(
                "QProgressBar { background: #192026; border: none; border-radius: 1px; }"
                f"QProgressBar::chunk {{ background: {chunk}; border-radius: 1px; }}"
            )
            vbox.addWidget(bar)

        return card

    def update_states(
        self,
        state: WakfuState,
        cfg: dict[str, Any],
        fight: FightStats | None,
        force: bool = False,
    ) -> None:
        """Render current player and/or enemy active states."""
        snd_on = bool(cfg.get("state_expire_sound", True))
        if self.sound_btn.isChecked() != snd_on:
            self.sound_btn.setChecked(snd_on)
        self._style_sound_btn(snd_on)

        active_fight = fight if (fight is not None and fight.active) else None
        p_states = active_fight.player_states() if (active_fight and self.scope in ("all", "player")) else []
        e_states = active_fight.enemy_states() if (active_fight and self.scope in ("all", "enemies")) else []
        total = len(p_states) + len(e_states)
        self.summary_lbl.setText(
            tr("states_active_n", n=total) if active_fight else tr("states_explore")
        )

        exp_top = active_fight.recent_expired_states[0] if (active_fight and active_fight.recent_expired_states) else None
        if exp_top is not None:
            t_who, e_name, is_p, clk = exp_top
            disp_who = (
                monster_display_name(t_who, breed_id=active_fight.enemy_breeds.get(t_who))
                if (not is_p and active_fight is not None)
                else t_who
            )
            who_str = "" if is_p else f" ({disp_who})"
            self.expired_lbl.setText(
                tr("states_last_exp", name=state_display_name(e_name), who=who_str, clk=clk)
            )
            self.expired_lbl.setVisible(True)
        else:
            self.expired_lbl.setVisible(False)

        sig = (
            get_language(),
            id(active_fight) if active_fight else None,
            active_fight.turns if active_fight else 0,
            state.state_rules_version,
            tuple(
                (st.target, st.name, st.level, st.duration_mode, st.remaining_turns, st.max_turns, st.applied_turn)
                for st in (*p_states, *e_states)
            ),
            exp_top,
        )
        if not force and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)
        if not p_states and not e_states:
            hint_txt = (
                tr("states_empty_explore")
                if active_fight is None
                else tr("states_empty_combat")
            )
            empty = QLabel(hint_txt)
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 10px;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        ebreeds = active_fight.enemy_breeds if active_fight else {}
        if p_states:
            if self.scope == "all":
                self.list_layout.addWidget(
                    _make_section_header(tr("states_mine_hdr", n=len(p_states)))
                )
            for st in p_states:
                self.list_layout.addWidget(
                    self._build_state_card(st, ebreeds, active_fight.turns if active_fight else 0)
                )

        if e_states:
            if self.scope == "all":
                self.list_layout.addWidget(
                    _make_section_header(tr("states_enemies_hdr", n=len(e_states)))
                )
            for st in e_states:
                self.list_layout.addWidget(
                    self._build_state_card(st, ebreeds, active_fight.turns if active_fight else 0)
                )

        self.list_layout.addStretch()


def _make_segmented_pill_css(active: bool) -> str:
    if active:
        return (
            "QPushButton { background: rgba(40, 158, 176, 85); color: #eef9fc; "
            "border: 1px solid #48b9c7; border-radius: 4px; font-size: 9px; "
            "font-weight: bold; padding: 2px 8px; }"
        )
    return (
        "QPushButton { background: #182026; color: #8da0a8; "
        "border: 1px solid #2b3840; border-radius: 4px; font-size: 9px; padding: 2px 8px; }"
        "QPushButton:hover { color: #e2ecef; border-color: #397a86; }"
    )


class LootView(QWidget):
    """Reusable combat / character / global-session drop tracker with Wakfu item icons, official rarities, and farm goal ETA."""

    def __init__(
        self,
        on_set_goal: Callable[[str, int], None] | None = None,
    ) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._on_set_goal = on_set_goal
        self._scope = "session"
        self._rarity_filter = "all"  # "all" | "rare" | "mythic"
        self._local_goal: dict[str, Any] = {}
        self._render_sig: Any = None
        self._last_args: tuple[
            FightStats | None,
            SessionStats | None,
            GlobalSessionSummary | None,
            dict[str, Any] | None,
        ] = (None, None, None, None)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        self.btn_ses = _bind_i18n(QPushButton(tr("scope_char")), "scope_char")
        self.btn_glb = _bind_i18n(QPushButton(tr("scope_global")), "scope_global")
        self.btn_cmb = _bind_i18n(QPushButton(tr("scope_fight")), "scope_fight")
        for b, sc in (
            (self.btn_cmb, "fight"),
            (self.btn_ses, "session"),
            (self.btn_glb, "global"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(21)
            b.clicked.connect(lambda _c=False, s=sc: self._set_scope(s))
            hdr.addWidget(b)
        hdr.addStretch()
        self.total_lbl = QLabel(tr("loot_total", qty=0, kinds=0))
        self.total_lbl.setStyleSheet(
            "color: #9be0b0; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(self.total_lbl)
        outer.addLayout(hdr)

        # Rarity filter row: All | Rare+ | Mythic+
        filt_row = QHBoxLayout()
        filt_row.setSpacing(4)
        self.btn_rar_all = _bind_i18n(QPushButton(tr("loot_filter_all")), "loot_filter_all")
        self.btn_rar_rare = _bind_i18n(QPushButton(tr("loot_filter_rare")), "loot_filter_rare")
        self.btn_rar_mythic = _bind_i18n(
            QPushButton(tr("loot_filter_mythic")), "loot_filter_mythic"
        )
        for b, rk in (
            (self.btn_rar_all, "all"),
            (self.btn_rar_rare, "rare"),
            (self.btn_rar_mythic, "mythic"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(20)
            b.clicked.connect(lambda _c=False, r=rk: self._set_rarity_filter(r))
            filt_row.addWidget(b)
        filt_row.addStretch(1)
        outer.addLayout(filt_row)

        # Compact Farm Goal & Drop-Rate ETA bar
        goal_card = QFrame()
        goal_card.setStyleSheet(
            "QFrame { background: rgba(18, 22, 28, 205); border: 1px solid #353e48; border-radius: 5px; }"
        )
        gc_lay = QVBoxLayout(goal_card)
        gc_lay.setContentsMargins(7, 5, 7, 5)
        gc_lay.setSpacing(4)

        g_row = QHBoxLayout()
        g_row.setSpacing(4)
        self.goal_item_edit = QLineEdit()
        self.goal_item_edit.setPlaceholderText(tr("loot_goal_item_ph"))
        self.goal_item_edit.setStyleSheet(
            "QLineEdit { background: #14181f; color: #f2ead9; border: 1px solid #3e4752; "
            "border-radius: 3px; padding: 2px 6px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #e8d189; }"
        )
        self.goal_item_edit.returnPressed.connect(self._apply_goal_from_inputs)
        g_row.addWidget(self.goal_item_edit, 1)

        self.goal_target_spin = QSpinBox()
        self.goal_target_spin.setRange(1, 99999)
        self.goal_target_spin.setValue(100)
        self.goal_target_spin.setFixedWidth(58)
        self.goal_target_spin.setStyleSheet(
            "QSpinBox { background: #14181f; color: #f4e2a4; border: 1px solid #3e4752; "
            "border-radius: 3px; padding: 1px 4px; font-size: 10px; font-weight: bold; }"
        )
        g_row.addWidget(self.goal_target_spin)

        gbtn_css = (
            "QPushButton { background: #232a32; color: #efe7d5; border: 1px solid #48525e; "
            "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 2px 7px; }"
            "QPushButton:hover { background: #463f31; border-color: #e8d189; }"
        )
        self.goal_set_btn = _bind_i18n(QPushButton(tr("loot_goal_set")), "loot_goal_set")
        self.goal_set_btn.setCursor(Qt.PointingHandCursor)
        self.goal_set_btn.setStyleSheet(gbtn_css)
        self.goal_set_btn.clicked.connect(self._apply_goal_from_inputs)
        g_row.addWidget(self.goal_set_btn)

        self.goal_clear_btn = QPushButton(tr("loot_goal_clear"))
        self.goal_clear_btn.setFixedWidth(22)
        self.goal_clear_btn.setCursor(Qt.PointingHandCursor)
        self.goal_clear_btn.setStyleSheet(gbtn_css)
        self.goal_clear_btn.clicked.connect(self._clear_goal)
        g_row.addWidget(self.goal_clear_btn)
        gc_lay.addLayout(g_row)

        self.goal_bar = QProgressBar()
        self.goal_bar.setFixedHeight(6)
        self.goal_bar.setTextVisible(False)
        self.goal_bar.setStyleSheet(
            "QProgressBar { background: #14181f; border: 1px solid #303842; border-radius: 3px; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 #49b879, stop:1 #e8d189); border-radius: 2px; }"
        )
        self.goal_bar.setVisible(False)
        gc_lay.addWidget(self.goal_bar)

        self.goal_status_lbl = QLabel("")
        self.goal_status_lbl.setWordWrap(True)
        self.goal_status_lbl.setStyleSheet(
            "color: #d6dfcf; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        self.goal_status_lbl.setVisible(False)
        gc_lay.addWidget(self.goal_status_lbl)
        outer.addWidget(goal_card)

        scroll = _FitWidthScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        self._sync_scope_buttons()

    def _sync_scope_buttons(self) -> None:
        self.btn_cmb.setStyleSheet(_make_segmented_pill_css(self._scope == "fight"))
        self.btn_ses.setStyleSheet(_make_segmented_pill_css(self._scope == "session"))
        self.btn_glb.setStyleSheet(_make_segmented_pill_css(self._scope == "global"))
        self.btn_rar_all.setStyleSheet(_make_segmented_pill_css(self._rarity_filter == "all"))
        self.btn_rar_rare.setStyleSheet(_make_segmented_pill_css(self._rarity_filter == "rare"))
        self.btn_rar_mythic.setStyleSheet(
            _make_segmented_pill_css(self._rarity_filter == "mythic")
        )

    def _set_scope(self, scope: str) -> None:
        if scope == self._scope:
            return
        self._scope = scope
        self._sync_scope_buttons()
        self._render_sig = None
        self.update_loot(*self._last_args[:3], rebuild=True, farm_goal=self._last_args[3])

    def _set_rarity_filter(self, rarity_filter: str) -> None:
        if rarity_filter == self._rarity_filter:
            return
        self._rarity_filter = rarity_filter
        self._sync_scope_buttons()
        self._render_sig = None
        self.update_loot(*self._last_args[:3], rebuild=True, farm_goal=self._last_args[3])

    def _apply_goal_from_inputs(self) -> None:
        item = self.goal_item_edit.text().strip()
        target = int(self.goal_target_spin.value())
        if not item:
            self._clear_goal()
            return
        self._local_goal = {"item": item, "target": target}
        if self._on_set_goal is not None:
            self._on_set_goal(item, target)
        else:
            self._render_sig = None
            self.update_loot(*self._last_args[:3], rebuild=True, farm_goal=self._local_goal)

    def _clear_goal(self) -> None:
        self.goal_item_edit.clear()
        self._local_goal = {}
        if self._on_set_goal is not None:
            self._on_set_goal("", 0)
        else:
            self._render_sig = None
            self.update_loot(*self._last_args[:3], rebuild=True, farm_goal={})

    def _pick_item_as_goal(self, item_name: str) -> None:
        self.goal_item_edit.setText(item_name)
        self._apply_goal_from_inputs()

    def update_loot(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        global_summary: GlobalSessionSummary | None = None,
        rebuild: bool = False,
        farm_goal: dict[str, Any] | None = None,
    ) -> None:
        """Render aggregated item drops with official icons, Wakfu rarity badges, filter, and farm goal ETA."""
        eff_goal = farm_goal if farm_goal is not None else self._local_goal
        self._last_args = (fight, session, global_summary, eff_goal)

        if self._scope == "fight" and fight is not None:
            raw_map = fight.drops_by_item or {n: q for q, n in fight.drops}
            total_qty = fight.drops_count
            fights_n = 1
        elif self._scope == "global" and global_summary is not None:
            raw_map = global_summary.drops_by_item
            total_qty = global_summary.drops_count
            fights_n = max(0, global_summary.fights)
        elif session is not None:
            raw_map = session.drops_by_item
            total_qty = session.drops_count
            fights_n = max(0, session.fights)
        else:
            raw_map = {}
            total_qty = 0
            fights_n = 0

        # Update Farm Goal progress bar + drop-rate ETA
        goal_item = str(eff_goal.get("item", "")).strip() if isinstance(eff_goal, dict) else ""
        goal_target = int(eff_goal.get("target", 0)) if isinstance(eff_goal, dict) else 0
        self.goal_item_edit.setPlaceholderText(tr("loot_goal_item_ph"))
        if goal_item and goal_target > 0:
            if not self.goal_item_edit.hasFocus() and self.goal_item_edit.text().strip() != goal_item:
                self.goal_item_edit.setText(goal_item)
            if not self.goal_target_spin.hasFocus() and self.goal_target_spin.value() != goal_target:
                self.goal_target_spin.setValue(goal_target)
            gl_low = goal_item.lower()
            cur_goal_qty = sum(
                int(q)
                for nm, q in raw_map.items()
                if gl_low in nm.lower() or gl_low in item_display_name(nm).lower()
            )
            pct = min(100, int(round((cur_goal_qty / max(1, goal_target)) * 100)))
            self.goal_bar.setMaximum(max(1, goal_target))
            self.goal_bar.setValue(min(goal_target, cur_goal_qty))
            self.goal_bar.setVisible(True)
            self.goal_status_lbl.setVisible(True)
            if cur_goal_qty >= goal_target:
                self.goal_status_lbl.setStyleSheet(
                    "color: #f4e2a4; font-size: 10px; font-weight: bold; background: transparent; border: none;"
                )
                self.goal_status_lbl.setText(
                    tr("loot_goal_done", cur=cur_goal_qty, target=goal_target)
                )
            elif cur_goal_qty > 0 and fights_n > 0:
                rate = cur_goal_qty / float(fights_n)
                rem = max(1, goal_target - cur_goal_qty)
                eta = max(1, int((rem / rate) + 0.999))
                self.goal_status_lbl.setStyleSheet(
                    "color: #9be0b0; font-size: 10px; font-weight: bold; background: transparent; border: none;"
                )
                self.goal_status_lbl.setText(
                    tr(
                        "loot_goal_rate",
                        cur=cur_goal_qty,
                        target=goal_target,
                        pct=pct,
                        rate=f"{rate:.2f}",
                        eta=eta,
                    )
                )
            else:
                self.goal_status_lbl.setStyleSheet(
                    "color: #a9b4c0; font-size: 10px; background: transparent; border: none;"
                )
                self.goal_status_lbl.setText(
                    tr("loot_goal_rate_idle", cur=cur_goal_qty, target=goal_target, pct=pct)
                )
        else:
            self.goal_bar.setVisible(False)
            self.goal_status_lbl.setVisible(False)

        enriched: list[tuple[str, int, tuple[int, ...], str, str]] = []
        for item_name, qty in raw_map.items():
            rars = load_item_rarity(item_name)
            if not _passes_min_rarity(rars, self._rarity_filter):
                continue
            rlbl, rcol = format_item_rarity(rars, tr)
            enriched.append((item_name, int(qty), rars, rlbl, rcol))

        enriched.sort(
            key=lambda it: (-(max(it[2]) if it[2] else 1), -it[1], it[0].lower())
        )
        self.total_lbl.setText(tr("loot_total", qty=total_qty, kinds=len(raw_map)))
        sig = (
            get_language(),
            self._scope,
            self._rarity_filter,
            tuple((it[0], it[1], it[3]) for it in enriched[:40]),
            total_qty,
        )
        if not rebuild and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)
        if not raw_map:
            empty_msg = {
                "fight": tr("loot_empty_fight"),
                "global": tr("loot_empty_global"),
            }.get(self._scope, tr("loot_empty_ses"))
            empty = QLabel(empty_msg)
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        if not enriched:
            empty = QLabel(tr("loot_filter_empty"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #8c96a0; font-size: 10px; background: transparent; border: none; padding: 12px;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        for item_name, qty, _rars, rlbl, rcol in enriched[:40]:
            disp_item = item_display_name(item_name)
            card = _ClickableStateCard(lambda nm=disp_item: self._pick_item_as_goal(nm))
            card.setToolTip(tr("loot_goal_pick_tip"))
            card.setStyleSheet(
                f"QFrame {{ background: rgba(24, 28, 34, 224); border: 1px solid #353d47; "
                f"border-left: 3px solid {rcol}; border-radius: 4px; }}"
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(6, 4, 7, 4)
            row.setSpacing(6)
            row.addWidget(_make_item_icon_label(item_name, 22))
            nm_lbl = QLabel(disp_item)
            nm_lbl.setWordWrap(True)
            nm_lbl.setStyleSheet(
                "color: #eee6d3; font-size: 10px; font-weight: bold; background: transparent; border: none;"
            )
            row.addWidget(nm_lbl, 1)
            if rlbl:
                row.addWidget(_make_pill_badge(rlbl, rcol))
            q_lbl = QLabel(f"x{fmt_int(qty)}")
            q_lbl.setStyleSheet(
                "color: #f2dc7e; background: rgba(66, 54, 22, 165); border: 1px solid #96793b; "
                "border-radius: 3px; font-size: 10px; font-weight: bold; padding: 1px 6px;"
            )
            row.addWidget(q_lbl)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()


class PartyView(QWidget):
    """Reusable ally/party damage & healing comparison meter."""

    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._scope = "fight"
        self._render_sig: Any = None
        self._last_args: tuple[FightStats | None, SessionStats | None, float] = (None, None, 1.0)
        self._last_extras: dict[str, Any] = {"history": None, "local_name": ""}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        hdr = QHBoxLayout()
        hdr.setSpacing(4)
        self.btn_cmb = _bind_i18n(QPushButton(tr("scope_fight")), "scope_fight")
        self.btn_ses = _bind_i18n(QPushButton(tr("scope_ses")), "scope_ses")
        for b, sc in ((self.btn_cmb, "fight"), (self.btn_ses, "session")):
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(20)
            b.clicked.connect(lambda _c=False, s=sc: self._set_scope(s))
            hdr.addWidget(b)
        hdr.addStretch()
        self.summary_lbl = QLabel(tr("allies_zero"))
        self.summary_lbl.setStyleSheet(
            "color: #8fd0da; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(self.summary_lbl)
        outer.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        self._sync_scope_buttons()

    def _sync_scope_buttons(self) -> None:
        self.btn_cmb.setStyleSheet(_make_segmented_pill_css(self._scope == "fight"))
        self.btn_ses.setStyleSheet(_make_segmented_pill_css(self._scope == "session"))

    def _set_scope(self, scope: str) -> None:
        if scope == self._scope:
            return
        self._scope = scope
        self._sync_scope_buttons()
        self._render_sig = None
        self.update_party(*self._last_args, rebuild=True, **self._last_extras)

    @staticmethod
    def _ally_tip_key(roles: tuple[str, ...]) -> str:
        rs = set(roles)
        if rs & {"Tanque", "Protección"}:
            return "party_tip_tank"
        if rs & {"Curas", "Apoyo", "Invocación"}:
            return "party_tip_support"
        return "party_tip_dps"

    def update_party(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        now_wall: float,
        rebuild: bool = False,
        history: list[FightStats] | None = None,
        local_name: str = "",
    ) -> None:
        """Render tactical party board: vitals, active states and support hints (no ally damage rankings)."""
        self._last_args = (fight, session, now_wall)
        self._last_extras = {"history": history, "local_name": local_name or ""}
        rows_data: list[dict[str, Any]] = []
        dur = 1.0
        if self._scope == "fight" and fight is not None:
            dur = max(1.0, fight.duration(now_wall if fight.active else None))
            states_by_target: dict[str, list[str]] = {}
            for st in fight.active_states.values():
                if st.is_player:
                    states_by_target.setdefault(st.target, []).append(st.name)
            for m in fight.party_ranking():
                rows_data.append(
                    {
                        "name": m.name,
                        "breed_id": m.breed_id,
                        "is_local": m.is_local_player,
                        "dmg": m.damage_dealt,
                        "taken": m.damage_taken,
                        "heal_done": m.healing_done,
                        "heal_recv": m.healing_received,
                        "armor": m.armor,
                        "ko": m.ko,
                        "recent": fight.recent_damage_taken(m.name),
                        "states": states_by_target.get(m.name, []),
                        "fights": 0,
                    }
                )
            rows_data.sort(key=lambda r: (r["ko"], -r["recent"], -r["taken"]))
        elif session is not None:
            dur = max(1.0, session.total_fight_duration)
            fight_counts: dict[str, int] = {}
            for hf in history or []:
                for pn in hf.party_members:
                    fight_counts[pn] = fight_counts.get(pn, 0) + 1
            all_names = (
                set(session.party_damage)
                | set(session.party_healing)
                | set(session.party_breeds)
            )
            loc = (local_name or "").strip()
            for nm in sorted(
                all_names,
                key=lambda k: (
                    session.party_healing.get(k, 0),
                    session.party_damage.get(k, 0),
                ),
                reverse=True,
            ):
                rows_data.append(
                    {
                        "name": nm,
                        "breed_id": session.party_breeds.get(nm),
                        "is_local": bool(loc and nm == loc),
                        "dmg": session.party_damage.get(nm, 0),
                        "taken": 0,
                        "heal_done": session.party_healing.get(nm, 0),
                        "heal_recv": 0,
                        "armor": 0,
                        "ko": False,
                        "recent": 0,
                        "states": [],
                        "fights": fight_counts.get(nm, 0),
                    }
                )

        total_dmg = sum(r["dmg"] for r in rows_data)
        self.summary_lbl.setText(
            tr("allies_summary", n=len(rows_data), dmg=fmt_compact(total_dmg))
            if rows_data
            else tr("party_none")
        )
        sig = (
            get_language(),
            self._scope,
            int(dur) if (fight and fight.active and self._scope == "fight") else 0,
            tuple(
                (
                    r["name"],
                    r["breed_id"],
                    r["is_local"],
                    r["dmg"],
                    r["taken"],
                    r["heal_done"],
                    r["heal_recv"],
                    r["armor"],
                    r["ko"],
                    r["recent"],
                    tuple(r["states"]),
                    r["fights"],
                )
                for r in rows_data
            ),
        )
        if not rebuild and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)
        if not rows_data:
            empty = QLabel(tr("party_empty"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        max_recent = max((r["recent"] for r in rows_data), default=0) or 1
        max_heal = max((r["heal_done"] for r in rows_data), default=0) or 1
        for r in rows_data[:12]:
            nm = r["name"]
            bid = r["breed_id"]
            is_local = r["is_local"]
            roles = BREED_ROLES.get(bid or -1, ())
            cls_txt = breed_name(bid) or ""
            card = QFrame()
            card.setStyleSheet(
                "QFrame { background: rgba(20, 42, 49, 220); border: 1px solid #3f8d9c; border-radius: 4px; }"
                if is_local
                else _PANEL_QSS
            )
            vbox = QVBoxLayout(card)
            vbox.setContentsMargins(6, 4, 6, 4)
            vbox.setSpacing(3)

            row = QHBoxLayout()
            row.setSpacing(5)
            crest = QLabel()
            crest.setFixedSize(18, 18)
            crest.setAlignment(Qt.AlignCenter)
            crest.setStyleSheet("background: transparent; border: none;")
            c_img = load_breed_icon(bid, tint="#f2dc7e" if is_local else "#cdeef4")
            pm = (
                pil_to_qpixmap(c_img).scaled(18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                if c_img is not None
                else load_game_qpixmap("battle", 14, "#9ed0d8")
            )
            if pm is not None and not pm.isNull():
                crest.setPixmap(pm)
            row.addWidget(crest)

            nm_col = "#f2dc7e" if is_local else "#eee6d3"
            ko_tag = ' <b style="color:#ff9b90;">[KO]</b>' if r["ko"] else ""
            cls_tag = (
                f' <span style="color:#8fa0a8;">({html.escape(cls_txt)})</span>'
                if cls_txt
                else ""
            )
            nm_lbl = QLabel(
                f'<b style="color:{nm_col};">{html.escape(nm)}</b>{ko_tag}{cls_tag}'
            )
            nm_lbl.setTextFormat(Qt.RichText)
            nm_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            row.addWidget(nm_lbl, 1)

            chips: list[str] = []
            if r["states"]:
                chips.append(
                    f'<span style="color:#9ecdf2;">{html.escape(tr("states_active_n", n=len(r["states"])))}</span>'
                )
            if r["fights"]:
                chips.append(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("party_fights_lbl", n=r["fights"]))}</span>'
                )
            if chips:
                chip_lbl = QLabel(" · ".join(chips))
                chip_lbl.setTextFormat(Qt.RichText)
                chip_lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                row.addWidget(chip_lbl)
            vbox.addLayout(row)

            # Tactical vitals: own damage for the local player; defensive stats for everyone
            parts: list[str] = []
            if is_local and r["dmg"] > 0:
                pct = int(round((r["dmg"] * 100) / total_dmg)) if total_dmg > 0 else 0
                parts.append(
                    f'{_format_damage_html(fmt_compact(r["dmg"]), "", show_light_badge=False)}'
                    f' <span style="color:#8fa0a8;">({pct}%)</span>'
                )
            if self._scope == "fight":
                if r["taken"] > 0:
                    parts.append(
                        f'<span style="color:#e8a0a0;">{html.escape(tr("party_received_lbl", n=fmt_compact(r["taken"])))}</span>'
                    )
                if r["heal_recv"] > 0:
                    parts.append(
                        f'<span style="color:#7ab839;">{html.escape(tr("party_healed_lbl", n=fmt_compact(r["heal_recv"])))}</span>'
                    )
                if r["armor"] > 0:
                    parts.append(
                        f'<span style="color:#b9a7e8;">{html.escape(tr("party_armor_lbl", n=fmt_compact(r["armor"])))}</span>'
                    )
            elif not is_local and r["heal_done"] > 0:
                parts.append(
                    f'<span style="color:#7ab839;">+{fmt_compact(r["heal_done"])}✚</span>'
                )
            badges: list[str] = []
            if not r["ko"] and self._scope == "fight" and r["recent"] >= 500:
                heal_ratio = r["heal_recv"] / max(1, r["taken"])
                if heal_ratio < 0.25:
                    badges.append(
                        f'<b style="color:#ff9b90;">{html.escape(tr("party_needs_heal"))}</b>'
                    )
                if (
                    r["armor"] < 500
                    and set(roles) & {"Tanque", "Protección"}
                ):
                    badges.append(
                        f'<b style="color:#c9b6f2;">{html.escape(tr("party_suggest_armor"))}</b>'
                    )
            if parts or badges:
                stats_html = " · ".join(parts + badges)
                stats_lbl = QLabel(stats_html)
                stats_lbl.setTextFormat(Qt.RichText)
                stats_lbl.setWordWrap(True)
                stats_lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                vbox.addWidget(stats_lbl)

            tip_key = "" if is_local else self._ally_tip_key(roles)
            if tip_key:
                tip_lbl = QLabel(
                    f'<span style="color:#7d8b95;">{html.escape(tr(tip_key))}</span>'
                )
                tip_lbl.setTextFormat(Qt.RichText)
                tip_lbl.setWordWrap(True)
                tip_lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                vbox.addWidget(tip_lbl)

            bar_val = r["recent"] if self._scope == "fight" else r["heal_done"]
            bar_max = max_recent if self._scope == "fight" else max_heal
            if bar_val > 0:
                bar = QProgressBar()
                bar.setTextVisible(False)
                bar.setFixedHeight(4)
                bar.setRange(0, max(1, bar_max))
                bar.setValue(max(0, bar_val))
                bar_col = "#e0705a" if self._scope == "fight" else "#4fbf7f"
                bar.setStyleSheet(
                    "QProgressBar { background: #141a20; border: none; border-radius: 2px; }"
                    f"QProgressBar::chunk {{ background: {bar_col}; border-radius: 2px; }}"
                )
                bar.setToolTip(
                    tr("party_received_lbl", n=fmt_compact(r["recent"]))
                    if self._scope == "fight"
                    else f"+{fmt_compact(r['heal_done'])}"
                )
                vbox.addWidget(bar)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()


class _BestiaryPeekCard(QFrame):
    """Clickable adjacent monster preview wing for the 3-card Bestiary coverflow."""

    def __init__(self, direction: int, on_click: Callable[[], None]) -> None:
        super().__init__()
        self._dir = -1 if direction < 0 else 1
        self._on_click = on_click
        self._entry: dict[str, Any] | None = None
        self._compact = False
        self._hover_t = 0.0
        self.setCursor(Qt.PointingHandCursor)
        self.setMouseTracking(True)
        self.setStyleSheet("background: transparent; border: none;")
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setFixedWidth(96)
        self.setFixedHeight(192)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 22, 6, 10)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignCenter)

        self._pic_box = QFrame()
        self._pic_box.setFixedSize(64, 64)
        self._pic_box.setStyleSheet(
            "QFrame { background: rgba(14, 19, 27, 225); border: 1px solid #4d5663; border-radius: 7px; }"
        )
        pl = QVBoxLayout(self._pic_box)
        pl.setContentsMargins(2, 2, 2, 2)
        self._pic_lbl = QLabel()
        self._pic_lbl.setAlignment(Qt.AlignCenter)
        self._pic_lbl.setStyleSheet("background: transparent; border: none;")
        pl.addWidget(self._pic_lbl)
        lay.addWidget(self._pic_box, 0, Qt.AlignHCenter)

        self._name_lbl = QLabel("")
        self._name_lbl.setAlignment(Qt.AlignCenter)
        self._name_lbl.setWordWrap(True)
        self._name_lbl.setMaximumHeight(32)
        self._name_lbl.setStyleSheet(
            "color: #d9cfba; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        lay.addWidget(self._name_lbl)

        self._sub_lbl = QLabel("")
        self._sub_lbl.setAlignment(Qt.AlignCenter)
        self._sub_lbl.setStyleSheet(
            "color: #8b9da6; font-size: 9px; background: transparent; border: none;"
        )
        lay.addWidget(self._sub_lbl)

    def _on_hover_val(self, val: Any) -> None:
        self._hover_t = float(val)
        self.update()

    def enterEvent(self, event: QEvent) -> None:
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self._entry is not None:
            self._on_click()
            event.accept()
            return
        super().mousePressEvent(event)

    def set_compact(self, compact: bool) -> None:
        if compact == self._compact:
            return
        self._compact = compact
        self.setFixedWidth(68 if compact else 96)
        self.setFixedHeight(176 if compact else 192)
        box_sz = 50 if compact else 64
        self._pic_box.setFixedSize(box_sz, box_sz)
        self._sub_lbl.setVisible(not compact)
        if self._entry is not None:
            self.set_entry(self._entry)

    def set_entry(self, entry: dict[str, Any] | None) -> None:
        self._entry = entry
        if entry is None:
            self._pic_lbl.clear()
            self._name_lbl.setText("")
            self._sub_lbl.setText("")
            self.setToolTip("")
            return
        img_sz = 44 if self._compact else 58
        pm = load_monster_qpixmap(
            breed_id=entry.get("breed_id"),
            name=str(entry.get("name") or ""),
            width=img_sz,
            height=img_sz,
        )
        if pm is None or pm.isNull():
            pm = load_game_qpixmap("skull", max(24, img_sz // 2), "#b8766e")
        if pm is not None and not pm.isNull():
            self._pic_lbl.setPixmap(pm)
        else:
            self._pic_lbl.clear()
        nm = monster_display_name(str(entry.get("name") or ""), breed_id=entry.get("breed_id"))
        max_ch = 11 if self._compact else 18
        self._name_lbl.setText(nm if len(nm) <= max_ch else nm[: max_ch - 1] + "…")
        fights = int(entry.get("fights") or 0)
        if entry.get("best_s") is not None:
            self._sub_lbl.setText(f"PB {fmt_stopwatch(entry['best_s'])}")
            self._sub_lbl.setStyleSheet(
                "color: #d9c27c; font-size: 9px; font-weight: bold; background: transparent; border: none;"
            )
        else:
            self._sub_lbl.setText(tr("party_fights_lbl", n=fights))
            self._sub_lbl.setStyleSheet(
                "color: #8b9da6; font-size: 9px; background: transparent; border: none;"
            )
        self.setToolTip(f"{nm} · {tr('party_fights_lbl', n=fights)}")
        self.update()

    def paintEvent(self, _event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        rect = QRectF(1.0, 1.0, max(1.0, w - 2.0), max(1.0, h - 2.0))
        path = QPainterPath()
        path.addRoundedRect(rect, 7.0, 7.0)
        p.setClipPath(path)

        # Directional depth gradient: outer edge recedes slightly into obsidian shadow
        ht = self._hover_t
        bg = QLinearGradient(0.0 if self._dir < 0 else w, 0.0, w if self._dir < 0 else 0.0, 0.0)
        bg.setColorAt(0.0, QColor(14, 17, 23, int(195 + 35 * ht)))
        bg.setColorAt(1.0, QColor(24 + int(10 * ht), 29 + int(10 * ht), 37 + int(10 * ht), int(224 + 24 * ht)))
        p.fillPath(path, bg)

        stone = load_texture_qpixmap("np_window")
        if stone is not None and not stone.isNull():
            p.setOpacity(0.08 + 0.05 * ht)
            p.drawPixmap(
                rect.toRect(),
                stone.scaled(max(1, int(w)), max(1, int(h)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation),
            )
            p.setOpacity(1.0)

        if ht > 0.01:
            glow = QRadialGradient(w * 0.5, h * 0.42, max(w, h) * 0.65)
            glow.setColorAt(0.0, QColor(232, 209, 137, int(56 * ht)))
            glow.setColorAt(1.0, QColor(232, 209, 137, 0))
            p.fillPath(path, glow)

        p.setClipping(False)
        br_r = int(68 + (232 - 68) * ht)
        br_g = int(77 + (209 - 77) * ht)
        br_b = int(91 + (137 - 91) * ht)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(br_r, br_g, br_b, int(165 + 75 * ht)), 1.0 + 0.4 * ht))
        p.drawPath(path)

        # Crisp directional chevron in top corner
        chev = "◀" if self._dir < 0 else "▶"
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(int(148 + 96 * ht), int(140 + 82 * ht), int(112 + 34 * ht), int(195 + 60 * ht)))
        cr = QRectF(7.0, 5.0, w - 14.0, 16.0)
        p.drawText(cr, (Qt.AlignLeft if self._dir < 0 else Qt.AlignRight) | Qt.AlignVCenter, chev)
        p.end()


class _BestiaryHeroCard(QFrame):
    """Wakfu Encyclopedia showcase card with obsidian plaque art, KPI grid, and rarity drops."""

    def __init__(self) -> None:
        super().__init__()
        self._accent = "#66cdd9"
        self._narrow = False
        self._entry: dict[str, Any] | None = None
        self.setStyleSheet("background: transparent; border: none;")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumWidth(0)
        self.setMinimumHeight(232)

        root = QHBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(14)

        # Left showcase column: portrait medallion + winrate/PB pills
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 2, 0, 2)
        left_col.setSpacing(7)
        left_col.setAlignment(Qt.AlignVCenter | Qt.AlignHCenter)

        self._pic_frame = QFrame()
        self._pic_frame.setFixedSize(124, 124)
        self._pic_frame.setStyleSheet(
            "QFrame { background: qradialgradient(cx:0.5, cy:0.45, radius:0.65, "
            "stop:0 #233042, stop:0.65 #131a24, stop:1 #0b0f16); "
            "border: 1px solid #8a7549; border-radius: 9px; }"
        )
        pl = QVBoxLayout(self._pic_frame)
        pl.setContentsMargins(4, 4, 4, 4)
        self._hero_pic = QLabel()
        self._hero_pic.setAlignment(Qt.AlignCenter)
        self._hero_pic.setStyleSheet("background: transparent; border: none;")
        pl.addWidget(self._hero_pic)
        left_col.addWidget(self._pic_frame, 0, Qt.AlignHCenter)

        badges_row = QHBoxLayout()
        badges_row.setContentsMargins(0, 0, 0, 0)
        badges_row.setSpacing(4)
        badges_row.setAlignment(Qt.AlignCenter)
        self._wr_pill = QLabel("")
        self._wr_pill.setAlignment(Qt.AlignCenter)
        self._pb_pill = QLabel("")
        self._pb_pill.setAlignment(Qt.AlignCenter)
        badges_row.addWidget(self._wr_pill)
        badges_row.addWidget(self._pb_pill)
        left_col.addLayout(badges_row)
        root.addLayout(left_col, 0)

        # Right telemetry panel
        info = QVBoxLayout()
        info.setContentsMargins(0, 0, 0, 0)
        info.setSpacing(6)

        self._name_lbl = QLabel("")
        self._name_lbl.setWordWrap(True)
        self._name_lbl.setStyleSheet(
            "color: #f6e296; font-size: 15px; font-weight: bold; background: transparent; border: none;"
        )
        info.addWidget(self._name_lbl)

        self._seen_lbl = QLabel("")
        self._seen_lbl.setStyleSheet(
            "color: #82959f; font-size: 9px; background: transparent; border: none;"
        )
        info.addWidget(self._seen_lbl)

        # 2x2 KPI Telemetry Grid
        kpi_grid = QGridLayout()
        kpi_grid.setContentsMargins(0, 2, 0, 2)
        kpi_grid.setHorizontalSpacing(6)
        kpi_grid.setVerticalSpacing(5)
        self._kpi_fights = self._make_kpi_tile("battle", "#e8d189")
        self._kpi_hit = self._make_kpi_tile("crit", "#f5a463")
        self._kpi_dmg = self._make_kpi_tile("damage", "#78d2dc")
        self._kpi_kills = self._make_kpi_tile("skull", "#e07b72")
        kpi_grid.addWidget(self._kpi_fights[0], 0, 0)
        kpi_grid.addWidget(self._kpi_hit[0], 0, 1)
        kpi_grid.addWidget(self._kpi_dmg[0], 1, 0)
        kpi_grid.addWidget(self._kpi_kills[0], 1, 1)
        info.addLayout(kpi_grid)

        # Rarity-framed Drops Gallery
        self._drops_wrap = QWidget()
        self._drops_wrap.setStyleSheet("background: transparent; border: none;")
        dl = QVBoxLayout(self._drops_wrap)
        dl.setContentsMargins(0, 2, 0, 0)
        dl.setSpacing(3)
        self._drops_hdr = QLabel("")
        self._drops_hdr.setStyleSheet(
            "color: #93a7b0; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        dl.addWidget(self._drops_hdr)
        self._drops_row = QHBoxLayout()
        self._drops_row.setContentsMargins(0, 0, 0, 0)
        self._drops_row.setSpacing(5)
        dl.addLayout(self._drops_row)
        info.addWidget(self._drops_wrap)

        info.addStretch(1)
        root.addLayout(info, 1)

    @staticmethod
    def _make_kpi_tile(icon_key: str, tint: str) -> tuple[QFrame, QLabel, QLabel]:
        tile = QFrame()
        tile.setStyleSheet(
            "QFrame { background: rgba(11, 15, 21, 205); border: 1px solid rgba(80, 94, 110, 115); "
            "border-radius: 5px; }"
        )
        lay = QVBoxLayout(tile)
        lay.setContentsMargins(7, 4, 7, 5)
        lay.setSpacing(2)
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(4)
        ic = QLabel()
        ic.setFixedSize(12, 12)
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap(icon_key, 11, tint)
        if pm is not None and not pm.isNull():
            ic.setPixmap(pm)
        hdr.addWidget(ic)
        title = QLabel("")
        title.setStyleSheet(
            "color: #8ca0aa; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(title, 1)
        lay.addLayout(hdr)
        val = QLabel("—")
        val.setTextFormat(Qt.RichText)
        val.setStyleSheet(
            "color: #f2ece0; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        lay.addWidget(val)
        return tile, title, val

    def set_narrow(self, narrow: bool) -> None:
        if narrow == self._narrow:
            return
        self._narrow = narrow
        sz = 96 if narrow else 124
        self._pic_frame.setFixedSize(sz, sz)
        if self._entry is not None:
            self.set_entry(self._entry)

    def set_entry(self, entry: dict[str, Any]) -> None:
        self._entry = entry
        fights = int(entry.get("fights") or 0)
        wins = int(entry.get("wins") or 0)
        defeats = int(entry.get("defeats") or 0)
        wr = int(round(wins * 100 / fights)) if fights > 0 else 0

        if entry.get("best_s") is not None and (fights == 0 or wr >= 70):
            self._accent = "#e8d189"
        elif fights > 0 and wr < 50:
            self._accent = "#de7566"
        else:
            self._accent = "#66cdd9"

        img_sz = 86 if self._narrow else 114
        pm = load_monster_qpixmap(
            breed_id=entry.get("breed_id"),
            name=str(entry.get("name") or ""),
            width=img_sz,
            height=img_sz,
        )
        if pm is None or pm.isNull():
            pm = load_game_qpixmap("skull", max(36, img_sz // 2), "#d97a70")
        if pm is not None and not pm.isNull():
            self._hero_pic.setPixmap(pm)
        else:
            self._hero_pic.clear()

        # Winrate & PB badges under portrait
        if fights > 0:
            wcol = "#84d998" if wr >= 70 else ("#e8c670" if wr >= 40 else "#e07b72")
            self._wr_pill.setText(f"{wr}%")
            self._wr_pill.setStyleSheet(
                f"color: {wcol}; background: rgba(12, 18, 25, 225); "
                f"border: 1px solid {wcol}; border-radius: 4px; "
                f"padding: 2px 7px; font-size: 9px; font-weight: bold;"
            )
            self._wr_pill.setVisible(True)
        else:
            self._wr_pill.setVisible(False)

        if entry.get("best_s") is not None:
            self._pb_pill.setText(f"PB {fmt_stopwatch(entry['best_s'])}")
            self._pb_pill.setStyleSheet(
                "color: #f6e296; background: rgba(46, 38, 18, 225); "
                "border: 1px solid #d4b86a; border-radius: 4px; "
                "padding: 2px 7px; font-size: 9px; font-weight: bold;"
            )
            self._pb_pill.setVisible(True)
        else:
            self._pb_pill.setVisible(False)

        self._name_lbl.setText(
            monster_display_name(str(entry.get("name") or ""), breed_id=entry.get("breed_id"))
        )
        seen_first = str(entry.get("first_seen") or "")[:10]
        seen_last = str(entry.get("last_seen") or "")[:10]
        if seen_first:
            self._seen_lbl.setText(tr("bestiary_seen", first=seen_first, last=seen_last or seen_first))
            self._seen_lbl.setVisible(True)
        else:
            self._seen_lbl.setVisible(False)

        # KPI Tiles
        self._kpi_fights[1].setText(tr("kpi_global_fights").upper())
        wl_txt = html.escape(tr("bestiary_wl", w=wins, l=defeats))
        self._kpi_fights[2].setText(
            f'<span style="color:#f5efe0;">{fights}</span> '
            f'<span style="color:#9eb3bc;font-size:10px;font-weight:normal;">· {wl_txt}</span>'
        )

        self._kpi_hit[1].setText(tr("kpi_best_hit").upper())
        bh = int(entry.get("best_hit") or 0)
        self._kpi_hit[2].setText(
            f'<span style="color:#f7c57c;">{fmt_int(bh)}</span>'
            if bh > 0
            else '<span style="color:#697a83;">—</span>'
        )

        self._kpi_dmg[1].setText(tr("bestiary_kpi_dmg").upper())
        dmg_to = int(entry.get("damage_to") or 0)
        dmg_fr = int(entry.get("damage_from") or 0)
        self._kpi_dmg[2].setText(
            f'<span style="color:#8de3ec;">{fmt_compact(dmg_to)}</span>'
            f'<span style="color:#647782;"> / </span>'
            f'<span style="color:#e38c81;">{fmt_compact(dmg_fr)}</span>'
        )

        self._kpi_kills[1].setText(tr("stat_kills").upper())
        kills = int(entry.get("kills") or 0)
        self._kpi_kills[2].setText(f'<span style="color:#f0a89f;">{kills}</span>')

        # Rarity-framed Drops Gallery
        drops = entry.get("drops") or {}
        _clear_layout(self._drops_row)
        if drops:
            self._drops_wrap.setVisible(True)
            self._drops_hdr.setText(f"{tr('metric_drops').upper()} ({len(drops)})")
            ranked = []
            for dnm, dqty in drops.items():
                rars = load_item_rarity(dnm)
                rlbl, rcol = format_item_rarity(rars, tr)
                ranked.append((-(max(rars) if rars else 1), -int(dqty), dnm, int(dqty), rlbl, rcol))
            ranked.sort()
            cap = 5 if self._narrow else 7
            for _r, _q, dnm, dqty, rlbl, rcol in ranked[:cap]:
                cell = QWidget()
                cell.setStyleSheet("background: transparent; border: none;")
                cl = QVBoxLayout(cell)
                cl.setContentsMargins(0, 0, 0, 0)
                cl.setSpacing(1)
                rc = QColor(rcol)
                ic = QLabel()
                ic.setFixedSize(26, 26)
                ic.setAlignment(Qt.AlignCenter)
                ic.setStyleSheet(
                    f"background: rgba({rc.red()}, {rc.green()}, {rc.blue()}, 32); "
                    f"border: 1px solid {rcol}; border-radius: 5px;"
                )
                ipm = load_item_qpixmap(dnm, size=20) or load_game_qpixmap("collect", 14, rcol)
                if ipm is not None and not ipm.isNull():
                    ic.setPixmap(ipm)
                disp_dnm = item_display_name(dnm)
                tip = f"{disp_dnm} ×{dqty}" + (f"\n{rlbl}" if rlbl else "")
                ic.setToolTip(tip)
                cell.setToolTip(tip)
                cl.addWidget(ic, 0, Qt.AlignHCenter)
                ql = QLabel(f"×{dqty}")
                ql.setAlignment(Qt.AlignCenter)
                ql.setStyleSheet(
                    "color: #b5edc2; font-size: 8px; font-weight: bold; background: transparent; border: none;"
                )
                cl.addWidget(ql)
                self._drops_row.addWidget(cell)
            if len(ranked) > cap:
                rest = ranked[cap:]
                more = QLabel(f"+{len(rest)}")
                more.setFixedSize(26, 26)
                more.setAlignment(Qt.AlignCenter)
                more.setStyleSheet(
                    "color: #d8c796; background: rgba(24, 30, 39, 215); "
                    "border: 1px solid #596573; border-radius: 5px; font-size: 9px; font-weight: bold;"
                )
                more.setToolTip(
                    "\n".join(f"{item_display_name(dnm)} ×{dqty}" for _r, _q, dnm, dqty, _rl, _rc in rest[:12])
                )
                self._drops_row.addWidget(more, 0, Qt.AlignTop)
            self._drops_row.addStretch(1)
        else:
            self._drops_wrap.setVisible(False)
        self.update()

    def paintEvent(self, _event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.0, 1.0, max(1.0, w - 2.0), max(1.0, h - 2.0))
        plaque = QPainterPath()
        plaque.addRoundedRect(outer, 9.0, 9.0)
        p.setClipPath(plaque)

        # Rich Wakfu obsidian-slate base gradient
        bg = QLinearGradient(0.0, outer.top(), 0.0, outer.bottom())
        bg.setColorAt(0.0, QColor(36, 42, 52, 246))
        bg.setColorAt(0.45, QColor(22, 26, 34, 248))
        bg.setColorAt(1.0, QColor(15, 18, 24, 250))
        p.fillPath(plaque, bg)

        # Subtle Wakfu stone texture overlay (gracefully skipped if Wakfu isn't installed)
        stone = load_texture_qpixmap("np_window")
        if stone is not None and not stone.isNull():
            p.setOpacity(0.15)
            p.drawPixmap(
                outer.toRect(),
                stone.scaled(max(1, int(w)), max(1, int(h)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation),
            )
            p.setOpacity(1.0)

        # Arcane radial aura behind left portrait medallion
        acc = QColor(self._accent)
        cx = 64.0 if self._narrow else 78.0
        aura = QRadialGradient(cx, h * 0.48, 150.0)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 72))
        aura.setColorAt(0.55, QColor(acc.red(), acc.green(), acc.blue(), 22))
        aura.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillPath(plaque, aura)

        # Top metallic sheen + gold-to-teal accent hairline
        sheen = QLinearGradient(0.0, outer.top(), 0.0, outer.top() + 20.0)
        sheen.setColorAt(0.0, QColor(242, 222, 156, 44))
        sheen.setColorAt(1.0, QColor(242, 222, 156, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), 20.0), sheen)

        top_bar = QLinearGradient(outer.left(), 0.0, outer.right(), 0.0)
        top_bar.setColorAt(0.0, QColor(232, 209, 137, 0))
        top_bar.setColorAt(0.28, QColor(232, 209, 137, 220))
        top_bar.setColorAt(0.72, QColor(98, 202, 214, 175))
        top_bar.setColorAt(1.0, QColor(98, 202, 214, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), 2.0), top_bar)

        p.setClipping(False)
        # Outer gilded border + soft inner inset highlight
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(124, 108, 69, 225), 1.2))
        p.drawPath(plaque)
        inner = outer.adjusted(1.5, 1.5, -1.5, -1.5)
        p.setPen(QPen(QColor(255, 245, 215, 26), 1.0))
        p.drawRoundedRect(inner, 7.5, 7.5)

        # Crisp gold Wakfu corner filigree ticks
        p.setPen(QPen(QColor(236, 214, 142, 185), 1.5))
        clen = 9.0
        l, t, r, b = outer.left() + 3.0, outer.top() + 3.0, outer.right() - 3.0, outer.bottom() - 3.0
        for px, py, dx, dy in (
            (l, t, clen, clen),
            (r, t, -clen, clen),
            (l, b, clen, -clen),
            (r, b, -clen, -clen),
        ):
            p.drawLine(QPointF(px, py), QPointF(px + dx, py))
            p.drawLine(QPointF(px, py), QPointF(px, py + dy))
        p.end()


class _BestiaryDotBar(QWidget):
    """Interactive pill-dot pagination strip with sliding window for large bestiaries."""

    def __init__(self, on_select: Callable[[int], None]) -> None:
        super().__init__()
        self._on_select = on_select
        self._count = 0
        self._idx = 0
        self._hover_idx: int | None = None
        self._dot_hits: list[tuple[int, QRectF]] = []
        self.setMouseTracking(True)
        self.setFixedHeight(18)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setMinimumWidth(24)

    def set_state(self, count: int, idx: int) -> None:
        self._count = max(0, int(count))
        self._idx = max(0, min(int(idx), self._count - 1)) if self._count else 0
        self._hover_idx = None
        shown = min(11, self._count)
        w = int(22 + max(0, shown - 1) * 13 + 12) if shown > 1 else 8
        self.setFixedWidth(max(16, w))
        self.update()

    def _window_range(self) -> tuple[int, int]:
        max_dots = 11
        if self._count <= max_dots:
            return 0, self._count
        half = max_dots // 2
        start = max(0, min(self._idx - half, self._count - max_dots))
        return start, start + max_dots

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = QPointF(event.pos())
        found: int | None = None
        for idx, rc in self._dot_hits:
            if rc.adjusted(-3.0, -4.0, 3.0, 4.0).contains(pos):
                found = idx
                break
        if found != self._hover_idx:
            self._hover_idx = found
            self.setCursor(Qt.PointingHandCursor if found is not None else Qt.ArrowCursor)
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        if self._hover_idx is not None:
            self._hover_idx = None
            self.setCursor(Qt.ArrowCursor)
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            pos = QPointF(event.pos())
            for idx, rc in self._dot_hits:
                if rc.adjusted(-3.0, -4.0, 3.0, 4.0).contains(pos):
                    if idx != self._idx:
                        self._on_select(idx)
                    event.accept()
                    return
        super().mousePressEvent(event)

    def paintEvent(self, _event: Any) -> None:
        self._dot_hits = []
        if self._count <= 1:
            return
        start, end = self._window_range()
        shown = list(range(start, end))
        gap = 6.0
        widths: list[float] = []
        for idx in shown:
            if idx == self._idx:
                widths.append(22.0)
            elif (idx == start and start > 0) or (idx == end - 1 and end < self._count):
                widths.append(4.5)
            else:
                widths.append(6.5)
        total_w = sum(widths) + gap * max(0, len(shown) - 1)
        x = (float(self.width()) - total_w) * 0.5
        cy = float(self.height()) * 0.5

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        for idx, dw in zip(shown, widths):
            dh = 6.0 if idx == self._idx else (4.5 if dw < 5.0 else 6.0)
            rc = QRectF(x, cy - dh * 0.5, dw, dh)
            self._dot_hits.append((idx, rc))
            if idx == self._idx:
                glow = QRectF(rc.left() - 2.0, rc.top() - 2.0, rc.width() + 4.0, rc.height() + 4.0)
                p.setBrush(QColor(232, 209, 137, 56))
                p.drawRoundedRect(glow, 5.0, 5.0)
                grad = QLinearGradient(rc.left(), rc.top(), rc.right(), rc.top())
                grad.setColorAt(0.0, QColor("#f7e5a0"))
                grad.setColorAt(1.0, QColor("#cfa648"))
                p.setBrush(grad)
                p.drawRoundedRect(rc, 3.0, 3.0)
            elif idx == self._hover_idx:
                p.setBrush(QColor("#d8c078"))
                p.drawEllipse(rc)
            else:
                p.setBrush(QColor(82, 96, 112, 185 if dw > 5.0 else 120))
                p.drawEllipse(rc)
            x += dw + gap
        p.end()


def _grab_stage_transparent(widget: QWidget) -> QPixmap:
    dpr = float(widget.devicePixelRatioF()) if hasattr(widget, "devicePixelRatioF") else 1.0
    pm = QPixmap(
        max(1, int(round(widget.width() * dpr))),
        max(1, int(round(widget.height() * dpr))),
    )
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    widget.render(pm, QPoint(), QRegion(), QWidget.DrawChildren)
    return pm


class _BestiaryTransitionOverlay(QWidget):
    """Transparent pixmap transition page for 60-FPS slide + scale + cross-fade."""

    def __init__(self) -> None:
        super().__init__()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setStyleSheet("background: transparent;")
        self._old_pm: QPixmap | None = None
        self._new_pm: QPixmap | None = None
        self._dir = 1
        self._t = 0.0

    def start_frame(self, old_pm: QPixmap, new_pm: QPixmap, direction: int) -> None:
        self._old_pm = old_pm
        self._new_pm = new_pm
        self._dir = 1 if direction >= 0 else -1
        self._t = 0.0
        self.update()

    def set_progress(self, t: float) -> None:
        self._t = max(0.0, min(1.0, float(t)))
        self.update()

    def paintEvent(self, _event: Any) -> None:
        if self._old_pm is None or self._new_pm is None:
            return
        w, h = float(self.width()), float(self.height())
        if w <= 1.0 or h <= 1.0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        t = self._t
        slide = min(130.0, w * 0.28)
        cx, cy = w * 0.5, h * 0.5

        def _draw_scaled(pm: QPixmap, dx: float, scale: float, alpha: float) -> None:
            if alpha <= 0.01 or pm.isNull():
                return
            p.save()
            p.setOpacity(max(0.0, min(1.0, alpha)))
            p.translate(cx + dx, cy)
            p.scale(scale, scale)
            p.drawPixmap(QRectF(-cx, -cy, w, h), pm, QRectF(0.0, 0.0, float(pm.width()), float(pm.height())))
            p.restore()

        # Outgoing glides away & slightly shrinks; incoming glides in & expands to full scale
        out_alpha = (1.0 - t) ** 1.35
        in_alpha = min(1.0, t * 1.25)
        _draw_scaled(self._old_pm, -self._dir * slide * t, 1.0 - 0.08 * t, out_alpha)
        _draw_scaled(self._new_pm, self._dir * slide * (1.0 - t), 0.92 + 0.08 * t, in_alpha)

        # Subtle arcane golden shimmer sweeping across the center hero card
        pulse = 4.0 * t * (1.0 - t)
        if pulse > 0.02:
            sh_rect = QRectF(w * 0.17, 6.0, w * 0.66, max(1.0, h - 12.0))
            sh_clip = QPainterPath()
            sh_clip.addRoundedRect(sh_rect, 9.0, 9.0)
            p.save()
            p.setClipPath(sh_clip)
            sx = w * (0.17 + 0.66 * (t if self._dir > 0 else 1.0 - t))
            shimmer = QLinearGradient(sx - 55.0, 0.0, sx + 55.0, h * 0.35)
            shimmer.setColorAt(0.0, QColor(246, 226, 150, 0))
            shimmer.setColorAt(0.5, QColor(246, 226, 150, int(42 * pulse)))
            shimmer.setColorAt(1.0, QColor(246, 226, 150, 0))
            p.fillRect(sh_rect, shimmer)
            p.restore()
        p.end()


class _BestiaryCarouselWidget(QWidget):
    """Persistent animated 3-card coverflow Bestiary carousel with dots, wheel & arrow keys."""

    def __init__(self, on_index_changed: Callable[[int], None] | None = None) -> None:
        super().__init__()
        self._on_index_changed = on_index_changed
        self._entries: list[dict[str, Any]] = []
        self._idx = 0
        self._last_wheel_ts = 0.0
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 2, 0, 2)
        outer.setSpacing(6)

        self._empty_lbl = QLabel("")
        self._empty_lbl.setWordWrap(True)
        self._empty_lbl.setAlignment(Qt.AlignCenter)
        self._empty_lbl.setStyleSheet(
            "color: #7c8e98; font-size: 10px; background: transparent; border: none; padding: 18px;"
        )
        self._empty_lbl.setVisible(False)
        outer.addWidget(self._empty_lbl)

        self._stage_stack = QStackedWidget()
        self._stage_stack.setStyleSheet("background: transparent;")

        self._stage = QWidget()
        self._stage.setStyleSheet("background: transparent;")
        stage_lay = QHBoxLayout(self._stage)
        stage_lay.setContentsMargins(2, 4, 2, 4)
        stage_lay.setSpacing(8)

        self._left_peek = _BestiaryPeekCard(-1, lambda: self.navigate(-1))
        self._left_peek.setVisible(False)
        self._hero_card = _BestiaryHeroCard()
        self._right_peek = _BestiaryPeekCard(1, lambda: self.navigate(1))
        self._right_peek.setVisible(False)
        stage_lay.addWidget(self._left_peek, 0, Qt.AlignVCenter)
        stage_lay.addWidget(self._hero_card, 1, Qt.AlignVCenter)
        stage_lay.addWidget(self._right_peek, 0, Qt.AlignVCenter)

        self._overlay = _BestiaryTransitionOverlay()
        self._stage_stack.addWidget(self._stage)
        self._stage_stack.addWidget(self._overlay)
        self._stage_stack.setCurrentWidget(self._stage)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(260)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(lambda v: self._overlay.set_progress(float(v)))
        self._anim.finished.connect(self._finish_anim)

        outer.addWidget(self._stage_stack, 0)

        # Pagination + navigation controls bar
        self._nav_wrap = QWidget()
        self._nav_wrap.setStyleSheet("background: transparent;")
        nav = QHBoxLayout(self._nav_wrap)
        nav.setContentsMargins(4, 0, 4, 0)
        nav.setSpacing(6)

        nav_btn_qss = (
            "QPushButton { background: rgba(24, 30, 40, 230); color: #e8d189; "
            "border: 1px solid #594f39; border-radius: 11px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(46, 42, 30, 245); border-color: #e8d189; color: #fff0be; }"
            "QPushButton:pressed { background: rgba(68, 56, 30, 255); }"
            "QPushButton:disabled { color: #54616c; border-color: #2f3742; background: rgba(18, 22, 28, 160); }"
        )
        self._prev_btn = QPushButton("◀")
        self._next_btn = QPushButton("▶")
        for btn, delta in ((self._prev_btn, -1), (self._next_btn, 1)):
            btn.setFixedSize(26, 22)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet(nav_btn_qss)
            btn.clicked.connect(lambda _c=False, d=delta: self.navigate(d))

        self._dot_bar = _BestiaryDotBar(self.jump_to)
        self._counter_lbl = QLabel("0 / 0")
        self._counter_lbl.setStyleSheet(
            "color: #f2dc7e; font-size: 10px; font-weight: bold; "
            "background: rgba(20, 25, 34, 210); border: 1px solid #4d4534; "
            "border-radius: 9px; padding: 1px 7px;"
        )
        self._hint_lbl = QLabel(tr("bestiary_nav_hint"))
        self._hint_lbl.setStyleSheet(
            "color: #6d7f8a; font-size: 9px; background: transparent; border: none;"
        )

        nav.addWidget(self._counter_lbl)
        nav.addStretch(1)
        nav.addWidget(self._prev_btn)
        nav.addWidget(self._dot_bar)
        nav.addWidget(self._next_btn)
        nav.addStretch(1)
        nav.addWidget(self._hint_lbl)
        outer.addWidget(self._nav_wrap, 0)
        outer.addStretch(1)

    def _finish_anim(self) -> None:
        self._stage_stack.setCurrentWidget(self._stage)

    def current_index(self) -> int:
        return self._idx

    def set_entries(
        self,
        entries: list[dict[str, Any]],
        empty_text: str = "",
        reset_index: bool = False,
    ) -> None:
        self._anim.stop()
        self._stage_stack.setCurrentWidget(self._stage)
        self._entries = list(entries)
        if reset_index or self._idx >= len(self._entries):
            self._idx = 0
        self._hint_lbl.setText(tr("bestiary_nav_hint"))
        if not self._entries:
            self._empty_lbl.setText(empty_text)
            self._empty_lbl.setVisible(True)
            self._stage_stack.setVisible(False)
            self._nav_wrap.setVisible(False)
            if self._on_index_changed is not None:
                self._on_index_changed(0)
            return
        self._empty_lbl.setVisible(False)
        self._stage_stack.setVisible(True)
        self._nav_wrap.setVisible(True)
        self._sync_stage()

    def navigate(self, delta: int, animate: bool = True) -> None:
        n = len(self._entries)
        if n <= 1 or delta == 0:
            return
        target = (self._idx + delta) % n
        self.jump_to(target, animate=animate, direction=(1 if delta > 0 else -1))

    def jump_to(self, target_idx: int, animate: bool = True, direction: int | None = None) -> None:
        n = len(self._entries)
        if n <= 0:
            return
        target = max(0, min(int(target_idx), n - 1))
        if target == self._idx:
            return
        if direction is None:
            direction = 1 if target > self._idx else -1

        can_anim = (
            animate
            and n > 1
            and self._stage_stack.isVisible()
            and self._stage.width() > 40
            and self._stage.height() > 40
        )
        old_pm: QPixmap | None = None
        if can_anim:
            self._anim.stop()
            self._stage_stack.setCurrentWidget(self._stage)
            old_pm = _grab_stage_transparent(self._stage)

        self._idx = target
        self._sync_stage()
        if self._on_index_changed is not None:
            self._on_index_changed(self._idx)

        if can_anim and old_pm is not None and not old_pm.isNull():
            lay = self._stage.layout()
            if lay is not None:
                lay.activate()
            new_pm = _grab_stage_transparent(self._stage)
            if not new_pm.isNull():
                self._overlay.start_frame(old_pm, new_pm, direction)
                self._stage_stack.setCurrentWidget(self._overlay)
                self._anim.start()

    def _sync_responsive_layout(self) -> None:
        w = self.width()
        n = len(self._entries)
        show_peeks = n >= 2 and w >= 440
        compact_peeks = w < 560
        narrow_hero = w > 0 and w < 390
        self._hero_card.set_narrow(narrow_hero)
        self._left_peek.set_compact(compact_peeks)
        self._right_peek.set_compact(compact_peeks)

        if not show_peeks:
            self._left_peek.setVisible(False)
            self._right_peek.setVisible(False)
        elif n == 2:
            # With exactly 2 monsters, show the neighbor on one wing only to avoid duplication
            self._left_peek.setVisible(self._idx == 1)
            self._right_peek.setVisible(self._idx == 0)
        else:
            self._left_peek.setVisible(True)
            self._right_peek.setVisible(True)

        self._hint_lbl.setVisible(n > 1 and (w == 0 or w >= 430))

    def _sync_stage(self) -> None:
        n = len(self._entries)
        if n <= 0:
            return
        self._idx = max(0, min(self._idx, n - 1))
        self._hero_card.set_entry(self._entries[self._idx])
        if n >= 2:
            self._left_peek.set_entry(self._entries[(self._idx - 1) % n])
            self._right_peek.set_entry(self._entries[(self._idx + 1) % n])
        else:
            self._left_peek.set_entry(None)
            self._right_peek.set_entry(None)
        self._prev_btn.setEnabled(n > 1)
        self._next_btn.setEnabled(n > 1)
        self._dot_bar.set_state(n, self._idx)
        self._counter_lbl.setText(f"{self._idx + 1} / {n}")
        self._sync_responsive_layout()

    def showEvent(self, event: Any) -> None:
        super().showEvent(event)
        if self._entries:
            self._sync_responsive_layout()

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        if self._entries:
            self._sync_responsive_layout()

    def wheelEvent(self, event: Any) -> None:
        if len(self._entries) <= 1:
            super().wheelEvent(event)
            return
        now = time.monotonic()
        if now - self._last_wheel_ts < 0.12:
            event.accept()
            return
        dy = event.angleDelta().y()
        dx = event.angleDelta().x()
        delta = dy if dy != 0 else dx
        if delta != 0:
            self._last_wheel_ts = now
            self.navigate(-1 if delta > 0 else 1)
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event: Any) -> None:
        if len(self._entries) > 1:
            if event.key() == Qt.Key_Left:
                self.navigate(-1)
                event.accept()
                return
            if event.key() == Qt.Key_Right:
                self.navigate(1)
                event.accept()
                return
        super().keyPressEvent(event)


class SplitsView(QWidget):
    """Reusable boss/fight & multi-room dungeon splits recorder + searchable personal Bestiary."""

    def __init__(
        self,
        on_save_dungeon_split: Callable[[], None],
        on_delete_record: Callable[[str], None],
    ) -> None:
        super().__init__()
        self._on_save_dungeon = on_save_dungeon_split
        self._on_delete = on_delete_record
        self._mode = "records"  # "records" | "bestiary"
        self._render_sig: Any = None
        self._last_args: tuple[Any, ...] | None = None
        self._best_idx = 0
        self._best_entries: list[dict[str, Any]] = []
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(4)
        self.btn_mode_records = QPushButton(tr("splits_tab_records"))
        self.btn_mode_bestiary = QPushButton(tr("splits_tab_bestiary", n=0))
        for b, md in (
            (self.btn_mode_records, "records"),
            (self.btn_mode_bestiary, "bestiary"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(21)
            b.clicked.connect(lambda _c=False, m=md: self._set_mode(m))
            mode_row.addWidget(b)
        mode_row.addStretch(1)
        outer.addLayout(mode_row)

        self.top_card = QFrame()
        self.top_card.setStyleSheet(_PANEL_QSS)
        tl = QVBoxLayout(self.top_card)
        tl.setContentsMargins(8, 5, 8, 5)
        tl.setSpacing(4)

        self.live_split_lbl = QLabel(tr("split_waiting"))
        self.live_split_lbl.setTextFormat(Qt.RichText)
        self.live_split_lbl.setWordWrap(True)
        self.live_split_lbl.setStyleSheet(
            "color: #d6dfe3; font-size: 10px; background: transparent; border: none;"
        )
        tl.addWidget(self.live_split_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(5)
        self.save_dg_btn = _bind_i18n(
            QPushButton(tr("btn_save_split")), "btn_save_split"
        )
        self.save_dg_btn.setCursor(Qt.PointingHandCursor)
        self.save_dg_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        self.save_dg_btn.clicked.connect(self._on_save_dungeon)
        btn_row.addWidget(self.save_dg_btn, 1)
        tl.addLayout(btn_row)
        outer.addWidget(self.top_card)

        self.bestiary_search = QLineEdit()
        self.bestiary_search.setPlaceholderText(tr("bestiary_search_ph"))
        self.bestiary_search.setStyleSheet(
            "QLineEdit { background: #14181f; color: #f2ead9; border: 1px solid #3e4752; "
            "border-radius: 4px; padding: 3px 7px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #e8d189; }"
        )
        self.bestiary_search.textChanged.connect(self._on_bestiary_search)
        self.bestiary_search.setVisible(False)
        outer.addWidget(self.bestiary_search)

        self.bestiary_carousel = _BestiaryCarouselWidget(self._on_carousel_index)
        self.bestiary_carousel.setVisible(False)
        outer.addWidget(self.bestiary_carousel, 1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.addStretch()
        scroll.setWidget(inner)
        self._records_scroll = scroll
        outer.addWidget(scroll, 1)
        self._sync_mode_buttons()

    def _on_carousel_index(self, idx: int) -> None:
        self._best_idx = idx

    def _sync_mode_buttons(self) -> None:
        is_rec = self._mode == "records"
        self.btn_mode_records.setStyleSheet(_make_segmented_pill_css(is_rec))
        self.btn_mode_bestiary.setStyleSheet(_make_segmented_pill_css(not is_rec))
        self.top_card.setVisible(is_rec)
        self._records_scroll.setVisible(is_rec)
        self.bestiary_search.setVisible(not is_rec)
        self.bestiary_carousel.setVisible(not is_rec)

    def _set_mode(self, mode: str) -> None:
        if mode == self._mode:
            return
        self._mode = mode
        self._best_idx = 0
        self._reset_best_idx = True
        self._sync_mode_buttons()
        self._render_sig = None
        if self._last_args is not None:
            self.update_splits(*self._last_args[:5], rebuild=True)

    def _on_bestiary_search(self) -> None:
        self._best_idx = 0
        self._reset_best_idx = True
        self._render_sig = None
        if self._last_args is not None and self._mode == "bestiary":
            self.update_splits(*self._last_args[:5], rebuild=True)

    def _best_nav(self, delta: int) -> None:
        self.bestiary_carousel.navigate(delta)
        self._best_idx = self.bestiary_carousel.current_index()

    def update_splits(
        self,
        state: WakfuState,
        records: dict[str, Any],
        stopwatch: DungeonStopwatch,
        now_wall: float,
        last_pb_fight_num: int | None = None,
        rebuild: bool = False,
    ) -> None:
        """Update live split delta banner, room splits, PB records, and personal Bestiary."""
        self._last_args = (state, records, stopwatch, now_wall, last_pb_fight_num)
        bestiary = state.bestiary_summary("all")
        self.btn_mode_records.setText(tr("splits_tab_records"))
        self.btn_mode_bestiary.setText(tr("splits_tab_bestiary", n=len(bestiary)))
        self.bestiary_search.setPlaceholderText(tr("bestiary_search_ph"))

        fight = state.active_or_last_fight
        dg_el = stopwatch.elapsed(now_wall)
        self.save_dg_btn.setEnabled(dg_el >= 1.0)

        if fight is None:
            self.live_split_lbl.setText(
                f'<span style="color:#8fa0a8;">{html.escape(tr("recs_auto_hint"))}</span>'
            )
        else:
            skey = fight.split_key()
            rec = records.get(skey) if skey else None
            loc_enemies = localized_enemy_summary(fight)
            if state.in_fight:
                if fight.placement_phase:
                    self.live_split_lbl.setText(
                        f'<b style="color:#e5b55c;">⏳ {html.escape(tr("status_placement"))}</b> · '
                        f'<span style="color:#d6dfe3;">{html.escape(loc_enemies)}</span>'
                    )
                else:
                    cur = fight.combat_duration(now_wall)
                    if isinstance(rec, dict) and rec.get("best_s"):
                        best_s = float(rec["best_s"])
                        diff = cur - best_s
                        col = "#7ab839" if diff <= 0 else "#e06c53"
                        sign = "-" if diff <= 0 else "+"
                        self.live_split_lbl.setText(
                            f'<b style="color:#eee6d3;">{html.escape(loc_enemies)}</b><br/>'
                            f'{html.escape(tr("split_current"))} <b>{fmt_stopwatch(cur)}</b> · '
                            f'PB <b style="color:#f2dc7e;">{fmt_stopwatch(best_s)}</b> · '
                            f'<b style="color:{col};">{sign}{fmt_stopwatch(abs(diff))}</b>'
                        )
                    else:
                        self.live_split_lbl.setText(
                            f'<b style="color:#eee6d3;">{html.escape(loc_enemies)}</b> · '
                            f'{html.escape(tr("split_first"))} (<b>{fmt_stopwatch(cur)}</b>)'
                        )
            else:
                dur = fight.combat_duration(None)
                if last_pb_fight_num and fight.number == last_pb_fight_num:
                    self.live_split_lbl.setText(
                        f'<b style="color:#f2dc7e;">{html.escape(tr("split_new_pb"))}</b> '
                        f'{html.escape(loc_enemies)} {html.escape(tr("split_in"))} '
                        f'<b>{fmt_stopwatch(dur)}</b>'
                    )
                elif isinstance(rec, dict) and rec.get("best_s"):
                    self.live_split_lbl.setText(
                        f'{html.escape(tr("split_last"))} <b>{html.escape(loc_enemies)}</b> ({fmt_stopwatch(dur)}) · '
                        f'PB <b style="color:#f2dc7e;">{fmt_stopwatch(float(rec["best_s"]))}</b>'
                    )
                else:
                    self.live_split_lbl.setText(
                        f'{html.escape(tr("split_last"))} <b>{html.escape(loc_enemies)}</b> ({fmt_stopwatch(dur)})'
                    )

        if self._mode == "bestiary":
            query = self.bestiary_search.text().strip().lower()
            filtered = (
                [
                    e
                    for e in bestiary
                    if query in e["name"].lower()
                    or query in monster_display_name(e["name"], breed_id=e.get("breed_id")).lower()
                ]
                if query
                else bestiary
            )
            self._best_entries = filtered
            sig = (
                "bestiary",
                get_language(),
                query,
                bool(bestiary),
                tuple(
                    (
                        e["name"],
                        e["fights"],
                        e["wins"],
                        e["defeats"],
                        e["best_s"],
                        e["best_hit"],
                        e.get("damage_to"),
                        e.get("damage_from"),
                        e.get("kills"),
                        len(e["drops"]),
                    )
                    for e in filtered[:40]
                ),
            )
            if not rebuild and sig == self._render_sig:
                return
            self._render_sig = sig
            reset = bool(getattr(self, "_reset_best_idx", False))
            self._reset_best_idx = False
            empty_msg = tr("bestiary_empty") if not bestiary else tr("bestiary_no_match")
            self.bestiary_carousel.set_entries(filtered, empty_text=empty_msg, reset_index=reset)
            self._best_idx = self.bestiary_carousel.current_index()
            return

        # --- RECORDS & MULTI-ROOM DUNGEON SPLITS MODE ---
        items = [
            (k, v)
            for k, v in records.items()
            if isinstance(v, dict) and v.get("best_s") is not None
        ]
        items.sort(
            key=lambda kv: (0 if kv[1].get("kind") == "dungeon" else 1, float(kv[1]["best_s"]))
        )
        rooms_sig = tuple(
            (r["room"], r["label"], r["room_s"], r["split_s"]) for r in stopwatch.room_splits
        )
        sig = (
            "records",
            get_language(),
            rooms_sig,
            tuple(
                (k, round(float(v["best_s"]), 2), int(v.get("runs", 1)), v.get("label", k))
                for k, v in items
            ),
        )
        if not rebuild and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)

        # Live Multi-Room Dungeon Splits block (compares each room against saved dungeon best_rooms!)
        if stopwatch.room_splits:
            ref_rooms: list[float] = []
            for _k, rv in items:
                if rv.get("kind") == "dungeon" and isinstance(rv.get("best_rooms"), list):
                    ref_rooms = [float(x) for x in rv["best_rooms"]]
                    break
            rm_card = QFrame()
            rm_card.setStyleSheet(
                "QFrame { background: rgba(24, 29, 36, 232); border: 1px solid #594f3b; "
                "border-left: 3px solid #e8d189; border-radius: 5px; }"
            )
            rm_lay = QVBoxLayout(rm_card)
            rm_lay.setContentsMargins(8, 6, 8, 6)
            rm_lay.setSpacing(3)
            rm_hdr = QLabel(tr("splits_rooms_hdr", n=len(stopwatch.room_splits)))
            rm_hdr.setStyleSheet(
                "color: #f4e2a4; font-size: 9px; font-weight: bold; background: transparent; border: none;"
            )
            rm_lay.addWidget(rm_hdr)
            for idx, r in enumerate(stopwatch.room_splits):
                delta_html = ""
                if idx < len(ref_rooms):
                    d = float(r["split_s"]) - ref_rooms[idx]
                    dcol = "#7ab839" if d <= 0 else "#e06c6e"
                    dsgn = "-" if d <= 0 else "+"
                    delta_html = f' <b style="color:{dcol};">({dsgn}{fmt_stopwatch(abs(d))})</b>'
                rlbl = QLabel(
                    f'<b style="color:#e8d189;">{html.escape(tr("splits_room_row", n=r["room"]))}</b> '
                    f'<span style="color:#d6dfe3;">{html.escape(localized_record_label(str(r["label"]), kind="fight"))}</span> · '
                    f'<b style="color:#fbf4e2;">{fmt_stopwatch(r["split_s"])}</b> '
                    f'<span style="color:#8fa0a8;">[{fmt_stopwatch(r["room_s"])}]</span>{delta_html}'
                )
                rlbl.setWordWrap(True)
                rlbl.setTextFormat(Qt.RichText)
                rlbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                rm_lay.addWidget(rlbl)
            self.list_layout.addWidget(rm_card)

        if not items:
            if not stopwatch.room_splits:
                empty = QLabel(tr("empty_records"))
                empty.setWordWrap(True)
                empty.setAlignment(Qt.AlignCenter)
                empty.setStyleSheet(
                    "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 12px;"
                )
                self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        sec_caps = {"dungeon": 15, "fight": 25}
        sec_counts = {"dungeon": 0, "fight": 0}
        last_kind: str | None = None
        for key, entry in items:
            kind = str(entry.get("kind", "fight"))
            if sec_counts.get(kind, 0) >= sec_caps.get(kind, 25):
                continue
            if kind != last_kind:
                hdr = QLabel(
                    (
                        tr("splits_sec_dungeons")
                        if kind == "dungeon"
                        else tr("splits_sec_fights")
                    ).upper()
                )
                hdr.setStyleSheet(
                    "color: #e8d189; font-size: 9px; font-weight: bold; "
                    "background: transparent; border: none; padding-top: 4px;"
                )
                self.list_layout.addWidget(hdr)
                last_kind = kind
            sec_counts[kind] = sec_counts.get(kind, 0) + 1
            card = QFrame()
            card.setStyleSheet(_PANEL_QSS)
            row = QHBoxLayout(card)
            row.setContentsMargins(6, 4, 6, 4)
            row.setSpacing(6)
            label = str(entry.get("label") or key)
            if kind == "dungeon":
                ico = QLabel()
                ico.setFixedSize(26, 20)
                ico.setAlignment(Qt.AlignCenter)
                ico.setStyleSheet("background: transparent; border: none;")
                pm = load_game_qpixmap("dungeon", 16, "#e5c86b")
                if pm is not None and not pm.isNull():
                    ico.setPixmap(pm)
                row.addWidget(ico)
            else:
                bid = entry.get("breed_id")
                p_nm = str(entry.get("primary_enemy") or label)
                row.addWidget(
                    _make_monster_portrait_label(
                        int(bid) if bid is not None else None, p_nm, width=32, height=20
                    )
                )
            rooms_cnt = len(entry.get("best_rooms") or [])
            rm_note = f" · {rooms_cnt}s" if rooms_cnt > 0 else ""
            disp_rec_lbl = localized_record_label(
                label,
                kind=kind,
                primary_enemy=str(entry.get("primary_enemy") or ""),
                breed_id=int(entry["breed_id"]) if entry.get("breed_id") is not None else None,
            )
            txt = QLabel(
                f'<b style="color:#eee6d3;">{html.escape(disp_rec_lbl)}</b> '
                f'<span style="color:#7e8f96;">({int(entry.get("runs", 1))}x{rm_note})</span>'
            )
            txt.setTextFormat(Qt.RichText)
            txt.setWordWrap(True)
            txt.setStyleSheet("font-size: 9px; background: transparent; border: none;")
            row.addWidget(txt, 1)

            best_s = float(entry["best_s"])
            pb_lbl = QLabel(
                fmt_stopwatch(best_s, include_hours=kind == "dungeon" and best_s >= 3600)
            )
            pb_lbl.setStyleSheet(
                "color: #f2dc7e; font-size: 10px; font-weight: bold; background: transparent; border: none;"
            )
            row.addWidget(pb_lbl)

            del_btn = QPushButton("×")
            del_btn.setFixedSize(16, 16)
            del_btn.setToolTip(tr("split_del_tip"))
            del_btn.setStyleSheet(_HDR_BTN_QSS)
            del_btn.clicked.connect(lambda _c=False, k=key: self._on_delete(k))
            row.addWidget(del_btn)
            if kind == "dungeon":
                br = [float(x) for x in (entry.get("best_rooms") or [])]
                if br:
                    card.setToolTip(
                        "\n".join(
                            f'{tr("splits_room_row", n=i + 1)}: {fmt_stopwatch(v)}'
                            for i, v in enumerate(br[:12])
                        )
                    )
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()


class GlobalSessionView(QWidget):
    """Multi-character account-wide session rollup (kamas, drops, fights & per-character XP)."""

    def __init__(
        self,
        on_select_character: Callable[[str], None] | None = None,
        on_reset_global: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self._on_select_char = on_select_character
        self._on_reset_global = on_reset_global
        self._render_sig: Any = None
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(5)
        self.hdr_lbl = QLabel(tr("global_hdr", dur="00:00", chars=0))
        self.hdr_lbl.setStyleSheet(
            "color: #f0eadc; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        top.addWidget(self.hdr_lbl, 1)
        if on_reset_global is not None:
            rst_btn = _bind_i18n(
                QPushButton(tr("tool_reset_all")),
                "tool_reset_all",
                tip_key="global_reset_tip",
            )
            rst_btn.setFixedHeight(20)
            rst_btn.setCursor(Qt.PointingHandCursor)
            rst_btn.setStyleSheet(
                "QPushButton { background: #261b1d; color: #f6b8b0; border: 1px solid #6b3c40; "
                "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 0px 6px; }"
                "QPushButton:hover { background: #3b262a; border-color: #e07b82; }"
            )
            rst_btn.clicked.connect(on_reset_global)
            top.addWidget(rst_btn)
        outer.addLayout(top)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(5)
        t_kamas, self.kamas_val, self.kamas_sub = _make_kpi_tile("kpi_global_kamas", "#e5b55c", icon_name="kamas", icon_tint="#e5b55c")
        t_act, self.act_val, self.act_sub = _make_kpi_tile("kpi_global_fights", "#35a7d8", icon_name="battle", icon_tint="#35a7d8")
        t_drop, self.drop_val, self.drop_sub = _make_kpi_tile("kpi_global_loot", "#7ab839", icon_name="collect", icon_tint="#7ab839")
        for tile in (t_kamas, t_act, t_drop):
            kpi_row.addWidget(tile, 1)
        outer.addLayout(kpi_row)

        outer.addWidget(_make_section_header("global_chars_hdr", "book", "#ebd084"))

        scroll = _FitWidthScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        self.chars_layout = QVBoxLayout(inner)
        self.chars_layout.setContentsMargins(0, 0, 2, 0)
        self.chars_layout.setSpacing(4)
        self.chars_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

        self.foot_lbl = QLabel("")
        self.foot_lbl.setWordWrap(True)
        self.foot_lbl.setStyleSheet(
            "color: #8fa0a8; font-size: 9px; background: transparent; border: none;"
        )
        outer.addWidget(self.foot_lbl)

    def update_global(
        self, state: WakfuState, now_wall: float, rebuild: bool = False
    ) -> None:
        """Render account-wide rollups alongside isolated per-character XP/DPS cards."""
        summary = state.global_session_summary(now_wall)
        dur_txt = fmt_stopwatch(summary.duration_s, include_hours=summary.duration_s >= 3600)
        self.hdr_lbl.setText(
            tr("global_hdr", dur=dur_txt, chars=summary.characters_count)
        )
        k_sign = "+" if summary.kamas >= 0 else ""
        kph_sign = "+" if summary.kamas_per_hour >= 0 else ""
        self.kamas_val.setText(f'<b style="color:#e5b55c;">{k_sign}{fmt_int(summary.kamas)}</b>')
        self.kamas_sub.setText(f"{kph_sign}{fmt_compact(summary.kamas_per_hour)}/h")

        self.act_val.setText(
            f'<b style="color:#7ab839;">{summary.wins}{tr("win_short")}</b>'
            f'<span style="color:#8fa0a8;">/</span>'
            f'<b style="color:#c94f59;">{summary.defeats}{tr("loss_short")}</b>'
        )
        self.act_sub.setText(
            tr("global_sub_fights", fights=summary.fights, kills=summary.kills)
        )

        self.drop_val.setText(f'<b style="color:#9be0b0;">{summary.drops_count}</b>')
        self.drop_sub.setText(
            tr(
                "global_sub_loot",
                won=summary.challenges_won,
                tot=summary.challenges_total,
                ach=len(summary.achievements),
            )
        )

        self.foot_lbl.setText(
            tr(
                "global_xp_note",
                items=summary.recycled_items,
                res=summary.recycled_resources,
                trades=len(summary.trades),
            )
        )

        sig = (
            get_language(),
            summary.fights,
            summary.kamas,
            summary.drops_count,
            tuple(
                (
                    c["name"],
                    c["breed_id"],
                    c["fights"],
                    c["xp"],
                    c["kamas"],
                    c["is_active"],
                )
                for c in summary.per_character
            ),
        )
        if not rebuild and sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.chars_layout)
        if not summary.per_character:
            empty = QLabel(tr("global_empty"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #76868f; font-size: 10px; background: transparent; border: none; padding: 10px;"
            )
            self.chars_layout.addWidget(empty)
            self.chars_layout.addStretch()
            return

        for ch in summary.per_character:
            card = QFrame()
            active = bool(ch["is_active"])
            card.setStyleSheet(
                "QFrame { background: rgba(20, 42, 49, 224); border: 1px solid #48b9c7; border-radius: 5px; }"
                if active
                else _PANEL_QSS
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(7, 5, 7, 5)
            row.setSpacing(6)

            crest = QLabel()
            crest.setFixedSize(20, 20)
            crest.setAlignment(Qt.AlignCenter)
            crest.setStyleSheet("background: transparent; border: none;")
            c_img = load_breed_icon(ch["breed_id"], tint="#f6e092" if active else "#cdeef4")
            pm = (
                pil_to_qpixmap(c_img).scaled(18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                if c_img is not None
                else load_game_qpixmap("battle", 14, "#9ed0d8")
            )
            if pm is not None and not pm.isNull():
                crest.setPixmap(pm)
            row.addWidget(crest)

            col = QVBoxLayout()
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(1)
            nm_col = "#f2dc7e" if active else "#efe8d8"
            disp_name = tr("global_unknown_pj") if ch["name"] == "Sin detectar" else ch["name"]
            badge = (
                f' <span style="color:#6ad3e3;font-size:8px;">● {html.escape(tr("active_badge"))}</span>'
                if active
                else ""
            )
            nm_lbl = QLabel(
                f'<b style="color:{nm_col};">{html.escape(disp_name)}</b>'
                f' <span style="color:#8fa0a8;">({html.escape(breed_name(ch["breed_id"]))})</span>{badge}'
            )
            nm_lbl.setTextFormat(Qt.RichText)
            nm_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            col.addWidget(nm_lbl)

            c_ks = "+" if ch["kamas"] >= 0 else ""
            det_lbl = QLabel(
                f'<b style="color:#7ab839;">{ch["wins"]}{tr("win_short")}</b>/'
                f'<b style="color:#c94f59;">{ch["defeats"]}{tr("loss_short")}</b> · '
                f'<span style="color:#7ab839;">+{fmt_compact(ch["xp"])} XP</span> '
                f'<span style="color:#8fa0a8;">({fmt_compact(ch["xp_per_hour"])}/h)</span> · '
                f'<span style="color:#e5b55c;">{c_ks}{fmt_compact(ch["kamas"])} K</span> · '
                f'<span style="color:#9be0b0;">{ch["drops_count"]} {html.escape(tr("obj_short"))}</span>'
            )
            det_lbl.setTextFormat(Qt.RichText)
            det_lbl.setWordWrap(True)
            det_lbl.setStyleSheet("font-size: 9px; background: transparent; border: none;")
            col.addWidget(det_lbl)
            row.addLayout(col, 1)

            if self._on_select_char is not None and ch["name"] != "Sin detectar" and not active:
                sw_btn = QPushButton(tr("btn_view"))
                sw_btn.setFixedHeight(20)
                sw_btn.setCursor(Qt.PointingHandCursor)
                sw_btn.setStyleSheet(
                    "QPushButton { background: #1e2d34; color: #cdeef4; border: 1px solid #347782; "
                    "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 0px 6px; }"
                    "QPushButton:hover { background: #294650; border-color: #f2dc7e; }"
                )
                sw_btn.clicked.connect(
                    lambda _c=False, cname=ch["name"]: self._on_select_char(cname)
                )
                row.addWidget(sw_btn)
            self.chars_layout.addWidget(card)
        self.chars_layout.addStretch()


_DOCK_PARENT_MAP: dict[str, str] = {
    "art": "art",
    "art_portrait": "art",
    "art_xp": "art",
    "timer": "timer",
    "timer_combat": "timer",
    "timer_dungeon": "timer",
    "combat": "combat",
    "combat_kpi": "combat",
    "turn": "combat",
    "combat_stats": "combat",
    "combat_elements": "combat",
    "combat_spells": "combat",
    "combat_rewards": "combat",
    "combat_autopsy": "combat",
    "states": "states",
    "states_player": "states",
    "states_enemies": "states",
    "session": "session",
    "session_kpi": "session",
    "session_combat": "session",
    "session_economy": "session",
    "session_spells": "session",
    "global_session": "global_session",
    "loot": "loot",
    "party": "party",
    "splits": "splits",
    "history": "history",
}


class _DockModuleCard(QFrame):
    """Collapsible, dockable game-native module card inside OverlayWindow's widget rack."""

    def __init__(
        self,
        module_key: str,
        title: str,
        icon_name: str | None,
        body_widget: QWidget,
        on_undock: Callable[[str], None],
        sub_items: list[tuple[str, str]] | None = None,
        on_spawn_sub: Callable[[str], None] | None = None,
        expanded: bool = True,
    ) -> None:
        super().__init__()
        self.module_key = module_key
        self._base_title = title
        self._expanded = expanded
        self._sub_items = list(sub_items or [])
        self._on_spawn_sub = on_spawn_sub
        self.setProperty("hud_role", "dock_card")
        self.setStyleSheet(_DOCK_CARD_QSS)

        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)

        self.bar = QFrame()
        self.bar.setProperty("hud_role", "dock_bar")
        self.bar.setFixedHeight(27)
        self.bar.setCursor(Qt.PointingHandCursor)
        self.bar.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(28, 70, 78, 228), stop:1 rgba(16, 40, 46, 228)); "
            "border: none; border-bottom: 1px solid #2b626c; "
            "border-top-left-radius: 5px; border-top-right-radius: 5px; }"
        )
        hl = QHBoxLayout(self.bar)
        hl.setContentsMargins(7, 2, 5, 2)
        hl.setSpacing(5)

        if icon_name:
            pm = load_game_qpixmap(icon_name, 13, "#bce6ee")
            if pm is not None and not pm.isNull():
                ico = QLabel()
                ico.setPixmap(pm)
                ico.setFixedSize(13, 13)
                ico.setStyleSheet("background: transparent; border: none;")
                hl.addWidget(ico)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet(
            "color: #f3ecda; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        hl.addWidget(self.title_lbl)

        self.preview_lbl = QLabel("")
        self.preview_lbl.setTextFormat(Qt.RichText)
        self.preview_lbl.setStyleSheet(
            "color: #9bb8c0; font-size: 9px; background: transparent; border: none;"
        )
        hl.addWidget(self.preview_lbl, 1)

        btn_css = (
            "QPushButton { background: rgba(12, 24, 29, 165); color: #dcecf0; "
            "border: 1px solid rgba(90, 172, 184, 115); border-radius: 3px; "
            "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { background: rgba(45, 140, 152, 210); border-color: #f2dc7e; color: #ffffff; }"
        )
        if self._sub_items and on_spawn_sub is not None:
            self.sub_btn = QPushButton("⋯")
            self.sub_btn.setFixedSize(19, 18)
            self.sub_btn.setToolTip("Desacoplar una sub-sección concreta")
            self.sub_btn.setStyleSheet(btn_css)
            self.sub_btn.clicked.connect(self._open_sub_menu)
            hl.addWidget(self.sub_btn)
        else:
            self.sub_btn = None

        self.undock_btn = QPushButton("↗")
        self.undock_btn.setFixedSize(19, 18)
        self.undock_btn.setToolTip("Desacoplar como widget flotante en la pantalla")
        self.undock_btn.setStyleSheet(btn_css)
        self.undock_btn.clicked.connect(lambda: on_undock(self.module_key))
        hl.addWidget(self.undock_btn)

        self.fold_btn = QPushButton("▾" if expanded else "▸")
        self.fold_btn.setFixedSize(19, 18)
        self.fold_btn.setToolTip("Contraer / expandir esta sección")
        self.fold_btn.setStyleSheet(btn_css)
        self.fold_btn.clicked.connect(self.toggle_expanded)
        hl.addWidget(self.fold_btn)

        self.bar.mousePressEvent = self._on_bar_press  # type: ignore[method-assign]
        root.addWidget(self.bar)

        self.body_widget = QWidget()
        self.body_widget.setStyleSheet("background: transparent; border: none;")
        bl = QVBoxLayout(self.body_widget)
        bl.setContentsMargins(6, 5, 6, 6)
        bl.setSpacing(4)
        bl.addWidget(body_widget)
        self.body_widget.setVisible(expanded)
        root.addWidget(self.body_widget)

    def _on_bar_press(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.LeftButton:
            self.toggle_expanded()
            ev.accept()

    def _open_sub_menu(self) -> None:
        if not self._sub_items or self._on_spawn_sub is None or self.sub_btn is None:
            return
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_QSS)
        acts: dict[QAction, str] = {}
        for kind, label in self._sub_items:
            acts[menu.addAction(f"↗ {localized_module_title(kind, label)}")] = kind
        chosen = menu.exec_(self.sub_btn.mapToGlobal(QPoint(0, self.sub_btn.height())))
        if chosen in acts:
            self._on_spawn_sub(acts[chosen])

    def set_expanded(self, expanded: bool) -> None:
        self._expanded = bool(expanded)
        self.body_widget.setVisible(self._expanded)
        self.fold_btn.setText("▾" if self._expanded else "▸")

    def toggle_expanded(self) -> None:
        self.set_expanded(not self._expanded)

    def is_expanded(self) -> bool:
        return self._expanded

    def set_title(self, text: str) -> None:
        self.title_lbl.setText(text)

    def set_preview(self, html_text: str) -> None:
        self.preview_lbl.setText(html_text)


class NarratorTickerView(QFrame):
    """Non-invasive single-line broadcast subtitle bar with auto-dimming and voice controls."""

    IDLE_DIM_S: float = 5.5

    def __init__(
        self,
        on_toggle_voice: Callable[[], None],
        on_open_folder: Callable[[], None],
    ) -> None:
        super().__init__()
        self._last_beat: NarrationBeat | None = None
        self._dimmed: bool = True
        self._accent: str = "#8a7b5c"

        self.setObjectName("narratorTicker")
        self._apply_frame_qss("#8a7b5c", active=False)

        row = QHBoxLayout(self)
        row.setContentsMargins(9, 4, 6, 4)
        row.setSpacing(7)

        self.ico_lbl = QLabel()
        self.ico_lbl.setFixedSize(15, 15)
        self.ico_lbl.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap("sword", 14, "#e8d189")
        if pm is not None and not pm.isNull():
            self.ico_lbl.setPixmap(pm)
        row.addWidget(self.ico_lbl)

        self.subtitle_lbl = QLabel(tr("narrator_idle"))
        self.subtitle_lbl.setWordWrap(True)
        self.subtitle_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.subtitle_lbl.setStyleSheet(
            "color: #8b929d; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        row.addWidget(self.subtitle_lbl, 1)

        self.detail_lbl = QLabel("")
        self.detail_lbl.setVisible(False)
        self.detail_lbl.setStyleSheet(
            "color: #e8d189; font-size: 9px; font-weight: bold; "
            "background: rgba(20, 23, 29, 210); border: 1px solid #4e4739; "
            "border-radius: 3px; padding: 2px 6px;"
        )
        row.addWidget(self.detail_lbl)

        btn_css = (
            "QPushButton { background: rgba(26, 30, 37, 200); color: #dfd8c8; "
            "border: 1px solid #434955; border-radius: 4px; font-size: 10px; padding: 0px 4px; }"
            "QPushButton:hover { background: #463f31; border-color: #e8d189; color: #ffffff; }"
        )
        self.voice_btn = _bind_i18n(QPushButton("🔊"), tip_key="narrator_voice_tip")
        self.voice_btn.setFixedSize(24, 22)
        self.voice_btn.setCursor(Qt.PointingHandCursor)
        self.voice_btn.setStyleSheet(btn_css)
        self.voice_btn.clicked.connect(on_toggle_voice)
        row.addWidget(self.voice_btn)

        self.folder_btn = _bind_i18n(QPushButton("📂"), tip_key="narrator_folder_tip")
        self.folder_btn.setFixedSize(24, 22)
        self.folder_btn.setCursor(Qt.PointingHandCursor)
        self.folder_btn.setStyleSheet(btn_css)
        self.folder_btn.clicked.connect(on_open_folder)
        row.addWidget(self.folder_btn)

    def _apply_frame_qss(self, accent: str, active: bool) -> None:
        bg0 = "rgba(26, 30, 37, 230)" if active else "rgba(18, 21, 27, 165)"
        bg1 = "rgba(18, 21, 27, 236)" if active else "rgba(14, 17, 22, 170)"
        bdr = "#454c58" if active else "#2c313a"
        self.setStyleSheet(
            f"QFrame#narratorTicker {{ "
            f"background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {bg0}, stop:1 {bg1}); "
            f"border: 1px solid {bdr}; border-left: 3px solid {accent}; border-radius: 5px; }}"
        )

    def show_beat(self, beat: NarrationBeat) -> None:
        self._last_beat = beat
        self._accent = beat.accent
        self._dimmed = False
        self._apply_frame_qss(beat.accent, active=True)
        self.subtitle_lbl.setText(beat.subtitle)
        self.subtitle_lbl.setStyleSheet(
            "color: #fbf4e4; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        if beat.detail_chip:
            self.detail_lbl.setText(beat.detail_chip)
            self.detail_lbl.setStyleSheet(
                f"color: {beat.accent}; font-size: 9px; font-weight: bold; "
                f"background: rgba(18, 21, 27, 220); border: 1px solid {beat.accent}; "
                "border-radius: 3px; padding: 2px 6px;"
            )
            self.detail_lbl.setVisible(True)
        else:
            self.detail_lbl.setVisible(False)

    def sync_state(self, beat: NarrationBeat | None, voice_on: bool, now_wall: float) -> None:
        self.voice_btn.setText("🔊" if voice_on else "🔇")
        if beat is not None and beat is not self._last_beat:
            self.show_beat(beat)
        if self._last_beat is None:
            self.subtitle_lbl.setText(tr("narrator_idle"))
            return
        idle = (now_wall - self._last_beat.wall) >= self.IDLE_DIM_S
        if idle != self._dimmed:
            self._dimmed = idle
            self._apply_frame_qss(self._accent if not idle else "#4a4f5a", active=not idle)
            self.subtitle_lbl.setStyleSheet(
                "color: #7d8590; font-size: 10px; font-weight: normal; background: transparent; border: none;"
                if idle
                else "color: #fbf4e4; font-size: 11px; font-weight: bold; background: transparent; border: none;"
            )


class NarratorToastWindow(QWidget):
    """Ornate Wakfu-styled independent click-through multi-monitor narration banner (zero clutter)."""

    HOLD_MS: int = 4800
    VALID_POSITIONS: tuple[str, ...] = ("top", "top_left", "top_right", "bottom")

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._accent: str = "#e8d189"
        self._icon_name: str = "sword"
        self._last_beat: NarrationBeat | None = None

        row = QHBoxLayout(self)
        row.setContentsMargins(20, 14, 22, 14)
        row.setSpacing(12)

        self.medallion_lbl = QLabel()
        self.medallion_lbl.setFixedSize(40, 40)
        self.medallion_lbl.setAlignment(Qt.AlignCenter)
        self._apply_medallion_icon("sword", "#e8d189")
        row.addWidget(self.medallion_lbl, 0, Qt.AlignVCenter)

        self.subtitle_lbl = QLabel("")
        self.subtitle_lbl.setTextFormat(Qt.RichText)
        self.subtitle_lbl.setWordWrap(True)
        self.subtitle_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.subtitle_lbl.setStyleSheet(
            "color: #f4efe3; font-size: 13px; background: transparent; border: none;"
        )
        row.addWidget(self.subtitle_lbl, 1)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._begin_fade_out)

        self._fade_anim = QVariantAnimation(self)
        self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._fade_anim.valueChanged.connect(lambda v: self.setWindowOpacity(float(v)))
        self._fade_anim.finished.connect(self._on_fade_finished)
        self._fading_out = False

    def _apply_medallion_icon(self, icon_name: str, accent: str) -> None:
        self._icon_name = icon_name
        tint = None if icon_name.startswith("elem_") else accent
        pm = load_game_qpixmap(icon_name, 22, tint)
        if pm is None or pm.isNull():
            pm = load_game_qpixmap("sword", 20, accent)
        if pm is not None and not pm.isNull():
            self.medallion_lbl.setPixmap(pm)
        self.medallion_lbl.setStyleSheet(
            f"background: qradialgradient(cx:0.5, cy:0.5, radius:0.6, "
            f"stop:0 rgba(56, 52, 42, 235), stop:0.65 rgba(24, 28, 35, 245), stop:1 rgba(15, 18, 24, 250)); "
            f"border: 2px solid {accent}; border-radius: 20px;"
        )

    def position_on_screen(
        self,
        screen_index: int = 0,
        position: str = "top",
        screen_rects_override: list[QRect] | None = None,
    ) -> QRect:
        """Place the Wakfu banner on the chosen monitor (top, top_left, top_right, or bottom)."""
        if screen_rects_override:
            rects = list(screen_rects_override)
        else:
            screens = QApplication.screens()
            rects = [s.availableGeometry() for s in screens if s is not None]
        if not rects:
            rects = [QRect(0, 0, 1280, 720)]
        idx = max(0, min(int(screen_index), len(rects) - 1))
        avail = rects[idx]

        text_w = max(240, self.subtitle_lbl.sizeHint().width())
        w = min(640, max(360, min(avail.width() - 90, text_w + 112)))
        h = 74
        pos = str(position).lower()
        if pos == "top_left":
            x = avail.left() + 26
            y = avail.top() + 34
        elif pos == "top_right":
            x = avail.right() - w - 26
            y = avail.top() + 34
        elif pos == "bottom":
            x = avail.left() + (avail.width() - w) // 2
            y = max(avail.top() + 20, avail.bottom() - h - 108)
        else:
            x = avail.left() + (avail.width() - w) // 2
            y = avail.top() + 34
        geom = QRect(x, y, w, h)
        self.setGeometry(geom)
        return geom

    def show_beat(
        self,
        beat: NarrationBeat,
        screen_index: int = 0,
        position: str = "top",
        screen_rects_override: list[QRect] | None = None,
    ) -> None:
        """Display an ornate Wakfu narration banner on the target monitor without stealing focus."""
        self._last_beat = beat
        self._accent = beat.accent
        self._apply_medallion_icon(beat.icon_name or "sword", beat.accent)
        self.subtitle_lbl.setText(beat.subtitle_html or html.escape(beat.subtitle))

        self.position_on_screen(screen_index, position, screen_rects_override)
        self._fading_out = False
        self._fade_anim.stop()
        if not _animations_enabled():
            self.setWindowOpacity(0.97)
            self.show()
            self.raise_()
        else:
            start_op = self.windowOpacity() if self.isVisible() else 0.0
            self.setWindowOpacity(start_op)
            self.show()
            self.raise_()
            self._fade_anim.setDuration(165)
            self._fade_anim.setStartValue(start_op)
            self._fade_anim.setEndValue(0.97)
            self._fade_anim.start()
        self.update()
        self._hide_timer.start(self.HOLD_MS)

    def _begin_fade_out(self) -> None:
        if not self.isVisible():
            return
        if not _animations_enabled():
            self.hide()
            return
        self._fading_out = True
        self._fade_anim.stop()
        self._fade_anim.setDuration(300)
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def _on_fade_finished(self) -> None:
        if self._fading_out:
            self._fading_out = False
            self.hide()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        outer = QRectF(4.0, 5.0, max(1.0, w - 8.0), max(1.0, h - 10.0))
        inner = outer.adjusted(3.0, 3.0, -3.0, -3.0)

        # 1. Chamfered Wakfu plaque silhouette
        cut = 9.0
        plaque = QPainterPath()
        plaque.moveTo(outer.left() + cut, outer.top())
        plaque.lineTo(outer.right() - cut, outer.top())
        plaque.lineTo(outer.right(), outer.top() + cut)
        plaque.lineTo(outer.right(), outer.bottom() - cut)
        plaque.lineTo(outer.right() - cut, outer.bottom())
        plaque.lineTo(outer.left() + cut, outer.bottom())
        plaque.lineTo(outer.left(), outer.bottom() - cut)
        plaque.lineTo(outer.left(), outer.top() + cut)
        plaque.closeSubpath()

        p.save()
        p.setClipPath(plaque)

        # Rich Wakfu warm obsidian + bronze base gradient
        bg = QLinearGradient(0, outer.top(), 0, outer.bottom())
        bg.setColorAt(0.0, QColor(36, 40, 48, 244))
        bg.setColorAt(0.5, QColor(24, 27, 34, 246))
        bg.setColorAt(1.0, QColor(17, 20, 26, 248))
        p.fillPath(plaque, bg)

        # Official Wakfu stone texture overlay (NP-window-1.tga)
        stone = load_texture_qpixmap("np_window")
        if stone is not None and not stone.isNull():
            p.setOpacity(0.18)
            p.drawPixmap(
                outer.toRect(),
                stone.scaled(
                    max(1, int(outer.width())),
                    max(1, int(outer.height())),
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation,
                ),
            )
            p.setOpacity(1.0)

        # Left medallion radiant event aura + subtle top metallic sheen
        acc = QColor(self._accent)
        aura = QRadialGradient(40.0, h * 0.5, 130.0)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 86))
        aura.setColorAt(0.5, QColor(acc.red(), acc.green(), acc.blue(), 26))
        aura.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillPath(plaque, aura)

        top_sheen = QLinearGradient(0, outer.top(), 0, outer.top() + 20.0)
        top_sheen.setColorAt(0.0, QColor(238, 218, 152, 48))
        top_sheen.setColorAt(1.0, QColor(238, 218, 152, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), 20.0), top_sheen)

        # Authentic Wakfu ornate corner filigree if available
        orn = load_texture_qpixmap("ornate_frame")
        if orn is not None and not orn.isNull():
            p.setOpacity(0.28)
            p.drawPixmap(
                outer.toRect(),
                orn.scaled(
                    max(1, int(outer.width())),
                    max(1, int(outer.height())),
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation,
                ),
            )
            p.setOpacity(1.0)
        p.restore()

        # 2. Outer metallic champagne-gold chamfered frame + inner hairline bronze bevel
        p.setBrush(Qt.NoBrush)
        frame_grad = QLinearGradient(0, outer.top(), 0, outer.bottom())
        frame_grad.setColorAt(0.0, QColor(244, 224, 152, 230))
        frame_grad.setColorAt(0.5, QColor(168, 146, 98, 200))
        frame_grad.setColorAt(1.0, QColor(112, 98, 70, 215))
        p.setPen(QPen(frame_grad, 1.8))
        p.drawPath(plaque)

        p.setPen(QPen(QColor(acc.red(), acc.green(), acc.blue(), 110), 1.0))
        p.drawRoundedRect(inner, 4.0, 4.0)

        # 3. Top & bottom centered Wakfu diamond gem crests + golden filigree rays
        cx = w * 0.5
        for cy, sz in ((outer.top(), 5.0), (outer.bottom(), 4.0)):
            ray_l = QLinearGradient(cx - 95.0, cy, cx - 10.0, cy)
            ray_l.setColorAt(0.0, QColor(232, 209, 137, 0))
            ray_l.setColorAt(1.0, QColor(246, 228, 162, 225))
            p.setPen(QPen(ray_l, 1.4))
            p.drawLine(QPointF(cx - 95.0, cy), QPointF(cx - sz - 2.0, cy))

            ray_r = QLinearGradient(cx + 10.0, cy, cx + 95.0, cy)
            ray_r.setColorAt(0.0, QColor(246, 228, 162, 225))
            ray_r.setColorAt(1.0, QColor(232, 209, 137, 0))
            p.setPen(QPen(ray_r, 1.4))
            p.drawLine(QPointF(cx + sz + 2.0, cy), QPointF(cx + 95.0, cy))

            gem = QPainterPath()
            gem.moveTo(cx, cy - sz)
            gem.lineTo(cx + sz * 1.35, cy)
            gem.lineTo(cx, cy + sz)
            gem.lineTo(cx - sz * 1.35, cy)
            gem.closeSubpath()
            p.setBrush(acc)
            p.setPen(QPen(QColor("#fbf0c4"), 1.0))
            p.drawPath(gem)


def _is_wakfu_or_krosmolens_foreground() -> bool:
    """Passive Win32 foreground window title check (no process handle or memory read)."""
    if sys.platform != "win32":
        return True
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return True
        length = int(user32.GetWindowTextLengthW(hwnd))
        if length <= 0:
            return False
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.lower()
        return ("wakfu" in title) or ("krosmolens" in title)
    except Exception:
        return True


def _passes_min_rarity(rars: tuple[int, ...], min_rarity: str) -> bool:
    """Filter drops against configured minimum rarity ('all' | 'rare' | 'mythic').

    The log never records the exact rarity of a drop, so `rars` is the full range
    of rarities the item CAN roll as. Filters therefore test the BEST possible
    rarity (max) — an item that can drop as Mythic passes the 'mythic' filter.
    """
    if min_rarity == "rare":
        return bool(rars) and max(rars) >= 2
    if min_rarity == "mythic":
        return bool(rars) and max(rars) >= 3
    return True


def _is_vip_rarity(rars: tuple[int, ...]) -> bool:
    """Return True when the item CAN drop as Mythic (3) or better (up to Epic 7).

    Exact drop rarity is not present in wakfu.log, so any item whose possible
    range reaches Mythic+ counts as VIP-worthy (badge + optional chime).
    """
    return bool(rars) and max(rars) >= 3


def _chat_channel_style(channel: str, reason: str) -> tuple[str, str, str]:
    """Return (accent, badge_color, localized_badge) for a chat alert channel."""
    ch_low = (channel or "").lower()
    rs_low = (reason or "").lower()
    if "amig" in ch_low or "friend" in rs_low or "friend" in ch_low or ch_low == "ami":
        return ("#4ec98c", "#82e3b2", tr("pills_alert_friend"))
    if "priv" in ch_low or "priv" in rs_low or "whisp" in ch_low:
        return ("#c78cf5", "#ddb3ff", tr("pills_alert_priv"))
    if "grem" in ch_low or "guild" in ch_low or "guilde" in ch_low:
        return ("#4ec98c", "#82e3b2", channel.strip("[]")[:12] or "Gremio")
    if "grup" in ch_low or "group" in ch_low or "party" in ch_low:
        return ("#6fc2e8", "#9cd8f5", channel.strip("[]")[:12] or "Grupo")
    if "comerc" in ch_low or "trade" in ch_low or "commer" in ch_low:
        return ("#f0c869", "#f8dfa0", channel.strip("[]")[:12] or "Comercio")
    if "reclut" in ch_low or "recrut" in ch_low or "recruit" in ch_low:
        return ("#e5a654", "#f5c583", channel.strip("[]")[:12] or "Reclut.")
    return ("#d9c796", "#efe0b4", channel.strip("[]")[:12] or "Chat")


def _make_pill_badge(text: str, color: str) -> QLabel:
    bc = QColor(color)
    lbl = QLabel(text)
    lbl.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
    lbl.setStyleSheet(
        f"background: rgba({bc.red()}, {bc.green()}, {bc.blue()}, 42); "
        f"color: {color}; "
        f"border: 1px solid rgba({bc.red()}, {bc.green()}, {bc.blue()}, 185); "
        "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 1px 6px;"
    )
    return lbl


class _CountdownCardBase(QWidget):
    """Chamfered high-contrast Wakfu floating card with optional 3px live countdown bar."""

    CARD_WIDTH: int = 396

    def __init__(
        self,
        accent: str,
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__()
        self._accent = accent
        self._created_at = created_at
        self._expires = expires
        self._is_pinned = is_pinned
        self._flip_x = False
        self._progress = 1.0
        self.setFixedWidth(self.CARD_WIDTH)

    def set_flip_x(self, flip: bool) -> None:
        """Mirror the chamfered chrome horizontally (flat side outward on right-edge placements)."""
        flip = bool(flip)
        if flip != self._flip_x:
            self._flip_x = flip
            self.update()

    def update_progress(self, now_wall: float) -> None:
        if self._is_pinned or self._expires <= self._created_at:
            return
        total = max(0.1, self._expires - self._created_at)
        frac = max(0.0, min(1.0, (self._expires - now_wall) / total))
        if abs(frac - self._progress) >= 0.01:
            self._progress = frac
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        rect = QRectF(0.5, 0.5, max(1.0, w - 1.0), max(1.0, h - 1.0))
        cut = 8.0
        path = QPainterPath()
        if self._flip_x:
            path.moveTo(rect.right() - 2.0, rect.top())
            path.lineTo(rect.left() + cut, rect.top())
            path.lineTo(rect.left(), rect.top() + cut)
            path.lineTo(rect.left(), rect.bottom() - cut)
            path.lineTo(rect.left() + cut, rect.bottom())
            path.lineTo(rect.right() - 2.0, rect.bottom())
        else:
            path.moveTo(rect.left() + 2.0, rect.top())
            path.lineTo(rect.right() - cut, rect.top())
            path.lineTo(rect.right(), rect.top() + cut)
            path.lineTo(rect.right(), rect.bottom() - cut)
            path.lineTo(rect.right() - cut, rect.bottom())
            path.lineTo(rect.left() + 2.0, rect.bottom())
        path.closeSubpath()

        p.save()
        p.setClipPath(path)
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(24, 29, 38, 248))
        bg.setColorAt(0.65, QColor(18, 22, 29, 246))
        bg.setColorAt(1.0, QColor(14, 17, 24, 242))
        p.fillPath(path, bg)

        # Subtle top glass highlight for Wakfu plaque depth
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 246, 218, 22))
        p.drawRect(QRectF(4.0, 1.0, max(0.0, w - cut - 6.0), 1.5))

        acc = QColor(self._accent)
        c0 = QColor(acc.red(), acc.green(), acc.blue(), 72)
        c1 = QColor(acc.red(), acc.green(), acc.blue(), 0)
        if self._flip_x:
            glow = QLinearGradient(w, 0, w - 96.0, 0)
            glow.setColorAt(0.0, c0)
            glow.setColorAt(1.0, c1)
            p.fillRect(QRectF(w - 96.0, 0, 96.0, h), glow)
        else:
            glow = QLinearGradient(0, 0, 96.0, 0)
            glow.setColorAt(0.0, c0)
            glow.setColorAt(1.0, c1)
            p.fillRect(QRectF(0, 0, 96.0, h), glow)

        # Outer-edge accent bar (left normally, right when mirrored)
        p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 248))
        if self._flip_x:
            p.drawRect(QRectF(w - 4.5, 2.0, 4.0, max(2.0, h - 4.0)))
        else:
            p.drawRect(QRectF(0.5, 2.0, 4.0, max(2.0, h - 4.0)))

        # Bottom 3px live countdown progress bar
        if not self._is_pinned and self._expires > self._created_at:
            bar_w = max(0.0, (w - 12.0) * self._progress)
            p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 48))
            p.drawRoundedRect(QRectF(6.0, h - 4.5, max(0.0, w - 12.0), 2.8), 1.4, 1.4)
            p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 235))
            p.drawRoundedRect(QRectF(6.0, h - 4.5, bar_w, 2.8), 1.4, 1.4)
        p.restore()

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(222, 198, 134, 165), 1.0))
        p.drawPath(path)


class _WakfuStatPill(_CountdownCardBase):
    """Legible 2–3 line Wakfu card (zero ellipsis truncation) for states, whispers, and alerts."""

    def __init__(
        self,
        icon_name: str,
        accent: str,
        title: str,
        subtitle: str = "",
        badge: str = "",
        badge_color: str = "",
        body: str = "",
        pixmap: QPixmap | None = None,
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__(accent, created_at=created_at, expires=expires, is_pinned=is_pinned)
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 7, 11, 9 if not is_pinned else 7)
        root.setSpacing(4)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(7)

        ico = QLabel()
        ico.setFixedSize(20, 20)
        ico.setAlignment(Qt.AlignCenter)
        ico.setStyleSheet("background: transparent; border: none;")
        pm = pixmap
        if pm is None or pm.isNull():
            pm = load_game_qpixmap(
                icon_name, 16, None if icon_name.startswith("elem_") else accent
            )
        if pm is not None and not pm.isNull():
            ico.setPixmap(pm.scaled(18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hdr.addWidget(ico)

        title_w = QLabel(title)
        title_w.setWordWrap(True)
        title_w.setStyleSheet(
            "color: #fbf5e6; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(title_w, 1)

        if subtitle:
            sub_w = QLabel(subtitle)
            sub_w.setStyleSheet(
                "color: #b4bcc8; font-size: 10px; background: transparent; border: none;"
            )
            hdr.addWidget(sub_w)

        if badge:
            hdr.addWidget(_make_pill_badge(badge, badge_color or accent))
        root.addLayout(hdr)

        if body:
            body_w = QLabel(body)
            body_w.setWordWrap(True)
            body_w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            body_w.setStyleSheet(
                "color: #ece6d8; font-size: 11px; background: transparent; border: none; padding-left: 27px;"
            )
            root.addWidget(body_w)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Maximum)


class _WakfuLootBundleCard(_CountdownCardBase):
    """Single grouped Combat Loot plaque showing full item names + Wakfu rarity badges + XP Level-Up ETA."""

    def __init__(
        self,
        accent: str,
        rows: list[dict[str, Any]],
        footer_parts: list[str],
        total_items: int,
        created_at: float,
        expires: float,
        xp_block: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(accent, created_at=created_at, expires=expires, is_pinned=False)
        root = QVBoxLayout(self)
        root.setContentsMargins(13, 9, 12, 11)
        root.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(7)
        ico = QLabel()
        ico.setFixedSize(19, 19)
        ico.setAlignment(Qt.AlignCenter)
        ico.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap("collect", 16, accent)
        if pm is not None and not pm.isNull():
            ico.setPixmap(pm)
        hdr.addWidget(ico)

        tl = QLabel(tr("pills_loot_card_title").upper())
        tl.setStyleSheet(
            f"color: {accent}; font-size: 10px; font-weight: bold; "
            "letter-spacing: 0.7px; background: transparent; border: none;"
        )
        hdr.addWidget(tl, 1)
        if total_items > 0:
            hdr.addWidget(
                _make_pill_badge(tr("pills_loot_card_items", n=total_items), accent)
            )
        root.addLayout(hdr)

        for r in rows[:6]:
            row_box = QFrame()
            rc = QColor(r["color"])
            row_box.setStyleSheet(
                f"QFrame {{ background: rgba(28, 34, 44, 190); "
                f"border: 1px solid rgba({rc.red()}, {rc.green()}, {rc.blue()}, 70); "
                f"border-left: 2px solid {r['color']}; border-radius: 4px; }}"
            )
            rl = QHBoxLayout(row_box)
            rl.setContentsMargins(6, 4, 6, 4)
            rl.setSpacing(7)

            ri = QLabel()
            ri.setFixedSize(20, 20)
            ri.setAlignment(Qt.AlignCenter)
            ri.setStyleSheet("background: transparent; border: none;")
            rpm = r.get("pixmap")
            if rpm is None or rpm.isNull():
                rpm = load_game_qpixmap("collect", 15, r["color"])
            if rpm is not None and not rpm.isNull():
                ri.setPixmap(rpm.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            rl.addWidget(ri, 0, Qt.AlignVCenter)

            nm = QLabel(
                f'<b style="color:#f5d98c;">{int(r["qty"])}x</b> '
                f'<span style="color:#fbf5e6;">{html.escape(str(r["name"]))}</span>'
            )
            nm.setTextFormat(Qt.RichText)
            nm.setWordWrap(True)
            nm.setStyleSheet("font-size: 11px; font-weight: bold; background: transparent; border: none;")
            rl.addWidget(nm, 1)

            if r.get("rarity_label"):
                rl.addWidget(_make_pill_badge(r["rarity_label"], r["color"]), 0, Qt.AlignVCenter)
            root.addWidget(row_box)

        if len(rows) > 6:
            more = QLabel(f"+{len(rows) - 6} …")
            more.setStyleSheet(
                "color: #a9b2bf; font-size: 10px; background: transparent; border: none; padding-left: 8px;"
            )
            root.addWidget(more)

        if xp_block and (int(xp_block.get("xp_gain", 0)) > 0 or xp_block.get("fights_left") is not None):
            xp_box = QFrame()
            xp_box.setStyleSheet(
                "QFrame { background: rgba(18, 30, 35, 205); "
                "border: 1px solid rgba(94, 184, 152, 115); border-radius: 5px; }"
            )
            xpl = QVBoxLayout(xp_box)
            xpl.setContentsMargins(8, 5, 8, 6)
            xpl.setSpacing(4)

            top_r = QHBoxLayout()
            top_r.setContentsMargins(0, 0, 0, 0)
            top_r.setSpacing(6)
            xg = int(xp_block.get("xp_gain", 0))
            xph = float(xp_block.get("xph", 0.0))
            xp_txt = f'<b style="color:#8ce88a;">+{fmt_compact(xg)} XP</b>'
            if xph > 0:
                xp_txt += f' <span style="color:#9eb5b8;">({fmt_compact(xph)}/h)</span>'
            xp_lbl = QLabel(xp_txt)
            xp_lbl.setTextFormat(Qt.RichText)
            xp_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            top_r.addWidget(xp_lbl, 1)

            fl = xp_block.get("fights_left")
            ml = xp_block.get("mins_left")
            if fl is not None:
                eta_badge = tr("xp_fights_remaining", n=fl)
                if ml is not None:
                    eta_badge += f" · ~{ml}m"
                top_r.addWidget(_make_pill_badge(eta_badge, "#7ce6b8"))
            xpl.addLayout(top_r)

            xp_rem = xp_block.get("xp_to_next")
            if xp_rem is not None and int(xp_rem) > 0:
                bar = QProgressBar()
                bar.setRange(0, 100)
                bar.setValue(int(xp_block.get("progress_pct", 0)))
                bar.setTextVisible(False)
                bar.setFixedHeight(5)
                bar.setStyleSheet(
                    "QProgressBar { background: rgba(11, 15, 20, 220); border: none; border-radius: 2px; }"
                    "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                    "stop:0 #4dc47e, stop:1 #63d8e6); border-radius: 2px; }"
                )
                xpl.addWidget(bar)

                avg_f = int(xp_block.get("avg_xp_fight", 0))
                if avg_f > 0:
                    sub_lbl = QLabel(
                        tr(
                            "xp_per_fight_short",
                            avg=fmt_compact(avg_f),
                            rem=fmt_compact(int(xp_rem)),
                        )
                    )
                    sub_lbl.setStyleSheet(
                        "color: #9bb4bc; font-size: 9px; background: transparent; border: none;"
                    )
                    xpl.addWidget(sub_lbl)
            root.addWidget(xp_box)

        if footer_parts:
            foot = QLabel("  ·  ".join(footer_parts))
            foot.setWordWrap(True)
            foot.setStyleSheet(
                "color: #e2d9be; font-size: 10px; font-weight: bold; background: transparent; border: none; padding-left: 2px;"
            )
            root.addWidget(foot)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Maximum)


class _WakfuRankingPillCard(_CountdownCardBase):
    """Live temporary combat ranking card (top damage + best crit/hit/heal/armor, allies & monsters)."""

    def __init__(
        self,
        ranking: dict[str, Any],
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__("#f0c869", created_at, expires, is_pinned=is_pinned)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 9 if is_pinned else 12)
        lay.setSpacing(5)

        # Header: Trophy + "RANKING DEL COMBATE" + Turn badge
        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        ico_l = QLabel()
        ico_l.setFixedSize(16, 16)
        ico_l.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap("trophy", 16, "#f4d67c")
        if pm is not None and not pm.isNull():
            ico_l.setPixmap(pm)
        hdr.addWidget(ico_l)

        title_l = QLabel(tr("pills_ranking_title"))
        title_l.setStyleSheet(
            "color: #f6e29c; font-size: 10px; font-weight: bold; "
            "letter-spacing: 0.4px; background: transparent; border: none;"
        )
        hdr.addWidget(title_l, 1)

        turn_badge = QLabel(
            f"T{max(1, int(ranking.get('round_turn') or ranking.get('turns', 1)))}"
        )
        turn_badge.setStyleSheet(
            "background: rgba(240, 200, 105, 36); color: #f6e29c; "
            "border: 1px solid rgba(240, 200, 105, 130); border-radius: 3px; "
            "padding: 1px 6px; font-size: 9px; font-weight: bold;"
        )
        hdr.addWidget(turn_badge)
        lay.addLayout(hdr)

        def _actor_html(name: str, is_enemy: bool) -> str:
            disp = monster_display_name(name) if is_enemy else name
            esc = html.escape(disp[:22])
            if is_enemy:
                return f'<b style="color:#f28888;">☠ {esc}</b>'
            return f'<b style="color:#6ee4d2;">{esc}</b>'

        # Top Damage leaderboard (up to 3 combatants, allies + monsters)
        top_dmg = list(ranking.get("top_damage") or ())[:3]
        if top_dmg:
            dmg_box = QFrame()
            dmg_box.setStyleSheet(
                "QFrame { background: rgba(25, 30, 40, 205); border: 1px solid #394252; border-radius: 4px; }"
            )
            dl = QVBoxLayout(dmg_box)
            dl.setContentsMargins(7, 4, 7, 4)
            dl.setSpacing(2)
            for idx, (who, tot, is_en) in enumerate(top_dmg, start=1):
                r_l = QHBoxLayout()
                r_l.setSpacing(6)
                rank_col = "#ffd85c" if idx == 1 else ("#cbd5e1" if idx == 2 else "#d49c6a")
                lbl = QLabel(f'<b style="color:{rank_col};">#{idx}</b> {_actor_html(who, bool(is_en))}')
                lbl.setTextFormat(Qt.RichText)
                lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                val = QLabel(f"{int(tot):,}".replace(",", "."))
                val.setStyleSheet(
                    "color: #fbf4e4; font-size: 10px; font-weight: bold; background: transparent; border: none;"
                )
                r_l.addWidget(lbl, 1)
                r_l.addWidget(val)
                dl.addLayout(r_l)
            lay.addWidget(dmg_box)

        # Single-hit & support records
        rec_rows: list[tuple[str, str, str, str]] = []
        bc = ranking.get("best_crit") or (0, "", "", False)
        if bc[0] > 0:
            sp = f" ({html.escape(spell_display_name(str(bc[2]))[:18])})" if bc[2] else ""
            rec_rows.append(
                ("crit", tr("pills_rank_crit"), f"{_actor_html(str(bc[1]), bool(bc[3]))}{sp}", f"{int(bc[0]):,}".replace(",", "."))
            )
        bh = ranking.get("best_hit") or (0, "", "", False)
        if bh[0] > 0:
            sp = f" ({html.escape(spell_display_name(str(bh[2]))[:18])})" if bh[2] else ""
            rec_rows.append(
                ("damage", tr("pills_rank_hit"), f"{_actor_html(str(bh[1]), bool(bh[3]))}{sp}", f"{int(bh[0]):,}".replace(",", "."))
            )
        bhl = ranking.get("best_heal") or (0, "", False)
        if bhl[0] > 0:
            rec_rows.append(
                ("heal", tr("pills_rank_heal"), _actor_html(str(bhl[1]), bool(bhl[2])), f"+{int(bhl[0]):,}".replace(",", "."))
            )
        ba = ranking.get("best_armor") or (0, "", False)
        if ba[0] > 0:
            rec_rows.append(
                ("armor", tr("pills_rank_armor"), _actor_html(str(ba[1]), bool(ba[2])), f"+{int(ba[0]):,}".replace(",", "."))
            )

        color_map = {"crit": "#ffd85c", "damage": "#ffae52", "heal": "#6be09a", "armor": "#7cc6f5"}
        for ico_k, tag_txt, who_html, val_txt in rec_rows:
            row = QHBoxLayout()
            row.setSpacing(5)
            ic = QLabel()
            ic.setFixedSize(13, 13)
            ic.setStyleSheet("background: transparent; border: none;")
            ipm = load_game_qpixmap(ico_k, 13, color_map.get(ico_k, "#f0e6d2"))
            if ipm is not None and not ipm.isNull():
                ic.setPixmap(ipm)
            row.addWidget(ic)
            tl = QLabel(f'<b style="color:{color_map.get(ico_k, "#e8d189")};">{html.escape(tag_txt)}</b> · {who_html}')
            tl.setTextFormat(Qt.RichText)
            tl.setStyleSheet("color: #cfd6e0; font-size: 10px; background: transparent; border: none;")
            vl = QLabel(val_txt)
            vl.setStyleSheet(
                f"color: {color_map.get(ico_k, '#fbf4e4')}; font-size: 10px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            row.addWidget(tl, 1)
            row.addWidget(vl)
            lay.addLayout(row)


class PillHudWindow(QWidget):
    """Independent click-through readable cards: grouped rarity loot (14s), turn-paced chat alerts (12s), and critical states."""

    STATE_TTL_S: float = 6.5
    LOOT_TTL_S: float = 14.0
    ALERT_TTL_S: float = 12.0
    REACTIVE_TTL_S: float = 12.0

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(6)
        self._lay.setAlignment(Qt.AlignTop)

        self._last_snap: dict[str, Any] = {}
        self._reactive_items: dict[str, dict[str, Any]] = {}
        self._queued_items: dict[str, dict[str, Any]] = {}
        self._pending_loot: dict[str, Any] = self._empty_pending_loot()
        self._active_loot_state: dict[str, Any] = self._empty_pending_loot()
        self._active_loot_expires: float = 0.0
        self._last_summary_cards: list[dict[str, Any]] = []
        self._rendered_sig: tuple[Any, ...] = ()
        self._force_visible_until: float = 0.0
        self._last_position: str = "left"
        self._cards: list[_CountdownCardBase] = []

        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(120)
        self._progress_timer.timeout.connect(self._tick_progress_bars)

    @staticmethod
    def _empty_pending_loot() -> dict[str, Any]:
        return {"items": {}, "xp_gain": 0, "kamas_gain": 0, "split_text": "", "split_vip": False}

    def _tick_progress_bars(self) -> None:
        if not self.isVisible():
            self._progress_timer.stop()
            return
        now_m = time.monotonic()
        for card in self._cards:
            card.update_progress(now_m)

    def hideEvent(self, event) -> None:
        self._progress_timer.stop()
        super().hideEvent(event)

    def reset_tracking(self) -> None:
        self._last_snap.clear()
        self._reactive_items.clear()
        self._queued_items.clear()
        self._pending_loot = self._empty_pending_loot()
        self._active_loot_state = self._empty_pending_loot()
        self._active_loot_expires = 0.0
        self._rendered_sig = ()
        self._force_visible_until = 0.0
        self.hide()

    def position_on_screen(
        self,
        screen_index: int = 0,
        position: str | None = None,
        screen_rects_override: list[QRect] | None = None,
    ) -> QRect:
        """Anchor the card stack in one of 4 screen corners ('bottom_right' | 'top_right' | 'bottom_left' | 'left')."""
        pos = position or self._last_position or "left"
        self._last_position = pos
        if screen_rects_override:
            rects = list(screen_rects_override)
        else:
            screens = QApplication.screens()
            rects = [s.availableGeometry() for s in screens if s is not None]
        if not rects:
            rects = [QRect(0, 0, 1280, 720)]
        idx = max(0, min(int(screen_index), len(rects) - 1))
        avail = rects[idx]

        self._lay.activate()
        w = _CountdownCardBase.CARD_WIDTH
        if self._cards:
            h = sum(max(36, c.heightForWidth(w) if c.hasHeightForWidth() else c.sizeHint().height()) for c in self._cards) + max(
                0, len(self._cards) - 1
            ) * self._lay.spacing() + 4
        else:
            h = 64
        h = min(h, max(120, avail.height() - 100))

        if pos == "top_right":
            x = avail.right() - w - 16
            y = avail.top() + 56
        elif pos == "bottom_left":
            x = avail.left() + 16
            y = avail.bottom() - h - 72
        elif pos == "left":
            x = avail.left() + 14
            y = avail.top() + max(96, int(avail.height() * 0.22))
        else:  # bottom_right
            x = avail.right() - w - 16
            y = avail.bottom() - h - 72

        x = max(avail.left() + 8, min(x, avail.right() - w - 8))
        y = max(avail.top() + 12, min(y, avail.bottom() - h - 12))
        geom = QRect(x, y, w, h)
        self.setGeometry(geom)
        return geom

    def trigger_sample(
        self,
        now_wall: float,
        screen_index: int = 0,
        position: str = "left",
        screen_rects_override: list[QRect] | None = None,
    ) -> None:
        """Show realistic grouped loot + full whisper + 1t state preview cards."""
        self._last_position = position
        exp = now_wall + self.LOOT_TTL_S
        self._force_visible_until = exp
        mythic_name = "Fragmento de poderoso cinturón fulgurante"
        m_rar = load_item_rarity(mythic_name) or (3,)
        m_lbl, m_col = format_item_rarity(m_rar, tr)
        cap_rar = load_item_rarity("Capacterro") or (2, 3, 4)
        cap_lbl, cap_col = format_item_rarity(cap_rar, tr)

        self._reactive_items = {
            "sample_ranking": {
                "kind": "ranking",
                "order": 0,
                "accent": "#f0c869",
                "ranking": {
                    "turns": 3,
                    "top_damage": [
                        (tr("adventurer"), 12_450, False),
                        ("General crujidor", 4_820, True),
                        ("AllyOne", 3_910, False),
                    ],
                    "best_crit": (4_680, tr("adventurer"), "Hidrólisis", False),
                    "best_hit": (2_950, "General crujidor", "Aplastamiento", True),
                    "best_heal": (1_840, "AllyOne", False),
                    "best_armor": (2_400, tr("adventurer"), False),
                },
                "created_at": now_wall,
                "expires": now_wall + self.ALERT_TTL_S,
            },
            "sample_loot": {
                "kind": "loot_bundle",
                "order": 10,
                "accent": m_col,
                "rows": [
                    {
                        "qty": 1,
                        "name": item_display_name(mythic_name),
                        "rarity_label": m_lbl,
                        "color": m_col,
                        "pixmap": load_item_qpixmap(mythic_name, size=18),
                    },
                    {
                        "qty": 1,
                        "name": item_display_name("Capacterro"),
                        "rarity_label": cap_lbl,
                        "color": cap_col,
                        "pixmap": load_item_qpixmap("Capacterro", size=18),
                    },
                ],
                "xp_block": {
                    "xp_gain": 12_256_000,
                    "xph": 148_000_000.0,
                    "xp_to_next": 110_000_000,
                    "avg_xp_fight": 13_750_000,
                    "fights_left": 8,
                    "mins_left": 6,
                    "progress_pct": 54,
                },
                "footer_parts": [
                    "+420 K",
                    "Split 01:12 (-0:08 PB)",
                ],
                "total_items": 2,
                "created_at": now_wall,
                "expires": exp,
            },
            "sample_alert": {
                "kind": "card",
                "order": 20,
                "icon": "bell",
                "pixmap": None,
                "accent": "#c78cf5",
                "title": "23:45 · AllyOne",
                "subtitle": "",
                "badge": tr("pills_alert_priv"),
                "badge_color": "#ddb3ff",
                "body": tr("pills_sample_whisper"),
                "created_at": now_wall,
                "expires": now_wall + self.ALERT_TTL_S,
            },
        }
        self._render_pills(
            list(self._reactive_items.values()),
            screen_index,
            position=position,
            screen_rects_override=screen_rects_override,
        )

    def replay_last_summary(
        self,
        now_wall: float,
        screen_index: int = 0,
        position: str = "left",
        screen_rects_override: list[QRect] | None = None,
    ) -> bool:
        """Replay the last delivered loot/alert summary for 12s (falls back to sample if empty)."""
        self._last_position = position
        if not self._last_summary_cards:
            self.trigger_sample(
                now_wall,
                screen_index=screen_index,
                position=position,
                screen_rects_override=screen_rects_override,
            )
            return False
        exp = now_wall + self.ALERT_TTL_S
        self._force_visible_until = exp
        self._reactive_items = {}
        for idx, item in enumerate(self._last_summary_cards[:4]):
            clone = dict(item)
            clone["created_at"] = now_wall
            clone["expires"] = exp
            self._reactive_items[f"replay:{idx}"] = clone
        self._render_pills(
            list(self._reactive_items.values()),
            screen_index,
            position=position,
            screen_rects_override=screen_rects_override,
        )
        return True

    def _remember_summary(self, item: dict[str, Any]) -> None:
        if item.get("is_pinned"):
            return
        clone = dict(item)
        if clone.get("kind") == "loot_bundle":
            self._last_summary_cards = [
                c for c in self._last_summary_cards if c.get("kind") != "loot_bundle"
            ]
            self._last_summary_cards.insert(0, clone)
        else:
            self._last_summary_cards.append(clone)
        self._last_summary_cards = self._last_summary_cards[:4]

    def _render_pills(
        self,
        items: list[dict[str, Any]],
        screen_index: int,
        position: str | None = None,
        screen_rects_override: list[QRect] | None = None,
    ) -> None:
        pos = position or self._last_position or "left"
        ordered = sorted(
            items,
            key=lambda it: (int(it.get("order", 99)), -float(it.get("expires", 0.0))),
        )[:5]
        if not ordered:
            if self.isVisible():
                self.hide()
            self._rendered_sig = ()
            self._cards = []
            return

        sig_parts: list[Any] = []
        for it in ordered:
            if it.get("kind") == "ranking":
                rk = it.get("ranking") or {}
                sig_parts.append(
                    (
                        "ranking",
                        int(rk.get("round_turn") or rk.get("turns", 1)),
                        tuple(rk.get("top_damage") or ()),
                        tuple(rk.get("best_crit") or ()),
                        tuple(rk.get("best_hit") or ()),
                        tuple(rk.get("best_heal") or ()),
                        tuple(rk.get("best_armor") or ()),
                        bool(it.get("is_pinned", False)),
                    )
                )
            elif it.get("kind") == "loot_bundle":
                xb = it.get("xp_block") or {}
                sig_parts.append(
                    (
                        "loot",
                        it["accent"],
                        it["total_items"],
                        tuple((r["qty"], r["name"], r["rarity_label"]) for r in it["rows"]),
                        tuple(it["footer_parts"]),
                        (
                            xb.get("xp_gain", 0),
                            xb.get("fights_left"),
                            xb.get("mins_left"),
                            xb.get("progress_pct", 0),
                            xb.get("xp_to_next"),
                        ),
                    )
                )
            else:
                sig_parts.append(
                    (
                        "card",
                        it.get("icon", ""),
                        it["accent"],
                        it.get("title", ""),
                        it.get("subtitle", ""),
                        it.get("badge", ""),
                        it.get("body", ""),
                        bool(it.get("is_pinned", False)),
                    )
                )
        sig = (screen_index, pos, tuple(sig_parts))
        if sig != self._rendered_sig:
            self._rendered_sig = sig
            _clear_layout(self._lay)
            self._cards = []
            for it in ordered:
                if it.get("kind") == "ranking":
                    card: _CountdownCardBase = _WakfuRankingPillCard(
                        it.get("ranking") or {},
                        created_at=float(it.get("created_at", 0.0)),
                        expires=float(it.get("expires", 0.0)),
                        is_pinned=bool(it.get("is_pinned", False)),
                    )
                elif it.get("kind") == "loot_bundle":
                    card = _WakfuLootBundleCard(
                        it["accent"],
                        it["rows"],
                        it["footer_parts"],
                        int(it["total_items"]),
                        created_at=float(it.get("created_at", 0.0)),
                        expires=float(it.get("expires", 0.0)),
                        xp_block=it.get("xp_block"),
                    )
                else:
                    card = _WakfuStatPill(
                        it.get("icon", "bell"),
                        it["accent"],
                        it.get("title", ""),
                        it.get("subtitle", ""),
                        it.get("badge", ""),
                        it.get("badge_color", ""),
                        body=it.get("body", ""),
                        pixmap=it.get("pixmap"),
                        created_at=float(it.get("created_at", 0.0)),
                        expires=float(it.get("expires", 0.0)),
                        is_pinned=bool(it.get("is_pinned", False)),
                    )
                card.set_flip_x(pos in ("bottom_right", "top_right"))
                self._cards.append(card)
                self._lay.addWidget(card)

        self.position_on_screen(
            screen_index, position=pos, screen_rects_override=screen_rects_override
        )
        if not self.isVisible():
            self.setWindowOpacity(0.96)
            self.show()
            self.raise_()
        if not self._progress_timer.isActive():
            self._progress_timer.start()

    @staticmethod
    def _state_pill_payload(
        st: ActiveState, now_wall: float, expires: float, is_pinned: bool = False
    ) -> dict[str, Any]:
        is_urgent = st.duration_mode == "turns" and st.remaining_turns == 1
        if is_urgent:
            accent, bcol, order = "#e06c6e", "#ff8e90", 0
            badge = tr("pills_state_last_turn")
        elif st.is_player:
            accent, bcol, order = "#6fc2e8", "#8bd4f4", 40
            if st.duration_mode == "turns" and st.remaining_turns is not None:
                badge = f"{st.remaining_turns}t"
            elif st.duration_mode == "infinite":
                badge = "∞"
            elif st.level is not None:
                badge = tr("state_lvl", lvl=st.level)
            else:
                badge = ""
        else:
            accent, bcol, order = "#e5a654", "#f2bd74", 45
            if st.duration_mode == "turns" and st.remaining_turns is not None:
                badge = f"{st.remaining_turns}t"
            elif st.level is not None:
                badge = tr("state_lvl", lvl=st.level)
            else:
                badge = ""

        sub = ""
        if not st.is_player:
            sub = monster_display_name(st.target)
        elif st.level is not None and badge and badge != tr("state_lvl", lvl=st.level):
            sub = tr("state_lvl", lvl=st.level)

        return {
            "kind": "card",
            "order": order,
            "icon": "spell",
            "pixmap": load_state_qpixmap(st.name, size=18),
            "accent": accent,
            "title": state_display_name(st.name),
            "subtitle": sub,
            "badge": badge,
            "badge_color": bcol,
            "body": "",
            "created_at": now_wall,
            "expires": expires,
            "is_pinned": is_pinned,
        }

    @staticmethod
    def _pending_has_vip(pending: dict[str, Any]) -> bool:
        if pending.get("split_vip"):
            return True
        for item_name, qty in pending.get("items", {}).items():
            if int(qty) > 0 and _is_vip_rarity(load_item_rarity(item_name)):
                return True
        return False

    def _build_loot_bundle_item(
        self,
        pending: dict[str, Any],
        state: WakfuState,
        min_rarity: str,
        now_wall: float,
    ) -> tuple[dict[str, Any] | None, bool]:
        """Turn accumulated pending drops + XP/Kamas/Split into 1 grouped Loot plaque."""
        rows: list[dict[str, Any]] = []
        vip_hit = bool(pending.get("split_vip", False))
        best_rank = -1
        best_color = "#88c959"
        total_qty = 0

        for item_name, qty in pending.get("items", {}).items():
            if int(qty) <= 0:
                continue
            rars = load_item_rarity(item_name)
            if _is_vip_rarity(rars):
                vip_hit = True
            if not _passes_min_rarity(rars, min_rarity):
                continue
            rar_lbl, rar_col = format_item_rarity(rars, tr)
            rank = max(rars) if rars else 1
            if rank > best_rank:
                best_rank = rank
                best_color = rar_col
            total_qty += int(qty)
            rows.append(
                {
                    "qty": int(qty),
                    "name": item_display_name(item_name),
                    "rarity_label": rar_lbl or "Drop",
                    "color": rar_col,
                    "rank": rank,
                    "pixmap": load_item_qpixmap(item_name, size=20),
                }
            )
        rows.sort(key=lambda r: (-int(r["rank"]), r["name"].lower()))

        xp_gain = int(pending.get("xp_gain", 0))
        xp_block: dict[str, Any] | None = None
        if xp_gain > 0:
            eta = state.level_up_eta(now_wall, recent_xp_hint=xp_gain)
            xp_block = {
                "xp_gain": xp_gain,
                "xph": eta["xph"],
                "xp_to_next": eta["xp_to_next"],
                "avg_xp_fight": eta["avg_xp_fight"],
                "fights_left": eta["fights_left"],
                "mins_left": eta["mins_left"],
                "progress_pct": eta["progress_pct"],
            }

        footer: list[str] = []
        k_gain = int(pending.get("kamas_gain", 0))
        if k_gain != 0:
            footer.append(f"{'+' if k_gain >= 0 else ''}{fmt_compact(k_gain)} K")

        if pending.get("split_text"):
            footer.append(str(pending["split_text"]))

        if not rows and not footer and xp_block is None:
            return (None, vip_hit)

        card_item = {
            "kind": "loot_bundle",
            "order": 10,
            "accent": best_color,
            "rows": rows,
            "xp_block": xp_block,
            "footer_parts": footer,
            "total_items": total_qty,
            "created_at": now_wall,
            "expires": now_wall + self.LOOT_TTL_S,
        }
        return (card_item, vip_hit)

    def sync_from_state(
        self,
        state: WakfuState,
        enabled: bool,
        behavior: str,
        metrics: list[str] | set[str],
        screen_index: int,
        now_wall: float,
        screen_rects_override: list[QRect] | None = None,
        stopwatch: DungeonStopwatch | None = None,
        records: dict[str, Any] | None = None,
        position: str = "left",
        min_rarity: str = "all",
        hold_in_combat: bool = True,
        only_when_wakfu_focused: bool = False,
        ranking_only_self: bool = False,
        on_vip_event: Callable[[], None] | None = None,
    ) -> None:
        """Update floating readable cards with grouped loot (14s), turn-paced hold/flush, and focus guard."""
        self._last_position = position
        if not enabled:
            if self.isVisible():
                self.hide()
            return

        if (
            only_when_wakfu_focused
            and now_wall >= self._force_visible_until
            and not _is_wakfu_or_krosmolens_foreground()
        ):
            if self.isVisible():
                self.hide()
            return

        allowed = set(metrics or ())
        fight = state.current_fight if state.in_fight else None
        ses = state.session

        fid = id(fight) if fight is not None else 0
        turn_n = fight.turns if fight is not None else 0
        ranking_snap = fight.ranking_snapshot() if fight is not None else {}
        if ranking_only_self and fight is not None and state.player_name:
            me = str(state.player_name).strip()
            if me:
                ranking_snap = dict(ranking_snap)
                ranking_snap["top_damage"] = [
                    row
                    for row in (ranking_snap.get("top_damage") or [])
                    if str(row[0]).strip() == me
                ]
                for bk in ("best_crit", "best_hit"):
                    v = ranking_snap.get(bk) or (0, "", "", False)
                    ranking_snap[bk] = v if str(v[1]).strip() == me else (0, "", "", False)
                for bk in ("best_heal", "best_armor"):
                    v = ranking_snap.get(bk) or (0, "", False)
                    ranking_snap[bk] = v if str(v[1]).strip() == me else (0, "", False)
        ranking_has_data = bool(
            ranking_snap
            and (
                ranking_snap.get("top_damage")
                or (ranking_snap.get("best_crit") or (0,))[0] > 0
                or (ranking_snap.get("best_hit") or (0,))[0] > 0
                or (ranking_snap.get("best_heal") or (0,))[0] > 0
                or (ranking_snap.get("best_armor") or (0,))[0] > 0
            )
        )
        ranking_sig = (
            (
                tuple(ranking_snap.get("top_damage") or ()),
                tuple(ranking_snap.get("best_crit") or ()),
                tuple(ranking_snap.get("best_hit") or ()),
                tuple(ranking_snap.get("best_heal") or ()),
                tuple(ranking_snap.get("best_armor") or ()),
            )
            if ranking_has_data
            else ()
        )
        cur_drops = dict(ses.drops_by_item)
        xp = ses.xp
        kamas = ses.kamas
        fights_done = len(state.fight_history)
        alert_seq = state.alert_seq
        expire_seq = state.state_expire_seq

        prev = self._last_snap
        if not prev:
            self._last_snap = {
                "fid": fid,
                "in_fight": bool(state.in_fight),
                "turns": turn_n,
                "ranking_sig": ranking_sig,
                "drops": cur_drops,
                "xp": xp,
                "kamas": kamas,
                "fights_done": fights_done,
                "alert_seq": alert_seq,
                "expire_seq": expire_seq,
            }
            if now_wall < self._force_visible_until and self._reactive_items:
                self._render_pills(
                    list(self._reactive_items.values()),
                    screen_index,
                    position=position,
                    screen_rects_override=screen_rects_override,
                )
            return

        same_fight = prev.get("fid") == fid and fid != 0
        turn_passed = bool(same_fight and turn_n > int(prev.get("turns", 0)))
        fight_just_ended = bool(prev.get("in_fight") and not state.in_fight)

        has_new_activity = bool(
            cur_drops != prev.get("drops", {})
            or xp != prev.get("xp", 0)
            or kamas != prev.get("kamas", 0)
            or alert_seq != prev.get("alert_seq", 0)
            or turn_passed
            or fight_just_ended
            or (fight is not None and ranking_sig != prev.get("ranking_sig", ()))
        )
        if now_wall < self._force_visible_until and not has_new_activity:
            self._render_pills(
                list(self._reactive_items.values()),
                screen_index,
                position=position,
                screen_rects_override=screen_rects_override,
            )
            return

        if has_new_activity and self._force_visible_until > 0.0:
            self._force_visible_until = 0.0
            for sk in list(self._reactive_items):
                if sk.startswith(("sample_", "replay:")):
                    self._reactive_items.pop(sk, None)

        hold_now = bool(hold_in_combat and state.in_fight and not turn_passed)
        vip_triggered = False

        # --- CHANNEL 1: LIVE TEMPORARY COMBAT RANKING (ALLIES + MONSTERS) ---
        if "states" in allowed:
            if fight is None or fight_just_ended:
                self._reactive_items.pop("combat_ranking", None)
                self._queued_items.pop("combat_ranking", None)
            elif (
                behavior != "combat_fixed"
                and ranking_has_data
                and (ranking_sig != prev.get("ranking_sig", ()) or turn_passed)
            ):
                self._reactive_items["combat_ranking"] = {
                    "kind": "ranking",
                    "order": 1,
                    "accent": "#f0c869",
                    "ranking": ranking_snap,
                    "created_at": now_wall,
                    "expires": now_wall + self.ALERT_TTL_S,
                }

        # --- CHANNEL 1b: TURN PASSED NOTICE (round inferred from local player turns) ---
        if "turns" in allowed and turn_passed and fight is not None:
            rn = max(1, int(ranking_snap.get("round_turn") or fight.turns or 1))
            actor_name = str(getattr(fight, "last_turn_actor", "") or "").strip()
            self._reactive_items["turn_passed"] = {
                "kind": "card",
                "order": 15,
                "icon": "hourglass",
                "pixmap": None,
                "accent": "#8fd0da",
                "title": actor_name or tr("pills_turn_passed"),
                "subtitle": tr("pills_turn_round", n=rn),
                "badge": f"T{rn}",
                "badge_color": "#8bd4f4",
                "body": "",
                "created_at": now_wall,
                "expires": now_wall + 6.0,
            }

        # --- CHANNEL 2: GROUPED LOOT WITH RARITY + XP ETA + KAMAS + PB SPLITS (14s) ---
        if "farm" in allowed:
            # New fight started: start a clean loot accumulator so old drops never bleed in
            if fid != 0 and fid != prev.get("fid"):
                self._active_loot_state = self._empty_pending_loot()
                self._active_loot_expires = 0.0
                self._reactive_items.pop("farm_loot_bundle", None)

            prev_drops = prev.get("drops", {})
            for item_name, qty in cur_drops.items():
                diff_qty = int(qty) - int(prev_drops.get(item_name, 0))
                if diff_qty > 0:
                    self._pending_loot["items"][item_name] = (
                        int(self._pending_loot["items"].get(item_name, 0)) + diff_qty
                    )
            if xp > prev.get("xp", 0):
                self._pending_loot["xp_gain"] += xp - prev.get("xp", 0)
            if kamas != prev.get("kamas", 0):
                self._pending_loot["kamas_gain"] += kamas - prev.get("kamas", 0)
            if fights_done > prev.get("fights_done", 0) and state.fight_history:
                last_f = state.fight_history[-1]
                skey = last_f.split_key()
                rec = (records or {}).get(skey) if skey else None
                if isinstance(rec, dict) and rec.get("best_s"):
                    dur = last_f.duration()
                    best_s = float(rec["best_s"])
                    diff_s = dur - best_s
                    if abs(diff_s) < 0.05 and int(rec.get("runs", 1)) > 1:
                        self._pending_loot["split_text"] = (
                            f"Split {fmt_stopwatch(dur)} ({tr('pills_split_pb_new')})"
                        )
                        self._pending_loot["split_vip"] = True
                    elif diff_s <= 0:
                        self._pending_loot["split_text"] = (
                            f"Split {fmt_stopwatch(dur)} (-{fmt_stopwatch(abs(diff_s))} PB)"
                        )
                    else:
                        self._pending_loot["split_text"] = (
                            f"Split {fmt_stopwatch(dur)} (+{fmt_stopwatch(diff_s)} PB)"
                        )

            still_active_bundle = bool(
                "farm_loot_bundle" in self._reactive_items
                and now_wall < self._active_loot_expires
            )
            # Safety backfill on fight end so resources logged before End fight never vanish
            if fight_just_ended and state.last_fight is not None:
                lf = state.last_fight
                for item_name, qty in lf.drops_by_item.items():
                    already = (
                        int(self._active_loot_state["items"].get(item_name, 0))
                        if still_active_bundle
                        else 0
                    )
                    pend_q = int(self._pending_loot["items"].get(item_name, 0))
                    if already + pend_q < int(qty):
                        self._pending_loot["items"][item_name] = int(qty) - already
                if lf.xp > 0:
                    already_xp = (
                        int(self._active_loot_state["xp_gain"]) if still_active_bundle else 0
                    )
                    if already_xp + int(self._pending_loot["xp_gain"]) < lf.xp:
                        self._pending_loot["xp_gain"] = lf.xp - already_xp

            has_pending_loot = bool(
                self._pending_loot["items"]
                or self._pending_loot["xp_gain"]
                or self._pending_loot["kamas_gain"]
                or self._pending_loot["split_text"]
            )
            # Merge into active bundle (prevents XP/Split 2s later from erasing combat drops!)
            if has_pending_loot and (not state.in_fight or not hold_in_combat):
                new_vip = self._pending_has_vip(self._pending_loot)
                if still_active_bundle:
                    merged = self._active_loot_state
                else:
                    merged = self._empty_pending_loot()
                for item_name, qty in self._pending_loot["items"].items():
                    merged["items"][item_name] = int(merged["items"].get(item_name, 0)) + int(qty)
                merged["xp_gain"] = int(merged["xp_gain"]) + int(self._pending_loot["xp_gain"])
                merged["kamas_gain"] = int(merged["kamas_gain"]) + int(self._pending_loot["kamas_gain"])
                if self._pending_loot["split_text"]:
                    merged["split_text"] = self._pending_loot["split_text"]
                if self._pending_loot["split_vip"]:
                    merged["split_vip"] = True
                self._pending_loot = self._empty_pending_loot()

                bundle, _bundle_vip = self._build_loot_bundle_item(
                    merged, state, min_rarity, now_wall
                )
                if new_vip:
                    vip_triggered = True
                if bundle is not None:
                    self._active_loot_state = merged
                    self._active_loot_expires = float(bundle["expires"])
                    self._reactive_items["farm_loot_bundle"] = bundle
                    self._remember_summary(bundle)

        # --- CHANNEL 3: FULL WHISPERS & CHAT ALERTS (12s, ZERO ELLIPSIS) ---
        if "alerts" in allowed and alert_seq != prev.get("alert_seq", 0) and state.chat_alerts:
            al = state.chat_alerts[0]
            acc, bcol, badge = _chat_channel_style(al.channel, al.reason)
            clk_short = al.clock[:5] if al.clock else ""
            who = al.sender or badge
            title = f"{clk_short} · {who}" if clk_short else who
            alert_item = {
                "kind": "card",
                "order": 20,
                "icon": "bell",
                "pixmap": None,
                "accent": acc,
                "title": title,
                "subtitle": "",
                "badge": badge,
                "badge_color": bcol,
                "body": al.message,
                "created_at": now_wall,
                "expires": now_wall + self.ALERT_TTL_S,
            }
            akey = f"alert:{alert_seq}"
            if hold_now:
                self._queued_items[akey] = alert_item
            else:
                self._reactive_items[akey] = alert_item
                self._remember_summary(alert_item)
            self._cap_alert_items()

        # Flush turn-held queued cards when player passes turn (segundos devueltos) OR fight ends!
        if self._queued_items and (turn_passed or not state.in_fight or not hold_in_combat):
            for qk, qv in self._queued_items.items():
                ttl = self.ALERT_TTL_S if qk.startswith("alert:") else self.STATE_TTL_S
                qv["created_at"] = now_wall
                qv["expires"] = now_wall + ttl
                self._reactive_items[qk] = qv
                if qk.startswith("alert:"):
                    self._remember_summary(qv)
            self._queued_items.clear()
            self._cap_alert_items()

        if vip_triggered and on_vip_event is not None:
            on_vip_event()

        self._cap_alert_items()

        # Prune expired items and items belonging to disabled channels
        def _keep(k: str, v: dict[str, Any]) -> bool:
            if float(v["expires"]) <= now_wall:
                return False
            if k == "combat_ranking" and ("states" not in allowed or fight is None):
                return False
            if k == "turn_passed" and "turns" not in allowed:
                return False
            if k.startswith(("drop:", "farm_")) and "farm" not in allowed:
                return False
            if k.startswith("alert:") and "alerts" not in allowed:
                return False
            return True

        self._reactive_items = {k: v for k, v in self._reactive_items.items() if _keep(k, v)}

        visible: list[dict[str, Any]] = list(self._reactive_items.values())
        if behavior == "combat_fixed" and fight is not None:
            if "states" in allowed and ranking_has_data:
                visible.append(
                    {
                        "kind": "ranking",
                        "order": 1,
                        "accent": "#f0c869",
                        "ranking": ranking_snap,
                        "created_at": now_wall,
                        "expires": now_wall + 1.0,
                        "is_pinned": True,
                    }
                )
            if (
                "farm" in allowed
                and stopwatch is not None
                and stopwatch.running
                and stopwatch.manual_started
            ):
                el = stopwatch.elapsed(now_wall)
                visible.append(
                    {
                        "kind": "card",
                        "order": 35,
                        "icon": "dungeon",
                        "pixmap": None,
                        "accent": "#e8d189",
                        "title": fmt_stopwatch(el, include_hours=el >= 3600),
                        "subtitle": stopwatch.zone_name or "Mazmorra",
                        "badge": "LIVE",
                        "badge_color": "#f4e2a4",
                        "body": "",
                        "created_at": now_wall,
                        "expires": now_wall + 1.0,
                        "is_pinned": True,
                    }
                )

        self._render_pills(
            visible,
            screen_index,
            position=position,
            screen_rects_override=screen_rects_override,
        )

        self._last_snap = {
            "fid": fid,
            "in_fight": bool(state.in_fight),
            "turns": turn_n,
            "ranking_sig": ranking_sig,
            "drops": cur_drops,
            "xp": xp,
            "kamas": kamas,
            "fights_done": fights_done,
            "alert_seq": alert_seq,
            "expire_seq": expire_seq,
        }

    def _cap_alert_items(self, max_alerts: int = 2) -> None:
        """Keep at most `max_alerts` chat/whisper pills so message notifications
        never evict ranking, loot, turn or state cards from the pill stack."""
        alert_keys = [
            k
            for k in self._reactive_items
            if k.startswith("alert:")
        ]
        if len(alert_keys) <= max_alerts:
            return
        alert_keys.sort(
            key=lambda k: float(self._reactive_items[k].get("created_at", 0.0))
        )
        for old_k in alert_keys[:-max_alerts]:
            self._reactive_items.pop(old_k, None)


class DetachedModuleWindow(WakfuWindow):
    """Standalone resizable Wakfu window wrapping any module or fine sub-section."""

    _TITLES = {
        "art": ("Arte del personaje", (230, 122), (360, 134)),
        "art_portrait": ("Retrato del personaje", (215, 105), (310, 130)),
        "art_xp": ("Barra XP", (200, 76), (340, 82)),
        "timer": ("Cronómetro", (245, 76), (390, 82)),
        "timer_combat": ("Reloj de combate", (190, 72), (260, 78)),
        "timer_dungeon": ("Cronómetro mazmorra", (215, 72), (280, 78)),
        "combat": ("Combate en vivo", (340, 220), (620, 340)),
        "combat_kpi": ("KPIs de combate", (260, 138), (420, 152)),
        "turn": ("Turno actual", (260, 135), (430, 215)),
        "combat_stats": ("Resumen combate", (220, 115), (340, 135)),
        "combat_elements": ("Elementos combate", (220, 80), (360, 92)),
        "combat_spells": ("Hechizos combate", (250, 145), (390, 215)),
        "combat_rewards": ("Recompensas combate", (220, 125), (360, 155)),
        "combat_autopsy": ("Autopsia daño recibido", (220, 100), (360, 140)),
        "states": ("Estados", (240, 155), (400, 210)),
        "states_player": ("Mis estados", (220, 120), (360, 165)),
        "states_enemies": ("Estados en enemigos", (220, 120), (360, 165)),
        "session": ("Resumen de sesión", (280, 200), (480, 300)),
        "session_kpi": ("KPIs de sesión", (250, 100), (410, 115)),
        "session_combat": ("Combate acumulado", (225, 130), (360, 160)),
        "session_economy": ("Economía y botín", (235, 150), (390, 195)),
        "session_spells": ("Hechizos de sesión", (250, 145), (400, 210)),
        "global_session": ("Sesión global (cuenta)", (270, 175), (450, 250)),
        "loot": ("Botín / Drops", (240, 150), (400, 215)),
        "party": ("Grupo / Aliados", (245, 140), (400, 195)),
        "splits": ("Récords / Splits", (245, 145), (400, 215)),
        "history": ("Historial de combates", (270, 170), (460, 250)),
        "alerts": ("Alertas chat", (250, 155), (410, 220)),
        "narrator": ("Narrador en vivo", (340, 62), (560, 74)),
    }

    _BANNER_MODES = {"art": "full", "art_portrait": "art_only", "art_xp": "xp_only"}
    _TIMER_MODES = {"timer": "full", "timer_combat": "combat_only", "timer_dungeon": "dungeon_only"}
    _FIGHT_SECTIONS = {
        "combat": "all",
        "combat_kpi": "kpi",
        "combat_stats": "stats",
        "combat_elements": "elements",
        "combat_spells": "spells",
        "combat_rewards": "rewards",
        "combat_autopsy": "autopsy",
    }
    _SESSION_SECTIONS = {
        "session": "all",
        "session_kpi": "kpi",
        "session_combat": "combat",
        "session_economy": "economy",
        "session_spells": "spells",
    }
    _STATES_SCOPES = {"states": "all", "states_player": "player", "states_enemies": "enemies"}

    def __init__(
        self,
        panel_cfg: dict[str, Any],
        main: OverlayWindow,
    ) -> None:
        self.panel_cfg = panel_cfg
        self.main = main
        self.kind = str(panel_cfg.get("kind", "combat"))
        self._has_custom_title = bool(str(panel_cfg.get("title") or "").strip())
        fallback_title, min_sz, def_sz = self._TITLES.get(
            self.kind, ("KrosmoLens", (220, 120), (320, 240))
        )
        title = localized_module_title(self.kind, fallback_title)
        is_full_view = self.kind in {"combat", "session", "history", "states", "alerts", "art"}
        super().__init__(
            title=panel_cfg.get("title") or title,
            min_size=min_sz,
            opacity=float(main.cfg.get("opacity", 0.92)),
            on_geometry_changed=lambda g: main._update_panel_cfg(panel_cfg["id"], **g),
            on_user_close=lambda: main._remove_panel(panel_cfg["id"]),
            compact_header=not is_full_view,
            snap_provider=lambda: main._sibling_rects_for(self),
        )

        self.dock_btn: QPushButton | None = None
        if self.kind in _DOCK_PARENT_MAP:
            self.dock_btn = _bind_i18n(QPushButton("↙"), tip_key="redock_all")
            self.dock_btn.setFixedSize(18 if not is_full_view else 21, 18 if not is_full_view else 21)
            self.dock_btn.setStyleSheet(_HDR_BTN_QSS)
            self.dock_btn.clicked.connect(lambda: main.dock_module(panel_cfg["id"]))
            self.add_header_button(self.dock_btn)

        self.banner: CharacterBanner | None = None
        self.mini_banner: CharacterBanner | None = None
        self.turn_card: TurnCardWidget | None = None
        self.timer_strip: TimerStripWidget | None = None
        self.fight_view: FightDetailView | None = None
        self.session_view: SessionTabView | None = None
        self.history_view: HistoryView | None = None
        self.alerts_view: AlertsView | None = None
        self.states_view: StatesView | None = None
        self.loot_view: LootView | None = None
        self.party_view: PartyView | None = None
        self.splits_view: SplitsView | None = None
        self.global_session_view: GlobalSessionView | None = None
        self.narrator_view: NarratorTickerView | None = None

        if self.kind in self._BANNER_MODES:
            mode = self._BANNER_MODES[self.kind]
            self.banner = CharacterBanner(
                main.cfg,
                main.cfg_path,
                main.base_dir,
                on_art_changed=main._on_external_refresh,
                standalone=(mode != "xp_only"),
                mode=mode,
            )
            self.content_layout.addWidget(self.banner, 1 if mode != "xp_only" else 0)
            if mode == "xp_only":
                self.content_layout.addStretch()
            else:
                self.mini_banner = CharacterBanner(
                    main.cfg,
                    main.cfg_path,
                    main.base_dir,
                    compact=True,
                    mode=mode,
                )
                self.set_mini_banner(self.mini_banner)
                self.mini_lbl.setVisible(False)
        elif self.kind in self._FIGHT_SECTIONS:
            self.fight_view = FightDetailView(
                show_session_compare=True,
                section=self._FIGHT_SECTIONS[self.kind],
                landscape=(self.kind == "combat"),
            )
            scroll = _FitWidthScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setStyleSheet(_SCROLLBAR_QSS)
            scroll.setWidget(self.fight_view)
            self.content_layout.addWidget(scroll, 1)
        elif self.kind in self._SESSION_SECTIONS:
            self.session_view = SessionTabView(
                main._export_json,
                main._export_csv,
                section=self._SESSION_SECTIONS[self.kind],
            )
            scroll = _FitWidthScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setStyleSheet(_SCROLLBAR_QSS)
            scroll.setWidget(self.session_view)
            self.content_layout.addWidget(scroll, 1)
        elif self.kind in self._STATES_SCOPES:
            self.states_view = StatesView(
                scope=self._STATES_SCOPES[self.kind],
                on_edit_rule=main._edit_state_rule,
                on_toggle_sound=main._toggle_state_expire_sound,
            )
            self.content_layout.addWidget(self.states_view, 1)
        elif self.kind == "history":
            self.history_view = HistoryView(
                on_clear_history=lambda: main._open_clear_history_dialog(self),
                on_export_json=main._export_json,
                on_export_csv=main._export_csv,
            )
            self.content_layout.addWidget(self.history_view, 1)
        elif self.kind == "turn":
            self.turn_card = TurnCardWidget(compact_standalone=True)
            self.content_layout.addWidget(self.turn_card)
            self.content_layout.addStretch()
        elif self.kind in self._TIMER_MODES:
            self.timer_strip = TimerStripWidget(
                main.stopwatch,
                main._toggle_dungeon_timer,
                main._reset_dungeon_timer,
                main._set_dungeon_auto,
                mode=self._TIMER_MODES[self.kind],
            )
            self.content_layout.addWidget(self.timer_strip)
            self.content_layout.addStretch()
        elif self.kind == "alerts":
            self.alerts_view = AlertsView(main._open_alert_config, main._clear_alerts)
            self.content_layout.addWidget(self.alerts_view, 1)
        elif self.kind == "loot":
            self.loot_view = LootView()
            self.content_layout.addWidget(self.loot_view, 1)
        elif self.kind == "party":
            self.party_view = PartyView()
            self.content_layout.addWidget(self.party_view, 1)
        elif self.kind == "splits":
            self.splits_view = SplitsView(main._save_dungeon_split, main._delete_record)
            self.content_layout.addWidget(self.splits_view, 1)
        elif self.kind == "global_session":
            self.global_session_view = GlobalSessionView(
                main.select_character_profile,
                main.reset_global_session,
            )
            self.content_layout.addWidget(self.global_session_view, 1)
        elif self.kind == "narrator":
            self.narrator_view = NarratorTickerView(
                on_toggle_voice=main.toggle_narrator_voice,
                on_open_folder=main.open_voices_folder,
            )
            self.content_layout.addWidget(self.narrator_view, 1)

        self.apply_saved_geometry(panel_cfg, def_sz)

    def refresh_language(self) -> None:
        if not self._has_custom_title:
            fallback = self._TITLES.get(self.kind, ("KrosmoLens",))[0]
            self.header_title_lbl.setText(localized_module_title(self.kind, fallback))

    def refresh(self, rebuild_lists: bool, now_wall: float) -> None:
        state = self.main.state
        ses = state.session
        fight = state.active_or_last_fight
        sep = '<span style="color:#586770;"> · </span>'

        if self.banner is not None:
            self.banner.update_state(state, now_wall)
            if self.mini_banner is not None:
                self.mini_banner.update_state(state, now_wall)
            elif self.kind == "art_xp":
                nxt = (
                    fmt_compact(ses.xp_to_next_level)
                    if ses.xp_to_next_level is not None
                    else "—"
                )
                self.mini_lbl.setText(
                    f'{_mini_pill("XP", f"+{fmt_compact(ses.xp)} ({fmt_compact(ses.xp_per_hour(now_wall))}/h)", "#7ab839")}'
                    f'{sep}{_mini_pill(tr("rew_next_lvl"), nxt, "#35a7d8")}'
                )
        elif self.fight_view is not None:
            self.fight_view.update_fight(fight, ses, rebuild_lists, now_wall)
            if fight is None:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("no_combat"))}</span>'
                )
            elif self.kind == "combat_elements":
                self.mini_lbl.setText(_render_elements_html(fight.by_element, fight.damage_dealt))
            elif self.kind == "combat_stats":
                self.mini_lbl.setText(
                    f'{_mini_pill(tr("rec_word"), fmt_int(fight.damage_taken), "#c94f59")}{sep}'
                    f'{_mini_pill(tr("stat_heals"), fmt_int(fight.healing), "#7ab839")}{sep}'
                    f'{_mini_pill(tr("stat_armor"), fmt_int(fight.armor), "#3bb89e")}'
                )
            elif self.kind == "combat_spells":
                top = fight.top_spell()
                if top is not None:
                    td = fight.spells[top[0]].dominant_element()
                    self.mini_lbl.setText(
                        f'<b style="color:#e5c86b;">{html.escape(top[0])}</b> '
                        f'x{fight.spells[top[0]].uses} ({_format_damage_html(fmt_compact(top[1]), td)})'
                    )
                else:
                    self.mini_lbl.setText(
                        f'<span style="color:#8fa0a8;">{html.escape(tr("no_dmg_spells"))}</span>'
                    )
            elif self.kind == "combat_rewards":
                fk = ("+" if fight.kamas >= 0 else "") + fmt_int(fight.kamas)
                self.mini_lbl.setText(
                    f'{_mini_pill("XP", f"+{fmt_compact(fight.xp)}", "#7ab839")}{sep}'
                    f'{_mini_pill("K", fk, "#e5b55c")}{sep}'
                    f'{_mini_pill(tr("rew_drop"), str(fight.drops_count), "#9be0b0")}'
                )
            elif self.kind == "combat_autopsy":
                self.mini_lbl.setText(_render_autopsy_html(fight))
            else:
                dur = fight.duration(now_wall if fight.active else None)
                dps = fight.dps(now_wall if fight.active else None)
                dom = fight.dominant_element()
                parts = [
                    f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                    + _format_damage_html(fmt_int(fight.damage_dealt), dom),
                    _mini_pill("DPS", f"{fmt_int(dps)}/s", "#35a7d8"),
                    _mini_pill(tr("rec_word"), fmt_int(fight.damage_taken), "#c94f59"),
                    _mini_pill("⏱", fmt_duration(dur), "#b8c9d1"),
                ]
                top = fight.top_spell()
                if top is not None:
                    top_dom = fight.spells[top[0]].dominant_element()
                    parts.append(
                        f'<span style="color:#8fa0a8;">Top</span> '
                        f'<b style="color:#e5c86b;">{html.escape(top[0])}</b> '
                        f'({_format_damage_html(fmt_compact(top[1]), top_dom, show_light_badge=False)})'
                    )
                self.mini_lbl.setText(sep.join(parts))
        elif self.session_view is not None:
            self.session_view.update_session(ses, rebuild_lists, now_wall)
            k_sign = "+" if ses.kamas >= 0 else ""
            if self.kind == "session_combat":
                self.mini_lbl.setText(
                    f'{_mini_pill(tr("stat_kills"), str(ses.kills), "#e5b55c")}{sep}'
                    f'{_mini_pill(tr("rec_word"), fmt_compact(ses.total_damage_taken), "#c94f59")}{sep}'
                    f'{_mini_pill(tr("stat_heals"), fmt_compact(ses.total_healing), "#7ab839")}'
                )
            elif self.kind == "session_economy":
                self.mini_lbl.setText(
                    f'{_mini_pill("Kamas", f"{k_sign}{fmt_int(ses.kamas)}", "#e5b55c")}{sep}'
                    f'{_mini_pill(tr("stat_ach"), str(len(ses.achievements)), "#e5c86b")}{sep}'
                    f'{_mini_pill(tr("rew_drop"), str(ses.drops_count), "#9be0b0")}'
                )
            elif self.kind == "session_spells":
                top = (
                    max(ses.spells.items(), key=lambda kv: (kv[1].damage, kv[1].uses))
                    if ses.spells
                    else None
                )
                if top is not None:
                    td = top[1].dominant_element()
                    self.mini_lbl.setText(
                        f'<b style="color:#e5c86b;">{html.escape(top[0])}</b> '
                        f'x{top[1].uses} ({_format_damage_html(fmt_compact(top[1].damage), td, show_light_badge=False)})'
                    )
                else:
                    self.mini_lbl.setText(_render_elements_html(ses.by_element, ses.total_damage))
            else:
                parts = [
                    f'<b style="color:#7ab839;">{ses.wins}{tr("win_short")}</b>'
                    f'<span style="color:#8fa0a8;">/</span>'
                    f'<b style="color:#c94f59;">{ses.defeats}{tr("loss_short")}</b>',
                    f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                    + _format_damage_html(
                        fmt_compact(ses.total_damage),
                        ses.dominant_element(),
                        show_light_badge=False,
                    ),
                    _mini_pill(
                        "XP",
                        f"+{fmt_compact(ses.xp)} ({fmt_compact(ses.xp_per_hour(now_wall))}/h)",
                        "#7ab839",
                    ),
                    _mini_pill("Kamas", f"{k_sign}{fmt_int(ses.kamas)}", "#e5b55c"),
                ]
                self.mini_lbl.setText(sep.join(parts))
        elif self.states_view is not None:
            self.states_view.update_states(state, self.main.cfg, fight, force=rebuild_lists)
            active_f = fight if (fight is not None and fight.active) else None
            scope = self._STATES_SCOPES[self.kind]
            st_list = (
                active_f.player_states()
                if (active_f and scope == "player")
                else (
                    active_f.enemy_states()
                    if (active_f and scope == "enemies")
                    else ((active_f.player_states() + active_f.enemy_states()) if active_f else [])
                )
            )
            if st_list:
                chunks: list[str] = []
                for st in st_list[:3]:
                    tag = (
                        f" <b style='color:#ffb9aa;'>{st.remaining_turns}t</b>"
                        if st.duration_mode == "turns" and st.remaining_turns is not None
                        else (" <b style='color:#6ee0c8;'>∞</b>" if st.duration_mode == "infinite" else "")
                    )
                    chunks.append(f"<span style='color:#f2ead9;'>{html.escape(st.name)}</span>{tag}")
                self.mini_lbl.setText(sep.join(chunks))
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("summary_no_states"))}</span>'
                )
        elif self.history_view is not None:
            self.history_view.update_history(state, rebuild_lists, now_wall)
            hist = state.fight_history
            if hist:
                last = hist[-1]
                mark = "✗" if last.player_ko else "✓"
                mark_col = "#c94f59" if last.player_ko else "#7ab839"
                self.mini_lbl.setText(
                    f'<b style="color:#f2ead9;">{len(hist)}</b>{sep}'
                    f'<span style="color:#dfd8c8;">{html.escape(tr("last_word"))} #{last.number} {html.escape(localized_enemy_summary(last))}</span>{sep}'
                    + _format_damage_html(
                        fmt_compact(last.damage_dealt),
                        last.dominant_element(),
                        show_light_badge=False,
                    )
                    + f'{sep}<b style="color:#7ab839;">+{fmt_compact(last.xp)} XP</b> '
                    f'<b style="color:{mark_col};">({mark})</b>'
                )
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("empty_history"))}</span>'
                )
        elif self.turn_card is not None:
            self.turn_card.update_turn(fight)
            if fight is not None:
                t = fight.display_turn
                parts = [
                    f'<b style="color:#f0eadc;">T#{t.number}</b>',
                    _format_damage_html(fmt_int(t.damage_dealt), t.dominant_element()),
                    _mini_pill(tr("rec_word"), fmt_int(t.damage_taken), "#c94f59"),
                ]
                if t.spells:
                    top_sp = max(
                        t.spells.items(), key=lambda kv: (kv[1].damage, kv[1].uses)
                    )
                    parts.append(
                        f'<span style="color:#e5c86b;">{html.escape(spell_display_name(top_sp[0]))}</span>'
                    )
                self.mini_lbl.setText(sep.join(parts))
            else:
                self.mini_lbl.setText('<span style="color:#8fa0a8;">T#—</span>')
        elif self.timer_strip is not None:
            self.timer_strip.update_timers(
                state,
                self.main.stopwatch,
                now_wall,
                records=self.main.cfg.get("records"),
                last_pb_fight_num=self.main._last_pb_fight_num,
            )
            if state.in_fight and fight is not None:
                if fight.placement_phase:
                    c_txt = f'{_inline_icon_html("hourglass", "⏳", 12, "#e5b55c")} <span style="color:#e5b55c;">{html.escape(tr("timer_placement"))} 00:00</span>'
                else:
                    c_txt = f'{_inline_icon_html("sword", "⚔", 12, "#ffb9aa")} <b style="color:#ffb9aa;">{fmt_stopwatch(fight.combat_duration(now_wall))}</b>'
            elif fight is not None:
                c_txt = f'{_inline_icon_html("sword", "✓", 12, "#7ab839")} <span style="color:#7ab839;">{fmt_stopwatch(fight.combat_duration(None))}</span>'
            else:
                c_txt = f'{_inline_icon_html("sword", "⚔", 12, "#8fa0a8")} <span style="color:#8fa0a8;">00:00</span>'
            d_txt = fmt_stopwatch(self.main.stopwatch.elapsed(now_wall), include_hours=True)
            d_full = f'{_inline_icon_html("dungeon", "🏰", 12, "#e5c86b")} <b style="color:#e5c86b;">{d_txt}</b>'
            if self.kind == "timer_combat":
                self.mini_lbl.setText(c_txt)
            elif self.kind == "timer_dungeon":
                self.mini_lbl.setText(d_full)
            else:
                self.mini_lbl.setText(f"{c_txt}{sep}{d_full}")
        elif self.loot_view is not None:
            glb = state.global_session_summary(now_wall)
            self.loot_view.update_loot(fight, ses, glb, rebuild=rebuild_lists)
            if ses.recent_drops:
                q_top, nm_top = ses.recent_drops[0]
                self.mini_lbl.setText(
                    f'{_mini_pill(tr("rew_drop"), str(ses.drops_count), "#9be0b0")}{sep}'
                    f'<b style="color:#f2dc7e;">{q_top}x {html.escape(item_display_name(nm_top))}</b>'
                )
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("empty_loot"))}</span>'
                )
        elif self.global_session_view is not None:
            self.global_session_view.update_global(state, now_wall, rebuild=rebuild_lists)
            glb = state.global_session_summary(now_wall)
            k_sign = "+" if glb.kamas >= 0 else ""
            self.mini_lbl.setText(
                f'<b style="color:#f2ead9;">{html.escape(tr_chars_count(glb.characters_count))}</b>{sep}'
                f'<b style="color:#7ab839;">{glb.wins}{tr("win_short")}</b>/'
                f'<b style="color:#c94f59;">{glb.defeats}{tr("loss_short")}</b>{sep}'
                f'{_mini_pill("Kamas", f"{k_sign}{fmt_compact(glb.kamas)}", "#e5b55c")}{sep}'
                f'{_mini_pill(tr("rew_drop"), str(glb.drops_count), "#9be0b0")}'
            )
        elif self.party_view is not None:
            self.party_view.update_party(
                fight,
                ses,
                now_wall,
                rebuild=rebuild_lists,
                history=state.fight_history,
                local_name=str(state.player_name or ""),
            )
            ranking = fight.party_ranking() if fight is not None else []
            if ranking:
                top_m = ranking[0]
                self.mini_lbl.setText(
                    f'<b style="color:#f2dc7e;">{html.escape(top_m.name)}</b> '
                    f'<span style="color:#8fd0da;">{fmt_compact(top_m.damage_dealt)}</span>'
                    f'{sep}<span style="color:#9eb0b8;">{len(ranking)}</span>'
                )
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("party_none"))}</span>'
                )
        elif self.splits_view is not None:
            recs = self.main.cfg.get("records", {})
            self.splits_view.update_splits(
                state,
                recs,
                self.main.stopwatch,
                now_wall,
                last_pb_fight_num=self.main._last_pb_fight_num,
                rebuild=rebuild_lists,
            )
            if fight is not None and fight.split_key() in recs:
                pb_s = float(recs[fight.split_key()]["best_s"])
                self.mini_lbl.setText(
                    f'<b style="color:#eee6d3;">{html.escape(localized_enemy_summary(fight))}</b>{sep}'
                    f'<b style="color:#f2dc7e;">PB {fmt_stopwatch(pb_s)}</b>'
                )
            else:
                self.mini_lbl.setText(
                    f'<b style="color:#e5c86b;">{html.escape(tr("recs_saved", n=len(recs)))}</b>'
                )
        elif self.alerts_view is not None:
            self.alerts_view.update_alerts(state, self.main.cfg, force=rebuild_lists)
            if state.chat_alerts:
                last_a = state.chat_alerts[0]
                snip = last_a.message[:36] + ("…" if len(last_a.message) > 36 else "")
                self.mini_lbl.setText(
                    f'<b style="color:#e5b55c;">{len(state.chat_alerts)}</b>{sep}'
                    f'<b style="color:#f2ead9;">{html.escape(last_a.sender or last_a.channel)}</b>: '
                    f'<span style="color:#b8c4c9;">{html.escape(snip)}</span>'
                )
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("summary_no_alerts"))}</span>'
                )
        elif self.narrator_view is not None:
            voice_on = bool(self.main.cfg.get("narrator_voice_enabled", True))
            beat = self.main.narrator.last_beat
            self.narrator_view.sync_state(beat, voice_on, now_wall)
            if beat is not None:
                self.mini_lbl.setText(
                    f'<b style="color:{beat.accent};">{html.escape(beat.subtitle)}</b>'
                )
            else:
                self.mini_lbl.setText(
                    f'<span style="color:#8b929d;">{html.escape(tr("narrator_idle"))}</span>'
                )

        if self._transparent_mode and rebuild_lists:
            self._apply_transparent_children()
        self._sync_collapsed_height()


class CustomMetricsWindow(WakfuWindow):
    """User-built Wakfu window displaying any subset of live metrics and/or art."""

    def __init__(self, panel_cfg: dict[str, Any], main: OverlayWindow) -> None:
        self.panel_cfg = panel_cfg
        self.main = main
        self._has_custom_title = bool(str(panel_cfg.get("title") or "").strip())
        super().__init__(
            title=panel_cfg.get("title") or tr("custom_panel"),
            min_size=(240, 120),
            opacity=float(main.cfg.get("opacity", 0.92)),
            on_geometry_changed=lambda g: main._update_panel_cfg(panel_cfg["id"], **g),
            on_user_close=lambda: main._remove_panel(panel_cfg["id"]),
            snap_provider=lambda: main._sibling_rects_for(self),
        )

        edit_btn = QPushButton("✎")
        edit_btn.setFixedSize(18, 18)
        edit_btn.setToolTip(tr("custom_dlg_title"))
        edit_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(edit_btn, "edit", "✎", 10)
        edit_btn.clicked.connect(self._edit_panel)
        self.add_header_button(edit_btn)

        self.banner: CharacterBanner | None = None
        self.mini_banner: CharacterBanner | None = None
        self.turn_card: TurnCardWidget | None = None
        self.timer_strip: TimerStripWidget | None = None
        self.states_view: StatesView | None = None
        self.spell_rows_layout: QVBoxLayout | None = None
        self.vals: dict[str, QLabel] = {}

        self._build_metrics_body()
        self.apply_saved_geometry(panel_cfg, (310, 260))

    def refresh_language(self) -> None:
        if not self._has_custom_title:
            self.header_title_lbl.setText(tr("custom_panel"))

    def _build_metrics_body(self) -> None:
        _clear_layout(self.content_layout)
        self.banner = None
        self.turn_card = None
        self.timer_strip = None
        self.states_view = None
        self.spell_rows_layout = None
        self.vals.clear()

        if self.mini_banner is not None:
            self.mini_layout.removeWidget(self.mini_banner)
            self.mini_banner.setParent(None)
            self.mini_banner.deleteLater()
            self.mini_banner = None

        metrics = list(self.panel_cfg.get("metrics", []))
        if "art" in metrics:
            self.banner = CharacterBanner(
                self.main.cfg,
                self.main.cfg_path,
                self.main.base_dir,
                on_art_changed=self.main._on_external_refresh,
            )
            self.content_layout.addWidget(self.banner)
            self.mini_banner = CharacterBanner(
                self.main.cfg,
                self.main.cfg_path,
                self.main.base_dir,
                compact=True,
            )
            self.set_mini_banner(self.mini_banner)

        if "turn_stats" in metrics:
            self.turn_card = TurnCardWidget(compact_standalone=True)
            self.content_layout.addWidget(self.turn_card)

        if "timers" in metrics:
            self.timer_strip = TimerStripWidget(
                self.main.stopwatch,
                self.main._toggle_dungeon_timer,
                self.main._reset_dungeon_timer,
                self.main._set_dungeon_auto,
            )
            self.content_layout.addWidget(self.timer_strip)

        if "states" in metrics:
            self.states_view = StatesView(
                scope="all",
                on_edit_rule=self.main._edit_state_rule,
                on_toggle_sound=self.main._toggle_state_expire_sound,
            )
            self.states_view.setMinimumHeight(110)
            self.content_layout.addWidget(self.states_view, 1)

        pair_specs: list[tuple[str, str, str]] = []
        if "combat_dmg" in metrics:
            pair_specs += [("dmg", "kpi_dmg_total", "#f2ead9"), ("dps", "kpi_dps", "#35a7d8")]
        if "combat_def" in metrics:
            pair_specs += [
                ("taken", "stat_dmg_taken", "#c94f59"),
                ("heal", "stat_heals", "#7ab839"),
                ("armor", "stat_armor", "#3bb89e"),
            ]
        if "combat_crit" in metrics:
            pair_specs += [
                ("crit", "stat_crits", "#d8b35a"),
                ("parry", "stat_block", "#7ab839"),
                ("best", "kpi_best_hit", "#e5c86b"),
            ]
        if "combat_kills_turns" in metrics:
            pair_specs += [
                ("kills", "stat_kills", "#e5b55c"),
                ("dur_turns", "stat_turns_time", "#b8c9d1"),
            ]
        if "xp" in metrics:
            pair_specs += [
                ("xp_f", "rew_xp_fight", "#7ab839"),
                ("xp_s", "rew_xp_ses", "#7ab839"),
            ]
        if "next_lvl" in metrics:
            pair_specs += [("next_lvl", "stat_next_lvl", "#35a7d8")]
        if "kamas" in metrics:
            pair_specs += [
                ("k_f", "rew_kamas_fight", "#e5b55c"),
                ("k_s", "rew_kamas_ses", "#e5b55c"),
            ]
        if "economy" in metrics:
            pair_specs += [
                ("kph", "stat_kph", "#e5b55c"),
                ("recycle", "stat_recycle", "#8bc7d1"),
                ("ach_tr", "stat_ach", "#e5c86b"),
            ]
        if "rewards_drops" in metrics:
            pair_specs += [
                ("chals", "rew_chal", "#b8c9d1"),
                ("drops", "rew_drop", "#9be0b0"),
            ]

        if pair_specs:
            box = QFrame()
            box.setStyleSheet(_PANEL_QSS)
            grid = QGridLayout(box)
            grid.setContentsMargins(8, 6, 8, 6)
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(3)
            for idx, (k, label, col) in enumerate(pair_specs):
                px = 11 if k in {"dmg", "dps", "xp_f", "xp_s", "best"} else 10
                lbl = _make_stat_pair(grid, idx // 2, idx % 2, label, col, font_px=px)
                if k in {"dmg", "best"}:
                    lbl.setTextFormat(Qt.RichText)
                self.vals[k] = lbl
            self.content_layout.addWidget(box)

        if "combat_elements" in metrics:
            ep = QFrame()
            ep.setStyleSheet(_PANEL_QSS)
            el = QVBoxLayout(ep)
            el.setContentsMargins(8, 5, 8, 5)
            lbl = QLabel()
            lbl.setWordWrap(True)
            lbl.setTextFormat(Qt.RichText)
            lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            el.addWidget(lbl)
            self.vals["elements"] = lbl
            self.content_layout.addWidget(ep)

        if "autopsy" in metrics:
            ap = QFrame()
            ap.setStyleSheet(_PANEL_QSS)
            al = QVBoxLayout(ap)
            al.setContentsMargins(8, 5, 8, 5)
            albl = QLabel()
            albl.setWordWrap(True)
            albl.setTextFormat(Qt.RichText)
            albl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            al.addWidget(albl)
            self.vals["autopsy"] = albl
            self.content_layout.addWidget(ap)

        if "combat_spells" in metrics:
            s_box, self.spell_rows_layout = _create_spell_table_widget(84)
            self.content_layout.addWidget(s_box, 1)
        elif self.states_view is None:
            self.content_layout.addStretch()

    def _edit_panel(self) -> None:
        dlg = CustomPanelDialog(
            self,
            title=self.panel_cfg.get("title", tr("custom_panel")),
            selected=list(self.panel_cfg.get("metrics", [])),
        )
        if dlg.exec_() == QDialog.Accepted:
            new_title = dlg.panel_title()
            new_metrics = dlg.selected_metrics()
            self._has_custom_title = True
            self.panel_cfg["title"] = new_title
            self.panel_cfg["metrics"] = new_metrics
            self.header_title_lbl.setText(new_title)
            self.main._update_panel_cfg(
                self.panel_cfg["id"], title=new_title, metrics=new_metrics
            )
            self._build_metrics_body()
            self.refresh(True, time.monotonic())

    def refresh(self, rebuild_lists: bool, now_wall: float) -> None:
        state = self.main.state
        ses = state.session
        fight = state.active_or_last_fight

        if self.banner is not None:
            self.banner.update_state(state, now_wall)
        if self.mini_banner is not None:
            self.mini_banner.update_state(state, now_wall)
        if self.turn_card is not None:
            self.turn_card.update_turn(fight)
        if self.timer_strip is not None:
            self.timer_strip.update_timers(state, self.main.stopwatch, now_wall)
        if self.states_view is not None:
            self.states_view.update_states(state, self.main.cfg, fight, force=rebuild_lists)

        if "dmg" in self.vals:
            if fight:
                self.vals["dmg"].setText(
                    _format_damage_html(
                        fmt_int(fight.damage_dealt),
                        fight.dominant_element(),
                    )
                )
            else:
                self.vals["dmg"].setText("0")
            dps = fight.dps(now_wall if fight.active else None) if fight else 0.0
            self.vals["dps"].setText(f"{fmt_int(dps)}/s")
        if "taken" in self.vals:
            self.vals["taken"].setText(fmt_int(fight.damage_taken) if fight else "0")
            self.vals["heal"].setText(fmt_int(fight.healing) if fight else "0")
            self.vals["armor"].setText(fmt_int(fight.armor) if fight else "0")
        if "crit" in self.vals:
            if fight:
                pct = int(round((fight.crits * 100) / fight.casts)) if fight.casts else 0
                self.vals["crit"].setText(f"{fight.crits}/{fight.casts} ({pct}%)")
                self.vals["parry"].setText(f"{fight.player_parries}/{fight.enemy_parries}")
                if fight.best_hit[0] > 0:
                    self.vals["best"].setText(
                        _format_damage_html(
                            fmt_int(fight.best_hit[0]), fight.best_hit_element
                        )
                        + f' <span style="color:#b8c4c9;">{html.escape(fight.best_hit[1])}</span>'
                    )
                else:
                    self.vals["best"].setText("—")
            else:
                self.vals["crit"].setText("—")
                self.vals["parry"].setText("—")
                self.vals["best"].setText("—")
        if "kills" in self.vals:
            if fight:
                dur = fight.duration(now_wall if fight.active else None)
                self.vals["kills"].setText(f"{fight.kills} (ses {ses.kills})")
                self.vals["dur_turns"].setText(f"{fmt_duration(dur)} · {fight.turns}t")
            else:
                self.vals["kills"].setText(f"0 (ses {ses.kills})")
                self.vals["dur_turns"].setText("0s · 0t")
        if "xp_f" in self.vals:
            self.vals["xp_f"].setText(f"+{fmt_compact(fight.xp if fight else 0)}")
            self.vals["xp_s"].setText(
                f"+{fmt_compact(ses.xp)} ({fmt_compact(ses.xp_per_hour(now_wall))}/h)"
            )
        if "next_lvl" in self.vals:
            self.vals["next_lvl"].setText(
                fmt_compact(ses.xp_to_next_level)
                if ses.xp_to_next_level is not None
                else "—"
            )
        if "k_f" in self.vals:
            fk = fight.kamas if fight else 0
            self.vals["k_f"].setText(("+" if fk >= 0 else "") + fmt_int(fk))
            self.vals["k_s"].setText(("+" if ses.kamas >= 0 else "") + fmt_int(ses.kamas))
        if "kph" in self.vals:
            kph = ses.kamas_per_hour(now_wall)
            ks = "+" if kph >= 0 else ""
            self.vals["kph"].setText(f"{ks}{fmt_compact(kph)}/h")
            self.vals["recycle"].setText(
                f"{ses.recycled_items} {tr('obj_short')} → {ses.recycled_resources} {tr('res_short')}"
                if (ses.recycled_items or ses.recycled_resources)
                else "0"
            )
            self.vals["ach_tr"].setText(f"{len(ses.achievements)} · {len(ses.trades)}")
        if "chals" in self.vals:
            fcw = fight.challenges_won if fight else 0
            fct = fight.challenges_total if fight else 0
            fdr = fight.drops_count if fight else 0
            self.vals["chals"].setText(f"{fcw}/{fct} · {ses.challenges_won}/{ses.challenges_total}")
            self.vals["drops"].setText(f"{fdr} · {ses.drops_count} {tr('obj_short')}")
        if "elements" in self.vals:
            self.vals["elements"].setText(
                _render_elements_html(
                    fight.by_element if fight else {},
                    fight.damage_dealt if fight else 0,
                )
            )
        if "autopsy" in self.vals:
            self.vals["autopsy"].setText(_render_autopsy_html(fight))
        if self.spell_rows_layout is not None and rebuild_lists:
            _populate_spell_table(
                self.spell_rows_layout,
                fight.spells if fight else {},
                fight.damage_dealt if fight else 0,
                breed_id=fight.local_player_breed_id() if fight else None,
            )

        metrics = list(self.panel_cfg.get("metrics", []))
        mini_parts: list[str] = []
        for key in metrics:
            if len(mini_parts) >= 4:
                break
            if key == "turn_stats":
                if fight:
                    t = fight.display_turn
                    mini_parts.append(
                        f'<b style="color:#f0eadc;">T#{t.number}</b> '
                        + _format_damage_html(fmt_compact(t.damage_dealt), t.dominant_element())
                    )
                else:
                    mini_parts.append('<span style="color:#8fa0a8;">T#—</span>')
            elif key == "timers":
                if state.in_fight and fight and fight.placement_phase:
                    c_txt = f"⏳ {tr('timer_placement')}"
                elif state.in_fight and fight:
                    c_txt = f"⚔ {fmt_stopwatch(fight.combat_duration(now_wall))}"
                else:
                    c_txt = f"⚔ {fmt_stopwatch(fight.combat_duration(None) if fight else 0.0)}"
                d_txt = fmt_stopwatch(self.main.stopwatch.elapsed(now_wall), include_hours=True)
                mini_parts.append(
                    f'<span style="color:#d6dfe3;">{c_txt}</span> · '
                    f'<b style="color:#e5c86b;">🏰 {d_txt}</b>'
                )
            elif key == "combat_dmg":
                dps_val = fight.dps(now_wall if fight.active else None) if fight else 0.0
                dom = fight.dominant_element() if fight else ""
                mini_parts.append(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                    + _format_damage_html(
                        fmt_int(fight.damage_dealt) if fight else "0",
                        dom,
                    )
                    + f' <span style="color:#35a7d8;">({fmt_int(dps_val)}/s)</span>'
                )
            elif key == "combat_def":
                mini_parts.append(
                    _mini_pill(tr("rec_word"), fmt_int(fight.damage_taken if fight else 0), "#c94f59")
                    + '<span style="color:#586770;"> · </span>'
                    + _mini_pill(tr("stat_heals"), fmt_int(fight.healing if fight else 0), "#7ab839")
                )
            elif key == "combat_crit":
                cpct = int(round((fight.crits * 100) / fight.casts)) if (fight and fight.casts) else 0
                mini_parts.append(_mini_pill(tr("col_crit"), f"{cpct}%", "#d8b35a"))
            elif key == "combat_kills_turns":
                mini_parts.append(
                    _mini_pill(
                        tr("stat_kills"),
                        f"{fight.kills if fight else 0} · {fight.turns if fight else 0}t",
                        "#e5b55c",
                    )
                )
            elif key == "combat_elements":
                if fight and fight.by_element:
                    top_el, top_edmg = max(fight.by_element.items(), key=lambda kv: kv[1])
                    if top_edmg > 0:
                        mini_parts.append(
                            f'{_element_badge_html(top_el, compact=True)} '
                            f'<b style="color:{_element_color(top_el)};">{fmt_compact(top_edmg)}</b>'
                        )
            elif key == "combat_spells":
                if fight and fight.spells:
                    sname, sp = max(
                        fight.spells.items(),
                        key=lambda kv: (kv[1].damage, kv[1].uses),
                    )
                    sp_dom = sp.dominant_element()
                    mini_parts.append(
                        f'<b style="color:#e5c86b;">{html.escape(sname)}</b> '
                        f'<span style="color:#b5c2c9;">x{sp.uses}</span> '
                        f'({_format_damage_html(fmt_compact(sp.damage), sp_dom, show_light_badge=False)})'
                    )
            elif key == "xp":
                mini_parts.append(
                    _mini_pill(
                        "XP",
                        f"+{fmt_compact(fight.xp if fight else 0)} / +{fmt_compact(ses.xp)}",
                        "#7ab839",
                    )
                )
            elif key == "next_lvl":
                nxt = (
                    fmt_compact(ses.xp_to_next_level)
                    if ses.xp_to_next_level is not None
                    else "—"
                )
                mini_parts.append(_mini_pill(tr("rew_next_lvl"), nxt, "#35a7d8"))
            elif key == "kamas":
                fk = fight.kamas if fight else 0
                fs = "+" if fk >= 0 else ""
                ss = "+" if ses.kamas >= 0 else ""
                mini_parts.append(
                    _mini_pill("Kamas", f"{fs}{fmt_int(fk)} / {ss}{fmt_int(ses.kamas)}", "#e5b55c")
                )
            elif key == "rewards_drops":
                fcw = fight.challenges_won if fight else 0
                fct = fight.challenges_total if fight else 0
                fdr = fight.drops_count if fight else 0
                mini_parts.append(
                    _mini_pill(tr("rew_chal"), f"{fcw}/{fct} · {fdr}", "#9be0b0")
                )
            elif key == "autopsy":
                mini_parts.append(
                    _mini_pill(tr("rec_word"), fmt_int(fight.damage_taken if fight else 0), "#c94f59")
                )
            elif key == "economy":
                kph = ses.kamas_per_hour(now_wall)
                ks = "+" if kph >= 0 else ""
                mini_parts.append(
                    _mini_pill("K/h", f"{ks}{fmt_compact(kph)}", "#e5b55c")
                )
            elif key == "states":
                cnt = len(fight.active_states) if (fight and fight.active) else 0
                mini_parts.append(_mini_pill(tr("metric_states"), str(cnt), "#7ad4e4"))

        if mini_parts:
            self.mini_lbl.setVisible(True)
            self.mini_lbl.setText('<span style="color:#586770;"> · </span>'.join(mini_parts))
        elif self.mini_banner is not None:
            self.mini_lbl.setVisible(False)
        else:
            self.mini_lbl.setVisible(True)
            self.mini_lbl.setText(html.escape(self.header_title_lbl.text()))
        if self._transparent_mode and rebuild_lists:
            self._apply_transparent_children()
        self._sync_collapsed_height()


class WakfuNoteWindow(WakfuWindow):
    """Wakfu-styled resizable free note / checklist panel persisted in config.json."""

    def __init__(self, panel_cfg: dict[str, Any], main: OverlayWindow) -> None:
        self.panel_cfg = panel_cfg
        self.main = main
        self._has_custom_title = bool(str(panel_cfg.get("title") or "").strip())
        super().__init__(
            title=panel_cfg.get("title") or tr("note_default_title"),
            min_size=(220, 130),
            opacity=float(main.cfg.get("opacity", 0.92)),
            on_geometry_changed=lambda g: main._update_panel_cfg(panel_cfg["id"], **g),
            on_user_close=lambda: main._remove_panel(panel_cfg["id"]),
            snap_provider=lambda: main._sibling_rects_for(self),
        )

        rename_btn = QPushButton("✎")
        rename_btn.setFixedSize(18, 18)
        rename_btn.setToolTip(tr("note_default_title"))
        rename_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(rename_btn, "edit", "✎", 10)
        rename_btn.clicked.connect(self._rename)
        self.add_header_button(rename_btn)

        self.editor = _bind_i18n(
            QPlainTextEdit(str(panel_cfg.get("text", ""))),
            key="notes_placeholder",
        )
        self.editor.setPlaceholderText(tr("notes_placeholder"))
        self.editor.setStyleSheet(
            "QPlainTextEdit { background: rgba(16, 20, 24, 220); color: #eae4d5; "
            "border: 1px solid #28333a; border-radius: 5px; padding: 6px; "
            "font-family: 'Segoe UI'; font-size: 11px; }"
            + _SCROLLBAR_QSS
        )
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self._flush_text)
        self.editor.textChanged.connect(self._on_text_changed)
        self.content_layout.addWidget(self.editor, 1)

        self.apply_saved_geometry(panel_cfg, (270, 210))
        self._update_mini_note()

    def _on_text_changed(self) -> None:
        self._update_mini_note()
        self._save_timer.start()

    def _update_mini_note(self) -> None:
        lines = [ln.strip() for ln in self.editor.toPlainText().splitlines() if ln.strip()]
        if not lines:
            self.mini_lbl.setText(f'<span style="color:#76868f;">{html.escape(tr("note_empty"))}</span>')
        else:
            first = lines[0]
            if len(first) > 58:
                first = first[:57] + "…"
            extra = len(lines) - 1
            extra_html = (
                f' <span style="color:#8fa0a8;">(+{extra} {html.escape(tr("note_line_sg" if extra == 1 else "note_line_pl"))})</span>'
                if extra > 0
                else ""
            )
            self.mini_lbl.setText(f'<span style="color:#eae4d5;">{html.escape(first)}</span>{extra_html}')
        self._sync_collapsed_height()

    def _rename(self) -> None:
        new_title, ok = QInputDialog.getText(
            self, tr("note_rename_title"), tr("custom_dlg_label"), text=self.header_title_lbl.text()
        )
        if ok and new_title.strip():
            clean = new_title.strip()
            self.header_title_lbl.setText(clean)
            self.main._update_panel_cfg(self.panel_cfg["id"], title=clean)

    def _flush_text(self) -> None:
        self._update_mini_note()
        self.main._update_panel_cfg(
            self.panel_cfg["id"], text=self.editor.toPlainText()
        )

    def closeEvent(self, event) -> None:
        self._save_timer.stop()
        self._flush_text()
        super().closeEvent(event)


class NoticeDialog(WakfuDialog):
    """Compact Wakfu-styled notice dialog replacing native QMessageBox popups."""

    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        message: str,
        icon_name: str = "collect",
        warning: bool = False,
    ) -> None:
        super().__init__(parent, title=title, icon_name=icon_name, on_top=True)
        self.setMinimumWidth(340)
        self.setMaximumWidth(480)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        msg = QLabel(message)
        msg.setWordWrap(True)
        msg.setTextFormat(Qt.PlainText)
        msg.setStyleSheet(
            "color: #f0c9a0; font-size: 11px; font-weight: bold;"
            if warning
            else "color: #e8dfc8; font-size: 11px;"
        )
        self.body_layout.addWidget(msg)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton(tr("dialog_ok"))
        ok_btn.setObjectName("saveBtn")
        ok_btn.setFixedHeight(28)
        ok_btn.setMinimumWidth(96)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        self.body_layout.addLayout(btn_row)


def _notify(
    parent: QWidget | None,
    title: str,
    message: str,
    icon_name: str = "collect",
    warning: bool = False,
) -> None:
    """Show a Wakfu-styled notice dialog (replacement for QMessageBox popups)."""
    NoticeDialog(parent, title, message, icon_name=icon_name, warning=warning).exec_()


class RunSplitDialog(WakfuDialog):
    """Prompt for an optional custom name when saving a dungeon run split."""

    def __init__(self, parent: QWidget | None, default_name: str) -> None:
        super().__init__(parent, title=tr("run_save_title"), icon_name="dungeon", on_top=True)
        self.setMinimumWidth(340)
        self.setMaximumWidth(460)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        lbl = QLabel(tr("run_name_label"))
        lbl.setStyleSheet(
            "color: #cfd6dd; font-size: 10px; background: transparent; border: none;"
        )
        self.body_layout.addWidget(lbl)

        self.name_edit = QLineEdit(default_name)
        self.name_edit.setPlaceholderText(tr("run_name_ph"))
        self.name_edit.setStyleSheet(
            "QLineEdit { background: #14181f; color: #f2ead9; border: 1px solid #3e4752; "
            "border-radius: 4px; padding: 4px 8px; font-size: 11px; }"
            "QLineEdit:focus { border-color: #e8d189; }"
        )
        self.name_edit.returnPressed.connect(self.accept)
        self.body_layout.addWidget(self.name_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("dialog_cancel"))
        cancel_btn.setFixedHeight(28)
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton(tr("dialog_ok"))
        ok_btn.setObjectName("saveBtn")
        ok_btn.setFixedHeight(28)
        ok_btn.setMinimumWidth(96)
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)
        self.body_layout.addLayout(btn_row)

    def run_name(self) -> str:
        return self.name_edit.text().strip()


class ClearHistoryDialog(WakfuDialog):
    """Wakfu-styled dialog to clear persisted combat history by date range or all."""

    def __init__(self, parent: QWidget | None, state: WakfuState) -> None:
        super().__init__(parent, title=tr("hist_clear_title"), icon_name="clock", on_top=True)
        self._state = state
        self._dates_touched = False
        self.setMinimumWidth(375)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        layout = self.body_layout

        hint = QLabel(tr("hist_clear_desc"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #9ac6ce; font-size: 11px;")
        layout.addWidget(hint)

        mode_box = QFrame()
        mode_box.setStyleSheet(_PANEL_QSS)
        mb_l = QVBoxLayout(mode_box)
        mb_l.setContentsMargins(10, 9, 10, 9)
        mb_l.setSpacing(7)

        self.range_radio = QRadioButton(tr("hist_clear_mode_range"))
        self.range_radio.setChecked(True)
        self.range_radio.setStyleSheet("color: #f2ead9; font-weight: bold;")
        mb_l.addWidget(self.range_radio)

        self.range_row_w = QWidget()
        self.range_row_w.setStyleSheet("background: transparent; border: none;")
        r_row = QHBoxLayout(self.range_row_w)
        r_row.setContentsMargins(18, 0, 0, 2)
        r_row.setSpacing(8)

        date_qss = (
            "QDateEdit { background: #141d23; color: #f2ead9; border: 1px solid #356c77; "
            "border-radius: 4px; padding: 3px 6px; font-size: 10px; font-weight: bold; }"
            "QDateEdit:focus { border-color: #f2dc7e; }"
        )
        r_row.addWidget(QLabel(tr("hist_clear_from")))
        self.from_edit = QDateEdit()
        self.from_edit.setCalendarPopup(True)
        self.from_edit.setDisplayFormat("yyyy-MM-dd")
        self.from_edit.setStyleSheet(date_qss)
        r_row.addWidget(self.from_edit, 1)

        r_row.addWidget(QLabel(tr("hist_clear_to")))
        self.to_edit = QDateEdit()
        self.to_edit.setCalendarPopup(True)
        self.to_edit.setDisplayFormat("yyyy-MM-dd")
        self.to_edit.setStyleSheet(date_qss)
        r_row.addWidget(self.to_edit, 1)
        mb_l.addWidget(self.range_row_w)

        self.all_radio = QRadioButton(tr("hist_clear_mode_all"))
        self.all_radio.setStyleSheet("color: #f2ead9; font-weight: bold;")
        mb_l.addWidget(self.all_radio)

        char_cnt = len(
            [p for p in state.characters.values() if p.fight_history]
        ) or (1 if state.fight_history else 0)
        self.all_chars_chk = QCheckBox(
            tr("hist_clear_all_chars", n=max(1, char_cnt))
        )
        self.all_chars_chk.setChecked(state.total_history_count("all") > len(state.fight_history))
        self.all_chars_chk.setVisible(
            len(state.characters) > 1 or state.total_history_count("all") > len(state.fight_history)
        )
        mb_l.addWidget(self.all_chars_chk)
        layout.addWidget(mode_box)

        self.preview_lbl = QLabel("")
        self.preview_lbl.setStyleSheet("color: #ebd084; font-size: 10px; font-weight: bold;")
        layout.addWidget(self.preview_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("dialog_cancel"))
        cancel_btn.setFixedHeight(28)
        cancel_btn.clicked.connect(self.reject)
        self.delete_btn = QPushButton(tr("hist_clear_confirm"))
        self.delete_btn.setFixedHeight(28)
        self.delete_btn.setStyleSheet(_WAKFU_BTN_HERO_DANGER)
        self.delete_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(self.delete_btn)
        layout.addLayout(btn_row)

        self._sync_default_dates()
        self.from_edit.dateChanged.connect(self._on_date_edited)
        self.to_edit.dateChanged.connect(self._on_date_edited)
        self.range_radio.toggled.connect(self._update_preview)
        self.all_radio.toggled.connect(self._update_preview)
        self.all_chars_chk.toggled.connect(self._on_scope_toggled)
        self._update_preview()

    def _scope(self) -> str:
        return "all" if (self.all_chars_chk.isVisible() and self.all_chars_chk.isChecked()) else "character"

    def _sync_default_dates(self) -> None:
        min_d, max_d = self._state.history_date_bounds(scope=self._scope())
        today = QDate.currentDate()
        qd_min = QDate.fromString(min_d, "yyyy-MM-dd") if min_d else today
        qd_max = QDate.fromString(max_d, "yyyy-MM-dd") if max_d else today
        for w, val in ((self.from_edit, qd_min), (self.to_edit, qd_max)):
            w.blockSignals(True)
            w.setDate(val if val.isValid() else today)
            w.blockSignals(False)

    def _on_scope_toggled(self) -> None:
        if not self._dates_touched:
            self._sync_default_dates()
        self._update_preview()

    def _on_date_edited(self) -> None:
        self._dates_touched = True
        self._update_preview()

    def selection(self) -> tuple[str | None, str | None, str]:
        """Return (start_YYYY_MM_DD_or_None, end_YYYY_MM_DD_or_None, scope)."""
        scope = self._scope()
        if self.all_radio.isChecked():
            return (None, None, scope)
        return (
            self.from_edit.date().toString("yyyy-MM-dd"),
            self.to_edit.date().toString("yyyy-MM-dd"),
            scope,
        )

    def _update_preview(self) -> None:
        is_range = self.range_radio.isChecked()
        self.range_row_w.setEnabled(is_range)
        s_d, e_d, scope = self.selection()
        cnt = self._state.count_history_matches(s_d, e_d, scope=scope)
        if cnt > 0:
            self.preview_lbl.setText(tr("hist_clear_preview", n=cnt))
            self.preview_lbl.setStyleSheet("color: #ebd084; font-size: 10px; font-weight: bold;")
        else:
            self.preview_lbl.setText(tr("hist_clear_none"))
            self.preview_lbl.setStyleSheet("color: #8ea0a8; font-size: 10px;")
        self.delete_btn.setEnabled(cnt > 0)


class LegalNoticeDialog(WakfuDialog):
    """Wakfu-themed Legal Notice, KrosmoLens Terms of Use, and official Ankama/Wakfu CGU links."""

    def __init__(self, parent: QWidget | None, base_dir: Path) -> None:
        super().__init__(parent, title=tr("legal_dlg_title"), icon_name="book", on_top=True)
        self.base_dir = Path(base_dir)
        self.setMinimumWidth(530)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        root = self.body_layout

        hdr = _WakfuCopperBar(self, height=34)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(10, 4, 10, 4)
        hl.setSpacing(7)
        ico_pm = load_game_qpixmap("book", 16, "#f5e3a4")
        if ico_pm is not None and not ico_pm.isNull():
            il = QLabel()
            il.setPixmap(ico_pm)
            il.setFixedSize(16, 16)
            il.setStyleSheet("background: transparent; border: none;")
            hl.addWidget(il)
        sub_lbl = QLabel(tr("legal_dlg_subtitle"))
        sub_lbl.setWordWrap(True)
        sub_lbl.setStyleSheet(
            "color: #fbf3de; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        hl.addWidget(sub_lbl, 1)
        root.addWidget(hdr)

        def _sec_card(title_key: str, body_key: str, accent: str) -> QFrame:
            box = QFrame()
            box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
            box.setStyleSheet(
                f"QFrame {{ background: rgba(29, 33, 40, 235); border: 1px solid #373d47; "
                f"border-left: 3px solid {accent}; border-radius: 5px; }}"
            )
            bl = QVBoxLayout(box)
            bl.setContentsMargins(10, 7, 10, 7)
            bl.setSpacing(3)
            tl = QLabel(tr(title_key))
            tl.setStyleSheet(
                f"color: {accent}; font-size: 11px; font-weight: bold; background: transparent; border: none;"
            )
            bd = QLabel(tr(body_key))
            bd.setWordWrap(True)
            bd.setStyleSheet(
                "color: #d6d9df; font-size: 10px; background: transparent; border: none;"
            )
            bl.addWidget(tl)
            bl.addWidget(bd)
            return box

        root.addWidget(_sec_card("legal_sec_passive", "legal_sec_passive_body", "#52b89d"))
        root.addWidget(_sec_card("legal_sec_terms", "legal_sec_terms_body", "#e8d189"))
        root.addWidget(_sec_card("legal_sec_ip", "legal_sec_ip_body", "#c79a63"))

        urls = get_official_legal_urls()
        links_box = QFrame()
        links_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        links_box.setStyleSheet(_PANEL_QSS)
        ll = QVBoxLayout(links_box)
        ll.setContentsMargins(10, 7, 10, 8)
        ll.setSpacing(6)
        l_hdr = QLabel(tr("legal_sec_official"))
        l_hdr.setStyleSheet(
            "color: #f0e6cc; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        ll.addWidget(l_hdr)

        btn_grid = QGridLayout()
        btn_grid.setSpacing(6)
        link_specs = (
            ("legal_btn_wakfu_cgu", urls["wakfu_cgu"], "book"),
            ("legal_btn_ankama_cgu", urls["ankama_cgu"], "compass"),
            ("legal_btn_ankama_legal", urls["wakfu_legal"], "flag"),
            ("legal_btn_privacy", urls["ankama_privacy"], "lock"),
        )
        for idx, (lbl_k, url_str, ico_nm) in enumerate(link_specs):
            b = QPushButton(tr(lbl_k))
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(url_str)
            b.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
            pm = load_game_qpixmap(ico_nm, 12, "#f5e3a4")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
            b.clicked.connect(lambda _c=False, u=url_str: open_external_url(u))
            btn_grid.addWidget(b, idx // 2, idx % 2)
        ll.addLayout(btn_grid)
        td_row = QHBoxLayout()
        td_row.setSpacing(6)
        for lbl_k, u_str, ico_nm in (
            ("legal_btn_ankama_takedown", urls["ankama_takedown"], "bell"),
            ("legal_btn_ankama_email", urls["ankama_takedown_email"], "chat"),
        ):
            tb = QPushButton(tr(lbl_k))
            tb.setCursor(Qt.PointingHandCursor)
            tb.setToolTip(u_str)
            tb.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
            tpm = load_game_qpixmap(ico_nm, 12, "#f5e3a4")
            if tpm is not None and not tpm.isNull():
                tb.setIcon(QIcon(tpm))
                tb.setIconSize(tpm.size())
            tb.clicked.connect(lambda _c=False, u=u_str: open_external_url(u))
            td_row.addWidget(tb, 1)
        ll.addLayout(td_row)
        root.addWidget(links_box)
        root.addStretch(1)

        footer = QHBoxLayout()
        legal_md = self.base_dir / "LEGAL.md"
        if legal_md.is_file():
            open_doc_btn = QPushButton(tr("legal_open_file"))
            open_doc_btn.setFixedHeight(28)
            open_doc_btn.setCursor(Qt.PointingHandCursor)
            open_doc_btn.setStyleSheet(_WAKFU_BTN_HERO_TEAL)
            open_doc_btn.clicked.connect(lambda: open_external_url(str(legal_md)))
            footer.addWidget(open_doc_btn)
        footer.addStretch()
        close_btn = QPushButton(tr("btn_close"))
        close_btn.setFixedHeight(28)
        close_btn.setMinimumWidth(90)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "QPushButton { background: #262a32; color: #f2ead8; border: 1px solid #595244; "
            "border-radius: 4px; font-size: 10px; font-weight: bold; padding: 3px 14px; }"
            "QPushButton:hover { background: #463f31; border-color: #e8d189; color: #ffffff; }"
        )
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        root.addLayout(footer)


class LanguagePickerDialog(WakfuDialog):
    """First-run Wakfu-themed language selector shown before the interactive tutorial."""

    def __init__(self, parent: QWidget | None, current_lang: str = "en") -> None:
        super().__init__(
            parent,
            title="Welcome to KrosmoLens · Choose Language",
            icon_name="compass",
            on_top=True,
        )
        _c = (current_lang or "en").strip().lower()
        self.selected_lang: str = _c if _c in LANGS else "en"
        self.setMinimumWidth(410)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        lay = self.body_layout
        sub = QLabel(
            "Select your preferred language before starting the quick interactive tour:"
        )
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #9ac6ce; font-size: 11px;")
        lay.addWidget(sub)

        grid = QGridLayout()
        grid.setSpacing(7)
        for idx, code in enumerate(LANGS):
            btn = QPushButton(LANG_LABELS.get(code, code.upper()))
            btn.setMinimumHeight(40)
            btn.setCursor(Qt.PointingHandCursor)
            flag_pm = load_lang_flag_qpixmap(code, 22)
            if flag_pm is not None and not flag_pm.isNull():
                btn.setIcon(QIcon(flag_pm))
                btn.setIconSize(flag_pm.size())
            is_sel = code == self.selected_lang
            btn.setStyleSheet(
                _WAKFU_BTN_HERO_TEAL
                if is_sel
                else "QPushButton { background: #1d222b; color: #ece5d5; border: 1px solid #48505e; "
                "border-radius: 5px; font-size: 11px; font-weight: bold; padding: 6px 10px; }"
                "QPushButton:hover { background: #2c3542; border-color: #e8d189; }"
            )
            btn.clicked.connect(lambda _c=False, c=code: self._choose(c))
            grid.addWidget(btn, idx // 2, idx % 2)
        lay.addLayout(grid)

    def _choose(self, code: str) -> None:
        _c = (code or "en").strip().lower()
        self.selected_lang = _c if _c in LANGS else "en"
        self.accept()


class DofusPickerDialog(WakfuDialog):
    """Wakfu-styled picker dialog to choose one of the 6 Primordial Dofus for KrosmoLens."""

    def __init__(
        self,
        parent: QWidget | None,
        cfg: dict[str, Any],
        base_dir: Path,
        on_select: Callable[..., None],
        on_apply_shortcut: Callable[[str], Path | None] | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=tr("dofus_picker_title"),
            icon_name=str(cfg.get("hub_dofus", "emeraude")),
            on_top=True,
        )
        self.cfg = cfg
        self.base_dir = base_dir
        self._on_select = on_select
        self._on_apply_shortcut = on_apply_shortcut
        self.setMinimumWidth(400)
        self.setStyleSheet(_WAKFU_DIALOG_QSS)

        layout = self.body_layout

        hint = QLabel(tr("dofus_picker_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #9ac6ce; font-size: 11px;")
        layout.addWidget(hint)

        cur_key = str(cfg.get("hub_dofus", "emeraude"))
        if cur_key not in {d[0] for d in DOFUS_CATALOG}:
            cur_key = "emeraude"
        self._selected_key = cur_key
        self._choice_btns: dict[str, tuple[QPushButton, str]] = {}

        grid_box = QFrame()
        grid_box.setStyleSheet(_PANEL_QSS)
        grid = QGridLayout(grid_box)
        grid.setContentsMargins(8, 8, 8, 8)
        grid.setSpacing(6)

        for idx, (dkey, _label, _path, accent) in enumerate(DOFUS_CATALOG):
            disp_name = tr_dofus(dkey)
            btn = QPushButton(disp_name)
            pm = load_dofus_qpixmap(dkey, 32)
            if pm is not None and not pm.isNull():
                btn.setIcon(QIcon(pm))
                btn.setIconSize(pm.size())
            btn.setToolTip(disp_name)
            btn.setMinimumHeight(44)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, k=dkey: self._choose(k))
            self._choice_btns[dkey] = (btn, accent)
            grid.addWidget(btn, idx // 2, idx % 2)

        self._style_choice_buttons()
        layout.addWidget(grid_box)

        btn_row = QHBoxLayout()
        self.shortcut_btn = QPushButton(tr("dofus_apply_shortcut"))
        self.shortcut_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        self.shortcut_btn.setCursor(Qt.PointingHandCursor)
        self.shortcut_btn.clicked.connect(self._apply_to_shortcut)
        btn_row.addWidget(self.shortcut_btn)
        btn_row.addStretch()
        cancel_btn = QPushButton(tr("btn_close"))
        cancel_btn.clicked.connect(self.accept)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

    def _style_choice_buttons(self) -> None:
        for dkey, (btn, accent) in self._choice_btns.items():
            selected = dkey == self._selected_key
            border = f"2px solid {accent}" if selected else "1px solid #30414a"
            bg = "rgba(38, 88, 96, 145)" if selected else "#181d22"
            btn.setStyleSheet(
                f"QPushButton {{ background: {bg}; color: #f2ead9; border: {border}; "
                "border-radius: 5px; font-size: 11px; font-weight: bold; "
                "text-align: left; padding: 4px 8px; }"
                f"QPushButton:hover {{ background: #23333b; border-color: {accent}; }}"
            )

    def _choose(self, dofus_key: str) -> None:
        self._selected_key = dofus_key
        self._style_choice_buttons()
        try:
            self._on_select(dofus_key, "")
        except TypeError:
            self._on_select(dofus_key)

    def _apply_to_shortcut(self) -> None:
        dkey = self._selected_key
        self._choose(dkey)
        lnk_path: Path | None = None
        if self._on_apply_shortcut is not None:
            lnk_path = self._on_apply_shortcut(dkey)
        else:
            ico_path = self.base_dir / "krosmolens_icon.ico"
            if save_dofus_ico(dkey, ico_path) is not None:
                lnk_path = default_shortcut_path(self.base_dir)
                target_exe, launch_args, work_dir = resolve_launch_target(self.base_dir)
                if not update_windows_shortcut_icon(
                    target_path=target_exe,
                    ico_path=ico_path,
                    shortcut_path=lnk_path,
                    create_if_missing=True,
                    arguments=launch_args,
                    working_dir=work_dir,
                    description="KrosmoLens - Passive Wakfu Companion",
                ):
                    lnk_path = None
        if lnk_path is not None:
            _notify(
                self,
                tr("dofus_picker_title"),
                tr("dofus_shortcut_ok", dofus=tr_dofus(dkey), path=str(lnk_path)),
                icon_name="collect",
            )
        else:
            _notify(
                self,
                tr("dofus_picker_title"),
                tr("dofus_shortcut_err"),
                icon_name="bell",
                warning=True,
            )


class DofusOrbWindow(QWidget):
    """Draggable floating Dofus medallion button with Wakfu bezel and radial aura."""

    _SIZE = 56

    def __init__(self, main: OverlayWindow) -> None:
        super().__init__()
        self.main = main
        self._press_global: QPoint | None = None
        self._press_win_pos: QPoint | None = None
        self._dragging = False
        self._hovered = False
        self._hover_t: float = 0.0
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(155)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_step)

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_Hover, True)
        self.setFixedSize(self._SIZE, self._SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr("orb_tooltip"))

        saved = main.cfg.get("orb")
        if isinstance(saved, dict) and "x" in saved and "y" in saved:
            self.move(int(saved["x"]), int(saved["y"]))
        else:
            self.move(18, max(20, main.y() + 6))

    def _on_hover_step(self, val: Any) -> None:
        self._hover_t = float(val)
        self.update()

    def _animate_hover(self, target: float) -> None:
        if not _animations_enabled():
            self._hover_t = target
            self.update()
            return
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.HoverEnter:
            self._hovered = True
            self._animate_hover(1.0)
        elif ev.type() == QEvent.HoverLeave:
            self._hovered = False
            self._animate_hover(0.0)
        return super().event(ev)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        dkey = str(self.main.cfg.get("hub_dofus", "emeraude"))
        accent = QColor(dofus_accent(dkey))
        in_placement = bool(
            self.main.state.in_fight
            and self.main.state.current_fight
            and self.main.state.current_fight.placement_phase
        )
        rim_col = (
            QColor("#e8d189")
            if in_placement
            else (QColor("#e06c53") if self.main.state.in_fight else accent)
        )
        hub_open = hasattr(self.main, "hub_window") and self.main.hub_window.isVisible()
        lit = max(self._hover_t, 0.72 if hub_open else 0.0)

        # Outer radial aura glow smoothly interpolated on hover
        cx = self._SIZE / 2.0
        halo = QRadialGradient(cx, cx, self._SIZE / 2.0)
        glow_col = QColor(rim_col)
        glow_col.setAlpha(int(62 + 66 * lit))
        halo.setColorAt(0.45, glow_col)
        halo.setColorAt(1.0, QColor(rim_col.red(), rim_col.green(), rim_col.blue(), 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(QRectF(0.0, 0.0, self._SIZE, self._SIZE))

        r = QRectF(5.0, 5.0, self._SIZE - 10.0, self._SIZE - 10.0)
        bg = QLinearGradient(0, 5, 0, self._SIZE - 5)
        bg.setColorAt(0.0, QColor(34, 38, 46, int(234 + 14 * lit)))
        bg.setColorAt(1.0, QColor(18, 21, 27, 248))
        painter.setBrush(bg)
        painter.setPen(QPen(rim_col, 1.5 + 0.8 * lit))
        painter.drawEllipse(r)

        hud_bg = load_game_qpixmap("hud_btn_bg", 44)
        if hud_bg is not None and not hud_bg.isNull():
            painter.save()
            clip = QPainterPath()
            clip.addEllipse(r.adjusted(2.0, 2.0, -2.0, -2.0))
            painter.setClipPath(clip)
            painter.setOpacity(0.36)
            painter.drawPixmap(6, 6, hud_bg)
            painter.restore()

        # Inner ornate gold bezel ring + 4 cardinal filigree pips
        inner_r = r.adjusted(2.6, 2.6, -2.6, -2.6)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(235, 204, 124, 115), 1.0))
        painter.drawEllipse(inner_r)
        painter.setBrush(QColor(235, 204, 124, 185))
        painter.setPen(Qt.NoPen)
        for px, py in ((cx, 5.2), (cx, self._SIZE - 5.2), (5.2, cx), (self._SIZE - 5.2, cx)):
            painter.drawEllipse(QPoint(int(round(px)), int(round(py))), 1, 1)

        pm = load_dofus_qpixmap(dkey, 33)
        if pm is not None and not pm.isNull():
            x = (self._SIZE - pm.width()) // 2
            y = (self._SIZE - pm.height()) // 2
            painter.drawPixmap(x, y, pm)

        # Subtle top specular arc
        painter.setPen(QPen(QColor(255, 244, 210, 80), 1.0))
        painter.drawArc(r.adjusted(1.5, 1.5, -1.5, -1.5), 35 * 16, 110 * 16)

        if self.main._unread_alerts > 0:
            badge_r = QRectF(self._SIZE - 17.0, 2.0, 15.0, 15.0)
            painter.setBrush(QColor("#d8b35a"))
            painter.setPen(QPen(QColor("#14191e"), 1.0))
            painter.drawEllipse(badge_r)
            painter.setPen(QColor("#14191e"))
            f = painter.font()
            f.setPointSize(7)
            f.setBold(True)
            painter.setFont(f)
            painter.drawText(badge_r, Qt.AlignCenter, str(min(9, self.main._unread_alerts)))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._press_global = event.globalPos()
            self._press_win_pos = self.pos()
            self._dragging = False
            event.accept()
            return
        if event.button() == Qt.RightButton:
            self._open_context_menu(event.globalPos())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (event.buttons() & Qt.LeftButton) and self._press_global is not None and self._press_win_pos is not None:
            delta = event.globalPos() - self._press_global
            if delta.manhattanLength() > 5:
                self._dragging = True
                self.move(self._press_win_pos + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton and self._press_global is not None:
            was_drag = self._dragging
            self._press_global = None
            self._press_win_pos = None
            self._dragging = False
            if was_drag:
                self.main.cfg["orb"] = {"x": self.x(), "y": self.y()}
                save_config(self.main.cfg_path, self.main.cfg)
            else:
                self.main.toggle_hub()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _open_context_menu(self, gpos: QPoint) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_QSS)

        act_hub = menu.addAction(
            tr("menu_hide_hub") if self.main.hub_window.isVisible() else tr("menu_show_hub")
        )
        act_dashboard = menu.addAction(tr("menu_open_dash"))
        act_main = menu.addAction(
            tr("menu_hide_dock") if self.main.isVisible() else tr("menu_show_dock")
        )
        act_dofus = menu.addAction(tr("menu_change_dofus"))
        d_pm = load_dofus_qpixmap(str(self.main.cfg.get("hub_dofus", "emeraude")), 14)
        if d_pm is not None and not d_pm.isNull():
            act_dofus.setIcon(QIcon(d_pm))

        presets = menu.addMenu(tr("menu_presets"))
        presets.setStyleSheet(_MENU_QSS)
        act_p_combat = presets.addAction(tr("menu_preset_combat"))
        act_p_farm = presets.addAction(tr("menu_preset_farm"))
        act_p_full = presets.addAction(tr("menu_preset_full"))
        act_p_close = presets.addAction(tr("menu_preset_close"))

        act_transp = menu.addAction(tr("toggle_scrim"))
        act_transp.setCheckable(True)
        act_transp.setChecked(bool(self.main.cfg.get("transparent_widgets", False)))

        act_ghost = menu.addAction(tr("toggle_ghost"))
        act_ghost.setCheckable(True)
        act_ghost.setChecked(bool(self.main.cfg.get("click_through_locked", False)))
        act_unlock_all = menu.addAction(tr("btn_unlock_all"))

        menu.addSeparator()
        act_quit = menu.addAction(tr("menu_quit"))

        chosen = menu.exec_(gpos)
        if chosen == act_hub:
            self.main.toggle_hub()
        elif chosen == act_dashboard:
            self.main.open_dashboard(hide_overlay=True)
        elif chosen == act_main:
            self.main.toggle_main_window()
        elif chosen == act_dofus:
            self.main._open_dofus_picker()
        elif chosen == act_p_combat:
            self.main._apply_preset("combat_compact")
        elif chosen == act_p_farm:
            self.main._apply_preset("dungeon_farm")
        elif chosen == act_p_full:
            self.main._apply_preset("full_panel")
        elif chosen == act_p_close:
            self.main._close_all_panels()
        elif chosen == act_transp:
            self.main.set_transparent_widgets(act_transp.isChecked())
        elif chosen == act_ghost:
            self.main.set_click_through_locked(act_ghost.isChecked())
        elif chosen == act_unlock_all:
            self.main.unlock_all_widgets()
        elif chosen == act_quit:
            self.main.quit_app()


class _HeroArtStage(QWidget):
    """Custom-painted Grimoire stage showing class backdrop, Bellaphone dragon frame & hero art."""

    def __init__(self, parent: QWidget | None = None, compact: bool = False) -> None:
        super().__init__(parent)
        self._bg_pm: QPixmap | None = None
        self._hero_pm: QPixmap | None = None
        self._accent = QColor("#49b879")
        self._dofus_key = "emeraude"
        if compact:
            self.setMinimumHeight(188)
            self.setMaximumHeight(208)
        else:
            self.setMinimumHeight(132)
            self.setMaximumHeight(240)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_artwork(
        self,
        bg_pm: QPixmap | None,
        hero_pm: QPixmap | None,
        accent_hex: str,
        dofus_key: str = "emeraude",
    ) -> None:
        self._bg_pm = bg_pm
        self._hero_pm = hero_pm
        self._accent = QColor(accent_hex or "#49b879")
        self._dofus_key = dofus_key or "emeraude"
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        rect = QRectF(0.5, 0.5, max(1.0, w - 1.0), max(1.0, h - 1.0))
        clip = QPainterPath()
        clip.addRoundedRect(rect, 6.0, 6.0)
        p.setClipPath(clip)

        base = QLinearGradient(0, 0, 0, h)
        base.setColorAt(0.0, QColor(14, 34, 42, 248))
        base.setColorAt(0.6, QColor(12, 22, 29, 250))
        base.setColorAt(1.0, QColor(9, 13, 18, 255))
        p.fillPath(clip, base)

        if self._bg_pm is not None and not self._bg_pm.isNull():
            scaled_bg = self._bg_pm.scaled(
                max(1, self.width()),
                max(1, self.height()),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            bx = (self.width() - scaled_bg.width()) // 2
            by = (self.height() - scaled_bg.height()) // 2
            p.setOpacity(0.56)
            p.drawPixmap(bx, by, scaled_bg)
            p.setOpacity(1.0)

        # Dual Dofus-tinted Sanctuary backlight aura + pedestal rim light
        aura = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.6)
        glow = QColor(self._accent)
        glow.setAlpha(84)
        aura.setColorAt(0.0, glow)
        aura.setColorAt(1.0, QColor(glow.red(), glow.green(), glow.blue(), 0))
        p.fillPath(clip, aura)

        pedestal = QRadialGradient(w * 0.5, h * 0.94, w * 0.44)
        pedestal.setColorAt(0.0, QColor(238, 200, 110, 68))
        pedestal.setColorAt(1.0, QColor(238, 200, 110, 0))
        p.fillPath(clip, pedestal)

        # Subtle gilded Wakfu sanctuary crest + geometric golden corner brackets
        guild_orn = load_texture_qpixmap("guild_deco")
        if guild_orn is not None and not guild_orn.isNull():
            gw = min(136, int(w * 0.5))
            scaled_g = guild_orn.scaledToWidth(gw, Qt.SmoothTransformation)
            p.setOpacity(0.55)
            p.drawPixmap((self.width() - scaled_g.width()) // 2, 4, scaled_g)
            p.setOpacity(1.0)

        p.setPen(QPen(QColor(232, 198, 114, 150), 1.3))
        clen = 12
        w_i, h_i = self.width(), self.height()
        for cx0, cy0, dx, dy in (
            (5, 5, 1, 1),
            (w_i - 5, 5, -1, 1),
            (5, h_i - 5, 1, -1),
            (w_i - 5, h_i - 5, -1, -1),
        ):
            p.drawLine(cx0, cy0, cx0 + dx * clen, cy0)
            p.drawLine(cx0, cy0, cx0, cy0 + dy * clen)

        # Cinematic vignette
        vig = QLinearGradient(0, 0, 0, h)
        vig.setColorAt(0.0, QColor(14, 17, 22, 138))
        vig.setColorAt(0.28, QColor(16, 19, 25, 14))
        vig.setColorAt(0.72, QColor(16, 19, 25, 68))
        vig.setColorAt(1.0, QColor(14, 17, 22, 235))
        p.fillPath(clip, vig)

        # Authentic Wakfu 3D stone pedestal with Wakfu flame (PreviewBase.tga)
        ped_pm = load_texture_qpixmap("preview_base")
        if ped_pm is not None and not ped_pm.isNull():
            pw = min(int(w * 0.62), 146)
            scaled_ped = ped_pm.scaledToWidth(max(44, pw), Qt.SmoothTransformation)
            px = (self.width() - scaled_ped.width()) // 2
            py = self.height() - int(scaled_ped.height() * 0.56)
            p.setOpacity(0.84)
            p.drawPixmap(px, py, scaled_ped)
            p.setOpacity(1.0)

        # Full-body hero art anchored to pedestal center
        if self._hero_pm is not None and not self._hero_pm.isNull():
            avail_w = max(40, self.width() - 22)
            avail_h = max(40, self.height() - 18)
            scaled_hero = self._hero_pm.scaled(
                avail_w, avail_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            hx = (self.width() - scaled_hero.width()) // 2
            hy = max(6, self.height() - scaled_hero.height() - 8)
            p.drawPixmap(hx, hy, scaled_hero)

        # Authentic Wakfu Art-Deco geometric filigree corner overlay (ornateFrame1.tga)
        orn_frame = load_texture_qpixmap("ornate_frame")
        if orn_frame is not None and not orn_frame.isNull():
            ow = min(78, int(w * 0.34))
            scaled_of = orn_frame.scaled(ow, ow, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            p.setOpacity(0.42)
            p.drawPixmap(2, 2, scaled_of)
            p.drawPixmap(
                self.width() - scaled_of.width() - 2,
                2,
                scaled_of.transformed(QTransform().scale(-1, 1)),
            )
            p.setOpacity(1.0)

        p.setClipping(False)
        p.setPen(QPen(QColor(196, 174, 118, 132), 1.0))
        p.drawRoundedRect(rect, 6.0, 6.0)
        p.setPen(QPen(QColor(72, 82, 96, 70), 1.0))
        p.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 5.0, 5.0)


class _HeroShowcaseCard(QFrame):
    """Left showcase column of the Central HUB: full character art, class lore, and Dofus crest."""

    def __init__(self, main: OverlayWindow, parent_hub: QWidget) -> None:
        super().__init__(parent_hub)
        self.main = main
        self.parent_hub = parent_hub
        self.setMinimumWidth(196)
        self.setMaximumWidth(244)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        self.setStyleSheet(
            "QFrame#heroShowcase { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(34, 38, 46, 244), stop:0.65 rgba(25, 29, 36, 248), stop:1 rgba(19, 22, 28, 252)); "
            "border: 1px solid #3c424d; border-top: 2px solid #c9b37a; border-radius: 7px; }"
        )
        self.setObjectName("heroShowcase")

        self._art_sig: tuple[Any, ...] = ()
        self._info_breed: int | None = -999
        self._info_lang: str = ""
        self._crest_breed: int | None = -999
        self._last_dofus_sig: str | None = None
        self._last_player_key = "default"
        self._last_sex = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(7, 7, 7, 7)
        root.setSpacing(6)

        # 1. Full-body Artwork Stage with floating crest + aspect controls
        self.stage = _HeroArtStage(self)
        stage_overlay = QVBoxLayout(self.stage)
        stage_overlay.setContentsMargins(7, 7, 7, 7)
        stage_top = QHBoxLayout()
        stage_top.setSpacing(5)

        self.crest_lbl = QLabel()
        self.crest_lbl.setFixedSize(34, 34)
        self.crest_lbl.setAlignment(Qt.AlignCenter)
        self.crest_lbl.setStyleSheet(
            "background: qradialgradient(cx:0.5, cy:0.5, radius:0.55, "
            "stop:0 rgba(56, 162, 178, 175), stop:1 rgba(13, 25, 32, 236)); "
            "border: 1px solid #e8c46c; border-radius: 17px;"
        )
        self.crest_lbl.setVisible(False)
        stage_top.addWidget(self.crest_lbl)

        self.stage_status_lbl = QLabel(tr("status_exploration_short"))
        self.stage_status_lbl.setStyleSheet(
            "background: rgba(12, 34, 40, 210); color: #efe5cc; "
            "border: 1px solid #3a9ba7; border-radius: 4px; "
            "padding: 2px 7px; font-size: 9px; font-weight: bold;"
        )
        stage_top.addWidget(self.stage_status_lbl)
        stage_top.addStretch()

        mini_btn = (
            "QPushButton { background: rgba(13, 22, 28, 210); color: #e4eef1; "
            "border: 1px solid rgba(212, 178, 98, 145); border-radius: 4px; "
            "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { background: rgba(38, 128, 140, 225); border-color: #f2dc7e; }"
        )
        self.stage_sex_btn = _bind_i18n(QPushButton("♂"), tip_key="sex_tip")
        self.stage_sex_btn.setFixedSize(22, 20)
        self.stage_sex_btn.setStyleSheet(mini_btn)
        _apply_game_icon(self.stage_sex_btn, "male", "♂", 11, "#9ed8e4")
        self.stage_sex_btn.clicked.connect(self._toggle_sex)

        self.stage_img_btn = _bind_i18n(QPushButton("Img"), tip_key="custom_img_tip")
        self.stage_img_btn.setFixedSize(24, 20)
        self.stage_img_btn.setStyleSheet(mini_btn)
        _apply_game_icon(self.stage_img_btn, "edit", "Img", 11, "#f2dc7e")
        self.stage_img_btn.clicked.connect(self._open_image_menu)

        stage_top.addWidget(self.stage_sex_btn)
        stage_top.addWidget(self.stage_img_btn)
        stage_overlay.addLayout(stage_top)
        stage_overlay.addStretch()
        root.addWidget(self.stage)

        # 2. Gilded Character Identity Block + Passive Character Switcher
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(6)
        self.hero_player_lbl = QLabel(tr("waiting_wakfu"))
        self.hero_player_lbl.setStyleSheet(
            "color: #fbf4e4; font-size: 16px; font-weight: bold; "
            "background: transparent; border: none; padding-left: 2px;"
        )
        name_row.addWidget(self.hero_player_lbl, 1)

        self.char_combo = _bind_i18n(QComboBox(), tip_key="char_combo_tip")
        self.char_combo.setCursor(Qt.PointingHandCursor)
        self.char_combo.setMinimumWidth(98)
        self.char_combo.setMaximumWidth(145)
        self.char_combo.setStyleSheet(
            "QComboBox { background: #14262d; color: #f5df8c; border: 1px solid #3c7b87; "
            "border-radius: 4px; padding: 2px 6px; font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #f2dc7e; }"
            "QComboBox::drop-down { border: none; width: 16px; }"
            "QComboBox QAbstractItemView { background: #0f1b20; color: #f2ead9; "
            "selection-background-color: #214e57; border: 1px solid #3c7b87; }"
        )
        self.char_combo.activated[str].connect(self.main.select_character_profile)
        self.char_combo.setVisible(False)
        name_row.addWidget(self.char_combo)
        root.addLayout(name_row)

        self.hero_title_lbl = QLabel(f"{tr('adventurer')} · {tr('adventurer_title')}")
        self.hero_title_lbl.setWordWrap(True)
        self.hero_title_lbl.setStyleSheet(
            "color: #ebd084; font-size: 10px; font-weight: bold; "
            "background: transparent; border: none; padding-left: 2px;"
        )
        root.addWidget(self.hero_title_lbl)

        self.roles_widget = QWidget()
        self.roles_widget.setStyleSheet("background: transparent; border: none;")
        self._roles_layout = QHBoxLayout(self.roles_widget)
        self._roles_layout.setContentsMargins(2, 1, 2, 1)
        self._roles_layout.setSpacing(4)
        root.addWidget(self.roles_widget)

        self.hero_lore_lbl = QLabel("")
        self.hero_lore_lbl.setWordWrap(True)
        self.hero_lore_lbl.setMaximumHeight(54)
        self.hero_lore_lbl.setStyleSheet(
            "color: #c8ccd2; font-size: 9px; background: rgba(18, 21, 27, 200); "
            "border: 1px solid #323843; border-left: 2px solid #a89468; "
            "border-radius: 4px; padding: 4px 6px;"
        )
        root.addWidget(self.hero_lore_lbl)

        # Framed 3-stat Sanctuary KPI Plaque
        kpi_plaque = QFrame()
        kpi_plaque.setStyleSheet(
            "QFrame { background: rgba(20, 23, 29, 215); border: 1px solid #343a45; border-radius: 5px; }"
        )
        kp_l = QVBoxLayout(kpi_plaque)
        kp_l.setContentsMargins(6, 4, 6, 4)
        self.hero_kpi_lbl = QLabel("")
        self.hero_kpi_lbl.setAlignment(Qt.AlignCenter)
        self.hero_kpi_lbl.setTextFormat(Qt.RichText)
        self.hero_kpi_lbl.setWordWrap(True)
        self.hero_kpi_lbl.setStyleSheet(
            "color: #d1d5dc; font-size: 10px; background: transparent; border: none;"
        )
        kp_l.addWidget(self.hero_kpi_lbl)
        root.addWidget(kpi_plaque)

        root.addStretch()

        # 3. Ornate Dofus Altar Medallion Strip
        self.dofus_box = QFrame()
        self.dofus_box.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(44, 41, 35, 235), stop:1 rgba(24, 27, 34, 240)); "
            "border: 1px solid #595242; border-radius: 6px; }"
        )
        drow = QHBoxLayout(self.dofus_box)
        drow.setContentsMargins(6, 4, 6, 4)
        drow.setSpacing(6)

        self.dofus_btn = _bind_i18n(QPushButton(), tip_key="btn_dofus_tip")
        self.dofus_btn.setFixedSize(38, 38)
        self.dofus_btn.setCursor(Qt.PointingHandCursor)
        self.dofus_btn.setStyleSheet(
            "QPushButton { background: rgba(24, 28, 34, 220); border: 1px solid #8a7b5c; border-radius: 19px; }"
            "QPushButton:hover { border-color: #e8d189; background: rgba(54, 48, 38, 235); }"
        )
        self.dofus_btn.clicked.connect(main._open_dofus_picker)
        drow.addWidget(self.dofus_btn)

        self.hero_sub_lbl = QLabel(tr_dofus("emeraude"))
        self.hero_sub_lbl.setWordWrap(True)
        self.hero_sub_lbl.setStyleSheet(
            "color: #b7d8de; font-size: 9px; background: transparent; border: none;"
        )
        drow.addWidget(self.hero_sub_lbl, 1)

        self.pick_dofus_btn = _bind_i18n(
            QPushButton(tr("btn_dofus")), "btn_dofus", tip_key="btn_dofus_tip"
        )
        self.pick_dofus_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        self.pick_dofus_btn.clicked.connect(main._open_dofus_picker)
        drow.addWidget(self.pick_dofus_btn)

        root.addWidget(self.dofus_box)

    def _toggle_sex(self) -> None:
        key, cur_sex, _img = _get_player_art_prefs(
            self.main.cfg, self._last_player_key, self._last_sex
        )
        _save_player_art_pref(self.main.cfg, self.main.cfg_path, key, sex=0 if cur_sex else 1)
        self._art_sig = ()
        self.main._on_external_refresh()

    def _open_image_menu(self) -> None:
        def _after() -> None:
            self._art_sig = ()
            self.main._on_external_refresh()

        _open_character_image_menu(
            self,
            self.stage_img_btn,
            self.main.cfg,
            self.main.cfg_path,
            self.main.base_dir,
            self._last_player_key,
            on_updated=_after,
        )

    def _rebuild_roles_row(self, roles: tuple[str, ...], elements: tuple[str, ...]) -> None:
        _clear_layout(self._roles_layout)
        for el in elements[:5]:
            ico_name = ELEM_ICON_NAMES.get(el)
            pm = load_game_qpixmap(ico_name, 13) if ico_name else None
            if pm is not None and not pm.isNull():
                il = QLabel()
                il.setPixmap(pm)
                il.setFixedSize(13, 13)
                il.setToolTip(tr_element(el))
                il.setStyleSheet("background: transparent; border: none;")
                self._roles_layout.addWidget(il)
        for role in roles[:3]:
            chip = QLabel(tr_role(role))
            chip.setStyleSheet(
                "background: rgba(56, 51, 42, 205); color: #efe4c8; "
                "border: 1px solid #756953; border-radius: 3px; "
                "padding: 1px 5px; font-size: 8px; font-weight: bold;"
            )
            self._roles_layout.addWidget(chip)
        self._roles_layout.addStretch()

    def refresh(self) -> None:
        state = self.main.state
        ses = state.session
        cur_lang = get_language()
        dkey = str(self.main.cfg.get("hub_dofus", "emeraude"))
        if dkey not in {d[0] for d in DOFUS_CATALOG}:
            dkey = "emeraude"
        accent = dofus_accent(dkey)

        if dkey != self._last_dofus_sig:
            self._last_dofus_sig = dkey
            pm = load_dofus_qpixmap(dkey, 32)
            if pm is not None and not pm.isNull():
                self.dofus_btn.setIcon(QIcon(pm))
                self.dofus_btn.setIconSize(pm.size())
                self.dofus_btn.setText("")
            else:
                self.dofus_btn.setText("❖")
            self.dofus_btn.setStyleSheet(
                f"QPushButton {{ background: rgba(22, 26, 32, 226); border: 1px solid {accent}; border-radius: 21px; }}"
                "QPushButton:hover { border-color: #f4e2a4; background: rgba(58, 52, 40, 235); }"
            )

        self._last_player_key, eff_sex, custom_img = _get_player_art_prefs(
            self.main.cfg, state.player_name, state.player_sex
        )
        self._last_sex = eff_sex
        if eff_sex:
            _apply_game_icon(self.stage_sex_btn, "female", "♀", 11, "#f2b8d4")
        else:
            _apply_game_icon(self.stage_sex_btn, "male", "♂", 11, "#9ed8e4")

        new_art_sig = (state.player_breed, eff_sex, custom_img, dkey)
        if new_art_sig != self._art_sig:
            self._art_sig = new_art_sig
            bg_img = load_breed_background(state.player_breed)
            hero_img = load_full_character_art(
                state.player_breed, eff_sex, custom_img, base_dir=self.main.base_dir
            )
            self.stage.set_artwork(
                pil_to_qpixmap(bg_img) if bg_img is not None else None,
                pil_to_qpixmap(hero_img) if hero_img is not None else None,
                accent,
                dofus_key=dkey,
            )

        if state.player_breed != self._crest_breed:
            self._crest_breed = state.player_breed
            c_img = load_breed_icon(state.player_breed, tint="#f6e092")
            if c_img is not None:
                c_pm = pil_to_qpixmap(c_img).scaled(
                    22, 22, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.crest_lbl.setPixmap(c_pm)
                self.crest_lbl.setVisible(True)
            else:
                self.crest_lbl.setVisible(False)

        if state.player_breed != self._info_breed or cur_lang != self._info_lang:
            self._info_breed = state.player_breed
            self._info_lang = cur_lang
            info = load_class_info(state.player_breed, lang=cur_lang)
            if state.player_breed is None:
                c_name = tr("adventurer")
                c_title = tr("adventurer_title")
                c_desc = tr("adventurer_desc")
            else:
                c_name = info["name"]
                if info.get("title") and info["title"].startswith("Clase "):
                    c_title = tr("class_fallback_title", name=c_name)
                    c_desc = tr("class_fallback_desc", name=c_name)
                else:
                    c_title = info["title"]
                    c_desc = info["description"]
            self.hero_title_lbl.setText(f"{c_name} · {c_title}")
            self.hero_lore_lbl.setText(c_desc)
            self.hero_lore_lbl.setToolTip(c_desc)
            self._rebuild_roles_row(info["roles"], info["elements"])

        self.hero_player_lbl.setText(
            state.player_name
            or (tr("char_switch_pending") if state.awaiting_character else tr("waiting_log"))
        )

        char_names = state.character_names()
        self.char_combo.blockSignals(True)
        cur_items = [self.char_combo.itemText(i) for i in range(self.char_combo.count())]
        if cur_items != char_names:
            self.char_combo.clear()
            self.char_combo.addItems(char_names)
        if state.player_name and state.player_name in char_names:
            self.char_combo.setCurrentText(state.player_name)
        self.char_combo.setVisible(len(char_names) > 1)
        self.char_combo.blockSignals(False)

        in_placement = bool(
            state.in_fight and state.current_fight and state.current_fight.placement_phase
        )
        if in_placement:
            st_txt = tr("status_placement")
            self.stage_status_lbl.setText(tr("status_placement_short"))
            self.stage_status_lbl.setStyleSheet(
                "background: rgba(68, 52, 18, 210); color: #f5df8c; "
                "border: 1px solid #e5b55c; border-radius: 4px; padding: 2px 6px; font-size: 9px; font-weight: bold;"
            )
        elif state.in_fight:
            st_txt = tr("status_combat")
            self.stage_status_lbl.setText(tr("status_combat_short"))
            self.stage_status_lbl.setStyleSheet(
                "background: rgba(74, 24, 20, 215); color: #ffc2b5; "
                "border: 1px solid #e06c53; border-radius: 4px; padding: 2px 6px; font-size: 9px; font-weight: bold;"
            )
        elif state.awaiting_character:
            st_txt = tr("status_awaiting_pj")
            self.stage_status_lbl.setText(tr("status_awaiting_pj_short"))
            self.stage_status_lbl.setStyleSheet(
                "background: rgba(58, 44, 18, 210); color: #f2dc7e; "
                "border: 1px solid #cfa852; border-radius: 4px; padding: 2px 6px; font-size: 9px; font-weight: bold;"
            )
        else:
            st_txt = tr("status_exploration")
            self.stage_status_lbl.setText(tr("status_exploration_short"))
            self.stage_status_lbl.setStyleSheet(
                "background: rgba(12, 34, 40, 200); color: #efe5cc; "
                "border: 1px solid #3a9ba7; border-radius: 4px; padding: 2px 6px; font-size: 9px; font-weight: bold;"
            )

        sep = '<span style="color:#4f646d;"> · </span>'
        k_sign = "+" if ses.kamas >= 0 else ""
        pj_badge = (
            f'{sep}<span style="color:#8cd3de;">{html.escape(tr_chars_count(len(char_names)))}</span>'
            if len(char_names) > 1
            else ""
        )
        self.hero_kpi_lbl.setText(
            f'{_mini_pill(tr("combats_word"), str(ses.fights), "#f2ead9")}{sep}'
            f'{_mini_pill("XP", f"+{fmt_compact(ses.xp)}", "#7ab839")}{sep}'
            f'{_mini_pill("K", f"{k_sign}{fmt_compact(ses.kamas)}", "#e5b55c")}'
            f'{pj_badge}'
        )

        self.hero_sub_lbl.setText(
            tr(
                "widgets_open_count",
                dofus=dofus_label(dkey),
                status=st_txt,
                n=len(self.main.child_windows),
            )
        )


class _FeaturedOverlayCardButton(QPushButton):
    """Handcrafted Wakfu Neo-UI medallion tile with smooth animated hover sheen for 4x2 widescreen HUB."""

    def __init__(
        self,
        icon_name: str,
        accent: str,
        title_key: str,
        sub_key: str,
    ) -> None:
        super().__init__()
        self.accent = accent
        self._title_key = title_key
        self._sub_key = sub_key
        self._active_visual = False
        self._hover_t: float = 0.0
        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

        self.setCheckable(True)
        self.setAttribute(Qt.WA_Hover, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(56)
        self.setMinimumWidth(96)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("QPushButton { background: transparent; border: none; }")

        col = QVBoxLayout(self)
        col.setContentsMargins(7, 5, 6, 5)
        col.setSpacing(3)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(5)

        medallion = QLabel()
        medallion.setFixedSize(22, 22)
        medallion.setAlignment(Qt.AlignCenter)
        medallion.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        medallion.setStyleSheet(
            f"background: qradialgradient(cx:0.5, cy:0.5, radius:0.58, "
            f"stop:0 rgba(48, 46, 40, 235), stop:1 rgba(20, 23, 29, 245)); "
            f"border: 1px solid {accent}; border-radius: 11px;"
        )
        pm = load_game_qpixmap(icon_name, 12, accent)
        if pm is not None and not pm.isNull():
            medallion.setPixmap(pm)
        top.addWidget(medallion)

        self.card_title_lbl = _bind_i18n(QLabel(tr(title_key)), title_key)
        self.card_title_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.card_title_lbl.setStyleSheet(
            "color: #f6efe0; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        top.addWidget(self.card_title_lbl, 1)

        self.pip_lbl = QLabel("●")
        self.pip_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.pip_lbl.setFixedWidth(10)
        self.pip_lbl.setAlignment(Qt.AlignCenter)
        top.addWidget(self.pip_lbl)
        col.addLayout(top)

        self.card_sub_lbl = _bind_i18n(QLabel(tr(sub_key)), sub_key)
        self.card_sub_lbl.setWordWrap(True)
        self.card_sub_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.card_sub_lbl.setStyleSheet(
            "color: #9ea5b0; font-size: 8px; background: transparent; border: none;"
        )
        col.addWidget(self.card_sub_lbl)
        self.set_active_visual(False)

    def _on_hover_val(self, val: Any) -> None:
        self._hover_t = float(val)
        self.update()

    def _animate_hover(self, target: float) -> None:
        if not _animations_enabled():
            self._hover_t = target
            self.update()
            return
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.HoverEnter:
            self._animate_hover(1.0)
        elif ev.type() == QEvent.HoverLeave:
            self._animate_hover(0.0)
        return super().event(ev)

    def set_active_visual(self, active: bool) -> None:
        self._active_visual = bool(active)
        self.pip_lbl.setStyleSheet(
            "color: #e8d189; font-size: 9px; background: transparent; border: none;"
            if active
            else "color: #444a55; font-size: 8px; background: transparent; border: none;"
        )
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(0.5, 0.5, max(1.0, self.width() - 1.0), max(1.0, self.height() - 1.0))
        path = QPainterPath()
        path.addRoundedRect(rect, 5.0, 5.0)
        p.setClipPath(path)

        t = self._hover_t
        acc = QColor(self.accent)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        if self._active_visual:
            grad.setColorAt(0.0, QColor(int(64 + 14 * t), int(58 + 12 * t), int(46 + 8 * t), 240))
            grad.setColorAt(1.0, QColor(int(30 + 10 * t), int(34 + 8 * t), int(40 + 8 * t), 246))
        else:
            grad.setColorAt(0.0, QColor(int(34 + 14 * t), int(38 + 12 * t), int(45 + 10 * t), 236))
            grad.setColorAt(1.0, QColor(int(23 + 8 * t), int(26 + 8 * t), int(32 + 6 * t), 244))
        p.fillPath(path, grad)

        # Diagonal subtle Wakfu chamfer sheen rising smoothly on hover
        if t > 0.01 or self._active_visual:
            sheen = QLinearGradient(0, 0, self.width() * 0.75, self.height())
            sheen.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), int(22 + 34 * t)))
            sheen.setColorAt(0.55, QColor(232, 209, 137, int(12 * t)))
            sheen.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.fillPath(path, sheen)

        # Crisp colored left accent stripe
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 235 if self._active_visual else int(165 + 75 * t)))
        p.drawRect(QRectF(0.5, 4.0, 3.0, max(2.0, self.height() - 8.0)))

        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        if self._active_visual:
            border_col = QColor("#e8d189")
        else:
            border_col = QColor(
                int(58 + (acc.red() - 58) * 0.55 * t),
                int(64 + (acc.green() - 64) * 0.55 * t),
                int(74 + (acc.blue() - 74) * 0.55 * t),
            )
        p.setPen(QPen(border_col, 1.1 if (self._active_visual or t > 0.2) else 1.0))
        p.drawRoundedRect(rect, 5.0, 5.0)


class WakfuHubWindow(WakfuWindow):
    """16:9 Widescreen Wakfu Neo-UI Central Sanctuary with animated horizontal tabs and legal access."""

    _FEATURED_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
        ("combat", "battle", "#e06c53", "feat_combat", "feat_combat_sub"),
        ("session", "trophy", "#7ab839", "feat_session", "feat_session_sub"),
        ("global_session", "book", "#e5b55c", "feat_global", "feat_global_sub"),
        ("loot", "collect", "#6fe0a4", "feat_loot", "feat_loot_sub"),
        ("party", "flag", "#48b9c7", "feat_party", "feat_party_sub"),
        ("states", "spell", "#b585f0", "feat_states", "feat_states_sub"),
        ("timer", "hourglass", "#f2c96b", "feat_timer", "feat_timer_sub"),
        ("history", "timeline", "#d8a86a", "feat_history", "feat_history_sub"),
    )

    def __init__(self, main: OverlayWindow) -> None:
        self.main = main
        super().__init__(
            title=tr("hub_title"),
            min_size=(660, 400),
            opacity=float(main.cfg.get("opacity", 0.94)),
            on_geometry_changed=self._save_hub_geom,
            snap_provider=lambda: main._sibling_rects_for(self),
            allow_collapse=False,
            allow_click_through=False,
            clamp_to_screen=True,
        )
        self._toggle_btns: dict[str, QPushButton] = {}
        self._featured_btns: dict[str, _FeaturedOverlayCardButton] = {}
        self._lang_btns: dict[str, QPushButton] = {}

        shell = QHBoxLayout()
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(9)

        # Left Showcase Column (Character Sanctuary with Wakfu PreviewBase pedestal)
        self.showcase = _HeroShowcaseCard(main, self)
        self.dofus_btn = self.showcase.dofus_btn
        self.hero_player_lbl = self.showcase.hero_player_lbl
        self.hero_sub_lbl = self.showcase.hero_sub_lbl
        self.pick_dofus_btn = self.showcase.pick_dofus_btn
        shell.addWidget(self.showcase)

        # Right 16:9 Widescreen Command Sanctuary Column
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(6)

        # 1. Single Compact Top Strip: Brand + 4 Flags + 2nd-Screen Command Center Launcher
        top_bar = QFrame()
        top_bar.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(36, 40, 48, 240), stop:0.65 rgba(26, 29, 36, 242), stop:1 rgba(52, 46, 36, 236)); "
            "border: 1px solid #3c424d; border-top: 1px solid #a89670; border-radius: 6px; }"
        )
        t_row = QHBoxLayout(top_bar)
        t_row.setContentsMargins(9, 5, 7, 5)
        t_row.setSpacing(7)

        b_text_col = QVBoxLayout()
        b_text_col.setContentsMargins(0, 0, 0, 0)
        b_text_col.setSpacing(0)
        brand_title = _bind_i18n(QLabel(tr("app_name")), "app_name")
        brand_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        brand_title.setStyleSheet(
            "color: #f4e2a6; font-size: 13px; font-weight: bold; letter-spacing: 0.5px; "
            "background: transparent; border: none;"
        )
        brand_sub = _bind_i18n(QLabel(tr("app_subtitle")), "app_subtitle")
        brand_sub.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        brand_sub.setWordWrap(True)
        brand_sub.setStyleSheet(
            "color: #a6acb5; font-size: 9px; background: transparent; border: none;"
        )
        b_text_col.addWidget(brand_title)
        b_text_col.addWidget(brand_sub)
        t_row.addLayout(b_text_col, 1)

        lang_frame = QFrame()
        lang_frame.setStyleSheet(
            "QFrame { background: rgba(16, 19, 24, 215); border: 1px solid #363c46; border-radius: 4px; }"
        )
        lang_row = QHBoxLayout(lang_frame)
        lang_row.setContentsMargins(2, 1, 2, 1)
        lang_row.setSpacing(2)
        for code in LANGS:
            fb = QPushButton(code.upper())
            fb.setCheckable(True)
            fb.setCursor(Qt.PointingHandCursor)
            fb.setFixedSize(44, 21)
            fb.setToolTip(LANG_LABELS[code])
            pm = load_lang_flag_qpixmap(code, 14, 10)
            if pm is not None and not pm.isNull():
                fb.setIcon(QIcon(pm))
                fb.setIconSize(pm.size())
            fb.clicked.connect(lambda _c=False, lc=code: self.main.set_language(lc))
            self._lang_btns[code] = fb
            lang_row.addWidget(fb)
        t_row.addWidget(lang_frame)

        self.window_mode_btn = QPushButton(tr("btn_window_mode"))
        self.window_mode_btn.setFixedHeight(32)
        self.window_mode_btn.setCursor(Qt.PointingHandCursor)
        self.window_mode_btn.setToolTip(f"{tr('btn_window_mode_sub')}\n{tr('btn_window_tip')}")
        self.window_mode_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        w_pm = load_game_qpixmap("dungeon", 15, "#f8e7ac")
        if w_pm is not None and not w_pm.isNull():
            self.window_mode_btn.setIcon(QIcon(w_pm))
            self.window_mode_btn.setIconSize(w_pm.size())
        self.window_mode_btn.clicked.connect(lambda: main.open_dashboard(hide_overlay=True))
        t_row.addWidget(self.window_mode_btn)
        right_col.addWidget(top_bar)

        # 2. Animated Horizontal 3-Tab Sanctuary Bar (Eliminates Vertical Scrolling!)
        self.hub_stack = _WakfuAnimatedStack()
        self.hub_tabs = _WakfuAnimatedTabBar(
            lambda idx: self.hub_stack.switch_to(idx, animate=True),
            compact=True,
        )
        self.hub_tabs.add_tab("overlays", "compass", "hub_tab_overlays")
        self.hub_tabs.add_tab("micro", "spell", "hub_tab_micro")
        self.hub_tabs.add_tab("tools", "cog", "hub_tab_tools")
        self.hub_tabs.add_stretch()
        right_col.addWidget(self.hub_tabs)

        # --- TAB 0: 4x2 Widescreen Featured Overlays + Presets + Controls (Zero Scroll!) ---
        tab_ov = QWidget()
        tab_ov.setStyleSheet("background: transparent;")
        ov_l = QVBoxLayout(tab_ov)
        ov_l.setContentsMargins(0, 2, 0, 0)
        ov_l.setSpacing(6)

        feat_frame = QFrame()
        feat_frame.setStyleSheet(
            "QFrame { background: rgba(20, 23, 29, 200); border: 1px solid #353b45; "
            "border-top: 1px solid #8a7b5c; border-radius: 6px; }"
        )
        feat_grid = QGridLayout(feat_frame)
        feat_grid.setContentsMargins(6, 6, 6, 6)
        feat_grid.setSpacing(6)
        featured_kinds = {spec[0] for spec in self._FEATURED_SPECS}
        for idx, (kind, ico, accent, tkey, skey) in enumerate(self._FEATURED_SPECS):
            card_btn = _FeaturedOverlayCardButton(ico, accent, tkey, skey)
            card_btn.clicked.connect(lambda _c=False, k=kind: self.main.toggle_panel_kind(k))
            self._toggle_btns[kind] = card_btn
            self._featured_btns[kind] = card_btn
            feat_grid.addWidget(card_btn, idx // 4, idx % 4)
        for c in range(4):
            feat_grid.setColumnStretch(c, 1)
        ov_l.addWidget(feat_frame)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(5)

        def _make_mode_btn(
            text_key: str,
            ico: str,
            qss: str,
            tip_key: str,
            cb: Callable[[], None],
        ) -> QPushButton:
            b = _bind_i18n(QPushButton(tr(text_key)), text_key, tip_key=tip_key)
            b.setMinimumHeight(28)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(qss)
            pm = load_game_qpixmap(ico, 13, "#f4eedc")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
            b.clicked.connect(cb)
            return b

        btn_combat = _make_mode_btn(
            "preset_combat",
            "battle",
            _WAKFU_BTN_HERO_TEAL,
            "preset_combat_tip",
            lambda: main._apply_preset("combat_compact"),
        )
        btn_farm = _make_mode_btn(
            "preset_dungeon",
            "dungeon",
            _WAKFU_BTN_HERO_TEAL,
            "preset_dungeon_tip",
            lambda: main._apply_preset("dungeon_farm"),
        )
        self.main_toggle_btn = _make_mode_btn(
            "preset_dock_show",
            "menu",
            _WAKFU_BTN_HERO_GOLD,
            "preset_dock_tip",
            main.toggle_main_window,
        )
        btn_clear = _make_mode_btn(
            "preset_clear",
            "close",
            _WAKFU_BTN_HERO_DANGER,
            "preset_clear_tip",
            main._close_all_panels,
        )
        for b in (btn_combat, btn_farm, self.main_toggle_btn, btn_clear):
            preset_row.addWidget(b, 1)
        ov_l.addLayout(preset_row)

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(5)

        self.transparent_btn = _bind_i18n(
            QPushButton(tr("toggle_scrim")), "toggle_scrim", tip_key="toggle_scrim_tip"
        )
        self.transparent_btn.setCheckable(True)
        self.transparent_btn.setCursor(Qt.PointingHandCursor)
        t_pm = load_game_qpixmap("eye", 12, "#dfd6c1")
        if t_pm is not None and not t_pm.isNull():
            self.transparent_btn.setIcon(QIcon(t_pm))
            self.transparent_btn.setIconSize(t_pm.size())
        self.transparent_btn.clicked.connect(lambda chk: self.main.set_transparent_widgets(chk))

        self.click_through_btn = _bind_i18n(
            QPushButton(tr("toggle_ghost")), "toggle_ghost", tip_key="toggle_ghost_tip"
        )
        self.click_through_btn.setCheckable(True)
        self.click_through_btn.setCursor(Qt.PointingHandCursor)
        g_pm = load_game_qpixmap("lock", 11, "#e8d189")
        if g_pm is not None and not g_pm.isNull():
            self.click_through_btn.setIcon(QIcon(g_pm))
            self.click_through_btn.setIconSize(g_pm.size())
        self.click_through_btn.clicked.connect(
            lambda chk: self.main.set_click_through_locked(chk)
        )

        self.unlock_all_btn = _bind_i18n(
            QPushButton(tr("btn_unlock_all")), "btn_unlock_all", tip_key="btn_unlock_all_tip"
        )
        self.unlock_all_btn.setCursor(Qt.PointingHandCursor)
        self.unlock_all_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        u_pm = load_game_qpixmap("unlock", 11, "#f5e2a8")
        if u_pm is not None and not u_pm.isNull():
            self.unlock_all_btn.setIcon(QIcon(u_pm))
            self.unlock_all_btn.setIconSize(u_pm.size())
        self.unlock_all_btn.clicked.connect(main.unlock_all_widgets)

        ctrl_row.addWidget(self.transparent_btn, 1)
        ctrl_row.addWidget(self.click_through_btn, 1)
        ctrl_row.addWidget(self.unlock_all_btn)
        ov_l.addLayout(ctrl_row)

        tip_bar = QLabel(tr("hub_wakfu_hide_tip"))
        _bind_i18n(tip_bar, "hub_wakfu_hide_tip")
        tip_bar.setWordWrap(True)
        tip_bar.setStyleSheet(
            "color: #c9bf9f; font-size: 9px; background: rgba(44, 41, 35, 165); "
            "border: 1px solid #4d473a; border-radius: 4px; padding: 4px 8px;"
        )
        ov_l.addWidget(tip_bar)
        ov_l.addStretch(1)
        self.hub_stack.addWidget(tab_ov)

        # --- TAB 1: Horizontal 3-Column Micro-Widgets Shelf ---
        micro_scroll = _FitWidthScrollArea()
        micro_scroll.setWidgetResizable(True)
        micro_scroll.setMinimumHeight(110)
        micro_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        micro_scroll.setStyleSheet(_SCROLLBAR_QSS)
        micro_host = QWidget()
        micro_host.setStyleSheet("background: transparent;")
        m_grid = QGridLayout(micro_host)
        m_grid.setContentsMargins(0, 2, 3, 2)
        m_grid.setSpacing(6)

        categories: list[tuple[str, str | None, list[tuple[str, str]]]] = []
        singles: list[tuple[str, str]] = []
        for item_key, icon_name, children in DETACH_TREE:
            if isinstance(children, list):
                rem = [(k, lbl) for k, lbl in children if k not in featured_kinds]
                if rem:
                    categories.append((_CAT_I18N_KEYS.get(item_key, item_key), icon_name, rem))
            else:
                if item_key not in featured_kinds:
                    singles.append((item_key, str(children)))
        if singles:
            categories.append(("sec_micro_widgets", "trophy", singles))

        for idx, (cat_key, ico_name, items) in enumerate(categories):
            card = self._build_category_card(cat_key, ico_name, items)
            m_grid.addWidget(card, idx // 3, idx % 3)
        for c in range(3):
            m_grid.setColumnStretch(c, 1)
        m_grid.setRowStretch((len(categories) + 2) // 3, 1)
        micro_scroll.setWidget(micro_host)
        self.hub_stack.addWidget(micro_scroll)

        # --- TAB 2: Tools, Exports & Official Ankama / Wakfu Legal & CGU ---
        tab_tools = QWidget()
        tab_tools.setStyleSheet("background: transparent;")
        tl_lay = QVBoxLayout(tab_tools)
        tl_lay.setContentsMargins(0, 2, 0, 0)
        tl_lay.setSpacing(7)
        tl_lay.addWidget(self._build_tools_card())
        tl_lay.addWidget(self._build_legal_card())
        tl_lay.addStretch(1)
        self.hub_stack.addWidget(tab_tools)

        right_col.addWidget(self.hub_stack, 1)
        shell.addLayout(right_col, 1)
        self.content_layout.addLayout(shell, 1)

        # 3. Persistent Compact Legal Links & Quit Footer Bar
        foot_bar = QFrame()
        foot_bar.setStyleSheet(
            "QFrame { background: rgba(16, 19, 24, 200); border: 1px solid #30353f; border-radius: 5px; }"
        )
        f_row = QHBoxLayout(foot_bar)
        f_row.setContentsMargins(8, 3, 6, 3)
        f_row.setSpacing(6)

        ip_lbl = _bind_i18n(QLabel(tr("ip_footer")), "ip_footer")
        ip_lbl.setWordWrap(True)
        ip_lbl.setStyleSheet(
            "color: #8c939e; font-size: 8px; background: transparent; border: none;"
        )
        f_row.addWidget(ip_lbl, 1)

        link_css = (
            "QPushButton { background: transparent; color: #d8c694; border: none; "
            "font-size: 9px; font-weight: bold; padding: 1px 4px; }"
            "QPushButton:hover { color: #fff1c2; text-decoration: underline; }"
        )
        self.legal_hub_btn = _bind_i18n(
            QPushButton(tr("legal_btn_krosmolens")), "legal_btn_krosmolens"
        )
        self.legal_hub_btn.setCursor(Qt.PointingHandCursor)
        self.legal_hub_btn.setStyleSheet(link_css)
        self.legal_hub_btn.clicked.connect(lambda: self.main.open_legal_dialog(self))
        f_row.addWidget(self.legal_hub_btn)

        self.wakfu_cgu_btn = _bind_i18n(
            QPushButton(tr("legal_btn_wakfu_cgu")), "legal_btn_wakfu_cgu"
        )
        self.wakfu_cgu_btn.setCursor(Qt.PointingHandCursor)
        self.wakfu_cgu_btn.setStyleSheet(link_css)
        self.wakfu_cgu_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["wakfu_cgu"])
        )
        f_row.addWidget(self.wakfu_cgu_btn)

        self.ankama_cgu_btn = _bind_i18n(
            QPushButton(tr("legal_btn_ankama_cgu")), "legal_btn_ankama_cgu"
        )
        self.ankama_cgu_btn.setCursor(Qt.PointingHandCursor)
        self.ankama_cgu_btn.setStyleSheet(link_css)
        self.ankama_cgu_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["ankama_cgu"])
        )
        f_row.addWidget(self.ankama_cgu_btn)

        self.quit_btn = _bind_i18n(QPushButton(tr("tool_quit")), "tool_quit")
        self.quit_btn.setFixedHeight(22)
        self.quit_btn.setCursor(Qt.PointingHandCursor)
        self.quit_btn.setStyleSheet(_WAKFU_BTN_HERO_DANGER)
        q_pm = load_game_qpixmap("close", 9, "#fad8d8")
        if q_pm is not None and not q_pm.isNull():
            self.quit_btn.setIcon(QIcon(q_pm))
            self.quit_btn.setIconSize(q_pm.size())
        self.quit_btn.clicked.connect(self.main.quit_app)
        f_row.addWidget(self.quit_btn)
        self.content_layout.addWidget(foot_bar)

        self.hub_tabs.set_current(0, animate=False, emit=False)
        self.apply_saved_geometry(main.cfg.get("hub_window"), (940, 500))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.clamp_to_visible_screen()

    def _build_legal_card(self) -> QFrame:
        card = QFrame()
        card.setStyleSheet(_PANEL_QSS)
        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(8, 7, 8, 7)
        vbox.setSpacing(6)
        vbox.addWidget(_make_section_header("legal_sec_official", "book", "#e8d189"))

        grid = QGridLayout()
        grid.setSpacing(5)
        specs = (
            ("legal_btn_krosmolens", "book", lambda: self.main.open_legal_dialog(self)),
            ("legal_btn_wakfu_cgu", "flag", lambda: open_external_url(get_official_legal_urls()["wakfu_cgu"])),
            ("legal_btn_ankama_cgu", "compass", lambda: open_external_url(get_official_legal_urls()["ankama_cgu"])),
            ("legal_btn_ankama_takedown", "bell", lambda: open_external_url(get_official_legal_urls()["ankama_takedown"])),
            ("legal_btn_ankama_email", "chat", lambda: open_external_url(get_official_legal_urls()["ankama_takedown_email"])),
            ("legal_btn_ankama_legal", "history", lambda: open_external_url(get_official_legal_urls()["wakfu_legal"])),
            ("legal_btn_privacy", "lock", lambda: open_external_url(get_official_legal_urls()["ankama_privacy"])),
        )
        for idx, (k, ico, cb) in enumerate(specs):
            b = _bind_i18n(QPushButton(tr(k)), k)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(_WAKFU_BTN_HERO_GOLD if idx == 0 else _WAKFU_PILL_OFF)
            pm = load_game_qpixmap(ico, 11, "#e8d189")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
            b.clicked.connect(cb)
            grid.addWidget(b, idx // 3, idx % 3)
        vbox.addLayout(grid)
        return card

    def _build_category_card(
        self,
        title_key: str,
        icon_name: str | None,
        items: list[tuple[str, str]],
    ) -> QFrame:
        card = QFrame()
        card.setStyleSheet(_PANEL_QSS)
        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(7, 6, 7, 6)
        vbox.setSpacing(3)

        hdr = QHBoxLayout()
        hdr.setSpacing(5)
        if icon_name:
            pm = load_game_qpixmap(icon_name, 13, "#e8d189")
            if pm is not None and not pm.isNull():
                il = QLabel()
                il.setPixmap(pm)
                il.setFixedSize(13, 13)
                il.setStyleSheet("background: transparent; border: none;")
                hdr.addWidget(il)
        t_lbl = QLabel(tr(title_key) if has_key(title_key) else title_key)
        if has_key(title_key):
            _bind_i18n(t_lbl, title_key)
        t_lbl.setStyleSheet(
            "color: #f4ecd7; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(t_lbl, 1)
        vbox.addLayout(hdr)

        for kind, fallback_lbl in items:
            mkey = _MOD_I18N_KEYS.get(kind, "")
            btn = QPushButton(tr(mkey) if mkey else fallback_lbl)
            if mkey:
                _bind_i18n(btn, mkey)
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, k=kind: self.main.toggle_panel_kind(k))
            self._toggle_btns[kind] = btn
            vbox.addWidget(btn)
        vbox.addStretch()
        return card

    def _build_tools_card(self) -> QFrame:
        card = QFrame()
        card.setStyleSheet(_PANEL_QSS)
        row2 = QGridLayout(card)
        row2.setContentsMargins(7, 6, 7, 6)
        row2.setSpacing(5)

        tool_css = (
            "QPushButton { background: #262a32; color: #eae4d5; border: 1px solid #484e5a; "
            "border-radius: 4px; font-size: 10px; font-weight: bold; padding: 5px 8px; }"
            "QPushButton:hover { background: #3b362c; border-color: #e8d189; color: #ffffff; }"
        )
        specs = (
            ("tool_metrics", "plus", self._spawn_custom_dialog),
            ("tool_note", "edit", lambda: self.main._spawn_panel({"kind": "note", "title": tr("note_default_title"), "text": ""})),
            ("tool_alerts_cfg", "cog", self.main._open_alert_config),
            ("tool_json", "book", self.main._export_json),
            ("tool_csv", "collect", self.main._export_csv),
            ("btn_clear_history", "history", lambda: self.main._open_clear_history_dialog(self)),
            ("narrator_title", "sword", lambda: self.main.toggle_panel_kind("narrator")),
            ("tool_voices_folder", "bell", self.main.open_voices_folder),
        )
        for idx, (key, ico, cb) in enumerate(specs):
            b = _bind_i18n(QPushButton(tr(key)), key)
            b.setStyleSheet(tool_css)
            b.setCursor(Qt.PointingHandCursor)
            pm = load_game_qpixmap(ico, 11, "#dfd6c1")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
            b.clicked.connect(cb)
            row2.addWidget(b, idx // 4, idx % 4)
        return card

    def _spawn_custom_dialog(self) -> None:
        dlg = CustomPanelDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            self.main._spawn_panel(
                {
                    "kind": "custom",
                    "title": dlg.panel_title(),
                    "metrics": dlg.selected_metrics(),
                }
            )

    def _save_hub_geom(self, geom: dict[str, int]) -> None:
        self.main.cfg["hub_window"] = geom
        save_config(self.main.cfg_path, self.main.cfg)

    def refresh(self) -> None:
        self.showcase.refresh()
        state = self.main.state
        cur_lang = get_language()
        dkey = str(self.main.cfg.get("hub_dofus", "emeraude"))
        if dkey not in {d[0] for d in DOFUS_CATALOG}:
            dkey = "emeraude"
        d_name = dofus_label(dkey)
        st_txt = (
            tr("status_placement")
            if (state.in_fight and state.current_fight and state.current_fight.placement_phase)
            else (
                tr("status_combat")
                if state.in_fight
                else (tr("status_awaiting_pj") if state.awaiting_character else tr("status_exploration"))
            )
        )

        self.header_title_lbl.setText(tr("hub_title"))
        self.window_mode_btn.setText(tr("btn_window_mode"))
        self.window_mode_btn.setToolTip(f"{tr('btn_window_mode_sub')}\n{tr('btn_window_tip')}")
        self.main_toggle_btn.setText(
            tr("preset_dock_hide") if self.main.isVisible() else tr("preset_dock_show")
        )

        for lc, lb in self._lang_btns.items():
            is_cur = lc == cur_lang
            if lb.isChecked() != is_cur:
                lb.setChecked(is_cur)
            lb.setStyleSheet(
                "QPushButton { background: rgba(108, 96, 72, 220); color: #fff6dc; "
                "border: 1px solid #e8d189; border-radius: 4px; font-size: 9px; font-weight: bold; padding: 1px 4px; }"
                if is_cur
                else "QPushButton { background: #1c2027; color: #9ea5b0; "
                "border: 1px solid #2e343e; border-radius: 4px; font-size: 9px; padding: 1px 4px; }"
                "QPushButton:hover { border-color: #9e8e68; color: #f6efe0; }"
            )

        open_kinds = {
            w.kind
            for w in self.main.child_windows.values()
            if isinstance(w, DetachedModuleWindow)
        }
        for kind, btn in self._toggle_btns.items():
            active = kind in open_kinds
            if btn.isChecked() != active:
                btn.setChecked(active)
            fbtn = self._featured_btns.get(kind)
            if fbtn is not None:
                fbtn.set_active_visual(active)
            else:
                btn.setStyleSheet(_WAKFU_PILL_ON if active else _WAKFU_PILL_OFF)

        transp_on = bool(self.main.cfg.get("transparent_widgets", False))
        if self.transparent_btn.isChecked() != transp_on:
            self.transparent_btn.setChecked(transp_on)
        self.transparent_btn.setStyleSheet(_WAKFU_PILL_ON if transp_on else _WAKFU_PILL_OFF)

        ghost_on = bool(self.main.cfg.get("click_through_locked", False))
        if self.click_through_btn.isChecked() != ghost_on:
            self.click_through_btn.setChecked(ghost_on)
        self.click_through_btn.setStyleSheet(_WAKFU_PILL_ON if ghost_on else _WAKFU_PILL_OFF)

        self.mini_lbl.setText(
            f'<b style="color:#f2ead9;">{html.escape(d_name)}</b>'
            f'<span style="color:#586770;"> · </span>'
            f'<span style="color:#7ad4e4;">{html.escape(tr("active_widgets_n", n=len(self.main.child_windows)))}</span>'
            f'<span style="color:#586770;"> · </span>'
            f'<span style="color:#b8c4c9;">{html.escape(st_txt)}</span>'
        )
        self._sync_collapsed_height()

    def closeEvent(self, event) -> None:
        if not self._closing_app:
            self._emit_geometry()
            event.ignore()
            self.hide()
            if not self.main.isVisible() and not self.main.child_windows and not self.main.orb_window.isVisible():
                self.main.orb_window.show()
            return
        super().closeEvent(event)


class _DockTabProxy:
    """Lightweight compatibility controller mapping a module key to either a Dock tab or top-strip widget."""

    def __init__(
        self,
        module_key: str,
        title: str,
        widget: QWidget,
        tab_bar: _WakfuAnimatedTabBar | None = None,
        tab_index: int = -1,
        on_focus: Callable[[str], None] | None = None,
    ) -> None:
        self.module_key = module_key
        self._widget = widget
        self._tab_bar = tab_bar
        self._tab_index = tab_index
        self._on_focus = on_focus
        self.title_lbl = QLabel(title)

    def set_title(self, text: str) -> None:
        self.title_lbl.setText(text)
        if self._tab_bar is not None and self._tab_index >= 0:
            self._tab_bar.set_tab_text(self._tab_index, text)

    def set_preview(self, html_text: str) -> None:
        if self._tab_bar is not None and self._tab_index >= 0:
            self._tab_bar.button(self._tab_index).setToolTip(html_text)
        else:
            self._widget.setToolTip(html_text)

    def isVisible(self) -> bool:
        if self._tab_bar is not None and self._tab_index >= 0:
            return not self._tab_bar.button(self._tab_index).isHidden()
        return not self._widget.isHidden()

    def setVisible(self, visible: bool) -> None:
        if self._tab_bar is not None and self._tab_index >= 0:
            self._tab_bar.set_tab_visible(self._tab_index, visible)
        else:
            self._widget.setVisible(visible)

    def is_expanded(self) -> bool:
        if self._tab_bar is not None and self._tab_index >= 0:
            return self._tab_bar.current_index() == self._tab_index and self.isVisible()
        return self._widget.isVisible()

    def set_expanded(self, expanded: bool) -> None:
        if expanded and self._on_focus is not None:
            self._on_focus(self.module_key)


class OverlayWindow(WakfuWindow):
    """Main resizable Wakfu-styled read-only overlay and panel coordinator."""

    def __init__(
        self,
        base_dir: Path | None = None,
        log_path: Path | None = None,
        enable_audio: bool = True,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent
        self.cfg_path, self.cfg = ensure_defaults(self.base_dir)
        set_i18n_language(str(self.cfg.get("language", "es")))

        cfg_log = str(self.cfg.get("log_path", "")).strip()
        resolved_log = (
            Path(log_path)
            if log_path
            else (Path(cfg_log) if cfg_log else default_log_path())
        )

        self.history_path = self.base_dir / "history.json"
        self.state = WakfuState()
        self.state.configure_alerts(
            list(self.cfg.get("alert_keywords", [])),
            bool(self.cfg.get("alert_on_private", True)),
            friend_watchlist=list(self.cfg.get("friend_watchlist", [])),
        )
        self.state.configure_state_rules(dict(self.cfg.get("state_rules", {})))
        self.state.active_build_tag = str(self.cfg.get("active_build_tag", "") or "")
        self.tailer = LogTailer(resolved_log)
        self.tailer.bootstrap(self.state)
        self.state.load_history_store(load_persisted_history(self.history_path))

        self._enable_audio = bool(enable_audio)
        self._rendered_version: int = -1
        self._last_active_fight_obj: FightStats | None = (
            self.state.current_fight if self.state.in_fight else None
        )
        self.child_windows: dict[str, WakfuWindow] = {}
        self.module_cards: dict[str, _DockTabProxy] = {}
        self.stopwatch = DungeonStopwatch(
            auto_start=bool(self.cfg.get("dungeon_timer_auto", True))
        )
        self._last_alert_seq: int = self.state.alert_seq
        self._last_state_expire_seq: int = self.state.state_expire_seq
        self._unread_alerts: int = 0
        self._quitting_app: bool = False
        self._hub_dofus_sig: str | None = None
        self.dashboard_window: Any = None
        self._last_recorded_fight_num: int = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self._last_pb_fight_num: int | None = None
        self._last_char_switch_seq: int = self.state.character_switch_seq
        self.narrator = NarratorEngine(self.base_dir)
        self.narrator.last_event_seq = self.state.combat_event_seq
        self.narrator_toast = NarratorToastWindow()
        self.pill_hud = PillHudWindow()

        super().__init__(
            title=tr("waiting_log"),
            min_size=(300, 260),
            opacity=float(self.cfg.get("opacity", 0.92)),
            on_geometry_changed=self._save_main_geometry,
            snap_provider=lambda: self._sibling_rects_for(self),
        )

        self._build_main_body()
        self.apply_saved_geometry(self.cfg.get("window"), (720, 405), (24, 24))
        self.orb_window = DofusOrbWindow(self)
        self.hub_window = WakfuHubWindow(self)
        self._restore_saved_panels()
        self._sync_dock_visibility()
        if bool(self.cfg.get("transparent_widgets", False)):
            self.set_transparent_mode(True)
        if bool(self.cfg.get("click_through_locked", False)):
            self.set_click_through_when_locked(True)

        self._apply_app_icon()
        self._refresh_ui()

        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self.tick)
        self._timer.start()

    def _apply_app_icon(self) -> None:
        dkey = str(self.cfg.get("hub_dofus", "emeraude"))
        pm = load_dofus_qpixmap(dkey, 64)
        if pm is not None and not pm.isNull():
            ico = QIcon(pm)
            app = QApplication.instance()
            if app is not None:
                app.setWindowIcon(ico)
            self.setWindowIcon(ico)
            if hasattr(self, "hub_window"):
                self.hub_window.setWindowIcon(ico)
            if self.dashboard_window is not None:
                self.dashboard_window.setWindowIcon(ico)

    def _build_main_body(self) -> None:
        self.hub_btn = _bind_i18n(QPushButton(), tip_key="tip_hub_btn")
        self.hub_btn.setFixedSize(21, 21)
        self.hub_btn.setStyleSheet(_HDR_BTN_QSS)
        self.hub_btn.clicked.connect(self.toggle_hub)
        self.add_header_left(self.hub_btn)

        self.status_pill = QLabel(tr("status_exploration_short"))
        self.header_layout.insertWidget(1, self.status_pill)

        self.close_btn.clicked.disconnect()
        self.close_btn.clicked.connect(self._on_main_close_clicked)

        self.alert_btn = _bind_i18n(QPushButton("🔔"), tip_key="tip_alerts_btn")
        self.alert_btn.setFixedHeight(21)
        self.alert_btn.setMinimumWidth(21)
        self.alert_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.alert_btn, "bell", "🔔", 11)
        self.alert_btn.clicked.connect(self._open_alerts_window)
        self.add_header_button(self.alert_btn)

        self.add_panel_btn = _bind_i18n(QPushButton("+"), tip_key="sec_micro_widgets")
        self.add_panel_btn.setFixedSize(21, 21)
        self.add_panel_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.add_panel_btn, "plus", "+", 11)
        self.add_panel_btn.clicked.connect(self._open_add_menu)
        self.add_header_button(self.add_panel_btn)

        self.reset_btn = _bind_i18n(QPushButton("↺"), tip_key="tool_reset_pj")
        self.reset_btn.setFixedSize(21, 21)
        self.reset_btn.setStyleSheet(_HDR_BTN_QSS)
        _apply_game_icon(self.reset_btn, "reset", "↺", 11)
        self.reset_btn.clicked.connect(self._reset_session)
        self.add_header_button(self.reset_btn)

        # Compatibility aliases
        self.player_lbl = self.header_title_lbl

        self.mini_banner = CharacterBanner(
            self.cfg,
            self.cfg_path,
            self.base_dir,
            compact=True,
        )
        self.set_mini_banner(self.mini_banner)

        # Instantiate live module widgets hosted inside the 16:9 Horizontal Tabbed Overlay Dock
        self.char_banner = CharacterBanner(
            self.cfg,
            self.cfg_path,
            self.base_dir,
            on_art_changed=self._on_external_refresh,
            compact=True,
        )
        self.char_banner.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

        self.timer_strip = TimerStripWidget(
            self.stopwatch,
            self._toggle_dungeon_timer,
            self._reset_dungeon_timer,
            self._set_dungeon_auto,
        )
        self.timer_strip.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

        self.combat_detail = FightDetailView(show_session_compare=True, landscape=True)

        self.states_view = StatesView(
            scope="all",
            on_edit_rule=self._edit_state_rule,
            on_toggle_sound=self._toggle_state_expire_sound,
        )

        self.session_view = SessionTabView(self._export_json, self._export_csv)
        self.global_session_view = GlobalSessionView(
            on_select_character=self.select_character_profile,
            on_reset_global=self.reset_global_session,
        )

        self.loot_view = LootView()
        self.party_view = PartyView()
        self.splits_view = SplitsView(self._save_dungeon_split, self._delete_record)
        self.history_view = HistoryView(
            on_clear_history=lambda: self._open_clear_history_dialog(self),
            on_export_json=self._export_json,
            on_export_csv=self._export_csv,
        )
        self.history_stack = self.history_view
        self.history_list_layout = self.history_view.list_layout
        self.history_detail_view = self.history_view.detail_view

        self._sub_lookup = {
            _CAT_I18N_KEYS.get(item_key, item_key): (children if isinstance(children, list) else None)
            for item_key, _ico, children in DETACH_TREE
        }
        self._cat_key_map = {
            "art": "cat_art",
            "timer": "cat_timer",
            "combat": "cat_combat",
            "states": "cat_states",
            "session": "cat_session",
        }

        # 1. Compact Horizontal Top Strip (Character Banner + Dungeon/Combat Timer side-by-side)
        self._top_strip_widget = QWidget()
        self._top_strip_widget.setStyleSheet("background: transparent;")
        top_strip = QHBoxLayout(self._top_strip_widget)
        top_strip.setContentsMargins(0, 0, 0, 0)
        top_strip.setSpacing(6)
        top_strip.addWidget(self.char_banner, 1)
        top_strip.addWidget(self.timer_strip, 1)
        self.content_layout.addWidget(self._top_strip_widget)

        self.module_cards["art"] = _DockTabProxy("art", tr("cat_art"), self.char_banner)
        self.module_cards["timer"] = _DockTabProxy("timer", tr("cat_timer"), self.timer_strip)

        # 2. Horizontal Animated Wakfu Tab Bar (scroll-wrapped so Dock shrinks cleanly down to 300px)
        tab_strip_row = QHBoxLayout()
        tab_strip_row.setContentsMargins(0, 0, 0, 0)
        tab_strip_row.setSpacing(4)

        self.dock_stack = _WakfuAnimatedStack()
        self.dock_tabs = _WakfuAnimatedTabBar(self._on_dock_tab_changed, compact=True)

        self._dock_tab_scroll = QScrollArea()
        self._dock_tab_scroll.setWidgetResizable(True)
        self._dock_tab_scroll.setFixedHeight(32)
        self._dock_tab_scroll.setMinimumWidth(140)
        self._dock_tab_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._dock_tab_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._dock_tab_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._dock_tab_scroll.setWidget(self.dock_tabs)
        tab_strip_row.addWidget(self._dock_tab_scroll, 1)

        action_css = (
            "QPushButton { background: #242830; color: #e8dfc6; border: 1px solid #484e5a; "
            "border-radius: 4px; font-size: 10px; font-weight: bold; padding: 0px 5px; }"
            "QPushButton:hover { background: #463f32; border-color: #e8d189; color: #ffffff; }"
        )
        self.dock_sub_btn = _bind_i18n(QPushButton("⋯"), tip_key="dock_sub_tip")
        self.dock_sub_btn.setFixedSize(24, 28)
        self.dock_sub_btn.setCursor(Qt.PointingHandCursor)
        self.dock_sub_btn.setStyleSheet(action_css)
        self.dock_sub_btn.clicked.connect(self._open_active_tab_sub_menu)
        tab_strip_row.addWidget(self.dock_sub_btn)

        self.dock_undock_btn = _bind_i18n(QPushButton("↗"), tip_key="dock_undock_tip")
        self.dock_undock_btn.setFixedSize(24, 28)
        self.dock_undock_btn.setCursor(Qt.PointingHandCursor)
        self.dock_undock_btn.setStyleSheet(action_css)
        self.dock_undock_btn.clicked.connect(self._undock_active_dock_tab)
        tab_strip_row.addWidget(self.dock_undock_btn)
        self.content_layout.addLayout(tab_strip_row)

        def _wrap_scroll(w: QWidget) -> _FitWidthScrollArea:
            sa = _FitWidthScrollArea()
            sa.setWidgetResizable(True)
            sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sa.setStyleSheet(_SCROLLBAR_QSS)
            sa.setWidget(w)
            return sa

        tab_specs: list[tuple[str, str, str, QWidget, bool]] = [
            ("combat", tr("cat_combat"), "battle", self.combat_detail, True),
            ("session", tr("cat_session"), "timeline", self.session_view, True),
            ("global_session", tr("mod_global_session"), "compass", self.global_session_view, False),
            ("states", tr("cat_states"), "spell", self.states_view, False),
            ("loot", tr("mod_loot"), "collect", self.loot_view, False),
            ("party", tr("mod_party"), "flag", self.party_view, False),
            ("splits", tr("mod_splits"), "trophy", self.splits_view, False),
            ("history", f"{tr('tab_history')} (0)", "history", self.history_view, False),
        ]
        self._dock_tab_keys: list[str] = []
        for idx, (key, title, ico, widget, needs_scroll) in enumerate(tab_specs):
            self.dock_tabs.add_tab(key, ico, title)
            page = _wrap_scroll(widget) if needs_scroll else widget
            self.dock_stack.addWidget(page)
            self._dock_tab_keys.append(key)
            self.module_cards[key] = _DockTabProxy(
                key,
                title,
                page,
                tab_bar=self.dock_tabs,
                tab_index=idx,
                on_focus=self.focus_module,
            )
            if key == "combat":
                self.dock_scroll = page  # compatibility reference

        self.dock_tabs.add_stretch()
        self.dock_tabs.set_current(0, animate=False, emit=True)
        self.content_layout.addWidget(self.dock_stack, 1)

        # Redock footer bar (appears automatically when one or more modules are floating)
        self.redock_bar = QFrame()
        self.redock_bar.setStyleSheet(
            "QFrame { background: rgba(44, 40, 33, 225); border: 1px solid #6e634c; border-radius: 5px; }"
        )
        rrow = QHBoxLayout(self.redock_bar)
        rrow.setContentsMargins(7, 4, 5, 4)
        rrow.setSpacing(6)
        self.redock_lbl = QLabel(tr("undocked_many", n=0))
        self.redock_lbl.setStyleSheet(
            "color: #efe5cc; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        rrow.addWidget(self.redock_lbl, 1)
        redock_btn = _bind_i18n(QPushButton(tr("redock_all")), "redock_all")
        redock_btn.setCursor(Qt.PointingHandCursor)
        redock_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        redock_btn.clicked.connect(self.dock_all_modules)
        rrow.addWidget(redock_btn)
        self.redock_bar.setVisible(False)
        self.content_layout.addWidget(self.redock_bar)

    def _on_dock_tab_changed(self, idx: int) -> None:
        self.dock_stack.switch_to(idx, animate=True)
        key = self.dock_tabs.current_key()
        subs = self._sub_lookup.get(self._cat_key_map.get(key, key))
        self.dock_sub_btn.setVisible(bool(subs))

    def _undock_active_dock_tab(self) -> None:
        key = self.dock_tabs.current_key()
        if key:
            self.undock_module(key)

    def _open_active_tab_sub_menu(self) -> None:
        key = self.dock_tabs.current_key()
        subs = self._sub_lookup.get(self._cat_key_map.get(key, key))
        if not subs:
            return
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_QSS)
        actions: dict[QAction, str] = {}
        for sk, fallback_lbl in subs:
            act = menu.addAction(localized_module_title(sk, fallback_lbl))
            actions[act] = sk
        chosen = menu.exec_(
            self.dock_sub_btn.mapToGlobal(QPoint(0, self.dock_sub_btn.height()))
        )
        if chosen in actions:
            self._spawn_panel({"kind": actions[chosen]})

    def _save_main_geometry(self, geom: dict[str, int]) -> None:
        self.cfg["window"] = geom
        save_config(self.cfg_path, self.cfg)

    def _update_header_status(self, in_fight: bool, placement: bool = False) -> None:
        if in_fight and placement:
            self.status_pill.setText(tr("status_placement_short"))
            self.status_pill.setStyleSheet(
                "background: rgba(216, 179, 90, 0.22); color: #f2dc7e; "
                "border: 1px solid #d8b35a; border-radius: 4px; "
                "padding: 2px 6px; font-size: 10px; font-weight: bold;"
            )
        elif in_fight:
            self.status_pill.setText(tr("status_combat_short"))
            self.status_pill.setStyleSheet(
                "background: rgba(224, 108, 83, 0.25); color: #ffb9aa; "
                "border: 1px solid #e06c53; border-radius: 4px; "
                "padding: 2px 6px; font-size: 10px; font-weight: bold;"
            )
        else:
            self.status_pill.setText(tr("status_exploration_short"))
            self.status_pill.setStyleSheet(
                "background: rgba(15, 42, 47, 0.65); color: #e8dfc6; "
                "border: 1px solid #358c96; border-radius: 4px; "
                "padding: 2px 6px; font-size: 10px; font-weight: bold;"
            )

    def _sibling_rects_for(self, exclude_win: QWidget) -> list[QRect]:
        """Return screen rectangles of all other visible overlay/widget windows for snapping."""
        rects: list[QRect] = []
        candidates: list[QWidget] = [self]
        if hasattr(self, "hub_window"):
            candidates.append(self.hub_window)
        candidates.extend(self.child_windows.values())
        for w in candidates:
            if w is not exclude_win and w.isVisible():
                rects.append(w.geometry())
        return rects

    def focus_module(self, kind: str) -> None:
        """Select a docked module tab (or raise it if undocked)."""
        key = _DOCK_PARENT_MAP.get(kind, kind)
        if key in self.cfg.get("undocked_modules", []):
            for cw in self.child_windows.values():
                if isinstance(cw, DetachedModuleWindow) and cw.kind == key:
                    cw.raise_()
                    return
        idx = self.dock_tabs.index_of_key(key)
        if idx >= 0 and self.module_cards[key].isVisible():
            self.dock_tabs.set_current(idx, animate=True, emit=True)

    def _sync_dock_visibility(self) -> None:
        if not hasattr(self, "module_cards"):
            return
        undocked = set(self.cfg.get("undocked_modules", []))
        show_flags = {
            "art": bool(self.cfg.get("show_art_banner", True)),
            "timer": bool(self.cfg.get("show_timer_strip", True)),
        }
        for key, card in self.module_cards.items():
            card.setVisible((key not in undocked) and show_flags.get(key, True))
        if hasattr(self, "_top_strip_widget"):
            art_on = ("art" not in undocked) and show_flags["art"]
            tmr_on = ("timer" not in undocked) and show_flags["timer"]
            self._top_strip_widget.setVisible(art_on or tmr_on)
        if hasattr(self, "dock_tabs"):
            cur_k = self.dock_tabs.current_key()
            if cur_k in undocked:
                for i, k in enumerate(self._dock_tab_keys):
                    if k not in undocked:
                        self.dock_tabs.set_current(i, animate=False, emit=True)
                        break
        if hasattr(self, "redock_bar"):
            n_undocked = len([m for m in undocked if m in self.module_cards])
            self.redock_bar.setVisible(n_undocked > 0)
            self.redock_lbl.setText(
                tr("undocked_one") if n_undocked == 1 else tr("undocked_many", n=n_undocked)
            )
        if self._transparent_mode:
            self._apply_transparent_children()

    def set_transparent_widgets(self, enabled: bool) -> None:
        """Toggle transparent/borderless HUD mode across main dock and all floating widgets."""
        flag = bool(enabled)
        self.cfg["transparent_widgets"] = flag
        save_config(self.cfg_path, self.cfg)
        self.set_transparent_mode(flag)
        for win in self.child_windows.values():
            win.set_transparent_mode(flag)
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()

    def set_click_through_locked(self, enabled: bool) -> None:
        """Toggle pass-through ghost input on locked HUD widgets (never HUB, Orb, or Dashboard)."""
        flag = bool(enabled)
        self.cfg["click_through_locked"] = flag
        save_config(self.cfg_path, self.cfg)
        self.set_click_through_when_locked(flag)
        for win in self.child_windows.values():
            win.set_click_through_when_locked(flag)
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()

    def unlock_all_widgets(self) -> None:
        """Unlock every HUD widget and immediately clear ghost click-through mode."""
        self.set_locked(False)
        for win in self.child_windows.values():
            win.set_locked(False)
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()

    def _record_fight_split(self, fight: FightStats) -> None:
        key = fight.split_key()
        if fight.player_ko or not key:
            return
        dur = round(float(fight.duration()), 2)
        if self.stopwatch.running:
            self.stopwatch.record_room_clear(
                fight.enemy_summary(), dur, fight_num=fight.number
            )
        recs = self.cfg.setdefault("records", {})
        cur = recs.get(key)
        p_name, p_bid = fight.primary_enemy()
        if not isinstance(cur, dict) or cur.get("best_s") is None:
            recs[key] = {
                "kind": "fight",
                "label": fight.enemy_summary(),
                "best_s": dur,
                "runs": 1,
                "primary_enemy": p_name,
                "breed_id": p_bid,
            }
            self._last_pb_fight_num = fight.number
        else:
            cur["runs"] = int(cur.get("runs", 0)) + 1
            cur["label"] = fight.enemy_summary()
            cur["primary_enemy"] = p_name
            if p_bid is not None:
                cur["breed_id"] = p_bid
            if dur < float(cur["best_s"]):
                cur["best_s"] = dur
                self._last_pb_fight_num = fight.number
                pb_beat = self.narrator.trigger_pb_record(dur, time.monotonic())
                if pb_beat is not None:
                    self._deliver_narration_beat(pb_beat)
        save_config(self.cfg_path, self.cfg)

    def available_screen_entries(self) -> list[tuple[int, str]]:
        """List all connected monitors with human-readable labels for multi-screen alert targeting."""
        screens = QApplication.screens()
        out: list[tuple[int, str]] = []
        for idx, scr in enumerate(screens):
            if scr is None:
                continue
            g = scr.geometry()
            out.append(
                (idx, tr("narrator_screen_fmt", idx=idx + 1, w=g.width(), h=g.height()))
            )
        if not out:
            out.append((0, tr("narrator_screen_fmt", idx=1, w=1280, h=720)))
        return out

    def toggle_narrator_voice(self) -> None:
        """Toggle local Option-A voice clip playback (subtitles stay active)."""
        cur = bool(self.cfg.get("narrator_voice_enabled", True))
        self.cfg["narrator_voice_enabled"] = not cur
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_narrator_voice_fx(self, fx_preset: str) -> None:
        """Set non-destructive real-time DSP voice effect preset ('none', 'arena', 'deep', 'bass', 'echo', 'titan', 'radio')."""
        fx = str(fx_preset or "none").strip().lower()
        self.cfg["narrator_voice_fx"] = fx if fx in VALID_VOICE_FX else "none"
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_narrator_popup_enabled(self, enabled: bool) -> None:
        """Toggle independent multi-monitor narrator alert toasts (works in Full-Window & Overlay)."""
        flag = bool(enabled)
        self.cfg["narrator_popup_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.narrator_toast.hide()
        self._refresh_ui()

    def set_narrator_screen_index(self, screen_index: int) -> None:
        """Choose which monitor displays narrator alerts, independent of DashboardWindow location."""
        self.cfg["narrator_screen_index"] = max(0, int(screen_index))
        save_config(self.cfg_path, self.cfg)
        if self.narrator_toast.isVisible():
            self.narrator_toast.position_on_screen(
                int(self.cfg.get("narrator_screen_index", 0)),
                str(self.cfg.get("narrator_popup_position", "top")),
            )

    def set_narrator_popup_position(self, position: str) -> None:
        """Switch floating narrator alert anchor ('top', 'top_left', 'top_right', 'bottom')."""
        raw = str(position).lower()
        pos = raw if raw in NarratorToastWindow.VALID_POSITIONS else "top"
        self.cfg["narrator_popup_position"] = pos
        save_config(self.cfg_path, self.cfg)
        if self.narrator_toast.isVisible():
            self.narrator_toast.position_on_screen(
                int(self.cfg.get("narrator_screen_index", 0)), pos
            )
        self._refresh_ui()

    def trigger_test_narration(self) -> NarrationBeat:
        """Fire a sample flat milestone notice on the chosen monitor to verify setup."""
        now = time.monotonic()
        wav = self.narrator.resolve_voice_clip("best_crit", spell="Hidrólisis", element="Agua")
        if wav is None:
            wav = self.narrator.resolve_voice_clip("first_blood")
        if wav is None:
            ev_dir = self.base_dir / "voices" / "events"
            if ev_dir.is_dir():
                wavs = sorted(ev_dir.glob("*.wav"))
                if wavs:
                    wav = wavs[0]
        actor = self.state.player_name or tr("adventurer")
        from narrator import _TEMPLATES_I18N

        cur_lang = get_language()
        tpl = _TEMPLATES_I18N.get(cur_lang, _TEMPLATES_I18N["es"]).get(
            "best_crit", "MEJOR CRÍTICO · {actor} · {daño} ({hechizo})"
        )
        s_vars = {
            "actor": actor,
            "enemigo": monster_display_name("General crujidor", lang=cur_lang),
            "hechizo": spell_display_name("Hidrólisis", lang=cur_lang),
            "daño": "2.170",
            "elemento": tr_element("Agua"),
            "aliado": "AllyOne",
            "turno": "1",
            "n": "1",
            "tiempo": "0:00",
            "reto": "",
        }
        beat = NarrationBeat(
            category="best_crit",
            priority=0,
            subtitle=tpl.format(**s_vars),
            detail_chip="",
            accent="#ffd85c",
            voice_path=wav,
            wall=now,
            subtitle_html=build_rich_subtitle_html(tpl, s_vars, "#ffd85c", element="Agua"),
            icon_name="crit",
        )
        self.narrator.last_beat = beat
        self._deliver_narration_beat(beat, force_popup=True)
        return beat

    def open_voices_folder(self) -> None:
        """Ensure voices/ subfolders + localized VOICE_SCRIPT*.md exist and open voices/ in OS explorer."""
        root = ensure_voice_folders(self.base_dir)
        for lang, name in (("es", "VOICE_SCRIPT.es.md"), ("en", "VOICE_SCRIPT.md"), ("fr", "VOICE_SCRIPT.fr.md"), ("pt", "VOICE_SCRIPT.pt.md")):
            script_path = root / name
            text = generate_voice_script_markdown(lang)
            # Generated doc: refresh when stale so it always matches the shipped announcer catalog.
            if not script_path.is_file() or script_path.read_text(encoding="utf-8") != text:
                script_path.write_text(text, encoding="utf-8")
        open_external_url(str(root))

    def _on_pill_vip_event(self) -> None:
        if self._enable_audio and bool(self.cfg.get("pills_vip_sound", True)):
            play_vip_loot_chime(
                volume=max(0.18, float(self.cfg.get("volume", 0.45)) * 0.65)
            )

    def _sync_pill_hud(self, now_wall: float | None = None) -> None:
        self.pill_hud.sync_from_state(
            self.state,
            enabled=bool(self.cfg.get("pills_enabled", True)),
            behavior=str(self.cfg.get("pills_behavior", "reactive")),
            metrics=list(self.cfg.get("pills_metrics", [])),
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            now_wall=time.monotonic() if now_wall is None else now_wall,
            stopwatch=self.stopwatch,
            records=self.cfg.get("records", {}),
            position=str(self.cfg.get("pills_position", "left")),
            min_rarity=str(self.cfg.get("pills_min_rarity", "all")),
            hold_in_combat=bool(self.cfg.get("pills_hold_in_combat", True)),
            only_when_wakfu_focused=bool(self.cfg.get("pills_only_when_wakfu_focused", False)),
            ranking_only_self=bool(self.cfg.get("pills_ranking_only_self", False)),
            on_vip_event=self._on_pill_vip_event,
        )

    def set_pills_enabled(self, enabled: bool) -> None:
        """Enable or disable the independent floating cards HUD."""
        flag = bool(enabled)
        self.cfg["pills_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.pill_hud.hide()
        self._refresh_ui()

    def set_pills_behavior(self, behavior: str) -> None:
        """Switch floating cards between 'reactive' and 'combat_fixed'."""
        beh = "combat_fixed" if str(behavior) == "combat_fixed" else "reactive"
        self.cfg["pills_behavior"] = beh
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def set_pills_screen_index(self, screen_index: int) -> None:
        """Choose which monitor shows the floating cards HUD."""
        self.cfg["pills_screen_index"] = max(0, int(screen_index))
        save_config(self.cfg_path, self.cfg)
        if self.pill_hud.isVisible():
            self.pill_hud.position_on_screen(
                int(self.cfg["pills_screen_index"]),
                position=str(self.cfg.get("pills_position", "left")),
            )

    def set_pills_position(self, position: str) -> None:
        """Choose screen corner ('bottom_right' | 'top_right' | 'bottom_left' | 'left')."""
        pos = position if position in ("bottom_right", "top_right", "bottom_left", "left") else "left"
        self.cfg["pills_position"] = pos
        save_config(self.cfg_path, self.cfg)
        if self.pill_hud.isVisible():
            self.pill_hud.position_on_screen(
                int(self.cfg.get("pills_screen_index", 0)), position=pos
            )
        self._refresh_ui()

    def set_pills_min_rarity(self, min_rarity: str) -> None:
        """Set minimum loot rarity for floating loot cards ('all' | 'rare' | 'mythic')."""
        val = min_rarity if min_rarity in ("all", "rare", "mythic") else "all"
        self.cfg["pills_min_rarity"] = val
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_pills_hold_in_combat(self, hold: bool) -> None:
        """Hold non-urgent cards during your turn and flush when passing turn or ending combat."""
        self.cfg["pills_hold_in_combat"] = bool(hold)
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def set_pills_vip_sound(self, enabled: bool) -> None:
        """Toggle synthesized chime for Mythic+/Relic/Epic drops and New PBs."""
        self.cfg["pills_vip_sound"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_pills_only_when_wakfu_focused(self, enabled: bool) -> None:
        """Auto-hide floating plaques/cards when Alt+Tabbing away from Wakfu."""
        self.cfg["pills_only_when_wakfu_focused"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def set_pills_ranking_only_self(self, enabled: bool) -> None:
        """Show only the local player's stats in the floating combat ranking card."""
        self.cfg["pills_ranking_only_self"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def set_narrator_only_self(self, enabled: bool) -> None:
        """Announce only the local player's damage, heals, armor and K.O.s."""
        self.cfg["narrator_only_self"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_pills_metric_enabled(self, metric_key: str, enabled: bool) -> None:
        """Toggle an individual channel inside the floating cards HUD."""
        cur = list(self.cfg.get("pills_metrics", []))
        if enabled and metric_key not in cur:
            cur.append(metric_key)
        elif not enabled and metric_key in cur:
            cur.remove(metric_key)
        self.cfg["pills_metrics"] = cur
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def trigger_test_pills(self) -> None:
        """Display live readable preview cards on the chosen monitor and corner."""
        self.pill_hud.trigger_sample(
            time.monotonic(),
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            position=str(self.cfg.get("pills_position", "left")),
        )

    def replay_last_pills_summary(self) -> bool:
        """Replay the last delivered loot or chat alert summary for 12s."""
        return self.pill_hud.replay_last_summary(
            time.monotonic(),
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            position=str(self.cfg.get("pills_position", "left")),
        )

    def _deliver_narration_beat(
        self, beat: NarrationBeat, force_popup: bool = False
    ) -> None:
        """Push beat to Dashboard, independent multi-monitor toast, open tickers, and voice WAV."""
        for cw in self.child_windows.values():
            if isinstance(cw, DetachedModuleWindow) and cw.narrator_view is not None:
                cw.narrator_view.show_beat(beat)
        if self.dashboard_window is not None and hasattr(self.dashboard_window, "show_narrator_beat"):
            self.dashboard_window.show_narrator_beat(beat)
        allow_focus = (
            force_popup
            or not bool(self.cfg.get("pills_only_when_wakfu_focused", False))
            or _is_wakfu_or_krosmolens_foreground()
        )
        if allow_focus and (force_popup or bool(self.cfg.get("narrator_popup_enabled", True))):
            self.narrator_toast.show_beat(
                beat,
                screen_index=int(self.cfg.get("narrator_screen_index", 0)),
                position=str(self.cfg.get("narrator_popup_position", "top")),
            )
        if self._enable_audio and bool(self.cfg.get("narrator_voice_enabled", True)):
            play_voice_wav(
                beat.voice_path,
                fx_preset=str(self.cfg.get("narrator_voice_fx", "none")),
            )

    def _save_dungeon_split(self) -> None:
        elapsed = round(float(self.stopwatch.elapsed(time.monotonic())), 2)
        if elapsed < 1.0:
            return
        fight = self.state.active_or_last_fight
        default_label = (
            fight.enemy_summary()
            if (fight is not None and fight.enemies)
            else (
                f"#{min(self.state.current_protectors)}"
                if self.state.current_protectors
                else tr("preset_dungeon")
            )
        )
        label = default_label
        if QApplication.platformName() != "offscreen":
            dlg = RunSplitDialog(self, default_label)
            if dlg.exec_() != QDialog.Accepted:
                return
            label = dlg.run_name() or default_label
        key = f"dungeon:{label.lower()}"
        recs = self.cfg.setdefault("records", {})
        cur = recs.get(key)
        rooms_s = [float(r["split_s"]) for r in self.stopwatch.room_splits]
        if not isinstance(cur, dict) or cur.get("best_s") is None:
            recs[key] = {
                "kind": "dungeon",
                "label": label,
                "best_s": elapsed,
                "runs": 1,
                "best_rooms": rooms_s,
            }
        else:
            cur["runs"] = int(cur.get("runs", 0)) + 1
            if elapsed < float(cur["best_s"]):
                cur["best_s"] = elapsed
                if rooms_s:
                    cur["best_rooms"] = rooms_s
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def export_fight_png(
        self,
        fight: FightStats | None = None,
        out_path: Path | None = None,
        parent: QWidget | None = None,
    ) -> Path | None:
        """Render and save a Discord-ready Wakfu PNG summary card for a fight."""
        target = fight or self.state.active_or_last_fight
        if target is None:
            if out_path is None:
                _notify(parent or self, tr("btn_export_png"), tr("png_no_fight"), icon_name="hourglass")
            return None

        _pk, eff_sex, custom_img = _get_player_art_prefs(
            self.cfg, self.state.player_name, self.state.player_sex
        )
        dkey = str(self.cfg.get("hub_dofus", "emeraude"))
        card_pm = render_fight_card_png(
            target,
            self.state.player_name or tr("adventurer"),
            self.state.player_breed,
            eff_sex,
            custom_img,
            self.base_dir,
            dofus_key=dkey,
        )
        if out_path is not None:
            dest = Path(out_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            card_pm.save(str(dest), "PNG")
            return dest

        default_name = f"krosmolens_fight_{target.number or 1}.png"
        chosen, _ = QFileDialog.getSaveFileName(
            parent or self,
            tr("btn_export_png"),
            str(self.base_dir / default_name),
            "PNG (*.png)",
        )
        if not chosen:
            return None
        dest = Path(chosen)
        card_pm.save(str(dest), "PNG")
        _notify(
            parent or self,
            tr("png_saved_title"),
            tr("png_saved_msg", path=str(dest)),
            icon_name="trophy",
        )
        return dest

    def _delete_record(self, key: str) -> None:
        recs = self.cfg.get("records")
        if isinstance(recs, dict) and key in recs:
            recs.pop(key, None)
            save_config(self.cfg_path, self.cfg)
            self._rendered_version = -1
            self._refresh_ui()

    def set_language(self, lang: str) -> None:
        """Switch UI language across KrosmoLens dock, HUB, orb, floating widgets, and 2nd-screen dashboard."""
        clean = set_i18n_language(lang)
        self.cfg["language"] = clean
        save_config(self.cfg_path, self.cfg)

        for root_win in (
            self,
            getattr(self, "hub_window", None),
            self.dashboard_window,
            *self.child_windows.values(),
        ):
            if root_win is None:
                continue
            _retranslate_tree(root_win)
            if hasattr(root_win, "refresh_language"):
                root_win.refresh_language()

        static_titles = {
            "art": tr("cat_art"),
            "timer": tr("cat_timer"),
            "combat": tr("cat_combat"),
            "session": tr("cat_session"),
        }
        for k, t in static_titles.items():
            if k in self.module_cards:
                self.module_cards[k].set_title(t)
        self._sync_dock_visibility()

        if hasattr(self, "dock_tabs"):
            self.dock_tabs._snap_indicator(False)
        if hasattr(self, "hub_window"):
            self.hub_window.showcase._info_breed = -999
            self.hub_window.showcase._info_lang = ""
            self.hub_window.header_title_lbl.setText(tr("hub_title"))
            if hasattr(self.hub_window, "hub_tabs"):
                self.hub_window.hub_tabs._snap_indicator(False)
        if hasattr(self, "orb_window"):
            self.orb_window.setToolTip(tr("orb_tooltip"))
            self.orb_window.update()

        self._rendered_version = -1
        self._refresh_ui()
        if self.dashboard_window is not None and not self.dashboard_window.isVisible():
            self.dashboard_window.refresh(True, time.monotonic())

    def open_dashboard(self, hide_overlay: bool = False) -> Any:
        """Open the standalone Full-Window Second-Screen Mode (No Overlay)."""
        sys.modules.setdefault("krosmolens", sys.modules[__name__])
        if self.dashboard_window is None:
            from dashboard import DashboardWindow

            self.dashboard_window = DashboardWindow(self)
        if hide_overlay:
            self.cfg["launch_mode"] = "window"
            save_config(self.cfg_path, self.cfg)
            self.hide()
            self.hub_window.hide()
            self.orb_window.hide()
            for cw in self.child_windows.values():
                cw.hide()
        self.dashboard_window.refresh(True, time.monotonic())
        saved = self.cfg.get("dashboard_window")
        if isinstance(saved, dict) and saved.get("maximized"):
            self.dashboard_window.showMaximized()
        else:
            self.dashboard_window.show()
        self.dashboard_window.raise_()
        self.dashboard_window.activateWindow()
        return self.dashboard_window

    def switch_to_overlay_mode(self) -> None:
        """Return from Full-Window Second-Screen Mode back to the floating Overlay HUD."""
        self.cfg["launch_mode"] = "overlay"
        save_config(self.cfg_path, self.cfg)
        if self.dashboard_window is not None and self.dashboard_window.isVisible():
            self.dashboard_window._save_window_geom()
            self.dashboard_window.hide()
        for cw in self.child_windows.values():
            cw.show()
        self.launch(window_mode=False)

    def undock_module(self, kind: str) -> WakfuWindow:
        """Detach a docked module from the main rack into a floating HUD widget."""
        if kind in self.module_cards:
            undocked = list(self.cfg.get("undocked_modules", []))
            if kind not in undocked:
                undocked.append(kind)
                self.cfg["undocked_modules"] = undocked
                save_config(self.cfg_path, self.cfg)
        win = self._spawn_panel({"kind": kind})
        self._sync_dock_visibility()
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()
        return win

    def dock_module(self, panel_id_or_kind: str) -> None:
        """Re-couple a floating detached module back into the main dockable widget rack."""
        target_pid: str | None = None
        kind = panel_id_or_kind
        if panel_id_or_kind in self.child_windows:
            target_pid = panel_id_or_kind
            kind = getattr(self.child_windows[target_pid], "kind", panel_id_or_kind)
        else:
            for pid, cw in self.child_windows.items():
                if isinstance(cw, DetachedModuleWindow) and cw.kind == panel_id_or_kind:
                    target_pid = pid
                    kind = cw.kind
                    break

        parent_key = _DOCK_PARENT_MAP.get(kind, kind)
        self.cfg["undocked_modules"] = [
            m
            for m in list(self.cfg.get("undocked_modules", []))
            if m not in {kind, parent_key}
        ]
        self.cfg["show_main_window"] = True
        if parent_key == "art":
            self.cfg["show_art_banner"] = True
        elif parent_key == "timer":
            self.cfg["show_timer_strip"] = True
        save_config(self.cfg_path, self.cfg)

        if not self.isVisible():
            self.show()
        self.raise_()

        if target_pid is not None and target_pid in self.child_windows:
            cw = self.child_windows[target_pid]
            cw._closing_app = True
            cw.close()
            self._remove_panel(target_pid)

        self._sync_dock_visibility()
        if parent_key in self.module_cards:
            card = self.module_cards[parent_key]
            card.set_expanded(True)
            if hasattr(self, "_dock_tab_scroll") and hasattr(self, "dock_tabs"):
                tidx = self.dock_tabs.index_of_key(parent_key)
                if tidx >= 0:
                    self._dock_tab_scroll.ensureWidgetVisible(self.dock_tabs.button(tidx))
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()

    def dock_all_modules(self) -> None:
        """Couple every undocked/floating module back into the dockable rack."""
        self.cfg["undocked_modules"] = []
        self.cfg["show_main_window"] = True
        if not self.isVisible():
            self.show()
        self.raise_()
        for pid, cw in list(self.child_windows.items()):
            if isinstance(cw, DetachedModuleWindow) and cw.kind in _DOCK_PARENT_MAP:
                cw._closing_app = True
                cw.close()
                self._remove_panel(pid)
        self._sync_dock_visibility()
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()

    def _open_add_menu(self) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_QSS)

        sec1 = menu.addAction(tr("sec_micro_widgets"))
        sec1.setEnabled(False)
        mod_actions: dict[QAction, str] = {}
        for item_key, icon_name, children in DETACH_TREE:
            pm = load_game_qpixmap(icon_name, 13, "#9ecad1") if icon_name else None
            if isinstance(children, list):
                cat_title = tr(_CAT_I18N_KEYS[item_key]) if item_key in _CAT_I18N_KEYS else item_key
                sub = QMenu(cat_title, menu)
                sub.setStyleSheet(_MENU_QSS)
                if pm is not None and not pm.isNull():
                    sub.setIcon(QIcon(pm))
                for kind, label in children:
                    act = sub.addAction(localized_module_title(kind, label))
                    mod_actions[act] = kind
                menu.addMenu(sub)
            else:
                act = menu.addAction(localized_module_title(item_key, str(children)))
                if pm is not None and not pm.isNull():
                    act.setIcon(QIcon(pm))
                mod_actions[act] = item_key

        menu.addSeparator()
        act_custom = menu.addAction(tr("menu_custom_panel"))
        act_note = menu.addAction(tr("menu_note"))

        menu.addSeparator()
        act_alert_cfg = menu.addAction(tr("menu_alerts_cfg"))
        act_exp_json = menu.addAction(tr("menu_exp_json"))
        act_exp_csv = menu.addAction(tr("menu_exp_csv"))

        menu.addSeparator()
        act_toggle_art = menu.addAction(tr("menu_toggle_art"))
        act_toggle_art.setCheckable(True)
        act_toggle_art.setChecked(bool(self.cfg.get("show_art_banner", True)))

        act_toggle_timer = menu.addAction(tr("menu_toggle_timer"))
        act_toggle_timer.setCheckable(True)
        act_toggle_timer.setChecked(bool(self.cfg.get("show_timer_strip", True)))

        act_redock_all = menu.addAction(tr("menu_redock_all"))
        act_redock_all.setEnabled(
            bool(self.cfg.get("undocked_modules"))
            or any(
                isinstance(w, DetachedModuleWindow) and w.kind in _DOCK_PARENT_MAP
                for w in self.child_windows.values()
            )
        )

        act_collapse_main = menu.addAction(
            tr("menu_expand_dock") if self._collapsed else tr("menu_collapse_dock")
        )
        act_transp = menu.addAction(tr("toggle_scrim"))
        act_transp.setCheckable(True)
        act_transp.setChecked(bool(self.cfg.get("transparent_widgets", False)))

        act_ghost = menu.addAction(tr("toggle_ghost"))
        act_ghost.setCheckable(True)
        act_ghost.setChecked(bool(self.cfg.get("click_through_locked", False)))
        act_unlock_all = menu.addAction(tr("btn_unlock_all"))

        act_toggle_orb = menu.addAction(tr("menu_show_orb"))
        act_toggle_orb.setCheckable(True)
        act_toggle_orb.setChecked(bool(self.cfg.get("show_dofus_orb", True)))
        act_open_hub = menu.addAction(tr("menu_open_hub"))
        act_open_dash = menu.addAction(tr("menu_open_dash"))
        act_pick_dofus = menu.addAction(tr("menu_change_dofus"))

        chosen = menu.exec_(
            self.add_panel_btn.mapToGlobal(QPoint(0, self.add_panel_btn.height()))
        )
        if chosen is None:
            return
        if chosen in mod_actions:
            k = mod_actions[chosen]
            if k in self.module_cards:
                self.undock_module(k)
            else:
                self._spawn_panel({"kind": k})
        elif chosen == act_custom:
            dlg = CustomPanelDialog(self)
            if dlg.exec_() == QDialog.Accepted:
                self._spawn_panel(
                    {
                        "kind": "custom",
                        "title": dlg.panel_title(),
                        "metrics": dlg.selected_metrics(),
                    }
                )
        elif chosen == act_note:
            self._spawn_panel({"kind": "note", "title": tr("note_default_title"), "text": ""})
        elif chosen == act_alert_cfg:
            self._open_alert_config()
        elif chosen == act_exp_json:
            self._export_json()
        elif chosen == act_exp_csv:
            self._export_csv()
        elif chosen == act_toggle_art:
            vis = act_toggle_art.isChecked()
            self.cfg["show_art_banner"] = vis
            save_config(self.cfg_path, self.cfg)
            self._sync_dock_visibility()
        elif chosen == act_toggle_timer:
            vis = act_toggle_timer.isChecked()
            self.cfg["show_timer_strip"] = vis
            save_config(self.cfg_path, self.cfg)
            self._sync_dock_visibility()
        elif chosen == act_redock_all:
            self.dock_all_modules()
        elif chosen == act_collapse_main:
            self._toggle_collapse()
        elif chosen == act_transp:
            self.set_transparent_widgets(act_transp.isChecked())
        elif chosen == act_ghost:
            self.set_click_through_locked(act_ghost.isChecked())
        elif chosen == act_unlock_all:
            self.unlock_all_widgets()
        elif chosen == act_toggle_orb:
            vis = act_toggle_orb.isChecked()
            self.cfg["show_dofus_orb"] = vis
            save_config(self.cfg_path, self.cfg)
            if vis:
                self.orb_window.show()
            else:
                self.orb_window.hide()
        elif chosen == act_open_hub:
            self.show_hub()
        elif chosen == act_open_dash:
            self.open_dashboard(hide_overlay=True)
        elif chosen == act_pick_dofus:
            self._open_dofus_picker()

    def _restore_saved_panels(self) -> None:
        for entry in list(self.cfg.get("panels", [])):
            if isinstance(entry, dict) and entry.get("kind"):
                self._spawn_panel(entry, persist=False)
        open_kinds = {getattr(w, "kind", None) for w in self.child_windows.values()}
        raw_undocked = list(self.cfg.get("undocked_modules", []))
        cleaned = [m for m in raw_undocked if m in open_kinds]
        if cleaned != raw_undocked:
            self.cfg["undocked_modules"] = cleaned
            save_config(self.cfg_path, self.cfg)

    def _spawn_panel(
        self, spec: dict[str, Any], persist: bool = True
    ) -> WakfuWindow:
        kind = str(spec.get("kind", "combat"))
        if kind == "alerts":
            self._unread_alerts = 0
        # Focus existing singleton detached module if already open.
        if kind in DetachedModuleWindow._TITLES:
            for existing in self.child_windows.values():
                if isinstance(existing, DetachedModuleWindow) and existing.kind == kind:
                    existing.raise_()
                    existing.activateWindow()
                    return existing

        panel_id = str(spec.get("id") or f"{kind}_{uuid.uuid4().hex[:8]}")
        panel_cfg = dict(spec)
        panel_cfg["id"] = panel_id
        if "x" not in panel_cfg or "y" not in panel_cfg:
            offset = len(self.child_windows) * 26
            avail = self._visible_screen_rect()
            def_w, def_h = DetachedModuleWindow._TITLES.get(kind, ("", (240, 120), (360, 220)))[2]
            raw_x = self.x() + self.width() + 10 + offset
            raw_y = self.y() + offset
            if avail is not None and avail.isValid():
                if raw_x + def_w > avail.right():
                    raw_x = avail.left() + max(16, (avail.width() - def_w) // 2)
                raw_x = max(avail.left() + 8, min(raw_x, avail.right() - def_w))
                raw_y = max(avail.top() + 8, min(raw_y, avail.bottom() - def_h))
            panel_cfg["x"] = raw_x
            panel_cfg["y"] = raw_y

        if persist:
            panels = self.cfg.setdefault("panels", [])
            if not any(isinstance(p, dict) and p.get("id") == panel_id for p in panels):
                panels.append(panel_cfg)
            save_config(self.cfg_path, self.cfg)

        if kind == "custom":
            win: WakfuWindow = CustomMetricsWindow(panel_cfg, self)
        elif kind == "note":
            win = WakfuNoteWindow(panel_cfg, self)
        else:
            win = DetachedModuleWindow(panel_cfg, self)

        self.child_windows[panel_id] = win
        if hasattr(win, "refresh"):
            win.refresh(True, time.monotonic())  # type: ignore[attr-defined]
        if bool(self.cfg.get("transparent_widgets", False)):
            win.set_transparent_mode(True)
        if bool(self.cfg.get("click_through_locked", False)):
            win.set_click_through_when_locked(True)
        win.show()
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()
        return win

    def _update_panel_cfg(self, panel_id: str, **updates: Any) -> None:
        for entry in self.cfg.get("panels", []):
            if isinstance(entry, dict) and entry.get("id") == panel_id:
                entry.update(updates)
                save_config(self.cfg_path, self.cfg)
                return

    def _remove_panel(self, panel_id: str) -> None:
        removed_win = self.child_windows.pop(panel_id, None)
        removed_kind = getattr(removed_win, "kind", None)
        panels = self.cfg.get("panels", [])
        self.cfg["panels"] = [
            p for p in panels if not (isinstance(p, dict) and p.get("id") == panel_id)
        ]
        if removed_kind:
            undocked = list(self.cfg.get("undocked_modules", []))
            if removed_kind in undocked:
                self.cfg["undocked_modules"] = [m for m in undocked if m != removed_kind]
        save_config(self.cfg_path, self.cfg)
        self._sync_dock_visibility()
        if not self._quitting_app:
            if hasattr(self, "hub_window"):
                self.hub_window.refresh()
            self._ensure_hub_if_empty()

    def _on_external_refresh(self) -> None:
        self._rendered_version = -1
        self._refresh_ui()

    def tick(self) -> None:
        """Poll passive log updates and refresh main + child panels."""
        self.tailer.poll(self.state)

        if self.state.character_switch_seq != self._last_char_switch_seq:
            self._last_char_switch_seq = self.state.character_switch_seq
            self._last_recorded_fight_num = max(
                (f.number for f in self.state.fight_history), default=0
            )
            self._last_pb_fight_num = None
            self.narrator.reset_fight_memory()
            self.narrator.last_event_seq = self.state.combat_event_seq
            self.pill_hud.reset_tracking()
            self.history_view.close_detail()
            self._rendered_version = -1

        if self.state.in_fight and self.state.current_fight is not None:
            if not self.state.current_fight.placement_phase:
                self.stopwatch.on_combat_started()
            if self.state.current_fight is not self._last_active_fight_obj:
                self._last_active_fight_obj = self.state.current_fight
                self.focus_module("combat")
        else:
            self._last_active_fight_obj = None

        if self.state.alert_seq > self._last_alert_seq:
            delta = self.state.alert_seq - self._last_alert_seq
            self._last_alert_seq = self.state.alert_seq
            alerts_open = any(
                isinstance(w, DetachedModuleWindow)
                and w.kind == "alerts"
                and not w._collapsed
                for w in self.child_windows.values()
            )
            if not alerts_open:
                self._unread_alerts += delta
            if self._enable_audio and bool(self.cfg.get("alert_sound", True)):
                play_alert_chime(
                    volume=max(0.15, float(self.cfg.get("volume", 0.45)) * 0.6)
                )

        if self.state.state_expire_seq > self._last_state_expire_seq:
            self._last_state_expire_seq = self.state.state_expire_seq
            if self._enable_audio and bool(self.cfg.get("state_expire_sound", True)):
                play_state_expire_chime(
                    volume=max(0.14, float(self.cfg.get("volume", 0.45)) * 0.55)
                )

        if self.state.fight_history:
            new_fights_saved = False
            for hist_f in self.state.fight_history:
                if hist_f.number > self._last_recorded_fight_num:
                    self._last_recorded_fight_num = hist_f.number
                    self._record_fight_split(hist_f)
                    new_fights_saved = True
            if new_fights_saved:
                save_persisted_history(self.history_path, self.state)

        now_m = time.monotonic()
        beats = self.narrator.process_events(
            self.state.combat_events,
            now_m,
            dungeon_active=bool(self.stopwatch.running and self.stopwatch.manual_started),
            only_self=bool(self.cfg.get("narrator_only_self", False)),
            local_name=str(self.state.player_name or ""),
        )
        for beat in beats:
            self._deliver_narration_beat(beat)

        if (
            bool(self.cfg.get("pills_only_when_wakfu_focused", False))
            and self.narrator_toast.isVisible()
            and not _is_wakfu_or_krosmolens_foreground()
        ):
            self.narrator_toast.hide()

        self._sync_pill_hud(now_m)

        self._refresh_ui()

    def _refresh_ui(self) -> None:
        fight = self.state.active_or_last_fight
        in_placement = bool(
            self.state.in_fight
            and self.state.current_fight is not None
            and self.state.current_fight.placement_phase
        )
        self._update_header_status(self.state.in_fight, placement=in_placement)
        hdr_name = self.state.player_name or (
            tr("char_switch_pending") if self.state.awaiting_character else tr("waiting_log")
        )
        self.header_title_lbl.setText(hdr_name)

        if self._unread_alerts > 0:
            self.alert_btn.setIcon(QIcon())
            self.alert_btn.setText(f"!{self._unread_alerts}")
            self.alert_btn.setStyleSheet(
                "QPushButton { background: rgba(216, 179, 90, 60); color: #f2dc7e; "
                "border: 1px solid #d8b35a; border-radius: 3px; "
                "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
                "QPushButton:hover { background: rgba(216, 179, 90, 95); }"
            )
            self.alert_btn.setToolTip(tr("tip_alerts_unread", n=self._unread_alerts))
        else:
            _apply_game_icon(self.alert_btn, "bell", "🔔", 11)
            self.alert_btn.setStyleSheet(_HDR_BTN_QSS)
            self.alert_btn.setToolTip(tr("tip_alerts_btn"))

        now_wall = time.monotonic()
        self.char_banner.update_state(self.state, now_wall)
        self.mini_banner.update_state(self.state, now_wall)
        recs = self.cfg.get("records", {})
        self.timer_strip.update_timers(
            self.state,
            self.stopwatch,
            now_wall,
            records=recs,
            last_pb_fight_num=self._last_pb_fight_num,
        )

        rebuild_lists = self.state.version != self._rendered_version
        glb = self.state.global_session_summary(now_wall)
        self.combat_detail.update_fight(fight, self.state.session, rebuild_lists, now_wall)
        self.session_view.update_session(self.state.session, rebuild_lists, now_wall)
        self.global_session_view.update_global(self.state, now_wall, rebuild=rebuild_lists)
        self.loot_view.update_loot(
            fight,
            self.state.session,
            glb,
            rebuild=rebuild_lists,
            farm_goal=self.cfg.get("farm_goal"),
        )
        self.party_view.update_party(
            fight,
            self.state.session,
            now_wall,
            rebuild=rebuild_lists,
            history=self.state.fight_history,
            local_name=str(self.state.player_name or ""),
        )
        self.splits_view.update_splits(
            self.state,
            recs,
            self.stopwatch,
            now_wall,
            last_pb_fight_num=self._last_pb_fight_num,
            rebuild=rebuild_lists,
        )
        self.history_view.update_history(self.state, rebuild_lists, now_wall)
        self.states_view.update_states(self.state, self.cfg, fight, force=rebuild_lists)

        # Update dock module card titles & compact previews
        ses = self.state.session
        st_cnt = len(fight.active_states) if (fight and fight.active) else 0
        self.module_cards["history"].set_title(
            f"{tr('tab_history')} ({len(self.state.fight_history)})"
        )
        self.module_cards["states"].set_title(
            f"{tr('cat_states')} ({st_cnt})" if st_cnt else tr("cat_states")
        )
        self.module_cards["loot"].set_title(
            f"{tr('tab_loot')} ({ses.drops_count})" if ses.drops_count else tr("mod_loot")
        )
        p_cnt = len(fight.party_members) if fight else 0
        self.module_cards["party"].set_title(
            f"{tr('tab_party')} ({p_cnt})" if p_cnt > 1 else tr("mod_party")
        )
        self.module_cards["splits"].set_title(
            f"{tr('tab_records')} ({len(recs)})" if recs else tr("mod_splits")
        )
        self.module_cards["global_session"].set_title(
            f"{tr('tab_global_session')} ({tr_chars_count(glb.characters_count)})"
            if glb.characters_count > 1
            else tr("mod_global_session")
        )

        self.module_cards["art"].set_preview(
            html.escape(breed_name(self.state.player_breed) or tr("adventurer"))
        )
        if self.state.in_fight and fight is not None:
            t_txt = tr("timer_placement") if fight.placement_phase else fmt_stopwatch(fight.combat_duration(now_wall))
            self.module_cards["timer"].set_preview(f'<b style="color:#ffb9aa;">⚔ {t_txt}</b>')
            self.module_cards["combat"].set_preview(
                f'{_format_damage_html(fmt_compact(fight.damage_dealt), fight.dominant_element(), show_light_badge=False)} '
                f'<span style="color:#35a7d8;">({fmt_int(fight.dps(now_wall))}/s)</span>'
            )
        else:
            d_txt = fmt_stopwatch(self.stopwatch.elapsed(now_wall), include_hours=True)
            self.module_cards["timer"].set_preview(f'<span style="color:#e5c86b;">🏰 {d_txt}</span>')
            if fight is not None:
                self.module_cards["combat"].set_preview(
                    f'{html.escape(tr("last_word"))}: {_format_damage_html(fmt_compact(fight.damage_dealt), fight.dominant_element(), show_light_badge=False)}'
                )
            else:
                self.module_cards["combat"].set_preview(
                    f'<span style="color:#76868f;">{html.escape(tr("no_combat"))}</span>'
                )
        self.module_cards["states"].set_preview(
            f'<b style="color:#7ad4e4;">{html.escape(tr("states_active_n", n=st_cnt))}</b>'
            if st_cnt
            else f'<span style="color:#76868f;">{html.escape(tr("summary_no_states"))}</span>'
        )
        self.module_cards["session"].set_preview(
            f'<b style="color:#7ab839;">{ses.wins}{tr("win_short")}</b> · +{fmt_compact(ses.xp)} XP'
        )
        gk_sign = "+" if glb.kamas >= 0 else ""
        self.module_cards["global_session"].set_preview(
            f'<b style="color:#8fd0da;">{html.escape(tr_chars_count(glb.characters_count))}</b> · '
            f'<span style="color:#e5b55c;">{gk_sign}{fmt_compact(glb.kamas)}K</span> · '
            f'<span style="color:#9be0b0;">{glb.drops_count} {html.escape(tr("obj_short"))}</span>'
        )
        self.module_cards["history"].set_preview(
            html.escape(localized_enemy_summary(self.state.fight_history[-1]))
            if self.state.fight_history
            else f'<span style="color:#76868f;">—</span>'
        )
        if ses.recent_drops:
            qd, nd = ses.recent_drops[0]
            self.module_cards["loot"].set_preview(
                f'<b style="color:#9be0b0;">{qd}x {html.escape(item_display_name(nd))}</b>'
            )
        else:
            self.module_cards["loot"].set_preview(f'<span style="color:#76868f;">0 {html.escape(tr("obj_short"))}</span>')
        if fight and fight.party_members:
            top_pm = fight.party_ranking()[0]
            self.module_cards["party"].set_preview(
                f'<b style="color:#f2dc7e;">{html.escape(top_pm.name)}</b> {fmt_compact(top_pm.damage_dealt)}'
            )
        else:
            self.module_cards["party"].set_preview(
                f'<span style="color:#76868f;">{html.escape(tr("party_none"))}</span>'
            )
        self.module_cards["splits"].set_preview(
            f'<b style="color:#e5c86b;">{len(recs)} PB</b>' if recs else '<span style="color:#76868f;">0 PB</span>'
        )

        for win in list(self.child_windows.values()):
            if hasattr(win, "refresh"):
                win.refresh(rebuild_lists, now_wall)  # type: ignore[attr-defined]

        if self._transparent_mode and rebuild_lists:
            self._apply_transparent_children()

        dkey = str(self.cfg.get("hub_dofus", "emeraude"))
        if dkey != self._hub_dofus_sig:
            self._hub_dofus_sig = dkey
            d_pm = load_dofus_qpixmap(dkey, 17)
            if d_pm is not None and not d_pm.isNull():
                self.hub_btn.setIcon(QIcon(d_pm))
                self.hub_btn.setIconSize(d_pm.size())
                self.hub_btn.setText("")
            else:
                self.hub_btn.setText("❖")

        if hasattr(self, "hub_window"):
            self.hub_window.refresh()
        if hasattr(self, "orb_window"):
            self.orb_window.update()
        if self.dashboard_window is not None and self.dashboard_window.isVisible():
            self.dashboard_window.refresh(rebuild_lists, now_wall)

        if rebuild_lists:
            self._rendered_version = self.state.version

        sep = '<span style="color:#586770;"> · </span>'
        if self.state.in_fight and fight is not None:
            dps_txt = f"{fmt_int(fight.dps(now_wall))}/s"
            timer_pill = (
                _mini_pill("⏳", tr("timer_placement"), "#e5b55c")
                if fight.placement_phase
                else _mini_pill("⚔", fmt_stopwatch(fight.combat_duration(now_wall)), "#ffb9aa")
            )
            mini_parts = [
                timer_pill,
                f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                + _format_damage_html(
                    fmt_int(fight.damage_dealt),
                    fight.dominant_element(),
                ),
                _mini_pill("DPS", dps_txt, "#35a7d8"),
                _mini_pill(tr("rec_word"), fmt_int(fight.damage_taken), "#c94f59"),
                _mini_pill("XP", f"+{fmt_compact(ses.xp)}", "#7ab839"),
            ]
        else:
            k_sign = "+" if ses.kamas >= 0 else ""
            mini_parts = [_mini_pill(tr("combats_word"), str(ses.fights), "#f2ead9")]
            if fight is not None:
                mini_parts.append(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("last_word"))}</span> '
                    + _format_damage_html(
                        fmt_compact(fight.damage_dealt),
                        fight.dominant_element(),
                        show_light_badge=False,
                    )
                )
            if self.stopwatch.running or self.stopwatch.accumulated > 0.0:
                mini_parts.append(
                    _mini_pill(
                        "🏰",
                        fmt_stopwatch(self.stopwatch.elapsed(now_wall), include_hours=True),
                        "#e5c86b",
                    )
                )
            mini_parts.extend(
                [
                    _mini_pill(
                        "XP",
                        f"+{fmt_compact(ses.xp)} ({fmt_compact(ses.xp_per_hour(now_wall))}/h)",
                        "#7ab839",
                    ),
                    _mini_pill("Kamas", f"{k_sign}{fmt_int(ses.kamas)}", "#e5b55c"),
                ]
            )
        self.mini_lbl.setText(sep.join(mini_parts))
        self._sync_collapsed_height()

    def _open_history_detail(self, index: int) -> None:
        self.focus_module("history")
        self.history_view.open_detail(index, self.state.fight_history)

    def _close_history_detail(self) -> None:
        self.history_view.close_detail()

    def select_character_profile(self, name: str) -> None:
        clean = name.strip()
        if not clean:
            return
        self.state.switch_character(clean)
        self._last_char_switch_seq = self.state.character_switch_seq
        self._last_recorded_fight_num = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self._last_pb_fight_num = None
        self.history_view.close_detail()
        self._rendered_version = -1
        self._refresh_ui()

    def _open_clear_history_dialog(self, parent_widget: QWidget | None = None) -> None:
        parent = (
            parent_widget
            if parent_widget is not None and parent_widget.isVisible()
            else (self if self.isVisible() else None)
        )
        dlg = ClearHistoryDialog(parent, self.state)
        if dlg.exec_() != QDialog.Accepted:
            return
        start_d, end_d, scope = dlg.selection()
        removed = self.state.clear_history(start_d, end_d, scope=scope)
        if removed <= 0:
            return
        save_persisted_history(self.history_path, self.state)
        self._last_recorded_fight_num = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self.history_view.close_detail()
        for cw in self.child_windows.values():
            if getattr(cw, "history_view", None) is not None:
                cw.history_view.close_detail()
        if self.dashboard_window is not None:
            self.dashboard_window.history_view.close_detail()
        self._rendered_version = -1
        self._refresh_ui()
        _notify(
            parent, tr("hist_clear_title"), tr("hist_clear_done", n=removed), icon_name="recycle"
        )

    def reset_global_session(self) -> None:
        self.state.reset_session(scope="all", clear_history=False)
        self.stopwatch.reset()
        self._last_char_switch_seq = self.state.character_switch_seq
        self._last_recorded_fight_num = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self._last_pb_fight_num = None
        self.history_view.close_detail()
        self._rendered_version = -1
        self._refresh_ui()

    def _reset_session(self) -> None:
        self.state.reset_session(scope="character", clear_history=False)
        self.stopwatch.reset()
        self._last_char_switch_seq = self.state.character_switch_seq
        self._last_recorded_fight_num = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self._last_pb_fight_num = None
        self.history_view.close_detail()
        self._rendered_version = -1
        self._refresh_ui()

    def _toggle_dungeon_timer(self) -> None:
        self.stopwatch.toggle()
        self._refresh_ui()

    def _reset_dungeon_timer(self) -> None:
        self.stopwatch.reset()
        self._refresh_ui()

    def _set_dungeon_auto(self, enabled: bool) -> None:
        self.stopwatch.auto_start = bool(enabled)
        self.cfg["dungeon_timer_auto"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def _open_alerts_window(self) -> None:
        self._unread_alerts = 0
        self._spawn_panel({"kind": "alerts"})
        self._refresh_ui()

    def _open_alert_config(self) -> None:
        dlg = AlertConfigDialog(self, self.cfg)
        if dlg.exec_() == QDialog.Accepted:
            save_config(self.cfg_path, self.cfg)
            self.state.configure_alerts(
                list(self.cfg.get("alert_keywords", [])),
                bool(self.cfg.get("alert_on_private", True)),
                friend_watchlist=list(self.cfg.get("friend_watchlist", [])),
            )
            self._rendered_version = -1
            self._refresh_ui()

    def set_farm_goal(self, item: str, target: int) -> None:
        """Persist a passive farm item goal (or clear it when item is empty)."""
        clean = str(item or "").strip()
        self.cfg["farm_goal"] = {"item": clean, "target": max(1, int(target))} if clean and target > 0 else {}
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def set_active_build_tag(self, tag: str) -> None:
        """Set active build label automatically stamped on upcoming fights."""
        clean = str(tag or "").strip()[:32]
        self.state.active_build_tag = clean
        self.cfg["active_build_tag"] = clean
        save_config(self.cfg_path, self.cfg)

    def tag_recent_fights_as_build(self, tag: str, count: int = 10) -> None:
        """Tag the most recent fights with a build name and persist history.json."""
        clean = str(tag or "").strip()[:32]
        if not clean:
            return
        self.set_active_build_tag(clean)
        if self.state.tag_recent_fights(clean, count) > 0:
            save_persisted_history(self.history_path, self.state)
        self._rendered_version = -1
        self._refresh_ui()

    def save_theorycraft_calc(self, calc_payload: dict[str, Any]) -> None:
        """Persist Theorycraft Damage Calculator build stats to config.json."""
        self.cfg["theorycraft_calc"] = dict(calc_payload or {})
        save_config(self.cfg_path, self.cfg)

    def save_builder_builds(self, builds_payload: dict[str, Any]) -> None:
        """Persist visual Equipment Builder presets to config.json."""
        self.cfg["builder_builds"] = dict(builds_payload or {})
        save_config(self.cfg_path, self.cfg)

    def add_watched_friend(self, name: str) -> None:
        """Add a friend character or account nickname to the passive login alert watchlist."""
        clean = str(name or "").strip()
        if not clean:
            return
        cur = [str(f).strip() for f in self.cfg.get("friend_watchlist", []) if str(f).strip()]
        if clean.lower() not in {c.lower() for c in cur}:
            cur.append(clean)
        self.cfg["friend_watchlist"] = cur
        save_config(self.cfg_path, self.cfg)
        self.state.configure_alerts(
            list(self.cfg.get("alert_keywords", [])),
            bool(self.cfg.get("alert_on_private", True)),
            friend_watchlist=cur,
        )
        self._rendered_version = -1
        self._refresh_ui()

    def _clear_alerts(self) -> None:
        self.state.clear_alerts()
        self._unread_alerts = 0
        self._rendered_version = -1
        self._refresh_ui()

    def _edit_state_rule(self, state_name: str) -> None:
        rules = self.cfg.setdefault("state_rules", {})
        key = state_name.strip().lower()
        dlg = StateRuleDialog(self, state_name, rules.get(key))
        if dlg.exec_() == QDialog.Accepted:
            res = dlg.result_rule()
            if res.get("mode") == "auto":
                rules.pop(key, None)
            else:
                rules[key] = res
            save_config(self.cfg_path, self.cfg)
            self.state.configure_state_rules(rules)
            self._rendered_version = -1
            self._refresh_ui()

    def _toggle_state_expire_sound(self, enabled: bool) -> None:
        self.cfg["state_expire_sound"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def _export_json(self) -> None:
        default_name = str(self.base_dir / f"krosmolens_sesion_{int(time.time())}.json")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog_json_title"),
            default_name,
            "JSON (*.json)",
        )
        if not out_path:
            return
        try:
            export_session_json(self.state, Path(out_path))
            _notify(
                self,
                tr("dialog_export_ok"),
                tr("dialog_json_saved", path=out_path),
                icon_name="collect",
            )
        except Exception as exc:
            _notify(self, tr("dialog_export_err"), str(exc), icon_name="bell", warning=True)

    def _export_csv(self) -> None:
        default_name = str(self.base_dir / f"krosmolens_combates_{int(time.time())}.csv")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog_csv_title"),
            default_name,
            "CSV (*.csv)",
        )
        if not out_path:
            return
        try:
            export_session_csv(self.state, Path(out_path))
            _notify(
                self,
                tr("dialog_export_ok"),
                tr("dialog_csv_saved", path=out_path),
                icon_name="collect",
            )
        except Exception as exc:
            _notify(self, tr("dialog_export_err"), str(exc), icon_name="bell", warning=True)

    def _sync_shortcut_icon(self, ico_path: Path, create_if_missing: bool) -> Path | None:
        lnk_path = default_shortcut_path(self.base_dir)
        target_exe, launch_args, work_dir = resolve_launch_target(self.base_dir)
        return update_windows_shortcut_icon(
            target_path=target_exe,
            ico_path=ico_path,
            shortcut_path=lnk_path,
            create_if_missing=create_if_missing,
            arguments=launch_args,
            working_dir=work_dir,
            description="KrosmoLens - Passive Wakfu Companion",
        )

    def _set_dofus(self, dofus_key: str, custom_path: str = "") -> None:
        clean_key = dofus_key if dofus_key in {d[0] for d in DOFUS_CATALOG} else "emeraude"
        self.cfg["hub_dofus"] = clean_key
        self.cfg.pop("hub_dofus_custom", None)
        save_config(self.cfg_path, self.cfg)
        self._hub_dofus_sig = None
        if hasattr(self, "hub_window"):
            self.hub_window.showcase._last_dofus_sig = None
        self._apply_app_icon()
        ico_path = self.base_dir / "krosmolens_icon.ico"
        if save_dofus_ico(clean_key, ico_path) is not None:
            self._sync_shortcut_icon(ico_path, create_if_missing=False)
        self._refresh_ui()

    def apply_dofus_shortcut(self, dofus_key: str) -> Path | None:
        """Persist chosen Primordial Dofus .ico and create/update KrosmoLens.lnk shortcut."""
        clean_key = dofus_key if dofus_key in {d[0] for d in DOFUS_CATALOG} else "emeraude"
        ico_path = self.base_dir / "krosmolens_icon.ico"
        if save_dofus_ico(clean_key, ico_path) is None:
            return None
        return self._sync_shortcut_icon(ico_path, create_if_missing=True)

    def open_legal_dialog(self, parent_widget: QWidget | None = None) -> None:
        """Display KrosmoLens's Legal Notice, Terms of Use, and official Ankama/Wakfu CGU links."""
        parent = (
            parent_widget
            if parent_widget is not None and parent_widget.isVisible()
            else (self.hub_window if (hasattr(self, "hub_window") and self.hub_window.isVisible()) else self)
        )
        dlg = LegalNoticeDialog(parent, self.base_dir)
        dlg.exec_()

    def run_first_launch_onboarding(self) -> None:
        """On first launch, ask language (default EN) then start the spotlight tutorial."""
        if not bool(self.cfg.get("first_run_language_chosen", False)):
            parent_w = self.dashboard_window if (self.dashboard_window is not None and self.dashboard_window.isVisible()) else self
            dlg = LanguagePickerDialog(parent_w, current_lang=str(self.cfg.get("language", "en")))
            if dlg.exec_() == QDialog.Accepted:
                self.set_language(dlg.selected_lang)
            self.cfg["first_run_language_chosen"] = True
            save_config(self.cfg_path, self.cfg)
        if not bool(self.cfg.get("tutorial_completed", False)):
            self.start_tutorial()

    def start_tutorial(self) -> None:
        """Open DashboardWindow if needed and launch the interactive spotlight tutorial."""
        dash = self.dashboard_window
        if dash is None or not dash.isVisible():
            dash = self.open_dashboard(hide_overlay=True)
        if hasattr(dash, "start_tutorial"):
            dash.start_tutorial()

    def _open_dofus_picker(self) -> None:
        parent = self.hub_window if (hasattr(self, "hub_window") and self.hub_window.isVisible()) else self
        dlg = DofusPickerDialog(
            parent,
            self.cfg,
            self.base_dir,
            self._set_dofus,
            on_apply_shortcut=self.apply_dofus_shortcut,
        )
        dlg.exec_()

    def show_hub(self) -> None:
        if self._quitting_app:
            return
        if bool(self.cfg.get("show_dofus_orb", True)) and not self.orb_window.isVisible():
            self.orb_window.show()
        self.hub_window.refresh()
        self.hub_window.clamp_to_visible_screen()
        self.hub_window.show()
        self.hub_window.raise_()
        self.hub_window.activateWindow()

    def toggle_hub(self) -> None:
        if self.hub_window.isVisible():
            self.hub_window.hide()
        else:
            self.show_hub()
        if hasattr(self, "orb_window"):
            self.orb_window.update()

    def show_main_window(self) -> None:
        self.cfg["show_main_window"] = True
        save_config(self.cfg_path, self.cfg)
        self.show()
        self.raise_()
        self.activateWindow()
        self.hub_window.refresh()

    def toggle_main_window(self) -> None:
        if self.isVisible():
            self._on_main_close_clicked()
        else:
            self.show_main_window()

    def _ensure_hub_if_empty(self) -> None:
        if self._quitting_app:
            return
        if not self.isVisible() and not self.child_windows:
            self.show_hub()

    def _on_main_close_clicked(self) -> None:
        self._save_main_geometry(self.current_geometry_dict())
        self.cfg["show_main_window"] = False
        save_config(self.cfg_path, self.cfg)
        self.hide()
        self.hub_window.refresh()
        self._ensure_hub_if_empty()

    def toggle_panel_kind(self, kind: str) -> None:
        for pid, win in list(self.child_windows.items()):
            if isinstance(win, DetachedModuleWindow) and win.kind == kind:
                win._closing_app = True
                win.close()
                self._remove_panel(pid)
                return
        if kind in self.module_cards:
            self.undock_module(kind)
        else:
            self._spawn_panel({"kind": kind})

    def _close_all_panels(self, ensure_hub: bool = True) -> None:
        for win in list(self.child_windows.values()):
            win._closing_app = True
            win.close()
        self.child_windows.clear()
        self.cfg["panels"] = []
        self.cfg["undocked_modules"] = []
        save_config(self.cfg_path, self.cfg)
        self._sync_dock_visibility()
        if hasattr(self, "hub_window"):
            self.hub_window.refresh()
        if ensure_hub:
            self._ensure_hub_if_empty()

    def _apply_preset(self, preset: str) -> None:
        if preset == "full_panel":
            self.dock_all_modules()
            self.hub_window.hide()
            return
        avail = self._visible_screen_rect() or QRect(0, 0, 1280, 720)
        x0 = avail.left() + 14
        y0 = avail.top() + 14
        specs = {
            # Horizontal 16:9 edge-friendly strips leaving the center of Wakfu clear
            "combat_compact": [
                ("timer_combat", x0, y0, 240, 76),
                ("combat_kpi", x0 + 248, y0, 390, 142),
                ("turn", x0 + 646, y0, 410, 200),
                ("states_player", x0, y0 + 84, 240, 170),
            ],
            "dungeon_farm": [
                ("timer", x0, y0, 360, 78),
                ("art_xp", x0 + 368, y0, 300, 78),
                ("combat_kpi", x0 + 676, y0, 380, 142),
                ("session_economy", x0, y0 + 86, 360, 182),
            ],
        }.get(preset)
        if not specs:
            return
        self._close_all_panels(ensure_hub=False)
        for kind, x, y, w, h in specs:
            self._spawn_panel({"kind": kind, "x": x, "y": y, "w": w, "h": h})
        self.cfg["show_main_window"] = False
        save_config(self.cfg_path, self.cfg)
        self.hide()
        self.hub_window.hide()
        if bool(self.cfg.get("show_dofus_orb", True)) and not self.orb_window.isVisible():
            self.orb_window.show()
        self.orb_window.update()

    def launch(self, window_mode: bool | None = None) -> None:
        """Launch in Full-Window Second-Screen Mode or classic Overlay HUD Mode."""
        use_window = (
            (self.cfg.get("launch_mode") == "window")
            if window_mode is None
            else bool(window_mode)
        )
        if use_window:
            self.open_dashboard(hide_overlay=True)
            return
        if bool(self.cfg.get("show_dofus_orb", True)):
            self.orb_window.show()
        if bool(self.cfg.get("show_main_window", True)):
            self.show()
        elif not self.child_windows:
            self.show_hub()

    def quit_app(self) -> None:
        """Exit KrosmoLens completely, closing HUB, Dofus orb, Dashboard, and all detached widgets."""
        self._quitting_app = True
        self.close()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if (
            not self._quitting_app
            and hasattr(self, "orb_window")
            and bool(self.cfg.get("show_dofus_orb", True))
            and not self.orb_window.isVisible()
        ):
            self.orb_window.show()

    def closeEvent(self, event) -> None:
        self._quitting_app = True
        self._timer.stop()
        self._save_main_geometry(self.current_geometry_dict())
        if self.dashboard_window is not None:
            self.dashboard_window.close()
        if hasattr(self, "hub_window"):
            self.hub_window._closing_app = True
            self.hub_window.close()
        if hasattr(self, "orb_window"):
            self.orb_window.close()
        if hasattr(self, "narrator_toast"):
            self.narrator_toast.close()
        if hasattr(self, "pill_hud"):
            self.pill_hud.close()
        for win in list(self.child_windows.values()):
            win._closing_app = True
            win.close()
        self.child_windows.clear()
        super().closeEvent(event)


def main() -> int:
    """Launch the KrosmoLens overlay or standalone second-screen dashboard (--window)."""
    sys.modules.setdefault("krosmolens", sys.modules[__name__])
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "KrosmoLens.PassiveCompanion"
            )
        except Exception:
            pass
    args = set(sys.argv[1:])
    mode_override: bool | None = True
    if "--overlay" in args:
        mode_override = False
    elif "--window" in args or "--no-overlay" in args:
        mode_override = True

    # Crash diagnostics: dump fatal signals + unhandled exceptions to a log next to the exe/script.
    crash_log_path = (
        (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent)
        / "krosmolens_crash.log"
    )
    try:
        crash_log = open(crash_log_path, "a", encoding="utf-8")
        faulthandler.enable(file=crash_log)

        def _excepthook(exc_type, exc, tb):
            try:
                crash_log.write(
                    f"\n=== unhandled exception {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n"
                    + "".join(traceback.format_exception(exc_type, exc, tb))
                )
                crash_log.flush()
            except Exception:
                pass
            sys.__excepthook__(exc_type, exc, tb)

        sys.excepthook = _excepthook
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("KrosmoLens")
    app.setStyleSheet(
        "QToolTip { background: rgba(22, 26, 33, 245); color: #e8e2d2; "
        "border: 1px solid #6b5f45; border-radius: 5px; padding: 6px 9px; "
        "font-size: 10px; }"
    )
    frozen_base = (
        Path(sys.executable).resolve().parent
        if getattr(sys, "frozen", False)
        else None
    )
    win = OverlayWindow(base_dir=frozen_base)
    win.launch(window_mode=mode_override)
    QTimer.singleShot(250, win.run_first_launch_onboarding)
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
