"""Floating HUD pill cards, narrator toast, and ticker widgets for KrosmoLens."""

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
    _make_stat_pair,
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
    _WakfuHeaderBar,
    _WakfuShellFrame,
    DungeonStopwatch,
)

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


