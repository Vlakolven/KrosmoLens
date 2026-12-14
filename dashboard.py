"""Dedicated Themed Frameless 16:9 Full-Window Second-Screen Cockpit for KrosmoLens."""

from __future__ import annotations

import html
import time
from typing import TYPE_CHECKING, Any

from PyQt5.QtCore import QEvent, QPoint, QRect, QRectF, Qt, QTimer, QUrl
from PyQt5.QtGui import QColor, QDesktopServices, QIcon, QKeySequence, QMouseEvent, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from art import (
    DOFUS_CATALOG,
    default_gui_jar_path,
    discover_wakfu_contents_dir,
    dofus_accent,
    dofus_label,
    load_breed_background,
    load_breed_icon,
    load_class_info,
    load_dofus_qpixmap,
    load_full_character_art,
    load_game_qpixmap,
    load_lang_flag_qpixmap,
    monster_cache_count,
    pil_to_qpixmap,
)
from audio import save_config
from narrator import VOICE_FX_PRESETS, VOICE_LANG_ORDER, normalize_voice_lang
from class_vfx import preview_choices_for_ui
from theorycraft import TheorycraftView
from i18n import (
    LANG_LABELS,
    LANGS,
    get_language,
    has_key,
    tr,
    tr_chars_count,
    tr_element,
    tr_role,
)
from ui_common import (
    APP_VERSION,
    ELEM_ICON_NAMES,
    _apply_game_icon,
    _bind_i18n,
    _clear_layout,
    _FitWidthScrollArea,
    _get_player_art_prefs,
    _HDR_BTN_QSS,
    _MENU_QSS,
    _mini_pill,
    _save_player_art_pref,
    _SCROLLBAR_QSS,
    _SMASH_BTN_NEUTRAL,
    _WAKFU_BTN_HERO_GOLD,
    _WAKFU_BTN_HERO_TEAL,
    _WakfuAnimatedStack,
    _WakfuAnimatedTabBar,
    _WakfuCopperBar,
    _WakfuHeaderBar,
    _WakfuShellFrame,
    fmt_compact,
    fmt_duration,
    fmt_int,
    fmt_stopwatch,
    get_official_legal_urls,
    localized_enemy_summary,
    open_external_url,
    player_label,
    privacy_name,
    build_character_entries,
    CharacterPickerButton,
)
from krosmolens import (
    AlertsView,
    FightDetailView,
    GlobalSessionView,
    HistoryView,
    LootView,
    SessionTabView,
    SplitsView,
    TimerStripWidget,
    ZoneProfitabilityView,
    _HeroArtStage,
    _make_segmented_pill_css,
    _open_character_image_menu,
)

if TYPE_CHECKING:
    from krosmolens import OverlayWindow

_NEO_CARD_QSS = (
    "QFrame#neoCard { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
    "stop:0 rgba(30, 36, 50, 248), stop:0.55 rgba(17, 21, 31, 250), stop:1 rgba(22, 23, 35, 252)); "
    "border: 1px solid #48566d; border-top: 1.5px solid #e5c97a; border-radius: 7px; }"
)

_RIBBON_QSS = (
    "QFrame#ribbonCard { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(26, 33, 44, 246), stop:1 rgba(18, 22, 29, 250)); "
    "border: 1px solid #3f4b5c; border-left: 3px solid #48b9c7; border-radius: 6px; }"
)

_WIN_CTRL_CLOSE_QSS = (
    "QPushButton { background: rgba(68, 28, 30, 185); color: #f4dede; "
    "border: 1px solid rgba(176, 78, 78, 175); border-radius: 4px; font-size: 11px; font-weight: bold; }"
    "QPushButton:hover { background: #a33838; color: #ffffff; border-color: #f08a8a; }"
)

_SPLITTER_QSS = (
    "QSplitter::handle { background: rgba(88, 82, 68, 85); border-radius: 2px; }"
    "QSplitter::handle:hover { background: rgba(232, 209, 137, 175); }"
)


def _fit_scroll(widget: QWidget) -> _FitWidthScrollArea:
    """Wrap a telemetry widget so horizontal overflow is clamped cleanly."""
    area = _FitWidthScrollArea()
    area.setStyleSheet(_SCROLLBAR_QSS)
    area.setWidget(widget)
    return area


def _make_neo_card(
    title: str,
    icon_name: str,
    right_widget: QWidget | None = None,
) -> tuple[QFrame, QVBoxLayout]:
    """Build a Wakfu Neo-UI brushed-bronze card framed over warm obsidian stone."""
    card = QFrame()
    card.setObjectName("neoCard")
    card.setStyleSheet(_NEO_CARD_QSS)
    root = QVBoxLayout(card)
    root.setContentsMargins(0, 0, 0, 6)
    root.setSpacing(6)

    hdr = _WakfuCopperBar(card, height=30)
    hl = QHBoxLayout(hdr)
    hl.setContentsMargins(15, 2, 10, 2)
    hl.setSpacing(7)

    pm = load_game_qpixmap(icon_name, 14, "#fae492")
    if pm is not None and not pm.isNull():
        il = QLabel()
        il.setPixmap(pm)
        il.setFixedSize(14, 14)
        il.setStyleSheet("background: transparent; border: none;")
        hl.addWidget(il)

    is_key = has_key(title)
    disp = tr(title) if is_key else title
    tl = QLabel(disp.upper())
    tip_k = f"tip_{title}" if is_key and has_key(f"tip_{title}") else None
    if is_key or tip_k:
        _bind_i18n(tl, title if is_key else "", upper=True, tip_key=tip_k)
    tl.setStyleSheet(
        "color: #fff6dc; font-size: 10.5px; font-weight: bold; "
        "letter-spacing: 0.8px; background: transparent; border: none;"
    )
    hl.addWidget(tl)
    if right_widget is not None:
        hl.addWidget(right_widget, 1)
    else:
        hl.addStretch()
    root.addWidget(hdr)

    body = QWidget()
    body.setStyleSheet("background: transparent; border: none;")
    bl = QVBoxLayout(body)
    bl.setContentsMargins(8, 0, 8, 0)
    bl.setSpacing(6)
    root.addWidget(body, 1)
    return card, bl


def _wrap_scroll_page(content: QWidget) -> QScrollArea:
    """Wrap a tab body in a transparent vertical QScrollArea so buttons never crush or clip."""
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sc.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    sc.setStyleSheet(_SCROLLBAR_QSS)
    sc.setWidget(content)
    return sc


class _DeckTabAdapter:
    """Thin adapter keeping upper_deck / lower_deck .select_tab(idx) contracts wired to main_tabs."""

    def __init__(
        self,
        tab_bar: _WakfuAnimatedTabBar,
        stack: _WakfuAnimatedStack,
        index_map: dict[int, int] | None = None,
    ) -> None:
        self._tab_bar = tab_bar
        self.stack = stack
        self._index_map = index_map

    def select_tab(self, index: int) -> None:
        target = self._index_map.get(index, index) if self._index_map else index
        self._tab_bar.set_current(target, animate=True, emit=True)


class RankingHistoryView(QWidget):
    """Window view showing live/last combat ranking, historical #1 winners leaderboard, and Top-3 fight podiums."""

    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._only_groups: bool = False
        self._render_sig: Any = None
        self._last_state: Any = None
        self._hide_name: bool = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)

        # Filter + summary bar
        bar = QHBoxLayout()
        bar.setContentsMargins(2, 0, 2, 0)
        bar.setSpacing(6)
        self.btn_all = _bind_i18n(QPushButton(tr("rank_filter_all")), "rank_filter_all")
        self.btn_groups = _bind_i18n(QPushButton(tr("rank_filter_groups")), "rank_filter_groups")
        for b, flag in ((self.btn_all, False), (self.btn_groups, True)):
            b.setFixedHeight(24)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c=False, og=flag: self._set_only_groups(og))
            bar.addWidget(b)
        bar.addStretch(1)
        self.summary_lbl = QLabel("")
        self.summary_lbl.setStyleSheet(
            "color: #d8cfa8; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        bar.addWidget(self.summary_lbl)
        outer.addLayout(bar)

        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(5)
        split.setStyleSheet(_SPLITTER_QSS)

        # Left column: Current/Last Fight Podium + Historical Winners Leaderboard
        left_wrap = QWidget()
        left_wrap.setStyleSheet("background: transparent;")
        ll = QVBoxLayout(left_wrap)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(6)

        live_card, live_b = _make_neo_card("rank_live_title", "trophy")
        self._live_lay = QVBoxLayout()
        self._live_lay.setContentsMargins(0, 0, 0, 0)
        self._live_lay.setSpacing(6)
        live_b.addLayout(self._live_lay)
        ll.addWidget(live_card)

        win_card, win_b = _make_neo_card("rank_winners_title", "sword")
        win_scroll = _FitWidthScrollArea()
        win_scroll.setWidgetResizable(True)
        win_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        win_scroll.setStyleSheet(_SCROLLBAR_QSS)
        win_inner = QWidget()
        win_inner.setStyleSheet("background: transparent;")
        self._winners_lay = QVBoxLayout(win_inner)
        self._winners_lay.setContentsMargins(0, 2, 3, 2)
        self._winners_lay.setSpacing(6)
        self._winners_lay.addStretch(1)
        win_scroll.setWidget(win_inner)
        win_b.addWidget(win_scroll, 1)
        ll.addWidget(win_card, 1)

        # Right column: Per-fight Top-3 Podium History
        hist_card, hist_b = _make_neo_card("rank_podium_hist_title", "history")
        hist_scroll = _FitWidthScrollArea()
        hist_scroll.setWidgetResizable(True)
        hist_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        hist_scroll.setStyleSheet(_SCROLLBAR_QSS)
        hist_inner = QWidget()
        hist_inner.setStyleSheet("background: transparent;")
        self._fights_lay = QVBoxLayout(hist_inner)
        self._fights_lay.setContentsMargins(0, 2, 3, 2)
        self._fights_lay.setSpacing(8)
        self._fights_lay.addStretch(1)
        hist_scroll.setWidget(hist_inner)
        hist_b.addWidget(hist_scroll, 1)

        split.addWidget(left_wrap)
        split.addWidget(hist_card)
        split.setSizes([450, 560])
        outer.addWidget(split, 1)
        self._sync_filter_styles()

    def _sync_filter_styles(self) -> None:
        self.btn_all.setStyleSheet(_make_segmented_pill_css(not self._only_groups))
        self.btn_groups.setStyleSheet(_make_segmented_pill_css(self._only_groups))

    def _set_only_groups(self, flag: bool) -> None:
        if bool(flag) == self._only_groups:
            return
        self._only_groups = bool(flag)
        self._sync_filter_styles()
        self._render_sig = None
        if self._last_state is not None:
            self.update_ranking(self._last_state, force=True)

    @staticmethod
    def _make_podium_row(
        rank_idx: int, name: str, damage: int, share_pct: float, max_dmg: int, is_local: bool, extra: str = ""
    ) -> QFrame:
        medal_cols = ("#ffd85c", "#d5dee8", "#df9d65")
        rcol = medal_cols[rank_idx] if rank_idx < 3 else "#8f9aa6"
        row_f = QFrame()
        row_f.setStyleSheet(
            f"QFrame {{ background: rgba({38 if rank_idx == 0 else 23}, {35 if rank_idx == 0 else 27}, "
            f"{26 if rank_idx == 0 else 36}, 224); border: 1px solid {'#9c834c' if rank_idx == 0 else '#38414e'}; "
            f"border-left: 3px solid {rcol}; border-radius: 5px; }}"
        )
        vl = QVBoxLayout(row_f)
        vl.setContentsMargins(10, 6, 10, 6)
        vl.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(8)
        badge_txt = f"👑 #1" if rank_idx == 0 else f"#{rank_idx + 1}"
        nm_col = "#84f2dc" if is_local else "#f4ede0"
        lbl = QLabel(f'<b style="color:{rcol};">{badge_txt}</b> <b style="color:{nm_col};">{html.escape(name[:24])}</b>')
        lbl.setTextFormat(Qt.RichText)
        lbl.setStyleSheet("font-size: 11px; background: transparent; border: none;")
        top.addWidget(lbl, 1)

        if extra:
            ex_l = QLabel(extra)
            ex_l.setStyleSheet("color: #9cb0be; font-size: 9.5px; background: transparent; border: none;")
            top.addWidget(ex_l)

        val_l = QLabel(f"{fmt_int(damage)} ({int(round(share_pct))}%)")
        val_l.setStyleSheet(
            f"color: {'#fff4cc' if rank_idx == 0 else '#e2e8f0'}; font-size: 11.5px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        top.addWidget(val_l)
        vl.addLayout(top)

        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setFixedHeight(6)
        bar.setRange(0, max(1, int(max_dmg)))
        bar.setValue(max(0, int(damage)))
        chunk_css = (
            "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #2ea69a, stop:0.65 #7ce685, stop:1 #f5dc7e)"
            if rank_idx == 0
            else ("#56b8d8" if rank_idx == 1 else ("#cf9662" if rank_idx == 2 else "#5c6876"))
        )
        bar.setStyleSheet(
            "QProgressBar { background: rgba(12, 15, 20, 225); border: none; border-radius: 3px; }"
            f"QProgressBar::chunk {{ background: {chunk_css}; border-radius: 3px; }}"
        )
        vl.addWidget(bar)
        return row_f

    def update_ranking(self, state: Any, force: bool = False, hide_name: bool = False) -> None:
        self._last_state = state
        self._hide_name = bool(hide_name)
        hist = state.fight_history
        live_f = state.active_or_last_fight
        live_sig = (
            live_f.number if live_f else 0,
            live_f.damage_dealt if live_f else 0,
            len(live_f.party_members) if live_f else 0,
            sum(m.damage_dealt for m in live_f.party_members.values()) if live_f else 0,
            bool(state.in_fight),
        )
        sig = (
            get_language(),
            len(hist),
            hist[-1].number if hist else 0,
            live_sig,
            self._only_groups,
            self._hide_name,
            state.character_switch_seq,
        )
        if not force and sig == self._render_sig:
            return
        self._render_sig = sig

        # 1. Live / Last Fight Podium (shows full group up to 6 members!)
        _clear_layout(self._live_lay)
        if live_f is not None:
            podium = live_f.ally_podium(local_name=str(state.player_name or ""))
            if podium:
                max_d = max((e["damage"] for e in podium), default=1) or 1
                sub_t = tr("rank_live_now") if state.in_fight else tr("rank_last_fight", n=live_f.number)
                hdr_l = QLabel(
                    f'<b style="color:#f4df96;">{html.escape(sub_t)}</b> · '
                    f'<span style="color:#b8c2cc;">{html.escape(localized_enemy_summary(live_f))}</span> '
                    f'<span style="color:#78c8d8;">({len(podium)} PJ)</span>'
                )
                hdr_l.setTextFormat(Qt.RichText)
                hdr_l.setWordWrap(True)
                hdr_l.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                self._live_lay.addWidget(hdr_l)
                for r_i, e in enumerate(podium[:6]):
                    ex_parts: list[str] = []
                    if e["healing"] > 0:
                        ex_parts.append(f"+{fmt_compact(e['healing'])} ♥")
                    if e["armor"] > 0:
                        ex_parts.append(f"+{fmt_compact(e['armor'])} 🛡")
                    self._live_lay.addWidget(
                        self._make_podium_row(
                            r_i,
                            tr("adventurer") if (self._hide_name and e["is_local"]) else e["name"],
                            e["damage"], e["share_pct"], max_d, e["is_local"], " · ".join(ex_parts)
                        )
                    )
            else:
                empty_l = QLabel(tr("rank_empty"))
                empty_l.setStyleSheet("color: #8b929d; font-size: 10px; padding: 8px; background: transparent;")
                self._live_lay.addWidget(empty_l)
        else:
            empty_l = QLabel(tr("rank_empty"))
            empty_l.setStyleSheet("color: #8b929d; font-size: 10px; padding: 8px; background: transparent;")
            self._live_lay.addWidget(empty_l)

        # 2. Historical Winners Leaderboard + Top-3 Per-Fight Podiums
        summary = state.ranking_history_summary(only_groups=self._only_groups)
        winners = summary["winners"]
        fight_rows = summary["fights"]

        if winners:
            top_w = winners[0]
            top_w_name = (
                tr("adventurer") if (self._hide_name and top_w.get("is_local")) else top_w["name"]
            )
            self.summary_lbl.setText(
                tr(
                    "rank_summary_leader",
                    fights=summary["total_fights"],
                    name=top_w_name,
                    wins=top_w["wins"],
                )
            )
        else:
            self.summary_lbl.setText(tr("rank_summary_empty"))

        _clear_layout(self._winners_lay)
        if not winners:
            ew = QLabel(tr("rank_winners_empty"))
            ew.setWordWrap(True)
            ew.setAlignment(Qt.AlignCenter)
            ew.setStyleSheet("color: #8b929d; font-size: 10px; padding: 14px; background: transparent;")
            self._winners_lay.addWidget(ew)
        else:
            for idx, w in enumerate(winners[:20]):
                rk_col = "#ffd85c" if idx == 0 else ("#d5dee8" if idx == 1 else ("#df9d65" if idx == 2 else "#8f9aa6"))
                card = QFrame()
                card.setStyleSheet(
                    f"QFrame {{ background: rgba({38 if idx == 0 else 22}, {35 if idx == 0 else 26}, "
                    f"{25 if idx == 0 else 34}, 222); border: 1px solid {'#9c834c' if idx == 0 else '#363f4b'}; "
                    f"border-left: 3px solid {rk_col}; border-radius: 5px; }}"
                )
                hl = QHBoxLayout(card)
                hl.setContentsMargins(10, 7, 10, 7)
                hl.setSpacing(10)
                nm_col = "#84f2dc" if w["is_local"] else "#f6efe0"
                w_name = tr("adventurer") if (self._hide_name and w["is_local"]) else w["name"]
                left_l = QLabel(
                    f'<b style="color:{rk_col};">#{idx + 1}</b> '
                    f'<b style="color:{nm_col};">{html.escape(w_name[:22])}</b>'
                )
                left_l.setTextFormat(Qt.RichText)
                left_l.setStyleSheet("font-size: 11px; background: transparent; border: none;")
                hl.addWidget(left_l, 1)

                stats_l = QLabel(
                    f'<b style="color:#f7dc7e;">🏆 {w["wins"]}</b> · '
                    f'<span style="color:#9ad9e8;">Top3: {w["podiums"]}</span> · '
                    f'<span style="color:#cbd4dc;">{fmt_compact(w["total_damage"])}</span>'
                )
                stats_l.setTextFormat(Qt.RichText)
                stats_l.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                hl.addWidget(stats_l)
                self._winners_lay.addWidget(card)
        self._winners_lay.addStretch(1)

        _clear_layout(self._fights_lay)
        if not fight_rows:
            ef = QLabel(tr("rank_podium_empty"))
            ef.setWordWrap(True)
            ef.setAlignment(Qt.AlignCenter)
            ef.setStyleSheet("color: #8b929d; font-size: 10.5px; padding: 18px; background: transparent;")
            self._fights_lay.addWidget(ef)
        else:
            for fr in fight_rows[:60]:
                fobj = fr["fight"]
                card = QFrame()
                card.setStyleSheet(
                    "QFrame { background: rgba(23, 27, 35, 228); border: 1px solid #3a4350; "
                    "border-left: 3px solid #e2c87e; border-radius: 6px; }"
                )
                cl = QVBoxLayout(card)
                cl.setContentsMargins(11, 8, 11, 8)
                cl.setSpacing(6)

                hdr = QHBoxLayout()
                hdr.setSpacing(8)
                clk = fr["clock"] or (fr["recorded_at"][11:16] if len(fr["recorded_at"]) >= 16 else "")
                title = QLabel(
                    f'<b style="color:#f4e2a4;">#{fr["number"]}</b> '
                    f'<span style="color:#f2ece0;">{html.escape(localized_enemy_summary(fobj))}</span>'
                    + (f' <span style="color:#8b95a2;">· {html.escape(clk)}</span>' if clk else "")
                )
                title.setTextFormat(Qt.RichText)
                title.setWordWrap(True)
                title.setStyleSheet("font-size: 11px; background: transparent; border: none;")
                hdr.addWidget(title, 1)

                grp_b = QLabel(f"👥 {fr['group_size']}")
                grp_b.setStyleSheet(
                    "color: #9be0f2; background: rgba(40, 62, 76, 185); border: 1px solid #56859b; "
                    "border-radius: 4px; font-size: 9.5px; font-weight: bold; padding: 2px 6px;"
                )
                hdr.addWidget(grp_b)
                cl.addLayout(hdr)

                top3 = fr["top3"]
                max_d = max((e["damage"] for e in top3), default=1) or 1
                for r_i, e in enumerate(top3):
                    cl.addWidget(
                        self._make_podium_row(
                            r_i,
                            tr("adventurer") if (self._hide_name and e["is_local"]) else e["name"],
                            e["damage"], e["share_pct"], max_d, e["is_local"],
                        )
                    )

                rest = fr["all_ranked"][3:]
                if rest:
                    rest_txt = " · ".join(
                        f"#{i + 4} "
                        f"{(tr('adventurer') if (self._hide_name and e.get('is_local')) else e['name'])[:14]} "
                        f"({fmt_compact(e['damage'])})"
                        for i, e in enumerate(rest)
                    )
                    rl = QLabel(rest_txt)
                    rl.setWordWrap(True)
                    rl.setStyleSheet(
                        "color: #8e9aa8; font-size: 9px; background: transparent; border: none; padding-top: 1px;"
                    )
                    cl.addWidget(rl)
                self._fights_lay.addWidget(card)
        self._fights_lay.addStretch(1)


class DashboardWindow(QMainWindow):
    """Themed Frameless 16:9 Full-Window Second-Screen Cockpit (Zero Always-On-Top, Zero Click-Through)."""

    _RESIZE_MARGIN = 6

    def __init__(self, main: OverlayWindow) -> None:
        super().__init__(
            None,
            Qt.Window
            | Qt.FramelessWindowHint
            | Qt.WindowMinimizeButtonHint
            | Qt.WindowMaximizeButtonHint,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.main = main
        self._last_dofus_sig: str | None = None
        self._art_sig: tuple[Any, ...] = ()
        self._info_breed: int = -1
        self._info_lang: str = ""
        self._crest_breed: int = -1
        self._last_player_key: str = ""
        self._last_sex: int = 0
        self._drag_offset: QPoint | None = None
        self._resize_edges: int = 0
        self._resize_origin_pos: QPoint | None = None
        self._resize_origin_geom: QRect | None = None
        self._top_menu_lang: str = ""
        self._last_alerts_unread: int = -1

        self.setWindowTitle(tr("dashboard_title"))
        self.setMinimumSize(940, 560)

        self.shell_frame = _WakfuShellFrame(self, opacity=0.98)
        self.shell_frame.setMouseTracking(True)
        self.setCentralWidget(self.shell_frame)
        _skin_key = str(getattr(getattr(self, "main", None), "cfg", {}).get("app_skin", "default"))
        self.shell_frame.set_skin(_skin_key, getattr(getattr(self, "main", None), "base_dir", None))

        self._shell_layout = QVBoxLayout(self.shell_frame)
        self._shell_layout.setContentsMargins(8, 6, 8, 6)
        self._shell_layout.setSpacing(6)

        self.title_bar = self._build_themed_title_bar()
        self.title_bar.setMouseTracking(True)
        self._shell_layout.addWidget(self.title_bar)

        # Unified single-row Smash Status Strip (Telemetry left + Live Narrator right -> frees +36px stage height!)
        status_strip = QHBoxLayout()
        status_strip.setContentsMargins(0, 0, 0, 0)
        status_strip.setSpacing(6)
        self.telemetry_ribbon = self._build_telemetry_ribbon()
        self.telemetry_ribbon.setFixedHeight(32)
        self.narrator_bar = self._build_narrator_bar()
        self.narrator_bar.setFixedHeight(32)
        status_strip.addWidget(self.telemetry_ribbon, 11)
        status_strip.addWidget(self.narrator_bar, 10)
        self._shell_layout.addLayout(status_strip)

        self.main_splitter = self._build_widescreen_cockpit()
        self._shell_layout.addWidget(self.main_splitter, 1)

        # Keep narrator config controls unified in Tab 6 (Modos / Centro) while preserving attribute refs.
        self.narrator_screen_combo = self.modes_narrator_screen_combo
        self.narrator_pos_btn = self.modes_narrator_pos_btn
        self.narrator_test_btn = self.modes_narrator_test_btn

        self._shell_layout.addWidget(self._build_footer_bar())

        self.shell_frame.installEventFilter(self)
        self.title_bar.installEventFilter(self)

        self._restore_window_geom()
        self.refresh(True, time.monotonic())

    def _apply_win_chrome_icons(self) -> None:
        """Apply official Wakfu appSkin window buttons when available, else clean glyphs."""
        specs = (
            (self.min_btn, "win_min", "—"),
            (self.max_btn, "win_restore" if self.isMaximized() else "win_max", "❐" if self.isMaximized() else "□"),
            (self.close_win_btn, "win_close", "✕"),
        )
        for btn, ico_name, fallback in specs:
            pm = load_game_qpixmap(ico_name, 14)
            if pm is not None and not pm.isNull():
                btn.setIcon(QIcon(pm))
                btn.setIconSize(pm.size())
                btn.setText("")
            else:
                btn.setIcon(QIcon())
                btn.setText(fallback)

    def _build_themed_title_bar(self) -> _WakfuHeaderBar:
        bar = _WakfuHeaderBar(self.shell_frame)
        bar.setFixedHeight(40)
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(10, 4, 8, 5)
        hl.setSpacing(6)

        self.top_dofus_btn = _bind_i18n(QPushButton(), tip_key="btn_dofus_tip")
        self.top_dofus_btn.setFixedSize(28, 28)
        self.top_dofus_btn.setCursor(Qt.PointingHandCursor)
        self.top_dofus_btn.clicked.connect(self.main._open_dofus_picker)
        hl.addWidget(self.top_dofus_btn)

        self.top_crest_lbl = QLabel()
        self.top_crest_lbl.setFixedSize(20, 20)
        self.top_crest_lbl.setStyleSheet("background: transparent; border: none;")
        hl.addWidget(self.top_crest_lbl)

        id_col = QVBoxLayout()
        id_col.setContentsMargins(0, 0, 0, 0)
        id_col.setSpacing(0)
        self.top_player_lbl = QLabel(tr("waiting_wakfu"))
        self.top_player_lbl.setStyleSheet(
            "color: #fbf4e4; font-size: 13px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        self.top_class_lbl = _bind_i18n(QLabel(tr("mode_cmd_sub")), "mode_cmd_sub")
        self.top_class_lbl.setStyleSheet(
            "color: #d6efe8; font-size: 9px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        id_col.addWidget(self.top_player_lbl)
        id_col.addWidget(self.top_class_lbl)
        hl.addLayout(id_col)

        self.char_selector = CharacterPickerButton(accent="#e8d189")
        self.char_selector.setToolTip(tr("char_combo_tip"))
        self.char_selector.char_selected.connect(self.main.select_character_profile)
        self.char_selector.setVisible(False)
        hl.addWidget(self.char_selector)

        self.top_status_lbl = QLabel(tr("status_exploration_short"))
        self.top_status_lbl.setStyleSheet(
            "background: rgba(20, 25, 31, 215); color: #efe5cc; "
            "border: 1px solid #6e634c; border-radius: 4px; padding: 2px 8px; "
            "font-size: 10px; font-weight: bold;"
        )
        hl.addWidget(self.top_status_lbl)
        hl.addStretch()

        self._top_tool_css = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(34, 42, 54, 232), stop:1 rgba(18, 22, 30, 238)); "
            "color: #f6efe0; border: 1px solid rgba(196, 174, 118, 175); border-left: 3px solid #e8d189; "
            "border-radius: 5px; font-size: 10px; font-weight: bold; padding: 3px 9px; }"
            "QPushButton:hover { background: rgba(96, 84, 54, 238); border-color: #fae492; color: #ffffff; }"
            "QPushButton::menu-indicator { image: none; width: 0px; }"
        )
        self._top_alerts_active_css = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(138, 96, 36, 238), stop:1 rgba(92, 62, 24, 238)); "
            "color: #fff6dc; border: 1px solid #f6d57a; border-left: 3px solid #fff0b2; "
            "border-radius: 5px; font-size: 10px; font-weight: bold; padding: 3px 9px; }"
            "QPushButton:hover { background: rgba(164, 114, 44, 245); border-color: #ffffff; color: #ffffff; }"
        )

        # Compact Language Dropdown (replaces 4 separate flag buttons)
        self.lang_btn = _bind_i18n(QPushButton(), tip_key="btn_lang_tip")
        self.lang_btn.setFixedHeight(24)
        self.lang_btn.setCursor(Qt.PointingHandCursor)
        self.lang_btn.setStyleSheet(self._top_tool_css)
        self._lang_menu = QMenu(self)
        self._lang_menu.setStyleSheet(_MENU_QSS)
        self.lang_btn.setMenu(self._lang_menu)
        hl.addWidget(self.lang_btn)

        # Compact Alerts Bell (icon-only when 0 unread, amber count badge when unread > 0)
        self.top_alerts_btn = QPushButton("")
        self.top_alerts_btn.setFixedHeight(24)
        self.top_alerts_btn.setStyleSheet(self._top_tool_css)
        self.top_alerts_btn.setCursor(Qt.PointingHandCursor)
        _apply_game_icon(self.top_alerts_btn, "bell", "🔔", 12, "#e8d189")
        self._alerts_has_icon = not self.top_alerts_btn.icon().isNull()
        self.top_alerts_btn.clicked.connect(
            lambda: self.main_tabs.set_current(3, animate=True, emit=True)
        )
        hl.addWidget(self.top_alerts_btn)

        # Compact Actions Dropdown (PNG Card, JSON, CSV, Reset Session)
        self.top_actions_btn = _bind_i18n(QPushButton(), tip_key="btn_actions_tip")
        self.top_actions_btn.setFixedHeight(24)
        self.top_actions_btn.setCursor(Qt.PointingHandCursor)
        self.top_actions_btn.setStyleSheet(self._top_tool_css)
        self._actions_menu = QMenu(self)
        self._actions_menu.setStyleSheet(_MENU_QSS)
        self.top_actions_btn.setMenu(self._actions_menu)
        hl.addWidget(self.top_actions_btn)

        sep = QFrame()
        sep.setFixedSize(1, 20)
        sep.setStyleSheet("background: rgba(232, 209, 137, 90); border: none;")
        hl.addWidget(sep)

        self.min_btn = QPushButton("—")
        self.min_btn.setFixedSize(24, 22)
        self.min_btn.setCursor(Qt.PointingHandCursor)
        self.min_btn.setStyleSheet(_HDR_BTN_QSS)
        self.min_btn.clicked.connect(self.showMinimized)

        self.max_btn = QPushButton("□")
        self.max_btn.setFixedSize(24, 22)
        self.max_btn.setCursor(Qt.PointingHandCursor)
        self.max_btn.setStyleSheet(_HDR_BTN_QSS)
        self.max_btn.clicked.connect(self._toggle_maximize)

        self.close_win_btn = _bind_i18n(QPushButton("✕"), tip_key="btn_close")
        self.close_win_btn.setFixedSize(24, 22)
        self.close_win_btn.setCursor(Qt.PointingHandCursor)
        self.close_win_btn.setStyleSheet(_WIN_CTRL_CLOSE_QSS)
        self.close_win_btn.clicked.connect(self.close)
        self._apply_win_chrome_icons()

        hl.addWidget(self.min_btn)
        hl.addWidget(self.max_btn)
        hl.addWidget(self.close_win_btn)
        return bar

    def _build_telemetry_ribbon(self) -> QFrame:
        ribbon = QFrame()
        ribbon.setObjectName("ribbonCard")
        ribbon.setFixedHeight(36)
        ribbon.setStyleSheet(_RIBBON_QSS)
        rl = QHBoxLayout(ribbon)
        rl.setContentsMargins(8, 3, 10, 3)
        rl.setSpacing(10)

        self.timer_strip = TimerStripWidget(
            self.main.stopwatch,
            self.main._toggle_dungeon_timer,
            self.main._reset_dungeon_timer,
            self.main._set_dungeon_auto,
        )
        self.timer_strip.setMinimumWidth(220)
        self.timer_strip.setMaximumWidth(295)
        rl.addWidget(self.timer_strip)

        vsep = QFrame()
        vsep.setFixedSize(1, 22)
        vsep.setStyleSheet("background: rgba(112, 102, 82, 130); border: none;")
        rl.addWidget(vsep)

        self.telemetry_summary_lbl = QLabel("")
        self.telemetry_summary_lbl.setTextFormat(Qt.RichText)
        self.telemetry_summary_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.telemetry_summary_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.telemetry_summary_lbl.setStyleSheet(
            "color: #e4e0d5; font-size: 11px; background: transparent; border: none; padding: 0px 4px;"
        )
        rl.addWidget(self.telemetry_summary_lbl, 1)
        return ribbon

    def _build_narrator_bar(self) -> QFrame:
        """Compact Full-Window narrator live strip + independent multi-monitor alert controls."""
        bar = QFrame()
        bar.setObjectName("dashNarratorBar")
        _bind_i18n(bar, tip_key="tip_narrator_bar")
        bar.setFixedHeight(28)
        self._narrator_accent = "#8a7b5c"
        self._narrator_last_beat: Any = None
        self._apply_narrator_bar_qss(bar, "#8a7b5c", active=False)

        hl = QHBoxLayout(bar)
        hl.setContentsMargins(9, 2, 7, 2)
        hl.setSpacing(6)

        ico = QLabel()
        ico.setFixedSize(13, 13)
        ico.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap("sword", 12, "#e8d189")
        if pm is not None and not pm.isNull():
            ico.setPixmap(pm)
        hl.addWidget(ico)

        self.narrator_text_lbl = QLabel(tr("narrator_idle"))
        self.narrator_text_lbl.setTextFormat(Qt.RichText)
        self.narrator_text_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.narrator_text_lbl.setStyleSheet(
            "color: #969da7; font-size: 10px; background: transparent; border: none;"
        )
        hl.addWidget(self.narrator_text_lbl, 1)

        self.narrator_chip_lbl = QLabel("")
        self.narrator_chip_lbl.setVisible(False)
        self.narrator_chip_lbl.setStyleSheet(
            "color: #e8d189; font-size: 9px; font-weight: bold; "
            "background: rgba(18, 21, 27, 215); border: 1px solid #595244; "
            "border-radius: 3px; padding: 1px 6px;"
        )
        hl.addWidget(self.narrator_chip_lbl)

        self.narrator_popup_btn = _bind_i18n(
            QPushButton(tr("narrator_popup_on")), tip_key="narrator_popup_tip"
        )
        self.narrator_popup_btn.setCheckable(True)
        self.narrator_popup_btn.setFixedHeight(20)
        self.narrator_popup_btn.setCursor(Qt.PointingHandCursor)
        self.narrator_popup_btn.clicked.connect(
            lambda chk: self.main.set_narrator_popup_enabled(chk)
        )
        hl.addWidget(self.narrator_popup_btn)

        ctrl_css = (
            "QPushButton { background: rgba(30, 35, 44, 215); color: #e8e1d0; "
            "border: 1px solid rgba(82, 92, 108, 150); border-radius: 4px; "
            "font-size: 9px; font-weight: bold; padding: 1px 7px; }"
            "QPushButton:hover { background: #463f31; border-color: #e8d189; color: #ffffff; }"
        )
        self.narrator_voice_btn = _bind_i18n(
            QPushButton("🔊"), tip_key="narrator_voice_tip"
        )
        self.narrator_voice_btn.setFixedSize(24, 20)
        self.narrator_voice_btn.setCursor(Qt.PointingHandCursor)
        self.narrator_voice_btn.setStyleSheet(ctrl_css)
        self.narrator_voice_btn.clicked.connect(self.main.toggle_narrator_voice)
        hl.addWidget(self.narrator_voice_btn)

        self.replay_summary_btn = _bind_i18n(
            QPushButton(tr("pills_replay_btn")),
            "pills_replay_btn",
            tip_key="pills_replay_tip",
        )
        self.replay_summary_btn.setFixedHeight(20)
        self.replay_summary_btn.setCursor(Qt.PointingHandCursor)
        self.replay_summary_btn.setStyleSheet(ctrl_css)
        self.replay_summary_btn.clicked.connect(self.main.replay_last_pills_summary)
        hl.addWidget(self.replay_summary_btn)
        return bar

    def _apply_narrator_bar_qss(self, bar: QFrame, accent: str, active: bool) -> None:
        bg0 = "rgba(32, 36, 44, 245)" if active else "rgba(26, 30, 36, 240)"
        bg1 = "rgba(22, 25, 31, 248)" if active else "rgba(20, 23, 29, 245)"
        bar.setStyleSheet(
            f"QFrame#dashNarratorBar {{ "
            f"background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {bg0}, stop:1 {bg1}); "
            f"border: 1px solid #383e48; border-left: 3px solid {accent}; border-radius: 5px; }}"
        )

    def _toggle_narrator_pos(self) -> None:
        order = ("top", "top_left", "top_right", "bottom")
        cur = str(self.main.cfg.get("narrator_popup_position", "top"))
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "top"
        self.main.set_narrator_popup_position(nxt)

    def show_narrator_beat(self, beat: Any) -> None:
        """Display the latest combat narration beat directly inside the Full-Window cockpit."""
        self._narrator_last_beat = beat
        self._narrator_accent = beat.accent
        self._apply_narrator_bar_qss(self.narrator_bar, beat.accent, active=True)
        self.narrator_text_lbl.setText(beat.subtitle_html or html.escape(beat.subtitle))
        self.narrator_text_lbl.setToolTip(beat.subtitle)
        self.narrator_text_lbl.setStyleSheet(
            "color: #f4efe3; font-size: 10px; background: transparent; border: none;"
        )
        self.narrator_chip_lbl.setVisible(False)

    def _sync_narrator_bar(self, now_wall: float) -> None:
        popup_on = bool(self.main.cfg.get("narrator_popup_enabled", True))
        voice_on = bool(self.main.cfg.get("narrator_voice_enabled", True))

        if self.narrator_popup_btn.isChecked() != popup_on:
            self.narrator_popup_btn.setChecked(popup_on)
        self.narrator_popup_btn.setText(
            tr("narrator_popup_on") if popup_on else tr("narrator_popup_off")
        )
        self.narrator_popup_btn.setStyleSheet(
            "QPushButton { background: rgba(44, 96, 86, 220); color: #effbf6; "
            "border: 1px solid #6ec7b4; border-radius: 4px; font-size: 9px; font-weight: bold; padding: 2px 7px; }"
            "QPushButton:hover { border-color: #f4e2a4; }"
            if popup_on
            else "QPushButton { background: #1e2229; color: #8c939e; "
            "border: 1px solid #383e48; border-radius: 4px; font-size: 9px; font-weight: bold; padding: 2px 7px; }"
            "QPushButton:hover { border-color: #8f846b; color: #e8e1d0; }"
        )
        self.narrator_voice_btn.setText("🔊" if voice_on else "🔇")

        beat = self.main.narrator.last_beat
        if beat is not None and beat is not self._narrator_last_beat:
            self.show_narrator_beat(beat)
        elif self._narrator_last_beat is None:
            self.narrator_text_lbl.setText(tr("narrator_idle"))
        elif (now_wall - self._narrator_last_beat.wall) >= 6.5:
            self._apply_narrator_bar_qss(self.narrator_bar, "#4b515c", active=False)
            self.narrator_text_lbl.setStyleSheet(
                "color: #88909c; font-size: 10px; font-weight: normal; background: transparent; border: none;"
            )

    def _build_widescreen_cockpit(self) -> QSplitter:
        """16:9 Horizontal Cockpit: Persistent Hero & Live States Rail (left) + 7-Tab Widescreen Deck (right)."""
        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(5)
        split.setStyleSheet(_SPLITTER_QSS)

        # --- LEFT RAIL: Sleek Wakfu Hero Portrait + Compact XP + Unified [States | Party] Panel ---
        hero_rail = QFrame()
        hero_rail.setObjectName("neoCard")
        hero_rail.setStyleSheet(_NEO_CARD_QSS)
        hero_rail.setMinimumWidth(220)
        hero_rail.setMaximumWidth(292)
        hr_lay = QVBoxLayout(hero_rail)
        hr_lay.setContentsMargins(8, 8, 8, 8)
        hr_lay.setSpacing(7)

        self.hero_stage = _HeroArtStage(hero_rail, compact=True)
        self.hero_stage.setMinimumHeight(140)
        self.hero_stage.setMaximumHeight(176)
        stage_ov = QHBoxLayout(self.hero_stage)
        stage_ov.setContentsMargins(8, 8, 8, 8)
        stage_ov.setAlignment(Qt.AlignTop)

        self.hero_crest_lbl = QLabel()
        self.hero_crest_lbl.setFixedSize(28, 28)
        self.hero_crest_lbl.setAlignment(Qt.AlignCenter)
        self.hero_crest_lbl.setStyleSheet(
            "background: rgba(20, 23, 29, 230); border: 1px solid #d4bc74; border-radius: 6px;"
        )
        stage_ov.addWidget(self.hero_crest_lbl)
        stage_ov.addStretch()

        mini_btn = (
            "QPushButton { background: rgba(20, 23, 29, 224); color: #efe8d8; "
            "border: 1px solid rgba(226, 200, 126, 155); border-radius: 4px; "
            "font-size: 10px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { background: rgba(96, 86, 64, 235); border-color: #f4e2a4; }"
        )
        self.sex_btn = _bind_i18n(QPushButton("♂"), tip_key="sex_tip")
        self.sex_btn.setFixedSize(22, 20)
        self.sex_btn.setCursor(Qt.PointingHandCursor)
        self.sex_btn.setStyleSheet(mini_btn)
        self.sex_btn.clicked.connect(self._toggle_sex)

        self.img_btn = _bind_i18n(QPushButton("Img"), tip_key="custom_img_tip")
        self.img_btn.setFixedSize(24, 20)
        self.img_btn.setCursor(Qt.PointingHandCursor)
        self.img_btn.setStyleSheet(mini_btn)
        _apply_game_icon(self.img_btn, "edit", "Img", 11, "#e8d189")
        self.img_btn.clicked.connect(self._open_image_menu)
        stage_ov.addWidget(self.sex_btn)
        stage_ov.addWidget(self.img_btn)
        hr_lay.addWidget(self.hero_stage, 0)

        self.roles_widget = QWidget()
        self.roles_widget.setFixedHeight(20)
        self.roles_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.roles_widget.setStyleSheet("background: transparent;")
        self._roles_layout = QHBoxLayout(self.roles_widget)
        self._roles_layout.setContentsMargins(2, 0, 2, 0)
        self._roles_layout.setSpacing(4)
        hr_lay.addWidget(self.roles_widget)

        self.hero_xp_card = QFrame()
        self.hero_xp_card.setObjectName("heroXpCard")
        _bind_i18n(self.hero_xp_card, tip_key="tip_hero_xp")
        self.hero_xp_card.setStyleSheet(
            "QFrame#heroXpCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(22, 34, 44, 236), stop:0.6 rgba(15, 20, 30, 242), stop:1 rgba(19, 21, 32, 246)); "
            "border: 1px solid rgba(94, 212, 178, 125); border-left: 3.5px solid #5ee896; border-radius: 7px; }"
        )
        xp_lay = QVBoxLayout(self.hero_xp_card)
        xp_lay.setContentsMargins(9, 7, 9, 7)
        xp_lay.setSpacing(4)

        xp_hdr = QHBoxLayout()
        xp_hdr.setContentsMargins(0, 0, 0, 0)
        xp_hdr.setSpacing(5)
        xp_ico = QLabel()
        xp_ico.setFixedSize(13, 13)
        xp_ico.setStyleSheet("background: transparent; border: none;")
        xpm = load_game_qpixmap("xp", 12, "#7ce6b8")
        if xpm is not None and not xpm.isNull():
            xp_ico.setPixmap(xpm)
        xp_hdr.addWidget(xp_ico)
        self.hero_xp_title_lbl = _bind_i18n(
            QLabel(tr("xp_lvl_card_title")), "xp_lvl_card_title"
        )
        self.hero_xp_title_lbl.setStyleSheet(
            "color: #8ee0be; font-size: 9px; font-weight: bold; letter-spacing: 0.4px; "
            "background: transparent; border: none;"
        )
        xp_hdr.addWidget(self.hero_xp_title_lbl, 1)
        self.hero_xp_rate_lbl = QLabel("")
        self.hero_xp_rate_lbl.setStyleSheet(
            "color: #8ce88a; font-size: 9px; font-weight: bold; "
            "background: rgba(14, 22, 26, 200); border: 1px solid rgba(94, 184, 152, 85); "
            "border-radius: 4px; padding: 1px 6px;"
        )
        xp_hdr.addWidget(self.hero_xp_rate_lbl)
        xp_lay.addLayout(xp_hdr)

        self.hero_xp_eta_lbl = QLabel("")
        self.hero_xp_eta_lbl.setTextFormat(Qt.RichText)
        self.hero_xp_eta_lbl.setWordWrap(True)
        self.hero_xp_eta_lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.hero_xp_eta_lbl.setStyleSheet(
            "color: #f4f7f4; font-size: 10.5px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        xp_lay.addWidget(self.hero_xp_eta_lbl)

        self.hero_xp_bar = QProgressBar()
        self.hero_xp_bar.setRange(0, 100)
        self.hero_xp_bar.setValue(0)
        self.hero_xp_bar.setTextVisible(False)
        self.hero_xp_bar.setFixedHeight(7)
        self.hero_xp_bar.setStyleSheet(
            "QProgressBar { background: rgba(10, 14, 22, 238); "
            "border: 1px solid rgba(72, 168, 174, 130); border-radius: 3px; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 #48c9e0, stop:0.55 #5ee896, stop:1 #ffe574); border-radius: 2px; }"
        )
        xp_lay.addWidget(self.hero_xp_bar)

        self.hero_xp_lbl = QLabel("")
        self.hero_xp_lbl.setTextFormat(Qt.RichText)
        self.hero_xp_lbl.setWordWrap(True)
        self.hero_xp_lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.hero_xp_lbl.setStyleSheet(
            "color: #a8b7be; font-size: 9px; background: transparent; border: none;"
        )
        xp_lay.addWidget(self.hero_xp_lbl)
        hr_lay.addWidget(self.hero_xp_card)

        # Contextual per-tab kxm drawer below XP bar (morphs automatically for all 8 tabs)
        self.rail_context_card = self._build_contextual_rail()
        hr_lay.addWidget(self.rail_context_card, 1)

        # --- RIGHT WIDESCREEN STAGE: Animated 8-Tab Bar + Crossfading Landscape Pages ---
        right_stage = QWidget()
        right_stage.setStyleSheet("background: transparent;")
        rs_lay = QVBoxLayout(right_stage)
        rs_lay.setContentsMargins(0, 0, 0, 0)
        rs_lay.setSpacing(7)

        self.main_stack = _WakfuAnimatedStack()
        self.main_tabs = _WakfuAnimatedTabBar(self.main_stack.switch_to, compact=False)
        for tkey, ico, lbl_key in (
            ("combat", "battle", "dash_tab_combat"),
            ("character", "timeline", "dash_tab_character"),
            ("history", "history", "dash_tab_history"),
            ("group_alerts", "flag", "dash_tab_group_alerts"),
            ("records_notes", "trophy", "dash_tab_records_notes"),
            ("theorycraft", "crit", "dash_tab_theorycraft"),
            ("modes", "compass", "dash_tab_modes"),
            ("settings", "cog", "dash_tab_settings"),
        ):
            self.main_tabs.add_tab(tkey, ico, lbl_key)
        self.main_tabs.add_stretch()
        rs_lay.addWidget(self.main_tabs)

        # Page 0: Live Combat (Direct airy obsidian stage — no redundant header bar)
        self.combat_enemy_badge = QLabel(tr("no_combat"))
        self.combat_enemy_badge.setVisible(False)
        combat_card = QFrame()
        combat_card.setObjectName("combatStageCard")
        combat_card.setStyleSheet(
            "QFrame#combatStageCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(25, 30, 42, 242), stop:0.6 rgba(16, 20, 29, 246), stop:1 rgba(20, 22, 33, 248)); "
            "border: 1px solid rgba(84, 100, 124, 145); border-top: 1.5px solid rgba(246, 220, 126, 155); border-radius: 8px; }"
        )
        c_body = QVBoxLayout(combat_card)
        c_body.setContentsMargins(10, 10, 10, 8)
        c_body.setSpacing(0)
        self.combat_view = FightDetailView(
            show_session_compare=True,
            landscape=True,
            on_export_png=self._export_current_fight_png,
            on_copy_discord=self._copy_current_fight_discord,
        )
        self.combat_png_btn = self.combat_view.export_png_btn
        self.combat_scroll = _fit_scroll(self.combat_view)
        c_body.addWidget(self.combat_scroll, 1)
        self.main_stack.addWidget(combat_card)

        # Page 1: Character Run & Loot + Integrated Global Account Session switch
        char_page = QWidget()
        char_page.setStyleSheet("background: transparent;")
        cp_lay = QVBoxLayout(char_page)
        cp_lay.setContentsMargins(0, 0, 0, 0)
        cp_lay.setSpacing(6)

        sub_bar = QHBoxLayout()
        sub_bar.setContentsMargins(0, 0, 0, 0)
        sub_bar.setSpacing(5)
        self._char_sub_idx = 0
        self.btn_char_sub_local = _bind_i18n(
            QPushButton(tr("char_sub_local")), "char_sub_local"
        )
        self.btn_char_sub_global = QPushButton(tr("tab_global_session"))
        for s_idx, (sb, s_ico) in enumerate(
            ((self.btn_char_sub_local, "timeline"), (self.btn_char_sub_global, "compass"))
        ):
            sb.setCursor(Qt.PointingHandCursor)
            sb.setFixedHeight(28)
            pm = load_game_qpixmap(s_ico, 13, "#e8d189")
            if pm is not None and not pm.isNull():
                sb.setIcon(QIcon(pm))
                sb.setIconSize(pm.size())
            sb.clicked.connect(lambda _c=False, i=s_idx: self._set_char_sub_tab(i))
            sub_bar.addWidget(sb)
        sub_bar.addStretch(1)
        cp_lay.addLayout(sub_bar)

        self.char_sub_stack = QStackedWidget()
        self.char_sub_stack.setStyleSheet("background: transparent;")

        char_split = QSplitter(Qt.Horizontal)
        char_split.setChildrenCollapsible(False)
        char_split.setHandleWidth(5)
        char_split.setStyleSheet(_SPLITTER_QSS)
        self.session_view = SessionTabView(self.main._export_json, self.main._export_csv)
        ses_card, ses_b = _make_neo_card("tab_character", "timeline")
        ses_b.addWidget(_fit_scroll(self.session_view), 1)
        self.loot_view = LootView(
            on_set_goal=self.main.set_farm_goal,
            on_set_price=self.main.set_item_price,
        )
        loot_card, loot_b = _make_neo_card("tab_loot", "collect")
        loot_b.addWidget(self.loot_view, 1)
        char_split.addWidget(ses_card)
        char_split.addWidget(loot_card)
        char_split.setSizes([490, 440])
        self.char_sub_stack.addWidget(char_split)

        self.global_session_view = GlobalSessionView(
            on_select_character=self.main.select_character_profile,
            on_reset_global=self.main.reset_global_session,
        )
        glb_card, glb_b = _make_neo_card("tab_global_session", "compass")
        glb_b.addWidget(self.global_session_view, 1)
        self.char_sub_stack.addWidget(glb_card)
        self.char_sub_stack.setCurrentIndex(0)
        self._sync_char_sub_styles()
        cp_lay.addWidget(self.char_sub_stack, 1)
        self.main_stack.addWidget(char_page)

        # Page 2: Fight History Inspector + Ranking & Winners Podium sub-tab
        hist_page = QWidget()
        hist_page.setStyleSheet("background: transparent;")
        hp_lay = QVBoxLayout(hist_page)
        hp_lay.setContentsMargins(0, 0, 0, 0)
        hp_lay.setSpacing(6)

        hist_sub_bar = QHBoxLayout()
        hist_sub_bar.setContentsMargins(2, 0, 2, 0)
        hist_sub_bar.setSpacing(6)
        self._hist_sub_idx = 0
        self.btn_hist_sub_fights = _bind_i18n(
            QPushButton(tr("hist_sub_fights")), "hist_sub_fights"
        )
        self.btn_hist_sub_fights.setFixedHeight(28)
        self.btn_hist_sub_fights.setCursor(Qt.PointingHandCursor)
        self.btn_hist_sub_fights.clicked.connect(lambda: self._set_hist_sub_tab(0))
        self.btn_hist_sub_ranking = _bind_i18n(
            QPushButton(tr("hist_sub_ranking")), "hist_sub_ranking"
        )
        self.btn_hist_sub_ranking.setFixedHeight(28)
        self.btn_hist_sub_ranking.setCursor(Qt.PointingHandCursor)
        self.btn_hist_sub_ranking.clicked.connect(lambda: self._set_hist_sub_tab(1))
        self.btn_hist_sub_profit = _bind_i18n(
            QPushButton(tr("hist_sub_profit")), "hist_sub_profit"
        )
        self.btn_hist_sub_profit.setFixedHeight(28)
        self.btn_hist_sub_profit.setCursor(Qt.PointingHandCursor)
        self.btn_hist_sub_profit.clicked.connect(lambda: self._set_hist_sub_tab(2))
        hist_sub_bar.addWidget(self.btn_hist_sub_fights)
        hist_sub_bar.addWidget(self.btn_hist_sub_ranking)
        hist_sub_bar.addWidget(self.btn_hist_sub_profit)
        hist_sub_bar.addStretch(1)
        hp_lay.addLayout(hist_sub_bar)

        self.hist_sub_stack = QStackedWidget()
        self.hist_sub_stack.setStyleSheet("background: transparent;")

        hist_split = QSplitter(Qt.Horizontal)
        hist_split.setChildrenCollapsible(False)
        hist_split.setHandleWidth(5)
        hist_split.setStyleSheet(_SPLITTER_QSS)
        self.history_detail_view = FightDetailView(
            show_session_compare=False,
            landscape=True,
            on_export_png=self._export_current_fight_png,
            on_copy_discord=self._copy_current_fight_discord,
        )
        self.history_view = HistoryView(
            on_clear_history=lambda: self.main._open_clear_history_dialog(self),
            external_detail=self.history_detail_view,
            on_export_json=self.main._export_json,
            on_export_csv=self.main._export_csv,
        )
        hl_card, hl_b = _make_neo_card("tab_history", "history")
        hl_b.addWidget(self.history_view, 1)
        hd_card, hd_b = _make_neo_card("dash_hist_detail", "battle")
        hd_b.addWidget(_fit_scroll(self.history_detail_view), 1)
        hist_split.addWidget(hl_card)
        hist_split.addWidget(hd_card)
        hist_split.setSizes([340, 670])
        self.hist_sub_stack.addWidget(hist_split)

        self.ranking_history_view = RankingHistoryView()
        self.hist_sub_stack.addWidget(self.ranking_history_view)
        self.profitability_view = ZoneProfitabilityView()
        self.hist_sub_stack.addWidget(self.profitability_view)
        self.hist_sub_stack.setCurrentIndex(0)
        self._sync_hist_sub_styles()
        hp_lay.addWidget(self.hist_sub_stack, 1)
        self.main_stack.addWidget(hist_page)

        # Page 3: Chat Alerts full-width (party tactical board lives in the left rail)
        self.alerts_view = AlertsView(
            self.main._open_alert_config,
            self.main._clear_alerts,
            on_add_friend=self.main.add_watched_friend,
        )
        al_card, al_b = _make_neo_card("tab_alerts", "bell")
        al_b.addWidget(self.alerts_view, 1)
        self.main_stack.addWidget(al_card)

        # Page 4: Dungeon Records / PB (left) + Notes (right)
        rn_split = QSplitter(Qt.Horizontal)
        rn_split.setChildrenCollapsible(False)
        rn_split.setHandleWidth(5)
        rn_split.setStyleSheet(_SPLITTER_QSS)
        self.splits_view = SplitsView(
            self.main._save_dungeon_split,
            self.main._delete_record,
            on_toggle_dungeon=self.main._toggle_dungeon_timer,
            on_reset_dungeon=self.main._reset_dungeon_timer,
        )
        sp_card, sp_b = _make_neo_card("tab_records", "trophy")
        sp_b.addWidget(self.splits_view, 1)

        self.notes_edit = _bind_i18n(QPlainTextEdit(), key="notes_placeholder")
        self.notes_edit.setPlaceholderText(tr("notes_placeholder"))
        self.notes_edit.setStyleSheet(
            "QPlainTextEdit { background: #191c22; color: #f4efe2; "
            "border: 1px solid #3b424d; border-radius: 4px; padding: 7px; font-size: 11px; }"
            + _SCROLLBAR_QSS
        )
        self.notes_edit.setPlainText(str(self.main.cfg.get("dashboard_notes", "")))
        self.notes_edit.textChanged.connect(self._on_notes_changed)
        nt_card, nt_b = _make_neo_card("tab_notes", "edit")
        nt_b.addWidget(self.notes_edit, 1)

        rn_split.addWidget(sp_card)
        rn_split.addWidget(nt_card)
        rn_split.setSizes([630, 300])
        self.main_stack.addWidget(rn_split)

        # Page 5: Theorycraft (Visual Equipador + Empirical Analysis + A/B Comparator + Damage Calculator)
        self.theorycraft_view = TheorycraftView(
            base_dir=self.main.base_dir,
            on_set_active_build=self.main.set_active_build_tag,
            on_tag_recent=self.main.tag_recent_fights_as_build,
            on_save_calc=self.main.save_theorycraft_calc,
            on_save_builds=self.main.save_builder_builds,
        )
        self.main_stack.addWidget(self.theorycraft_view)
        self.main_stack.currentChanged.connect(self._on_main_tab_changed)

        # Page 6: Redesigned Visual Modes (Quick Presets + Narrator + Floating Pills HUD)
        self.modes_page = self._build_modes_center_page()
        self.main_stack.addWidget(self.modes_page)

        # Page 7: Dedicated Settings (Startup, Master Volume, Universal Solo Filter, Data & Legal)
        self.settings_page = self._build_settings_page()
        self.main_stack.addWidget(self.settings_page)

        self.main_tabs.set_current(0, animate=False, emit=False)
        self.main_stack.setCurrentIndex(0)
        self._sync_rail_context_header(0)
        rs_lay.addWidget(self.main_stack, 1)

        # Compatibility adapters for callers expecting upper_deck / lower_deck
        self.upper_deck = _DeckTabAdapter(self.main_tabs, self.main_stack)
        self.lower_deck = _DeckTabAdapter(
            self.main_tabs, self.main_stack, index_map={0: 2, 1: 3, 2: 4}
        )

        split.addWidget(hero_rail)
        split.addWidget(right_stage)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([228, 1020])
        return split

    _RAIL_CTX_META: tuple[tuple[str, str], ...] = (
        ("battle", "rail_ctx_combat"),
        ("timeline", "rail_ctx_character"),
        ("history", "rail_ctx_history"),
        ("bell", "rail_ctx_alerts"),
        ("trophy", "rail_ctx_records"),
        ("crit", "rail_ctx_theorycraft"),
        ("compass", "rail_ctx_modes"),
        ("cog", "rail_ctx_settings"),
    )

    @staticmethod
    def _make_rail_kpi(label_key: str, accent: str) -> tuple[QFrame, QLabel]:
        box = QFrame()
        box.setStyleSheet(
            f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 rgba(22, 28, 40, 236), stop:1 rgba(12, 16, 24, 242)); "
            f"border: 1px solid rgba(86, 100, 122, 130); "
            f"border-left: 3.5px solid {accent}; border-radius: 5px; }}"
        )
        vl = QVBoxLayout(box)
        vl.setContentsMargins(6, 4, 6, 4)
        vl.setSpacing(1)
        kl = _bind_i18n(QLabel(tr(label_key).upper()), label_key, upper=True)
        kl.setStyleSheet(
            "color: #8b9aa6; font-size: 8px; font-weight: bold; letter-spacing: 0.4px; "
            "background: transparent; border: none;"
        )
        vl.addWidget(kl)
        val = QLabel("—")
        val.setStyleSheet(
            f"color: {accent}; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        vl.addWidget(val)
        return box, val

    @staticmethod
    def _make_rail_btn(
        label_key: str,
        icon_name: str | None,
        cb: Any,
        style: str = _SMASH_BTN_NEUTRAL,
        tip_key: str | None = None,
    ) -> QPushButton:
        b = _bind_i18n(QPushButton(tr(label_key)), label_key, tip_key=tip_key)
        b.setFixedHeight(27)
        b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(style)
        if icon_name:
            pm = load_game_qpixmap(icon_name, 11, "#f2e6c2")
            if pm is not None and not pm.isNull():
                b.setIcon(QIcon(pm))
                b.setIconSize(pm.size())
        b.clicked.connect(cb)
        return b

    def _build_contextual_rail(self) -> QFrame:
        """Per-tab kxm contextual panel below XP bar replacing static States/Party tabs."""
        card = QFrame()
        card.setObjectName("railContextCard")
        card.setStyleSheet(
            "QFrame#railContextCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(23, 28, 40, 238), stop:0.6 rgba(14, 18, 27, 244), stop:1 rgba(18, 20, 31, 246)); "
            "border: 1px solid rgba(84, 100, 122, 145); border-top: 1px solid rgba(246, 220, 126, 120); border-radius: 7px; }"
        )
        root = QVBoxLayout(card)
        root.setContentsMargins(0, 0, 0, 6)
        root.setSpacing(6)

        hdr = _WakfuCopperBar(card, height=26)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(13, 2, 8, 2)
        hl.setSpacing(6)
        self._rail_ctx_ico = QLabel()
        self._rail_ctx_ico.setFixedSize(13, 13)
        self._rail_ctx_ico.setStyleSheet("background: transparent; border: none;")
        hl.addWidget(self._rail_ctx_ico)
        self._rail_ctx_title = QLabel("")
        self._rail_ctx_title.setStyleSheet(
            "color: #fff6dc; font-size: 9.5px; font-weight: bold; letter-spacing: 0.7px; "
            "background: transparent; border: none;"
        )
        hl.addWidget(self._rail_ctx_title, 1)
        root.addWidget(hdr)

        self.rail_context_stack = QStackedWidget()
        self.rail_context_stack.setStyleSheet("background: transparent;")
        self._rail_ctx_widgets: dict[str, Any] = {}

        def _page() -> tuple[QWidget, QVBoxLayout]:
            w = QWidget()
            w.setStyleSheet("background: transparent;")
            vl = QVBoxLayout(w)
            vl.setContentsMargins(7, 2, 7, 2)
            vl.setSpacing(6)
            return w, vl

        note_css = (
            "color: #cdd8e0; font-size: 9.5px; background: rgba(12, 16, 22, 200); "
            "border: 1px solid rgba(68, 80, 96, 110); border-radius: 5px; padding: 5px 7px;"
        )

        # Page 0: Combate
        p0, l0 = _page()
        g0 = QGridLayout()
        g0.setSpacing(5)
        k_dps_b, k_dps = self._make_rail_kpi("rail_kpi_dps", "#66d8f0")
        k_crit_b, k_crit = self._make_rail_kpi("rail_kpi_crit", "#f6dc7e")
        k_tkn_b, k_tkn = self._make_rail_kpi("rail_kpi_taken", "#f07c82")
        k_ko_b, k_ko = self._make_rail_kpi("rail_kpi_enemies", "#7be89c")
        g0.addWidget(k_dps_b, 0, 0)
        g0.addWidget(k_crit_b, 0, 1)
        g0.addWidget(k_tkn_b, 1, 0)
        g0.addWidget(k_ko_b, 1, 1)
        l0.addLayout(g0)
        top_sp = QLabel("—")
        top_sp.setWordWrap(True)
        top_sp.setTextFormat(Qt.RichText)
        top_sp.setStyleSheet(note_css)
        l0.addWidget(top_sp)
        l0.addWidget(self._make_rail_btn("btn_export_png", "trophy", self._export_current_fight_png, _WAKFU_BTN_HERO_GOLD))
        l0.addWidget(self._make_rail_btn("btn_copy_discord", "chat", self._copy_current_fight_discord))
        l0.addStretch(1)
        self._rail_ctx_widgets.update(
            {"c_dps": k_dps, "c_crit": k_crit, "c_tkn": k_tkn, "c_ko": k_ko, "c_spell": top_sp}
        )
        self.rail_context_stack.addWidget(_wrap_scroll_page(p0))

        # Page 1: Personaje y Botín
        p1, l1 = _page()
        g1 = QGridLayout()
        g1.setSpacing(5)
        ch_xph_b, ch_xph = self._make_rail_kpi("rail_kpi_xph", "#7ee8a8")
        ch_wl_b, ch_wl = self._make_rail_kpi("kpi_balance", "#f6dc7e")
        ch_drop_b, ch_drop = self._make_rail_kpi("tab_loot", "#76d4f0")
        ch_kam_b, ch_kam = self._make_rail_kpi("rail_kpi_kamas", "#f2b85c")
        g1.addWidget(ch_xph_b, 0, 0)
        g1.addWidget(ch_wl_b, 0, 1)
        g1.addWidget(ch_drop_b, 1, 0)
        g1.addWidget(ch_kam_b, 1, 1)
        l1.addLayout(g1)
        b_ch_loc = self._make_rail_btn("char_sub_local", "timeline", lambda: self._set_char_sub_tab(0))
        b_ch_glb = self._make_rail_btn("tab_global_session", "compass", lambda: self._set_char_sub_tab(1))
        l1.addWidget(b_ch_loc)
        l1.addWidget(b_ch_glb)
        exp_r = QHBoxLayout()
        exp_r.setSpacing(5)
        exp_r.addWidget(self._make_rail_btn("tool_json", "book", self.main._export_json), 1)
        exp_r.addWidget(self._make_rail_btn("tool_csv", "collect", self.main._export_csv), 1)
        l1.addLayout(exp_r)
        l1.addStretch(1)
        self._rail_ctx_widgets.update(
            {
                "ch_xph": ch_xph, "ch_wl": ch_wl, "ch_drop": ch_drop, "ch_kam": ch_kam,
                "ch_b0": b_ch_loc, "ch_b1": b_ch_glb,
            }
        )
        self.rail_context_stack.addWidget(_wrap_scroll_page(p1))

        # Page 2: Historial
        p2, l2 = _page()
        g2 = QGridLayout()
        g2.setSpacing(5)
        h_n_b, h_n = self._make_rail_kpi("combats_word", "#f5efe0")
        h_wr_b, h_wr = self._make_rail_kpi("rail_kpi_winrate", "#7ee8a8")
        h_dps_b, h_dps = self._make_rail_kpi("rail_kpi_best_dps", "#66d8f0")
        h_dur_b, h_dur = self._make_rail_kpi("rail_kpi_avg_dur", "#f6dc7e")
        g2.addWidget(h_n_b, 0, 0)
        g2.addWidget(h_wr_b, 0, 1)
        g2.addWidget(h_dps_b, 1, 0)
        g2.addWidget(h_dur_b, 1, 1)
        l2.addLayout(g2)
        b_h0 = self._make_rail_btn("hist_sub_fights", "history", lambda: self._set_hist_sub_tab(0))
        b_h1 = self._make_rail_btn("hist_sub_ranking", None, lambda: self._set_hist_sub_tab(1))
        b_h2 = self._make_rail_btn("hist_sub_profit", "kamas", lambda: self._set_hist_sub_tab(2))
        l2.addWidget(b_h0)
        l2.addWidget(b_h1)
        l2.addWidget(b_h2)
        l2.addWidget(
            self._make_rail_btn("btn_clear_history", "close", lambda: self.main._open_clear_history_dialog(self))
        )
        l2.addStretch(1)
        self._rail_ctx_widgets.update(
            {
                "h_n": h_n, "h_wr": h_wr, "h_dps": h_dps, "h_dur": h_dur,
                "h_b0": b_h0, "h_b1": b_h1, "h_b2": b_h2,
            }
        )
        self.rail_context_stack.addWidget(_wrap_scroll_page(p2))

        # Page 3: Alertas
        p3, l3 = _page()
        g3 = QGridLayout()
        g3.setSpacing(5)
        a_tot_b, a_tot = self._make_rail_kpi("tab_alerts", "#f6dc7e")
        a_fr_b, a_fr = self._make_rail_kpi("rail_kpi_friends", "#76d4f0")
        g3.addWidget(a_tot_b, 0, 0)
        g3.addWidget(a_fr_b, 0, 1)
        l3.addLayout(g3)
        a_info = QLabel("—")
        a_info.setWordWrap(True)
        a_info.setTextFormat(Qt.RichText)
        a_info.setStyleSheet(note_css)
        l3.addWidget(a_info)
        l3.addWidget(self._make_rail_btn("tool_alerts_cfg", "bell", self.main._open_alert_config, _WAKFU_BTN_HERO_GOLD))
        l3.addWidget(self._make_rail_btn("btn_clear_alerts", "close", self.main._clear_alerts))
        l3.addStretch(1)
        self._rail_ctx_widgets.update({"a_tot": a_tot, "a_fr": a_fr, "a_info": a_info})
        self.rail_context_stack.addWidget(_wrap_scroll_page(p3))

        # Page 4: Récords y Notas (Splits + Bestiario + Cronómetro)
        p4, l4 = _page()
        g4 = QGridLayout()
        g4.setSpacing(5)
        r_tm_b, r_tm = self._make_rail_kpi("rail_kpi_dungeon_timer", "#f6dc7e")
        r_bs_b, r_bs = self._make_rail_kpi("rail_kpi_bestiary", "#76d4f0")
        g4.addWidget(r_tm_b, 0, 0)
        g4.addWidget(r_bs_b, 0, 1)
        l4.addLayout(g4)
        b_r_sp = self._make_rail_btn("rail_btn_splits", "trophy", lambda: self._switch_splits_mode("records"))
        b_r_bs = self._make_rail_btn("rail_btn_bestiary", "skull", lambda: self._switch_splits_mode("bestiary"))
        l4.addWidget(b_r_sp)
        l4.addWidget(b_r_bs)
        tm_r = QHBoxLayout()
        tm_r.setSpacing(5)
        tm_r.addWidget(self._make_rail_btn("rail_btn_timer_toggle", "hourglass", self.main._toggle_dungeon_timer, _WAKFU_BTN_HERO_TEAL), 1)
        tm_r.addWidget(self._make_rail_btn("delta_reset_btn", "reset", self.main._reset_dungeon_timer), 1)
        l4.addLayout(tm_r)
        l4.addStretch(1)
        self._rail_ctx_widgets.update({"r_tm": r_tm, "r_bs": r_bs, "r_sp": b_r_sp, "r_best": b_r_bs})
        self.rail_context_stack.addWidget(_wrap_scroll_page(p4))

        # Page 5: Theorycraft
        p5, l5 = _page()
        tc_lbl = QLabel("—")
        tc_lbl.setWordWrap(True)
        tc_lbl.setTextFormat(Qt.RichText)
        tc_lbl.setStyleSheet(note_css)
        l5.addWidget(tc_lbl)
        tc_btns: list[QPushButton] = []
        for idx_tc, (t_key, t_ico) in enumerate(
            (
                ("rail_tc_builder", "chest"),
                ("rail_tc_empirical", "battle"),
                ("rail_tc_ab", "timeline"),
                ("rail_tc_calc", "crit"),
            )
        ):
            tb = self._make_rail_btn(
                t_key, t_ico, lambda _c=False, i=idx_tc: self._switch_tc_sub(i)
            )
            l5.addWidget(tb)
            tc_btns.append(tb)
        l5.addWidget(
            self._make_rail_btn(
                "rail_tc_tag_recent",
                "edit",
                lambda: self.theorycraft_view._apply_tag_to_recent(),
                _WAKFU_BTN_HERO_GOLD,
            )
        )
        l5.addStretch(1)
        self._rail_ctx_widgets.update({"tc_lbl": tc_lbl, "tc_btns": tc_btns})
        self.rail_context_stack.addWidget(_wrap_scroll_page(p5))

        # Page 6: Modos
        p6, l6 = _page()
        g6 = QGridLayout()
        g6.setSpacing(5)
        m_nar_b, m_nar = self._make_rail_kpi("rail_ov_narrator", "#66e8b8")
        m_pil_b, m_pil = self._make_rail_kpi("rail_ov_pills", "#66d8f0")
        m_tl_b, m_tl = self._make_rail_kpi("rail_ov_timeline", "#f6dc7e")
        m_xp_b, m_xp = self._make_rail_kpi("rail_ov_xp", "#98eb8a")
        g6.addWidget(m_nar_b, 0, 0)
        g6.addWidget(m_pil_b, 0, 1)
        g6.addWidget(m_tl_b, 1, 0)
        g6.addWidget(m_xp_b, 1, 1)
        l6.addLayout(g6)
        l6.addWidget(
            self._make_rail_btn(
                "modes_test_full_hud",
                "battle",
                self.main.trigger_test_full_hud,
                _WAKFU_BTN_HERO_GOLD,
                tip_key="modes_test_full_hud_tip",
            )
        )
        for pk, lk in (
            ("full_hud", "preset_full_hud"),
            ("streamer_solo", "preset_streamer_solo"),
            ("window_only", "preset_window_only"),
        ):
            l6.addWidget(
                self._make_rail_btn(lk, "compass", lambda _c=False, k=pk: self.main.apply_display_preset(k))
            )
        l6.addStretch(1)
        self._rail_ctx_widgets.update({"m_nar": m_nar, "m_pil": m_pil, "m_tl": m_tl, "m_xp": m_xp})
        self.rail_context_stack.addWidget(_wrap_scroll_page(p6))

        # Page 7: Configuración
        p7, l7 = _page()
        diag_lbl = QLabel("—")
        diag_lbl.setWordWrap(True)
        diag_lbl.setTextFormat(Qt.RichText)
        diag_lbl.setStyleSheet(note_css)
        l7.addWidget(diag_lbl)
        l7.addWidget(
            self._make_rail_btn(
                "btn_check_updates", "compass", lambda: self.main.check_for_updates(self), _WAKFU_BTN_HERO_GOLD
            )
        )
        l7.addWidget(
            self._make_rail_btn("tool_backup_zip", "collect", lambda: self.main._export_backup_zip(self))
        )
        l7.addWidget(
            self._make_rail_btn(
                "rail_btn_data_folder",
                "book",
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.main.base_dir))),
            )
        )
        l7.addStretch(1)
        self._rail_ctx_widgets.update({"diag_lbl": diag_lbl})
        self.rail_context_stack.addWidget(_wrap_scroll_page(p7))

        root.addWidget(self.rail_context_stack, 1)
        return card

    def _sync_rail_context_header(self, idx: int) -> None:
        idx = max(0, min(len(self._RAIL_CTX_META) - 1, int(idx)))
        if hasattr(self, "rail_context_stack"):
            self.rail_context_stack.setCurrentIndex(idx)
        ico_name, title_key = self._RAIL_CTX_META[idx]
        if hasattr(self, "_rail_ctx_title"):
            self._rail_ctx_title.setText(tr(title_key).upper())
        if hasattr(self, "_rail_ctx_ico"):
            pm = load_game_qpixmap(ico_name, 12, "#fae492")
            if pm is not None and not pm.isNull():
                self._rail_ctx_ico.setPixmap(pm)

    def _switch_splits_mode(self, mode: str) -> None:
        if hasattr(self, "splits_view") and hasattr(self.splits_view, "_set_mode"):
            self.splits_view._set_mode(mode)
            now_w = time.monotonic()
            st = self.main.state
            self._refresh_rail_context(
                st, st.active_or_last_fight, st.session, st.global_session_summary(now_w), now_w
            )

    def _switch_tc_sub(self, idx: int) -> None:
        if hasattr(self, "theorycraft_view") and hasattr(self.theorycraft_view, "_select_sub"):
            self.theorycraft_view._select_sub(idx)
            now_w = time.monotonic()
            st = self.main.state
            self._refresh_rail_context(
                st, st.active_or_last_fight, st.session, st.global_session_summary(now_w), now_w
            )

    def _refresh_rail_context(
        self, state: Any, fight: Any, ses: Any, glb: Any, now_wall: float
    ) -> None:
        """Update only the active tab's contextual rail summary for zero wasted CPU."""
        if not hasattr(self, "rail_context_stack"):
            return
        idx = self.main_stack.currentIndex()
        if self.rail_context_stack.currentIndex() != idx:
            self._sync_rail_context_header(idx)
        w = self._rail_ctx_widgets

        if idx == 0:
            if fight is not None:
                dps = fight.dps(now_wall if fight.active else None)
                w["c_dps"].setText(f"{fmt_compact(dps)}/s")
                crit_base = fight.casts if fight.casts > 0 else fight.hits
                crit_pct = (100.0 * fight.crits / crit_base) if crit_base > 0 else 0.0
                w["c_crit"].setText(f"{int(round(crit_pct))}%")
                w["c_tkn"].setText(fmt_compact(fight.damage_taken))
                roster = fight.enemy_roster()
                tot_en = sum(r[2] for r in roster)
                ko_en = sum(r[3] for r in roster)
                w["c_ko"].setText(f"{ko_en}/{tot_en}" if tot_en else "—")
                top_pair = fight.top_spell()
                if top_pair is not None:
                    top_nm, top_dmg = top_pair
                    w["c_spell"].setText(
                        f'<span style="color:#8b9aa6;">{html.escape(tr("rail_top_spell"))}:</span><br/>'
                        f'<b style="color:#fae492;">{html.escape(top_nm[:24])}</b> '
                        f'<span style="color:#7ce4f2;">({fmt_compact(top_dmg)})</span>'
                    )
                else:
                    w["c_spell"].setText(f'<span style="color:#85939f;">{html.escape(tr("no_dmg_spells"))}</span>')
            else:
                for k in ("c_dps", "c_crit", "c_tkn", "c_ko"):
                    w[k].setText("—")
                w["c_spell"].setText(f'<span style="color:#85939f;">{html.escape(tr("no_combat"))}</span>')

        elif idx == 1:
            eta = state.level_up_eta(now_wall)
            xph = float(eta.get("xph") or 0.0)
            w["ch_xph"].setText(f"{fmt_compact(xph)}/h" if xph > 0 else "0/h")
            w["ch_wl"].setText(f"{ses.wins}{tr('win_short')}/{ses.defeats}{tr('loss_short')}")
            w["ch_drop"].setText(str(ses.drops_count))
            k_sign = "+" if ses.kamas >= 0 else ""
            w["ch_kam"].setText(f"{k_sign}{fmt_compact(ses.kamas)}")
            w["ch_b0"].setStyleSheet(_WAKFU_BTN_HERO_TEAL if self._char_sub_idx == 0 else _SMASH_BTN_NEUTRAL)
            w["ch_b1"].setStyleSheet(_WAKFU_BTN_HERO_TEAL if self._char_sub_idx == 1 else _SMASH_BTN_NEUTRAL)

        elif idx == 2:
            hist = state.fight_history
            n_h = len(hist)
            w["h_n"].setText(str(n_h))
            if n_h > 0:
                wins = sum(1 for f in hist if not f.player_ko)
                wr = int(round(100.0 * wins / n_h))
                best_dps = max((f.dps() for f in hist), default=0.0)
                avg_d = sum(f.duration() for f in hist) / float(n_h)
                w["h_wr"].setText(f"{wr}%")
                w["h_dps"].setText(f"{fmt_compact(best_dps)}/s")
                w["h_dur"].setText(fmt_duration(avg_d))
            else:
                w["h_wr"].setText("—")
                w["h_dps"].setText("—")
                w["h_dur"].setText("—")
            for b_i, bk in enumerate(("h_b0", "h_b1", "h_b2")):
                w[bk].setStyleSheet(_WAKFU_BTN_HERO_TEAL if self._hist_sub_idx == b_i else _SMASH_BTN_NEUTRAL)

        elif idx == 3:
            w["a_tot"].setText(str(len(state.chat_alerts)))
            w["a_fr"].setText(str(len(self.main.cfg.get("friend_watchlist") or ())))
            snd_on = bool(self.main.cfg.get("alert_sound", True))
            priv_on = bool(self.main.cfg.get("alert_on_private", True))
            kws = len(self.main.cfg.get("alert_keywords") or ())
            s_col = "#7ee8a8" if snd_on else "#8c96a4"
            w["a_info"].setText(
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_alert_sound"))}:</span> '
                f'<b style="color:{s_col};">{"ON" if snd_on else "OFF"}</b><br/>'
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_alert_priv"))}:</span> '
                f'<b style="color:#d6e4ec;">{"ON" if priv_on else "OFF"}</b> · '
                f'<span style="color:#fae492;">{kws} kw</span>'
            )

        elif idx == 4:
            sw = self.main.stopwatch
            w["r_tm"].setText(fmt_stopwatch(sw.elapsed(now_wall)))
            best_n = len(getattr(self.splits_view, "_bestiary_cache", None) or state.bestiary_summary("all"))
            w["r_bs"].setText(str(best_n))
            is_best = getattr(self.splits_view, "_mode", "records") == "bestiary"
            w["r_sp"].setStyleSheet(_WAKFU_BTN_HERO_TEAL if not is_best else _SMASH_BTN_NEUTRAL)
            w["r_best"].setStyleSheet(_WAKFU_BTN_HERO_TEAL if is_best else _SMASH_BTN_NEUTRAL)

        elif idx == 5:
            tag = str(self.main.cfg.get("active_build_tag", "") or "").strip() or "—"
            w["tc_lbl"].setText(
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_tc_active"))}:</span><br/>'
                f'<b style="color:#fae492;">{html.escape(tag[:24])}</b>'
            )
            cur_sub = int(getattr(self.theorycraft_view, "_sub_idx", 0))
            for i_tc, tb in enumerate(w["tc_btns"]):
                tb.setStyleSheet(_WAKFU_BTN_HERO_TEAL if i_tc == cur_sub else _SMASH_BTN_NEUTRAL)

        elif idx == 6:
            cfg = self.main.cfg
            for k_w, flag in (
                ("m_nar", bool(cfg.get("narrator_popup_enabled", True))),
                ("m_pil", bool(cfg.get("pills_enabled", True))),
                ("m_tl", bool(cfg.get("timeline_overlay_enabled", True))),
                ("m_xp", bool(cfg.get("xp_banner_enabled", True))),
            ):
                w[k_w].setText("● ON" if flag else "○ OFF")
                w[k_w].setStyleSheet(
                    f"color: {'#7ee8a8' if flag else '#75808d'}; font-size: 10.5px; "
                    "font-weight: bold; background: transparent; border: none;"
                )

        elif idx == 7:
            log_ok = bool(self.main.tailer.path and self.main.tailer.path.is_file())
            jar_ok = default_gui_jar_path().is_file()
            cdn_n = monster_cache_count()
            vlang = normalize_voice_lang(self.main.cfg.get("narrator_voice_lang"))
            ok_s = '<b style="color:#7ee8a8;">OK</b>'
            no_s = '<b style="color:#f08488;">—</b>'
            w["diag_lbl"].setText(
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_diag_log"))}:</span> {ok_s if log_ok else no_s}<br/>'
                f'<span style="color:#8b9aa6;">Wakfu gui.jar:</span> {ok_s if jar_ok else no_s}<br/>'
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_diag_voice"))}:</span> '
                f'<b style="color:#fae492;">{html.escape(tr(f"voice_lang_{vlang}"))}</b><br/>'
                f'<span style="color:#8b9aa6;">{html.escape(tr("rail_diag_cache"))}:</span> '
                f'<b style="color:#76d4f0;">{cdn_n}</b>'
            )

    def _set_char_sub_tab(self, idx: int) -> None:
        self._char_sub_idx = 0 if idx == 0 else 1
        self.char_sub_stack.setCurrentIndex(self._char_sub_idx)
        self._sync_char_sub_styles()
        now_w = time.monotonic()
        st = self.main.state
        self._refresh_rail_context(st, st.active_or_last_fight, st.session, st.global_session_summary(now_w), now_w)

    def _sync_char_sub_styles(self) -> None:
        self.btn_char_sub_local.setStyleSheet(_make_segmented_pill_css(self._char_sub_idx == 0))
        self.btn_char_sub_global.setStyleSheet(_make_segmented_pill_css(self._char_sub_idx == 1))

    def _set_hist_sub_tab(self, idx: int) -> None:
        self._hist_sub_idx = max(0, min(int(idx), 2))
        self.hist_sub_stack.setCurrentIndex(self._hist_sub_idx)
        self._sync_hist_sub_styles()
        if self._hist_sub_idx == 1 and hasattr(self, "ranking_history_view"):
            self.ranking_history_view.update_ranking(
                self.main.state,
                force=True,
                hide_name=bool(self.main.cfg.get("hide_player_name")),
            )
        elif self._hist_sub_idx == 2 and hasattr(self, "profitability_view"):
            self.profitability_view.update_profitability(
                self.main.state,
                item_prices=self.main.cfg.get("item_prices"),
                force=True,
            )
        now_w = time.monotonic()
        st = self.main.state
        self._refresh_rail_context(st, st.active_or_last_fight, st.session, st.global_session_summary(now_w), now_w)

    def _sync_hist_sub_styles(self) -> None:
        self.btn_hist_sub_fights.setStyleSheet(_make_segmented_pill_css(self._hist_sub_idx == 0))
        self.btn_hist_sub_ranking.setStyleSheet(_make_segmented_pill_css(self._hist_sub_idx == 1))
        if hasattr(self, "btn_hist_sub_profit"):
            self.btn_hist_sub_profit.setStyleSheet(_make_segmented_pill_css(self._hist_sub_idx == 2))

    @staticmethod
    def _section_kicker(i18n_key: str) -> QLabel:
        lbl = _bind_i18n(QLabel(tr(i18n_key).upper()), i18n_key, upper=True)
        lbl.setStyleSheet(
            "color: #8ea6b2; font-size: 8.5px; font-weight: bold; letter-spacing: 0.7px; "
            "background: transparent; border: none; padding-top: 3px;"
        )
        return lbl

    def _build_modes_center_page(self) -> QWidget:
        """Spacious scroll-safe 2-column Visual Modes center: Presets bar + 4 balanced cards + full-width Shortcuts."""
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        sub_css = "color: #b7bec7; font-size: 10px; background: transparent; border: none;"
        combo_css = (
            "QComboBox { background: #1d2128; color: #f4e6bf; "
            "border: 1px solid #575041; border-radius: 4px; padding: 3px 8px; "
            "font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #e8d189; }"
            "QComboBox QAbstractItemView { background: #1d2128; color: #f5efe1; "
            "selection-background-color: #4c4435; border: 1px solid #756950; }"
        )
        ctrl_css = _SMASH_BTN_NEUTRAL
        gold_btn_css = _WAKFU_BTN_HERO_GOLD
        chk_css = (
            "QCheckBox { color: #e9e3d5; font-size: 10px; spacing: 7px; background: transparent; }"
            "QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; "
            "border: 1px solid #5b5546; background: #181c22; }"
            "QCheckBox::indicator:checked { "
            "background: qradialgradient(cx:0.5, cy:0.5, radius:0.46, fx:0.5, fy:0.5, "
            "stop:0 #f6e7ad, stop:0.55 #5fc9b2, stop:0.68 #1c282b, stop:1 #1c282b); "
            "border: 1px solid #7ee0c8; }"
            "QCheckBox::indicator:hover { border-color: #e8d189; }"
        )

        # --- PINNED TOP BAR: Quick 1-click Presets + Shared HUD Visibility & Universal Solo Filter ---
        preset_card = QFrame()
        preset_card.setObjectName("neoCard")
        preset_card.setStyleSheet(_NEO_CARD_QSS)
        pc_lay = QHBoxLayout(preset_card)
        pc_lay.setContentsMargins(12, 8, 12, 8)
        pc_lay.setSpacing(7)

        p_lbl = _bind_i18n(QLabel(tr("modes_quick_presets")), "modes_quick_presets")
        p_lbl.setStyleSheet(
            "color: #ebd084; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        pc_lay.addWidget(p_lbl)

        for p_key, i18n_k, tip_k in (
            ("window_only", "preset_window_only", "preset_window_only_tip"),
            ("streamer_solo", "preset_streamer_solo", "preset_streamer_solo_tip"),
            ("full_hud", "preset_full_hud", "preset_full_hud_tip"),
        ):
            pb = _bind_i18n(QPushButton(tr(i18n_k)), i18n_k, tip_key=tip_k)
            pb.setFixedHeight(28)
            pb.setCursor(Qt.PointingHandCursor)
            pb.setStyleSheet(ctrl_css)
            pb.clicked.connect(lambda _c=False, pk=p_key: self.main.apply_display_preset(pk))
            pc_lay.addWidget(pb)

        pc_lay.addStretch(1)

        self.modes_test_all_btn = _bind_i18n(
            QPushButton(tr("modes_test_full_hud")),
            "modes_test_full_hud",
            tip_key="modes_test_full_hud_tip",
        )
        self.modes_test_all_btn.setFixedHeight(28)
        self.modes_test_all_btn.setCursor(Qt.PointingHandCursor)
        self.modes_test_all_btn.setStyleSheet(gold_btn_css)
        t_pm = load_game_qpixmap("battle", 12, "#fff5cc")
        if t_pm is not None and not t_pm.isNull():
            self.modes_test_all_btn.setIcon(QIcon(t_pm))
            self.modes_test_all_btn.setIconSize(t_pm.size())
        self.modes_test_all_btn.clicked.connect(self.main.trigger_test_full_hud)
        pc_lay.addWidget(self.modes_test_all_btn)

        self.modes_universal_self_btn = _bind_i18n(
            QPushButton(tr("only_self_all_off")), tip_key="only_self_universal_tip"
        )
        self.modes_universal_self_btn.setFixedHeight(28)
        self.modes_universal_self_btn.setCursor(Qt.PointingHandCursor)
        self.modes_universal_self_btn.clicked.connect(self._toggle_universal_only_self)
        pc_lay.addWidget(self.modes_universal_self_btn)

        self.modes_focus_btn = _bind_i18n(
            QPushButton(tr("pills_focus_off")), tip_key="pills_focus_tip"
        )
        self.modes_focus_btn.setCheckable(True)
        self.modes_focus_btn.setFixedHeight(28)
        self.modes_focus_btn.setCursor(Qt.PointingHandCursor)
        self.modes_focus_btn.clicked.connect(
            lambda chk: self.main.set_pills_only_when_wakfu_focused(chk)
        )
        pc_lay.addWidget(self.modes_focus_btn)
        outer.addWidget(preset_card)

        # --- SCROLLABLE 2-COLUMN VISUAL MODES STAGE (wide cards, zero button crowding) ---
        scroll_body = QWidget()
        scroll_body.setStyleSheet("background: transparent;")
        sb_lay = QVBoxLayout(scroll_body)
        sb_lay.setContentsMargins(0, 0, 6, 8)
        sb_lay.setSpacing(10)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        # --- CARD (0,0): NARRADOR (AVISOS Y VOZ) ---
        nar_card, nar_b = _make_neo_card("modes_narrator_title", "sword")
        nar_b.setContentsMargins(12, 2, 12, 4)
        nar_b.setSpacing(6)
        nar_sub = _bind_i18n(QLabel(tr("modes_narrator_sub")), "modes_narrator_sub")
        nar_sub.setWordWrap(True)
        nar_sub.setStyleSheet(sub_css)
        nar_b.addWidget(nar_sub)

        nar_b.addWidget(self._section_kicker("modes_sec_status_pos"))
        self.modes_narrator_toggle = _bind_i18n(
            QPushButton(tr("narrator_popup_on")), tip_key="narrator_popup_tip"
        )
        self.modes_narrator_toggle.setCheckable(True)
        self.modes_narrator_toggle.setFixedHeight(32)
        self.modes_narrator_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_toggle.clicked.connect(
            lambda chk: self.main.set_narrator_popup_enabled(chk)
        )
        nar_b.addWidget(self.modes_narrator_toggle)

        nar_loc = QHBoxLayout()
        nar_loc.setSpacing(8)
        self.modes_narrator_screen_combo = _bind_i18n(
            QComboBox(), tip_key="narrator_screen_tip"
        )
        self.modes_narrator_screen_combo.setFixedHeight(30)
        self.modes_narrator_screen_combo.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_screen_combo.setStyleSheet(combo_css)
        self.modes_narrator_screen_combo.currentIndexChanged.connect(
            self._on_modes_narrator_screen_changed
        )
        nar_loc.addWidget(self.modes_narrator_screen_combo, 3)

        self.modes_narrator_pos_btn = _bind_i18n(
            QPushButton(tr("narrator_pos_top")), tip_key="narrator_pos_tip"
        )
        self.modes_narrator_pos_btn.setFixedHeight(30)
        self.modes_narrator_pos_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_pos_btn.setStyleSheet(ctrl_css)
        self.modes_narrator_pos_btn.clicked.connect(self._toggle_narrator_pos)
        nar_loc.addWidget(self.modes_narrator_pos_btn, 2)
        nar_b.addLayout(nar_loc)

        nar_b.addWidget(self._section_kicker("modes_sec_audio"))
        nar_aud = QHBoxLayout()
        nar_aud.setSpacing(8)
        self.modes_narrator_voice_btn = _bind_i18n(
            QPushButton(tr("narrator_voice_on_lbl")), tip_key="narrator_voice_tip"
        )
        self.modes_narrator_voice_btn.setFixedHeight(30)
        self.modes_narrator_voice_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_voice_btn.setStyleSheet(ctrl_css)
        self.modes_narrator_voice_btn.clicked.connect(self.main.toggle_narrator_voice)
        nar_aud.addWidget(self.modes_narrator_voice_btn, 1)

        self.modes_narrator_fx_combo = _bind_i18n(QComboBox(), tip_key="narrator_fx_tip")
        self.modes_narrator_fx_combo.setFixedHeight(30)
        self.modes_narrator_fx_combo.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_fx_combo.setStyleSheet(combo_css)
        for fx_key, fx_i18n in VOICE_FX_PRESETS:
            self.modes_narrator_fx_combo.addItem(tr(fx_i18n), fx_key)
        self.modes_narrator_fx_combo.currentIndexChanged.connect(
            self._on_modes_narrator_fx_changed
        )
        nar_aud.addWidget(self.modes_narrator_fx_combo, 1)
        nar_b.addLayout(nar_aud)

        self.modes_narrator_anim_combo = _bind_i18n(QComboBox(), tip_key="narrator_anim_tip")
        self.modes_narrator_anim_combo.setFixedHeight(30)
        self.modes_narrator_anim_combo.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_anim_combo.setStyleSheet(combo_css)
        for ak, lk in (
            ("slide", "narrator_anim_slide"),
            ("impact", "narrator_anim_impact"),
            ("fade", "narrator_anim_fade"),
            ("side_sweep", "narrator_anim_side"),
            ("none", "narrator_anim_none"),
        ):
            self.modes_narrator_anim_combo.addItem(tr(lk), ak)
        self.modes_narrator_anim_combo.currentIndexChanged.connect(
            self._on_modes_narrator_anim_changed
        )
        nar_b.addWidget(self.modes_narrator_anim_combo)

        nar_b.addWidget(self._section_kicker("modes_sec_scope"))
        self.modes_narrator_self_btn = _bind_i18n(
            QPushButton(tr("narrator_self_on")), tip_key="narrator_self_tip"
        )
        self.modes_narrator_self_btn.setCheckable(True)
        self.modes_narrator_self_btn.setFixedHeight(30)
        self.modes_narrator_self_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_self_btn.clicked.connect(
            lambda chk: self.main.set_narrator_only_self(chk)
        )
        nar_b.addWidget(self.modes_narrator_self_btn)

        nar_b.addStretch(1)

        nar_act = QHBoxLayout()
        nar_act.setSpacing(8)
        self.modes_narrator_test_btn = _bind_i18n(
            QPushButton(tr("narrator_test_btn")),
            "narrator_test_btn",
            tip_key="narrator_test_tip",
        )
        self.modes_narrator_test_btn.setFixedHeight(32)
        self.modes_narrator_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_test_btn.setStyleSheet(gold_btn_css)
        self.modes_narrator_test_btn.clicked.connect(self.main.trigger_test_narration)
        nar_act.addWidget(self.modes_narrator_test_btn, 1)

        nar_dir = _bind_i18n(
            QPushButton(tr("tool_voices_folder")),
            "tool_voices_folder",
            tip_key="narrator_folder_tip",
        )
        nar_dir.setFixedHeight(32)
        nar_dir.setCursor(Qt.PointingHandCursor)
        nar_dir.setStyleSheet(ctrl_css)
        nar_dir.clicked.connect(self.main.open_voices_folder)
        nar_act.addWidget(nar_dir, 1)
        nar_b.addLayout(nar_act)

        # --- CARD (0,1): PÍLDORAS HUD (TARJETAS FLOTANTES) ---
        pil_card, pil_b = _make_neo_card("modes_pills_title", "damage")
        pil_b.setContentsMargins(12, 2, 12, 4)
        pil_b.setSpacing(5)
        pil_sub = _bind_i18n(QLabel(tr("modes_pills_sub")), "modes_pills_sub")
        pil_sub.setWordWrap(True)
        pil_sub.setStyleSheet(sub_css)
        pil_b.addWidget(pil_sub)

        pil_b.addWidget(self._section_kicker("modes_sec_status_pos"))
        pil_top_row = QHBoxLayout()
        pil_top_row.setSpacing(8)
        self.modes_pills_toggle = QPushButton(tr("pills_on"))
        self.modes_pills_toggle.setCheckable(True)
        self.modes_pills_toggle.setFixedHeight(32)
        self.modes_pills_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_pills_toggle.clicked.connect(
            lambda chk: self.main.set_pills_enabled(chk)
        )
        pil_top_row.addWidget(self.modes_pills_toggle, 1)

        self.modes_ranking_toggle = _bind_i18n(
            QPushButton(tr("pills_ranking_on")), tip_key="pills_ranking_toggle_tip"
        )
        self.modes_ranking_toggle.setCheckable(True)
        self.modes_ranking_toggle.setFixedHeight(32)
        self.modes_ranking_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_ranking_toggle.clicked.connect(
            lambda chk: self.main.set_pills_metric_enabled("states", chk)
        )
        pil_top_row.addWidget(self.modes_ranking_toggle, 1)
        pil_b.addLayout(pil_top_row)

        pil_loc = QHBoxLayout()
        pil_loc.setSpacing(8)
        self.modes_pills_screen_combo = _bind_i18n(
            QComboBox(), tip_key="pills_screen_tip"
        )
        self.modes_pills_screen_combo.setFixedHeight(30)
        self.modes_pills_screen_combo.setCursor(Qt.PointingHandCursor)
        self.modes_pills_screen_combo.setStyleSheet(combo_css)
        self.modes_pills_screen_combo.currentIndexChanged.connect(
            self._on_modes_pills_screen_changed
        )
        pil_loc.addWidget(self.modes_pills_screen_combo, 3)

        self.modes_pills_pos_btn = _bind_i18n(
            QPushButton(tr("pills_pos_bottom_right")), tip_key="pills_pos_tip"
        )
        self.modes_pills_pos_btn.setFixedHeight(30)
        self.modes_pills_pos_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_pos_btn.setStyleSheet(ctrl_css)
        self.modes_pills_pos_btn.clicked.connect(self._cycle_pills_position)
        pil_loc.addWidget(self.modes_pills_pos_btn, 2)
        pil_b.addLayout(pil_loc)

        pil_b.addWidget(self._section_kicker("modes_sec_behavior"))
        beh_row = QHBoxLayout()
        beh_row.setSpacing(8)
        self.modes_pills_reactive_btn = _bind_i18n(
            QPushButton(tr("pills_mode_reactive")),
            "pills_mode_reactive",
            tip_key="pills_mode_tip",
        )
        self.modes_pills_reactive_btn.setCheckable(True)
        self.modes_pills_reactive_btn.setFixedHeight(28)
        self.modes_pills_reactive_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_reactive_btn.clicked.connect(
            lambda: self.main.set_pills_behavior("reactive")
        )
        beh_row.addWidget(self.modes_pills_reactive_btn, 1)

        self.modes_pills_fixed_btn = _bind_i18n(
            QPushButton(tr("pills_mode_fixed")),
            "pills_mode_fixed",
            tip_key="pills_mode_tip",
        )
        self.modes_pills_fixed_btn.setCheckable(True)
        self.modes_pills_fixed_btn.setFixedHeight(28)
        self.modes_pills_fixed_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_fixed_btn.clicked.connect(
            lambda: self.main.set_pills_behavior("combat_fixed")
        )
        beh_row.addWidget(self.modes_pills_fixed_btn, 1)
        pil_b.addLayout(beh_row)

        self.modes_pills_hold_btn = _bind_i18n(
            QPushButton(tr("pills_hold_on")), tip_key="pills_hold_tip"
        )
        self.modes_pills_hold_btn.setCheckable(True)
        self.modes_pills_hold_btn.setFixedHeight(28)
        self.modes_pills_hold_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_hold_btn.clicked.connect(
            lambda chk: self.main.set_pills_hold_in_combat(chk)
        )
        pil_b.addWidget(self.modes_pills_hold_btn)

        loot_row = QHBoxLayout()
        loot_row.setSpacing(8)
        self.modes_pills_rarity_btn = _bind_i18n(
            QPushButton(tr("pills_rarity_all")), tip_key="pills_rarity_tip"
        )
        self.modes_pills_rarity_btn.setFixedHeight(28)
        self.modes_pills_rarity_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_rarity_btn.setStyleSheet(ctrl_css)
        self.modes_pills_rarity_btn.clicked.connect(self._cycle_pills_min_rarity)
        loot_row.addWidget(self.modes_pills_rarity_btn, 1)

        self.modes_pills_self_btn = _bind_i18n(
            QPushButton(tr("pills_self_ranking_on")), tip_key="pills_self_ranking_tip"
        )
        self.modes_pills_self_btn.setCheckable(True)
        self.modes_pills_self_btn.setFixedHeight(28)
        self.modes_pills_self_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_self_btn.clicked.connect(
            lambda chk: self.main.set_pills_ranking_only_self(chk)
        )
        loot_row.addWidget(self.modes_pills_self_btn, 1)
        pil_b.addLayout(loot_row)

        self.modes_pills_vip_btn = _bind_i18n(
            QPushButton(tr("pills_vip_sound_on")), tip_key="pills_vip_sound_tip"
        )
        self.modes_pills_vip_btn.setCheckable(True)
        self.modes_pills_vip_btn.setFixedHeight(28)
        self.modes_pills_vip_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_vip_btn.clicked.connect(
            lambda chk: self.main.set_pills_vip_sound(chk)
        )
        pil_b.addWidget(self.modes_pills_vip_btn)

        pil_b.addWidget(self._section_kicker("modes_sec_channels"))
        ch_box = QFrame()
        ch_box.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(23, 28, 40, 224), stop:1 rgba(14, 18, 27, 232)); "
            "border: 1px solid #404c60; border-left: 3px solid #48c9e0; border-radius: 6px; }"
        )
        ch_grid = QGridLayout(ch_box)
        ch_grid.setContentsMargins(10, 6, 10, 6)
        ch_grid.setHorizontalSpacing(10)
        ch_grid.setVerticalSpacing(5)
        self._pills_metric_checks: dict[str, QCheckBox] = {}
        for idx, (mkey, i18n_key) in enumerate(
            (
                ("states", "pills_ch_states"),
                ("farm", "pills_ch_farm"),
                ("alerts", "pills_ch_alerts"),
                ("turns", "pills_ch_turns"),
            )
        ):
            cb = _bind_i18n(QCheckBox(tr(i18n_key)), i18n_key)
            cb.setCursor(Qt.PointingHandCursor)
            cb.setStyleSheet(chk_css)
            cb.toggled.connect(
                lambda checked, mk=mkey: self.main.set_pills_metric_enabled(mk, checked)
            )
            self._pills_metric_checks[mkey] = cb
            ch_grid.addWidget(cb, idx, 0)
        pil_b.addWidget(ch_box)

        pil_b.addStretch(1)

        pil_act = QHBoxLayout()
        pil_act.setSpacing(8)
        self.modes_pills_test_btn = _bind_i18n(
            QPushButton(tr("pills_test_btn")),
            "pills_test_btn",
            tip_key="pills_test_tip",
        )
        self.modes_pills_test_btn.setFixedHeight(32)
        self.modes_pills_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_test_btn.setStyleSheet(gold_btn_css)
        self.modes_pills_test_btn.clicked.connect(self.main.trigger_test_pills)
        pil_act.addWidget(self.modes_pills_test_btn, 1)

        self.modes_pills_replay_btn = _bind_i18n(
            QPushButton(tr("pills_replay_btn")),
            "pills_replay_btn",
            tip_key="pills_replay_tip",
        )
        self.modes_pills_replay_btn.setFixedHeight(32)
        self.modes_pills_replay_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_replay_btn.setStyleSheet(ctrl_css)
        self.modes_pills_replay_btn.clicked.connect(self.main.replay_last_pills_summary)
        pil_act.addWidget(self.modes_pills_replay_btn, 1)
        pil_b.addLayout(pil_act)

        # --- CARD (1,0): TEXTOS FLOTANTES, DESTELLOS Y BARRA DE XP ---
        fx_card, fx_b = _make_neo_card("modes_fx_title", "spell")
        fx_b.setContentsMargins(12, 4, 12, 6)
        fx_b.setSpacing(7)
        fx_sub = _bind_i18n(QLabel(tr("modes_fx_sub")), "modes_fx_sub")
        fx_sub.setWordWrap(True)
        fx_sub.setStyleSheet(sub_css)
        fx_b.addWidget(fx_sub)

        fx_b.addWidget(self._section_kicker("modes_sec_deltas"))
        fx_tog_row = QHBoxLayout()
        fx_tog_row.setSpacing(8)
        self.modes_delta_toggle = _bind_i18n(
            QPushButton(tr("delta_overlay_on")), tip_key="delta_overlay_tip"
        )
        self.modes_delta_toggle.setCheckable(True)
        self.modes_delta_toggle.setFixedHeight(32)
        self.modes_delta_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_delta_toggle.clicked.connect(
            lambda chk: self.main.set_delta_overlay_enabled(chk)
        )
        fx_tog_row.addWidget(self.modes_delta_toggle, 1)

        self.modes_flash_toggle = _bind_i18n(
            QPushButton(tr("screen_flash_on")), tip_key="screen_flash_tip"
        )
        self.modes_flash_toggle.setCheckable(True)
        self.modes_flash_toggle.setFixedHeight(32)
        self.modes_flash_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_flash_toggle.clicked.connect(
            lambda chk: self.main.set_screen_flash_enabled(chk)
        )
        fx_tog_row.addWidget(self.modes_flash_toggle, 1)
        fx_b.addLayout(fx_tog_row)

        delta_pos_row = QHBoxLayout()
        delta_pos_row.setSpacing(8)
        self.modes_delta_side_btn = _bind_i18n(
            QPushButton(tr("delta_side_right")), tip_key="delta_side_tip"
        )
        self.modes_delta_side_btn.setFixedHeight(30)
        self.modes_delta_side_btn.setCursor(Qt.PointingHandCursor)
        self.modes_delta_side_btn.setStyleSheet(ctrl_css)
        self.modes_delta_side_btn.clicked.connect(self._toggle_delta_side)
        delta_pos_row.addWidget(self.modes_delta_side_btn, 3)

        self.modes_delta_calib_btn = _bind_i18n(
            QPushButton(tr("delta_calib_btn")),
            "delta_calib_btn",
            tip_key="delta_calib_tip",
        )
        self.modes_delta_calib_btn.setFixedHeight(30)
        self.modes_delta_calib_btn.setCursor(Qt.PointingHandCursor)
        self.modes_delta_calib_btn.setStyleSheet(ctrl_css)
        self.modes_delta_calib_btn.clicked.connect(self.main.toggle_delta_overlay_calibrate)
        delta_pos_row.addWidget(self.modes_delta_calib_btn, 2)

        self.modes_delta_reset_btn = _bind_i18n(
            QPushButton(tr("delta_reset_btn")),
            "delta_reset_btn",
            tip_key="delta_reset_tip",
        )
        self.modes_delta_reset_btn.setFixedHeight(30)
        self.modes_delta_reset_btn.setCursor(Qt.PointingHandCursor)
        self.modes_delta_reset_btn.setStyleSheet(ctrl_css)
        self.modes_delta_reset_btn.clicked.connect(self.main.reset_delta_overlay_positions)
        delta_pos_row.addWidget(self.modes_delta_reset_btn, 2)
        fx_b.addLayout(delta_pos_row)

        self.modes_delta_test_btn = _bind_i18n(
            QPushButton(tr("delta_test_btn")), "delta_test_btn"
        )
        self.modes_delta_test_btn.setFixedHeight(30)
        self.modes_delta_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_delta_test_btn.setStyleSheet(gold_btn_css)
        self.modes_delta_test_btn.clicked.connect(self.main.trigger_test_delta_overlay)
        fx_b.addWidget(self.modes_delta_test_btn)

        fx_b.addWidget(self._section_kicker("modes_sec_xp_bar"))
        xp_row = QHBoxLayout()
        xp_row.setSpacing(8)
        self.modes_xp_banner_toggle = _bind_i18n(
            QPushButton(tr("xp_banner_on")), tip_key="xp_banner_tip"
        )
        self.modes_xp_banner_toggle.setCheckable(True)
        self.modes_xp_banner_toggle.setFixedHeight(32)
        self.modes_xp_banner_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_xp_banner_toggle.clicked.connect(
            lambda chk: self.main.set_xp_banner_enabled(chk)
        )
        xp_row.addWidget(self.modes_xp_banner_toggle, 3)

        self.modes_xp_banner_test_btn = _bind_i18n(
            QPushButton(tr("xp_banner_test_btn")), "xp_banner_test_btn"
        )
        self.modes_xp_banner_test_btn.setFixedHeight(32)
        self.modes_xp_banner_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_xp_banner_test_btn.setStyleSheet(gold_btn_css)
        self.modes_xp_banner_test_btn.clicked.connect(self.main.trigger_test_xp_banner)
        xp_row.addWidget(self.modes_xp_banner_test_btn, 2)
        fx_b.addLayout(xp_row)

        fx_b.addWidget(self._section_kicker("modes_sec_class_vfx"))
        self.modes_class_vfx_toggle = _bind_i18n(
            QPushButton(tr("class_vfx_on")), tip_key="class_vfx_tip"
        )
        self.modes_class_vfx_toggle.setCheckable(True)
        self.modes_class_vfx_toggle.setFixedHeight(32)
        self.modes_class_vfx_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_class_vfx_toggle.clicked.connect(
            lambda chk: self.main.set_class_vfx_enabled(chk)
        )
        fx_b.addWidget(self.modes_class_vfx_toggle)

        cls_vfx_row = QHBoxLayout()
        cls_vfx_row.setSpacing(8)
        self.modes_class_vfx_combo = QComboBox()
        self.modes_class_vfx_combo.setFixedHeight(30)
        self.modes_class_vfx_combo.setCursor(Qt.PointingHandCursor)
        self.modes_class_vfx_combo.setStyleSheet(combo_css)
        for v_key, v_lbl in preview_choices_for_ui():
            self.modes_class_vfx_combo.addItem(v_lbl, v_key)
        cls_vfx_row.addWidget(self.modes_class_vfx_combo, 3)

        self.modes_class_vfx_test_btn = _bind_i18n(
            QPushButton(tr("class_vfx_test_btn")), "class_vfx_test_btn", tip_key="class_vfx_tip"
        )
        self.modes_class_vfx_test_btn.setFixedHeight(30)
        self.modes_class_vfx_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_class_vfx_test_btn.setStyleSheet(gold_btn_css)
        self.modes_class_vfx_test_btn.clicked.connect(
            lambda: self.main.trigger_test_class_vfx(
                str(self.modes_class_vfx_combo.currentData() or "auto")
            )
        )
        cls_vfx_row.addWidget(self.modes_class_vfx_test_btn, 2)
        fx_b.addLayout(cls_vfx_row)
        fx_b.addStretch(1)

        # --- CARD (1,1): TIMELINE DE COMBATE (IN-GAME) ---
        tl_card, tl_b = _make_neo_card("modes_sec_timeline", "history")
        tl_b.setContentsMargins(12, 4, 12, 6)
        tl_b.setSpacing(7)
        tl_sub = _bind_i18n(QLabel(tr("timeline_overlay_tip")), "timeline_overlay_tip")
        tl_sub.setWordWrap(True)
        tl_sub.setStyleSheet(sub_css)
        tl_b.addWidget(tl_sub)

        self.modes_timeline_toggle = _bind_i18n(
            QPushButton(tr("timeline_overlay_on")), tip_key="timeline_overlay_tip"
        )
        self.modes_timeline_toggle.setCheckable(True)
        self.modes_timeline_toggle.setFixedHeight(32)
        self.modes_timeline_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_timeline_toggle.clicked.connect(
            lambda chk: self.main.set_timeline_overlay_enabled(chk)
        )
        tl_b.addWidget(self.modes_timeline_toggle)

        tl_pos_row = QHBoxLayout()
        tl_pos_row.setSpacing(8)
        self.modes_timeline_calib_btn = _bind_i18n(
            QPushButton(tr("timeline_calib_btn")),
            "timeline_calib_btn",
            tip_key="timeline_overlay_tip",
        )
        self.modes_timeline_calib_btn.setFixedHeight(30)
        self.modes_timeline_calib_btn.setCursor(Qt.PointingHandCursor)
        self.modes_timeline_calib_btn.setStyleSheet(ctrl_css)
        self.modes_timeline_calib_btn.clicked.connect(self.main.toggle_timeline_overlay_calibrate)
        tl_pos_row.addWidget(self.modes_timeline_calib_btn, 3)

        self.modes_timeline_reset_btn = _bind_i18n(
            QPushButton(tr("delta_reset_btn")),
            "delta_reset_btn",
            tip_key="delta_reset_tip",
        )
        self.modes_timeline_reset_btn.setFixedHeight(30)
        self.modes_timeline_reset_btn.setCursor(Qt.PointingHandCursor)
        self.modes_timeline_reset_btn.setStyleSheet(ctrl_css)
        self.modes_timeline_reset_btn.clicked.connect(self.main.reset_timeline_overlay_position)
        tl_pos_row.addWidget(self.modes_timeline_reset_btn, 2)
        tl_b.addLayout(tl_pos_row)

        tl_b.addStretch(1)

        self.modes_timeline_test_btn = _bind_i18n(
            QPushButton(tr("timeline_test_btn")), "timeline_test_btn"
        )
        self.modes_timeline_test_btn.setFixedHeight(32)
        self.modes_timeline_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_timeline_test_btn.setStyleSheet(gold_btn_css)
        self.modes_timeline_test_btn.clicked.connect(self.main.trigger_test_timeline_overlay)
        tl_b.addWidget(self.modes_timeline_test_btn)

        grid.addWidget(nar_card, 0, 0)
        grid.addWidget(pil_card, 0, 1)
        grid.addWidget(fx_card, 1, 0)
        grid.addWidget(tl_card, 1, 1)
        sb_lay.addLayout(grid)

        # --- FULL-WIDTH BOTTOM CARD: PÍLDORAS RÁPIDAS IN-GAME (3 spacious horizontal tiles) ---
        from hud_shortcuts import DEFAULT_HUD_HOTKEYS, HUD_ANCHORS

        sc_card, sc_b = _make_neo_card("hud_sc_section", "compass")
        sc_b.setContentsMargins(12, 4, 12, 8)
        sc_b.setSpacing(7)
        sc_sub = _bind_i18n(QLabel(tr("hud_sc_sub")), "hud_sc_sub")
        sc_sub.setWordWrap(True)
        sc_sub.setStyleSheet(sub_css)
        sc_b.addWidget(sc_sub)

        self._hud_sc_controls: dict[str, tuple[QCheckBox, QComboBox, QKeySequenceEdit]] = {}
        combo_sc_css = (
            "QComboBox { background: #181c24; color: #f4ead2; border: 1px solid #485264; "
            "border-radius: 4px; padding: 3px 8px; font-size: 10px; }"
            "QComboBox:hover { border-color: #f6dc7e; }"
            "QComboBox QAbstractItemView { background: #151922; color: #f4ead2; "
            "selection-background-color: #26394e; border: 1px solid #5a503a; }"
        )
        hk_edit_css = (
            "QKeySequenceEdit, QKeySequenceEdit QLineEdit { background: #121722; color: #8fd0da; "
            "border: 1px solid #355066; border-radius: 4px; padding: 2px 6px; font-size: 10px; font-weight: bold; }"
            "QKeySequenceEdit:focus { border-color: #f6dc7e; color: #fff4d2; }"
        )
        chk_sc_css = (
            "QCheckBox { color: #efe6d4; font-size: 10px; font-weight: bold; background: transparent; spacing: 6px; }"
            "QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; "
            "border: 1px solid #566273; background: #141820; }"
            "QCheckBox::indicator:checked { background: #b89646; border-color: #f6dc7e; }"
        )
        sc_tiles = QHBoxLayout()
        sc_tiles.setContentsMargins(0, 0, 0, 0)
        sc_tiles.setSpacing(10)
        for kind, lbl_key in (
            ("notes", "hud_sc_notes_lbl"),
            ("farm", "hud_sc_farm_lbl"),
            ("dungeon", "hud_sc_dungeon_lbl"),
        ):
            col_f = QFrame()
            col_f.setStyleSheet(
                "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(24, 30, 42, 225), stop:1 rgba(14, 18, 26, 236)); "
                "border: 1px solid #424f64; border-left: 3px solid #f6dc7e; border-radius: 6px; }"
            )
            cl = QVBoxLayout(col_f)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(7)
            cb = _bind_i18n(QCheckBox(tr(lbl_key)), lbl_key)
            cb.setCursor(Qt.PointingHandCursor)
            cb.setStyleSheet(chk_sc_css)

            sub_r = QHBoxLayout()
            sub_r.setContentsMargins(0, 0, 0, 0)
            sub_r.setSpacing(6)
            cmb = QComboBox()
            cmb.setFixedHeight(28)
            cmb.setCursor(Qt.PointingHandCursor)
            cmb.setStyleSheet(combo_sc_css)
            for ak, a_lbl_k in HUD_ANCHORS:
                cmb.addItem(tr(a_lbl_k), ak)

            hk_ed = QKeySequenceEdit(QKeySequence(DEFAULT_HUD_HOTKEYS[kind]))
            hk_ed.setFixedHeight(28)
            hk_ed.setFixedWidth(104)
            hk_ed.setStyleSheet(hk_edit_css)
            hk_ed.editingFinished.connect(
                lambda k=kind, ed=hk_ed: self.main.set_hud_shortcut(
                    k, hotkey=ed.keySequence().toString(QKeySequence.PortableText)
                )
            )
            cb.toggled.connect(lambda v, k=kind: self.main.set_hud_shortcut(k, visible=v))
            cmb.currentIndexChanged.connect(
                lambda _i, k=kind, c=cmb: self.main.set_hud_shortcut(
                    k, anchor=str(c.currentData() or "top_right")
                )
            )
            sub_r.addWidget(cmb, 1)
            sub_r.addWidget(hk_ed)
            cl.addWidget(cb)
            cl.addLayout(sub_r)
            sc_tiles.addWidget(col_f, 1)
            self._hud_sc_controls[kind] = (cb, cmb, hk_ed)
        sc_b.addLayout(sc_tiles)
        sb_lay.addWidget(sc_card)
        sb_lay.addStretch(1)

        outer.addWidget(_wrap_scroll_page(scroll_body), 1)
        return page

    def _build_settings_page(self) -> QWidget:
        """Spacious scroll-safe 2x2 Settings center: System, Appearance & Profiles, Privacy, Data & Legal."""
        scroll_body = QWidget()
        scroll_body.setStyleSheet("background: transparent;")
        grid = QGridLayout(scroll_body)
        grid.setContentsMargins(0, 0, 6, 8)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        sub_css = "color: #b7bec7; font-size: 10px; background: transparent; border: none;"
        hint_css = "color: #8f9ba6; font-size: 9.5px; background: transparent; border: none;"
        ctrl_css = _SMASH_BTN_NEUTRAL
        gold_btn_css = _WAKFU_BTN_HERO_GOLD
        combo_cfg_css = (
            "QComboBox { background: #181c24; color: #f4ead2; border: 1px solid #485264; "
            "border-radius: 4px; padding: 3px 10px; font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #f6dc7e; }"
            "QComboBox QAbstractItemView { background: #151922; color: #f4ead2; "
            "selection-background-color: #26394e; border: 1px solid #5a503a; }"
        )
        chk_css = (
            "QCheckBox { color: #e9e3d5; font-size: 10px; spacing: 7px; background: transparent; }"
            "QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; "
            "border: 1px solid #5b5546; background: #181c22; }"
            "QCheckBox::indicator:checked { "
            "background: qradialgradient(cx:0.5, cy:0.5, radius:0.46, fx:0.5, fy:0.5, "
            "stop:0 #f6e7ad, stop:0.55 #5fc9b2, stop:0.68 #1c282b, stop:1 #1c282b); "
            "border: 1px solid #7ee0c8; }"
            "QCheckBox::indicator:hover { border-color: #e8d189; }"
        )

        # --- CARD (0,0): SISTEMA, ARRANQUE Y RUTAS ---
        sys_card, sys_b = _make_neo_card("cfg_sec_system", "cog")
        sys_b.setContentsMargins(12, 4, 12, 8)
        sys_b.setSpacing(8)
        sys_sub = _bind_i18n(QLabel(tr("cfg_system_sub")), "cfg_system_sub")
        sys_sub.setWordWrap(True)
        sys_sub.setStyleSheet(sub_css)
        sys_b.addWidget(sys_sub)

        self.cfg_startup_chk = _bind_i18n(
            QCheckBox(tr("cfg_start_with_windows")),
            "cfg_start_with_windows",
            tip_key="cfg_start_with_windows_tip",
        )
        self.cfg_startup_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_startup_chk.setStyleSheet(chk_css)
        self.cfg_startup_chk.toggled.connect(self._on_startup_toggled)
        sys_b.addWidget(self.cfg_startup_chk)

        self.cfg_hotkeys_chk = _bind_i18n(
            QCheckBox(tr("cfg_global_hotkeys")),
            "cfg_global_hotkeys",
            tip_key="cfg_global_hotkeys_tip",
        )
        self.cfg_hotkeys_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_hotkeys_chk.setStyleSheet(chk_css)
        self.cfg_hotkeys_chk.toggled.connect(self.main.set_global_hotkeys)
        sys_b.addWidget(self.cfg_hotkeys_chk)

        sys_b.addWidget(self._section_kicker("cfg_close_behavior_lbl"))
        self.cfg_close_behavior_combo = QComboBox()
        self.cfg_close_behavior_combo.setFixedHeight(30)
        self.cfg_close_behavior_combo.setCursor(Qt.PointingHandCursor)
        self.cfg_close_behavior_combo.setStyleSheet(combo_cfg_css)
        self.cfg_close_behavior_combo.addItem(tr("cfg_close_ask"), "ask")
        self.cfg_close_behavior_combo.addItem(tr("cfg_close_tray"), "tray")
        self.cfg_close_behavior_combo.addItem(tr("cfg_close_quit"), "quit")
        self.cfg_close_behavior_combo.currentIndexChanged.connect(self._on_close_behavior_changed)
        sys_b.addWidget(self.cfg_close_behavior_combo)

        close_hint = _bind_i18n(QLabel(tr("cfg_close_behavior_desc")), "cfg_close_behavior_desc")
        close_hint.setWordWrap(True)
        close_hint.setStyleSheet(hint_css)
        sys_b.addWidget(close_hint)

        sys_b.addWidget(self._section_kicker("cfg_volume_lbl"))
        vol_row = QHBoxLayout()
        vol_row.setSpacing(10)
        self.cfg_volume_slider = QSlider(Qt.Horizontal)
        self.cfg_volume_slider.setFixedHeight(22)
        self.cfg_volume_slider.setRange(0, 100)
        self.cfg_volume_slider.setValue(int(round(float(self.main.cfg.get("volume", 0.45)) * 100)))
        self.cfg_volume_slider.setStyleSheet(
            "QSlider::groove:horizontal { height: 6px; background: #262c35; border-radius: 3px; }"
            "QSlider::sub-page:horizontal { background: #5fc9b2; border-radius: 3px; }"
            "QSlider::handle:horizontal { width: 14px; margin: -4px 0; border-radius: 7px; "
            "background: #e8d189; border: 1px solid #594b2e; }"
        )
        self.cfg_volume_slider.valueChanged.connect(self._on_volume_slider_changed)
        vol_row.addWidget(self.cfg_volume_slider, 1)
        self.cfg_volume_val_lbl = QLabel(f"{self.cfg_volume_slider.value()}%")
        self.cfg_volume_val_lbl.setFixedWidth(36)
        self.cfg_volume_val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.cfg_volume_val_lbl.setStyleSheet(
            "color: #f4e2a4; font-size: 10.5px; font-weight: bold; background: transparent; border: none;"
        )
        vol_row.addWidget(self.cfg_volume_val_lbl)
        sys_b.addLayout(vol_row)

        sys_b.addWidget(self._section_kicker("cfg_voice_lang_lbl"))
        vlang_row = QHBoxLayout()
        vlang_row.setSpacing(8)
        self.cfg_voice_lang_combo = _bind_i18n(QComboBox(), tip_key="cfg_voice_lang_tip")
        self.cfg_voice_lang_combo.setFixedHeight(30)
        self.cfg_voice_lang_combo.setCursor(Qt.PointingHandCursor)
        self.cfg_voice_lang_combo.setStyleSheet(combo_cfg_css)
        for vcode in VOICE_LANG_ORDER:
            fpm = load_lang_flag_qpixmap(vcode, 16, 11)
            if fpm is not None and not fpm.isNull():
                self.cfg_voice_lang_combo.addItem(QIcon(fpm), tr(f"voice_lang_{vcode}"), vcode)
            else:
                self.cfg_voice_lang_combo.addItem(tr(f"voice_lang_{vcode}"), vcode)
        self.cfg_voice_lang_combo.currentIndexChanged.connect(self._on_voice_lang_changed)
        vlang_row.addWidget(self.cfg_voice_lang_combo, 1)

        self.cfg_voice_test_btn = _bind_i18n(
            QPushButton(tr("cfg_voice_test_btn")),
            "cfg_voice_test_btn",
            tip_key="cfg_voice_lang_tip",
        )
        self.cfg_voice_test_btn.setFixedHeight(30)
        self.cfg_voice_test_btn.setCursor(Qt.PointingHandCursor)
        self.cfg_voice_test_btn.setStyleSheet(gold_btn_css)
        self.cfg_voice_test_btn.clicked.connect(self.main.trigger_test_narration)
        vlang_row.addWidget(self.cfg_voice_test_btn, 0)
        sys_b.addLayout(vlang_row)

        vlang_hint = _bind_i18n(QLabel(tr("cfg_voice_lang_desc")), "cfg_voice_lang_desc")
        vlang_hint.setWordWrap(True)
        vlang_hint.setStyleSheet(hint_css)
        sys_b.addWidget(vlang_hint)

        sys_b.addWidget(self._section_kicker("cfg_wakfu_paths_lbl"))
        self.cfg_wakfu_dir_btn = _bind_i18n(
            QPushButton(tr("tool_wakfu_dir")), "tool_wakfu_dir", tip_key="cfg_wakfu_dir_desc"
        )
        self.cfg_wakfu_dir_btn.setFixedHeight(30)
        self.cfg_wakfu_dir_btn.setCursor(Qt.PointingHandCursor)
        self.cfg_wakfu_dir_btn.setStyleSheet(ctrl_css)
        self.cfg_wakfu_dir_btn.clicked.connect(lambda: self.main._pick_wakfu_dir(self))
        sys_b.addWidget(self.cfg_wakfu_dir_btn)

        wakfu_hint = _bind_i18n(QLabel(tr("cfg_wakfu_dir_desc")), "cfg_wakfu_dir_desc")
        wakfu_hint.setWordWrap(True)
        wakfu_hint.setStyleSheet(hint_css)
        sys_b.addWidget(wakfu_hint)

        self.cfg_wakfu_dir_lbl = QLabel("")
        self.cfg_wakfu_dir_lbl.setWordWrap(True)
        self.cfg_wakfu_dir_lbl.setStyleSheet(
            "color: #9ba8b4; font-size: 9.5px; background: rgba(18, 21, 27, 185); "
            "border: 1px solid #303741; border-radius: 4px; padding: 6px 8px;"
        )
        sys_b.addWidget(self.cfg_wakfu_dir_lbl)
        sys_b.addStretch(1)

        # --- CARD (0,1): APARIENCIA, SKINS Y PERFILES DE ACTIVIDAD ---
        app_card, app_b = _make_neo_card("cfg_sec_appearance", "trophy")
        app_b.setContentsMargins(12, 4, 12, 8)
        app_b.setSpacing(7)
        app_b.addWidget(self._section_kicker("cfg_appearance_lbl"))

        dofus_card = _bind_i18n(QPushButton(), tip_key="cfg_dofus_desc")
        dofus_card.setCursor(Qt.PointingHandCursor)
        dofus_card.setFixedHeight(42)
        dofus_card.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(56, 48, 32, 232), stop:1 rgba(24, 28, 36, 238)); "
            "border: 1px solid #8a784c; border-left: 3px solid #fae492; "
            "border-radius: 6px; padding: 4px 10px; text-align: left; }"
            "QPushButton:hover { background: rgba(78, 66, 42, 242); border-color: #fae492; }"
        )
        dofus_card.clicked.connect(self.main._open_dofus_picker)
        dc_row = QHBoxLayout(dofus_card)
        dc_row.setContentsMargins(8, 2, 8, 2)
        dc_row.setSpacing(8)
        self._rail_dofus_ico = QLabel()
        self._rail_dofus_ico.setFixedSize(22, 22)
        self._rail_dofus_ico.setStyleSheet("background: transparent; border: none;")
        dc_row.addWidget(self._rail_dofus_ico)
        self.ribbon_dofus_lbl = QLabel(dofus_label("emeraude"))
        self.ribbon_dofus_lbl.setStyleSheet(
            "color: #f4e2a4; font-size: 10.5px; font-weight: bold; background: transparent; border: none;"
        )
        dc_row.addWidget(self.ribbon_dofus_lbl, 1)
        app_b.addWidget(dofus_card)

        dofus_hint = _bind_i18n(QLabel(tr("cfg_dofus_desc")), "cfg_dofus_desc")
        dofus_hint.setWordWrap(True)
        dofus_hint.setStyleSheet(hint_css)
        app_b.addWidget(dofus_hint)

        from skins import SKIN_ORDER, get_skin

        app_b.addWidget(self._section_kicker("cfg_skin_lbl"))
        self.cfg_skin_combo = QComboBox()
        self.cfg_skin_combo.setFixedHeight(30)
        self.cfg_skin_combo.setCursor(Qt.PointingHandCursor)
        self.cfg_skin_combo.setStyleSheet(combo_cfg_css)
        _cur_skin = str(self.main.cfg.get("app_skin", "default"))
        for _sk in SKIN_ORDER:
            _spec = get_skin(_sk)
            self.cfg_skin_combo.addItem(tr(str(_spec.get("label_key", _sk))), _sk)
            if _sk == _cur_skin:
                self.cfg_skin_combo.setCurrentIndex(self.cfg_skin_combo.count() - 1)
        self.cfg_skin_combo.currentIndexChanged.connect(self._on_skin_changed)
        app_b.addWidget(self.cfg_skin_combo)

        skin_hint = _bind_i18n(QLabel(tr("cfg_skin_desc")), "cfg_skin_desc")
        skin_hint.setWordWrap(True)
        skin_hint.setStyleSheet(hint_css)
        app_b.addWidget(skin_hint)

        self.cfg_monster_cdn_chk = _bind_i18n(
            QCheckBox(tr("cfg_monster_cdn")),
            "cfg_monster_cdn",
            tip_key="cfg_monster_cdn_tip",
        )
        self.cfg_monster_cdn_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_monster_cdn_chk.setStyleSheet(chk_css)
        self.cfg_monster_cdn_chk.setChecked(bool(self.main.cfg.get("monster_cdn_portraits", True)))
        self.cfg_monster_cdn_chk.toggled.connect(self.main.set_monster_cdn_portraits)
        app_b.addWidget(self.cfg_monster_cdn_chk)

        app_b.addWidget(self._section_kicker("cfg_profiles_lbl"))
        prof_grid = QGridLayout()
        prof_grid.setHorizontalSpacing(8)
        prof_grid.setVerticalSpacing(6)
        self._profile_btns: dict[str, QPushButton] = {}
        for p_idx, (pkey, plbl) in enumerate(
            (
                ("combat", "prof_combat"),
                ("dungeon", "prof_dungeon"),
                ("farm", "prof_farm"),
                ("chill", "prof_chill"),
            )
        ):
            pb = _bind_i18n(QPushButton(tr(plbl)), plbl)
            pb.setFixedHeight(30)
            pb.setCursor(Qt.PointingHandCursor)
            pb.setStyleSheet(ctrl_css)
            pb.clicked.connect(lambda _c=False, k=pkey: self.main.apply_activity_profile(k))
            self._profile_btns[pkey] = pb
            prof_grid.addWidget(pb, p_idx // 2, p_idx % 2)
        app_b.addLayout(prof_grid)

        prof_save_btn = _bind_i18n(QPushButton(tr("prof_save_btn")), "prof_save_btn")
        prof_save_btn.setFixedHeight(30)
        prof_save_btn.setCursor(Qt.PointingHandCursor)
        prof_save_btn.setStyleSheet(ctrl_css)
        prof_save_btn.clicked.connect(
            lambda: self.main.save_activity_profile(
                str(self.main.cfg.get("active_activity_profile") or "combat"), self
            )
        )
        app_b.addWidget(prof_save_btn)

        prof_hint = _bind_i18n(QLabel(tr("cfg_profiles_desc")), "cfg_profiles_desc")
        prof_hint.setWordWrap(True)
        prof_hint.setStyleSheet(hint_css)
        app_b.addWidget(prof_hint)
        app_b.addStretch(1)

        # --- CARD (1,0): FILTRO UNIVERSAL DE EFECTOS Y PRIVACIDAD ---
        priv_card, priv_b = _make_neo_card("cfg_sec_privacy", "spell")
        priv_b.setContentsMargins(12, 4, 12, 8)
        priv_b.setSpacing(8)
        priv_sub = _bind_i18n(QLabel(tr("cfg_privacy_sub")), "cfg_privacy_sub")
        priv_sub.setWordWrap(True)
        priv_sub.setStyleSheet(sub_css)
        priv_b.addWidget(priv_sub)

        self.cfg_universal_self_btn = _bind_i18n(
            QPushButton(tr("only_self_all_off")), tip_key="only_self_universal_tip"
        )
        self.cfg_universal_self_btn.setFixedHeight(34)
        self.cfg_universal_self_btn.setCursor(Qt.PointingHandCursor)
        self.cfg_universal_self_btn.clicked.connect(self._toggle_universal_only_self)
        priv_b.addWidget(self.cfg_universal_self_btn)

        priv_b.addWidget(self._section_kicker("cfg_individual_filters_lbl"))
        ind_box = QFrame()
        ind_box.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(23, 28, 40, 224), stop:1 rgba(14, 18, 27, 232)); "
            "border: 1px solid #404c60; border-left: 3px solid #48c9e0; border-radius: 6px; }"
        )
        ind_lay = QVBoxLayout(ind_box)
        ind_lay.setContentsMargins(10, 9, 10, 9)
        ind_lay.setSpacing(8)

        self.cfg_ind_narrator_chk = _bind_i18n(
            QCheckBox(tr("cfg_ind_narrator_self")),
            "cfg_ind_narrator_self",
            tip_key="narrator_self_tip",
        )
        self.cfg_ind_narrator_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_ind_narrator_chk.setStyleSheet(chk_css)
        self.cfg_ind_narrator_chk.toggled.connect(self.main.set_narrator_only_self)
        ind_lay.addWidget(self.cfg_ind_narrator_chk)

        self.cfg_ind_pills_chk = _bind_i18n(
            QCheckBox(tr("cfg_ind_pills_self")),
            "cfg_ind_pills_self",
            tip_key="pills_self_ranking_tip",
        )
        self.cfg_ind_pills_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_ind_pills_chk.setStyleSheet(chk_css)
        self.cfg_ind_pills_chk.toggled.connect(self.main.set_pills_ranking_only_self)
        ind_lay.addWidget(self.cfg_ind_pills_chk)

        self.cfg_ind_states_chk = _bind_i18n(
            QCheckBox(tr("cfg_ind_states_self")),
            "cfg_ind_states_self",
            tip_key="cfg_ind_states_self_tip",
        )
        self.cfg_ind_states_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_ind_states_chk.setStyleSheet(chk_css)
        self.cfg_ind_states_chk.toggled.connect(self.main.set_states_only_self)
        ind_lay.addWidget(self.cfg_ind_states_chk)
        priv_b.addWidget(ind_box)

        self.cfg_hide_name_chk = _bind_i18n(
            QCheckBox(tr("cfg_hide_name")), "cfg_hide_name", tip_key="cfg_hide_name_tip"
        )
        self.cfg_hide_name_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_hide_name_chk.setStyleSheet(chk_css)
        self.cfg_hide_name_chk.setChecked(bool(self.main.cfg.get("hide_player_name", False)))
        self.cfg_hide_name_chk.toggled.connect(self.main.set_hide_player_name)
        priv_b.addWidget(self.cfg_hide_name_chk)

        hide_name_hint = _bind_i18n(QLabel(tr("cfg_hide_name_tip")), "cfg_hide_name_tip")
        hide_name_hint.setWordWrap(True)
        hide_name_hint.setStyleSheet(hint_css)
        priv_b.addWidget(hide_name_hint)

        priv_b.addWidget(self._section_kicker("cfg_hud_visibility_lbl"))
        self.cfg_focus_chk = _bind_i18n(
            QCheckBox(tr("pills_focus_on")), "pills_focus_on", tip_key="pills_focus_tip"
        )
        self.cfg_focus_chk.setCursor(Qt.PointingHandCursor)
        self.cfg_focus_chk.setStyleSheet(chk_css)
        self.cfg_focus_chk.toggled.connect(self.main.set_pills_only_when_wakfu_focused)
        priv_b.addWidget(self.cfg_focus_chk)

        tip_lbl = _bind_i18n(QLabel(tr("hub_wakfu_hide_tip")), "hub_wakfu_hide_tip")
        tip_lbl.setWordWrap(True)
        tip_lbl.setStyleSheet(
            "color: #c5baa0; font-size: 9.5px; background: rgba(38, 36, 30, 175); "
            "border: 1px solid #4c4538; border-radius: 4px; padding: 7px 9px;"
        )
        priv_b.addWidget(tip_lbl)
        priv_b.addStretch(1)

        # --- CARD (1,1): DATOS, AYUDA Y LEGAL ---
        dat_card, dat_b = _make_neo_card("cfg_sec_data_legal", "book")
        dat_b.setContentsMargins(12, 4, 12, 8)
        dat_b.setSpacing(8)
        util_grid = QGridLayout()
        util_grid.setHorizontalSpacing(8)
        util_grid.setVerticalSpacing(6)
        for idx, (lbl_key, tip_k, ico, cb) in enumerate(
            (
                ("tool_json", "cfg_tool_json_desc", "book", self.main._export_json),
                ("tool_csv", "cfg_tool_csv_desc", "collect", self.main._export_csv),
                ("tool_backup_zip", "tool_backup_zip_tip", "collect", lambda: self.main._export_backup_zip(self)),
                ("tool_restore_zip", "tool_restore_zip_tip", "history", lambda: self.main._import_backup_zip(self)),
                ("btn_clear_history", "cfg_clear_history_desc", "history", lambda: self.main._open_clear_history_dialog(self)),
                ("tool_alerts_cfg", "cfg_alerts_desc", "bell", self.main._open_alert_config),
            )
        ):
            ub = _bind_i18n(QPushButton(tr(lbl_key)), lbl_key, tip_key=tip_k)
            ub.setFixedHeight(30)
            ub.setCursor(Qt.PointingHandCursor)
            ub.setStyleSheet(ctrl_css)
            upm = load_game_qpixmap(ico, 12, "#dfd6c1")
            if upm is not None and not upm.isNull():
                ub.setIcon(QIcon(upm))
                ub.setIconSize(upm.size())
            ub.clicked.connect(cb)
            util_grid.addWidget(ub, idx // 2, idx % 2)
        dat_b.addLayout(util_grid)

        util_hint = _bind_i18n(QLabel(tr("cfg_tools_summary_desc")), "cfg_tools_summary_desc")
        util_hint.setWordWrap(True)
        util_hint.setStyleSheet(hint_css)
        dat_b.addWidget(util_hint)

        self.modes_replay_tutorial_btn = _bind_i18n(
            QPushButton(tr("tut_replay_btn")),
            "tut_replay_btn",
            tip_key="tut_replay_tip",
        )
        self.modes_replay_tutorial_btn.setFixedHeight(32)
        self.modes_replay_tutorial_btn.setCursor(Qt.PointingHandCursor)
        self.modes_replay_tutorial_btn.setStyleSheet(gold_btn_css)
        self.modes_replay_tutorial_btn.clicked.connect(self.start_tutorial)
        dat_b.addWidget(self.modes_replay_tutorial_btn)

        tut_hint = _bind_i18n(QLabel(tr("tut_replay_tip")), "tut_replay_tip")
        tut_hint.setWordWrap(True)
        tut_hint.setStyleSheet(hint_css)
        dat_b.addWidget(tut_hint)

        ver_row = QHBoxLayout()
        ver_row.setSpacing(8)
        self.cfg_check_updates_btn = _bind_i18n(
            QPushButton(tr("btn_check_updates")), "btn_check_updates", tip_key="cfg_updates_desc"
        )
        self.cfg_check_updates_btn.setFixedHeight(30)
        self.cfg_check_updates_btn.setCursor(Qt.PointingHandCursor)
        self.cfg_check_updates_btn.setStyleSheet(ctrl_css)
        self.cfg_check_updates_btn.clicked.connect(lambda: self.main.check_for_updates(self))
        ver_row.addWidget(self.cfg_check_updates_btn, 1)
        v_badge = QLabel(f"v{APP_VERSION}")
        v_badge.setAlignment(Qt.AlignCenter)
        v_badge.setFixedSize(58, 30)
        v_badge.setStyleSheet(
            "color: #a8d4ce; font-size: 10px; font-weight: bold; "
            "background: rgba(34, 58, 60, 195); border: 1px solid #4d8a86; border-radius: 4px;"
        )
        ver_row.addWidget(v_badge)
        dat_b.addLayout(ver_row)

        upd_hint = _bind_i18n(QLabel(tr("cfg_updates_desc")), "cfg_updates_desc")
        upd_hint.setWordWrap(True)
        upd_hint.setStyleSheet(hint_css)
        dat_b.addWidget(upd_hint)

        dat_b.addStretch(1)

        leg_main = _bind_i18n(
            QPushButton(tr("legal_btn_krosmolens")), "legal_btn_krosmolens", tip_key="cfg_legal_desc"
        )
        leg_main.setFixedHeight(30)
        leg_main.setCursor(Qt.PointingHandCursor)
        leg_main.setStyleSheet(ctrl_css)
        leg_main.clicked.connect(lambda: self.main.open_legal_dialog(self))
        dat_b.addWidget(leg_main)

        leg_row = QHBoxLayout()
        leg_row.setSpacing(8)
        for key, url_key, tip_k, attr_nm in (
            ("legal_btn_wakfu_cgu", "wakfu_cgu", "cfg_wakfu_cgu_desc", "wakfu_cgu_dash_btn"),
            ("legal_btn_ankama_cgu", "ankama_cgu", "cfg_ankama_cgu_desc", "ankama_cgu_dash_btn"),
        ):
            lb = _bind_i18n(QPushButton(tr(key)), key, tip_key=tip_k)
            lb.setFixedHeight(30)
            lb.setCursor(Qt.PointingHandCursor)
            lb.setStyleSheet(ctrl_css)
            lb.clicked.connect(
                lambda _c=False, uk=url_key: open_external_url(get_official_legal_urls()[uk])
            )
            setattr(self, attr_nm, lb)
            leg_row.addWidget(lb, 1)
        dat_b.addLayout(leg_row)

        grid.addWidget(sys_card, 0, 0)
        grid.addWidget(app_card, 0, 1)
        grid.addWidget(priv_card, 1, 0)
        grid.addWidget(dat_card, 1, 1)
        return _wrap_scroll_page(scroll_body)

    def _toggle_universal_only_self(self) -> None:
        cur = self.main.universal_only_self_state()
        self.main.set_universal_only_self(cur != "all")

    def _on_startup_toggled(self, checked: bool) -> None:
        self.main.set_start_with_windows(checked)

    def _on_close_behavior_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        mode = str(self.cfg_close_behavior_combo.itemData(combo_idx) or "ask")
        self.main.set_close_behavior(mode)

    def _on_volume_slider_changed(self, value: int) -> None:
        self.cfg_volume_val_lbl.setText(f"{int(value)}%")
        self.main.set_volume(float(value) / 100.0)

    def _on_voice_lang_changed(self, combo_idx: int) -> None:
        if combo_idx < 0 or not hasattr(self, "cfg_voice_lang_combo"):
            return
        vcode = str(self.cfg_voice_lang_combo.itemData(combo_idx) or "es")
        self.main.set_narrator_voice_lang(vcode)

    def _on_skin_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        skin_key = str(self.cfg_skin_combo.itemData(combo_idx) or "default")
        self.main.set_app_skin(skin_key)

    def _on_modes_narrator_screen_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        data = self.modes_narrator_screen_combo.itemData(combo_idx)
        idx = int(data) if data is not None else combo_idx
        self.main.set_narrator_screen_index(idx)

    def _on_modes_narrator_fx_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        fx_key = str(self.modes_narrator_fx_combo.itemData(combo_idx) or "none")
        self.main.set_narrator_voice_fx(fx_key)

    def _on_modes_narrator_anim_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        anim_key = str(self.modes_narrator_anim_combo.itemData(combo_idx) or "slide")
        self.main.set_narrator_popup_anim(anim_key)

    def _on_modes_pills_screen_changed(self, combo_idx: int) -> None:
        if combo_idx < 0:
            return
        data = self.modes_pills_screen_combo.itemData(combo_idx)
        idx = int(data) if data is not None else combo_idx
        self.main.set_pills_screen_index(idx)

    def _cycle_pills_position(self) -> None:
        order = ("bottom_right", "top_right", "bottom_left", "left")
        cur = str(self.main.cfg.get("pills_position", "bottom_right"))
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "bottom_right"
        self.main.set_pills_position(nxt)

    def _toggle_delta_side(self) -> None:
        order = ("right", "left", "top")
        cur = str(self.main.cfg.get("delta_overlay_side", "right")).lower()
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "right"
        self.main.set_delta_overlay_side(nxt)

    def _cycle_pills_min_rarity(self) -> None:
        order = ("all", "rare", "mythic")
        cur = str(self.main.cfg.get("pills_min_rarity", "all"))
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "all"
        self.main.set_pills_min_rarity(nxt)

    def _sync_modes_page(self, force: bool = False) -> None:
        """Keep the integrated Modos / Centro cards synchronized with config & live screen list."""
        cfg = self.main.cfg
        screens_n = len(QApplication.screens())
        sig = (
            get_language(),
            screens_n,
            bool(cfg.get("narrator_popup_enabled", True)),
            bool(cfg.get("narrator_voice_enabled", True)),
            str(cfg.get("narrator_voice_lang", "es")),
            str(cfg.get("narrator_popup_position", "top")),
            str(cfg.get("narrator_popup_anim", "slide")),
            int(cfg.get("narrator_screen_index", 0)),
            str(cfg.get("narrator_voice_fx", "none")),
            bool(cfg.get("narrator_only_self", False)),
            bool(cfg.get("pills_only_when_wakfu_focused", False)),
            bool(cfg.get("pills_enabled", True)),
            str(cfg.get("pills_behavior", "reactive")),
            int(cfg.get("pills_screen_index", 0)),
            str(cfg.get("pills_position", "bottom_right")),
            str(cfg.get("pills_min_rarity", "all")),
            bool(cfg.get("pills_hold_in_combat", True)),
            bool(cfg.get("pills_vip_sound", True)),
            bool(cfg.get("pills_ranking_only_self", False)),
            tuple(sorted(cfg.get("pills_metrics", ()))),
            bool(cfg.get("states_only_self", False)),
            int(round(float(cfg.get("volume", 0.45)) * 100)),
            str(cfg.get("wakfu_dir", "") or ""),
            bool(cfg.get("delta_overlay_enabled", True)),
            bool(cfg.get("screen_flash_enabled", True)),
            bool(cfg.get("class_vfx_enabled", True)),
            str(cfg.get("delta_overlay_side", "right")),
            bool(self.main.delta_overlay.is_calibrating()),
            bool(cfg.get("xp_banner_enabled", True)),
            bool(cfg.get("timeline_overlay_enabled", True)),
            bool(hasattr(self.main, "timeline_overlay") and self.main.timeline_overlay.is_calibrating()),
            bool(cfg.get("monster_cdn_portraits", True)),
            bool(cfg.get("hide_player_name", False)),
            bool(cfg.get("global_hotkeys", True)),
            str(cfg.get("close_behavior", "ask")),
            str(cfg.get("active_activity_profile", "") or ""),
        )
        if not force and getattr(self, "_modes_sync_sig", None) == sig:
            return
        self._modes_sync_sig = sig

        on_css = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(28, 86, 78, 240), stop:1 rgba(18, 52, 60, 242)); color: #effff8; "
            "border: 1px solid #68dec2; border-left: 4px solid #5ee896; border-radius: 5px; "
            "font-size: 10px; font-weight: bold; padding: 4px 9px; text-align: left; }"
            "QPushButton:hover { border-color: #fae492; background: rgba(36, 102, 92, 246); }"
        )
        off_css = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(28, 32, 40, 232), stop:1 rgba(20, 23, 30, 238)); color: #8c95a3; "
            "border: 1px solid #38404d; border-left: 4px solid #4e5868; border-radius: 5px; "
            "font-size: 10px; font-weight: bold; padding: 4px 9px; text-align: left; }"
            "QPushButton:hover { border-color: #9e8d66; color: #ece5d5; }"
        )
        seg_on = (
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(118, 98, 54, 238), stop:1 rgba(72, 62, 38, 242)); color: #fff6dc; "
            "border: 1px solid #f2dc7e; border-left: 4px solid #ffe574; border-radius: 5px; "
            "font-size: 10px; font-weight: bold; padding: 4px 9px; }"
        )
        seg_off = (
            "QPushButton { background: #1c2028; color: #9ea5b0; "
            "border: 1px solid #383f4b; border-left: 3px solid #485260; border-radius: 5px; "
            "font-size: 10px; padding: 4px 9px; }"
            "QPushButton:hover { border-color: #9e8d66; color: #ece5d5; }"
        )

        # Narrator controls
        popup_on = bool(self.main.cfg.get("narrator_popup_enabled", True))
        voice_on = bool(self.main.cfg.get("narrator_voice_enabled", True))
        pos = str(self.main.cfg.get("narrator_popup_position", "top"))
        nar_scr = int(self.main.cfg.get("narrator_screen_index", 0))

        if self.modes_narrator_toggle.isChecked() != popup_on:
            self.modes_narrator_toggle.setChecked(popup_on)
        self.modes_narrator_toggle.setText(
            f"{'● ' if popup_on else '○ '}" + (tr("narrator_popup_on") if popup_on else tr("narrator_popup_off"))
        )
        self.modes_narrator_toggle.setStyleSheet(on_css if popup_on else off_css)

        pos_keys = {
            "top": "narrator_pos_top",
            "top_left": "narrator_pos_top_left",
            "top_right": "narrator_pos_top_right",
            "bottom": "narrator_pos_bottom",
        }
        self.modes_narrator_pos_btn.setText(
            f"📍 {tr(pos_keys.get(pos, 'narrator_pos_top'))}"
        )
        self.modes_narrator_voice_btn.setText(
            f"{'🔊' if voice_on else '🔇'} "
            + tr("narrator_voice_on_lbl" if voice_on else "narrator_voice_off_lbl")
        )
        cur_fx = str(self.main.cfg.get("narrator_voice_fx", "none"))
        self.modes_narrator_fx_combo.blockSignals(True)
        for idx_fx, (fx_key, fx_i18n) in enumerate(VOICE_FX_PRESETS):
            if idx_fx < self.modes_narrator_fx_combo.count():
                self.modes_narrator_fx_combo.setItemText(idx_fx, tr(fx_i18n))
        fx_ix = self.modes_narrator_fx_combo.findData(cur_fx)
        self.modes_narrator_fx_combo.setCurrentIndex(fx_ix if fx_ix >= 0 else 0)
        self.modes_narrator_fx_combo.setEnabled(voice_on)
        self.modes_narrator_fx_combo.blockSignals(False)

        cur_anim = str(self.main.cfg.get("narrator_popup_anim", "slide")).strip().lower()
        anim_opts = (
            ("slide", "narrator_anim_slide"),
            ("impact", "narrator_anim_impact"),
            ("fade", "narrator_anim_fade"),
            ("side_sweep", "narrator_anim_side"),
            ("none", "narrator_anim_none"),
        )
        self.modes_narrator_anim_combo.blockSignals(True)
        for idx_a, (ak, lk) in enumerate(anim_opts):
            if idx_a < self.modes_narrator_anim_combo.count():
                self.modes_narrator_anim_combo.setItemText(idx_a, tr(lk))
                self.modes_narrator_anim_combo.setItemData(idx_a, ak)
        a_ix = self.modes_narrator_anim_combo.findData(cur_anim)
        self.modes_narrator_anim_combo.setCurrentIndex(a_ix if a_ix >= 0 else 0)
        self.modes_narrator_anim_combo.setEnabled(popup_on)
        self.modes_narrator_anim_combo.blockSignals(False)

        nar_self = bool(self.main.cfg.get("narrator_only_self", False))
        if self.modes_narrator_self_btn.isChecked() != nar_self:
            self.modes_narrator_self_btn.setChecked(nar_self)
        self.modes_narrator_self_btn.setText(
            f"👤 {tr('narrator_self_on' if nar_self else 'narrator_self_off')}"
        )
        self.modes_narrator_self_btn.setStyleSheet(seg_on if nar_self else seg_off)

        focus_on = bool(self.main.cfg.get("pills_only_when_wakfu_focused", False))
        if self.modes_focus_btn.isChecked() != focus_on:
            self.modes_focus_btn.setChecked(focus_on)
        self.modes_focus_btn.setText(
            tr("pills_focus_on") if focus_on else tr("pills_focus_off")
        )
        self.modes_focus_btn.setStyleSheet(seg_on if focus_on else seg_off)

        # Pills controls
        pills_on = bool(self.main.cfg.get("pills_enabled", True))
        pills_beh = str(self.main.cfg.get("pills_behavior", "reactive"))
        pills_scr = int(self.main.cfg.get("pills_screen_index", 0))
        pills_pos = str(self.main.cfg.get("pills_position", "bottom_right"))
        pills_rar = str(self.main.cfg.get("pills_min_rarity", "all"))
        pills_hold = bool(self.main.cfg.get("pills_hold_in_combat", True))
        pills_vip = bool(self.main.cfg.get("pills_vip_sound", True))
        pills_self = bool(self.main.cfg.get("pills_ranking_only_self", False))
        enabled_metrics = set(self.main.cfg.get("pills_metrics", ()))

        if self.modes_pills_toggle.isChecked() != pills_on:
            self.modes_pills_toggle.setChecked(pills_on)
        self.modes_pills_toggle.setText(
            f"{'● ' if pills_on else '○ '}" + (tr("pills_on") if pills_on else tr("pills_off"))
        )
        self.modes_pills_toggle.setStyleSheet(on_css if pills_on else off_css)

        rank_on = "states" in enabled_metrics
        if self.modes_ranking_toggle.isChecked() != rank_on:
            self.modes_ranking_toggle.setChecked(rank_on)
        self.modes_ranking_toggle.setText(
            f"{'● ' if rank_on else '○ '}" + (tr("pills_ranking_on") if rank_on else tr("pills_ranking_off"))
        )
        self.modes_ranking_toggle.setStyleSheet(on_css if rank_on else off_css)

        ppos_keys = {
            "bottom_right": "pills_pos_bottom_right",
            "top_right": "pills_pos_top_right",
            "bottom_left": "pills_pos_bottom_left",
            "left": "pills_pos_left",
        }
        self.modes_pills_pos_btn.setText(
            f"📍 {tr(ppos_keys.get(pills_pos, 'pills_pos_bottom_right'))}"
        )
        prar_keys = {
            "all": "pills_rarity_all",
            "rare": "pills_rarity_rare",
            "mythic": "pills_rarity_mythic",
        }
        self.modes_pills_rarity_btn.setText(
            tr(prar_keys.get(pills_rar, "pills_rarity_all"))
        )

        is_reactive = pills_beh != "combat_fixed"
        self.modes_pills_reactive_btn.setChecked(is_reactive)
        self.modes_pills_reactive_btn.setStyleSheet(seg_on if is_reactive else seg_off)
        self.modes_pills_fixed_btn.setChecked(not is_reactive)
        self.modes_pills_fixed_btn.setStyleSheet(seg_on if not is_reactive else seg_off)

        if self.modes_pills_hold_btn.isChecked() != pills_hold:
            self.modes_pills_hold_btn.setChecked(pills_hold)
        self.modes_pills_hold_btn.setText(
            tr("pills_hold_on") if pills_hold else tr("pills_hold_off")
        )
        self.modes_pills_hold_btn.setStyleSheet(seg_on if pills_hold else seg_off)

        if self.modes_pills_vip_btn.isChecked() != pills_vip:
            self.modes_pills_vip_btn.setChecked(pills_vip)
        self.modes_pills_vip_btn.setText(
            f"{'🔔' if pills_vip else '🔕'} "
            + tr("pills_vip_sound_on" if pills_vip else "pills_vip_sound_off")
        )
        self.modes_pills_vip_btn.setStyleSheet(seg_on if pills_vip else seg_off)

        if self.modes_pills_self_btn.isChecked() != pills_self:
            self.modes_pills_self_btn.setChecked(pills_self)
        self.modes_pills_self_btn.setText(
            f"👤 {tr('pills_self_ranking_on' if pills_self else 'pills_self_ranking_off')}"
        )
        self.modes_pills_self_btn.setStyleSheet(seg_on if pills_self else seg_off)

        for mkey, cb in self._pills_metric_checks.items():
            want = mkey in enabled_metrics
            if cb.isChecked() != want:
                cb.blockSignals(True)
                cb.setChecked(want)
                cb.blockSignals(False)

        # Screen dropdowns (both independent)
        entries = self.main.available_screen_entries()
        for combo, target_idx in (
            (self.modes_narrator_screen_combo, nar_scr),
            (self.modes_pills_screen_combo, pills_scr),
        ):
            combo.blockSignals(True)
            cur_items = [
                (combo.itemData(i), combo.itemText(i)) for i in range(combo.count())
            ]
            if cur_items != entries:
                combo.clear()
                for idx, lbl in entries:
                    combo.addItem(lbl, idx)
            clamped = max(0, min(target_idx, combo.count() - 1))
            if combo.currentIndex() != clamped:
                combo.setCurrentIndex(clamped)
            combo.blockSignals(False)

        # Universal Solo-Self filter & Settings tab controls
        states_self = bool(self.main.cfg.get("states_only_self", False))
        univ_state = self.main.universal_only_self_state()
        if univ_state == "all":
            u_txt = f"👤 {tr('only_self_all_on')}"
            u_css = on_css
        elif univ_state == "custom":
            n_on = sum((nar_self, pills_self, states_self))
            u_txt = f"⚙ {tr('only_self_custom', n=n_on)}"
            u_css = seg_on
        else:
            u_txt = f"👥 {tr('only_self_all_off')}"
            u_css = off_css
        for ubtn in (self.modes_universal_self_btn, self.cfg_universal_self_btn):
            ubtn.setText(u_txt)
            ubtn.setStyleSheet(u_css)

        hide_name_val = bool(self.main.cfg.get("hide_player_name", False))
        cdn_on = bool(self.main.cfg.get("monster_cdn_portraits", True))
        for chk, val in (
            (self.cfg_ind_narrator_chk, nar_self),
            (self.cfg_ind_pills_chk, pills_self),
            (self.cfg_ind_states_chk, states_self),
            (self.cfg_focus_chk, focus_on),
            (self.cfg_hide_name_chk, hide_name_val),
            (self.cfg_monster_cdn_chk, cdn_on),
        ):
            if chk.isChecked() != val:
                chk.blockSignals(True)
                chk.setChecked(val)
                chk.blockSignals(False)

        startup_on = bool(self.main.is_start_with_windows_enabled())
        if self.cfg_startup_chk.isChecked() != startup_on:
            self.cfg_startup_chk.blockSignals(True)
            self.cfg_startup_chk.setChecked(startup_on)
            self.cfg_startup_chk.blockSignals(False)

        hk_on = bool(self.main.cfg.get("global_hotkeys", True))
        if self.cfg_hotkeys_chk.isChecked() != hk_on:
            self.cfg_hotkeys_chk.blockSignals(True)
            self.cfg_hotkeys_chk.setChecked(hk_on)
            self.cfg_hotkeys_chk.blockSignals(False)

        from hud_shortcuts import DEFAULT_HUD_HOTKEYS

        sc_cfg = self.main.cfg.get("hud_shortcuts") or {}
        defaults_a = {"notes": "top_left", "farm": "middle_left", "dungeon": "top_right"}
        for kind, (cb, cmb, hk_ed) in getattr(self, "_hud_sc_controls", {}).items():
            ent = sc_cfg.get(kind) if isinstance(sc_cfg, dict) else {}
            vis = bool(ent.get("visible", False)) if isinstance(ent, dict) else False
            anc = str(ent.get("anchor", defaults_a[kind])) if isinstance(ent, dict) else defaults_a[kind]
            hk_str = str(ent.get("hotkey", DEFAULT_HUD_HOTKEYS[kind])) if isinstance(ent, dict) else DEFAULT_HUD_HOTKEYS[kind]
            if cb.isChecked() != vis:
                cb.blockSignals(True)
                cb.setChecked(vis)
                cb.blockSignals(False)
            idx_a = cmb.findData(anc)
            if idx_a >= 0 and cmb.currentIndex() != idx_a:
                cmb.blockSignals(True)
                cmb.setCurrentIndex(idx_a)
                cmb.blockSignals(False)
            if not hk_ed.hasFocus() and hk_ed.keySequence().toString(QKeySequence.PortableText) != hk_str:
                hk_ed.blockSignals(True)
                hk_ed.setKeySequence(QKeySequence(hk_str))
                hk_ed.blockSignals(False)

        cb_mode = str(self.main.cfg.get("close_behavior", "ask")).strip().lower()
        cb_labels = (
            ("ask", tr("cfg_close_ask")),
            ("tray", tr("cfg_close_tray")),
            ("quit", tr("cfg_close_quit")),
        )
        self.cfg_close_behavior_combo.blockSignals(True)
        for i, (key, lbl) in enumerate(cb_labels):
            if i < self.cfg_close_behavior_combo.count():
                self.cfg_close_behavior_combo.setItemText(i, lbl)
                self.cfg_close_behavior_combo.setItemData(i, key)
        cb_idx = self.cfg_close_behavior_combo.findData(cb_mode)
        if cb_idx < 0:
            cb_idx = 0
        self.cfg_close_behavior_combo.setCurrentIndex(cb_idx)
        self.cfg_close_behavior_combo.blockSignals(False)

        vol_pct = int(round(float(self.main.cfg.get("volume", 0.45)) * 100))
        if self.cfg_volume_slider.value() != vol_pct:
            self.cfg_volume_slider.blockSignals(True)
            self.cfg_volume_slider.setValue(vol_pct)
            self.cfg_volume_slider.blockSignals(False)
        self.cfg_volume_val_lbl.setText(f"{vol_pct}%")

        if hasattr(self, "cfg_voice_lang_combo"):
            cur_vlang = normalize_voice_lang(self.main.cfg.get("narrator_voice_lang"))
            self.cfg_voice_lang_combo.blockSignals(True)
            for idx_v, vcode in enumerate(VOICE_LANG_ORDER):
                if idx_v < self.cfg_voice_lang_combo.count():
                    self.cfg_voice_lang_combo.setItemText(idx_v, tr(f"voice_lang_{vcode}"))
                    self.cfg_voice_lang_combo.setItemData(idx_v, vcode)
            v_ix = self.cfg_voice_lang_combo.findData(cur_vlang)
            self.cfg_voice_lang_combo.setCurrentIndex(v_ix if v_ix >= 0 else 0)
            self.cfg_voice_lang_combo.blockSignals(False)

        w_dir = str(self.main.cfg.get("wakfu_dir", "") or "").strip() or str(
            discover_wakfu_contents_dir()
        )
        self.cfg_wakfu_dir_lbl.setText(w_dir)
        self.cfg_wakfu_dir_lbl.setToolTip(w_dir)

        delta_on = bool(self.main.cfg.get("delta_overlay_enabled", True))
        if self.modes_delta_toggle.isChecked() != delta_on:
            self.modes_delta_toggle.setChecked(delta_on)
        self.modes_delta_toggle.setText(
            f"{'● ' if delta_on else '○ '}" + (tr("delta_overlay_on") if delta_on else tr("delta_overlay_off"))
        )
        self.modes_delta_toggle.setStyleSheet(on_css if delta_on else off_css)

        flash_on = bool(self.main.cfg.get("screen_flash_enabled", True))
        if self.modes_flash_toggle.isChecked() != flash_on:
            self.modes_flash_toggle.setChecked(flash_on)
        self.modes_flash_toggle.setText(
            f"{'● ' if flash_on else '○ '}" + (tr("screen_flash_on") if flash_on else tr("screen_flash_off"))
        )
        self.modes_flash_toggle.setStyleSheet(on_css if flash_on else off_css)

        delta_side = str(self.main.cfg.get("delta_overlay_side", "right")).lower()
        side_keys = {
            "left": "delta_side_left",
            "top": "delta_side_top",
            "right": "delta_side_right",
        }
        self.modes_delta_side_btn.setText(tr(side_keys.get(delta_side, "delta_side_right")))

        calib_on = bool(self.main.delta_overlay.is_calibrating())
        self.modes_delta_calib_btn.setText(
            tr("delta_calib_save") if calib_on else tr("delta_calib_btn")
        )
        self.modes_delta_calib_btn.setStyleSheet(seg_on if calib_on else _SMASH_BTN_NEUTRAL)

        xp_on = bool(self.main.cfg.get("xp_banner_enabled", True))
        if self.modes_xp_banner_toggle.isChecked() != xp_on:
            self.modes_xp_banner_toggle.setChecked(xp_on)
        self.modes_xp_banner_toggle.setText(
            f"{'● ' if xp_on else '○ '}" + (tr("xp_banner_on") if xp_on else tr("xp_banner_off"))
        )
        self.modes_xp_banner_toggle.setStyleSheet(on_css if xp_on else off_css)

        if hasattr(self, "modes_class_vfx_toggle"):
            cv_on = bool(self.main.cfg.get("class_vfx_enabled", True))
            if self.modes_class_vfx_toggle.isChecked() != cv_on:
                self.modes_class_vfx_toggle.setChecked(cv_on)
            self.modes_class_vfx_toggle.setText(
                f"{'● ' if cv_on else '○ '}" + (tr("class_vfx_on") if cv_on else tr("class_vfx_off"))
            )
            self.modes_class_vfx_toggle.setStyleSheet(on_css if cv_on else off_css)
        if hasattr(self, "modes_class_vfx_combo"):
            cur_k = str(self.modes_class_vfx_combo.currentData() or "auto")
            self.modes_class_vfx_combo.blockSignals(True)
            self.modes_class_vfx_combo.clear()
            for v_key, v_lbl in preview_choices_for_ui():
                self.modes_class_vfx_combo.addItem(v_lbl, v_key)
            ci = self.modes_class_vfx_combo.findData(cur_k)
            self.modes_class_vfx_combo.setCurrentIndex(ci if ci >= 0 else 0)
            self.modes_class_vfx_combo.blockSignals(False)

        if hasattr(self, "modes_timeline_toggle"):
            tl_on = bool(self.main.cfg.get("timeline_overlay_enabled", True))
            if self.modes_timeline_toggle.isChecked() != tl_on:
                self.modes_timeline_toggle.setChecked(tl_on)
            self.modes_timeline_toggle.setText(
                f"{'● ' if tl_on else '○ '}" + (tr("timeline_overlay_on") if tl_on else tr("timeline_overlay_off"))
            )
            self.modes_timeline_toggle.setStyleSheet(on_css if tl_on else off_css)
            cal_on = bool(
                hasattr(self.main, "timeline_overlay")
                and self.main.timeline_overlay.is_calibrating()
            )
            self.modes_timeline_calib_btn.setText(
                tr("timeline_calib_done") if cal_on else tr("timeline_calib_btn")
            )
            self.modes_timeline_calib_btn.setStyleSheet(seg_on if cal_on else _SMASH_BTN_NEUTRAL)

    def _build_footer_bar(self) -> QFrame:
        bar = QFrame()
        bar.setFixedHeight(24)
        bar.setStyleSheet(
            "QFrame { background: rgba(16, 20, 27, 224); border: 1px solid #323946; border-radius: 5px; }"
        )
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(10, 1, 8, 1)
        hl.setSpacing(10)

        self.ip_footer_lbl = QLabel(tr("ip_footer"))
        self.ip_footer_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.ip_footer_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.ip_footer_lbl.setStyleSheet(
            "color: #939da8; font-size: 9px; background: transparent; border: none;"
        )
        hl.addWidget(self.ip_footer_lbl, 1)

        self.version_lbl = QLabel(f"v{APP_VERSION}")
        self.version_lbl.setStyleSheet(
            "color: #8fd2ce; font-size: 9px; font-weight: bold; "
            "background: rgba(26, 46, 52, 185); border: 1px solid #3d6d72; "
            "border-radius: 3px; padding: 0px 6px;"
        )
        hl.addWidget(self.version_lbl, 0)

        link_css = (
            "QPushButton { background: transparent; color: #e2cfa0; border: none; "
            "font-size: 9px; font-weight: bold; padding: 1px 6px; }"
            "QPushButton:hover { color: #fff4cc; }"
            "QPushButton::menu-indicator { image: none; width: 0px; }"
        )
        self.legal_dash_btn = QPushButton(f"{tr('legal_btn_compact')} ▾")
        self.legal_dash_btn.setCursor(Qt.PointingHandCursor)
        self.legal_dash_btn.setStyleSheet(link_css)
        self._legal_footer_menu = QMenu(self)
        self._legal_footer_menu.setStyleSheet(_MENU_QSS)
        self._rebuild_legal_footer_menu()
        self.legal_dash_btn.setMenu(self._legal_footer_menu)
        hl.addWidget(self.legal_dash_btn, 0)
        return bar

    def _rebuild_legal_footer_menu(self) -> None:
        if not hasattr(self, "_legal_footer_menu"):
            return
        self._legal_footer_menu.clear()
        self.legal_dash_btn.setText(f"{tr('legal_btn_compact')} ▾")
        act_info = self._legal_footer_menu.addAction(tr("legal_btn_krosmolens"))
        act_info.triggered.connect(lambda: self.main.open_legal_dialog(self))
        self._legal_footer_menu.addSeparator()
        for key, url_key in (
            ("legal_btn_wakfu_cgu", "wakfu_cgu"),
            ("legal_btn_ankama_cgu", "ankama_cgu"),
            ("legal_btn_ankama_takedown", "ankama_takedown"),
            ("legal_btn_ankama_email", "ankama_takedown_email"),
        ):
            act = self._legal_footer_menu.addAction(tr(key))
            act.triggered.connect(
                lambda _c=False, uk=url_key: open_external_url(get_official_legal_urls()[uk])
            )

    # --- Frameless Window Interaction (Drag, Double-Click Maximize, 8-Way Resize) ---
    def _edge_mask(self, pos: QPoint) -> int:
        if self.isMaximized():
            return 0
        m = self._RESIZE_MARGIN
        mask = 0
        if pos.x() <= m:
            mask |= 1
        elif pos.x() >= self.width() - m:
            mask |= 2
        if pos.y() <= m:
            mask |= 4
        elif pos.y() >= self.height() - m:
            mask |= 8
        return mask

    def _cursor_for_edges(self, mask: int):
        if mask in (1 | 4, 2 | 8):
            return Qt.SizeFDiagCursor
        if mask in (2 | 4, 1 | 8):
            return Qt.SizeBDiagCursor
        if mask in (1, 2):
            return Qt.SizeHorCursor
        if mask in (4, 8):
            return Qt.SizeVerCursor
        return Qt.ArrowCursor

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if (
            event.type() == QEvent.WindowStateChange
            and hasattr(self, "max_btn")
            and hasattr(self, "_shell_layout")
        ):
            is_max = self.isMaximized()
            self._apply_win_chrome_icons()
            m = 0 if is_max else 6
            self._shell_layout.setContentsMargins(m, 4 if is_max else 5, m, 4 if is_max else 5)

    def eventFilter(self, obj, event) -> bool:
        if not isinstance(event, QMouseEvent):
            return super().eventFilter(obj, event)
        etype = event.type()
        if obj is getattr(self, "shell_frame", None):
            pos = self.mapFromGlobal(event.globalPos())
            if etype == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                mask = self._edge_mask(pos)
                if mask:
                    self._resize_edges = mask
                    self._resize_origin_pos = event.globalPos()
                    self._resize_origin_geom = self.geometry()
                    return True
            elif etype == QEvent.MouseMove:
                if self._resize_edges and self._resize_origin_pos and self._resize_origin_geom:
                    delta = event.globalPos() - self._resize_origin_pos
                    g = QRect(self._resize_origin_geom)
                    min_w, min_h = self.minimumWidth(), self.minimumHeight()
                    if self._resize_edges & 1:
                        new_l = min(g.right() - min_w + 1, g.left() + delta.x())
                        g.setLeft(new_l)
                    elif self._resize_edges & 2:
                        g.setRight(max(g.left() + min_w - 1, g.right() + delta.x()))
                    if self._resize_edges & 4:
                        new_t = min(g.bottom() - min_h + 1, g.top() + delta.y())
                        g.setTop(new_t)
                    elif self._resize_edges & 8:
                        g.setBottom(max(g.top() + min_h - 1, g.bottom() + delta.y()))
                    self.setGeometry(g)
                    return True
                mask = self._edge_mask(pos)
                self.shell_frame.setCursor(self._cursor_for_edges(mask))
            elif etype == QEvent.MouseButtonRelease and self._resize_edges:
                self._resize_edges = 0
                self._save_window_geom()
                return True

        elif obj is getattr(self, "title_bar", None):
            child = self.title_bar.childAt(event.pos())
            interactive = isinstance(child, (QPushButton, QComboBox))
            if etype == QEvent.MouseButtonDblClick and event.button() == Qt.LeftButton and not interactive:
                self._toggle_maximize()
                return True
            if etype == QEvent.MouseButtonPress and event.button() == Qt.LeftButton and not interactive:
                if self._edge_mask(self.mapFromGlobal(event.globalPos())):
                    return False
                self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
                return True
            if etype == QEvent.MouseMove and self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
                if self.isMaximized():
                    frac_x = event.pos().x() / max(1, self.width())
                    self.showNormal()
                    self._drag_offset = QPoint(int(self.width() * frac_x), 18)
                self.move(event.globalPos() - self._drag_offset)
                return True
            if etype == QEvent.MouseButtonRelease and self._drag_offset is not None:
                self._drag_offset = None
                self._save_window_geom()
                return True

        return super().eventFilter(obj, event)

    def _restore_window_geom(self) -> None:
        geom = self.main.cfg.get("dashboard_window")
        w, h = 1240, 680
        if isinstance(geom, dict):
            w = max(self.minimumWidth(), int(geom.get("w", w)))
            h = max(self.minimumHeight(), int(geom.get("h", h)))
        target_scr = None
        if isinstance(geom, dict) and "x" in geom and "y" in geom:
            gx, gy = int(geom["x"]), int(geom["y"])
            target_scr = QApplication.screenAt(QPoint(gx + w // 2, gy + h // 2))
        screen = target_scr or QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen is not None else QRect()
        if avail.isValid():
            w = min(w, max(self.minimumWidth(), avail.width() - 24))
            h = min(h, max(self.minimumHeight(), avail.height() - 24))
        self.resize(w, h)
        if isinstance(geom, dict) and "x" in geom and "y" in geom:
            x, y = int(geom["x"]), int(geom["y"])
            if avail.isValid():
                x = max(avail.left(), min(x, avail.right() - w + 1))
                y = max(avail.top(), min(y, avail.bottom() - h + 1))
            self.move(x, y)

    def _save_window_geom(self) -> None:
        norm = self.normalGeometry() if self.isMaximized() else self.geometry()
        self.main.cfg["dashboard_window"] = {
            "x": norm.x(),
            "y": norm.y(),
            "w": max(self.minimumWidth(), norm.width()),
            "h": max(self.minimumHeight(), norm.height()),
            "maximized": bool(self.isMaximized()),
        }
        save_config(self.main.cfg_path, self.main.cfg)

    def _on_notes_changed(self) -> None:
        self.main.cfg["dashboard_notes"] = self.notes_edit.toPlainText()
        save_config(self.main.cfg_path, self.main.cfg)

    def _on_main_tab_changed(self, idx: int) -> None:
        import os as _os
        self._sync_rail_context_header(idx)
        if (
            idx == 5
            and _os.environ.get("QT_QPA_PLATFORM") != "offscreen"
            and hasattr(self, "theorycraft_view")
            and self.theorycraft_view.builder_view.catalog is None
        ):
            self.theorycraft_view.builder_view.ensure_catalog_loaded(force_refresh=False)
        dirty = getattr(self, "_dirty_tabs", None)
        if dirty and idx in dirty:
            dirty.discard(idx)
            self.refresh(rebuild_lists=True, now_wall=time.monotonic(), defer_hidden_tabs=True)
        else:
            now_w = time.monotonic()
            st = self.main.state
            self._refresh_rail_context(st, st.active_or_last_fight, st.session, st.global_session_summary(now_w), now_w)

    def _export_current_fight_png(self) -> None:
        target = None
        if self.main_stack.currentIndex() == 2:
            idx = getattr(self.history_view, "_selected_idx", None)
            hist = self.main.state.fight_history
            if idx is not None and 0 <= idx < len(hist):
                target = hist[idx]
        self.main.export_fight_png(fight=target, parent=self)

    def _copy_current_fight_discord(self) -> None:
        target = None
        if self.main_stack.currentIndex() == 2:
            idx = getattr(self.history_view, "_selected_idx", None)
            hist = self.main.state.fight_history
            if idx is not None and 0 <= idx < len(hist):
                target = hist[idx]
        self.main.copy_discord_summary(fight=target, parent=self)

    def _toggle_sex(self) -> None:
        key, cur_sex, _img = _get_player_art_prefs(
            self.main.cfg, self._last_player_key, self._last_sex
        )
        _save_player_art_pref(
            self.main.cfg, self.main.cfg_path, key, sex=0 if cur_sex else 1
        )
        self._art_sig = ()
        self.main._on_external_refresh()

    def _open_image_menu(self) -> None:
        def _after() -> None:
            self._art_sig = ()
            self.main._on_external_refresh()

        _open_character_image_menu(
            self,
            self.img_btn,
            self.main.cfg,
            self.main.cfg_path,
            self.main.base_dir,
            self._last_player_key,
            on_updated=_after,
        )

    def _rebuild_roles(self, roles: tuple[str, ...], elements: tuple[str, ...]) -> None:
        _clear_layout(self._roles_layout)
        for el in elements[:5]:
            ico = ELEM_ICON_NAMES.get(el)
            pm = load_game_qpixmap(ico, 13) if ico else None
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
                "background: rgba(54, 48, 38, 210); color: #efe3c6; "
                "border: 1px solid #72654c; border-radius: 3px; "
                "padding: 1px 5px; font-size: 8px; font-weight: bold;"
            )
            self._roles_layout.addWidget(chip)
        self._roles_layout.addStretch()

    def _sync_top_menus(self, cur_lang: str) -> None:
        if cur_lang == self._top_menu_lang:
            return
        self._top_menu_lang = cur_lang

        self.lang_btn.setText(f"{cur_lang.upper()} ▾")
        pm = load_lang_flag_qpixmap(cur_lang, 16, 11)
        if pm is not None and not pm.isNull():
            self.lang_btn.setIcon(QIcon(pm))
            self.lang_btn.setIconSize(pm.size())
        else:
            self.lang_btn.setIcon(QIcon())
        self._lang_menu.clear()
        for code in LANGS:
            label = f"{'✓ ' if code == cur_lang else ''}{code.upper()} · {LANG_LABELS[code]}"
            act = self._lang_menu.addAction(label)
            fpm = load_lang_flag_qpixmap(code, 16, 11)
            if fpm is not None and not fpm.isNull():
                act.setIcon(QIcon(fpm))
            act.triggered.connect(
                lambda _c=False, lc=code: QTimer.singleShot(
                    0, lambda lcode=lc: self.main.set_language(lcode, prompt_voice=True, parent=self)
                )
            )

        self.top_actions_btn.setText(f"{tr('btn_actions_menu')} ▾")
        self._actions_menu.clear()
        specs = (
            ("btn_clear_history", "history", lambda: self.main._open_clear_history_dialog(self)),
            ("tool_reset_pj", "reset", self.main._reset_session),
        )
        for key, ico, cb in specs:
            act = self._actions_menu.addAction(tr(key))
            pm = load_game_qpixmap(ico, 13, "#e8b382")
            if pm is not None and not pm.isNull():
                act.setIcon(QIcon(pm))
            act.triggered.connect(cb)

    def refresh_language(self) -> None:
        self._info_breed = -999
        self._info_lang = ""
        self._top_menu_lang = ""
        self._last_alerts_unread = -1
        if hasattr(self, "main_tabs"):
            self.main_tabs._snap_indicator(False)
        if hasattr(self, "rail_context_stack"):
            self._sync_rail_context_header(self.main_stack.currentIndex())
        if hasattr(self, "_legal_footer_menu"):
            self._rebuild_legal_footer_menu()
        if hasattr(self, "combat_view") and hasattr(self.combat_view, "refresh_language"):
            self.combat_view.refresh_language()
        if hasattr(self, "history_detail_view") and hasattr(self.history_detail_view, "refresh_language"):
            self.history_detail_view.refresh_language()
        if hasattr(self, "theorycraft_view") and hasattr(self.theorycraft_view, "refresh_language"):
            self.theorycraft_view.refresh_language()
        for vname in (
            "loot_view",
            "splits_view",
            "global_session_view",
            "ranking_history_view",
            "profitability_view",
        ):
            vw = getattr(self, vname, None)
            if vw is not None and hasattr(vw, "_render_sig"):
                vw._render_sig = None
        if hasattr(self, "modes_pills_toggle"):
            self._sync_modes_page(force=True)

    def refresh(
        self,
        rebuild_lists: bool = False,
        now_wall: float | None = None,
        defer_hidden_tabs: bool = False,
    ) -> None:
        """Synchronize every widescreen cockpit panel and multi-character tier with live state."""
        if now_wall is None:
            now_wall = time.monotonic()
        state = self.main.state
        ses = state.session
        glb = state.global_session_summary(now_wall)
        fight = state.active_or_last_fight
        recs = self.main.cfg.get("records", {})
        cur_lang = get_language()
        dkey = str(self.main.cfg.get("hub_dofus", "emeraude"))
        if dkey not in {d[0] for d in DOFUS_CATALOG}:
            dkey = "emeraude"
        accent = dofus_accent(dkey)

        self._sync_top_menus(cur_lang)

        if dkey != self._last_dofus_sig:
            self._last_dofus_sig = dkey
            dpm = load_dofus_qpixmap(dkey, 22)
            if dpm is not None and not dpm.isNull():
                ico = QIcon(dpm)
                self.top_dofus_btn.setIcon(ico)
                self.top_dofus_btn.setIconSize(dpm.size())
                self.top_dofus_btn.setText("")
                self.setWindowIcon(ico)
                self._rail_dofus_ico.setPixmap(
                    dpm.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
            else:
                self.top_dofus_btn.setText("❖")
            self.top_dofus_btn.setStyleSheet(
                f"QPushButton {{ background: rgba(20, 24, 30, 228); border: 1px solid {accent}; border-radius: 14px; }}"
                "QPushButton:hover { border-color: #f4e2a4; }"
            )
        self.ribbon_dofus_lbl.setText(dofus_label(dkey))

        self._last_player_key, eff_sex, custom_img = _get_player_art_prefs(
            self.main.cfg, state.player_name, state.player_sex
        )
        self._last_sex = eff_sex
        _apply_game_icon(
            self.sex_btn,
            "female" if eff_sex else "male",
            "♀" if eff_sex else "♂",
            11,
            "#f2b8d4" if eff_sex else "#a6d8e4",
        )

        new_art_sig = (state.player_breed, eff_sex, custom_img, dkey)
        if new_art_sig != self._art_sig:
            self._art_sig = new_art_sig
            bg_img = load_breed_background(state.player_breed)
            hero_img = load_full_character_art(
                state.player_breed, eff_sex, custom_img, base_dir=self.main.base_dir
            )
            self.hero_stage.set_artwork(
                pil_to_qpixmap(bg_img) if bg_img is not None else None,
                pil_to_qpixmap(hero_img) if hero_img is not None else None,
                accent,
                dofus_key=dkey,
            )

        if state.player_breed != self._crest_breed:
            self._crest_breed = state.player_breed
            c_img = load_breed_icon(state.player_breed, tint="#f6e092")
            if c_img is not None:
                c_pm_sm = pil_to_qpixmap(c_img).scaled(
                    18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                c_pm_hero = pil_to_qpixmap(c_img).scaled(
                    22, 22, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.top_crest_lbl.setPixmap(c_pm_sm)
                self.hero_crest_lbl.setPixmap(c_pm_hero)
                self.top_crest_lbl.setVisible(True)
                self.hero_crest_lbl.setVisible(True)
            else:
                self.top_crest_lbl.setVisible(False)
                self.hero_crest_lbl.setVisible(False)

        if state.player_breed != self._info_breed or cur_lang != self._info_lang:
            self._info_breed = state.player_breed
            self._info_lang = cur_lang
            info = load_class_info(state.player_breed, lang=cur_lang)
            if state.player_breed is None:
                c_name = tr("adventurer")
                c_title = tr("adventurer_title")
            else:
                c_name = info["name"]
                c_title = (
                    tr("class_fallback_title", name=c_name)
                    if info.get("title", "").startswith("Clase ")
                    else info["title"]
                )
            self.top_class_lbl.setText(f"{c_name} · {c_title}")
            self._rebuild_roles(info["roles"], info["elements"])

        hide_name = bool(self.main.cfg.get("hide_player_name"))
        pname = player_label(self.main.cfg, state.player_name) or (
            tr("char_switch_pending") if state.awaiting_character else tr("waiting_log")
        )
        self.top_player_lbl.setText(pname)
        self.setWindowTitle(
            tr("dashboard_player_title", name=pname)
            if state.player_name and not hide_name
            else tr("dashboard_title")
        )

        char_entries = build_character_entries(state)
        self.char_selector.set_characters(
            char_entries,
            state.player_name or "",
            player_label(self.main.cfg, state.player_name) or tr("adventurer"),
        )

        in_placement = bool(
            state.in_fight and state.current_fight and state.current_fight.placement_phase
        )
        if in_placement:
            self.top_status_lbl.setText(tr("status_placement_short"))
            self.top_status_lbl.setStyleSheet(
                "background: rgba(74, 58, 22, 222); color: #f7e49c; "
                "border: 1px solid #e5b860; border-radius: 4px; padding: 2px 8px; "
                "font-size: 10px; font-weight: bold;"
            )
        elif state.in_fight:
            self.top_status_lbl.setText(tr("status_combat_short"))
            self.top_status_lbl.setStyleSheet(
                "background: rgba(78, 26, 22, 225); color: #ffc0b2; "
                "border: 1px solid #e06c53; border-radius: 4px; padding: 2px 8px; "
                "font-size: 10px; font-weight: bold;"
            )
        elif state.awaiting_character:
            self.top_status_lbl.setText(tr("status_awaiting_pj_short"))
            self.top_status_lbl.setStyleSheet(
                "background: rgba(64, 50, 22, 222); color: #f4df8c; "
                "border: 1px solid #cfa852; border-radius: 4px; padding: 2px 8px; "
                "font-size: 10px; font-weight: bold;"
            )
        else:
            self.top_status_lbl.setText(tr("status_exploration_short"))
            self.top_status_lbl.setStyleSheet(
                "background: rgba(20, 25, 31, 218); color: #efe5cc; "
                "border: 1px solid #6e634c; border-radius: 4px; padding: 2px 8px; "
                "font-size: 10px; font-weight: bold;"
            )

        eta = state.level_up_eta(now_wall)
        xp_next = eta["xp_to_next"]
        xph = float(eta["xph"])
        eta_mode = str(eta.get("mode", "normal"))
        fights_left = eta["fights_left"]
        mins_left = eta["mins_left"]
        avg_xp_fight = int(eta["avg_xp_fight"])
        normal_left = eta.get("normal_fights_left")
        normal_mins = eta.get("normal_mins_left")
        rifts_left = eta.get("rifts_left")
        self.hero_xp_bar.setValue(int(eta["progress_pct"]))
        if eta_mode == "rift":
            self.hero_xp_title_lbl.setText(f"XP · {tr('rift_tag')}")
            self.hero_xp_title_lbl.setStyleSheet(
                "color: #ddb0ff; font-size: 9px; font-weight: bold; letter-spacing: 0.4px; "
                "background: transparent; border: none;"
            )
            self.hero_xp_bar.setStyleSheet(
                "QProgressBar { background: rgba(10, 14, 20, 232); "
                "border: 1px solid rgba(176, 118, 255, 130); border-radius: 3px; }"
                "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                "stop:0 #9c52f2, stop:0.55 #c87aff, stop:1 #68dce8); border-radius: 2px; }"
            )
        else:
            self.hero_xp_title_lbl.setText(tr("xp_lvl_card_title"))
            self.hero_xp_title_lbl.setStyleSheet(
                "color: #8ee0be; font-size: 9px; font-weight: bold; letter-spacing: 0.4px; "
                "background: transparent; border: none;"
            )
            self.hero_xp_bar.setStyleSheet(
                "QProgressBar { background: rgba(10, 14, 20, 232); "
                "border: 1px solid rgba(92, 168, 178, 105); border-radius: 3px; }"
                "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                "stop:0 #4dc47e, stop:0.55 #62d8cf, stop:1 #f5dc82); border-radius: 2px; }"
            )
        if ses.xp > 0:
            self.hero_xp_rate_lbl.setText(
                f"{fmt_compact(xph)}/h" if xph > 0 else f"+{fmt_compact(ses.xp)}"
            )
            self.hero_xp_rate_lbl.setToolTip(
                f"+{fmt_compact(ses.xp)} XP · {fmt_compact(xph)}/h"
            )
        else:
            self.hero_xp_rate_lbl.setText("0 XP")
            self.hero_xp_rate_lbl.setToolTip("")

        gk_sign = "+" if glb.kamas >= 0 else ""
        pj_note = (
            f'<br><span style="color:#d6c79a;">{html.escape(tr("scope_global"))} '
            f'({html.escape(tr_chars_count(glb.characters_count))}): {gk_sign}{fmt_compact(glb.kamas)} K</span>'
            if glb.characters_count > 1
            else ""
        )
        if fights_left is not None and xp_next is not None and xp_next > 0:
            mins_span = (
                f' <span style="color:#78daf0; font-size:10px;">· ~{mins_left} min</span>'
                if mins_left is not None
                else ""
            )
            if eta_mode == "rift":
                rift_txt = (
                    tr("xp_rifts_remaining_one")
                    if fights_left == 1
                    else tr("xp_rifts_remaining", n=fights_left)
                )
                r_min = (
                    f' <span style="color:#78daf0; font-size:9.5px;">· ~{mins_left}m</span>'
                    if mins_left is not None
                    else ""
                )
                self.hero_xp_eta_lbl.setText(
                    f'<span style="color:#f0d4ff;">{html.escape(rift_txt)}</span>'
                    f"{r_min}"
                )
                if normal_left is not None:
                    norm_ref = tr("xp_or_normal_fights", n=normal_left)
                    if normal_mins is not None:
                        norm_ref += f" (~{normal_mins}m)"
                    self.hero_xp_lbl.setText(
                        f'<span style="color:#96f0b6;">{html.escape(norm_ref)}</span><br/>'
                        f'<span style="color:#8cd4e8;">{html.escape(tr("xp_banner_remaining", xp=fmt_compact(xp_next)))}</span>{pj_note}'
                    )
                else:
                    self.hero_xp_lbl.setText(
                        f'<span style="color:#cfa8f2;">{html.escape(tr("xp_per_rift_short", avg=fmt_compact(avg_xp_fight), rem=fmt_compact(xp_next)))}</span>{pj_note}'
                    )
            else:
                self.hero_xp_eta_lbl.setText(
                    f'<span style="color:#96f0b6;">{html.escape(tr("xp_fights_remaining", n=fights_left))}</span>'
                    f"{mins_span}"
                )
                eta_short = (
                    tr("xp_eta_short", fights=fights_left, mins=mins_left)
                    if mins_left is not None
                    else tr("xp_eta_fights_only", fights=fights_left)
                )
                rift_ref = ""
                if rifts_left is not None:
                    r_str = (
                        tr("xp_or_rift_one")
                        if rifts_left == 1
                        else tr("xp_or_rifts", n=rifts_left)
                    )
                    rift_ref = f' <span style="color:#cfa8f2;">· {html.escape(r_str)}</span>'
                self.hero_xp_lbl.setText(
                    f'<span style="color:#8cd4e8;">{html.escape(tr("xp_per_fight_short", avg=fmt_compact(avg_xp_fight), rem=fmt_compact(xp_next)))}</span>'
                    f' <span style="color:#7f929b;">({html.escape(eta_short)})</span>{rift_ref}{pj_note}'
                )
        elif xp_next is not None and xp_next > 0:
            self.hero_xp_eta_lbl.setText(
                f'<span style="color:#78daf0;">{html.escape(tr("rew_next_lvl"))}: {fmt_compact(xp_next)}</span>'
            )
            self.hero_xp_lbl.setText(
                f'<span style="color:#8d9aa4;">{html.escape(tr("xp_idle_hint"))}</span>{pj_note}'
            )
        else:
            self.hero_xp_eta_lbl.setText(
                f'<span style="color:#8ce88a;">+{fmt_compact(ses.xp)} XP</span>'
                if ses.xp > 0
                else f'<span style="color:#8d9aa4; font-size:10px;">{html.escape(tr("xp_idle_hint"))}</span>'
            )
            self.hero_xp_lbl.setText(
                f'<span style="color:#9ea3ab;">{html.escape(tr("rew_next_lvl"))}: —</span>{pj_note}'
            )

        # Compact live Horizontal Telemetry Summary Ribbon
        sep = '   <span style="color:#524b3d;">|</span>   '
        kph_val = glb.kamas_per_hour
        kph_s = "+" if kph_val >= 0 else ""
        dps_now = fight.dps(now_wall if (fight and fight.active) else None) if fight else 0.0
        wl_txt = f"{ses.wins}{tr('win_short')}/{ses.defeats}{tr('loss_short')}"
        drops_txt = f"{glb.drops_count} {tr('obj_short')}"
        comb_word = tr("combats_word").lower()
        self.telemetry_summary_lbl.setText(
            f'{_mini_pill(tr("kpi_balance"), wl_txt, "#f5efe0")}'
            f'{sep}{_mini_pill("DPS", f"{fmt_int(dps_now)}/s", "#6fc2e8")}'
            f'{sep}{_mini_pill(tr("kpi_global_kamas"), f"{gk_sign}{fmt_compact(glb.kamas)} ({kph_s}{fmt_compact(kph_val)}/h)", "#e8d189")}'
            f'{sep}{_mini_pill(tr("kpi_global_loot"), drops_txt, "#9be0b0")}'
            f'{sep}<span style="color:#d9cca6;">{html.escape(tr_chars_count(glb.characters_count))} · {glb.fights} {html.escape(comb_word)}</span>'
        )

        enemy_txt = localized_enemy_summary(fight) if fight is not None else tr("no_combat")
        self.combat_enemy_badge.setText(enemy_txt)
        self.combat_enemy_badge.setToolTip(enemy_txt)

        unread = self.main._unread_alerts
        if unread != self._last_alerts_unread:
            self._last_alerts_unread = unread
            if unread:
                self.top_alerts_btn.setText(str(unread) if self._alerts_has_icon else f"🔔 {unread}")
                self.top_alerts_btn.setToolTip(tr("alerts_unread", n=unread))
                self.top_alerts_btn.setStyleSheet(self._top_alerts_active_css)
            else:
                self.top_alerts_btn.setText("" if self._alerts_has_icon else "🔔")
                self.top_alerts_btn.setToolTip(tr("alerts_btn"))
                self.top_alerts_btn.setStyleSheet(self._top_tool_css)

        self.timer_strip.update_timers(
            state,
            self.main.stopwatch,
            now_wall,
            records=recs,
            last_pb_fight_num=self.main._last_pb_fight_num,
        )
        cur_tab = self.main_stack.currentIndex()
        dirty = getattr(self, "_dirty_tabs", None)
        if dirty is None:
            dirty = set()
            self._dirty_tabs = dirty

        if not defer_hidden_tabs or cur_tab == 0:
            self.combat_view.update_fight(
                fight, ses, rebuild_lists, now_wall, records=recs,
                hide_name=bool(self.main.cfg.get("hide_player_name")),
            )
            dirty.discard(0)
        elif rebuild_lists:
            dirty.add(0)

        self._refresh_rail_context(state, fight, ses, glb, now_wall)
        if not defer_hidden_tabs or cur_tab == 1:
            self.loot_view.update_loot(
                fight,
                ses,
                glb,
                rebuild=rebuild_lists,
                farm_goal=self.main.cfg.get("farm_goal"),
                item_prices=self.main.cfg.get("item_prices"),
            )
            self.session_view.update_session(
                ses, rebuild_lists, now_wall, fight_history=state.fight_history
            )
            self.global_session_view.update_global(state, now_wall, rebuild=rebuild_lists)
            n_chars = int(glb.characters_count or 0)
            self.btn_char_sub_global.setText(
                f"{tr('tab_global_session')} ({n_chars})" if n_chars > 0 else tr("tab_global_session")
            )
            dirty.discard(1)
        elif rebuild_lists:
            dirty.add(1)

        if not defer_hidden_tabs or cur_tab == 4:
            self.splits_view.update_splits(
                state,
                recs,
                self.main.stopwatch,
                now_wall,
                last_pb_fight_num=self.main._last_pb_fight_num,
                rebuild=rebuild_lists,
            )
            dirty.discard(4)
        elif rebuild_lists:
            dirty.add(4)

        if not defer_hidden_tabs or cur_tab == 2:
            if not defer_hidden_tabs or self._hist_sub_idx == 0:
                self.history_view.update_history(
                    state, rebuild_lists, now_wall,
                    hide_name=bool(self.main.cfg.get("hide_player_name")),
                )
            if not defer_hidden_tabs or self._hist_sub_idx == 1:
                self.ranking_history_view.update_ranking(
                    state,
                    force=False,
                    hide_name=bool(self.main.cfg.get("hide_player_name")),
                )
            if not defer_hidden_tabs or self._hist_sub_idx == 2:
                self.profitability_view.update_profitability(
                    state,
                    item_prices=self.main.cfg.get("item_prices"),
                    force=False,
                )
            dirty.discard(2)
        elif rebuild_lists:
            dirty.add(2)

        if not defer_hidden_tabs or cur_tab == 3:
            self.alerts_view.update_alerts(state, self.main.cfg, force=rebuild_lists)
            dirty.discard(3)
        elif rebuild_lists:
            dirty.add(3)

        if not defer_hidden_tabs or cur_tab == 5:
            self.theorycraft_view.update_theorycraft(state, self.main.cfg, force=False)
            dirty.discard(5)
        elif rebuild_lists:
            dirty.add(5)
        self._sync_narrator_bar(now_wall)
        self._sync_modes_page()

        self.ip_footer_lbl.setText(
            tr("ip_footer_dash", name=pname, chars=glb.characters_count, fights=glb.fights)
        )

    def closeEvent(self, event) -> None:
        self._save_window_geom()
        if self.main._quitting_app:
            super().closeEvent(event)
            return
        choice = self.main.handle_close_request(self)
        if choice == "quit":
            event.accept()
            return
        event.ignore()

    def start_tutorial(self) -> None:
        """Launch or replay the interactive spotlight focus tutorial over DashboardWindow."""
        if getattr(self, "_tutorial_overlay", None) is None:
            self._tutorial_overlay = _TutorialOverlay(self)
        self._tutorial_overlay.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        ov = getattr(self, "_tutorial_overlay", None)
        if ov is not None and ov.isVisible():
            ov.sync_geometry()


class _TutorialOverlay(QWidget):
    """Interactive spotlight focus-mode tutorial highlighting key KrosmoLens areas step by step."""

    def __init__(self, dash: DashboardWindow) -> None:
        super().__init__(dash)
        self._dash = dash
        self._step_idx: int = 0
        self._spot_rect: QRect = QRect()
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setFocusPolicy(Qt.StrongFocus)

        self._card = QFrame(self)
        self._card.setFixedWidth(365)
        self._card.setStyleSheet(
            "QFrame { background: rgba(20, 24, 32, 248); border: 2px solid #e8d189; "
            "border-radius: 8px; }"
        )
        cl = QVBoxLayout(self._card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(7)

        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        self._badge_lbl = QLabel("1 / 7")
        self._badge_lbl.setStyleSheet(
            "background: rgba(34, 135, 151, 210); color: #ffffff; border: 1px solid #6ec7b4; "
            "border-radius: 4px; padding: 2px 7px; font-size: 9px; font-weight: bold;"
        )
        hdr.addWidget(self._badge_lbl)
        self._title_lbl = QLabel("")
        self._title_lbl.setStyleSheet(
            "color: #f6e29c; font-size: 12px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(self._title_lbl, 1)
        cl.addLayout(hdr)

        self._body_lbl = QLabel("")
        self._body_lbl.setWordWrap(True)
        self._body_lbl.setStyleSheet(
            "color: #e4ded0; font-size: 10.5px; line-height: 1.35; background: transparent; border: none;"
        )
        cl.addWidget(self._body_lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        sec_css = (
            "QPushButton { background: #232832; color: #cfd6e0; border: 1px solid #48505e; "
            "border-radius: 4px; padding: 4px 10px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { border-color: #e8d189; color: #ffffff; }"
            "QPushButton:disabled { color: #5b6370; border-color: #2c313b; }"
        )
        pri_css = (
            "QPushButton { background: rgba(98, 86, 56, 235); color: #fff6dc; border: 1px solid #e8d189; "
            "border-radius: 4px; padding: 4px 13px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(124, 108, 70, 248); }"
        )
        self._skip_btn = QPushButton(tr("tut_skip"))
        self._skip_btn.setCursor(Qt.PointingHandCursor)
        self._skip_btn.setStyleSheet(sec_css)
        self._skip_btn.clicked.connect(self.finish)
        btn_row.addWidget(self._skip_btn)
        btn_row.addStretch(1)

        self._prev_btn = QPushButton(tr("tut_prev"))
        self._prev_btn.setCursor(Qt.PointingHandCursor)
        self._prev_btn.setStyleSheet(sec_css)
        self._prev_btn.clicked.connect(self.prev_step)
        btn_row.addWidget(self._prev_btn)

        self._next_btn = QPushButton(tr("tut_next"))
        self._next_btn.setCursor(Qt.PointingHandCursor)
        self._next_btn.setStyleSheet(pri_css)
        self._next_btn.clicked.connect(self.next_step)
        btn_row.addWidget(self._next_btn)
        cl.addLayout(btn_row)
        self.hide()

    def _steps(self) -> list[tuple[int | None, Any, str, str]]:
        d = self._dash
        return [
            (None, lambda: d.title_bar, "tut_s1_title", "tut_s1_body"),
            (None, lambda: d.hero_xp_card, "tut_s2_title", "tut_s2_body"),
            (None, lambda: getattr(d, "rail_context_card", None), "tut_rail_ctx_title", "tut_rail_ctx_body"),
            (0, lambda: d.main_tabs, "tut_tab0_title", "tut_tab0_body"),
            (1, lambda: d.main_tabs, "tut_tab1_title", "tut_tab1_body"),
            (2, lambda: d.main_tabs, "tut_tab3_title", "tut_tab3_body"),
            (3, lambda: d.main_tabs, "tut_tab4_title", "tut_tab4_body"),
            (4, lambda: d.main_tabs, "tut_tab5_title", "tut_tab5_body"),
            (5, lambda: d.main_tabs, "tut_tab6_title", "tut_tab6_body"),
            (6, lambda: d.main_tabs, "tut_tab7_title", "tut_tab7_body"),
            (7, lambda: d.main_tabs, "tut_tab_settings_title", "tut_tab_settings_body"),
            (None, lambda: d.narrator_bar, "tut_s7_title", "tut_s7_body"),
        ]

    def start(self) -> None:
        self._step_idx = 0
        self.sync_geometry()
        self.show()
        self.raise_()
        self._apply_step()

    def sync_geometry(self) -> None:
        self.setGeometry(self._dash.rect())
        self._recompute_spotlight()

    def _recompute_spotlight(self) -> None:
        steps = self._steps()
        if not (0 <= self._step_idx < len(steps)):
            return
        _tab, getter, _tk, _bk = steps[self._step_idx]
        target = getter()
        if target is None or not target.isVisible():
            self._spot_rect = QRect(self.width() // 2 - 140, self.height() // 2 - 50, 280, 100)
        else:
            tl = target.mapTo(self._dash, QPoint(0, 0))
            self._spot_rect = QRect(tl, target.size()).adjusted(-6, -6, 6, 6)
        self._position_card()
        self.update()

    def _position_card(self) -> None:
        self._card.adjustSize()
        cw = self._card.width()
        ch = self._card.height()
        sr = self._spot_rect
        pad = 14
        # Prefer below -> above -> right -> left -> centered
        if sr.bottom() + pad + ch <= self.height() - 10:
            cx = max(12, min(self.width() - cw - 12, sr.center().x() - cw // 2))
            cy = sr.bottom() + pad
        elif sr.top() - pad - ch >= 10:
            cx = max(12, min(self.width() - cw - 12, sr.center().x() - cw // 2))
            cy = sr.top() - pad - ch
        elif sr.right() + pad + cw <= self.width() - 10:
            cx = sr.right() + pad
            cy = max(12, min(self.height() - ch - 12, sr.center().y() - ch // 2))
        elif sr.left() - pad - cw >= 10:
            cx = sr.left() - pad - cw
            cy = max(12, min(self.height() - ch - 12, sr.center().y() - ch // 2))
        else:
            cx = max(12, (self.width() - cw) // 2)
            cy = max(12, min(self.height() - ch - 12, self.height() - ch - 28))
        self._card.move(cx, cy)

    def _apply_step(self) -> None:
        steps = self._steps()
        total = len(steps)
        tab_idx, _getter, tk, bk = steps[self._step_idx]
        if tab_idx is not None and self._dash.main_tabs.current_index() != tab_idx:
            self._dash.main_tabs.set_current(tab_idx, animate=False, emit=True)
            QApplication.processEvents()
        self._badge_lbl.setText(f"{self._step_idx + 1} / {total}")
        self._title_lbl.setText(tr(tk))
        self._body_lbl.setText(tr(bk))
        self._skip_btn.setText(tr("tut_skip"))
        self._prev_btn.setText(tr("tut_prev"))
        self._prev_btn.setEnabled(self._step_idx > 0)
        self._next_btn.setText(tr("tut_finish") if self._step_idx >= total - 1 else tr("tut_next"))
        self._recompute_spotlight()

    def next_step(self) -> None:
        if self._step_idx >= len(self._steps()) - 1:
            self.finish()
            return
        self._step_idx += 1
        self._apply_step()

    def prev_step(self) -> None:
        if self._step_idx > 0:
            self._step_idx -= 1
            self._apply_step()

    def finish(self) -> None:
        self.hide()
        self._dash.main.cfg["tutorial_completed"] = True
        save_config(self._dash.main.cfg_path, self._dash.main.cfg)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.finish()
            return
        if event.key() in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter):
            self.next_step()
            return
        if event.key() == Qt.Key_Left:
            self.prev_step()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        hole = QPainterPath()
        hole.addRoundedRect(QRectF(self._spot_rect), 8.0, 8.0)
        mask = full.subtracted(hole)
        p.fillPath(mask, QColor(8, 11, 16, 198))
        p.setPen(QPen(QColor(244, 212, 132, 235), 2.2))
        p.drawRoundedRect(QRectF(self._spot_rect), 8.0, 8.0)
        p.setPen(QPen(QColor(92, 196, 180, 140), 4.0))
        p.drawRoundedRect(QRectF(self._spot_rect).adjusted(-2, -2, 2, 2), 10.0, 10.0)
