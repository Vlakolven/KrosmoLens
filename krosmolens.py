"""KrosmoLens: 100% passive read-only Wakfu-styled modular combat & session companion."""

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
    QAbstractNativeEventFilter,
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
    QCursor,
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
    is_windows_startup_enabled,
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
    monster_cache_count,
    monster_display_name,
    monster_ko_tier,
    pil_to_qpixmap,
    register_monster_art_listener,
    resolve_launch_target,
    save_dofus_ico,
    set_monster_cache_dir,
    set_monster_cdn_enabled,
    set_wakfu_dir,
    set_windows_startup_enabled,
    spell_description,
    spell_display_name,
    state_description,
    state_display_name,
    unregister_monster_art_listener,
    update_windows_shortcut_icon,
    warmup_game_indices_async,
)
from narrator import (
    VALID_VOICE_FX,
    VOICE_LANG_ORDER,
    NarrationBeat,
    NarratorEngine,
    build_rich_subtitle_html,
    ensure_voice_folders,
    generate_voice_script_markdown,
    has_voice_pack_for,
    normalize_voice_lang,
    play_voice_wav,
)
from audio import (
    ensure_defaults,
    export_backup_zip,
    import_backup_zip,
    play_alert_chime,
    play_alert_sound,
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
    estimate_drops_value,
    export_session_csv,
    export_session_json,
    format_discord_party_summary,
    load_persisted_history,
    save_persisted_history,
)


from ui_common import (
    APP_VERSION,
    GITHUB_RELEASES_API_URL,
    GITHUB_RELEASES_PAGE_URL,
    _parse_semver,
    _UpdateCheckWorker,
    ELEM_COLORS,
    ELEM_ICON_NAMES,
    CUSTOM_METRICS,
    DETACH_TREE,
    _CAT_I18N_KEYS,
    _MOD_I18N_KEYS,
    localized_module_title,
    _bind_i18n,
    _retranslate_tree,
    _REC_MONSTER_SUFFIX_RE,
    localized_enemy_summary,
    localized_source_label,
    localized_record_label,
    _SCROLLBAR_QSS,
    _PANEL_QSS,
    _DOCK_CARD_QSS,
    _WAKFU_BTN_HERO_TEAL,
    _WAKFU_BTN_HERO_GOLD,
    _WAKFU_BTN_HERO_DANGER,
    _WAKFU_PILL_ON,
    _WAKFU_PILL_OFF,
    _SECTION_TITLE_QSS,
    _HDR_BTN_QSS,
    _HEADER_BAR_QSS,
    _MENU_QSS,
    _WAKFU_DIALOG_QSS,
    fmt_int,
    fmt_compact,
    fmt_duration,
    fmt_stopwatch,
    _make_monster_portrait_label,
    _make_item_icon_label,
    _render_autopsy_html,
    _format_stat_mods_line,
    _render_control_mods_html,
    render_fight_card_png,
    _clear_layout,
    _FitWidthScrollArea,
    _animations_enabled,
    get_official_legal_urls,
    open_external_url,
    _WakfuCopperBar,
    _WakfuAnimatedTabBar,
    _WakfuAnimatedStack,
    _make_section_header,
    _mini_pill,
    _parse_element_key,
    _element_color,
    _apply_game_icon,
    _inline_icon_html,
    _element_badge_html,
    _format_damage_html,
    _make_kpi_tile,
    _SmashKpiTile,
    _animations_enabled,
    _make_stat_pair,
    _single_element_or_empty,
    _render_elements_compact_html,
    _turn_casts_by_spell,
    _format_turn_casts_html,
    _render_elements_html,
    _SpellTipPopup,
    _SpellTipRow,
    _seal_spell_row,
    _create_spell_table_widget,
    _populate_spell_table,
    _choose_custom_image_path,
    _get_player_art_prefs,
    _save_player_art_pref,
    snap_widget_position,
    player_label,
    privacy_name,
    build_character_entries,
    CharacterPickerButton,
    _WakfuHeaderBar,
    _WakfuShellFrame,
    paint_smash_hero_backdrop,
    DungeonStopwatch,
)
from pills_hud import (
    NarratorTickerView,
    NarratorToastWindow,
    _is_wakfu_or_krosmolens_foreground,
    _passes_min_rarity,
    _is_vip_rarity,
    _chat_channel_style,
    _make_pill_badge,
    _CountdownCardBase,
    _WakfuStatPill,
    _WakfuLootBundleCard,
    _WakfuRankingPillCard,
    PillHudWindow,
    FloatingDeltaOverlayWindow,
    ScreenVignetteOverlayWindow,
    XpProgressBannerWindow,
    CombatTimelineOverlayWindow,
)
from class_vfx import (
    ClassVfxOverlayWindow,
    infer_breed_from_state_text,
    resolve_beliade_dragon_from_text,
    resolve_class_action_vfx,
    resolve_class_state_vfx,
)
from dialogs import (
    NoticeDialog,
    _notify,
    RunSplitDialog,
    ClearHistoryDialog,
    LegalNoticeDialog,
    LanguagePickerDialog,
    DofusPickerDialog,
    CloseChoiceDialog,
    UpdateAvailableDialog,
    WhatsNewDialog,
)
from hud_shortcuts import (
    DEFAULT_HUD_HOTKEYS,
    DungeonTrackerHudPill,
    FarmGoalHudPill,
    NotesChecklistHudPill,
    parse_hotkey_str,
)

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
        self.name_lbl.setText(player_label(self.cfg, state.player_name) or tr("waiting_wakfu"))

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
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(30, 35, 48, 242), stop:0.6 rgba(17, 21, 31, 246), stop:1 rgba(22, 23, 34, 248)); "
            "border: 1px solid #455268; border-top: 2px solid #f6dc7e; border-left: 3.5px solid #48c9e0; "
            "border-radius: 7px; }"
        )
        self.setObjectName("turnCardRoot")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 8, 10, 8)
        outer.setSpacing(8)

        # 1. Tactical Header: hourglass crest, turn badge, EN VIVO pill, and < > Live nav
        hdr = QHBoxLayout()
        hdr.setSpacing(6)

        self.turn_icon_lbl = QLabel()
        self.turn_icon_lbl.setFixedSize(16, 16)
        self.turn_icon_lbl.setStyleSheet("background: transparent; border: none;")
        t_pm = load_game_qpixmap("hourglass", 15, "#e8d189")
        if t_pm is not None and not t_pm.isNull():
            self.turn_icon_lbl.setPixmap(t_pm)
        hdr.addWidget(self.turn_icon_lbl)

        self.turn_title = QLabel(tr("turn_lbl", idx=1, total=1))
        self.turn_title.setStyleSheet(
            "color: #fff6dc; font-size: 12px; font-weight: bold; "
            "background: rgba(84, 72, 46, 210); border: 1px solid #c9b06d; "
            "border-radius: 5px; padding: 2px 9px;"
        )
        hdr.addWidget(self.turn_title)

        self.live_badge = QLabel(f"● {tr('turn_live_pill')}")
        self.live_badge.setStyleSheet(
            "color: #9ef0be; font-size: 9.5px; font-weight: bold; "
            "background: rgba(26, 74, 48, 215); border: 1px solid #59be7a; "
            "border-radius: 4px; padding: 2px 7px;"
        )
        self.live_badge.setVisible(False)
        hdr.addWidget(self.live_badge)
        hdr.addStretch()

        nav_css = (
            "QPushButton { background: #262c35; color: #ece5d5; "
            "border: 1px solid #4d5563; border-radius: 4px; "
            "font-size: 10.5px; font-weight: bold; padding: 0px 8px; }"
            "QPushButton:hover { background: #463f31; border-color: #f2dc7e; color: #ffffff; }"
            "QPushButton:disabled { color: #545a63; border-color: #292d35; }"
        )
        self.prev_btn = QPushButton("<")
        self.prev_btn.setFixedSize(26, 24)
        self.prev_btn.setCursor(Qt.PointingHandCursor)
        self.prev_btn.setStyleSheet(nav_css)
        self.prev_btn.clicked.connect(lambda: self._step(-1))

        self.next_btn = QPushButton(">")
        self.next_btn.setFixedSize(26, 24)
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.setStyleSheet(nav_css)
        self.next_btn.clicked.connect(lambda: self._step(1))

        self.live_btn = _bind_i18n(QPushButton(tr("btn_current")), "btn_current")
        self.live_btn.setFixedHeight(24)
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
        self.pips_layout.setSpacing(4)
        self.pips_widget.setVisible(False)
        outer.addWidget(self.pips_widget)

        # 3. 2x2 Smash Turn Metric Grid (generous width in both Combat Inspector & History Detail)
        self.kpi_container = QWidget()
        self.kpi_container.setStyleSheet("background: transparent; border: none;")
        kpi_grid = QGridLayout(self.kpi_container)
        kpi_grid.setContentsMargins(0, 0, 0, 0)
        kpi_grid.setSpacing(7)

        def _make_tile(
            icon_name: str,
            caption_key: str,
            accent: str,
            with_bar: bool = False,
        ) -> tuple[QFrame, QLabel, QLabel, QLabel, QProgressBar | None]:
            tile = _SmashKpiTile(accent)
            tile.setMinimumHeight(54)
            tv = QVBoxLayout(tile)
            tv.setContentsMargins(13, 6, 9, 6)
            tv.setSpacing(2)
            top = QHBoxLayout()
            top.setSpacing(5)
            ico_lbl = QLabel()
            ico_lbl.setFixedSize(13, 13)
            ico_lbl.setStyleSheet("background: transparent; border: none;")
            pm = load_game_qpixmap(icon_name, 13, accent)
            if pm is not None and not pm.isNull():
                ico_lbl.setPixmap(pm)
            top.addWidget(ico_lbl)
            cap = _bind_i18n(QLabel(tr(caption_key).upper()), caption_key, upper=True)
            cap.setStyleSheet(
                "color: #a6b8c2; font-size: 9px; font-weight: bold; letter-spacing: 0.5px; "
                "background: transparent; border: none;"
            )
            top.addWidget(cap, 1)
            tv.addLayout(top)
            val = QLabel("0")
            val.setTextFormat(Qt.RichText)
            val.setStyleSheet(
                "color: #fbf5e6; font-size: 14px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            tv.addWidget(val)
            bar: QProgressBar | None = None
            if with_bar:
                bar = QProgressBar()
                bar.setTextVisible(False)
                bar.setFixedHeight(4)
                bar.setRange(0, 100)
                bar.setValue(0)
                bar.setStyleSheet(
                    "QProgressBar { background: rgba(20, 28, 34, 210); border: none; border-radius: 2px; }"
                    f"QProgressBar::chunk {{ background: {accent}; border-radius: 2px; }}"
                )
                tv.addWidget(bar)
            return tile, ico_lbl, cap, val, bar

        self._tile_dmg, self._dmg_ico, _, self._dmg_val, self._dmg_bar = _make_tile(
            "damage", "dmg_word", "#f2dc7e", with_bar=True
        )
        self._tile_rec, _, _, self._rec_val, _ = _make_tile("hp", "rec_word", "#e0727a")
        self._tile_heal, _, _, self._heal_val, _ = _make_tile("heal", "stat_heals", "#82d95e")
        self._tile_crit, _, _, self._crit_val, _ = _make_tile("crit", "col_crit", "#f0c869")

        tiles = (self._tile_dmg, self._tile_rec, self._tile_heal, self._tile_crit)
        for i, t_w in enumerate(tiles):
            kpi_grid.addWidget(t_w, i // 2, i % 2)
        kpi_grid.setColumnStretch(0, 1)
        kpi_grid.setColumnStretch(1, 1)
        self.kpi_container.setVisible(False)
        outer.addWidget(self.kpi_container)

        # Compatibility summary label (shown in empty state)
        self.stats_lbl = QLabel(tr("no_actions_turn"))
        self.stats_lbl.setWordWrap(True)
        self.stats_lbl.setTextFormat(Qt.RichText)
        self.stats_lbl.setStyleSheet(
            "color: #889aa2; font-size: 10.5px; background: transparent; border: none; padding: 4px 2px;"
        )
        outer.addWidget(self.stats_lbl)

        self.events_lbl = QLabel("")
        self.events_lbl.setWordWrap(True)
        self.events_lbl.setTextFormat(Qt.RichText)
        self.events_lbl.setStyleSheet(
            "background: rgba(42, 18, 24, 215); border: 1px solid #7a3b47; "
            "border-left: 3px solid #e06c75; border-radius: 5px; padding: 4px 8px; "
            "color: #f4d6da; font-size: 10px;"
        )
        self.events_lbl.setVisible(False)
        outer.addWidget(self.events_lbl)

        # 4. Structured Spell Sequence Tray with official Wakfu spell icons
        self.spells_box = QFrame()
        self.spells_box.setStyleSheet(
            "QFrame { background: rgba(16, 20, 26, 220); border: 1px solid #303743; border-radius: 6px; }"
        )
        sb_l = QVBoxLayout(self.spells_box)
        sb_l.setContentsMargins(9, 7, 9, 7)
        sb_l.setSpacing(6)
        self._spells_hdr_lbl = _bind_i18n(
            QLabel(tr("turn_spells_hdr").upper()), "turn_spells_hdr"
        )
        self._spells_hdr_lbl.setStyleSheet(
            "color: #8fa6b2; font-size: 9px; font-weight: bold; letter-spacing: 0.7px; "
            "background: transparent; border: none;"
        )
        sb_l.addWidget(self._spells_hdr_lbl)
        self.spells_rows_layout = QVBoxLayout()
        self.spells_rows_layout.setContentsMargins(0, 0, 0, 0)
        self.spells_rows_layout.setSpacing(5)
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
            has_death = bool(getattr(t_item, "deaths", None))
            has_fail = bool(getattr(t_item, "failed_challenges", None))
            sel = i == active_idx
            pip_lbl = f"T{t_item.number}"
            if has_death:
                pip_lbl += " ☠"
            elif has_fail:
                pip_lbl += " ✗"
            pip = QPushButton(pip_lbl)
            pip.setCursor(Qt.PointingHandCursor)
            pip.setFixedHeight(21)
            tip_parts = [
                f"T{t_item.number}: {fmt_int(t_item.damage_dealt)} {tr('dmg_lower')} · "
                f"{fmt_int(t_item.damage_taken)} {tr('rec_word')} · "
                f"{fmt_int(t_item.healing)} {tr('stat_heals')}"
            ]
            if has_death:
                tip_parts.append(f"☠ {tr('turn_death_lbl')}: {', '.join(t_item.deaths)}")
            if has_fail:
                tip_parts.append(f"✗ {tr('turn_chal_fail_lbl')}: {', '.join(t_item.failed_challenges)}")
            pip.setToolTip("\n".join(tip_parts))
            border_top = "#e06c75" if (has_death or has_fail) else ("#f2dc7e" if sel else "#283c44")
            if sel:
                pip.setStyleSheet(
                    f"QPushButton {{ background: rgba(34, 88, 98, 225); color: #fff6dc; "
                    f"border: 1px solid {border_top}; border-bottom: 2px solid {t_col}; "
                    "border-radius: 4px; font-size: 9.5px; font-weight: bold; padding: 0px 7px; }"
                )
            else:
                pip.setStyleSheet(
                    f"QPushButton {{ background: rgba(16, 24, 30, 200); color: {'#f4b8c0' if (has_death or has_fail) else '#9db1b8'}; "
                    f"border: 1px solid {border_top}; border-bottom: 2px solid {t_col}; "
                    "border-radius: 4px; font-size: 9.5px; padding: 0px 7px; }"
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
        casts_map = _turn_casts_by_spell(turn)
        sp_chunks: list[str] = []
        for sname, sp in ordered[:6]:
            sp_dom = sp.dominant_element()
            sp_col = _element_color(sp_dom)
            _disp_sname = spell_display_name(sname, lang=get_language())
            sp_casts = casts_map.get(sname, [])
            casts_html = _format_turn_casts_html(sp_casts, sp_dom)
            if sp.damage > 0:
                dmg_part = (
                    casts_html
                    if casts_html
                    else _format_damage_html(fmt_int(sp.damage), sp_dom, show_light_badge=False)
                )
                sp_chunks.append(
                    f'<span style="color:#eae4d5;">{html.escape(_disp_sname)}</span> '
                    f"({dmg_part})"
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
            cast_detail_txt = (
                "  ·  ("
                + " / ".join(
                    f"{'★' if c.is_crit else ''}{fmt_int(c.damage) if c.damage > 0 else '—'}"
                    for c in sp_casts
                )
                + ")"
                if len(sp_casts) > 1
                else ""
            )
            row_w = _SpellTipRow(
                {
                    "name": _disp_sname,
                    "desc": _sp_desc,
                    "stats_html": html.escape(
                        f"{tr('col_uses')}: {sp.uses}  ·  {tr('col_crit')}: {sp.crits}"
                        f"  ·  {tr('col_dmg')}: {fmt_int(sp.damage)}{cast_detail_txt}"
                    ),
                    "elem_col": sp_col,
                }
            )
            row_w.setStyleSheet(
                f"QWidget {{ background: rgba(23, 28, 36, 200); border: 1px solid rgba(58, 68, 82, 120); "
                f"border-left: 3px solid {sp_col}; border-radius: 4px; }}"
            )
            rv = QVBoxLayout(row_w)
            rv.setContentsMargins(7, 4, 7, 4)
            rv.setSpacing(3)
            top = QHBoxLayout()
            top.setContentsMargins(0, 0, 0, 0)
            top.setSpacing(6)

            sp_pm = load_spell_qpixmap(_disp_sname, 18)
            if sp_pm is not None and not sp_pm.isNull():
                il = QLabel()
                il.setPixmap(sp_pm)
                il.setFixedSize(18, 18)
                il.setStyleSheet("background: transparent; border: none;")
                top.addWidget(il)

            nl = QLabel(_disp_sname)
            nl.setStyleSheet(
                "color: #f6efe0; font-size: 11px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            top.addWidget(nl, 1)

            crit_tag = f" · ★{sp.crits}" if sp.crits > 0 else ""
            uses_lbl = QLabel(f"x{sp.uses}{crit_tag}")
            uses_lbl.setStyleSheet(
                "color: #b4c8d0; font-size: 9.5px; font-weight: bold; background: rgba(20, 32, 39, 200); "
                "border: 1px solid #35525e; border-radius: 3px; padding: 1px 5px;"
            )
            top.addWidget(uses_lbl)

            dmg_lbl = QLabel(
                _format_damage_html(fmt_int(sp.damage), sp_dom, show_light_badge=False)
                if sp.damage > 0
                else '<span style="color:#788c94;">—</span>'
            )
            dmg_lbl.setTextFormat(Qt.RichText)
            dmg_lbl.setStyleSheet("font-size: 11.5px; font-weight: bold; background: transparent; border: none;")
            top.addWidget(dmg_lbl)
            rv.addLayout(top)

            if casts_html:
                clbl = QLabel(casts_html)
                clbl.setTextFormat(Qt.RichText)
                clbl.setWordWrap(True)
                clbl.setStyleSheet(
                    "font-size: 10px; background: rgba(14, 19, 26, 175); "
                    "border: 1px solid rgba(58, 74, 88, 120); border-radius: 3px; "
                    "padding: 2px 6px;"
                )
                rv.addWidget(clbl)

            if sp.damage > 0:
                bar = QProgressBar()
                bar.setTextVisible(False)
                bar.setFixedHeight(4)
                bar.setRange(0, 100)
                bar.setValue(max(4, int(round(sp.damage * 100.0 / max_sp_dmg))))
                bar.setStyleSheet(
                    "QProgressBar { background: rgba(16, 22, 28, 195); border: none; border-radius: 2px; }"
                    f"QProgressBar::chunk {{ background: {sp_col}; border-radius: 2px; }}"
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
            self.events_lbl.setVisible(False)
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
        casts_sig = tuple(
            (c.spell, c.damage, c.is_crit, c.dominant_element()) for c in turn.cast_list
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
            casts_sig,
            tuple(getattr(turn, "deaths", ()) or ()),
            tuple(getattr(turn, "failed_challenges", ()) or ()),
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

        single_el = _single_element_or_empty(turn.by_element)
        dom_col = _element_color(single_el) if single_el else "#fae492"
        dmg_ico_name = ELEM_ICON_NAMES.get(single_el, "damage")
        d_pm = load_game_qpixmap(dmg_ico_name, 12, dom_col)
        if d_pm is not None and not d_pm.isNull():
            self._dmg_ico.setPixmap(d_pm)
        self._dmg_val.setText(
            _format_damage_html(fmt_int(turn.damage_dealt), single_el, show_light_badge=False)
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
        dmg_html = _format_damage_html(fmt_int(turn.damage_dealt), single_el)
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

        ev_parts: list[str] = []
        for d_name in getattr(turn, "deaths", ()) or ():
            ev_parts.append(
                f'<span style="color:#ff9aa6;"><b>☠ {html.escape(tr("turn_death_lbl"))}:</b> '
                f'{html.escape(d_name)}</span>'
            )
        for c_name in getattr(turn, "failed_challenges", ()) or ():
            ev_parts.append(
                f'<span style="color:#f6c177;"><b>✗ {html.escape(tr("turn_chal_fail_lbl"))}:</b> '
                f'{html.escape(c_name)}</span>'
            )
        if ev_parts:
            self.events_lbl.setText('<span style="color:#6b4c52;"> &nbsp;·&nbsp; </span>'.join(ev_parts))
            self.events_lbl.setVisible(True)
        else:
            self.events_lbl.setVisible(False)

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


class _SmashStageBanner(QFrame):
    """Smash Bros. Ultimate x Wakfu slanted battle/results hero banner with animated diagonal glint."""

    _THEMES: dict[str, tuple[str, str, str]] = {
        # mode -> (primary_accent, secondary_accent, wash_tint)
        "live": ("#45c9d8", "#f6dc7e", "#2b8ea0"),
        "victory": ("#6ee888", "#f6dc7e", "#3a9e66"),
        "defeat": ("#ea6670", "#f0a462", "#9c343e"),
        "idle": ("#d8be74", "#5fc9b2", "#4c4838"),
    }

    def __init__(self, mode: str = "idle") -> None:
        super().__init__()
        self._mode = mode if mode in self._THEMES else "idle"
        self._glint_t: float = -1.0
        self.setStyleSheet("background: transparent; border: none;")

        self._glint_anim = QVariantAnimation(self)
        self._glint_anim.setDuration(580)
        self._glint_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._glint_anim.valueChanged.connect(self._on_glint)

    def _on_glint(self, val: Any) -> None:
        self._glint_t = float(val)
        self.update()

    def set_mode(self, mode: str, trigger_glint: bool = False) -> None:
        m = mode if mode in self._THEMES else "idle"
        changed = m != self._mode
        self._mode = m
        if (changed or trigger_glint) and _animations_enabled() and self.isVisible():
            self._glint_anim.stop()
            self._glint_anim.setStartValue(0.0)
            self._glint_anim.setEndValue(1.0)
            self._glint_anim.start()
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w < 16 or h < 16:
            return
        cut = 12.0
        r = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        path = QPainterPath()
        path.moveTo(r.left(), r.top())
        path.lineTo(r.right() - cut, r.top())
        path.lineTo(r.right(), r.top() + cut)
        path.lineTo(r.right(), r.bottom())
        path.lineTo(r.left() + cut, r.bottom())
        path.lineTo(r.left(), r.bottom() - cut)
        path.closeSubpath()

        c1_hex, c2_hex, wash_hex = self._THEMES[self._mode]
        c1, c2, cw = QColor(c1_hex), QColor(c2_hex), QColor(wash_hex)

        p.save()
        p.setClipPath(path)

        # Deep obsidian Smash backdrop with energetic angled tint wash
        bg = QLinearGradient(0.0, 0.0, w, h)
        bg.setColorAt(0.0, QColor(28, 34, 45, 246))
        bg.setColorAt(0.55, QColor(18, 22, 30, 248))
        bg.setColorAt(1.0, QColor(13, 16, 22, 250))
        p.fillPath(path, bg)

        wash = QLinearGradient(0.0, 0.0, w * 0.55, h * 0.35)
        wash.setColorAt(0.0, QColor(cw.red(), cw.green(), cw.blue(), 82))
        wash.setColorAt(1.0, QColor(cw.red(), cw.green(), cw.blue(), 0))
        p.fillPath(path, wash)

        # Signature Smash Ultimate diagonal speed-slash bands
        p.setPen(Qt.NoPen)
        for x_frac, width_px, alpha_s, col_s in (
            (0.32, 38.0, 18, c1),
            (0.41, 14.0, 24, c2),
            (0.76, 48.0, 12, c2),
        ):
            sl = QPainterPath()
            x0 = w * x_frac
            sl.moveTo(x0, 0.0)
            sl.lineTo(x0 + width_px, 0.0)
            sl.lineTo(x0 + width_px - h * 0.65, h)
            sl.lineTo(x0 - h * 0.65, h)
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

        # Bold slanted left Smash emblem slash
        left_slash = QPainterPath()
        left_slash.moveTo(r.left(), r.top())
        left_slash.lineTo(r.left() + 13.0, r.top())
        left_slash.lineTo(r.left() + 5.0, r.bottom())
        left_slash.lineTo(r.left(), r.bottom())
        left_slash.closeSubpath()
        lg = QLinearGradient(0.0, 0.0, 0.0, h)
        lg.setColorAt(0.0, c2)
        lg.setColorAt(1.0, c1)
        p.fillPath(left_slash, lg)

        # Animated diagonal entrance / update glint sweep
        if 0.0 <= self._glint_t < 1.0:
            sx = -60.0 + (w + 120.0) * self._glint_t
            gl = QLinearGradient(sx - 44.0, 0.0, sx + 44.0, h)
            gl.setColorAt(0.0, QColor(255, 255, 255, 0))
            gl.setColorAt(0.5, QColor(255, 248, 220, 62))
            gl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(r, gl)
        p.restore()

        # Metallic dual-tone outer trim
        trim = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
        trim.setColorAt(0.0, c2)
        trim.setColorAt(0.5, c1)
        trim.setColorAt(1.0, QColor(c1.red(), c1.green(), c1.blue(), 130))
        p.setPen(QPen(trim, 1.5))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


class _ActivePageStack(QStackedWidget):
    """QStackedWidget whose sizeHint tracks only the active page so Live Combat never scrolls."""

    def sizeHint(self) -> QSize:
        cur = self.currentWidget()
        return cur.sizeHint() if cur is not None else super().sizeHint()

    def minimumSizeHint(self) -> QSize:
        cur = self.currentWidget()
        return cur.minimumSizeHint() if cur is not None else super().minimumSizeHint()


class _LiveTacticalStage(QWidget):
    """Glanceable Smash x Wakfu live battle cockpit sized to fit the viewport with zero outer scroll."""

    def __init__(self) -> None:
        super().__init__()
        self._enemy_sig: Any = None
        self._spells_sig: Any = None
        self._party_sig: Any = None
        self._danger_sig: Any = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(7)

        # --- TIER 1: TOP SMASH BATTLE BANNER (Status + Timer/PB + Fight Totals + 1-Row Enemies) ---
        pulse_card = _SmashStageBanner("live")
        pulse_card.setObjectName("livePulseCard")
        self._pulse_banner = pulse_card
        pl = QVBoxLayout(pulse_card)
        pl.setContentsMargins(18, 7, 14, 7)
        pl.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(10)

        self._status_pill = QLabel("")
        self._status_pill.setStyleSheet(
            "color: #fff6dc; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, "
            "stop:0 rgba(48, 128, 138, 235), stop:1 rgba(114, 96, 48, 235)); "
            "border: 1px solid #f6dc7e; border-radius: 5px; "
            "padding: 3px 12px; font-size: 12px; font-weight: bold; letter-spacing: 0.7px;"
        )
        top_row.addWidget(self._status_pill, 0)

        self._timer_pb_lbl = QLabel("")
        self._timer_pb_lbl.setTextFormat(Qt.RichText)
        self._timer_pb_lbl.setStyleSheet(
            "color: #f4f8fb; font-size: 13.5px; font-weight: bold; background: transparent; border: none;"
        )
        top_row.addWidget(self._timer_pb_lbl, 1)

        self._totals_lbl = QLabel("")
        self._totals_lbl.setTextFormat(Qt.RichText)
        self._totals_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._totals_lbl.setStyleSheet(
            "color: #fff4d8; font-size: 12.5px; font-weight: bold; background: rgba(12, 16, 23, 222); "
            "border: 1px solid rgba(232, 209, 137, 145); border-radius: 6px; padding: 4px 12px;"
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

        # --- TIER 2: FULL-WIDTH TURN HEADER + 4 GIANT SMASH TURN KPI SLABS ---
        thdr = QHBoxLayout()
        thdr.setContentsMargins(4, 0, 4, 0)
        thdr.setSpacing(7)
        t_ico = QLabel()
        t_ico.setFixedSize(16, 16)
        t_ico.setStyleSheet("background: transparent; border: none;")
        t_pm = load_game_qpixmap("hourglass", 15, "#fae492")
        if t_pm is not None and not t_pm.isNull():
            t_ico.setPixmap(t_pm)
        thdr.addWidget(t_ico)
        self._turn_title = QLabel("")
        self._turn_title.setStyleSheet(
            "color: #fae492; font-size: 13.5px; font-weight: bold; letter-spacing: 0.5px; "
            "background: transparent; border: none;"
        )
        thdr.addWidget(self._turn_title, 1)
        self._turn_carry_pill = QLabel("")
        self._turn_carry_pill.setVisible(False)
        self._turn_carry_pill.setStyleSheet(
            "color: #8ee0be; background: rgba(18, 38, 34, 225); "
            "border: 1px solid rgba(94, 184, 152, 145); border-radius: 4px; "
            "padding: 1px 8px; font-size: 10px; font-weight: bold;"
        )
        thdr.addWidget(self._turn_carry_pill)
        outer.addLayout(thdr, 0)

        tk_row = QHBoxLayout()
        tk_row.setContentsMargins(0, 0, 0, 0)
        tk_row.setSpacing(9)
        self._tk_dmg = self._make_live_tile("col_dmg", "#f29d52", "damage")
        self._tk_rec = self._make_live_tile("rec_word", "#e0767e", "hp")
        self._tk_sup = self._make_live_tile("stat_heals", "#7ee08f", "heal")
        self._tk_crit = self._make_live_tile("col_crit", "#f2dc7e", "crit")
        for tile_w, _tlbl, _vlbl in (self._tk_dmg, self._tk_rec, self._tk_sup, self._tk_crit):
            tk_row.addWidget(tile_w, 1)
        outer.addLayout(tk_row, 0)

        # --- TIER 3: VIEWPORT-FIT 2-COLUMN BODY (Turn Spells | Live Party + Incoming Hits) ---
        cols = QHBoxLayout()
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(12)

        # Left Column: Spells Cast THIS Turn (internal scroll only if >4 spells) + Control Status
        turn_box = QFrame()
        turn_box.setObjectName("liveTurnBox")
        turn_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        turn_box.setStyleSheet(
            "QFrame#liveTurnBox { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(28, 33, 46, 240), stop:0.6 rgba(16, 20, 30, 244), stop:1 rgba(22, 22, 34, 248)); "
            "border: 1px solid rgba(94, 112, 136, 155); border-top: 1.5px solid rgba(250, 228, 146, 160); "
            "border-left: 4px solid #f6dc7e; border-radius: 7px; }"
        )
        tl = QVBoxLayout(turn_box)
        tl.setContentsMargins(12, 9, 12, 9)
        tl.setSpacing(7)

        self._turn_sp_hdr = _bind_i18n(
            QLabel(tr("live_turn_spells").upper()), "live_turn_spells", upper=True
        )
        self._turn_sp_hdr.setStyleSheet(
            "color: #a6b8c4; font-size: 9.5px; font-weight: bold; letter-spacing: 1px; "
            "background: transparent; border: none;"
        )
        tl.addWidget(self._turn_sp_hdr)

        sp_wrap = QFrame()
        sp_wrap.setStyleSheet(
            "QFrame { background: rgba(12, 15, 21, 190); "
            "border: 1px solid rgba(64, 74, 88, 100); border-radius: 6px; }"
        )
        sp_outer = QVBoxLayout(sp_wrap)
        sp_outer.setContentsMargins(6, 6, 4, 6)
        sp_outer.setSpacing(0)
        sp_scroll = QScrollArea()
        sp_scroll.setWidgetResizable(True)
        sp_scroll.setFrameShape(QFrame.NoFrame)
        sp_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sp_scroll.setMinimumHeight(84)
        sp_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }" + _SCROLLBAR_QSS)
        sp_inner = QWidget()
        sp_inner.setStyleSheet("background: transparent;")
        sp_inner_lay = QVBoxLayout(sp_inner)
        sp_inner_lay.setContentsMargins(2, 0, 4, 0)
        sp_inner_lay.setSpacing(5)
        self._turn_spells_lay = QVBoxLayout()
        self._turn_spells_lay.setContentsMargins(0, 0, 0, 0)
        self._turn_spells_lay.setSpacing(5)
        sp_inner_lay.addLayout(self._turn_spells_lay)
        sp_inner_lay.addStretch(1)
        sp_scroll.setWidget(sp_inner)
        sp_outer.addWidget(sp_scroll, 1)
        tl.addWidget(sp_wrap, 1)

        self._ctrl_frame = QFrame()
        self._ctrl_frame.setStyleSheet(
            "QFrame { background: rgba(20, 28, 38, 215); border: 1px solid rgba(98, 126, 150, 125); "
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

        # Right Column: Live Party Tactical Status (internal scroll if 4-6 allies) + Always-Visible Incoming Hits
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(9)

        party_box = QFrame()
        party_box.setObjectName("livePartyBox")
        party_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        party_box.setStyleSheet(
            "QFrame#livePartyBox { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(24, 31, 44, 238), stop:1 rgba(15, 19, 28, 246)); "
            "border: 1px solid rgba(82, 102, 124, 145); border-top: 1.5px solid rgba(72, 201, 224, 150); "
            "border-left: 4px solid #48c9e0; border-radius: 7px; }"
        )
        ptl = QVBoxLayout(party_box)
        ptl.setContentsMargins(11, 8, 9, 8)
        ptl.setSpacing(6)

        phdr = QHBoxLayout()
        phdr.setContentsMargins(0, 0, 0, 0)
        phdr.setSpacing(6)
        p_ico = QLabel()
        p_ico.setFixedSize(14, 14)
        p_ico.setStyleSheet("background: transparent; border: none;")
        p_pm = load_game_qpixmap("flag", 14, "#e8d189")
        if p_pm is not None and not p_pm.isNull():
            p_ico.setPixmap(p_pm)
        phdr.addWidget(p_ico)
        self._party_hdr = _bind_i18n(
            QLabel(tr("live_party_title").upper()), "live_party_title", upper=True
        )
        self._party_hdr.setStyleSheet(
            "color: #a6b8c4; font-size: 9.5px; font-weight: bold; letter-spacing: 1px; "
            "background: transparent; border: none;"
        )
        phdr.addWidget(self._party_hdr, 1)
        ptl.addLayout(phdr)

        p_scroll = QScrollArea()
        p_scroll.setWidgetResizable(True)
        p_scroll.setFrameShape(QFrame.NoFrame)
        p_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        p_scroll.setMinimumHeight(64)
        p_scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }" + _SCROLLBAR_QSS)
        p_inner = QWidget()
        p_inner.setStyleSheet("background: transparent;")
        p_inner_lay = QVBoxLayout(p_inner)
        p_inner_lay.setContentsMargins(0, 0, 3, 0)
        p_inner_lay.setSpacing(5)
        self._party_lay = QVBoxLayout()
        self._party_lay.setContentsMargins(0, 0, 0, 0)
        self._party_lay.setSpacing(5)
        p_inner_lay.addLayout(self._party_lay)
        p_inner_lay.addStretch(1)
        p_scroll.setWidget(p_inner)
        ptl.addWidget(p_scroll, 1)
        right_col.addWidget(party_box, 3)

        danger_box = QFrame()
        danger_box.setObjectName("liveDangerBox")
        danger_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        danger_box.setStyleSheet(
            "QFrame#liveDangerBox { background: rgba(24, 17, 21, 218); "
            "border: 1px solid rgba(154, 78, 84, 135); border-left: 3px solid #e06c75; border-radius: 8px; }"
        )
        dl = QVBoxLayout(danger_box)
        dl.setContentsMargins(11, 8, 11, 8)
        dl.setSpacing(5)

        dhdr = QHBoxLayout()
        dhdr.setContentsMargins(0, 0, 0, 0)
        dhdr.setSpacing(6)
        d_ico = QLabel()
        d_ico.setFixedSize(14, 14)
        d_ico.setStyleSheet("background: transparent; border: none;")
        d_pm = load_game_qpixmap("hp", 14, "#e0767e")
        if d_pm is not None and not d_pm.isNull():
            d_ico.setPixmap(d_pm)
        dhdr.addWidget(d_ico)
        self._danger_hdr = _bind_i18n(
            QLabel(tr("live_incoming_danger").upper()), "live_incoming_danger", upper=True
        )
        self._danger_hdr.setStyleSheet(
            "color: #e4a0a6; font-size: 9.5px; font-weight: bold; letter-spacing: 1px; "
            "background: transparent; border: none;"
        )
        dhdr.addWidget(self._danger_hdr, 1)
        dl.addLayout(dhdr)

        self._danger_lay = QVBoxLayout()
        self._danger_lay.setContentsMargins(0, 0, 0, 0)
        self._danger_lay.setSpacing(4)
        dl.addLayout(self._danger_lay)
        right_col.addWidget(danger_box, 2)

        cols.addWidget(turn_box, 12)
        cols.addLayout(right_col, 10)
        outer.addLayout(cols, 0)
        outer.addStretch(1)

    @staticmethod
    def _make_live_tile(title_key: str, accent: str, icon_key: str) -> tuple[QFrame, QLabel, QLabel]:
        tile = _SmashKpiTile(accent)
        tile.setMinimumHeight(68)
        lay = QVBoxLayout(tile)
        lay.setContentsMargins(14, 6, 10, 6)
        lay.setSpacing(3)
        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(6)
        ic = QLabel()
        ic.setFixedSize(14, 14)
        ic.setStyleSheet("background: transparent; border: none;")
        pm = load_game_qpixmap(icon_key, 13, accent)
        if pm is not None and not pm.isNull():
            ic.setPixmap(pm)
        hdr.addWidget(ic)
        tlbl = _bind_i18n(QLabel(tr(title_key).upper()), title_key, upper=True)
        tlbl.setStyleSheet(
            "color: #b8c8d2; font-size: 9px; font-weight: bold; letter-spacing: 0.7px; "
            "background: transparent; border: none;"
        )
        hdr.addWidget(tlbl, 1)
        lay.addLayout(hdr)
        vlbl = QLabel("0")
        vlbl.setTextFormat(Qt.RichText)
        vlbl.setStyleSheet(
            f"color: {accent}; font-size: 20px; font-weight: bold; background: transparent; border: none;"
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
        hide_name: bool = False,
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

        single_el = _single_element_or_empty(fight.by_element)
        dmg_h = _format_damage_html(fmt_int(fight.damage_dealt), single_el, show_light_badge=False)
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
                self._enemies_lay.addWidget(chip, 0, idx)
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

        # Spells Cast THIS Turn Only (each repeat cast displayed separately)
        t_spells = list(turn.spells.items()) if turn else []
        t_spells.sort(key=lambda kv: (kv[1].damage, kv[1].uses), reverse=True)
        casts_map = _turn_casts_by_spell(turn) if turn else {}
        ssig = (
            t_idx,
            get_language(),
            tuple((sn, sp.uses, sp.crits, sp.damage, sp.dominant_element()) for sn, sp in t_spells[:6]),
            tuple((c.spell, c.damage, c.is_crit, c.dominant_element()) for c in (turn.cast_list if turn else ())),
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
                    sp_dom = sp.dominant_element()
                    ecol = _element_color(sp_dom) if sp.damage > 0 else "#a8b8c0"
                    casts_html = _format_turn_casts_html(casts_map.get(sn, []), sp_dom)
                    row_w = QFrame()
                    row_w.setStyleSheet(
                        f"QFrame {{ background: rgba(23, 28, 36, 224); "
                        f"border: 1px solid rgba(64, 76, 92, 135); "
                        f"border-left: 3px solid {ecol}; border-radius: 6px; }}"
                    )
                    rl = QVBoxLayout(row_w)
                    rl.setContentsMargins(9, 4 if casts_html else 6, 9, 4 if casts_html else 6)
                    rl.setSpacing(3)
                    top = QHBoxLayout()
                    top.setContentsMargins(0, 0, 0, 0)
                    top.setSpacing(8)
                    spm = load_spell_qpixmap(disp, 22)
                    if spm is not None and not spm.isNull():
                        il = QLabel()
                        il.setFixedSize(22, 22)
                        il.setPixmap(spm)
                        il.setStyleSheet("background: transparent; border: none;")
                        top.addWidget(il)
                    nl = QLabel(f'<b style="color:#faf4e6;">{html.escape(disp)}</b>')
                    nl.setTextFormat(Qt.RichText)
                    nl.setStyleSheet("font-size: 11.5px; background: transparent; border: none;")
                    top.addWidget(nl, 1)
                    crit_tag = f' · <b style="color:#f5d378;">★{sp.crits}</b>' if sp.crits > 0 else ""
                    ul = QLabel(
                        f'<span style="color:#aec2cc;">×{max(1, sp.uses)}{crit_tag}</span>'
                    )
                    ul.setTextFormat(Qt.RichText)
                    ul.setStyleSheet("font-size: 10.5px; background: transparent; border: none;")
                    top.addWidget(ul)
                    dl = QLabel(
                        f'<b style="color:{ecol};">{fmt_int(sp.damage)}</b>'
                        if sp.damage > 0
                        else '<span style="color:#6d7f8a;">—</span>'
                    )
                    dl.setTextFormat(Qt.RichText)
                    dl.setMinimumWidth(62)
                    dl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    dl.setStyleSheet("font-size: 13px; background: transparent; border: none;")
                    top.addWidget(dl)
                    rl.addLayout(top)
                    if casts_html:
                        clbl = QLabel(casts_html)
                        clbl.setTextFormat(Qt.RichText)
                        clbl.setWordWrap(True)
                        clbl.setStyleSheet(
                            "font-size: 9.5px; background: rgba(14, 19, 26, 175); "
                            "border: 1px solid rgba(58, 74, 88, 120); border-radius: 3px; "
                            "padding: 1px 6px;"
                        )
                        rl.addWidget(clbl)
                    if max_sd > 0 and sp.damage > 0:
                        bar = QProgressBar()
                        bar.setRange(0, max_sd)
                        bar.setValue(sp.damage)
                        bar.setTextVisible(False)
                        bar.setFixedHeight(5)
                        bar.setStyleSheet(
                            "QProgressBar { background: rgba(14, 18, 25, 220); border: none; border-radius: 2px; }"
                            f"QProgressBar::chunk {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ecol}, stop:1 #f8e9b4); border-radius: 2px; }}"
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
            hide_name,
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
                    disp_mname = tr("adventurer") if (hide_name and m.is_local_player) else m.name
                    n_lbl = QLabel(f'<b style="color:{nm_col};">{html.escape(disp_mname)}</b>{cls_s}')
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


class _MiniMetricChart(QWidget):
    """Lightweight native QPainter chart for per-turn combat bars and session DPS trends."""

    def __init__(self, mode: str = "turns", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mode = mode
        self._points: list[tuple[str, int, int, int, bool]] = []
        self._title_key = "chart_turn_title" if mode == "turns" else "chart_session_title"
        self.setFixedHeight(88)
        self.setMinimumWidth(140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_turn_series(self, fight: FightStats | None) -> None:
        pts: list[tuple[str, int, int, int, bool]] = []
        if fight is not None and fight.turn_history:
            for t in fight.turn_history[-16:]:
                pts.append((f"T{t.number}", int(t.damage_dealt), int(t.healing), int(t.damage_taken), False))
        self._points = pts
        self.setVisible(len(pts) >= 2)
        self.update()

    def set_session_series(self, history: list[FightStats] | None) -> None:
        pts: list[tuple[str, int, int, int, bool]] = []
        if history:
            for f in history[-16:]:
                pts.append((f"#{f.number}", int(f.dps()), int(f.xp), int(f.damage_dealt), bool(f.player_ko)))
        self._points = pts
        self.setVisible(len(pts) >= 2)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor("#2c3842"), 1))
        p.setBrush(QColor(18, 22, 28, 220))
        p.drawRoundedRect(r, 5, 5)

        font = QFont(self.font())
        font.setPointSize(7)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor("#9cb2ba"))
        p.drawText(r.left() + 7, r.top() + 12, tr(self._title_key).upper())

        if not self._points:
            p.end()
            return

        peak = max(
            1,
            max(
                max(v1, v2, v3) if self._mode == "turns" else v1
                for _, v1, v2, v3, _ in self._points
            ),
        )
        p.setPen(QColor("#e8d189"))
        peak_txt = f"{fmt_compact(peak)}/s" if self._mode != "turns" else fmt_compact(peak)
        p.drawText(r.left() + 7, r.top() + 12, r.width() - 14, 12, Qt.AlignRight, f"MAX {peak_txt}")

        plot = r.adjusted(8, 18, -8, -15)
        if plot.width() < 20 or plot.height() < 16:
            p.end()
            return

        p.setPen(QPen(QColor(70, 86, 98, 70), 1))
        for frac in (0.5, 1.0):
            y = int(plot.bottom() - plot.height() * frac)
            p.drawLine(plot.left(), y, plot.right(), y)

        n = len(self._points)
        step = plot.width() / float(n)
        if self._mode == "turns":
            for i, (lbl, dmg, heal, taken, _) in enumerate(self._points):
                x0 = plot.left() + i * step
                bw = max(3.0, min(11.0, (step - 4.0) / 3.0))
                cx = x0 + step * 0.5
                series = ((dmg, "#35a7d8", -bw), (heal, "#7ab839", 0.0), (taken, "#d85a62", bw))
                for val, col, dx in series:
                    if val <= 0:
                        continue
                    h = max(2.0, (val / float(peak)) * plot.height())
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(col))
                    p.drawRoundedRect(QRectF(cx + dx - bw * 0.5, plot.bottom() - h, bw - 0.8, h), 1.5, 1.5)
                if n <= 10 or i % 2 == 0 or i == n - 1:
                    p.setPen(QColor("#7e929c"))
                    p.drawText(QRectF(x0, plot.bottom() + 2, step, 12), Qt.AlignCenter, lbl)
        else:
            poly: list[QPointF] = []
            for i, (lbl, dps, _xp, _dmg, ko) in enumerate(self._points):
                x0 = plot.left() + i * step
                cx = x0 + step * 0.5
                h = max(2.0, (dps / float(peak)) * plot.height())
                bw = max(4.0, min(14.0, step * 0.48))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(216, 90, 98, 120) if ko else QColor(47, 168, 184, 130))
                p.drawRoundedRect(QRectF(cx - bw * 0.5, plot.bottom() - h, bw, h), 2.0, 2.0)
                poly.append(QPointF(cx, plot.bottom() - h))
                if n <= 10 or i % 2 == 0 or i == n - 1:
                    p.setPen(QColor("#7e929c"))
                    p.drawText(QRectF(x0, plot.bottom() + 2, step, 12), Qt.AlignCenter, lbl)
            if len(poly) >= 2:
                p.setPen(QPen(QColor("#e8d189"), 1.6))
                for a, b in zip(poly, poly[1:]):
                    p.drawLine(a, b)
            for pt, (_, _, _, _, ko) in zip(poly, self._points):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#e06c6e" if ko else "#f2dc7e"))
                p.drawEllipse(pt, 2.4, 2.4)
        p.end()


class FightDetailView(QWidget):
    """Reusable detailed fight breakdown widget supporting both compact vertical and 16:9 landscape."""

    def __init__(
        self,
        show_session_compare: bool = False,
        section: str = "all",
        landscape: bool = False,
        on_export_png: Callable[[], None] | None = None,
        on_copy_discord: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.show_session_compare = show_session_compare
        self._section = section
        self._landscape = bool(landscape and section == "all")
        self._insp_idx = 0
        self._view_mode = "summary"  # "live" | "summary"
        self._last_auto_active: bool | None = None
        self._last_records: dict[str, Any] | None = None
        self._hide_name: bool = False
        self._last_session_ref: SessionStats | None = None
        self._last_now_wall: float = 0.0
        self.export_png_btn: QPushButton | None = None
        self.copy_discord_btn: QPushButton | None = None
        self._elem_bar: _ElementBarWidget | None = None
        self._quick_strip_lbl: QLabel | None = None
        self._insp_stack: QStackedWidget | None = None
        self._btn_insp_turns: QPushButton | None = None
        self._btn_insp_details: QPushButton | None = None
        self._btn_insp_rewards: QPushButton | None = None
        self._btn_insp_timeline: QPushButton | None = None
        self._timeline_layout: QVBoxLayout | None = None
        self._timeline_sig: Any = None
        self._timeline_plain: str = ""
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
        kpi_row.setSpacing(10 if self._landscape else 5)
        t_dmg, self.dmg_val, self.dmg_sub = _make_kpi_tile("kpi_dmg_total", "#2fa8b8", icon_name="damage")
        t_dps, self.dps_val, self.dps_sub = _make_kpi_tile("kpi_dps", "#35a7d8", icon_name="sword", icon_tint="#35a7d8")
        t_best, self.best_val, self.best_sub = _make_kpi_tile("kpi_best_hit", "#e8d189", icon_name="crit")
        for tile in (t_dmg, t_dps, t_best):
            if self._landscape:
                tile.setMinimumHeight(78)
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

        self.rew_challenges_box = QFrame()
        self.rew_challenges_box.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(22, 29, 43, 228), stop:1 rgba(13, 18, 28, 236)); "
            "border: 1px solid #4e4226; border-left: 3px solid #f6dc7e; border-radius: 6px; }"
        )
        rc_l = QVBoxLayout(self.rew_challenges_box)
        rc_l.setContentsMargins(9, 7, 9, 7)
        rc_l.setSpacing(6)
        rc_hdr = QLabel(tr("rew_challenges_lbl").upper())
        rc_hdr.setStyleSheet(
            "color: #f6dc7e; font-size: 9.5px; font-weight: bold; letter-spacing: 0.7px; "
            "background: transparent; border: none;"
        )
        rc_l.addWidget(rc_hdr)
        self._rew_challenges_grid = QGridLayout()
        self._rew_challenges_grid.setContentsMargins(0, 0, 0, 0)
        self._rew_challenges_grid.setHorizontalSpacing(8)
        self._rew_challenges_grid.setVerticalSpacing(6)
        rc_l.addLayout(self._rew_challenges_grid)
        self.rew_challenges_box.setVisible(False)
        self._rew_challenges_sig: tuple[tuple[str, bool], ...] = ()

        self.rew_extra_lbl = QLabel("")
        self.rew_extra_lbl.setWordWrap(True)
        self.rew_extra_lbl.setStyleSheet(
            "color: #9be0b0; font-size: 10px; background: transparent; border: none; padding-top: 4px;"
        )
        self.rew_extra_lbl.setVisible(False)
        next_row = 5 if show_session_compare else 3
        rew_grid.addWidget(self.rew_challenges_box, next_row, 0, 1, 4)
        rew_grid.addWidget(self.rew_extra_lbl, next_row + 1, 0, 1, 4)

        self.autopsy_panel = QFrame()
        self.autopsy_panel.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(36, 16, 22, 224), stop:0.55 rgba(20, 18, 26, 232), stop:1 rgba(13, 16, 23, 238)); "
            "border: 1px solid rgba(224, 118, 126, 125); border-left: 3px solid #e0767e; border-radius: 6px; }"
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
            sum_lay.setSpacing(10)

            # --- TIER 1: Full-Width Smash Ultimate Results Hero Banner (Status + Enemies + Element Bar) ---
            hero_card = _SmashStageBanner("idle")
            hero_card.setObjectName("combatHeroCard")
            self._hero_banner: _SmashStageBanner | None = hero_card
            hero_lay = QVBoxLayout(hero_card)
            hero_lay.setContentsMargins(20, 9, 16, 9)
            hero_lay.setSpacing(6)

            meta_row = QHBoxLayout()
            meta_row.setContentsMargins(0, 0, 0, 0)
            meta_row.setSpacing(10)
            meta_row.addWidget(self.title_lbl, 0)
            meta_row.addWidget(self.sub_lbl, 1)
            meta_row.addWidget(self.clock_lbl, 0)
            if on_copy_discord is not None:
                self.copy_discord_btn = _bind_i18n(
                    QPushButton(tr("btn_copy_discord")),
                    "btn_copy_discord",
                    tip_key="btn_copy_discord_tip",
                )
                self.copy_discord_btn.setCursor(Qt.PointingHandCursor)
                self.copy_discord_btn.setFixedHeight(25)
                self.copy_discord_btn.setMaximumWidth(104)
                self.copy_discord_btn.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
                self.copy_discord_btn.setStyleSheet(
                    "QPushButton { background: rgba(46, 56, 98, 225); color: #eef2ff; "
                    "border: 1px solid #7289da; border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 0px 9px; }"
                    "QPushButton:hover { background: rgba(66, 80, 138, 245); border-color: #9bb0ff; }"
                )
                self.copy_discord_btn.clicked.connect(on_copy_discord)
                meta_row.addWidget(self.copy_discord_btn, 0)
            if on_export_png is not None:
                self.export_png_btn = _bind_i18n(
                    QPushButton(tr("btn_export_png")),
                    "btn_export_png",
                    tip_key="btn_export_png_tip",
                )
                self.export_png_btn.setCursor(Qt.PointingHandCursor)
                self.export_png_btn.setFixedHeight(25)
                self.export_png_btn.setMaximumWidth(124)
                self.export_png_btn.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
                self.export_png_btn.setStyleSheet(
                    "QPushButton { background: rgba(98, 86, 56, 225); color: #fff6dc; "
                    "border: 1px solid #e2c87e; border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 0px 10px; }"
                    "QPushButton:hover { background: rgba(132, 114, 72, 245); border-color: #fae69a; }"
                )
                self.export_png_btn.clicked.connect(on_export_png)
                meta_row.addWidget(self.export_png_btn, 0)
            hero_lay.addLayout(meta_row)
            hero_lay.addWidget(self.enemy_strip_widget)

            self._elem_bar = _ElementBarWidget()
            self._elem_bar.setFixedHeight(7)
            hero_lay.addWidget(self._elem_bar)
            hero_lay.addWidget(self.elem_lbl)
            sum_lay.addWidget(hero_card, 0)

            # --- TIER 2: Full-Width 3 Giant Smash KPI Slabs (wide, bold, uncramped numbers!) ---
            sum_lay.addWidget(kpi_w, 0)

            # --- TIER 3: Spacious 2-Column Body (Spells + Quick Strip | Tabbed Combat Inspector) ---
            cols = QHBoxLayout()
            cols.setContentsMargins(0, 0, 0, 0)
            cols.setSpacing(14)

            left_col = QVBoxLayout()
            left_col.setContentsMargins(0, 0, 0, 0)
            left_col.setSpacing(8)

            sp_hdr = _bind_i18n(QLabel(tr("sec_spells").upper()), "sec_spells", upper=True)
            sp_hdr.setStyleSheet(
                "color: #a6b8c4; font-size: 10px; font-weight: bold; letter-spacing: 1px; "
                "background: transparent; border: none; padding-left: 2px;"
            )
            left_col.addWidget(sp_hdr)
            spell_box.setMinimumHeight(168)
            spell_box.setStyleSheet(
                "QFrame { background: rgba(15, 19, 25, 210); "
                "border: 1px solid rgba(74, 86, 102, 115); border-radius: 8px; }"
            )
            left_col.addWidget(spell_box, 1)

            quick_frame = QFrame()
            quick_frame.setStyleSheet(
                "QFrame { background: rgba(15, 19, 25, 200); "
                "border: 1px solid rgba(72, 84, 98, 110); border-radius: 7px; }"
            )
            qf_lay = QHBoxLayout(quick_frame)
            qf_lay.setContentsMargins(12, 8, 12, 8)
            self._quick_strip_lbl = QLabel("")
            self._quick_strip_lbl.setTextFormat(Qt.RichText)
            self._quick_strip_lbl.setWordWrap(True)
            self._quick_strip_lbl.setStyleSheet(
                "color: #dce4ea; font-size: 11px; background: transparent; border: none;"
            )
            qf_lay.addWidget(self._quick_strip_lbl, 1)
            left_col.addWidget(quick_frame, 0)

            self.control_panel.setVisible(False)
            left_col.addWidget(self.control_panel, 0)

            # Right Column: Tabbed Inspector [Turnos | Autopsia y Detalles | Recompensas]
            insp_frame = QFrame()
            insp_frame.setObjectName("combatInspectorCard")
            insp_frame.setStyleSheet(
                "QFrame#combatInspectorCard { background: rgba(17, 21, 28, 222); "
                "border: 1px solid rgba(76, 88, 104, 125); border-radius: 8px; }"
            )
            insp_lay = QVBoxLayout(insp_frame)
            insp_lay.setContentsMargins(12, 10, 12, 10)
            insp_lay.setSpacing(9)

            tab_bar = QHBoxLayout()
            tab_bar.setContentsMargins(0, 0, 0, 0)
            tab_bar.setSpacing(6)
            self._btn_insp_turns = QPushButton(tr("combat_tab_turns"))
            self._btn_insp_details = QPushButton(tr("combat_tab_details"))
            self._btn_insp_rewards = QPushButton(tr("sec_rewards"))
            self._btn_insp_timeline = QPushButton(tr("combat_tab_timeline"))
            for idx, (btn, ico_nm) in enumerate(
                (
                    (self._btn_insp_turns, "hourglass"),
                    (self._btn_insp_details, "hp"),
                    (self._btn_insp_rewards, "trophy"),
                    (self._btn_insp_timeline, "timeline"),
                )
            ):
                btn.setCursor(Qt.PointingHandCursor)
                btn.setFixedHeight(28)
                pm = load_game_qpixmap(ico_nm, 13, "#e8d189")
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
            insp_sep.setStyleSheet("background: rgba(78, 90, 106, 125); border: none;")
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
            pt_l.setSpacing(8)
            pt_l.addWidget(self.turn_card, 0)
            self.turn_chart = _MiniMetricChart("turns")
            self.turn_chart.setVisible(False)
            pt_l.addWidget(self.turn_chart, 0)
            pt_l.addStretch(1)
            self._insp_stack.addWidget(p_turns)

            # Page 1: Combat Metrics + Incoming Autopsy
            p_det = QWidget()
            p_det.setStyleSheet("background: transparent;")
            pd_l = QVBoxLayout(p_det)
            pd_l.setContentsMargins(3, 4, 3, 4)
            pd_l.setSpacing(10)
            pd_l.addWidget(cmb_panel)
            self.autopsy_header = _bind_i18n(
                QLabel(tr("sec_autopsy").upper()), "sec_autopsy", upper=True
            )
            self.autopsy_header.setStyleSheet(
                "color: #a0b4c0; font-size: 9.5px; font-weight: bold; letter-spacing: 0.9px; "
                "background: transparent; border: none; padding-top: 3px;"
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
            pr_l.setContentsMargins(3, 4, 3, 4)
            pr_l.setSpacing(8)
            pr_l.addWidget(rew_panel)
            pr_l.addStretch(1)
            self._insp_stack.addWidget(p_rew)

            # Page 3: Chronological Turn-by-Turn Combat Timeline / Text Replay
            p_tl = QWidget()
            p_tl.setStyleSheet("background: transparent;")
            tl_outer = QVBoxLayout(p_tl)
            tl_outer.setContentsMargins(2, 2, 2, 2)
            tl_outer.setSpacing(5)
            tl_hdr = QHBoxLayout()
            tl_hdr.setContentsMargins(0, 0, 0, 0)
            tl_hdr.addStretch(1)
            self._tl_copy_btn = _bind_i18n(QPushButton(tr("timeline_copy_btn")), "timeline_copy_btn")
            self._tl_copy_btn.setCursor(Qt.PointingHandCursor)
            self._tl_copy_btn.setFixedHeight(22)
            self._tl_copy_btn.setStyleSheet(_WAKFU_PILL_OFF)
            self._tl_copy_btn.clicked.connect(self._copy_timeline_text)
            tl_hdr.addWidget(self._tl_copy_btn)
            tl_outer.addLayout(tl_hdr)
            tl_scroll = _FitWidthScrollArea()
            tl_scroll.setWidgetResizable(True)
            tl_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            tl_scroll.setStyleSheet(_SCROLLBAR_QSS)
            tl_host = QWidget()
            tl_host.setStyleSheet("background: transparent;")
            self._timeline_layout = QVBoxLayout(tl_host)
            self._timeline_layout.setContentsMargins(0, 0, 2, 0)
            self._timeline_layout.setSpacing(4)
            self._timeline_layout.addStretch(1)
            tl_scroll.setWidget(tl_host)
            tl_outer.addWidget(tl_scroll, 1)
            self._insp_stack.addWidget(p_tl)

            self._insp_stack.setCurrentIndex(0)
            self._sync_insp_tab_styles()
            insp_lay.addWidget(self._insp_stack, 1)

            if self.show_session_compare:
                cols.addLayout(left_col, 12)
                cols.addWidget(insp_frame, 10)
                sum_lay.addLayout(cols, 1)
            else:
                # History Detail right pane (~620px): stack full-width Spells above full-width Inspector so spell names never clip
                sum_lay.addLayout(left_col, 0)
                sum_lay.addWidget(insp_frame, 1)

            if self.show_session_compare:
                # Top bold Smash mode switcher: [● En vivo | Resumen] (auto-switches on combat start/end)
                mode_row = QHBoxLayout()
                mode_row.setContentsMargins(0, 0, 0, 0)
                mode_row.setSpacing(8)
                self.btn_mode_live = QPushButton(f"● {tr('combat_mode_live')}")
                self.btn_mode_summary = QPushButton(tr("combat_mode_summary"))
                for btn, md, ico_nm in (
                    (self.btn_mode_live, "live", "battle"),
                    (self.btn_mode_summary, "summary", "book"),
                ):
                    btn.setCursor(Qt.PointingHandCursor)
                    btn.setFixedHeight(27)
                    pm = load_game_qpixmap(ico_nm, 13, "#e8d189")
                    if pm is not None and not pm.isNull():
                        btn.setIcon(QIcon(pm))
                        btn.setIconSize(pm.size())
                    btn.clicked.connect(lambda _c=False, m=md: self.set_view_mode(m))
                    mode_row.addWidget(btn)
                mode_row.addStretch(1)
                outer.addLayout(mode_row)

                self._summary_scroll = _FitWidthScrollArea()
                self._summary_scroll.setWidgetResizable(True)
                self._summary_scroll.setFrameShape(QFrame.NoFrame)
                self._summary_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                self._summary_scroll.setStyleSheet(
                    "QScrollArea { background: transparent; border: none; }" + _SCROLLBAR_QSS
                )
                self._summary_scroll.setWidget(summary_page)

                self._view_stack = _ActivePageStack()
                self._view_stack.setStyleSheet("background: transparent;")
                self.live_stage = _LiveTacticalStage()
                self._view_stack.addWidget(self._summary_scroll)
                self._view_stack.addWidget(self.live_stage)
                self._view_stack.setCurrentWidget(self._summary_scroll)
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
        self._view_stack.updateGeometry()
        self.updateGeometry()
        self._sync_mode_buttons()
        if norm == "live":
            self.live_stage.update_live(
                self._last_fight_ref,
                self._last_session_ref,
                self._last_now_wall,
                records=self._last_records,
                rebuild=True,
                hide_name=self._hide_name,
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
        self._insp_idx = max(0, min(int(idx), 3))
        self._insp_stack.setCurrentIndex(self._insp_idx)
        self._sync_insp_tab_styles()

    def _sync_insp_tab_styles(self) -> None:
        if (
            self._btn_insp_turns is None
            or self._btn_insp_details is None
            or self._btn_insp_rewards is None
            or self._btn_insp_timeline is None
        ):
            return
        for idx, btn in enumerate(
            (
                self._btn_insp_turns,
                self._btn_insp_details,
                self._btn_insp_rewards,
                self._btn_insp_timeline,
            )
        ):
            btn.setStyleSheet(_make_segmented_pill_css(idx == self._insp_idx))

    def _copy_timeline_text(self) -> None:
        if not self._timeline_plain:
            return
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self._timeline_plain)
            _notify(self, tr("combat_tab_timeline"), tr("timeline_copied"), icon_name="timeline")

    def _sync_timeline(self, fight: FightStats | None) -> None:
        if self._timeline_layout is None:
            return
        rows = fight.build_timeline() if fight is not None else []
        cur_lang = get_language()
        sig = (
            cur_lang,
            tuple(
                (
                    r["turn"],
                    r["damage_dealt"],
                    r["damage_taken"],
                    r["healing"],
                    tuple(r["top_spells"]),
                    tuple(r["deaths"]),
                    tuple(r["failed_challenges"]),
                    tuple(r["notable_states"]),
                )
                for r in rows
            ),
        )
        if sig == self._timeline_sig:
            return
        self._timeline_sig = sig
        _clear_layout(self._timeline_layout)
        if not rows:
            self._timeline_plain = ""
            empty = QLabel(tr("timeline_empty"))
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("color: #7c8d96; font-size: 10px; background: transparent; border: none; padding: 12px;")
            self._timeline_layout.addWidget(empty)
            self._timeline_layout.addStretch(1)
            return
        plain_lines: list[str] = []
        for r in rows:
            sp_txt = ", ".join(
                f"{spell_display_name(sn)} ({fmt_int(dmg)})" if dmg > 0 else f"{spell_display_name(sn)} x{uses}"
                for sn, dmg, uses, _c in r["top_spells"]
            )
            ev_bits: list[str] = []
            if r["notable_states"]:
                ev_bits.append("⚡ " + ", ".join(r["notable_states"]))
            if r["deaths"]:
                ev_bits.append("☠ " + ", ".join(r["deaths"]))
            if r["failed_challenges"]:
                ev_bits.append("✗ " + ", ".join(r["failed_challenges"]))
            plain_lines.append(
                f"T{r['turn']}: DMG {fmt_int(r['damage_dealt'])} | REC {fmt_int(r['damage_taken'])}"
                + (f" | {sp_txt}" if sp_txt else "")
                + (f" | {' · '.join(ev_bits)}" if ev_bits else "")
            )
            card = QFrame()
            border_c = "#d66b72" if (r["deaths"] or r["failed_challenges"]) else ("#e8c468" if r["notable_states"] else "#364652")
            card.setStyleSheet(
                f"QFrame {{ background: rgba(20, 25, 33, 215); border: 1px solid #303a45; "
                f"border-left: 3px solid {border_c}; border-radius: 5px; }}"
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(7, 5, 7, 5)
            cl.setSpacing(2)
            head_html = (
                f'<b style="color:#f6dc7e;">T{r["turn"]}</b> · '
                f'<b style="color:#6fd4e2;">{fmt_int(r["damage_dealt"])}</b> {html.escape(tr("dmg_lower"))} · '
                f'<span style="color:#df6972;">{fmt_int(r["damage_taken"])} {html.escape(tr("rec_word"))}</span>'
            )
            if r["healing"] > 0:
                head_html += f' · <span style="color:#84c644;">+{fmt_int(r["healing"])}</span>'
            hl = QLabel(head_html)
            hl.setTextFormat(Qt.RichText)
            hl.setWordWrap(True)
            hl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            cl.addWidget(hl)
            if sp_txt:
                sl = QLabel(sp_txt)
                sl.setWordWrap(True)
                sl.setStyleSheet("color: #c9d5dc; font-size: 9.5px; background: transparent; border: none;")
                cl.addWidget(sl)
            if ev_bits:
                el = QLabel("  ·  ".join(ev_bits))
                el.setWordWrap(True)
                el.setStyleSheet("color: #f4b8c0; font-size: 9px; font-weight: bold; background: transparent; border: none;")
                cl.addWidget(el)
            self._timeline_layout.addWidget(card)
        self._timeline_plain = "\n".join(plain_lines)
        self._timeline_layout.addStretch(1)

    def _open_enemy_breakdown(self, enemy_name: str) -> None:
        fight = self._last_fight_ref
        if fight is None:
            return
        info = fight.enemy_breakdown(enemy_name)
        disp = monster_display_name(enemy_name, breed_id=info.get("breed_id"))
        dlg = WakfuDialog(self, title=tr("enemy_dlg_title", enemy=disp), icon_name="battle", on_top=True)
        dlg.setMinimumWidth(340)
        dlg.setStyleSheet(_WAKFU_DIALOG_QSS)
        lay = dlg.body_layout
        tot = max(1, int(info["total_damage"]))
        if info["total_damage"] <= 0:
            lbl = QLabel(tr("enemy_dlg_empty"))
            lbl.setStyleSheet("color: #8fa0a8; font-size: 11px;")
            lay.addWidget(lbl)
        else:
            hdr = QLabel(f"<b style='color:#f6dc7e;'>{html.escape(disp)}</b> · <b>{fmt_int(info['total_damage'])}</b> {html.escape(tr('dmg_lower'))}")
            hdr.setTextFormat(Qt.RichText)
            hdr.setStyleSheet("font-size: 11.5px;")
            lay.addWidget(hdr)
            for sec_key, items, is_spell in (
                ("enemy_dlg_by_actor", info["by_actor"], False),
                ("enemy_dlg_by_spell", info["by_spell"], True),
            ):
                if not items:
                    continue
                sh = QLabel(tr(sec_key).upper())
                sh.setStyleSheet("color: #9ec4cc; font-size: 9.5px; font-weight: bold; margin-top: 4px;")
                lay.addWidget(sh)
                for nm, dmg in items[:6]:
                    pct = int(round((dmg * 100.0) / tot))
                    disp_n = spell_display_name(nm) if is_spell else nm
                    rl = QLabel(f"<b style='color:#f4ede0;'>{html.escape(disp_n)}</b> — <span style='color:#f6dc7e;'>{fmt_int(dmg)}</span> <span style='color:#8fa4b0;'>({pct}%)</span>")
                    rl.setTextFormat(Qt.RichText)
                    rl.setStyleSheet("font-size: 10.5px; padding: 2px 4px; background: rgba(20,25,34,185); border-radius: 4px;")
                    lay.addWidget(rl)
        ok_btn = QPushButton("OK")
        ok_btn.setObjectName("saveBtn")
        ok_btn.clicked.connect(dlg.accept)
        lay.addWidget(ok_btn, 0, Qt.AlignRight)
        dlg.exec_()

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
            if self._btn_insp_timeline is not None:
                self._btn_insp_timeline.setText(tr("combat_tab_timeline"))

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
            chip = _ClickableStateCard(lambda en=name: self._open_enemy_breakdown(en))
            chip.setMinimumHeight(30 if self._landscape else 26)
            chip.setToolTip(f"{disp_name}\n{tr('enemy_click_tip')}")
            bcol = "#8c4248" if all_ko else "#387886"
            bgcol = "rgba(42, 18, 22, 200)" if all_ko else "rgba(14, 28, 35, 218)"
            chip.setStyleSheet(
                f"QFrame {{ background: {bgcol}; border: 1px solid {bcol}; border-radius: 5px; }}"
            )
            cl = QHBoxLayout(chip)
            cl.setContentsMargins(7 if self._landscape else 4, 3, 8 if self._landscape else 5, 3)
            cl.setSpacing(6 if self._landscape else 4)
            cl.addWidget(
                _make_monster_portrait_label(
                    breed_id, name, width=32 if self._landscape else 28, height=30 if self._landscape else 24, ko=all_ko
                )
            )
            max_nm = 24 if self._landscape else 15
            short_nm = disp_name if len(disp_name) <= max_nm else (disp_name[: max_nm - 1] + "…")
            count_tag = f" ×{cnt}" if cnt > 1 else ""
            if all_ko:
                ko_tag = ' <span style="color:#ff9b90;font-weight:bold;">KO</span>'
            elif ko_cnt > 0:
                ko_tag = f' <span style="color:#e5b55c;">({cnt - ko_cnt}/{cnt})</span>'
            else:
                ko_tag = ""
            txt_col = "#9ca2a6" if all_ko else "#f6efe0"
            fsz = "10.5px" if self._landscape else "9px"
            lbl = QLabel(
                f'<span style="color:{txt_col};font-size:{fsz};font-weight:bold;">'
                f'{html.escape(short_nm)}{count_tag}</span>{ko_tag}'
            )
            lbl.setTextFormat(Qt.RichText)
            lbl.setStyleSheet("background: transparent; border: none;")
            cl.addWidget(lbl, 1)
            if self._landscape:
                self.enemy_strip_layout.addWidget(chip, 0, idx)
            else:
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

        sub_hdr = QLabel(
            f'<b style="color:#f4aeb4;">⚠ {html.escape(tr("autopsy_subtitle", total=fmt_int(fight.damage_taken)))}</b>'
        )
        sub_hdr.setTextFormat(Qt.RichText)
        sub_hdr.setStyleSheet(
            "font-size: 9.5px; background: rgba(224, 118, 126, 26); "
            "border: 1px solid rgba(224, 118, 126, 70); border-radius: 4px; padding: 3px 6px;"
        )
        self.autopsy_rows_layout.addWidget(sub_hdr)

        tot_taken = max(1, int(fight.damage_taken))
        max_src = max(1, max(sp.damage for _, sp in ordered))
        for src, sp in ordered:
            card = QFrame()
            dom = sp.dominant_element()
            el_col = ELEM_COLORS.get(dom, "#e0767e")
            card.setStyleSheet(
                f"QFrame {{ background: rgba(18, 22, 30, 215); "
                f"border: 1px solid rgba(90, 98, 114, 95); border-left: 3px solid {el_col}; border-radius: 5px; }}"
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(7, 5, 7, 5)
            cl.setSpacing(3)

            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            enemy_name = src.split(" · ", 1)[0].strip()
            breed_id = fight.enemy_breeds.get(enemy_name)
            row.addWidget(_make_monster_portrait_label(breed_id, enemy_name, width=30, height=28))
            dmg_html = _format_damage_html(fmt_int(sp.damage), dom)
            disp_src = localized_source_label(src, fight.enemy_breeds, lang=cur_lang)
            pct = int(round(100.0 * sp.damage / tot_taken))
            lbl = QLabel(
                f'<b style="color:#f6ecea;">{html.escape(disp_src)}</b> '
                f'<span style="color:#9aa8b4;">({sp.hits}x)</span>'
            )
            lbl.setTextFormat(Qt.RichText)
            lbl.setWordWrap(True)
            lbl.setStyleSheet("font-size: 9.5px; background: transparent; border: none;")
            row.addWidget(lbl, 1)

            val_lbl = QLabel(
                f'{dmg_html} <span style="color:#f4aeb4; font-size:8.5px; font-weight:bold;">({pct}%)</span>'
            )
            val_lbl.setTextFormat(Qt.RichText)
            val_lbl.setStyleSheet("font-size: 9.5px; background: transparent; border: none;")
            row.addWidget(val_lbl, 0)
            cl.addLayout(row)

            bar_bg = QFrame()
            bar_bg.setFixedHeight(4)
            bar_bg.setStyleSheet("QFrame { background: rgba(40, 46, 58, 190); border: none; border-radius: 2px; }")
            bl = QHBoxLayout(bar_bg)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(0)
            fill_pct = max(4, min(100, int(round(100.0 * sp.damage / max_src))))
            bar_fill = QFrame()
            bar_fill.setStyleSheet(
                f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {el_col}, stop:1 #f6dc7e); "
                f"border: none; border-radius: 2px; }}"
            )
            bl.addWidget(bar_fill, fill_pct)
            if fill_pct < 100:
                bl.addStretch(100 - fill_pct)
            cl.addWidget(bar_bg)

            self.autopsy_rows_layout.addWidget(card)

    def update_fight(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        rebuild_lists: bool,
        now_wall: float,
        records: dict[str, Any] | None = None,
        hide_name: bool = False,
    ) -> None:
        """Refresh fight labels, auto-switching between Live Tactical and Post-Combat Summary."""
        self._last_fight_ref = fight
        self._last_session_ref = session
        self._last_now_wall = now_wall
        self._hide_name = bool(hide_name)
        if records is not None:
            self._last_records = records
        if self._view_stack is not None and self.live_stage is not None:
            is_active = bool(fight is not None and fight.active)
            if self._last_auto_active is None or is_active != self._last_auto_active:
                self._last_auto_active = is_active
                self._view_mode = "live" if is_active else "summary"
                self._view_stack.setCurrentIndex(1 if is_active else 0)
                self._view_stack.updateGeometry()
                self.updateGeometry()
                self._sync_mode_buttons()
            if self._view_mode == "live" or rebuild_lists:
                self.live_stage.update_live(
                    fight, session, now_wall, records=self._last_records, rebuild=rebuild_lists,
                    hide_name=self._hide_name,
                )
        self.turn_card.update_turn(fight)
        if hasattr(self, "turn_chart"):
            self.turn_chart.set_turn_series(fight)
        self._sync_enemy_strip(fight)
        self._sync_autopsy_rows(fight)
        if fight is None:
            if getattr(self, "_hero_banner", None) is not None:
                self._hero_banner.set_mode("idle")
            self.title_lbl.setText(tr("no_combat_selected"))
            self.title_lbl.setStyleSheet(
                "color: #d0d8de; font-size: 13px; font-weight: bold; "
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
                status_txt = f"⚔ {tr('in_progress').upper()}"
                status_col = "#fff4cc"
                pill_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(46,126,138,235), stop:1 rgba(114,94,46,235))"
                banner_mode = "live"
                num_prefix = f"#{session.fights + 1} · " if session else ""
            elif fight.player_ko:
                status_txt = f"☠ {tr('defeat').upper()}"
                status_col = "#ffd6d9"
                pill_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(152,38,48,238), stop:1 rgba(98,32,38,235))"
                banner_mode = "defeat"
                num_prefix = f"#{fight.number} · " if fight.number else ""
            else:
                status_txt = f"🏆 {tr('victory').upper()}"
                status_col = "#fff7d6"
                pill_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(42,126,76,238), stop:1 rgba(118,96,42,235))"
                banner_mode = "victory"
                num_prefix = f"#{fight.number} · " if fight.number else ""

            if getattr(self, "_hero_banner", None) is not None:
                prev_fnum = getattr(self, "_last_banner_fight_num", None)
                fnum_key = (fight.number, banner_mode)
                self._hero_banner.set_mode(banner_mode, trigger_glint=(prev_fnum != fnum_key))
                self._last_banner_fight_num = fnum_key

            self.title_lbl.setText(f"{num_prefix}{status_txt}")
            if self._landscape:
                self.title_lbl.setStyleSheet(
                    f"color: {status_col}; font-size: 14px; font-weight: bold; letter-spacing: 0.7px; "
                    f"background: {pill_bg}; border: 1px solid #f4de82; "
                    "border-radius: 5px; padding: 4px 14px;"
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

            single_el = _single_element_or_empty(fight.by_element)
            self.dmg_val.setText(
                _format_damage_html(fmt_int(fight.damage_dealt), single_el, show_light_badge=False)
            )
            elem_sub = _render_elements_compact_html(fight.by_element, fight.damage_dealt)
            self.dmg_sub.setText(elem_sub if elem_sub else f"{fight.hits}")

            if fight.active and fight.placement_phase:
                self.dps_val.setText('<b style="color:#e5b55c;">0/s</b>')
                self.dps_sub.setText(f"⏳ {tr('timer_placement')} · {fight.turns}t")
            else:
                self.dps_val.setText(f'<b style="color:#35a7d8;">{fmt_int(dps)}/s</b>')
                pb_tag = ""
                skey = fight.split_key()
                rec = self._last_records.get(skey) if (self._last_records and skey) else None
                if isinstance(rec, dict) and rec.get("best_s"):
                    diff = dur - float(rec["best_s"])
                    d_col = "#7ab839" if diff <= 0 else "#e06c53"
                    sign = "-" if diff <= 0 else "+"
                    pb_tag = f' · <b style="color:{d_col};">PB {sign}{fmt_stopwatch(abs(diff))}</b>'
                self.dps_sub.setText(f"⏱ {fmt_duration(dur)} · {fight.turns}t{pb_tag}")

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
            self._update_challenges_box(fight.challenge_names if fight else [])
        elif not self.show_session_compare and fight is not None:
            self.rew_xp_fight.setText(f"+{fmt_int(fight.xp)}")
            self.rew_lvl_up.setText(f"+{fight.level_ups}")
            self.rew_kamas_fight.setText(("+" if fight.kamas >= 0 else "") + fmt_int(fight.kamas))
            self.rew_chal_fight.setText(f"{fight.challenges_won}/{fight.challenges_total}")
            self.rew_quests_fight.setText(str(fight.quests_done))
            self.rew_drop_fight.setText(f"{fight.drops_count} {tr('obj_short')}")

            if fight.drops:
                dr_str = ", ".join(f"{q}x {item_display_name(n)}" for q, n in fight.drops[:5])
                self.rew_extra_lbl.setText(f"{tr('metric_drops')}: {dr_str}")
                self.rew_extra_lbl.setVisible(True)
            else:
                self.rew_extra_lbl.setVisible(False)
            self._update_challenges_box(fight.challenge_names)
        self._sync_timeline(fight)

    def _update_challenges_box(self, challenge_names: list[tuple[str, bool]]) -> None:
        """Render Wakfu/Smash-styled challenge cards with medal icons in the rewards panel."""
        sig = tuple((str(n), bool(w)) for n, w in (challenge_names or []))
        if sig == self._rew_challenges_sig:
            return
        self._rew_challenges_sig = sig
        while self._rew_challenges_grid.count():
            item = self._rew_challenges_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        if not sig:
            self.rew_challenges_box.setVisible(False)
            return

        for idx, (cname, won) in enumerate(sig):
            card = QFrame()
            if won:
                card.setStyleSheet(
                    "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                    "stop:0 rgba(46, 40, 22, 232), stop:1 rgba(22, 34, 44, 228)); "
                    "border: 1px solid #8a7134; border-radius: 5px; }"
                )
            else:
                card.setStyleSheet(
                    "QFrame { background: rgba(24, 22, 30, 215); "
                    "border: 1px solid #59333c; border-radius: 5px; }"
                )
            cl = QHBoxLayout(card)
            cl.setContentsMargins(7, 5, 8, 5)
            cl.setSpacing(7)

            badge_lbl = QLabel()
            badge_lbl.setFixedSize(22, 22)
            badge_lbl.setAlignment(Qt.AlignCenter)
            badge_lbl.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                + (
                    "stop:0 #b99748, stop:1 #6c531f); border: 1px solid #f6dc7e; border-radius: 11px;"
                    if won
                    else "stop:0 #4a2830, stop:1 #2b1a20); border: 1px solid #8c4b57; border-radius: 11px;"
                )
            )
            from art import load_game_qpixmap

            ico_px = load_game_qpixmap(
                "challenge" if won else "close",
                size=15 if won else 13,
                tint=None if won else "#e39aa6",
            )
            if ico_px.isNull() and won:
                ico_px = load_game_qpixmap("trophy", size=13, tint="#fff6d6")
            if not ico_px.isNull():
                badge_lbl.setPixmap(ico_px)
            cl.addWidget(badge_lbl, 0, Qt.AlignVCenter)

            name_lbl = QLabel(cname)
            name_lbl.setWordWrap(True)
            name_lbl.setStyleSheet(
                f"color: {'#fff3cf' if won else '#c2aeb3'}; "
                "font-size: 10.5px; font-weight: bold; background: transparent; border: none;"
            )
            cl.addWidget(name_lbl, 1)

            mark_lbl = QLabel("✓" if won else "✗")
            mark_lbl.setStyleSheet(
                f"color: {'#45e0ec' if won else '#d96b78'}; "
                "font-size: 11px; font-weight: bold; background: transparent; border: none;"
            )
            cl.addWidget(mark_lbl, 0, Qt.AlignVCenter)

            self._rew_challenges_grid.addWidget(card, idx // 2, idx % 2)
        self.rew_challenges_box.setVisible(True)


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

        self.session_chart = _MiniMetricChart("session")
        self.session_chart.setVisible(False)
        place_sec(self.session_chart, "combat")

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
        self,
        session: SessionStats,
        rebuild_lists: bool,
        now_wall: float,
        fight_history: list[FightStats] | None = None,
    ) -> None:
        """Update cumulative session dashboard."""
        if fight_history is not None and hasattr(self, "session_chart"):
            self.session_chart.set_session_series(fight_history)
        single_el = _single_element_or_empty(session.by_element)
        self.dmg_val.setText(
            _format_damage_html(fmt_int(session.total_damage), single_el, show_light_badge=False)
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


class FightCompareDialog(WakfuDialog):
    """Side-by-side comparison modal for two fights picked from HistoryView."""

    def __init__(
        self,
        parent: QWidget | None,
        fight_a: FightStats,
        fight_b: FightStats,
    ) -> None:
        super().__init__(
            parent,
            title=tr("hist_compare_title"),
            icon_name="sword",
            resizable=True,
        )
        self.setMinimumSize(500, 360)
        self.resize(540, 400)
        hdr = QLabel(
            f"<b>A:</b> #{fight_a.number} · {html.escape(localized_enemy_summary(fight_a))}"
            f"<br><b>B:</b> #{fight_b.number} · {html.escape(localized_enemy_summary(fight_b))}"
        )
        hdr.setWordWrap(True)
        hdr.setStyleSheet(
            "color: #eee8d9; font-size: 10px; background: rgba(24, 30, 38, 220); "
            "border: 1px solid #3c4854; border-radius: 5px; padding: 6px 8px;"
        )
        self.body_layout.addWidget(hdr)

        grid_box = QFrame()
        grid_box.setStyleSheet(
            "QFrame { background: rgba(20, 24, 30, 225); border: 1px solid #35414c; border-radius: 5px; }"
        )
        gl = QGridLayout(grid_box)
        gl.setContentsMargins(10, 8, 10, 8)
        gl.setHorizontalSpacing(12)
        gl.setVerticalSpacing(4)

        for col, text in enumerate(("", "A", "B", "Δ (B − A)")):
            hl = QLabel(text)
            hl.setStyleSheet(
                "color: #e8d189; font-size: 10px; font-weight: bold; background: transparent; border: none;"
            )
            hl.setAlignment(Qt.AlignRight if col > 0 else Qt.AlignLeft)
            gl.addWidget(hl, 0, col)

        def _top_spell(f: FightStats) -> str:
            if not f.spells:
                return "—"
            top_name, top = max(f.spells.items(), key=lambda kv: kv[1].damage)
            return f"{spell_display_name(top_name)} ({fmt_int(top.damage)})"

        def _crit_pct(f: FightStats) -> float:
            return (f.crits * 100.0 / f.casts) if f.casts > 0 else 0.0

        def _best_dmg(f: FightStats) -> int:
            return int(f.best_hit[0]) if isinstance(f.best_hit, tuple) and f.best_hit else 0

        ca, cb = _crit_pct(fight_a), _crit_pct(fight_b)
        ba, bb = _best_dmg(fight_a), _best_dmg(fight_b)
        rows: list[tuple[str, str, str, float | None, bool]] = [
            (tr("kpi_total_dmg"), fmt_int(fight_a.damage_dealt), fmt_int(fight_b.damage_dealt), float(fight_b.damage_dealt - fight_a.damage_dealt), True),
            (tr("stat_avg_dps"), f"{fmt_int(fight_a.dps())}/s", f"{fmt_int(fight_b.dps())}/s", float(fight_b.dps() - fight_a.dps()), True),
            (tr("stat_turns_time"), f"{fight_a.turns}t · {fmt_duration(fight_a.duration())}", f"{fight_b.turns}t · {fmt_duration(fight_b.duration())}", float(fight_b.duration() - fight_a.duration()), False),
            (tr("stat_crits"), f"{ca:.1f}%", f"{cb:.1f}%", float(cb - ca), True),
            (tr("kpi_best_hit"), fmt_int(ba), fmt_int(bb), float(bb - ba), True),
            (tr("stat_dmg_taken"), fmt_int(fight_a.damage_taken), fmt_int(fight_b.damage_taken), float(fight_b.damage_taken - fight_a.damage_taken), False),
            (tr("stat_total_heals"), fmt_int(fight_a.healing), fmt_int(fight_b.healing), float(fight_b.healing - fight_a.healing), True),
            (tr("stat_total_armor"), fmt_int(fight_a.armor), fmt_int(fight_b.armor), float(fight_b.armor - fight_a.armor), True),
            ("XP", fmt_compact(fight_a.xp), fmt_compact(fight_b.xp), float(fight_b.xp - fight_a.xp), True),
            ("Kamas", fmt_int(fight_a.kamas), fmt_int(fight_b.kamas), float(fight_b.kamas - fight_a.kamas), True),
            (tr("hist_top_spell"), _top_spell(fight_a), _top_spell(fight_b), None, True),
        ]

        for r_idx, (label, va, vb, delta, higher_better) in enumerate(rows, start=1):
            l_w = QLabel(label)
            l_w.setStyleSheet("color: #9cb2ba; font-size: 10px; background: transparent; border: none;")
            a_w = QLabel(va)
            a_w.setAlignment(Qt.AlignRight)
            a_w.setStyleSheet("color: #dbe5e8; font-size: 10px; background: transparent; border: none;")
            b_w = QLabel(vb)
            b_w.setAlignment(Qt.AlignRight)
            b_w.setStyleSheet("color: #f3ede0; font-size: 10px; font-weight: bold; background: transparent; border: none;")
            if delta is None or abs(delta) < 1e-6:
                d_txt, d_col = "—", "#8a98a0"
            else:
                good = (delta > 0) if higher_better else (delta < 0)
                d_col = "#88c959" if good else "#e06c6e"
                sign = "+" if delta > 0 else "−"
                mag = abs(delta)
                if label == tr("stat_crits"):
                    d_txt = f"{sign}{mag:.1f}%"
                elif label == tr("stat_turns_time"):
                    d_txt = f"{sign}{fmt_duration(mag)}"
                else:
                    d_txt = f"{sign}{fmt_int(int(round(mag)))}"
            d_w = QLabel(d_txt)
            d_w.setAlignment(Qt.AlignRight)
            d_w.setStyleSheet(f"color: {d_col}; font-size: 10px; font-weight: bold; background: transparent; border: none;")
            gl.addWidget(l_w, r_idx, 0)
            gl.addWidget(a_w, r_idx, 1)
            gl.addWidget(b_w, r_idx, 2)
            gl.addWidget(d_w, r_idx, 3)

        self.body_layout.addWidget(grid_box, 1)
        close_btn = QPushButton(tr("btn_close"))
        close_btn.setFixedHeight(26)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "QPushButton { background: #26353d; color: #f2ead9; border: 1px solid #4c7b88; "
            "border-radius: 4px; font-size: 10px; font-weight: bold; padding: 2px 14px; }"
            "QPushButton:hover { background: #314854; border-color: #e8d189; }"
        )
        close_btn.clicked.connect(self.accept)
        self.body_layout.addWidget(close_btn, alignment=Qt.AlignRight)


class _SmashHistoryCard(QFrame):
    """Smash Bros. Vault match card with slanted outcome slash, proportional damage bar, and hover sheen."""

    def __init__(self, is_defeat: bool, active: bool = False, dmg_ratio: float = 0.0) -> None:
        super().__init__()
        self._is_defeat = bool(is_defeat)
        self._active = bool(active)
        self._dmg_ratio = max(0.0, min(1.0, float(dmg_ratio)))
        self._hovered = False
        self._sheen_t: float = -1.0
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setStyleSheet("background: transparent; border: none;")

        self._sheen_anim = QVariantAnimation(self)
        self._sheen_anim.setDuration(320)
        self._sheen_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._sheen_anim.valueChanged.connect(self._on_sheen)

    def _on_sheen(self, val: Any) -> None:
        self._sheen_t = float(val)
        self.update()

    def set_active(self, active: bool) -> None:
        flag = bool(active)
        if flag != self._active:
            self._active = flag
            self.update()

    def enterEvent(self, event) -> None:
        self._hovered = True
        if _animations_enabled():
            self._sheen_anim.stop()
            self._sheen_anim.setStartValue(0.0)
            self._sheen_anim.setEndValue(1.0)
            self._sheen_anim.start()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w < 16 or h < 16:
            return
        cut = 8.0
        r = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        path = QPainterPath()
        path.moveTo(r.left(), r.top())
        path.lineTo(r.right() - cut, r.top())
        path.lineTo(r.right(), r.top() + cut)
        path.lineTo(r.right(), r.bottom())
        path.lineTo(r.left() + cut, r.bottom())
        path.lineTo(r.left(), r.bottom() - cut)
        path.closeSubpath()

        c_top = QColor("#f08a7e" if self._is_defeat else "#fae282")
        c_bot = QColor("#d94b56" if self._is_defeat else "#5ce082")

        p.save()
        p.setClipPath(path)

        bg = QLinearGradient(0.0, 0.0, w, h)
        if self._active:
            bg.setColorAt(0.0, QColor(58, 52, 38, 245))
            bg.setColorAt(0.55, QColor(36, 36, 38, 246))
            bg.setColorAt(1.0, QColor(24, 28, 36, 248))
        elif self._hovered:
            bg.setColorAt(0.0, QColor(38, 43, 54, 242))
            bg.setColorAt(1.0, QColor(24, 28, 36, 246))
        else:
            bg.setColorAt(0.0, QColor(27, 32, 41, 238))
            bg.setColorAt(1.0, QColor(18, 22, 29, 244))
        p.fillPath(path, bg)

        # Left outcome diagonal wash + slanted Smash slash
        wash = QLinearGradient(0.0, 0.0, w * 0.42, 0.0)
        wash.setColorAt(0.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), 42 if not self._active else 58))
        wash.setColorAt(1.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), 0))
        p.fillPath(path, wash)

        slash = QPainterPath()
        slash.moveTo(r.left(), r.top())
        slash.lineTo(r.left() + 9.0, r.top())
        slash.lineTo(r.left() + 3.5, r.bottom())
        slash.lineTo(r.left(), r.bottom())
        slash.closeSubpath()
        sg = QLinearGradient(0.0, 0.0, 0.0, h)
        sg.setColorAt(0.0, c_top)
        sg.setColorAt(1.0, c_bot)
        p.fillPath(slash, sg)

        # Proportional kxm damage bar along card base so peak fights stand out at a glance
        if self._dmg_ratio > 0.01:
            bar_w = max(14.0, (w - 18.0) * self._dmg_ratio)
            bg_tint = QLinearGradient(8.0, 0.0, 8.0 + bar_w, 0.0)
            bg_tint.setColorAt(0.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), 34))
            bg_tint.setColorAt(0.75, QColor(72, 201, 224, 24))
            bg_tint.setColorAt(1.0, QColor(72, 201, 224, 0))
            p.fillRect(QRectF(8.0, 0.0, bar_w, h), bg_tint)

            meter = QLinearGradient(8.0, h - 3.5, 8.0 + bar_w, h - 3.5)
            meter.setColorAt(0.0, c_bot)
            meter.setColorAt(0.65, QColor("#48c9e0"))
            meter.setColorAt(1.0, QColor("#fae282"))
            p.setPen(Qt.NoPen)
            p.setBrush(meter)
            p.drawRoundedRect(QRectF(9.0, h - 4.0, bar_w, 2.8), 1.4, 1.4)

        if self._active:
            tooth = QPainterPath()
            tooth.moveTo(r.right() - 5.5, r.top() + cut)
            tooth.lineTo(r.right(), r.top() + cut)
            tooth.lineTo(r.right(), r.bottom())
            tooth.lineTo(r.right() - 2.5, r.bottom())
            tooth.closeSubpath()
            p.fillPath(tooth, QColor("#ffe574"))

        if 0.0 <= self._sheen_t < 1.0:
            sx = -35.0 + (w + 70.0) * self._sheen_t
            sh = QLinearGradient(sx - 22.0, 0.0, sx + 22.0, h)
            sh.setColorAt(0.0, QColor(255, 255, 255, 0))
            sh.setColorAt(0.5, QColor(255, 246, 214, 52))
            sh.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(r, sh)
        p.restore()

        if self._active:
            b_pen = QPen(QColor("#f4dc84"), 1.6)
        elif self._hovered:
            b_pen = QPen(QColor("#b8a36c"), 1.2)
        else:
            b_pen = QPen(QColor("#38414e"), 1.0)
        p.setPen(b_pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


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
        self._compare_picks: list[int] = []
        self._hide_name: bool = False

        list_page = QWidget()
        list_page.setStyleSheet("background: transparent;")
        lp_outer = QVBoxLayout(list_page)
        lp_outer.setContentsMargins(0, 0, 0, 0)
        lp_outer.setSpacing(7)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(2, 0, 2, 0)
        top_bar.setSpacing(6)
        self.count_lbl = QLabel(tr("hist_count", n=0))
        self.count_lbl.setStyleSheet(
            "color: #b4c8d0; font-size: 10px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        top_bar.addWidget(self.count_lbl, 1)

        exp_css = (
            "QPushButton { background: #1e272e; color: #dce6ea; "
            "border: 1px solid #354752; border-radius: 4px; "
            "font-size: 9.5px; font-weight: bold; padding: 2px 8px; }"
            "QPushButton:hover { background: #293942; border-color: #45c9d8; color: #fff6dc; }"
        )
        for key, ico, cb in (
            ("btn_export_json", "book", on_export_json),
            ("btn_export_csv", "collect", on_export_csv),
        ):
            if cb is None:
                continue
            eb = _bind_i18n(QPushButton(tr(key)), key)
            eb.setCursor(Qt.PointingHandCursor)
            eb.setFixedHeight(24)
            eb.setStyleSheet(exp_css)
            epm = load_game_qpixmap(ico, 11, "#dce6ea")
            if epm is not None and not epm.isNull():
                eb.setIcon(QIcon(epm))
                eb.setIconSize(epm.size())
            eb.clicked.connect(cb)
            top_bar.addWidget(eb)

        self.clear_btn = _bind_i18n(
            QPushButton(tr("btn_clear_history")), "btn_clear_history"
        )
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setFixedHeight(24)
        self.clear_btn.setStyleSheet(
            "QPushButton { background: rgba(84, 26, 28, 195); color: #f6dada; "
            "border: 1px solid #a4474e; border-radius: 4px; "
            "font-size: 9.5px; font-weight: bold; padding: 2px 8px; }"
            "QPushButton:hover { background: rgba(118, 36, 38, 228); border-color: #f2dc7e; color: #ffffff; }"
            "QPushButton:disabled { background: #171d22; color: #54646c; border-color: #243038; }"
        )
        clr_pm = load_game_qpixmap("close", 11, "#f4c2c2")
        if clr_pm is not None and not clr_pm.isNull():
            self.clear_btn.setIcon(QIcon(clr_pm))
            self.clear_btn.setIconSize(clr_pm.size())
        if on_clear_history is not None:
            self.clear_btn.clicked.connect(on_clear_history)
        else:
            self.clear_btn.setVisible(False)
        top_bar.addWidget(self.clear_btn)
        lp_outer.addLayout(top_bar)

        filter_bar = QHBoxLayout()
        filter_bar.setContentsMargins(2, 0, 2, 0)
        filter_bar.setSpacing(6)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("hist_search_ph"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFixedHeight(26)
        self.search_edit.setStyleSheet(
            "QLineEdit { background: #171d22; color: #f0eadc; border: 1px solid #354752; "
            "border-radius: 5px; padding: 2px 8px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #45c9d8; }"
        )
        self.search_edit.textChanged.connect(self._on_filter_changed)
        filter_bar.addWidget(self.search_edit, 1)

        combo_qss = (
            "QComboBox { background: #1c2429; color: #e2ecef; border: 1px solid #354752; "
            "border-radius: 5px; padding: 2px 7px; font-size: 10px; }"
            "QComboBox::drop-down { border: none; width: 15px; }"
            "QComboBox QAbstractItemView { background: #1a2228; color: #e8e2d2; "
            "selection-background-color: #2b4a56; }"
        )
        self.outcome_combo = QComboBox()
        self.outcome_combo.setFixedHeight(26)
        self.outcome_combo.setMaximumWidth(94)
        self.outcome_combo.setStyleSheet(combo_qss)
        self._populate_outcome_combo()
        self.outcome_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_bar.addWidget(self.outcome_combo)

        self.tag_combo = QComboBox()
        self.tag_combo.setFixedHeight(26)
        self.tag_combo.setMaximumWidth(96)
        self.tag_combo.setStyleSheet(combo_qss)
        self.tag_combo.currentIndexChanged.connect(self._on_filter_changed)
        self.tag_combo.setVisible(False)
        filter_bar.addWidget(self.tag_combo)

        self.compare_btn = _bind_i18n(
            QPushButton(tr("hist_compare_btn")), "hist_compare_btn", tip_key="hist_compare_tip"
        )
        self.compare_btn.setFixedHeight(26)
        self.compare_btn.setCursor(Qt.PointingHandCursor)
        self.compare_btn.setEnabled(False)
        self.compare_btn.setStyleSheet(
            "QPushButton { background: rgba(34, 72, 86, 225); color: #e4f8ff; "
            "border: 1px solid #4ca3bd; border-radius: 5px; font-size: 9.5px; "
            "font-weight: bold; padding: 2px 9px; }"
            "QPushButton:hover { background: rgba(48, 96, 114, 240); border-color: #e8d189; }"
            "QPushButton:disabled { background: #171d22; color: #54646c; border-color: #243038; }"
        )
        self.compare_btn.clicked.connect(self.open_compare_dialog)
        filter_bar.addWidget(self.compare_btn)
        lp_outer.addLayout(filter_bar)

        list_scroll = QScrollArea()
        list_scroll.setWidgetResizable(True)
        list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        list_scroll.setStyleSheet(_SCROLLBAR_QSS)
        hist_inner = QWidget()
        self.list_layout = QVBoxLayout(hist_inner)
        self.list_layout.setContentsMargins(0, 2, 3, 2)
        self.list_layout.setSpacing(8)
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

    def _populate_outcome_combo(self) -> None:
        cur = self.outcome_combo.currentData() or "all"
        self.outcome_combo.blockSignals(True)
        self.outcome_combo.clear()
        self.outcome_combo.addItem(tr("hist_filter_all"), "all")
        self.outcome_combo.addItem(tr("victory"), "win")
        self.outcome_combo.addItem(tr("defeat"), "loss")
        ix = self.outcome_combo.findData(cur)
        self.outcome_combo.setCurrentIndex(ix if ix >= 0 else 0)
        self.outcome_combo.blockSignals(False)

    def _sync_tag_combo(self, history: list[FightStats]) -> None:
        tags = sorted({str(f.build_tag).strip() for f in history if str(f.build_tag or "").strip()})
        cur = self.tag_combo.currentData() or ""
        self.tag_combo.blockSignals(True)
        self.tag_combo.clear()
        self.tag_combo.addItem(tr("hist_tag_all"), "")
        for tag in tags:
            self.tag_combo.addItem(tag, tag)
        ix = self.tag_combo.findData(cur)
        self.tag_combo.setCurrentIndex(ix if ix >= 0 else 0)
        self.tag_combo.setVisible(bool(tags))
        self.tag_combo.blockSignals(False)

    def _on_filter_changed(self) -> None:
        self._rebuild_list(self._last_history)

    def _filtered_indices(self, history: list[FightStats]) -> list[int]:
        q = self.search_edit.text().strip().lower()
        outcome = str(self.outcome_combo.currentData() or "all")
        tag = str(self.tag_combo.currentData() or "")
        out: list[int] = []
        for idx, f in enumerate(history):
            if outcome == "win" and f.player_ko:
                continue
            if outcome == "loss" and not f.player_ko:
                continue
            if tag and str(f.build_tag or "").strip() != tag:
                continue
            if q:
                hay = " ".join(
                    (
                        f"#{f.number}",
                        f.enemy_summary(),
                        localized_enemy_summary(f),
                        str(f.build_tag or ""),
                    )
                ).lower()
                if q not in hay:
                    continue
            out.append(idx)
        return out

    def toggle_compare_pick(self, idx: int) -> None:
        if not (0 <= idx < len(self._last_history)):
            return
        if idx in self._compare_picks:
            self._compare_picks.remove(idx)
        else:
            self._compare_picks.append(idx)
            if len(self._compare_picks) > 2:
                self._compare_picks.pop(0)
        self.compare_btn.setEnabled(len(self._compare_picks) == 2)
        self._rebuild_list(self._last_history)

    def open_compare_dialog(self) -> FightCompareDialog | None:
        valid = [i for i in self._compare_picks if 0 <= i < len(self._last_history)]
        if len(valid) != 2:
            return None
        dlg = FightCompareDialog(self, self._last_history[valid[0]], self._last_history[valid[1]])
        if QApplication.platformName() != "offscreen":
            dlg.exec_()
        return dlg

    def update_history(
        self, state: WakfuState, rebuild: bool, now_wall: float, hide_name: bool = False
    ) -> None:
        """Refresh history list cards and active detail view if open."""
        self._hide_name = bool(hide_name)
        total_any = state.total_history_count("all")
        self.clear_btn.setEnabled(total_any > 0)
        cur_lang = get_language()
        lang_changed = self._rendered_lang != cur_lang
        if not rebuild and not lang_changed:
            return
        hist = state.fight_history
        last_f = hist[-1] if hist else None
        hist_sig = (
            cur_lang,
            len(hist),
            last_f.number if last_f is not None else 0,
            last_f.damage_dealt if last_f is not None else 0,
            last_f.build_tag if last_f is not None else "",
            last_f.player_ko if last_f is not None else False,
            state.character_switch_seq,
            total_any,
        )
        if not lang_changed and getattr(self, "_last_hist_sig", None) == hist_sig:
            return
        self._last_hist_sig = hist_sig
        self._rendered_lang = cur_lang
        if lang_changed:
            self.search_edit.setPlaceholderText(tr("hist_search_ph"))
            self._populate_outcome_combo()
        self._last_history = list(state.fight_history)
        self._compare_picks = [i for i in self._compare_picks if 0 <= i < len(self._last_history)]
        self.compare_btn.setEnabled(len(self._compare_picks) == 2)
        self._sync_tag_combo(self._last_history)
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
                hide_name=self._hide_name,
            )
        elif self._external_detail is not None:
            self._selected_idx = None
            self._external_detail.update_fight(
                None, state.session, True, now_wall, hide_name=self._hide_name
            )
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
        matched = self._filtered_indices(history)
        if len(matched) != len(history):
            self.count_lbl.setText(
                tr("hist_count_filtered", shown=len(matched), total=len(history))
            )
        else:
            self.count_lbl.setText(tr("hist_count", n=len(history)))

        if not matched:
            empty = QLabel(tr("hist_no_matches") if history else tr("empty_history"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet(
                "color: #8b929d; font-size: 10px; padding: 18px 8px; background: transparent;"
            )
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch()
            return

        max_hist_dmg = max((int(history[i].damage_dealt or 0) for i in matched), default=0)
        for idx in reversed(matched):
            f = history[idx]
            outcome = f"☠ {tr('defeat').upper()}" if f.player_ko else f"🏆 {tr('victory').upper()}"
            outcome_col = "#ffb0b5" if f.player_ko else "#fff4cc"
            outcome_bg = "rgba(138, 36, 44, 215)" if f.player_ko else "rgba(38, 108, 66, 215)"
            outcome_bd = "#e86a74" if f.player_ko else "#7ee888"
            is_sel = self._external_detail is not None and idx == self._selected_idx
            d_ratio = (float(f.damage_dealt) / float(max_hist_dmg)) if max_hist_dmg > 0 else 0.0
            card = _SmashHistoryCard(is_defeat=bool(f.player_ko), active=is_sel, dmg_ratio=d_ratio)
            card.setMinimumHeight(66)
            self._card_frames[idx] = card
            hbox = QHBoxLayout(card)
            hbox.setContentsMargins(16, 9, 11, 10)
            hbox.setSpacing(10)
            p_name, p_bid = f.primary_enemy()
            hbox.addWidget(
                _make_monster_portrait_label(p_bid, p_name, width=44, height=44, ko=f.player_ko)
            )
            vbox = QVBoxLayout()
            vbox.setContentsMargins(0, 0, 0, 0)
            vbox.setSpacing(5)

            top = QHBoxLayout()
            top.setSpacing(6)
            stamp = _format_fight_stamp(f)
            clock_part = f" · {stamp}" if stamp else ""
            title = QLabel(f"#{f.number}{clock_part} · {localized_enemy_summary(f)}")
            title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            title.setStyleSheet(
                "color: #fbf4e4; font-size: 11px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            badge = QLabel(outcome)
            badge.setStyleSheet(
                f"color: {outcome_col}; background: {outcome_bg}; border: 1px solid {outcome_bd}; "
                "border-radius: 4px; padding: 2px 6px; font-size: 8.5px; font-weight: bold;"
            )
            top.addWidget(title, 1)
            if f.is_rift:
                r_txt = (
                    tr("rift_waves_badge", w=f.rift_waves)
                    if f.rift_waves > 1
                    else tr("rift_tag")
                )
                r_badge = QLabel(r_txt)
                r_badge.setStyleSheet(
                    "color: #f4e2ff; background: rgba(114, 44, 184, 215); "
                    "border: 1px solid #c98cff; border-radius: 4px; "
                    "padding: 2px 6px; font-size: 8.5px; font-weight: bold;"
                )
                top.addWidget(r_badge, 0)
            top.addWidget(badge, 0)
            vbox.addLayout(top)

            bottom = QHBoxLayout()
            bottom.setSpacing(7)
            dmg_html = _format_damage_html(
                f"{fmt_int(f.damage_dealt)}",
                _single_element_or_empty(f.by_element),
                show_light_badge=False,
            )
            dmg_big = QLabel(f'<span style="font-size:13.5px;">{dmg_html}</span>')
            dmg_big.setTextFormat(Qt.RichText)
            dmg_big.setStyleSheet("font-size: 13.5px; font-weight: bold; background: transparent; border: none;")
            metrics = QLabel(
                f"{fmt_int(f.dps())}/s · {fmt_duration(f.duration())} · +{fmt_compact(f.xp)} XP"
            )
            metrics.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            metrics.setStyleSheet(
                "color: #b4c4ce; font-size: 9.5px; font-weight: bold; background: transparent; border: none;"
            )
            pick_slot = (
                "A"
                if self._compare_picks and self._compare_picks[0] == idx
                else ("B" if len(self._compare_picks) > 1 and self._compare_picks[1] == idx else "⇄")
            )
            cmp_btn = QPushButton(pick_slot)
            cmp_btn.setFixedSize(26, 24)
            cmp_btn.setCursor(Qt.PointingHandCursor)
            cmp_btn.setToolTip(tr("hist_compare_tip"))
            cmp_btn.setStyleSheet(
                "QPushButton { background: rgba(42, 96, 112, 235); color: #fff6dc; border: 1px solid #f2dc7e; "
                "border-radius: 4px; font-size: 10px; font-weight: bold; }"
                if pick_slot in ("A", "B")
                else "QPushButton { background: #1f262d; color: #a4b8c2; border: 1px solid #404c5a; "
                "border-radius: 4px; font-size: 10px; font-weight: bold; }"
                "QPushButton:hover { background: #2c3a44; border-color: #5fc9b2; color: #ffffff; }"
            )
            cmp_btn.clicked.connect(lambda _chk=False, i=idx: self.toggle_compare_pick(i))

            open_btn = QPushButton(tr("btn_view"))
            open_btn.setFixedHeight(24)
            open_btn.setCursor(Qt.PointingHandCursor)
            open_btn.setStyleSheet(
                "QPushButton { background: rgba(96, 84, 54, 225); color: #fff5d8; border: 1px solid #d5bc78; "
                "border-radius: 4px; padding: 0px 10px; font-size: 10px; font-weight: bold; }"
                "QPushButton:hover { background: rgba(132, 114, 70, 245); border-color: #fae492; color: #ffffff; }"
            )
            open_btn.clicked.connect(lambda _chk=False, i=idx: self.open_detail(i, history))
            bottom.addWidget(dmg_big, 0)
            bottom.addWidget(metrics, 1)
            bottom.addWidget(cmp_btn)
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
                if hasattr(frm, "set_active"):
                    frm.set_active(c_idx == index)
                else:
                    frm.setStyleSheet(self._card_qss(c_idx == index))
            self._external_detail.update_fight(
                history[index], None, True, time.monotonic(), hide_name=self._hide_name
            )
            return
        self.detail_view.update_fight(
            history[index], None, True, time.monotonic(), hide_name=self._hide_name
        )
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

        layout.addWidget(QLabel(tr("alert_dlg_channels")))
        self.channels_edit = QLineEdit(
            ", ".join(str(c) for c in cfg.get("alert_channels", []))
        )
        self.channels_edit.setPlaceholderText(tr("alert_dlg_channels_ph"))
        layout.addWidget(self.channels_edit)

        layout.addWidget(QLabel(tr("alert_dlg_excludes")))
        self.excludes_edit = QLineEdit(
            ", ".join(str(x) for x in cfg.get("alert_excludes", []))
        )
        self.excludes_edit.setPlaceholderText(tr("alert_dlg_excludes_ph"))
        layout.addWidget(self.excludes_edit)

        cd_row = QHBoxLayout()
        cd_row.addWidget(QLabel(tr("alert_dlg_cooldown")))
        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(0, 300)
        self.cooldown_spin.setSuffix(" s")
        self.cooldown_spin.setValue(int(cfg.get("alert_cooldown_s", 30) or 0))
        cd_row.addWidget(self.cooldown_spin)
        cd_row.addStretch()
        layout.addLayout(cd_row)

        self.priv_cb = QCheckBox(tr("alert_dlg_priv"))
        self.priv_cb.setChecked(bool(cfg.get("alert_on_private", True)))
        layout.addWidget(self.priv_cb)

        self.rare_drop_cb = QCheckBox(tr("alert_dlg_rare_drop"))
        self.rare_drop_cb.setChecked(bool(cfg.get("alert_on_rare_drop", True)))
        layout.addWidget(self.rare_drop_cb)

        self.farm_goal_cb = QCheckBox(tr("alert_dlg_farm_goal"))
        self.farm_goal_cb.setChecked(bool(cfg.get("alert_on_farm_goal", True)))
        layout.addWidget(self.farm_goal_cb)

        snd_row = QHBoxLayout()
        self.sound_cb = QCheckBox(tr("alert_dlg_sound"))
        self.sound_cb.setChecked(bool(cfg.get("alert_sound", True)))
        snd_row.addWidget(self.sound_cb, 1)
        test_snd_btn = QPushButton(tr("alert_dlg_test_sound"))
        test_snd_btn.setCursor(Qt.PointingHandCursor)
        test_snd_btn.clicked.connect(
            lambda: play_alert_sound(
                "keyword", volume=max(0.15, float(self.cfg.get("volume", 0.45)) * 0.6)
            )
        )
        snd_row.addWidget(test_snd_btn)
        layout.addLayout(snd_row)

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
        self.cfg["alert_channels"] = [t.strip() for t in self.channels_edit.text().split(",") if t.strip()]
        self.cfg["alert_excludes"] = [t.strip() for t in self.excludes_edit.text().split(",") if t.strip()]
        self.cfg["alert_cooldown_s"] = int(self.cooldown_spin.value())
        self.cfg["alert_on_private"] = self.priv_cb.isChecked()
        self.cfg["alert_on_rare_drop"] = self.rare_drop_cb.isChecked()
        self.cfg["alert_on_farm_goal"] = self.farm_goal_cb.isChecked()
        self.cfg["alert_sound"] = self.sound_cb.isChecked()
        self.accept()


class ZoneProfitabilityView(QWidget):
    """Per-zone/encounter profitability calculator showing XP/h, Kamas/h (with est. drops), and Drops/h."""

    def __init__(self) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._render_sig: Any = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)
        self.hdr_lbl = QLabel(tr("profit_hdr", n=0))
        self.hdr_lbl.setStyleSheet(
            "color: #f6dc7e; font-size: 10.5px; font-weight: bold; background: transparent; border: none;"
        )
        outer.addWidget(self.hdr_lbl)
        scroll = _FitWidthScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(_SCROLLBAR_QSS)
        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(inner)
        self.list_layout.setContentsMargins(0, 0, 2, 0)
        self.list_layout.setSpacing(5)
        self.list_layout.addStretch(1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

    def update_profitability(
        self,
        state: WakfuState,
        item_prices: dict[str, int] | None = None,
        force: bool = False,
    ) -> None:
        rows = state.zone_profitability_summary(scope="character", item_prices=item_prices)
        sig = (
            get_language(),
            tuple(
                (r["label"], r["fights"], r["wins"], int(r["xp_per_hour"]), int(r["kamas_per_hour"]), int(r["drops_per_hour"]))
                for r in rows[:30]
            ),
        )
        if not force and sig == self._render_sig:
            return
        self._render_sig = sig
        self.hdr_lbl.setText(tr("profit_hdr", n=len(rows)))
        _clear_layout(self.list_layout)
        if not rows:
            empty = QLabel(tr("profit_empty"))
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("color: #7c8d96; font-size: 10px; background: transparent; border: none; padding: 16px;")
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return
        for r in rows[:30]:
            card = QFrame()
            card.setStyleSheet(
                "QFrame { background: rgba(20, 25, 34, 224); border: 1px solid #35414f; "
                "border-left: 3px solid #7ab839; border-radius: 6px; }"
            )
            hl = QHBoxLayout(card)
            hl.setContentsMargins(8, 6, 9, 6)
            hl.setSpacing(8)
            hl.addWidget(_make_monster_portrait_label(r.get("breed_id"), r["label"], width=36, height=24))
            col = QVBoxLayout()
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(2)
            disp = monster_display_name(r["label"], breed_id=r.get("breed_id"))
            wr = int(round((r["wins"] * 100.0) / max(1, r["fights"])))
            t_lbl = QLabel(
                f'<b style="color:#f4ede0;">{html.escape(disp)}</b> '
                f'<span style="color:#9eb2be;">({r["fights"]}c · {wr}% WR)</span>'
            )
            t_lbl.setTextFormat(Qt.RichText)
            t_lbl.setStyleSheet("font-size: 10.5px; background: transparent; border: none;")
            col.addWidget(t_lbl)
            m_lbl = QLabel(
                f'<span style="color:#84c644;"><b>{fmt_compact(r["xp_per_hour"])}</b> XP/h</span> · '
                f'<span style="color:#f6dc7e;"><b>{fmt_compact(r["kamas_per_hour"])}</b> k/h</span> · '
                f'<span style="color:#8fd0da;"><b>{r["drops_per_hour"]:.1f}</b> drops/h</span>'
            )
            m_lbl.setTextFormat(Qt.RichText)
            m_lbl.setStyleSheet("font-size: 9.5px; background: transparent; border: none;")
            col.addWidget(m_lbl)
            hl.addLayout(col, 1)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch(1)


class AlertsView(QWidget):
    """Scrollable feed of chat keyword alerts, grouped [Private] whisper threads, and friend presence radar."""

    def __init__(
        self,
        on_configure: Callable[[], None],
        on_clear: Callable[[], None],
        on_add_friend: Callable[[str], None] | None = None,
        on_mute_sender: Callable[[str], None] | None = None,
        on_remove_friend: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._on_add_friend = on_add_friend
        self._on_mute_sender = on_mute_sender
        self._on_remove_friend = on_remove_friend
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
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3340, stop:1 #1b2029); "
            "color: #f0eadc; border: 1px solid #485364; border-left: 3px solid #48b9c7; border-radius: 5px; "
            "font-size: 10px; font-weight: bold; padding: 2px 11px; }"
            "QPushButton:hover { background: #383328; border-color: #e8d189; border-left-color: #fae492; color: #ffffff; }"
        )
        cfg_btn = _bind_i18n(QPushButton(tr("btn_cfg")), "btn_cfg")
        cfg_btn.setFixedHeight(28)
        cfg_btn.setCursor(Qt.PointingHandCursor)
        cfg_btn.setStyleSheet(btn_css)
        cfg_btn.clicked.connect(on_configure)
        clr_btn = _bind_i18n(QPushButton(tr("btn_clear")), "btn_clear")
        clr_btn.setFixedHeight(28)
        clr_btn.setCursor(Qt.PointingHandCursor)
        clr_btn.setStyleSheet(btn_css)
        clr_btn.clicked.connect(on_clear)
        hdr.addWidget(cfg_btn)
        hdr.addWidget(clr_btn)
        outer.addLayout(hdr)

        # 3-mode social sub-tabs: All Alerts | Grouped Whispers | Friends Radar
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self.btn_mode_all = QPushButton(tr("alerts_tab_all"))
        self.btn_mode_whispers = QPushButton(tr("alerts_tab_whispers", n=0))
        self.btn_mode_friends = QPushButton(tr("alerts_tab_friends", n=0))
        for b, m in (
            (self.btn_mode_all, "all"),
            (self.btn_mode_whispers, "whispers"),
            (self.btn_mode_friends, "friends"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(26)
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
                hdr_row = QHBoxLayout()
                hdr_row.setContentsMargins(0, 0, 0, 0)
                hdr_row.setSpacing(5)
                hdr_lbl = QLabel(
                    f'<b style="color:#e2c4ff;">{html.escape(peer)}</b> '
                    f'<span style="color:#8fa0a8;">({len(msgs)})</span> '
                    f'<span style="color:#7c8e96;">{html.escape(last_clk)}</span>'
                )
                hdr_lbl.setTextFormat(Qt.RichText)
                hdr_lbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                hdr_row.addWidget(hdr_lbl, 1)
                w_btn = QPushButton("/w")
                w_btn.setFixedHeight(17)
                w_btn.setCursor(Qt.PointingHandCursor)
                w_btn.setToolTip(tr("alert_btn_whisper_tip"))
                w_btn.setStyleSheet(
                    "QPushButton { background: #262138; color: #e2c4ff; border: 1px solid #594378; "
                    "border-radius: 3px; font-size: 9px; font-weight: bold; padding: 0px 5px; }"
                    "QPushButton:hover { border-color: #f6dc7e; color: #ffffff; }"
                )
                w_btn.clicked.connect(lambda _c=False, p=peer: self._copy_whisper(p))
                hdr_row.addWidget(w_btn)
                lay.addLayout(hdr_row)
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
                if self._on_remove_friend is not None:
                    rm_btn = QPushButton("×")
                    rm_btn.setFixedSize(16, 16)
                    rm_btn.setCursor(Qt.PointingHandCursor)
                    rm_btn.setToolTip(tr("alert_btn_rm_friend_tip"))
                    rm_btn.setStyleSheet(
                        "QPushButton { background: transparent; color: #8c95a0; border: none; font-size: 11px; font-weight: bold; }"
                        "QPushButton:hover { color: #ff8e99; }"
                    )
                    rm_btn.clicked.connect(lambda _c=False, n=nm: self._on_remove_friend(n))
                    rl.addWidget(rm_btn)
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

            top_row = QHBoxLayout()
            top_row.setContentsMargins(0, 0, 0, 0)
            top_row.setSpacing(4)
            top = QLabel(
                f'<span style="color:#7c8e96;">{html.escape(alert.clock)}</span> '
                f'<b style="color:{ch_col};">[{html.escape(alert.channel)}]</b> '
                f'<b style="color:#f2ead9;">{html.escape(alert.sender or "—")}</b> '
                f'<span style="color:#7ab839;">({html.escape(alert.reason)})</span>'
            )
            top.setWordWrap(True)
            top.setTextFormat(Qt.RichText)
            top.setStyleSheet("font-size: 10px; background: transparent; border: none;")
            top_row.addWidget(top, 1)

            if alert.sender and alert.sender not in ("—", "KrosmoLens"):
                w_btn = QPushButton("/w")
                w_btn.setFixedHeight(16)
                w_btn.setCursor(Qt.PointingHandCursor)
                w_btn.setToolTip(tr("alert_btn_whisper_tip"))
                w_btn.setStyleSheet(
                    "QPushButton { background: #1e2633; color: #8fd0da; border: 1px solid #354656; "
                    "border-radius: 3px; font-size: 8.5px; font-weight: bold; padding: 0px 4px; }"
                    "QPushButton:hover { border-color: #f6dc7e; color: #fff6dc; }"
                )
                w_btn.clicked.connect(lambda _c=False, s=alert.sender: self._copy_whisper(s))
                top_row.addWidget(w_btn)
                if self._on_mute_sender is not None and not alert.reason.startswith(("friend:", tr("alert_rare_drop_reason"), tr("alert_farm_goal_reason"))):
                    m_btn = QPushButton("🔇")
                    m_btn.setFixedSize(18, 16)
                    m_btn.setCursor(Qt.PointingHandCursor)
                    m_btn.setToolTip(tr("alert_btn_mute_tip"))
                    m_btn.setStyleSheet(
                        "QPushButton { background: transparent; color: #8c95a0; border: none; font-size: 9px; }"
                        "QPushButton:hover { color: #ff8e99; }"
                    )
                    m_btn.clicked.connect(lambda _c=False, s=alert.sender: self._on_mute_sender(s))
                    top_row.addWidget(m_btn)

            msg = QLabel(alert.message)
            msg.setWordWrap(True)
            msg.setStyleSheet(
                "color: #d6dfe3; font-size: 10px; background: transparent; border: none;"
            )
            lay.addLayout(top_row)
            lay.addWidget(msg)
            self.list_layout.addWidget(card)
        self.list_layout.addStretch()

    def _copy_whisper(self, sender: str) -> None:
        clean = str(sender or "").strip()
        if not clean:
            return
        cmd = f'/w "{clean}" ' if " " in clean else f"/w {clean} "
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(cmd)
        self.summary_lbl.setText(tr("alert_copied_whisper", cmd=cmd.strip()))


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

        # Critical state alert thresholds (level / remaining turns + optional screen flash)
        al_lvl_row = QHBoxLayout()
        al_lvl_lbl = QLabel(tr("state_dlg_alert_lvl"))
        self.alert_lvl_spin = QSpinBox()
        self.alert_lvl_spin.setRange(0, 9999)
        self.alert_lvl_spin.setValue(int(rule.get("alert_level", 0) or 0) if isinstance(rule, dict) else 0)
        al_lvl_row.addWidget(al_lvl_lbl, 1)
        al_lvl_row.addWidget(self.alert_lvl_spin)
        layout.addLayout(al_lvl_row)

        al_rem_row = QHBoxLayout()
        al_rem_lbl = QLabel(tr("state_dlg_alert_rem"))
        self.alert_rem_spin = QSpinBox()
        self.alert_rem_spin.setRange(0, 30)
        self.alert_rem_spin.setValue(int(rule.get("alert_remaining", 0) or 0) if isinstance(rule, dict) else 0)
        al_rem_row.addWidget(al_rem_lbl, 1)
        al_rem_row.addWidget(self.alert_rem_spin)
        layout.addLayout(al_rem_row)

        self.alert_flash_chk = QCheckBox(tr("state_dlg_alert_flash"))
        self.alert_flash_chk.setChecked(bool(rule.get("alert_flash", True)) if isinstance(rule, dict) else True)
        self.alert_flash_chk.setStyleSheet("color: #dfe8ec; font-size: 10px;")
        layout.addWidget(self.alert_flash_chk)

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
        out: dict[str, Any] = {"mode": mode}
        if mode == "turns":
            out["turns"] = int(self.turns_spin.value())
        al_lvl = int(self.alert_lvl_spin.value())
        al_rem = int(self.alert_rem_spin.value())
        if al_lvl > 0:
            out["alert_level"] = al_lvl
        if al_rem > 0:
            out["alert_remaining"] = al_rem
        if al_lvl > 0 or al_rem > 0:
            out["alert_flash"] = bool(self.alert_flash_chk.isChecked())
        return out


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
        only_self = bool(cfg.get("states_only_self", False))
        p_states = active_fight.player_states() if (active_fight and self.scope in ("all", "player")) else []
        e_states = (
            active_fight.enemy_states()
            if (active_fight and not only_self and self.scope in ("all", "enemies"))
            else []
        )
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
            "QPushButton { "
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(56, 158, 178, 238), stop:0.65 rgba(32, 92, 110, 242), stop:1 rgba(24, 58, 76, 244)); "
            "color: #fffbe6; border: 1px solid #7cf2ff; border-left: 4px solid #ffe574; border-right: 2px solid #ffe574; "
            "border-radius: 5px; font-size: 9.5px; font-weight: bold; letter-spacing: 0.3px; padding: 3px 11px; }"
            "QPushButton:hover { border-color: #fff2b2; color: #ffffff; }"
        )
    return (
        "QPushButton { "
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #262d3a, stop:1 #161a24); "
        "color: #a2b4c2; border: 1px solid #3c485a; border-left: 3px solid #526278; "
        "border-radius: 5px; font-size: 9.5px; font-weight: bold; padding: 3px 10px; }"
        "QPushButton:hover { background: #303a4b; color: #fff6dc; border-color: #f6dc7e; border-left-color: #48c9e0; }"
    )


class LootView(QWidget):
    """Reusable combat / character / global-session drop tracker with Wakfu item icons, official rarities, and farm goal ETA."""

    def __init__(
        self,
        on_set_goal: Callable[[str, int], None] | None = None,
        on_set_price: Callable[[str, int], None] | None = None,
    ) -> None:
        super().__init__()
        self.setStyleSheet("background: transparent;")
        self._on_set_goal = on_set_goal
        self._on_set_price = on_set_price
        self._item_prices: dict[str, int] = {}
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
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("loot_search_ph"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMaximumWidth(150)
        self.search_edit.setStyleSheet(
            "QLineEdit { background: #14181f; color: #f2ead9; border: 1px solid #3e4752; "
            "border-radius: 3px; padding: 1px 6px; font-size: 9.5px; }"
            "QLineEdit:focus { border-color: #e8d189; }"
        )
        self.search_edit.textChanged.connect(
            lambda _t: self.update_loot(*self._last_args[:3], rebuild=True, farm_goal=self._last_args[3])
        )
        filt_row.addWidget(self.search_edit, 1)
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

    def _edit_item_price(self, raw_item_name: str, disp_item: str) -> None:
        from PyQt5.QtWidgets import QInputDialog

        cur_p = int(self._item_prices.get(raw_item_name.strip().lower(), 0) or 0)
        val, ok = QInputDialog.getInt(
            self,
            tr("loot_price_dlg_title", item=disp_item),
            tr("loot_price_dlg_lbl"),
            cur_p,
            0,
            2_000_000_000,
            100,
        )
        if not ok:
            return
        key = raw_item_name.strip().lower()
        if val > 0:
            self._item_prices[key] = int(val)
        else:
            self._item_prices.pop(key, None)
        if self._on_set_price is not None:
            self._on_set_price(raw_item_name, int(val))
        else:
            self._render_sig = None
            self.update_loot(*self._last_args[:3], rebuild=True, farm_goal=self._last_args[3], item_prices=self._item_prices)

    def update_loot(
        self,
        fight: FightStats | None,
        session: SessionStats | None,
        global_summary: GlobalSessionSummary | None = None,
        rebuild: bool = False,
        farm_goal: dict[str, Any] | None = None,
        item_prices: dict[str, int] | None = None,
    ) -> None:
        """Render aggregated item drops with official icons, Wakfu rarity badges, filter, manual prices, and farm goal ETA."""
        eff_goal = farm_goal if farm_goal is not None else self._local_goal
        if item_prices is not None:
            self._item_prices = {str(k).strip().lower(): int(v) for k, v in item_prices.items() if int(v or 0) > 0}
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
                txt_rate = tr(
                    "loot_goal_rate",
                    cur=cur_goal_qty,
                    target=goal_target,
                    pct=pct,
                    rate=f"{rate:.2f}",
                    eta=eta,
                )
                elapsed_s = max(0.0, time.time() - getattr(session, "start_wall", time.time())) if session is not None else 0.0
                if elapsed_s >= 30.0:
                    per_hr = (cur_goal_qty * 3600.0) / elapsed_s
                    mins_left = max(1, int(round((rem / max(0.01, per_hr)) * 60.0)))
                    eta_str = f"{mins_left}m" if mins_left < 60 else f"{mins_left // 60}h {mins_left % 60:02d}m"
                    txt_rate += f" · {per_hr:.1f}/h (~{eta_str})"
                self.goal_status_lbl.setText(txt_rate)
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

        q_txt = self.search_edit.text().strip().casefold() if hasattr(self, "search_edit") else ""
        enriched: list[tuple[str, int, tuple[int, ...], str, str]] = []
        for item_name, qty in raw_map.items():
            disp_nm = item_display_name(item_name)
            if q_txt and q_txt not in disp_nm.casefold() and q_txt not in item_name.casefold():
                continue
            rars = load_item_rarity(item_name)
            if not _passes_min_rarity(rars, self._rarity_filter):
                continue
            rlbl, rcol = format_item_rarity(rars, tr)
            enriched.append((item_name, int(qty), rars, rlbl, rcol))

        enriched.sort(
            key=lambda it: (-(it[2][0] if len(it[2]) == 1 else 0), -it[1], it[0].lower())
        )
        est_val = estimate_drops_value(raw_map, self._item_prices)
        tot_txt = tr("loot_total", qty=total_qty, kinds=len(raw_map))
        if est_val > 0:
            tot_txt += f" · {tr('loot_est_val', val=fmt_compact(est_val))}"
        self.total_lbl.setText(tot_txt)
        sig = (
            get_language(),
            self._scope,
            self._rarity_filter,
            q_txt,
            tuple((it[0], it[1], it[3], self._item_prices.get(it[0].strip().lower(), 0)) for it in enriched[:40]),
            total_qty,
            est_val,
        )
        if sig == self._render_sig:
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
            unit_p = self._item_prices.get(item_name.strip().lower(), 0)
            if unit_p > 0:
                val_lbl = QLabel(f"{fmt_compact(unit_p * qty)} k")
                val_lbl.setStyleSheet(
                    "color: #f6dc7e; font-size: 9.5px; font-weight: bold; background: transparent; border: none;"
                )
                row.addWidget(val_lbl)
            p_btn = QPushButton("💰")
            p_btn.setFixedSize(22, 20)
            p_btn.setCursor(Qt.PointingHandCursor)
            p_btn.setToolTip(tr("loot_price_tip"))
            p_btn.setStyleSheet(
                "QPushButton { background: rgba(34, 40, 50, 190); color: #f2dc7e; "
                "border: 1px solid #4e5664; border-radius: 3px; font-size: 10px; padding: 0px; }"
                "QPushButton:hover { border-color: #f6dc7e; background: rgba(70, 62, 34, 220); }"
            )
            p_btn.clicked.connect(
                lambda _c=False, rn=item_name, dn=disp_item: self._edit_item_price(rn, dn)
            )
            row.addWidget(p_btn)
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
        self._hide_name: bool = False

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
        only_self: bool = False,
        hide_name: bool = False,
    ) -> None:
        """Render tactical party board: vitals, active states and support hints (no ally damage rankings)."""
        self._last_args = (fight, session, now_wall)
        self._hide_name = bool(hide_name)
        self._last_extras = {
            "history": history,
            "local_name": local_name or "",
            "only_self": bool(only_self),
            "hide_name": self._hide_name,
        }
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

        if only_self and rows_data:
            loc_l = (local_name or "").strip().lower()
            rows_data = [
                r
                for r in rows_data
                if r["is_local"] or (loc_l and str(r["name"]).strip().lower() == loc_l)
            ]

        total_dmg = sum(r["dmg"] for r in rows_data)
        self.summary_lbl.setText(
            tr("allies_summary", n=len(rows_data), dmg=fmt_compact(total_dmg))
            if rows_data
            else tr("party_none")
        )
        sig = (
            get_language(),
            self._scope,
            self._hide_name,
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
        if sig == self._render_sig:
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
            is_local = r["is_local"]
            nm = tr("adventurer") if (self._hide_name and is_local) else r["name"]
            bid = r["breed_id"]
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
        cut = 9.0
        path = QPainterPath()
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - cut, rect.top())
        path.lineTo(rect.right(), rect.top() + cut)
        path.lineTo(rect.right(), rect.bottom())
        path.lineTo(rect.left() + cut, rect.bottom())
        path.lineTo(rect.left(), rect.bottom() - cut)
        path.closeSubpath()
        p.setClipPath(path)

        # Directional depth gradient: outer edge recedes into kxm obsidian shadow
        ht = self._hover_t
        bg = QLinearGradient(0.0 if self._dir < 0 else w, 0.0, w if self._dir < 0 else 0.0, 0.0)
        bg.setColorAt(0.0, QColor(15, 19, 28, int(212 + 30 * ht)))
        bg.setColorAt(1.0, QColor(28 + int(12 * ht), 33 + int(12 * ht), 46 + int(12 * ht), int(232 + 20 * ht)))
        p.fillPath(path, bg)

        # kxm inner slanted edge accent blade
        edge_x = rect.right() - 4.0 if self._dir < 0 else rect.left()
        p.fillRect(QRectF(edge_x, rect.top(), 4.0, h), QColor(246, 220, 126, int(72 + 120 * ht)))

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
        self._pic_frame.setFixedSize(134, 134)
        self._pic_frame.setStyleSheet(
            "QFrame { background: qradialgradient(cx:0.5, cy:0.45, radius:0.65, "
            "stop:0 #263548, stop:0.65 #131a24, stop:1 #0b0f16); "
            "border: 1.5px solid #c6aa66; border-radius: 9px; }"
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
            f"QFrame {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 rgba(22, 27, 38, 224), stop:1 rgba(12, 16, 24, 236)); "
            f"border: 1px solid rgba(86, 102, 122, 125); border-left: 3px solid {tint}; border-radius: 5px; }}"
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
        sz = 102 if narrow else 134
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

        img_sz = 92 if self._narrow else 124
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
        cut = 13.0
        plaque = QPainterPath()
        plaque.moveTo(outer.left(), outer.top())
        plaque.lineTo(outer.right() - cut, outer.top())
        plaque.lineTo(outer.right(), outer.top() + cut)
        plaque.lineTo(outer.right(), outer.bottom())
        plaque.lineTo(outer.left() + cut, outer.bottom())
        plaque.lineTo(outer.left(), outer.bottom() - cut)
        plaque.closeSubpath()
        p.setClipPath(plaque)

        # Rich kxm obsidian diagonal base gradient
        bg = QLinearGradient(0.0, outer.top(), w, outer.bottom())
        bg.setColorAt(0.0, QColor(34, 40, 56, 248))
        bg.setColorAt(0.50, QColor(18, 22, 32, 250))
        bg.setColorAt(1.0, QColor(24, 24, 36, 252))
        p.fillPath(plaque, bg)

        # Signature kxm diagonal speed-slash bands
        p.setPen(Qt.NoPen)
        for xf, wf, alp in ((0.44, 0.14, 15), (0.64, 0.06, 14)):
            sl = QPainterPath()
            sl.moveTo(w * xf, 0.0)
            sl.lineTo(w * (xf + wf), 0.0)
            sl.lineTo(w * (xf + wf) - h * 0.42, h)
            sl.lineTo(w * xf - h * 0.42, h)
            sl.closeSubpath()
            p.fillPath(sl, QColor(255, 242, 196, alp))

        # Arcane radial aura behind left portrait medallion
        acc = QColor(self._accent)
        cx = 64.0 if self._narrow else 80.0
        aura = QRadialGradient(cx, h * 0.48, 165.0)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 88))
        aura.setColorAt(0.55, QColor(acc.red(), acc.green(), acc.blue(), 26))
        aura.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillPath(plaque, aura)

        # Bold slanted left kxm metallic accent blade
        blade = QPainterPath()
        blade.moveTo(outer.left(), outer.top())
        blade.lineTo(outer.left() + 10.5, outer.top())
        blade.lineTo(outer.left() + 4.0, outer.bottom())
        blade.lineTo(outer.left(), outer.bottom())
        blade.closeSubpath()
        bg_b = QLinearGradient(0.0, outer.top(), 0.0, outer.bottom())
        bg_b.setColorAt(0.0, QColor("#fff7d6"))
        bg_b.setColorAt(0.38, acc)
        bg_b.setColorAt(1.0, acc.darker(150))
        p.fillPath(blade, bg_b)

        # Right champagne-gold kxm tooth
        tooth = QPainterPath()
        tooth.moveTo(outer.right() - 6.0, outer.top() + cut)
        tooth.lineTo(outer.right(), outer.top() + cut)
        tooth.lineTo(outer.right(), outer.bottom())
        tooth.lineTo(outer.right() - 2.5, outer.bottom())
        tooth.closeSubpath()
        p.fillPath(tooth, QColor(255, 229, 116, 200))

        # Top metallic sheen + gold-to-cyan energy hairline
        top_bar = QLinearGradient(outer.left(), 0.0, outer.right(), 0.0)
        top_bar.setColorAt(0.0, QColor("#ffe574"))
        top_bar.setColorAt(0.45, QColor("#fff6cc"))
        top_bar.setColorAt(1.0, QColor("#48c9e0"))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), 2.2), top_bar)

        p.setClipping(False)
        # Dual-tone metallic chamfered outline
        trim = QLinearGradient(outer.left(), outer.top(), outer.right(), outer.bottom())
        trim.setColorAt(0.0, QColor("#ffe574"))
        trim.setColorAt(0.5, acc)
        trim.setColorAt(1.0, QColor("#48c9e0"))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(trim, 1.5))
        p.drawPath(plaque)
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
    """Reusable Smash boss/fight & multi-room dungeon splits recorder + searchable personal Bestiary."""

    def __init__(
        self,
        on_save_dungeon_split: Callable[[], None],
        on_delete_record: Callable[[str], None],
        on_toggle_dungeon: Callable[[], None] | None = None,
        on_reset_dungeon: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self._on_save_dungeon = on_save_dungeon_split
        self._on_delete = on_delete_record
        self._on_toggle_dungeon = on_toggle_dungeon
        self._on_reset_dungeon = on_reset_dungeon
        self._mode = "records"  # "records" | "bestiary"
        self._render_sig: Any = None
        self._last_args: tuple[Any, ...] | None = None
        self._best_idx = 0
        self._best_entries: list[dict[str, Any]] = []
        self._ghost_key: str = ""
        self._ghost_sig: tuple[Any, ...] = ()
        self.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        self.btn_mode_records = QPushButton(tr("splits_tab_records"))
        self.btn_mode_bestiary = QPushButton(tr("splits_tab_bestiary", n=0))
        for b, md in (
            (self.btn_mode_records, "records"),
            (self.btn_mode_bestiary, "bestiary"),
        ):
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedHeight(27)
            b.clicked.connect(lambda _c=False, m=md: self._set_mode(m))
            mode_row.addWidget(b)
        mode_row.addStretch(1)
        outer.addLayout(mode_row)

        # --- SMASH DUNGEON / RUN SPEEDRUN CONSOLE ---
        self.top_card = _SmashStageBanner("idle")
        tl = QVBoxLayout(self.top_card)
        tl.setContentsMargins(18, 10, 14, 10)
        tl.setSpacing(8)

        run_hdr = QHBoxLayout()
        run_hdr.setContentsMargins(0, 0, 0, 0)
        run_hdr.setSpacing(10)

        self.run_clock_lbl = QLabel("🏰 00:00:00")
        self.run_clock_lbl.setStyleSheet(
            "color: #f6e29c; font-size: 20px; font-weight: bold; letter-spacing: 0.6px; "
            "background: rgba(12, 16, 23, 215); border: 1px solid rgba(232, 209, 137, 140); "
            "border-radius: 6px; padding: 3px 12px;"
        )
        run_hdr.addWidget(self.run_clock_lbl, 0)

        self.run_rooms_pill = QLabel(tr("splits_run_rooms", n=0))
        self.run_rooms_pill.setStyleSheet(
            "color: #8ee0f0; background: rgba(18, 42, 52, 225); border: 1px solid #45c9d8; "
            "border-radius: 5px; padding: 3px 9px; font-size: 10.5px; font-weight: bold;"
        )
        run_hdr.addWidget(self.run_rooms_pill, 0)

        self.live_split_lbl = QLabel(tr("split_waiting"))
        self.live_split_lbl.setTextFormat(Qt.RichText)
        self.live_split_lbl.setWordWrap(True)
        self.live_split_lbl.setStyleSheet(
            "color: #e4edf2; font-size: 10.5px; background: transparent; border: none;"
        )
        run_hdr.addWidget(self.live_split_lbl, 1)
        tl.addLayout(run_hdr)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(7)
        self.run_toggle_btn = QPushButton(tr("splits_run_start"))
        self.run_toggle_btn.setFixedHeight(29)
        self.run_toggle_btn.setCursor(Qt.PointingHandCursor)
        self.run_toggle_btn.setStyleSheet(_WAKFU_BTN_HERO_TEAL)
        if self._on_toggle_dungeon is not None:
            self.run_toggle_btn.clicked.connect(self._on_toggle_dungeon)
        else:
            self.run_toggle_btn.setVisible(False)
        btn_row.addWidget(self.run_toggle_btn, 0)

        self.run_reset_btn = _bind_i18n(QPushButton(tr("splits_run_reset")), "splits_run_reset")
        self.run_reset_btn.setFixedHeight(29)
        self.run_reset_btn.setCursor(Qt.PointingHandCursor)
        self.run_reset_btn.setStyleSheet(
            "QPushButton { background: #222732; color: #dbe4ec; border: 1px solid #4c5666; "
            "border-radius: 5px; font-size: 10px; font-weight: bold; padding: 0px 10px; }"
            "QPushButton:hover { background: #303846; border-color: #e8d189; color: #ffffff; }"
            "QPushButton:disabled { color: #56606c; border-color: #2c333e; background: #181c22; }"
        )
        if self._on_reset_dungeon is not None:
            self.run_reset_btn.clicked.connect(self._on_reset_dungeon)
        else:
            self.run_reset_btn.setVisible(False)
        btn_row.addWidget(self.run_reset_btn, 0)

        self.save_dg_btn = _bind_i18n(
            QPushButton(tr("btn_save_split")), "btn_save_split"
        )
        self.save_dg_btn.setFixedHeight(29)
        self.save_dg_btn.setCursor(Qt.PointingHandCursor)
        self.save_dg_btn.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        self.save_dg_btn.clicked.connect(self._on_save_dungeon)
        btn_row.addWidget(self.save_dg_btn, 1)
        tl.addLayout(btn_row)

        self._ghost_row_w = QWidget()
        self._ghost_row_w.setStyleSheet("background: transparent;")
        gr_l = QHBoxLayout(self._ghost_row_w)
        gr_l.setContentsMargins(0, 0, 0, 0)
        gr_l.setSpacing(6)
        self._ghost_lbl = _bind_i18n(QLabel(tr("splits_run_compare")), "splits_run_compare")
        self._ghost_lbl.setStyleSheet(
            "color: #a8b8c4; font-size: 9.5px; font-weight: bold; background: transparent; border: none;"
        )
        gr_l.addWidget(self._ghost_lbl, 0)
        self.ghost_combo = QComboBox()
        self.ghost_combo.setFixedHeight(24)
        self.ghost_combo.setStyleSheet(
            "QComboBox { background: #171c24; color: #f6e29c; border: 1px solid #595243; "
            "border-radius: 4px; padding: 1px 8px; font-size: 9.5px; font-weight: bold; }"
            "QComboBox:hover { border-color: #e8d189; }"
            "QComboBox QAbstractItemView { background: #1c2028; color: #f5efe1; selection-background-color: #4c4435; }"
        )
        self.ghost_combo.currentIndexChanged.connect(self._on_ghost_changed)
        gr_l.addWidget(self.ghost_combo, 1)
        self._ghost_row_w.setVisible(False)
        tl.addWidget(self._ghost_row_w)

        self._honest_hint_lbl = _bind_i18n(QLabel(tr("splits_run_honest_hint")), "splits_run_honest_hint")
        self._honest_hint_lbl.setWordWrap(True)
        self._honest_hint_lbl.setStyleSheet(
            "color: #9cb2be; font-size: 9.5px; background: transparent; border: none;"
        )
        tl.addWidget(self._honest_hint_lbl)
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

    def _on_ghost_changed(self) -> None:
        self._ghost_key = str(self.ghost_combo.currentData() or "")
        self._render_sig = None
        if self._last_args is not None and self._mode == "records":
            self.update_splits(*self._last_args[:5], rebuild=True)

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
        hist = state.fight_history
        best_key = (
            len(hist),
            hist[-1].number if hist else 0,
            state.character_switch_seq,
            len(state.current_fight.enemies) if (state.in_fight and state.current_fight) else 0,
        )
        if getattr(self, "_bestiary_cache_key", None) != best_key:
            self._bestiary_cache_key = best_key
            self._bestiary_cache = state.bestiary_summary("all")
        bestiary = getattr(self, "_bestiary_cache", [])
        self.btn_mode_records.setText(tr("splits_tab_records"))
        self.btn_mode_bestiary.setText(tr("splits_tab_bestiary", n=len(bestiary)))
        self.bestiary_search.setPlaceholderText(tr("bestiary_search_ph"))

        fight = state.active_or_last_fight
        dg_el = stopwatch.elapsed(now_wall)
        self.top_card.set_mode("live" if stopwatch.running else "idle")
        self.run_clock_lbl.setText(f"🏰 {fmt_stopwatch(dg_el, include_hours=True)}")
        self.run_rooms_pill.setText(tr("splits_run_rooms", n=len(stopwatch.room_splits)))
        self.run_toggle_btn.setText(tr("splits_run_pause") if stopwatch.running else tr("splits_run_start"))
        self.run_reset_btn.setEnabled(stopwatch.running or dg_el >= 0.5 or bool(stopwatch.room_splits))
        self.save_dg_btn.setEnabled(dg_el >= 1.0)
        self._honest_hint_lbl.setVisible(not stopwatch.running and dg_el < 1.0 and not stopwatch.room_splits)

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
            if sig == self._render_sig:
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
        # Sync Ghost PB selector for saved dungeons (lets user compare room splits against the exact dungeon!)
        dg_items = [(k, v) for k, v in items if v.get("kind") == "dungeon"]
        gsig = (get_language(), tuple((k, str(v.get("label") or k), float(v["best_s"])) for k, v in dg_items))
        if gsig != self._ghost_sig:
            self._ghost_sig = gsig
            cur_g = self._ghost_key
            self.ghost_combo.blockSignals(True)
            self.ghost_combo.clear()
            self.ghost_combo.addItem(tr("splits_run_compare_auto"), "")
            for dk, dv in dg_items:
                d_lbl = str(dv.get("label") or dk)
                d_t = fmt_stopwatch(float(dv["best_s"]), include_hours=float(dv["best_s"]) >= 3600)
                self.ghost_combo.addItem(f"{d_lbl} ({d_t})", dk)
            ix = self.ghost_combo.findData(cur_g)
            self.ghost_combo.setCurrentIndex(ix if ix >= 0 else 0)
            self._ghost_key = str(self.ghost_combo.currentData() or "")
            self.ghost_combo.blockSignals(False)
        self._ghost_row_w.setVisible(bool(dg_items))

        rooms_sig = tuple(
            (r["room"], r["label"], r["room_s"], r["split_s"]) for r in stopwatch.room_splits
        )
        sig = (
            "records",
            get_language(),
            self._ghost_key,
            rooms_sig,
            tuple(
                (k, round(float(v["best_s"]), 2), int(v.get("runs", 1)), v.get("label", k))
                for k, v in items
            ),
        )
        if sig == self._render_sig:
            return
        self._render_sig = sig

        _clear_layout(self.list_layout)

        # Live Multi-Room Dungeon Splits block (compares against chosen Ghost PB or best enemy-overlap match!)
        if stopwatch.room_splits:
            ref_rooms: list[float] = []
            ref_name: str = ""
            if self._ghost_key and isinstance(records.get(self._ghost_key), dict):
                rv = records[self._ghost_key]
                if isinstance(rv.get("best_rooms"), list):
                    ref_rooms = [float(x) for x in rv["best_rooms"]]
                    ref_name = str(rv.get("label") or "")
            elif dg_items:
                cur_labels = {str(r.get("label", "")).lower() for r in stopwatch.room_splits}
                best_score = -1
                for _dk, rv in dg_items:
                    if not isinstance(rv.get("best_rooms"), list) or not rv["best_rooms"]:
                        continue
                    r_lbls = {str(x).lower() for x in (rv.get("room_labels") or [])}
                    score = len(cur_labels & r_lbls)
                    if score > best_score:
                        best_score = score
                        ref_rooms = [float(x) for x in rv["best_rooms"]]
                        ref_name = str(rv.get("label") or "")
            rm_card = QFrame()
            rm_card.setStyleSheet(
                "QFrame { background: rgba(24, 29, 38, 236); border: 1px solid #6b5e40; "
                "border-left: 3px solid #f2dc7e; border-radius: 6px; }"
            )
            rm_lay = QVBoxLayout(rm_card)
            rm_lay.setContentsMargins(10, 8, 10, 8)
            rm_lay.setSpacing(5)
            hdr_tail = f" · vs {ref_name}" if ref_name else ""
            rm_hdr = QLabel(tr("splits_rooms_hdr", n=len(stopwatch.room_splits)) + hdr_tail)
            rm_hdr.setStyleSheet(
                "color: #f6e29c; font-size: 10px; font-weight: bold; background: transparent; border: none;"
            )
            rm_lay.addWidget(rm_hdr)
            if ref_rooms and len(stopwatch.room_splits) <= len(ref_rooms):
                last_idx = len(stopwatch.room_splits) - 1
                cum_d = float(stopwatch.room_splits[last_idx]["split_s"]) - ref_rooms[last_idx]
                pcol = "#7ee08f" if cum_d <= 0 else "#ef7b82"
                ptxt = (
                    tr("splits_pace_ahead", delta=fmt_stopwatch(abs(cum_d)))
                    if cum_d <= 0
                    else tr("splits_pace_behind", delta=fmt_stopwatch(abs(cum_d)))
                )
                pace_lbl = QLabel(ptxt)
                pace_lbl.setStyleSheet(
                    f"color: {pcol}; font-size: 9.5px; font-weight: bold; "
                    f"background: rgba(16, 22, 30, 200); border: 1px solid {pcol}; "
                    "border-radius: 4px; padding: 2px 6px;"
                )
                rm_lay.addWidget(pace_lbl)
            max_rm_s = max([float(r["room_s"]) for r in stopwatch.room_splits] + [1.0])
            for idx, r in enumerate(stopwatch.room_splits):
                delta_html = ""
                bar_col = "#38b2c4"
                if idx < len(ref_rooms):
                    d = float(r["split_s"]) - ref_rooms[idx]
                    dcol = "#7ee08f" if d <= 0 else "#ef7b82"
                    dsgn = "-" if d <= 0 else "+"
                    bar_col = dcol
                    prev_ref = ref_rooms[idx - 1] if idx > 0 else 0.0
                    rm_d = float(r["room_s"]) - max(0.0, ref_rooms[idx] - prev_ref)
                    rm_sgn = "-" if rm_d <= 0 else "+"
                    rm_d_txt = tr("splits_room_delta", sign=rm_sgn, delta=fmt_stopwatch(abs(rm_d)))
                    delta_html = (
                        f' <b style="color:{dcol};">({dsgn}{fmt_stopwatch(abs(d))})</b>'
                        f' <span style="color:{dcol}; font-size:9px;">[{html.escape(rm_d_txt)}]</span>'
                    )
                rlbl = QLabel(
                    f'<b style="color:#f2dc7e;">{html.escape(tr("splits_room_row", n=r["room"]))}</b> '
                    f'<span style="color:#e6eef4;">{html.escape(localized_record_label(str(r["label"]), kind="fight"))}</span> · '
                    f'<b style="color:#fff8e6;">{fmt_stopwatch(r["split_s"])}</b> '
                    f'<span style="color:#9eb2be;">[{fmt_stopwatch(r["room_s"])}]</span>{delta_html}'
                )
                rlbl.setWordWrap(True)
                rlbl.setTextFormat(Qt.RichText)
                rlbl.setStyleSheet("font-size: 10px; background: transparent; border: none;")
                rm_lay.addWidget(rlbl)
                pbar = QProgressBar()
                pbar.setFixedHeight(4)
                pbar.setTextVisible(False)
                pbar.setRange(0, 100)
                pbar.setValue(max(4, min(100, int(round((float(r["room_s"]) * 100.0) / max_rm_s)))))
                pbar.setStyleSheet(
                    "QProgressBar { background: rgba(18, 24, 32, 200); border: none; border-radius: 2px; }"
                    f"QProgressBar::chunk {{ background: {bar_col}; border-radius: 2px; }}"
                )
                rm_lay.addWidget(pbar)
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
            accent_c = "#f2dc7e" if kind == "dungeon" else "#45c9d8"
            card.setMinimumHeight(40)
            card.setStyleSheet(
                f"QFrame {{ background: rgba({'34, 31, 24' if kind == 'dungeon' else '22, 27, 35'}, 232); "
                f"border: 1px solid {'#7a6b44' if kind == 'dungeon' else '#364150'}; "
                f"border-left: 3px solid {accent_c}; border-radius: 6px; }}"
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(10, 6, 8, 6)
            row.setSpacing(8)
            label = str(entry.get("label") or key)
            if kind == "dungeon":
                ico = QLabel()
                ico.setFixedSize(28, 22)
                ico.setAlignment(Qt.AlignCenter)
                ico.setStyleSheet("background: transparent; border: none;")
                pm = load_game_qpixmap("dungeon", 18, "#f2dc7e")
                if pm is not None and not pm.isNull():
                    ico.setPixmap(pm)
                row.addWidget(ico)
            else:
                bid = entry.get("breed_id")
                p_nm = str(entry.get("primary_enemy") or label)
                row.addWidget(
                    _make_monster_portrait_label(
                        int(bid) if bid is not None else None, p_nm, width=36, height=24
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
                f'<b style="color:#fbf4e4;">{html.escape(disp_rec_lbl)}</b> '
                f'<span style="color:#9eb2be;">({int(entry.get("runs", 1))}×{rm_note})</span>'
            )
            txt.setTextFormat(Qt.RichText)
            txt.setWordWrap(True)
            txt.setStyleSheet("font-size: 11px; background: transparent; border: none;")
            row.addWidget(txt, 1)

            best_s = float(entry["best_s"])
            pb_lbl = QLabel(
                fmt_stopwatch(best_s, include_hours=kind == "dungeon" and best_s >= 3600)
            )
            pb_lbl.setStyleSheet(
                "color: #f6e296; font-size: 13px; font-weight: bold; background: transparent; border: none;"
            )
            row.addWidget(pb_lbl)

            del_btn = QPushButton("×")
            del_btn.setFixedSize(22, 22)
            del_btn.setCursor(Qt.PointingHandCursor)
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
            self.alerts_view = AlertsView(
                main._open_alert_config,
                main._clear_alerts,
                on_add_friend=main.add_watched_friend,
                on_mute_sender=main.mute_alert_sender,
                on_remove_friend=main.remove_known_friend,
            )
            self.content_layout.addWidget(self.alerts_view, 1)
        elif self.kind == "loot":
            self.loot_view = LootView(
                on_set_goal=main.set_farm_goal,
                on_set_price=main.set_item_price,
            )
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
            self.fight_view.update_fight(
                fight, ses, rebuild_lists, now_wall,
                hide_name=bool(self.main.cfg.get("hide_player_name")),
            )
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
                single_el = _single_element_or_empty(fight.by_element)
                parts = [
                    f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                    + _format_damage_html(fmt_int(fight.damage_dealt), single_el),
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
                        _single_element_or_empty(ses.by_element),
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
            self.history_view.update_history(
                state, rebuild_lists, now_wall,
                hide_name=bool(self.main.cfg.get("hide_player_name")),
            )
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
                        _single_element_or_empty(last.by_element),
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
            self.loot_view.update_loot(
                fight,
                ses,
                glb,
                rebuild=rebuild_lists,
                farm_goal=self.main.cfg.get("farm_goal"),
                item_prices=self.main.cfg.get("item_prices"),
            )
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
                only_self=bool(self.main.cfg.get("states_only_self", False)),
                hide_name=bool(self.main.cfg.get("hide_player_name")),
            )
            ranking = fight.party_ranking() if fight is not None else []
            if ranking:
                top_m = ranking[0]
                top_disp = (
                    tr("adventurer")
                    if (self.main.cfg.get("hide_player_name") and top_m.is_local_player)
                    else top_m.name
                )
                self.mini_lbl.setText(
                    f'<b style="color:#f2dc7e;">{html.escape(top_disp)}</b> '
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
                        _single_element_or_empty(fight.by_element),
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
                single_el = _single_element_or_empty(fight.by_element) if fight else ""
                mini_parts.append(
                    f'<span style="color:#8fa0a8;">{html.escape(tr("dmg_word"))}</span> '
                    + _format_damage_html(
                        fmt_int(fight.damage_dealt) if fight else "0",
                        single_el,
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
        self.setAttribute(Qt.WA_TranslucentBackground, True)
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
        cut = 12.0
        clip = QPainterPath()
        clip.moveTo(rect.left(), rect.top())
        clip.lineTo(rect.right() - cut, rect.top())
        clip.lineTo(rect.right(), rect.top() + cut)
        clip.lineTo(rect.right(), rect.bottom())
        clip.lineTo(rect.left() + cut, rect.bottom())
        clip.lineTo(rect.left(), rect.bottom() - cut)
        clip.closeSubpath()
        p.setClipPath(clip)

        # Painterly Super Smash Bros. Ultimate brush-stroke gradient replacing static mural background
        paint_smash_hero_backdrop(p, rect, self._accent)

        # Ground spotlight shadow under fighter PNG
        pedestal = QRadialGradient(w * 0.5, h * 0.92, w * 0.44)
        pedestal.setColorAt(0.0, QColor(250, 228, 146, 76))
        pedestal.setColorAt(1.0, QColor(250, 228, 146, 0))
        p.fillPath(clip, pedestal)

        # Full-body hero PNG anchored cleanly over the painterly Smash backdrop
        if self._hero_pm is not None and not self._hero_pm.isNull():
            avail_w = max(40, self.width() - 18)
            avail_h = max(40, self.height() - 14)
            scaled_hero = self._hero_pm.scaled(
                avail_w, avail_h, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            hx = (self.width() - scaled_hero.width()) // 2
            hy = max(4, self.height() - scaled_hero.height() - 6)
            p.drawPixmap(hx, hy, scaled_hero)
        else:
            # Polished kxm standby medallion when waiting for Wakfu chat log
            cx, cy = w * 0.5, h * 0.48
            rad = min(w, h) * 0.27
            halo = QRadialGradient(cx, cy, rad * 1.9)
            halo.setColorAt(0.0, QColor(self._accent.red(), self._accent.green(), self._accent.blue(), 95))
            halo.setColorAt(0.6, QColor(246, 220, 126, 36))
            halo.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(cx, cy), rad * 1.9, rad * 1.9)

            sphere = QRadialGradient(cx - rad * 0.25, cy - rad * 0.25, rad * 1.2)
            sphere.setColorAt(0.0, QColor(42, 50, 66, 235))
            sphere.setColorAt(0.65, QColor(18, 22, 32, 242))
            sphere.setColorAt(1.0, QColor(9, 12, 18, 248))
            p.setBrush(sphere)
            p.setPen(QPen(QColor("#f6dc7e"), 1.6))
            p.drawEllipse(QPointF(cx, cy), rad, rad)

            d_pm = load_dofus_qpixmap(self._dofus_key, max(24, int(rad * 1.35)))
            if d_pm is None or d_pm.isNull():
                d_pm = load_game_qpixmap("battle", max(22, int(rad * 1.15)), "#fae492")
            if d_pm is not None and not d_pm.isNull():
                p.drawPixmap(int(cx - d_pm.width() * 0.5), int(cy - d_pm.height() * 0.5), d_pm)

            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            idle_txt = tr("waiting_wakfu")
            tr_r = QRectF(8.0, cy + rad + 5.0, w - 16.0, 18.0)
            p.setPen(QColor(4, 6, 12, 220))
            p.drawText(tr_r.translated(1.0, 1.2), Qt.AlignHCenter | Qt.AlignTop, idle_txt)
            p.setPen(QColor("#f6e4a8"))
            p.drawText(tr_r, Qt.AlignHCenter | Qt.AlignTop, idle_txt)

        p.setClipping(False)
        trim = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        trim.setColorAt(0.0, QColor("#fae492"))
        trim.setColorAt(0.5, self._accent)
        trim.setColorAt(1.0, QColor("#45c9d8"))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(trim, 1.6))
        p.drawPath(clip)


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
        self.hero_player_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.hero_player_lbl.setStyleSheet(
            "color: #fbf4e4; font-size: 16px; font-weight: bold; "
            "background: transparent; border: none; padding-left: 2px;"
        )
        name_row.addWidget(self.hero_player_lbl, 1)

        self.char_picker = CharacterPickerButton(accent="#3c7b87")
        self.char_picker.setToolTip(tr("char_combo_tip"))
        self.char_picker.char_selected.connect(self.main.select_character_profile)
        self.char_picker.setVisible(False)
        name_row.addWidget(self.char_picker)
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
            player_label(self.main.cfg, state.player_name)
            or (tr("char_switch_pending") if state.awaiting_character else tr("waiting_log"))
        )

        char_entries = build_character_entries(state)
        self.char_picker.set_characters(
            char_entries,
            state.player_name or "",
            player_label(self.main.cfg, state.player_name) or tr("adventurer"),
        )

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
            f'{sep}<span style="color:#8cd3de;">{html.escape(tr_chars_count(len(char_entries)))}</span>'
            if len(char_entries) > 1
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
        top_bar.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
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
            fb.clicked.connect(
                lambda _c=False, lc=code: self.main.set_language(lc, prompt_voice=True, parent=self)
            )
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
        self.hub_stack.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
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
        foot_bar.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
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

    _monster_art_ready_sig = pyqtSignal()

    def __init__(
        self,
        base_dir: Path | None = None,
        log_path: Path | None = None,
        enable_audio: bool = True,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent
        self.cfg_path, self.cfg = ensure_defaults(self.base_dir)
        set_i18n_language(str(self.cfg.get("language", "es")))
        set_wakfu_dir(str(self.cfg.get("wakfu_dir", "")).strip() or None)
        set_monster_cache_dir(self.base_dir / "monster_cache")
        set_monster_cdn_enabled(bool(self.cfg.get("monster_cdn_portraits", True)))

        cfg_log = str(self.cfg.get("log_path", "")).strip()
        resolved_log = (
            Path(log_path)
            if log_path
            else (Path(cfg_log) if cfg_log else default_log_path())
        )

        self.history_path = self.base_dir / "history.json"
        self.state = WakfuState()
        self.state.load_known_friends(self.cfg.get("known_friends"))
        self._sync_alert_config_to_state()
        self.state.configure_state_rules(dict(self.cfg.get("state_rules", {})))
        self.state.active_build_tag = str(self.cfg.get("active_build_tag", "") or "")
        self.tailer = LogTailer(resolved_log)
        self.tailer.bootstrap(self.state)
        self.state.load_history_store(load_persisted_history(self.history_path))
        self._persist_known_friends()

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
        self._last_friend_seq: int = self.state.friend_seq
        self._last_drop_alert_total: int = self.state.session.drops_count
        self._farm_goal_alerted_key: tuple[str, int] | None = None
        self._last_state_expire_seq: int = self.state.state_expire_seq
        self._last_state_alert_seq: int = self.state.state_alert_seq
        self._unread_alerts: int = 0
        self._quitting_app: bool = False
        self._hub_dofus_sig: str | None = None
        self.dashboard_window: Any = None
        self._last_recorded_fight_num: int = max(
            (f.number for f in self.state.fight_history), default=0
        )
        self._last_pb_fight_num: int | None = None
        self._last_char_switch_seq: int = self.state.character_switch_seq
        self.narrator = NarratorEngine(
            self.base_dir,
            voice_lang=str(self.cfg.get("narrator_voice_lang", "") or ""),
        )
        self.narrator.last_event_seq = self.state.combat_event_seq
        self.narrator_toast = NarratorToastWindow()
        self.pill_hud = PillHudWindow()
        self._last_delta_seq: int = self.state.floating_delta_seq
        self._last_xp_gain_seq: int = self.state.xp_gain_seq
        self._last_ko_vfx_seq: int = self.state.combat_event_seq
        self._last_class_vfx_seq: int = self.state.combat_event_seq
        self._active_beliade_dragon: str = ""
        self._beliade_belaura_pending: bool = False
        self._anutrof_drhell_cycle: int = 0
        self._active_beliade_dragon_by_actor: dict[str, str] = {}
        self._beliade_belaura_pending_by_actor: dict[str, bool] = {}
        self._anutrof_drhell_cycle_by_actor: dict[str, int] = {}
        self._vfx_preview_token: int = 0
        self._last_unread_alerts_rendered: int = -1
        self.delta_overlay = FloatingDeltaOverlayWindow(
            on_position_saved=self.set_delta_overlay_position,
            on_calibration_closed=self._refresh_ui,
        )
        self.delta_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg=self.cfg.get("delta_overlay_pos"),
            side=str(self.cfg.get("delta_overlay_side", "right")),
        )
        self.screen_vignette = ScreenVignetteOverlayWindow()
        self.class_vfx_overlay = ClassVfxOverlayWindow(base_dir=self.base_dir)
        self.xp_banner = XpProgressBannerWindow()
        self.timeline_overlay = CombatTimelineOverlayWindow(
            on_position_saved=self.set_timeline_overlay_position,
        )
        self.timeline_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg=self.cfg.get("timeline_overlay_pos"),
        )

        super().__init__(
            title=tr("waiting_log"),
            min_size=(300, 260),
            opacity=float(self.cfg.get("opacity", 0.92)),
            on_geometry_changed=self._save_main_geometry,
            snap_provider=lambda: self._sibling_rects_for(self),
        )
        self._monster_art_refresh_timer = QTimer(self)
        self._monster_art_refresh_timer.setSingleShot(True)
        self._monster_art_refresh_timer.setInterval(160)
        self._monster_art_refresh_timer.timeout.connect(self._on_monster_art_ready)
        self._monster_art_ready_sig.connect(self._monster_art_refresh_timer.start)
        self._monster_art_listener = lambda _gid: self._monster_art_ready_sig.emit()
        register_monster_art_listener(self._monster_art_listener)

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

        self._tray_icon: QSystemTrayIcon | None = None
        self._tray_menu: QMenu | None = None
        self._update_worker: QThread | None = None
        self._notes_worker: QThread | None = None
        self._overlays_hidden: bool = False
        self._hidden_overlay_keys: list[str] = []
        self._hotkey_filter: QAbstractNativeEventFilter | None = None
        self._init_hud_shortcut_pills()
        if "unittest" not in sys.modules:
            self.set_global_hotkeys(bool(self.cfg.get("global_hotkeys", True)))
        if "unittest" not in sys.modules:
            QTimer.singleShot(
                1400,
                lambda: not self._quitting_app and self._maybe_show_post_update_notes(),
            )
            QTimer.singleShot(
                4000,
                lambda: (
                    not self._quitting_app
                    and self.check_for_updates(self.dashboard_window or self, silent=True)
                ),
            )
        self._apply_app_icon()
        self._setup_tray_icon()
        self._refresh_ui()
        self.set_app_skin(str(self.cfg.get("app_skin", "default")))

        self._last_ui_refresh_wall: float = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self.tick)
        self._timer.start()
        if QApplication.platformName() != "offscreen":
            QTimer.singleShot(50, self._start_art_warmup)

    def _start_art_warmup(self) -> None:
        """Warm Wakfu jar/i18n/bdata indices off the UI thread after startup."""
        warmup_game_indices_async(
            on_ready=lambda: QTimer.singleShot(0, self._on_art_warmup_ready)
        )

    def _on_art_warmup_ready(self) -> None:
        if not getattr(self, "_quitting_app", False):
            self._rendered_version = -1
            self._refresh_ui()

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
            if self._tray_icon is not None:
                self._tray_icon.setIcon(ico)

    def _setup_tray_icon(self) -> None:
        """Create a system tray icon with quick actions when a desktop tray is available."""
        if QApplication.platformName() == "offscreen":
            return
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        tray = QSystemTrayIcon(self)
        tray.setToolTip(f"KrosmoLens v{APP_VERSION}")
        ico = self.windowIcon()
        if not ico.isNull():
            tray.setIcon(ico)
        tray.activated.connect(self._on_tray_activated)
        self._tray_icon = tray
        self._refresh_tray_menu()
        tray.show()

    def _refresh_tray_menu(self) -> None:
        if self._tray_icon is None:
            return
        menu = QMenu()
        act_open = menu.addAction(tr("tray_open_dash"))
        act_open.triggered.connect(self.bring_to_front)
        voice_on = bool(self.cfg.get("narrator_voice_enabled", True))
        act_voice = menu.addAction(tr("tray_mute_voice") if voice_on else tr("tray_unmute_voice"))
        act_voice.triggered.connect(self.toggle_narrator_voice)
        menu.addSeparator()
        act_quit = menu.addAction(tr("tray_quit"))
        act_quit.triggered.connect(self.close)
        self._tray_menu = menu
        self._tray_icon.setContextMenu(menu)

    def _on_tray_activated(self, reason: int) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.bring_to_front()

    def bring_to_front(self) -> None:
        """Restore and raise the active Dashboard or Overlay window."""
        target: QWidget | None = None
        if self.dashboard_window is not None:
            target = self.dashboard_window
        elif self.isVisible():
            target = self
        else:
            self.open_dashboard(hide_overlay=True)
            target = self.dashboard_window
        if target is not None:
            target.setWindowState((target.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
            target.show()
            target.raise_()
            target.activateWindow()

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

        self.loot_view = LootView(
            on_set_goal=self.set_farm_goal,
            on_set_price=self.set_item_price,
        )
        self.party_view = PartyView()
        self.splits_view = SplitsView(
            self._save_dungeon_split,
            self._delete_record,
            on_toggle_dungeon=self._toggle_dungeon_timer,
            on_reset_dungeon=self._reset_dungeon_timer,
        )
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

    def toggle_click_through_locked(self) -> None:
        """Flip click-through ghost mode (used by Ctrl+Shift+L global hotkey)."""
        self.set_click_through_locked(not bool(self.cfg.get("click_through_locked", False)))

    def toggle_overlays_visibility(self) -> None:
        """Hide or restore all floating overlay widgets (used by Ctrl+Shift+H global hotkey)."""
        if not self._overlays_hidden:
            hidden_keys: list[str] = []
            for key, win in self.child_windows.items():
                if win.isVisible():
                    hidden_keys.append(key)
                    win.hide()
            if self.isVisible():
                hidden_keys.append("__main__")
                self.hide()
            self._hidden_overlay_keys = hidden_keys
            self._overlays_hidden = True
        else:
            for key in self._hidden_overlay_keys:
                if key == "__main__":
                    self.show()
                elif key in self.child_windows:
                    self.child_windows[key].show()
            self._hidden_overlay_keys = []
            self._overlays_hidden = False

    def set_app_skin(self, skin_key: str) -> None:
        """Apply and persist a visual skin (nation/zone backdrop + accent) across KrosmoLens."""
        clean = str(skin_key or "default").strip().lower()
        self.cfg["app_skin"] = clean
        save_config(self.cfg_path, self.cfg)
        if hasattr(self, "card") and hasattr(self.card, "set_skin"):
            self.card.set_skin(clean, self.base_dir)
        if self.dashboard_window is not None and hasattr(self.dashboard_window, "shell_frame"):
            self.dashboard_window.shell_frame.set_skin(clean, self.base_dir)
        for win in self.child_windows.values():
            card = getattr(win, "card", None)
            if card is not None and hasattr(card, "set_skin"):
                card.set_skin(clean, self.base_dir)
        for extra in (getattr(self, "hub_window", None), getattr(self, "orb_window", None)):
            card = getattr(extra, "card", None)
            if card is not None and hasattr(card, "set_skin"):
                card.set_skin(clean, self.base_dir)
        if self.dashboard_window is not None:
            self.dashboard_window.refresh(False, time.monotonic())

    def set_global_hotkeys(self, enabled: bool) -> None:
        """Register or unregister Windows global hotkeys (Ctrl+Shift+H / Ctrl+Shift+L)."""
        flag = bool(enabled)
        self.cfg["global_hotkeys"] = flag
        save_config(self.cfg_path, self.cfg)
        if sys.platform != "win32":
            return
        try:
            u32 = ctypes.windll.user32
            for hk_id in (1, 2, 3, 4, 5):
                u32.UnregisterHotKey(None, hk_id)
            app = QApplication.instance()
            if self._hotkey_filter is not None and app is not None:
                app.removeNativeEventFilter(self._hotkey_filter)
                self._hotkey_filter = None
            if not flag or app is None or QApplication.platformName() == "offscreen":
                return

            class _WinHotkeyFilter(QAbstractNativeEventFilter):
                def __init__(self, ctrl: "OverlayWindow") -> None:
                    super().__init__()
                    self._ctrl = ctrl

                def nativeEventFilter(self, event_type, message):
                    if event_type in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
                        from ctypes import wintypes

                        msg = wintypes.MSG.from_address(int(message))
                        if msg.message == 0x0312:  # WM_HOTKEY
                            if msg.wParam == 1:
                                QTimer.singleShot(0, self._ctrl.toggle_overlays_visibility)
                                return True, 0
                            if msg.wParam == 2:
                                QTimer.singleShot(0, self._ctrl.toggle_click_through_locked)
                                return True, 0
                            if msg.wParam == 3:
                                QTimer.singleShot(0, lambda: self._ctrl.toggle_hud_shortcut("notes"))
                                return True, 0
                            if msg.wParam == 4:
                                QTimer.singleShot(0, lambda: self._ctrl.toggle_hud_shortcut("farm"))
                                return True, 0
                            if msg.wParam == 5:
                                QTimer.singleShot(0, lambda: self._ctrl.toggle_hud_shortcut("dungeon"))
                                return True, 0
                    return False, 0

            # MOD_CONTROL (0x2) | MOD_SHIFT (0x4) | MOD_NOREPEAT (0x4000) = 0x4006
            u32.RegisterHotKey(None, 1, 0x4006, 0x48)  # Ctrl+Shift+H
            u32.RegisterHotKey(None, 2, 0x4006, 0x4C)  # Ctrl+Shift+L
            sc_cfg = self.cfg.get("hud_shortcuts") or {}
            for hk_id, kind in ((3, "notes"), (4, "farm"), (5, "dungeon")):
                ent = sc_cfg.get(kind) if isinstance(sc_cfg, dict) else {}
                hk_str = str(ent.get("hotkey", DEFAULT_HUD_HOTKEYS[kind])) if isinstance(ent, dict) else DEFAULT_HUD_HOTKEYS[kind]
                parsed = parse_hotkey_str(hk_str)
                if parsed is not None:
                    u32.RegisterHotKey(None, hk_id, parsed[0], parsed[1])
            self._hotkey_filter = _WinHotkeyFilter(self)
            app.installNativeEventFilter(self._hotkey_filter)
        except Exception:
            pass

    def _init_hud_shortcut_pills(self) -> None:
        sc_cfg = self.cfg.setdefault("hud_shortcuts", {})
        scr_idx = int(self.cfg.get("narrator_screen", 0) or 0)

        def _a(kind: str, default_a: str) -> str:
            ent = sc_cfg.get(kind)
            return str(ent.get("anchor", default_a)) if isinstance(ent, dict) else default_a

        def _hk(kind: str) -> str:
            ent = sc_cfg.get(kind)
            return str(ent.get("hotkey", DEFAULT_HUD_HOTKEYS[kind])) if isinstance(ent, dict) else DEFAULT_HUD_HOTKEYS[kind]

        self.hud_notes_pill = NotesChecklistHudPill(
            items=list(self.cfg.get("hud_checklist", [])),
            note_text=str(self.cfg.get("hud_notes_text", "") or ""),
            on_save=self._save_hud_checklist,
            anchor=_a("notes", "top_left"),
            screen_index=scr_idx,
            hotkey_hint=_hk("notes"),
            on_hide=lambda: self.set_hud_shortcut("notes", visible=False),
        )
        self.hud_farm_pill = FarmGoalHudPill(
            on_set_goal=self.set_farm_goal,
            anchor=_a("farm", "middle_left"),
            screen_index=scr_idx,
            hotkey_hint=_hk("farm"),
            on_hide=lambda: self.set_hud_shortcut("farm", visible=False),
        )
        self.hud_dungeon_pill = DungeonTrackerHudPill(
            on_start_pause=self._toggle_dungeon_stopwatch,
            on_split=self._save_dungeon_split,
            on_reset=self._reset_dungeon_stopwatch,
            anchor=_a("dungeon", "top_right"),
            screen_index=scr_idx,
            hotkey_hint=_hk("dungeon"),
            on_hide=lambda: self.set_hud_shortcut("dungeon", visible=False),
        )
        self._hud_pills = {
            "notes": self.hud_notes_pill,
            "farm": self.hud_farm_pill,
            "dungeon": self.hud_dungeon_pill,
        }
        if QApplication.platformName() != "offscreen":
            for kind, pill in self._hud_pills.items():
                ent = sc_cfg.get(kind)
                if isinstance(ent, dict) and bool(ent.get("visible", False)):
                    pill.apply_anchor()
                    pill.show()

    def _save_hud_checklist(self, items: list[dict[str, Any]], note_text: str) -> None:
        self.cfg["hud_checklist"] = items
        self.cfg["hud_notes_text"] = note_text
        save_config(self.cfg_path, self.cfg)

    def _toggle_dungeon_stopwatch(self) -> None:
        now_m = time.monotonic()
        if self.stopwatch.running:
            self.stopwatch.pause(now_m)
        else:
            self.stopwatch.start(now_m)
        self._refresh_hud_shortcut_pills(now_m)

    def _reset_dungeon_stopwatch(self) -> None:
        self.stopwatch.reset()
        self._refresh_hud_shortcut_pills(time.monotonic())

    def set_hud_shortcut(
        self,
        kind: str,
        visible: bool | None = None,
        anchor: str | None = None,
        hotkey: str | None = None,
    ) -> None:
        sc_cfg = self.cfg.setdefault("hud_shortcuts", {})
        ent = sc_cfg.setdefault(kind, {})
        if visible is not None:
            ent["visible"] = bool(visible)
        if anchor is not None:
            ent["anchor"] = str(anchor)
        if hotkey is not None:
            clean_hk = str(hotkey or "").strip() or DEFAULT_HUD_HOTKEYS[kind]
            ent["hotkey"] = clean_hk
        save_config(self.cfg_path, self.cfg)
        pill = self._hud_pills.get(kind)
        if pill is not None:
            if hotkey is not None:
                pill.set_hotkey_hint(ent["hotkey"])
            scr_idx = int(self.cfg.get("narrator_screen", 0) or 0)
            pill.apply_anchor(anchor=ent.get("anchor"), screen_index=scr_idx)
            if visible is True:
                self._refresh_hud_shortcut_pills(time.monotonic())
                pill.show()
                pill.raise_()
            elif visible is False:
                pill.hide()
        if hotkey is not None and "unittest" not in sys.modules:
            self.set_global_hotkeys(bool(self.cfg.get("global_hotkeys", True)))
        if self.dashboard_window is not None:
            self.dashboard_window.refresh(False, time.monotonic())

    def toggle_hud_shortcut(self, kind: str) -> None:
        pill = self._hud_pills.get(kind)
        if pill is None:
            return
        self.set_hud_shortcut(kind, visible=not pill.isVisible())

    def _refresh_hud_shortcut_pills(self, now_wall: float) -> None:
        if getattr(self, "hud_farm_pill", None) is not None and self.hud_farm_pill.isVisible():
            self.hud_farm_pill.update_goal_state(self.cfg.get("farm_goal"), self.state.session)
        if getattr(self, "hud_dungeon_pill", None) is not None and self.hud_dungeon_pill.isVisible():
            self.hud_dungeon_pill.update_tracker(
                self.stopwatch,
                self.state.active_or_last_fight,
                self.cfg.get("records"),
                now_wall,
            )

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
        cur_dmg = int(getattr(fight, "damage_dealt", 0) or 0)
        party_dmg = (
            sum(int(m.damage_dealt) for m in fight.party_members.values())
            if getattr(fight, "party_members", None)
            else cur_dmg
        )
        if not isinstance(cur, dict) or cur.get("best_s") is None:
            recs[key] = {
                "kind": "fight",
                "label": fight.enemy_summary(),
                "best_s": dur,
                "best_dmg": cur_dmg,
                "best_party_dmg": party_dmg,
                "runs": 1,
                "primary_enemy": p_name,
                "breed_id": p_bid,
            }
            self._last_pb_fight_num = fight.number
        else:
            cur["runs"] = int(cur.get("runs", 0)) + 1
            cur["label"] = fight.enemy_summary()
            cur["primary_enemy"] = p_name
            cur["best_dmg"] = max(int(cur.get("best_dmg", 0) or 0), cur_dmg)
            cur["best_party_dmg"] = max(int(cur.get("best_party_dmg", 0) or 0), party_dmg)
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
        self._refresh_tray_menu()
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

    def set_narrator_popup_anim(self, anim: str) -> None:
        """Select narrator toast animation ('slide' | 'impact' | 'fade' | 'side_sweep' | 'none')."""
        raw = str(anim or "slide").strip().lower()
        norm = raw if raw in NarratorToastWindow.VALID_ANIMS else "slide"
        self.cfg["narrator_popup_anim"] = norm
        save_config(self.cfg_path, self.cfg)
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
        actor = player_label(self.cfg, self.state.player_name) or tr("adventurer")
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
            hide_player_name=bool(self.cfg.get("hide_player_name", False)),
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
        self._sync_universal_only_self_flag()
        save_config(self.cfg_path, self.cfg)
        self._sync_pill_hud()
        self._refresh_ui()

    def set_narrator_only_self(self, enabled: bool) -> None:
        """Announce only the local player's damage, heals, armor and K.O.s."""
        self.cfg["narrator_only_self"] = bool(enabled)
        self._sync_universal_only_self_flag()
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()

    def set_states_only_self(self, enabled: bool) -> None:
        """Filter the States & Party tactical panel to show only the local player."""
        self.cfg["states_only_self"] = bool(enabled)
        self._sync_universal_only_self_flag()
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def set_hide_player_name(self, enabled: bool) -> None:
        """Mask the local character name across the UI, rankings, narrator and exports."""
        self.cfg["hide_player_name"] = bool(enabled)
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def universal_only_self_state(self) -> str:
        """Return 'all' (all 3 solo filters on), 'none' (all off), or 'custom' (mixed)."""
        flags = (
            bool(self.cfg.get("narrator_only_self", False)),
            bool(self.cfg.get("pills_ranking_only_self", False)),
            bool(self.cfg.get("states_only_self", False)),
        )
        if all(flags):
            return "all"
        if not any(flags):
            return "none"
        return "custom"

    def _sync_universal_only_self_flag(self) -> None:
        self.cfg["only_self_universal"] = self.universal_only_self_state() == "all"

    def set_universal_only_self(self, enabled: bool) -> None:
        """Master switch toggling narrator, pills ranking, and states/party solo filters together."""
        flag = bool(enabled)
        self.cfg["narrator_only_self"] = flag
        self.cfg["pills_ranking_only_self"] = flag
        self.cfg["states_only_self"] = flag
        self.cfg["only_self_universal"] = flag
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._sync_pill_hud()
        self._refresh_ui()

    def set_volume(self, volume: float) -> None:
        """Update master volume (0.0..1.0) for narrator voices and synthesized chimes."""
        self.cfg["volume"] = round(max(0.0, min(1.0, float(volume))), 2)
        save_config(self.cfg_path, self.cfg)

    def is_start_with_windows_enabled(self) -> bool:
        """Check whether KrosmoLens starts with Windows (falls back to config on non-Windows)."""
        if sys.platform == "win32":
            return is_windows_startup_enabled()
        return bool(self.cfg.get("start_with_windows", False))

    def set_start_with_windows(self, enabled: bool) -> bool:
        """Enable or disable automatic launch with Windows (current user, HKCU Run)."""
        flag = bool(enabled)
        ok = set_windows_startup_enabled(flag, self.base_dir) if sys.platform == "win32" else True
        if ok:
            self.cfg["start_with_windows"] = flag
            save_config(self.cfg_path, self.cfg)
        self._refresh_ui()
        return ok

    def set_close_behavior(self, mode: str) -> str:
        """Set close button behavior: 'ask' | 'tray' | 'quit'."""
        norm = str(mode or "ask").strip().lower()
        if norm not in ("ask", "tray", "quit"):
            norm = "ask"
        self.cfg["close_behavior"] = norm
        save_config(self.cfg_path, self.cfg)
        self._refresh_ui()
        return norm

    def handle_close_request(self, source_window: QWidget | None = None) -> str:
        """Handle user clicking close on the main dashboard: ask, minimize to tray, or quit."""
        mode = str(self.cfg.get("close_behavior", "ask")).strip().lower()
        if mode not in ("ask", "tray", "quit"):
            mode = "ask"
        choice = mode
        if mode == "ask":
            dlg = CloseChoiceDialog(source_window)
            dlg.exec_()
            choice = dlg.choice
            if dlg.remember and choice in ("tray", "quit"):
                self.set_close_behavior(choice)
        if choice == "tray":
            if source_window is not None:
                source_window.hide()
            if self._tray_icon is not None and not self._tray_icon.isVisible():
                self._tray_icon.show()
            return "tray"
        if choice == "quit":
            self.quit_app()
            return "quit"
        return "cancel"

    def apply_display_preset(self, preset: str) -> None:
        """Apply a one-click visual mode preset ('window_only' | 'streamer_solo' | 'full_hud')."""
        if preset == "window_only":
            self.cfg["narrator_popup_enabled"] = False
            self.cfg["pills_enabled"] = False
        elif preset == "streamer_solo":
            self.cfg["narrator_popup_enabled"] = True
            self.cfg["pills_enabled"] = True
            self.cfg["pills_behavior"] = "reactive"
            self.cfg["pills_only_when_wakfu_focused"] = True
            self.cfg["narrator_only_self"] = True
            self.cfg["pills_ranking_only_self"] = True
            self.cfg["states_only_self"] = True
            self.cfg["only_self_universal"] = True
        elif preset == "full_hud":
            self.cfg["narrator_popup_enabled"] = True
            self.cfg["pills_enabled"] = True
            self.cfg["pills_behavior"] = "combat_fixed"
            self.cfg["pills_only_when_wakfu_focused"] = True
            self.cfg["narrator_only_self"] = False
            self.cfg["pills_ranking_only_self"] = False
            self.cfg["states_only_self"] = False
            self.cfg["only_self_universal"] = False
        else:
            return
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._sync_pill_hud()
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

    def set_delta_overlay_enabled(self, enabled: bool) -> None:
        """Toggle Smash side-sliding incoming hit/heal/armor pills."""
        flag = bool(enabled)
        self.cfg["delta_overlay_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.delta_overlay.set_calibrating(False)
            self.delta_overlay.clear_items()
        self._refresh_ui()

    def set_screen_flash_enabled(self, enabled: bool) -> None:
        """Toggle subtle fullscreen edge-vignette flash for hits, heals and armor."""
        flag = bool(enabled)
        self.cfg["screen_flash_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self._vfx_preview_token += 1
            self.screen_vignette.stop()
        self._refresh_ui()

    def set_delta_overlay_side(self, side: str) -> None:
        """Choose which screen edge ('left', 'right', or 'top') the sliding combat pills emerge from."""
        raw = str(side).lower()
        norm = raw if raw in ("left", "right", "top") else "right"
        was_cal = self.delta_overlay.is_calibrating()
        if was_cal:
            self.delta_overlay.set_calibrating(False)
        self.cfg["delta_overlay_side"] = norm
        self.cfg["delta_overlay_pos"] = {}
        save_config(self.cfg_path, self.cfg)
        self.delta_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg={},
            side=norm,
        )
        if was_cal:
            self.delta_overlay.set_calibrating(True)
        self._refresh_ui()

    def set_delta_overlay_position(self, pos_map: dict[str, dict[str, int]]) -> None:
        """Persist independent per-stat screen coordinates for the floating delta overlay."""
        if isinstance(pos_map, dict):
            self.cfg["delta_overlay_pos"] = {
                str(k): {"x": int(v["x"]), "y": int(v["y"])}
                for k, v in pos_map.items()
                if isinstance(v, dict) and "x" in v and "y" in v
            }
            save_config(self.cfg_path, self.cfg)

    def reset_delta_overlay_positions(self) -> None:
        """Reset all 5 floating delta text anchor positions back to monitor defaults."""
        was_cal = self.delta_overlay.is_calibrating()
        if was_cal:
            self.delta_overlay.set_calibrating(False)
        self.cfg["delta_overlay_pos"] = {}
        save_config(self.cfg_path, self.cfg)
        self.delta_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg={},
            side=str(self.cfg.get("delta_overlay_side", "right")),
        )
        if was_cal:
            self.delta_overlay.set_calibrating(True)
        self._refresh_ui()

    def toggle_delta_overlay_calibrate(self) -> None:
        """Enter/exit interactive drag-to-position calibration mode for the floating delta overlay."""
        self.delta_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg=self.cfg.get("delta_overlay_pos"),
            side=str(self.cfg.get("delta_overlay_side", "right")),
        )
        self.delta_overlay.set_calibrating(not self.delta_overlay.is_calibrating())
        self._refresh_ui()

    def trigger_test_delta_overlay(self) -> None:
        """Preview combat pills + full screen VFX chain (shatter, armor hex, heal, normal KO, boss Smash K.O.)."""
        scr_idx = int(self.cfg.get("pills_screen_index", 0))
        self.delta_overlay.configure(
            screen_index=scr_idx,
            pos_cfg=self.cfg.get("delta_overlay_pos"),
            side=str(self.cfg.get("delta_overlay_side", "right")),
        )
        self.delta_overlay.trigger_sample()
        if bool(self.cfg.get("screen_flash_enabled", True)):
            self._vfx_preview_token += 1
            tok = self._vfx_preview_token
            self.screen_vignette.flash(
                "damage_taken",
                screen_index=scr_idx,
                amount=1850,
                armor_dmg=600,
                hp_dmg=1250,
            )
            steps = (
                (950, "armor", {"amount": 950}, None),
                (1850, "heal", {"amount": 1250}, None),
                (2750, "ko_normal", {"label": monster_display_name("Badskin", breed_id=1167) or "Badskin", "breed_id": 1167}, "enemykill"),
                (4050, "ko_epic", {"label": monster_display_name("Jalató Real", breed_id=44) or "Jalató Real", "breed_id": 44}, "bosskill"),
            )
            for delay_ms, kind_s, kw, voice_k in steps:
                def _run(t=tok, k=kind_s, extra=kw, s=scr_idx, vk=voice_k) -> None:
                    if t == self._vfx_preview_token and bool(self.cfg.get("screen_flash_enabled", True)):
                        self.screen_vignette.flash(k, screen_index=s, **extra)
                        if vk and self._enable_audio and bool(self.cfg.get("narrator_voice_enabled", True)):
                            wav_p = self.narrator.resolve_kill_voice(is_boss=(vk == "bosskill"))
                            if wav_p is not None:
                                play_voice_wav(
                                    wav_p,
                                    fx_preset=str(self.cfg.get("narrator_voice_fx", "none")),
                                    volume=float(self.cfg.get("volume", 0.45)),
                                    priority=-1 if vk == "bosskill" else 0,
                                )
                QTimer.singleShot(delay_ms, _run)

    def set_class_vfx_enabled(self, enabled: bool) -> None:
        """Toggle signature per-class combat VFX overlays."""
        flag = bool(enabled)
        self.cfg["class_vfx_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.class_vfx_overlay.stop()
        self._refresh_ui()

    def trigger_test_class_vfx(self, variant_key: str = "auto") -> str | None:
        """Preview a specific class VFX or cycle through the active class's signature effects."""
        _pk, eff_sex, _cimg = _get_player_art_prefs(
            self.cfg, self.state.player_name, self.state.player_sex
        )
        return self.class_vfx_overlay.trigger_sample(
            variant_key=variant_key,
            breed_id=self.state.player_breed,
            active_dragon=self._active_beliade_dragon,
            player_sex=eff_sex,
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
        )

    def set_xp_banner_enabled(self, enabled: bool) -> None:
        """Toggle the centered animated post-combat XP progress bar banner."""
        flag = bool(enabled)
        self.cfg["xp_banner_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.xp_banner.hide()
        self._refresh_ui()

    def trigger_test_xp_banner(self) -> None:
        """Preview the centered animated XP progress bar banner."""
        self.xp_banner.trigger_sample(
            screen_index=int(self.cfg.get("pills_screen_index", 0))
        )

    def set_timeline_overlay_enabled(self, enabled: bool) -> None:
        flag = bool(enabled)
        self.cfg["timeline_overlay_enabled"] = flag
        save_config(self.cfg_path, self.cfg)
        if not flag:
            self.timeline_overlay.set_calibrating(False)
            self.timeline_overlay.hide()
        self._refresh_ui()

    def set_timeline_overlay_position(self, pos: dict[str, int]) -> None:
        if isinstance(pos, dict) and "x" in pos and "y" in pos:
            self.cfg["timeline_overlay_pos"] = {"x": int(pos["x"]), "y": int(pos["y"])}
            save_config(self.cfg_path, self.cfg)

    def reset_timeline_overlay_position(self) -> None:
        was_cal = self.timeline_overlay.is_calibrating()
        if was_cal:
            self.timeline_overlay.set_calibrating(False)
        self.cfg["timeline_overlay_pos"] = {}
        save_config(self.cfg_path, self.cfg)
        self.timeline_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg={},
        )
        if was_cal:
            self.timeline_overlay.set_calibrating(True)

    def toggle_timeline_overlay_calibrate(self) -> None:
        self.timeline_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg=self.cfg.get("timeline_overlay_pos"),
        )
        self.timeline_overlay.set_calibrating(not self.timeline_overlay.is_calibrating())
        self._refresh_ui()

    def trigger_test_timeline_overlay(self) -> None:
        self.timeline_overlay.configure(
            screen_index=int(self.cfg.get("pills_screen_index", 0)),
            pos_cfg=self.cfg.get("timeline_overlay_pos"),
        )
        self.timeline_overlay.trigger_sample(
            screen_index=int(self.cfg.get("pills_screen_index", 0))
        )

    def set_monster_cdn_portraits(self, enabled: bool) -> None:
        flag = bool(enabled)
        self.cfg["monster_cdn_portraits"] = flag
        save_config(self.cfg_path, self.cfg)
        set_monster_cdn_enabled(flag)
        self._on_monster_art_ready()

    def _on_monster_art_ready(self) -> None:
        """Repaint Bestiary/History/Combat widgets once an async official monster portrait lands."""
        if self._quitting_app:
            return
        dash = self.dashboard_window
        if dash is not None:
            for attr in ("history_view", "splits_view", "combat_view", "history_detail_view"):
                w = getattr(dash, attr, None)
                if w is None:
                    continue
                for sig_name in ("_last_hist_sig", "_render_sig", "_enemy_sig", "_autopsy_sig", "_bestiary_cache_key"):
                    if hasattr(w, sig_name):
                        setattr(w, sig_name, None)
        self._rendered_version = -1
        self._refresh_ui()

    def trigger_test_full_hud(self) -> None:
        """Launch a staggered 1-click showcase of all kxm overlays (Narrator, Pills, VFX, Timeline, XP)."""
        self.trigger_test_narration()
        for delay_ms, fn in (
            (140, self.trigger_test_pills),
            (280, self.trigger_test_timeline_overlay),
            (420, self.trigger_test_delta_overlay),
            (560, self.trigger_test_xp_banner),
            (720, self.trigger_test_class_vfx),
        ):
            QTimer.singleShot(delay_ms, lambda f=fn: (not self._quitting_app) and f())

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
                anim=str(self.cfg.get("narrator_popup_anim", "slide")),
            )
        if self._enable_audio and bool(self.cfg.get("narrator_voice_enabled", True)):
            play_voice_wav(
                beat.voice_path,
                fx_preset=str(self.cfg.get("narrator_voice_fx", "none")),
                volume=float(self.cfg.get("volume", 0.45)),
                priority=beat.priority,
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
        room_labels = [str(r.get("label", "")) for r in self.stopwatch.room_splits]
        if not isinstance(cur, dict) or cur.get("best_s") is None:
            recs[key] = {
                "kind": "dungeon",
                "label": label,
                "best_s": elapsed,
                "runs": 1,
                "best_rooms": rooms_s,
                "room_labels": room_labels,
            }
        else:
            cur["runs"] = int(cur.get("runs", 0)) + 1
            if elapsed < float(cur["best_s"]):
                cur["best_s"] = elapsed
                if rooms_s:
                    cur["best_rooms"] = rooms_s
                    cur["room_labels"] = room_labels
        if QApplication.platformName() != "offscreen" and self.stopwatch.running:
            self.stopwatch.pause()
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
            player_label(self.cfg, self.state.player_name) or tr("adventurer"),
            self.state.player_breed,
            eff_sex,
            custom_img,
            self.base_dir,
            dofus_key=dkey,
        )
        cb = QApplication.clipboard()
        if cb is not None and not card_pm.isNull():
            cb.setPixmap(card_pm)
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

    def copy_discord_summary(
        self,
        fight: FightStats | None = None,
        parent: QWidget | None = None,
        notify: bool = True,
    ) -> str:
        """Format a Discord-ready Markdown group summary and copy it to the system clipboard."""
        target = fight or self.state.active_or_last_fight
        if target is None:
            if notify:
                _notify(parent or self, tr("btn_copy_discord"), tr("png_no_fight"), icon_name="hourglass")
            return ""
        txt = format_discord_party_summary(
            target,
            local_name=str(self.state.player_name or ""),
            hide_name=bool(self.cfg.get("hide_player_name", False)),
            item_prices=self.cfg.get("item_prices"),
        )
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(txt)
        if notify:
            _notify(parent or self, tr("btn_copy_discord"), tr("discord_copied_msg"), icon_name="trophy")
        return txt

    def set_item_price(self, item_name: str, price: int) -> None:
        """Persist a manual estimated kamas unit price for a drop item."""
        key = str(item_name or "").strip().lower()
        if not key:
            return
        prices = self.cfg.setdefault("item_prices", {})
        if not isinstance(prices, dict):
            prices = {}
            self.cfg["item_prices"] = prices
        val = max(0, int(price))
        if val > 0:
            prices[key] = val
        else:
            prices.pop(key, None)
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def _default_activity_profiles(self) -> dict[str, dict[str, Any]]:
        return {
            "combat": {"preset": "combat_compact", "opacity": 0.94, "app_skin": "brakmar", "pills_enabled": True},
            "dungeon": {"preset": "dungeon_farm", "opacity": 0.92, "app_skin": "zinit", "pills_enabled": True},
            "farm": {"preset": "dungeon_farm", "opacity": 0.88, "app_skin": "amakna", "pills_enabled": True},
            "chill": {"preset": "full_panel", "opacity": 0.85, "app_skin": "bonta", "pills_enabled": False},
        }

    def save_activity_profile(self, profile_key: str, parent: QWidget | None = None) -> None:
        """Snapshot current panels, opacity, skin, and pills toggle into a named activity profile."""
        key = str(profile_key or "combat").strip().lower()
        profs = self.cfg.setdefault("activity_profiles", {})
        if not isinstance(profs, dict):
            profs = {}
            self.cfg["activity_profiles"] = profs
        profs[key] = {
            "panels": [dict(p) for p in (self.cfg.get("panels") or []) if isinstance(p, dict)],
            "show_main_window": bool(self.cfg.get("show_main_window", True)),
            "opacity": float(self.cfg.get("opacity", 0.9)),
            "app_skin": str(self.cfg.get("app_skin", "default")),
            "pills_enabled": bool(self.cfg.get("pills_enabled", True)),
        }
        self.cfg["active_activity_profile"] = key
        save_config(self.cfg_path, self.cfg)
        if parent is not None:
            _notify(parent, tr(f"prof_{key}") if has_key(f"prof_{key}") else key, tr("prof_saved_msg", name=tr(f"prof_{key}") if has_key(f"prof_{key}") else key), icon_name="collect")

    def apply_activity_profile(self, profile_key: str) -> None:
        """Apply a saved or built-in activity profile (layout, opacity, skin, and pills)."""
        key = str(profile_key or "combat").strip().lower()
        saved = (self.cfg.get("activity_profiles") or {}).get(key)
        spec = saved if isinstance(saved, dict) else self._default_activity_profiles().get(key)
        if not isinstance(spec, dict):
            return
        if "opacity" in spec:
            op = max(0.35, min(1.0, float(spec["opacity"])))
            self.cfg["opacity"] = op
            self._opacity = op
            for frame in (
                getattr(self, "card", None),
                getattr(getattr(self, "hub_window", None), "card", None),
                getattr(self.dashboard_window, "shell_frame", None) if self.dashboard_window else None,
                *(getattr(w, "card", None) for w in self.child_windows.values()),
            ):
                if frame is not None and hasattr(frame, "_opacity"):
                    frame._opacity = op
                    frame.update()
        if "app_skin" in spec:
            self.set_app_skin(str(spec["app_skin"]))
        if "pills_enabled" in spec:
            self.set_pills_enabled(bool(spec["pills_enabled"]))
        if isinstance(spec.get("panels"), list):
            self._close_all_panels(ensure_hub=False)
            for p_cfg in spec["panels"]:
                if isinstance(p_cfg, dict) and p_cfg.get("kind"):
                    self._spawn_panel(dict(p_cfg))
            self.cfg["show_main_window"] = bool(spec.get("show_main_window", False))
        elif spec.get("preset"):
            self._apply_preset(str(spec["preset"]))
        self.cfg["active_activity_profile"] = key
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def _export_backup_zip(self, parent: QWidget | None = None) -> Path | None:
        default_name = str(self.base_dir / f"krosmolens_backup_{time.strftime('%Y%m%d_%H%M')}.zip")
        out_path, _ = QFileDialog.getSaveFileName(
            parent or self, tr("tool_backup_zip"), default_name, "ZIP (*.zip)"
        )
        if not out_path:
            return None
        try:
            save_config(self.cfg_path, self.cfg)
            save_persisted_history(self.history_path, self.state)
            files = export_backup_zip(self.base_dir, Path(out_path))
            _notify(
                parent or self,
                tr("tool_backup_zip"),
                tr("backup_saved_msg", files=", ".join(files), path=out_path),
                icon_name="collect",
            )
            return Path(out_path)
        except Exception as exc:
            _notify(parent or self, tr("dialog_export_err"), str(exc), icon_name="bell", warning=True)
            return None

    def _import_backup_zip(self, parent: QWidget | None = None) -> list[str]:
        in_path, _ = QFileDialog.getOpenFileName(
            parent or self, tr("tool_restore_zip"), str(self.base_dir), "ZIP (*.zip)"
        )
        if not in_path:
            return []
        try:
            restored = import_backup_zip(Path(in_path), self.base_dir)
            self.cfg_path, self.cfg = ensure_defaults(self.base_dir)
            self.state.configure_state_rules(dict(self.cfg.get("state_rules", {})))
            self._sync_alert_config_to_state()
            self.state.load_history_store(load_persisted_history(self.history_path))
            self.set_app_skin(str(self.cfg.get("app_skin", "default")))
            self._rendered_version = -1
            self._refresh_ui()
            _notify(
                parent or self,
                tr("tool_restore_zip"),
                tr("backup_restored_msg", files=", ".join(restored)),
                icon_name="collect",
            )
            return restored
        except Exception as exc:
            _notify(parent or self, tr("dialog_export_err"), str(exc), icon_name="bell", warning=True)
            return []

    def _delete_record(self, key: str) -> None:
        recs = self.cfg.get("records")
        if isinstance(recs, dict) and key in recs:
            recs.pop(key, None)
            save_config(self.cfg_path, self.cfg)
            self._rendered_version = -1
            self._refresh_ui()

    @staticmethod
    def should_prompt_voice_lang_sync(new_ui_lang: str, current_voice_lang: str) -> bool:
        """Return True iff switching app UI to `new_ui_lang` has a different available narrator voice pack."""
        if not has_voice_pack_for(new_ui_lang):
            return False
        return normalize_voice_lang(new_ui_lang) != normalize_voice_lang(current_voice_lang)

    def set_narrator_voice_lang(self, lang: str) -> str:
        """Select narrator voice pack ('es' -> spanish, 'en' -> english) independently of UI language."""
        norm = normalize_voice_lang(lang)
        self.cfg["narrator_voice_lang"] = norm
        save_config(self.cfg_path, self.cfg)
        self.narrator.set_voice_lang(norm)
        self._rendered_version = -1
        self._refresh_ui()
        if self.dashboard_window is not None and hasattr(self.dashboard_window, "_sync_modes_page"):
            self.dashboard_window._sync_modes_page(force=True)
        return norm

    def _build_voice_sync_dialog(
        self, target_lang: str, cur_v: str, parent: QWidget | None = None
    ) -> WakfuDialog:
        """Build the themed confirmation dialog to sync narrator voice with the new UI language."""
        p_win = parent if (parent is not None and parent.isVisible()) else (
            self.dashboard_window if (self.dashboard_window is not None and self.dashboard_window.isVisible()) else self
        )
        dlg = WakfuDialog(p_win, tr("voice_sync_title"), icon_name="bell", on_top=True)
        dlg.setFixedWidth(420)
        target_lbl = tr(f"voice_lang_{target_lang}")
        cur_lbl = tr(f"voice_lang_{cur_v}")

        msg = QLabel(tr("voice_sync_body", target=target_lbl, current=cur_lbl))
        msg.setWordWrap(True)
        msg.setStyleSheet(
            "color: #f4efe2; font-size: 11px; background: transparent; border: none; padding: 4px 2px;"
        )
        dlg.body_layout.addWidget(msg)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_keep = QPushButton(tr("voice_sync_keep", current=cur_lbl))
        btn_keep.setFixedHeight(32)
        btn_keep.setCursor(Qt.PointingHandCursor)
        btn_keep.setStyleSheet(_WAKFU_PILL_OFF)
        btn_keep.clicked.connect(dlg.reject)

        btn_switch = QPushButton(tr("voice_sync_switch", target=target_lbl))
        btn_switch.setFixedHeight(32)
        btn_switch.setCursor(Qt.PointingHandCursor)
        btn_switch.setStyleSheet(_WAKFU_BTN_HERO_GOLD)
        btn_switch.clicked.connect(dlg.accept)

        btn_row.addWidget(btn_keep, 1)
        btn_row.addWidget(btn_switch, 1)
        dlg.body_layout.addLayout(btn_row)
        dlg._btn_keep = btn_keep
        dlg._btn_switch = btn_switch
        return dlg

    def _prompt_sync_narrator_voice(
        self, target_lang: str, parent: QWidget | None = None
    ) -> bool:
        """Ask the user (in a themed WakfuDialog) whether to switch narrator voice to match the new UI language."""
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return False
        cur_v = normalize_voice_lang(self.cfg.get("narrator_voice_lang"))
        if not self.should_prompt_voice_lang_sync(target_lang, cur_v):
            return False
        dlg = self._build_voice_sync_dialog(target_lang, cur_v, parent=parent)
        return dlg.exec_() == QDialog.Accepted

    def set_language(
        self,
        lang: str,
        prompt_voice: bool = False,
        parent: QWidget | None = None,
    ) -> None:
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
        self._refresh_tray_menu()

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

        if prompt_voice and self.should_prompt_voice_lang_sync(
            clean, str(self.cfg.get("narrator_voice_lang", ""))
        ):
            if self._prompt_sync_narrator_voice(clean, parent=parent):
                self.set_narrator_voice_lang(clean)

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
            self._last_delta_seq = self.state.floating_delta_seq
            self._last_xp_gain_seq = self.state.xp_gain_seq
            self._last_ko_vfx_seq = self.state.combat_event_seq
            self._last_class_vfx_seq = self.state.combat_event_seq
            self._active_beliade_dragon = ""
            self._beliade_belaura_pending = False
            self._active_beliade_dragon_by_actor.clear()
            self._beliade_belaura_pending_by_actor.clear()
            self.pill_hud.reset_tracking()
            self.history_view.close_detail()
            self._rendered_version = -1

        if self.state.in_fight and self.state.current_fight is not None:
            if not self.state.current_fight.placement_phase:
                self.stopwatch.on_combat_started()
            if self.state.current_fight is not self._last_active_fight_obj:
                self._last_active_fight_obj = self.state.current_fight
                self._beliade_belaura_pending = False
                self._beliade_belaura_pending_by_actor.clear()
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
                a_kind = "keyword"
                if self.state.chat_alerts:
                    top_a = self.state.chat_alerts[0]
                    r_low = top_a.reason.lower()
                    if r_low.startswith("friend:"):
                        a_kind = "friend"
                    elif top_a.reason == tr("alert_rare_drop_reason"):
                        a_kind = "rare_drop"
                    elif top_a.reason == tr("alert_farm_goal_reason"):
                        a_kind = "farm_goal"
                    elif "priv" in top_a.channel.lower() or "whisper" in top_a.channel.lower() or "mp" in top_a.channel.lower():
                        a_kind = "whisper"
                play_alert_sound(
                    a_kind,
                    volume=max(0.15, float(self.cfg.get("volume", 0.45)) * 0.6),
                )

        if self.state.friend_seq > self._last_friend_seq:
            self._last_friend_seq = self.state.friend_seq
            self._persist_known_friends()

        cur_drops_cnt = self.state.session.drops_count
        if cur_drops_cnt > self._last_drop_alert_total:
            self._last_drop_alert_total = cur_drops_cnt
            if bool(self.cfg.get("alert_on_rare_drop", True)) and self.state.session.recent_drops:
                qty, item_nm = self.state.session.recent_drops[0]
                rars = load_item_rarity(item_nm)
                if _passes_min_rarity(rars, "rare"):
                    self.state.push_custom_alert(
                        tr("sec_loot"),
                        "KrosmoLens",
                        f"{qty}x {item_display_name(item_nm)}",
                        tr("alert_rare_drop_reason"),
                    )

        fg = self.cfg.get("farm_goal")
        if bool(self.cfg.get("alert_on_farm_goal", True)) and isinstance(fg, dict):
            fg_item = str(fg.get("item") or "").strip()
            fg_target = int(fg.get("target") or 0)
            if fg_item and fg_target > 0:
                fg_q = fg_item.casefold()
                cur_qty = sum(
                    int(q)
                    for nm, q in self.state.session.drops_by_item.items()
                    if fg_q in item_display_name(nm).casefold() or fg_q in nm.casefold()
                )
                g_key = (fg_item, fg_target)
                if cur_qty >= fg_target and self._farm_goal_alerted_key != g_key:
                    self._farm_goal_alerted_key = g_key
                    self.state.push_custom_alert(
                        "Farm",
                        "KrosmoLens",
                        tr("alert_farm_goal_msg", cur=cur_qty, target=fg_target, item=fg_item),
                        tr("alert_farm_goal_reason"),
                    )
                elif cur_qty < fg_target and self._farm_goal_alerted_key == g_key:
                    self._farm_goal_alerted_key = None

        if self.state.state_expire_seq > self._last_state_expire_seq:
            self._last_state_expire_seq = self.state.state_expire_seq
            if self._enable_audio and bool(self.cfg.get("state_expire_sound", True)):
                play_state_expire_chime(
                    volume=max(0.14, float(self.cfg.get("volume", 0.45)) * 0.55)
                )

        if self.state.state_alert_seq > self._last_state_alert_seq:
            self._last_state_alert_seq = self.state.state_alert_seq
            sa = self.state.last_state_alert
            if isinstance(sa, dict):
                s_disp = state_display_name(str(sa.get("state", "")))
                t_disp = str(sa.get("target", ""))
                msg_txt = (
                    tr("state_alert_lvl_msg", state=s_disp, lvl=sa.get("level", 1), target=t_disp)
                    if sa.get("reason") == "level"
                    else tr("state_alert_rem_msg", state=s_disp, target=t_disp, rem=sa.get("remaining_turns", 1))
                )
                self.state.push_custom_alert("Estado", t_disp or "KrosmoLens", msg_txt, f"state:{sa.get('reason', 'alert')}")
                if self._enable_audio and bool(self.cfg.get("state_expire_sound", True)):
                    play_state_expire_chime(
                        volume=max(0.20, float(self.cfg.get("volume", 0.45)) * 0.72)
                    )
                if (
                    bool(sa.get("flash", True))
                    and bool(self.cfg.get("screen_flash_enabled", True))
                    and hasattr(self, "screen_vignette")
                ):
                    scr_idx = int(self.cfg.get("pills_screen_index", 0))
                    self.screen_vignette.flash(
                        "damage_taken" if not sa.get("is_player", True) else "heal",
                        screen_index=scr_idx,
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
            display_name=player_label(self.cfg, self.state.player_name),
        )
        for beat in beats:
            self._deliver_narration_beat(beat)

        focus_gated = bool(self.cfg.get("pills_only_when_wakfu_focused", False))
        hud_allowed = (not focus_gated) or _is_wakfu_or_krosmolens_foreground()

        if focus_gated and not hud_allowed:
            if self.narrator_toast.isVisible():
                self.narrator_toast.hide()
            if self.xp_banner.isVisible():
                self.xp_banner.hide()
            if self.delta_overlay.isVisible() and not self.delta_overlay.is_calibrating():
                self.delta_overlay.hide()
            if self.timeline_overlay.isVisible() and not self.timeline_overlay.is_calibrating():
                self.timeline_overlay.hide()
            if self.screen_vignette.isVisible():
                self.screen_vignette.stop()
            if self.class_vfx_overlay.isVisible():
                self.class_vfx_overlay.stop()

        if self.state.floating_delta_seq > self._last_delta_seq:
            prev_seq = self._last_delta_seq
            self._last_delta_seq = self.state.floating_delta_seq
            scr_idx = int(self.cfg.get("pills_screen_index", 0))
            delta_on = bool(self.cfg.get("delta_overlay_enabled", True)) and hud_allowed
            flash_on = bool(self.cfg.get("screen_flash_enabled", True)) and hud_allowed
            if delta_on:
                self.delta_overlay.configure(
                    screen_index=scr_idx,
                    pos_cfg=self.cfg.get("delta_overlay_pos"),
                )
            if delta_on or flash_on:
                for ev in self.state.floating_deltas:
                    if int(ev.get("seq", 0)) > prev_seq:
                        ev_kind = str(ev["kind"])
                        if delta_on:
                            self.delta_overlay.push_delta(
                                ev_kind,
                                int(ev["amount"]),
                                now_wall=now_m,
                                armor_dmg=int(ev.get("armor_dmg", 0)),
                                hp_dmg=int(ev.get("hp_dmg", 0)),
                            )
                        if flash_on:
                            self.screen_vignette.flash(
                                ev_kind,
                                screen_index=scr_idx,
                                amount=int(ev["amount"]),
                                armor_dmg=int(ev.get("armor_dmg", 0)),
                                hp_dmg=int(ev.get("hp_dmg", 0)),
                            )
                        if bool(self.cfg.get("class_vfx_enabled", True)) and hud_allowed:
                            cv_k = resolve_class_action_vfx(
                                self.state.player_breed,
                                ev_kind,
                                active_dragon=self._active_beliade_dragon,
                                hp_dmg=int(ev.get("hp_dmg", 0)),
                            )
                            if cv_k:
                                self.class_vfx_overlay.trigger(
                                    cv_k,
                                    screen_index=scr_idx,
                                    cooldown_s=1.8,
                                    now_wall=now_m,
                                )

        if self.state.combat_event_seq > self._last_ko_vfx_seq:
            prev_ko_seq = self._last_ko_vfx_seq
            self._last_ko_vfx_seq = self.state.combat_event_seq
            scr_idx = int(self.cfg.get("pills_screen_index", 0))
            vfx_on = bool(self.cfg.get("screen_flash_enabled", True)) and hud_allowed
            voice_on = self._enable_audio and bool(self.cfg.get("narrator_voice_enabled", True))
            if vfx_on or voice_on:
                active_f = self.state.current_fight or (
                    self.state.fight_history[-1] if self.state.fight_history else None
                )
                ko_targets: list[str] = []
                had_victory_ev = False
                for cev in self.state.combat_events:
                    if int(cev.get("seq", 0)) <= prev_ko_seq:
                        continue
                    ctype = cev.get("kind")
                    if ctype == "enemy_ko":
                        t_one = str(cev.get("target") or "").strip()
                        if t_one:
                            ko_targets.append(t_one)
                    elif ctype == "fight_end" and cev.get("victory"):
                        had_victory_ev = True
                        for fk in (cev.get("final_kos") or []):
                            t_f = str(fk or "").strip()
                            if t_f:
                                ko_targets.append(t_f)
                if ko_targets:
                    epic_hit: tuple[str, int | None] | None = None
                    normals: list[tuple[str, int | None]] = []
                    for tgt in ko_targets:
                        bid = active_f.enemy_breeds.get(tgt) if active_f is not None else None
                        disp_nm = monster_display_name(tgt, breed_id=bid) or tgt
                        if monster_ko_tier(breed_id=bid, name=tgt) == "epic":
                            epic_hit = (disp_nm, bid)
                        else:
                            normals.append((disp_nm, bid))
                    if epic_hit is not None:
                        if vfx_on:
                            self.screen_vignette.flash(
                                "ko_epic",
                                screen_index=scr_idx,
                                label=epic_hit[0],
                                breed_id=epic_hit[1],
                            )
                        if voice_on:
                            wav_p = self.narrator.resolve_kill_voice(is_boss=True)
                            if wav_p is not None:
                                play_voice_wav(
                                    wav_p,
                                    fx_preset=str(self.cfg.get("narrator_voice_fx", "none")),
                                    volume=float(self.cfg.get("volume", 0.45)),
                                    priority=-1,
                                )
                    elif normals:
                        if vfx_on:
                            self.screen_vignette.flash(
                                "ko_normal",
                                screen_index=scr_idx,
                                label=normals[-1][0],
                                breed_id=normals[-1][1],
                                ko_count=len(normals),
                            )
                        # Play alternating enemykill_01/02 for a single normal enemy kill unless superseded by first_blood/multikill/victory
                        pko = self.narrator._pending_ko
                        pending_special = bool(
                            pko is not None
                            and (pko.get("is_first_blood") or int(pko.get("streak_total", 1)) >= 3)
                        )
                        emitted_special = any(
                            b.category in {"first_blood", "multikill", "victory", "defeat"}
                            for b in beats
                        )
                        if (
                            voice_on
                            and len(normals) == 1
                            and not had_victory_ev
                            and not pending_special
                            and not emitted_special
                        ):
                            wav_p = self.narrator.resolve_kill_voice(is_boss=False)
                            if wav_p is not None:
                                play_voice_wav(
                                    wav_p,
                                    fx_preset=str(self.cfg.get("narrator_voice_fx", "none")),
                                    volume=float(self.cfg.get("volume", 0.45)),
                                    priority=0,
                                )

        if self.state.combat_event_seq > self._last_class_vfx_seq:
            prev_cv_seq = self._last_class_vfx_seq
            self._last_class_vfx_seq = self.state.combat_event_seq
            cls_vfx_on = bool(self.cfg.get("class_vfx_enabled", True)) and hud_allowed
            scr_idx = int(self.cfg.get("pills_screen_index", 0))
            cur_fight_vfx = self.state.current_fight or self.state.last_fight
            _pk_vfx, eff_sex_vfx, _ci_vfx = _get_player_art_prefs(
                self.cfg, self.state.player_name, self.state.player_sex
            )
            chosen_key: str | None = None
            chosen_cd = 2.4
            chosen_prio = 0
            chosen_actor_key = "__primary__"
            chosen_is_hero = False
            for cev in self.state.combat_events:
                if int(cev.get("seq", 0)) <= prev_cv_seq:
                    continue
                ckind = cev.get("kind")
                is_hero_ev = bool(cev.get("is_hero", False))
                ev_actor = str(
                    cev.get("actor") or ("" if is_hero_ev else (self.state.player_name or ""))
                ).strip()
                actor_key = ev_actor.lower() or "__primary__"
                raw_ev_breed = cev.get("breed_id")
                ev_breed: int | None = int(raw_ev_breed) if isinstance(raw_ev_breed, int) else None
                if ev_breed is None and ev_actor:
                    if cur_fight_vfx is not None and ev_actor in cur_fight_vfx.ally_breeds:
                        ev_breed = int(cur_fight_vfx.ally_breeds[ev_actor])
                    elif ev_actor in self.state.session.party_breeds:
                        ev_breed = int(self.state.session.party_breeds[ev_actor])
                    elif ev_actor in self.state.characters and self.state.characters[ev_actor].breed_id is not None:
                        ev_breed = int(self.state.characters[ev_actor].breed_id)
                if ev_breed is None and not is_hero_ev:
                    ev_breed = self.state.player_breed
                if is_hero_ev:
                    h_prof = self.state.characters.get(ev_actor)
                    _, ev_sex, _ = _get_player_art_prefs(
                        self.cfg, ev_actor, h_prof.sex if h_prof is not None else 0
                    )
                else:
                    ev_sex = eff_sex_vfx
                act_dragon = self._active_beliade_dragon_by_actor.get(
                    actor_key, "" if is_hero_ev else self._active_beliade_dragon
                )
                act_pending = self._beliade_belaura_pending_by_actor.get(
                    actor_key, False if is_hero_ev else self._beliade_belaura_pending
                )
                act_cycle = self._anutrof_drhell_cycle_by_actor.get(
                    actor_key, 0 if is_hero_ev else self._anutrof_drhell_cycle
                )
                if ckind == "player_state":
                    s_name = str(cev.get("name", ""))
                    if ev_breed is None:
                        inferred = infer_breed_from_state_text(s_name)
                        if inferred is not None:
                            ev_breed = inferred
                            if not is_hero_ev:
                                self.state.player_breed = inferred
                                self.state._active_profile.breed_id = inferred
                    vk, upd_dr = resolve_class_state_vfx(
                        ev_breed,
                        s_name,
                        is_aura=bool(cev.get("is_aura", False)),
                        delta=int(cev.get("delta", 0)),
                        active_dragon=act_dragon,
                        player_sex=ev_sex,
                        state_level=int(cev.get("level", 0)),
                        variant_cycle=act_cycle,
                    )
                    if upd_dr:
                        self._active_beliade_dragon_by_actor[actor_key] = upd_dr
                        if not is_hero_ev:
                            self._active_beliade_dragon = upd_dr
                        if bool(cev.get("is_aura", False)) and resolve_beliade_dragon_from_text(s_name):
                            self._beliade_belaura_pending_by_actor[actor_key] = True
                            if not is_hero_ev:
                                self._beliade_belaura_pending = True
                    elif vk and chosen_prio < 3:
                        chosen_key = vk
                        chosen_actor_key = actor_key
                        chosen_is_hero = is_hero_ev
                        chosen_cd = (
                            1.6
                            if vk.startswith(("zobal_", "sacro_"))
                            else (1.8 if vk.startswith(("uginak_", "anutrof_", "steamer_")) else 2.0)
                        )
                        chosen_prio = 3 if vk.startswith(("osamodas_dragon_", "zobal_", "sacro_", "uginak_", "anutrof_", "steamer_")) else 2
                elif ckind == "player_spell":
                    sp_name = str(cev.get("name", ""))
                    if ev_breed is None:
                        inferred = infer_breed_from_state_text(sp_name)
                        if inferred is not None:
                            ev_breed = inferred
                            if not is_hero_ev:
                                self.state.player_breed = inferred
                                self.state._active_profile.breed_id = inferred
                    vk = resolve_class_action_vfx(
                        ev_breed,
                        "player_spell",
                        active_dragon=act_dragon,
                        spell_name=sp_name,
                        player_sex=ev_sex,
                        variant_cycle=act_cycle,
                    )
                    if vk:
                        if vk.startswith("beliade_"):
                            self._beliade_belaura_pending_by_actor[actor_key] = False
                            if not is_hero_ev:
                                self._beliade_belaura_pending = False
                        sp_prio = 3 if vk.startswith(("beliade_", "osamodas_dragon_", "zobal_", "sacro_", "uginak_", "anutrof_", "steamer_")) else 2
                        if sp_prio >= chosen_prio:
                            chosen_key = vk
                            chosen_actor_key = actor_key
                            chosen_is_hero = is_hero_ev
                            chosen_cd = (
                                0.0
                                if vk.startswith("beliade_")
                                else (
                                    1.6
                                    if vk.startswith(("zobal_", "sacro_"))
                                    else (1.8 if (vk == "osamodas_jamajam" or vk.startswith(("uginak_", "anutrof_", "steamer_"))) else 2.2)
                                )
                            )
                            chosen_prio = sp_prio
                elif ckind == "turn_end" and bool(cev.get("is_owned", cev.get("is_local", True))):
                    if ev_breed == 20 and act_pending:
                        vk = resolve_class_action_vfx(
                            ev_breed,
                            "turn_end",
                            active_dragon=act_dragon,
                            player_sex=ev_sex,
                        )
                        self._beliade_belaura_pending_by_actor[actor_key] = False
                        if not is_hero_ev:
                            self._beliade_belaura_pending = False
                        if vk and chosen_prio < 3:
                            chosen_key = vk
                            chosen_actor_key = actor_key
                            chosen_is_hero = is_hero_ev
                            chosen_cd = 0.0
                            chosen_prio = 3
                elif ckind == "player_summon" and chosen_prio < 3:
                    vk = resolve_class_action_vfx(
                        ev_breed,
                        "player_summon",
                        active_dragon=act_dragon,
                        spell_name=str(cev.get("name", "")),
                        player_sex=ev_sex,
                    )
                    if vk:
                        chosen_key = vk
                        chosen_actor_key = actor_key
                        chosen_is_hero = is_hero_ev
                        chosen_cd = 1.8
                        chosen_prio = 2
                elif ckind == "enemy_ko" and chosen_prio < 2:
                    vk = resolve_class_action_vfx(
                        ev_breed,
                        "enemy_ko",
                        active_dragon=act_dragon,
                        player_sex=ev_sex,
                    )
                    if vk:
                        chosen_key = vk
                        chosen_actor_key = actor_key
                        chosen_is_hero = is_hero_ev
                        chosen_cd = 2.4
                        chosen_prio = 1
                elif ckind == "player_hit" and bool(cev.get("is_crit")) and chosen_prio == 0:
                    vk = resolve_class_action_vfx(
                        ev_breed,
                        "big_crit",
                        active_dragon=act_dragon,
                        element=str(cev.get("element", "")),
                        player_sex=ev_sex,
                    )
                    if vk:
                        chosen_key = vk
                        chosen_actor_key = actor_key
                        chosen_is_hero = is_hero_ev
                        chosen_cd = 3.0
                        chosen_prio = 1
            if cls_vfx_on and chosen_key:
                fired = self.class_vfx_overlay.trigger(
                    chosen_key,
                    screen_index=scr_idx,
                    cooldown_s=chosen_cd,
                    now_wall=now_m,
                )
                if fired and chosen_key.startswith("anutrof_"):
                    nxt_c = (
                        self._anutrof_drhell_cycle_by_actor.get(
                            chosen_actor_key, 0 if chosen_is_hero else self._anutrof_drhell_cycle
                        )
                        + 1
                    ) % 5
                    self._anutrof_drhell_cycle_by_actor[chosen_actor_key] = nxt_c
                    if not chosen_is_hero:
                        self._anutrof_drhell_cycle = nxt_c

        if self.state.xp_gain_seq > self._last_xp_gain_seq:
            self._last_xp_gain_seq = self.state.xp_gain_seq
            xp_ev = self.state.last_xp_event
            if (
                xp_ev is not None
                and bool(self.cfg.get("xp_banner_enabled", True))
                and hud_allowed
            ):
                xp_gained = int(xp_ev.get("xp", 0))
                xp_source = str(xp_ev.get("source", ""))
                eta = self.state.level_up_eta(
                    now_m, recent_xp_hint=xp_gained, xp_source_hint=xp_source
                )
                is_rift_ev = (xp_source == "rift") or (
                    xp_source != "quest" and eta.get("mode") == "rift"
                )
                self.xp_banner.show_xp_gain(
                    xp_gained=xp_gained,
                    levels=int(xp_ev.get("levels", 0)),
                    prev_pct=float(xp_ev.get("prev_pct", 0.0)),
                    new_pct=float(xp_ev.get("new_pct", 0.0)),
                    eta_fights=eta.get("rifts_left") if is_rift_ev else eta.get("normal_fights_left"),
                    eta_minutes=eta.get("rift_mins_left") if is_rift_ev else eta.get("normal_mins_left"),
                    xp_to_next=int(xp_ev.get("xp_to_next", 0)),
                    screen_index=int(self.cfg.get("pills_screen_index", 0)),
                    is_rift=is_rift_ev,
                    rift_waves=int(xp_ev.get("rift_waves", 0)),
                    alt_normal_fights=eta.get("normal_fights_left") if is_rift_ev else None,
                )

        self._sync_pill_hud(now_m)
        if hasattr(self, "timeline_overlay"):
            self.timeline_overlay.update_from_fight(
                self.state.current_fight,
                in_fight=bool(self.state.in_fight),
                enabled=bool(self.cfg.get("timeline_overlay_enabled", True)),
                hud_allowed=hud_allowed,
                now_wall=now_m,
            )
            if self.timeline_overlay.isVisible() and not self.timeline_overlay.is_calibrating():
                self.timeline_overlay.set_hover_faded(
                    self.timeline_overlay.frameGeometry().contains(QCursor.pos())
                )

        # Refresh heavy Dashboard/Overlay UI immediately on phase transitions, yielding slightly mid-fight during active fullscreen VFX
        vfx_anim_busy = (
            self.screen_vignette._anim_timer.isActive()
            or self.narrator_toast._anim_timer.isActive()
            or self.class_vfx_overlay._anim_timer.isActive()
        )
        phase_sig = (
            bool(self.state.in_fight),
            bool(self.state.current_fight.placement_phase) if self.state.current_fight is not None else False,
            len(self.state.fight_history),
        )
        phase_changed = phase_sig != getattr(self, "_last_ui_phase_sig", None)
        ui_gap = now_m - self._last_ui_refresh_wall
        if (
            phase_changed
            or (self.state.version != self._rendered_version and (not vfx_anim_busy or ui_gap >= 0.20))
            or ui_gap >= 0.30
        ):
            self._last_ui_phase_sig = phase_sig
            self._last_ui_refresh_wall = now_m
            self._refresh_ui()
            self._refresh_hud_shortcut_pills(now_m)

    def _refresh_ui(self) -> None:
        fight = self.state.active_or_last_fight
        in_placement = bool(
            self.state.in_fight
            and self.state.current_fight is not None
            and self.state.current_fight.placement_phase
        )
        overlay_vis = bool(self.isVisible())
        if overlay_vis:
            self._update_header_status(self.state.in_fight, placement=in_placement)
            hdr_name = player_label(self.cfg, self.state.player_name) or (
                tr("char_switch_pending") if self.state.awaiting_character else tr("waiting_log")
            )
            if self.header_title_lbl.text() != hdr_name:
                self.header_title_lbl.setText(hdr_name)

            if self._unread_alerts != self._last_unread_alerts_rendered:
                self._last_unread_alerts_rendered = self._unread_alerts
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
        recs = self.cfg.get("records", {})
        ses = self.state.session
        rebuild_lists = self.state.version != self._rendered_version
        self.timer_strip.update_timers(
            self.state,
            self.stopwatch,
            now_wall,
            records=recs,
            last_pb_fight_num=self._last_pb_fight_num,
        )

        if overlay_vis:
            self.char_banner.update_state(self.state, now_wall)
            self.mini_banner.update_state(self.state, now_wall)

            glb = self.state.global_session_summary(now_wall)
            self.combat_detail.update_fight(
                fight, self.state.session, rebuild_lists, now_wall,
                hide_name=bool(self.cfg.get("hide_player_name")),
            )
            self.session_view.update_session(
                self.state.session, rebuild_lists, now_wall, fight_history=self.state.fight_history
            )
            self.global_session_view.update_global(self.state, now_wall, rebuild=rebuild_lists)
            self.loot_view.update_loot(
                fight,
                self.state.session,
                glb,
                rebuild=rebuild_lists,
                farm_goal=self.cfg.get("farm_goal"),
                item_prices=self.cfg.get("item_prices"),
            )
            self.party_view.update_party(
                fight,
                self.state.session,
                now_wall,
                rebuild=rebuild_lists,
                history=self.state.fight_history,
                local_name=str(self.state.player_name or ""),
                only_self=bool(self.cfg.get("states_only_self", False)),
                hide_name=bool(self.cfg.get("hide_player_name")),
            )
            self.splits_view.update_splits(
                self.state,
                recs,
                self.stopwatch,
                now_wall,
                last_pb_fight_num=self._last_pb_fight_num,
                rebuild=rebuild_lists,
            )
            self.history_view.update_history(
                self.state, rebuild_lists, now_wall,
                hide_name=bool(self.cfg.get("hide_player_name")),
            )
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
                    f'{_format_damage_html(fmt_compact(fight.damage_dealt), _single_element_or_empty(fight.by_element), show_light_badge=False)} '
                    f'<span style="color:#35a7d8;">({fmt_int(fight.dps(now_wall))}/s)</span>'
                )
            else:
                d_txt = fmt_stopwatch(self.stopwatch.elapsed(now_wall), include_hours=True)
                self.module_cards["timer"].set_preview(f'<span style="color:#e5c86b;">🏰 {d_txt}</span>')
                if fight is not None:
                    self.module_cards["combat"].set_preview(
                        f'{html.escape(tr("last_word"))}: {_format_damage_html(fmt_compact(fight.damage_dealt), _single_element_or_empty(fight.by_element), show_light_badge=False)}'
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

        if overlay_vis and self._transparent_mode and rebuild_lists:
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

        if hasattr(self, "hub_window") and self.hub_window.isVisible():
            self.hub_window.refresh()
        if hasattr(self, "orb_window") and self.orb_window.isVisible():
            self.orb_window.update()
        if self.dashboard_window is not None and self.dashboard_window.isVisible():
            self.dashboard_window.refresh(rebuild_lists, now_wall, defer_hidden_tabs=True)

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
                    _single_element_or_empty(fight.by_element),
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
                        _single_element_or_empty(fight.by_element),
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

    def _sync_alert_config_to_state(self) -> None:
        self.state.configure_alerts(
            list(self.cfg.get("alert_keywords", [])),
            bool(self.cfg.get("alert_on_private", True)),
            friend_watchlist=list(self.cfg.get("friend_watchlist", [])),
            excludes=list(self.cfg.get("alert_excludes", [])),
            channels=list(self.cfg.get("alert_channels", [])),
            cooldown_s=float(self.cfg.get("alert_cooldown_s", 30) or 0),
            muted_senders=list(self.cfg.get("muted_alert_senders", [])),
        )

    def _persist_known_friends(self) -> None:
        known = dict(self.cfg.get("known_friends") or {})
        changed = False
        for nm, (_st, clk, meta) in self.state.friend_presence.items():
            prev = known.get(nm)
            entry = {"last_seen": str(clk or ""), "meta": str(meta or "")}
            if prev != entry:
                known[nm] = entry
                changed = True
        if changed:
            self.cfg["known_friends"] = known
            save_config(self.cfg_path, self.cfg)

    def _open_alert_config(self) -> None:
        dlg = AlertConfigDialog(self, self.cfg)
        if dlg.exec_() == QDialog.Accepted:
            save_config(self.cfg_path, self.cfg)
            self._sync_alert_config_to_state()
            self._rendered_version = -1
            self._refresh_ui()

    def _pick_wakfu_dir(self, parent: QWidget | None = None) -> None:
        """Let the user choose a custom Wakfu installation folder (Steam/other drive)."""
        cur = discover_wakfu_contents_dir()
        start_dir = str(cur.parent if cur.is_dir() else Path.home())
        chosen = QFileDialog.getExistingDirectory(
            parent or self, tr("wakfu_dir_picker_title"), start_dir
        )
        if not chosen:
            return
        norm = _normalize_wakfu_contents(Path(chosen))
        if norm is None:
            _notify(
                parent or self,
                tr("wakfu_dir_picker_title"),
                tr("wakfu_dir_invalid", path=chosen),
                icon_name="bell",
                warning=True,
            )
            return
        self.cfg["wakfu_dir"] = str(norm)
        save_config(self.cfg_path, self.cfg)
        set_wakfu_dir(norm)
        self._rendered_version = -1
        self._refresh_ui()
        _notify(
            parent or self,
            tr("wakfu_dir_picker_title"),
            tr("wakfu_dir_saved", path=str(norm)),
        )

    def _maybe_show_post_update_notes(self) -> None:
        """Show the themed What's New dialog once right after updating to a newer version."""
        from ui_common import _ReleaseNotesWorker, _parse_semver

        host = (
            self.dashboard_window
            if (self.dashboard_window is not None and self.dashboard_window.isVisible())
            else (self if self.isVisible() else None)
        )
        pending = self.cfg.get("pending_changelog")
        last_seen = str(self.cfg.get("last_seen_version") or "").strip()

        if isinstance(pending, dict):
            p_ver = str(pending.get("version") or "").strip()
            if p_ver and _parse_semver(p_ver) == _parse_semver(APP_VERSION):
                tag = str(pending.get("tag") or f"v{APP_VERSION}").strip()
                notes = str(pending.get("notes") or "").strip()
                url = str(pending.get("url") or "").strip()
                prev_v = str(pending.get("prev_version") or last_seen or "").strip()
                already_acc = bool(pending.get("accumulated", False))
                self.cfg.pop("pending_changelog", None)
                self.cfg["last_seen_version"] = APP_VERSION
                save_config(self.cfg_path, self.cfg)
                if (not already_acc) and prev_v and _parse_semver(APP_VERSION) > _parse_semver(prev_v):
                    worker = _ReleaseNotesWorker(
                        APP_VERSION,
                        self,
                        prev_version=prev_v,
                        fallback_notes=notes,
                        fallback_url=url,
                    )

                    def _on_pending_notes(r_tag: str, r_body: str, r_url: str) -> None:
                        if self._quitting_app:
                            return
                        cur_host = (
                            self.dashboard_window
                            if (self.dashboard_window is not None and self.dashboard_window.isVisible())
                            else (self if self.isVisible() else None)
                        )
                        WhatsNewDialog(
                            r_tag or tag,
                            r_body or notes,
                            html_url=r_url or url,
                            parent=cur_host,
                            prev_version=prev_v,
                        ).exec_()

                    worker.finished_notes.connect(_on_pending_notes)
                    self._notes_worker = worker
                    worker.start()
                    return
                WhatsNewDialog(
                    tag, notes, html_url=url, parent=host, prev_version=prev_v
                ).exec_()
                return
            self.cfg.pop("pending_changelog", None)
            save_config(self.cfg_path, self.cfg)

        if last_seen and _parse_semver(APP_VERSION) > _parse_semver(last_seen):
            self.cfg["last_seen_version"] = APP_VERSION
            save_config(self.cfg_path, self.cfg)
            worker = _ReleaseNotesWorker(APP_VERSION, self, prev_version=last_seen)

            def _on_notes(tag: str, body: str, url: str) -> None:
                if self._quitting_app:
                    return
                cur_host = (
                    self.dashboard_window
                    if (self.dashboard_window is not None and self.dashboard_window.isVisible())
                    else (self if self.isVisible() else None)
                )
                WhatsNewDialog(
                    tag, body, html_url=url, parent=cur_host, prev_version=last_seen
                ).exec_()

            worker.finished_notes.connect(_on_notes)
            self._notes_worker = worker
            worker.start()
            return

        if last_seen != APP_VERSION:
            self.cfg["last_seen_version"] = APP_VERSION
            save_config(self.cfg_path, self.cfg)

    def check_for_updates(self, parent: QWidget | None = None, silent: bool = False) -> None:
        """Query GitHub Releases; when silent=True, only notifies if a newer version is available."""
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        host = parent if (parent is not None and parent.isVisible()) else (self if self.isVisible() else None)
        worker = _UpdateCheckWorker(self)

        def _on_done(status: str, info: str, url: str) -> None:
            if self._quitting_app:
                return
            if status == "update":
                from ui_common import apply_windows_self_update

                notes = str(getattr(worker, "release_notes", "") or "").strip()

                def _apply_and_restart(new_exe: Path) -> None:
                    self.cfg["pending_changelog"] = {
                        "version": str(info).lstrip("vV").strip(),
                        "prev_version": APP_VERSION,
                        "accumulated": True,
                        "tag": info,
                        "notes": notes,
                        "url": url,
                    }
                    save_config(self.cfg_path, self.cfg)
                    if apply_windows_self_update(new_exe, Path(sys.executable)):
                        self.quit_app()

                dlg = UpdateAvailableDialog(
                    latest_tag=info,
                    current_version=APP_VERSION,
                    html_url=url,
                    asset_url=getattr(worker, "asset_url", ""),
                    release_notes=notes,
                    on_ready_to_restart=_apply_and_restart,
                    parent=host,
                )
                dlg.exec_()
            elif silent:
                return
            elif status == "ok":
                _notify(
                    host,
                    tr("update_title"),
                    tr("update_up_to_date", current=APP_VERSION),
                )
            else:
                _notify(
                    host,
                    tr("update_title"),
                    tr("update_check_err", err=info),
                    icon_name="bell",
                    warning=True,
                )

        worker.finished_check.connect(_on_done)
        self._update_worker = worker
        worker.start()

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
        """Add a friend character or account nickname to the passive login alert watchlist and persist it."""
        clean = str(name or "").strip()
        if not clean:
            return
        cur = [str(f).strip() for f in self.cfg.get("friend_watchlist", []) if str(f).strip()]
        if clean.lower() not in {c.lower() for c in cur}:
            cur.append(clean)
        self.cfg["friend_watchlist"] = cur
        if clean not in self.state.friend_presence:
            self.state.friend_presence[clean] = ("offline", "", "")
            self.state.friend_seq += 1
        self._persist_known_friends()
        save_config(self.cfg_path, self.cfg)
        self._sync_alert_config_to_state()
        self._rendered_version = -1
        self._refresh_ui()

    def remove_known_friend(self, name: str) -> None:
        """Remove a friend from persisted known_friends and friend_presence."""
        clean = str(name or "").strip()
        if not clean:
            return
        known = dict(self.cfg.get("known_friends") or {})
        known.pop(clean, None)
        self.cfg["known_friends"] = known
        self.state.friend_presence.pop(clean, None)
        self.state.friend_seq += 1
        save_config(self.cfg_path, self.cfg)
        self._rendered_version = -1
        self._refresh_ui()

    def mute_alert_sender(self, sender: str) -> None:
        """Mute chat alerts from a specific player."""
        clean = str(sender or "").strip().lower()
        if not clean:
            return
        muted = [str(m).strip().lower() for m in self.cfg.get("muted_alert_senders", []) if str(m).strip()]
        if clean not in muted:
            muted.append(clean)
        self.cfg["muted_alert_senders"] = muted
        save_config(self.cfg_path, self.cfg)
        self._sync_alert_config_to_state()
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
            has_alert = bool(res.get("alert_level") or res.get("alert_remaining"))
            if res.get("mode") == "auto" and not has_alert:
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
                self.set_language(dlg.selected_lang, prompt_voice=False)
                if has_voice_pack_for(dlg.selected_lang):
                    self.set_narrator_voice_lang(dlg.selected_lang)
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
        if sys.platform == "win32":
            try:
                for hk_id in (1, 2, 3, 4, 5):
                    ctypes.windll.user32.UnregisterHotKey(None, hk_id)
                app = QApplication.instance()
                if self._hotkey_filter is not None and app is not None:
                    app.removeNativeEventFilter(self._hotkey_filter)
            except Exception:
                pass
        for pill in getattr(self, "_hud_pills", {}).values():
            pill.close()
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
        if hasattr(self, "delta_overlay"):
            self.delta_overlay.close()
        if hasattr(self, "screen_vignette"):
            self.screen_vignette.close()
        if hasattr(self, "class_vfx_overlay"):
            self.class_vfx_overlay.close()
        if hasattr(self, "xp_banner"):
            self.xp_banner.close()
        if hasattr(self, "timeline_overlay"):
            self.timeline_overlay.close()
        for win in list(self.child_windows.values()):
            win._closing_app = True
            win.close()
        self.child_windows.clear()
        if self._tray_icon is not None:
            self._tray_icon.hide()
            self._tray_icon = None
        if hasattr(self, "_monster_art_listener"):
            unregister_monster_art_listener(self._monster_art_listener)
        close_jar_caches()
        super().closeEvent(event)


class _SingleInstanceGuard:
    """Prevent duplicate KrosmoLens instances via Qt local socket IPC."""

    def __init__(self, server_name: str = "KrosmoLens.SingleInstance.v1") -> None:
        self._name = server_name
        self._server: Any = None
        self._callback: Callable[[], None] | None = None

    def set_callback(self, callback: Callable[[], None]) -> None:
        self._callback = callback

    def try_acquire(self) -> bool:
        if QLocalServer is None or QLocalSocket is None:
            return True
        sock = QLocalSocket()
        sock.connectToServer(self._name)
        if sock.waitForConnected(200):
            try:
                sock.write(b"SHOW\n")
                sock.waitForBytesWritten(200)
                sock.disconnectFromServer()
            except Exception:
                pass
            return False
        QLocalServer.removeServer(self._name)
        srv = QLocalServer()
        if not srv.listen(self._name):
            return True
        srv.newConnection.connect(self._on_connection)
        self._server = srv
        return True

    def _on_connection(self) -> None:
        if self._server is None:
            return
        while self._server.hasPendingConnections():
            conn = self._server.nextPendingConnection()
            if conn is not None:
                conn.waitForReadyRead(100)
                conn.close()
                conn.deleteLater()
        if self._callback is not None:
            self._callback()

    def close(self) -> None:
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass
            self._server = None


def _rotate_crash_log(path: Path, max_bytes: int = 512 * 1024) -> None:
    """Keep crash log size bounded by rotating oversized logs to .log.old."""
    try:
        if path.is_file() and path.stat().st_size > max_bytes:
            os.replace(path, path.with_name(path.name + ".old"))
    except OSError:
        pass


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
        _rotate_crash_log(crash_log_path)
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
    guard = _SingleInstanceGuard()
    if not guard.try_acquire():
        return 0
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
    guard.set_callback(win.bring_to_front)
    win.launch(window_mode=mode_override)
    QTimer.singleShot(250, win.run_first_launch_onboarding)
    try:
        return app.exec_()
    finally:
        guard.close()


if __name__ == "__main__":
    raise SystemExit(main())
