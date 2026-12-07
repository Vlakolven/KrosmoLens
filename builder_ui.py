"""Visual 14-slot Wakfu Equipment Builder (Equipador) with Shards, Sublimations & Aptitudes."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Callable

from PyQt5.QtCore import QRect, QRectF, QSize, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from art import (
    BREED_NAMES,
    ITEM_RARITY_META,
    WakfuDialog,
    breed_name,
    dofus_accent,
    load_breed_background,
    load_dofus_qpixmap,
    load_full_character_art,
    load_game_qpixmap,
    load_item_qpixmap_by_gfx,
    load_texture_qpixmap,
    pil_to_qpixmap,
)
from i18n import get_language, tr
from ui_common import paint_smash_hero_backdrop
from wakfu_builder_data import (
    ALL_SLOTS,
    APTITUDE_DEFS,
    GUILD_BONUS_STATS,
    LEFT_SLOTS,
    RIGHT_SLOTS,
    SHARD_COLORS,
    STAT_FILTER_KEYS,
    VALID_ELEM_KEYS,
    BuilderCatalog,
    aptitude_budgets,
    decode_build_code,
    encode_build_code,
    fetch_and_cache_catalog,
    load_cached_catalog,
    max_shard_level_for_item,
    sublimation_matches_sockets,
)

_RARITY_FILTER_OPTIONS: tuple[tuple[str, int | None], ...] = (
    ("tc_rar_all", None),
    ("rarity_2", 2),
    ("rarity_3", 3),
    ("rarity_4", 4),
    ("rarity_5", 5),
    ("rarity_6", 6),
    ("rarity_7", 7),
)

_STAT_SHORT_LABELS: dict[str, str] = {
    "hp": "PdV",
    "ap": "PA",
    "mp": "PM",
    "wp": "PW",
    "range": "Alc",
    "control": "Ctrl",
    "crit_pct": "% Crít",
    "block": "% Ant",
    "di": "% DI",
    "elem_mastery": "Dom Elem",
    "fire_mastery": "Fuego",
    "water_mastery": "Agua",
    "earth_mastery": "Tierra",
    "air_mastery": "Aire",
    "dist_mastery": "Dist",
    "melee_mastery": "Melé",
    "crit_mastery": "Dom Crít",
    "rear_mastery": "Espalda",
    "berserk_mastery": "Berserk",
    "heal_mastery": "Curas",
    "elem_res": "Res Elem",
    "fire_res": "Res F",
    "water_res": "Res Ag",
    "earth_res": "Res T",
    "air_res": "Res Ai",
    "crit_res": "Res Crít",
    "rear_res": "Res Esp",
    "dodge": "Esq",
    "lock": "Plac",
    "init": "Ini",
    "willpower": "Vol",
    "wisdom": "Sab",
    "prospecting": "PP",
    "armor_given": "% Arm+",
    "armor_received": "% ArmRec",
}

_STAT_SHORT_I18N: dict[str, str] = {
    "hp": "bld_st_hp",
    "ap": "bld_st_ap",
    "mp": "bld_st_mp",
    "wp": "bld_st_wp",
    "range": "bld_st_range",
    "control": "bld_st_control",
    "crit_pct": "bld_st_crit_pct",
    "block": "bld_st_block",
    "di": "bld_st_di",
    "fire_mastery": "bld_st_fire",
    "water_mastery": "bld_st_water",
    "earth_mastery": "bld_st_earth",
    "air_mastery": "bld_st_air",
    "dist_mastery": "bld_st_dist",
    "melee_mastery": "bld_st_melee",
    "crit_mastery": "bld_st_crit_m",
    "rear_mastery": "bld_st_rear",
    "berserk_mastery": "bld_st_berserk",
    "heal_mastery": "bld_st_heal",
    "crit_res": "bld_st_crit_res",
    "rear_res": "bld_st_rear_res",
    "dodge": "bld_st_dodge",
    "lock": "bld_st_lock",
    "init": "bld_st_init",
    "willpower": "bld_st_will",
    "wisdom": "bld_st_wis",
}


def _stat_short_label(stat_key: str) -> str:
    ikey = _STAT_SHORT_I18N.get(stat_key)
    if ikey:
        return tr(ikey)
    if stat_key in ("fire_res", "water_res", "earth_res", "air_res"):
        return f"Res {tr('bld_st_' + stat_key[:-4])}"
    if stat_key == "elem_mastery":
        return tr("tc_stat_elem")
    if stat_key == "elem_res":
        return tr("tc_calc_res").rstrip(":")
    return _STAT_SHORT_LABELS.get(stat_key, stat_key)


_SHARD_DOT_HEX: dict[int, str] = {1: "#f05252", 2: "#4ade80", 3: "#60a5fa", 4: "#f1f5f9"}
_DOT_ICON_CACHE: dict[tuple[tuple[int, ...], int], QIcon] = {}

_DIALOG_BASE_QSS = (
    "QDialog { background: #171b22; color: #f2ece0; font-family: 'Segoe UI'; }"
    "QLineEdit, QComboBox, QSpinBox { background: #11151b; color: #f5efe1; "
    "border: 1px solid #575040; border-radius: 4px; padding: 3px 6px; font-size: 11px; }"
    "QComboBox QAbstractItemView { background: #1c2028; color: #f5efe1; selection-background-color: #4c4435; }"
    "QListWidget { background: #13171e; border: 1px solid #3c4350; border-radius: 5px; outline: none; }"
    "QListWidget::item { padding: 5px 6px; border-bottom: 1px solid #232833; }"
    "QListWidget::item:selected { background: rgba(98, 86, 56, 215); border-left: 3px solid #e8d189; }"
    "QPushButton { background: #262c36; color: #f0e9d8; border: 1px solid #595243; "
    "border-radius: 4px; padding: 5px 11px; font-size: 10px; font-weight: bold; }"
    "QPushButton:hover { background: #484032; border-color: #e8d189; }"
    "QCheckBox { color: #d8d1c2; font-size: 10px; spacing: 6px; }"
    "QCheckBox::indicator { width: 13px; height: 13px; background: #11151b; border: 1px solid #6b6352; border-radius: 3px; }"
    "QCheckBox::indicator:checked { background: #e8c768; border-color: #fff2c2; }"
)


def _rarity_info(rar: int) -> tuple[str, str]:
    key, col = ITEM_RARITY_META.get(int(rar), ("rarity_1", "#dedad0"))
    return (tr(key), col)


def _socket_dots_icon(colors: list[int], dot_px: int = 10) -> QIcon:
    """Paint crisp colored socket dots into a QIcon (avoids Windows monochrome Unicode emojis)."""
    key = (tuple(int(c) for c in colors), int(dot_px))
    cached = _DOT_ICON_CACHE.get(key)
    if cached is not None:
        return cached
    n = max(1, len(colors))
    gap = 3
    w = n * dot_px + max(0, n - 1) * gap + 2
    h = dot_px + 2
    pm = QPixmap(w, h)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    for i, c in enumerate(colors):
        hex_col = _SHARD_DOT_HEX.get(int(c), "#f1f5f9")
        p.setPen(QPen(QColor("#0d1016"), 1.2))
        p.setBrush(QColor(hex_col))
        p.drawEllipse(1 + i * (dot_px + gap), 1, dot_px - 1, dot_px - 1)
    p.end()
    ico = QIcon(pm)
    _DOT_ICON_CACHE[key] = ico
    return ico


def _piece_list_icon(gfx: int, colors: list[int], has_sub: bool) -> QIcon:
    """Draw a 34x34 piece icon overlaid with vivid mini socket dots & sublimation star."""
    pm = QPixmap(34, 34)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    base = load_item_qpixmap_by_gfx(gfx, 30)
    if base is not None and not base.isNull():
        p.drawPixmap(2, 1, base)
    if colors:
        d = 6
        gap = 2
        x0 = 2
        y0 = 34 - d - 1
        for i, c in enumerate(colors[:4]):
            p.setPen(QPen(QColor("#0c0f15"), 1.0))
            p.setBrush(QColor(_SHARD_DOT_HEX.get(int(c), "#f1f5f9")))
            p.drawEllipse(x0 + i * (d + gap), y0, d, d)
    if has_sub:
        p.setPen(QPen(QColor("#1a1406"), 1.0))
        p.setBrush(QColor("#ffd85c"))
        p.drawEllipse(25, 1, 7, 7)
    p.end()
    return QIcon(pm)


def _pattern_dots_html(pat: list[int]) -> str:
    return " ".join(
        f'<span style="color:{_SHARD_DOT_HEX.get(int(c), "#f1f5f9")};font-size:14px;">●</span>'
        for c in pat
    )


def format_item_stats_line(item: dict[str, Any], max_parts: int = 8) -> str:
    """Build a crisp inline stat summary for picker rows and tooltips."""
    parts: list[str] = []
    s = item.get("s") or {}
    order = (
        "ap", "mp", "wp", "range", "hp", "elem_mastery", "dist_mastery", "melee_mastery",
        "crit_mastery", "rear_mastery", "berserk_mastery", "heal_mastery", "crit_pct",
        "block", "elem_res", "fire_res", "water_res", "earth_res", "air_res",
        "dodge", "lock", "init", "willpower", "armor_given", "armor_received",
    )
    seen: set[str] = set()
    for k in order:
        val = int(s.get(k, 0))
        if val != 0:
            seen.add(k)
            lbl = _stat_short_label(k)
            parts.append(f"{'+' if val > 0 else ''}{val} {lbl}")
    if item.get("re"):
        val, n_el = item["re"]
        parts.append(f"+{val} Elem ({n_el})")
    if item.get("rr"):
        val, n_el = item["rr"]
        parts.append(f"+{val} Res ({n_el})")
    for k, val in s.items():
        if k not in seen and int(val) != 0:
            lbl = _stat_short_label(k)
            parts.append(f"{'+' if val > 0 else ''}{int(val)} {lbl}")
    return " · ".join(parts[:max_parts]) if parts else "—"


class _CatalogFetchWorker(QThread):
    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, base_dir: Path, force_refresh: bool = False) -> None:
        super().__init__()
        self._base_dir = Path(base_dir)
        self._force_refresh = force_refresh

    def run(self) -> None:
        try:
            data = fetch_and_cache_catalog(self._base_dir, force_refresh=self._force_refresh)
            self.loaded.emit(data)
        except Exception as exc:
            self.failed.emit(str(exc))


class _EquipSlotButton(QPushButton):
    """Interactive 56x56 Wakfu slot with rarity frame, item icon, colored shard dots & sub star."""

    right_clicked = pyqtSignal(str)

    def __init__(self, slot_key: str, slot_label_key: str) -> None:
        super().__init__()
        self.slot_key = slot_key
        self.slot_label_key = slot_label_key
        self._locked = False
        self._item: dict[str, Any] | None = None
        self._socket_colors: list[int] = []
        self._has_sub: bool = False
        self.setFixedSize(56, 56)
        self.setCursor(Qt.PointingHandCursor)
        self.setIconSize(QSize(38, 38))

        self._lvl_lbl = QLabel("", self)
        self._lvl_lbl.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        self._lvl_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._lvl_lbl.setStyleSheet(
            "background: rgba(12, 15, 20, 215); color: #f6e7b8; "
            "font-size: 8px; font-weight: bold; padding: 0px 3px; border-radius: 2px;"
        )
        self._lvl_lbl.hide()
        self.set_item(None, locked=False)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.RightButton:
            self.right_clicked.emit(self.slot_key)
            return
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self._socket_colors and not self._has_sub:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        # Draw mini colored shard dots along top-left edge
        for idx, col_id in enumerate(self._socket_colors[:4]):
            _, hex_col = SHARD_COLORS.get(int(col_id), ("", "#eef2f8"))
            p.setPen(QPen(QColor(12, 15, 20, 235), 1.0))
            p.setBrush(QColor(hex_col))
            p.drawEllipse(4 + idx * 8, 4, 6, 6)
        # Draw gold diamond star on top-right when a sublimation is active on this slot
        if self._has_sub:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#ffd85c"))
            p.drawEllipse(self.width() - 10, 4, 6, 6)
        p.end()

    def set_item(
        self,
        item: dict[str, Any] | None,
        locked: bool = False,
        name: str = "",
        socket_colors: list[int] | None = None,
        ench_tooltip: str = "",
        has_sub: bool = False,
    ) -> None:
        self._item = item
        self._locked = locked
        self._socket_colors = list(socket_colors or []) if item is not None else []
        self._has_sub = bool(has_sub) if item is not None else False
        slot_lbl = tr(self.slot_label_key)

        if locked:
            self.setIcon(QIcon())
            self.setText("🔒")
            self._lvl_lbl.hide()
            self.setToolTip(f"<b>{html.escape(slot_lbl)}</b><br>{html.escape(tr('bld_slot_locked_2h'))}")
            self.setStyleSheet(
                "QPushButton { background: rgba(16, 18, 24, 170); color: #67707d; "
                "border: 1px dashed #414854; border-radius: 6px; font-size: 16px; }"
            )
            self.update()
            return

        if item is None:
            self.setIcon(QIcon())
            self.setText(slot_lbl[:7])
            self._lvl_lbl.hide()
            self.setToolTip(f"<b>{html.escape(slot_lbl)}</b><br>{html.escape(tr('bld_slot_empty_tip'))}")
            self.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(30, 36, 48, 232), stop:1 rgba(16, 20, 28, 240)); "
                "color: #95a4b4; border: 1px solid #445062; border-left: 3px solid #59677c; "
                "border-radius: 6px; font-size: 9.5px; font-weight: bold; }"
                "QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(74, 62, 38, 240), stop:1 rgba(32, 36, 46, 240)); "
                "border: 1px solid #fae492; border-left: 3px solid #ffffff; color: #fff8e2; }"
            )
            self.update()
            return

        rar_lbl, rar_col = _rarity_info(int(item["rar"]))
        rc = QColor(rar_col)
        pm = load_item_qpixmap_by_gfx(int(item.get("gfx", 0)), 38)
        if pm is not None and not pm.isNull():
            self.setIcon(QIcon(pm))
            self.setText("")
        else:
            self.setIcon(QIcon())
            self.setText(name[:6] or slot_lbl[:6])

        lvl = int(item.get("lvl", 0))
        if lvl > 0:
            self._lvl_lbl.setText(str(lvl))
            self._lvl_lbl.adjustSize()
            self._lvl_lbl.move(self.width() - self._lvl_lbl.width() - 3, self.height() - self._lvl_lbl.height() - 3)
            self._lvl_lbl.show()
        else:
            self._lvl_lbl.hide()

        stats_line = format_item_stats_line(item, max_parts=12)
        extra = f"<br>{ench_tooltip}" if ench_tooltip else ""
        self.setToolTip(
            f'<b style="color:{rar_col};">{html.escape(name)}</b><br>'
            f'<span style="color:#aeb6c2;">{html.escape(slot_lbl)} · Nv. {lvl} · {html.escape(rar_lbl)}</span><br>'
            f'<span style="color:#f0eadb;">{html.escape(stats_line)}</span>{extra}'
        )
        self.setStyleSheet(
            f"QPushButton {{ background: qradialgradient(cx:0.5, cy:0.45, radius:0.65, "
            f"stop:0 rgba({rc.red()}, {rc.green()}, {rc.blue()}, 54), stop:1 rgba(18, 22, 29, 240)); "
            f"border: 2px solid {rar_col}; border-radius: 6px; color: #fbf4e4; font-size: 9px; font-weight: bold; }}"
            f"QPushButton:hover {{ border: 2px solid #fff2c4; }}"
        )
        self.update()


class _DollBackdropWidget(QWidget):
    """Center full-body character preview behind the Wakfu equipment paperdoll."""

    def __init__(self) -> None:
        super().__init__()
        self._bg_pm: QPixmap | None = None
        self._char_pm: QPixmap | None = None
        self._sig: tuple[int, int] = (-1, -1)
        self.setMinimumSize(140, 230)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_character(self, breed_id: int | None, sex: int = 0) -> None:
        bid = int(breed_id) if breed_id else 20
        sx = 1 if sex else 0
        if (bid, sx) == self._sig:
            return
        self._sig = (bid, sx)
        bg = load_breed_background(bid)
        ch = load_full_character_art(bid, sx)
        self._bg_pm = pil_to_qpixmap(bg) if bg is not None else None
        self._char_pm = pil_to_qpixmap(ch) if ch is not None else None
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        r = self.rect()
        paint_smash_hero_backdrop(p, QRectF(r), "#45c9d8")

        if self._char_pm is not None and not self._char_pm.isNull():
            max_w = max(80, r.width() - 8)
            max_h = max(130, r.height() - 10)
            scaled = self._char_pm.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            cx = (r.width() - scaled.width()) // 2
            cy = (r.height() - scaled.height()) // 2
            p.drawPixmap(cx, cy, scaled)


_STAT_CARD_COLORS: dict[str, str] = {
    "ap": "#ff8a7a", "wp": "#ffb36b", "mp": "#7ab8ff", "hp": "#7ee08f",
    "range": "#d8c9a3", "crit_pct": "#ffd166", "block": "#9ad0c2",
    "elem_mastery": "#e8d189", "dist_mastery": "#c9a2ff", "melee_mastery": "#ff9d76",
    "crit_mastery": "#ffd166", "rear_mastery": "#b8e0ff", "berserk_mastery": "#ff7d6e",
    "heal_mastery": "#8fe3b0", "crit_res": "#ffd166", "rear_res": "#b8e0ff",
    "dodge": "#8fd0ff", "lock": "#c9b8ff", "init": "#e8d189",
    "willpower": "#b8a8d8", "wisdom": "#a8c8e0",
    "armor_given": "#9ad0c2", "armor_received": "#7ee0d0",
    "elem_res": "#7ad0ff",
    "fire_res": "#ff9d6e", "water_res": "#6ec8ff", "earth_res": "#c8a86e", "air_res": "#b8f0d0",
}
_STAT_CARD_ICONS: dict[str, str] = {
    "ap": "stat_ap", "wp": "stat_wp", "mp": "stat_mp", "hp": "hp",
    "range": "stat_range", "crit_pct": "stat_crit_pct", "block": "block",
    "elem_mastery": "stat_elem", "dist_mastery": "stat_dist", "melee_mastery": "stat_melee",
    "crit_mastery": "crit", "rear_mastery": "stat_rear", "berserk_mastery": "stat_berserk",
    "heal_mastery": "heal", "crit_res": "stat_res_crit", "rear_res": "stat_res_rear",
    "dodge": "stat_dodge", "lock": "stat_lock", "init": "stat_init",
    "willpower": "stat_will", "wisdom": "stat_wis",
    "armor_given": "stat_armor_given", "armor_received": "stat_armor_recv",
    "elem_res": "stat_res",
    "fire_res": "stat_res_fire", "water_res": "stat_res_water",
    "earth_res": "stat_res_earth", "air_res": "stat_res_air",
}
_STAT_CARD_ORDER: tuple[str, ...] = (
    "ap", "wp", "mp", "hp", "range", "crit_pct", "block",
    "elem_mastery", "dist_mastery", "melee_mastery", "crit_mastery",
    "rear_mastery", "berserk_mastery", "heal_mastery",
    "elem_res", "fire_res", "water_res", "earth_res", "air_res",
    "crit_res", "rear_res", "dodge", "lock", "init", "willpower", "wisdom",
    "armor_given", "armor_received",
)


def _item_stat_entries(item: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """Return (label, value_text, color, icon_name) tuples for a picker card."""
    s = item.get("s") or {}
    entries: list[tuple[str, str, str, str]] = []
    seen: set[str] = set()
    for k in _STAT_CARD_ORDER:
        val = int(s.get(k, 0))
        if val != 0:
            seen.add(k)
            entries.append((_stat_short_label(k), f"{'+' if val > 0 else ''}{val}", _STAT_CARD_COLORS.get(k, "#cfd6e4"), _STAT_CARD_ICONS.get(k, "")))
    if item.get("re"):
        val, _n = item["re"]
        entries.append((_stat_short_label("elem_mastery"), f"+{val}", _STAT_CARD_COLORS["elem_mastery"], "stat_elem"))
    if item.get("rr"):
        val, _n = item["rr"]
        entries.append((_stat_short_label("elem_res"), f"+{val}", _STAT_CARD_COLORS["elem_res"], "stat_res"))
    for k, val in s.items():
        if k not in seen and int(val) != 0:
            entries.append((_stat_short_label(k), f"{'+' if int(val) > 0 else ''}{int(val)}", _STAT_CARD_COLORS.get(k, "#cfd6e4"), _STAT_CARD_ICONS.get(k, "")))
    return entries


class _ItemCard(QFrame):
    """Compact item card for the picker: rarity-framed icon, name/meta and color-coded stat chips."""

    def __init__(
        self,
        item: dict[str, Any],
        catalog: BuilderCatalog,
        lang: str,
        on_select: Callable[["_ItemCard"], None] | None = None,
        on_activate: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.item_id = int(item["id"])
        self._on_select = on_select
        self._on_activate = on_activate
        self._selected = False
        rar_lbl, rar_col = _rarity_info(int(item["rar"]))
        nm = catalog.item_name(item, lang)
        lvl = int(item.get("lvl", 0))
        tag_2h = " · 2M" if catalog.is_two_handed(item) else ""

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 10, 6)
        lay.setSpacing(10)

        icon_box = QFrame()
        icon_box.setFixedSize(46, 46)
        icon_box.setStyleSheet(
            f"QFrame {{ background: #0e1118; border: 1px solid {rar_col}; border-radius: 6px; }}"
        )
        il = QVBoxLayout(icon_box)
        il.setContentsMargins(0, 0, 0, 0)
        il.setAlignment(Qt.AlignCenter)
        ic = QLabel()
        ic.setAlignment(Qt.AlignCenter)
        pm = load_item_qpixmap_by_gfx(int(item.get("gfx", 0)), 38)
        if pm is not None and not pm.isNull():
            ic.setPixmap(pm)
        il.addWidget(ic)
        lay.addWidget(icon_box, 0, Qt.AlignVCenter)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(3)
        name_lbl = QLabel(nm)
        name_lbl.setStyleSheet(f"color: {rar_col}; font-size: 12px; font-weight: bold; background: transparent; border: none;")
        right.addWidget(name_lbl)
        meta_lbl = QLabel(f"Nv. {lvl} · {rar_lbl}{tag_2h}")
        meta_lbl.setStyleSheet("color: #9ba4b0; font-size: 9.5px; background: transparent; border: none;")
        right.addWidget(meta_lbl)

        stats = _item_stat_entries(item)
        if stats:
            for chunk in (stats[:5], stats[5:10]):
                if not chunk:
                    continue
                chips = QHBoxLayout()
                chips.setContentsMargins(0, 0, 0, 0)
                chips.setSpacing(8)
                for lbl, val, col, ico in chunk:
                    chip = QWidget()
                    chip.setStyleSheet("background: transparent;")
                    cl_lay = QHBoxLayout(chip)
                    cl_lay.setContentsMargins(0, 0, 0, 0)
                    cl_lay.setSpacing(3)
                    il = QLabel()
                    il.setFixedSize(12, 12)
                    il.setStyleSheet("background: transparent; border: none;")
                    if ico:
                        pm = load_game_qpixmap(ico, 11)
                        if pm is not None and not pm.isNull():
                            il.setPixmap(pm)
                    cl_lay.addWidget(il)
                    tl = QLabel(f'<span style="color:{col};font-weight:bold;">{html.escape(val)}</span> <span style="color:#8d97a5;font-size:9px;">{html.escape(lbl)}</span>')
                    tl.setTextFormat(Qt.RichText)
                    tl.setStyleSheet("background: transparent; border: none;")
                    cl_lay.addWidget(tl)
                    chips.addWidget(chip)
                chips.addStretch(1)
                right.addLayout(chips)
        else:
            empty = QLabel("—")
            empty.setStyleSheet("color: #5c6470; font-size: 10px; background: transparent; border: none;")
            right.addWidget(empty)
        lay.addLayout(right, 1)
        self._apply_style()

    def _apply_style(self) -> None:
        if self._selected:
            self.setStyleSheet(
                "QFrame { background: rgba(98, 86, 56, 90); border: 1px solid #e8d189; border-left: 3px solid #e8d189; border-radius: 5px; }"
                "QLabel { background: transparent; border: none; }"
            )
        else:
            self.setStyleSheet(
                "QFrame { background: #141820; border: 1px solid #2c333f; border-radius: 5px; }"
                "QFrame:hover { background: #1a2029; border-color: #4c4435; }"
                "QLabel { background: transparent; border: none; }"
            )

    def set_selected(self, sel: bool) -> None:
        self._selected = bool(sel)
        self._apply_style()

    def mousePressEvent(self, event) -> None:
        super().mousePressEvent(event)
        if self._on_select is not None:
            self._on_select(self)

    def mouseDoubleClickEvent(self, event) -> None:
        super().mouseDoubleClickEvent(event)
        if self._on_activate is not None:
            self._on_activate()


class _ItemPickerDialog(WakfuDialog):
    """Fast Wakfu-styled item picker modal filtered by slot, level, rarity, and desired stat."""

    def __init__(
        self,
        catalog: BuilderCatalog,
        slot_key: str,
        slot_label: str,
        char_level: int,
        current_item_id: int | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=f"{tr('bld_picker_title')} — {slot_label}",
            icon_name="sword",
            on_top=True,
            resizable=True,
        )
        self._catalog = catalog
        self._slot_key = slot_key
        self._lang = get_language()
        self.selected_item_id: int | None = current_item_id
        self.cleared: bool = False
        self.open_enchant: bool = False

        self.resize(690, 530)
        self.setStyleSheet(_DIALOG_BASE_QSS)

        lay = self.body_layout

        f_row = QHBoxLayout()
        f_row.setSpacing(6)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("bld_picker_search_ph"))
        self.search_edit.textChanged.connect(self._refresh_results)
        f_row.addWidget(self.search_edit, 2)

        self.min_lvl_spin = QSpinBox()
        self.min_lvl_spin.setRange(0, 245)
        self.min_lvl_spin.setPrefix("≥")
        self.min_lvl_spin.setValue(0 if slot_key in ("PET", "MOUNT") else max(0, char_level - 45))
        self.min_lvl_spin.valueChanged.connect(self._refresh_results)
        f_row.addWidget(self.min_lvl_spin)

        self.max_lvl_spin = QSpinBox()
        self.max_lvl_spin.setRange(0, 245)
        self.max_lvl_spin.setPrefix("≤")
        self.max_lvl_spin.setValue(max(1, min(245, char_level)))
        self.max_lvl_spin.valueChanged.connect(self._refresh_results)
        f_row.addWidget(self.max_lvl_spin)

        self.rar_combo = QComboBox()
        for rkey, rval in _RARITY_FILTER_OPTIONS:
            self.rar_combo.addItem(tr(rkey), rval)
        self.rar_combo.currentIndexChanged.connect(self._refresh_results)
        f_row.addWidget(self.rar_combo)

        self.stat_combo = QComboBox()
        self.stat_combo.addItem(tr("bld_stat_any"), "")
        for sk in STAT_FILTER_KEYS:
            if sk:
                self.stat_combo.addItem(_stat_short_label(sk), sk)
        self.stat_combo.currentIndexChanged.connect(self._refresh_results)
        f_row.addWidget(self.stat_combo)

        self.stat_combo2 = QComboBox()
        self.stat_combo2.addItem(tr("bld_stat2_any"), "")
        for sk in STAT_FILTER_KEYS:
            if sk:
                self.stat_combo2.addItem(_stat_short_label(sk), sk)
        self.stat_combo2.currentIndexChanged.connect(self._refresh_results)
        f_row.addWidget(self.stat_combo2)
        lay.addLayout(f_row)

        self.count_lbl = QLabel("")
        self.count_lbl.setStyleSheet("color: #9ba4b0; font-size: 10px;")
        lay.addWidget(self.count_lbl)

        self._cards: list[_ItemCard] = []
        self._sel_card: _ItemCard | None = None

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: #11151b; width: 8px; border-radius: 4px; }"
            "QScrollBar::handle:vertical { background: #3c4350; border-radius: 4px; min-height: 24px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        self._cards_host = QWidget()
        self._cards_lay = QVBoxLayout(self._cards_host)
        self._cards_lay.setContentsMargins(2, 2, 4, 2)
        self._cards_lay.setSpacing(5)
        self._cards_lay.addStretch(1)
        scroll.setWidget(self._cards_host)
        lay.addWidget(scroll, 1)

        btn_row = QHBoxLayout()
        if current_item_id:
            un_btn = QPushButton(tr("bld_unequip_btn"))
            un_btn.clicked.connect(self._on_unequip_clicked)
            btn_row.addWidget(un_btn)
            cur_item = catalog.by_id.get(int(current_item_id))
            if cur_item and int(cur_item.get("sh", 0)) > 0:
                ench_btn = QPushButton(tr("bld_enchant_this_btn"))
                ench_btn.clicked.connect(self._on_open_enchant)
                btn_row.addWidget(ench_btn)
        btn_row.addStretch(1)
        cancel_btn = QPushButton(tr("btn_cancel"))
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        equip_btn = QPushButton(tr("bld_equip_btn"))
        equip_btn.setStyleSheet(
            "QPushButton { background: rgba(98, 86, 56, 235); color: #fff6dc; "
            "border: 1px solid #e8d189; border-radius: 4px; padding: 5px 14px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(124, 108, 70, 245); }"
        )
        equip_btn.clicked.connect(self._on_equip_clicked)
        btn_row.addWidget(equip_btn)
        lay.addLayout(btn_row)

        self._refresh_results()
        self.search_edit.setFocus()

    def _refresh_results(self) -> None:
        sf1 = str(self.stat_combo.currentData() or "")
        sf2 = str(self.stat_combo2.currentData() or "")
        items = self._catalog.search(
            self._slot_key,
            query=self.search_edit.text(),
            min_lvl=self.min_lvl_spin.value(),
            max_lvl=max(self.min_lvl_spin.value(), self.max_lvl_spin.value()),
            rarity=self.rar_combo.currentData(),
            stat_filter=sf1,
            stat_filters=(sf2,) if sf2 and sf2 != sf1 else (),
            lang=self._lang,
            limit=120,
        )
        self.count_lbl.setText(tr("bld_picker_results", n=len(items)))
        while self._cards_lay.count() > 1:
            it = self._cards_lay.takeAt(0)
            wdg = it.widget()
            if wdg is not None:
                wdg.deleteLater()
        self._cards = []
        self._sel_card = None
        for it in items:
            card = _ItemCard(
                it, self._catalog, self._lang,
                on_select=self._select_card, on_activate=self._on_equip_clicked,
            )
            self._cards_lay.insertWidget(self._cards_lay.count() - 1, card)
            self._cards.append(card)
        if self._cards:
            self._select_card(self._cards[0])

    def _select_card(self, card: _ItemCard) -> None:
        for c in self._cards:
            c.set_selected(c is card)
        self._sel_card = card

    def _on_unequip_clicked(self) -> None:
        self.selected_item_id = None
        self.cleared = True
        self.accept()

    def _on_open_enchant(self) -> None:
        self.open_enchant = True
        self.accept()

    def _on_equip_clicked(self, _item: Any = None) -> None:
        if self._sel_card is None:
            return
        self.selected_item_id = self._sel_card.item_id
        self.cleared = False
        self.accept()


class _EnchantDialog(WakfuDialog):
    """Visual Wakfu Enchantment & Sublimation Workshop (Sockets, x2 Shards, Pattern Sublimations, Epic/Relic)."""

    def __init__(
        self,
        catalog: BuilderCatalog,
        slots: dict[str, int],
        enchants: dict[str, dict[str, Any]],
        epic_sub_id: int | None,
        relic_sub_id: int | None,
        initial_slot: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=tr("ench_dlg_title"),
            icon_name="crit",
            on_top=True,
            resizable=True,
        )
        self._catalog = catalog
        self._slots = dict(slots)
        self._lang = get_language()
        self.enchants: dict[str, dict[str, Any]] = {
            k: {
                "sockets": [dict(s) for s in (v.get("sockets") or [])],
                "sub_id": int(v.get("sub_id", 0) or 0),
                "re_elems": [e for e in (v.get("re_elems") or []) if e in VALID_ELEM_KEYS],
                "rr_elems": [e for e in (v.get("rr_elems") or []) if e in VALID_ELEM_KEYS],
            }
            for k, v in (enchants or {}).items()
            if isinstance(v, dict)
        }
        self.epic_sub_id: int | None = int(epic_sub_id) if epic_sub_id else None
        self.relic_sub_id: int | None = int(relic_sub_id) if relic_sub_id else None
        self._active_slot: str = ""
        self._loading_slot: bool = False

        self.resize(840, 600)
        self.setStyleSheet(_DIALOG_BASE_QSS)

        root = self.body_layout

        body = QHBoxLayout()
        body.setSpacing(8)

        # Left rail: equipped enchantable pieces
        self.piece_list = QListWidget()
        self.piece_list.setFixedWidth(238)
        self.piece_list.setIconSize(QSize(34, 34))
        self.piece_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.piece_list.setTextElideMode(Qt.ElideRight)
        self.piece_list.currentRowChanged.connect(self._on_piece_selected)
        body.addWidget(self.piece_list)

        # Right editor card
        ed_frame = QFrame()
        ed_frame.setStyleSheet(
            "QFrame { background: #1c2028; border: 1px solid #3c4350; border-radius: 6px; }"
        )
        edl = QVBoxLayout(ed_frame)
        edl.setContentsMargins(10, 9, 10, 9)
        edl.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        self.item_ico = QLabel()
        self.item_ico.setFixedSize(32, 32)
        self.item_ico.setStyleSheet("background: transparent; border: none;")
        hdr.addWidget(self.item_ico)
        self.item_title_lbl = QLabel(tr("ench_no_pieces"))
        self.item_title_lbl.setTextFormat(Qt.RichText)
        self.item_title_lbl.setStyleSheet("background: transparent; border: none; font-size: 11px;")
        hdr.addWidget(self.item_title_lbl, 1)

        cnt_lbl = QLabel(tr("ench_sockets_lbl"))
        cnt_lbl.setStyleSheet("color: #9ea5b0; font-size: 10px; background: transparent; border: none;")
        hdr.addWidget(cnt_lbl)
        self.socket_cnt_spin = QSpinBox()
        self.socket_cnt_spin.setRange(0, 4)
        self.socket_cnt_spin.valueChanged.connect(self._on_socket_count_changed)
        hdr.addWidget(self.socket_cnt_spin)

        self.auto_dbl_btn = QPushButton(tr("ench_auto_x2_btn"))
        self.auto_dbl_btn.setToolTip(tr("ench_auto_x2_tip"))
        self.auto_dbl_btn.clicked.connect(self._auto_fill_double_bonus)
        hdr.addWidget(self.auto_dbl_btn)
        edl.addLayout(hdr)

        # Random/Variable Element Selector (shown when equipped piece has 1-3 random mastery/res elements)
        self._elem_frame = QFrame()
        self._elem_frame.setStyleSheet(
            "QFrame { background: rgba(20, 26, 36, 225); border: 1px solid #485264; "
            "border-left: 3px solid #f6dc7e; border-radius: 5px; }"
        )
        ef_lay = QVBoxLayout(self._elem_frame)
        ef_lay.setContentsMargins(8, 6, 8, 6)
        ef_lay.setSpacing(5)
        self._elem_rows: dict[str, dict[str, Any]] = {}
        _el_meta = (
            ("fire", "el_fire", "#f07c4a"),
            ("water", "el_water", "#4cc3f7"),
            ("earth", "el_earth", "#7cd456"),
            ("air", "el_air", "#c388f5"),
        )
        for kind_key in ("re", "rr"):
            row_w = QWidget()
            row_w.setStyleSheet("background: transparent; border: none;")
            rl = QHBoxLayout(row_w)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(5)
            lbl = QLabel("")
            lbl.setFixedWidth(180)
            lbl.setStyleSheet("color: #f4e2a4; font-size: 10px; font-weight: bold; background: transparent; border: none;")
            rl.addWidget(lbl)
            btns: dict[str, QPushButton] = {}
            for ek, lk, hex_c in _el_meta:
                eb = QPushButton(tr(lk))
                eb.setCheckable(True)
                eb.setFixedHeight(24)
                eb.setCursor(Qt.PointingHandCursor)
                eb.setStyleSheet(
                    f"QPushButton {{ background: #151923; color: #9aa4b2; border: 1px solid #3c4454; "
                    f"border-radius: 4px; padding: 2px 8px; font-size: 9.5px; font-weight: bold; }}"
                    f"QPushButton:checked {{ background: rgba(34, 44, 58, 245); color: {hex_c}; "
                    f"border: 1px solid {hex_c}; }}"
                    f"QPushButton:hover {{ border-color: {hex_c}; }}"
                )
                eb.clicked.connect(lambda _chk=False, kk=kind_key, e=ek: self._on_elem_choice_clicked(kk, e))
                rl.addWidget(eb, 1)
                btns[ek] = eb
            ef_lay.addWidget(row_w)
            self._elem_rows[kind_key] = {"widget": row_w, "label": lbl, "btns": btns}
        self._elem_frame.hide()
        edl.addWidget(self._elem_frame)

        # 4 Socket Rows
        self._sock_rows: list[dict[str, Any]] = []
        for idx in range(4):
            row_w = QFrame()
            row_w.setStyleSheet(
                "QFrame { background: #141820; border: 1px solid #343b47; border-radius: 5px; }"
            )
            rl = QHBoxLayout(row_w)
            rl.setContentsMargins(7, 5, 7, 5)
            rl.setSpacing(6)

            num_l = QLabel(f"#{idx + 1}")
            num_l.setFixedWidth(20)
            num_l.setStyleSheet("color: #9ea5b0; font-size: 10px; font-weight: bold; background: transparent; border: none;")
            rl.addWidget(num_l)

            col_cb = QComboBox()
            col_cb.setFixedWidth(106)
            col_cb.setIconSize(QSize(12, 12))
            for cid, (ckey, _chex) in SHARD_COLORS.items():
                col_cb.addItem(_socket_dots_icon([cid], 10), tr(ckey), cid)
            col_cb.currentIndexChanged.connect(lambda _i, r=idx: self._on_socket_color_changed(r))
            rl.addWidget(col_cb)

            sh_cb = QComboBox()
            sh_cb.setMinimumWidth(195)
            sh_cb.currentIndexChanged.connect(lambda _i, r=idx: self._on_socket_value_changed(r))
            rl.addWidget(sh_cb, 1)

            lvl_sp = QSpinBox()
            lvl_sp.setRange(1, 11)
            lvl_sp.setPrefix("Nv.")
            lvl_sp.setFixedWidth(68)
            lvl_sp.valueChanged.connect(lambda _v, r=idx: self._on_socket_value_changed(r))
            rl.addWidget(lvl_sp)

            val_l = QLabel("")
            val_l.setFixedWidth(108)
            val_l.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            val_l.setStyleSheet("font-size: 10px; font-weight: bold; background: transparent; border: none;")
            rl.addWidget(val_l)

            edl.addWidget(row_w)
            self._sock_rows.append(
                {"frame": row_w, "col_cb": col_cb, "sh_cb": sh_cb, "lvl_sp": lvl_sp, "val_l": val_l}
            )

        # Piece Sublimation picker
        sub_box = QFrame()
        sub_box.setStyleSheet(
            "QFrame { background: #141820; border: 1px solid #4c4536; border-radius: 5px; }"
        )
        sbl = QVBoxLayout(sub_box)
        sbl.setContentsMargins(8, 6, 8, 7)
        sbl.setSpacing(5)
        shdr = QHBoxLayout()
        slbl = QLabel(tr("ench_piece_sub_lbl"))
        slbl.setStyleSheet("color: #f0c869; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        shdr.addWidget(slbl)
        self.pattern_preview_lbl = QLabel("")
        self.pattern_preview_lbl.setTextFormat(Qt.RichText)
        self.pattern_preview_lbl.setStyleSheet("color: #d6d0c2; font-size: 11px; background: transparent; border: none;")
        shdr.addWidget(self.pattern_preview_lbl, 1)
        self.show_all_subs_cb = QCheckBox(tr("ench_show_all_subs"))
        self.show_all_subs_cb.toggled.connect(self._refresh_piece_sub_combo)
        shdr.addWidget(self.show_all_subs_cb)
        sbl.addLayout(shdr)

        self.piece_sub_combo = QComboBox()
        self.piece_sub_combo.setIconSize(QSize(38, 12))
        self.piece_sub_combo.currentIndexChanged.connect(self._on_piece_sub_changed)
        sbl.addWidget(self.piece_sub_combo)

        self.piece_sub_desc_lbl = QLabel(tr("ench_sub_desc_empty"))
        self.piece_sub_desc_lbl.setWordWrap(True)
        self.piece_sub_desc_lbl.setTextFormat(Qt.RichText)
        self.piece_sub_desc_lbl.setStyleSheet(
            "QLabel { background: #191e27; color: #d6d0c0; border: 1px solid #3c3a32; "
            "border-left: 3px solid #f0c869; border-radius: 4px; padding: 6px 8px; font-size: 10px; }"
        )
        sbl.addWidget(self.piece_sub_desc_lbl)

        edl.addWidget(sub_box)
        edl.addStretch(1)
        body.addWidget(ed_frame, 1)
        root.addLayout(body, 1)

        # Bottom Epic & Relic Sublimation pickers + live descriptions
        er_bar = QFrame()
        er_bar.setStyleSheet(
            "QFrame { background: #1c2028; border: 1px solid #444b57; border-radius: 5px; }"
        )
        er_v = QVBoxLayout(er_bar)
        er_v.setContentsMargins(8, 6, 8, 7)
        er_v.setSpacing(5)
        erl = QHBoxLayout()
        erl.setSpacing(8)

        has_epic = any(
            self._catalog.by_id.get(int(sid), {}).get("rar") == 7 for sid in self._slots.values() if sid
        )
        has_relic = any(
            self._catalog.by_id.get(int(sid), {}).get("rar") == 5 for sid in self._slots.values() if sid
        )

        ep_l = QLabel(tr("ench_epic_sub_lbl"))
        ep_l.setStyleSheet("color: #ff6ec7; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        erl.addWidget(ep_l)
        self.epic_sub_combo = QComboBox()
        self.epic_sub_combo.addItem(tr("ench_none"), 0)
        for s in self._catalog.epic_subs:
            self.epic_sub_combo.addItem(self._catalog.item_name(s, self._lang), int(s["id"]))
            sd = self._catalog.sublimation_desc(s, self._lang)
            if sd:
                self.epic_sub_combo.setItemData(self.epic_sub_combo.count() - 1, sd, Qt.ToolTipRole)
        if self.epic_sub_id:
            ix = self.epic_sub_combo.findData(self.epic_sub_id)
            if ix >= 0:
                self.epic_sub_combo.setCurrentIndex(ix)
        self.epic_sub_combo.setEnabled(has_epic)
        self.epic_sub_combo.currentIndexChanged.connect(self._on_epic_relic_changed)
        erl.addWidget(self.epic_sub_combo, 1)

        re_l = QLabel(tr("ench_relic_sub_lbl"))
        re_l.setStyleSheet("color: #d966ff; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        erl.addWidget(re_l)
        self.relic_sub_combo = QComboBox()
        self.relic_sub_combo.addItem(tr("ench_none"), 0)
        for s in self._catalog.relic_subs:
            self.relic_sub_combo.addItem(self._catalog.item_name(s, self._lang), int(s["id"]))
            sd = self._catalog.sublimation_desc(s, self._lang)
            if sd:
                self.relic_sub_combo.setItemData(self.relic_sub_combo.count() - 1, sd, Qt.ToolTipRole)
        if self.relic_sub_id:
            ix = self.relic_sub_combo.findData(self.relic_sub_id)
            if ix >= 0:
                self.relic_sub_combo.setCurrentIndex(ix)
        self.relic_sub_combo.setEnabled(has_relic)
        self.relic_sub_combo.currentIndexChanged.connect(self._on_epic_relic_changed)
        erl.addWidget(self.relic_sub_combo, 1)
        er_v.addLayout(erl)

        er_desc_row = QHBoxLayout()
        er_desc_row.setSpacing(8)
        self.epic_sub_desc_lbl = QLabel("")
        self.epic_sub_desc_lbl.setWordWrap(True)
        self.epic_sub_desc_lbl.setTextFormat(Qt.RichText)
        self.epic_sub_desc_lbl.setStyleSheet(
            "QLabel { background: #141820; color: #e2d4e6; border: 1px solid #403044; "
            "border-left: 3px solid #ff6ec7; border-radius: 4px; padding: 5px 7px; font-size: 10px; }"
        )
        self.relic_sub_desc_lbl = QLabel("")
        self.relic_sub_desc_lbl.setWordWrap(True)
        self.relic_sub_desc_lbl.setTextFormat(Qt.RichText)
        self.relic_sub_desc_lbl.setStyleSheet(
            "QLabel { background: #141820; color: #dfd4ea; border: 1px solid #3c3048; "
            "border-left: 3px solid #d966ff; border-radius: 4px; padding: 5px 7px; font-size: 10px; }"
        )
        er_desc_row.addWidget(self.epic_sub_desc_lbl, 1)
        er_desc_row.addWidget(self.relic_sub_desc_lbl, 1)
        er_v.addLayout(er_desc_row)
        root.addWidget(er_bar)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton(tr("btn_cancel"))
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        ok_btn = QPushButton(tr("ench_apply_btn"))
        ok_btn.setStyleSheet(
            "QPushButton { background: rgba(98, 86, 56, 235); color: #fff6dc; "
            "border: 1px solid #e8d189; border-radius: 4px; padding: 5px 14px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(124, 108, 70, 245); }"
        )
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        root.addLayout(btn_row)

        self._populate_piece_list(initial_slot)
        self._update_epic_relic_descs()

    def _format_piece_row(self, skey: str, slbl: str, item: dict[str, Any]) -> tuple[str, QIcon]:
        nm = self._catalog.item_name(item, self._lang)
        se = self.enchants.get(skey) or {}
        colors = [int(s.get("color", 1)) for s in (se.get("sockets") or [])]
        sub_id = int(se.get("sub_id", 0) or 0)
        sub_obj = self._catalog.subs_by_id.get(sub_id) if sub_id > 0 else None
        has_sub = bool(sub_obj and sublimation_matches_sockets(sub_obj.get("pat") or [], colors))
        sub_txt = f"✦ {self._catalog.item_name(sub_obj, self._lang)}" if has_sub and sub_obj else ""
        if colors:
            line2 = f"{len(colors)} eng." + (f" · {sub_txt}" if sub_txt else "")
        else:
            line2 = "—"
        ico = _piece_list_icon(int(item.get("gfx", 0)), colors, has_sub)
        return (f"{slbl}: {nm}\n{line2}", ico)

    def _populate_piece_list(self, initial_slot: str = "") -> None:
        self.piece_list.clear()
        start_row = 0
        for skey, slbl_key in ALL_SLOTS:
            sid = self._slots.get(skey)
            if not sid:
                continue
            item = self._catalog.by_id.get(int(sid))
            if item is None or (int(item.get("sh", 0)) <= 0 and not item.get("re") and not item.get("rr")):
                continue
            _, rcol = _rarity_info(int(item["rar"]))
            txt, ico = self._format_piece_row(skey, tr(slbl_key), item)
            li = QListWidgetItem(txt)
            li.setData(Qt.UserRole, skey)
            li.setForeground(QColor(rcol))
            li.setIcon(ico)
            if skey == initial_slot:
                start_row = self.piece_list.count()
            self.piece_list.addItem(li)

        if self.piece_list.count() > 0:
            self.piece_list.setCurrentRow(start_row)
        else:
            for r in self._sock_rows:
                r["frame"].setVisible(False)
            self.socket_cnt_spin.setEnabled(False)
            self.auto_dbl_btn.setEnabled(False)
            self.piece_sub_combo.setEnabled(False)

    def _refresh_list_row_label(self, skey: str) -> None:
        for i in range(self.piece_list.count()):
            li = self.piece_list.item(i)
            if li.data(Qt.UserRole) == skey:
                item = self._catalog.by_id.get(int(self._slots.get(skey, 0)))
                if not item:
                    return
                slbl = next((tr(lk) for sk, lk in ALL_SLOTS if sk == skey), skey)
                txt, ico = self._format_piece_row(skey, slbl, item)
                li.setText(txt)
                li.setIcon(ico)
                return

    def _cur_item(self) -> dict[str, Any] | None:
        sid = self._slots.get(self._active_slot)
        return self._catalog.by_id.get(int(sid)) if sid else None

    def _on_piece_selected(self, row: int) -> None:
        if row < 0:
            return
        skey = str(self.piece_list.item(row).data(Qt.UserRole))
        self._active_slot = skey
        item = self._cur_item()
        if item is None:
            return

        self._loading_slot = True
        try:
            nm = self._catalog.item_name(item, self._lang)
            _, rcol = _rarity_info(int(item["rar"]))
            max_sh_lvl = max_shard_level_for_item(int(item["lvl"]))
            max_cnt = min(4, int(item.get("sh", 0)))
            pm = load_item_qpixmap_by_gfx(int(item.get("gfx", 0)), 32)
            self.item_ico.setPixmap(pm if (pm is not None and not pm.isNull()) else QPixmap())
            self.item_title_lbl.setText(
                f'<b style="color:{rcol};">{html.escape(nm)}</b><br>'
                f'<span style="color:#9ea6b2;">Nv. {item["lvl"]} · {tr("ench_max_lvl", n=max_sh_lvl)}</span>'
            )

            se = self.enchants.setdefault(skey, {"sockets": [], "sub_id": 0, "re_elems": [], "rr_elems": []})
            socks = list(se.get("sockets") or [])[:max_cnt]
            se["sockets"] = socks
            self._sync_elem_picker(item, se)

            self.socket_cnt_spin.setEnabled(max_cnt > 0)
            self.auto_dbl_btn.setEnabled(max_cnt > 0)
            self.socket_cnt_spin.blockSignals(True)
            self.socket_cnt_spin.setRange(0, max_cnt)
            self.socket_cnt_spin.setValue(len(socks))
            self.socket_cnt_spin.blockSignals(False)

            for i in range(4):
                rw = self._sock_rows[i]
                vis = i < len(socks)
                rw["frame"].setVisible(vis)
                rw["lvl_sp"].blockSignals(True)
                rw["lvl_sp"].setRange(1, max_sh_lvl)
                if vis:
                    sk_d = socks[i]
                    col_id = int(sk_d.get("color", 1) or 1)
                    sh_lvl = max(1, min(max_sh_lvl, int(sk_d.get("level", max_sh_lvl) or max_sh_lvl)))
                    sk_d["level"] = sh_lvl
                    rw["col_cb"].blockSignals(True)
                    ix = rw["col_cb"].findData(col_id)
                    rw["col_cb"].setCurrentIndex(max(0, ix))
                    rw["col_cb"].blockSignals(False)
                    rw["lvl_sp"].setValue(sh_lvl)
                    self._populate_shard_combo(i, col_id, int(sk_d.get("shard_id", 0) or 0))
                    self._update_socket_val_label(i)
                rw["lvl_sp"].blockSignals(False)
        finally:
            self._loading_slot = False
        self._refresh_piece_sub_combo()

    def _sync_elem_picker(self, item: dict[str, Any], se: dict[str, Any]) -> None:
        any_vis = False
        for kind_key, field_key, lbl_key in (
            ("re", "re_elems", "ench_rand_elem_lbl"),
            ("rr", "rr_elems", "ench_rand_res_lbl"),
        ):
            spec = item.get(kind_key)
            row = self._elem_rows[kind_key]
            if not spec:
                row["widget"].setVisible(False)
                continue
            any_vis = True
            val, max_n = int(spec[0]), max(1, min(3, int(spec[1])))
            chosen = [e for e in (se.get(field_key) or []) if e in VALID_ELEM_KEYS][:max_n]
            se[field_key] = chosen
            row["widget"].setVisible(True)
            row["label"].setText(tr(lbl_key, val=val, cur=len(chosen), n=max_n))
            for ek, btn in row["btns"].items():
                btn.blockSignals(True)
                btn.setChecked(ek in chosen)
                btn.blockSignals(False)
        self._elem_frame.setVisible(any_vis)

    def _on_elem_choice_clicked(self, kind_key: str, elem_key: str) -> None:
        if self._loading_slot or not self._active_slot:
            return
        item = self._cur_item()
        if item is None or not item.get(kind_key):
            return
        field_key = "re_elems" if kind_key == "re" else "rr_elems"
        max_n = max(1, min(3, int(item[kind_key][1])))
        se = self.enchants.setdefault(self._active_slot, {"sockets": [], "sub_id": 0, "re_elems": [], "rr_elems": []})
        chosen = [e for e in (se.get(field_key) or []) if e in VALID_ELEM_KEYS]
        if elem_key in chosen:
            chosen.remove(elem_key)
        else:
            if len(chosen) >= max_n:
                chosen.pop(0)
            chosen.append(elem_key)
        se[field_key] = chosen
        self._sync_elem_picker(item, se)
        self._refresh_list_row_label(self._active_slot)

    def _populate_shard_combo(self, row_idx: int, color_id: int, selected_shard_id: int) -> None:
        cb = self._sock_rows[row_idx]["sh_cb"]
        cb.blockSignals(True)
        cb.clear()
        cb.addItem(tr("ench_empty_socket"), 0)
        for sh in self._catalog.shards_for_color(color_id):
            is_dbl = self._active_slot in (sh.get("dbl") or ())
            tag = "  ★ ×2" if is_dbl else ""
            cb.addItem(f"{self._catalog.item_name(sh, self._lang)}{tag}", int(sh["id"]))
        ix = cb.findData(int(selected_shard_id))
        cb.setCurrentIndex(ix if ix >= 0 else 0)
        cb.blockSignals(False)

    def _update_socket_val_label(self, row_idx: int) -> None:
        rw = self._sock_rows[row_idx]
        sh_id = int(rw["sh_cb"].currentData() or 0)
        sh_lvl = rw["lvl_sp"].value()
        if sh_id <= 0:
            rw["val_l"].setText("—")
            rw["val_l"].setStyleSheet("color: #7c8491; font-size: 10px; background: transparent; border: none;")
            return
        st_k, st_v, is_dbl = self._catalog.shard_value_on_slot(sh_id, sh_lvl, self._active_slot)
        short = _stat_short_label(st_k)
        txt = f"+{st_v} {short}" + (" (×2)" if is_dbl else "")
        rw["val_l"].setText(txt)
        col = "#ffd85c" if is_dbl else "#8ce88a"
        rw["val_l"].setStyleSheet(f"color: {col}; font-size: 10px; font-weight: bold; background: transparent; border: none;")

    def _on_socket_count_changed(self, count: int) -> None:
        if self._loading_slot or not self._active_slot:
            return
        item = self._cur_item()
        if item is None:
            return
        max_sh_lvl = max_shard_level_for_item(int(item["lvl"]))
        se = self.enchants.setdefault(self._active_slot, {"sockets": [], "sub_id": 0})
        socks = list(se.get("sockets") or [])
        while len(socks) < count:
            socks.append({"color": (len(socks) % 3) + 1, "shard_id": 0, "level": max_sh_lvl})
        se["sockets"] = socks[:count]
        self._on_piece_selected(self.piece_list.currentRow())
        self._refresh_list_row_label(self._active_slot)

    def _on_socket_color_changed(self, row_idx: int) -> None:
        if self._loading_slot or not self._active_slot:
            return
        se = self.enchants.get(self._active_slot)
        if not se or row_idx >= len(se["sockets"]):
            return
        new_col = int(self._sock_rows[row_idx]["col_cb"].currentData() or 1)
        se["sockets"][row_idx]["color"] = new_col
        cur_sh = int(se["sockets"][row_idx].get("shard_id", 0) or 0)
        self._populate_shard_combo(row_idx, new_col, cur_sh)
        se["sockets"][row_idx]["shard_id"] = int(self._sock_rows[row_idx]["sh_cb"].currentData() or 0)
        self._update_socket_val_label(row_idx)
        self._refresh_piece_sub_combo()
        self._refresh_list_row_label(self._active_slot)

    def _on_socket_value_changed(self, row_idx: int) -> None:
        if self._loading_slot or not self._active_slot:
            return
        se = self.enchants.get(self._active_slot)
        if not se or row_idx >= len(se["sockets"]):
            return
        se["sockets"][row_idx]["shard_id"] = int(self._sock_rows[row_idx]["sh_cb"].currentData() or 0)
        se["sockets"][row_idx]["level"] = self._sock_rows[row_idx]["lvl_sp"].value()
        self._update_socket_val_label(row_idx)

    def _auto_fill_double_bonus(self) -> None:
        """Auto-fill all available sockets on the active piece with its best x2 double-bonus shards."""
        item = self._cur_item()
        if item is None or not self._active_slot:
            return
        max_cnt = min(4, int(item.get("sh", 0)))
        max_lvl = max_shard_level_for_item(int(item["lvl"]))
        dbl_shards = [s for s in self._catalog.shards if self._active_slot in (s.get("dbl") or ())]
        if not dbl_shards:
            dbl_shards = list(self._catalog.shards[:1])
        chosen = dbl_shards[0]
        se = self.enchants.setdefault(self._active_slot, {"sockets": [], "sub_id": 0})
        se["sockets"] = [
            {"color": int(chosen["col"]), "shard_id": int(chosen["id"]), "level": max_lvl}
            for _ in range(max_cnt)
        ]
        self._on_piece_selected(self.piece_list.currentRow())
        self._refresh_list_row_label(self._active_slot)

    def _refresh_piece_sub_combo(self) -> None:
        if not self._active_slot:
            return
        se = self.enchants.get(self._active_slot) or {"sockets": [], "sub_id": 0}
        colors = [int(s.get("color", 1)) for s in (se.get("sockets") or [])]
        self.pattern_preview_lbl.setText(_pattern_dots_html(colors) or "—")

        pool = (
            self._catalog.normal_subs
            if self.show_all_subs_cb.isChecked()
            else self._catalog.matching_sublimations(colors)
        )
        cur_sub = int(se.get("sub_id", 0) or 0)
        self.piece_sub_combo.blockSignals(True)
        self.piece_sub_combo.clear()
        self.piece_sub_combo.addItem(tr("ench_none"), 0)
        for s in pool:
            pat = s.get("pat") or []
            ok_tag = "" if sublimation_matches_sockets(pat, colors) else " ⚠"
            self.piece_sub_combo.addItem(
                _socket_dots_icon(pat, 9),
                f"{self._catalog.item_name(s, self._lang)}{ok_tag}",
                int(s["id"]),
            )
            sd = self._catalog.sublimation_desc(s, self._lang)
            if sd:
                self.piece_sub_combo.setItemData(self.piece_sub_combo.count() - 1, sd, Qt.ToolTipRole)
        ix = self.piece_sub_combo.findData(cur_sub)
        self.piece_sub_combo.setCurrentIndex(ix if ix >= 0 else 0)
        if ix < 0 and not self.show_all_subs_cb.isChecked():
            se["sub_id"] = 0
        self.piece_sub_combo.blockSignals(False)
        self._update_piece_sub_desc()

    def _format_sub_desc_html(self, sub_id: int | None, accent: str) -> str:
        if not sub_id or sub_id not in self._catalog.subs_by_id:
            return f'<span style="color:#7e8796;">{html.escape(tr("ench_sub_desc_empty"))}</span>'
        sub = self._catalog.subs_by_id[sub_id]
        nm = html.escape(self._catalog.item_name(sub, self._lang))
        mlvl = self._catalog.sublimation_max_level(sub)
        cap_tag = (
            f' <span style="color:#9eb0c2;">({html.escape(tr("ench_sub_max_lvl", n=mlvl))})</span>'
            if mlvl > 0
            else ""
        )
        desc = self._catalog.sublimation_desc(sub, self._lang)
        body = (
            html.escape(desc).replace("\n", "<br>")
            if desc
            else f'<i style="color:#8f98a6;">{html.escape(tr("ench_sub_desc_na"))}</i>'
        )
        return f'<b style="color:{accent};">✦ {nm}</b>{cap_tag}<br>{body}'

    def _update_piece_sub_desc(self) -> None:
        sub_id = int(self.piece_sub_combo.currentData() or 0)
        self.piece_sub_desc_lbl.setText(self._format_sub_desc_html(sub_id, "#ffd85c"))

    def _on_epic_relic_changed(self, _idx: int = 0) -> None:
        self.epic_sub_id = int(self.epic_sub_combo.currentData() or 0) or None
        self.relic_sub_id = int(self.relic_sub_combo.currentData() or 0) or None
        self._update_epic_relic_descs()

    def _update_epic_relic_descs(self) -> None:
        if self.epic_sub_id:
            self.epic_sub_desc_lbl.setText(self._format_sub_desc_html(self.epic_sub_id, "#ff6ec7"))
            self.epic_sub_desc_lbl.setVisible(True)
        else:
            self.epic_sub_desc_lbl.setVisible(False)
        if self.relic_sub_id:
            self.relic_sub_desc_lbl.setText(self._format_sub_desc_html(self.relic_sub_id, "#d966ff"))
            self.relic_sub_desc_lbl.setVisible(True)
        else:
            self.relic_sub_desc_lbl.setVisible(False)

    def _on_piece_sub_changed(self, _idx: int) -> None:
        if self._loading_slot or not self._active_slot:
            return
        se = self.enchants.setdefault(self._active_slot, {"sockets": [], "sub_id": 0})
        se["sub_id"] = int(self.piece_sub_combo.currentData() or 0)
        self._refresh_list_row_label(self._active_slot)
        self._update_piece_sub_desc()


class _AptitudesDialog(WakfuDialog):
    """Official 5-category Wakfu Aptitudes editor with live level budgets & quick DD presets."""

    def __init__(
        self,
        level: int,
        aptitudes: dict[str, int],
        parent: QWidget | None = None,
    ) -> None:
        self._level = max(1, min(245, int(level)))
        super().__init__(
            parent,
            title=f"{tr('apt_dlg_title')} (Nv. {self._level})",
            icon_name="trophy",
            on_top=True,
            resizable=True,
        )
        self._budgets = aptitude_budgets(self._level)
        self.aptitudes: dict[str, int] = {str(k): max(0, int(v or 0)) for k, v in (aptitudes or {}).items()}
        self._spins: dict[str, QSpinBox] = {}
        self._val_lbls: dict[str, QLabel] = {}
        self._cat_lbls: dict[str, QLabel] = {}
        self._updating = False

        self.resize(550, 425)
        self.setStyleSheet(
            _DIALOG_BASE_QSS
            + "QTabWidget::pane { border: 1px solid #3c4350; background: #1a1e26; border-radius: 5px; }"
            "QTabBar::tab { background: #1e232c; color: #aeb6c2; padding: 6px 10px; "
            "border: 1px solid #353c48; border-bottom: none; border-top-left-radius: 4px; border-top-right-radius: 4px; font-size: 10px; font-weight: bold; }"
            "QTabBar::tab:selected { background: rgba(98, 86, 56, 225); color: #fff6dc; border-color: #e8d189; }"
        )

        root = self.body_layout

        tabs = QTabWidget()
        cat_titles = (
            ("int", "apt_cat_int"),
            ("str", "apt_cat_str"),
            ("agi", "apt_cat_agi"),
            ("cha", "apt_cat_cha"),
            ("maj", "apt_cat_maj"),
        )
        for cat_key, c_i18n in cat_titles:
            page = QWidget()
            pl = QVBoxLayout(page)
            pl.setContentsMargins(10, 8, 10, 8)
            pl.setSpacing(6)

            rem_lbl = QLabel("")
            rem_lbl.setStyleSheet("color: #f0c869; font-size: 11px; font-weight: bold;")
            self._cat_lbls[cat_key] = rem_lbl
            pl.addWidget(rem_lbl)

            grid = QGridLayout()
            grid.setSpacing(6)
            grid.setColumnStretch(0, 1)
            for row_i, (akey, lkey, cap, _eff) in enumerate(APTITUDE_DEFS[cat_key]):
                lbl = QLabel(tr(lkey))
                lbl.setStyleSheet("color: #e6dfd0; font-size: 11px;")
                sp = QSpinBox()
                sp.setFixedWidth(102)
                sp.setRange(0, cap if cap is not None else self._budgets[cat_key])
                sp.setValue(min(sp.maximum(), self.aptitudes.get(akey, 0)))
                if cap is not None:
                    sp.setSuffix(f" / {cap}")
                sp.valueChanged.connect(lambda _v, ck=cat_key, ak=akey: self._on_spin_changed(ck, ak))
                vl = QLabel("—")
                vl.setFixedWidth(128)
                vl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                vl.setStyleSheet("color: #6b7280; font-size: 10px; font-weight: bold;")
                self._spins[akey] = sp
                self._val_lbls[akey] = vl
                grid.addWidget(lbl, row_i, 0)
                grid.addWidget(sp, row_i, 1)
                grid.addWidget(vl, row_i, 2)
            pl.addLayout(grid)
            pl.addStretch(1)
            tabs.addTab(page, tr(c_i18n))
        root.addWidget(tabs, 1)

        # Quick Presets + Save row
        btn_row = QHBoxLayout()
        for label_key, mode in (
            ("apt_preset_dist", "dist"),
            ("apt_preset_melee", "melee"),
            ("apt_preset_reset", "reset"),
        ):
            pb = QPushButton(tr(label_key))
            pb.clicked.connect(lambda _c=False, m=mode: self._apply_preset(m))
            btn_row.addWidget(pb)
        btn_row.addStretch(1)
        ok_btn = QPushButton(tr("ench_apply_btn"))
        ok_btn.setStyleSheet(
            "QPushButton { background: rgba(98, 86, 56, 235); color: #fff6dc; "
            "border: 1px solid #e8d189; border-radius: 4px; padding: 5px 14px; font-weight: bold; }"
        )
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        root.addLayout(btn_row)

        self._sync_all_categories()

    def _on_spin_changed(self, cat_key: str, akey: str) -> None:
        if self._updating:
            return
        self._sync_category(cat_key, changed_key=akey)

    def _sync_category(self, cat_key: str, changed_key: str = "") -> None:
        budget = self._budgets[cat_key]
        keys = [d[0] for d in APTITUDE_DEFS[cat_key]]
        spent = sum(self._spins[k].value() for k in keys)
        if spent > budget and changed_key:
            excess = spent - budget
            self._updating = True
            self._spins[changed_key].setValue(max(0, self._spins[changed_key].value() - excess))
            self._updating = False
            spent = sum(self._spins[k].value() for k in keys)
        rem = max(0, budget - spent)
        for akey, _lkey, _cap, eff in APTITUDE_DEFS[cat_key]:
            pts = self._spins[akey].value()
            self.aptitudes[akey] = pts
            vl = self._val_lbls.get(akey)
            if vl is not None:
                if pts <= 0:
                    vl.setText("—")
                    vl.setStyleSheet("color: #5b6370; font-size: 10px; font-weight: bold;")
                else:
                    parts: list[str] = []
                    for ek, ev in eff.items():
                        tot = pts * ev
                        if ek == "hp_pct":
                            parts.append(f"+{tot}% {tr('bld_st_hp')}")
                        elif ek == "barrier":
                            parts.append(tr("state_lvl", lvl=tot))
                        else:
                            parts.append(f"+{tot} {_stat_short_label(ek)}")
                    vl.setText(" · ".join(parts))
                    vl.setStyleSheet("color: #8ce88a; font-size: 10px; font-weight: bold;")
        col = "#8ce88a" if rem == 0 else "#f0c869"
        self._cat_lbls[cat_key].setStyleSheet(f"color: {col}; font-size: 11px; font-weight: bold;")
        self._cat_lbls[cat_key].setText(tr("apt_points_rem", rem=rem, total=budget))

    def _sync_all_categories(self) -> None:
        for ck in APTITUDE_DEFS:
            self._sync_category(ck)

    def _apply_preset(self, mode: str) -> None:
        self._updating = True
        try:
            for sp in self._spins.values():
                sp.setValue(0)
            if mode in ("dist", "melee"):
                b = self._budgets
                # Intelligence: 10 Res Elem + rest %HP
                r_int = min(10, b["int"])
                self._spins["int_res"].setValue(r_int)
                self._spins["int_hp_pct"].setValue(max(0, b["int"] - r_int))
                # Strength: 20 Dist/Melee + rest Elem
                prim = "str_dist" if mode == "dist" else "str_melee"
                p_str = min(20, b["str"])
                self._spins[prim].setValue(p_str)
                self._spins["str_elem"].setValue(max(0, b["str"] - p_str))
                # Agility: Dodge (dist) or Lock (melee) + 20 Willpower
                w_agi = min(20, b["agi"])
                self._spins["agi_will"].setValue(w_agi)
                self._spins["agi_dodge" if mode == "dist" else "agi_lock"].setValue(max(0, b["agi"] - w_agi))
                # Fortune: 20 %Crit + rest Crit Mastery
                c_cha = min(20, b["cha"])
                self._spins["cha_crit_pct"].setValue(c_cha)
                self._spins["cha_crit_m"].setValue(max(0, b["cha"] - c_cha))
                # Major: AP, MP, Range/Res, %DI up to budget
                order = (
                    ["maj_ap", "maj_mp", "maj_range", "maj_di"]
                    if mode == "dist"
                    else ["maj_ap", "maj_mp", "maj_di", "maj_res"]
                )
                for mk in order[: b["maj"]]:
                    self._spins[mk].setValue(1)
        finally:
            self._updating = False
        self._sync_all_categories()


class BuildCompareDialog(WakfuDialog):
    """Side-by-side Wakfu-styled stat comparison between the current build and a saved build."""

    _STAT_KEYS: tuple[str, ...] = (
        "hp",
        "ap",
        "mp",
        "wp",
        "range",
        "crit",
        "block",
        "elem_mastery",
        "mastery_fire",
        "mastery_water",
        "mastery_earth",
        "mastery_air",
        "crit_mastery",
        "rear_mastery",
        "melee_mastery",
        "dist_mastery",
        "st_mastery",
        "aoe_mastery",
        "heal_mastery",
        "berserk_mastery",
        "dodge",
        "lock",
        "init",
        "wisdom",
        "pp",
        "elem_res",
    )

    def __init__(
        self,
        catalog: BuilderCatalog,
        current_name: str,
        current_snapshot: dict[str, Any],
        builds: dict[str, Any],
        other_names: list[str],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent, title=tr("bld_compare_title"), icon_name="cog", on_top=True)
        self._catalog = catalog
        self._cur_name = current_name
        self._cur_snap = current_snapshot
        self._builds = builds
        self.setMinimumSize(540, 520)

        top = QHBoxLayout()
        top.setSpacing(8)
        lbl_vs = QLabel(tr("bld_compare_vs"))
        lbl_vs.setStyleSheet("color: #f6dc7e; font-size: 11px; font-weight: bold;")
        top.addWidget(lbl_vs)

        self.other_combo = QComboBox()
        for nm in other_names:
            self.other_combo.addItem(nm, nm)
        self.other_combo.currentIndexChanged.connect(self._refresh_table)
        top.addWidget(self.other_combo, 1)
        self.body_layout.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(6, 6, 6, 6)
        self._grid.setHorizontalSpacing(10)
        self._grid.setVerticalSpacing(4)
        scroll.setWidget(self._grid_host)
        self.body_layout.addWidget(scroll, 1)

        close_btn = QPushButton(tr("btn_close"))
        close_btn.clicked.connect(self.accept)
        self.body_layout.addWidget(close_btn, 0, Qt.AlignRight)
        self._refresh_table()

    def _compute_snap(self, snap: dict[str, Any]) -> dict[str, int]:
        res = self._catalog.compute_build_totals(
            level=int(snap.get("level", 230) or 230),
            slots={str(k): int(v) for k, v in (snap.get("slots") or {}).items() if v},
            enchants=snap.get("enchants") or {},
            epic_sub_id=snap.get("epic_sub_id"),
            relic_sub_id=snap.get("relic_sub_id"),
            aptitudes=snap.get("aptitudes") or {},
            guild_bonus=bool(snap.get("guild_bonus", False)),
        )
        return dict(res.get("stats") or {})

    def _refresh_table(self) -> None:
        while self._grid.count():
            it = self._grid.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

        other_name = str(self.other_combo.currentData() or "")
        other_snap = self._builds.get(other_name) or {}
        s_cur = self._compute_snap(self._cur_snap)
        s_oth = self._compute_snap(other_snap)

        headers = (
            ("Stat", Qt.AlignLeft, "#f6dc7e"),
            (self._cur_name, Qt.AlignRight, "#7de6f2"),
            (other_name or "—", Qt.AlignRight, "#cfd6e0"),
            (tr("bld_compare_diff"), Qt.AlignRight, "#f6dc7e"),
        )
        for col, (txt, align, col_hex) in enumerate(headers):
            hl = QLabel(txt)
            hl.setAlignment(align)
            hl.setStyleSheet(
                f"color: {col_hex}; font-size: 10.5px; font-weight: bold; "
                "border-bottom: 1px solid #4e4226; padding-bottom: 4px;"
            )
            self._grid.addWidget(hl, 0, col)

        for r_idx, sk in enumerate(self._STAT_KEYS, start=1):
            v1 = int(s_cur.get(sk, 0) or 0)
            v2 = int(s_oth.get(sk, 0) or 0)
            diff = v1 - v2
            suffix = "%" if sk in ("crit", "block") else ""

            n_lbl = QLabel(_stat_short_label(sk))
            n_lbl.setStyleSheet("color: #dce3ee; font-size: 10.5px; font-weight: bold;")
            c1 = QLabel(f"{v1:,}{suffix}")
            c1.setAlignment(Qt.AlignRight)
            c1.setStyleSheet("color: #ffffff; font-size: 10.5px;")
            c2 = QLabel(f"{v2:,}{suffix}")
            c2.setAlignment(Qt.AlignRight)
            c2.setStyleSheet("color: #aeb8c4; font-size: 10.5px;")

            if diff > 0:
                d_txt, d_col = f"+{diff:,}{suffix}", "#7de68a"
            elif diff < 0:
                d_txt, d_col = f"{diff:,}{suffix}", "#e8767e"
            else:
                d_txt, d_col = "—", "#6b7684"
            cd = QLabel(d_txt)
            cd.setAlignment(Qt.AlignRight)
            cd.setStyleSheet(f"color: {d_col}; font-size: 10.5px; font-weight: bold;")

            self._grid.addWidget(n_lbl, r_idx, 0)
            self._grid.addWidget(c1, r_idx, 1)
            self._grid.addWidget(c2, r_idx, 2)
            self._grid.addWidget(cd, r_idx, 3)
        self._grid.setColumnStretch(0, 2)
        self._grid.setColumnStretch(1, 1)
        self._grid.setColumnStretch(2, 1)
        self._grid.setColumnStretch(3, 1)


class BuilderView(QWidget):
    """Visual 14-slot Wakfu Equipment Builder + Shards/Sublimations + Aptitudes + Characteristics Panel."""

    def __init__(
        self,
        base_dir: Path,
        on_save_builds: Callable[[dict[str, Any]], None] | None = None,
        on_send_to_calc: Callable[[str, dict[str, int]], None] | None = None,
        catalog_override: BuilderCatalog | None = None,
    ) -> None:
        super().__init__()
        from ui_common import _FitWidthScrollArea, _SCROLLBAR_QSS, _bind_i18n

        self._base_dir = Path(base_dir)
        self._on_save_builds = on_save_builds
        self._on_send_to_calc = on_send_to_calc
        self._scroll_cls = _FitWidthScrollArea
        self._scrollbar_qss = _SCROLLBAR_QSS
        self._bind_i18n = _bind_i18n

        self.catalog: BuilderCatalog | None = catalog_override
        self._fetch_worker: _CatalogFetchWorker | None = None
        self._auto_fetch_attempted: bool = False

        self._builds: dict[str, dict[str, Any]] = {}
        self._active_build_name: str = ""
        self._current_level: int = 230
        self._current_slots: dict[str, int] = {}
        self._current_enchants: dict[str, dict[str, Any]] = {}
        self._current_epic_sub: int | None = None
        self._current_relic_sub: int | None = None
        self._current_aptitudes: dict[str, int] = {}
        self._current_guild_bonus: bool = False
        self._builds_loaded: bool = False
        self._last_breed: int | None = 20
        self._last_sex: int = 0
        self._override_breed: int = 0
        self._override_sex: int | None = None
        self._last_dofus_key: str = "emeraude"
        self._last_totals: dict[str, Any] = {}

        if self.catalog is None:
            cached = load_cached_catalog(self._base_dir)
            if cached is not None:
                self.catalog = BuilderCatalog(cached)

        self._build_ui()
        self._refresh_builder()

    def _build_ui(self) -> None:
        self.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        combo_css = (
            "QComboBox { background: #1c2028; color: #f4e6bf; border: 1px solid #595243; "
            "border-radius: 4px; padding: 2px 7px; font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #e8d189; }"
            "QComboBox QAbstractItemView { background: #1d2128; color: #f5efe1; "
            "selection-background-color: #4c4435; border: 1px solid #756950; }"
        )
        btn_css = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3340, stop:1 #1b2029); "
            "color: #f0eadc; border: 1px solid #485364; border-left: 3px solid #6b7a8e; border-radius: 5px; "
            "font-size: 10px; font-weight: bold; padding: 3px 10px; }"
            "QPushButton:hover { background: #463f31; border-color: #fae492; border-left-color: #ffffff; color: #ffffff; }"
        )

        # --- Top Bar: Level + Build Preset Manager + Catalog Status ---
        bar = QFrame()
        bar.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(26, 32, 42, 240), stop:1 rgba(18, 22, 30, 245)); "
            "border: 1px solid #445062; border-left: 3px solid #48b9c7; border-radius: 6px; }"
        )
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(8, 5, 8, 5)
        bl.setSpacing(6)

        lvl_lbl = self._bind_i18n(QLabel(tr("bld_lvl_lbl")), "bld_lvl_lbl")
        lvl_lbl.setStyleSheet("color: #9ea5b0; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        bl.addWidget(lvl_lbl)

        self.level_spin = QSpinBox()
        self.level_spin.setRange(1, 245)
        self.level_spin.setValue(self._current_level)
        self.level_spin.setFixedHeight(24)
        self.level_spin.setStyleSheet(
            "QSpinBox { background: #141820; color: #f6e7b8; border: 1px solid #595243; "
            "border-radius: 4px; padding: 1px 5px; font-size: 10px; font-weight: bold; }"
        )
        self.level_spin.valueChanged.connect(self._on_level_changed)
        bl.addWidget(self.level_spin)

        b_lbl = self._bind_i18n(QLabel(tr("bld_preset_lbl")), "bld_preset_lbl")
        b_lbl.setStyleSheet("color: #9ea5b0; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        bl.addWidget(b_lbl)

        self.preset_combo = QComboBox()
        self.preset_combo.setEditable(True)
        self.preset_combo.setInsertPolicy(QComboBox.NoInsert)
        self.preset_combo.setFixedHeight(24)
        self.preset_combo.setMinimumWidth(135)
        self.preset_combo.setMaximumWidth(190)
        self.preset_combo.setStyleSheet(combo_css)
        if self.preset_combo.lineEdit() is not None:
            self.preset_combo.lineEdit().setPlaceholderText(tr("bld_preset_ph"))
        self.preset_combo.activated[str].connect(self._on_preset_selected)
        bl.addWidget(self.preset_combo)

        self.save_build_btn = self._bind_i18n(QPushButton(tr("bld_save_btn")), "bld_save_btn")
        self.save_build_btn.setFixedHeight(24)
        self.save_build_btn.setCursor(Qt.PointingHandCursor)
        self.save_build_btn.setStyleSheet(btn_css)
        self.save_build_btn.clicked.connect(self._save_current_preset)
        bl.addWidget(self.save_build_btn)

        self.del_build_btn = self._bind_i18n(QPushButton(tr("bld_del_btn")), "bld_del_btn")
        self.del_build_btn.setFixedHeight(24)
        self.del_build_btn.setCursor(Qt.PointingHandCursor)
        self.del_build_btn.setStyleSheet(btn_css)
        self.del_build_btn.clicked.connect(self._delete_current_preset)
        bl.addWidget(self.del_build_btn)

        self.compare_build_btn = self._bind_i18n(
            QPushButton(tr("bld_compare_btn")), "bld_compare_btn"
        )
        self.compare_build_btn.setFixedHeight(24)
        self.compare_build_btn.setCursor(Qt.PointingHandCursor)
        self.compare_build_btn.setStyleSheet(btn_css)
        self.compare_build_btn.clicked.connect(self._open_compare_dialog)
        bl.addWidget(self.compare_build_btn)

        bl.addStretch(1)

        self.catalog_status_lbl = QLabel("")
        self.catalog_status_lbl.setStyleSheet(
            "color: #96e0b4; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        bl.addWidget(self.catalog_status_lbl)

        self.sync_cat_btn = self._bind_i18n(
            QPushButton(tr("bld_sync_btn")), "bld_sync_btn", tip_key="bld_sync_tip"
        )
        self.sync_cat_btn.setFixedHeight(24)
        self.sync_cat_btn.setCursor(Qt.PointingHandCursor)
        self.sync_cat_btn.setStyleSheet(btn_css)
        self.sync_cat_btn.clicked.connect(lambda: self.ensure_catalog_loaded(force_refresh=True))
        bl.addWidget(self.sync_cat_btn)
        root.addWidget(bar)

        # --- Main Splitter: Left 14-Slot Paperdoll | Right Characteristics Panel ---
        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(5)

        doll_frame = QFrame()
        doll_frame.setObjectName("builderDoll")
        doll_frame.setStyleSheet(
            "QFrame#builderDoll { background: rgba(22, 26, 33, 236); "
            "border: 1px solid #444b57; border-radius: 6px; }"
        )
        dl = QVBoxLayout(doll_frame)
        dl.setContentsMargins(8, 7, 8, 7)
        dl.setSpacing(6)

        paperdoll_row = QHBoxLayout()
        paperdoll_row.setSpacing(8)

        self.slot_buttons: dict[str, _EquipSlotButton] = {}
        left_col = QVBoxLayout()
        left_col.setSpacing(5)
        for skey, lbl_key in LEFT_SLOTS:
            btn = _EquipSlotButton(skey, lbl_key)
            btn.clicked.connect(lambda _c=False, k=skey: self._open_slot_picker(k))
            btn.right_clicked.connect(self._unequip_slot)
            self.slot_buttons[skey] = btn
            left_col.addWidget(btn)
        left_col.addStretch(1)
        paperdoll_row.addLayout(left_col)

        center_col = QVBoxLayout()
        center_col.setSpacing(5)

        # Direct Class & Gender selector so the user can preview any class art without waiting on logs
        char_row = QHBoxLayout()
        char_row.setSpacing(4)
        self.breed_combo = QComboBox()
        self.breed_combo.setFixedHeight(23)
        self.breed_combo.setStyleSheet(combo_css)
        self.breed_combo.addItem(tr("bld_class_auto"), 0)
        for bid in sorted(BREED_NAMES.keys(), key=lambda x: breed_name(x).lower()):
            self.breed_combo.addItem(breed_name(bid), bid)
        self.breed_combo.currentIndexChanged.connect(self._on_breed_override_changed)
        char_row.addWidget(self.breed_combo, 1)

        self.sex_btn = QPushButton("♂")
        self.sex_btn.setFixedSize(26, 23)
        self.sex_btn.setCursor(Qt.PointingHandCursor)
        self.sex_btn.setToolTip(tr("bld_sex_tip"))
        self.sex_btn.setStyleSheet(btn_css)
        self.sex_btn.clicked.connect(self._on_sex_toggle)
        char_row.addWidget(self.sex_btn)
        center_col.addLayout(char_row)

        self.doll_art = _DollBackdropWidget()
        center_col.addWidget(self.doll_art, 1)

        self.rules_badge_lbl = QLabel("")
        self.rules_badge_lbl.setAlignment(Qt.AlignCenter)
        self.rules_badge_lbl.setTextFormat(Qt.RichText)
        self.rules_badge_lbl.setStyleSheet(
            "background: rgba(16, 20, 26, 215); border: 1px solid #3c4350; "
            "border-radius: 4px; padding: 3px 6px; font-size: 9px;"
        )
        center_col.addWidget(self.rules_badge_lbl)

        # Paso 2 quick buttons: Engarces/Sublimaciones & Aptitudes
        p2_row = QHBoxLayout()
        p2_row.setSpacing(6)
        self.enchant_btn = QPushButton(tr("bld_ench_btn", n=0))
        self.enchant_btn.setFixedHeight(28)
        self.enchant_btn.setCursor(Qt.PointingHandCursor)
        self.enchant_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(96, 62, 128, 235), stop:1 rgba(52, 34, 72, 240)); "
            "color: #f8edff; border: 1px solid #c690f2; border-left: 3px solid #e8c4ff; "
            "border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 2px 8px; }"
            "QPushButton:hover { background: rgba(118, 76, 154, 245); border-color: #f2dc7e; }"
        )
        self.enchant_btn.clicked.connect(lambda: self._open_enchant_dialog(""))
        p2_row.addWidget(self.enchant_btn, 1)

        self.aptitudes_btn = QPushButton(tr("bld_apt_btn", used=0, total=232))
        self.aptitudes_btn.setFixedHeight(28)
        self.aptitudes_btn.setCursor(Qt.PointingHandCursor)
        self.aptitudes_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(38, 102, 96, 235), stop:1 rgba(20, 56, 54, 240)); "
            "color: #ebfffb; border: 1px solid #66d4c4; border-left: 3px solid #a8fff0; "
            "border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 2px 8px; }"
            "QPushButton:hover { background: rgba(48, 126, 118, 245); border-color: #f2dc7e; }"
        )
        self.aptitudes_btn.clicked.connect(self._open_aptitudes_dialog)
        p2_row.addWidget(self.aptitudes_btn, 1)

        self.guild_bonus_btn = QPushButton(tr("bld_guild_off"))
        self.guild_bonus_btn.setCheckable(True)
        self.guild_bonus_btn.setFixedHeight(28)
        self.guild_bonus_btn.setCursor(Qt.PointingHandCursor)
        self.guild_bonus_btn.setToolTip(tr("bld_guild_tip"))
        self.guild_bonus_btn.setStyleSheet(
            "QPushButton { background: rgba(24, 30, 42, 232); color: #b9c2d0; "
            "border: 1px solid #485264; border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 2px 8px; }"
            "QPushButton:checked { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(124, 100, 48, 240), stop:1 rgba(68, 52, 24, 244)); "
            "color: #fff6dc; border: 1px solid #f6dc7e; border-left: 3px solid #f6dc7e; }"
            "QPushButton:hover { border-color: #f6dc7e; }"
        )
        self.guild_bonus_btn.toggled.connect(self.set_guild_bonus)
        p2_row.addWidget(self.guild_bonus_btn, 1)
        center_col.addLayout(p2_row)

        self.subs_summary_lbl = QLabel("")
        self.subs_summary_lbl.setAlignment(Qt.AlignCenter)
        self.subs_summary_lbl.setTextFormat(Qt.RichText)
        self.subs_summary_lbl.setWordWrap(True)
        self.subs_summary_lbl.setStyleSheet("color: #c8bfa4; font-size: 9px; background: transparent; border: none;")
        self.subs_summary_lbl.hide()
        center_col.addWidget(self.subs_summary_lbl)

        self.notice_lbl = QLabel(tr("bld_click_hint"))
        self.notice_lbl.setAlignment(Qt.AlignCenter)
        self.notice_lbl.setWordWrap(True)
        self.notice_lbl.setStyleSheet("color: #8f98a6; font-size: 9px; background: transparent; border: none;")
        center_col.addWidget(self.notice_lbl)
        paperdoll_row.addLayout(center_col, 1)

        right_col = QVBoxLayout()
        right_col.setSpacing(5)
        for skey, lbl_key in RIGHT_SLOTS:
            btn = _EquipSlotButton(skey, lbl_key)
            btn.clicked.connect(lambda _c=False, k=skey: self._open_slot_picker(k))
            btn.right_clicked.connect(self._unequip_slot)
            self.slot_buttons[skey] = btn
            right_col.addWidget(btn)
        right_col.addStretch(1)
        paperdoll_row.addLayout(right_col)

        dl.addLayout(paperdoll_row, 1)
        split.addWidget(doll_frame)

        # RIGHT: Full Wakfu Characteristics Panel + Send to Calc A/B
        stats_frame = QFrame()
        stats_frame.setObjectName("builderStats")
        stats_frame.setStyleSheet(
            "QFrame#builderStats { background: rgba(22, 26, 33, 236); "
            "border: 1px solid #444b57; border-radius: 6px; }"
        )
        sfl = QVBoxLayout(stats_frame)
        sfl.setContentsMargins(8, 7, 8, 7)
        sfl.setSpacing(6)

        stats_inner = QWidget()
        stats_inner.setStyleSheet("background: transparent;")
        sil = QVBoxLayout(stats_inner)
        sil.setContentsMargins(0, 0, 2, 0)
        sil.setSpacing(7)

        prim_grid = QGridLayout()
        prim_grid.setSpacing(5)
        self._stat_val_lbls: dict[str, QLabel] = {}

        def _make_stat_tile(key: str, ico: str, lbl_txt: str, color: str) -> QFrame:
            box = QFrame()
            box.setStyleSheet(
                f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(32, 38, 49, 232), stop:1 rgba(18, 22, 30, 238)); "
                f"border: 1px solid #3f495a; border-left: 3px solid {color}; border-radius: 5px; }}"
            )
            hl = QHBoxLayout(box)
            hl.setContentsMargins(7, 5, 8, 5)
            hl.setSpacing(6)
            il = QLabel()
            il.setFixedSize(16, 16)
            il.setStyleSheet("background: transparent; border: none;")
            pm = load_game_qpixmap(ico, 15)
            if pm is not None and not pm.isNull():
                il.setPixmap(pm)
            hl.addWidget(il)
            nl = self._bind_i18n(QLabel(tr(lbl_txt)), lbl_txt)
            nl.setStyleSheet("color: #b4c2ce; font-size: 9.5px; font-weight: bold; background: transparent; border: none;")
            hl.addWidget(nl, 1)
            vl = QLabel("0")
            vl.setStyleSheet(f"color: {color}; font-size: 12.5px; font-weight: bold; background: transparent; border: none;")
            hl.addWidget(vl)
            self._stat_val_lbls[key] = vl
            return box

        prim_specs = (
            ("hp", "hp", "bld_st_hp", "#ef7b7b", 0, 0),
            ("ap", "stat_ap", "bld_st_ap", "#6fc2e8", 0, 1),
            ("mp", "stat_mp", "bld_st_mp", "#7ee08f", 0, 2),
            ("wp", "stat_wp", "bld_st_wp", "#63d8e6", 0, 3),
            ("range", "stat_range", "bld_st_range", "#f0c869", 1, 0),
            ("control", "stat_control", "bld_st_control", "#a8e07c", 1, 1),
            ("crit_pct", "stat_crit_pct", "bld_st_crit_pct", "#ffd85c", 1, 2),
            ("di", "damage", "bld_st_di", "#ffae52", 1, 3),
        )
        for k, ico, lbl, col, r, c in prim_specs:
            prim_grid.addWidget(_make_stat_tile(k, ico, lbl, col), r, c)
        sil.addLayout(prim_grid)

        el_hdr = self._bind_i18n(QLabel(tr("bld_sec_elements")), "bld_sec_elements")
        el_hdr.setStyleSheet("color: #e8d189; font-size: 9px; font-weight: bold; letter-spacing: 0.4px;")
        sil.addWidget(el_hdr)

        el_grid = QGridLayout()
        el_grid.setSpacing(5)
        for idx, (ek, m_ico, el_name, ecol) in enumerate(
            (
                ("fire", "elem_fuego", "bld_st_fire", "#f27d5f"),
                ("water", "elem_agua", "bld_st_water", "#5ec6f2"),
                ("earth", "elem_tierra", "bld_st_earth", "#9ad15c"),
                ("air", "elem_aire", "bld_st_air", "#c896f5"),
            )
        ):
            card = QFrame()
            ec = QColor(ecol)
            card.setStyleSheet(
                f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba({ec.red()}, {ec.green()}, {ec.blue()}, 44), stop:0.65 rgba(22, 26, 35, 236), stop:1 rgba(15, 19, 26, 242)); "
                f"border: 1px solid rgba({ec.red()}, {ec.green()}, {ec.blue()}, 145); border-left: 3px solid {ecol}; border-radius: 6px; }}"
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(8, 5, 7, 6)
            cl.setSpacing(2)

            top_r = QHBoxLayout()
            top_r.setSpacing(5)
            ic = QLabel()
            ic.setFixedSize(15, 15)
            ic.setStyleSheet("background: transparent; border: none;")
            pm = load_game_qpixmap(m_ico, 15)
            if pm is not None and not pm.isNull():
                ic.setPixmap(pm)
            top_r.addWidget(ic)
            nm = self._bind_i18n(QLabel(tr(el_name).upper()), el_name)
            nm.setStyleSheet(f"color: {ecol}; font-size: 9.5px; font-weight: bold; letter-spacing: 0.4px; background: transparent; border: none;")
            top_r.addWidget(nm, 1)
            cl.addLayout(top_r)

            mv = QLabel("0")
            mv.setStyleSheet("color: #fff8e6; font-size: 14.5px; font-weight: bold; background: transparent; border: none;")
            rv = QLabel("0% (0)")
            rv.setStyleSheet("color: #aec4d2; font-size: 9.5px; font-weight: bold; background: transparent; border: none;")
            cl.addWidget(mv)
            cl.addWidget(rv)
            self._stat_val_lbls[f"eff_m_{ek}"] = mv
            self._stat_val_lbls[f"eff_r_{ek}"] = rv
            el_grid.addWidget(card, 0, idx)
        sil.addLayout(el_grid)

        m_hdr = self._bind_i18n(QLabel(tr("bld_sec_masteries")), "bld_sec_masteries")
        m_hdr.setStyleSheet("color: #e8d189; font-size: 9px; font-weight: bold; letter-spacing: 0.4px;")
        sil.addWidget(m_hdr)

        m_grid = QGridLayout()
        m_grid.setSpacing(4)
        for idx, (sk, ico, lbl, col) in enumerate(
            (
                ("dist_mastery", "stat_dist", "bld_st_dist", "#7cc8f0"),
                ("melee_mastery", "stat_melee", "bld_st_melee", "#f29b6e"),
                ("crit_mastery", "crit", "bld_st_crit_m", "#ffd85c"),
                ("rear_mastery", "stat_rear", "bld_st_rear", "#d39cf5"),
                ("berserk_mastery", "stat_berserk", "bld_st_berserk", "#ef7b7b"),
                ("heal_mastery", "heal", "bld_st_heal", "#7ee08f"),
            )
        ):
            m_grid.addWidget(_make_stat_tile(sk, ico, lbl, col), idx // 2, idx % 2)
        sil.addLayout(m_grid)

        u_hdr = self._bind_i18n(QLabel(tr("bld_sec_secondary")), "bld_sec_secondary")
        u_hdr.setStyleSheet("color: #e8d189; font-size: 9px; font-weight: bold; letter-spacing: 0.4px;")
        sil.addWidget(u_hdr)

        u_grid = QGridLayout()
        u_grid.setSpacing(4)
        for idx, (sk, ico, lbl, col) in enumerate(
            (
                ("block", "block", "bld_st_block", "#8db8e8"),
                ("willpower", "stat_will", "bld_st_will", "#c79cf5"),
                ("dodge", "stat_dodge", "bld_st_dodge", "#96e0b4"),
                ("lock", "stat_lock", "bld_st_lock", "#e5b472"),
                ("init", "stat_init", "bld_st_init", "#e8d189"),
                ("crit_res", "stat_res_crit", "bld_st_crit_res", "#a5c8e8"),
                ("rear_res", "stat_res_rear", "bld_st_rear_res", "#a5c8e8"),
                ("wisdom", "stat_wis", "bld_st_wis", "#b8e096"),
            )
        ):
            u_grid.addWidget(_make_stat_tile(sk, ico, lbl, col), idx // 2, idx % 2)
        sil.addLayout(u_grid)
        sil.addStretch(1)

        sc = self._scroll_cls()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setStyleSheet("QScrollArea { background: transparent; border: none; }" + self._scrollbar_qss)
        sc.setWidget(stats_inner)
        sfl.addWidget(sc, 1)

        act_row = QHBoxLayout()
        act_row.setSpacing(7)
        self.send_a_btn = self._bind_i18n(QPushButton(tr("bld_send_a")), "bld_send_a")
        self.send_a_btn.setFixedHeight(30)
        self.send_a_btn.setCursor(Qt.PointingHandCursor)
        self.send_a_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(42, 108, 136, 238), stop:1 rgba(22, 56, 76, 240)); "
            "color: #eefaff; border: 1px solid #6fc2e8; border-left: 3px solid #a8e4ff; "
            "border-radius: 5px; font-size: 10.5px; font-weight: bold; padding: 3px 12px; }"
            "QPushButton:hover { background: rgba(54, 132, 164, 245); border-color: #fae492; }"
        )
        self.send_a_btn.clicked.connect(lambda: self._send_to_calc("a"))
        act_row.addWidget(self.send_a_btn, 1)

        self.send_b_btn = self._bind_i18n(QPushButton(tr("bld_send_b")), "bld_send_b")
        self.send_b_btn.setFixedHeight(30)
        self.send_b_btn.setCursor(Qt.PointingHandCursor)
        self.send_b_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(132, 108, 52, 238), stop:1 rgba(72, 58, 28, 240)); "
            "color: #fff8e2; border: 1px solid #f0c869; border-left: 3px solid #fff2b2; "
            "border-radius: 5px; font-size: 10.5px; font-weight: bold; padding: 3px 12px; }"
            "QPushButton:hover { background: rgba(158, 130, 64, 245); border-color: #ffffff; }"
        )
        self.send_b_btn.clicked.connect(lambda: self._send_to_calc("b"))
        act_row.addWidget(self.send_b_btn, 1)
        sfl.addLayout(act_row)

        share_row = QHBoxLayout()
        share_row.setSpacing(6)

        self.export_png_btn = self._bind_i18n(
            QPushButton(tr("bld_export_png")), "bld_export_png", tip_key="bld_export_png_tip"
        )
        self.export_png_btn.setFixedHeight(28)
        self.export_png_btn.setCursor(Qt.PointingHandCursor)
        self.export_png_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(38, 108, 96, 238), stop:1 rgba(20, 60, 56, 240)); "
            "color: #e8fff9; border: 1px solid #5cc4b4; border-left: 3px solid #a2fff0; "
            "border-radius: 5px; font-size: 10px; font-weight: bold; padding: 3px 10px; }"
            "QPushButton:hover { background: rgba(50, 134, 120, 245); border-color: #fae492; }"
        )
        self.export_png_btn.clicked.connect(lambda: self.export_build_png())
        share_row.addWidget(self.export_png_btn, 1)

        self.export_code_btn = self._bind_i18n(
            QPushButton(tr("bld_copy_code")), "bld_copy_code", tip_key="bld_copy_code_tip"
        )
        self.export_code_btn.setFixedHeight(28)
        self.export_code_btn.setCursor(Qt.PointingHandCursor)
        self.export_code_btn.setStyleSheet(btn_css)
        self.export_code_btn.clicked.connect(lambda: self.export_build_code())
        share_row.addWidget(self.export_code_btn, 1)

        self.import_code_btn = self._bind_i18n(
            QPushButton(tr("bld_import_code")), "bld_import_code", tip_key="bld_import_code_tip"
        )
        self.import_code_btn.setFixedHeight(28)
        self.import_code_btn.setCursor(Qt.PointingHandCursor)
        self.import_code_btn.setStyleSheet(btn_css)
        self.import_code_btn.clicked.connect(lambda: self.import_build_code())
        share_row.addWidget(self.import_code_btn, 1)

        self.clear_all_btn = self._bind_i18n(QPushButton(tr("bld_clear_all")), "bld_clear_all")
        self.clear_all_btn.setFixedHeight(28)
        self.clear_all_btn.setCursor(Qt.PointingHandCursor)
        self.clear_all_btn.setStyleSheet(btn_css)
        self.clear_all_btn.clicked.connect(self._clear_all_slots)
        share_row.addWidget(self.clear_all_btn)
        sfl.addLayout(share_row)

        split.addWidget(stats_frame)
        split.setSizes([415, 495])
        root.addWidget(split, 1)

    def ensure_catalog_loaded(self, force_refresh: bool = False) -> None:
        if self.catalog is not None and not force_refresh:
            return
        if self._fetch_worker is not None and self._fetch_worker.isRunning():
            return
        self._auto_fetch_attempted = True
        self.catalog_status_lbl.setStyleSheet("color: #f0c869; font-size: 9px; font-weight: bold;")
        self.catalog_status_lbl.setText(tr("bld_cat_downloading"))
        self.sync_cat_btn.setEnabled(False)

        worker = _CatalogFetchWorker(self._base_dir, force_refresh=force_refresh)
        worker.loaded.connect(self._on_catalog_loaded)
        worker.failed.connect(self._on_catalog_failed)
        self._fetch_worker = worker
        worker.start()

    def _on_catalog_loaded(self, data: dict[str, Any]) -> None:
        self.catalog = BuilderCatalog(data)
        self.sync_cat_btn.setEnabled(True)
        self._refresh_builder()

    def _on_catalog_failed(self, err: str) -> None:
        self.sync_cat_btn.setEnabled(True)
        self.catalog_status_lbl.setStyleSheet("color: #ef7b7b; font-size: 9px; font-weight: bold;")
        self.catalog_status_lbl.setText(tr("bld_cat_error"))
        self.catalog_status_lbl.setToolTip(err)

    def _effective_character(self) -> tuple[int | None, int]:
        eff_breed = self._override_breed if self._override_breed > 0 else (self._last_breed or 20)
        eff_sex = self._override_sex if self._override_sex is not None else self._last_sex
        return (eff_breed, int(eff_sex))

    def _sync_character_controls(self) -> None:
        self.breed_combo.blockSignals(True)
        ix = self.breed_combo.findData(self._override_breed)
        self.breed_combo.setCurrentIndex(ix if ix >= 0 else 0)
        self.breed_combo.blockSignals(False)
        eff_breed, eff_sex = self._effective_character()
        self.sex_btn.setText("♀" if eff_sex == 1 else "♂")
        self.doll_art.set_character(eff_breed, eff_sex)

    def _on_breed_override_changed(self, _idx: int) -> None:
        self._override_breed = int(self.breed_combo.currentData() or 0)
        self._sync_character_controls()
        self._persist_builds()

    def _on_sex_toggle(self) -> None:
        _b, cur_sex = self._effective_character()
        self._override_sex = 0 if cur_sex == 1 else 1
        self._sync_character_controls()
        self._persist_builds()

    def sync_context(
        self,
        breed_id: int | None,
        sex: int,
        cfg: dict[str, Any],
    ) -> None:
        self._last_breed = breed_id
        self._last_sex = sex
        self._last_dofus_key = str(cfg.get("hub_dofus") or "emeraude")
        if not self._builds_loaded:
            self._builds_loaded = True
            raw = cfg.get("builder_builds")
            if isinstance(raw, dict):
                saved = raw.get("presets")
                if isinstance(saved, dict):
                    self._builds = {
                        str(k): {
                            "level": int(v.get("level", 230)),
                            "breed": int(v.get("breed", 0) or 0),
                            "sex": v.get("sex") if v.get("sex") in (0, 1) else None,
                            "slots": {str(sk): int(sv) for sk, sv in (v.get("slots") or {}).items() if sv},
                            "enchants": dict(v.get("enchants") or {}),
                            "epic_sub": int(v.get("epic_sub") or 0) or None,
                            "relic_sub": int(v.get("relic_sub") or 0) or None,
                            "aptitudes": {str(ak): int(av) for ak, av in (v.get("aptitudes") or {}).items()},
                        }
                        for k, v in saved.items()
                        if isinstance(v, dict)
                    }
                active = str(raw.get("active") or "")
                if active and active in self._builds:
                    self._load_preset_dict(active, self._builds[active])
            self._sync_preset_combo()
            self._sync_character_controls()
            self._refresh_builder()
        else:
            self._sync_character_controls()

    def _load_preset_dict(self, name: str, entry: dict[str, Any]) -> None:
        self._active_build_name = name
        self._current_level = int(entry.get("level", 230))
        self._override_breed = int(entry.get("breed", 0) or 0)
        self._override_sex = entry.get("sex") if entry.get("sex") in (0, 1) else None
        self._current_slots = dict(entry.get("slots") or {})
        self._current_enchants = {
            k: {
                "sockets": [dict(s) for s in (v.get("sockets") or [])],
                "sub_id": int(v.get("sub_id", 0) or 0),
                **({"re_elems": [e for e in (v.get("re_elems") or []) if e in VALID_ELEM_KEYS]} if v.get("re_elems") else {}),
                **({"rr_elems": [e for e in (v.get("rr_elems") or []) if e in VALID_ELEM_KEYS]} if v.get("rr_elems") else {}),
            }
            for k, v in (entry.get("enchants") or {}).items()
            if isinstance(v, dict)
        }
        self._current_epic_sub = int(entry.get("epic_sub") or 0) or None
        self._current_relic_sub = int(entry.get("relic_sub") or 0) or None
        self._current_aptitudes = {str(ak): int(av) for ak, av in (entry.get("aptitudes") or {}).items()}
        self._current_guild_bonus = bool(entry.get("guild_bonus", False))
        if hasattr(self, "guild_bonus_btn"):
            self.guild_bonus_btn.blockSignals(True)
            self.guild_bonus_btn.setChecked(self._current_guild_bonus)
            self.guild_bonus_btn.blockSignals(False)
        self.level_spin.blockSignals(True)
        self.level_spin.setValue(self._current_level)
        self.level_spin.blockSignals(False)
        self._sync_character_controls()

    def _sync_preset_combo(self) -> None:
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        for name in sorted(self._builds.keys(), key=str.lower):
            self.preset_combo.addItem(name)
        self.preset_combo.setCurrentText(self._active_build_name)
        self.preset_combo.blockSignals(False)

    def _current_preset_snapshot(self) -> dict[str, Any]:
        return {
            "level": int(self._current_level),
            "breed": int(self._override_breed),
            "sex": self._override_sex,
            "slots": dict(self._current_slots),
            "enchants": dict(self._current_enchants),
            "epic_sub": self._current_epic_sub,
            "relic_sub": self._current_relic_sub,
            "aptitudes": dict(self._current_aptitudes),
            "guild_bonus": bool(self._current_guild_bonus),
        }

    def _persist_builds(self) -> None:
        if self._active_build_name and self._active_build_name in self._builds:
            self._builds[self._active_build_name] = self._current_preset_snapshot()
        if self._on_save_builds is not None:
            self._on_save_builds({"active": self._active_build_name, "presets": self._builds})

    def _on_level_changed(self, val: int) -> None:
        self._current_level = int(val)
        self._refresh_builder()

    def _on_preset_selected(self, name: str) -> None:
        if name in self._builds:
            self._load_preset_dict(name, self._builds[name])
            self._persist_builds()
            self._refresh_builder()

    def _save_current_preset(self) -> None:
        name = self.preset_combo.currentText().strip()[:32]
        if not name:
            name = f"Build Nv.{self._current_level}"
        self._active_build_name = name
        self._builds[name] = self._current_preset_snapshot()
        self._sync_preset_combo()
        self._persist_builds()
        self.notice_lbl.setText(tr("bld_saved_notice", name=name))

    def _delete_current_preset(self) -> None:
        name = self.preset_combo.currentText().strip()
        if name in self._builds:
            self._builds.pop(name, None)
            self._active_build_name = ""
            self._sync_preset_combo()
            self._persist_builds()

    def _open_compare_dialog(self) -> None:
        if self.catalog is None:
            self.ensure_catalog_loaded(force_refresh=False)
            self.notice_lbl.setText(tr("bld_cat_wait_notice"))
            return
        cur_name = self.preset_combo.currentText().strip() or tr("bld_compare_current")
        other_names = [n for n in sorted(self._builds.keys(), key=str.casefold) if n != cur_name]
        if not other_names:
            other_names = sorted(self._builds.keys(), key=str.casefold)
        if not other_names:
            from dialogs import _notify

            _notify(self, tr("bld_compare_title"), tr("bld_compare_none"), icon_name="bell", warning=True)
            return
        dlg = BuildCompareDialog(
            catalog=self.catalog,
            current_name=cur_name,
            current_snapshot=self._current_preset_snapshot(),
            builds=self._builds,
            other_names=other_names,
            parent=self,
        )
        dlg.exec_()

    def _open_slot_picker(self, slot_key: str) -> None:
        if self.catalog is None:
            self.ensure_catalog_loaded(force_refresh=False)
            self.notice_lbl.setText(tr("bld_cat_wait_notice"))
            return
        slot_lbl = next((tr(lk) for sk, lk in ALL_SLOTS if sk == slot_key), slot_key)
        dlg = _ItemPickerDialog(
            self.catalog,
            slot_key,
            slot_lbl,
            self._current_level,
            self._current_slots.get(slot_key),
            parent=self,
        )
        if dlg.exec_() == QDialog.Accepted:
            if dlg.open_enchant:
                self._open_enchant_dialog(slot_key)
            else:
                self.equip_item(slot_key, None if dlg.cleared else dlg.selected_item_id)

    def _open_enchant_dialog(self, initial_slot: str = "") -> None:
        if self.catalog is None:
            self.ensure_catalog_loaded(force_refresh=False)
            self.notice_lbl.setText(tr("bld_cat_wait_notice"))
            return
        dlg = _EnchantDialog(
            self.catalog,
            self._current_slots,
            self._current_enchants,
            self._current_epic_sub,
            self._current_relic_sub,
            initial_slot=initial_slot,
            parent=self,
        )
        if dlg.exec_() == QDialog.Accepted:
            self.set_enchants(dlg.enchants, dlg.epic_sub_id, dlg.relic_sub_id)

    def _open_aptitudes_dialog(self) -> None:
        dlg = _AptitudesDialog(self._current_level, self._current_aptitudes, parent=self)
        if dlg.exec_() == QDialog.Accepted:
            self.set_aptitudes(dlg.aptitudes)

    def set_enchants(
        self,
        enchants: dict[str, dict[str, Any]],
        epic_sub_id: int | None = None,
        relic_sub_id: int | None = None,
    ) -> None:
        """Apply updated per-slot shard sockets + sublimations and recalculate build totals."""
        self._current_enchants = dict(enchants or {})
        self._current_epic_sub = int(epic_sub_id) if epic_sub_id else None
        self._current_relic_sub = int(relic_sub_id) if relic_sub_id else None
        self._persist_builds()
        self._refresh_builder()

    def set_aptitudes(self, aptitudes: dict[str, int]) -> None:
        """Apply updated Wakfu aptitude allocations and recalculate build totals."""
        self._current_aptitudes = {str(k): max(0, int(v or 0)) for k, v in (aptitudes or {}).items()}
        self._persist_builds()
        self._refresh_builder()

    def set_guild_bonus(self, enabled: bool) -> None:
        """Toggle Wakfu level-10 Guild Bonus stats on the active build."""
        self._current_guild_bonus = bool(enabled)
        if hasattr(self, "guild_bonus_btn") and self.guild_bonus_btn.isChecked() != self._current_guild_bonus:
            self.guild_bonus_btn.blockSignals(True)
            self.guild_bonus_btn.setChecked(self._current_guild_bonus)
            self.guild_bonus_btn.blockSignals(False)
        self._persist_builds()
        self._refresh_builder()

    def _unequip_slot(self, slot_key: str) -> None:
        if slot_key in self._current_slots:
            self.equip_item(slot_key, None)

    def _clear_all_slots(self) -> None:
        self._current_slots.clear()
        self._current_enchants.clear()
        self._current_epic_sub = None
        self._current_relic_sub = None
        self.notice_lbl.setText(tr("bld_click_hint"))
        self._persist_builds()
        self._refresh_builder()

    def equip_item(self, slot_key: str, item_id: int | None) -> list[str]:
        if self.catalog is None:
            return []
        prev_id = self._current_slots.get(slot_key)
        new_slots, notes = self.catalog.validate_and_equip(
            self._current_slots, slot_key, item_id, lang=get_language()
        )
        # Drop stale enchants on any removed or replaced slot
        for removed in set(self._current_slots.keys()) - set(new_slots.keys()):
            self._current_enchants.pop(removed, None)
        if item_id != prev_id:
            self._current_enchants.pop(slot_key, None)
        self._current_slots = new_slots
        self.notice_lbl.setText(" · ".join(notes) if notes else tr("bld_click_hint"))
        self._persist_builds()
        self._refresh_builder()
        return notes

    def _send_to_calc(self, target_key: str) -> None:
        if self._on_send_to_calc is not None and self._last_totals:
            self._on_send_to_calc(target_key, dict(self._last_totals["calc_export"]))

    def refresh_language(self) -> None:
        """Refresh all dynamic BuilderView labels, combo items, equipped item names, and tooltips."""
        if hasattr(self, "breed_combo") and self.breed_combo.count() > 0:
            self.breed_combo.setItemText(0, tr("bld_class_auto"))
        if hasattr(self, "preset_combo") and self.preset_combo.lineEdit() is not None:
            self.preset_combo.lineEdit().setPlaceholderText(tr("bld_preset_ph"))
        self._refresh_builder()

    def _slot_enchant_tooltip(self, skey: str, item: dict[str, Any], lang: str) -> tuple[list[int], str, bool]:
        if self.catalog is None:
            return ([], "", False)
        se = self._current_enchants.get(skey)
        if not isinstance(se, dict):
            return ([], "", False)
        max_lvl = max_shard_level_for_item(int(item["lvl"]))
        socks = list(se.get("sockets") or [])[: int(item.get("sh", 0))]
        colors: list[int] = []
        lines: list[str] = []
        for s in socks:
            col = int(s.get("color", 1) or 1)
            colors.append(col)
            sh_id = int(s.get("shard_id", 0) or 0)
            sh_lvl = max(1, min(max_lvl, int(s.get("level", 1) or 1)))
            if sh_id > 0:
                st_k, st_v, is_dbl = self.catalog.shard_value_on_slot(sh_id, sh_lvl, skey)
                short = _stat_short_label(st_k)
                lines.append(f"{_pattern_dots_html([col])} +{st_v} {short}{' (×2)' if is_dbl else ''}")
        sub_id = int(se.get("sub_id", 0) or 0)
        has_sub = False
        sub_tip = ""
        if sub_id > 0 and sub_id in self.catalog.subs_by_id:
            sub = self.catalog.subs_by_id[sub_id]
            if sublimation_matches_sockets(sub.get("pat") or [], colors):
                has_sub = True
                snm = html.escape(self.catalog.item_name(sub, lang))
                sdesc = self.catalog.sublimation_desc(sub, lang)
                if sdesc:
                    sub_tip = (
                        f'<br><b style="color:#ffd85c;">✦ {snm}</b>: '
                        f'<span style="color:#d6d0c0;">{html.escape(sdesc).replace(chr(10), " · ")}</span>'
                    )
                else:
                    sub_tip = f'<br><b style="color:#ffd85c;">✦ {snm}</b>'
        base_tip = f'<span style="color:#b8d8e8;">{" · ".join(lines)}</span>' if lines else ""
        tip = base_tip + sub_tip
        return (colors, tip, has_sub)

    def _refresh_builder(self) -> None:
        lang = get_language()
        if self.catalog is None:
            self.catalog_status_lbl.setStyleSheet("color: #f0c869; font-size: 9px; font-weight: bold;")
            self.catalog_status_lbl.setText(tr("bld_cat_missing"))
            budgets = aptitude_budgets(self._current_level)
            summary = {
                "equipped_count": 0, "has_relic": False, "has_epic": False, "two_handed": False,
                "shards_count": 0, "piece_subs_count": 0, "epic_sub_id": None, "relic_sub_id": None,
                "apts_spent": 0, "apts_total": sum(budgets.values()),
                "totals": {
                    "hp": 50 + 10 * self._current_level,
                    "ap": 6, "mp": 3, "wp": 6, "range": 0, "control": 1, "crit_pct": 3, "block": 0, "di": 0,
                    "dist_mastery": 0, "melee_mastery": 0, "crit_mastery": 0, "rear_mastery": 0,
                    "berserk_mastery": 0, "heal_mastery": 0, "dodge": 0, "lock": 0, "init": 0,
                    "willpower": 0, "crit_res": 0, "rear_res": 0, "wisdom": 0, "prospecting": 0,
                },
                "eff_mastery": {"fire": 0, "water": 0, "earth": 0, "air": 0},
                "eff_res_raw": {"fire": 0, "water": 0, "earth": 0, "air": 0},
                "eff_res_pct": {"fire": 0, "water": 0, "earth": 0, "air": 0},
                "calc_export": {"elem": 0, "sec": 0, "crit_m": 0, "di": 0, "crit_pct": 3},
            }
        else:
            self.catalog_status_lbl.setStyleSheet("color: #8ee0be; font-size: 9px; font-weight: bold;")
            self.catalog_status_lbl.setText(
                f"Wakfu {self.catalog.version} · {len(self.catalog.items)} obj."
            )
            summary = self.catalog.compute_build_totals(
                self._current_level,
                self._current_slots,
                enchants=self._current_enchants,
                epic_sub_id=self._current_epic_sub,
                relic_sub_id=self._current_relic_sub,
                aptitudes=self._current_aptitudes,
                guild_bonus=self._current_guild_bonus,
            )

        self._last_totals = summary
        two_h = bool(summary["two_handed"])

        for skey, btn in self.slot_buttons.items():
            sid = self._current_slots.get(skey)
            item = self.catalog.by_id.get(sid) if (self.catalog and sid) else None
            nm = self.catalog.item_name(item, lang) if (self.catalog and item) else ""
            cols, etip, has_sub = self._slot_enchant_tooltip(skey, item, lang) if item else ([], "", False)
            btn.set_item(
                item,
                locked=(skey == "SECOND_WEAPON" and two_h),
                name=nm,
                socket_colors=cols,
                ench_tooltip=etip,
                has_sub=has_sub,
            )

        rel_c = "#d966ff" if summary["has_relic"] else "#7f8896"
        ep_c = "#ff6ec7" if summary["has_epic"] else "#7f8896"
        self.rules_badge_lbl.setText(
            f'<b style="color:#e8d189;">{summary["equipped_count"]}/14</b> &nbsp;·&nbsp; '
            f'<b style="color:{rel_c};">{tr("rarity_5")} {1 if summary["has_relic"] else 0}/1</b> &nbsp;·&nbsp; '
            f'<b style="color:{ep_c};">{tr("rarity_7")} {1 if summary["has_epic"] else 0}/1</b>'
        )
        self.enchant_btn.setText(tr("bld_ench_btn", n=summary["shards_count"]))
        self.aptitudes_btn.setText(
            tr("bld_apt_btn", used=summary["apts_spent"], total=summary["apts_total"])
        )
        if hasattr(self, "guild_bonus_btn"):
            self.guild_bonus_btn.setText(tr("bld_guild_on") if self._current_guild_bonus else tr("bld_guild_off"))
            self.guild_bonus_btn.setToolTip(tr("bld_guild_tip"))

        # Show active Epic / Relic / Piece sublimation summary pill + rich effect tooltip
        sub_chips: list[str] = []
        sub_tip_rows: list[str] = []
        if self.catalog is not None:
            if summary["epic_sub_id"] and summary["epic_sub_id"] in self.catalog.subs_by_id:
                esub = self.catalog.subs_by_id[summary["epic_sub_id"]]
                enm = self.catalog.item_name(esub, lang)
                sub_chips.append(f'<b style="color:#ff6ec7;">✦ {html.escape(enm)}</b>')
                edesc = self.catalog.sublimation_desc(esub, lang) or tr("ench_sub_desc_na")
                sub_tip_rows.append(
                    f'<b style="color:#ff6ec7;">✦ {html.escape(enm)} ({html.escape(tr("rarity_7"))})</b><br>'
                    f'<span style="color:#dcd6c8;">{html.escape(edesc).replace(chr(10), "<br>")}</span>'
                )
            if summary["relic_sub_id"] and summary["relic_sub_id"] in self.catalog.subs_by_id:
                rsub = self.catalog.subs_by_id[summary["relic_sub_id"]]
                rnm = self.catalog.item_name(rsub, lang)
                sub_chips.append(f'<b style="color:#d966ff;">✦ {html.escape(rnm)}</b>')
                rdesc = self.catalog.sublimation_desc(rsub, lang) or tr("ench_sub_desc_na")
                sub_tip_rows.append(
                    f'<b style="color:#d966ff;">✦ {html.escape(rnm)} ({html.escape(tr("rarity_5"))})</b><br>'
                    f'<span style="color:#dcd6c8;">{html.escape(rdesc).replace(chr(10), "<br>")}</span>'
                )
            if summary["piece_subs_count"] > 0:
                sub_chips.append(
                    f'<b style="color:#ffd85c;">+{summary["piece_subs_count"]} {html.escape(tr("bld_piece_subs_short"))}</b>'
                )
                for skey, _slk in ALL_SLOTS:
                    sid = self._current_slots.get(skey)
                    se = self._current_enchants.get(skey)
                    if not sid or not isinstance(se, dict):
                        continue
                    item = self.catalog.by_id.get(sid)
                    sub_id = int(se.get("sub_id", 0) or 0)
                    if item and sub_id in self.catalog.subs_by_id:
                        psub = self.catalog.subs_by_id[sub_id]
                        cols = [int(s.get("color", 1)) for s in (se.get("sockets") or [])[: int(item.get("sh", 0))]]
                        if sublimation_matches_sockets(psub.get("pat") or [], cols):
                            pnm = self.catalog.item_name(psub, lang)
                            pdesc = self.catalog.sublimation_desc(psub, lang) or tr("ench_sub_desc_na")
                            sub_tip_rows.append(
                                f'<b style="color:#ffd85c;">✦ {html.escape(pnm)}</b>: '
                                f'<span style="color:#d2ccb8;">{html.escape(pdesc).replace(chr(10), " · ")}</span>'
                            )
        if sub_chips:
            self.subs_summary_lbl.setText(" · ".join(sub_chips))
            self.subs_summary_lbl.setToolTip("<br><br>".join(sub_tip_rows))
            self.subs_summary_lbl.show()
        else:
            self.subs_summary_lbl.setToolTip("")
            self.subs_summary_lbl.hide()

        tot = summary["totals"]
        for k, vl in self._stat_val_lbls.items():
            if k.startswith("eff_m_"):
                ek = k[6:]
                vl.setText(f"{summary['eff_mastery'][ek]:,}".replace(",", "."))
            elif k.startswith("eff_r_"):
                ek = k[6:]
                vl.setText(f"{summary['eff_res_pct'][ek]}% ({summary['eff_res_raw'][ek]})")
            elif k in ("crit_pct", "block", "di"):
                vl.setText(f"{tot.get(k, 0)}%")
            else:
                vl.setText(f"{tot.get(k, 0):,}".replace(",", "."))

    def export_build_png(
        self,
        dest_path: Path | None = None,
        copy_clipboard: bool = True,
    ) -> Path | None:
        """Render a Discord-ready Wakfu Theorycraft Build PNG card, copy to clipboard, and save."""
        eff_breed, eff_sex = self._effective_character()
        build_title = (
            self.preset_combo.currentText().strip()
            or self._active_build_name
            or f"{breed_name(eff_breed)} Nv.{self._current_level}"
        )
        pm = render_build_card_png(
            build_name=build_title,
            level=self._current_level,
            breed_id=eff_breed,
            sex=eff_sex,
            catalog=self.catalog,
            slots=self._current_slots,
            enchants=self._current_enchants,
            epic_sub_id=self._current_epic_sub,
            relic_sub_id=self._current_relic_sub,
            aptitudes=self._current_aptitudes,
            summary=self._last_totals,
            base_dir=self._base_dir,
            dofus_key=self._last_dofus_key,
            lang=get_language(),
        )
        if copy_clipboard:
            cb = QApplication.clipboard()
            if cb is not None:
                cb.setPixmap(pm)

        if dest_path is not None:
            dest = Path(dest_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            pm.save(str(dest), "PNG")
            self.notice_lbl.setText(tr("bld_png_copied_saved", name=dest.name))
            return dest

        slug = re.sub(r"[^a-z0-9]+", "_", build_title.lower()).strip("_") or "build"
        default_name = f"krosmolens_build_{slug}.png"
        chosen, _ = QFileDialog.getSaveFileName(
            self,
            tr("bld_export_png"),
            str(self._base_dir / default_name),
            "PNG (*.png)",
        )
        if not chosen:
            if copy_clipboard:
                self.notice_lbl.setText(tr("bld_png_copied_only"))
            return None
        dest = Path(chosen)
        if dest.suffix.lower() != ".png":
            dest = dest.with_suffix(".png")
        pm.save(str(dest), "PNG")
        self.notice_lbl.setText(tr("bld_png_copied_saved", name=dest.name))
        return dest

    def export_build_code(self, copy_clipboard: bool = True) -> str:
        """Encode the active build snapshot as a compact `KRL1:...` string and copy it."""
        name = self.preset_combo.currentText().strip() or self._active_build_name
        code = encode_build_code(self._current_preset_snapshot(), name=name)
        if copy_clipboard:
            cb = QApplication.clipboard()
            if cb is not None:
                cb.setText(code)
            self.notice_lbl.setText(tr("bld_code_copied"))
        return code

    def import_build_code(self, raw_code: str | None = None) -> bool:
        """Decode a `KRL1:...` build code (prompting via WakfuDialog when `raw_code` is None)."""
        code = raw_code
        if code is None:
            dlg = WakfuDialog(
                self,
                title=tr("bld_import_code"),
                icon_name="book",
            )
            dlg.setMinimumSize(420, 140)
            lbl = QLabel(tr("bld_import_prompt"))
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #dbe5e8; font-size: 10px; background: transparent; border: none;")
            dlg.body_layout.addWidget(lbl)
            inp = QLineEdit()
            inp.setPlaceholderText("KRL1:...")
            inp.setStyleSheet(
                "QLineEdit { background: #151b21; color: #f3ede0; border: 1px solid #3c5460; "
                "border-radius: 4px; padding: 5px 8px; font-size: 10px; }"
            )
            cb = QApplication.clipboard()
            if cb is not None:
                clip = (cb.text() or "").strip()
                if clip.startswith("KRL1:"):
                    inp.setText(clip)
                    inp.selectAll()
            dlg.body_layout.addWidget(inp)
            row = QHBoxLayout()
            row.addStretch(1)
            cancel_b = QPushButton(tr("btn_cancel"))
            ok_b = QPushButton(tr("bld_import_code"))
            for b, sty in (
                (
                    cancel_b,
                    "QPushButton { background: #232a31; color: #c7d5da; border: 1px solid #41505a; "
                    "border-radius: 4px; padding: 4px 12px; font-size: 10px; font-weight: bold; }",
                ),
                (
                    ok_b,
                    "QPushButton { background: rgba(34, 86, 78, 230); color: #e4fff8; border: 1px solid #5cc4b4; "
                    "border-radius: 4px; padding: 4px 12px; font-size: 10px; font-weight: bold; }",
                ),
            ):
                b.setCursor(Qt.PointingHandCursor)
                b.setStyleSheet(sty)
            cancel_b.clicked.connect(dlg.reject)
            ok_b.clicked.connect(dlg.accept)
            row.addWidget(cancel_b)
            row.addWidget(ok_b)
            dlg.body_layout.addLayout(row)
            if dlg.exec_() != QDialog.Accepted:
                return False
            code = inp.text()

        try:
            name, entry = decode_build_code(code or "")
        except ValueError:
            self.notice_lbl.setText(tr("bld_code_invalid"))
            return False

        if self.catalog is not None:
            entry["slots"] = {
                sk: iid for sk, iid in entry["slots"].items() if iid in self.catalog.items_by_id
            }
        target_name = name or f"Imported Nv.{entry['level']}"
        self._load_preset_dict(target_name, entry)
        self._builds[target_name] = self._current_preset_snapshot()
        self._sync_preset_combo()
        self._persist_builds()
        self._refresh_builder()
        self.notice_lbl.setText(tr("bld_code_imported", name=target_name))
        return True


def _aptitude_compact_summary(aptitudes: dict[str, int]) -> list[tuple[str, str]]:
    """Build concise per-category aptitude allocation lines for the Build PNG Card."""
    short_names = {
        "int_res": "Res", "int_hp_pct": "%PdV", "int_barrier": "Barr", "int_armor_recv": "%ArmR",
        "str_elem": "Elem", "str_dist": "Dist", "str_melee": "Melé", "str_hp": "PdV",
        "agi_lock": "Plac", "agi_dodge": "Esq", "agi_init": "Ini", "agi_lock_dodge": "P/E", "agi_will": "Vol",
        "cha_crit_pct": "%Crít", "cha_block": "%Ant", "cha_crit_m": "Crít", "cha_rear_m": "Esp",
        "cha_berserk_m": "Bzk", "cha_heal_m": "Curas", "cha_crit_res": "RCrít", "cha_rear_res": "REsp",
        "maj_ap": "+1PA", "maj_mp": "+1PM", "maj_range": "+1Alc", "maj_wp": "+2PW",
        "maj_ctrl": "+2Ctrl", "maj_di": "+10%DI", "maj_res": "+50Res",
    }
    cat_labels = (
        ("int", "apt_cat_int"),
        ("str", "apt_cat_str"),
        ("agi", "apt_cat_agi"),
        ("cha", "apt_cat_cha"),
        ("maj", "apt_cat_maj"),
    )
    rows: list[tuple[str, str]] = []
    for ck, clbl_k in cat_labels:
        parts: list[str] = []
        for akey, _lk, _cap, _eff in APTITUDE_DEFS[ck]:
            pts = int(aptitudes.get(akey, 0) or 0)
            if pts > 0:
                sn = short_names.get(akey, akey)
                parts.append(sn if ck == "maj" else f"{pts} {sn}")
        rows.append((tr(clbl_k), " · ".join(parts) if parts else "—"))
    return rows


def render_build_card_png(
    build_name: str,
    level: int,
    breed_id: int | None,
    sex: int,
    catalog: BuilderCatalog | None,
    slots: dict[str, int],
    enchants: dict[str, dict[str, Any]],
    epic_sub_id: int | None,
    relic_sub_id: int | None,
    aptitudes: dict[str, int],
    summary: dict[str, Any],
    base_dir: Path,
    dofus_key: str = "emeraude",
    lang: str = "es",
) -> QPixmap:
    """Render an authentic 1160x660 Wakfu Neo-UI Theorycraft Build Card QPixmap for Discord."""
    W, H = 1160, 660
    pm = QPixmap(W, H)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)

    accent = dofus_accent(dofus_key)
    acc_c = QColor(accent)

    # Outer Smash Ultimate x Wakfu chamfered card
    outer = QPainterPath()
    cut = 18.0
    outer.moveTo(1.0, 1.0)
    outer.lineTo(W - cut, 1.0)
    outer.lineTo(W - 1.0, cut)
    outer.lineTo(W - 1.0, H - 1.0)
    outer.lineTo(cut, H - 1.0)
    outer.lineTo(1.0, H - cut)
    outer.closeSubpath()

    p.save()
    p.setClipPath(outer)
    bg = QLinearGradient(0, 0, W, H)
    bg.setColorAt(0.0, QColor(28, 34, 46, 255))
    bg.setColorAt(0.55, QColor(17, 21, 30, 255))
    bg.setColorAt(1.0, QColor(11, 14, 21, 255))
    p.fillPath(outer, bg)

    # Signature Smash diagonal teal & champagne-gold geometric backdrop planes
    p.setPen(Qt.NoPen)
    for x_frac, width_px, alpha_s, col_s in (
        (0.46, 180.0, 16, QColor("#45c9d8")),
        (0.68, 42.0, 20, QColor("#fae492")),
        (0.84, 130.0, 12, acc_c),
    ):
        sl = QPainterPath()
        x0 = W * x_frac
        sl.moveTo(x0, 0.0)
        sl.lineTo(x0 + width_px, 0.0)
        sl.lineTo(x0 + width_px - H * 0.44, H)
        sl.lineTo(x0 - H * 0.44, H)
        sl.closeSubpath()
        p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

    # Top Smash Ultimate header banner with diagonal energy slashes
    hdr_h = 54
    hdr_grad = QLinearGradient(0, 0, W, 0)
    hdr_grad.setColorAt(0.0, QColor(24, 96, 108, 250))
    hdr_grad.setColorAt(0.42, QColor(18, 56, 68, 248))
    hdr_grad.setColorAt(1.0, QColor(16, 22, 32, 250))
    p.fillRect(QRectF(0, 0, W, hdr_h), hdr_grad)
    for x_frac, w_px, col_s in (
        (0.0, 14.0, QColor("#fae492")),
        (0.30, 68.0, QColor(72, 206, 218, 36)),
        (0.39, 16.0, QColor(246, 220, 126, 48)),
        (0.72, 86.0, QColor(72, 206, 218, 24)),
    ):
        sl = QPainterPath()
        x0 = W * x_frac
        sl.moveTo(x0, 0.0)
        sl.lineTo(x0 + w_px, 0.0)
        sl.lineTo(x0 + w_px - 28.0, float(hdr_h))
        sl.lineTo(x0 - 28.0, float(hdr_h))
        sl.closeSubpath()
        p.fillPath(sl, col_s)
    gold_hl = QLinearGradient(0, hdr_h, W, hdr_h)
    gold_hl.setColorAt(0.0, QColor("#fae492"))
    gold_hl.setColorAt(0.45, QColor("#45c9d8"))
    gold_hl.setColorAt(1.0, QColor("#fae492"))
    p.setPen(QPen(gold_hl, 2.0))
    p.drawLine(0, hdr_h, W, hdr_h)

    # Header left: Dofus icon + Build Name + Class & Level
    d_pm = load_dofus_qpixmap(dofus_key, 32)
    if d_pm is not None and not d_pm.isNull():
        p.drawPixmap(16, 10, d_pm)
    p.setFont(QFont("Segoe UI", 14, QFont.Bold))
    p.setPen(QColor("#fbf4e4"))
    p.drawText(QRect(56, 6, 480, 24), Qt.AlignLeft | Qt.AlignVCenter, build_name[:44])
    cls_str = f"{breed_name(breed_id)} · Nv. {int(level)}"
    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
    p.setPen(QColor("#b6ebe4"))
    p.drawText(QRect(56, 29, 480, 17), Qt.AlignLeft | Qt.AlignVCenter, cls_str)

    # Header right: Summary pills (Relic, Epic, Shards, Aptitudes, Wakfu version)
    eq_cnt = int(summary.get("equipped_count", 0))
    sh_cnt = int(summary.get("shards_count", 0))
    ap_sp = int(summary.get("apts_spent", 0))
    ap_tot = int(summary.get("apts_total", 0))
    ver_txt = f"Wakfu {catalog.version}" if (catalog and catalog.version) else "Wakfu"
    meta_txt = (
        f"{eq_cnt}/14  ·  {tr('rarity_5')} {1 if summary.get('has_relic') else 0}/1  ·  "
        f"{tr('rarity_7')} {1 if summary.get('has_epic') else 0}/1  ·  "
        f"◆ {sh_cnt}  ·  ★ {ap_sp}/{ap_tot}  ·  {ver_txt}"
    )
    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
    p.setPen(QColor("#f4e2b0"))
    p.drawText(QRect(540, 12, W - 558, 28), Qt.AlignRight | Qt.AlignVCenter, meta_txt)

    def _draw_build_panel(rect: QRectF, accent_hex: str, cut_px: float = 10.0, slash_w: float = 6.0) -> None:
        ac = QColor(accent_hex)
        pp = QPainterPath()
        pp.moveTo(rect.left(), rect.top())
        pp.lineTo(rect.right() - cut_px, rect.top())
        pp.lineTo(rect.right(), rect.top() + cut_px)
        pp.lineTo(rect.right(), rect.bottom())
        pp.lineTo(rect.left() + cut_px, rect.bottom())
        pp.lineTo(rect.left(), rect.bottom() - cut_px)
        pp.closeSubpath()
        p.save()
        p.setClipPath(pp)
        pbg = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        pbg.setColorAt(0.0, QColor(28, 34, 46, 240))
        pbg.setColorAt(1.0, QColor(15, 19, 27, 244))
        p.fillPath(pp, pbg)
        psl = QPainterPath()
        psl.moveTo(rect.left(), rect.top())
        psl.lineTo(rect.left() + slash_w, rect.top())
        psl.lineTo(rect.left() + max(2.0, slash_w - 4.0), rect.bottom())
        psl.lineTo(rect.left(), rect.bottom())
        psl.closeSubpath()
        p.setPen(Qt.NoPen)
        p.fillPath(psl, ac)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(ac.red(), ac.green(), ac.blue(), 155), 1.25))
        p.drawPath(pp)

    # --- LEFT PAPERDOLL PANEL (x=14..424, y=64..628) ---
    doll_rect = QRectF(14, 64, 410, 562)
    _draw_build_panel(doll_rect, accent, cut_px=12.0, slash_w=7.0)

    # Center Hero Art backdrop inside paperdoll (x=94..344, y=76..556)
    art_rect = QRectF(94, 76, 250, 476)
    p.save()
    ap_path = QPainterPath()
    ap_path.addRoundedRect(art_rect, 7.0, 7.0)
    p.setClipPath(ap_path)
    paint_smash_hero_backdrop(p, art_rect, acc_c)
    hero_img = load_full_character_art(breed_id, sex, "", base_dir=base_dir)
    if hero_img is not None:
        hpm = pil_to_qpixmap(hero_img)
        if not hpm.isNull():
            sh = hpm.scaled(int(art_rect.width() - 6), int(art_rect.height() - 12), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            hx = int(art_rect.left() + (art_rect.width() - sh.width()) / 2)
            hy = int(art_rect.top() + (art_rect.height() - sh.height()) / 2)
            p.drawPixmap(hx, hy, sh)
    p.restore()
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(84, 96, 114, 165), 1.0))
    p.drawRoundedRect(art_rect, 7.0, 7.0)

    # Equipped item names compact ribbon at bottom of center column
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#a8b4c4"))
    p.drawText(
        QRect(94, 558, 250, 58),
        Qt.AlignHCenter | Qt.AlignVCenter | Qt.TextWordWrap,
        f"{breed_name(breed_id)} · Nv. {int(level)}\n{eq_cnt}/14 piezas · ◆ {sh_cnt} engarces",
    )

    # Draw 14 equipment slots (Left 7 at x=24, Right 7 at x=354, size 62x62, step 76)
    two_h = bool(summary.get("two_handed"))

    def _draw_slot_box(skey: str, slbl_key: str, x: int, y: int) -> None:
        sz = 62
        r = QRectF(x, y, sz, sz)
        sid = slots.get(skey)
        item = catalog.by_id.get(sid) if (catalog and sid) else None
        locked = skey == "SECOND_WEAPON" and two_h
        if item is not None:
            _, rcol = _rarity_info(int(item["rar"]))
            border_c = QColor(rcol)
            fill_c = QColor(28, 34, 44, 240)
        elif locked:
            border_c = QColor("#5a4444")
            fill_c = QColor(32, 22, 24, 210)
        else:
            border_c = QColor("#3e4756")
            fill_c = QColor(18, 22, 29, 215)

        p.setPen(QPen(border_c, 1.8 if item else 1.0))
        p.setBrush(fill_c)
        p.drawRoundedRect(r, 6.0, 6.0)

        if item is not None:
            ipm = load_item_qpixmap_by_gfx(int(item.get("gfx", 0)), 44)
            if ipm is not None and not ipm.isNull():
                p.drawPixmap(x + (sz - ipm.width()) // 2, y + (sz - ipm.height()) // 2 - 2, ipm)
            # Item level tag (bottom-right)
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(QColor("#f5edd8"))
            p.drawText(QRect(x + 2, y + sz - 15, sz - 5, 13), Qt.AlignRight | Qt.AlignVCenter, str(int(item["lvl"])))

            # Socket dots (top-left) & Sublimation gold star (top-right)
            se = enchants.get(skey) if isinstance(enchants, dict) else None
            if isinstance(se, dict):
                socks = list(se.get("sockets") or [])[: int(item.get("sh", 0))]
                colors = [int(s.get("color", 1) or 1) for s in socks]
                for i, c in enumerate(colors[:4]):
                    p.setPen(QPen(QColor("#0a0d12"), 1.0))
                    p.setBrush(QColor(_SHARD_DOT_HEX.get(c, "#f1f5f9")))
                    p.drawEllipse(x + 4 + i * 8, y + 4, 6, 6)
                sub_id = int(se.get("sub_id", 0) or 0)
                if catalog and sub_id in catalog.subs_by_id:
                    sub = catalog.subs_by_id[sub_id]
                    if sublimation_matches_sockets(sub.get("pat") or [], colors):
                        p.setPen(QPen(QColor("#1a1406"), 1.0))
                        p.setBrush(QColor("#ffd85c"))
                        p.drawEllipse(x + sz - 12, y + 4, 8, 8)
        else:
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(QColor("#788191"))
            p.drawText(QRect(x + 2, y + 2, sz - 4, sz - 4), Qt.AlignCenter | Qt.TextWordWrap, "2M" if locked else tr(slbl_key))

    for idx, (skey, slk) in enumerate(LEFT_SLOTS):
        _draw_slot_box(skey, slk, 24, 76 + idx * 77)
    for idx, (skey, slk) in enumerate(RIGHT_SLOTS):
        _draw_slot_box(skey, slk, 352, 76 + idx * 77)

    # --- RIGHT STATS & BUILD SUMMARY (x=438..1146, y=64..628) ---
    rx = 438
    rw = W - rx - 14
    tot = summary.get("totals") or {}
    eff_m = summary.get("eff_mastery") or {}
    eff_rr = summary.get("eff_res_raw") or {}
    eff_rp = summary.get("eff_res_pct") or {}

    def _draw_tile(x: int, y: int, w: int, h: int, ico: str, lbl: str, val: str, col: str) -> None:
        r = QRectF(x, y, w, h)
        tc = QColor(col)
        tbg = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
        tbg.setColorAt(0.0, QColor(32, 38, 50, 238))
        tbg.setColorAt(1.0, QColor(18, 22, 30, 242))
        p.setPen(QPen(QColor(68, 78, 94, 225), 1.0))
        p.setBrush(tbg)
        p.drawRoundedRect(r, 5.0, 5.0)
        p.setPen(Qt.NoPen)
        p.setBrush(tc)
        p.drawRect(QRectF(r.left() + 0.5, r.top() + 2.0, 3.2, max(2.0, h - 4.0)))
        ipm = load_game_qpixmap(ico, 15)
        tx = x + 9
        if ipm is not None and not ipm.isNull():
            p.drawPixmap(tx, y + (h - ipm.height()) // 2, ipm)
            tx += 20
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#b6c4d0"))
        p.drawText(QRect(tx, y, w - (tx - x) - 56, h), Qt.AlignLeft | Qt.AlignVCenter, lbl)
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.setPen(tc)
        p.drawText(QRect(x + 6, y, w - 13, h), Qt.AlignRight | Qt.AlignVCenter, val)

    # 1. Primary Stats (2x4 grid, y=64..136)
    pw_tile = (rw - 18) // 4
    prim_specs = (
        ("hp", "hp", tr("bld_st_hp"), "#ef7b7b", False),
        ("ap", "stat_ap", tr("bld_st_ap"), "#6fc2e8", False),
        ("mp", "stat_mp", tr("bld_st_mp"), "#7ee08f", False),
        ("wp", "stat_wp", tr("bld_st_wp"), "#63d8e6", False),
        ("range", "stat_range", tr("bld_st_range"), "#f0c869", False),
        ("control", "stat_control", tr("bld_st_control"), "#a8e07c", False),
        ("crit_pct", "stat_crit_pct", tr("bld_st_crit_pct"), "#ffd85c", True),
        ("di", "damage", tr("bld_st_di"), "#ffae52", True),
    )
    for i, (sk, ico, lbl, col, is_pct) in enumerate(prim_specs):
        r_i, c_i = divmod(i, 4)
        v = int(tot.get(sk, 0))
        vtxt = f"{v}%" if is_pct else f"{v:,}".replace(",", ".")
        _draw_tile(rx + c_i * (pw_tile + 6), 64 + r_i * 38, pw_tile, 32, ico, lbl, vtxt, col)

    # 2. Elemental Masteries & Official % Resistances (4 cards, y=148..232)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(QRect(rx, 144, rw, 16), Qt.AlignLeft | Qt.AlignVCenter, tr("bld_sec_elements"))
    ew = (rw - 18) // 4
    for i, (ek, m_ico, el_name, ecol) in enumerate(
        (
            ("fire", "elem_fuego", tr("bld_st_fire"), "#f27d5f"),
            ("water", "elem_agua", tr("bld_st_water"), "#5ec6f2"),
            ("earth", "elem_tierra", tr("bld_st_earth"), "#9ad15c"),
            ("air", "elem_aire", tr("bld_st_air"), "#c896f5"),
        )
    ):
        ex = rx + i * (ew + 6)
        ey = 163
        ec = QColor(ecol)
        er = QRectF(ex, ey, ew, 66)
        ep = QPainterPath()
        ecut = 8.0
        ep.moveTo(er.left(), er.top())
        ep.lineTo(er.right() - ecut, er.top())
        ep.lineTo(er.right(), er.top() + ecut)
        ep.lineTo(er.right(), er.bottom())
        ep.lineTo(er.left() + ecut, er.bottom())
        ep.lineTo(er.left(), er.bottom() - ecut)
        ep.closeSubpath()
        p.save()
        p.setClipPath(ep)
        ebg = QLinearGradient(er.left(), er.top(), er.right(), er.bottom())
        ebg.setColorAt(0.0, QColor(ec.red(), ec.green(), ec.blue(), 46))
        ebg.setColorAt(0.65, QColor(22, 26, 36, 240))
        ebg.setColorAt(1.0, QColor(14, 18, 25, 246))
        p.fillPath(ep, ebg)
        esl = QPainterPath()
        esl.moveTo(er.left(), er.top())
        esl.lineTo(er.left() + 8.0, er.top())
        esl.lineTo(er.left() + 3.0, er.bottom())
        esl.lineTo(er.left(), er.bottom())
        esl.closeSubpath()
        p.setPen(Qt.NoPen)
        p.fillPath(esl, ec)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(ec.red(), ec.green(), ec.blue(), 175), 1.3))
        p.drawPath(ep)
        epm = load_game_qpixmap(m_ico, 15)
        if epm is not None and not epm.isNull():
            p.drawPixmap(ex + 12, ey + 6, epm)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(ec)
        p.drawText(QRect(ex + 30, ey + 5, ew - 36, 17), Qt.AlignLeft | Qt.AlignVCenter, el_name.upper())
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.setPen(QColor("#fff8e6"))
        mv = int(eff_m.get(ek, 0))
        p.drawText(QRect(ex + 12, ey + 24, ew - 20, 21), Qt.AlignLeft | Qt.AlignVCenter, f"{mv:,}".replace(",", "."))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#aec4d2"))
        p.drawText(
            QRect(ex + 12, ey + 45, ew - 20, 16),
            Qt.AlignLeft | Qt.AlignVCenter,
            f"{int(eff_rp.get(ek, 0))}% ({int(eff_rr.get(ek, 0))})",
        )

    # 3. Secondary Masteries & Defense/Utility (3x4 grid, y=240..388)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#e8d189"))
    p.drawText(QRect(rx, 237, rw, 16), Qt.AlignLeft | Qt.AlignVCenter, f"{tr('bld_sec_masteries')}  ·  {tr('bld_sec_secondary')}")
    sec_specs = (
        ("dist_mastery", "stat_dist", tr("bld_st_dist"), "#7cc8f0", False),
        ("melee_mastery", "stat_melee", tr("bld_st_melee"), "#f29b6e", False),
        ("crit_mastery", "crit", tr("bld_st_crit_m"), "#ffd85c", False),
        ("rear_mastery", "stat_rear", tr("bld_st_rear"), "#d39cf5", False),
        ("berserk_mastery", "stat_berserk", tr("bld_st_berserk"), "#ef7b7b", False),
        ("heal_mastery", "heal", tr("bld_st_heal"), "#7ee08f", False),
        ("block", "block", tr("bld_st_block"), "#8db8e8", True),
        ("willpower", "stat_will", tr("bld_st_will"), "#c79cf5", False),
        ("dodge", "stat_dodge", tr("bld_st_dodge"), "#96e0b4", False),
        ("lock", "stat_lock", tr("bld_st_lock"), "#e5b472", False),
        ("init", "stat_init", tr("bld_st_init"), "#e8d189", False),
        ("crit_res", "stat_res_crit", tr("bld_st_crit_res"), "#a5c8e8", False),
    )
    sw_tile = (rw - 12) // 3
    for i, (sk, ico, lbl, col, is_pct) in enumerate(sec_specs):
        r_i, c_i = divmod(i, 3)
        v = int(tot.get(sk, 0))
        vtxt = f"{v}%" if is_pct else f"{v:,}".replace(",", ".")
        _draw_tile(rx + c_i * (sw_tile + 6), 256 + r_i * 34, sw_tile, 28, ico, lbl, vtxt, col)

    # 4. Bottom 2-Column Build Details (y=400..626): Active Sublimations | Aptitudes Summary
    box_y = 400
    box_h = 226
    sub_w = int(rw * 0.56)
    apt_w = rw - sub_w - 8

    # Sublimations card
    _draw_build_panel(QRectF(rx, box_y, sub_w, box_h), "#f0c869", cut_px=9.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#f0c869"))
    p.drawText(QRect(rx + 12, box_y + 7, sub_w - 22, 16), Qt.AlignLeft | Qt.AlignVCenter, tr("bld_png_subs_hdr"))

    sy = box_y + 27
    shown_any = False
    if catalog is not None:
        if epic_sub_id and epic_sub_id in catalog.subs_by_id:
            esub = catalog.subs_by_id[epic_sub_id]
            shown_any = True
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(QColor("#ff6ec7"))
            p.drawText(QRect(rx + 10, sy, sub_w - 20, 17), Qt.AlignLeft | Qt.AlignVCenter, f"✦ {catalog.item_name(esub, lang)} ({tr('rarity_7')})")
            sy += 16
            ed = catalog.sublimation_desc(esub, lang).replace("\n", " · ")
            if ed:
                p.setFont(QFont("Segoe UI", 8))
                p.setPen(QColor("#cfc7d6"))
                p.drawText(QRect(rx + 18, sy, sub_w - 28, 30), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, ed[:135])
                sy += 31
        if relic_sub_id and relic_sub_id in catalog.subs_by_id:
            rsub = catalog.subs_by_id[relic_sub_id]
            shown_any = True
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(QColor("#d966ff"))
            p.drawText(QRect(rx + 10, sy, sub_w - 20, 17), Qt.AlignLeft | Qt.AlignVCenter, f"✦ {catalog.item_name(rsub, lang)} ({tr('rarity_5')})")
            sy += 16
            rd = catalog.sublimation_desc(rsub, lang).replace("\n", " · ")
            if rd:
                p.setFont(QFont("Segoe UI", 8))
                p.setPen(QColor("#cfc7d6"))
                p.drawText(QRect(rx + 18, sy, sub_w - 28, 30), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, rd[:135])
                sy += 31

        # Active piece sublimations
        piece_subs: list[str] = []
        for skey, _slk in ALL_SLOTS:
            sid = slots.get(skey)
            se = enchants.get(skey) if isinstance(enchants, dict) else None
            if not sid or not isinstance(se, dict):
                continue
            item = catalog.by_id.get(sid)
            psid = int(se.get("sub_id", 0) or 0)
            if item and psid in catalog.subs_by_id:
                psub = catalog.subs_by_id[psid]
                cols = [int(s.get("color", 1)) for s in (se.get("sockets") or [])[: int(item.get("sh", 0))]]
                if sublimation_matches_sockets(psub.get("pat") or [], cols):
                    piece_subs.append(catalog.item_name(psub, lang))
        if piece_subs:
            shown_any = True
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#ffd85c"))
            p.drawText(
                QRect(rx + 10, sy + 2, sub_w - 20, max(24, box_y + box_h - sy - 8)),
                Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
                "  ·  ".join(f"✦ {nm}" for nm in piece_subs),
            )
    if not shown_any:
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#7e8796"))
        p.drawText(QRect(rx + 10, sy + 12, sub_w - 20, 24), Qt.AlignLeft | Qt.AlignVCenter, tr("bld_png_no_subs"))

    # Aptitudes card
    ax = rx + sub_w + 8
    _draw_build_panel(QRectF(ax, box_y, apt_w, box_h), "#56d4c8", cut_px=9.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#7de0cf"))
    p.drawText(
        QRect(ax + 12, box_y + 7, apt_w - 22, 16),
        Qt.AlignLeft | Qt.AlignVCenter,
        f"{tr('bld_png_apts_hdr')} ({ap_sp}/{ap_tot})",
    )
    ay = box_y + 30
    for cat_lbl, line_txt in _aptitude_compact_summary(aptitudes):
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#e8d189"))
        p.drawText(QRect(ax + 10, ay, apt_w - 20, 15), Qt.AlignLeft | Qt.AlignVCenter, cat_lbl)
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor("#d8e4ea"))
        p.drawText(QRect(ax + 10, ay + 14, apt_w - 20, 18), Qt.AlignLeft | Qt.AlignVCenter, line_txt)
        ay += 38

    # Subtle bottom footer
    p.setFont(QFont("Segoe UI", 8))
    p.setPen(QColor("#7b8594"))
    p.drawText(
        QRect(16, H - 24, W - 32, 18),
        Qt.AlignLeft | Qt.AlignVCenter,
        "KrosmoLens · Theorycraft · Wakfu es propiedad de Ankama Games",
    )
    p.setPen(QColor(acc_c.red(), acc_c.green(), acc_c.blue(), 190))
    p.drawText(
        QRect(16, H - 24, W - 32, 18),
        Qt.AlignRight | Qt.AlignVCenter,
        "100% Lectura Pasiva · Datos Oficiales Ankama CDN + WakForge (MIT)",
    )

    p.restore()
    outer_rim = QLinearGradient(0, 0, W, H)
    outer_rim.setColorAt(0.0, QColor("#fae492"))
    outer_rim.setColorAt(0.5, QColor("#45c9d8"))
    outer_rim.setColorAt(1.0, QColor("#fae492"))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(outer_rim, 2.0))
    p.drawPath(outer)
    p.end()
    return pm
