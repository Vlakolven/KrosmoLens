"""Wakfu-styled modal dialogs (notices, legal, language, Dofus emblem, history clear) for KrosmoLens."""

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
    QTextBrowser,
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
    tone: str | None = None,
) -> None:
    """Show a Wakfu-styled notice dialog (replacement for QMessageBox popups)."""
    if tone == "warn":
        warning = True
        if icon_name == "collect":
            icon_name = "bell"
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


class CloseChoiceDialog(WakfuDialog):
    """Styled close confirmation asking whether to minimize to Windows tray or quit KrosmoLens."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            parent,
            title=tr("close_dlg_title"),
            icon_name="bell",
            on_top=True,
            resizable=False,
        )
        self.choice: str = "cancel"
        self.remember: bool = False
        self.setFixedWidth(430)

        warn_box = QFrame()
        warn_box.setStyleSheet(
            "QFrame { background: rgba(24, 32, 46, 220); border: 1px solid #594b2e; "
            "border-left: 3px solid #f6dc7e; border-radius: 6px; }"
        )
        wl = QVBoxLayout(warn_box)
        wl.setContentsMargins(12, 10, 12, 10)
        wl.setSpacing(5)

        headline = QLabel(tr("close_dlg_headline"))
        headline.setWordWrap(True)
        headline.setStyleSheet(
            "color: #fbf2d6; font-size: 12px; font-weight: bold; background: transparent; border: none;"
        )
        wl.addWidget(headline)

        body = QLabel(tr("close_dlg_warning"))
        body.setWordWrap(True)
        body.setStyleSheet(
            "color: #cdd5df; font-size: 10.5px; line-height: 1.35; background: transparent; border: none;"
        )
        wl.addWidget(body)
        self.body_layout.addWidget(warn_box)

        self.remember_chk = QCheckBox(tr("close_dlg_remember"))
        self.remember_chk.setCursor(Qt.PointingHandCursor)
        self.remember_chk.setStyleSheet(
            "QCheckBox { color: #e9e3d5; font-size: 10px; spacing: 6px; background: transparent; }"
            "QCheckBox::indicator { width: 14px; height: 14px; border-radius: 3px; "
            "border: 1px solid #5b5546; background: #141923; }"
            "QCheckBox::indicator:checked { background: #48ceda; border: 1px solid #f6dc7e; }"
            "QCheckBox::indicator:hover { border-color: #f6dc7e; }"
        )
        self.body_layout.addWidget(self.remember_chk)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(7)

        self.tray_btn = QPushButton(tr("close_dlg_tray"))
        self.tray_btn.setFixedHeight(32)
        self.tray_btn.setCursor(Qt.PointingHandCursor)
        self.tray_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(128, 108, 60, 245), stop:1 rgba(78, 64, 34, 248)); "
            "color: #fff8e2; border: 1px solid #f6dc7e; border-radius: 5px; "
            "padding: 4px 12px; font-size: 10.5px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(154, 130, 72, 252); }"
        )
        self.tray_btn.clicked.connect(lambda: self._pick("tray"))
        btn_row.addWidget(self.tray_btn, 1)

        self.quit_btn = QPushButton(tr("close_dlg_quit"))
        self.quit_btn.setFixedHeight(32)
        self.quit_btn.setCursor(Qt.PointingHandCursor)
        self.quit_btn.setStyleSheet(
            "QPushButton { background: rgba(145, 42, 50, 232); color: #fff0f0; "
            "border: 1px solid #e67880; border-radius: 5px; padding: 4px 12px; "
            "font-size: 10.5px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(182, 54, 64, 245); border-color: #ffb2b8; }"
        )
        self.quit_btn.clicked.connect(lambda: self._pick("quit"))
        btn_row.addWidget(self.quit_btn, 1)

        self.cancel_btn = QPushButton(tr("close_dlg_cancel"))
        self.cancel_btn.setFixedHeight(32)
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setStyleSheet(
            "QPushButton { background: #1c222e; color: #cfd6e0; border: 1px solid #485264; "
            "border-radius: 5px; padding: 4px 10px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { border-color: #f6dc7e; color: #ffffff; }"
        )
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        self.body_layout.addLayout(btn_row)

    def _pick(self, action: str) -> None:
        self.choice = action
        self.remember = bool(self.remember_chk.isChecked())
        self.accept()


def _format_changelog_html(raw_md: str) -> str:
    """Convert GitHub Release Markdown into Wakfu/Smash-themed HTML for changelog dialogs."""
    text = str(raw_md or "").strip()
    if not text:
        return (
            f"<p style='color:#c7d0dc; font-size:11px; line-height:1.45; margin:4px 0;'>"
            f"{html.escape(tr('update_notes_empty'))}</p>"
        )

    def _inline(s: str) -> str:
        esc = html.escape(s)
        esc = re.sub(
            r"\*\*(.+?)\*\*",
            r"<b style='color:#fff4d2;'>\1</b>",
            esc,
        )
        esc = re.sub(
            r"`([^`]+)`",
            r"<span style='background:#182334; color:#7de6f2; font-family:Consolas,monospace; font-size:10px;'>&nbsp;\1&nbsp;</span>",
            esc,
        )
        return esc

    blocks: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("### "):
            blocks.append(
                f"<div style='color:#7de6f2; font-size:11px; font-weight:700; "
                f"margin-top:8px; margin-bottom:3px;'>{_inline(line[4:])}</div>"
            )
        elif line.startswith("## ") or line.startswith("# "):
            hdr = line.lstrip("#").strip()
            blocks.append(
                f"<div style='color:#f6dc7e; font-size:11.5px; font-weight:700; "
                f"letter-spacing:0.3px; margin-top:9px; margin-bottom:4px; "
                f"border-bottom:1px solid #3f3520; padding-bottom:2px;'>{_inline(hdr)}</div>"
            )
        elif line.startswith("> "):
            blocks.append(
                f"<div style='background:#1a2232; border-left:2px solid #f6dc7e; "
                f"color:#e7dcbf; font-size:10.5px; padding:5px 8px; margin:6px 0;'>"
                f"{_inline(line[2:])}</div>"
            )
        elif line.startswith(("- ", "* ", "• ")):
            blocks.append(
                f"<div style='color:#dce3ee; font-size:10.8px; line-height:1.42; "
                f"margin:3px 0 3px 2px;'>"
                f"<span style='color:#45d8e8; font-weight:bold;'>&#9670;</span>&nbsp; "
                f"{_inline(line[2:].strip())}</div>"
            )
        else:
            blocks.append(
                f"<div style='color:#cfd8e6; font-size:10.8px; line-height:1.42; margin:3px 0;'>"
                f"{_inline(line)}</div>"
            )
    return "".join(blocks)


def _make_changelog_view(raw_md: str, max_height: int = 210) -> QTextBrowser:
    """Create a read-only Wakfu/Smash-styled scrollable changelog viewer."""
    view = QTextBrowser()
    view.setOpenExternalLinks(True)
    view.setFrameShape(QFrame.NoFrame)
    view.setMinimumHeight(96)
    view.setMaximumHeight(max_height)
    view.setStyleSheet(
        "QTextBrowser { background: rgba(14, 19, 30, 238); color: #dce3ee; "
        "border: 1px solid #4d4126; border-radius: 5px; padding: 8px 10px; "
        "selection-background-color: #6b582c; selection-color: #fff8e2; }"
        + _SCROLLBAR_QSS
    )
    view.setHtml(_format_changelog_html(raw_md))
    return view


class UpdateAvailableDialog(WakfuDialog):
    """Styled 1-click auto-updater dialog with themed release notes and live progress bar."""

    def __init__(
        self,
        latest_tag: str,
        current_version: str,
        html_url: str,
        asset_url: str,
        release_notes: str = "",
        on_ready_to_restart: Callable[[Path], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=tr("update_title"),
            icon_name="collect",
            on_top=True,
            resizable=False,
        )
        self._html_url = html_url
        self._asset_url = asset_url
        self._on_ready = on_ready_to_restart
        self._dl_worker: Any = None
        self.setFixedWidth(480 if release_notes.strip() else 430)

        box = QFrame()
        box.setStyleSheet(
            "QFrame { background: rgba(24, 32, 46, 220); border: 1px solid #594b2e; "
            "border-left: 3px solid #f6dc7e; border-radius: 6px; }"
        )
        bl = QVBoxLayout(box)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.setSpacing(7)

        msg = QLabel(tr("update_available", latest=latest_tag, current=current_version))
        msg.setWordWrap(True)
        msg.setStyleSheet(
            "color: #fbf2d6; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        bl.addWidget(msg)

        if release_notes.strip():
            hdr = QLabel(tr("update_whats_new_hdr"))
            hdr.setStyleSheet(
                "color: #f6dc7e; font-size: 9.5px; font-weight: bold; letter-spacing: 0.6px; "
                "background: transparent; border: none; padding-top: 2px;"
            )
            bl.addWidget(hdr)
            bl.addWidget(_make_changelog_view(release_notes, max_height=190))

        self._status_lbl = QLabel("")
        self._status_lbl.setWordWrap(True)
        self._status_lbl.setStyleSheet(
            "color: #9be8ef; font-size: 10px; background: transparent; border: none;"
        )
        self._status_lbl.hide()
        bl.addWidget(self._status_lbl)

        self._prog = QProgressBar()
        self._prog.setRange(0, 100)
        self._prog.setValue(0)
        self._prog.setFixedHeight(10)
        self._prog.setTextVisible(False)
        self._prog.setStyleSheet(
            "QProgressBar { background: #141923; border: 1px solid #485264; border-radius: 4px; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 #3fd2e2, stop:1 #f6dc7e); border-radius: 3px; }"
        )
        self._prog.hide()
        bl.addWidget(self._prog)
        self.body_layout.addWidget(box)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(7)

        self.update_btn = QPushButton(tr("update_btn_now"))
        self.update_btn.setFixedHeight(32)
        self.update_btn.setCursor(Qt.PointingHandCursor)
        self.update_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(128, 108, 60, 245), stop:1 rgba(78, 64, 34, 248)); "
            "color: #fff8e2; border: 1px solid #f6dc7e; border-radius: 5px; "
            "padding: 4px 12px; font-size: 10.5px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(154, 130, 72, 252); }"
            "QPushButton:disabled { background: #262b36; color: #7e8796; border-color: #3c4454; }"
        )
        self.update_btn.clicked.connect(self._start_update)
        btn_row.addWidget(self.update_btn, 1)

        self.github_btn = QPushButton(tr("update_btn_github"))
        self.github_btn.setFixedHeight(32)
        self.github_btn.setCursor(Qt.PointingHandCursor)
        self.github_btn.setStyleSheet(
            "QPushButton { background: #1c222e; color: #cfd6e0; border: 1px solid #485264; "
            "border-radius: 5px; padding: 4px 10px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { border-color: #f6dc7e; color: #ffffff; }"
        )
        self.github_btn.clicked.connect(self._open_github)
        btn_row.addWidget(self.github_btn)

        self.later_btn = QPushButton(tr("update_btn_later"))
        self.later_btn.setFixedHeight(32)
        self.later_btn.setCursor(Qt.PointingHandCursor)
        self.later_btn.setStyleSheet(self.github_btn.styleSheet())
        self.later_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.later_btn)

        self.body_layout.addLayout(btn_row)

    def _open_github(self) -> None:
        from ui_common import open_external_url

        open_external_url(self._html_url)
        self.accept()

    def _start_update(self) -> None:
        if not getattr(sys, "frozen", False) or not self._asset_url or sys.platform != "win32":
            self._open_github()
            return
        from ui_common import _UpdateDownloadWorker

        self.update_btn.setEnabled(False)
        self.github_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self._status_lbl.setText(tr("update_downloading", pct=0))
        self._status_lbl.show()
        self._prog.setValue(0)
        self._prog.show()

        dest = Path(sys.executable).with_suffix(".exe.new")
        w = _UpdateDownloadWorker(self._asset_url, dest, self)
        w.progress.connect(self._on_progress)
        w.finished_download.connect(self._on_finished)
        self._dl_worker = w
        w.start()

    def _on_progress(self, pct: int) -> None:
        self._prog.setValue(int(pct))
        self._status_lbl.setText(tr("update_downloading", pct=int(pct)))

    def _on_finished(self, ok: bool, payload: str) -> None:
        if not ok:
            self._status_lbl.setText(tr("update_download_err", err=payload))
            self.update_btn.setEnabled(True)
            self.github_btn.setEnabled(True)
            self.later_btn.setEnabled(True)
            return
        self._status_lbl.setText(tr("update_applying"))
        if self._on_ready is not None:
            self._on_ready(Path(payload))
        self.accept()


def _resolve_whats_new_banner_path(
    version_tag: str, lang: str | None = None, prev_version: str = ""
) -> Path | None:
    """Locate bundled localized release banner in (prev_version, version_tag] (or exact version_tag)."""
    from ui_common import _parse_semver

    raw = str(version_tag or "").strip()
    if not raw:
        return None
    tag = raw if raw.lower().startswith("v") else f"v{raw}"
    tgt_sv = _parse_semver(tag)
    prev_raw = str(prev_version or "").strip()
    prev_sv = _parse_semver(prev_raw) if prev_raw else None
    lc = str(lang or get_language() or "es").strip().lower()[:2]
    lang_order: list[str] = []
    for code in (lc, "es", "en"):
        if code and code not in lang_order:
            lang_order.append(code)
    roots: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass))
    roots.append(Path(__file__).resolve().parent)

    if prev_sv is not None and tgt_sv > prev_sv:
        # Pick the newest bundled banner whose version falls inside (prev_version, version_tag].
        by_ver: dict[tuple[int, ...], dict[str, Path]] = {}
        pat = re.compile(r"^whats_new_(v\d+(?:\.\d+)*)_([a-z]{2})\.png$", re.I)
        for root in roots:
            rel_dir = root / "skins" / "releases"
            if not rel_dir.is_dir():
                continue
            for fp in rel_dir.glob("whats_new_v*_*.png"):
                m = pat.match(fp.name)
                if not m:
                    continue
                f_sv = _parse_semver(m.group(1))
                f_lc = m.group(2).lower()
                if prev_sv < f_sv <= tgt_sv:
                    by_ver.setdefault(f_sv, {}).setdefault(f_lc, fp)
        for ver_sv in sorted(by_ver.keys(), reverse=True):
            lang_map = by_ver[ver_sv]
            for code in lang_order:
                if code in lang_map:
                    return lang_map[code]
        return None

    for root in roots:
        rel_dir = root / "skins" / "releases"
        if not rel_dir.is_dir():
            continue
        for code in lang_order:
            cand = rel_dir / f"whats_new_{tag}_{code}.png"
            if cand.is_file():
                return cand
    return None


class WhatsNewDialog(WakfuDialog):
    """Themed post-update changelog dialog shown once after KrosmoLens updates to a new version."""

    def __init__(
        self,
        version_tag: str,
        release_notes: str = "",
        html_url: str = "",
        parent: QWidget | None = None,
        *,
        prev_version: str = "",
    ) -> None:
        super().__init__(
            parent,
            title=tr("whats_new_title"),
            icon_name="collect",
            on_top=True,
            resizable=False,
        )
        self._html_url = str(html_url or "").strip()
        tag = str(version_tag or "").strip()
        if tag and not tag.lower().startswith("v"):
            tag = f"v{tag}"

        banner_path = _resolve_whats_new_banner_path(tag, prev_version=prev_version)
        banner_pm = QPixmap(str(banner_path)) if banner_path is not None else QPixmap()
        has_banner = not banner_pm.isNull()
        self.banner_path: Path | None = banner_path if has_banner else None
        self.banner_label: QLabel | None = None

        if has_banner:
            scr = QApplication.primaryScreen()
            avail_w = scr.availableGeometry().width() if scr is not None else 1280
            dlg_w = min(840, max(540, avail_w - 80))
            self.setFixedWidth(dlg_w)
        else:
            dlg_w = 500
            self.setFixedWidth(dlg_w)

        hero = QFrame()
        hero.setStyleSheet(
            "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 rgba(42, 35, 20, 235), stop:1 rgba(20, 28, 42, 235)); "
            "border: 1px solid #6b582e; border-left: 3px solid #f6dc7e; border-radius: 6px; }"
        )
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(12, 10, 12, 10)
        hl.setSpacing(10)

        badge = QLabel(tag or "NEW")
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedHeight(26)
        badge.setStyleSheet(
            "QLabel { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 #b99748, stop:1 #755b23); color: #fffaf0; "
            "border: 1px solid #f6dc7e; border-radius: 13px; "
            "padding: 2px 11px; font-size: 11px; font-weight: bold; }"
        )
        hl.addWidget(badge, 0, Qt.AlignVCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)
        title_lbl = QLabel(tr("whats_new_headline", version=tag))
        title_lbl.setStyleSheet(
            "color: #fff4d2; font-size: 12.5px; font-weight: bold; background: transparent; border: none;"
        )
        sub_lbl = QLabel(tr("whats_new_sub"))
        sub_lbl.setWordWrap(True)
        sub_lbl.setStyleSheet(
            "color: #a9d9e4; font-size: 10px; background: transparent; border: none;"
        )
        text_col.addWidget(title_lbl)
        text_col.addWidget(sub_lbl)
        hl.addLayout(text_col, 1)
        self.body_layout.addWidget(hero)

        if has_banner:
            banner_lbl = QLabel()
            banner_lbl.setAlignment(Qt.AlignCenter)
            banner_lbl.setStyleSheet(
                "QLabel { background: #0a0e17; border: 1px solid #6b582e; border-radius: 7px; padding: 2px; }"
            )
            scaled = banner_pm.scaledToWidth(max(460, dlg_w - 42), Qt.SmoothTransformation)
            banner_lbl.setPixmap(scaled)
            banner_lbl.setFixedSize(scaled.width() + 6, scaled.height() + 6)
            self.banner_label = banner_lbl
            self.body_layout.addWidget(banner_lbl, 0, Qt.AlignHCenter)
            if str(release_notes or "").strip():
                notes_h = 185 if ("\n---\n" in str(release_notes) or bool(prev_version)) else 135
                self.body_layout.addWidget(_make_changelog_view(release_notes, max_height=notes_h))
        else:
            self.body_layout.addWidget(_make_changelog_view(release_notes, max_height=270))

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        if self._html_url:
            gh_btn = QPushButton(tr("update_btn_github"))
            gh_btn.setFixedHeight(32)
            gh_btn.setCursor(Qt.PointingHandCursor)
            gh_btn.setStyleSheet(
                "QPushButton { background: #1c222e; color: #cfd6e0; border: 1px solid #485264; "
                "border-radius: 5px; padding: 4px 12px; font-size: 10px; font-weight: bold; }"
                "QPushButton:hover { border-color: #f6dc7e; color: #ffffff; }"
            )
            gh_btn.clicked.connect(self._open_github)
            btn_row.addWidget(gh_btn)
        btn_row.addStretch(1)

        ok_btn = QPushButton(tr("whats_new_btn_ok"))
        ok_btn.setFixedHeight(32)
        ok_btn.setMinimumWidth(120)
        ok_btn.setCursor(Qt.PointingHandCursor)
        ok_btn.setStyleSheet(
            "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(134, 112, 62, 248), stop:1 rgba(82, 66, 34, 250)); "
            "color: #fff8e2; border: 1px solid #f6dc7e; border-radius: 5px; "
            "padding: 4px 16px; font-size: 11px; font-weight: bold; }"
            "QPushButton:hover { background: rgba(162, 136, 76, 252); }"
        )
        ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(ok_btn)
        self.body_layout.addLayout(btn_row)

    def _open_github(self) -> None:
        from ui_common import open_external_url

        open_external_url(self._html_url)




