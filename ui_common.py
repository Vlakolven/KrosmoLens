"""Shared Wakfu UI primitives, formatting helpers, styles, and cycle-free widgets for KrosmoLens."""

from __future__ import annotations

import ctypes
import faulthandler
import html
import json
import os
import re
import sys
import time
import traceback
import urllib.request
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
    QThread,
    QTimer,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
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
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

try:
    from PyQt5.QtNetwork import QLocalServer, QLocalSocket
except ImportError:  # pragma: no cover
    QLocalServer = None  # type: ignore[assignment]
    QLocalSocket = None  # type: ignore[assignment]

from art import (
    BREED_ROLES,
    DOFUS_CATALOG,
    WakfuDialog,
    _normalize_wakfu_contents,
    breed_name,
    close_jar_caches,
    default_shortcut_path,
    discover_wakfu_contents_dir,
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
    set_wakfu_dir,
    spell_description,
    spell_display_name,
    state_description,
    state_display_name,
    update_windows_shortcut_icon,
    warmup_game_indices_async,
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


APP_VERSION = "1.0.0"
GITHUB_RELEASES_API_URL = "https://api.github.com/repos/Vlakolven/KrosmoLens/releases/latest"
GITHUB_RELEASES_PAGE_URL = "https://github.com/Vlakolven/KrosmoLens/releases/latest"


def _parse_semver(tag: str) -> tuple[int, ...]:
    nums = [int(m) for m in re.findall(r"\d+", str(tag or ""))]
    return tuple(nums[:3]) if nums else (0,)


class _UpdateCheckWorker(QThread):
    """Manual-only background worker that queries GitHub Releases API when clicked."""

    finished_check = pyqtSignal(str, str, str)  # status ("ok"|"update"|"err"), latest_tag, url

    def run(self) -> None:
        try:
            req = urllib.request.Request(
                GITHUB_RELEASES_API_URL,
                headers={"User-Agent": f"KrosmoLens/{APP_VERSION}", "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            tag = str(data.get("tag_name") or "").strip()
            html_url = str(data.get("html_url") or GITHUB_RELEASES_PAGE_URL).strip()
            if tag and _parse_semver(tag) > _parse_semver(APP_VERSION):
                self.finished_check.emit("update", tag, html_url)
            else:
                self.finished_check.emit("ok", tag or APP_VERSION, html_url)
        except Exception as exc:
            self.finished_check.emit("err", str(exc)[:120], GITHUB_RELEASES_PAGE_URL)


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
        tr("file_filter_images"),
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


