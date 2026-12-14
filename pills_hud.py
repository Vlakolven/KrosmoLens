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
    QFontMetrics,
    QGuiApplication,
    QIcon,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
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


_NARRATOR_SMASH_HEADLINES: dict[str, dict[str, str]] = {
    "placement": {"es": "¡POSICIÓN!", "en": "PLACEMENT!", "fr": "PLACEMENT !", "pt": "POSIÇÃO!"},
    "start_combat": {"es": "¡COMBATE!", "en": "FIGHT!", "fr": "COMBAT !", "pt": "COMBATE!"},
    "first_blood": {"es": "¡PRIMERA SANGRE!", "en": "FIRST BLOOD!", "fr": "PREMIER SANG !", "pt": "1º ABATE!"},
    "multikill": {"es": "¡MULTI-K.O.!", "en": "MULTI-K.O.!", "fr": "MULTI-K.O. !", "pt": "MULTI-K.O.!"},
    "damage_leader": {"es": "¡LÍDER DPS!", "en": "DPS LEADER!", "fr": "LEADER DPS !", "pt": "LÍDER DPS!"},
    "best_crit": {"es": "¡CRÍTICO!", "en": "CRITICAL!", "fr": "CRITIQUE !", "pt": "CRÍTICO!"},
    "best_hit": {"es": "¡GOLPAZO!", "en": "BIG HIT!", "fr": "COUP RECORD !", "pt": "GOLPAÇO!"},
    "best_heal": {"es": "¡GRAN CURA!", "en": "MEGA HEAL!", "fr": "GRAND SOIN !", "pt": "GRANDE CURA!"},
    "best_armor": {"es": "¡MURALLA!", "en": "FORTRESS!", "fr": "REMPART !", "pt": "MURALHA!"},
    "ally_ko": {"es": "¡ALIADO K.O.!", "en": "ALLY K.O.!", "fr": "ALLIÉ K.O. !", "pt": "ALIADO K.O.!"},
    "player_ko": {"es": "¡HAS CAÍDO!", "en": "KNOCKED OUT!", "fr": "HORS-COMBAT !", "pt": "NOCAUTEADO!"},
    "challenge_won": {"es": "¡RETO CUMPLIDO!", "en": "CHALLENGE WON!", "fr": "CHALLENGE RÉUSSI !", "pt": "DESAFIO VENCIDO!"},
    "challenge_lost": {"es": "¡RETO FALLADO!", "en": "CHALLENGE LOST!", "fr": "CHALLENGE RATÉ !", "pt": "DESAFIO FALHOU!"},
    "level_up": {"es": "¡SUBIDA DE NIVEL!", "en": "LEVEL UP!", "fr": "NIVEAU SUP. !", "pt": "SUBIU DE NÍVEL!"},
    "pb_record": {"es": "¡NUEVO RÉCORD!", "en": "NEW RECORD!", "fr": "NOUVEAU RECORD !", "pt": "NOVO RECORDE!"},
    "victory": {"es": "¡VICTORIA!", "en": "VICTORY!", "fr": "VICTOIRE !", "pt": "VITÓRIA!"},
    "defeat": {"es": "¡DERROTA!", "en": "DEFEAT!", "fr": "DÉFAITE !", "pt": "DERROTA!"},
}


def _narrator_smash_headline(category: str, detail_chip: str = "") -> str:
    lang = get_language()
    cat = str(category or "").strip().lower()
    if cat == "multikill" and detail_chip:
        m = re.match(r"^\s*(\d+)x", str(detail_chip))
        if m:
            cnt = int(m.group(1))
            tier_map: dict[int, dict[str, str]] = {
                3: {"es": "¡TRIPLE K.O.!", "en": "TRIPLE K.O.!", "fr": "TRIPLE K.O. !", "pt": "TRIPLE K.O.!"},
                4: {"es": "¡CUÁDRUPLE K.O.!", "en": "QUADRA K.O.!", "fr": "QUADRUPLE K.O. !", "pt": "QUADRA K.O.!"},
                5: {"es": "¡QUÍNTUPLE K.O.!", "en": "PENTA K.O.!", "fr": "QUINTUPLE K.O. !", "pt": "PENTA K.O.!"},
            }
            if cnt in tier_map:
                return tier_map[cnt].get(lang) or tier_map[cnt]["en"]
    entry = _NARRATOR_SMASH_HEADLINES.get(cat)
    if entry:
        return entry.get(lang) or entry.get("en") or entry.get("es") or "KROSMOLENS!"
    return "KROSMOLENS!"


_SMASH_GLYPH_SPRITE_CACHE: dict[tuple[Any, ...], tuple[QPixmap, float]] = {}
_SMASH_TEXT_PATH_CACHE: dict[tuple[str, int, int], tuple[QPainterPath, QRectF]] = {}


def _get_smash_glyph_sprite(
    glyph: QPainterPath,
    brect: QRectF,
    sc_s: float,
    c_top: QColor,
    c_mhi: QColor,
    c_mlo: QColor,
    c_bot: QColor,
    c_glw: QColor,
) -> tuple[QPixmap, float]:
    """Pre-render the 5-layer Smash Ultimate vector glyph ONCE onto a cached transparent QPixmap."""
    key = (
        id(glyph),
        int(round(brect.width())),
        int(round(brect.height())),
        int(round(sc_s * 100)),
        c_top.rgba(),
        c_mhi.rgba(),
        c_mlo.rgba(),
        c_bot.rgba(),
        c_glw.rgba(),
    )
    cached = _SMASH_GLYPH_SPRITE_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_SMASH_GLYPH_SPRITE_CACHE) >= 96:
        _SMASH_GLYPH_SPRITE_CACHE.pop(next(iter(_SMASH_GLYPH_SPRITE_CACHE)), None)
    pad = float(math.ceil(22.0 * sc_s + 12.0))
    pw = max(4, int(math.ceil(brect.width() + pad * 2.0)))
    ph = max(4, int(math.ceil(brect.height() + pad * 2.0)))
    pm = QPixmap(pw, ph)
    pm.fill(Qt.transparent)
    sp = QPainter(pm)
    sp.setRenderHint(QPainter.Antialiasing, True)
    sp.translate(-brect.left() + pad, -brect.top() + pad)

    # 1. Heavy 3D fighting-game offset extrusion shadow
    sp.save()
    sp.translate(7.0 * sc_s, 9.0 * sc_s)
    sp.setPen(QPen(QColor(6, 4, 12, 225), max(3.5, 11.0 * sc_s), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    sp.setBrush(QColor(6, 4, 12, 225))
    sp.drawPath(glyph)
    sp.restore()

    # 2. Molten outer aura stroke
    sp.setPen(QPen(c_glw, max(6.0, 18.0 * sc_s), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    sp.setBrush(Qt.NoBrush)
    sp.drawPath(glyph)

    # 3. Thick razor obsidian fighting-game outline
    sp.setPen(QPen(QColor(12, 10, 18, 252), max(4.2, 10.5 * sc_s), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    sp.setBrush(Qt.NoBrush)
    sp.drawPath(glyph)

    # 4. 4-stop Smash Ultimate metallic gradient fill
    fg = QLinearGradient(0.0, brect.top(), 0.0, brect.bottom())
    fg.setColorAt(0.00, c_top)
    fg.setColorAt(0.30, c_mhi)
    fg.setColorAt(0.70, c_mlo)
    fg.setColorAt(1.00, c_bot)
    sp.setPen(Qt.NoPen)
    sp.setBrush(fg)
    sp.drawPath(glyph)

    # 5. Crisp bright inner bevel rim
    sp.setPen(QPen(QColor(255, 250, 224, 215), max(1.1, 2.2 * sc_s), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    sp.setBrush(Qt.NoBrush)
    sp.drawPath(glyph)
    sp.end()
    res = (pm, pad)
    _SMASH_GLYPH_SPRITE_CACHE[key] = res
    return res


def _paint_smash_vector_glyph(
    p: QPainter,
    glyph: QPainterPath,
    brect: QRectF,
    cx: float,
    cy: float,
    scale: float,
    rot_deg: float,
    glint_prog: float,
    alpha: float,
    *,
    stroke_scale: float = 1.0,
    top_col: QColor | None = None,
    mid_hi_col: QColor | None = None,
    mid_lo_col: QColor | None = None,
    bot_col: QColor | None = None,
    glow_col: QColor | None = None,
) -> None:
    """Shared Smash Bros. Ultimate fighting-game metallic-fire typography painter (sprite-cached for 60 FPS)."""
    if alpha <= 0.01 or scale <= 0.05:
        return
    sc_s = max(0.28, float(stroke_scale))
    c_top = top_col or QColor("#fffef2")
    c_mhi = mid_hi_col or QColor("#ffe359")
    c_mlo = mid_lo_col or QColor("#ff8e24")
    c_bot = bot_col or QColor("#d62238")
    c_glw = glow_col or QColor(255, 96, 36, 118)
    sprite, pad = _get_smash_glyph_sprite(glyph, brect, sc_s, c_top, c_mhi, c_mlo, c_bot, c_glw)

    p.save()
    p.setOpacity(alpha)
    p.translate(cx, cy)
    p.rotate(rot_deg)
    p.scale(scale, scale)
    p.drawPixmap(QPointF(brect.left() - pad, brect.top() - pad), sprite)

    # Lightweight specular metallic glint sweep clipped inside the vector letters
    if 0.0 <= glint_prog <= 1.0:
        p.save()
        p.setClipPath(glyph)
        gpad = 60.0 * sc_s
        gx = brect.left() - gpad + (brect.width() + gpad * 2.0) * glint_prog
        gl = QLinearGradient(gx - 34.0 * sc_s, brect.top(), gx + 34.0 * sc_s, brect.bottom())
        gl.setColorAt(0.0, QColor(255, 255, 255, 0))
        gl.setColorAt(0.5, QColor(255, 255, 245, 205))
        gl.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(brect.adjusted(-8.0, -8.0, 8.0, 8.0), gl)
        p.restore()
    p.restore()


def _smash_palette_from_hex(accent_hex: str) -> tuple[QColor, QColor, QColor, QColor]:
    """Return (acc, acc_hi, acc_lo, acc_glow) matching NarratorToastWindow's metallic Smash gradient."""
    acc = QColor(accent_hex)
    acc_hi = QColor(
        min(255, int(acc.red() * 0.45 + 150)),
        min(255, int(acc.green() * 0.45 + 150)),
        min(255, int(acc.blue() * 0.45 + 150)),
    )
    acc_lo = acc.darker(155)
    acc_glow = QColor(acc.red(), acc.green(), acc.blue(), 118)
    return (acc, acc_hi, acc_lo, acc_glow)


def _get_smash_text_path(text: str, pixel_size: int, max_width: float = 0.0) -> tuple[QPainterPath, QRectF]:
    """Build and cache a centered Arial Black bold-italic QPainterPath (auto-fitted to max_width)."""
    norm = str(text or "").strip() or "!"
    mw_key = int(round(max(0.0, float(max_width))))
    key = (norm, int(pixel_size), mw_key)
    cached = _SMASH_TEXT_PATH_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_SMASH_TEXT_PATH_CACHE) >= 96:
        _SMASH_TEXT_PATH_CACHE.pop(next(iter(_SMASH_TEXT_PATH_CACHE)), None)

    px = max(11, int(pixel_size))
    path = QPainterPath()
    brect = QRectF()
    while px >= 11:
        f = QFont("Arial Black", px, QFont.Black)
        f.setPixelSize(px)
        f.setBold(True)
        f.setItalic(True)
        cand = QPainterPath()
        cand.addText(0.0, 0.0, f, norm)
        r = cand.boundingRect()
        path, brect = cand, r
        if max_width <= 0.0 or r.width() <= max_width or px <= 11:
            break
        px -= 2
    path.translate(-brect.center().x(), -brect.center().y())
    res = (path, path.boundingRect())
    _SMASH_TEXT_PATH_CACHE[key] = res
    return res


def _paint_smash_slash_ribbon(
    p: QPainter,
    cx: float,
    cy: float,
    rib_w: float,
    rib_h: float,
    acc: QColor,
    acc_hi: QColor,
    rot_deg: float = -2.6,
) -> None:
    """Paint the open Smash Ultimate diagonal energy slash ribbon + razor lightning streak."""
    if rib_w <= 12.0:
        return
    p.save()
    p.translate(cx, cy)
    p.rotate(rot_deg)
    rib = QPolygonF([
        QPointF(-rib_w * 0.51, 0.0),
        QPointF(-rib_w * 0.34, -rib_h * 0.52),
        QPointF(rib_w * 0.38, -rib_h * 0.42),
        QPointF(rib_w * 0.51, 0.0),
        QPointF(rib_w * 0.34, rib_h * 0.52),
        QPointF(-rib_w * 0.38, rib_h * 0.42),
    ])
    rg = QLinearGradient(-rib_w * 0.51, 0.0, rib_w * 0.51, 0.0)
    rg.setColorAt(0.00, QColor(acc.red(), acc.green(), acc.blue(), 0))
    rg.setColorAt(0.16, QColor(acc.red(), acc.green(), acc.blue(), 220))
    rg.setColorAt(0.50, QColor(18, 20, 32, 240))
    rg.setColorAt(0.84, QColor(246, 206, 86, 205))
    rg.setColorAt(1.00, QColor(255, 232, 128, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(rg)
    p.drawPolygon(rib)

    bolt = QPolygonF([
        QPointF(-rib_w * 0.52, 2.0),
        QPointF(0.0, -2.5),
        QPointF(rib_w * 0.52, -1.2),
        QPointF(0.0, 2.5),
    ])
    bg_s = QLinearGradient(-rib_w * 0.52, 0.0, rib_w * 0.52, 0.0)
    bg_s.setColorAt(0.0, QColor(255, 255, 255, 0))
    bg_s.setColorAt(0.32, QColor(255, 252, 224, 215))
    bg_s.setColorAt(0.68, QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), 225))
    bg_s.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setBrush(bg_s)
    p.drawPolygon(bolt)
    p.restore()


def _paint_smash_medallion(
    p: QPainter,
    cx: float,
    cy: float,
    rad: float,
    acc: QColor,
    acc_hi: QColor,
    icon_pm: QPixmap | None = None,
    pulse_t: float = 1.0,
) -> None:
    """Paint the glowing floating circular Smash medallion with optional impact shock-ring."""
    aura = QRadialGradient(cx, cy, rad * 1.75)
    aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 130))
    aura.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
    p.setPen(Qt.NoPen)
    p.setBrush(aura)
    p.drawEllipse(QPointF(cx, cy), rad * 1.75, rad * 1.75)

    if 0.0 <= pulse_t < 1.0:
        ring_r = rad + 11.5 * (1.0 - max(0.0, 1.0 - pulse_t) ** 2)
        ring_a = int(round(195 * max(0.0, 1.0 - pulse_t) ** 1.4))
        if ring_a > 4:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), ring_a), max(1.0, 2.6 * (1.0 - pulse_t))))
            p.drawEllipse(QPointF(cx, cy), ring_r, ring_r)

    mg = QRadialGradient(cx, cy - rad * 0.2, rad * 1.2)
    mg.setColorAt(0.0, QColor("#363b4a"))
    mg.setColorAt(0.7, QColor("#151924"))
    mg.setColorAt(1.0, QColor("#0a0d14"))
    p.setBrush(mg)
    p.setPen(QPen(acc_hi, 1.8))
    p.drawEllipse(QPointF(cx, cy), rad, rad)
    if icon_pm is not None and not icon_pm.isNull():
        p.drawPixmap(int(cx - icon_pm.width() * 0.5), int(cy - icon_pm.height() * 0.5), icon_pm)


def _paint_smash_card_header(
    p: QPainter,
    w: float,
    title: str,
    accent_hex: str,
    icon_pm: QPixmap | None = None,
    right_badge: str = "",
    right_badge_col: str = "",
    flip_x: bool = False,
    title_px: int = 18,
    cy: float = 16.5,
    med_r: float = 12.5,
    glint_t: float = 1.0,
) -> None:
    """Paint open floating Smash Bros. Ultimate card header (slash ribbon + medallion + metallic vector title + slanted badge)."""
    acc, acc_hi, acc_lo, acc_glow = _smash_palette_from_hex(accent_hex)

    # 1. Open diagonal Smash energy slash ribbon slicing across the top
    _paint_smash_slash_ribbon(
        p,
        w * 0.5,
        cy,
        max(40.0, w - 6.0),
        21.0,
        acc,
        acc_hi,
        rot_deg=2.4 if flip_x else -2.4,
    )

    # 2. Optional slanted right-side badge chip (e.g. T3, 23:45, +2)
    badge_reserve = 10.0
    if right_badge:
        bc = QColor(right_badge_col or accent_hex)
        f_b = QFont("Segoe UI", 8, QFont.Black)
        f_b.setItalic(True)
        p.setFont(f_b)
        bw = min(92.0, max(28.0, float(p.fontMetrics().horizontalAdvance(right_badge)) + 16.0))
        bh = 16.5
        bx = w - 8.0 - bw
        by = cy - bh * 0.5
        skew = 4.5
        bp = QPainterPath()
        bp.moveTo(bx + skew, by)
        bp.lineTo(bx + bw, by)
        bp.lineTo(bx + bw - skew, by + bh)
        bp.lineTo(bx, by + bh)
        bp.closeSubpath()
        p.setBrush(QColor(14, 17, 26, 238))
        p.setPen(QPen(QColor(bc.red(), bc.green(), bc.blue(), 220), 1.2))
        p.drawPath(bp)
        p.setPen(bc)
        p.drawText(
            QRectF(bx + 2.0, by, bw - 4.0, bh),
            Qt.AlignCenter,
            p.fontMetrics().elidedText(right_badge, Qt.ElideRight, max(16, int(bw - 8.0))),
        )
        badge_reserve = bw + 14.0

    # 3. Glowing circular icon medallion docked on left
    med_cx = 21.0
    _paint_smash_medallion(p, med_cx, cy, med_r, acc, acc_hi, icon_pm)

    # 4. Sprite-cached Smash metallic-vector title
    left_x = med_cx + med_r + 8.0
    avail_w = max(40.0, w - left_x - badge_reserve)
    glyph, brect = _get_smash_text_path(title, title_px, avail_w)
    title_cx = left_x + brect.width() * 0.5 + 1.0
    g_prog = glint_t if 0.0 <= glint_t < 1.0 else -1.0
    _paint_smash_vector_glyph(
        p,
        glyph,
        brect,
        title_cx,
        cy,
        1.0,
        -2.0,
        g_prog,
        1.0,
        stroke_scale=0.33,
        top_col=QColor("#fffef6"),
        mid_hi_col=acc_hi,
        mid_lo_col=acc,
        bot_col=acc_lo,
        glow_col=acc_glow,
    )


class NarratorToastWindow(QWidget):
    """Smash Bros. Ultimate x Wakfu click-through fighting-game narration banner (multi-monitor)."""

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
        self._accent: str = "#ffd85c"
        self._icon_name: str = "sword"
        self._medallion_pm: QPixmap | None = None
        self._last_beat: NarrationBeat | None = None
        self._headline: str = "¡CRÍTICO!"
        self._headline_path: QPainterPath = QPainterPath()
        self._headline_rect: QRectF = QRectF()
        self._target_geom: QRect = QRect()
        self._last_pos: str = "top"
        self._anim_style: str = "impact"
        self._age: float = 0.0
        self._fading_out: bool = False
        self._exit_age: float = 0.0
        self._last_tick: float | None = None
        self._sparks: list[dict[str, float]] = []

        self.subtitle_lbl = QLabel("", self)
        self.subtitle_lbl.setTextFormat(Qt.RichText)
        self.subtitle_lbl.setWordWrap(False)
        self.subtitle_lbl.setAlignment(Qt.AlignCenter)
        self.subtitle_lbl.setStyleSheet(
            "color: #f6f1e4; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; "
            "background: transparent; border: none;"
        )

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._begin_fade_out)

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

    def _apply_medallion_icon(self, icon_name: str, accent: str) -> None:
        self._icon_name = icon_name
        tint = None if icon_name.startswith("elem_") else accent
        pm = load_game_qpixmap(icon_name, 22, tint)
        if pm is None or pm.isNull():
            pm = load_game_qpixmap("sword", 20, accent)
        self._medallion_pm = pm

    def _rebuild_headline_path(self, max_w: float) -> None:
        text = self._headline or "KROSMOLENS!"
        font_px = 36
        path = QPainterPath()
        brect = QRectF()
        for px in (36, 33, 30, 27, 24):
            f = QFont("Arial Black", px, QFont.Black)
            f.setPixelSize(px)
            f.setBold(True)
            f.setItalic(True)
            cand = QPainterPath()
            cand.addText(0.0, 0.0, f, text)
            r = cand.boundingRect()
            path, brect, font_px = cand, r, px
            if r.width() <= max_w:
                break
        path.translate(-brect.center().x(), -brect.center().y())
        self._headline_path = path
        self._headline_rect = path.boundingRect()

    def _layout_subtitle(self) -> None:
        w = self.width()
        plaque_w = min(w - 44, max(280, self.subtitle_lbl.sizeHint().width() + 48))
        px = (w - plaque_w) // 2
        self.subtitle_lbl.setGeometry(px + 18, 70, max(80, plaque_w - 36), 30)

    def position_on_screen(
        self,
        screen_index: int = 0,
        position: str = "top",
        screen_rects_override: list[QRect] | None = None,
    ) -> QRect:
        """Place the Smash-styled narrator callout on the chosen monitor (top, top_left, top_right, or bottom)."""
        if screen_rects_override:
            rects = list(screen_rects_override)
        else:
            screens = QApplication.screens()
            rects = [s.availableGeometry() for s in screens if s is not None]
        if not rects:
            rects = [QRect(0, 0, 1280, 720)]
        idx = max(0, min(int(screen_index), len(rects) - 1))
        avail = rects[idx]

        text_w = max(250, self.subtitle_lbl.sizeHint().width())
        self._rebuild_headline_path(min(500.0, float(avail.width() - 180)))
        head_w = int(self._headline_rect.width()) + 148
        w = min(660, max(410, min(avail.width() - 80, max(text_w + 104, head_w))))
        h = 116
        pos = str(position).lower()
        self._last_pos = pos
        if pos == "top_left":
            x = avail.left() + 22
            y = avail.top() + 26
        elif pos == "top_right":
            x = avail.right() - w - 22
            y = avail.top() + 26
        elif pos == "bottom":
            x = avail.left() + (avail.width() - w) // 2
            y = max(avail.top() + 20, avail.bottom() - h - 94)
        else:
            x = avail.left() + (avail.width() - w) // 2
            y = avail.top() + 26
        geom = QRect(x, y, w, h)
        self._target_geom = geom
        self.setGeometry(geom)
        self._rebuild_headline_path(float(w - 136))
        self._layout_subtitle()
        return geom

    def _spawn_sparks(self) -> None:
        rnd = random.Random()
        self._sparks = [
            {
                "ang": rnd.uniform(0.0, math.tau),
                "dist": rnd.uniform(36.0, 130.0),
                "s": rnd.uniform(2.2, 5.2),
                "delay": rnd.uniform(0.04, 0.14),
            }
            for _ in range(14)
        ]

    def show_beat(
        self,
        beat: NarrationBeat,
        screen_index: int = 0,
        position: str = "top",
        screen_rects_override: list[QRect] | None = None,
        anim: str = "slide",
    ) -> None:
        """Display a Smash Bros. Ultimate mini fighting-game announcement on the target monitor."""
        self._last_beat = beat
        self._accent = beat.accent or "#ffd85c"
        norm_anim = str(anim or "slide").strip().lower()
        self._anim_style = norm_anim if norm_anim in self.VALID_ANIMS else "slide"
        self._headline = _narrator_smash_headline(beat.category, beat.detail_chip)
        self._apply_medallion_icon(beat.icon_name or "sword", self._accent)
        self.subtitle_lbl.setText(beat.subtitle_html or html.escape(beat.subtitle))

        self.position_on_screen(screen_index, position, screen_rects_override)
        self._fading_out = False
        self._exit_age = 0.0
        self._last_tick = None
        self._spawn_sparks()

        if not _animations_enabled() or self._anim_style == "none":
            self._age = 1.0
            self.setWindowOpacity(0.98)
            self.subtitle_lbl.show()
            self.show()
            self.raise_()
        else:
            self._age = 0.0
            self.setWindowOpacity(0.98)
            self.subtitle_lbl.show()
            self.show()
            self.raise_()
            if not self._anim_timer.isActive():
                self._anim_timer.start()
        self.update()
        self._hide_timer.start(self.HOLD_MS)

    def _begin_fade_out(self) -> None:
        if not self.isVisible():
            return
        if not _animations_enabled() or self._anim_style == "none":
            self._anim_timer.stop()
            self.hide()
            return
        self._fading_out = True
        self._exit_age = 0.0
        self._last_tick = None
        if not self._anim_timer.isActive():
            self._anim_timer.start()

    def _tick_anim(self) -> None:
        now = time.monotonic()
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now
        if self._fading_out:
            self._exit_age += dt
            u = min(1.0, self._exit_age / 0.24)
            self.setWindowOpacity(max(0.0, 0.98 * (1.0 - u ** 1.6)))
            if u >= 1.0:
                self._fading_out = False
                self._anim_timer.stop()
                self.hide()
                if not self._target_geom.isEmpty():
                    self.move(self._target_geom.topLeft())
                return
        else:
            self._age += dt
            # Optional positional slide/sweep motion only during the 0.22s entrance (skip redundant moves)
            if not self._target_geom.isEmpty() and self._anim_style in ("slide", "side_sweep"):
                if self._age <= 0.24:
                    u = min(1.0, self._age / 0.22)
                    e = 1.0 - (1.0 - u) ** 3
                    if self._anim_style == "side_sweep":
                        sign = 1 if self._last_pos == "top_right" else -1
                        self.move(self._target_geom.x() + int(round(sign * 110 * (1.0 - e))), self._target_geom.y())
                    else:
                        sign_y = 1 if self._last_pos == "bottom" else -1
                        self.move(self._target_geom.x(), self._target_geom.y() + int(round(sign_y * 28 * (1.0 - e))))
                elif self.pos() != self._target_geom.topLeft():
                    self.move(self._target_geom.topLeft())
            if self._age >= 0.90:
                self._anim_timer.stop()
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        age = self._age
        acc = QColor(self._accent)
        acc_hi = QColor(
            min(255, int(acc.red() * 0.45 + 150)),
            min(255, int(acc.green() * 0.45 + 150)),
            min(255, int(acc.blue() * 0.45 + 150)),
        )
        acc_lo = acc.darker(155)
        cy_head = 32.0
        cx_mid = w * 0.5

        # Micro fighting-game shake right on headline slam (0.10s..0.26s)
        sh_x, sh_y = 0.0, 0.0
        if _animations_enabled() and self._anim_style != "fade" and 0.10 <= age <= 0.26:
            u_s = max(0.0, min(1.0, (age - 0.10) / 0.16))
            amp = max(0.0, 1.0 - u_s) ** 1.4 * 3.8
            sh_x = math.sin(u_s * math.pi * 4.5) * amp
            sh_y = math.cos(u_s * math.pi * 3.5) * amp * 0.55

        p.save()
        p.translate(sh_x, sh_y)

        # 1. Diagonal Smash Ultimate Energy Slash Ribbon slicing behind the headline
        su = max(0.0, min(1.0, age / 0.18)) if _animations_enabled() else 1.0
        se = 1.0 - (1.0 - su) ** 3
        rib_w = (w - 22.0) * se
        rib_h = 30.0
        if rib_w > 12.0:
            p.save()
            p.translate(cx_mid, cy_head)
            p.rotate(-3.2)
            rib = QPolygonF([
                QPointF(-rib_w * 0.52, 0.0),
                QPointF(-rib_w * 0.34, -rib_h * 0.52),
                QPointF(rib_w * 0.38, -rib_h * 0.42),
                QPointF(rib_w * 0.52, 0.0),
                QPointF(rib_w * 0.34, rib_h * 0.52),
                QPointF(-rib_w * 0.38, rib_h * 0.42),
            ])
            rg = QLinearGradient(-rib_w * 0.52, 0.0, rib_w * 0.52, 0.0)
            rg.setColorAt(0.00, QColor(acc.red(), acc.green(), acc.blue(), 0))
            rg.setColorAt(0.18, QColor(acc.red(), acc.green(), acc.blue(), 220))
            rg.setColorAt(0.50, QColor(20, 22, 34, 240))
            rg.setColorAt(0.82, QColor(246, 206, 86, 215))
            rg.setColorAt(1.00, QColor(255, 232, 128, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawPolygon(rib)
            # Razor lightning streak cutting across the slash ribbon
            bolt = QPolygonF([
                QPointF(-rib_w * 0.53, 2.5),
                QPointF(0.0, -3.2),
                QPointF(rib_w * 0.53, -1.5),
                QPointF(0.0, 3.2),
            ])
            bg_s = QLinearGradient(-rib_w * 0.53, 0.0, rib_w * 0.53, 0.0)
            bg_s.setColorAt(0.0, QColor(255, 255, 255, 0))
            bg_s.setColorAt(0.35, QColor(255, 252, 224, 220))
            bg_s.setColorAt(0.65, QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), 230))
            bg_s.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(bg_s)
            p.drawPolygon(bolt)
            p.restore()

        # 2. Impact shockwave ring + burst sparks on headline slam
        if _animations_enabled() and 0.08 <= age <= 0.46:
            ru = max(0.0, min(1.0, (age - 0.08) / 0.38))
            re_u = 1.0 - max(0.0, 1.0 - ru) ** 2.5
            rad = 22.0 + 135.0 * re_u
            ra = int(round(175 * max(0.0, 1.0 - ru) ** 1.5))
            if ra > 3:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), ra), max(1.2, 4.0 * (1.0 - ru))))
                p.drawEllipse(QPointF(cx_mid, cy_head), rad, rad * 0.30)

        if _animations_enabled() and age < 0.65:
            p.setPen(Qt.NoPen)
            for sp in self._sparks:
                sp_u = (age - sp["delay"]) / 0.44
                if 0.0 < sp_u < 1.0:
                    se_p = 1.0 - max(0.0, 1.0 - sp_u) ** 2.2
                    sx = cx_mid + math.cos(sp["ang"]) * sp["dist"] * se_p
                    sy = cy_head + math.sin(sp["ang"]) * sp["dist"] * 0.34 * se_p
                    sa = int(round(220 * min(1.0, sp_u / 0.18) * max(0.0, 1.0 - sp_u)))
                    sr = sp["s"] * (1.0 - sp_u * 0.45)
                    p.setBrush(QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), sa))
                    p.drawEllipse(QPointF(sx, sy), sr, sr)

        # 3. Giant mini Smash Bros. Ultimate vector headline slamming into place
        if _animations_enabled() and self._anim_style != "fade":
            uh = max(0.0, min(1.0, age / 0.16))
            if uh < 0.78:
                eh = max(0.0, uh / 0.78) ** 2.1
                sc_h = 1.92 - 0.99 * eh
                rot_h = -9.0 + 6.2 * eh
            else:
                eh2 = (uh - 0.78) / 0.22
                sc_h = 0.93 + 0.07 * eh2
                rot_h = -2.8 + 0.6 * eh2
            ah = min(1.0, uh / 0.24)
        else:
            sc_h, rot_h, ah = 1.0, -2.2, min(1.0, age / 0.16) if _animations_enabled() else 1.0
        glint_h = (age - 0.24) / 0.44 if 0.24 <= age <= 0.68 else -1.0
        head_cx = cx_mid + 16.0
        _paint_smash_vector_glyph(
            p,
            self._headline_path,
            self._headline_rect,
            head_cx,
            cy_head,
            sc_h,
            rot_h,
            glint_h,
            ah,
            stroke_scale=0.46,
            top_col=QColor("#fffef6"),
            mid_hi_col=acc_hi,
            mid_lo_col=acc,
            bot_col=acc_lo,
            glow_col=QColor(acc.red(), acc.green(), acc.blue(), 115),
        )

        # 4. Glowing circular event icon medallion docked to the left of the Smash headline
        med_cx = max(32.0, head_cx - self._headline_rect.width() * 0.5 - 30.0)
        med_cy = cy_head
        med_r = 17.0
        aura = QRadialGradient(med_cx, med_cy, med_r * 1.85)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), int(135 * ah)))
        aura.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(med_cx, med_cy), med_r * 1.85, med_r * 1.85)
        mg = QRadialGradient(med_cx, med_cy - 3.0, med_r * 1.2)
        mg.setColorAt(0.0, QColor("#363a48"))
        mg.setColorAt(0.7, QColor("#151924"))
        mg.setColorAt(1.0, QColor("#0a0d14"))
        p.setBrush(mg)
        p.setPen(QPen(acc_hi, 2.0))
        p.drawEllipse(QPointF(med_cx, med_cy), med_r, med_r)
        if self._medallion_pm is not None and not self._medallion_pm.isNull():
            p.drawPixmap(
                int(med_cx - self._medallion_pm.width() * 0.5),
                int(med_cy - self._medallion_pm.height() * 0.5),
                self._medallion_pm,
            )

        # 5. Sleek Chamfered Smash Subtitle Plaque directly beneath the headline (matches Boss K.O. plaque!)
        sub_u = max(0.0, min(1.0, (age - 0.08) / 0.16)) if _animations_enabled() else 1.0
        sub_e = 1.0 - (1.0 - sub_u) ** 3
        if sub_e > 0.02:
            plaque_w = float(min(int(w) - 44, max(280, self.subtitle_lbl.sizeHint().width() + 48)))
            plaque_h = 34.0
            px = (w - plaque_w) * 0.5
            py = 68.0
            p.save()
            p.setOpacity(sub_e)
            p.translate(cx_mid, py + plaque_h * 0.5)
            p.scale(0.45 + 0.55 * sub_e, 1.0)
            p.translate(-cx_mid, -(py + plaque_h * 0.5))

            nr = QRectF(px, py, plaque_w, plaque_h)
            cut_n = 10.0
            np = QPainterPath()
            np.moveTo(nr.left(), nr.top())
            np.lineTo(nr.right() - cut_n, nr.top())
            np.lineTo(nr.right(), nr.top() + cut_n)
            np.lineTo(nr.right(), nr.bottom())
            np.lineTo(nr.left() + cut_n, nr.bottom())
            np.lineTo(nr.left(), nr.bottom() - cut_n)
            np.closeSubpath()

            # Drop shadow
            p.save()
            p.translate(0.0, 2.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 145))
            p.drawPath(np)
            p.restore()

            p.save()
            p.setClipPath(np)
            nbg = QLinearGradient(nr.left(), nr.top(), nr.right(), nr.bottom())
            nbg.setColorAt(0.0, QColor(30, 34, 48, 240))
            nbg.setColorAt(0.5, QColor(16, 19, 28, 248))
            nbg.setColorAt(1.0, QColor(28, 26, 38, 240))
            p.fillPath(np, nbg)
            for sx_l, sx_r, col_s in (
                (nr.left(), nr.left() + 10.0, acc),
                (nr.right() - 10.0, nr.right(), QColor("#ffe574")),
            ):
                sp_p = QPainterPath()
                sp_p.moveTo(sx_l, nr.top())
                sp_p.lineTo(sx_r, nr.top())
                sp_p.lineTo(sx_r - 5.0, nr.bottom())
                sp_p.lineTo(sx_l - 5.0, nr.bottom())
                sp_p.closeSubpath()
                p.fillPath(sp_p, col_s)
            p.restore()

            tr_g = QLinearGradient(nr.left(), nr.top(), nr.right(), nr.bottom())
            tr_g.setColorAt(0.0, acc_hi)
            tr_g.setColorAt(0.5, acc)
            tr_g.setColorAt(1.0, QColor("#ffe574"))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(tr_g, 1.5))
            p.drawPath(np)
            p.restore()

        p.restore()
        p.end()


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


_VIP_RARITY_HEXES: frozenset[str] = frozenset({
    "#f28c28", "#f2d144", "#d966ff", "#4bd6f0", "#ff6ec7",
})


def _smash_exclaim(txt: str) -> str:
    clean = str(txt or "").strip().upper()
    if not clean:
        return "!"
    if clean.endswith("!"):
        return clean
    return f"¡{clean}!" if get_language() == "es" else f"{clean}!"


def _loot_smash_headline(rows: list[dict[str, Any]], fallback_title: str = "") -> str:
    """Pick a punchy Smash header word driven by the highest unambiguous item rarity."""
    pos_rows = [r for r in rows if int(r.get("qty", 1)) > 0]
    for r in pos_rows:
        lbl = str(r.get("rarity_label") or "").strip()
        col = str(r.get("color") or "").strip().lower()
        rank = int(r.get("rank", 0) or 0)
        if lbl and lbl.lower() != "drop" and (col in _VIP_RARITY_HEXES or rank >= 3):
            return _smash_exclaim(lbl)
    if pos_rows:
        return {"es": "¡BOTÍN!", "en": "LOOT!", "fr": "BUTIN!", "pt": "SAQUE!"}.get(
            get_language(), "LOOT!"
        )
    if fallback_title:
        return _smash_exclaim(fallback_title)
    return {"es": "¡BOTÍN!", "en": "LOOT!", "fr": "BUTIN!", "pt": "SAQUE!"}.get(
        get_language(), "LOOT!"
    )


class _CountdownCardBase(QWidget):
    """Open-header Smash Bros. Ultimate x Wakfu floating card with chamfered obsidian plaque & 3px countdown."""

    CARD_WIDTH: int = 308
    BODY_TOP: float = 27.0

    def __init__(
        self,
        accent: str,
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAutoFillBackground(False)
        self._accent = accent
        self._created_at = created_at
        self._expires = expires
        self._is_pinned = is_pinned
        self._flip_x = False
        self._progress = 1.0
        self._glint_t = 1.0
        self._smash_title: str = ""
        self._smash_icon_pm: QPixmap | None = None
        self._smash_badge: str = ""
        self._smash_badge_col: str = ""
        self._smash_title_px: int = 18
        self.setFixedWidth(self.CARD_WIDTH)
        self.setMinimumHeight(48)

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
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w, h = float(self.width()), float(self.height())
        top_y = self.BODY_TOP if self._smash_title else 1.0
        rect = QRectF(3.0, top_y, max(1.0, w - 6.0), max(14.0, h - top_y - 3.0))
        cut = 10.0
        path = QPainterPath()
        if self._flip_x:
            path.moveTo(rect.right(), rect.top())
            path.lineTo(rect.left() + cut, rect.top())
            path.lineTo(rect.left(), rect.top() + cut)
            path.lineTo(rect.left(), rect.bottom())
            path.lineTo(rect.right() - cut, rect.bottom())
            path.lineTo(rect.right(), rect.bottom() - cut)
        else:
            path.moveTo(rect.left(), rect.top())
            path.lineTo(rect.right() - cut, rect.top())
            path.lineTo(rect.right(), rect.top() + cut)
            path.lineTo(rect.right(), rect.bottom())
            path.lineTo(rect.left() + cut, rect.bottom())
            path.lineTo(rect.left(), rect.bottom() - cut)
        path.closeSubpath()

        acc, acc_hi, _acc_lo, _acc_glw = _smash_palette_from_hex(self._accent)

        # Soft drop shadow under chamfered lower plaque (matching NarratorToastWindow)
        p.save()
        p.translate(0.0, 2.2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 138))
        p.drawPath(path)
        p.restore()

        p.save()
        p.setClipPath(path)
        bg = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        bg.setColorAt(0.0, QColor(30, 34, 48, 242))
        bg.setColorAt(0.52, QColor(16, 19, 28, 248))
        bg.setColorAt(1.0, QColor(24, 24, 36, 244))
        p.fillPath(path, bg)

        # Subtle Smash diagonal speed-slash wash inside lower plaque
        p.setPen(Qt.NoPen)
        for x_frac, width_px, alpha_s, col_s in (
            (0.46, 30.0, 16, acc),
            (0.58, 9.0, 22, QColor("#fae492")),
        ):
            sl = QPainterPath()
            x0 = rect.left() + rect.width() * x_frac
            dx = -rect.height() * 0.38 if not self._flip_x else rect.height() * 0.38
            sl.moveTo(x0, rect.top())
            sl.lineTo(x0 + width_px, rect.top())
            sl.lineTo(x0 + width_px + dx, rect.bottom())
            sl.lineTo(x0 + dx, rect.bottom())
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

        # Dual slanted Smash side accent stripes (identical motif to NarratorToastWindow plaque)
        l_col, r_col = (QColor("#ffe574"), acc) if self._flip_x else (acc, QColor("#ffe574"))
        for sx_l, sx_r, col_s in (
            (rect.left(), rect.left() + 7.5, l_col),
            (rect.right() - 6.5, rect.right(), r_col),
        ):
            sp_p = QPainterPath()
            sp_p.moveTo(sx_l, rect.top())
            sp_p.lineTo(sx_r, rect.top())
            sp_p.lineTo(sx_r - 4.0, rect.bottom())
            sp_p.lineTo(sx_l - 4.0, rect.bottom())
            sp_p.closeSubpath()
            p.fillPath(sp_p, col_s)

        # Animated diagonal entrance glint sweep
        if 0.0 <= self._glint_t < 1.0:
            sx = rect.left() - 36.0 + (rect.width() + 72.0) * self._glint_t
            gl = QLinearGradient(sx - 26.0, rect.top(), sx + 26.0, rect.bottom())
            gl.setColorAt(0.0, QColor(255, 255, 255, 0))
            gl.setColorAt(0.5, QColor(255, 250, 226, 82))
            gl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(rect, gl)

        # Bottom 3px live countdown bar
        if not self._is_pinned and self._expires > self._created_at:
            track_w = max(0.0, rect.width() - 22.0)
            bar_w = max(0.0, track_w * self._progress)
            by = rect.bottom() - 4.6
            bx = rect.left() + 11.0
            p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 48))
            p.drawRoundedRect(QRectF(bx, by, track_w, 3.0), 1.5, 1.5)
            if bar_w > 1.0:
                bg_bar = QLinearGradient(bx, 0, bx + bar_w, 0)
                bg_bar.setColorAt(0.0, acc)
                bg_bar.setColorAt(1.0, QColor("#fff0b4"))
                p.setBrush(bg_bar)
                p.drawRoundedRect(QRectF(bx, by, bar_w, 3.0), 1.5, 1.5)
        p.restore()

        # Metallic dual-tone Smash border
        p.setBrush(Qt.NoBrush)
        trim = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        trim.setColorAt(0.0, acc_hi)
        trim.setColorAt(0.5, acc)
        trim.setColorAt(1.0, QColor("#ffe574"))
        p.setPen(QPen(trim, 1.4))
        p.drawPath(path)

        # Open floating Smash Bros. Ultimate header ribbon + medallion + metallic vector title
        if self._smash_title:
            _paint_smash_card_header(
                p,
                w,
                self._smash_title,
                self._accent,
                icon_pm=self._smash_icon_pm,
                right_badge=self._smash_badge,
                right_badge_col=self._smash_badge_col or self._accent,
                flip_x=self._flip_x,
                title_px=self._smash_title_px,
                cy=15.5,
                med_r=12.0,
                glint_t=self._glint_t,
            )
        p.end()


class _WakfuStatPill(_CountdownCardBase):
    """Slim open-header Smash card (zero ellipsis truncation) for whispers, chat alerts, turns, and states."""

    CARD_WIDTH: int = 306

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
        pm = pixmap
        if pm is None or pm.isNull():
            pm = load_game_qpixmap(
                icon_name, 16, None if icon_name.startswith("elem_") else accent
            )
        if pm is not None and not pm.isNull():
            self._smash_icon_pm = pm.scaled(16, 16, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        b_col = badge_color or accent
        sender_line = ""
        if body:
            # Chat / Whisper / Alert: Punchy channel Smash headline + clock badge + full wrapped body
            self._smash_title = _smash_exclaim(badge or title or "ALERTA")
            if " · " in title:
                clk_part, who_part = title.split(" · ", 1)
                self._smash_badge = clk_part.strip()
                self._smash_badge_col = b_col
                sender_line = who_part.strip()
            else:
                self._smash_badge = subtitle.strip()
                self._smash_badge_col = b_col
                if title and title.strip().lower() != badge.strip().lower():
                    sender_line = title.strip()
        else:
            # State / Turn Passed / Dungeon Stopwatch: Title in open Smash header + badge + subtitle in plaque
            self._smash_title = (title or badge or "ESTADO").strip().upper()
            self._smash_badge = badge.strip()
            self._smash_badge_col = b_col
            sender_line = subtitle.strip()

        self._smash_title_px = 17
        root = QVBoxLayout(self)
        root.setContentsMargins(15, 33, 15, 11 if not is_pinned else 8)
        root.setSpacing(3)

        if sender_line:
            sub_w = QLabel(sender_line)
            sub_w.setWordWrap(True)
            sub_w.setStyleSheet(
                f"color: {b_col if body else '#e6e0d2'}; font-size: 11px; font-weight: bold; "
                "background: transparent; border: none;"
            )
            root.addWidget(sub_w)

        if body:
            body_w = QLabel(body)
            body_w.setWordWrap(True)
            body_w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            body_w.setStyleSheet(
                "color: #f3eee2; font-size: 11px; background: transparent; border: none;"
            )
            root.addWidget(body_w)

        if not sender_line and not body:
            sp = QLabel("")
            sp.setFixedHeight(8)
            sp.setStyleSheet("background: transparent; border: none;")
            root.addWidget(sp)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Maximum)


class _WakfuLootBundleCard(_CountdownCardBase):
    """Slim open-header Smash Combat Loot plaque with rarity-driven headline, full item names & XP ETA."""

    CARD_WIDTH: int = 318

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
        self._smash_title = _loot_smash_headline(rows, title)
        self._smash_title_px = 18
        pm = load_game_qpixmap("collect", 16, accent)
        if pm is not None and not pm.isNull():
            self._smash_icon_pm = pm
        if total_items > 0:
            self._smash_badge = tr("pills_loot_card_items", n=total_items)
            self._smash_badge_col = accent

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 33, 14, 11)
        root.setSpacing(4)

        for r in rows[:6]:
            row_box = QFrame()
            rc = QColor(r["color"])
            row_box.setStyleSheet(
                f"QFrame {{ background: rgba(24, 30, 42, 178); "
                f"border: none; border-left: 3px solid {r['color']}; border-radius: 3px; }}"
            )
            rl = QHBoxLayout(row_box)
            rl.setContentsMargins(6, 3, 6, 3)
            rl.setSpacing(6)

            ri = QLabel()
            ri.setFixedSize(19, 19)
            ri.setAlignment(Qt.AlignCenter)
            ri.setStyleSheet("background: transparent; border: none;")
            rpm = r.get("pixmap")
            if rpm is None or rpm.isNull():
                rpm = load_game_qpixmap("collect", 15, r["color"])
            if rpm is not None and not rpm.isNull():
                ri.setPixmap(rpm.scaled(19, 19, Qt.KeepAspectRatio, Qt.SmoothTransformation))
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
                "color: #a9b2bf; font-size: 10px; background: transparent; border: none; padding-left: 6px;"
            )
            root.addWidget(more)

        if xp_block and (int(xp_block.get("xp_gain", 0)) > 0 or xp_block.get("fights_left") is not None):
            xp_box = QFrame()
            xp_box.setStyleSheet(
                "QFrame { background: rgba(18, 30, 35, 198); "
                "border: 1px solid rgba(94, 184, 152, 110); border-radius: 4px; }"
            )
            xpl = QVBoxLayout(xp_box)
            xpl.setContentsMargins(7, 4, 7, 5)
            xpl.setSpacing(3)

            top_r = QHBoxLayout()
            top_r.setContentsMargins(0, 0, 0, 0)
            top_r.setSpacing(4)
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
                if xp_block.get("mode") == "rift":
                    eta_badge = (
                        tr("xp_rifts_remaining_one")
                        if int(fl) == 1
                        else tr("xp_rifts_remaining", n=int(fl))
                    )
                    badge_col = "#d09aff"
                else:
                    eta_badge = tr("xp_fights_remaining", n=fl)
                    badge_col = "#7ce6b8"
                if ml is not None:
                    eta_badge += f" · ~{ml}m"
                top_r.addWidget(_make_pill_badge(eta_badge, badge_col))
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
                "color: #e6ddc2; font-size: 10px; font-weight: bold; background: transparent; border: none; padding-left: 2px;"
            )
            root.addWidget(foot)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Maximum)


class _WakfuRankingPillCard(_CountdownCardBase):
    """Compact 60 FPS open-header Smash Bros. Ultimate live combat ranking card."""

    CARD_WIDTH: int = 248
    RANK_WIDTH: int = 248

    def __init__(
        self,
        ranking: dict[str, Any],
        created_at: float = 0.0,
        expires: float = 0.0,
        is_pinned: bool = False,
    ) -> None:
        super().__init__("#f0c869", created_at, expires, is_pinned=is_pinned)
        self.setFixedWidth(self.RANK_WIDTH)
        self._smash_title = "RANKING"
        self._smash_title_px = 18
        self._smash_badge = "T1"
        self._smash_badge_col = "#ffe574"
        self._ranking: dict[str, Any] = {}
        self._bar_vals: dict[str, float] = {}
        self._target_bars: dict[str, float] = {}
        self._top_leader: str = ""
        self._flash_t: float = 0.0
        self._intro_t: float = 0.0
        self._last_tick: float | None = None
        self._trophy_pm = load_game_qpixmap("trophy", 15, "#ffe894")
        self._smash_icon_pm = self._trophy_pm
        self._rec_icons: dict[str, QPixmap | None] = {
            "crit": load_game_qpixmap("crit", 11, "#ffd85c"),
            "damage": load_game_qpixmap("damage", 11, "#ffae52"),
            "heal": load_game_qpixmap("heal", 11, "#6be09a"),
            "armor": load_game_qpixmap("armor", 11, "#6ce0f2"),
        }

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.update_ranking(ranking, created_at=created_at, expires=expires, is_pinned=is_pinned, initial=True)

    def sizeHint(self) -> QSize:
        return QSize(self.RANK_WIDTH, self._compute_height())

    def _compute_height(self) -> int:
        top_dmg = list(self._ranking.get("top_damage") or ())[:3]
        recs = self._collect_records()
        h = 33  # open Smash header + obsidian plaque top padding
        if top_dmg:
            h += len(top_dmg) * 23 + 2
        if recs:
            h += 24  # single compact icon+value record ribbon
        h += 8 if self._is_pinned else 11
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
        trn = max(1, int(self._ranking.get("round_turn") or self._ranking.get("turns", 1)))
        self._smash_badge = f"T{trn}"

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

        e_in = 1.0 - (1.0 - self._intro_t) ** 3
        p.setOpacity(0.85 + 0.15 * e_in)

        w = float(self.width())
        pad_l = 13.0
        pad_r = 13.0
        inner_w = w - pad_l - pad_r
        y = 33.0

        # 1. Compact Top-3 Podium rows (20px height) with animated proportional Smash damage bars
        top_dmg = list(self._ranking.get("top_damage") or ())[:3]
        total_top = sum(int(t[1]) for t in top_dmg) or 1
        medal_cols = (("#ffd95e", "#594414"), ("#d7e0ea", "#333d4a"), ("#df9d65", "#4c311b"))

        f_name = QFont("Segoe UI", 8, QFont.Bold)
        f_val = QFont("Segoe UI", 8, QFont.Black)
        f_val.setItalic(True)
        f_pct = QFont("Segoe UI", 7)
        f_med = QFont("Segoe UI", 7, QFont.Bold)

        for idx, (who, tot, is_en) in enumerate(top_dmg):
            nm_key = str(who)
            disp = monster_display_name(nm_key) if is_en else nm_key
            row_r = QRectF(pad_l, y, inner_w, 20.0)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(22, 28, 38, 210 if idx == 0 else 158))
            p.drawRoundedRect(row_r, 4.0, 4.0)

            bar_frac = max(0.05, min(1.0, float(self._bar_vals.get(nm_key, self._target_bars.get(nm_key, 0.5)))))
            bar_w = max(8.0, (row_r.width() - 2.0) * bar_frac)
            bar_r = QRectF(row_r.left() + 1.0, row_r.bottom() - 3.5, bar_w, 2.8)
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
            p.drawRoundedRect(bar_r, 1.4, 1.4)

            if idx == 0 and self._flash_t > 0.01:
                s_u = 1.0 - self._flash_t
                sx = row_r.left() - 28.0 + (row_r.width() + 56.0) * s_u
                sh = QLinearGradient(sx - 22.0, row_r.top(), sx + 22.0, row_r.bottom())
                a_mid = int(round(92 * self._flash_t))
                sh.setColorAt(0.0, QColor(255, 240, 170, 0))
                sh.setColorAt(0.5, QColor(255, 240, 170, a_mid))
                sh.setColorAt(1.0, QColor(255, 240, 170, 0))
                p.save()
                clip = QPainterPath()
                clip.addRoundedRect(row_r, 4.0, 4.0)
                p.setClipPath(clip)
                p.setBrush(sh)
                p.drawRect(row_r)
                p.restore()

            m_fg, m_bg = medal_cols[min(idx, 2)]
            med_c = QPointF(row_r.left() + 9.0, row_r.top() + 8.5)
            p.setBrush(QColor(m_bg))
            p.setPen(QPen(QColor(m_fg), 1.1))
            p.drawEllipse(med_c, 6.0, 6.0)
            p.setFont(f_med)
            p.setPen(QColor(m_fg))
            p.drawText(QRectF(med_c.x() - 6.0, med_c.y() - 6.0, 12.0, 12.0), Qt.AlignCenter, str(idx + 1))

            val_txt = fmt_compact(int(tot))
            rx = row_r.right() - 5.0
            if len(top_dmg) > 1:
                pct_s = f"{int(round((int(tot) * 100.0) / total_top))}%"
                p.setFont(f_pct)
                pw_pct = float(p.fontMetrics().horizontalAdvance(pct_s)) + 2.0
                p.setPen(QColor("#92a4b4"))
                p.drawText(QRectF(rx - pw_pct, row_r.top() + 1.0, pw_pct, 15.0), Qt.AlignRight | Qt.AlignVCenter, pct_s)
                rx -= pw_pct + 4.0
            p.setFont(f_val)
            vw = float(p.fontMetrics().horizontalAdvance(val_txt)) + 4.0
            p.setPen(QColor("#fff4d4" if idx == 0 else "#e6dfd0"))
            p.drawText(QRectF(rx - vw, row_r.top() + 0.5, vw, 15.0), Qt.AlignRight | Qt.AlignVCenter, val_txt)
            rx -= vw + 5.0

            p.setFont(f_name)
            prefix = "☠" if is_en else ""
            avail_nm = max(32.0, rx - (row_r.left() + 19.0))
            elided = p.fontMetrics().elidedText(f"{prefix}{disp}", Qt.ElideRight, int(avail_nm))
            p.setPen(QColor("#f48c8c" if is_en else ("#84f2dc" if idx == 0 else "#6ed8d0")))
            p.drawText(QRectF(row_r.left() + 19.0, row_r.top() + 0.5, avail_nm, 15.0), Qt.AlignLeft | Qt.AlignVCenter, elided)
            y += 23.0

        # 2. Single-row ultra-compact Icon + Value Record Ribbon
        recs = self._collect_records()
        if recs:
            y += 2.5
            n_rec = len(recs)
            gap = 4.0
            cw = (inner_w - gap * (n_rec - 1)) / float(n_rec)
            f_rv = QFont("Segoe UI", 7, QFont.Black)
            for idx, (ico_k, _tag_txt, _who_txt, val_txt, col_hex) in enumerate(recs):
                cr = QRectF(pad_l + idx * (cw + gap), y, cw, 19.0)
                c_acc = QColor(col_hex)
                p.setBrush(QColor(20, 25, 34, 212))
                p.setPen(QPen(QColor(c_acc.red(), c_acc.green(), c_acc.blue(), 115), 0.9))
                p.drawRoundedRect(cr, 4.0, 4.0)

                ipm = self._rec_icons.get(ico_k)
                has_i = ipm is not None and not ipm.isNull()
                p.setFont(f_rv)
                short_v = val_txt.lstrip("+") if n_rec >= 4 else val_txt
                tw_v = float(p.fontMetrics().horizontalAdvance(short_v))
                tot_c = (13.0 if has_i else 0.0) + tw_v
                sx = cr.left() + max(3.0, (cr.width() - tot_c) * 0.5)
                if has_i:
                    p.drawPixmap(int(sx), int(cr.top() + (cr.height() - ipm.height()) * 0.5), ipm)
                    sx += 13.0
                p.setPen(c_acc)
                p.drawText(
                    QRectF(sx, cr.top(), max(16.0, cr.right() - sx - 2.0), cr.height()),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    p.fontMetrics().elidedText(short_v, Qt.ElideRight, max(16, int(cr.right() - sx - 2.0))),
                )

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
        w = max(
            (max(c.CARD_WIDTH, c.minimumWidth(), c.sizeHint().width()) for c in self._cards),
            default=_CountdownCardBase.CARD_WIDTH,
        )
        if self._cards:
            h = sum(
                max(
                    36,
                    c.heightForWidth(max(c.CARD_WIDTH, c.minimumWidth()))
                    if c.hasHeightForWidth()
                    else c.sizeHint().height(),
                )
                for c in self._cards
            ) + max(0, len(self._cards) - 1) * self._lay.spacing() + 4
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
                        is_r = pos in ("bottom_right", "top_right")
                        card.set_flip_x(is_r)
                        self._cards.append(card)
                        self._lay.addWidget(card, 0, Qt.AlignRight if is_r else Qt.AlignLeft)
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


def _split_delta_visual_text(kind: str, text: str, subtext: str) -> tuple[str, str]:
    """Separate the big Smash impact number from the localized unit/breakdown line for the lower micro-plaque."""
    if subtext:
        return (text.strip(), subtext.strip())
    clean = str(text or "").strip()
    for suf in (" PdV", " Arm.", " Daño"):
        if clean.endswith(suf) and len(clean) > len(suf):
            clean = clean[: -len(suf)].strip()
            break
    if kind == "heal":
        return (clean, f"❤ {tr('pills_rank_heal')} · PdV")
    if kind == "armor":
        return (clean, f"🛡 {tr('pills_rank_armor')}")
    if kind == "damage_taken":
        return (clean, f"❤ {tr('stat_dmg_taken')} · PdV")
    return (clean, "")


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
    pulse_t: float = 1.0,
) -> None:
    """Open-header Smash Bros. Ultimate combat delta painter (exact 268x62 live + calibration handle)."""
    _, col_hex, hi_hex, glow_hex, _suf = _DELTA_LANES[kind]
    acc = QColor(col_hex)
    hi = QColor(hi_hex)
    lo = QColor(glow_hex).darker(125)
    is_left = side == "left"
    is_top = side == "top"
    med_left = is_left or is_top

    main_num, lower_txt = _split_delta_visual_text(kind, text, subtext)

    # 1. Sleek chamfered dark-obsidian lower micro-plaque (y=33..58) matching NarratorToastWindow
    plaque = QRectF(12.0, 33.0, w - 24.0, 25.0)
    cut = 7.0
    pp = QPainterPath()
    if med_left:
        pp.moveTo(plaque.left(), plaque.top())
        pp.lineTo(plaque.right() - cut, plaque.top())
        pp.lineTo(plaque.right(), plaque.top() + cut)
        pp.lineTo(plaque.right(), plaque.bottom())
        pp.lineTo(plaque.left() + cut, plaque.bottom())
        pp.lineTo(plaque.left(), plaque.bottom() - cut)
    else:
        pp.moveTo(plaque.right(), plaque.top())
        pp.lineTo(plaque.left() + cut, plaque.top())
        pp.lineTo(plaque.left(), plaque.top() + cut)
        pp.lineTo(plaque.left(), plaque.bottom())
        pp.lineTo(plaque.right() - cut, plaque.bottom())
        pp.lineTo(plaque.right(), plaque.bottom() - cut)
    pp.closeSubpath()

    # Drop shadow under lower plaque
    p.save()
    p.translate(0.0, 2.0)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 145))
    p.drawPath(pp)
    p.restore()

    p.save()
    p.setClipPath(pp)
    nbg = QLinearGradient(plaque.left(), plaque.top(), plaque.right(), plaque.bottom())
    nbg.setColorAt(0.0, QColor(30, 34, 48, 240))
    nbg.setColorAt(0.5, QColor(15, 18, 27, 248))
    nbg.setColorAt(1.0, QColor(24, 24, 36, 242))
    p.fillPath(pp, nbg)

    # Dual slanted side accent stripes (anchor accent + champagne gold)
    l_col, r_col = (acc, QColor("#ffe574")) if med_left else (QColor("#ffe574"), acc)
    for sx_l, sx_r, col_s in (
        (plaque.left(), plaque.left() + 8.5, l_col),
        (plaque.right() - 8.5, plaque.right(), r_col),
    ):
        sp_p = QPainterPath()
        sp_p.moveTo(sx_l, plaque.top())
        sp_p.lineTo(sx_r, plaque.top())
        sp_p.lineTo(sx_r - 4.5, plaque.bottom())
        sp_p.lineTo(sx_l - 4.5, plaque.bottom())
        sp_p.closeSubpath()
        p.fillPath(sp_p, col_s)

    # Animated diagonal glint sweep across plaque
    if 0.0 <= glint_t < 1.0:
        sx = plaque.left() - 24.0 + (plaque.width() + 48.0) * glint_t
        gl = QLinearGradient(sx - 20.0, plaque.top(), sx + 20.0, plaque.bottom())
        gl.setColorAt(0.0, QColor(255, 255, 255, 0))
        gl.setColorAt(0.5, QColor(255, 250, 226, 86))
        gl.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(plaque, gl)

    # Bottom 2.6px 3-second countdown bar nestled cleanly inside the micro-plaque
    track_w = plaque.width() - 24.0
    bx = plaque.left() + 12.0
    by = plaque.bottom() - 4.2
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(acc.red(), acc.green(), acc.blue(), 46))
    p.drawRoundedRect(QRectF(bx, by, track_w, 2.6), 1.3, 1.3)
    if hold_rem > 0.01:
        bw = track_w * hold_rem
        bar_x = bx if med_left else (bx + track_w - bw)
        bg_b = QLinearGradient(bar_x, 0, bar_x + bw, 0)
        bg_b.setColorAt(0.0, acc)
        bg_b.setColorAt(1.0, hi)
        p.setBrush(bg_b)
        p.drawRoundedRect(QRectF(bar_x, by, bw, 2.6), 1.3, 1.3)
    p.restore()

    # Metallic border around micro-plaque
    p.setBrush(Qt.NoBrush)
    trim = QLinearGradient(plaque.left(), plaque.top(), plaque.right(), plaque.bottom())
    trim.setColorAt(0.0, hi)
    trim.setColorAt(0.5, acc)
    trim.setColorAt(1.0, QColor("#ffe574"))
    p.setPen(QPen(trim, 1.35))
    p.drawPath(pp)

    # Breakdown / unit text inside lower micro-plaque
    if lower_txt:
        sub_r = (
            QRectF(50.0, plaque.top() + 1.5, plaque.right() - 62.0, 17.0)
            if med_left
            else QRectF(plaque.left() + 12.0, plaque.top() + 1.5, plaque.right() - 62.0, 17.0)
        )
        align_h = Qt.AlignLeft if med_left else Qt.AlignRight
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(4, 6, 10, 210))
        p.drawText(sub_r.translated(1.0, 1.0), align_h | Qt.AlignVCenter, lower_txt)
        p.setPen(QColor("#e8f4ff") if subtext else hi)
        p.drawText(sub_r, align_h | Qt.AlignVCenter, lower_txt)

    # 2. Open Floating Smash Diagonal Slash Ribbon + Razor Lightning Streak across upper zone
    _paint_smash_slash_ribbon(
        p,
        w * 0.5,
        20.5,
        w - 8.0,
        23.0,
        acc,
        hi,
        rot_deg=-2.4 if med_left else 2.4,
    )

    # 3. Big Impact Sprite-Cached Smash Metallic-Vector Number (-1.450 / +1.250 / +650)
    glyph, brect = _get_smash_text_path(main_num, 26, 174.0)
    if med_left:
        num_cx = 50.0 + brect.width() * 0.5 + 2.0
    else:
        num_cx = (w - 50.0) - brect.width() * 0.5 - 2.0
    g_prog = glint_t if 0.0 <= glint_t < 1.0 else -1.0
    _paint_smash_vector_glyph(
        p,
        glyph,
        brect,
        num_cx,
        19.5,
        1.0,
        -2.2 if med_left else 2.2,
        g_prog,
        1.0,
        stroke_scale=0.37,
        top_col=QColor("#fffef6"),
        mid_hi_col=hi,
        mid_lo_col=acc,
        bot_col=lo,
        glow_col=QColor(acc.red(), acc.green(), acc.blue(), 132),
    )

    # 4. Floating Glowing Circular Stat Medallion + Impact Shock-Ring
    med_cx = 27.0 if med_left else (w - 27.0)
    _paint_smash_medallion(p, med_cx, 22.5, 14.5, acc, hi, stat_pm, pulse_t=pulse_t)

    # 5. Calibration outline + drag grip chip in edit_mode
    if edit_mode:
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#fae492"), 1.6, Qt.DashLine))
        p.drawRoundedRect(QRectF(2.0, 2.0, w - 4.0, h - 4.0), 6.0, 6.0)
        gx = w - 21.0 if med_left else 5.0
        gy = 5.0
        grip_r = QRectF(gx, gy, 16.0, 16.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 16, 24, 215))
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
                prev_amt = float(it.get("disp_amount", it["amount"]))
                it["amount"] = int(it["amount"]) + int(amount)
                it["disp_amount"] = prev_amt
                it["armor_dmg"] = int(it.get("armor_dmg", 0)) + arm_v
                it["hp_dmg"] = int(it.get("hp_dmg", 0)) + hp_v
                it["created_wall"] = now
                it["age"] = 0.0
                it["started"] = False
                it["glint_t"] = 0.0
                it["hit_t"] = 0.0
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
            it["disp_amount"] = float(amount)
            it["armor_dmg"] = arm_v
            it["hp_dmg"] = hp_v
            it["created_wall"] = now
            it["age"] = self.SLIDE_IN_S if already_in else 0.0
            it["started"] = already_in
            it["glint_t"] = 0.0
            it["hit_t"] = 0.0
            it["text"] = txt
            it["subtext"] = sub
        else:
            self._items = [
                {
                    "kind": self.kind,
                    "amount": int(amount),
                    "disp_amount": float(amount),
                    "armor_dmg": arm_v,
                    "hp_dmg": hp_v,
                    "created_wall": now,
                    "age": 0.0,
                    "started": False,
                    "glint_t": 0.0,
                    "hit_t": 0.0,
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
            it["hit_t"] = min(1.0, float(it.get("hit_t", 1.0)) + dt / 0.28)
            tgt_a = float(it["amount"])
            cur_a = float(it.get("disp_amount", tgt_a))
            if abs(tgt_a - cur_a) > 1.5 and _animations_enabled():
                it["disp_amount"] = cur_a + (tgt_a - cur_a) * min(1.0, dt * 14.0)
            else:
                it["disp_amount"] = tgt_a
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
        hit_t = float(it.get("hit_t", 1.0))
        rx, ry, sc = 0.0, 0.0, 1.0
        if _animations_enabled() and 0.0 <= hit_t < 1.0:
            if self.kind == "damage_taken":
                # Snappy damped impact recoil on incoming damage
                damp = max(0.0, 1.0 - hit_t) ** 1.4
                rx = math.sin(hit_t * math.pi * 4.0) * damp * 5.2
                ry = math.cos(hit_t * math.pi * 3.0) * damp * 1.8
            else:
                # Elastic upward pop on heal / armor gain
                sc = 1.0 + 0.055 * math.sin(hit_t * math.pi) * (1.0 - hit_t * 0.4)
        p.translate(dx + rx, dy + ry)
        if abs(sc - 1.0) > 0.001:
            p.translate(w * 0.5, h * 0.5)
            p.scale(sc, sc)
            p.translate(-w * 0.5, -h * 0.5)
        disp_amt = int(round(float(it.get("disp_amount", it["amount"]))))
        if abs(disp_amt - int(it["amount"])) >= 2:
            disp_txt, disp_sub = self._format_texts(
                disp_amt,
                int(it.get("armor_dmg", 0)),
                int(it.get("hp_dmg", 0)),
            )
        else:
            disp_txt, disp_sub = str(it.get("text", "")), str(it.get("subtext", ""))
        _paint_delta_pill_body(
            p,
            self.kind,
            self._side,
            disp_txt,
            disp_sub,
            self._stat_pm,
            w,
            h,
            hold_rem=hold_rem,
            glint_t=float(it.get("glint_t", 1.0)),
            edit_mode=False,
            pulse_t=hit_t,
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
    """Fullscreen click-through multi-layer 60 FPS combat VFX overlay (KrosmoLens x Smash).

    Supports simultaneous layered effects without cutting each other off:
    - damage_taken: tactical hit (crimson kinetic slashes + heavy Smash corner speedlines),
      armor shatter (crimson hit + flying cyan hex shards), or clean armor block (icy cyan
      hex shockwaves when 100% absorbed by armor).
    - heal: emerald & warm-gold rising vital aura, glowing crosses/orbs, and 4-point stars.
    - armor: crystalline cyan hexagonal force-field perimeter with bottom-to-top scanline wave.
    - ko_normal: refined gold-stasis corner glint + compact top-center chamfered Smash KO tag.
    - ko_epic: giant center Smash Bros. Ultimate staggered "K" -> "O" fighting-game slam with
      shockwaves, diagonal slash ribbon, corner speedlines, and boss portrait nameplate.
    """

    RAMP_IN_S = 0.09
    HOLD_S = 0.28
    FADE_OUT_S = 0.80
    TOTAL_S = RAMP_IN_S + HOLD_S + FADE_OUT_S
    MAX_LAYERS = 6

    _PALETTE: dict[str, tuple[tuple[int, int, int], int]] = {
        "damage_taken": ((214, 30, 50), 66),
        "damage_block": ((70, 224, 240), 54),
        "heal": ((66, 224, 118), 52),
        "armor": ((58, 224, 218), 54),
        "ko_normal": ((168, 85, 247), 54),
        "ko_epic": ((248, 194, 72), 68),
    }
    # Rotating Wakfu x Stasis color variations for normal-enemy K.O. (distinct from molten gold-crimson Boss K.O.)
    _KO_NORMAL_THEMES: tuple[dict[str, Any], ...] = (
        {
            "name": "stasis_violet",
            "vig_rgb": (168, 85, 247),
            "top": "#fff8ff",
            "mhi": "#ebb6ff",
            "mlo": "#a855f7",
            "bot": "#5b21b6",
            "glow": (182, 92, 255, 130),
            "rib_l": (168, 52, 240),
            "rib_r": (74, 226, 248),
            "bolt": "#8cf4ff",
            "ring": (224, 148, 255),
            "dot": "#e8a8ff",
            "stripe_l": "#c062ff",
            "stripe_r": "#6ee8ff",
            "border": "#d896ff",
            "rays": ("#d896ff", "#6ceaff", "#ff6ec7"),
        },
        {
            "name": "wakfu_cyan",
            "vig_rgb": (56, 189, 248),
            "top": "#f4feff",
            "mhi": "#8cf4ff",
            "mlo": "#38bdf8",
            "bot": "#1d4ed8",
            "glow": (68, 206, 255, 130),
            "rib_l": (28, 132, 238),
            "rib_r": (110, 248, 224),
            "bolt": "#fff2a8",
            "ring": (124, 236, 255),
            "dot": "#8cf4ff",
            "stripe_l": "#38bdf8",
            "stripe_r": "#6ef2c8",
            "border": "#7ee8ff",
            "rays": ("#7ee8ff", "#60a5fa", "#ffe574"),
        },
        {
            "name": "neon_coral",
            "vig_rgb": (244, 63, 94),
            "top": "#fff6f8",
            "mhi": "#ffa0b8",
            "mlo": "#f43f5e",
            "bot": "#9f1239",
            "glow": (255, 76, 118, 128),
            "rib_l": (232, 42, 86),
            "rib_r": (168, 85, 247),
            "bolt": "#8cf4ff",
            "ring": (255, 132, 168),
            "dot": "#ffa0b8",
            "stripe_l": "#f43f5e",
            "stripe_r": "#c084fc",
            "border": "#ff8ea8",
            "rays": ("#ff7898", "#c084fc", "#7ceeff"),
        },
    )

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
        self._layers: list[dict[str, Any]] = []
        self._last_tick: float | None = None
        self._screen_index: int = 0
        self._ko_color_idx: int = 0
        self._glyph_cache: dict[int, tuple[QPainterPath, QPainterPath, QRectF, QRectF]] = {}
        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(20)
        self._anim_timer.timeout.connect(self._tick)

    @property
    def _age(self) -> float:
        return float(self._layers[-1]["age"]) if self._layers else self.TOTAL_S

    @_age.setter
    def _age(self, value: float) -> None:
        if self._layers:
            self._layers[-1]["age"] = float(value)
            self._layers[-1]["started"] = True

    def _apply_click_through_win32(self) -> None:
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_NOACTIVATE = 0x08000000
            u32 = ctypes.windll.user32
            style = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(
                hwnd,
                GWL_EXSTYLE,
                style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE,
            )
        except Exception:
            pass

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._apply_click_through_win32()

    def flash(
        self,
        kind: str,
        screen_index: int = 0,
        *,
        amount: int = 0,
        armor_dmg: int = 0,
        hp_dmg: int = 0,
        label: str = "",
        breed_id: int | None = None,
        ko_count: int = 1,
    ) -> None:
        if kind not in ("damage_taken", "heal", "armor", "ko_normal", "ko_epic"):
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
        w, h = float(rect.width()), float(rect.height())

        variant = "hit"
        if kind == "damage_taken":
            if armor_dmg > 0 and hp_dmg <= 0:
                variant = "block"
            elif armor_dmg > 0 and hp_dmg > 0:
                variant = "shatter"
            else:
                variant = "hit"

        if amount > 0:
            inten = max(0.38, min(1.0, float(amount) / 2400.0))
        else:
            inten = 0.78 if kind in ("ko_epic", "damage_taken") else 0.70

        if kind == "ko_epic":
            dur = 2.35
        elif kind == "ko_normal":
            dur = 1.60
        else:
            dur = self.TOTAL_S

        # Coalesce rapid normal KO kills into a Multi-KO badge instead of stacking duplicate banners
        if kind == "ko_normal":
            for lay in reversed(self._layers):
                if lay["kind"] == "ko_normal" and float(lay["age"]) < 0.70:
                    lay["ko_count"] = int(lay.get("ko_count", 1)) + max(1, int(ko_count))
                    if label:
                        lay["label"] = str(label)
                    if breed_id is not None or label:
                        lay["boss_pm"] = load_monster_qpixmap(breed_id, label, width=32, height=32)
                    lay["age"] = min(float(lay["age"]), 0.12)
                    lay["inten"] = min(1.0, float(lay["inten"]) + 0.16)
                    self.update()
                    return

        # Prevent stacking duplicate identical rapid ticks within 90ms
        for lay in reversed(self._layers):
            if lay["kind"] == kind and lay["variant"] == variant and float(lay["age"]) < 0.09 and kind != "ko_epic":
                lay["age"] = 0.0
                lay["inten"] = max(float(lay["inten"]), inten)
                self.update()
                return

        boss_pm = None
        ko_theme: dict[str, Any] | None = None
        if kind == "ko_epic" and (breed_id is not None or label):
            boss_pm = load_monster_qpixmap(breed_id, label, width=44, height=44)
        elif kind == "ko_normal":
            ko_theme = self._KO_NORMAL_THEMES[self._ko_color_idx % len(self._KO_NORMAL_THEMES)]
            self._ko_color_idx += 1
            if breed_id is not None or label:
                boss_pm = load_monster_qpixmap(breed_id, label, width=32, height=32)

        layer: dict[str, Any] = {
            "kind": kind,
            "variant": variant,
            "age": 0.0,
            "dur": dur,
            "started": False,
            "inten": inten,
            "label": str(label or ""),
            "breed_id": breed_id,
            "boss_pm": boss_pm,
            "ko_theme": ko_theme,
            "ko_count": max(1, int(ko_count)),
            "fx": self._spawn_fx(kind, variant, inten, w, h, ko_theme=ko_theme),
        }
        # Only one giant Boss K.O. centered at a time so letters never collide
        if kind == "ko_epic":
            self._layers = [x for x in self._layers if x["kind"] != "ko_epic"]
        self._layers.append(layer)
        if len(self._layers) > self.MAX_LAYERS:
            self._layers = self._layers[-self.MAX_LAYERS :]

        self._last_tick = None
        if not self.isVisible():
            self.show()
        self.raise_()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()

    def stop(self) -> None:
        self._anim_timer.stop()
        self._layers.clear()
        self._last_tick = None
        self.hide()

    def _tick(self) -> None:
        now = time.monotonic()
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.050, max(0.0, now - self._last_tick))
        self._last_tick = now
        alive: list[dict[str, Any]] = []
        needs_full = False
        for lay in self._layers:
            lay["started"] = True
            lay["age"] = float(lay["age"]) + dt
            if lay["age"] < float(lay["dur"]):
                alive.append(lay)
                if lay["kind"] in ("ko_epic", "ko_normal"):
                    needs_full = True
        self._layers = alive
        if not self._layers:
            self.stop()
            return
        if needs_full or self.width() <= 64 or self.height() <= 64:
            self.update()
        else:
            # Edge-only dirty region skips compositing ~60% empty transparent center pixels on hit/heal/armor
            wi, hi = self.width(), self.height()
            ex = max(120, int(wi * 0.17))
            ey = max(100, int(hi * 0.19))
            reg = QRegion(0, 0, wi, ey)
            reg += QRegion(0, hi - ey, wi, ey)
            reg += QRegion(0, 0, ex, hi)
            reg += QRegion(wi - ex, 0, ex, hi)
            self.update(reg)

    def _envelope(self, age: float, dur: float) -> float:
        ramp = self.RAMP_IN_S
        hold = max(0.18, dur * 0.28)
        fade = max(0.15, dur - ramp - hold)
        if age < ramp:
            return max(0.0, age / max(0.001, ramp))
        rel = age - ramp
        if rel < hold:
            return 1.0
        u = max(0.0, min(1.0, (rel - hold) / fade))
        return max(0.0, 1.0 - u) ** 1.55

    @staticmethod
    def _palpha(prog: float) -> float:
        if prog <= 0.0 or prog >= 1.0:
            return 0.0
        return min(1.0, prog / 0.14) * min(1.0, (1.0 - prog) / 0.34)

    def _spawn_fx(
        self,
        kind: str,
        variant: str,
        inten: float,
        w: float,
        h: float,
        ko_theme: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        rnd = random.Random()
        fx: list[dict[str, Any]] = []
        m = min(w, h)

        def side_x() -> float:
            return (rnd.uniform(0.015, 0.13) if rnd.random() < 0.5 else rnd.uniform(0.87, 0.985)) * w

        def perim_pt() -> tuple[float, float]:
            z = rnd.random()
            if z < 0.34:
                return rnd.uniform(0.03, 0.97) * w, rnd.uniform(0.84, 0.985) * h
            if z < 0.50:
                return rnd.uniform(0.03, 0.97) * w, rnd.uniform(0.015, 0.15) * h
            if z < 0.75:
                return rnd.uniform(0.012, 0.125) * w, rnd.uniform(0.06, 0.94) * h
            return rnd.uniform(0.875, 0.988) * w, rnd.uniform(0.06, 0.94) * h

        if kind == "damage_taken":
            if variant == "block":
                # Clean 100% armor absorption: icy cyan hex shockwave rings + deflection sparks
                anchors = (
                    (w * 0.055, h * 0.48),
                    (w * 0.945, h * 0.48),
                    (w * 0.50, h * 0.93),
                    (w * 0.10, h * 0.12),
                    (w * 0.90, h * 0.12),
                )
                for idx, (ax, ay) in enumerate(anchors):
                    fx.append({
                        "t": "hex_ring", "x": ax, "y": ay,
                        "r0": m * 0.030, "r1": m * (0.145 + 0.045 * inten),
                        "delay": idx * 0.04, "dur": 0.64,
                    })
                for _ in range(16):
                    sx, sy = perim_pt()
                    ang = math.atan2(sy - h * 0.5, sx - w * 0.5) + rnd.uniform(-0.7, 0.7)
                    fx.append({
                        "t": "ember", "x": sx, "y": sy,
                        "vx": math.cos(ang) * m * rnd.uniform(0.06, 0.15),
                        "vy": math.sin(ang) * m * rnd.uniform(0.06, 0.15),
                        "s": rnd.uniform(2.6, 5.4), "col": "#9ff8ff",
                        "delay": rnd.uniform(0.0, 0.14), "dur": rnd.uniform(0.45, 0.75),
                    })
            else:
                # Direct HP hit or Armor Shatter: sharp Smash diagonal kinetic slashes + embers
                n_slash = 11 if inten >= 0.65 else 8
                for i in range(n_slash):
                    corner = i % 4
                    cx = (0.04 if corner in (0, 2) else 0.96) * w + rnd.uniform(-0.04, 0.04) * w
                    cy = (0.06 if corner in (0, 1) else 0.94) * h + rnd.uniform(-0.05, 0.05) * h
                    ang = math.atan2(h * 0.5 - cy, w * 0.5 - cx) + rnd.uniform(-0.42, 0.42)
                    fx.append({
                        "t": "slash", "x": cx, "y": cy, "ang": ang,
                        "ln": m * rnd.uniform(0.09, 0.19) * (0.75 + 0.45 * inten),
                        "wd": rnd.uniform(2.4, 5.8),
                        "delay": rnd.uniform(0.0, 0.11), "dur": rnd.uniform(0.42, 0.68),
                    })
                if variant == "shatter":
                    # Flying cyan crystal hex shards breaking off armor!
                    for _ in range(14):
                        sx, sy = perim_pt()
                        ang = math.atan2(sy - h * 0.5, sx - w * 0.5) + rnd.uniform(-0.6, 0.6)
                        fx.append({
                            "t": "shard", "x": sx, "y": sy,
                            "vx": math.cos(ang) * m * rnd.uniform(0.08, 0.19),
                            "vy": math.sin(ang) * m * rnd.uniform(0.08, 0.19) + m * 0.04,
                            "r": rnd.uniform(6.0, 13.0),
                            "rot": rnd.uniform(0.0, math.tau),
                            "spin": rnd.uniform(-5.5, 5.5),
                            "delay": rnd.uniform(0.0, 0.10), "dur": rnd.uniform(0.55, 0.85),
                        })
                for _ in range(16):
                    sx, sy = perim_pt()
                    ang = math.atan2(sy - h * 0.5, sx - w * 0.5) + rnd.uniform(-0.6, 0.6)
                    fx.append({
                        "t": "ember", "x": sx, "y": sy,
                        "vx": math.cos(ang) * m * rnd.uniform(0.05, 0.14),
                        "vy": math.sin(ang) * m * rnd.uniform(0.05, 0.14),
                        "s": rnd.uniform(2.5, 5.5),
                        "col": "#ffb470" if rnd.random() < 0.45 else "#ff5468",
                        "delay": rnd.uniform(0.0, 0.16), "dur": rnd.uniform(0.45, 0.80),
                    })
                if inten >= 0.68:
                    # 4-corner Smash radial speedlines (never entering the central 72%)
                    for k in range(16):
                        ang = (k / 16.0) * math.tau + rnd.uniform(-0.08, 0.08)
                        fx.append({
                            "t": "speedline", "ang": ang,
                            "w_ang": rnd.uniform(0.016, 0.032),
                            "reach": rnd.uniform(0.11, 0.18),
                            "col": "#ff4258" if k % 2 == 0 else "#ffd890",
                            "delay": rnd.uniform(0.0, 0.04), "dur": 0.42,
                        })

        elif kind == "armor":
            # Pre-built perimeter hexagonal shield lattice (~120 cells, zero trig per frame)
            hex_r = max(25.0, min(40.0, m * 0.036))
            dx = hex_r * math.sqrt(3.0)
            dy = hex_r * 1.5
            cols = int(w / dx) + 2
            rows_n = int(h / dy) + 2
            edge_w = max(78.0, w * 0.095)
            edge_b = max(68.0, h * 0.115)
            r_in = hex_r * 0.90
            unit_hex = tuple((math.cos(math.radians(60.0 * k + 30.0)) * r_in, math.sin(math.radians(60.0 * k + 30.0)) * r_in) for k in range(6))
            for row_i in range(rows_n):
                cy = row_i * dy
                off_x = (dx * 0.5) if (row_i % 2) else 0.0
                for col_i in range(cols):
                    cx = col_i * dx + off_x
                    if cx > edge_w and cx < (w - edge_w) and cy < (h - edge_b):
                        continue
                    norm_y = max(0.0, min(1.0, (h - cy) / max(1.0, h)))
                    d_left = 1.0 - min(1.0, cx / max(1.0, edge_w))
                    d_right = 1.0 - min(1.0, (w - cx) / max(1.0, edge_w))
                    d_bot = 1.0 - min(1.0, (h - cy) / max(1.0, edge_b))
                    efade = max(0.18, min(1.0, max(d_left, d_right, d_bot) * 1.45))
                    poly = QPolygonF([QPointF(cx + ux, cy + uy) for ux, uy in unit_hex])
                    fx.append({
                        "t": "hex_cell", "poly": poly,
                        "ny": norm_y, "efade": efade,
                        "delay": 0.0, "dur": 1.0,
                    })
            for _ in range(14):
                fx.append({
                    "t": "diamond", "x": side_x(), "y": rnd.uniform(0.30, 0.96) * h,
                    "rise": rnd.uniform(0.16, 0.34) * h,
                    "s": rnd.uniform(4.5, 9.5),
                    "delay": rnd.uniform(0.04, 0.35), "dur": rnd.uniform(0.55, 0.88),
                    "ph": rnd.uniform(0.0, math.tau),
                })

        elif kind == "heal":
            # Emerald & warm gold rising vital aura, glowing crosses, soft orbs, and stars
            for _ in range(10):
                fx.append({
                    "t": "cross", "x": side_x(), "y": h * rnd.uniform(0.52, 0.96),
                    "s": rnd.uniform(0.011, 0.020) * m,
                    "rise": rnd.uniform(0.16, 0.36) * h,
                    "gold": rnd.random() < 0.35,
                    "delay": rnd.uniform(0.0, 0.36), "dur": rnd.uniform(0.65, 0.96),
                    "ph": rnd.uniform(0.0, math.tau),
                })
            for _ in range(18):
                sx, sy = perim_pt()
                fx.append({
                    "t": "spark", "x": sx, "y": sy,
                    "s": rnd.uniform(0.005, 0.013) * m,
                    "gold": rnd.random() < 0.45,
                    "delay": rnd.uniform(0.0, 0.45), "dur": rnd.uniform(0.55, 0.92),
                    "ph": rnd.uniform(0.0, math.tau),
                })

        elif kind == "ko_normal":
            # Punchy Smash-styled normal-mob KO with rotating Wakfu/Stasis color theme
            th = ko_theme or self._KO_NORMAL_THEMES[0]
            rays = th["rays"]
            for k in range(16):
                ang = (k / 16.0) * math.tau + rnd.uniform(-0.07, 0.07)
                fx.append({
                    "t": "speedline", "ang": ang,
                    "w_ang": rnd.uniform(0.012, 0.022),
                    "reach": rnd.uniform(0.085, 0.14),
                    "col": rays[k % len(rays)],
                    "delay": rnd.uniform(0.0, 0.05), "dur": 0.50,
                })
            for _ in range(16):
                fx.append({
                    "t": "ember", "x": side_x(), "y": h * rnd.uniform(0.20, 0.94),
                    "vx": rnd.uniform(-22.0, 22.0), "vy": -rnd.uniform(0.11, 0.25) * h,
                    "s": rnd.uniform(2.6, 5.2),
                    "col": rays[0] if rnd.random() < 0.6 else rays[1],
                    "delay": rnd.uniform(0.02, 0.24), "dur": rnd.uniform(0.50, 0.85),
                })
            # Local spark burst behind upper-center normal K.O.
            for _ in range(14):
                ang = rnd.uniform(0.0, math.tau)
                dist = m * rnd.uniform(0.07, 0.18)
                fx.append({
                    "t": "ember",
                    "x": w * 0.5 + math.cos(ang) * 14.0,
                    "y": h * 0.15 + math.sin(ang) * 8.0,
                    "vx": math.cos(ang) * dist,
                    "vy": math.sin(ang) * dist * 0.65,
                    "s": rnd.uniform(2.4, 5.0),
                    "col": rays[0] if rnd.random() < 0.55 else rays[2],
                    "delay": rnd.uniform(0.06, 0.16), "dur": rnd.uniform(0.40, 0.68),
                })

        elif kind == "ko_epic":
            # Giant Boss/Archmonster/UB Smash Bros. Ultimate KO burst!
            for k in range(24):
                ang = (k / 24.0) * math.tau + rnd.uniform(-0.05, 0.05)
                fx.append({
                    "t": "speedline", "ang": ang,
                    "w_ang": rnd.uniform(0.014, 0.030),
                    "reach": rnd.uniform(0.13, 0.22),
                    "col": "#ffdf66" if k % 3 == 0 else ("#ff4d5a" if k % 3 == 1 else "#6ee8ff"),
                    "delay": rnd.uniform(0.0, 0.08), "dur": 0.58,
                })
            # Explosive center embers bursting outward behind the giant K.O. letters
            for _ in range(28):
                ang = rnd.uniform(0.0, math.tau)
                dist = m * rnd.uniform(0.16, 0.44)
                fx.append({
                    "t": "ember",
                    "x": w * 0.5 + math.cos(ang) * m * 0.04,
                    "y": h * 0.44 + math.sin(ang) * m * 0.04,
                    "vx": math.cos(ang) * dist,
                    "vy": math.sin(ang) * dist,
                    "s": rnd.uniform(3.2, 7.2),
                    "col": "#fff2a8" if rnd.random() < 0.5 else ("#ff6c38" if rnd.random() < 0.7 else "#72ecff"),
                    "delay": rnd.uniform(0.14, 0.28), "dur": rnd.uniform(0.45, 0.78),
                })

        return fx

    @staticmethod
    def _hex_path(cx: float, cy: float, r: float) -> QPainterPath:
        path = QPainterPath()
        for k in range(6):
            ang = math.radians(60.0 * k + 30.0)
            px = cx + math.cos(ang) * r
            py = cy + math.sin(ang) * r
            if k == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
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

    @staticmethod
    def _cross_path(cx: float, cy: float, r: float) -> QPainterPath:
        t = r * 0.34
        path = QPainterPath()
        path.moveTo(cx - t, cy - r)
        path.lineTo(cx + t, cy - r)
        path.lineTo(cx + t, cy - t)
        path.lineTo(cx + r, cy - t)
        path.lineTo(cx + r, cy + t)
        path.lineTo(cx + t, cy + t)
        path.lineTo(cx + t, cy + r)
        path.lineTo(cx - t, cy + r)
        path.lineTo(cx - t, cy + t)
        path.lineTo(cx - r, cy + t)
        path.lineTo(cx - r, cy - t)
        path.lineTo(cx - t, cy - t)
        path.closeSubpath()
        return path

    def _get_ko_glyphs(
        self, font_px: int
    ) -> tuple[QPainterPath, QPainterPath, QRectF, QRectF]:
        cached = self._glyph_cache.get(font_px)
        if cached is not None:
            return cached
        if len(self._glyph_cache) > 4:
            self._glyph_cache.clear()
        f = QFont("Arial Black", font_px, QFont.Black)
        f.setPixelSize(font_px)
        f.setBold(True)
        f.setItalic(True)
        pk = QPainterPath()
        pk.addText(0.0, 0.0, f, "K")
        rk = pk.boundingRect()
        pk.translate(-rk.center().x(), -rk.center().y())

        po = QPainterPath()
        po.addText(0.0, 0.0, f, "O")
        ro = po.boundingRect()
        po.translate(-ro.center().x(), -ro.center().y())

        res = (pk, po, pk.boundingRect(), po.boundingRect())
        self._glyph_cache[font_px] = res
        return res

    def _paint_vignette(
        self,
        p: QPainter,
        pal_key: str,
        env: float,
        inten: float,
        w: float,
        h: float,
        rgb_override: tuple[int, int, int] | None = None,
    ) -> None:
        rgb, max_a = self._PALETTE.get(pal_key, ((214, 30, 50), 60))
        if rgb_override is not None:
            rgb = rgb_override
        peak = int(round(max_a * env * (0.55 + 0.55 * inten)))
        if peak <= 1:
            return
        r, g, b = rgb
        mid = int(peak * 0.34)
        edge_x = max(60.0, min(200.0, w * 0.115))
        edge_y = max(50.0, min(160.0, h * 0.13))
        p.setRenderHint(QPainter.Antialiasing, False)
        p.setPen(Qt.NoPen)
        for rect, x0, y0, x1, y1 in (
            (QRectF(0.0, 0.0, w, edge_y), 0.0, 0.0, 0.0, edge_y),
            (QRectF(0.0, h - edge_y, w, edge_y), 0.0, h, 0.0, h - edge_y),
            (QRectF(0.0, 0.0, edge_x, h), 0.0, 0.0, edge_x, 0.0),
            (QRectF(w - edge_x, 0.0, edge_x, h), w, 0.0, w - edge_x, 0.0),
        ):
            grad = QLinearGradient(x0, y0, x1, y1)
            grad.setColorAt(0.0, QColor(r, g, b, min(255, peak)))
            grad.setColorAt(0.45, QColor(r, g, b, min(255, mid)))
            grad.setColorAt(1.0, QColor(r, g, b, 0))
            p.fillRect(rect, grad)
        p.setRenderHint(QPainter.Antialiasing, True)

    def _paint_slash(self, p: QPainter, fx: dict[str, Any], a: float, prog: float) -> None:
        e = 1.0 - (1.0 - min(1.0, prog / 0.28)) ** 3
        ln = float(fx["ln"]) * e
        wd = float(fx["wd"]) * (1.0 - prog * 0.55)
        if ln <= 2.0 or wd <= 0.4:
            return
        p.save()
        p.translate(float(fx["x"]), float(fx["y"]))
        p.rotate(math.degrees(float(fx["ang"])))
        # Razor tapered Smash slash diamond
        poly = QPolygonF([
            QPointF(-ln * 0.25, 0.0),
            QPointF(ln * 0.20, -wd),
            QPointF(ln * 0.85, 0.0),
            QPointF(ln * 0.20, wd),
        ])
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(232, 34, 58, int(215 * a)))
        p.drawPolygon(poly)
        inner = QPolygonF([
            QPointF(-ln * 0.12, 0.0),
            QPointF(ln * 0.22, -wd * 0.42),
            QPointF(ln * 0.72, 0.0),
            QPointF(ln * 0.22, wd * 0.42),
        ])
        p.setBrush(QColor(255, 224, 210, int(230 * a)))
        p.drawPolygon(inner)
        p.restore()

    def _paint_shard(self, p: QPainter, fx: dict[str, Any], a: float, prog: float) -> None:
        e = 1.0 - (1.0 - min(1.0, prog)) ** 2
        x = float(fx["x"]) + float(fx["vx"]) * e
        y = float(fx["y"]) + float(fx["vy"]) * e
        r = float(fx["r"]) * (1.0 - prog * 0.35)
        rot = float(fx["rot"]) + float(fx["spin"]) * prog
        p.save()
        p.translate(x, y)
        p.rotate(math.degrees(rot))
        poly = QPolygonF([
            QPointF(0.0, -r),
            QPointF(r * 0.72, -r * 0.2),
            QPointF(r * 0.38, r * 0.85),
            QPointF(-r * 0.65, r * 0.3),
        ])
        p.setBrush(QColor(96, 236, 245, int(195 * a)))
        p.setPen(QPen(QColor(230, 255, 255, int(235 * a)), 1.2))
        p.drawPolygon(poly)
        p.restore()

    def _paint_hex_ring(self, p: QPainter, fx: dict[str, Any], a: float, prog: float) -> None:
        e = 1.0 - max(0.0, 1.0 - max(0.0, min(1.0, prog))) ** 2.4
        r = float(fx["r0"]) + (float(fx["r1"]) - float(fx["r0"])) * e
        cx, cy = float(fx["x"]), float(fx["y"])
        hp = self._hex_path(cx, cy, r)
        p.setBrush(QColor(84, 235, 246, int(52 * a)))
        p.setPen(QPen(QColor(176, 252, 255, int(235 * a)), max(1.2, 4.2 * (1.0 - prog))))
        p.drawPath(hp)
        if r > 14.0:
            hp_in = self._hex_path(cx, cy, r * 0.72)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(232, 255, 255, int(175 * a)), max(1.0, 2.2 * (1.0 - prog))))
            p.drawPath(hp_in)

    def _paint_hex_cell(
        self, p: QPainter, fx: dict[str, Any], env: float, prog: float
    ) -> None:
        ny = float(fx["ny"])
        efade = float(fx.get("efade", 1.0))
        wave = prog * 1.48
        dist = wave - ny
        if dist < -0.18:
            return
        if abs(dist) < 0.20:
            # Bright scanline front
            glow = max(0.0, 1.0 - abs(dist) / 0.20) ** 1.4
            fill_a = int(round((24 + 92 * glow) * env * efade))
            edge_a = int(round((70 + 180 * glow) * env * efade))
            pen_w = 1.1 + 1.5 * glow
        else:
            # Settled crystalline lattice shimmer behind the wave
            trail = max(0.0, 1.0 - max(0.0, dist - 0.20) * 1.1)
            fill_a = int(round(22 * trail * env * efade))
            edge_a = int(round(86 * trail * env * efade))
            pen_w = 1.0
        if edge_a <= 6:
            return
        p.setBrush(QColor(72, 228, 226, fill_a))
        p.setPen(QPen(QColor(166, 252, 250, edge_a), pen_w))
        p.drawPolygon(fx["poly"])

    def _paint_diamond(
        self, p: QPainter, fx: dict[str, Any], a: float, prog: float, age: float
    ) -> None:
        e = 1.0 - (1.0 - min(1.0, prog)) ** 2
        x = float(fx["x"]) + math.sin(age * 3.2 + float(fx["ph"])) * 6.0
        y = float(fx["y"]) - float(fx["rise"]) * e
        s = float(fx["s"]) * (0.75 + 0.35 * math.sin(prog * math.pi))
        poly = QPolygonF([
            QPointF(x, y - s),
            QPointF(x + s * 0.62, y),
            QPointF(x, y + s),
            QPointF(x - s * 0.62, y),
        ])
        p.setPen(QPen(QColor(225, 255, 255, int(225 * a)), 1.0))
        p.setBrush(QColor(96, 240, 238, int(170 * a)))
        p.drawPolygon(poly)

    def _paint_cross(
        self, p: QPainter, fx: dict[str, Any], a: float, prog: float, age: float
    ) -> None:
        e = 1.0 - (1.0 - min(1.0, prog)) ** 2
        xx = float(fx["x"]) + math.sin(age * 2.2 + float(fx["ph"])) * float(self.width()) * 0.006
        yy = float(fx["y"]) - float(fx["rise"]) * e
        sc = float(fx["s"]) * (0.75 + 0.30 * math.sin(prog * math.pi))
        is_gold = bool(fx.get("gold"))
        c_hi = QColor(255, 248, 198, int(240 * a)) if is_gold else QColor(216, 255, 222, int(240 * a))
        c_lo = QColor(242, 204, 96, int(215 * a)) if is_gold else QColor(74, 228, 126, int(225 * a))
        glow = QRadialGradient(xx, yy, sc * 2.1)
        glow.setColorAt(0.0, QColor(c_lo.red(), c_lo.green(), c_lo.blue(), int(92 * a)))
        glow.setColorAt(1.0, QColor(c_lo.red(), c_lo.green(), c_lo.blue(), 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(xx, yy), sc * 2.1, sc * 2.1)
        cg = QLinearGradient(xx, yy - sc, xx, yy + sc)
        cg.setColorAt(0.0, c_hi)
        cg.setColorAt(1.0, c_lo)
        p.setBrush(cg)
        p.drawPath(self._cross_path(xx, yy, sc))

    def _paint_spark(
        self, p: QPainter, fx: dict[str, Any], a: float, age: float
    ) -> None:
        tw = 0.30 + 0.70 * abs(math.sin(age * 4.8 + float(fx["ph"])))
        alpha = int(240 * a * tw)
        if alpha <= 2:
            return
        col = QColor(255, 244, 182, alpha) if fx.get("gold") else QColor(186, 255, 206, alpha)
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawPath(self._spark_path(float(fx["x"]), float(fx["y"]), float(fx["s"]) * (0.75 + 0.45 * tw)))

    def _paint_ember(
        self, p: QPainter, fx: dict[str, Any], a: float, prog: float
    ) -> None:
        e = 1.0 - max(0.0, 1.0 - max(0.0, min(1.0, prog))) ** 2.2
        x = float(fx["x"]) + float(fx["vx"]) * e
        y = float(fx["y"]) + float(fx["vy"]) * e
        s = float(fx["s"]) * (1.0 - prog * 0.45)
        c = QColor(str(fx["col"]))
        p.setPen(Qt.NoPen)
        c_g = QColor(c.red(), c.green(), c.blue(), int(85 * a))
        p.setBrush(c_g)
        p.drawEllipse(QPointF(x, y), s * 2.0, s * 2.0)
        c_c = QColor(c.red(), c.green(), c.blue(), int(235 * a))
        p.setBrush(c_c)
        p.drawEllipse(QPointF(x, y), s * 0.8, s * 0.8)

    def _paint_speedline(
        self, p: QPainter, fx: dict[str, Any], a: float, prog: float, w: float, h: float
    ) -> None:
        cx, cy = w * 0.5, h * 0.5
        ang = float(fx["ang"])
        ca, sa = math.cos(ang), math.sin(ang)
        # Intersect ray with exact viewport border so speedlines pierce cleanly from all 4 sides & corners
        edge_r = min(cx / max(1e-4, abs(ca)), cy / max(1e-4, abs(sa)))
        outer_r = edge_r * 1.05
        in_frac = 1.0 - float(fx["reach"]) * (1.0 - prog * 0.42)
        inner_r = edge_r * max(0.72, in_frac)
        wa = float(fx["w_ang"]) * (1.0 - prog * 0.38)
        p0 = QPointF(cx + math.cos(ang - wa) * outer_r, cy + math.sin(ang - wa) * outer_r)
        p1 = QPointF(cx + math.cos(ang + wa) * outer_r, cy + math.sin(ang + wa) * outer_r)
        tip = QPointF(cx + ca * inner_r, cy + sa * inner_r)
        c = QColor(str(fx["col"]))
        c.setAlpha(int(195 * a))
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawPolygon(QPolygonF([p0, p1, tip]))

    def _paint_heal_ribbons(
        self, p: QPainter, env: float, prog: float, w: float, h: float
    ) -> None:
        # Silky volumetric emerald-gold rising light glow anchored to left & right screen edges (zero hard seam)
        band_y = h * (1.08 - prog * 1.24)
        rx_rad = max(56.0, min(130.0, w * 0.085))
        ry_rad = h * 0.28
        alpha = int(round(120 * env * math.sin(min(1.0, prog) * math.pi)))
        if alpha <= 2:
            return
        p.setPen(Qt.NoPen)
        for edge_x in (0.0, w):
            p.save()
            p.translate(edge_x, band_y)
            p.scale(1.0, ry_rad / max(1.0, rx_rad))
            rg = QRadialGradient(0.0, 0.0, rx_rad)
            rg.setColorAt(0.0, QColor(148, 255, 178, alpha))
            rg.setColorAt(0.45, QColor(248, 232, 146, int(alpha * 0.52)))
            rg.setColorAt(1.0, QColor(72, 224, 124, 0))
            p.setBrush(rg)
            p.drawEllipse(QPointF(0.0, 0.0), rx_rad, rx_rad)
            p.restore()

    def _paint_ko_normal_badge(
        self, p: QPainter, lay: dict[str, Any], w: float, h: float
    ) -> None:
        """Punchy Smash Bros. Ultimate upper-center K.O. callout for normal enemies (distinct from Giant Boss K.O.)."""
        age = float(lay["age"])
        dur = float(lay["dur"])
        t_k_dur = 0.13
        t_o_start = 0.11
        t_o_dur = 0.13
        t_exit_start = dur - 0.34

        if age >= t_exit_start:
            eu = max(0.0, min(1.0, (age - t_exit_start) / max(0.05, dur - t_exit_start)))
            master_a = max(0.0, 1.0 - eu) ** 1.5
            exit_sx = 1.0 + 0.14 * (eu ** 2)
            exit_sy = 1.0 - 0.10 * (eu ** 2)
        else:
            master_a = 1.0
            exit_sx, exit_sy = 1.0, 1.0
        if master_a <= 0.01:
            return

        font_px = max(48, min(72, int(round(h * 0.076))))
        pk, po, rk, ro = self._get_ko_glyphs(font_px)

        cy = h * 0.145
        gap = font_px * 0.22
        total_w = rk.width() + gap + ro.width()
        cx_k = w * 0.5 - total_w * 0.5 + rk.width() * 0.5
        cx_o = w * 0.5 + total_w * 0.5 - ro.width() * 0.5
        cx_dot = (cx_k + rk.width() * 0.5 + cx_o - ro.width() * 0.5) * 0.5
        cx_dot2 = cx_o + ro.width() * 0.5 + font_px * 0.11

        sh_x, sh_y = 0.0, 0.0
        if _animations_enabled() and 0.16 <= age <= 0.34:
            u_s = max(0.0, min(1.0, (age - 0.16) / 0.18))
            amp = max(0.0, 1.0 - u_s) ** 1.4 * 4.2
            sh_x = math.sin(u_s * math.pi * 4.5) * amp
            sh_y = math.cos(u_s * math.pi * 3.5) * amp * 0.6

        p.save()
        p.translate(w * 0.5 + sh_x, cy + sh_y)
        p.scale(exit_sx, exit_sy)
        p.translate(-w * 0.5, -cy)

        th = lay.get("ko_theme") or self._KO_NORMAL_THEMES[0]
        rl_r, rl_g, rl_b = th["rib_l"]
        rr_r, rr_g, rr_b = th["rib_r"]
        bolt_c = QColor(th["bolt"])
        rng_r, rng_g, rng_b = th["ring"]
        gl_r, gl_g, gl_b, gl_a = th["glow"]

        # A. Crisp diagonal Smash slash ribbon themed to this kill's color variation
        if age >= 0.06:
            su = max(0.0, min(1.0, (age - 0.06) / 0.16))
            se = 1.0 - (1.0 - su) ** 3
            rib_w = max(250.0, total_w * 2.45) * se
            rib_h = font_px * 0.50
            p.save()
            p.translate(w * 0.5, cy)
            p.rotate(-6.5)
            p.setOpacity(master_a * 0.92)
            rib = QPolygonF([
                QPointF(-rib_w * 0.54, 0.0),
                QPointF(-rib_w * 0.28, -rib_h * 0.52),
                QPointF(rib_w * 0.32, -rib_h * 0.40),
                QPointF(rib_w * 0.54, 0.0),
                QPointF(rib_w * 0.28, rib_h * 0.52),
                QPointF(-rib_w * 0.32, rib_h * 0.40),
            ])
            rg = QLinearGradient(-rib_w * 0.54, 0.0, rib_w * 0.54, 0.0)
            rg.setColorAt(0.0, QColor(rl_r, rl_g, rl_b, 0))
            rg.setColorAt(0.24, QColor(rl_r, rl_g, rl_b, 215))
            rg.setColorAt(0.50, QColor(20, 18, 36, 234))
            rg.setColorAt(0.76, QColor(rr_r, rr_g, rr_b, 215))
            rg.setColorAt(1.0, QColor(rr_r, rr_g, rr_b, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawPolygon(rib)
            bolt = QPolygonF([
                QPointF(-rib_w * 0.55, 2.0),
                QPointF(0.0, -3.0),
                QPointF(rib_w * 0.55, -1.5),
                QPointF(0.0, 3.0),
            ])
            bs = QLinearGradient(-rib_w * 0.55, 0.0, rib_w * 0.55, 0.0)
            bs.setColorAt(0.0, QColor(bolt_c.red(), bolt_c.green(), bolt_c.blue(), 0))
            bs.setColorAt(0.45, QColor(255, 254, 240, 225))
            bs.setColorAt(0.65, QColor(bolt_c.red(), bolt_c.green(), bolt_c.blue(), 235))
            bs.setColorAt(1.0, QColor(bolt_c.red(), bolt_c.green(), bolt_c.blue(), 0))
            p.setBrush(bs)
            p.drawPolygon(bolt)
            p.restore()

        # B. Crisp expanding shockwave ring on impact
        if 0.14 <= age <= 0.52:
            ru = max(0.0, min(1.0, (age - 0.14) / 0.38))
            re_u = 1.0 - max(0.0, 1.0 - ru) ** 2.4
            rad = font_px * 0.40 + font_px * 2.1 * re_u
            ra = int(round(195 * max(0.0, 1.0 - ru) ** 1.5 * master_a))
            if ra > 3:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(rng_r, rng_g, rng_b, ra), max(1.2, 4.2 * (1.0 - ru))))
                p.drawEllipse(QPointF(w * 0.5, cy), rad, rad * 0.46)

        # C. Staggered mini Smash "K" -> "O" + dots in this kill's color variation
        glyph_kw = {
            "stroke_scale": 0.52,
            "top_col": QColor(th["top"]),
            "mid_hi_col": QColor(th["mhi"]),
            "mid_lo_col": QColor(th["mlo"]),
            "bot_col": QColor(th["bot"]),
            "glow_col": QColor(gl_r, gl_g, gl_b, gl_a),
        }
        uk = max(0.0, min(1.0, age / t_k_dur))
        sc_k = (2.15 - 1.22 * (uk / 0.78) ** 2.1) if uk < 0.78 else (0.93 + 0.07 * (uk - 0.78) / 0.22)
        rot_k = (-14.0 + 8.5 * (uk / 0.78) ** 2.1) if uk < 0.78 else -5.5
        ak = min(1.0, uk / 0.25) * master_a
        gk = (age - 0.30) / 0.38 if 0.30 <= age <= 0.68 else -1.0
        _paint_smash_vector_glyph(p, pk, rk, cx_k, cy, sc_k, rot_k, gk, ak, **glyph_kw)

        if age >= t_o_start:
            uo = max(0.0, min(1.0, (age - t_o_start) / t_o_dur))
            sc_o = (2.25 - 1.32 * (uo / 0.78) ** 2.1) if uo < 0.78 else (0.93 + 0.07 * (uo - 0.78) / 0.22)
            rot_o = (11.0 - 16.5 * (uo / 0.78) ** 2.1) if uo < 0.78 else -5.5
            ao = min(1.0, uo / 0.25) * master_a
            go = (age - 0.36) / 0.38 if 0.36 <= age <= 0.74 else -1.0
            _paint_smash_vector_glyph(p, po, ro, cx_o, cy, sc_o, rot_o, go, ao, **glyph_kw)

            if uo >= 0.55:
                da = min(1.0, (uo - 0.55) / 0.25) * master_a
                ds = font_px * 0.088
                for dx_p in (cx_dot, cx_dot2):
                    p.save()
                    p.setOpacity(da)
                    p.translate(dx_p, cy + rk.height() * 0.34)
                    p.rotate(-12.0)
                    p.setPen(QPen(QColor(12, 10, 18, 250), 3.2))
                    p.setBrush(QColor(th["dot"]))
                    p.drawRect(QRectF(-ds, -ds, ds * 2.0, ds * 2.0))
                    p.restore()

        # D. Multi-KO multiplier stamp (×2 / ×3) to the left of K.O. when 2+ mobs drop together
        ko_n = int(lay.get("ko_count", 1))
        if ko_n > 1 and age >= 0.14:
            f_mk = QFont("Arial Black", max(18, int(font_px * 0.44)), QFont.Black)
            f_mk.setItalic(True)
            mk_s = f"×{ko_n}"
            mx = cx_k - rk.width() * 0.5 - font_px * 0.78
            p.save()
            p.setOpacity(master_a)
            p.setFont(f_mk)
            p.setPen(QColor(10, 8, 16, 240))
            p.drawText(QRectF(mx + 2.0, cy - font_px * 0.40 + 2.0, font_px * 0.85, font_px * 0.80), Qt.AlignCenter, mk_s)
            p.setPen(QColor("#74ecff"))
            p.drawText(QRectF(mx, cy - font_px * 0.40, font_px * 0.85, font_px * 0.80), Qt.AlignCenter, mk_s)
            p.restore()

        # E. Sleek Chamfered Monster Portrait + Name Plaque directly beneath upper-center K.O.
        nm = str(lay.get("label") or "").strip()
        if nm and age >= 0.20:
            nu = max(0.0, min(1.0, (age - 0.20) / 0.16))
            ne = 1.0 - (1.0 - nu) ** 3
            mob_pm = lay.get("boss_pm")
            has_pm = mob_pm is not None and not mob_pm.isNull()
            f_nm = QFont("Segoe UI", 11, QFont.Black)
            f_nm.setItalic(True)
            title = nm.upper()
            tw_n = QFontMetrics(f_nm).horizontalAdvance(title)
            pw = max(170.0, min(340.0, tw_n + (66.0 if has_pm else 44.0)))
            ph = 30.0
            px = (w - pw) * 0.5
            py = cy + font_px * 0.62

            p.save()
            p.setOpacity(ne * master_a)
            p.translate(w * 0.5, py + ph * 0.5)
            p.scale(0.45 + 0.55 * ne, 1.0)
            p.translate(-w * 0.5, -(py + ph * 0.5))

            nr = QRectF(px, py, pw, ph)
            cut_n = 8.5
            np = QPainterPath()
            np.moveTo(nr.left(), nr.top())
            np.lineTo(nr.right() - cut_n, nr.top())
            np.lineTo(nr.right(), nr.top() + cut_n)
            np.lineTo(nr.right(), nr.bottom())
            np.lineTo(nr.left() + cut_n, nr.bottom())
            np.lineTo(nr.left(), nr.bottom() - cut_n)
            np.closeSubpath()

            p.save()
            p.setClipPath(np)
            nbg = QLinearGradient(nr.left(), nr.top(), nr.right(), nr.bottom())
            nbg.setColorAt(0.0, QColor(32, 24, 42, 238))
            nbg.setColorAt(1.0, QColor(15, 17, 26, 246))
            p.fillPath(np, nbg)
            for sx_l, sx_r, col_s in (
                (nr.left(), nr.left() + 9.0, QColor(th["stripe_l"])),
                (nr.right() - 9.0, nr.right(), QColor(th["stripe_r"])),
            ):
                sp_p = QPainterPath()
                sp_p.moveTo(sx_l, nr.top())
                sp_p.lineTo(sx_r, nr.top())
                sp_p.lineTo(sx_r - 4.0, nr.bottom())
                sp_p.lineTo(sx_l - 4.0, nr.bottom())
                sp_p.closeSubpath()
                p.fillPath(sp_p, col_s)
            p.restore()

            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(th["border"]), 1.4))
            p.drawPath(np)

            tx0 = nr.left() + 14.0
            if has_pm:
                p.drawPixmap(int(tx0), int(nr.top() + (ph - mob_pm.height()) * 0.5), mob_pm)
                tx0 += mob_pm.width() + 6.0
            tw_av = max(36.0, nr.right() - tx0 - 12.0)
            p.setFont(f_nm)
            el_n = p.fontMetrics().elidedText(title, Qt.ElideRight, int(tw_av))
            p.setPen(QColor(0, 0, 0, 220))
            p.drawText(QRectF(tx0 + 1.0, nr.top() + 1.0, tw_av, ph), Qt.AlignCenter, el_n)
            p.setPen(QColor("#fff3c8"))
            p.drawText(QRectF(tx0, nr.top(), tw_av, ph), Qt.AlignCenter, el_n)
            p.restore()

        p.restore()

    def _paint_smash_letter(
        self,
        p: QPainter,
        glyph: QPainterPath,
        brect: QRectF,
        cx: float,
        cy: float,
        scale: float,
        rot_deg: float,
        glint_prog: float,
        alpha: float,
    ) -> None:
        """Render a single giant fighting-game Smash Ultimate metallic-fire letter."""
        _paint_smash_vector_glyph(p, glyph, brect, cx, cy, scale, rot_deg, glint_prog, alpha, stroke_scale=1.0)

    def _paint_ko_epic_center(
        self, p: QPainter, lay: dict[str, Any], w: float, h: float
    ) -> None:
        """Giant center Smash Bros. Ultimate staggered 'K' -> 'O' fighting-game impact + Boss plaque."""
        age = float(lay["age"])
        dur = float(lay["dur"])
        t_k_dur = 0.17
        t_o_start = 0.21
        t_o_dur = 0.17
        t_exit_start = dur - 0.50

        # Exit stretch & dissolve
        if age >= t_exit_start:
            eu = max(0.0, min(1.0, (age - t_exit_start) / max(0.05, dur - t_exit_start)))
            master_a = max(0.0, 1.0 - eu) ** 1.5
            exit_sx = 1.0 + 0.18 * (eu ** 2)
            exit_sy = 1.0 - 0.14 * (eu ** 2)
        else:
            master_a = 1.0
            exit_sx, exit_sy = 1.0, 1.0
        if master_a <= 0.01:
            return

        m = min(w, h)
        font_px = max(116, min(215, int(round(h * 0.215))))
        pk, po, rk, ro = self._get_ko_glyphs(font_px)

        cy = h * 0.42
        gap = font_px * 0.22
        total_w = rk.width() + gap + ro.width()
        cx_k = w * 0.5 - total_w * 0.5 + rk.width() * 0.5
        cx_o = w * 0.5 + total_w * 0.5 - ro.width() * 0.5
        cx_dot = (cx_k + rk.width() * 0.5 + cx_o - ro.width() * 0.5) * 0.5
        cx_dot2 = cx_o + ro.width() * 0.5 + font_px * 0.11

        # Fighting-game micro camera shake on K impact (0.12s) and O impact (0.33s)
        sh_x, sh_y = 0.0, 0.0
        if _animations_enabled():
            if 0.11 <= age <= 0.28:
                u = max(0.0, min(1.0, (age - 0.11) / 0.17))
                amp = max(0.0, 1.0 - u) ** 1.4 * 7.0
                sh_x += math.sin(u * math.pi * 4.5) * amp
                sh_y += math.cos(u * math.pi * 3.5) * amp * 0.6
            if 0.31 <= age <= 0.54:
                u = max(0.0, min(1.0, (age - 0.31) / 0.23))
                amp = max(0.0, 1.0 - u) ** 1.4 * 10.0
                sh_x += math.sin(u * math.pi * 5.0) * amp
                sh_y += math.cos(u * math.pi * 4.0) * amp * 0.7

        p.save()
        p.translate(w * 0.5 + sh_x, cy + sh_y)
        p.scale(exit_sx, exit_sy)
        p.translate(-w * 0.5, -cy)

        # A. Dramatic Diagonal Smash Ultimate Energy Slash Ribbon behind "K.O." (fires when O lands)
        if age >= t_o_start:
            su = min(1.0, (age - t_o_start) / 0.22)
            se = 1.0 - (1.0 - su) ** 3
            rib_w = min(w * 0.76, max(440.0, total_w * 2.15)) * se
            rib_h = font_px * 0.44
            p.save()
            p.translate(w * 0.5, cy)
            p.rotate(-9.0)
            p.setOpacity(master_a * 0.92)
            # Wide crimson-gold Smash energy ribbon tapering to sharp fighting-game points
            rib = QPolygonF([
                QPointF(-rib_w * 0.55, 0.0),
                QPointF(-rib_w * 0.28, -rib_h * 0.52),
                QPointF(rib_w * 0.34, -rib_h * 0.38),
                QPointF(rib_w * 0.56, 0.0),
                QPointF(rib_w * 0.28, rib_h * 0.52),
                QPointF(-rib_w * 0.34, rib_h * 0.38),
            ])
            rg = QLinearGradient(-rib_w * 0.55, 0.0, rib_w * 0.56, 0.0)
            rg.setColorAt(0.0, QColor(180, 24, 48, 0))
            rg.setColorAt(0.22, QColor(206, 28, 56, 210))
            rg.setColorAt(0.50, QColor(28, 22, 42, 232))
            rg.setColorAt(0.78, QColor(224, 152, 36, 210))
            rg.setColorAt(1.0, QColor(255, 224, 96, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(rg)
            p.drawPolygon(rib)
            # Razor-sharp cyan-white lightning streak slicing across the ribbon
            bolt = QPolygonF([
                QPointF(-rib_w * 0.58, 4.0),
                QPointF(0.0, -5.0),
                QPointF(rib_w * 0.58, -2.0),
                QPointF(0.0, 5.0),
            ])
            bg_s = QLinearGradient(-rib_w * 0.58, 0.0, rib_w * 0.58, 0.0)
            bg_s.setColorAt(0.0, QColor(110, 238, 255, 0))
            bg_s.setColorAt(0.35, QColor(255, 252, 224, 220))
            bg_s.setColorAt(0.65, QColor(110, 238, 255, 235))
            bg_s.setColorAt(1.0, QColor(110, 238, 255, 0))
            p.setBrush(bg_s)
            p.drawPolygon(bolt)
            p.restore()

        # B. Impact Shockwave Rings for K (0.10s) and O (0.31s)
        for sw_start, sw_cx, sw_col, sw_max in (
            (0.10, cx_k, QColor("#ffe268"), m * 0.24),
            (0.30, cx_o, QColor("#74eaff"), m * 0.30),
            (0.32, w * 0.5, QColor("#ff6248"), m * 0.34),
        ):
            if sw_start <= age <= sw_start + 0.42:
                ru = max(0.0, min(1.0, (age - sw_start) / 0.42))
                re_u = 1.0 - max(0.0, 1.0 - ru) ** 2.6
                rad = font_px * 0.25 + sw_max * re_u
                ra = int(round(215 * max(0.0, 1.0 - ru) ** 1.5 * master_a))
                if ra > 3:
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor(sw_col.red(), sw_col.green(), sw_col.blue(), ra), max(1.5, 6.5 * (1.0 - ru))))
                    p.drawEllipse(QPointF(sw_cx, cy), rad, rad * 0.72)

        # C. Brief blazing white-gold hit-flash halo right when O locks in
        if 0.31 <= age <= 0.49:
            fu = 1.0 - (age - 0.31) / 0.18
            fg_h = QRadialGradient(w * 0.5, cy, font_px * 1.9)
            fg_h.setColorAt(0.0, QColor(255, 252, 226, int(190 * fu * master_a)))
            fg_h.setColorAt(0.5, QColor(255, 200, 72, int(95 * fu * master_a)))
            fg_h.setColorAt(1.0, QColor(255, 120, 40, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(fg_h)
            p.drawEllipse(QPointF(w * 0.5, cy), font_px * 1.9, font_px * 1.25)

        # D. LETTER "K" — Slams in FIRST (0.00s -> 0.17s) with fighting-game overshoot!
        uk = max(0.0, min(1.0, age / t_k_dur))
        if uk < 0.78:
            ek = max(0.0, uk / 0.78) ** 2.2
            sc_k = 2.65 - 1.72 * ek
            rot_k = -18.0 + 11.5 * ek
        else:
            ek2 = (uk - 0.78) / 0.22
            sc_k = 0.93 + 0.07 * ek2
            rot_k = -6.5 + 0.5 * ek2
        ak = min(1.0, uk / 0.25) * master_a
        glint_k = (age - 0.48) / 0.45 if 0.48 <= age <= 0.93 else -1.0
        self._paint_smash_letter(p, pk, rk, cx_k, cy, sc_k, rot_k, glint_k, ak)

        # E. LETTER "O" — Slams in SECOND (0.21s -> 0.38s) right beside K!
        if age >= t_o_start:
            uo = max(0.0, min(1.0, (age - t_o_start) / t_o_dur))
            if uo < 0.78:
                eo = max(0.0, uo / 0.78) ** 2.2
                sc_o = 2.75 - 1.83 * eo
                rot_o = 14.0 - 20.5 * eo
            else:
                eo2 = (uo - 0.78) / 0.22
                sc_o = 0.92 + 0.08 * eo2
                rot_o = -6.5 + 0.5 * eo2
            ao = min(1.0, uo / 0.24) * master_a
            glint_o = (age - 0.56) / 0.45 if 0.56 <= age <= 1.01 else -1.0
            self._paint_smash_letter(p, po, ro, cx_o, cy, sc_o, rot_o, glint_o, ao)

            # Sharp slanted Smash diamond periods completing "K.O."
            if uo >= 0.55:
                da = min(1.0, (uo - 0.55) / 0.25) * master_a
                ds = font_px * 0.088 * (1.35 - 0.35 * min(1.0, (uo - 0.55) / 0.35))
                for dx_p in (cx_dot, cx_dot2):
                    p.save()
                    p.setOpacity(da)
                    p.translate(dx_p, cy + rk.height() * 0.34)
                    p.rotate(-12.0)
                    dot_r = QRectF(-ds, -ds, ds * 2.0, ds * 2.0)
                    p.setPen(QPen(QColor(12, 10, 18, 250), 5.5))
                    p.setBrush(QColor("#ffe666"))
                    p.drawRect(dot_r)
                    p.restore()

        # F. Chamfered Smash Boss Nameplate directly beneath "K.O." (slides open at 0.36s)
        boss_nm = str(lay.get("label") or "").strip()
        if boss_nm and age >= 0.36:
            nu = min(1.0, (age - 0.36) / 0.20)
            ne = 1.0 - (1.0 - nu) ** 3
            boss_pm = lay.get("boss_pm")
            f_bn = QFont("Segoe UI", 13, QFont.Black)
            f_bn.setItalic(True)
            title = f"★  {boss_nm.upper()}  ★"
            tw_b = QFontMetrics(f_bn).horizontalAdvance(title)
            has_pm = boss_pm is not None and not boss_pm.isNull()
            pw = max(220.0, min(460.0, tw_b + (84.0 if has_pm else 56.0)))
            ph = 42.0
            px = (w - pw) * 0.5
            py = cy + font_px * 0.64

            p.save()
            p.setOpacity(ne * master_a)
            p.translate(w * 0.5, py + ph * 0.5)
            p.scale(0.35 + 0.65 * ne, 1.0)
            p.translate(-w * 0.5, -(py + ph * 0.5))

            nr = QRectF(px, py, pw, ph)
            cut_n = 11.0
            np = QPainterPath()
            np.moveTo(nr.left(), nr.top())
            np.lineTo(nr.right() - cut_n, nr.top())
            np.lineTo(nr.right(), nr.top() + cut_n)
            np.lineTo(nr.right(), nr.bottom())
            np.lineTo(nr.left() + cut_n, nr.bottom())
            np.lineTo(nr.left(), nr.bottom() - cut_n)
            np.closeSubpath()

            p.save()
            p.setClipPath(np)
            nbg = QLinearGradient(nr.left(), nr.top(), nr.right(), nr.bottom())
            nbg.setColorAt(0.0, QColor(34, 22, 40, 242))
            nbg.setColorAt(0.5, QColor(18, 18, 28, 248))
            nbg.setColorAt(1.0, QColor(34, 24, 20, 242))
            p.fillPath(np, nbg)
            for sx_l, sx_r, col_s in (
                (nr.left(), nr.left() + 11.0, QColor("#ff505c")),
                (nr.right() - 11.0, nr.right(), QColor("#ffe268")),
            ):
                sp = QPainterPath()
                sp.moveTo(sx_l, nr.top())
                sp.lineTo(sx_r, nr.top())
                sp.lineTo(sx_r - 5.0, nr.bottom())
                sp.lineTo(sx_l - 5.0, nr.bottom())
                sp.closeSubpath()
                p.fillPath(sp, col_s)
            p.restore()

            bg_tr = QLinearGradient(nr.left(), nr.top(), nr.right(), nr.bottom())
            bg_tr.setColorAt(0.0, QColor("#ff6266"))
            bg_tr.setColorAt(0.5, QColor("#ffe574"))
            bg_tr.setColorAt(1.0, QColor("#6ce8ff"))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(bg_tr, 1.8))
            p.drawPath(np)

            tx0 = nr.left() + 18.0
            if has_pm:
                p.drawPixmap(int(tx0), int(nr.top() + (ph - boss_pm.height()) * 0.5), boss_pm)
                tx0 += boss_pm.width() + 8.0
            tw_avail = max(40.0, nr.right() - tx0 - 16.0)
            p.setFont(f_bn)
            el_b = p.fontMetrics().elidedText(title, Qt.ElideRight, int(tw_avail))
            p.setPen(QColor(0, 0, 0, 220))
            p.drawText(QRectF(tx0 + 1.5, nr.top() + 1.5, tw_avail, ph), Qt.AlignCenter, el_b)
            p.setPen(QColor("#fff3c2"))
            p.drawText(QRectF(tx0, nr.top(), tw_avail, ph), Qt.AlignCenter, el_b)
            p.restore()

        p.restore()

    def paintEvent(self, _event) -> None:
        if not self._layers:
            return
        w, h = float(self.width()), float(self.height())
        if w <= 2 or h <= 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        for lay in self._layers:
            age = float(lay["age"])
            dur = float(lay["dur"])
            if age >= dur:
                continue
            env = self._envelope(age, dur)
            if env <= 0.01:
                continue
            kind = str(lay["kind"])
            variant = str(lay["variant"])
            inten = float(lay["inten"])
            pal_key = "damage_block" if (kind == "damage_taken" and variant == "block") else kind
            vig_rgb = lay["ko_theme"]["vig_rgb"] if (kind == "ko_normal" and lay.get("ko_theme")) else None
            self._paint_vignette(p, pal_key, env, inten, w, h, rgb_override=vig_rgb)

            # 2-frame impact edge hit-flash on heavy damage hits
            if kind == "damage_taken" and variant != "block" and inten >= 0.68 and age < 0.065:
                fa = int(round(125 * (1.0 - age / 0.065)))
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(255, 224, 198, fa), 6.0))
                p.drawRect(QRectF(3.0, 3.0, w - 6.0, h - 6.0))

            if kind == "heal":
                self._paint_heal_ribbons(p, env, min(1.0, age / max(0.05, dur)), w, h)

            for fx in lay["fx"]:
                prog = (age - float(fx["delay"])) / max(0.05, float(fx["dur"]) * dur)
                if fx["t"] == "hex_cell":
                    if 0.0 <= prog <= 1.15:
                        self._paint_hex_cell(p, fx, env, prog)
                    continue
                a = env * self._palpha(prog)
                if a <= 0.015:
                    continue
                t = fx["t"]
                if t == "slash":
                    self._paint_slash(p, fx, a, prog)
                elif t == "shard":
                    self._paint_shard(p, fx, a, prog)
                elif t == "hex_ring":
                    self._paint_hex_ring(p, fx, a, prog)
                elif t == "diamond":
                    self._paint_diamond(p, fx, a, prog, age)
                elif t == "cross":
                    self._paint_cross(p, fx, a, prog, age)
                elif t == "spark":
                    self._paint_spark(p, fx, a, age)
                elif t == "ember":
                    self._paint_ember(p, fx, a, prog)
                elif t == "speedline":
                    self._paint_speedline(p, fx, a, prog, w, h)

            if kind == "ko_normal":
                self._paint_ko_normal_badge(p, lay, w, h)
            elif kind == "ko_epic":
                self._paint_ko_epic_center(p, lay, w, h)

        p.end()


def _fmt_eta_minutes(mins: float) -> str:
    if mins < 60.0:
        return f"{int(round(mins))} min"
    if mins < 1440.0:
        return f"{int(round(mins / 60.0))} h"
    return f"{int(round(mins / 1440.0))} d"


def _xp_smash_headline(lvlup: bool, is_rift: bool = False) -> str:
    lang = get_language()
    if lvlup:
        return {"es": "¡NIVEL!", "en": "LVL UP!", "fr": "NIVEAU!", "pt": "NÍVEL!"}.get(lang, "LVL UP!")
    if is_rift:
        return tr("rift_tag")
    return "+XP"


def _zigzag_subpath(
    pts: tuple[QPointF, ...], frac0: float, frac1: float
) -> tuple[QPainterPath, QPointF]:
    """Build exact sub-QPainterPath between normalized arc-length fractions [frac0, frac1] along pts."""
    f0 = max(0.0, min(1.0, float(frac0)))
    f1 = max(f0, min(1.0, float(frac1)))
    seg_lens = [
        math.hypot(pts[i + 1].x() - pts[i].x(), pts[i + 1].y() - pts[i].y())
        for i in range(len(pts) - 1)
    ]
    total_len = sum(seg_lens) or 1.0
    d0 = f0 * total_len
    d1 = f1 * total_len

    path = QPainterPath()
    started = False
    tip = pts[0]
    acc = 0.0
    for i, slen in enumerate(seg_lens):
        p_a, p_b = pts[i], pts[i + 1]
        seg_end = acc + slen
        if seg_end >= d0 and acc <= d1 and slen > 1e-6:
            t_start = max(0.0, min(1.0, (d0 - acc) / slen))
            t_end = max(0.0, min(1.0, (d1 - acc) / slen))
            sa = QPointF(p_a.x() + (p_b.x() - p_a.x()) * t_start, p_a.y() + (p_b.y() - p_a.y()) * t_start)
            sb = QPointF(p_a.x() + (p_b.x() - p_a.x()) * t_end, p_a.y() + (p_b.y() - p_a.y()) * t_end)
            if not started:
                path.moveTo(sa)
                started = True
            path.lineTo(sb)
            tip = sb
        acc = seg_end
    if not started:
        path.moveTo(pts[0])
        tip = pts[0]
    return (path, tip)


class XpProgressBannerWindow(QWidget):
    """Frameless bottom-right zigzag energy-tube XP banner with soft black elliptical fade & diagonal kinetic text."""

    BANNER_W = 268
    BANNER_H = 406
    TOTAL_S = 5.45
    # 4 equal-length (+/-25 deg) crystal conduit legs rising from 0% (bottom) -> 25% -> 50% -> 75% -> 100% (top)
    _TUBE_PTS: tuple[QPointF, ...] = (
        QPointF(72.0, 308.0),   # 0%
        QPointF(192.0, 252.0),  # 25% elbow
        QPointF(72.0, 196.0),   # 50% elbow
        QPointF(192.0, 140.0),  # 75% elbow
        QPointF(72.0, 84.0),    # 100% crown
    )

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
        self._is_rift: bool = False
        self._rift_waves: int = 0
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
        self._card_cache: dict[tuple[bool, bool], QPixmap] = {}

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
        x = rect.right() - self.BANNER_W - 10
        y = rect.bottom() - self.BANNER_H + 6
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
        is_rift: bool = False,
        rift_waves: int = 0,
        alt_normal_fights: int | None = None,
    ) -> None:
        if xp_gained <= 0 and levels <= 0:
            return
        self._xp_gained = int(xp_gained)
        self._levels = int(levels)
        self._is_rift = bool(is_rift)
        self._rift_waves = max(0, int(rift_waves))
        self._prev_pct = max(0.0, min(1.0, float(prev_pct)))
        self._target_pct = max(self._prev_pct, min(1.0, float(new_pct)))
        self._anim_pct = self._prev_pct
        self._disp_xp = self._xp_gained
        self._screen_index = int(screen_index)

        eta_parts: list[str] = []
        if self._is_rift:
            if eta_fights is not None and eta_fights > 0:
                eta_parts.append(
                    tr("xp_banner_eta_rift_one")
                    if int(eta_fights) == 1
                    else tr("xp_banner_eta_rifts", rifts=int(eta_fights))
                )
            if alt_normal_fights is not None and int(alt_normal_fights) > 0:
                eta_parts.append(tr("xp_or_normal_fights", n=int(alt_normal_fights)))
            elif eta_minutes is not None and eta_minutes >= 1.0:
                eta_parts.append(_fmt_eta_minutes(eta_minutes))
        else:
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

    def _get_card_bg(self, lvlup: bool, is_rift: bool = False) -> QPixmap:
        """Pre-render the soft feathered black elliptical aura + empty glass zigzag conduit shell."""
        key = (bool(lvlup), bool(is_rift))
        cached = self._card_cache.get(key)
        if cached is not None:
            return cached
        pm = QPixmap(self.BANNER_W, self.BANNER_H)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)

        w, h = float(self.BANNER_W), float(self.BANNER_H)
        cx, cy = w * 0.5, h * 0.50

        # 1. Soft feathered black elliptical radial gradient fading smoothly to 100% transparent (ZERO box!)
        p.save()
        p.translate(cx, cy)
        p.scale(1.0, 1.52)
        rad = w * 0.47
        eg = QRadialGradient(QPointF(0.0, 0.0), rad)
        eg.setColorAt(0.00, QColor(4, 7, 13, 215))
        eg.setColorAt(0.42, QColor(5, 8, 15, 178))
        eg.setColorAt(0.72, QColor(5, 8, 15, 86))
        eg.setColorAt(0.89, QColor(5, 8, 15, 18))
        eg.setColorAt(1.00, QColor(5, 8, 15, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(eg)
        p.drawEllipse(QPointF(0.0, 0.0), rad, rad)
        p.restore()

        # 2. Empty cylindrical glass zigzag tube shell (outer shadow -> metallic casing -> dark cavity -> glass sheen)
        full_path, _ = _zigzag_subpath(self._TUBE_PTS, 0.0, 1.0)
        rim_col = QColor("#f6dc7e" if lvlup else ("#c882ff" if is_rift else "#62d4e8"))

        # Soft drop shadow underneath the glass tube
        p.save()
        p.translate(0.0, 3.5)
        p.setPen(QPen(QColor(0, 0, 0, 165), 24.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(full_path)
        p.restore()

        # Outer glowing metallic tube casing
        p.setPen(QPen(QColor(rim_col.red(), rim_col.green(), rim_col.blue(), 110), 21.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(full_path)
        p.setPen(QPen(QColor(22, 30, 42, 245), 18.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(full_path)

        # Dark hollow glass cavity
        p.setPen(QPen(QColor(8, 12, 20, 245), 14.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(full_path)

        # Subtle unlit glass reflection hairline along top of empty cavity
        p.save()
        p.translate(-1.0, -2.5)
        p.setPen(QPen(QColor(255, 255, 255, 34), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(full_path)
        p.restore()

        p.end()
        self._card_cache[key] = pm
        return pm

    def _draw_star_emblem(
        self, p: QPainter, cx: float, cy: float, radius: float, lvlup: bool, pulse: float, is_rift: bool = False
    ) -> None:
        halo_col = QColor("#ffdf70" if lvlup else ("#cf82ff" if is_rift else "#62e88a"))
        halo_col.setAlpha(int(round(92 + 60 * pulse)))
        halo_zero = QColor(halo_col)
        halo_zero.setAlpha(0)
        h_grad = QRadialGradient(QPointF(cx, cy), radius * 1.65)
        h_grad.setColorAt(0.0, halo_col)
        h_grad.setColorAt(1.0, halo_zero)
        p.setPen(Qt.NoPen)
        p.setBrush(h_grad)
        p.drawEllipse(QPointF(cx, cy), radius * 1.65, radius * 1.65)

        med_grad = QRadialGradient(QPointF(cx, cy - radius * 0.25), radius * 1.15)
        med_grad.setColorAt(0.0, QColor("#39342a" if lvlup else ("#322146" if is_rift else "#24343c")))
        med_grad.setColorAt(0.7, QColor("#151924"))
        med_grad.setColorAt(1.0, QColor("#0a0d14"))
        p.setBrush(med_grad)
        p.setPen(QPen(QColor("#fae182" if lvlup else ("#e0a8ff" if is_rift else "#9ef5b8")), 1.8))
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
        elif is_rift:
            st_grad.setColorAt(0.0, QColor("#fdf0ff"))
            st_grad.setColorAt(0.5, QColor("#d58aff"))
            st_grad.setColorAt(1.0, QColor("#8c42e8"))
        else:
            st_grad.setColorAt(0.0, QColor("#e8ffe0"))
            st_grad.setColorAt(0.5, QColor("#7cf086"))
            st_grad.setColorAt(1.0, QColor("#32b898"))
        p.setPen(Qt.NoPen)
        p.setBrush(st_grad)
        p.drawPath(star)

    @staticmethod
    def _draw_angled_label(
        p: QPainter,
        cx: float,
        cy: float,
        angle_deg: float,
        text: str,
        font: QFont,
        fg_col: QColor,
        max_w: float,
        pill_accent: QColor | None = None,
    ) -> None:
        """Draw crisp readable diagonal text (never vertical, never flat horizontal) hugging the zigzag geometry."""
        if not text:
            return
        p.save()
        p.translate(cx, cy)
        p.rotate(angle_deg)
        f_rot = QFont(font)
        f_rot.setHintingPreference(QFont.PreferNoHinting)
        p.setFont(f_rot)
        fm = p.fontMetrics()
        disp = fm.elidedText(text, Qt.ElideRight, int(max_w))
        tw = float(fm.horizontalAdvance(disp))
        th = float(fm.height())
        if pill_accent is not None:
            pw = tw + 16.0
            ph = th + 4.0
            sk = 4.5
            bx, by = -pw * 0.5, -ph * 0.5
            bp = QPainterPath()
            bp.moveTo(bx + sk, by)
            bp.lineTo(bx + pw, by)
            bp.lineTo(bx + pw - sk, by + ph)
            bp.lineTo(bx, by + ph)
            bp.closeSubpath()
            p.setBrush(QColor(10, 14, 22, 205))
            p.setPen(QPen(QColor(pill_accent.red(), pill_accent.green(), pill_accent.blue(), 175), 1.1))
            p.drawPath(bp)
        rect = QRectF(-max_w * 0.5, -th * 0.55, max_w, th * 1.15)
        # Heavy dark stroke-style drop shadow for 100% legibility on bright or dark Wakfu maps
        p.setPen(QColor(4, 6, 12, 235))
        for ox, oy in ((-1.2, 0.0), (1.2, 0.0), (0.0, -1.2), (0.0, 1.5), (1.4, 2.0)):
            p.drawText(rect.translated(ox, oy), Qt.AlignCenter, disp)
        p.setPen(fg_col)
        p.drawText(rect, Qt.AlignCenter, disp)
        p.restore()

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
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.setOpacity(alpha)
        p.translate(x_slide, 0.0)

        w = float(self.BANNER_W)
        lvlup = self._levels > 0
        is_rift = self._is_rift
        acc_hex = "#ffd85c" if lvlup else ("#c87eff" if is_rift else "#5ee896")
        acc, acc_hi, acc_lo, acc_glw = _smash_palette_from_hex(acc_hex)
        pts = self._TUBE_PTS

        # 1. Cached soft feathered black ellipse backdrop + empty glass zigzag conduit
        p.drawPixmap(0, 0, self._get_card_bg(lvlup, is_rift))

        # 2. Glowing liquid XP flowing up the zigzag tube (0 -> prev_pct cyan, prev_pct -> anim_pct emerald/rift/gold)
        tip_pt = pts[0]
        if self._anim_pct > 0.002:
            filled_all, tip_pt = _zigzag_subpath(pts, 0.0, self._anim_pct)
            # Soft outer neon energy bloom following the lit conduit
            bloom_col = QColor("#ffd85c" if lvlup else ("#c478ff" if is_rift else "#56e8a6"))
            bloom_col.setAlpha(58)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(bloom_col, 24.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(filled_all)

            if self._prev_pct > 0.002:
                base_p, _ = _zigzag_subpath(pts, 0.0, self._prev_pct)
                bg_liq = QLinearGradient(pts[0].x(), pts[0].y(), pts[-1].x(), pts[-1].y())
                bg_liq.setColorAt(0.0, QColor("#15617a"))
                bg_liq.setColorAt(0.5, QColor("#2496b5"))
                bg_liq.setColorAt(1.0, QColor("#46d0ec"))
                p.setPen(QPen(bg_liq, 12.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(base_p)

            if self._anim_pct > self._prev_pct + 0.002:
                gain_p, tip_pt = _zigzag_subpath(pts, self._prev_pct, self._anim_pct)
                gg_liq = QLinearGradient(pts[0].x(), pts[0].y(), pts[-1].x(), pts[-1].y())
                if is_rift and not lvlup:
                    gg_liq.setColorAt(0.0, QColor("#9848f2"))
                    gg_liq.setColorAt(0.55, QColor("#d982ff"))
                    gg_liq.setColorAt(1.0, QColor("#f7e0ff"))
                else:
                    gg_liq.setColorAt(0.0, QColor("#4de87c"))
                    gg_liq.setColorAt(0.55, QColor("#e8db68"))
                    gg_liq.setColorAt(1.0, QColor("#fff6be"))
                p.setPen(QPen(gg_liq, 12.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(gain_p)

            # Specular glass tube reflection along the lit liquid
            p.save()
            p.translate(-1.2, -2.2)
            p.setPen(QPen(QColor(255, 255, 255, 118), 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(filled_all)
            p.restore()

            # Animated metallic shimmer wave traveling up the filled conduit (1.15s..2.05s)
            if 1.15 <= elapsed <= 2.05:
                su = (elapsed - 1.15) / 0.90
                f_hi = min(self._anim_pct, su * self._anim_pct)
                f_lo = max(0.0, f_hi - 0.14)
                if f_hi > f_lo + 0.005:
                    shim_p, _ = _zigzag_subpath(pts, f_lo, f_hi)
                    p.setPen(QPen(QColor(255, 254, 232, 165), 10.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    p.drawPath(shim_p)

            # Live energy spark riding the advancing liquid meniscus around each zigzag corner!
            if 0.20 <= elapsed <= 1.55:
                sp_a = 1.0 if elapsed < 1.28 else max(0.0, 1.0 - (elapsed - 1.28) / 0.27)
                sp = QRadialGradient(tip_pt, 17.0)
                sp.setColorAt(0.0, QColor(255, 255, 240, int(round(245 * sp_a))))
                sp.setColorAt(0.45, QColor(248, 224, 128, int(round(160 * sp_a))))
                sp.setColorAt(1.0, QColor(248, 224, 128, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(sp)
                p.drawEllipse(tip_pt, 17.0, 17.0)

        # 3. Crystal elbow milestone nodes at 25% (P1), 50% (P2), 75% (P3) that ignite as XP passes them
        for idx_e, frac_m in ((1, 0.25), (2, 0.50), (3, 0.75)):
            ep = pts[idx_e]
            lit = self._anim_pct >= frac_m - 0.005
            if lit:
                glow_e = QRadialGradient(ep, 13.0)
                glow_e.setColorAt(0.0, QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), 175))
                glow_e.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
                p.setPen(Qt.NoPen)
                p.setBrush(glow_e)
                p.drawEllipse(ep, 13.0, 13.0)
            p.setBrush(QColor("#fff4b8" if lit else "#141d28"))
            p.setPen(QPen(acc_hi if lit else QColor("#4c6478"), 1.6))
            d_r = 5.2 if lit else 4.2
            dia = QPolygonF([
                QPointF(ep.x(), ep.y() - d_r),
                QPointF(ep.x() + d_r, ep.y()),
                QPointF(ep.x(), ep.y() + d_r),
                QPointF(ep.x() - d_r, ep.y()),
            ])
            p.drawPolygon(dia)

        # 4. Top Open Floating Smash Crest anchored above the 100% crown (tilted -12 deg)
        _paint_smash_slash_ribbon(p, 138.0, 34.0, 192.0, 22.0, acc, acc_hi, rot_deg=-12.0)
        pulse = max(0.0, 1.0 - abs(elapsed - 0.78) * 0.9) if elapsed < 1.9 else 0.15
        self._draw_star_emblem(p, 66.0, 48.0, 16.5, lvlup, pulse, is_rift=is_rift)

        hd_txt = _xp_smash_headline(lvlup, is_rift)
        hd_glyph, hd_rect = _get_smash_text_path(hd_txt, 20 if (not lvlup and not is_rift) else 18, 130.0)
        glint_h = (elapsed - 0.30) / 0.50 if 0.30 <= elapsed <= 0.80 else -1.0
        _paint_smash_vector_glyph(
            p,
            hd_glyph,
            hd_rect,
            136.0,
            31.0,
            1.0,
            -12.0,
            glint_h,
            1.0,
            stroke_scale=0.34,
            top_col=QColor("#fffef6"),
            mid_hi_col=acc_hi,
            mid_lo_col=acc,
            bot_col=acc_lo,
            glow_col=acc_glw,
        )

        # 5. Ingenious Diagonal Kinetic Text (neither horizontal nor vertical: +/-25 deg hugging the zigzag tube!)
        # 5a. Top leg rider (+25 deg, riding cleanly above P4->P3 with generous clearance below Crest)
        if self._disp_xp > 0 or lvlup:
            if lvlup:
                lvl_tag = {"es": "Nv.", "en": "LVL", "fr": "Niv.", "pt": "Nv."}.get(get_language(), "LVL")
                xp_txt = f"★ +{self._levels} {lvl_tag} · +{fmt_compact(self._disp_xp)} XP"
                xp_col = QColor("#ffea8c")
            else:
                xp_txt = f"+{fmt_compact(self._disp_xp)} XP"
                xp_col = QColor("#e8beff") if is_rift else QColor("#96ff84")
            f_xp = QFont("Segoe UI", 11 if not lvlup else 9, QFont.Black)
            f_xp.setItalic(True)
            self._draw_angled_label(
                p, 152.0, 94.0, 25.0, xp_txt, f_xp, xp_col, 164.0, pill_accent=acc
            )

        # 5b. Bottom leg rider (-25 deg, hugging right beneath P0->P1): Metallic Smash 58% + slanted +16% badge!
        delta_pct = int(round((self._target_pct - self._prev_pct) * 100.0))
        pct_txt = f"{int(round(self._anim_pct * 100))}%"
        pct_glyph, pct_rect = _get_smash_text_path(pct_txt, 22, 114.0)
        p_cx = 118.0 if delta_pct >= 1 else 142.0
        p_cy = 323.0 if delta_pct >= 1 else 312.0
        _paint_smash_vector_glyph(
            p,
            pct_glyph,
            pct_rect,
            p_cx,
            p_cy,
            1.0,
            -25.0,
            -1.0,
            1.0,
            stroke_scale=0.33,
            top_col=QColor("#fffef6"),
            mid_hi_col=QColor("#fff0a8"),
            mid_lo_col=QColor("#f2c852"),
            bot_col=QColor("#b88228"),
            glow_col=QColor(242, 200, 82, 118),
        )
        if delta_pct >= 1:
            f_d = QFont("Segoe UI", 9, QFont.Black)
            f_d.setItalic(True)
            self._draw_angled_label(
                p, 184.0, 292.0, -25.0, f"+{delta_pct}%", f_d, QColor("#9cffb4"), 64.0, pill_accent=QColor("#6ce892")
            )

        # 5c. Bottom diagonal ETA ribbon (-25 deg, parallel below the percentage): Faltan ~6 combates · 11 min
        if self._right_text:
            f_eta = QFont("Segoe UI", 8 if is_rift else 9, QFont.Bold)
            f_eta.setItalic(True)
            self._draw_angled_label(
                p,
                152.0,
                344.0,
                -25.0,
                self._right_text,
                f_eta,
                QColor("#ecd2ff") if is_rift else QColor("#f8e8ae"),
                218.0,
            )

        p.end()


_TIMELINE_MICRO_I18N: dict[str, dict[str, str]] = {
    "es": {
        "now": "ACTUAL",
        "dmg": "daño",
        "taken": "Rec.",
        "heal": "Cura",
        "arm": "Arm.",
        "focus_hdr": "OBJETIVO MÁS DAÑADO",
        "top": "Top",
        "chal_fail": "Reto fallado:",
    },
    "en": {
        "now": "NOW",
        "dmg": "DMG",
        "taken": "In",
        "heal": "Heal",
        "arm": "Arm.",
        "focus_hdr": "MOST DAMAGED TARGET",
        "top": "Top",
        "chal_fail": "Failed:",
    },
    "fr": {
        "now": "ACTUEL",
        "dmg": "dég.",
        "taken": "Reç.",
        "heal": "Soin",
        "arm": "Arm.",
        "focus_hdr": "CIBLE LA PLUS TOUCHÉE",
        "top": "Top",
        "chal_fail": "Défi raté :",
    },
    "pt": {
        "now": "ATUAL",
        "dmg": "dano",
        "taken": "Rec.",
        "heal": "Cura",
        "arm": "Arm.",
        "focus_hdr": "ALVO MAIS ATINGIDO",
        "top": "Top",
        "chal_fail": "Desafio:",
    },
}


def _tl_word(key: str) -> str:
    d = _TIMELINE_MICRO_I18N.get(get_language()) or _TIMELINE_MICRO_I18N["es"]
    return d.get(key, key)


class CombatTimelineOverlayWindow(QWidget):
    """Organic frameless Smash Bros. Ultimate x Wakfu vertical combat Timeline (floating mini-cards + crisp hard shadows)."""

    PANEL_W = 228
    MAX_ROWS = 3
    HEADER_H = 66
    ROW_H = 48
    ROW_H_STATS = 66
    ROW_H_EV = 64
    ROW_H_BOTH = 81
    FOOTER_H = 44
    FOOTER_KICKER_H = 18
    ROW_GAP = 9
    PAD = 8

    def __init__(
        self,
        on_position_saved: Callable[[dict[str, int]], None] | None = None,
    ) -> None:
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

        self._on_position_saved = on_position_saved
        self._screen_index: int = 0
        self._pos_cfg: dict[str, int] = {}
        self._calibrating: bool = False
        self._drag_offset: QPoint | None = None
        self._preview_until: float = 0.0
        self._turn_num: int = 1
        self._dps_text: str = "0/s"
        self._dur_text: str = "0:00"
        self._chal_text: str = ""
        self._rows: list[dict[str, Any]] = []
        self._peak_dmg: int = 1
        self._focus_enemy: str = ""
        self._focus_breed: int | None = None
        self._focus_dmg: str = ""
        self._focus_actor: str = ""
        self._has_danger: bool = False
        self._last_sig: Any = None
        self._hover_alpha: float = 1.0
        self._target_hover: float = 1.0
        self._slide_t: float = 1.0
        self._glint_t: float = 1.0
        self._last_anim_wall: float | None = None
        self._stat_icons: dict[str, QPixmap | None] = {
            "dmg_dealt": load_game_qpixmap("sword", 12, "#f8dc82") or load_game_qpixmap("damage", 12, "#f8dc82"),
            "dmg_taken": load_game_qpixmap("damage", 11, "#ff7b86"),
            "heal": load_game_qpixmap("heal", 11, "#7ee682"),
            "armor": load_game_qpixmap("armor", 11, "#5ce4f2"),
            "clock": load_game_qpixmap("hourglass", 11, "#f4e2a4"),
        }

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._on_preview_done)

    def is_calibrating(self) -> bool:
        return self._calibrating

    def configure(
        self,
        screen_index: int = 0,
        pos_cfg: dict[str, Any] | None = None,
    ) -> None:
        self._screen_index = int(screen_index or 0)
        if isinstance(pos_cfg, dict) and "x" in pos_cfg and "y" in pos_cfg:
            self._pos_cfg = {"x": int(pos_cfg["x"]), "y": int(pos_cfg["y"])}
        else:
            self._pos_cfg = {}
        self._apply_position()

    def _screen_rect(self) -> QRect:
        screens = QApplication.screens()
        if screens:
            idx = max(0, min(self._screen_index, len(screens) - 1))
            return screens[idx].availableGeometry()
        return QRect(0, 0, 1280, 720)

    def _apply_position(self) -> None:
        rect = self._screen_rect()
        if "x" in self._pos_cfg and "y" in self._pos_cfg:
            x = max(rect.left(), min(int(self._pos_cfg["x"]), rect.right() - self.PANEL_W))
            y = max(rect.top(), min(int(self._pos_cfg["y"]), rect.bottom() - max(120, self.height())))
        else:
            # Default: slim vertical Smash pillar parked neatly beside Wakfu's right-edge turn bar
            x = max(rect.left() + 8, rect.right() - self.PANEL_W - 104)
            y = rect.top() + max(56, (rect.height() - max(260, self.height())) // 2 - 20)
        self.move(x, y)

    def _apply_click_through(self, click_through: bool) -> None:
        self.setAttribute(Qt.WA_TransparentForMouseEvents, click_through)
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        if click_through:
            flags |= Qt.WindowTransparentForInput
        was_vis = self.isVisible()
        self.setWindowFlags(flags)
        if sys.platform == "win32":
            try:
                hwnd = int(self.winId())
                u32 = ctypes.windll.user32
                GWL_EXSTYLE = -20
                WS_EX_LAYERED = 0x00080000
                WS_EX_TRANSPARENT = 0x00000020
                WS_EX_NOACTIVATE = 0x08000000
                style = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                if click_through:
                    style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE
                else:
                    style = (style | WS_EX_LAYERED | WS_EX_NOACTIVATE) & ~WS_EX_TRANSPARENT
                u32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            except Exception:
                pass
        if was_vis:
            self.show()
            self.raise_()

    @staticmethod
    def _row_has_secondary(row: dict[str, Any]) -> bool:
        return bool(
            int(row.get("damage_taken", 0)) > 0
            or int(row.get("healing", 0)) > 0
            or int(row.get("armor", 0)) > 0
        )

    def _row_height(self, row: dict[str, Any]) -> int:
        has_s = self._row_has_secondary(row)
        has_e = bool(row.get("events"))
        if has_s and has_e:
            return self.ROW_H_BOTH
        if has_s:
            return self.ROW_H_STATS
        if has_e:
            return self.ROW_H_EV
        return self.ROW_H

    def _resize_to_content(self) -> None:
        rows = self._rows[: self.MAX_ROWS]
        rows_h = sum(self._row_height(r) + self.ROW_GAP for r in rows) if rows else (self.ROW_H + self.ROW_GAP)
        h = (
            69
            + rows_h
            + (self.FOOTER_KICKER_H + self.FOOTER_H + 6 if self._focus_enemy else 0)
            + 8
        )
        if self._calibrating:
            h += 22
        self.setFixedSize(self.PANEL_W, h)

    def _start_entrance(self) -> None:
        self._slide_t = 0.0 if _animations_enabled() else 1.0
        self._glint_t = 0.0 if _animations_enabled() else 1.0
        self._last_anim_wall = None
        if _animations_enabled() and not self._anim_timer.isActive():
            self._anim_timer.start()

    def _tick_anim(self) -> None:
        now = time.monotonic()
        if self._last_anim_wall is None:
            self._last_anim_wall = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_anim_wall))
        self._last_anim_wall = now
        self._slide_t = min(1.0, self._slide_t + dt / 0.24)
        self._glint_t = min(1.0, self._glint_t + dt / 0.55)
        step_h = min(1.0, dt * 11.0) if _animations_enabled() else 1.0
        self._hover_alpha += (self._target_hover - self._hover_alpha) * step_h
        self.update()
        if (
            self._slide_t >= 1.0
            and self._glint_t >= 1.0
            and abs(self._hover_alpha - self._target_hover) < 0.01
        ):
            self._hover_alpha = self._target_hover
            self._anim_timer.stop()

    def _load_sample_data(self) -> None:
        self._turn_num = 3
        self._dur_text = "0:48"
        self._dps_text = "1.9k/s"
        self._chal_text = "1/2"
        self._peak_dmg = 4250
        self._has_danger = False
        self._rows = [
            {
                "turn": 3,
                "damage_dealt": 4250,
                "damage_taken": 640,
                "healing": 820,
                "armor": 0,
                "top_spell": "Hidrólisis",
                "events": "⚡ Preparación Nv.5",
                "danger": False,
                "notable": True,
                "current": True,
            },
            {
                "turn": 2,
                "damage_dealt": 3100,
                "damage_taken": 1250,
                "healing": 0,
                "armor": 950,
                "top_spell": "Espada de Yopuka",
                "events": f"✗ {_tl_word('chal_fail')} Nómada",
                "danger": True,
                "notable": False,
                "current": False,
            },
            {
                "turn": 1,
                "damage_dealt": 1850,
                "damage_taken": 0,
                "healing": 0,
                "armor": 0,
                "top_spell": "Aurora",
                "events": "",
                "danger": False,
                "notable": False,
                "current": False,
            },
        ]
        self._focus_breed = 1167
        self._focus_enemy = monster_display_name("Badskin", breed_id=1167) or "Jefe Jalató"
        self._focus_dmg = "9.2k"
        self._focus_actor = "AllyTwo"
        self._resize_to_content()

    def set_calibrating(self, enabled: bool) -> None:
        want = bool(enabled)
        if want == self._calibrating:
            return
        self._calibrating = want
        if want:
            if not self._rows:
                self._load_sample_data()
            self._apply_click_through(False)
            self._resize_to_content()
            self._apply_position()
            self.setCursor(Qt.SizeAllCursor)
            self._slide_t = 1.0
            self._hover_alpha = 1.0
            self._target_hover = 1.0
            self.show()
            self.raise_()
        else:
            self.unsetCursor()
            self._apply_click_through(True)
            if self._on_position_saved is not None and self._pos_cfg:
                self._on_position_saved(dict(self._pos_cfg))
            self._resize_to_content()
            if time.monotonic() >= self._preview_until:
                self.hide()
        self.update()

    def trigger_sample(self, screen_index: int = 0) -> None:
        self._screen_index = int(screen_index or 0)
        self._load_sample_data()
        self._preview_until = time.monotonic() + 6.5
        self._apply_position()
        self._start_entrance()
        self.show()
        self.raise_()
        self.update()
        self._preview_timer.start(6500)

    def _on_preview_done(self) -> None:
        self._preview_until = 0.0
        if not self._calibrating:
            self.hide()

    def set_hover_faded(self, faded: bool) -> None:
        if self._calibrating:
            return
        want = 0.16 if faded else 1.0
        if abs(want - self._target_hover) > 0.01:
            self._target_hover = want
            if _animations_enabled():
                self._last_anim_wall = None
                if not self._anim_timer.isActive():
                    self._anim_timer.start()
            else:
                self._hover_alpha = want
                self.update()

    def update_from_fight(
        self,
        fight: FightStats | None,
        *,
        in_fight: bool,
        enabled: bool,
        hud_allowed: bool,
        now_wall: float,
    ) -> None:
        """Show and refresh vertical Smash timeline ONLY while in active combat (or calibrating/previewing)."""
        if self._calibrating:
            return
        if not enabled or not hud_allowed:
            if self.isVisible() and now_wall >= self._preview_until:
                self.hide()
            return
        if not in_fight or fight is None:
            if self.isVisible() and now_wall >= self._preview_until:
                self.hide()
            self._last_sig = None
            return

        tl = fight.build_timeline()
        recent = list(reversed(tl[-self.MAX_ROWS :]))
        dur_s = max(0.0, float(fight.combat_duration(now_wall)))
        dps = int(round(fight.damage_dealt / max(1.0, dur_s))) if dur_s >= 1.0 else 0
        focus_enemy = ""
        focus_breed: int | None = None
        focus_dmg = ""
        focus_actor = ""
        if fight.enemy_damage_taken:
            e_nm, e_dmg = max(fight.enemy_damage_taken.items(), key=lambda kv: kv[1])
            bd = fight.enemy_breakdown(e_nm)
            focus_breed = fight.enemy_breeds.get(e_nm)
            focus_enemy = monster_display_name(e_nm, breed_id=focus_breed)
            focus_dmg = fmt_compact(e_dmg)
            focus_actor = bd["by_actor"][0][0] if bd["by_actor"] else ""

        sig = (
            get_language(),
            fight.turns,
            int(dur_s),
            dps,
            fight.challenges_won,
            fight.challenges_total,
            focus_enemy,
            focus_dmg,
            focus_actor,
            tuple(
                (
                    r["turn"],
                    r["damage_dealt"],
                    r["damage_taken"],
                    r["healing"],
                    r["armor"],
                    r["top_spells"][0][0] if r["top_spells"] else "",
                    tuple(r["deaths"]),
                    tuple(r["failed_challenges"]),
                    tuple(r["notable_states"]),
                )
                for r in recent
            ),
        )
        was_hidden = not self.isVisible()
        if sig != self._last_sig:
            prev_turn = self._turn_num
            self._last_sig = sig
            self._turn_num = int(fight.turns)
            self._dur_text = fmt_duration(dur_s)
            self._dps_text = f"{fmt_compact(dps)}/s"
            self._chal_text = f"{fight.challenges_won}/{fight.challenges_total}" if fight.challenges_total > 0 else ""
            self._peak_dmg = max([int(r["damage_dealt"]) for r in tl] + [1])
            built: list[dict[str, Any]] = []
            for idx, r in enumerate(recent):
                top_sp = spell_display_name(r["top_spells"][0][0]) if r["top_spells"] else ""
                evs: list[str] = []
                if r["deaths"]:
                    evs.append("☠ " + ", ".join(r["deaths"][:1]))
                if r["failed_challenges"]:
                    evs.append(f"✗ {_tl_word('chal_fail')} " + ", ".join(r["failed_challenges"][:1]))
                if r["notable_states"]:
                    evs.append("⚡ " + ", ".join(r["notable_states"][:1]))
                built.append(
                    {
                        "turn": r["turn"],
                        "damage_dealt": r["damage_dealt"],
                        "damage_taken": r["damage_taken"],
                        "healing": r["healing"],
                        "armor": r["armor"],
                        "top_spell": top_sp,
                        "events": " · ".join(evs),
                        "danger": bool(r["deaths"] or r["failed_challenges"]),
                        "notable": bool(r["notable_states"]),
                        "current": idx == 0,
                    }
                )
            self._rows = built
            self._has_danger = bool(built and built[0]["danger"])
            self._focus_enemy = focus_enemy
            self._focus_breed = focus_breed
            self._focus_dmg = focus_dmg
            self._focus_actor = focus_actor
            self._resize_to_content()
            self._apply_position()
            if was_hidden or self._turn_num != prev_turn:
                self._glint_t = 0.0 if _animations_enabled() else 1.0
                if _animations_enabled() and not self._anim_timer.isActive():
                    self._last_anim_wall = None
                    self._anim_timer.start()
            self.update()
        if was_hidden:
            self._apply_position()
            self._start_entrance()
            self.show()
            self.raise_()

    def mousePressEvent(self, event) -> None:
        if not self._calibrating:
            return
        if event.button() == Qt.RightButton:
            self.set_calibrating(False)
            return
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._calibrating and self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
            pos = event.globalPos() - self._drag_offset
            self.move(pos)
            self._pos_cfg = {"x": int(pos.x()), "y": int(pos.y())}
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if self._calibrating and event.button() == Qt.LeftButton:
            self._drag_offset = None
            if self._on_position_saved is not None and self._pos_cfg:
                self._on_position_saved(dict(self._pos_cfg))
            event.accept()

    @staticmethod
    def _draw_hard_shadow_text(
        p: QPainter,
        rect: QRectF,
        flags: int,
        text: str,
        fg_col: QColor,
    ) -> None:
        """Draw crisp text with sharp non-blurred drop shadow + 1px dark rim for floating frameless legibility."""
        p.setPen(QColor(3, 5, 10, 245))
        p.drawText(rect.translated(1.8, 2.0), flags, text)
        p.setPen(QColor(5, 7, 13, 225))
        for ox, oy in ((-1.0, 0.0), (1.0, 0.0), (0.0, -1.0), (0.0, 1.0)):
            p.drawText(rect.translated(ox, oy), flags, text)
        p.setPen(fg_col)
        p.drawText(rect, flags, text)

    @staticmethod
    def _paint_mini_card_shell(
        p: QPainter,
        rr: QRectF,
        acc_hex: str,
        *,
        is_primary: bool = False,
        glint_t: float = 1.0,
        cut: float = 9.5,
        right_tooth_col: QColor | None = None,
    ) -> QPainterPath:
        """Paint a bespoke chamfered Smash x Wakfu floating mini-card with sharp non-blurred drop shadow."""
        acc, acc_hi, acc_lo, _ = _smash_palette_from_hex(acc_hex)
        rp = QPainterPath()
        rp.moveTo(rr.left(), rr.top())
        rp.lineTo(rr.right() - cut, rr.top())
        rp.lineTo(rr.right(), rr.top() + cut)
        rp.lineTo(rr.right(), rr.bottom())
        rp.lineTo(rr.left() + cut, rr.bottom())
        rp.lineTo(rr.left(), rr.bottom() - cut)
        rp.closeSubpath()

        # Crisp hard non-blurred drop shadow (offset +3, +4)
        p.save()
        p.translate(3.0, 4.0)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(4, 6, 12, 208))
        p.drawPath(rp)
        p.restore()

        p.save()
        p.setClipPath(rp)

        # Deep obsidian-indigo gradient (brighter jewel sheen on active/primary card)
        rbg = QLinearGradient(rr.left(), rr.top(), rr.right(), rr.bottom())
        if is_primary:
            rbg.setColorAt(0.0, QColor(36, 44, 62, 244))
            rbg.setColorAt(0.55, QColor(18, 23, 35, 248))
            rbg.setColorAt(1.0, QColor(24, 24, 38, 246))
        else:
            rbg.setColorAt(0.0, QColor(24, 30, 44, 236))
            rbg.setColorAt(0.6, QColor(14, 18, 28, 242))
            rbg.setColorAt(1.0, QColor(18, 20, 32, 240))
        p.fillPath(rp, rbg)

        # Subtle internal Smash diagonal speed-slash texture + directional accent wash
        p.setPen(Qt.NoPen)
        wash = QLinearGradient(rr.left(), 0.0, rr.left() + 86.0, 0.0)
        wash.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 64 if is_primary else 42))
        wash.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
        p.fillRect(rr, wash)

        for xf, wpx, al_s, col_s in (
            (0.48, 26.0, 20 if is_primary else 13, acc),
            (0.61, 8.0, 28 if is_primary else 16, QColor("#fae492")),
        ):
            sl = QPainterPath()
            x0 = rr.left() + rr.width() * xf
            dx_s = -rr.height() * 0.45
            sl.moveTo(x0, rr.top())
            sl.lineTo(x0 + wpx, rr.top())
            sl.lineTo(x0 + wpx + dx_s, rr.bottom())
            sl.lineTo(x0 + dx_s, rr.bottom())
            sl.closeSubpath()
            p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), al_s))

        # Bold slanted left metallic accent blade
        st_l = QPainterPath()
        st_l.moveTo(rr.left(), rr.top())
        st_l.lineTo(rr.left() + 8.5, rr.top())
        st_l.lineTo(rr.left() + 3.5, rr.bottom())
        st_l.lineTo(rr.left(), rr.bottom())
        st_l.closeSubpath()
        lg_l = QLinearGradient(0.0, rr.top(), 0.0, rr.bottom())
        lg_l.setColorAt(0.0, acc_hi)
        lg_l.setColorAt(0.55, acc)
        lg_l.setColorAt(1.0, acc_lo)
        p.fillPath(st_l, lg_l)

        # Crisp slanted right champagne-gold tooth
        r_tooth = right_tooth_col or QColor(255, 229, 116, 195 if is_primary else 115)
        st_r = QPainterPath()
        st_r.moveTo(rr.right() - 5.5, rr.top())
        st_r.lineTo(rr.right(), rr.top())
        st_r.lineTo(rr.right(), rr.bottom())
        st_r.lineTo(rr.right() - 8.0, rr.bottom())
        st_r.closeSubpath()
        p.fillPath(st_r, r_tooth)

        # Crisp top glass specular hairline
        p.setPen(QPen(QColor(255, 250, 226, 62 if is_primary else 34), 1.1))
        p.drawLine(QPointF(rr.left() + 10.0, rr.top() + 1.2), QPointF(rr.right() - cut - 3.0, rr.top() + 1.2))

        # Animated diagonal glint sweep on active card
        if is_primary and 0.0 <= glint_t < 1.0:
            gx = rr.left() - 28.0 + (rr.width() + 56.0) * glint_t
            gp = QPainterPath()
            gp.moveTo(gx, rr.top())
            gp.lineTo(gx + 18.0, rr.top())
            gp.lineTo(gx + 2.0, rr.bottom())
            gp.lineTo(gx - 16.0, rr.bottom())
            gp.closeSubpath()
            p.setPen(Qt.NoPen)
            p.fillPath(gp, QColor(255, 248, 210, int(round(92 * (1.0 - glint_t)))))
        p.restore()

        # Dual-tone metallic bevel border
        trim = QLinearGradient(rr.left(), rr.top(), rr.right(), rr.bottom())
        trim.setColorAt(0.0, acc_hi if is_primary else QColor(acc.red(), acc.green(), acc.blue(), 195))
        trim.setColorAt(0.5, acc if is_primary else QColor(96, 118, 144, 175))
        trim.setColorAt(1.0, QColor("#ffe574") if is_primary else QColor(246, 220, 126, 130))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(trim, 1.45 if is_primary else 1.1))
        p.drawPath(rp)
        return rp

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        e_in = 1.0 - (1.0 - self._slide_t) ** 3
        dx = (1.0 - e_in) * 20.0
        alpha = (0.15 + 0.85 * e_in) * (1.0 if self._calibrating else self._hover_alpha)
        p.setOpacity(alpha)
        p.translate(dx, 0.0)

        w, h = float(self.width()), float(self.height())
        if self._calibrating:
            p.setPen(QPen(QColor("#fff0a8"), 1.8, Qt.DashLine))
            p.setBrush(QColor(12, 16, 24, 92))
            p.drawRoundedRect(QRectF(3.0, 3.0, w - 6.0, h - 8.0), 8.0, 8.0)

        # --- 1. OPEN FLOATING SMASH TURN CREST (Zero outer box!) ---
        acc_hex = "#e85a5f" if self._has_danger else "#f6dc7e"
        acc, acc_hi, acc_lo, acc_glw = _smash_palette_from_hex(acc_hex)
        _paint_smash_slash_ribbon(p, w * 0.5, 22.0, w - 6.0, 23.0, acc, acc_hi, rot_deg=-2.8)

        cx = 24.0
        cy = 23.0
        rad = 16.0
        _paint_smash_medallion(p, cx, cy, rad, acc, acc_hi)
        t_str = f"T{self._turn_num}"
        f_t = QFont("Segoe UI", 11 if self._turn_num < 10 else 9, QFont.Black)
        f_t.setItalic(True)
        p.setFont(f_t)
        p.setPen(QColor(0, 0, 0, 210))
        p.drawText(QRectF(cx - rad + 1.2, cy - rad + 2.2, rad * 2, rad * 2), Qt.AlignCenter, t_str)
        p.setPen(QColor("#fff5c8"))
        p.drawText(QRectF(cx - rad, cy - rad + 1, rad * 2, rad * 2), Qt.AlignCenter, t_str)

        tl_title = tr("combat_tab_timeline").upper()
        t_glyph, t_rect = _get_smash_text_path(tl_title, 17, max(82.0, w - 58.0))
        t_cx = 48.0 + t_rect.width() * 0.5 + 1.0
        g_prog = self._glint_t if 0.0 <= self._glint_t < 1.0 else -1.0
        _paint_smash_vector_glyph(
            p,
            t_glyph,
            t_rect,
            t_cx,
            21.5,
            1.0,
            -2.2,
            g_prog,
            1.0,
            stroke_scale=0.31,
            top_col=QColor("#fffef6"),
            mid_hi_col=acc_hi,
            mid_lo_col=acc,
            bot_col=acc_lo,
            glow_col=acc_glw,
        )

        # --- 2. FREE FLOATING KPI TEXTS (No box, crisp hard non-blurred shadow!) ---
        dps_clean = self._dps_text[:-2] if self._dps_text.endswith("/s") else self._dps_text
        dps_full = f"{dps_clean} DPS"
        f_dps = QFont("Segoe UI", 10, QFont.Black)
        f_dps.setItalic(True)
        p.setFont(f_dps)
        self._draw_hard_shadow_text(
            p, QRectF(10.0, 44.0, w * 0.52, 18.0), Qt.AlignLeft | Qt.AlignVCenter, dps_full, QColor("#7cf2ff")
        )

        # Crisp timer + challenge readout with painted Wakfu clock / target dot (zero stacked color-emoji ghosting)
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        fm_m = p.fontMetrics()
        rx_m = w - 10.0
        if self._chal_text:
            cw_ch = float(fm_m.horizontalAdvance(self._chal_text)) + 2.0
            self._draw_hard_shadow_text(
                p, QRectF(rx_m - cw_ch, 45.0, cw_ch, 17.0), Qt.AlignRight | Qt.AlignVCenter, self._chal_text, QColor("#ffd87c")
            )
            rx_m -= cw_ch + 13.0
            tc = QPointF(rx_m + 5.5, 53.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(4, 6, 12, 235))
            p.drawEllipse(tc + QPointF(1.2, 1.4), 5.0, 5.0)
            p.setBrush(QColor("#ff626c"))
            p.setPen(QPen(QColor("#fff3d6"), 1.1))
            p.drawEllipse(tc, 4.3, 4.3)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#fff3d6"))
            p.drawEllipse(tc, 1.5, 1.5)
            rx_m -= 8.0
        dur_w = float(fm_m.horizontalAdvance(self._dur_text)) + 2.0
        self._draw_hard_shadow_text(
            p, QRectF(rx_m - dur_w, 45.0, dur_w, 17.0), Qt.AlignRight | Qt.AlignVCenter, self._dur_text, QColor("#f4f8fc")
        )
        clk_pm = self._stat_icons.get("clock")
        if clk_pm is not None and not clk_pm.isNull():
            p.drawPixmap(int(rx_m - dur_w - 13.5), 48, clk_pm)

        # Subtle organic Wakfu spine filament linking floating cards vertically (no box!)
        rows_vis = self._rows[: self.MAX_ROWS]
        if rows_vis:
            spine_y0 = 66.0
            spine_y1 = 69.0 + sum(self._row_height(r) + self.ROW_GAP for r in rows_vis) - self.ROW_GAP - 12.0
            if spine_y1 > spine_y0 + 10.0:
                sp_g = QLinearGradient(0.0, spine_y0, 0.0, spine_y1)
                sp_g.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 190))
                sp_g.setColorAt(0.65, QColor(72, 201, 224, 150))
                sp_g.setColorAt(1.0, QColor(72, 201, 224, 25))
                p.setPen(QPen(QColor(4, 6, 12, 190), 3.6, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(21.0, spine_y0), QPointF(21.0, spine_y1))
                p.setPen(QPen(sp_g, 1.8, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(21.0, spine_y0), QPointF(21.0, spine_y1))

        # --- 3. ORGANIC FLOATING INDIVIDUAL TURN MINI-CARDS ---
        y = 69.0
        peak = max(1, self._peak_dmg)
        dmg_word = _tl_word("dmg")
        now_word = _tl_word("now")
        for idx_r, r in enumerate(rows_vis):
            rh = float(self._row_height(r))
            is_cur = bool(r.get("current"))
            is_dng = bool(r.get("danger"))
            is_not = bool(r.get("notable"))
            # Subtle organic cascade: active turn sits forward; past turns recess 5px right
            rx_l = 8.0 if idx_r == 0 else 13.0
            rw = (w - 15.0) if idx_r == 0 else (w - 20.0)
            rr = QRectF(rx_l, y, rw, rh)
            acc_card_hex = "#e85a5f" if is_dng else ("#f6dc7e" if (is_cur or is_not) else "#3ec8dc")
            accent = QColor(acc_card_hex)

            rp = self._paint_mini_card_shell(
                p, rr, acc_card_hex, is_primary=is_cur, glint_t=self._glint_t, cut=9.5
            )

            # Proportional burst-damage meter bar clipped cleanly at bottom bevel
            frac = max(0.04, min(1.0, float(r["damage_dealt"]) / float(peak))) if r["damage_dealt"] > 0 else 0.0
            p.save()
            p.setClipPath(rp)
            bar_y = rr.bottom() - 4.2
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(8, 12, 20, 215))
            p.drawRoundedRect(QRectF(rr.left() + 8.0, bar_y, rr.width() - 16.0, 2.8), 1.4, 1.4)
            if frac > 0.0:
                bg_bar = QLinearGradient(rr.left() + 8.0, bar_y, rr.right() - 8.0, bar_y)
                bg_bar.setColorAt(0.0, accent)
                bg_bar.setColorAt(1.0, QColor("#fff0b4") if is_cur else QColor("#64e0f2"))
                p.setBrush(bg_bar)
                p.drawRoundedRect(QRectF(rr.left() + 8.0, bar_y, (rr.width() - 16.0) * frac, 2.8), 1.4, 1.4)
            p.restore()

            tx = rr.left() + 11.0
            tw = rr.width() - 20.0

            # Row Line 1: Slanted Turn Emblem (+ skewed ACTUAL tag) | Sword + Damage + "daño"
            tn_txt = f"T{r['turn']}"
            f_tn = QFont("Segoe UI", 8, QFont.Black)
            f_tn.setItalic(True)
            p.setFont(f_tn)
            tw_tn = max(24.0, float(p.fontMetrics().horizontalAdvance(tn_txt)) + 10.0)
            tn_p = QPainterPath()
            sk = 3.5
            tn_x, tn_y, tn_h = tx, rr.top() + 4.5, 15.0
            tn_p.moveTo(tn_x + sk, tn_y)
            tn_p.lineTo(tn_x + tw_tn, tn_y)
            tn_p.lineTo(tn_x + tw_tn - sk, tn_y + tn_h)
            tn_p.lineTo(tn_x, tn_y + tn_h)
            tn_p.closeSubpath()
            p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 44 if is_cur else 28))
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 190), 1.0))
            p.drawPath(tn_p)
            p.setPen(QColor("#fff5cc") if is_cur else accent)
            p.drawText(QRectF(tn_x, tn_y, tw_tn, tn_h), Qt.AlignCenter, tn_txt)

            if is_cur:
                f_nw = QFont("Segoe UI", 6, QFont.Black)
                f_nw.setItalic(True)
                p.setFont(f_nw)
                nw_w = float(p.fontMetrics().horizontalAdvance(now_word)) + 10.0
                nw_x = tn_x + tw_tn + 3.0
                nw_p = QPainterPath()
                nw_p.moveTo(nw_x + sk, tn_y + 1.0)
                nw_p.lineTo(nw_x + nw_w, tn_y + 1.0)
                nw_p.lineTo(nw_x + nw_w - sk, tn_y + tn_h - 1.0)
                nw_p.lineTo(nw_x, tn_y + tn_h - 1.0)
                nw_p.closeSubpath()
                p.setBrush(QColor(246, 220, 126, 225))
                p.setPen(Qt.NoPen)
                p.drawPath(nw_p)
                p.setPen(QColor("#141822"))
                p.drawText(QRectF(nw_x, tn_y + 1.0, nw_w, tn_h - 2.0), Qt.AlignCenter, now_word)

            rx_top = rr.right() - 9.0
            f_dw = QFont("Segoe UI", 7, QFont.Bold)
            p.setFont(f_dw)
            dw_px = float(p.fontMetrics().horizontalAdvance(dmg_word)) + 2.0
            p.setPen(QColor("#a6bacb"))
            p.drawText(QRectF(rx_top - dw_px, rr.top() + 5.0, dw_px, 15.0), Qt.AlignRight | Qt.AlignVCenter, dmg_word)
            rx_top -= dw_px + 3.0

            f_dm = QFont("Segoe UI", 11, QFont.Black)
            f_dm.setItalic(True)
            p.setFont(f_dm)
            dmg_s = fmt_compact(r["damage_dealt"])
            dm_w = float(p.fontMetrics().horizontalAdvance(dmg_s)) + 3.0
            p.setPen(QColor(0, 0, 0, 225))
            p.drawText(QRectF(rx_top - dm_w + 1.4, rr.top() + 4.0, dm_w, 17.0), Qt.AlignRight | Qt.AlignVCenter, dmg_s)
            p.setPen(QColor("#fff8e6") if is_cur else QColor("#e2edf2"))
            p.drawText(QRectF(rx_top - dm_w, rr.top() + 3.0, dm_w, 17.0), Qt.AlignRight | Qt.AlignVCenter, dmg_s)
            rx_top -= dm_w + 15.0

            sw_pm = self._stat_icons.get("dmg_dealt")
            if sw_pm is not None and not sw_pm.isNull():
                p.drawPixmap(int(rx_top), int(rr.top() + 6.0), sw_pm)

            # Row Line 2: Framed 16x16 spell icon socket + full top spell name
            cur_y = rr.top() + 23.0
            sp_nm = str(r.get("top_spell") or "")
            sp_x = tx
            sp_avail = tw
            if sp_nm:
                sp_pm = load_spell_qpixmap(sp_nm, 14)
                if sp_pm is not None and not sp_pm.isNull():
                    sock = QRectF(sp_x, cur_y, 16.0, 16.0)
                    p.setBrush(QColor(10, 14, 22, 230))
                    p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 130), 0.9))
                    p.drawRoundedRect(sock, 3.0, 3.0)
                    p.drawPixmap(int(sp_x + 1.0), int(cur_y + 1.0), sp_pm)
                    sp_x += 20.0
                    sp_avail = max(16.0, sp_avail - 20.0)
                p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                p.setPen(QColor("#dce9f0"))
                p.drawText(
                    QRectF(sp_x, cur_y, sp_avail, 16.0),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    p.fontMetrics().elidedText(sp_nm, Qt.ElideRight, int(sp_avail)),
                )
            cur_y += 19.0

            # Row Line 3 (optional): Skewed Smash stat chips for Damage Taken / Healing / Armor
            sec_chips: list[tuple[str, str, str, QColor]] = []
            if int(r.get("damage_taken", 0)) > 0:
                sec_chips.append(("dmg_taken", _tl_word("taken"), f"-{fmt_compact(r['damage_taken'])}", QColor("#ff7b86")))
            if int(r.get("healing", 0)) > 0:
                sec_chips.append(("heal", _tl_word("heal"), f"+{fmt_compact(r['healing'])}", QColor("#7ee682")))
            if int(r.get("armor", 0)) > 0:
                sec_chips.append(("armor", _tl_word("arm"), f"+{fmt_compact(r['armor'])}", QColor("#5ce4f2")))

            if sec_chips:
                f_ch = QFont("Segoe UI", 7, QFont.Bold)
                f_ch.setItalic(True)
                p.setFont(f_ch)
                fm_ch = p.fontMetrics()
                full_ws = [20.0 + float(fm_ch.horizontalAdvance(f"{lbl} {val}")) + 10.0 for _, lbl, val, _ in sec_chips]
                use_labels = (sum(full_ws) + 4.0 * (len(sec_chips) - 1)) <= tw + 1.0
                cx_chip = tx
                sk_c = 3.5
                for ico_k, lbl_c, val_c, col_c in sec_chips:
                    txt_c = f"{lbl_c} {val_c}" if use_labels else val_c
                    ipm_c = self._stat_icons.get(ico_k)
                    has_ic = ipm_c is not None and not ipm_c.isNull()
                    cw_c = (14.0 if has_ic else 0.0) + float(fm_ch.horizontalAdvance(txt_c)) + 11.0
                    cw_c = min(cw_c, max(28.0, rr.right() - 8.0 - cx_chip))
                    ch_c = 16.0
                    cp = QPainterPath()
                    cp.moveTo(cx_chip + sk_c, cur_y)
                    cp.lineTo(cx_chip + cw_c, cur_y)
                    cp.lineTo(cx_chip + cw_c - sk_c, cur_y + ch_c)
                    cp.lineTo(cx_chip, cur_y + ch_c)
                    cp.closeSubpath()
                    p.setBrush(QColor(col_c.red(), col_c.green(), col_c.blue(), 34))
                    p.setPen(QPen(QColor(col_c.red(), col_c.green(), col_c.blue(), 155), 0.95))
                    p.drawPath(cp)
                    tx_c = cx_chip + 5.0
                    if has_ic:
                        p.drawPixmap(int(tx_c), int(cur_y + (ch_c - ipm_c.height()) * 0.5), ipm_c)
                        tx_c += 13.0
                    p.setPen(col_c)
                    p.drawText(
                        QRectF(tx_c, cur_y, max(12.0, cx_chip + cw_c - tx_c - 3.0), ch_c),
                        Qt.AlignLeft | Qt.AlignVCenter,
                        txt_c,
                    )
                    cx_chip += cw_c + 4.0
                cur_y += 18.5

            # Row Line 4 (optional): Notable state / KO / Failed challenge strip
            if r.get("events"):
                f_ev = QFont("Segoe UI", 8, QFont.Bold)
                f_ev.setPointSizeF(7.5)
                p.setFont(f_ev)
                p.setPen(QColor(4, 6, 12, 220))
                ev_el = p.fontMetrics().elidedText(str(r["events"]), Qt.ElideRight, int(tw))
                p.drawText(QRectF(tx + 1.0, cur_y + 1.0, tw, 14.0), Qt.AlignLeft | Qt.AlignVCenter, ev_el)
                p.setPen(QColor("#ff9aa2") if is_dng else QColor("#f6dc7e"))
                p.drawText(QRectF(tx, cur_y, tw, 14.0), Qt.AlignLeft | Qt.AlignVCenter, ev_el)

            y += rh + self.ROW_GAP

        # --- 4. FLOATING KICKER (OUTSIDE BOX, CRISP SHADOW) + UPGRADED TARGET MINI-CARD ---
        if self._focus_enemy:
            tc_f = QPointF(15.5, y + 7.5)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(4, 6, 12, 235))
            p.drawEllipse(tc_f + QPointF(1.3, 1.5), 5.2, 5.2)
            p.setBrush(QColor("#ff626c"))
            p.setPen(QPen(QColor("#fff3d6"), 1.1))
            p.drawEllipse(tc_f, 4.4, 4.4)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#fff3d6"))
            p.drawEllipse(tc_f, 1.5, 1.5)
            f_fk = QFont("Segoe UI", 7, QFont.Black)
            f_fk.setItalic(True)
            p.setFont(f_fk)
            self._draw_hard_shadow_text(
                p,
                QRectF(24.0, y, w - 32.0, 15.0),
                Qt.AlignLeft | Qt.AlignVCenter,
                _tl_word("focus_hdr"),
                QColor("#92ecff"),
            )
            y += self.FOOTER_KICKER_H

            fr = QRectF(8.0, y, w - 15.0, float(self.FOOTER_H))
            self._paint_mini_card_shell(
                p, fr, "#5ee896", is_primary=True, glint_t=1.0, cut=9.0, right_tooth_col=QColor("#48c9e0")
            )

            px = fr.left() + 12.0
            m_pm = load_monster_qpixmap(self._focus_breed, self._focus_enemy, width=30, height=30)
            if m_pm is not None and not m_pm.isNull():
                msock = QRectF(px, fr.top() + (fr.height() - 32.0) * 0.5, 32.0, 32.0)
                p.setBrush(QColor(10, 15, 23, 232))
                p.setPen(QPen(QColor(94, 232, 150, 145), 1.0))
                p.drawRoundedRect(msock, 4.0, 4.0)
                p.drawPixmap(
                    int(msock.center().x() - m_pm.width() * 0.5),
                    int(msock.center().y() - m_pm.height() * 0.5),
                    m_pm,
                )
                px += 37.0
            fw = fr.right() - px - 10.0
            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(QColor(4, 6, 12, 220))
            nm_el = p.fontMetrics().elidedText(self._focus_enemy, Qt.ElideRight, int(fw))
            p.drawText(QRectF(px + 1.0, fr.top() + 6.0, fw, 16.0), Qt.AlignLeft | Qt.AlignVCenter, nm_el)
            p.setPen(QColor("#fbf4e4"))
            p.drawText(QRectF(px, fr.top() + 5.0, fw, 16.0), Qt.AlignLeft | Qt.AlignVCenter, nm_el)

            sub_f = f"⚔ {self._focus_dmg} {dmg_word}" + (
                f" · {_tl_word('top')}: {self._focus_actor}" if self._focus_actor else ""
            )
            f_sf = QFont("Segoe UI", 8, QFont.Bold)
            f_sf.setPointSizeF(7.6)
            p.setFont(f_sf)
            p.setPen(QColor("#92f0b0"))
            p.drawText(
                QRectF(px, fr.top() + 22.0, fw, 15.0),
                Qt.AlignLeft | Qt.AlignVCenter,
                p.fontMetrics().elidedText(sub_f, Qt.ElideRight, int(fw)),
            )

        if self._calibrating:
            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            self._draw_hard_shadow_text(
                p, QRectF(8.0, h - 22.0, w - 16.0, 16.0), Qt.AlignCenter, tr("timeline_calib_hint"), QColor("#fff0a8")
            )

        p.end()



