"""Dedicated Themed Frameless 16:9 Full-Window Second-Screen Cockpit for KrosmoLens."""

from __future__ import annotations

import html
import time
from typing import TYPE_CHECKING, Any

from PyQt5.QtCore import QEvent, QPoint, QRect, QRectF, Qt
from PyQt5.QtGui import QColor, QIcon, QMouseEvent, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from art import (
    DOFUS_CATALOG,
    dofus_accent,
    dofus_label,
    load_breed_background,
    load_breed_icon,
    load_class_info,
    load_dofus_qpixmap,
    load_full_character_art,
    load_game_qpixmap,
    load_lang_flag_qpixmap,
    pil_to_qpixmap,
)
from audio import save_config
from narrator import VOICE_FX_PRESETS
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
    _WakfuAnimatedStack,
    _WakfuAnimatedTabBar,
    _WakfuCopperBar,
    _WakfuHeaderBar,
    _WakfuShellFrame,
    fmt_compact,
    fmt_int,
    get_official_legal_urls,
    localized_enemy_summary,
    open_external_url,
)
from krosmolens import (
    AlertsView,
    FightDetailView,
    GlobalSessionView,
    HistoryView,
    LootView,
    PartyView,
    SessionTabView,
    SplitsView,
    StatesView,
    TimerStripWidget,
    _HeroArtStage,
    _make_segmented_pill_css,
    _open_character_image_menu,
)

if TYPE_CHECKING:
    from krosmolens import OverlayWindow

_NEO_CARD_QSS = (
    "QFrame#neoCard { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
    "stop:0 rgba(34, 38, 45, 248), stop:1 rgba(23, 26, 32, 252)); "
    "border: 1px solid #39404b; border-top: 1px solid #6b614b; border-radius: 6px; }"
)

_RIBBON_QSS = (
    "QFrame#ribbonCard { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
    "stop:0 rgba(31, 35, 42, 245), stop:1 rgba(22, 25, 31, 250)); "
    "border: 1px solid #383e48; border-radius: 6px; }"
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

    hdr = _WakfuCopperBar(card, height=28)
    hl = QHBoxLayout(hdr)
    hl.setContentsMargins(9, 2, 9, 2)
    hl.setSpacing(6)

    pm = load_game_qpixmap(icon_name, 13, "#f4e3a8")
    if pm is not None and not pm.isNull():
        il = QLabel()
        il.setPixmap(pm)
        il.setFixedSize(13, 13)
        il.setStyleSheet("background: transparent; border: none;")
        hl.addWidget(il)

    is_key = has_key(title)
    disp = tr(title) if is_key else title
    tl = QLabel(disp.upper())
    tip_k = f"tip_{title}" if is_key and has_key(f"tip_{title}") else None
    if is_key or tip_k:
        _bind_i18n(tl, title if is_key else "", upper=True, tip_key=tip_k)
    tl.setStyleSheet(
        "color: #fbf4e2; font-size: 10px; font-weight: bold; "
        "letter-spacing: 0.6px; background: transparent; border: none;"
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

        self._shell_layout = QVBoxLayout(self.shell_frame)
        self._shell_layout.setContentsMargins(8, 6, 8, 6)
        self._shell_layout.setSpacing(6)

        self.title_bar = self._build_themed_title_bar()
        self.title_bar.setMouseTracking(True)
        self._shell_layout.addWidget(self.title_bar)

        self.telemetry_ribbon = self._build_telemetry_ribbon()
        self._shell_layout.addWidget(self.telemetry_ribbon)

        self.narrator_bar = self._build_narrator_bar()
        self._shell_layout.addWidget(self.narrator_bar)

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

        self.char_selector = _bind_i18n(QComboBox(), tip_key="char_combo_tip")
        self.char_selector.setCursor(Qt.PointingHandCursor)
        self.char_selector.setMinimumWidth(100)
        self.char_selector.setMaximumWidth(150)
        self.char_selector.setStyleSheet(
            "QComboBox { background: rgba(20, 24, 30, 224); color: #f6e29c; "
            "border: 1px solid #6f644d; border-radius: 4px; padding: 2px 7px; "
            "font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #e8d189; }"
            "QComboBox::drop-down { border: none; width: 16px; }"
            "QComboBox QAbstractItemView { background: #1d2128; color: #f5efe1; "
            "selection-background-color: #4c4435; border: 1px solid #756950; }"
        )
        self.char_selector.activated[str].connect(self.main.select_character_profile)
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
            "QPushButton { background: rgba(24, 28, 34, 218); color: #efe8d8; "
            "border: 1px solid rgba(128, 118, 94, 170); border-radius: 4px; font-size: 10px; "
            "font-weight: bold; padding: 3px 8px; }"
            "QPushButton:hover { background: rgba(74, 66, 51, 232); border-color: #e8d189; color: #ffffff; }"
            "QPushButton::menu-indicator { image: none; width: 0px; }"
        )
        self._top_alerts_active_css = (
            "QPushButton { background: rgba(112, 82, 34, 230); color: #fff4cc; "
            "border: 1px solid #f0c96e; border-radius: 4px; font-size: 10px; "
            "font-weight: bold; padding: 3px 8px; }"
            "QPushButton:hover { background: rgba(136, 100, 42, 240); border-color: #ffe8a3; color: #ffffff; }"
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
            lambda: self.main_tabs.set_current(4, animate=True, emit=True)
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
        self.timer_strip.setMinimumWidth(265)
        self.timer_strip.setMaximumWidth(355)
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

        # --- LEFT RAIL: Wakfu Hero Portrait + Compact XP + Unified [States | Party] Panel ---
        hero_rail = QFrame()
        hero_rail.setObjectName("neoCard")
        hero_rail.setStyleSheet(_NEO_CARD_QSS)
        hero_rail.setMinimumWidth(252)
        hero_rail.setMaximumWidth(318)
        hr_lay = QVBoxLayout(hero_rail)
        hr_lay.setContentsMargins(9, 9, 9, 9)
        hr_lay.setSpacing(8)

        self.hero_stage = _HeroArtStage(hero_rail, compact=True)
        self.hero_stage.setMinimumHeight(152)
        self.hero_stage.setMaximumHeight(192)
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
            "stop:0 rgba(19, 29, 35, 225), stop:1 rgba(15, 20, 27, 232)); "
            "border: 1px solid rgba(94, 184, 152, 95); border-radius: 7px; }"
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
        self.hero_xp_eta_lbl.setStyleSheet(
            "color: #f4f7f4; font-size: 11px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        xp_lay.addWidget(self.hero_xp_eta_lbl)

        self.hero_xp_bar = QProgressBar()
        self.hero_xp_bar.setRange(0, 100)
        self.hero_xp_bar.setValue(0)
        self.hero_xp_bar.setTextVisible(False)
        self.hero_xp_bar.setFixedHeight(6)
        self.hero_xp_bar.setStyleSheet(
            "QProgressBar { background: rgba(11, 15, 20, 230); "
            "border: 1px solid rgba(72, 118, 114, 115); border-radius: 3px; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 #49c47c, stop:0.65 #5cd4c4, stop:1 #7ce4f2); border-radius: 2px; }"
        )
        xp_lay.addWidget(self.hero_xp_bar)

        self.hero_xp_lbl = QLabel("")
        self.hero_xp_lbl.setTextFormat(Qt.RichText)
        self.hero_xp_lbl.setWordWrap(True)
        self.hero_xp_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.hero_xp_lbl.setStyleSheet(
            "color: #a8b7be; font-size: 9px; background: transparent; border: none;"
        )
        xp_lay.addWidget(self.hero_xp_lbl)
        hr_lay.addWidget(self.hero_xp_card)

        # Unified spacious tactical drawer: [Estados | Grupo] tabs sharing full vertical height
        self.rail_tactical_card = QFrame()
        self.rail_tactical_card.setObjectName("railTacticalCard")
        self.rail_tactical_card.setStyleSheet(
            "QFrame#railTacticalCard { background: rgba(16, 20, 26, 215); "
            "border: 1px solid rgba(72, 82, 96, 120); border-radius: 7px; }"
        )
        rt_lay = QVBoxLayout(self.rail_tactical_card)
        rt_lay.setContentsMargins(7, 7, 7, 7)
        rt_lay.setSpacing(6)

        rt_tabs = QHBoxLayout()
        rt_tabs.setContentsMargins(0, 0, 0, 0)
        rt_tabs.setSpacing(4)
        self._rail_tab_idx = 0
        self.btn_rail_states = QPushButton(tr("rail_tab_states"))
        self.btn_rail_party = QPushButton(tr("rail_tab_party"))
        for idx, (btn, ico_nm) in enumerate(
            ((self.btn_rail_states, "spell"), (self.btn_rail_party, "flag"))
        ):
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(23)
            pm = load_game_qpixmap(ico_nm, 11, "#e8d189")
            if pm is not None and not pm.isNull():
                btn.setIcon(QIcon(pm))
                btn.setIconSize(pm.size())
            btn.clicked.connect(lambda _c=False, i=idx: self._set_rail_tab(i))
            rt_tabs.addWidget(btn, 1)
        rt_lay.addLayout(rt_tabs)

        self.rail_tactical_stack = QStackedWidget()
        self.rail_tactical_stack.setStyleSheet("background: transparent;")
        self.states_view = StatesView(
            scope="all",
            on_edit_rule=self.main._edit_state_rule,
            on_toggle_sound=self.main._toggle_state_expire_sound,
        )
        self.party_view = PartyView()
        self.rail_tactical_stack.addWidget(self.states_view)
        self.rail_tactical_stack.addWidget(self.party_view)
        self.rail_tactical_stack.setCurrentIndex(0)
        rt_lay.addWidget(self.rail_tactical_stack, 1)
        self._sync_rail_tab_styles()
        hr_lay.addWidget(self.rail_tactical_card, 1)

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
            ("global", "compass", "dash_tab_global"),
            ("history", "history", "dash_tab_history"),
            ("group_alerts", "flag", "dash_tab_group_alerts"),
            ("records_notes", "trophy", "dash_tab_records_notes"),
            ("theorycraft", "crit", "dash_tab_theorycraft"),
            ("modes", "cog", "dash_tab_modes"),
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
            "QFrame#combatStageCard { background: rgba(20, 24, 31, 236); "
            "border: 1px solid rgba(76, 86, 100, 130); border-radius: 8px; }"
        )
        c_body = QVBoxLayout(combat_card)
        c_body.setContentsMargins(10, 10, 10, 8)
        c_body.setSpacing(0)
        self.combat_view = FightDetailView(
            show_session_compare=True,
            landscape=True,
            on_export_png=self._export_current_fight_png,
        )
        self.combat_png_btn = self.combat_view.export_png_btn
        self.combat_scroll = _fit_scroll(self.combat_view)
        c_body.addWidget(self.combat_scroll, 1)
        self.main_stack.addWidget(combat_card)

        # Page 1: Character Run + Loot side-by-side
        char_split = QSplitter(Qt.Horizontal)
        char_split.setChildrenCollapsible(False)
        char_split.setHandleWidth(5)
        char_split.setStyleSheet(_SPLITTER_QSS)
        self.session_view = SessionTabView(self.main._export_json, self.main._export_csv)
        ses_card, ses_b = _make_neo_card("tab_character", "timeline")
        ses_b.addWidget(_fit_scroll(self.session_view), 1)
        self.loot_view = LootView(on_set_goal=self.main.set_farm_goal)
        loot_card, loot_b = _make_neo_card("tab_loot", "collect")
        loot_b.addWidget(self.loot_view, 1)
        char_split.addWidget(ses_card)
        char_split.addWidget(loot_card)
        char_split.setSizes([490, 440])
        self.main_stack.addWidget(char_split)

        # Page 2: Global Multi-Character Session (index 2 preserves upper_deck.select_tab(2))
        self.global_session_view = GlobalSessionView(
            on_select_character=self.main.select_character_profile,
            on_reset_global=self.main.reset_global_session,
        )
        glb_card, glb_b = _make_neo_card("tab_global_session", "compass")
        glb_b.addWidget(self.global_session_view, 1)
        self.main_stack.addWidget(glb_card)

        # Page 3: 16:9 Master-Detail Fight History Inspector
        hist_split = QSplitter(Qt.Horizontal)
        hist_split.setChildrenCollapsible(False)
        hist_split.setHandleWidth(5)
        hist_split.setStyleSheet(_SPLITTER_QSS)
        self.history_detail_view = FightDetailView(show_session_compare=False, landscape=True)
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
        hist_split.setSizes([340, 590])
        self.main_stack.addWidget(hist_split)

        # Page 4: Chat Alerts full-width (party tactical board lives in the left rail)
        self.alerts_view = AlertsView(
            self.main._open_alert_config,
            self.main._clear_alerts,
            on_add_friend=self.main.add_watched_friend,
        )
        al_card, al_b = _make_neo_card("tab_alerts", "bell")
        al_b.addWidget(self.alerts_view, 1)
        self.main_stack.addWidget(al_card)

        # Page 5: Dungeon Records / PB (left) + Notes (right)
        rn_split = QSplitter(Qt.Horizontal)
        rn_split.setChildrenCollapsible(False)
        rn_split.setHandleWidth(5)
        rn_split.setStyleSheet(_SPLITTER_QSS)
        self.splits_view = SplitsView(
            self.main._save_dungeon_split, self.main._delete_record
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

        # Page 6: Theorycraft (Visual Equipador + Empirical Analysis + A/B Comparator + Damage Calculator)
        self.theorycraft_view = TheorycraftView(
            base_dir=self.main.base_dir,
            on_set_active_build=self.main.set_active_build_tag,
            on_tag_recent=self.main.tag_recent_fights_as_build,
            on_save_calc=self.main.save_theorycraft_calc,
            on_save_builds=self.main.save_builder_builds,
        )
        self.main_stack.addWidget(self.theorycraft_view)
        self.main_stack.currentChanged.connect(self._on_main_tab_changed)

        # Page 7: Integrated Modos / Centro (Modo General · Modo Narrador · Modo Píldoras)
        self.modes_page = self._build_modes_center_page()
        self.main_stack.addWidget(self.modes_page)

        self.main_tabs.set_current(0, animate=False, emit=False)
        self.main_stack.setCurrentIndex(0)
        rs_lay.addWidget(self.main_stack, 1)

        # Compatibility adapters for callers expecting upper_deck / lower_deck
        self.upper_deck = _DeckTabAdapter(self.main_tabs, self.main_stack)
        self.lower_deck = _DeckTabAdapter(
            self.main_tabs, self.main_stack, index_map={0: 3, 1: 4, 2: 5}
        )

        split.addWidget(hero_rail)
        split.addWidget(right_stage)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([262, 959])
        return split

    def _build_modes_center_page(self) -> QWidget:
        """Integrated Central HUB tab for Modo General, Modo Narrador, and Modo Píldoras."""
        page = QWidget()
        page.setStyleSheet("background: transparent;")
        row = QHBoxLayout(page)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(7)

        sub_css = (
            "color: #b7bec7; font-size: 10px; background: transparent; border: none;"
        )
        combo_css = (
            "QComboBox { background: #1d2128; color: #f4e6bf; "
            "border: 1px solid #575041; border-radius: 4px; padding: 3px 8px; "
            "font-size: 10px; font-weight: bold; }"
            "QComboBox:hover { border-color: #e8d189; }"
            "QComboBox::drop-down { border: none; width: 16px; }"
            "QComboBox QAbstractItemView { background: #1d2128; color: #f5efe1; "
            "selection-background-color: #4c4435; border: 1px solid #756950; }"
        )
        ctrl_css = (
            "QPushButton { background: #232730; color: #ece5d5; "
            "border: 1px solid #484f5b; border-radius: 4px; "
            "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
            "QPushButton:hover { background: #463f31; border-color: #e8d189; color: #ffffff; }"
        )
        gold_btn_css = (
            "QPushButton { background: rgba(102, 88, 58, 225); color: #fff6dc; "
            "border: 1px solid #d9c079; border-radius: 4px; "
            "font-size: 10px; font-weight: bold; padding: 5px 10px; }"
            "QPushButton:hover { background: rgba(132, 114, 74, 240); border-color: #f8e7ac; }"
        )
        chk_css = (
            "QCheckBox { color: #e9e3d5; font-size: 10px; spacing: 6px; background: transparent; }"
            "QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; "
            "border: 1px solid #5b5546; background: #181c22; }"
            "QCheckBox::indicator:checked { "
            "background: qradialgradient(cx:0.5, cy:0.5, radius:0.46, fx:0.5, fy:0.5, "
            "stop:0 #f6e7ad, stop:0.55 #5fc9b2, stop:0.68 #1c282b, stop:1 #1c282b); "
            "border: 1px solid #7ee0c8; }"
            "QCheckBox::indicator:hover { border-color: #e8d189; }"
        )

        # --- CARD 1: MODO GENERAL ---
        gen_card, gen_b = _make_neo_card("modes_general_title", "dungeon")
        gen_sub = _bind_i18n(QLabel(tr("modes_general_sub")), "modes_general_sub")
        gen_sub.setWordWrap(True)
        gen_sub.setStyleSheet(sub_css)
        gen_b.addWidget(gen_sub)

        gen_badge = _bind_i18n(
            QLabel(tr("modes_general_badge")), "modes_general_badge"
        )
        gen_badge.setAlignment(Qt.AlignCenter)
        gen_badge.setFixedHeight(24)
        gen_badge.setStyleSheet(
            "background: rgba(40, 88, 78, 215); color: #ebfbf5; "
            "border: 1px solid #6ec7b4; border-radius: 4px; "
            "font-size: 10px; font-weight: bold;"
        )
        gen_b.addWidget(gen_badge)

        dofus_card = QPushButton()
        dofus_card.setCursor(Qt.PointingHandCursor)
        dofus_card.setFixedHeight(34)
        dofus_card.setStyleSheet(
            "QPushButton { background: rgba(34, 32, 27, 215); border: 1px solid #5c5340; "
            "border-radius: 5px; padding: 3px 8px; text-align: left; }"
            "QPushButton:hover { background: rgba(54, 49, 38, 232); border-color: #e8d189; }"
        )
        dofus_card.clicked.connect(self.main._open_dofus_picker)
        dc_row = QHBoxLayout(dofus_card)
        dc_row.setContentsMargins(8, 2, 8, 2)
        dc_row.setSpacing(7)
        self._rail_dofus_ico = QLabel()
        self._rail_dofus_ico.setFixedSize(20, 20)
        self._rail_dofus_ico.setStyleSheet("background: transparent; border: none;")
        dc_row.addWidget(self._rail_dofus_ico)
        self.ribbon_dofus_lbl = QLabel(dofus_label("emeraude"))
        self.ribbon_dofus_lbl.setStyleSheet(
            "color: #f4e2a4; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        dc_row.addWidget(self.ribbon_dofus_lbl, 1)
        gen_b.addWidget(dofus_card)

        util_grid = QGridLayout()
        util_grid.setSpacing(5)
        for idx, (lbl_key, ico, cb) in enumerate(
            (
                ("tool_json", "book", self.main._export_json),
                ("tool_csv", "collect", self.main._export_csv),
                ("btn_clear_history", "history", lambda: self.main._open_clear_history_dialog(self)),
                ("tool_alerts_cfg", "bell", self.main._open_alert_config),
                ("tool_wakfu_dir", "collect", lambda: self.main._pick_wakfu_dir(self)),
                ("btn_check_updates", "flag", lambda: self.main.check_for_updates(self)),
            )
        ):
            ub = _bind_i18n(QPushButton(tr(lbl_key)), lbl_key)
            ub.setCursor(Qt.PointingHandCursor)
            ub.setStyleSheet(ctrl_css)
            upm = load_game_qpixmap(ico, 11, "#dfd6c1")
            if upm is not None and not upm.isNull():
                ub.setIcon(QIcon(upm))
                ub.setIconSize(upm.size())
            ub.clicked.connect(cb)
            util_grid.addWidget(ub, idx // 2, idx % 2)
        gen_b.addLayout(util_grid)

        tip_lbl = _bind_i18n(QLabel(tr("hub_wakfu_hide_tip")), "hub_wakfu_hide_tip")
        tip_lbl.setWordWrap(True)
        tip_lbl.setStyleSheet(
            "color: #c5baa0; font-size: 9px; background: rgba(38, 36, 30, 175); "
            "border: 1px solid #4c4538; border-radius: 4px; padding: 6px 7px;"
        )
        gen_b.addWidget(tip_lbl)
        gen_b.addStretch(1)

        self.modes_replay_tutorial_btn = _bind_i18n(
            QPushButton(tr("tut_replay_btn")),
            "tut_replay_btn",
            tip_key="tut_replay_tip",
        )
        self.modes_replay_tutorial_btn.setCursor(Qt.PointingHandCursor)
        self.modes_replay_tutorial_btn.setStyleSheet(gold_btn_css)
        self.modes_replay_tutorial_btn.clicked.connect(self.start_tutorial)
        gen_b.addWidget(self.modes_replay_tutorial_btn)

        leg_main = _bind_i18n(
            QPushButton(tr("legal_btn_krosmolens")), "legal_btn_krosmolens"
        )
        leg_main.setCursor(Qt.PointingHandCursor)
        leg_main.setStyleSheet(ctrl_css)
        leg_main.clicked.connect(lambda: self.main.open_legal_dialog(self))
        gen_b.addWidget(leg_main)

        leg_row = QHBoxLayout()
        leg_row.setSpacing(5)
        for key, url_key in (
            ("legal_btn_wakfu_cgu", "wakfu_cgu"),
            ("legal_btn_ankama_cgu", "ankama_cgu"),
        ):
            lb = _bind_i18n(QPushButton(tr(key)), key)
            lb.setCursor(Qt.PointingHandCursor)
            lb.setStyleSheet(ctrl_css)
            lb.clicked.connect(
                lambda _c=False, uk=url_key: open_external_url(get_official_legal_urls()[uk])
            )
            leg_row.addWidget(lb, 1)
        gen_b.addLayout(leg_row)

        # --- CARD 2: MODO NARRADOR ---
        nar_card, nar_b = _make_neo_card("modes_narrator_title", "sword")
        nar_sub = _bind_i18n(QLabel(tr("modes_narrator_sub")), "modes_narrator_sub")
        nar_sub.setWordWrap(True)
        nar_sub.setStyleSheet(sub_css)
        nar_b.addWidget(nar_sub)

        self.modes_narrator_toggle = _bind_i18n(
            QPushButton(tr("narrator_popup_on")), tip_key="narrator_popup_tip"
        )
        self.modes_narrator_toggle.setCheckable(True)
        self.modes_narrator_toggle.setFixedHeight(30)
        self.modes_narrator_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_toggle.clicked.connect(
            lambda chk: self.main.set_narrator_popup_enabled(chk)
        )
        nar_b.addWidget(self.modes_narrator_toggle)

        self.modes_narrator_screen_combo = _bind_i18n(
            QComboBox(), tip_key="narrator_screen_tip"
        )
        self.modes_narrator_screen_combo.setFixedHeight(28)
        self.modes_narrator_screen_combo.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_screen_combo.setStyleSheet(combo_css)
        self.modes_narrator_screen_combo.currentIndexChanged.connect(
            self._on_modes_narrator_screen_changed
        )
        nar_b.addWidget(self.modes_narrator_screen_combo)

        self.modes_narrator_pos_btn = _bind_i18n(
            QPushButton(tr("narrator_pos_top")), tip_key="narrator_pos_tip"
        )
        self.modes_narrator_pos_btn.setFixedHeight(28)
        self.modes_narrator_pos_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_pos_btn.setStyleSheet(ctrl_css)
        self.modes_narrator_pos_btn.clicked.connect(self._toggle_narrator_pos)
        nar_b.addWidget(self.modes_narrator_pos_btn)

        self.modes_narrator_voice_btn = _bind_i18n(
            QPushButton(tr("narrator_voice_on_lbl")), tip_key="narrator_voice_tip"
        )
        self.modes_narrator_voice_btn.setFixedHeight(28)
        self.modes_narrator_voice_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_voice_btn.setStyleSheet(ctrl_css)
        self.modes_narrator_voice_btn.clicked.connect(self.main.toggle_narrator_voice)
        nar_b.addWidget(self.modes_narrator_voice_btn)

        fx_row = QHBoxLayout()
        fx_row.setSpacing(6)
        fx_lbl = _bind_i18n(QLabel(tr("narrator_fx_lbl")), "narrator_fx_lbl")
        fx_lbl.setStyleSheet(
            "color: #b7c2cc; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        fx_row.addWidget(fx_lbl)
        self.modes_narrator_fx_combo = _bind_i18n(QComboBox(), tip_key="narrator_fx_tip")
        self.modes_narrator_fx_combo.setFixedHeight(28)
        self.modes_narrator_fx_combo.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_fx_combo.setStyleSheet(combo_css)
        for fx_key, fx_i18n in VOICE_FX_PRESETS:
            self.modes_narrator_fx_combo.addItem(tr(fx_i18n), fx_key)
        self.modes_narrator_fx_combo.currentIndexChanged.connect(
            self._on_modes_narrator_fx_changed
        )
        fx_row.addWidget(self.modes_narrator_fx_combo, 1)
        nar_b.addLayout(fx_row)

        self.modes_narrator_self_btn = _bind_i18n(
            QPushButton(tr("narrator_self_on")), tip_key="narrator_self_tip"
        )
        self.modes_narrator_self_btn.setCheckable(True)
        self.modes_narrator_self_btn.setFixedHeight(28)
        self.modes_narrator_self_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_self_btn.clicked.connect(
            lambda chk: self.main.set_narrator_only_self(chk)
        )
        nar_b.addWidget(self.modes_narrator_self_btn)

        self.modes_focus_btn = _bind_i18n(
            QPushButton(tr("pills_focus_off")), tip_key="pills_focus_tip"
        )
        self.modes_focus_btn.setCheckable(True)
        self.modes_focus_btn.setFixedHeight(28)
        self.modes_focus_btn.setCursor(Qt.PointingHandCursor)
        self.modes_focus_btn.clicked.connect(
            lambda chk: self.main.set_pills_only_when_wakfu_focused(chk)
        )
        nar_b.addWidget(self.modes_focus_btn)

        nar_b.addStretch(1)

        nar_act = QHBoxLayout()
        nar_act.setSpacing(6)
        self.modes_narrator_test_btn = _bind_i18n(
            QPushButton(tr("narrator_test_btn")),
            "narrator_test_btn",
            tip_key="narrator_test_tip",
        )
        self.modes_narrator_test_btn.setFixedHeight(30)
        self.modes_narrator_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_narrator_test_btn.setStyleSheet(gold_btn_css)
        self.modes_narrator_test_btn.clicked.connect(self.main.trigger_test_narration)
        nar_act.addWidget(self.modes_narrator_test_btn, 1)

        nar_dir = _bind_i18n(
            QPushButton(tr("tool_voices_folder")),
            "tool_voices_folder",
            tip_key="narrator_folder_tip",
        )
        nar_dir.setFixedHeight(30)
        nar_dir.setCursor(Qt.PointingHandCursor)
        nar_dir.setStyleSheet(ctrl_css)
        nar_dir.clicked.connect(self.main.open_voices_folder)
        nar_act.addWidget(nar_dir, 1)
        nar_b.addLayout(nar_act)

        # --- CARD 3: MODO PÍLDORAS ---
        pil_card, pil_b = _make_neo_card("modes_pills_title", "damage")
        pil_sub = _bind_i18n(QLabel(tr("modes_pills_sub")), "modes_pills_sub")
        pil_sub.setWordWrap(True)
        pil_sub.setStyleSheet(sub_css)
        pil_b.addWidget(pil_sub)

        self.modes_pills_toggle = QPushButton(tr("pills_on"))
        self.modes_pills_toggle.setCheckable(True)
        self.modes_pills_toggle.setFixedHeight(28)
        self.modes_pills_toggle.setCursor(Qt.PointingHandCursor)
        self.modes_pills_toggle.clicked.connect(
            lambda chk: self.main.set_pills_enabled(chk)
        )
        pil_b.addWidget(self.modes_pills_toggle)

        self.modes_pills_screen_combo = _bind_i18n(
            QComboBox(), tip_key="pills_screen_tip"
        )
        self.modes_pills_screen_combo.setFixedHeight(26)
        self.modes_pills_screen_combo.setCursor(Qt.PointingHandCursor)
        self.modes_pills_screen_combo.setStyleSheet(combo_css)
        self.modes_pills_screen_combo.currentIndexChanged.connect(
            self._on_modes_pills_screen_changed
        )
        pil_b.addWidget(self.modes_pills_screen_combo)

        pos_rar_row = QHBoxLayout()
        pos_rar_row.setSpacing(5)
        self.modes_pills_pos_btn = _bind_i18n(
            QPushButton(tr("pills_pos_bottom_right")), tip_key="pills_pos_tip"
        )
        self.modes_pills_pos_btn.setFixedHeight(26)
        self.modes_pills_pos_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_pos_btn.setStyleSheet(ctrl_css)
        self.modes_pills_pos_btn.clicked.connect(self._cycle_pills_position)
        pos_rar_row.addWidget(self.modes_pills_pos_btn, 1)

        self.modes_pills_rarity_btn = _bind_i18n(
            QPushButton(tr("pills_rarity_all")), tip_key="pills_rarity_tip"
        )
        self.modes_pills_rarity_btn.setFixedHeight(26)
        self.modes_pills_rarity_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_rarity_btn.setStyleSheet(ctrl_css)
        self.modes_pills_rarity_btn.clicked.connect(self._cycle_pills_min_rarity)
        pos_rar_row.addWidget(self.modes_pills_rarity_btn, 1)
        pil_b.addLayout(pos_rar_row)

        beh_row = QHBoxLayout()
        beh_row.setSpacing(5)
        self.modes_pills_reactive_btn = _bind_i18n(
            QPushButton(tr("pills_mode_reactive")),
            "pills_mode_reactive",
            tip_key="pills_mode_tip",
        )
        self.modes_pills_reactive_btn.setCheckable(True)
        self.modes_pills_reactive_btn.setFixedHeight(26)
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
        self.modes_pills_fixed_btn.setFixedHeight(26)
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
        self.modes_pills_hold_btn.setFixedHeight(26)
        self.modes_pills_hold_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_hold_btn.clicked.connect(
            lambda chk: self.main.set_pills_hold_in_combat(chk)
        )
        pil_b.addWidget(self.modes_pills_hold_btn)

        self.modes_pills_vip_btn = _bind_i18n(
            QPushButton(tr("pills_vip_sound_on")), tip_key="pills_vip_sound_tip"
        )
        self.modes_pills_vip_btn.setCheckable(True)
        self.modes_pills_vip_btn.setFixedHeight(26)
        self.modes_pills_vip_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_vip_btn.clicked.connect(
            lambda chk: self.main.set_pills_vip_sound(chk)
        )
        pil_b.addWidget(self.modes_pills_vip_btn)

        self.modes_pills_self_btn = _bind_i18n(
            QPushButton(tr("pills_self_ranking_on")), tip_key="pills_self_ranking_tip"
        )
        self.modes_pills_self_btn.setCheckable(True)
        self.modes_pills_self_btn.setFixedHeight(26)
        self.modes_pills_self_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_self_btn.clicked.connect(
            lambda chk: self.main.set_pills_ranking_only_self(chk)
        )
        pil_b.addWidget(self.modes_pills_self_btn)

        ch_box = QFrame()
        ch_box.setStyleSheet(
            "QFrame { background: rgba(18, 21, 27, 195); border: 1px solid #353b45; border-radius: 5px; }"
        )
        ch_lay = QVBoxLayout(ch_box)
        ch_lay.setContentsMargins(9, 7, 9, 7)
        ch_lay.setSpacing(6)
        self._pills_metric_checks: dict[str, QCheckBox] = {}
        for mkey, i18n_key in (
            ("states", "pills_ch_states"),
            ("farm", "pills_ch_farm"),
            ("alerts", "pills_ch_alerts"),
            ("turns", "pills_ch_turns"),
        ):
            cb = _bind_i18n(QCheckBox(tr(i18n_key)), i18n_key)
            cb.setCursor(Qt.PointingHandCursor)
            cb.setStyleSheet(chk_css)
            cb.toggled.connect(
                lambda checked, mk=mkey: self.main.set_pills_metric_enabled(mk, checked)
            )
            self._pills_metric_checks[mkey] = cb
            ch_lay.addWidget(cb)
        pil_b.addWidget(ch_box)

        pil_b.addStretch(1)

        pil_act = QHBoxLayout()
        pil_act.setSpacing(6)
        self.modes_pills_test_btn = _bind_i18n(
            QPushButton(tr("pills_test_btn")),
            "pills_test_btn",
            tip_key="pills_test_tip",
        )
        self.modes_pills_test_btn.setFixedHeight(29)
        self.modes_pills_test_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_test_btn.setStyleSheet(gold_btn_css)
        self.modes_pills_test_btn.clicked.connect(self.main.trigger_test_pills)
        pil_act.addWidget(self.modes_pills_test_btn, 1)

        self.modes_pills_replay_btn = _bind_i18n(
            QPushButton(tr("pills_replay_btn")),
            "pills_replay_btn",
            tip_key="pills_replay_tip",
        )
        self.modes_pills_replay_btn.setFixedHeight(29)
        self.modes_pills_replay_btn.setCursor(Qt.PointingHandCursor)
        self.modes_pills_replay_btn.setStyleSheet(ctrl_css)
        self.modes_pills_replay_btn.clicked.connect(self.main.replay_last_pills_summary)
        pil_act.addWidget(self.modes_pills_replay_btn, 1)
        pil_b.addLayout(pil_act)

        row.addWidget(gen_card, 1)
        row.addWidget(nar_card, 1)
        row.addWidget(pil_card, 1)
        return page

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

    def _cycle_pills_min_rarity(self) -> None:
        order = ("all", "rare", "mythic")
        cur = str(self.main.cfg.get("pills_min_rarity", "all"))
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "all"
        self.main.set_pills_min_rarity(nxt)

    def _sync_modes_page(self) -> None:
        """Keep the integrated Modos / Centro cards synchronized with config & live screen list."""
        on_css = (
            "QPushButton { background: rgba(44, 96, 86, 225); color: #effbf6; "
            "border: 1px solid #6ec7b4; border-radius: 4px; font-size: 10px; font-weight: bold; padding: 4px 8px; }"
            "QPushButton:hover { border-color: #f4e2a4; }"
        )
        off_css = (
            "QPushButton { background: #1e2229; color: #8c939e; "
            "border: 1px solid #383e48; border-radius: 4px; font-size: 10px; font-weight: bold; padding: 4px 8px; }"
            "QPushButton:hover { border-color: #8f846b; color: #e8e1d0; }"
        )
        seg_on = (
            "QPushButton { background: rgba(102, 88, 58, 225); color: #fff6dc; "
            "border: 1px solid #e8d189; border-radius: 4px; font-size: 9px; font-weight: bold; padding: 3px 6px; }"
        )
        seg_off = (
            "QPushButton { background: #1e2229; color: #9ea5b0; "
            "border: 1px solid #383e48; border-radius: 4px; font-size: 9px; padding: 3px 6px; }"
            "QPushButton:hover { border-color: #8f846b; color: #ece5d5; }"
        )

        # Narrator controls
        popup_on = bool(self.main.cfg.get("narrator_popup_enabled", True))
        voice_on = bool(self.main.cfg.get("narrator_voice_enabled", True))
        pos = str(self.main.cfg.get("narrator_popup_position", "top"))
        nar_scr = int(self.main.cfg.get("narrator_screen_index", 0))

        if self.modes_narrator_toggle.isChecked() != popup_on:
            self.modes_narrator_toggle.setChecked(popup_on)
        self.modes_narrator_toggle.setText(
            tr("narrator_popup_on") if popup_on else tr("narrator_popup_off")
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
            tr("pills_on") if pills_on else tr("pills_off")
        )
        self.modes_pills_toggle.setStyleSheet(on_css if pills_on else off_css)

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

    def _build_footer_bar(self) -> QFrame:
        bar = QFrame()
        bar.setFixedHeight(24)
        bar.setStyleSheet(
            "QFrame { background: rgba(18, 21, 27, 210); border: 1px solid #323741; border-radius: 4px; }"
        )
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(9, 1, 8, 1)
        hl.setSpacing(8)

        self.ip_footer_lbl = QLabel(tr("ip_footer"))
        self.ip_footer_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.ip_footer_lbl.setStyleSheet(
            "color: #8c939e; font-size: 9px; background: transparent; border: none;"
        )
        hl.addWidget(self.ip_footer_lbl, 1)

        self.version_lbl = QLabel(f"v{APP_VERSION}")
        self.version_lbl.setStyleSheet(
            "color: #6f818c; font-size: 9px; font-weight: bold; background: transparent; border: none;"
        )
        hl.addWidget(self.version_lbl)

        link_css = (
            "QPushButton { background: transparent; color: #d9c796; border: none; "
            "font-size: 9px; font-weight: bold; padding: 0px 4px; }"
            "QPushButton:hover { color: #fff2c6; text-decoration: underline; }"
        )
        self.legal_dash_btn = _bind_i18n(
            QPushButton(tr("legal_btn_krosmolens")), "legal_btn_krosmolens"
        )
        self.legal_dash_btn.setCursor(Qt.PointingHandCursor)
        self.legal_dash_btn.setStyleSheet(link_css)
        self.legal_dash_btn.clicked.connect(lambda: self.main.open_legal_dialog(self))
        hl.addWidget(self.legal_dash_btn)

        self.wakfu_cgu_dash_btn = _bind_i18n(
            QPushButton(tr("legal_btn_wakfu_cgu")), "legal_btn_wakfu_cgu"
        )
        self.wakfu_cgu_dash_btn.setCursor(Qt.PointingHandCursor)
        self.wakfu_cgu_dash_btn.setStyleSheet(link_css)
        self.wakfu_cgu_dash_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["wakfu_cgu"])
        )
        hl.addWidget(self.wakfu_cgu_dash_btn)

        self.ankama_cgu_dash_btn = _bind_i18n(
            QPushButton(tr("legal_btn_ankama_cgu")), "legal_btn_ankama_cgu"
        )
        self.ankama_cgu_dash_btn.setCursor(Qt.PointingHandCursor)
        self.ankama_cgu_dash_btn.setStyleSheet(link_css)
        self.ankama_cgu_dash_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["ankama_cgu"])
        )
        hl.addWidget(self.ankama_cgu_dash_btn)

        self.ankama_takedown_dash_btn = _bind_i18n(
            QPushButton(tr("legal_btn_ankama_takedown")), "legal_btn_ankama_takedown"
        )
        self.ankama_takedown_dash_btn.setCursor(Qt.PointingHandCursor)
        self.ankama_takedown_dash_btn.setStyleSheet(link_css)
        self.ankama_takedown_dash_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["ankama_takedown"])
        )
        hl.addWidget(self.ankama_takedown_dash_btn)

        self.ankama_email_dash_btn = _bind_i18n(
            QPushButton(tr("legal_btn_ankama_email")), "legal_btn_ankama_email"
        )
        self.ankama_email_dash_btn.setCursor(Qt.PointingHandCursor)
        self.ankama_email_dash_btn.setStyleSheet(link_css)
        self.ankama_email_dash_btn.clicked.connect(
            lambda: open_external_url(get_official_legal_urls()["ankama_takedown_email"])
        )
        hl.addWidget(self.ankama_email_dash_btn)
        return bar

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
        if (
            idx == 6
            and _os.environ.get("QT_QPA_PLATFORM") != "offscreen"
            and hasattr(self, "theorycraft_view")
            and self.theorycraft_view.builder_view.catalog is None
        ):
            self.theorycraft_view.builder_view.ensure_catalog_loaded(force_refresh=False)

    def _export_current_fight_png(self) -> None:
        target = None
        if self.main_stack.currentIndex() == 3:
            idx = getattr(self.history_view, "_selected_idx", None)
            hist = self.main.state.fight_history
            if idx is not None and 0 <= idx < len(hist):
                target = hist[idx]
        self.main.export_fight_png(fight=target, parent=self)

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
            act.triggered.connect(lambda _c=False, lc=code: self.main.set_language(lc))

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

    def _set_rail_tab(self, idx: int) -> None:
        self._rail_tab_idx = 0 if idx == 0 else 1
        self.rail_tactical_stack.setCurrentIndex(self._rail_tab_idx)
        self._sync_rail_tab_styles()

    def _sync_rail_tab_styles(self, party_alert: bool = False) -> None:
        st_active = self._rail_tab_idx == 0
        self.btn_rail_states.setStyleSheet(_make_segmented_pill_css(st_active))
        if not st_active:
            self.btn_rail_party.setStyleSheet(_make_segmented_pill_css(True))
        elif party_alert:
            self.btn_rail_party.setStyleSheet(
                "QPushButton { background: rgba(110, 48, 36, 200); color: #ffd9b8; "
                "border: 1px solid #e0825a; border-radius: 10px; "
                "font-size: 10px; font-weight: bold; padding: 2px 9px; }"
                "QPushButton:hover { border-color: #f6e296; color: #ffffff; }"
            )
        else:
            self.btn_rail_party.setStyleSheet(_make_segmented_pill_css(False))

    def refresh_language(self) -> None:
        self._info_breed = -999
        self._info_lang = ""
        self._top_menu_lang = ""
        self._last_alerts_unread = -1
        if hasattr(self, "main_tabs"):
            self.main_tabs._snap_indicator(False)
        if hasattr(self, "btn_rail_states"):
            self.btn_rail_states.setText(tr("rail_tab_states"))
            self.btn_rail_party.setText(tr("rail_tab_party"))
        if hasattr(self, "combat_view") and hasattr(self.combat_view, "refresh_language"):
            self.combat_view.refresh_language()
        if hasattr(self, "history_detail_view") and hasattr(self.history_detail_view, "refresh_language"):
            self.history_detail_view.refresh_language()
        if hasattr(self, "theorycraft_view") and hasattr(self.theorycraft_view, "refresh_language"):
            self.theorycraft_view.refresh_language()
        for vname in ("loot_view", "splits_view", "states_view", "party_view", "global_session_view"):
            vw = getattr(self, vname, None)
            if vw is not None and hasattr(vw, "_render_sig"):
                vw._render_sig = None
        if hasattr(self, "modes_pills_toggle"):
            self._sync_modes_page()

    def refresh(self, rebuild_lists: bool, now_wall: float) -> None:
        """Synchronize every widescreen cockpit panel and multi-character tier with live state."""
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

        pname = state.player_name or (
            tr("char_switch_pending") if state.awaiting_character else tr("waiting_log")
        )
        self.top_player_lbl.setText(pname)
        self.setWindowTitle(
            tr("dashboard_player_title", name=pname)
            if state.player_name
            else tr("dashboard_title")
        )

        char_names = state.character_names()
        self.char_selector.blockSignals(True)
        cur_items = [self.char_selector.itemText(i) for i in range(self.char_selector.count())]
        if cur_items != char_names:
            self.char_selector.clear()
            self.char_selector.addItems(char_names)
        if state.player_name and state.player_name in char_names:
            self.char_selector.setCurrentText(state.player_name)
        self.char_selector.setVisible(bool(char_names))
        self.char_selector.blockSignals(False)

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
        fights_left = eta["fights_left"]
        mins_left = eta["mins_left"]
        avg_xp_fight = int(eta["avg_xp_fight"])
        self.hero_xp_bar.setValue(int(eta["progress_pct"]))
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
            self.hero_xp_eta_lbl.setText(
                f'<span style="color:#96f0b6;">{html.escape(tr("xp_fights_remaining", n=fights_left))}</span>'
                f"{mins_span}"
            )
            eta_short = (
                tr("xp_eta_short", fights=fights_left, mins=mins_left)
                if mins_left is not None
                else tr("xp_eta_fights_only", fights=fights_left)
            )
            self.hero_xp_lbl.setText(
                f'<span style="color:#8cd4e8;">{html.escape(tr("xp_per_fight_short", avg=fmt_compact(avg_xp_fight), rem=fmt_compact(xp_next)))}</span>'
                f' <span style="color:#7f929b;">({html.escape(eta_short)})</span>{pj_note}'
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
        self.combat_view.update_fight(fight, ses, rebuild_lists, now_wall, records=recs)
        self.states_view.update_states(state, self.main.cfg, fight, force=rebuild_lists)
        self.party_view.update_party(
            fight,
            ses,
            now_wall,
            rebuild=rebuild_lists,
            history=state.fight_history,
            local_name=str(state.player_name or ""),
        )
        n_st = len(fight.active_states) if (fight is not None and state.in_fight) else 0
        self.btn_rail_states.setText(
            f"{tr('rail_tab_states')} ({n_st})" if n_st > 0 else tr("rail_tab_states")
        )
        p_members = fight.party_members.values() if fight is not None else ()
        n_pt = len(fight.party_members) if fight is not None else 0
        party_alert = any(
            getattr(m, "ko", False)
            or (getattr(m, "damage_taken", 0) > 0 and getattr(m, "healing_received", 0) == 0 and state.in_fight)
            for m in p_members
        )
        self.btn_rail_party.setText(
            f"{tr('rail_tab_party')} ({n_pt})" + (" •" if party_alert else "")
            if n_pt > 0
            else tr("rail_tab_party")
        )
        self._sync_rail_tab_styles(party_alert=party_alert)
        self.loot_view.update_loot(
            fight,
            ses,
            glb,
            rebuild=rebuild_lists,
            farm_goal=self.main.cfg.get("farm_goal"),
        )
        self.session_view.update_session(
            ses, rebuild_lists, now_wall, fight_history=state.fight_history
        )
        self.global_session_view.update_global(state, now_wall, rebuild=rebuild_lists)
        self.splits_view.update_splits(
            state,
            recs,
            self.main.stopwatch,
            now_wall,
            last_pb_fight_num=self.main._last_pb_fight_num,
            rebuild=rebuild_lists,
        )
        self.history_view.update_history(state, rebuild_lists, now_wall)
        self.alerts_view.update_alerts(state, self.main.cfg, force=rebuild_lists)
        self.theorycraft_view.update_theorycraft(state, self.main.cfg, force=rebuild_lists)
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
        any_overlay_visible = (
            self.main.isVisible()
            or self.main.hub_window.isVisible()
            or self.main.orb_window.isVisible()
            or any(w.isVisible() for w in self.main.child_windows.values())
        )
        if not any_overlay_visible:
            event.accept()
            self.main.quit_app()
            return
        event.ignore()
        self.hide()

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
            (None, lambda: getattr(d, "states_view", None), "tut_states_title", "tut_states_body"),
            (0, lambda: d.main_tabs, "tut_tab0_title", "tut_tab0_body"),
            (1, lambda: d.main_tabs, "tut_tab1_title", "tut_tab1_body"),
            (2, lambda: d.main_tabs, "tut_tab2_title", "tut_tab2_body"),
            (3, lambda: d.main_tabs, "tut_tab3_title", "tut_tab3_body"),
            (4, lambda: d.main_tabs, "tut_tab4_title", "tut_tab4_body"),
            (5, lambda: d.main_tabs, "tut_tab5_title", "tut_tab5_body"),
            (6, lambda: d.main_tabs, "tut_tab6_title", "tut_tab6_body"),
            (7, lambda: d.main_tabs, "tut_tab7_title", "tut_tab7_body"),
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
