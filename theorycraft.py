"""Passive Empirical Theorycraft, A/B Build Comparator, and Official Wakfu Damage Calculator."""

from __future__ import annotations

import html
import math
from typing import Any, Callable

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QIcon
from PyQt5.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from art import load_game_qpixmap, load_spell_qpixmap, monster_display_name, spell_display_name
from i18n import get_language, tr, tr_element
from parser import FightStats, WakfuState

_ORIENTATION_MULTS: tuple[tuple[str, float], ...] = (
    ("tc_orient_front", 1.0),
    ("tc_orient_side", 1.10),
    ("tc_orient_back", 1.25),
)

_DEFAULT_CALC: dict[str, Any] = {
    "base_dmg": 100,
    "orientation_idx": 0,
    "res_pct": 50,
    "a": {"elem": 1800, "sec": 600, "crit_m": 400, "di": 40, "crit_pct": 45},
    "b": {"elem": 1700, "sec": 750, "crit_m": 650, "di": 35, "crit_pct": 65},
}


def wakfu_res_rating_to_pct(rating: int | float) -> int:
    """Convert raw Wakfu Resistance rating to % reduction using official floor((1 - 0.8^(R/100))*100)."""
    return int(math.floor((1.0 - (0.8 ** (float(rating) / 100.0))) * 100.0))


def compute_wakfu_damage(
    base_dmg: float,
    elem_mastery: float,
    sec_mastery: float,
    crit_mastery: float,
    dmg_inflicted_pct: float,
    crit_chance_pct: float,
    res_pct: float,
    orientation_mult: float = 1.0,
) -> dict[str, Any]:
    """Compute official Wakfu normal, critical (x1.25), and expected average hit damage."""
    base = max(0.0, float(base_dmg))
    m_norm = max(-100.0, float(elem_mastery) + float(sec_mastery))
    m_crit = max(-100.0, m_norm + float(crit_mastery))
    di_mult = max(0.0, 1.0 + float(dmg_inflicted_pct) / 100.0)
    res_mult = max(0.0, min(1.0, 1.0 - float(res_pct) / 100.0))
    orient = max(0.5, float(orientation_mult))

    normal = base * (1.0 + m_norm / 100.0) * di_mult * orient * res_mult
    crit = base * (1.0 + m_crit / 100.0) * di_mult * orient * 1.25 * res_mult
    p_crit = max(0.0, min(100.0, float(crit_chance_pct))) / 100.0
    expected = normal * (1.0 - p_crit) + crit * p_crit
    return {
        "normal": int(round(normal)),
        "crit": int(round(crit)),
        "expected": int(round(expected)),
        "p_crit": p_crit,
    }


def select_bucket_fights(state: WakfuState, bucket_key: str) -> list[FightStats]:
    """Return matching FightStats slice for a virtual scope or build tag ('tag:<name>')."""
    pool = list(state.fight_history)
    if (
        state.current_fight is not None
        and state.current_fight not in pool
        and (state.current_fight.damage_dealt > 0 or state.current_fight.casts > 0)
    ):
        pool.append(state.current_fight)

    if bucket_key == "last_10":
        return pool[-10:]
    if bucket_key == "prev_10":
        return pool[-20:-10] if len(pool) > 10 else []
    if bucket_key == "last_25":
        return pool[-25:]
    if bucket_key.startswith("tag:"):
        tag = bucket_key[4:]
        return [f for f in pool if f.build_tag == tag]
    return pool


def summarize_fights(fights: list[FightStats]) -> dict[str, Any]:
    """Aggregate FightStats into empirical theorycraft KPIs, spell efficiency, rotations & matchups."""
    n = len(fights)
    wins = sum(1 for f in fights if not f.player_ko)
    defeats = n - wins
    tot_dmg = sum(f.damage_dealt for f in fights)
    timed_fights = [f for f in fights if f.duration() >= 2.0]
    timed_dmg = sum(f.damage_dealt for f in timed_fights)
    timed_dur = sum(f.duration() for f in timed_fights)
    tot_dur = timed_dur if timed_fights else sum(max(1.0, f.duration()) for f in fights)
    tot_turns = sum(max(1, f.turns) for f in fights)
    tot_casts = sum(f.casts for f in fights)
    tot_crits = sum(f.crits for f in fights)
    tot_hits = sum(f.hits for f in fights)
    tot_heal = sum(f.healing for f in fights)
    tot_armor = sum(f.armor for f in fights)

    best_hit: tuple[int, str, str] = (0, "", "")
    spell_agg: dict[str, dict[str, Any]] = {}
    top_turns_raw: list[dict[str, Any]] = []
    enemy_elem_agg: dict[str, dict[str, Any]] = {}

    for f in fights:
        if f.best_hit[0] > best_hit[0]:
            best_hit = f.best_hit

        for sname, sp in f.spells.items():
            ent = spell_agg.setdefault(
                sname,
                {"name": sname, "uses": 0, "crits": 0, "hits": 0, "damage": 0, "max_hit": 0, "elems": {}},
            )
            ent["uses"] += sp.uses
            ent["crits"] += sp.crits
            ent["hits"] += sp.hits
            ent["damage"] += sp.damage
            if sp.max_hit > ent["max_hit"]:
                ent["max_hit"] = sp.max_hit
            for el, ed in sp.by_element.items():
                ent["elems"][el] = ent["elems"].get(el, 0) + ed

        primary_enemy = f.enemy_summary()
        for t in f.turn_history:
            if t.damage_dealt <= 0:
                continue
            sp_parts = [
                f"{sp.uses}x {sn}" if sp.uses > 1 else sn
                for sn, sp in sorted(t.spells.items(), key=lambda kv: kv[1].damage, reverse=True)[:4]
            ]
            dom_el = max(t.by_element.items(), key=lambda kv: kv[1])[0] if t.by_element else ""
            top_turns_raw.append(
                {
                    "damage": t.damage_dealt,
                    "fight_num": f.number,
                    "turn_num": t.number,
                    "enemy": primary_enemy,
                    "crits": t.crits,
                    "casts": t.casts,
                    "rotation": " · ".join(sp_parts) if sp_parts else "—",
                    "element": dom_el,
                }
            )

        e_key, _ = f.primary_enemy()
        if e_key and e_key.lower() not in {"combate", "fight", "combat", "sin enemigos", "no enemies"} and f.by_element:
            ea = enemy_elem_agg.setdefault(
                e_key, {"enemy": e_key, "fights": 0, "total_damage": 0, "elems": {}}
            )
            ea["fights"] += 1
            ea["total_damage"] += f.damage_dealt
            for el, ed in f.by_element.items():
                ea["elems"][el] = ea["elems"].get(el, 0) + ed

    spells_out: list[dict[str, Any]] = []
    for ent in spell_agg.values():
        uses = int(ent["uses"])
        hits = int(ent["hits"])
        dmg = int(ent["damage"])
        dom_el = max(ent["elems"].items(), key=lambda kv: kv[1])[0] if ent["elems"] else ""
        spells_out.append(
            {
                "name": ent["name"],
                "uses": uses,
                "crits": int(ent["crits"]),
                "hits": hits,
                "damage": dmg,
                "max_hit": int(ent["max_hit"]),
                "dmg_per_use": (dmg / uses) if uses > 0 else float(dmg),
                "dmg_per_hit": (dmg / hits) if hits > 0 else 0.0,
                "crit_rate": (ent["crits"] * 100.0 / uses) if uses > 0 else 0.0,
                "share_pct": (dmg * 100.0 / tot_dmg) if tot_dmg > 0 else 0.0,
                "element": dom_el,
            }
        )
    spells_out.sort(key=lambda r: (r["damage"], r["dmg_per_use"]), reverse=True)

    top_turns_raw.sort(key=lambda r: r["damage"], reverse=True)

    enemy_elems_out: list[dict[str, Any]] = []
    for ea in enemy_elem_agg.values():
        eb = sorted(ea["elems"].items(), key=lambda kv: kv[1], reverse=True)
        el_sum = sum(v for _, v in eb) or 1
        enemy_elems_out.append(
            {
                "enemy": ea["enemy"],
                "fights": ea["fights"],
                "total_damage": ea["total_damage"],
                "best_elem": eb[0][0] if eb else "",
                "breakdown": [(el, v, v * 100.0 / el_sum) for el, v in eb[:3]],
            }
        )
    enemy_elems_out.sort(key=lambda r: (r["fights"], r["total_damage"]), reverse=True)

    return {
        "fights": n,
        "wins": wins,
        "defeats": defeats,
        "win_rate": (wins * 100.0 / n) if n > 0 else 0.0,
        "total_damage": tot_dmg,
        "total_duration": tot_dur,
        "total_turns": tot_turns,
        "total_casts": tot_casts,
        "total_crits": tot_crits,
        "total_hits": tot_hits,
        "avg_dps": (timed_dmg / timed_dur) if timed_fights and timed_dur > 0 else ((tot_dmg / tot_dur) if tot_dur > 0 and n > 0 else 0.0),
        "dmg_per_turn": (tot_dmg / tot_turns) if tot_turns > 0 and n > 0 else 0.0,
        "dmg_per_fight": (tot_dmg / n) if n > 0 else 0.0,
        "avg_turns": (tot_turns / n) if n > 0 else 0.0,
        "avg_duration": (timed_dur / len(timed_fights)) if timed_fights else ((tot_dur / n) if n > 0 else 0.0),
        "crit_rate": (tot_crits * 100.0 / tot_casts) if tot_casts > 0 else 0.0,
        "heal_per_fight": (tot_heal / n) if n > 0 else 0.0,
        "armor_per_fight": (tot_armor / n) if n > 0 else 0.0,
        "best_hit": best_hit,
        "spells": spells_out,
        "top_turns": top_turns_raw[:5],
        "enemy_elements": enemy_elems_out[:6],
    }


class TheorycraftView(QWidget):
    """4-sub-tab Wakfu Theorycraft cockpit: Empirical, A/B Comparator, Damage Calculator & Visual Equipador."""

    def __init__(
        self,
        base_dir: Any = None,
        on_set_active_build: Callable[[str], None] | None = None,
        on_tag_recent: Callable[[str, int], None] | None = None,
        on_save_calc: Callable[[dict[str, Any]], None] | None = None,
        on_save_builds: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        super().__init__()
        from pathlib import Path as _Path
        from builder_ui import BuilderView
        from ui_common import (
            ELEM_COLORS,
            _FitWidthScrollArea,
            _SCROLLBAR_QSS,
            _SMASH_BTN_NEUTRAL,
            _SmashKpiTile,
            _WakfuCopperBar,
            _bind_i18n,
            _clear_layout,
            fmt_compact,
            fmt_int,
            fmt_stopwatch,
        )

        self._base_dir = _Path(base_dir) if base_dir is not None else _Path(".")
        self._builder_cls = BuilderView
        self._elem_colors = ELEM_COLORS
        self._clear_layout = _clear_layout
        self._fmt_compact = fmt_compact
        self._fmt_int = fmt_int
        self._fmt_stopwatch = fmt_stopwatch
        self._scroll_cls = _FitWidthScrollArea
        self._scrollbar_qss = _SCROLLBAR_QSS
        self._smash_btn_css = _SMASH_BTN_NEUTRAL
        self._smash_kpi_cls = _SmashKpiTile
        self._copper_bar_cls = _WakfuCopperBar
        self._bind_i18n = _bind_i18n

        self._on_set_active_build = on_set_active_build
        self._on_tag_recent = on_tag_recent
        self._on_save_calc = on_save_calc
        self._on_save_builds = on_save_builds

        self._sub_idx: int = 0
        self._emp_scope: str = "last_25"
        self._ab_a: str = "last_10"
        self._ab_b: str = "prev_10"
        self._last_sig: tuple[Any, ...] = ()
        self._last_state: WakfuState | None = None
        self._last_cfg: dict[str, Any] = {}
        self._calc_loaded: bool = False
        self._loading_calc: bool = False

        self._build_ui()

    def _make_card(self, title_key: str, icon_name: str, accent: str = "#e8d189") -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("tcCard")
        card.setStyleSheet(
            "QFrame#tcCard { "
            "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(27, 32, 42, 246), stop:1 rgba(16, 20, 27, 250)); "
            "border: 1px solid #445062; border-top: 1px solid #c2a96e; border-radius: 7px; }"
        )
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        hdr = self._copper_bar_cls(height=28)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(10, 2, 10, 2)
        hl.setSpacing(6)
        ico = QLabel()
        ico.setFixedSize(14, 14)
        ico.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap(icon_name, 14, accent)
        if pm is not None and not pm.isNull():
            ico.setPixmap(pm)
        hl.addWidget(ico)
        tl = self._bind_i18n(QLabel(tr(title_key).upper()), title_key, upper=True)
        tl.setStyleSheet(
            f"color: #fff6dc; font-size: 11px; font-weight: bold; "
            "letter-spacing: 0.7px; background: transparent; border: none;"
        )
        hl.addWidget(tl, 1)
        lay.addWidget(hdr)

        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(9, 8, 9, 9)
        bl.setSpacing(7)
        lay.addWidget(body, 1)
        return card, bl

    def _make_scroll(self, inner: QWidget) -> QWidget:
        sc = self._scroll_cls()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setStyleSheet("QScrollArea { background: transparent; border: none; }" + self._scrollbar_qss)
        sc.setWidget(inner)
        return sc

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
        btn_css = self._smash_btn_css

        # --- Top Bar: 4 Smash Sub-tab Plaques + Active Build Tagger ---
        top_bar = QFrame()
        top_bar.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(28, 34, 45, 244), stop:1 rgba(18, 22, 30, 248)); "
            "border: 1px solid #445062; border-left: 3px solid #fae492; border-radius: 7px; }"
        )
        tl = QHBoxLayout(top_bar)
        tl.setContentsMargins(10, 6, 10, 6)
        tl.setSpacing(7)

        self._sub_btns: list[QPushButton] = []
        for idx, (lbl_key, ico) in enumerate(
            (
                ("tc_sub_builder", "chest"),
                ("tc_sub_empirical", "damage"),
                ("tc_sub_ab", "battle"),
                ("tc_sub_calc", "crit"),
            )
        ):
            b = self._bind_i18n(QPushButton(tr(lbl_key)), lbl_key)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(29)
            pm = load_game_qpixmap(ico, 13, "#fae492")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
            b.clicked.connect(lambda _c=False, i=idx: self._select_sub(i))
            self._sub_btns.append(b)
            tl.addWidget(b)

        tl.addStretch(1)

        tag_lbl = self._bind_i18n(QLabel(tr("tc_active_build")), "tc_active_build")
        tag_lbl.setStyleSheet("color: #9ea5b0; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        tl.addWidget(tag_lbl)

        self.build_tag_combo = QComboBox()
        self.build_tag_combo.setEditable(True)
        self.build_tag_combo.setInsertPolicy(QComboBox.NoInsert)
        self.build_tag_combo.setFixedHeight(25)
        self.build_tag_combo.setMinimumWidth(138)
        self.build_tag_combo.setMaximumWidth(185)
        self.build_tag_combo.setStyleSheet(combo_css)
        if self.build_tag_combo.lineEdit() is not None:
            self.build_tag_combo.lineEdit().setPlaceholderText(tr("tc_build_ph"))
            self.build_tag_combo.lineEdit().editingFinished.connect(self._commit_active_build)
        self.build_tag_combo.activated[str].connect(lambda _s: self._commit_active_build())
        tl.addWidget(self.build_tag_combo)

        self.tag_recent_btn = self._bind_i18n(
            QPushButton(tr("tc_tag_recent_btn")), "tc_tag_recent_btn", tip_key="tc_tag_recent_tip"
        )
        self.tag_recent_btn.setFixedHeight(25)
        self.tag_recent_btn.setCursor(Qt.PointingHandCursor)
        self.tag_recent_btn.setStyleSheet(btn_css)
        self.tag_recent_btn.clicked.connect(self._apply_tag_to_recent)
        tl.addWidget(self.tag_recent_btn)
        root.addWidget(top_bar)

        def _sync_tag_btn(*_a: Any) -> None:
            self.tag_recent_btn.setEnabled(bool(self.build_tag_combo.currentText().strip()))

        if self.build_tag_combo.lineEdit() is not None:
            self.build_tag_combo.lineEdit().textChanged.connect(_sync_tag_btn)
        self.build_tag_combo.currentIndexChanged.connect(_sync_tag_btn)
        self.tag_recent_btn.setEnabled(False)

        self.sub_stack = QStackedWidget()
        self.sub_stack.setStyleSheet("background: transparent;")
        self.builder_view = self._builder_cls(
            base_dir=self._base_dir,
            on_save_builds=self._on_save_builds,
            on_send_to_calc=self._apply_builder_stats_to_calc,
        )
        builder_page = QWidget()
        builder_lay = QVBoxLayout(builder_page)
        builder_lay.setContentsMargins(0, 0, 0, 0)
        builder_lay.setSpacing(6)
        builder_lay.addWidget(self._help_bar("tc_help_builder"))
        builder_lay.addWidget(self.builder_view, 1)
        self.sub_stack.addWidget(builder_page)
        self.sub_stack.addWidget(self._build_empirical_page(combo_css))
        self.sub_stack.addWidget(self._build_ab_page(combo_css))
        self.sub_stack.addWidget(self._build_calc_page(combo_css))
        root.addWidget(self.sub_stack, 1)

        self._select_sub(0, trigger_catalog=False)

    def _apply_builder_stats_to_calc(self, target_key: str, stats: dict[str, int]) -> None:
        if target_key not in self._calc_spins:
            return
        self._loading_calc = True
        try:
            for k, sp in self._calc_spins[target_key].items():
                if k in stats:
                    sp.setValue(int(stats[k]))
        finally:
            self._loading_calc = False
        self._recompute_calc(save=True)
        self._select_sub(3, trigger_catalog=False)

    def refresh_language(self) -> None:
        """Refresh dynamic Theorycraft labels, combo items, and Equipment Builder item names."""
        if hasattr(self, "build_tag_combo") and self.build_tag_combo.lineEdit() is not None:
            self.build_tag_combo.lineEdit().setPlaceholderText(tr("tc_build_ph"))
        if hasattr(self, "calc_orient_combo"):
            for i, (_mult, okey) in enumerate(
                ((1.0, "tc_orient_front"), (1.1, "tc_orient_side"), (1.25, "tc_orient_rear"))
            ):
                if i < self.calc_orient_combo.count():
                    self.calc_orient_combo.setItemText(i, tr(okey))
        if hasattr(self, "builder_view") and hasattr(self.builder_view, "refresh_language"):
            self.builder_view.refresh_language()

    def _select_sub(self, idx: int, trigger_catalog: bool = True) -> None:
        self._sub_idx = max(0, min(3, idx))
        self.sub_stack.setCurrentIndex(self._sub_idx)
        for i, b in enumerate(self._sub_btns):
            active = i == self._sub_idx
            b.setChecked(active)
            b.setStyleSheet(
                "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(132, 112, 66, 240), stop:1 rgba(64, 54, 34, 240)); "
                "color: #fff9e6; border: 1px solid #fae492; border-left: 3px solid #ffffff; "
                "border-radius: 5px; font-size: 10.5px; font-weight: bold; padding: 3px 12px; }"
                if active
                else "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #242a34, stop:1 #171c23); "
                "color: #a8b4c0; border: 1px solid #353f4d; border-left: 2px solid #495668; "
                "border-radius: 5px; font-size: 10.5px; font-weight: bold; padding: 3px 12px; }"
                "QPushButton:hover { background: #303744; border-color: #e8d189; border-left-color: #fae492; color: #ffffff; }"
            )
        if trigger_catalog and self._sub_idx == 0 and self.builder_view.catalog is None:
            self.builder_view.ensure_catalog_loaded(force_refresh=False)

    def _commit_active_build(self) -> None:
        txt = self.build_tag_combo.currentText().strip()[:32]
        if self._on_set_active_build is not None:
            self._on_set_active_build(txt)
        if self._last_state is not None:
            self.update_theorycraft(self._last_state, self._last_cfg, force=True)

    def _apply_tag_to_recent(self) -> None:
        txt = self.build_tag_combo.currentText().strip()[:32]
        if not txt:
            return
        if self._on_set_active_build is not None:
            self._on_set_active_build(txt)
        if self._on_tag_recent is not None:
            self._on_tag_recent(txt, 10)
        if self._last_state is not None:
            self.update_theorycraft(self._last_state, self._last_cfg, force=True)

    # --- SUB-PAGE 0: EMPIRICAL ANALYSIS ---
    def _help_bar(self, key: str) -> QWidget:
        """Sleek Smash explainer strip shown at the top of each Theorycraft sub-page."""
        w = QFrame()
        w.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(22, 48, 58, 228), stop:1 rgba(18, 24, 32, 228)); "
            "border: 1px solid #386e7a; border-left: 3px solid #68d8e6; border-radius: 5px; }"
        )
        hl = QHBoxLayout(w)
        hl.setContentsMargins(10, 5, 10, 5)
        hl.setSpacing(7)
        ico = QLabel("ℹ")
        ico.setStyleSheet(
            "color: #7ee8f4; font-size: 12px; font-weight: bold; background: transparent; border: none;"
        )
        hl.addWidget(ico)
        txt = self._bind_i18n(QLabel(tr(key)), key)
        txt.setWordWrap(True)
        txt.setStyleSheet(
            "color: #d6e4ea; font-size: 10px; background: transparent; border: none;"
        )
        hl.addWidget(txt, 1)
        return w

    def _build_empirical_page(self, combo_css: str) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(self._help_bar("tc_help_empirical"))

        # Scope strip + 4 KPI tiles
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        sc_lbl = self._bind_i18n(QLabel(tr("tc_scope_lbl")), "tc_scope_lbl")
        sc_lbl.setStyleSheet("color: #9ea5b0; font-size: 10px; font-weight: bold;")
        top_row.addWidget(sc_lbl)

        self.emp_scope_combo = QComboBox()
        self.emp_scope_combo.setFixedHeight(24)
        self.emp_scope_combo.setMinimumWidth(148)
        self.emp_scope_combo.setStyleSheet(combo_css)
        self.emp_scope_combo.currentIndexChanged.connect(self._on_emp_scope_changed)
        top_row.addWidget(self.emp_scope_combo)
        top_row.addStretch(1)

        self.emp_count_lbl = QLabel("")
        self.emp_count_lbl.setStyleSheet("color: #c8bfa4; font-size: 10px; font-weight: bold;")
        top_row.addWidget(self.emp_count_lbl)
        lay.addLayout(top_row)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(9)
        self._emp_kpis: dict[str, tuple[QLabel, QLabel]] = {}
        for kkey, lbl_key, col in (
            ("dps", "tc_kpi_dps", "#6fc2e8"),
            ("dpt", "tc_kpi_dpt", "#f0c869"),
            ("crit", "tc_kpi_crit", "#ffd85c"),
            ("peak", "tc_kpi_peak", "#9be0b0"),
        ):
            box = self._smash_kpi_cls(col)
            box.setMinimumHeight(74)
            bl = QVBoxLayout(box)
            bl.setContentsMargins(14, 7, 10, 7)
            bl.setSpacing(2)
            kl = self._bind_i18n(QLabel(tr(lbl_key).upper()), lbl_key)
            kl.setStyleSheet("color: #b4c4ce; font-size: 9.5px; font-weight: bold; letter-spacing: 0.6px; background: transparent; border: none;")
            vl = QLabel("—")
            vl.setStyleSheet(f"color: {col}; font-size: 20px; font-weight: bold; background: transparent; border: none;")
            sl = QLabel("")
            sl.setStyleSheet("color: #9cb0bc; font-size: 9.5px; background: transparent; border: none;")
            bl.addWidget(kl)
            bl.addWidget(vl)
            bl.addWidget(sl)
            kpi_row.addWidget(box, 1)
            self._emp_kpis[kkey] = (vl, sl)
        lay.addLayout(kpi_row)

        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(5)

        sp_card, sp_b = self._make_card("tc_spells_title", "spell", "#6fc2e8")
        self._spells_inner = QWidget()
        self._spells_inner.setStyleSheet("background: transparent;")
        self._spells_lay = QVBoxLayout(self._spells_inner)
        self._spells_lay.setContentsMargins(0, 0, 2, 0)
        self._spells_lay.setSpacing(4)
        sp_b.addWidget(self._make_scroll(self._spells_inner), 1)
        split.addWidget(sp_card)

        right_col = QWidget()
        rc_lay = QVBoxLayout(right_col)
        rc_lay.setContentsMargins(0, 0, 0, 0)
        rc_lay.setSpacing(6)

        rot_card, rot_b = self._make_card("tc_rotations_title", "crit", "#f0c869")
        self._rot_inner = QWidget()
        self._rot_inner.setStyleSheet("background: transparent;")
        self._rot_lay = QVBoxLayout(self._rot_inner)
        self._rot_lay.setContentsMargins(0, 0, 2, 0)
        self._rot_lay.setSpacing(4)
        rot_b.addWidget(self._make_scroll(self._rot_inner), 1)
        rc_lay.addWidget(rot_card, 1)

        mat_card, mat_b = self._make_card("tc_matchups_title", "compass", "#9be0b0")
        self._mat_inner = QWidget()
        self._mat_inner.setStyleSheet("background: transparent;")
        self._mat_lay = QVBoxLayout(self._mat_inner)
        self._mat_lay.setContentsMargins(0, 0, 2, 0)
        self._mat_lay.setSpacing(4)
        mat_b.addWidget(self._make_scroll(self._mat_inner), 1)
        rc_lay.addWidget(mat_card, 1)

        split.addWidget(right_col)
        split.setSizes([520, 400])
        lay.addWidget(split, 1)
        return page

    def _on_emp_scope_changed(self, idx: int) -> None:
        if idx < 0:
            return
        data = self.emp_scope_combo.itemData(idx)
        if data:
            self._emp_scope = str(data)
            if self._last_state is not None:
                self._refresh_empirical(self._last_state)

    # --- SUB-PAGE 1: A/B BUILD COMPARATOR ---
    def _build_ab_page(self, combo_css: str) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(self._help_bar("tc_help_ab"))

        sel_bar = QFrame()
        sel_bar.setStyleSheet(
            "QFrame { background: rgba(21, 25, 32, 232); border: 1px solid #39404c; border-radius: 5px; }"
        )
        sl = QHBoxLayout(sel_bar)
        sl.setContentsMargins(10, 6, 10, 6)
        sl.setSpacing(8)

        la = QLabel("BUILD A")
        la.setStyleSheet("color: #6fc2e8; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        sl.addWidget(la)
        self.ab_combo_a = QComboBox()
        self.ab_combo_a.setFixedHeight(25)
        self.ab_combo_a.setMinimumWidth(160)
        self.ab_combo_a.setStyleSheet(combo_css)
        self.ab_combo_a.currentIndexChanged.connect(self._on_ab_changed)
        sl.addWidget(self.ab_combo_a, 1)

        vs = QLabel("VS")
        vs.setStyleSheet("color: #e8d189; font-size: 11px; font-weight: bold; background: transparent; border: none;")
        sl.addWidget(vs)

        lb = QLabel("BUILD B")
        lb.setStyleSheet("color: #f0c869; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        sl.addWidget(lb)
        self.ab_combo_b = QComboBox()
        self.ab_combo_b.setFixedHeight(25)
        self.ab_combo_b.setMinimumWidth(160)
        self.ab_combo_b.setStyleSheet(combo_css)
        self.ab_combo_b.currentIndexChanged.connect(self._on_ab_changed)
        sl.addWidget(self.ab_combo_b, 1)
        lay.addWidget(sel_bar)

        ab_card, ab_b = self._make_card("tc_ab_title", "battle", "#e8d189")
        self._ab_inner = QWidget()
        self._ab_inner.setStyleSheet("background: transparent;")
        self._ab_lay = QVBoxLayout(self._ab_inner)
        self._ab_lay.setContentsMargins(0, 0, 2, 0)
        self._ab_lay.setSpacing(4)
        ab_b.addWidget(self._make_scroll(self._ab_inner), 1)
        lay.addWidget(ab_card, 1)
        return page

    def _on_ab_changed(self, _idx: int) -> None:
        da = self.ab_combo_a.currentData()
        db = self.ab_combo_b.currentData()
        if da:
            self._ab_a = str(da)
        if db:
            self._ab_b = str(db)
        if self._last_state is not None:
            self._refresh_ab(self._last_state)

    # --- SUB-PAGE 2: OFFICIAL WAKFU DAMAGE CALCULATOR ---
    def _build_calc_page(self, combo_css: str) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(self._help_bar("tc_help_calc"))

        spin_css = (
            "QSpinBox { background: #141820; color: #f6efe0; border: 1px solid #4c463a; "
            "border-radius: 4px; padding: 2px 6px; font-size: 11px; font-weight: bold; }"
            "QSpinBox:hover { border-color: #e8d189; }"
        )

        # Shared spell / target settings bar
        shared = QFrame()
        shared.setStyleSheet(
            "QFrame { background: rgba(21, 25, 32, 232); border: 1px solid #39404c; border-radius: 5px; }"
        )
        shl = QHBoxLayout(shared)
        shl.setContentsMargins(10, 6, 10, 6)
        shl.setSpacing(10)

        def _add_shared_spin(lbl_key: str, lo: int, hi: int, val: int, suffix: str = "") -> QSpinBox:
            lbl = self._bind_i18n(QLabel(tr(lbl_key)), lbl_key)
            lbl.setStyleSheet("color: #b4bcc6; font-size: 10px; font-weight: bold; background: transparent; border: none;")
            shl.addWidget(lbl)
            sp = QSpinBox()
            sp.setRange(lo, hi)
            sp.setValue(val)
            if suffix:
                sp.setSuffix(suffix)
            sp.setFixedHeight(25)
            sp.setStyleSheet(spin_css)
            sp.valueChanged.connect(self._on_calc_changed)
            shl.addWidget(sp)
            return sp

        self.calc_base_spin = _add_shared_spin("tc_calc_base", 1, 2000, 100)
        self.calc_res_spin = _add_shared_spin("tc_calc_res", 0, 95, 50, "%")

        olbl = self._bind_i18n(QLabel(tr("tc_calc_orient")), "tc_calc_orient")
        olbl.setStyleSheet("color: #b4bcc6; font-size: 10px; font-weight: bold; background: transparent; border: none;")
        shl.addWidget(olbl)
        self.calc_orient_combo = QComboBox()
        self.calc_orient_combo.setFixedHeight(25)
        self.calc_orient_combo.setStyleSheet(combo_css)
        for okey, omult in _ORIENTATION_MULTS:
            self.calc_orient_combo.addItem(tr(okey), omult)
        self.calc_orient_combo.currentIndexChanged.connect(self._on_calc_changed)
        shl.addWidget(self.calc_orient_combo)
        shl.addStretch(1)
        lay.addWidget(shared)

        # Side-by-side Build A & Build B stat inputs
        builds_row = QHBoxLayout()
        builds_row.setSpacing(8)
        self._calc_spins: dict[str, dict[str, QSpinBox]] = {"a": {}, "b": {}}
        self._calc_out_lbls: dict[str, QLabel] = {}

        for bkey, title_key, accent in (
            ("a", "tc_calc_build_a", "#6fc2e8"),
            ("b", "tc_calc_build_b", "#f0c869"),
        ):
            card, bl = self._make_card(title_key, "crit" if bkey == "b" else "damage", accent)
            grid = QGridLayout()
            grid.setSpacing(5)
            fields = (
                ("elem", "tc_stat_elem", -500, 15000, _DEFAULT_CALC[bkey]["elem"], ""),
                ("sec", "tc_stat_sec", -500, 15000, _DEFAULT_CALC[bkey]["sec"], ""),
                ("crit_m", "tc_stat_crit_m", -500, 10000, _DEFAULT_CALC[bkey]["crit_m"], ""),
                ("di", "tc_stat_di", -100, 500, _DEFAULT_CALC[bkey]["di"], "%"),
                ("crit_pct", "tc_stat_crit_pct", 0, 100, _DEFAULT_CALC[bkey]["crit_pct"], "%"),
            )
            for r_i, (fkey, f_i18n, lo, hi, dv, suf) in enumerate(fields):
                fl = self._bind_i18n(QLabel(tr(f_i18n)), f_i18n)
                fl.setStyleSheet("color: #c9c3b6; font-size: 10px; background: transparent; border: none;")
                sp = QSpinBox()
                sp.setRange(lo, hi)
                sp.setValue(dv)
                if suf:
                    sp.setSuffix(suf)
                sp.setFixedHeight(24)
                sp.setStyleSheet(spin_css)
                sp.valueChanged.connect(self._on_calc_changed)
                grid.addWidget(fl, r_i, 0)
                grid.addWidget(sp, r_i, 1)
                self._calc_spins[bkey][fkey] = sp
            bl.addLayout(grid)

            out_lbl = QLabel("")
            out_lbl.setTextFormat(Qt.RichText)
            out_lbl.setWordWrap(True)
            out_lbl.setStyleSheet(
                f"background: rgba(15, 19, 25, 225); border: 1px solid {accent}; "
                "border-radius: 5px; padding: 6px 8px; font-size: 11px; color: #f4efe0;"
            )
            bl.addWidget(out_lbl)
            self._calc_out_lbls[bkey] = out_lbl
            builds_row.addWidget(card, 1)
        lay.addLayout(builds_row)

        # Verdict + Resistance table + Real spell calibration
        res_card, res_b = self._make_card("tc_calc_verdict_title", "trophy", "#9be0b0")
        self.calc_verdict_lbl = QLabel("")
        self.calc_verdict_lbl.setTextFormat(Qt.RichText)
        self.calc_verdict_lbl.setWordWrap(True)
        self.calc_verdict_lbl.setStyleSheet("font-size: 12px; color: #f5efe2; background: transparent; border: none;")
        res_b.addWidget(self.calc_verdict_lbl)

        self.calc_res_table_lbl = QLabel("")
        self.calc_res_table_lbl.setTextFormat(Qt.RichText)
        self.calc_res_table_lbl.setWordWrap(True)
        self.calc_res_table_lbl.setStyleSheet(
            "background: rgba(16, 20, 26, 210); border: 1px solid #353d48; "
            "border-radius: 4px; padding: 6px 8px; font-size: 10px; color: #d6d0c2;"
        )
        res_b.addWidget(self.calc_res_table_lbl)

        self.calc_calib_lbl = QLabel("")
        self.calc_calib_lbl.setTextFormat(Qt.RichText)
        self.calc_calib_lbl.setWordWrap(True)
        self.calc_calib_lbl.setStyleSheet("font-size: 10px; color: #9eb2bc; background: transparent; border: none;")
        res_b.addWidget(self.calc_calib_lbl)
        lay.addWidget(res_card, 1)

        self._recompute_calc(save=False)
        return page

    def _load_calc_from_cfg(self, cfg: dict[str, Any]) -> None:
        raw = cfg.get("theorycraft_calc")
        if not isinstance(raw, dict) or not raw:
            return
        self._loading_calc = True
        try:
            self.calc_base_spin.setValue(int(raw.get("base_dmg", 100)))
            self.calc_res_spin.setValue(int(raw.get("res_pct", 50)))
            oi = int(raw.get("orientation_idx", 0))
            if 0 <= oi < self.calc_orient_combo.count():
                self.calc_orient_combo.setCurrentIndex(oi)
            for bkey in ("a", "b"):
                bd = raw.get(bkey)
                if isinstance(bd, dict):
                    for fkey, sp in self._calc_spins[bkey].items():
                        if fkey in bd:
                            sp.setValue(int(bd[fkey]))
        finally:
            self._loading_calc = False
        self._recompute_calc(save=False)

    def _on_calc_changed(self, _v: Any = None) -> None:
        if self._loading_calc:
            return
        self._recompute_calc(save=True)

    def _recompute_calc(self, save: bool = False) -> None:
        base = self.calc_base_spin.value()
        res = self.calc_res_spin.value()
        oi = max(0, self.calc_orient_combo.currentIndex())
        omult = float(self.calc_orient_combo.itemData(oi) or 1.0)

        results: dict[str, dict[str, Any]] = {}
        payload: dict[str, Any] = {"base_dmg": base, "res_pct": res, "orientation_idx": oi}
        for bkey, col in (("a", "#6fc2e8"), ("b", "#f0c869")):
            vals = {k: sp.value() for k, sp in self._calc_spins[bkey].items()}
            payload[bkey] = vals
            r = compute_wakfu_damage(
                base,
                vals["elem"],
                vals["sec"],
                vals["crit_m"],
                vals["di"],
                vals["crit_pct"],
                res,
                orientation_mult=omult,
            )
            results[bkey] = r
            self._calc_out_lbls[bkey].setText(
                f'{html.escape(tr("tc_out_normal"))}: <b>{self._fmt_int(r["normal"])}</b> &nbsp;·&nbsp; '
                f'{html.escape(tr("tc_out_crit"))}: <b style="color:#ffd85c;">{self._fmt_int(r["crit"])}</b><br>'
                f'{html.escape(tr("tc_out_expected"))}: <b style="color:{col}; font-size:13px;">{self._fmt_int(r["expected"])}</b>'
            )

        ea, eb = results["a"]["expected"], results["b"]["expected"]
        if ea > 0 and eb != ea:
            pct = ((eb - ea) * 100.0) / ea
            win_lbl = "Build B" if eb > ea else "Build A"
            wcol = "#f0c869" if eb > ea else "#6fc2e8"
            diff = abs(eb - ea)
            self.calc_verdict_lbl.setText(
                f'<b style="color:{wcol};">{win_lbl}</b> {html.escape(tr("tc_verdict_wins"))} '
                f'<b style="color:#8ce88a;">+{abs(pct):.1f}%</b> (+{self._fmt_int(diff)} {html.escape(tr("tc_out_expected")).lower()})'
            )
        else:
            self.calc_verdict_lbl.setText(f'<b style="color:#d6d0c2;">{html.escape(tr("tc_verdict_tie"))}</b>')

        # Resistance tier comparison row (0%, 30%, 50%, 70%, 80%)
        cells: list[str] = []
        for rt in (0, 30, 50, 70, 80):
            va = payload["a"]
            vb = payload["b"]
            ra = compute_wakfu_damage(base, va["elem"], va["sec"], va["crit_m"], va["di"], va["crit_pct"], rt, omult)["expected"]
            rb = compute_wakfu_damage(base, vb["elem"], vb["sec"], vb["crit_m"], vb["di"], vb["crit_pct"], rt, omult)["expected"]
            cells.append(
                f'<b style="color:#a9b3be;">{rt}%:</b> '
                f'<span style="color:#6fc2e8;">{self._fmt_int(ra)}</span> / '
                f'<span style="color:#f0c869;">{self._fmt_int(rb)}</span>'
            )
        self.calc_res_table_lbl.setText(
            f'<b style="color:#e8d189;">{html.escape(tr("tc_res_tiers"))}</b> &nbsp; ' + " &nbsp;|&nbsp; ".join(cells)
        )

        if save and self._on_save_calc is not None:
            self._on_save_calc(payload)

    # --- LIVE REFRESH ---
    def _sync_bucket_combos(self, state: WakfuState, active_tag: str) -> None:
        tags = state.available_build_tags()
        # Update active build tag selector without clobbering user typing
        if not self.build_tag_combo.hasFocus():
            cur_items = [self.build_tag_combo.itemText(i) for i in range(self.build_tag_combo.count())]
            want_items = [""] + tags
            if cur_items != want_items:
                self.build_tag_combo.blockSignals(True)
                self.build_tag_combo.clear()
                self.build_tag_combo.addItems(want_items)
                self.build_tag_combo.blockSignals(False)
            if self.build_tag_combo.currentText() != active_tag:
                self.build_tag_combo.blockSignals(True)
                self.build_tag_combo.setCurrentText(active_tag)
                self.build_tag_combo.blockSignals(False)

        emp_opts: list[tuple[str, str]] = [
            ("last_10", tr("tc_scope_last10")),
            ("last_25", tr("tc_scope_last25")),
            ("all", tr("tc_scope_all")),
        ] + [(f"tag:{t}", f"🏷 {t}") for t in tags]

        ab_opts: list[tuple[str, str]] = [
            ("last_10", tr("tc_scope_last10")),
            ("prev_10", tr("tc_scope_prev10")),
            ("last_25", tr("tc_scope_last25")),
            ("all", tr("tc_scope_all")),
        ] + [(f"tag:{t}", f"🏷 {t}") for t in tags]

        def _sync_combo(cb: QComboBox, opts: list[tuple[str, str]], cur_val: str) -> str:
            existing = [(cb.itemData(i), cb.itemText(i)) for i in range(cb.count())]
            if existing != opts:
                cb.blockSignals(True)
                cb.clear()
                for val, lbl in opts:
                    cb.addItem(lbl, val)
                idx = next((i for i, (v, _) in enumerate(opts) if v == cur_val), 0)
                cb.setCurrentIndex(idx)
                cb.blockSignals(False)
                return opts[idx][0] if opts else cur_val
            return cur_val

        self._emp_scope = _sync_combo(self.emp_scope_combo, emp_opts, self._emp_scope)
        # Auto-pick 2 tagged builds for A/B if user still has default virtual buckets and 2+ tags exist
        if len(tags) >= 2 and self._ab_a == "last_10" and self._ab_b == "prev_10":
            self._ab_a = f"tag:{tags[0]}"
            self._ab_b = f"tag:{tags[1]}"
        self._ab_a = _sync_combo(self.ab_combo_a, ab_opts, self._ab_a)
        self._ab_b = _sync_combo(self.ab_combo_b, ab_opts, self._ab_b)

    def _refresh_empirical(self, state: WakfuState) -> None:
        fights = select_bucket_fights(state, self._emp_scope)
        s = summarize_fights(fights)
        self.emp_count_lbl.setText(
            tr("tc_fights_summary", n=s["fights"], w=s["wins"], l=s["defeats"])
        )

        self._emp_kpis["dps"][0].setText(f"{self._fmt_int(s['avg_dps'])}/s" if s["fights"] else "—")
        self._emp_kpis["dps"][1].setText(f"{self._fmt_compact(s['dmg_per_fight'])}/{tr('tc_fight_short')}" if s["fights"] else "")

        self._emp_kpis["dpt"][0].setText(self._fmt_int(s["dmg_per_turn"]) if s["fights"] else "—")
        self._emp_kpis["dpt"][1].setText(f"{s['avg_turns']:.1f} t/{tr('tc_fight_short')}" if s["fights"] else "")

        self._emp_kpis["crit"][0].setText(f"{s['crit_rate']:.1f}%" if s["total_casts"] else "—")
        bh = s["best_hit"]
        bh_sp = spell_display_name(bh[1])[:14] if bh[0] > 0 else ""
        self._emp_kpis["crit"][1].setText(f"{tr('tc_max_short')} {self._fmt_int(bh[0])} ({bh_sp})" if bh[0] > 0 else "")

        if s["top_turns"]:
            pt = s["top_turns"][0]
            pt_en = tr("scope_fight") if pt["enemy"] == "Combate" else monster_display_name(pt["enemy"])
            self._emp_kpis["peak"][0].setText(self._fmt_int(pt["damage"]))
            self._emp_kpis["peak"][1].setText(f"#{pt['fight_num']} · T{pt['turn_num']} · {pt_en[:16]}")
        else:
            self._emp_kpis["peak"][0].setText("—")
            self._emp_kpis["peak"][1].setText("")

        # Spell efficiency table
        self._clear_layout(self._spells_lay)
        if not s["spells"]:
            empty = QLabel(tr("tc_empty"))
            empty.setWordWrap(True)
            empty.setStyleSheet("color: #8b94a0; font-size: 11px; padding: 12px;")
            self._spells_lay.addWidget(empty)
        else:
            hdr = QLabel(
                f'<span style="color:#8f98a6; font-size:9px;">'
                f'<b>{html.escape(tr("tc_col_spell"))}</b> &nbsp;·&nbsp; '
                f'{html.escape(tr("tc_col_dpu"))} &nbsp;·&nbsp; '
                f'{html.escape(tr("tc_col_dph"))} &nbsp;·&nbsp; '
                f'{html.escape(tr("tc_col_max"))} &nbsp;·&nbsp; '
                f'{html.escape(tr("tc_col_crit"))} &nbsp;·&nbsp; % DPS</span>'
            )
            hdr.setTextFormat(Qt.RichText)
            self._spells_lay.addWidget(hdr)

            for row in s["spells"][:14]:
                el_col = self._elem_colors.get(row["element"], "#d8cfb8")
                card = QFrame()
                card.setStyleSheet(
                    f"QFrame {{ background: rgba(29, 34, 43, 210); "
                    f"border: 1px solid #38404d; border-left: 3px solid {el_col}; border-radius: 4px; }}"
                )
                rl = QHBoxLayout(card)
                rl.setContentsMargins(6, 4, 7, 4)
                rl.setSpacing(6)

                ico = QLabel()
                ico.setFixedSize(18, 18)
                ico.setStyleSheet("background: transparent; border: none;")
                spm = load_spell_qpixmap(row["name"], 18)
                if spm is not None and not spm.isNull():
                    ico.setPixmap(spm)
                rl.addWidget(ico)

                nm = QLabel(
                    f'<b style="color:#f6f0e2;">{html.escape(spell_display_name(row["name"]))}</b> '
                    f'<span style="color:#8e97a4;">({row["uses"]}x)</span>'
                )
                nm.setTextFormat(Qt.RichText)
                nm.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                rl.addWidget(nm, 1)

                stats_lbl = QLabel(
                    f'<b style="color:#6fc2e8;">{self._fmt_int(row["dmg_per_use"])}</b>/u &nbsp;·&nbsp; '
                    f'<span style="color:#d6d0c2;">{self._fmt_int(row["dmg_per_hit"])}/g</span> &nbsp;·&nbsp; '
                    f'<span style="color:#f0c869;">{self._fmt_int(row["max_hit"])}</span> &nbsp;·&nbsp; '
                    f'<span style="color:#ffd85c;">{row["crit_rate"]:.0f}%</span> &nbsp;·&nbsp; '
                    f'<b style="color:{el_col};">{row["share_pct"]:.1f}%</b>'
                )
                stats_lbl.setTextFormat(Qt.RichText)
                stats_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                rl.addWidget(stats_lbl)
                self._spells_lay.addWidget(card)
        self._spells_lay.addStretch(1)

        # Top 5 Peak Turns (Rotations)
        self._clear_layout(self._rot_lay)
        if not s["top_turns"]:
            lbl = QLabel(tr("tc_empty"))
            lbl.setStyleSheet("color: #8b94a0; font-size: 10px; padding: 8px;")
            self._rot_lay.addWidget(lbl)
        else:
            for rank, pt in enumerate(s["top_turns"], start=1):
                el_col = self._elem_colors.get(pt["element"], "#f0c869")
                box = QFrame()
                box.setStyleSheet(
                    f"QFrame {{ background: rgba(28, 33, 41, 210); "
                    f"border: 1px solid #39404c; border-left: 2px solid {el_col}; border-radius: 4px; }}"
                )
                bl = QVBoxLayout(box)
                bl.setContentsMargins(7, 4, 7, 4)
                bl.setSpacing(1)
                pt_en = tr("scope_fight") if pt["enemy"] == "Combate" else monster_display_name(pt["enemy"])
                head = QLabel(
                    f'<b style="color:{el_col};">#{rank} · {self._fmt_int(pt["damage"])}</b> '
                    f'<span style="color:#9ea6b2;">({html.escape(tr("tc_fight_abbr"))} #{pt["fight_num"]} · T{pt["turn_num"]} · {html.escape(pt_en)})</span>'
                )
                head.setTextFormat(Qt.RichText)
                head.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                rot_parts = []
                for part in pt["rotation"].split(" · "):
                    if "x " in part and part.split("x ", 1)[0].isdigit():
                        cnt_p, sp_p = part.split("x ", 1)
                        rot_parts.append(f"{cnt_p}x {spell_display_name(sp_p)}")
                    else:
                        rot_parts.append(spell_display_name(part) if part != "—" else part)
                rot_disp = " · ".join(rot_parts)
                rot = QLabel(
                    f'<span style="color:#e9e3d3;">{html.escape(rot_disp)}</span>'
                    + (f' <span style="color:#ffd85c;">({pt["crits"]} {html.escape(tr("tc_crits_short"))})</span>' if pt["crits"] else "")
                )
                rot.setTextFormat(Qt.RichText)
                rot.setWordWrap(True)
                rot.setStyleSheet("font-size: 9px; background: transparent; border: none;")
                bl.addWidget(head)
                bl.addWidget(rot)
                self._rot_lay.addWidget(box)
        self._rot_lay.addStretch(1)

        # Element x Enemy matchups
        self._clear_layout(self._mat_lay)
        if not s["enemy_elements"]:
            lbl = QLabel(tr("tc_empty"))
            lbl.setStyleSheet("color: #8b94a0; font-size: 10px; padding: 8px;")
            self._mat_lay.addWidget(lbl)
        else:
            for m in s["enemy_elements"]:
                parts = []
                for el, _ed, pct in m["breakdown"]:
                    ec = self._elem_colors.get(el, "#e8d189")
                    parts.append(f'<b style="color:{ec};">{html.escape(tr_element(el))}</b> {pct:.0f}%')
                row_l = QLabel(
                    f'<b style="color:#f4eee0;">{html.escape(monster_display_name(m["enemy"]))}</b> '
                    f'<span style="color:#8f98a6;">({m["fights"]}x)</span> &nbsp;→&nbsp; '
                    + " · ".join(parts)
                )
                row_l.setTextFormat(Qt.RichText)
                row_l.setWordWrap(True)
                row_l.setStyleSheet(
                    "background: rgba(27, 32, 40, 200); border: 1px solid #373f4b; "
                    "border-radius: 4px; padding: 4px 7px; font-size: 10px;"
                )
                self._mat_lay.addWidget(row_l)
        self._mat_lay.addStretch(1)

        # Calibration hint inside Calculator page
        if s["spells"]:
            top_sp = s["spells"][0]
            self.calc_calib_lbl.setText(
                tr(
                    "tc_calc_calib",
                    spell=html.escape(spell_display_name(top_sp["name"])),
                    avg=self._fmt_int(top_sp["dmg_per_hit"]),
                    mx=self._fmt_int(top_sp["max_hit"]),
                    crit=f"{top_sp['crit_rate']:.0f}",
                )
            )
        else:
            self.calc_calib_lbl.setText("")

    def _refresh_ab(self, state: WakfuState) -> None:
        sa = summarize_fights(select_bucket_fights(state, self._ab_a))
        sb = summarize_fights(select_bucket_fights(state, self._ab_b))
        self._clear_layout(self._ab_lay)

        if sa["fights"] == 0 and sb["fights"] == 0:
            lbl = QLabel(tr("tc_ab_empty"))
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color: #8b94a0; font-size: 11px; padding: 12px;")
            self._ab_lay.addWidget(lbl)
            self._ab_lay.addStretch(1)
            return

        grid_w = QWidget()
        grid = QGridLayout(grid_w)
        grid.setContentsMargins(2, 2, 2, 6)
        grid.setSpacing(5)

        for col, txt, color in (
            (0, tr("tc_ab_metric"), "#9ea5b0"),
            (1, self.ab_combo_a.currentText() or "Build A", "#6fc2e8"),
            (2, self.ab_combo_b.currentText() or "Build B", "#f0c869"),
            (3, "Δ B vs A", "#e8d189"),
        ):
            h = QLabel(txt)
            h.setStyleSheet(f"color: {color}; font-size: 10px; font-weight: bold;")
            grid.addWidget(h, 0, col)

        rows: list[tuple[str, str, str, float, float, bool]] = [
            (tr("tc_ab_fights"), f"{sa['fights']} ({sa['wins']}V/{sa['defeats']}D)", f"{sb['fights']} ({sb['wins']}V/{sb['defeats']}D)", sa["win_rate"], sb["win_rate"], True),
            (tr("tc_kpi_dps"), f"{self._fmt_int(sa['avg_dps'])}/s", f"{self._fmt_int(sb['avg_dps'])}/s", sa["avg_dps"], sb["avg_dps"], True),
            (tr("tc_kpi_dpt"), self._fmt_int(sa["dmg_per_turn"]), self._fmt_int(sb["dmg_per_turn"]), sa["dmg_per_turn"], sb["dmg_per_turn"], True),
            (tr("tc_ab_dmg_fight"), self._fmt_compact(sa["dmg_per_fight"]), self._fmt_compact(sb["dmg_per_fight"]), sa["dmg_per_fight"], sb["dmg_per_fight"], True),
            (tr("tc_kpi_crit"), f"{sa['crit_rate']:.1f}%", f"{sb['crit_rate']:.1f}%", sa["crit_rate"], sb["crit_rate"], True),
            (tr("tc_ab_best_hit"), self._fmt_int(sa["best_hit"][0]), self._fmt_int(sb["best_hit"][0]), float(sa["best_hit"][0]), float(sb["best_hit"][0]), True),
            (tr("tc_ab_heal_armor"), f"+{self._fmt_compact(sa['heal_per_fight'])} / {self._fmt_compact(sa['armor_per_fight'])}", f"+{self._fmt_compact(sb['heal_per_fight'])} / {self._fmt_compact(sb['armor_per_fight'])}", sa["heal_per_fight"] + sa["armor_per_fight"], sb["heal_per_fight"] + sb["armor_per_fight"], True),
            (tr("tc_ab_dur"), self._fmt_stopwatch(sa["avg_duration"]), self._fmt_stopwatch(sb["avg_duration"]), sa["avg_duration"], sb["avg_duration"], False),
            (tr("tc_ab_turns"), f"{sa['avg_turns']:.1f} t", f"{sb['avg_turns']:.1f} t", sa["avg_turns"], sb["avg_turns"], False),
        ]

        for r_i, (name, va_s, vb_s, va, vb, higher_better) in enumerate(rows, start=1):
            delta_s = "—"
            d_col = "#8c94a0"
            if sa["fights"] > 0 and sb["fights"] > 0 and va > 0:
                pct = ((vb - va) * 100.0) / va
                if abs(pct) >= 0.5:
                    good = (pct > 0) if higher_better else (pct < 0)
                    d_col = "#8ce88a" if good else "#ef7b7b"
                    delta_s = f"{'+' if pct > 0 else ''}{pct:.1f}%"
                else:
                    delta_s = "0.0%"

            for c_i, txt, col in (
                (0, name, "#cfd5de"),
                (1, va_s if sa["fights"] else "—", "#e8f4fb"),
                (2, vb_s if sb["fights"] else "—", "#fbf3df"),
                (3, delta_s, d_col),
            ):
                cell = QLabel(txt)
                cell.setStyleSheet(
                    f"color: {col}; font-size: 10px; {'font-weight: bold;' if c_i in (0, 3) else ''} "
                    "background: rgba(27, 32, 40, 195); border: 1px solid #343b47; border-radius: 3px; padding: 4px 7px;"
                )
                grid.addWidget(cell, r_i, c_i)

        self._ab_lay.addWidget(grid_w)

        # Top 3 Spells side-by-side
        sp_row = QHBoxLayout()
        sp_row.setSpacing(8)
        for label, s_obj, col in (
            (self.ab_combo_a.currentText() or "Build A", sa, "#6fc2e8"),
            (self.ab_combo_b.currentText() or "Build B", sb, "#f0c869"),
        ):
            top3 = " · ".join(
                f"{sp['name']} ({sp['share_pct']:.0f}%)" for sp in s_obj["spells"][:3]
            ) or "—"
            box = QLabel(f'<b style="color:{col};">{html.escape(label)} — Top 3:</b> {html.escape(top3)}')
            box.setTextFormat(Qt.RichText)
            box.setWordWrap(True)
            box.setStyleSheet(
                "background: rgba(24, 29, 37, 210); border: 1px solid #3a424f; "
                "border-radius: 4px; padding: 6px 8px; font-size: 10px; color: #e2dccd;"
            )
            sp_row.addWidget(box, 1)
        self._ab_lay.addLayout(sp_row)
        self._ab_lay.addStretch(1)

    def update_theorycraft(
        self, state: WakfuState, cfg: dict[str, Any], force: bool = False
    ) -> None:
        """Synchronize Empirical, A/B, and Calculator views lazily on state changes."""
        self._last_state = state
        self._last_cfg = cfg
        if not self._calc_loaded:
            self._calc_loaded = True
            self._load_calc_from_cfg(cfg)

        active_tag = str(cfg.get("active_build_tag", "") or "")
        hist = state.fight_history
        last_f = hist[-1] if hist else None
        sig = (
            len(hist),
            last_f.number if last_f is not None else 0,
            last_f.damage_dealt if last_f is not None else 0,
            state.player_name,
            state.player_breed,
            state.player_sex,
            state.character_switch_seq,
            get_language(),
            active_tag,
            self._emp_scope,
            self._ab_a,
            self._ab_b,
            tuple(state.available_build_tags()),
        )
        if not force and sig == self._last_sig:
            return
        self._last_sig = sig

        self._sync_bucket_combos(state, active_tag)
        self._refresh_empirical(state)
        self._refresh_ab(state)
        self._recompute_calc(save=False)
        self.builder_view.sync_context(state.player_breed, state.player_sex, cfg)
