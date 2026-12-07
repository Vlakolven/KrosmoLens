"""Pinned, editable, non-draggable in-game HUD shortcut pills for KrosmoLens."""

from __future__ import annotations

import html
import time
from typing import Any, Callable

from PyQt5.QtCore import QRect, Qt
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from art import item_display_name, load_game_qpixmap
from i18n import tr
from ui_common import fmt_compact, fmt_int, fmt_stopwatch

HUD_ANCHORS: tuple[tuple[str, str], ...] = (
    ("top_left", "anchor_top_left"),
    ("top_center", "anchor_top_center"),
    ("top_right", "anchor_top_right"),
    ("middle_left", "anchor_middle_left"),
    ("center", "anchor_center"),
    ("middle_right", "anchor_middle_right"),
    ("bottom_left", "anchor_bottom_left"),
    ("bottom_center", "anchor_bottom_center"),
    ("bottom_right", "anchor_bottom_right"),
)

DEFAULT_HUD_HOTKEYS: dict[str, str] = {
    "notes": "Ctrl+Shift+1",
    "farm": "Ctrl+Shift+2",
    "dungeon": "Ctrl+Shift+3",
}


def parse_hotkey_str(seq_str: str) -> tuple[int, int] | None:
    """Parse a Qt hotkey string (e.g. 'Ctrl+Shift+1', 'Alt+F2') into Windows (mods, vk)."""
    raw = str(seq_str or "").strip()
    if not raw:
        return None
    parts = [p.strip() for p in raw.split("+") if p.strip()]
    if not parts:
        return None
    mods = 0x4000  # MOD_NOREPEAT
    key_tok = ""
    for p in parts:
        pl = p.lower()
        if pl in ("ctrl", "control"):
            mods |= 0x0002
        elif pl == "shift":
            mods |= 0x0004
        elif pl == "alt":
            mods |= 0x0001
        else:
            key_tok = p
    if not key_tok:
        return None
    ku = key_tok.upper()
    vk: int | None = None
    if len(ku) == 1 and ("0" <= ku <= "9" or "A" <= ku <= "Z"):
        vk = ord(ku)
    elif ku.startswith("F") and ku[1:].isdigit():
        fn = int(ku[1:])
        if 1 <= fn <= 24:
            vk = 0x70 + (fn - 1)
    if vk is None:
        return None
    return (mods, vk)


def compute_anchor_pos(
    anchor: str, w: int, h: int, screen_index: int = 0, margin: int = 16
) -> tuple[int, int]:
    """Compute top-left (x, y) for one of the 9 fixed screen anchors."""
    screens = QApplication.screens()
    if screens:
        idx = max(0, min(int(screen_index), len(screens) - 1))
        rect = screens[idx].availableGeometry()
    else:
        rect = QRect(0, 0, 1280, 720)

    a = str(anchor or "top_right").strip().lower()
    if a.endswith("left"):
        x = rect.left() + margin
    elif a.endswith("right"):
        x = rect.right() - w - margin
    else:
        x = rect.left() + (rect.width() - w) // 2

    if a.startswith("top_"):
        y = rect.top() + margin
    elif a.startswith("bottom_"):
        y = rect.bottom() - h - margin
    else:
        y = rect.top() + (rect.height() - h) // 2
    return (int(x), int(y))


class _PinnedHudCardBase(QWidget):
    """Non-draggable Wakfu/Smash-styled floating HUD card pinned to a 9-point anchor."""

    def __init__(
        self,
        title_key: str,
        icon_name: str,
        hotkey_hint: str,
        width: int = 300,
        anchor: str = "top_right",
        screen_index: int = 0,
        on_hide: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._title_key = title_key
        self._anchor = anchor
        self._screen_index = int(screen_index)
        self._on_hide = on_hide
        self.setFixedWidth(width)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._shell = QFrame()
        self._shell.setObjectName("pinnedHudShell")
        self._shell.setStyleSheet(
            "QFrame#pinnedHudShell { "
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            "stop:0 rgba(20, 25, 36, 240), stop:1 rgba(11, 15, 22, 245)); "
            "border: 1px solid #6b582e; border-left: 3px solid #f6dc7e; border-radius: 7px; }"
        )
        outer.addWidget(self._shell)

        self.card_layout = QVBoxLayout(self._shell)
        self.card_layout.setContentsMargins(9, 7, 9, 8)
        self.card_layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        ico = QLabel()
        ico.setFixedSize(16, 16)
        pm = load_game_qpixmap(icon_name, size=14, tint="#f6dc7e")
        if not pm.isNull():
            ico.setPixmap(pm)
        hdr.addWidget(ico)

        self._title_lbl = QLabel(tr(title_key))
        self._title_lbl.setStyleSheet(
            "color: #fff4d2; font-size: 11px; font-weight: bold; background: transparent; border: none;"
        )
        hdr.addWidget(self._title_lbl, 1)

        self._hk_lbl = QLabel(hotkey_hint)
        self._hk_lbl.setStyleSheet(
            "color: #88b9c4; background: rgba(24, 38, 52, 200); border: 1px solid #355066; "
            "border-radius: 3px; font-size: 8.5px; font-weight: bold; padding: 1px 4px;"
        )
        hdr.addWidget(self._hk_lbl)

        close_btn = QPushButton("×")
        close_btn.setFixedSize(18, 18)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet(
            "QPushButton { background: transparent; color: #9ea8b4; border: none; font-size: 12px; font-weight: bold; }"
            "QPushButton:hover { color: #ff8e99; }"
        )
        close_btn.clicked.connect(self._handle_close)
        hdr.addWidget(close_btn)
        self.card_layout.addLayout(hdr)

    def _handle_close(self) -> None:
        self.hide()
        if self._on_hide is not None:
            self._on_hide()

    def apply_anchor(self, anchor: str | None = None, screen_index: int | None = None) -> None:
        if anchor is not None:
            self._anchor = anchor
        if screen_index is not None:
            self._screen_index = int(screen_index)
        self.adjustSize()
        sz = self.sizeHint()
        w = max(self.width(), sz.width())
        h = max(80, sz.height())
        x, y = compute_anchor_pos(self._anchor, w, h, self._screen_index)
        self.move(x, y)

    def set_hotkey_hint(self, text: str) -> None:
        self._hk_lbl.setText(str(text or ""))

    def refresh_language(self) -> None:
        self._title_lbl.setText(tr(self._title_key))


class NotesChecklistHudPill(_PinnedHudCardBase):
    """Editable pinned checklist & quick-note HUD pill."""

    def __init__(
        self,
        items: list[dict[str, Any]],
        note_text: str,
        on_save: Callable[[list[dict[str, Any]], str], None],
        anchor: str = "top_left",
        screen_index: int = 0,
        hotkey_hint: str = "Ctrl+Shift+1",
        on_hide: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            "hud_sc_notes_title",
            "book",
            hotkey_hint,
            width=290,
            anchor=anchor,
            screen_index=screen_index,
            on_hide=on_hide,
        )
        self._items = [
            {"text": str(it.get("text", "")).strip(), "done": bool(it.get("done", False))}
            for it in (items or [])
            if isinstance(it, dict) and str(it.get("text", "")).strip()
        ]
        self._on_save = on_save

        input_css = (
            "QLineEdit { background: #121722; color: #f2ead9; border: 1px solid #3c4654; "
            "border-radius: 4px; padding: 3px 6px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #f6dc7e; }"
        )
        self.note_edit = QLineEdit(str(note_text or ""))
        self.note_edit.setPlaceholderText(tr("hud_sc_note_line_ph"))
        self.note_edit.setStyleSheet(input_css)
        self.note_edit.editingFinished.connect(self._emit_save)
        self.card_layout.addWidget(self.note_edit)

        add_row = QHBoxLayout()
        add_row.setSpacing(4)
        self.add_edit = QLineEdit()
        self.add_edit.setPlaceholderText(tr("hud_sc_notes_ph"))
        self.add_edit.setStyleSheet(input_css)
        self.add_edit.returnPressed.connect(self._add_item)
        add_row.addWidget(self.add_edit, 1)
        add_btn = QPushButton("+")
        add_btn.setFixedSize(24, 22)
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.setStyleSheet(
            "QPushButton { background: #2d3848; color: #f6dc7e; border: 1px solid #6b582e; "
            "border-radius: 4px; font-weight: bold; font-size: 12px; }"
            "QPushButton:hover { background: #3b495e; }"
        )
        add_btn.clicked.connect(self._add_item)
        add_row.addWidget(add_btn)
        self.card_layout.addLayout(add_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setMaximumHeight(165)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self._list_host = QWidget()
        self._list_host.setStyleSheet("background: transparent;")
        self._list_lay = QVBoxLayout(self._list_host)
        self._list_lay.setContentsMargins(0, 0, 0, 0)
        self._list_lay.setSpacing(3)
        scroll.setWidget(self._list_host)
        self.card_layout.addWidget(scroll)
        self._rebuild_items()

    def _emit_save(self) -> None:
        self._on_save(list(self._items), self.note_edit.text().strip())

    def _add_item(self) -> None:
        txt = self.add_edit.text().strip()
        if not txt:
            return
        self.add_edit.clear()
        self._items.append({"text": txt, "done": False})
        self._rebuild_items()
        self._emit_save()
        self.apply_anchor()

    def _toggle_item(self, idx: int, checked: bool) -> None:
        if 0 <= idx < len(self._items):
            self._items[idx]["done"] = bool(checked)
            self._rebuild_items()
            self._emit_save()

    def _delete_item(self, idx: int) -> None:
        if 0 <= idx < len(self._items):
            self._items.pop(idx)
            self._rebuild_items()
            self._emit_save()
            self.apply_anchor()

    def _rebuild_items(self) -> None:
        while self._list_lay.count():
            it = self._list_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        if not self._items:
            empty = QLabel(tr("hud_sc_notes_empty"))
            empty.setStyleSheet("color: #7e8b99; font-size: 9.5px; background: transparent;")
            self._list_lay.addWidget(empty)
            return
        for idx, item in enumerate(self._items):
            row_w = QWidget()
            row_w.setStyleSheet("background: rgba(24, 30, 42, 175); border-radius: 4px;")
            rl = QHBoxLayout(row_w)
            rl.setContentsMargins(5, 2, 4, 2)
            rl.setSpacing(4)
            cb = QCheckBox(item["text"])
            cb.setChecked(bool(item["done"]))
            cb.setStyleSheet(
                f"QCheckBox {{ color: {'#7f8c99' if item['done'] else '#efe7d5'}; "
                f"font-size: 10px; text-decoration: {'line-through' if item['done'] else 'none'}; "
                "background: transparent; }}"
            )
            cb.toggled.connect(lambda c, i=idx: self._toggle_item(i, c))
            rl.addWidget(cb, 1)
            rm = QPushButton("×")
            rm.setFixedSize(16, 16)
            rm.setCursor(Qt.PointingHandCursor)
            rm.setStyleSheet(
                "QPushButton { background: transparent; color: #7e8b99; border: none; font-weight: bold; }"
                "QPushButton:hover { color: #ff8e99; }"
            )
            rm.clicked.connect(lambda _c=False, i=idx: self._delete_item(i))
            rl.addWidget(rm)
            self._list_lay.addWidget(row_w)


class FarmGoalHudPill(_PinnedHudCardBase):
    """Editable live farm goal pill with progress bar, items/h, and ETA."""

    def __init__(
        self,
        on_set_goal: Callable[[str, int], None],
        anchor: str = "middle_left",
        screen_index: int = 0,
        hotkey_hint: str = "Ctrl+Shift+2",
        on_hide: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            "hud_sc_farm_title",
            "collect",
            hotkey_hint,
            width=295,
            anchor=anchor,
            screen_index=screen_index,
            on_hide=on_hide,
        )
        self._on_set_goal = on_set_goal

        row = QHBoxLayout()
        row.setSpacing(4)
        self.item_edit = QLineEdit()
        self.item_edit.setPlaceholderText(tr("loot_goal_item_ph"))
        self.item_edit.setStyleSheet(
            "QLineEdit { background: #121722; color: #f2ead9; border: 1px solid #3c4654; "
            "border-radius: 4px; padding: 2px 6px; font-size: 10px; }"
            "QLineEdit:focus { border-color: #f6dc7e; }"
        )
        self.item_edit.returnPressed.connect(self._apply)
        row.addWidget(self.item_edit, 1)

        self.target_spin = QSpinBox()
        self.target_spin.setRange(1, 99999)
        self.target_spin.setValue(50)
        self.target_spin.setFixedWidth(56)
        self.target_spin.setStyleSheet(
            "QSpinBox { background: #121722; color: #f6dc7e; border: 1px solid #3c4654; "
            "border-radius: 4px; padding: 1px 4px; font-size: 10px; font-weight: bold; }"
        )
        row.addWidget(self.target_spin)

        ok_b = QPushButton("✓")
        ok_b.setFixedSize(22, 22)
        ok_b.setCursor(Qt.PointingHandCursor)
        ok_b.setStyleSheet(
            "QPushButton { background: #264838; color: #b9f5cc; border: 1px solid #49b879; "
            "border-radius: 4px; font-weight: bold; }"
        )
        ok_b.clicked.connect(self._apply)
        row.addWidget(ok_b)

        clr_b = QPushButton("×")
        clr_b.setFixedSize(20, 22)
        clr_b.setCursor(Qt.PointingHandCursor)
        clr_b.setStyleSheet(
            "QPushButton { background: #242a34; color: #b8c2cc; border: 1px solid #48525e; "
            "border-radius: 4px; font-weight: bold; }"
        )
        clr_b.clicked.connect(self._clear)
        row.addWidget(clr_b)
        self.card_layout.addLayout(row)

        self.bar = QProgressBar()
        self.bar.setFixedHeight(7)
        self.bar.setTextVisible(False)
        self.bar.setStyleSheet(
            "QProgressBar { background: #121722; border: 1px solid #303846; border-radius: 3px; }"
            "QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
            "stop:0 #49b879, stop:1 #f6dc7e); border-radius: 2px; }"
        )
        self.card_layout.addWidget(self.bar)

        self.status_lbl = QLabel(tr("loot_goal_item_ph"))
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet(
            "color: #cfe8d6; font-size: 10px; font-weight: bold; background: transparent;"
        )
        self.card_layout.addWidget(self.status_lbl)

    def _apply(self) -> None:
        self._on_set_goal(self.item_edit.text().strip(), int(self.target_spin.value()))

    def _clear(self) -> None:
        self.item_edit.clear()
        self._on_set_goal("", 0)

    def update_goal_state(self, farm_goal: dict[str, Any] | None, session: Any) -> None:
        fg = farm_goal if isinstance(farm_goal, dict) else {}
        item_q = str(fg.get("item") or "").strip()
        target = int(fg.get("target") or 0)
        if item_q and not self.item_edit.hasFocus() and self.item_edit.text() != item_q:
            self.item_edit.setText(item_q)
        if target > 0 and not self.target_spin.hasFocus() and self.target_spin.value() != target:
            self.target_spin.setValue(target)

        if not item_q or target <= 0:
            self.bar.setRange(0, 1)
            self.bar.setValue(0)
            self.status_lbl.setText(tr("loot_goal_item_ph"))
            return

        ql = item_q.casefold()
        drops = getattr(session, "drops_by_item", {}) if session is not None else {}
        cur = sum(
            int(q)
            for nm, q in drops.items()
            if ql in item_display_name(nm).casefold() or ql in nm.casefold()
        )
        pct = min(100, int(round((cur * 100.0) / max(1, target))))
        self.bar.setRange(0, max(1, target))
        self.bar.setValue(min(target, cur))
        if cur >= target:
            self.status_lbl.setText(tr("loot_goal_done", cur=cur, target=target))
            return
        fights_n = int(getattr(session, "fights", 0) or 0)
        elapsed_s = max(0.0, time.time() - getattr(session, "start_wall", time.time())) if session is not None else 0.0
        parts = [f"{cur}/{target} ({pct}%)"]
        rem = max(1, target - cur)
        if cur > 0 and fights_n > 0:
            rate_f = cur / float(fights_n)
            parts.append(f"{rate_f:.2f}/comb (~{max(1, int((rem / rate_f) + 0.999))} comb)")
        if cur > 0 and elapsed_s >= 30.0:
            per_hr = (cur * 3600.0) / elapsed_s
            mins = max(1, int(round((rem / max(0.01, per_hr)) * 60.0)))
            parts.append(f"{per_hr:.1f}/h (~{mins}m)")
        self.status_lbl.setText(" · ".join(parts))


class DungeonTrackerHudPill(_PinnedHudCardBase):
    """Editable dungeon stopwatch, room milestones, and previous PB vs current pace HUD pill."""

    def __init__(
        self,
        on_start_pause: Callable[[], None],
        on_split: Callable[[], None],
        on_reset: Callable[[], None],
        anchor: str = "top_right",
        screen_index: int = 0,
        hotkey_hint: str = "Ctrl+Shift+3",
        on_hide: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            "hud_sc_dungeon_title",
            "dungeon",
            hotkey_hint,
            width=318,
            anchor=anchor,
            screen_index=screen_index,
            on_hide=on_hide,
        )

        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)
        self.timer_lbl = QLabel("00:00:00")
        self.timer_lbl.setStyleSheet(
            "color: #f6dc7e; font-size: 15px; font-weight: bold; font-family: Consolas, monospace; "
            "background: transparent;"
        )
        ctrl_row.addWidget(self.timer_lbl, 1)

        btn_css = (
            "QPushButton { background: #1e2636; color: #efe7d5; border: 1px solid #495568; "
            "border-radius: 4px; padding: 2px 7px; font-size: 9.5px; font-weight: bold; }"
            "QPushButton:hover { border-color: #f6dc7e; color: #ffffff; }"
        )
        self.start_btn = QPushButton(tr("hud_sc_btn_start"))
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setStyleSheet(btn_css)
        self.start_btn.clicked.connect(on_start_pause)
        ctrl_row.addWidget(self.start_btn)

        split_btn = QPushButton(tr("hud_sc_btn_split"))
        split_btn.setCursor(Qt.PointingHandCursor)
        split_btn.setStyleSheet(btn_css)
        split_btn.clicked.connect(on_split)
        ctrl_row.addWidget(split_btn)

        rst_btn = QPushButton(tr("hud_sc_btn_reset"))
        rst_btn.setCursor(Qt.PointingHandCursor)
        rst_btn.setStyleSheet(btn_css)
        rst_btn.clicked.connect(on_reset)
        ctrl_row.addWidget(rst_btn)
        self.card_layout.addLayout(ctrl_row)

        ms_box = QFrame()
        ms_box.setStyleSheet(
            "QFrame { background: rgba(14, 19, 29, 215); border: 1px solid #303a4a; border-radius: 5px; }"
        )
        ml = QVBoxLayout(ms_box)
        ml.setContentsMargins(7, 5, 7, 5)
        ml.setSpacing(2)
        ms_hdr = QLabel(tr("hud_sc_milestones"))
        ms_hdr.setStyleSheet(
            "color: #7de6f2; font-size: 8.5px; font-weight: bold; letter-spacing: 0.6px; background: transparent; border: none;"
        )
        ml.addWidget(ms_hdr)
        self.milestones_lbl = QLabel(tr("hud_sc_no_milestones"))
        self.milestones_lbl.setWordWrap(True)
        self.milestones_lbl.setTextFormat(Qt.RichText)
        self.milestones_lbl.setStyleSheet("color: #cfd8e3; font-size: 9.5px; background: transparent; border: none;")
        ml.addWidget(self.milestones_lbl)
        self.card_layout.addWidget(ms_box)

        pb_box = QFrame()
        pb_box.setStyleSheet(
            "QFrame { background: rgba(24, 21, 14, 220); border: 1px solid #594a28; border-radius: 5px; }"
        )
        pl = QVBoxLayout(pb_box)
        pl.setContentsMargins(7, 5, 7, 5)
        pl.setSpacing(3)
        pb_hdr = QLabel(tr("hud_sc_pb_hdr"))
        pb_hdr.setStyleSheet(
            "color: #f6dc7e; font-size: 8.5px; font-weight: bold; letter-spacing: 0.6px; background: transparent; border: none;"
        )
        pl.addWidget(pb_hdr)
        self.pb_lbl = QLabel(tr("hud_sc_pb_none"))
        self.pb_lbl.setWordWrap(True)
        self.pb_lbl.setTextFormat(Qt.RichText)
        self.pb_lbl.setStyleSheet("color: #efe7d5; font-size: 9.5px; background: transparent; border: none;")
        pl.addWidget(self.pb_lbl)
        self.card_layout.addWidget(pb_box)

    def update_tracker(
        self,
        stopwatch: Any,
        fight: Any,
        records: dict[str, Any] | None,
        now_wall: float,
    ) -> None:
        elapsed = float(stopwatch.elapsed(now_wall)) if stopwatch is not None else 0.0
        running = bool(getattr(stopwatch, "running", False))
        self.timer_lbl.setText(fmt_stopwatch(elapsed, include_hours=True))
        self.start_btn.setText(tr("hud_sc_btn_pause") if running else tr("hud_sc_btn_start"))

        rooms = list(getattr(stopwatch, "room_splits", ()) or ())
        if rooms:
            lines = []
            for idx, rm in enumerate(rooms[-4:], start=max(1, len(rooms) - 3)):
                if isinstance(rm, dict):
                    r_lbl = html.escape(str(rm.get("label") or f"Sala {idx}")[:24])
                    r_dur = fmt_stopwatch(float(rm.get("room_s") or 0.0))
                    r_tot = fmt_stopwatch(float(rm.get("split_s") or 0.0))
                    lines.append(
                        f'<b style="color:#f6dc7e;">#{idx}</b> {r_lbl} '
                        f'<span style="color:#7de6f2;">· {r_dur}</span> '
                        f'<span style="color:#8fa0b0;">({r_tot})</span>'
                    )
                else:
                    r_lbl = html.escape(str(getattr(rm, "label", "") or f"Sala {idx}")[:24])
                    r_dur = fmt_stopwatch(float(getattr(rm, "duration_s", 0.0) or 0.0))
                    lines.append(
                        f'<b style="color:#f6dc7e;">#{idx}</b> {r_lbl} '
                        f'<span style="color:#7de6f2;">· {r_dur}</span>'
                    )
            self.milestones_lbl.setText("<br>".join(lines))
        else:
            self.milestones_lbl.setText(f'<span style="color:#7e8b99;">{html.escape(tr("hud_sc_no_milestones"))}</span>')

        skey = fight.split_key() if fight is not None else ""
        rec = records.get(skey) if (records and skey) else None
        if fight is not None and isinstance(rec, dict) and rec.get("best_s"):
            cur_s = fight.combat_duration(now_wall if fight.active else None)
            best_s = float(rec["best_s"])
            diff_s = cur_s - best_s
            if diff_s <= 0:
                pace = f'<b style="color:#7be892;">{html.escape(tr("hud_sc_pb_pace_ok"))} (-{fmt_stopwatch(abs(diff_s))})</b>'
            elif fight.active and diff_s < 15.0:
                pace = f'<b style="color:#f6dc7e;">{html.escape(tr("hud_sc_pb_pace_beatable"))} (+{int(diff_s)}s)</b>'
            else:
                pace = f'<b style="color:#e8767e;">{html.escape(tr("hud_sc_pb_pace_behind", s=int(diff_s)))}</b>'

            cur_dmg = int(getattr(fight, "damage_dealt", 0) or 0)
            best_dmg = int(rec.get("best_dmg", 0) or 0)
            party_dmg = (
                sum(int(m.damage_dealt) for m in fight.party_members.values())
                if getattr(fight, "party_members", None)
                else cur_dmg
            )
            best_party = int(rec.get("best_party_dmg", 0) or 0)

            rows = [
                f'<b>{html.escape(tr("hud_sc_pb_time"))}:</b> {fmt_stopwatch(cur_s)} / '
                f'<span style="color:#f6dc7e;">{fmt_stopwatch(best_s)}</span> · {pace}'
            ]
            if best_dmg > 0:
                rows.append(
                    f'<b>{html.escape(tr("hud_sc_pb_dmg"))}:</b> {fmt_compact(cur_dmg)} / '
                    f'<span style="color:#7de6f2;">{fmt_compact(best_dmg)}</span>'
                )
            if best_party > 0:
                rows.append(
                    f'<b>{html.escape(tr("hud_sc_pb_party"))}:</b> {fmt_compact(party_dmg)} / '
                    f'<span style="color:#c79cf5;">{fmt_compact(best_party)}</span>'
                )
            self.pb_lbl.setText("<br>".join(rows))
        else:
            self.pb_lbl.setText(f'<span style="color:#8c96a2;">{html.escape(tr("hud_sc_pb_none"))}</span>')
