"""Floating HUD pill cards, narrator toast, and ticker widgets for KrosmoLens."""

from __future__ import annotations

import ctypes
import faulthandler
import html
import json
import math
import os
import random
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
    QSize,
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
    VALID_ANIMS: tuple[str, ...] = ("slide", "impact", "fade", "side_sweep", "none")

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
        self._target_geom: QRect = QRect()
        self._last_pos: str = "top"
        self._anim_style: str = "slide"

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
        self._fade_anim.valueChanged.connect(self._on_anim_step)
        self._fade_anim.finished.connect(self._on_fade_finished)
        self._fading_out = False

        self._glint_t: float = -1.0
        self._glint_anim = QVariantAnimation(self)
        self._glint_anim.setDuration(460)
        self._glint_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._glint_anim.valueChanged.connect(self._on_glint)

    def _on_glint(self, val: Any) -> None:
        self._glint_t = float(val)
        self.update()

    def _on_anim_step(self, val: Any) -> None:
        u = float(val)
        op = max(0.0, min(0.97, 0.97 * u))
        self.setWindowOpacity(op)
        if self._target_geom.isEmpty():
            return
        style = self._anim_style
        if style == "fade" or style == "none":
            self.move(self._target_geom.topLeft())
        elif style == "side_sweep":
            sign = 1 if self._last_pos == "top_right" else -1
            dx = int(round(sign * 145 * (1.0 - u)))
            self.move(self._target_geom.x() + dx, self._target_geom.y())
        elif style == "impact":
            sign_y = 1 if self._last_pos == "bottom" else -1
            dy = int(round(sign_y * 28 * (1.0 - u)))
            self.move(self._target_geom.x(), self._target_geom.y() + dy)
        else:  # "slide"
            sign_y = 1 if self._last_pos == "bottom" else -1
            dy = int(round(sign_y * 42 * (1.0 - u)))
            self.move(self._target_geom.x(), self._target_geom.y() + dy)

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
        self._last_pos = pos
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
        self._target_geom = geom
        self.setGeometry(geom)
        return geom

    def show_beat(
        self,
        beat: NarrationBeat,
        screen_index: int = 0,
        position: str = "top",
        screen_rects_override: list[QRect] | None = None,
        anim: str = "slide",
    ) -> None:
        """Display an ornate Wakfu narration banner on the target monitor without stealing focus."""
        self._last_beat = beat
        self._accent = beat.accent
        norm_anim = str(anim or "slide").strip().lower()
        self._anim_style = norm_anim if norm_anim in self.VALID_ANIMS else "slide"
        self._apply_medallion_icon(beat.icon_name or "sword", beat.accent)
        self.subtitle_lbl.setText(beat.subtitle_html or html.escape(beat.subtitle))

        self.position_on_screen(screen_index, position, screen_rects_override)
        self._fading_out = False
        self._fade_anim.stop()
        if not _animations_enabled() or self._anim_style == "none":
            self.setWindowOpacity(0.97)
            self.show()
            self.raise_()
        else:
            dur = {"slide": 220, "impact": 280, "fade": 200, "side_sweep": 240}.get(self._anim_style, 220)
            curve = QEasingCurve.OutBack if self._anim_style == "impact" else QEasingCurve.OutCubic
            self._fade_anim.setEasingCurve(curve)
            self._fade_anim.setDuration(dur)
            self._on_anim_step(0.0)
            self.show()
            self.raise_()
            self._fade_anim.setStartValue(0.0)
            self._fade_anim.setEndValue(1.0)
            self._fade_anim.start()
            if self._anim_style in ("slide", "impact", "side_sweep"):
                self._glint_anim.stop()
                self._glint_anim.setStartValue(0.0)
                self._glint_anim.setEndValue(1.0)
                self._glint_anim.start()
        self.update()
        self._hide_timer.start(self.HOLD_MS)

    def _begin_fade_out(self) -> None:
        if not self.isVisible():
            return
        if not _animations_enabled() or self._anim_style == "none":
            self.hide()
            return
        self._fading_out = True
        self._fade_anim.stop()
        self._fade_anim.setEasingCurve(QEasingCurve.InCubic)
        self._fade_anim.setDuration(260)
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.start()

    def _on_fade_finished(self) -> None:
        if self._fading_out:
            self._fading_out = False
            self.hide()
            if not self._target_geom.isEmpty():
                self.move(self._target_geom.topLeft())

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        outer = QRectF(4.0, 5.0, max(1.0, w - 8.0), max(1.0, h - 10.0))

        # 1. Signature Smash Bros. Ultimate x Wakfu chamfered announcement silhouette
        cut = 13.0
        plaque = QPainterPath()
        plaque.moveTo(outer.left(), outer.top())
        plaque.lineTo(outer.right() - cut, outer.top())
        plaque.lineTo(outer.right(), outer.top() + cut)
        plaque.lineTo(outer.right(), outer.bottom())
        plaque.lineTo(outer.left() + cut, outer.bottom())
        plaque.lineTo(outer.left(), outer.bottom() - cut)
        plaque.closeSubpath()

        # Crisp drop shadow
        p.save()
        p.translate(0.0, 2.5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 115))
        p.drawPath(plaque)
        p.restore()

        p.save()
        p.setClipPath(plaque)

        # Deep obsidian Smash backdrop gradient
        bg = QLinearGradient(outer.left(), outer.top(), outer.right(), outer.bottom())
        bg.setColorAt(0.0, QColor(32, 38, 52, 248))
        bg.setColorAt(0.55, QColor(20, 24, 33, 250))
        bg.setColorAt(1.0, QColor(12, 15, 22, 252))
        p.fillPath(plaque, bg)

        acc = QColor(self._accent)
        # Energetic Smash diagonal speed-slash bands
        p.setPen(Qt.NoPen)
        for x_frac, width_px, alpha_s, col_s in (
            (0.24, 52.0, 26, acc),
            (0.36, 14.0, 36, QColor("#fae492")),
            (0.74, 58.0, 18, acc),
            (0.84, 10.0, 24, QColor("#fae492")),
        ):
            sl = QPainterPath()
            x0 = outer.left() + outer.width() * x_frac
            sl.moveTo(x0, outer.top())
            sl.lineTo(x0 + width_px, outer.top())
            sl.lineTo(x0 + width_px - outer.height() * 0.62, outer.bottom())
            sl.lineTo(x0 - outer.height() * 0.62, outer.bottom())
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

        # Bold slanted left Smash emblem slash
        left_sl = QPainterPath()
        left_sl.moveTo(outer.left(), outer.top())
        left_sl.lineTo(outer.left() + 16.0, outer.top())
        left_sl.lineTo(outer.left() + 6.0, outer.bottom())
        left_sl.lineTo(outer.left(), outer.bottom())
        left_sl.closeSubpath()
        lg = QLinearGradient(0, outer.top(), 0, outer.bottom())
        lg.setColorAt(0.0, QColor("#fff2b4"))
        lg.setColorAt(0.45, acc)
        lg.setColorAt(1.0, acc.darker(125))
        p.fillPath(left_sl, lg)

        # Left medallion radiant event aura
        aura = QRadialGradient(42.0, h * 0.5, 138.0)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 105))
        aura.setColorAt(0.55, QColor(acc.red(), acc.green(), acc.blue(), 28))
        aura.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillPath(plaque, aura)

        # Animated diagonal entrance glint sweep
        if 0.0 <= self._glint_t < 1.0:
            sx = -50.0 + (w + 100.0) * self._glint_t
            gl = QLinearGradient(sx - 38.0, 0.0, sx + 38.0, h)
            gl.setColorAt(0.0, QColor(255, 255, 255, 0))
            gl.setColorAt(0.5, QColor(255, 248, 220, 74))
            gl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(outer, gl)

        # Top specular sheen
        top_sheen = QLinearGradient(0, outer.top(), 0, outer.top() + 18.0)
        top_sheen.setColorAt(0.0, QColor(255, 246, 214, 52))
        top_sheen.setColorAt(1.0, QColor(255, 246, 214, 0))
        p.fillRect(QRectF(outer.left(), outer.top(), outer.width(), 18.0), top_sheen)
        p.restore()

        # 2. Outer metallic dual-tone Smash border
        p.setBrush(Qt.NoBrush)
        frame_grad = QLinearGradient(outer.left(), outer.top(), outer.right(), outer.bottom())
        frame_grad.setColorAt(0.0, QColor("#fff2b4"))
        frame_grad.setColorAt(0.45, acc)
        frame_grad.setColorAt(1.0, QColor(246, 220, 126, 210))
        p.setPen(QPen(frame_grad, 1.9))
        p.drawPath(plaque)

        # 3. Top & bottom centered diamond emblem crests
        cx = w * 0.5
        for cy, sz in ((outer.top(), 5.0), (outer.bottom(), 4.2)):
            gem = QPainterPath()
            gem.moveTo(cx, cy - sz)
            gem.lineTo(cx + sz * 1.4, cy)
            gem.lineTo(cx, cy + sz)
            gem.lineTo(cx - sz * 1.4, cy)
            gem.closeSubpath()
            p.setBrush(acc)
            p.setPen(QPen(QColor("#fff6d0"), 1.1))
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

    The log never records the rolled rarity of multi-rarity gear, so filters only pass
    items GUARANTEED to be at least Rare (min >= 2) or Mythic (min >= 3).
    """
    if min_rarity == "rare":
        return bool(rars) and min(rars) >= 2
    if min_rarity == "mythic":
        return bool(rars) and min(rars) >= 3
    return True


def _is_vip_rarity(rars: tuple[int, ...]) -> bool:
    """Return True ONLY when the item is 100% unambiguously Mythic (3) or higher.

    Multi-rarity gear (e.g. Normal..Legendary under the same name) never triggers
    false VIP chimes or golden hype.
    """
    return len(rars) == 1 and rars[0] >= 3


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
        self._glint_t = 1.0
        self.setFixedWidth(self.CARD_WIDTH)

    def set_glint_t(self, t: float) -> None:
        self._glint_t = max(0.0, min(1.0, float(t)))
        self.update()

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
        rect = QRectF(1.0, 1.0, max(1.0, w - 2.0), max(1.0, h - 2.0))
        cut = 11.0
        path = QPainterPath()
        if self._flip_x:
            # Right-edge pill: chamfered top-left & bottom-right (pointing inward left)
            path.moveTo(rect.right(), rect.top())
            path.lineTo(rect.left() + cut, rect.top())
            path.lineTo(rect.left(), rect.top() + cut)
            path.lineTo(rect.left(), rect.bottom())
            path.lineTo(rect.right() - cut, rect.bottom())
            path.lineTo(rect.right(), rect.bottom() - cut)
        else:
            # Left-edge pill: chamfered top-right & bottom-left (pointing inward right)
            path.moveTo(rect.left(), rect.top())
            path.lineTo(rect.right() - cut, rect.top())
            path.lineTo(rect.right(), rect.top() + cut)
            path.lineTo(rect.right(), rect.bottom())
            path.lineTo(rect.left() + cut, rect.bottom())
            path.lineTo(rect.left(), rect.bottom() - cut)
        path.closeSubpath()

        p.save()
        p.setClipPath(path)
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor(30, 36, 48, 250))
        bg.setColorAt(0.55, QColor(19, 23, 32, 248))
        bg.setColorAt(1.0, QColor(13, 16, 23, 248))
        p.fillPath(path, bg)

        acc = QColor(self._accent)
        # Signature Smash diagonal speed-slash bands
        p.setPen(Qt.NoPen)
        for x_frac, width_px, alpha_s, col_s in (
            (0.42, 34.0, 18, acc),
            (0.54, 10.0, 26, QColor("#fae492")),
            (0.80, 42.0, 12, acc),
        ):
            sl = QPainterPath()
            x0 = w * x_frac
            dx = -h * 0.42 if not self._flip_x else h * 0.42
            sl.moveTo(x0, 0.0)
            sl.lineTo(x0 + width_px, 0.0)
            sl.lineTo(x0 + width_px + dx, h)
            sl.lineTo(x0 + dx, h)
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

        # Directional accent wash from outer anchor edge
        c0 = QColor(acc.red(), acc.green(), acc.blue(), 86)
        c1 = QColor(acc.red(), acc.green(), acc.blue(), 0)
        if self._flip_x:
            glow = QLinearGradient(w, 0, w - 120.0, 0)
            glow.setColorAt(0.0, c0)
            glow.setColorAt(1.0, c1)
            p.fillRect(QRectF(w - 120.0, 0, 120.0, h), glow)
        else:
            glow = QLinearGradient(0, 0, 120.0, 0)
            glow.setColorAt(0.0, c0)
            glow.setColorAt(1.0, c1)
            p.fillRect(QRectF(0, 0, 120.0, h), glow)

        # Bold slanted outer-edge Smash slash bar
        slash = QPainterPath()
        if self._flip_x:
            slash.moveTo(rect.right(), rect.top())
            slash.lineTo(rect.right() - 10.0, rect.top())
            slash.lineTo(rect.right() - 4.0, rect.bottom())
            slash.lineTo(rect.right(), rect.bottom())
        else:
            slash.moveTo(rect.left(), rect.top())
            slash.lineTo(rect.left() + 10.0, rect.top())
            slash.lineTo(rect.left() + 4.0, rect.bottom())
            slash.lineTo(rect.left(), rect.bottom())
        slash.closeSubpath()
        sg = QLinearGradient(0, 0, 0, h)
        sg.setColorAt(0.0, QColor("#fff0b4"))
        sg.setColorAt(0.45, acc)
        sg.setColorAt(1.0, acc.darker(120))
        p.fillPath(slash, sg)

        # Crisp top specular edge
        p.setBrush(QColor(255, 248, 224, 34))
        p.drawRect(QRectF(8.0, 1.0, max(0.0, w - 20.0), 1.5))

        # Animated diagonal entrance glint sweep (matches FloatingDeltaOverlayWindow)
        if 0.0 <= self._glint_t < 1.0:
            sx = rect.left() - 36.0 + (rect.width() + 72.0) * self._glint_t
            gl = QLinearGradient(sx - 28.0, rect.top(), sx + 28.0, rect.bottom())
            gl.setColorAt(0.0, QColor(255, 255, 255, 0))
            gl.setColorAt(0.5, QColor(255, 250, 226, 86))
            gl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(rect, gl)

        # Bottom 3.5px live countdown bar with glowing tip
        if not self._is_pinned and self._expires > self._created_at:
            track_w = max(0.0, w - 20.0)
            bar_w = max(0.0, track_w * self._progress)
            p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 46))
            p.drawRoundedRect(QRectF(10.0, h - 5.5, track_w, 3.2), 1.6, 1.6)
            if bar_w > 1.0:
                bg_bar = QLinearGradient(10.0, 0, 10.0 + bar_w, 0)
                bg_bar.setColorAt(0.0, acc)
                bg_bar.setColorAt(1.0, QColor("#fff0b4"))
                p.setBrush(bg_bar)
                p.drawRoundedRect(QRectF(10.0, h - 5.5, bar_w, 3.2), 1.6, 1.6)
        p.restore()

        # Metallic dual-tone Smash border
        p.setBrush(Qt.NoBrush)
        trim = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        trim.setColorAt(0.0, QColor(246, 220, 126, 225))
        trim.setColorAt(0.5, QColor(acc.red(), acc.green(), acc.blue(), 200))
        trim.setColorAt(1.0, QColor(246, 220, 126, 155))
        p.setPen(QPen(trim, 1.4))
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
        title: str = "",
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

        tl = QLabel((title or tr("pills_loot_card_title")).upper())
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

            qty_v = int(r["qty"])
            qty_txt = f"-{abs(qty_v)}x" if qty_v < 0 else f"{qty_v}x"
            qty_col = "#f27c84" if qty_v < 0 else "#f5d98c"
            nm = QLabel(
                f'<b style="color:{qty_col};">{qty_txt}</b> '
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
    """Redesigned, animated, pure-QPainter live combat ranking card with in-place 60 FPS bar glides."""

    def __init__(
        self,
        ranking: dict[str, Any],
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__("#f0c869", created_at, expires, is_pinned=is_pinned)
        self._ranking: dict[str, Any] = {}
        self._bar_vals: dict[str, float] = {}
        self._target_bars: dict[str, float] = {}
        self._top_leader: str = ""
        self._flash_t: float = 0.0
        self._intro_t: float = 0.0
        self._last_tick: float | None = None
        self._trophy_pm = load_game_qpixmap("trophy", 15, "#f8df84")
        self._rec_icons: dict[str, QPixmap | None] = {
            "crit": load_game_qpixmap("crit", 12, "#ffd85c"),
            "damage": load_game_qpixmap("damage", 12, "#ffae52"),
            "heal": load_game_qpixmap("heal", 12, "#6be09a"),
            "armor": load_game_qpixmap("armor", 12, "#6ce0f2"),
        }

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.update_ranking(ranking, created_at=created_at, expires=expires, is_pinned=is_pinned, initial=True)

    def sizeHint(self) -> QSize:
        return QSize(self.CARD_WIDTH, self._compute_height())

    def _compute_height(self) -> int:
        top_dmg = list(self._ranking.get("top_damage") or ())[:3]
        recs = self._collect_records()
        h = 34  # header row
        if top_dmg:
            h += len(top_dmg) * 26 + 10
        if recs:
            rec_rows = (len(recs) + 1) // 2
            h += rec_rows * 26 + 8
        h += 8 if self._is_pinned else 12
        return max(58, h)

    def _collect_records(self) -> list[tuple[str, str, str, str, str]]:
        out: list[tuple[str, str, str, str, str]] = []
        bc = self._ranking.get("best_crit") or (0, "", "", False)
        if bc[0] > 0:
            who = monster_display_name(str(bc[1])) if bc[3] else str(bc[1])
            out.append(("crit", tr("pills_rank_crit"), who, fmt_compact(int(bc[0])), "#ffd85c"))
        bh = self._ranking.get("best_hit") or (0, "", "", False)
        if bh[0] > 0:
            who = monster_display_name(str(bh[1])) if bh[3] else str(bh[1])
            out.append(("damage", tr("pills_rank_hit"), who, fmt_compact(int(bh[0])), "#ffae52"))
        bhl = self._ranking.get("best_heal") or (0, "", False)
        if bhl[0] > 0:
            who = monster_display_name(str(bhl[1])) if bhl[2] else str(bhl[1])
            out.append(("heal", tr("pills_rank_heal"), who, f"+{fmt_compact(int(bhl[0]))}", "#6be09a"))
        ba = self._ranking.get("best_armor") or (0, "", False)
        if ba[0] > 0:
            who = monster_display_name(str(ba[1])) if ba[2] else str(ba[1])
            out.append(("armor", tr("pills_rank_armor"), who, f"+{fmt_compact(int(ba[0]))}", "#6ce0f2"))
        return out

    def update_ranking(
        self,
        ranking: dict[str, Any],
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
        initial: bool = False,
    ) -> bool:
        """Update ranking data in-place with smooth bar transitions; returns True if card height changed."""
        prev_h = self.height() if not initial else -1
        old_leader = self._top_leader
        old_recs = (
            self._ranking.get("best_crit"),
            self._ranking.get("best_hit"),
            self._ranking.get("best_heal"),
            self._ranking.get("best_armor"),
        )
        self._ranking = dict(ranking or {})
        self._created_at = float(created_at)
        self._expires = float(expires)
        self._is_pinned = bool(is_pinned)

        top_dmg = list(self._ranking.get("top_damage") or ())[:3]
        max_dmg = max((int(t[1]) for t in top_dmg), default=1) or 1
        new_targets: dict[str, float] = {}
        for nm, tot, _en in top_dmg:
            frac = max(0.06, min(1.0, float(tot) / float(max_dmg)))
            new_targets[str(nm)] = frac
            if str(nm) not in self._bar_vals:
                self._bar_vals[str(nm)] = 0.12 if initial else 0.05
        self._target_bars = new_targets

        new_leader = str(top_dmg[0][0]) if top_dmg else ""
        new_recs = (
            self._ranking.get("best_crit"),
            self._ranking.get("best_hit"),
            self._ranking.get("best_heal"),
            self._ranking.get("best_armor"),
        )
        if initial:
            self._intro_t = 0.0
            self._flash_t = 0.75
        elif new_leader != old_leader or new_recs != old_recs:
            self._flash_t = 1.0
        self._top_leader = new_leader

        new_h = self._compute_height()
        if new_h != self.minimumHeight() or new_h != self.maximumHeight():
            self.setFixedHeight(new_h)

        self._last_tick = None
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()
        return new_h != prev_h

    def _tick_anim(self) -> None:
        now = time.monotonic()
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now

        still_moving = False
        if self._intro_t < 1.0:
            self._intro_t = min(1.0, self._intro_t + dt / 0.24)
            still_moving = True
        if self._flash_t > 0.0:
            self._flash_t = max(0.0, self._flash_t - dt / 0.68)
            still_moving = True

        # Smooth exponential glide toward target bar widths
        step = min(1.0, dt * 11.5)
        for nm, tgt in self._target_bars.items():
            cur = self._bar_vals.get(nm, 0.0)
            diff = tgt - cur
            if abs(diff) > 0.004:
                self._bar_vals[nm] = cur + diff * step
                still_moving = True
            else:
                self._bar_vals[nm] = tgt

        if not still_moving:
            self._anim_timer.stop()
            self._last_tick = None
        self.update()

    def closeEvent(self, event) -> None:
        self._anim_timer.stop()
        super().closeEvent(event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)

        # Gentle entrance fade-in (kept >=0.85 on frame 0 for crisp initial grab/display)
        e_in = 1.0 - (1.0 - self._intro_t) ** 3
        p.setOpacity(0.85 + 0.15 * e_in)

        w = float(self.width())
        pad_l = 12.0 if not self._flip_x else 10.0
        pad_r = 12.0 if not self._flip_x else 14.0
        inner_w = w - pad_l - pad_r

        # 1. Header: Crown/Trophy icon + Title + Turn pill badge
        y = 8.0
        x_t = pad_l
        if self._trophy_pm is not None and not self._trophy_pm.isNull():
            p.drawPixmap(int(x_t), int(y + 1), self._trophy_pm)
            x_t += 20.0

        f_hdr = QFont("Segoe UI", 9, QFont.Bold)
        p.setFont(f_hdr)
        p.setPen(QColor("#f7e39c"))
        p.drawText(QRectF(x_t, y, inner_w - 64.0, 18.0), Qt.AlignLeft | Qt.AlignVCenter, tr("pills_ranking_title").upper())

        trn = max(1, int(self._ranking.get("round_turn") or self._ranking.get("turns", 1)))
        t_txt = f"T{trn}"
        f_b = QFont("Segoe UI", 8, QFont.Bold)
        p.setFont(f_b)
        bw = max(30.0, float(p.fontMetrics().horizontalAdvance(t_txt)) + 12.0)
        b_rect = QRectF(w - pad_r - bw, y + 1.0, bw, 17.0)
        p.setBrush(QColor(240, 200, 105, 42))
        p.setPen(QPen(QColor(240, 200, 105, 165), 1.0))
        p.drawRoundedRect(b_rect, 8.5, 8.5)
        p.setPen(QColor("#fbe7a4"))
        p.drawText(b_rect, Qt.AlignCenter, t_txt)

        # Subtle gold header divider
        y += 23.0
        div_g = QLinearGradient(pad_l, y, pad_l + inner_w, y)
        div_g.setColorAt(0.0, QColor(232, 209, 137, 110))
        div_g.setColorAt(0.7, QColor(232, 209, 137, 35))
        div_g.setColorAt(1.0, QColor(232, 209, 137, 0))
        p.setPen(QPen(div_g, 1.0))
        p.drawLine(QPointF(pad_l, y), QPointF(pad_l + inner_w, y))
        y += 6.0

        # 2. Top-3 Podium rows with animated proportional damage bars
        top_dmg = list(self._ranking.get("top_damage") or ())[:3]
        total_top = sum(int(t[1]) for t in top_dmg) or 1
        medal_cols = (("#ffd95e", "#594414"), ("#d7e0ea", "#333d4a"), ("#df9d65", "#4c311b"))

        f_name = QFont("Segoe UI", 9, QFont.Bold)
        f_val = QFont("Segoe UI", 9, QFont.Bold)
        f_med = QFont("Segoe UI", 7, QFont.Bold)

        for idx, (who, tot, is_en) in enumerate(top_dmg):
            nm_key = str(who)
            disp = monster_display_name(nm_key) if is_en else nm_key
            row_r = QRectF(pad_l, y, inner_w, 23.0)

            # Recessed row backdrop
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(24, 30, 40, 205 if idx == 0 else 160))
            p.drawRoundedRect(row_r, 5.0, 5.0)

            # Animated proportional bar inside row
            bar_frac = max(0.05, min(1.0, float(self._bar_vals.get(nm_key, self._target_bars.get(nm_key, 0.5)))))
            bar_w = max(8.0, (row_r.width() - 2.0) * bar_frac)
            bar_r = QRectF(row_r.left() + 1.0, row_r.bottom() - 4.5, bar_w, 3.5)
            bg_bar = QLinearGradient(bar_r.left(), bar_r.top(), bar_r.right(), bar_r.top())
            if is_en:
                bg_bar.setColorAt(0.0, QColor("#b8434a"))
                bg_bar.setColorAt(1.0, QColor("#f28b74"))
            elif idx == 0:
                bg_bar.setColorAt(0.0, QColor("#2fa89c"))
                bg_bar.setColorAt(0.65, QColor("#7be684"))
                bg_bar.setColorAt(1.0, QColor("#f7dc7e"))
            elif idx == 1:
                bg_bar.setColorAt(0.0, QColor("#2a7594"))
                bg_bar.setColorAt(1.0, QColor("#7cc9e8"))
            else:
                bg_bar.setColorAt(0.0, QColor("#5c4a38"))
                bg_bar.setColorAt(1.0, QColor("#d9a16c"))
            p.setBrush(bg_bar)
            p.drawRoundedRect(bar_r, 1.7, 1.7)

            # Golden shimmer sweep across #1 on lead change / record hit
            if idx == 0 and self._flash_t > 0.01:
                s_u = 1.0 - self._flash_t
                sx = row_r.left() - 35.0 + (row_r.width() + 70.0) * s_u
                sh = QLinearGradient(sx - 28.0, row_r.top(), sx + 28.0, row_r.bottom())
                a_mid = int(round(95 * self._flash_t))
                sh.setColorAt(0.0, QColor(255, 240, 170, 0))
                sh.setColorAt(0.5, QColor(255, 240, 170, a_mid))
                sh.setColorAt(1.0, QColor(255, 240, 170, 0))
                p.save()
                clip = QPainterPath()
                clip.addRoundedRect(row_r, 5.0, 5.0)
                p.setClipPath(clip)
                p.setBrush(sh)
                p.drawRect(row_r)
                p.restore()

            # Circular medal badge (#1 / #2 / #3)
            m_fg, m_bg = medal_cols[min(idx, 2)]
            med_c = QPointF(row_r.left() + 11.0, row_r.top() + 9.5)
            p.setBrush(QColor(m_bg))
            p.setPen(QPen(QColor(m_fg), 1.2))
            p.drawEllipse(med_c, 7.2, 7.2)
            p.setFont(f_med)
            p.setPen(QColor(m_fg))
            p.drawText(QRectF(med_c.x() - 7.0, med_c.y() - 7.0, 14.0, 14.0), Qt.AlignCenter, str(idx + 1))

            # Value + share % (right)
            val_txt = fmt_int(int(tot))
            pct_i = int(round((int(tot) * 100.0) / total_top))
            val_full = f"{val_txt}  ({pct_i}%)" if len(top_dmg) > 1 else val_txt
            p.setFont(f_val)
            vw = float(p.fontMetrics().horizontalAdvance(val_full)) + 4.0
            p.setPen(QColor("#fff4d4" if idx == 0 else "#e6dfd0"))
            p.drawText(
                QRectF(row_r.right() - vw - 6.0, row_r.top() + 1.0, vw, 17.0),
                Qt.AlignRight | Qt.AlignVCenter,
                val_full,
            )

            # Name (left, elided cleanly so it never collides with damage number)
            p.setFont(f_name)
            prefix = "☠ " if is_en else ""
            avail_nm = max(40.0, row_r.width() - 26.0 - vw - 12.0)
            elided = p.fontMetrics().elidedText(f"{prefix}{disp}", Qt.ElideRight, int(avail_nm))
            p.setPen(QColor("#f48c8c" if is_en else ("#84f2dc" if idx == 0 else "#6ed8d0")))
            p.drawText(
                QRectF(row_r.left() + 23.0, row_r.top() + 1.0, avail_nm, 17.0),
                Qt.AlignLeft | Qt.AlignVCenter,
                elided,
            )
            y += 26.0

        # 3. Compact 2-column Record Chips (Best Crit / Best Hit / Best Heal / Best Armor)
        recs = self._collect_records()
        if recs:
            y += 4.0
            gap = 5.0
            chip_w = (inner_w - gap) * 0.5
            f_rt = QFont("Segoe UI", 7, QFont.Bold)
            f_rv = QFont("Segoe UI", 8, QFont.Bold)
            for idx, (ico_k, tag_txt, who_txt, val_txt, col_hex) in enumerate(recs):
                col_i = idx % 2
                row_i = idx // 2
                cx = pad_l + col_i * (chip_w + gap)
                cy = y + row_i * 26.0
                # If odd number of chips and last item, span full width cleanly
                cw = inner_w if (idx == len(recs) - 1 and len(recs) % 2 == 1) else chip_w
                cr = QRectF(cx, cy, cw, 22.0)
                c_acc = QColor(col_hex)
                p.setBrush(QColor(22, 27, 36, 210))
                p.setPen(QPen(QColor(c_acc.red(), c_acc.green(), c_acc.blue(), 110), 1.0))
                p.drawRoundedRect(cr, 5.0, 5.0)

                ix = cr.left() + 5.0
                ipm = self._rec_icons.get(ico_k)
                if ipm is not None and not ipm.isNull():
                    p.drawPixmap(int(ix), int(cr.top() + 5.0), ipm)
                    ix += 15.0

                p.setFont(f_rv)
                vw = float(p.fontMetrics().horizontalAdvance(val_txt)) + 4.0
                p.setPen(c_acc)
                p.drawText(QRectF(cr.right() - vw - 5.0, cr.top(), vw, cr.height()), Qt.AlignRight | Qt.AlignVCenter, val_txt)

                p.setFont(f_rt)
                avail_w = max(24.0, cr.right() - vw - 9.0 - ix)
                lbl = p.fontMetrics().elidedText(f"{tag_txt}: {who_txt}", Qt.ElideRight, int(avail_w))
                p.setPen(QColor("#d8dfe8"))
                p.drawText(QRectF(ix, cr.top(), avail_w, cr.height()), Qt.AlignLeft | Qt.AlignVCenter, lbl)

        p.end()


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
        self._target_geom: QRect = QRect()
        self._sliding_out: bool = False
        self._base_opacity: float = 0.96
        self._hover_alpha: float = 1.0
        self._hover_faded: bool = False

        self._slide_anim = QVariantAnimation(self)
        self._slide_anim.valueChanged.connect(self._on_slide_step)
        self._slide_anim.finished.connect(self._on_slide_finished)

        self._glint_anim = QVariantAnimation(self)
        self._glint_anim.setDuration(360)
        self._glint_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._glint_anim.valueChanged.connect(self._on_glint_step)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(160)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_step)

        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(50)
        self._hover_timer.timeout.connect(self._poll_cursor_hover)

        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(120)
        self._progress_timer.timeout.connect(self._tick_progress_bars)

    def _apply_effective_opacity(self) -> None:
        self.setWindowOpacity(max(0.0, min(0.96, self._base_opacity * self._hover_alpha)))

    def _on_hover_step(self, val: Any) -> None:
        self._hover_alpha = max(0.14, min(1.0, float(val)))
        self._apply_effective_opacity()

    def set_hover_faded(self, faded: bool) -> None:
        want = bool(faded)
        if want == self._hover_faded:
            return
        self._hover_faded = want
        target = 0.16 if want else 1.0
        self._hover_anim.stop()
        if not _animations_enabled():
            self._hover_alpha = target
            self._apply_effective_opacity()
            return
        self._hover_anim.setStartValue(self._hover_alpha)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def _poll_cursor_hover(self) -> None:
        if not self.isVisible() or self._sliding_out:
            self._hover_timer.stop()
            return
        self.set_hover_faded(self.frameGeometry().contains(QCursor.pos()))

    def _slide_dx_px(self) -> int:
        w = max(160, self._target_geom.width() or _CountdownCardBase.CARD_WIDTH)
        dist = int(w * 0.65)
        return dist if self._last_position in ("bottom_right", "top_right") else -dist

    def _on_slide_step(self, val: Any) -> None:
        if self._target_geom.isEmpty():
            return
        u = max(0.0, min(1.0, float(val)))
        dx = int(round(self._slide_dx_px() * (1.0 - u)))
        self.move(self._target_geom.x() + dx, self._target_geom.y())
        self._base_opacity = max(0.0, min(0.96, 0.14 + 0.82 * u if not self._sliding_out else 0.96 * u))
        self._apply_effective_opacity()

    def _on_slide_finished(self) -> None:
        if self._sliding_out:
            self._sliding_out = False
            self.hide()
            return
        if not self._target_geom.isEmpty():
            self.move(self._target_geom.topLeft())
        self._base_opacity = 0.96
        self._apply_effective_opacity()

    def _on_glint_step(self, val: Any) -> None:
        t = float(val)
        for card in self._cards:
            card.set_glint_t(t)

    def _start_slide_in(self, full_entry: bool = True) -> None:
        self._sliding_out = False
        self._slide_anim.stop()
        if not _animations_enabled() or self._target_geom.isEmpty():
            if not self._target_geom.isEmpty():
                self.setGeometry(self._target_geom)
            self._base_opacity = 0.96
            self._apply_effective_opacity()
            if not self.isVisible():
                self.show()
            self.raise_()
            return
        start_u = 0.0 if full_entry else 0.68
        self._slide_anim.setDuration(220 if full_entry else 170)
        self._slide_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._slide_anim.setStartValue(start_u)
        self._slide_anim.setEndValue(1.0)
        self._on_slide_step(start_u)
        if not self.isVisible():
            self.show()
        self.raise_()
        self._slide_anim.start()
        self._glint_anim.stop()
        self._glint_anim.setStartValue(0.0)
        self._glint_anim.setEndValue(1.0)
        self._glint_anim.start()

    def _start_slide_out(self) -> None:
        if not self.isVisible():
            return
        if not _animations_enabled() or self._target_geom.isEmpty():
            self._sliding_out = False
            self._slide_anim.stop()
            self.hide()
            return
        if self._sliding_out:
            return
        self._sliding_out = True
        self._slide_anim.stop()
        self._slide_anim.setDuration(220)
        self._slide_anim.setEasingCurve(QEasingCurve.InCubic)
        self._slide_anim.setStartValue(1.0)
        self._slide_anim.setEndValue(0.0)
        self._slide_anim.start()

    @staticmethod
    def _empty_pending_loot() -> dict[str, Any]:
        return {"items": {}, "lost_items": {}, "xp_gain": 0, "kamas_gain": 0, "split_text": "", "split_vip": False}

    def _tick_progress_bars(self) -> None:
        if not self.isVisible():
            self._progress_timer.stop()
            return
        now_m = time.monotonic()
        for card in self._cards:
            card.update_progress(now_m)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._hover_timer.isActive():
            self._hover_timer.start()

    def hideEvent(self, event) -> None:
        self._progress_timer.stop()
        self._hover_timer.stop()
        self._hover_anim.stop()
        self._hover_faded = False
        self._hover_alpha = 1.0
        super().hideEvent(event)

    def reset_tracking(self) -> None:
        self._slide_anim.stop()
        self._glint_anim.stop()
        self._sliding_out = False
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
        self._target_geom = geom
        if self._slide_anim.state() != QVariantAnimation.Running:
            if self.geometry() != geom:
                self.setGeometry(geom)
        else:
            if self.size() != geom.size():
                self.resize(geom.size())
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
                "xp_block": None,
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
                self._start_slide_out()
            self._rendered_sig = ()
            if not self._sliding_out:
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
        sig_changed = sig != self._rendered_sig
        can_inplace = False
        if sig_changed:
            # Fast in-place path: if card layout/non-ranking cards are unchanged, animate ranking card in-place!
            can_inplace = (
                bool(self._rendered_sig)
                and len(self._rendered_sig) == 3
                and self._rendered_sig[0] == screen_index
                and self._rendered_sig[1] == pos
                and len(self._rendered_sig[2]) == len(sig_parts)
                and len(self._cards) == len(ordered)
                and all(
                    (
                        ordered[i].get("kind") == "ranking"
                        and isinstance(self._cards[i], _WakfuRankingPillCard)
                    )
                    or (self._rendered_sig[2][i] == sig_parts[i])
                    for i in range(len(ordered))
                )
            )
            self._rendered_sig = sig
            if can_inplace:
                height_changed = False
                for i, it in enumerate(ordered):
                    if it.get("kind") == "ranking":
                        rc = self._cards[i]
                        assert isinstance(rc, _WakfuRankingPillCard)
                        if rc.update_ranking(
                            it.get("ranking") or {},
                            created_at=float(it.get("created_at", 0.0)),
                            expires=float(it.get("expires", 0.0)),
                            is_pinned=bool(it.get("is_pinned", False)),
                        ):
                            height_changed = True
                if height_changed or not self.isVisible() or screen_rects_override is not None:
                    self.position_on_screen(
                        screen_index, position=pos, screen_rects_override=screen_rects_override
                    )
            else:
                self.setUpdatesEnabled(False)
                try:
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
                                title=str(it.get("title", "")),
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
                finally:
                    self.setUpdatesEnabled(True)
                    self.update()
        elif not self.isVisible() or screen_rects_override is not None:
            self.position_on_screen(
                screen_index, position=pos, screen_rects_override=screen_rects_override
            )

        was_hidden = (not self.isVisible()) or self._sliding_out
        if was_hidden:
            self._start_slide_in(full_entry=True)
        elif sig_changed and not can_inplace:
            self._start_slide_in(full_entry=False)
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

        lost_rows: list[dict[str, Any]] = []
        for item_name, qty in (pending.get("lost_items") or {}).items():
            if int(qty) <= 0:
                continue
            lost_rows.append(
                {
                    "qty": -int(qty),
                    "name": item_display_name(item_name),
                    "rarity_label": tr("pills_item_lost_tag"),
                    "color": "#f27c84",
                    "rank": -1,
                    "pixmap": load_item_qpixmap(item_name, size=20),
                }
            )
        all_rows = rows + lost_rows

        footer: list[str] = []
        k_gain = int(pending.get("kamas_gain", 0))
        if k_gain > 0:
            footer.append(tr("pills_kamas_gained_fmt", val=fmt_compact(k_gain)))
        elif k_gain < 0:
            footer.append(tr("pills_kamas_lost_fmt", val=fmt_compact(abs(k_gain))))

        if pending.get("split_text"):
            footer.append(str(pending["split_text"]))

        if not all_rows and not footer:
            return (None, vip_hit)

        if rows:
            card_title = tr("pills_loot_card_title")
        elif lost_rows and k_gain <= 0:
            card_title = tr("pills_lost_title")
            best_color = "#f27c84"
        elif k_gain < 0:
            card_title = tr("pills_lost_title")
            best_color = "#f27c84"
        elif k_gain > 0:
            card_title = tr("pills_kamas_gained_title")
            best_color = "#f6dc7e"
        else:
            card_title = tr("pills_loot_card_title")

        card_item = {
            "kind": "loot_bundle",
            "order": 10,
            "accent": best_color,
            "title": card_title,
            "rows": all_rows,
            "xp_block": None,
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
        hide_player_name: bool = False,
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
        if hide_player_name and state.player_name and ranking_snap:
            me = str(state.player_name).strip()
            masked = tr("adventurer")
            ranking_snap = dict(ranking_snap)
            ranking_snap["top_damage"] = [
                (masked if str(row[0]).strip() == me else row[0],) + tuple(row[1:])
                for row in (ranking_snap.get("top_damage") or [])
            ]
            for bk in ("best_crit", "best_hit"):
                v = ranking_snap.get(bk) or (0, "", "", False)
                if str(v[1]).strip() == me:
                    ranking_snap[bk] = (v[0], masked) + tuple(v[2:])
            for bk in ("best_heal", "best_armor"):
                v = ranking_snap.get(bk) or (0, "", False)
                if str(v[1]).strip() == me:
                    ranking_snap[bk] = (v[0], masked) + tuple(v[2:])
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
        cur_lost = dict(getattr(ses, "lost_by_item", None) or {})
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
                "lost": cur_lost,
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
            or cur_lost != prev.get("lost", {})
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
            prev_lost = prev.get("lost", {})
            for item_name, qty in cur_lost.items():
                diff_l = int(qty) - int(prev_lost.get(item_name, 0))
                if diff_l > 0:
                    self._pending_loot["lost_items"][item_name] = (
                        int(self._pending_loot["lost_items"].get(item_name, 0)) + diff_l
                    )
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

            has_pending_loot = bool(
                self._pending_loot["items"]
                or self._pending_loot["lost_items"]
                or self._pending_loot["kamas_gain"]
                or self._pending_loot["split_text"]
            )
            # Merge into active bundle (prevents Kamas/Split 2s later from erasing combat drops!)
            if has_pending_loot and (not state.in_fight or not hold_in_combat):
                new_vip = self._pending_has_vip(self._pending_loot)
                if still_active_bundle:
                    merged = self._active_loot_state
                else:
                    merged = self._empty_pending_loot()
                for item_name, qty in self._pending_loot["items"].items():
                    merged["items"][item_name] = int(merged["items"].get(item_name, 0)) + int(qty)
                for item_name, qty in self._pending_loot["lost_items"].items():
                    merged["lost_items"][item_name] = int(merged["lost_items"].get(item_name, 0)) + int(qty)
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
            "lost": cur_lost,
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


_DELTA_LANES: dict[str, tuple[float, str, str, str, str]] = {
    # kind -> (default_x_frac, main_hex, top_highlight_hex, glow_hex, suffix)
    "damage_taken": (0.20, "#f25464", "#ffdce0", "#d8263c", " Daño"),
    "heal": (0.50, "#86f572", "#e4ffdc", "#2cd44c", " PdV"),
    "armor": (0.80, "#5eece0", "#dcfffb", "#1ebfb5", " Arm."),
}
_DELTA_KIND_ORDER: tuple[str, ...] = ("damage_taken", "heal", "armor")


def _render_delta_pixmap(text: str, col_hex: str, hi_hex: str) -> QPixmap:
    """Pre-render crisp shadowed vector text + soft dark shadow cushion once for silky 60 FPS compositing."""
    font = QFont("Segoe UI", 15, QFont.Bold)
    font.setStyleStrategy(QFont.PreferAntialias)
    from PyQt5.QtGui import QFontMetrics

    fm = QFontMetrics(font)
    tw = float(fm.horizontalAdvance(text))
    th = float(fm.ascent())
    w = max(96, int(tw + 64))
    h = 74
    pm = QPixmap(w, h)
    pm.fill(Qt.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    cx = w * 0.5
    cy = h * 0.52

    # 1. Soft feathered elliptical dark shadow cushion underneath
    sh_rx = max(36.0, tw * 0.66)
    p.save()
    p.translate(cx, cy + 7.0)
    p.scale(1.0, 0.34)
    sh_grad = QRadialGradient(QPointF(0.0, 0.0), sh_rx)
    sh_grad.setColorAt(0.0, QColor(4, 6, 10, 178))
    sh_grad.setColorAt(0.55, QColor(4, 6, 10, 92))
    sh_grad.setColorAt(1.0, QColor(4, 6, 10, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(sh_grad)
    p.drawEllipse(QPointF(0.0, 0.0), sh_rx, sh_rx)
    p.restore()

    # 2. Vector text path: drop shadow + crisp dark outline + luminous gradient fill
    path = QPainterPath()
    path.addText(cx - tw * 0.5, cy + th * 0.34, font, text)

    p.save()
    p.translate(0.0, 3.0)
    p.setPen(QPen(QColor(0, 0, 0, 195), 3.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor(0, 0, 0, 195))
    p.drawPath(path)
    p.restore()

    p.setPen(QPen(QColor(8, 10, 14, 242), 2.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    txt_grad = QLinearGradient(0.0, cy - th * 0.62, 0.0, cy + th * 0.44)
    c_hi = QColor(hi_hex)
    c_main = QColor(col_hex)
    txt_grad.setColorAt(0.0, c_hi)
    txt_grad.setColorAt(0.55, c_main)
    txt_grad.setColorAt(1.0, c_main.darker(110))
    p.setPen(Qt.NoPen)
    p.setBrush(txt_grad)
    p.drawPath(path)
    p.end()
    return pm


_DELTA_STAT_ICONS: dict[str, str] = {
    "damage_taken": "damage",
    "heal": "heal",
    "armor": "armor",
}

_DELTA_PREVIEW_SAMPLES: dict[str, tuple[str, str]] = {
    "damage_taken": ("-1.450", "🛡 600 Arm. · ❤ 850 PdV"),
    "heal": ("+1.250 PdV", ""),
    "armor": ("+650 Arm.", ""),
}

_VALID_DELTA_SIDES: tuple[str, ...] = ("right", "left", "top")


def _norm_delta_side(side: str | None) -> str:
    s = str(side or "right").lower()
    return s if s in _VALID_DELTA_SIDES else "right"


def _paint_delta_pill_body(
    p: QPainter,
    kind: str,
    side: str,
    text: str,
    subtext: str,
    stat_pm: QPixmap | None,
    w: float,
    h: float,
    hold_rem: float = 0.85,
    glint_t: float = 1.0,
    edit_mode: bool = False,
) -> None:
    """Shared Smash Bros. combat pill painter used by live lanes AND real-pill calibration handles."""
    _, col_hex, hi_hex, glow_hex, _suf = _DELTA_LANES[kind]
    acc = QColor(col_hex)
    hi = QColor(hi_hex)
    is_left = side == "left"
    is_top = side == "top"

    rect = QRectF(4.0, 4.0, w - 8.0, h - 8.0)
    cut = 11.0
    path = QPainterPath()
    if is_top:
        # Anchored to top edge: flat top, chamfered bottom-left & bottom-right pointing down
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right(), rect.top())
        path.lineTo(rect.right(), rect.bottom() - cut)
        path.lineTo(rect.right() - cut, rect.bottom())
        path.lineTo(rect.left() + cut, rect.bottom())
        path.lineTo(rect.left(), rect.bottom() - cut)
    elif is_left:
        # Anchored to left edge, chamfered pointing right
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - cut, rect.top())
        path.lineTo(rect.right(), rect.top() + cut)
        path.lineTo(rect.right(), rect.bottom())
        path.lineTo(rect.left() + cut, rect.bottom())
        path.lineTo(rect.left(), rect.bottom() - cut)
    else:
        # Anchored to right edge, chamfered pointing left
        path.moveTo(rect.right(), rect.top())
        path.lineTo(rect.left() + cut, rect.top())
        path.lineTo(rect.left(), rect.top() + cut)
        path.lineTo(rect.left(), rect.bottom())
        path.lineTo(rect.right() - cut, rect.bottom())
        path.lineTo(rect.right(), rect.bottom() - cut)
    path.closeSubpath()

    # Soft drop shadow
    p.save()
    p.translate(0.0, 2.0)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 125))
    p.drawPath(path)
    p.restore()

    p.save()
    p.setClipPath(path)

    # Deep Smash obsidian backdrop
    bg = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
    bg.setColorAt(0.0, QColor(32, 38, 52, 248))
    bg.setColorAt(0.6, QColor(19, 23, 33, 250))
    bg.setColorAt(1.0, QColor(12, 16, 23, 252))
    p.fillPath(path, bg)

    # Accent directional glow from anchor edge
    if is_top:
        wash = QLinearGradient(0.0, rect.top(), 0.0, rect.top() + 36.0)
    else:
        g_x0 = rect.left() if is_left else rect.right()
        g_x1 = rect.left() + 115.0 if is_left else rect.right() - 115.0
        wash = QLinearGradient(g_x0, 0.0, g_x1, 0.0)
    wash.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 108))
    wash.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
    p.fillPath(path, wash)

    # Diagonal Smash speed-slash accent stripe
    p.setPen(Qt.NoPen)
    sl = QPainterPath()
    x0 = rect.left() + rect.width() * 0.58
    sl.moveTo(x0, rect.top())
    sl.lineTo(x0 + 22.0, rect.top())
    sl.lineTo(x0 + 22.0 - 16.0, rect.bottom())
    sl.lineTo(x0 - 16.0, rect.bottom())
    sl.closeSubpath()
    p.fillPath(sl, QColor(acc.red(), acc.green(), acc.blue(), 34))

    # Bold outer-edge Smash accent bar
    edge_sl = QPainterPath()
    if is_top:
        edge_sl.moveTo(rect.left(), rect.top())
        edge_sl.lineTo(rect.right(), rect.top())
        edge_sl.lineTo(rect.right() - 6.0, rect.top() + 5.5)
        edge_sl.lineTo(rect.left() + 6.0, rect.top() + 5.5)
        eg = QLinearGradient(rect.left(), 0, rect.right(), 0)
    elif is_left:
        edge_sl.moveTo(rect.left(), rect.top())
        edge_sl.lineTo(rect.left() + 11.0, rect.top())
        edge_sl.lineTo(rect.left() + 5.0, rect.bottom())
        edge_sl.lineTo(rect.left(), rect.bottom())
        eg = QLinearGradient(0, rect.top(), 0, rect.bottom())
    else:
        edge_sl.moveTo(rect.right(), rect.top())
        edge_sl.lineTo(rect.right() - 11.0, rect.top())
        edge_sl.lineTo(rect.right() - 5.0, rect.bottom())
        edge_sl.lineTo(rect.right(), rect.bottom())
        eg = QLinearGradient(0, rect.top(), 0, rect.bottom())
    edge_sl.closeSubpath()
    eg.setColorAt(0.0, hi)
    eg.setColorAt(0.5, acc)
    eg.setColorAt(1.0, QColor(glow_hex))
    p.fillPath(edge_sl, eg)

    # Animated diagonal glint sweep on entry / refresh
    if 0.0 <= glint_t < 1.0:
        sx = rect.left() - 30.0 + (rect.width() + 60.0) * glint_t
        gl = QLinearGradient(sx - 24.0, rect.top(), sx + 24.0, rect.bottom())
        gl.setColorAt(0.0, QColor(255, 255, 255, 0))
        gl.setColorAt(0.5, QColor(255, 250, 226, 86))
        gl.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(rect, gl)

    # Bottom 3px 3-second countdown bar
    track_w = rect.width() - 28.0
    bx = rect.left() + 14.0
    by = rect.bottom() - 4.5
    p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 46))
    p.drawRoundedRect(QRectF(bx, by, track_w, 2.8), 1.4, 1.4)
    if hold_rem > 0.01:
        bw = track_w * hold_rem
        bar_x = bx if (is_left or is_top) else (bx + track_w - bw)
        bg_b = QLinearGradient(bar_x, 0, bar_x + bw, 0)
        bg_b.setColorAt(0.0, acc)
        bg_b.setColorAt(1.0, hi)
        p.setBrush(bg_b)
        p.drawRoundedRect(QRectF(bar_x, by, bw, 2.8), 1.4, 1.4)
    p.restore()

    # Metallic dual-tone outer trim (dashed champagne-gold highlight in edit mode)
    p.setBrush(Qt.NoBrush)
    if edit_mode:
        p.setPen(QPen(QColor("#fae492"), 1.8, Qt.DashLine))
        p.drawPath(path)
    else:
        trim = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        trim.setColorAt(0.0, hi)
        trim.setColorAt(0.5, acc)
        trim.setColorAt(1.0, QColor(246, 220, 126, 180))
        p.setPen(QPen(trim, 1.5))
        p.drawPath(path)

    # Glowing circular stat icon medallion + BIG BOLD stat gain text
    med_r = 14.0
    med_left = is_left or is_top
    med_cx = (rect.left() + 31.0) if med_left else (rect.right() - 31.0)
    med_cy = rect.center().y() + (1.0 if is_top else -1.0)
    p.setBrush(QColor(14, 18, 26, 238))
    p.setPen(QPen(acc, 1.6))
    p.drawEllipse(QPointF(med_cx, med_cy), med_r, med_r)
    if stat_pm is not None and not stat_pm.isNull():
        p.drawPixmap(
            int(med_cx - stat_pm.width() * 0.5),
            int(med_cy - stat_pm.height() * 0.5),
            stat_pm,
        )

    txt_rect = (
        QRectF(rect.left() + 52.0, rect.top() + (4.0 if is_top else 2.0), rect.width() - 64.0, rect.height() - 10.0)
        if med_left
        else QRectF(rect.left() + 14.0, rect.top() + 2.0, rect.width() - 66.0, rect.height() - 8.0)
    )
    align_h = Qt.AlignLeft if med_left else Qt.AlignRight
    if subtext:
        top_r = QRectF(txt_rect.left(), txt_rect.top() + 1.0, txt_rect.width(), 24.0)
        bot_r = QRectF(txt_rect.left(), txt_rect.top() + 24.0, txt_rect.width(), 19.0)
        p.setFont(QFont("Segoe UI", 13, QFont.Bold))
        p.setPen(QColor(4, 6, 10, 210))
        p.drawText(top_r.translated(1.2, 1.4), align_h | Qt.AlignVCenter, text)
        p.setPen(hi)
        p.drawText(top_r, align_h | Qt.AlignVCenter, text)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(4, 6, 10, 200))
        p.drawText(bot_r.translated(1.0, 1.0), align_h | Qt.AlignVCenter, subtext)
        p.setPen(QColor("#e2f4ff"))
        p.drawText(bot_r, align_h | Qt.AlignVCenter, subtext)
    else:
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.setPen(QColor(4, 6, 10, 210))
        p.drawText(txt_rect.translated(1.2, 1.5), align_h | Qt.AlignVCenter, text)
        p.setPen(hi)
        p.drawText(txt_rect, align_h | Qt.AlignVCenter, text)

    if edit_mode:
        # Subtle drag grip corner badge so users know the real pill itself is directly draggable
        gx = rect.right() - 22.0 if med_left else rect.left() + 6.0
        gy = rect.top() + (8.0 if is_top else 5.0)
        grip_r = QRectF(gx, gy, 16.0, 16.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 16, 24, 210))
        p.drawRoundedRect(grip_r, 4.0, 4.0)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#fae492"))
        p.drawText(grip_r, Qt.AlignCenter, "✥")


class _DeltaHandleWindow(QWidget):
    """Draggable 1:1 real-pill preview showing the exact size, style & anchor where the stat pill appears."""

    HANDLE_W = 268
    HANDLE_H = 62

    def __init__(
        self,
        kind: str,
        col_hex: str,
        label: str,
        on_moved: Callable[[str, int, int], None],
        on_done: Callable[[], None],
        on_drag_delta: Callable[[str, int, int], bool] | None = None,
    ) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(self.HANDLE_W, self.HANDLE_H)
        self.setCursor(Qt.OpenHandCursor)
        self.kind = kind
        self._col_hex = col_hex
        self._label = label
        self._side: str = "right"
        self._on_moved = on_moved
        self._on_done = on_done
        self._on_drag_delta = on_drag_delta
        self._drag_offset: QPoint | None = None
        self._last_global: QPoint | None = None
        ico_nm = _DELTA_STAT_ICONS.get(kind, "spell")
        self._stat_pm = load_game_qpixmap(ico_nm, 20, col_hex) or load_game_qpixmap("spell", 18, col_hex)

    def set_side(self, side: str) -> None:
        norm = _norm_delta_side(side)
        if norm != self._side:
            self._side = norm
            self.update()

    def set_anchor(self, ax: int, ay: int) -> None:
        self.move(int(ax) - self.HANDLE_W // 2, int(ay) - self.HANDLE_H // 2)

    def anchor_pos(self) -> tuple[int, int]:
        pos = self.pos()
        return (int(pos.x()) + self.HANDLE_W // 2, int(pos.y()) + self.HANDLE_H // 2)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self._last_global = event.globalPos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
            cur_g = event.globalPos()
            if self._on_drag_delta is not None and self._last_global is not None:
                d = cur_g - self._last_global
                self._last_global = cur_g
                if self._on_drag_delta(self.kind, int(d.x()), int(d.y())):
                    event.accept()
                    return
            self._last_global = cur_g
            self.move(cur_g - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._drag_offset is not None:
            self._drag_offset = None
            self._last_global = None
            self.setCursor(Qt.OpenHandCursor)
            ax, ay = self.anchor_pos()
            self._on_moved(self.kind, ax, ay)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
            self._on_done()
            return
        super().keyPressEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        txt, sub = _DELTA_PREVIEW_SAMPLES.get(self.kind, (self._label, ""))
        _paint_delta_pill_body(
            p,
            self.kind,
            self._side,
            txt,
            sub,
            self._stat_pm,
            float(self.HANDLE_W),
            float(self.HANDLE_H),
            hold_rem=0.82,
            glint_t=1.0,
            edit_mode=True,
        )
        p.end()


class _DeltaGroupContainerWindow(QWidget):
    """Draggable translucent container frame that wraps and moves all 3 pills together evenly spaced."""

    PAD_X = 12
    PAD_TOP = 24
    PAD_BOT = 12

    def __init__(
        self,
        on_drag_delta: Callable[[int, int], None],
        on_released: Callable[[], None],
        on_done: Callable[[], None],
    ) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.OpenHandCursor)
        self._on_drag_delta = on_drag_delta
        self._on_released = on_released
        self._on_done = on_done
        self._last_global: QPoint | None = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._last_global = event.globalPos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._last_global is not None and (event.buttons() & Qt.LeftButton):
            cur = event.globalPos()
            d = cur - self._last_global
            self._last_global = cur
            self._on_drag_delta(int(d.x()), int(d.y()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._last_global is not None:
            self._last_global = None
            self.setCursor(Qt.OpenHandCursor)
            self._on_released()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
            self._on_done()
            return
        super().keyPressEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(2.0, 2.0, max(1.0, self.width() - 4.0), max(1.0, self.height() - 4.0))
        p.setBrush(QColor(13, 18, 28, 138))
        p.setPen(QPen(QColor("#6ee4f2"), 1.6, Qt.DashLine))
        p.drawRoundedRect(r, 10.0, 10.0)
        # Compact top grip label
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#f6e5a8"))
        p.drawText(QRectF(12.0, 4.0, max(1.0, self.width() - 24.0), 18.0), Qt.AlignLeft | Qt.AlignVCenter, f"✥ {tr('delta_calib_group_hdr')}")
        p.end()


class _DeltaSaveBarWindow(QWidget):
    """Compact floating toolbar shown while positioning pills (toggle Grouped vs Separate + Save)."""

    def __init__(
        self,
        on_done: Callable[[], None],
        on_toggle_group: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._on_done = on_done
        self._on_toggle_group = on_toggle_group
        self._group_mode = True
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 7, 10, 7)
        lay.setSpacing(8)
        self._lbl = QLabel(tr("delta_calib_save_bar"))
        self._lbl.setStyleSheet(
            "color: #f6e5a8; font-size: 10px; font-weight: bold; background: transparent; border: none;"
        )
        lay.addWidget(self._lbl)

        self._mode_btn = QPushButton(tr("delta_calib_mode_group"))
        self._mode_btn.setCursor(Qt.PointingHandCursor)
        self._mode_btn.setFixedHeight(24)
        self._mode_btn.clicked.connect(self._handle_toggle_group)
        lay.addWidget(self._mode_btn)

        self._btn = QPushButton(tr("delta_calib_save"))
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.setFixedHeight(24)
        self._btn.setStyleSheet(
            "QPushButton { background: rgba(102, 88, 54, 240); color: #fff6dc; "
            "border: 1px solid #e8d189; border-radius: 4px; font-size: 10px; font-weight: bold; padding: 0 10px; }"
            "QPushButton:hover { background: rgba(140, 120, 72, 250); }"
        )
        self._btn.clicked.connect(self._on_done)
        lay.addWidget(self._btn)
        self._style_mode_btn()

    def _handle_toggle_group(self) -> None:
        if self._on_toggle_group is not None:
            self._on_toggle_group()

    def _style_mode_btn(self) -> None:
        if self._group_mode:
            self._mode_btn.setText(tr("delta_calib_mode_group"))
            self._mode_btn.setStyleSheet(
                "QPushButton { background: rgba(28, 86, 102, 240); color: #e8fcff; "
                "border: 1px solid #6ee4f2; border-radius: 4px; font-size: 10px; font-weight: bold; padding: 0 10px; }"
                "QPushButton:hover { background: rgba(40, 114, 134, 250); }"
            )
        else:
            self._mode_btn.setText(tr("delta_calib_mode_separate"))
            self._mode_btn.setStyleSheet(
                "QPushButton { background: rgba(34, 42, 56, 235); color: #e4eaf2; "
                "border: 1px solid #6c7c94; border-radius: 4px; font-size: 10px; font-weight: bold; padding: 0 10px; }"
                "QPushButton:hover { background: rgba(50, 62, 82, 245); border-color: #e8d189; }"
            )

    def set_group_mode(self, grouped: bool) -> None:
        self._group_mode = bool(grouped)
        self._style_mode_btn()
        self._lbl.setText(tr("delta_calib_save_bar_group") if self._group_mode else tr("delta_calib_save_bar"))
        self.adjustSize()

    def refresh_text(self) -> None:
        self._lbl.setText(tr("delta_calib_save_bar_group") if self._group_mode else tr("delta_calib_save_bar"))
        self._style_mode_btn()
        self._btn.setText(tr("delta_calib_save"))
        self.adjustSize()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
            self._on_done()
            return
        super().keyPressEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.setBrush(QColor(16, 20, 28, 238))
        p.setPen(QPen(QColor("#e8d189"), 1.4))
        p.drawRoundedRect(r, 8, 8)
        p.end()


class _SingleDeltaLaneWindow(QWidget):
    """Permanently click-through 60 FPS Smash Bros. sliding combat pill (left, right, or top drop-in, 3s hold)."""

    LANE_W = 268
    LANE_H = 62
    SLIDE_IN_S = 0.22
    HOLD_S = 3.00
    SLIDE_OUT_S = 0.22
    DURATION_S = SLIDE_IN_S + HOLD_S + SLIDE_OUT_S
    COALESCE_S = 0.16

    def __init__(self, kind: str) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.kind = kind
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setFixedSize(self.LANE_W, self.LANE_H)
        self._items: list[dict[str, Any]] = []
        self._anchor: tuple[int, int] = (400, 500)
        self._side: str = "right"
        self._last_tick: float | None = None
        self._hover_alpha: float = 1.0
        self._hover_override: bool | None = None
        ico_nm = _DELTA_STAT_ICONS.get(kind, "spell")
        _, col_hex, _, _, _ = _DELTA_LANES[kind]
        self._stat_pm = load_game_qpixmap(ico_nm, 20, col_hex) or load_game_qpixmap("spell", 18, col_hex)

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

    def set_side(self, side: str) -> None:
        norm = _norm_delta_side(side)
        if norm != self._side:
            self._side = norm
            self.set_anchor(*self._anchor)
            self.update()

    def set_anchor(self, ax: int, ay: int) -> None:
        self._anchor = (int(ax), int(ay))
        self.move(int(ax) - self.LANE_W // 2, int(ay) - self.LANE_H // 2)

    def _format_texts(self, amount: int, armor_dmg: int = 0, hp_dmg: int = 0) -> tuple[str, str]:
        _, _col_hex, _hi_hex, _glow, suf = _DELTA_LANES[self.kind]
        if self.kind == "damage_taken":
            tot_s = fmt_int(amount) if amount >= 1000 else str(amount)
            if armor_dmg > 0:
                arm_s = fmt_int(armor_dmg) if armor_dmg >= 1000 else str(armor_dmg)
                hp_s = fmt_int(hp_dmg) if hp_dmg >= 1000 else str(hp_dmg)
                return f"-{tot_s}", f"🛡 {arm_s} Arm. · ❤ {hp_s} PdV"
            return f"-{tot_s} PdV", ""
        return f"+{fmt_int(amount) if amount >= 1000 else amount}{suf}", ""

    def push(
        self,
        amount: int,
        now_wall: float | None = None,
        armor_dmg: int = 0,
        hp_dmg: int = 0,
    ) -> None:
        if amount <= 0:
            return
        now = time.monotonic() if now_wall is None else float(now_wall)
        arm_v = max(0, int(armor_dmg))
        hp_v = max(0, int(hp_dmg)) if (armor_dmg > 0 or hp_dmg > 0) else int(amount)
        for it in reversed(self._items):
            if (now - float(it["created_wall"])) <= self.COALESCE_S:
                it["amount"] = int(it["amount"]) + int(amount)
                it["armor_dmg"] = int(it.get("armor_dmg", 0)) + arm_v
                it["hp_dmg"] = int(it.get("hp_dmg", 0)) + hp_v
                it["created_wall"] = now
                it["age"] = 0.0
                it["started"] = False
                it["glint_t"] = 0.0
                txt, sub = self._format_texts(int(it["amount"]), int(it["armor_dmg"]), int(it["hp_dmg"]))
                it["text"] = txt
                it["subtext"] = sub
                self.update()
                return
        # Keep ONE crisp pill per lane: if re-triggered while visible, smoothly pop-refresh & hold 3s!
        txt, sub = self._format_texts(int(amount), arm_v, hp_v)
        if self._items:
            it = self._items[-1]
            already_in = float(it.get("age", 0.0)) >= self.SLIDE_IN_S and float(it.get("age", 0.0)) < (self.SLIDE_IN_S + self.HOLD_S)
            it["amount"] = int(amount)
            it["armor_dmg"] = arm_v
            it["hp_dmg"] = hp_v
            it["created_wall"] = now
            it["age"] = self.SLIDE_IN_S if already_in else 0.0
            it["started"] = already_in
            it["glint_t"] = 0.0
            it["text"] = txt
            it["subtext"] = sub
        else:
            self._items = [
                {
                    "kind": self.kind,
                    "amount": int(amount),
                    "armor_dmg": arm_v,
                    "hp_dmg": hp_v,
                    "created_wall": now,
                    "age": 0.0,
                    "started": False,
                    "glint_t": 0.0,
                    "text": txt,
                    "subtext": sub,
                }
            ]
        self.set_anchor(*self._anchor)
        if not self.isVisible():
            self._last_tick = None
            self.show()
        self.raise_()
        if not self._anim_timer.isActive():
            self._last_tick = None
            self._anim_timer.start()
        self.update()

    def clear_items(self) -> None:
        self._items.clear()
        self._anim_timer.stop()
        self._last_tick = None
        self._hover_alpha = 1.0
        self.hide()

    def _tick_anim(self) -> None:
        now = time.monotonic()
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        # Cap dt to 35ms so DWM first-show never skips or teleports the slide animation
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now
        hovered = (
            self._hover_override
            if self._hover_override is not None
            else (self.isVisible() and self.frameGeometry().contains(QCursor.pos()))
        )
        target_h = 0.16 if hovered else 1.0
        step_h = min(1.0, dt * 11.0) if _animations_enabled() else 1.0
        self._hover_alpha += (target_h - self._hover_alpha) * step_h
        alive: list[dict[str, Any]] = []
        for it in self._items:
            if not it["started"]:
                it["started"] = True
                alive.append(it)
                continue
            it["age"] = float(it["age"]) + dt
            it["glint_t"] = min(1.0, float(it.get("glint_t", 1.0)) + dt / 0.36)
            if it["age"] < self.DURATION_S:
                alive.append(it)
        self._items = alive
        if not self._items:
            self._anim_timer.stop()
            self._last_tick = None
            self.hide()
            return
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._items:
            return
        it = self._items[-1]
        age = max(0.0, float(it["age"]))
        if age >= self.DURATION_S:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.LANE_W), float(self.LANE_H)

        # Fast Smash slide-in (0.22s OutCubic) -> 3.0s solid hold -> Fast slide-out (0.22s InCubic)
        if age < self.SLIDE_IN_S:
            u = age / self.SLIDE_IN_S
            e = 1.0 - (1.0 - u) ** 3
            slide_frac = 1.0 - e
            alpha = 0.20 + 0.80 * e
            hold_rem = 1.0
        elif age < (self.SLIDE_IN_S + self.HOLD_S):
            slide_frac = 0.0
            alpha = 1.0
            hold_rem = max(0.0, 1.0 - (age - self.SLIDE_IN_S) / self.HOLD_S)
        else:
            u = min(1.0, (age - self.SLIDE_IN_S - self.HOLD_S) / self.SLIDE_OUT_S)
            e = u ** 3
            slide_frac = e
            alpha = max(0.0, 1.0 - e * 0.85)
            hold_rem = 0.0

        if self._side == "top":
            dx, dy = 0.0, -h * slide_frac
        elif self._side == "left":
            dx, dy = -w * slide_frac, 0.0
        else:
            dx, dy = w * slide_frac, 0.0

        p.save()
        p.setOpacity(alpha * self._hover_alpha)
        p.translate(dx, dy)
        _paint_delta_pill_body(
            p,
            self.kind,
            self._side,
            str(it.get("text", "")),
            str(it.get("subtext", "")),
            self._stat_pm,
            w,
            h,
            hold_rem=hold_rem,
            glint_t=float(it.get("glint_t", 1.0)),
            edit_mode=False,
        )
        p.restore()
        p.end()


class FloatingDeltaOverlayWindow(QObject):
    """Coordinator for Smash sliding combat pills (left, right, or top drop-in) with real-pill grouped/separate calibration."""

    DURATION_S = _SingleDeltaLaneWindow.DURATION_S
    COALESCE_S = _SingleDeltaLaneWindow.COALESCE_S
    GROUP_GAP_V = 10
    GROUP_GAP_H = 14

    def __init__(
        self,
        on_position_saved: Callable[[dict[str, dict[str, int]]], None] | None = None,
        on_calibration_closed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(None)
        self._on_position_saved = on_position_saved
        self._on_calibration_closed = on_calibration_closed
        self._calibrating: bool = False
        self._group_mode: bool = True
        self._screen_index: int = 0
        self._side: str = "right"
        self._custom_positions: dict[str, tuple[int, int]] = {}
        self._sample_timers: list[QTimer] = []

        self._lanes: dict[str, _SingleDeltaLaneWindow] = {
            k: _SingleDeltaLaneWindow(k) for k in _DELTA_KIND_ORDER
        }
        self._group_container = _DeltaGroupContainerWindow(
            on_drag_delta=self._move_all_handles_by,
            on_released=self._commit_all_handles,
            on_done=lambda: self.set_calibrating(False),
        )
        self._group_container.hide()
        self._handles: dict[str, _DeltaHandleWindow] = {
            k: _DeltaHandleWindow(
                k,
                _DELTA_LANES[k][1],
                _DELTA_LANES[k][4].strip(),
                on_moved=self._on_handle_moved,
                on_done=lambda: self.set_calibrating(False),
                on_drag_delta=self._on_handle_drag_delta,
            )
            for k in _DELTA_KIND_ORDER
        }
        for h in self._handles.values():
            h.hide()
        self._save_bar = _DeltaSaveBarWindow(
            on_done=lambda: self.set_calibrating(False),
            on_toggle_group=self.toggle_group_mode,
        )
        self._save_bar.hide()
        self._apply_positions()

    @property
    def _items(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for k in _DELTA_KIND_ORDER:
            out.extend(self._lanes[k]._items)
        return out

    def _screen_rect(self) -> QRect:
        screens = QApplication.screens()
        if screens:
            idx = max(0, min(self._screen_index, len(screens) - 1))
            return screens[idx].availableGeometry()
        return QRect(0, 0, 1280, 720)

    def _default_anchor(self, kind: str) -> tuple[int, int]:
        rect = self._screen_rect()
        lane_idx = _DELTA_KIND_ORDER.index(kind) if kind in _DELTA_KIND_ORDER else 0
        n = len(_DELTA_KIND_ORDER)
        if self._side == "top":
            step_x = _SingleDeltaLaneWindow.LANE_W + self.GROUP_GAP_H
            total_w = n * _SingleDeltaLaneWindow.LANE_W + (n - 1) * self.GROUP_GAP_H
            start_cx = rect.left() + (rect.width() - total_w) // 2 + _SingleDeltaLaneWindow.LANE_W // 2
            ax = start_cx + lane_idx * step_x
            ay = rect.top() + _SingleDeltaLaneWindow.LANE_H // 2 + 12
            return (ax, ay)
        half_w = _SingleDeltaLaneWindow.LANE_W // 2
        if self._side == "left":
            ax = rect.left() + half_w + 8
        else:
            ax = rect.right() - half_w - 8
        ay = rect.top() + int(rect.height() * 0.34) + lane_idx * (_SingleDeltaLaneWindow.LANE_H + self.GROUP_GAP_V)
        return (ax, ay)

    def _anchor_for(self, kind: str) -> tuple[int, int]:
        return self._custom_positions.get(kind) or self._default_anchor(kind)

    def positions_dict(self) -> dict[str, dict[str, int]]:
        return {
            k: {"x": int(self._anchor_for(k)[0]), "y": int(self._anchor_for(k)[1])}
            for k in _DELTA_KIND_ORDER
        }

    def _apply_positions(self) -> None:
        for k in _DELTA_KIND_ORDER:
            ax, ay = self._anchor_for(k)
            self._lanes[k].set_side(self._side)
            self._lanes[k].set_anchor(ax, ay)
            self._handles[k].set_side(self._side)
            if not self._calibrating:
                self._handles[k].set_anchor(ax, ay)

    def _sync_group_container_geometry(self) -> None:
        if not self._calibrating:
            return
        if not self._group_mode:
            self._group_container.hide()
            return
        hw = _DeltaHandleWindow.HANDLE_W // 2
        hh = _DeltaHandleWindow.HANDLE_H // 2
        pts = [self._handles[k].anchor_pos() for k in _DELTA_KIND_ORDER]
        min_x = min(ax - hw for ax, _ in pts) - _DeltaGroupContainerWindow.PAD_X
        max_x = max(ax + hw for ax, _ in pts) + _DeltaGroupContainerWindow.PAD_X
        min_y = min(ay - hh for _, ay in pts) - _DeltaGroupContainerWindow.PAD_TOP
        max_y = max(ay + hh for _, ay in pts) + _DeltaGroupContainerWindow.PAD_BOT
        self._group_container.setGeometry(min_x, min_y, max(60, max_x - min_x), max(60, max_y - min_y))
        if not self._group_container.isVisible():
            self._group_container.show()
        self._group_container.raise_()
        for k in _DELTA_KIND_ORDER:
            self._handles[k].raise_()
        self._save_bar.raise_()

    def _arrange_grouped_around_current_center(self) -> None:
        """Align all 3 pills into a cleanly spaced horizontal (top) or vertical (left/right) container."""
        pts = [self._handles[k].anchor_pos() if self._calibrating else self._anchor_for(k) for k in _DELTA_KIND_ORDER]
        cx = int(round(sum(x for x, _ in pts) / max(1, len(pts))))
        cy = int(round(sum(y for _, y in pts) / max(1, len(pts))))
        n = len(_DELTA_KIND_ORDER)
        mid = (n - 1) / 2.0
        for idx, k in enumerate(_DELTA_KIND_ORDER):
            if self._side == "top":
                ax = int(round(cx + (idx - mid) * (_SingleDeltaLaneWindow.LANE_W + self.GROUP_GAP_H)))
                ay = cy
            else:
                ax = cx
                ay = int(round(cy + (idx - mid) * (_SingleDeltaLaneWindow.LANE_H + self.GROUP_GAP_V)))
            self._custom_positions[k] = (ax, ay)
            self._lanes[k].set_anchor(ax, ay)
            self._handles[k].set_anchor(ax, ay)

    def _move_all_handles_by(self, dx: int, dy: int) -> None:
        if dx == 0 and dy == 0:
            return
        for k in _DELTA_KIND_ORDER:
            ax, ay = self._handles[k].anchor_pos()
            nax, nay = ax + dx, ay + dy
            self._handles[k].set_anchor(nax, nay)
            self._custom_positions[k] = (nax, nay)
            self._lanes[k].set_anchor(nax, nay)
        if self._group_container.isVisible():
            self._group_container.move(self._group_container.x() + dx, self._group_container.y() + dy)

    def _on_handle_drag_delta(self, _kind: str, dx: int, dy: int) -> bool:
        if not self._group_mode:
            return False
        self._move_all_handles_by(dx, dy)
        return True

    def _commit_all_handles(self) -> None:
        for k in _DELTA_KIND_ORDER:
            ax, ay = self._handles[k].anchor_pos()
            self._custom_positions[k] = (ax, ay)
            self._lanes[k].set_anchor(ax, ay)
        if self._on_position_saved is not None:
            self._on_position_saved(self.positions_dict())

    def is_group_mode(self) -> bool:
        return self._group_mode

    def set_group_mode(self, grouped: bool) -> None:
        flag = bool(grouped)
        self._group_mode = flag
        self._save_bar.set_group_mode(flag)
        if self._calibrating:
            if flag:
                self._arrange_grouped_around_current_center()
                self._commit_all_handles()
            self._sync_group_container_geometry()
            self._position_save_bar()

    def toggle_group_mode(self) -> None:
        self.set_group_mode(not self._group_mode)

    def _position_save_bar(self) -> None:
        pts = [self._handles[k].anchor_pos() for k in _DELTA_KIND_ORDER]
        hw = _DeltaHandleWindow.HANDLE_W // 2
        hh = _DeltaHandleWindow.HANDLE_H // 2
        cx = int(sum(ax for ax, _ in pts) / len(pts))
        top_y = min(ay - hh for _, ay in pts) - (_DeltaGroupContainerWindow.PAD_TOP if self._group_mode else 0)
        bot_y = max(ay + hh for _, ay in pts) + (_DeltaGroupContainerWindow.PAD_BOT if self._group_mode else 0)
        rect = self._screen_rect()
        sb_x = max(rect.left() + 8, min(cx - self._save_bar.width() // 2, rect.right() - self._save_bar.width() - 8))
        # Prefer above the pills; if too close to top edge (e.g. side == "top"), place cleanly below!
        if top_y - self._save_bar.height() - 12 >= rect.top() + 8:
            sb_y = top_y - self._save_bar.height() - 12
        else:
            sb_y = min(rect.bottom() - self._save_bar.height() - 8, bot_y + 12)
        self._save_bar.move(sb_x, sb_y)
        self._save_bar.raise_()

    def configure(
        self,
        screen_index: int = 0,
        pos_cfg: dict[str, Any] | None = None,
        side: str | None = None,
    ) -> None:
        self._screen_index = int(screen_index)
        if side is not None:
            self._side = _norm_delta_side(side)
        parsed: dict[str, tuple[int, int]] = {}
        if isinstance(pos_cfg, dict):
            # Per-stat positions (new format)
            for k in _DELTA_KIND_ORDER:
                v = pos_cfg.get(k)
                if isinstance(v, dict) and "x" in v and "y" in v:
                    try:
                        parsed[k] = (int(v["x"]), int(v["y"]))
                    except (TypeError, ValueError):
                        pass
            # Backwards-compatible migration from legacy single {"x": ..., "y": ...}
            if not parsed and "x" in pos_cfg and "y" in pos_cfg:
                try:
                    bx, by = int(pos_cfg["x"]), int(pos_cfg["y"])
                    for k in _DELTA_KIND_ORDER:
                        parsed[k] = (int(bx + 440 * _DELTA_LANES[k][0]), int(by + 110))
                except (TypeError, ValueError):
                    pass
        self._custom_positions = parsed
        self._apply_positions()

    def set_lane_anchor(self, kind: str, ax: int, ay: int) -> None:
        if kind not in _DELTA_LANES:
            return
        self._custom_positions[kind] = (int(ax), int(ay))
        self._lanes[kind].set_anchor(int(ax), int(ay))
        self._handles[kind].set_anchor(int(ax), int(ay))
        if self._calibrating and self._group_mode:
            self._sync_group_container_geometry()

    def _on_handle_moved(self, kind: str, ax: int, ay: int) -> None:
        if self._group_mode:
            self._commit_all_handles()
            return
        self._custom_positions[kind] = (int(ax), int(ay))
        self._lanes[kind].set_anchor(int(ax), int(ay))
        if self._on_position_saved is not None:
            self._on_position_saved(self.positions_dict())

    def is_calibrating(self) -> bool:
        return self._calibrating

    def isVisible(self) -> bool:
        return any(w.isVisible() for w in self._lanes.values()) or self._calibrating

    def hide(self) -> None:
        for w in self._lanes.values():
            w.hide()

    def grab(self, kind: str = "damage_taken") -> QPixmap:
        return self._lanes.get(kind, next(iter(self._lanes.values()))).grab()

    def set_calibrating(self, enabled: bool) -> None:
        flag = bool(enabled)
        if flag == self._calibrating:
            return
        self._calibrating = flag
        if flag:
            # Hide live animations while editing so the real draggable preview pills are unobstructed
            for w in self._lanes.values():
                w.clear_items()
            for k in _DELTA_KIND_ORDER:
                ax, ay = self._anchor_for(k)
                h = self._handles[k]
                h.set_side(self._side)
                h.set_anchor(ax, ay)
                h.show()
            self._save_bar.set_group_mode(self._group_mode)
            self._save_bar.refresh_text()
            self._sync_group_container_geometry()
            self._position_save_bar()
            self._save_bar.show()
            self._save_bar.raise_()
        else:
            for k in _DELTA_KIND_ORDER:
                h = self._handles[k]
                ax, ay = h.anchor_pos()
                self._custom_positions[k] = (ax, ay)
                self._lanes[k].set_anchor(ax, ay)
                h.hide()
            self._group_container.hide()
            self._save_bar.hide()
            if self._on_position_saved is not None:
                self._on_position_saved(self.positions_dict())
            if self._on_calibration_closed is not None:
                self._on_calibration_closed()
            self.push_delta("damage_taken", 1450, armor_dmg=600, hp_dmg=850)

    def _cancel_sample_timers(self) -> None:
        for t in self._sample_timers:
            t.stop()
            t.deleteLater()
        self._sample_timers.clear()

    def push_delta(
        self,
        kind: str,
        amount: int,
        now_wall: float | None = None,
        armor_dmg: int = 0,
        hp_dmg: int = 0,
    ) -> None:
        lane = self._lanes.get(kind)
        if lane is None or amount <= 0:
            return
        lane.set_side(self._side)
        lane.set_anchor(*self._anchor_for(kind))
        lane.push(int(amount), now_wall=now_wall, armor_dmg=int(armor_dmg), hp_dmg=int(hp_dmg))

    def trigger_sample(self, now_wall: float | None = None) -> None:
        """Preview incoming hit (armor/HP split), heal, and armor pills sequentially."""
        self._cancel_sample_timers()
        if self._calibrating:
            for h in self._handles.values():
                h.hide()
            self._group_container.hide()
            self._save_bar.hide()
            self._calibrating = False
            if self._on_calibration_closed is not None:
                self._on_calibration_closed()
        seq = (
            ("damage_taken", 1450, 600, 850),
            ("heal", 1250, 0, 0),
            ("armor", 650, 0, 0),
        )
        fk, fa, farm, fhp = seq[0]
        self.push_delta(fk, fa, now_wall=now_wall, armor_dmg=farm, hp_dmg=fhp)
        if now_wall is not None:
            return
        for idx, (kind, amt, arm_d, hp_d) in enumerate(seq[1:], start=1):
            t = QTimer(self)
            t.setSingleShot(True)
            t.timeout.connect(lambda k=kind, a=amt, ad=arm_d, hd=hp_d: self.push_delta(k, a, armor_dmg=ad, hp_dmg=hd))
            t.start(idx * 420)
            self._sample_timers.append(t)

    def clear_items(self) -> None:
        self._cancel_sample_timers()
        for w in self._lanes.values():
            w.clear_items()

    def close(self) -> None:
        self._cancel_sample_timers()
        for w in self._lanes.values():
            w.clear_items()
            w.close()
        for h in self._handles.values():
            h.close()
        self._group_container.close()
        self._save_bar.close()


class ScreenVignetteOverlayWindow(QWidget):
    """Fullscreen click-through combat feedback flash.

    Layered painted effects over a soft edge vignette: blood splatter on
    hits, rising green magic lines on armor gains, and floating blue hearts
    with sparkles on heals.
    """

    RAMP_IN_S = 0.10
    HOLD_S = 0.30
    FADE_OUT_S = 0.85
    TOTAL_S = RAMP_IN_S + HOLD_S + FADE_OUT_S
    _PALETTE: dict[str, tuple[tuple[int, int, int], int]] = {
        "damage_taken": ((168, 30, 46), 54),
        "heal": ((62, 140, 235), 44),
        "armor": ((58, 198, 128), 44),
    }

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
        self._kind: str = "damage_taken"
        self._age: float = self.TOTAL_S
        self._started: bool = False
        self._last_tick: float | None = None
        self._screen_index: int = 0
        self._fx: list[dict[str, Any]] = []
        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick)

    def _apply_click_through_win32(self) -> None:
        if sys.platform != "win32":
            return
        try:
            import ctypes

            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_NOACTIVATE = 0x08000000
            u32 = ctypes.windll.user32
            style = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE)
        except Exception:
            pass

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._apply_click_through_win32()

    def flash(self, kind: str, screen_index: int = 0) -> None:
        if kind not in self._PALETTE:
            return
        self._kind = kind
        self._screen_index = int(screen_index)
        screens = QApplication.screens()
        if screens:
            idx = max(0, min(self._screen_index, len(screens) - 1))
            rect = screens[idx].geometry()
        else:
            rect = QRect(0, 0, 1280, 720)
        if self.geometry() != rect:
            self.setGeometry(rect)
        self._spawn_fx(kind, float(rect.width()), float(rect.height()))
        self._age = 0.0
        self._started = False
        self._last_tick = None
        if not self.isVisible():
            self.show()
        self.raise_()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()

    def stop(self) -> None:
        self._anim_timer.stop()
        self._age = self.TOTAL_S
        self._last_tick = None
        self._fx = []
        self.hide()

    def _tick(self) -> None:
        now = time.monotonic()
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now
        if not self._started:
            self._started = True
            self.update()
            return
        self._age += dt
        if self._age >= self.TOTAL_S:
            self.stop()
            return
        self.update()

    def _envelope(self) -> float:
        age = self._age
        if age < self.RAMP_IN_S:
            return max(0.0, age / max(0.001, self.RAMP_IN_S))
        rel = age - self.RAMP_IN_S
        if rel < self.HOLD_S:
            return 1.0
        u = min(1.0, (rel - self.HOLD_S) / max(0.001, self.FADE_OUT_S))
        return (1.0 - u) ** 1.6

    @staticmethod
    def _palpha(prog: float) -> float:
        if prog <= 0.0 or prog >= 1.0:
            return 0.0
        return min(1.0, prog / 0.12) * min(1.0, (1.0 - prog) / 0.32)

    def _spawn_fx(self, kind: str, w: float, h: float) -> None:
        rnd = random.Random()
        fx: list[dict[str, Any]] = []

        def band_x() -> float:
            return (rnd.uniform(0.015, 0.14) if rnd.random() < 0.5 else rnd.uniform(0.86, 0.985)) * w

        def bottom_pt() -> tuple[float, float]:
            return rnd.uniform(0.02, 0.98) * w, rnd.uniform(0.80, 0.985) * h

        def edge_pt() -> tuple[float, float]:
            zone = rnd.random()
            if zone < 0.36:
                return rnd.uniform(0.02, 0.98) * w, rnd.uniform(0.80, 0.99) * h
            if zone < 0.52:
                return rnd.uniform(0.02, 0.98) * w, rnd.uniform(0.01, 0.19) * h
            if zone < 0.76:
                return rnd.uniform(0.01, 0.14) * w, rnd.uniform(0.04, 0.96) * h
            return rnd.uniform(0.86, 0.99) * w, rnd.uniform(0.04, 0.96) * h

        if kind == "damage_taken":
            # Blood splatter confined to screen edges: bottom band + side strips
            for _ in range(17):
                if rnd.random() < 0.72:
                    x, y = bottom_pt()
                else:
                    x, y = band_x(), rnd.uniform(0.18, 0.97) * h
                fx.append({
                    "t": "splat", "x": x, "y": y,
                    "r": rnd.uniform(0.005, 0.019) * min(w, h),
                    "delay": rnd.uniform(0.0, 0.20), "dur": rnd.uniform(0.60, 0.95),
                    "seed": rnd.random(),
                })
            for _ in range(8):
                if rnd.random() < 0.6:
                    x, y = bottom_pt()
                    y = max(y, h * 0.74)
                else:
                    x, y = band_x(), rnd.uniform(0.15, 0.85) * h
                fx.append({
                    "t": "drip", "x": x, "y": y,
                    "ln": rnd.uniform(0.04, 0.13) * h, "wd": rnd.uniform(1.6, 3.6),
                    "delay": rnd.uniform(0.04, 0.34), "dur": rnd.uniform(0.62, 0.92),
                })
        elif kind == "armor":
            # Green magic lines rising along edges: short pillars on bottom band,
            # taller energy columns inside the left/right strips
            for i in range(20):
                if rnd.random() < 0.55:
                    x = (0.04 + 0.92 * (i + rnd.uniform(-0.3, 0.3)) / 19.0) * w
                    hh = rnd.uniform(0.09, 0.20) * h
                else:
                    x = band_x()
                    hh = rnd.uniform(0.30, 0.58) * h
                fx.append({
                    "t": "rline", "x": x, "hh": hh,
                    "wd": rnd.uniform(1.4, 3.8),
                    "delay": rnd.uniform(0.0, 0.50), "dur": rnd.uniform(0.58, 0.88),
                    "ph": rnd.uniform(0.0, math.tau),
                })
        else:  # heal
            # Blue hearts floating up inside the side edge strips + sparkles on all edges
            for _ in range(9):
                fx.append({
                    "t": "heart", "x": band_x(), "y": h * rnd.uniform(0.68, 0.90),
                    "s": rnd.uniform(0.014, 0.028) * min(w, h),
                    "rise": rnd.uniform(0.12, 0.30) * h,
                    "delay": rnd.uniform(0.0, 0.42), "dur": rnd.uniform(0.72, 1.0),
                    "ph": rnd.uniform(0.0, math.tau),
                })
            for _ in range(18):
                sx, sy = edge_pt()
                fx.append({
                    "t": "spark", "x": sx, "y": sy,
                    "s": rnd.uniform(0.005, 0.013) * min(w, h),
                    "delay": rnd.uniform(0.0, 0.55), "dur": rnd.uniform(0.55, 0.95),
                    "ph": rnd.uniform(0.0, math.tau),
                })
        self._fx = fx

    @staticmethod
    def _heart_path(cx: float, cy: float, s: float) -> QPainterPath:
        path = QPainterPath()
        path.moveTo(cx, cy + s * 0.32)
        path.cubicTo(cx - s * 0.60, cy + s * 0.02, cx - s * 0.52, cy - s * 0.44, cx - s * 0.24, cy - s * 0.40)
        path.cubicTo(cx - s * 0.08, cy - s * 0.37, cx, cy - s * 0.30, cx, cy - s * 0.16)
        path.cubicTo(cx, cy - s * 0.30, cx + s * 0.08, cy - s * 0.37, cx + s * 0.24, cy - s * 0.40)
        path.cubicTo(cx + s * 0.52, cy - s * 0.44, cx + s * 0.60, cy + s * 0.02, cx, cy + s * 0.32)
        path.closeSubpath()
        return path

    @staticmethod
    def _spark_path(cx: float, cy: float, r: float) -> QPainterPath:
        k = r * 0.22
        path = QPainterPath()
        path.moveTo(cx, cy - r)
        path.quadTo(cx + k, cy - k, cx + r, cy)
        path.quadTo(cx + k, cy + k, cx, cy + r)
        path.quadTo(cx - k, cy + k, cx - r, cy)
        path.quadTo(cx - k, cy - k, cx, cy - r)
        path.closeSubpath()
        return path

    def _paint_vignette(self, p: QPainter, env: float, w: float, h: float) -> None:
        rgb, max_a = self._PALETTE.get(self._kind, ((168, 30, 46), 54))
        peak = int(round(max_a * env))
        if peak <= 1:
            return
        r, g, b = rgb
        mid = int(peak * 0.36)
        edge_x = max(56.0, min(190.0, w * 0.11))
        edge_y = max(48.0, min(155.0, h * 0.13))
        for rect, x0, y0, x1, y1 in (
            (QRectF(0.0, 0.0, w, edge_y), 0.0, 0.0, 0.0, edge_y),
            (QRectF(0.0, h - edge_y, w, edge_y), 0.0, h, 0.0, h - edge_y),
            (QRectF(0.0, 0.0, edge_x, h), 0.0, 0.0, edge_x, 0.0),
            (QRectF(w - edge_x, 0.0, edge_x, h), w, 0.0, w - edge_x, 0.0),
        ):
            grad = QLinearGradient(x0, y0, x1, y1)
            grad.setColorAt(0.0, QColor(r, g, b, peak))
            grad.setColorAt(0.45, QColor(r, g, b, mid))
            grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.fillRect(rect, grad)

    def _paint_splat(self, p: QPainter, fx: dict[str, Any], a: float, prog: float) -> None:
        x, y, r = float(fx["x"]), float(fx["y"]), float(fx["r"])
        seed = float(fx["seed"])
        sc = 0.35 + 0.65 * min(1.0, prog / 0.22)
        rx = r * sc * (1.15 + 0.30 * seed)
        ry = r * sc * (0.78 + 0.28 * ((seed * 5.0) % 1.0))
        alpha = int(225 * a)
        p.setBrush(QColor(148, 20, 34, alpha))
        p.drawEllipse(QRectF(x - rx, y - ry, rx * 2, ry * 2))
        for k in range(2):
            ang = seed * 6.283 + k * 2.4
            d = r * sc * (1.5 + 0.6 * k)
            sr = r * sc * 0.34
            p.drawEllipse(QRectF(x + math.cos(ang) * d - sr, y + math.sin(ang) * d * 0.7 - sr, sr * 2, sr * 2))
        hr = r * sc * 0.5
        p.setBrush(QColor(240, 100, 108, int(alpha * 0.45)))
        p.drawEllipse(QRectF(x - rx * 0.5 - hr * 0.4, y - ry * 0.6 - hr * 0.4, hr * 2, hr * 2))

    def _paint_drip(self, p: QPainter, fx: dict[str, Any], a: float, prog: float) -> None:
        x, y = float(fx["x"]), float(fx["y"])
        ln, wd = float(fx["ln"]), float(fx["wd"])
        hgt = ln * min(1.0, prog * 1.7)
        if hgt <= 1.0:
            return
        alpha = int(215 * a)
        grad = QLinearGradient(x, y, x, y + hgt)
        grad.setColorAt(0.0, QColor(198, 36, 52, alpha))
        grad.setColorAt(0.75, QColor(178, 28, 44, int(alpha * 0.7)))
        grad.setColorAt(1.0, QColor(160, 24, 38, 0))
        p.fillRect(QRectF(x - wd * 0.5, y, wd, hgt), grad)
        p.setBrush(QColor(206, 40, 56, alpha))
        p.drawEllipse(QRectF(x - wd, y - wd, wd * 2, wd * 2))

    def _paint_rline(self, p: QPainter, fx: dict[str, Any], a: float, prog: float, age: float) -> None:
        x, hh, wd = float(fx["x"]), float(fx["hh"]), float(fx["wd"])
        h = float(self.height())
        grow = 1.0 - (1.0 - min(1.0, prog * 1.35)) ** 2
        top = h - hh * grow
        pulse = 0.72 + 0.28 * math.sin(age * 5.5 + float(fx["ph"]))
        alpha = int(215 * a * pulse)
        if alpha <= 2 or hh * grow <= 2.0:
            return
        for widen, afac in ((3.0, 0.30), (1.0, 1.0)):
            grad = QLinearGradient(0.0, top, 0.0, h + 2.0)
            grad.setColorAt(0.0, QColor(160, 252, 196, int(alpha * afac)))
            grad.setColorAt(0.4, QColor(100, 226, 152, int(alpha * afac * 0.7)))
            grad.setColorAt(1.0, QColor(70, 200, 128, 0))
            p.fillRect(QRectF(x - wd * widen, top, wd * widen * 2, h + 2.0 - top), grad)
        tip_r = wd * 2.4
        p.setBrush(QColor(215, 255, 228, int(alpha * 0.85)))
        p.drawEllipse(QRectF(x - tip_r, top - tip_r, tip_r * 2, tip_r * 2))

    def _paint_heart(self, p: QPainter, fx: dict[str, Any], a: float, prog: float, age: float) -> None:
        x, y, s = float(fx["x"]), float(fx["y"]), float(fx["s"])
        ease = 1.0 - (1.0 - min(1.0, prog)) ** 2
        yy = y - float(fx["rise"]) * ease
        xx = x + math.sin(age * 1.9 + float(fx["ph"])) * float(self.width()) * 0.005
        sc = s * (0.85 + 0.15 * math.sin(prog * math.pi))
        alpha = int(235 * a)
        glow = QRadialGradient(xx, yy, sc * 1.9)
        glow.setColorAt(0.0, QColor(110, 180, 255, int(alpha * 0.30)))
        glow.setColorAt(1.0, QColor(110, 180, 255, 0))
        p.setBrush(glow)
        p.drawEllipse(QRectF(xx - sc * 1.9, yy - sc * 1.9, sc * 3.8, sc * 3.8))
        hg = QLinearGradient(xx, yy - sc * 0.45, xx, yy + sc * 0.35)
        hg.setColorAt(0.0, QColor(168, 218, 255, alpha))
        hg.setColorAt(1.0, QColor(78, 142, 240, int(alpha * 0.92)))
        p.setBrush(hg)
        p.drawPath(self._heart_path(xx, yy, sc))

    def _paint_spark(self, p: QPainter, fx: dict[str, Any], a: float, age: float) -> None:
        x, y, s = float(fx["x"]), float(fx["y"]), float(fx["s"])
        tw = 0.30 + 0.70 * abs(math.sin(age * 4.2 + float(fx["ph"])))
        alpha = int(240 * a * tw)
        if alpha <= 2:
            return
        p.setBrush(QColor(208, 234, 255, alpha))
        p.drawPath(self._spark_path(x, y, s * (0.75 + 0.45 * tw)))

    def paintEvent(self, _event) -> None:
        if self._age >= self.TOTAL_S:
            return
        w, h = float(self.width()), float(self.height())
        if w <= 2 or h <= 2:
            return
        env = self._envelope()
        if env <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        self._paint_vignette(p, env, w, h)
        if self._fx:
            age = self._age
            for fx in self._fx:
                prog = (age - float(fx["delay"])) / max(0.05, float(fx["dur"]) * self.TOTAL_S)
                a = env * self._palpha(prog)
                if a <= 0.015:
                    continue
                t = fx["t"]
                if t == "splat":
                    self._paint_splat(p, fx, a, prog)
                elif t == "drip":
                    self._paint_drip(p, fx, a, prog)
                elif t == "rline":
                    self._paint_rline(p, fx, a, prog, age)
                elif t == "heart":
                    self._paint_heart(p, fx, a, prog, age)
                elif t == "spark":
                    self._paint_spark(p, fx, a, age)
        p.end()


def _fmt_eta_minutes(mins: float) -> str:
    if mins < 60.0:
        return f"{int(round(mins))} min"
    if mins < 1440.0:
        return f"{int(round(mins / 60.0))} h"
    return f"{int(round(mins / 1440.0))} d"


class XpProgressBannerWindow(QWidget):
    """Bottom-right click-through vertical XP progress banner with silky frame-stepped 60 FPS animation."""

    BANNER_W = 120
    BANNER_H = 360
    TOTAL_S = 5.45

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
        self.setFixedSize(self.BANNER_W, self.BANNER_H)

        self._xp_gained: int = 0
        self._levels: int = 0
        self._prev_pct: float = 0.0
        self._target_pct: float = 0.0
        self._anim_pct: float = 0.0
        self._disp_xp: int = 0
        self._right_text: str = ""
        self._screen_index: int = 0
        self._anim_t: float = 0.0
        self._last_tick: float | None = None
        self._painted_once: bool = False
        self._base_pos: tuple[int, int] = (0, 0)
        self._card_cache: dict[bool, QPixmap] = {}

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

    def _compute_anchor(self, screen_index: int) -> tuple[int, int]:
        screens = QApplication.screens()
        if screens:
            idx = max(0, min(int(screen_index), len(screens) - 1))
            rect = screens[idx].availableGeometry()
        else:
            rect = QRect(0, 0, 1280, 720)
        x = rect.right() - self.BANNER_W - 30
        y = rect.bottom() - self.BANNER_H - 30
        return (x, y)

    def show_xp_gain(
        self,
        xp_gained: int,
        levels: int = 0,
        prev_pct: float = 0.0,
        new_pct: float = 0.0,
        eta_fights: int | None = None,
        eta_minutes: float | None = None,
        xp_to_next: int = 0,
        screen_index: int = 0,
    ) -> None:
        if xp_gained <= 0 and levels <= 0:
            return
        self._xp_gained = int(xp_gained)
        self._levels = int(levels)
        self._prev_pct = max(0.0, min(1.0, float(prev_pct)))
        self._target_pct = max(self._prev_pct, min(1.0, float(new_pct)))
        self._anim_pct = self._prev_pct
        self._disp_xp = self._xp_gained
        self._screen_index = int(screen_index)

        eta_parts: list[str] = []
        if eta_fights is not None and eta_fights > 0:
            eta_parts.append(tr("xp_banner_eta_fights", fights=int(eta_fights)))
        if eta_minutes is not None and eta_minutes >= 1.0:
            eta_parts.append(_fmt_eta_minutes(eta_minutes))
        if not eta_parts and xp_to_next > 0:
            eta_parts.append(tr("xp_banner_remaining", xp=fmt_compact(xp_to_next)))
        self._right_text = " · ".join(eta_parts)

        self._base_pos = self._compute_anchor(screen_index)
        self._anim_t = 0.0
        self._last_tick = None
        self._painted_once = False
        self.move(self._base_pos[0], self._base_pos[1])
        self.show()
        self.raise_()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()

    def trigger_sample(self, screen_index: int = 0) -> None:
        self.show_xp_gain(
            xp_gained=18_450_000,
            levels=0,
            prev_pct=0.42,
            new_pct=0.58,
            eta_fights=6,
            eta_minutes=11.0,
            xp_to_next=78_000_000,
            screen_index=screen_index,
        )

    def _tick_anim(self) -> None:
        now = time.monotonic()
        if not self._painted_once:
            # Wait for the OS/DWM to paint frame 0 before advancing clock so entrance never starts halfway
            self._last_tick = now
            self.update()
            return
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now
        self._anim_t += dt
        if self._anim_t >= self.TOTAL_S:
            self._anim_timer.stop()
            self._last_tick = None
            self.hide()
            return
        self.update()

    def _get_card_bg(self, lvlup: bool) -> QPixmap:
        cached = self._card_cache.get(lvlup)
        if cached is not None:
            return cached
        pm = QPixmap(self.BANNER_W, self.BANNER_H)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        card = QRectF(8.0, 8.0, self.BANNER_W - 16.0, self.BANNER_H - 18.0)
        cut = 13.0

        # Chamfered Smash Ultimate XP Victory plaque
        path = QPainterPath()
        path.moveTo(card.left(), card.top())
        path.lineTo(card.right() - cut, card.top())
        path.lineTo(card.right(), card.top() + cut)
        path.lineTo(card.right(), card.bottom())
        path.lineTo(card.left() + cut, card.bottom())
        path.lineTo(card.left(), card.bottom() - cut)
        path.closeSubpath()

        # Soft drop shadow
        p.save()
        p.translate(0.0, 3.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 115))
        p.drawPath(path)
        p.restore()

        p.save()
        p.setClipPath(path)
        bg = QLinearGradient(card.left(), card.top(), card.right(), card.bottom())
        bg.setColorAt(0.0, QColor(32, 38, 52, 248))
        bg.setColorAt(0.55, QColor(19, 23, 33, 250))
        bg.setColorAt(1.0, QColor(12, 16, 22, 252))
        p.fillPath(path, bg)

        # Diagonal Smash energy slashes (Emerald/Teal for XP, Bright Gold for Level-Up!)
        c_main = QColor("#ffd85c" if lvlup else "#5ee896")
        c_sub = QColor("#fff0b4" if lvlup else "#56d4e6")
        p.setPen(Qt.NoPen)
        for x_frac, width_px, alpha_s, col_s in (
            (0.28, 48.0, 22, c_main),
            (0.40, 14.0, 32, c_sub),
            (0.76, 56.0, 16, c_main),
        ):
            sl = QPainterPath()
            x0 = card.left() + card.width() * x_frac
            sl.moveTo(x0, card.top())
            sl.lineTo(x0 + width_px, card.top())
            sl.lineTo(x0 + width_px - card.height() * 0.65, card.bottom())
            sl.lineTo(x0 - card.height() * 0.65, card.bottom())
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

        # Bold slanted left Smash emblem slash
        left_sl = QPainterPath()
        left_sl.moveTo(card.left(), card.top())
        left_sl.lineTo(card.left() + 14.0, card.top())
        left_sl.lineTo(card.left() + 6.0, card.bottom())
        left_sl.lineTo(card.left(), card.bottom())
        left_sl.closeSubpath()
        lg = QLinearGradient(0, card.top(), 0, card.bottom())
        lg.setColorAt(0.0, c_sub)
        lg.setColorAt(1.0, c_main)
        p.fillPath(left_sl, lg)

        p.setPen(QPen(QColor(255, 248, 220, 56 if not lvlup else 96), 1.2))
        p.drawLine(QPointF(card.left() + 16, card.top() + 1.5), QPointF(card.right() - cut - 4, card.top() + 1.5))
        p.restore()

        border_grad = QLinearGradient(card.left(), card.top(), card.right(), card.bottom())
        if lvlup:
            border_grad.setColorAt(0.0, QColor("#fff4b2"))
            border_grad.setColorAt(0.5, QColor("#f2c852"))
            border_grad.setColorAt(1.0, QColor("#fff4b2"))
        else:
            border_grad.setColorAt(0.0, QColor("#f6dc7e"))
            border_grad.setColorAt(0.5, QColor("#5ee896"))
            border_grad.setColorAt(1.0, QColor("#56d4e6"))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(border_grad, 1.7))
        p.drawPath(path)
        p.end()
        self._card_cache[lvlup] = pm
        return pm

    def _draw_star_emblem(self, p: QPainter, cx: float, cy: float, radius: float, lvlup: bool, pulse: float) -> None:
        halo_col = QColor("#ffdf70" if lvlup else "#62e88a")
        halo_col.setAlpha(int(round(85 + 55 * pulse)))
        halo_zero = QColor(halo_col)
        halo_zero.setAlpha(0)
        h_grad = QRadialGradient(QPointF(cx, cy), radius * 1.45)
        h_grad.setColorAt(0.0, halo_col)
        h_grad.setColorAt(1.0, halo_zero)
        p.setPen(Qt.NoPen)
        p.setBrush(h_grad)
        p.drawEllipse(QPointF(cx, cy), radius * 1.45, radius * 1.45)

        med_grad = QRadialGradient(QPointF(cx, cy - radius * 0.25), radius * 1.15)
        med_grad.setColorAt(0.0, QColor("#39342a" if lvlup else "#24343c"))
        med_grad.setColorAt(0.7, QColor("#181c24"))
        med_grad.setColorAt(1.0, QColor("#0d1016"))
        p.setBrush(med_grad)
        p.setPen(QPen(QColor("#fae182" if lvlup else "#b89f63"), 1.7))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        s_out = radius * 0.62
        s_in = radius * 0.22
        star = QPainterPath()
        pts = [
            QPointF(cx, cy - s_out),
            QPointF(cx + s_in, cy - s_in),
            QPointF(cx + s_out, cy),
            QPointF(cx + s_in, cy + s_in),
            QPointF(cx, cy + s_out),
            QPointF(cx - s_in, cy + s_in),
            QPointF(cx - s_out, cy),
            QPointF(cx - s_in, cy - s_in),
        ]
        star.moveTo(pts[0])
        for pt in pts[1:]:
            star.lineTo(pt)
        star.closeSubpath()
        st_grad = QLinearGradient(cx, cy - s_out, cx, cy + s_out)
        if lvlup:
            st_grad.setColorAt(0.0, QColor("#fffbe0"))
            st_grad.setColorAt(0.5, QColor("#f7d96c"))
            st_grad.setColorAt(1.0, QColor("#c89332"))
        else:
            st_grad.setColorAt(0.0, QColor("#e8ffe0"))
            st_grad.setColorAt(0.5, QColor("#7cf086"))
            st_grad.setColorAt(1.0, QColor("#32b898"))
        p.setPen(Qt.NoPen)
        p.setBrush(st_grad)
        p.drawPath(star)

    def paintEvent(self, _event) -> None:
        self._painted_once = True
        elapsed = max(0.0, self._anim_t)
        if elapsed >= self.TOTAL_S:
            return

        # Smooth frame-stepped choreography starting cleanly at elapsed=0.0
        if elapsed < 0.30:
            t_in = elapsed / 0.30
            e_in = 1.0 - (1.0 - t_in) ** 3
            alpha = 0.08 + 0.92 * e_in
            x_slide = (1.0 - e_in) * 18.0
        elif elapsed < 4.82:
            alpha = 1.0
            x_slide = 0.0
        else:
            t_out = min(1.0, (elapsed - 4.82) / (self.TOTAL_S - 4.82))
            e_out = t_out * t_out * t_out
            alpha = max(0.0, 1.0 - e_out)
            x_slide = e_out * 12.0

        if elapsed <= 0.22:
            bar_t = 0.0
            count_t = 0.0 if elapsed <= 0.02 else (elapsed / 0.22) * 0.18
        elif elapsed < 1.34:
            u = (elapsed - 0.22) / 1.12
            bar_t = 1.0 - (1.0 - u) ** 3
            count_t = min(1.0, 0.18 + 0.82 * bar_t)
        else:
            bar_t = 1.0
            count_t = 1.0

        self._anim_pct = self._prev_pct + (self._target_pct - self._prev_pct) * bar_t
        self._disp_xp = (
            max(1, int(round(self._xp_gained * max(0.05, count_t)))) if self._xp_gained > 0 else 0
        )

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setOpacity(alpha)
        p.translate(x_slide, 0.0)

        card = QRectF(8.0, 8.0, self.BANNER_W - 16.0, self.BANNER_H - 18.0)
        lvlup = self._levels > 0

        # 1-2. Cached obsidian Wakfu plaque + drop shadow
        p.drawPixmap(0, 0, self._get_card_bg(lvlup))

        # 3. Top-center Wakfu Star Medallion
        pulse = max(0.0, 1.0 - abs(elapsed - 0.78) * 0.9) if elapsed < 1.9 else 0.15
        self._draw_star_emblem(p, card.center().x(), card.top() + 32.0, 16.0, lvlup, pulse)

        # 4. XP gained label metrics (drawn diagonally across the bar below)
        avail_w = card.width() - 14.0
        if lvlup:
            left_txt = tr("xp_banner_lvlup", lvls=self._levels, xp=fmt_compact(self._disp_xp))
            left_col = QColor("#fae38c")
        else:
            left_txt = f"+{fmt_compact(self._disp_xp)} XP"
            left_col = QColor("#92f77e")

        # 5. ETA pill centered under the XP text, capped to card width
        if self._right_text:
            f_eta = QFont("Segoe UI", 7, QFont.Bold)
            p.setFont(f_eta)
            max_eta = card.width() - 8.0
            eta_txt = p.fontMetrics().elidedText(
                self._right_text, Qt.ElideRight, int(max_eta - 14.0)
            )
            eta_w = min(p.fontMetrics().horizontalAdvance(eta_txt) + 14.0, max_eta)
            pill_r = QRectF(card.center().x() - eta_w / 2.0, card.top() + 56.0, eta_w, 18.0)
            p.setBrush(QColor(255, 232, 168, 22))
            p.setPen(QPen(QColor("#695d44"), 1.0))
            p.drawRoundedRect(pill_r, 9.0, 9.0)
            p.setPen(QColor("#efe5ca"))
            p.drawText(pill_r, Qt.AlignCenter, eta_txt)

        # 6. Vertical XP capsule bar filling bottom-up, lower part of card
        delta_pct = int(round((self._target_pct - self._prev_pct) * 100.0))
        bar_r = QRectF(card.center().x() - 10.0, card.top() + 102.0, 20.0, card.height() - 146.0)

        track_bg = QLinearGradient(bar_r.left(), bar_r.top(), bar_r.left(), bar_r.bottom())
        track_bg.setColorAt(0.0, QColor(18, 23, 31, 240))
        track_bg.setColorAt(1.0, QColor(8, 11, 16, 245))
        p.setBrush(track_bg)
        p.setPen(QPen(QColor("#384452"), 1.1))
        p.drawRoundedRect(bar_r, 10.0, 10.0)

        inner = bar_r.adjusted(2.0, 2.0, -2.0, -2.0)
        clip_path = QPainterPath()
        clip_path.addRoundedRect(inner, 8.0, 8.0)

        def _fy(pct: float) -> float:
            return inner.bottom() - inner.height() * max(0.0, min(1.0, pct))

        p.save()
        p.setClipPath(clip_path)

        if self._prev_pct > 0.001:
            fy0 = _fy(self._prev_pct)
            base_g = QLinearGradient(inner.left(), inner.bottom(), inner.left(), fy0)
            base_g.setColorAt(0.0, QColor("#185e73"))
            base_g.setColorAt(0.5, QColor("#2589a3"))
            base_g.setColorAt(1.0, QColor("#39b9d4"))
            p.setPen(Qt.NoPen)
            p.setBrush(base_g)
            p.drawRect(QRectF(inner.left(), fy0, inner.width(), inner.bottom() - fy0))

        if self._anim_pct > self._prev_pct + 0.001:
            gy0 = _fy(self._anim_pct)
            gy1 = _fy(self._prev_pct)
            gain_g = QLinearGradient(inner.left(), gy1, inner.left(), gy0)
            gain_g.setColorAt(0.0, QColor("#5ce680"))
            gain_g.setColorAt(0.65, QColor("#e6d870"))
            gain_g.setColorAt(1.0, QColor("#fff3b0"))
            p.setPen(Qt.NoPen)
            p.setBrush(gain_g)
            p.drawRect(QRectF(inner.left(), gy0, inner.width(), gy1 - gy0))

        fy_fill = _fy(self._anim_pct)
        if inner.bottom() - fy_fill > 2.0:
            gloss = QLinearGradient(inner.left(), fy_fill, inner.left(), fy_fill + (inner.bottom() - fy_fill) * 0.45)
            gloss.setColorAt(0.0, QColor(255, 255, 255, 92))
            gloss.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(gloss)
            p.drawRect(QRectF(inner.left(), fy_fill, inner.width(), inner.bottom() - fy_fill))

            if 1.15 <= elapsed <= 2.05:
                s_u = (elapsed - 1.15) / 0.90
                sy = inner.bottom() + 40.0 - (inner.height() + 80.0) * s_u
                shim = QLinearGradient(inner.left(), sy - 26.0, inner.left(), sy + 26.0)
                shim.setColorAt(0.0, QColor(255, 255, 255, 0))
                shim.setColorAt(0.5, QColor(255, 253, 232, 130))
                shim.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.setBrush(shim)
                p.drawRect(QRectF(inner.left(), fy_fill, inner.width(), inner.bottom() - fy_fill))

            if 0.22 <= elapsed <= 1.48:
                tip_y = fy_fill
                spark_a = 1.0 if elapsed < 1.25 else max(0.0, 1.0 - (elapsed - 1.25) / 0.23)
                sp = QRadialGradient(QPointF(inner.center().x(), tip_y), 14.0)
                sp.setColorAt(0.0, QColor(255, 255, 235, int(round(240 * spark_a))))
                sp.setColorAt(0.5, QColor(248, 224, 128, int(round(130 * spark_a))))
                sp.setColorAt(1.0, QColor(248, 224, 128, 0))
                p.setBrush(sp)
                p.drawEllipse(QPointF(inner.center().x(), tip_y), 12.0, 14.0)

        p.setPen(QPen(QColor(255, 255, 255, 26), 1.0))
        for frac in (0.25, 0.50, 0.75):
            ty = inner.bottom() - inner.height() * frac
            p.drawLine(QPointF(inner.left() + 2.0, ty), QPointF(inner.right() - 2.0, ty))

        p.restore()

        # 7. Vertical labels flanking the bar: XP gained (left) + ETA (right)
        bar_cy = bar_r.center().y()
        side_span = bar_r.height() - 14.0

        # Left column: XP amount, reads top-to-bottom
        if self._disp_xp > 0 or lvlup:
            p.save()
            p.translate(bar_r.left() - 8.0, bar_cy)
            p.rotate(90.0)
            f_l = QFont("Segoe UI", 12, QFont.Bold)
            p.setFont(f_l)
            lt = p.fontMetrics().elidedText(left_txt, Qt.ElideRight, int(side_span))
            lt_rect = QRectF(-side_span / 2.0, -9.0, side_span, 18.0)
            p.setPen(QColor(0, 0, 0, 200))
            p.drawText(lt_rect.translated(1.4, 1.8), Qt.AlignCenter, lt)
            p.setPen(left_col)
            p.drawText(lt_rect, Qt.AlignCenter, lt)
            p.restore()

        # Right column: fights remaining + ETA, reads bottom-to-top
        if self._right_text:
            p.save()
            p.translate(bar_r.right() + 8.0, bar_cy)
            p.rotate(-90.0)
            f_r = QFont("Segoe UI", 9, QFont.Bold)
            p.setFont(f_r)
            rt = p.fontMetrics().elidedText(self._right_text, Qt.ElideRight, int(side_span))
            rt_rect = QRectF(-side_span / 2.0, -8.0, side_span, 16.0)
            p.setPen(QColor(0, 0, 0, 200))
            p.drawText(rt_rect.translated(1.4, 1.8), Qt.AlignCenter, rt)
            p.setPen(QColor("#f6e5a8"))
            p.drawText(rt_rect, Qt.AlignCenter, rt)
            p.restore()

        # 8. Percentage + delta centered below the bar
        pct_txt = f"{int(round(self._anim_pct * 100))}%"
        f_pct = QFont("Segoe UI", 10, QFont.Bold)
        p.setFont(f_pct)
        p.setPen(QColor("#f6e5a8"))
        p.drawText(QRectF(card.left(), card.bottom() - 36.0, card.width(), 18.0), Qt.AlignCenter, pct_txt)
        if delta_pct >= 1:
            f_d = QFont("Segoe UI", 8, QFont.Bold)
            p.setFont(f_d)
            p.setPen(QColor("#80f088"))
            p.drawText(QRectF(card.left(), card.bottom() - 17.0, card.width(), 14.0), Qt.AlignCenter, f"(+{delta_pct}%)")

        p.end()



