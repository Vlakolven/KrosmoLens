"""Shared Wakfu UI primitives, formatting helpers, styles, and cycle-free widgets for KrosmoLens."""

from __future__ import annotations

import ctypes
import faulthandler
import html
import json
import os
import re
import ssl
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


APP_VERSION = "1.1.1"
GITHUB_RELEASES_API_URL = "https://api.github.com/repos/Vlakolven/KrosmoLens/releases/latest"
GITHUB_RELEASES_LIST_API_URL = "https://api.github.com/repos/Vlakolven/KrosmoLens/releases?per_page=20"
GITHUB_RELEASE_TAG_API_URL = "https://api.github.com/repos/Vlakolven/KrosmoLens/releases/tags/v{version}"
GITHUB_RELEASES_PAGE_URL = "https://github.com/Vlakolven/KrosmoLens/releases/latest"


def _parse_semver(tag: str) -> tuple[int, ...]:
    nums = [int(m) for m in re.findall(r"\d+", str(tag or ""))]
    return tuple(nums[:3]) if nums else (0,)


def collect_accumulated_release_notes(
    releases: list[dict[str, Any]],
    prev_version: str = "",
    target_version: str = "",
) -> tuple[str, str, str]:
    """Combine release notes for all non-draft releases in (prev_version, target_version], newest first."""
    clean_rels: list[tuple[tuple[int, ...], dict[str, Any]]] = []
    for rel in releases or []:
        if not isinstance(rel, dict):
            continue
        if rel.get("draft") or rel.get("prerelease"):
            continue
        tag = str(rel.get("tag_name") or "").strip()
        if not tag:
            continue
        clean_rels.append((_parse_semver(tag), rel))
    if not clean_rels:
        return ("", "", "")
    clean_rels.sort(key=lambda pair: pair[0], reverse=True)

    tgt_raw = str(target_version or "").strip()
    tgt_sv = _parse_semver(tgt_raw) if tgt_raw else clean_rels[0][0]
    prev_raw = str(prev_version or "").strip()
    prev_sv = _parse_semver(prev_raw) if prev_raw else None

    if prev_sv is not None and tgt_sv > prev_sv:
        matched = [rel for sv, rel in clean_rels if prev_sv < sv <= tgt_sv]
    else:
        matched = [rel for sv, rel in clean_rels if sv == tgt_sv]
    if not matched:
        return ("", "", "")

    newest = matched[0]
    newest_tag = str(newest.get("tag_name") or "").strip()
    newest_url = str(newest.get("html_url") or GITHUB_RELEASES_PAGE_URL).strip()
    if len(matched) == 1:
        return (newest_tag, str(newest.get("body") or "").strip(), newest_url)

    sections: list[str] = []
    for rel in matched:
        r_tag = str(rel.get("tag_name") or "").strip()
        r_name = str(rel.get("name") or "").strip()
        heading = r_name if (r_name and r_tag.lower() in r_name.lower()) else (f"{r_name} ({r_tag})" if r_name else r_tag)
        r_body = str(rel.get("body") or "").strip()
        sections.append(f"## {heading}\n{r_body}" if r_body else f"## {heading}")
    return (newest_tag, "\n\n---\n\n".join(sections), newest_url)


def _https_ssl_context() -> ssl.SSLContext:
    """Build an SSL context backed by certifi's CA bundle when available (needed in frozen .exe)."""
    try:
        import certifi

        ca = certifi.where()
        if ca and os.path.isfile(ca):
            return ssl.create_default_context(cafile=ca)
    except Exception:
        pass
    return ssl.create_default_context()


class _UpdateCheckWorker(QThread):
    """Background worker that queries GitHub Releases API for the latest version & .exe asset."""

    finished_check = pyqtSignal(str, str, str)  # status ("ok"|"update"|"err"), latest_tag, url

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.asset_url: str = ""
        self.release_notes: str = ""

    def run(self) -> None:
        try:
            headers = {
                "User-Agent": f"KrosmoLens/{APP_VERSION}",
                "Accept": "application/vnd.github+json",
            }
            ctx = _https_ssl_context()
            releases_list: list[dict[str, Any]] = []
            data: dict[str, Any] = {}
            try:
                req_list = urllib.request.Request(GITHUB_RELEASES_LIST_API_URL, headers=headers)
                with urllib.request.urlopen(req_list, timeout=8, context=ctx) as resp:
                    raw_list = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if isinstance(raw_list, list):
                    releases_list = [
                        r for r in raw_list
                        if isinstance(r, dict) and not r.get("draft") and not r.get("prerelease")
                    ]
                    if releases_list:
                        releases_list.sort(
                            key=lambda r: _parse_semver(str(r.get("tag_name") or "")),
                            reverse=True,
                        )
                        data = releases_list[0]
            except Exception:
                data = {}
            if not data:
                req = urllib.request.Request(GITHUB_RELEASES_API_URL, headers=headers)
                with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            tag = str(data.get("tag_name") or "").strip()
            html_url = str(data.get("html_url") or GITHUB_RELEASES_PAGE_URL).strip()
            acc_notes = ""
            if releases_list and tag and _parse_semver(tag) > _parse_semver(APP_VERSION):
                _, acc_notes, _ = collect_accumulated_release_notes(
                    releases_list, prev_version=APP_VERSION, target_version=tag
                )
            self.release_notes = acc_notes or str(data.get("body") or "").strip()
            asset_url = ""
            for asset in data.get("assets") or []:
                nm = str(asset.get("name") or "").lower()
                dl = str(asset.get("browser_download_url") or "").strip()
                if nm.endswith(".exe") and dl:
                    asset_url = dl
                    break
            self.asset_url = asset_url
            if tag and _parse_semver(tag) > _parse_semver(APP_VERSION):
                self.finished_check.emit("update", tag, html_url)
            else:
                self.finished_check.emit("ok", tag or APP_VERSION, html_url)
        except Exception as exc:
            self.finished_check.emit("err", str(exc)[:120], GITHUB_RELEASES_PAGE_URL)


class _ReleaseNotesWorker(QThread):
    """Background worker that fetches accumulated release notes for (prev_version, version]."""

    finished_notes = pyqtSignal(str, str, str)  # tag, body, html_url

    def __init__(
        self,
        version: str,
        parent: QObject | None = None,
        *,
        prev_version: str = "",
        fallback_notes: str = "",
        fallback_url: str = "",
    ) -> None:
        super().__init__(parent)
        self._version = str(version or APP_VERSION).lstrip("vV").strip()
        self._prev_version = str(prev_version or "").lstrip("vV").strip()
        self._fallback_notes = str(fallback_notes or "").strip()
        self._fallback_url = str(fallback_url or "").strip()

    def run(self) -> None:
        tag_fallback = f"v{self._version}"
        url_fallback = self._fallback_url or GITHUB_RELEASES_PAGE_URL
        headers = {
            "User-Agent": f"KrosmoLens/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        }
        ctx = _https_ssl_context()
        try:
            if self._prev_version and _parse_semver(self._version) > _parse_semver(self._prev_version):
                req_list = urllib.request.Request(GITHUB_RELEASES_LIST_API_URL, headers=headers)
                with urllib.request.urlopen(req_list, timeout=8, context=ctx) as resp:
                    raw_list = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if isinstance(raw_list, list):
                    tag, body, html_url = collect_accumulated_release_notes(
                        raw_list,
                        prev_version=self._prev_version,
                        target_version=self._version,
                    )
                    if tag:
                        self.finished_notes.emit(tag, body or self._fallback_notes, html_url or url_fallback)
                        return
            url = GITHUB_RELEASE_TAG_API_URL.format(version=self._version)
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            tag = str(data.get("tag_name") or tag_fallback).strip()
            body = str(data.get("body") or "").strip()
            html_url = str(data.get("html_url") or url_fallback).strip()
            self.finished_notes.emit(tag, body or self._fallback_notes, html_url)
        except Exception:
            self.finished_notes.emit(tag_fallback, self._fallback_notes, url_fallback)


class _UpdateDownloadWorker(QThread):
    """Downloads a release .exe asset to a sibling .new file with progress and PE validation."""

    progress = pyqtSignal(int)
    finished_download = pyqtSignal(bool, str)  # ok, path_or_error

    def __init__(self, url: str, dest_path: Path, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._url = str(url or "").strip()
        self._dest = Path(dest_path)

    def run(self) -> None:
        try:
            req = urllib.request.Request(
                self._url,
                headers={"User-Agent": f"KrosmoLens/{APP_VERSION}", "Accept": "application/octet-stream"},
            )
            with urllib.request.urlopen(req, timeout=45, context=_https_ssl_context()) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                first_chunk = b""
                with open(self._dest, "wb") as fh:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        if not first_chunk:
                            first_chunk = chunk[:2]
                        fh.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            self.progress.emit(min(99, int(downloaded * 100 / total)))
            if first_chunk != b"MZ" or downloaded < 100_000:
                try:
                    self._dest.unlink(missing_ok=True)
                except OSError:
                    pass
                self.finished_download.emit(False, "Invalid executable downloaded")
                return
            self.progress.emit(100)
            self.finished_download.emit(True, str(self._dest))
        except Exception as exc:
            try:
                self._dest.unlink(missing_ok=True)
            except OSError:
                pass
            self.finished_download.emit(False, str(exc)[:140])


def apply_windows_self_update(new_exe: Path, current_exe: Path) -> bool:
    """Spawn a hidden helper script that waits for exit, swaps current_exe with new_exe, and relaunches."""
    if sys.platform != "win32":
        return False
    try:
        import subprocess
        import tempfile

        pid = os.getpid()
        bat = Path(tempfile.gettempdir()) / f"krosmolens_update_{pid}.bat"
        cur_s = str(current_exe.resolve())
        new_s = str(new_exe.resolve())
        bak_s = cur_s + ".bak"
        work_s = str(current_exe.resolve().parent)
        script = (
            "@echo off\r\n"
            "chcp 65001 >NUL\r\n"
            ":wait\r\n"
            f"tasklist /FI \"PID eq {pid}\" 2>NUL | find \"{pid}\" >NUL\r\n"
            "if not errorlevel 1 (\r\n"
            "  timeout /t 1 /nobreak >NUL\r\n"
            "  goto wait\r\n"
            ")\r\n"
            f"if exist \"{cur_s}\" copy /Y \"{cur_s}\" \"{bak_s}\" >NUL 2>&1\r\n"
            "set /a tries=0\r\n"
            ":swap\r\n"
            f"move /Y \"{new_s}\" \"{cur_s}\" >NUL 2>&1\r\n"
            "if errorlevel 1 (\r\n"
            "  set /a tries+=1\r\n"
            "  if %tries% LSS 15 (\r\n"
            "    timeout /t 1 /nobreak >NUL\r\n"
            "    goto swap\r\n"
            "  )\r\n"
            ")\r\n"
            f"if not exist \"{cur_s}\" if exist \"{bak_s}\" copy /Y \"{bak_s}\" \"{cur_s}\" >NUL 2>&1\r\n"
            f"start \"\" /D \"{work_s}\" \"{cur_s}\"\r\n"
            "del \"%~f0\"\r\n"
        )
        bat.write_text(script, encoding="utf-8")
        subprocess.Popen(
            ["cmd.exe", "/c", str(bat)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            close_fds=True,
        )
        return True
    except Exception:
        return False


ELEM_COLORS: dict[str, str] = {
    "Fuego": "#d96b43",
    "Agua": "#35a7d8",
    "Tierra": "#7ab839",
    "Aire": "#a864c9",
    "Luz": "#f2dc7e",
    "Stasis": "#c864b8",
    "Neutral": "#b0bcc2",
    "Otro": "#9aa5ad",
}

ELEM_ICON_NAMES: dict[str, str] = {
    "Fuego": "elem_fuego",
    "Agua": "elem_agua",
    "Tierra": "elem_tierra",
    "Aire": "elem_aire",
    "Luz": "elem_luz",
    "Stasis": "elem_stasis",
    "Neutral": "elem_neutral",
}

CUSTOM_METRICS: list[tuple[str, str]] = [
    ("art", "Arte del personaje"),
    ("turn_stats", "Turno actual: daño y hechizos"),
    ("timers", "Cronómetro: combate y mazmorra"),
    ("states", "Estados: activos propios y enemigos"),
    ("combat_dmg", "Combate: Daño y DPS"),
    ("combat_def", "Combate: Daño recibido, curas y armadura"),
    ("combat_crit", "Combate: Críticos, anticipación y mejor golpe"),
    ("combat_kills_turns", "Combate: Bajas, duración y turnos"),
    ("combat_elements", "Combate: Daño por elementos"),
    ("combat_spells", "Combate: Tabla de hechizos usados"),
    ("autopsy", "Autopsia: daño recibido por hechizo"),
    ("xp", "Sesión/Combate: XP y XP/hora"),
    ("next_lvl", "Progreso: XP para próximo nivel"),
    ("kamas", "Economía: Kamas (combate y sesión)"),
    ("economy", "Economía: kamas/h, reciclaje y logros"),
    ("rewards_drops", "Botín: Retos, misiones y drops"),
]

DETACH_TREE: list[tuple[str, str | None, Any]] = [
    (
        "Personaje y Arte",
        "book",
        [
            ("art", "Panel completo (Arte + clase + XP)"),
            ("art_portrait", "Solo retrato / arte"),
            ("art_xp", "Solo barra de progreso XP"),
        ],
    ),
    (
        "Cronómetro",
        "hourglass",
        [
            ("timer", "Completo (Combate + Mazmorra)"),
            ("timer_combat", "Solo reloj de combate"),
            ("timer_dungeon", "Solo cronómetro de mazmorra"),
        ],
    ),
    (
        "Combate en vivo",
        "sword",
        [
            ("combat", "Panel completo de combate"),
            ("combat_kpi", "Cabecera y KPIs (Daño / DPS / Mejor golpe)"),
            ("turn", "Turno actual (con navegación < >)"),
            ("combat_stats", "Resumen defensivo (Recibido / Curas / Armadura)"),
            ("combat_elements", "Daño por elementos"),
            ("combat_spells", "Tabla de hechizos usados"),
            ("combat_rewards", "Recompensas del combate"),
            ("combat_autopsy", "Autopsia de daño recibido"),
        ],
    ),
    (
        "Estados",
        "spell",
        [
            ("states", "Panel completo (Propios + Enemigos)"),
            ("states_player", "Solo mis estados"),
            ("states_enemies", "Solo estados en enemigos"),
        ],
    ),
    (
        "Sesión",
        "timeline",
        [
            ("session", "Panel completo de sesión"),
            ("session_kpi", "KPIs de sesión (Daño / XP / Balance)"),
            ("session_combat", "Resumen de combate acumulado"),
            ("session_economy", "Economía y progreso (Kamas/h, Logros, Drops)"),
            ("session_spells", "Hechizos y elementos de sesión"),
        ],
    ),
    ("global_session", "compass", "Sesión global (cuenta)"),
    ("loot", "collect", "Botín / Drops"),
    ("party", "battle", "Grupo / Aliados"),
    ("splits", "trophy", "Récords / Splits"),
    ("history", "book", "Historial de combates"),
    ("alerts", "bell", "Alertas de chat"),
    ("narrator", "sword", "Narrador en vivo (subtítulo + voz)"),
]

_CAT_I18N_KEYS: dict[str, str] = {
    "Personaje y Arte": "cat_art",
    "Cronómetro": "cat_timer",
    "Combate en vivo": "cat_combat",
    "Estados": "cat_states",
    "Sesión": "cat_session",
}

_MOD_I18N_KEYS: dict[str, str] = {
    k: f"mod_{k}"
    for k in (
        "art",
        "art_portrait",
        "art_xp",
        "timer",
        "timer_combat",
        "timer_dungeon",
        "combat",
        "combat_kpi",
        "turn",
        "combat_stats",
        "combat_elements",
        "combat_spells",
        "combat_rewards",
        "combat_autopsy",
        "states",
        "states_player",
        "states_enemies",
        "session",
        "session_kpi",
        "session_combat",
        "session_economy",
        "session_spells",
        "global_session",
        "loot",
        "party",
        "splits",
        "history",
        "alerts",
        "narrator",
    )
}


def localized_module_title(kind: str, fallback: str = "") -> str:
    mkey = _MOD_I18N_KEYS.get(kind)
    return tr(mkey) if mkey else fallback


def _bind_i18n(
    widget: QWidget,
    key: str = "",
    prefix: str = "",
    upper: bool = False,
    tip_key: str | None = None,
) -> QWidget:
    if key:
        widget.setProperty("_i18n_key", key)
        widget.setProperty("_i18n_prefix", prefix)
        widget.setProperty("_i18n_upper", upper)
    if tip_key:
        widget.setProperty("_i18n_tip_key", tip_key)
    return widget


def _retranslate_tree(root: QWidget) -> None:
    for child in root.findChildren(QWidget):
        k = child.property("_i18n_key")
        if k:
            val = tr(str(k))
            if child.property("_i18n_upper"):
                val = val.upper()
            prefix = str(child.property("_i18n_prefix") or "")
            txt = f"{prefix}{val}"
            if isinstance(child, (QLabel, QAbstractButton)):
                child.setText(txt)
            elif hasattr(child, "setPlaceholderText"):
                child.setPlaceholderText(txt)
        tk = child.property("_i18n_tip_key")
        if tk:
            child.setToolTip(tr(str(tk)))


_REC_MONSTER_SUFFIX_RE = re.compile(r"^(.*?)(?:\s+(x\d+|\+\d+))?$")


def localized_enemy_summary(fight: FightStats, lang: str | None = None) -> str:
    """Return fight enemy summary localized to the active app language."""
    names = fight.initial_enemy_names or sorted(fight.enemies)
    if not names:
        return tr("scope_fight")
    code = lang or get_language()
    counts = Counter(names)
    items = [
        (monster_display_name(nm, breed_id=fight.enemy_breeds.get(nm), lang=code), cnt)
        for nm, cnt in counts.items()
    ]
    if len(items) == 1:
        name, cnt = items[0]
        return f"{name} x{cnt}" if cnt > 1 else name
    if len(items) == 2:
        return ", ".join(f"{n} x{c}" if c > 1 else n for n, c in items)
    first_n, first_c = items[0]
    head = f"{first_n} x{first_c}" if first_c > 1 else first_n
    extra = sum(c for _, c in items[1:])
    return f"{head} +{extra}"


def localized_source_label(
    src: str,
    enemy_breeds: dict[str, int] | None = None,
    lang: str | None = None,
) -> str:
    """Localize 'Monster · Spell' incoming-damage source labels for display."""
    raw = (src or "").strip()
    if not raw:
        return raw
    code = lang or get_language()
    if " · " in raw:
        left, right = raw.split(" · ", 1)
        left_s, right_s = left.strip(), right.strip()
        bid = enemy_breeds.get(left_s) if enemy_breeds else None
        return f"{monster_display_name(left_s, breed_id=bid, lang=code)} · {spell_display_name(right_s, lang=code)}"
    bid = enemy_breeds.get(raw) if enemy_breeds else None
    return monster_display_name(raw, breed_id=bid, lang=code)


def localized_record_label(
    label: str,
    kind: str = "fight",
    primary_enemy: str = "",
    breed_id: int | None = None,
    lang: str | None = None,
) -> str:
    """Localize saved fight-record enemy summaries without touching custom dungeon run names."""
    raw = (label or "").strip()
    if not raw:
        return tr("scope_fight") if kind == "fight" else raw
    if kind != "fight":
        return raw
    if raw == "Combate":
        return tr("scope_fight")
    code = lang or get_language()
    p_low = (primary_enemy or "").strip().lower()
    parts: list[str] = []
    for piece in raw.split(", "):
        m = _REC_MONSTER_SUFFIX_RE.match(piece.strip())
        if not m:
            parts.append(piece)
            continue
        base = m.group(1).strip()
        suf = m.group(2) or ""
        bid = breed_id if (breed_id is not None and base.lower() == p_low) else None
        disp = monster_display_name(base, breed_id=bid, lang=code)
        parts.append(f"{disp} {suf}".strip())
    return ", ".join(parts)

_SCROLLBAR_QSS = (
    "QScrollArea { background: transparent; border: none; }"
    "QScrollArea > QWidget > QWidget { background: transparent; }"
    "QScrollBar:vertical { "
    "background: rgba(11, 15, 23, 238); width: 11px; margin: 2px 1px; "
    "border: 1px solid #3c4a5e; border-radius: 5px; }"
    "QScrollBar::handle:vertical { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fff0a8, stop:0.45 #f0c452, stop:1 #48c9e0); "
    "min-height: 36px; border: 1px solid #fff4c2; border-radius: 4px; }"
    "QScrollBar::handle:vertical:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fffbe6, stop:0.5 #ffd85c, stop:1 #7cf2ff); "
    "border-color: #ffffff; }"
    "QScrollBar::handle:vertical:pressed { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #96ff84, stop:1 #48c9e0); "
    "border-color: #fffbe6; }"
    "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
    "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }"
    "QScrollBar:horizontal { "
    "background: rgba(11, 15, 23, 238); height: 11px; margin: 1px 2px; "
    "border: 1px solid #3c4a5e; border-radius: 5px; }"
    "QScrollBar::handle:horizontal { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #fff0a8, stop:0.45 #f0c452, stop:1 #48c9e0); "
    "min-width: 36px; border: 1px solid #fff4c2; border-radius: 4px; }"
    "QScrollBar::handle:horizontal:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #fffbe6, stop:0.5 #ffd85c, stop:1 #7cf2ff); "
    "border-color: #ffffff; }"
    "QScrollBar::handle:horizontal:pressed { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #96ff84, stop:1 #48c9e0); "
    "border-color: #fffbe6; }"
    "QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0px; }"
    "QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: none; }"
)

# kxm (KrosmoLens x Smash) obsidian surfaces shared across all internal panels & tabs
_PANEL_QSS = (
    "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
    "stop:0 rgba(29, 34, 47, 238), stop:0.55 rgba(17, 21, 31, 244), stop:1 rgba(22, 23, 34, 246)); "
    "border: 1px solid #424f64; border-top: 1px solid rgba(246, 220, 126, 125); border-radius: 6px; }"
)

_DOCK_CARD_QSS = (
    "QFrame { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
    "stop:0 rgba(26, 31, 43, 240), stop:1 rgba(15, 19, 27, 246)); "
    "border: 1px solid #3f4b5e; border-top: 1px solid rgba(232, 209, 137, 110); border-radius: 6px; }"
)

_WAKFU_BTN_HERO_TEAL = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2b92a2, stop:0.55 #1d6b78, stop:1 #134852); "
    "color: #fbf7ec; border: 1px solid #48bccb; border-left: 3px solid #82f0fc; border-radius: 5px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #36abbd, stop:0.55 #248292, stop:1 #195b68); "
    "border-color: #f6dc7e; border-left-color: #fff2b2; color: #ffffff; }"
    "QPushButton:disabled { background: #181d24; color: #54626c; border-color: #2b3440; border-left-color: #364150; }"
)

_WAKFU_BTN_HERO_GOLD = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8c7748, stop:0.55 #685734, stop:1 #473b22); "
    "color: #fff8e2; border: 1px solid #d4b972; border-left: 3px solid #fae492; border-radius: 5px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #a68d54, stop:0.55 #7e693e, stop:1 #58492a); "
    "border-color: #fff0b4; border-left-color: #ffffff; color: #ffffff; }"
    "QPushButton:disabled { background: #191d24; color: #5c636e; border-color: #2f3540; border-left-color: #424954; }"
)

_WAKFU_BTN_HERO_DANGER = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #7e333c, stop:0.55 #5a2329, stop:1 #3b171b); "
    "color: #ffe8ea; border: 1px solid #bd5a64; border-left: 3px solid #ff8c96; border-radius: 5px; "
    "font-size: 10px; font-weight: bold; padding: 5px 8px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #9a3e48, stop:0.55 #702c33, stop:1 #4c1d22); "
    "border-color: #ffb2b8; color: #ffffff; }"
    "QPushButton:disabled { background: #191c22; color: #5c6068; border-color: #2f333c; }"
)

_SMASH_BTN_NEUTRAL = (
    "QPushButton { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3340, stop:1 #1b2029); "
    "color: #f0eadc; border: 1px solid #485364; border-left: 3px solid #6b7a8e; border-radius: 5px; "
    "font-size: 10px; font-weight: bold; padding: 4px 10px; }"
    "QPushButton:hover { "
    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #463f30, stop:1 #2b323e); "
    "border-color: #e8d189; border-left-color: #fae492; color: #ffffff; }"
    "QPushButton:disabled { background: #161a21; color: #545e6a; border-color: #272d37; border-left-color: #323a46; }"
)

_WAKFU_PILL_ON = (
    "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(124, 108, 72, 232), stop:1 rgba(54, 48, 36, 232)); color: #fff8e2; "
    "border: 1px solid #e2c980; border-left: 3px solid #fae492; border-radius: 5px; "
    "font-size: 10px; font-weight: bold; text-align: left; padding: 4px 7px; }"
    "QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
    "stop:0 rgba(144, 126, 84, 245), stop:1 rgba(70, 62, 46, 242)); border-color: #fff0b4; }"
)

_WAKFU_PILL_OFF = (
    "QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #232833, stop:1 #181c24); "
    "color: #c8cfd8; border: 1px solid #353d4a; "
    "border-left: 2px solid #525b68; border-radius: 5px; font-size: 10px; "
    "text-align: left; padding: 4px 7px; }"
    "QPushButton:hover { background: #2c3340; border-color: #b8a36c; border-left-color: #e8d189; color: #ffffff; }"
)

_SECTION_TITLE_QSS = (
    "color: #e4d8bd; font-size: 10px; font-weight: bold; letter-spacing: 0.5px; "
    "background: transparent; border: none; padding-top: 2px;"
)

_HDR_BTN_QSS = (
    "QPushButton { background: rgba(16, 22, 30, 190); color: #f2ece0; "
    "border: 1px solid rgba(232, 209, 137, 115); border-radius: 4px; "
    "font-size: 11px; font-weight: bold; padding: 0px 4px; }"
    "QPushButton:hover { background: rgba(124, 106, 68, 232); border-color: #fae492; color: #ffffff; }"
)

_HEADER_BAR_QSS = (
    "QFrame { "
    "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
    "stop:0 #2594a6, stop:0.55 #1d7484, stop:1 #165966); "
    "border-bottom: 1px solid #3fa7b8; "
    "border-top-left-radius: 5px; border-top-right-radius: 5px; }"
)

_MENU_QSS = (
    "QMenu { background: #1d2128; color: #eee8da; border: 1px solid #6b614d; "
    "border-radius: 5px; padding: 4px; font-family: 'Segoe UI'; font-size: 11px; }"
    "QMenu::item { padding: 5px 22px 5px 10px; border-radius: 3px; }"
    "QMenu::item:selected { background: #4a4334; color: #fff7df; }"
    "QMenu::separator { height: 1px; background: #303640; margin: 4px 6px; }"
)

_WAKFU_DIALOG_QSS = """
    QDialog { background: #1a1d24; color: #eee8da; font-family: 'Segoe UI'; font-size: 12px; }
    QLabel { color: #d5cfc0; }
    QLineEdit, QComboBox, QSpinBox { background: #12151a; color: #f2ead9; border: 1px solid #564f40; border-radius: 4px; padding: 4px 6px; }
    QComboBox QAbstractItemView { background: #1c2027; color: #f2ead9; selection-background-color: #4d4536; }
    QCheckBox { color: #e2dccd; spacing: 6px; padding: 2px; }
    QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #6c614c; border-radius: 3px; background: #12151a; }
    QCheckBox::indicator:checked { background: #228797; border-color: #e8d189; }
    QPushButton { background: #36332c; color: #f0e8d4; border: 1px solid #6e634c; border-radius: 4px; padding: 5px 9px; }
    QPushButton:hover { background: #4b4539; border-color: #e8d189; }
    QPushButton#saveBtn { background: #228797; color: #ffffff; font-weight: bold; border: 1px solid #5bc0d0; }
    QPushButton#saveBtn:hover { background: #2b9eb0; }
"""


def fmt_int(value: int | float) -> str:
    """Format integer with dot thousands separators."""
    return f"{int(round(value)):,}".replace(",", ".")


def fmt_compact(value: int | float) -> str:
    """Format large numbers compactly (e.g. 1,2M or 4,5k)."""
    num = float(value)
    abs_num = abs(num)
    if abs_num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M".replace(".", ",")
    if abs_num >= 1_000:
        return f"{num / 1_000:.1f}k".replace(".", ",")
    return fmt_int(num)


def fmt_duration(seconds: float) -> str:
    """Format duration as Xs or MmSs."""
    sec = max(0, int(round(seconds)))
    if sec < 60:
        return f"{sec}s"
    mins, rem = divmod(sec, 60)
    return f"{mins}m{rem:02d}s"


def fmt_stopwatch(seconds: float, include_hours: bool = False) -> str:
    """Format duration as MM:SS or HH:MM:SS."""
    sec = max(0, int(seconds))
    mins, s = divmod(sec, 60)
    hrs, m = divmod(mins, 60)
    if include_hours or hrs > 0:
        return f"{hrs:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _make_monster_portrait_label(
    breed_id: int | None,
    name: str,
    width: int = 38,
    height: int = 32,
    ko: bool = False,
) -> QLabel:
    lbl = QLabel()
    lbl.setFixedSize(width, height)
    lbl.setAlignment(Qt.AlignCenter)
    border_col = "#9e434a" if ko else "#4895a4"
    bg_css = (
        "qradialgradient(cx:0.5, cy:0.45, radius:0.65, stop:0 rgba(58, 22, 26, 220), stop:1 rgba(22, 10, 12, 232))"
        if ko
        else "qradialgradient(cx:0.5, cy:0.45, radius:0.65, stop:0 rgba(30, 48, 62, 225), stop:1 rgba(11, 16, 23, 236))"
    )
    lbl.setStyleSheet(
        f"background: {bg_css}; border: 1px solid {border_col}; border-radius: 5px;"
    )
    pm = load_monster_qpixmap(
        breed_id=breed_id, name=name, width=width - 2, height=height - 2
    )
    if pm is None or pm.isNull():
        pm = load_game_qpixmap("skull", min(width, height) - 6, "#d97a70")
    if pm is not None and not pm.isNull():
        if ko:
            dim = QPixmap(pm.size())
            dim.fill(Qt.transparent)
            p = QPainter(dim)
            p.setOpacity(0.45)
            p.drawPixmap(0, 0, pm)
            p.end()
            pm = dim
        lbl.setPixmap(pm)
    return lbl


def _make_item_icon_label(item_name: str, size: int = 24) -> QLabel:
    lbl = QLabel()
    lbl.setFixedSize(size + 4, size + 4)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        "background: rgba(13, 22, 28, 210); border: 1px solid #486e75; border-radius: 4px;"
    )
    pm = load_item_qpixmap(item_name, size=size) or load_game_qpixmap("collect", size - 8, "#9be0b0")
    if pm is not None and not pm.isNull():
        lbl.setPixmap(pm)
    return lbl


def _render_autopsy_html(fight: FightStats | None) -> str:
    if fight is None or fight.damage_taken <= 0:
        return f'<span style="color:#76868f;">{html.escape(tr("no_dmg_taken"))}</span>'
    lines: list[str] = []
    ordered = sorted(
        fight.incoming_by_source.items(),
        key=lambda kv: kv[1].damage,
        reverse=True,
    )[:4]
    for src, sp in ordered:
        dom = sp.dominant_element()
        dmg_html = _format_damage_html(fmt_int(sp.damage), dom)
        lines.append(
            f'<span style="color:#e5d8d5;">{html.escape(src)}</span> '
            f'<span style="color:#8fa0a8;">({sp.hits}x)</span>: {dmg_html}'
        )
    if fight.last_hits_taken:
        tail = " · ".join(
            _format_damage_html(f"-{fmt_int(amt)}", ek, show_light_badge=False)
            for amt, _src, ek, _clk in fight.last_hits_taken[-3:]
        )
        prefix = tr("ko_hits") if fight.player_ko else tr("last_hits")
        lines.append(f'<span style="color:#9eb0b8;">{html.escape(prefix)}</span>{tail}')
    return "<br/>".join(lines)


def _format_stat_mods_line(mods: dict[str, int]) -> str:
    order = ("dmg_pct", "crit_pct", "res_elem", "heal_res", "mastery", "dodge", "lock", "range")
    chips: list[str] = []
    for k in order:
        val = int(mods.get(k, 0))
        if val == 0:
            continue
        sign = "+" if val > 0 else ""
        col = "#7ab839" if val > 0 else "#e06c6e"
        lbl = tr(f"stat_mod_{k}")
        chips.append(f'<b style="color:{col};">{sign}{val}</b> <span style="color:#cfd6df;">{html.escape(lbl)}</span>')
    return " · ".join(chips)


def _render_control_mods_html(fight: FightStats | None) -> str:
    """Format PA/PM/PW control totals and peak stat modifiers for FightDetailView."""
    if fight is None:
        return ""
    lines: list[str] = []
    rem = [
        f'<b style="color:{c};">-{v} {k}</b>'
        for v, k, c in (
            (fight.ap_removed, "PA", "#5cc8f0"),
            (fight.mp_removed, "PM", "#88c959"),
            (fight.wp_removed, "PW", "#b884e6"),
        )
        if v > 0
    ]
    if rem:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_removed_lbl"))}:</span> '
            + " · ".join(rem)
        )
    gain = [
        f'<b style="color:{c};">+{v} {k}</b>'
        for v, k, c in (
            (fight.ap_gained, "PA", "#5cc8f0"),
            (fight.mp_gained, "PM", "#88c959"),
            (fight.wp_gained, "PW", "#b884e6"),
        )
        if v > 0
    ]
    if gain:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_gained_lbl"))}:</span> '
            + " · ".join(gain)
        )
    lost = [
        f'<b style="color:#e06c6e;">-{v} {k}</b>'
        for v, k in ((fight.ap_lost, "PA"), (fight.mp_lost, "PM"), (fight.wp_lost, "PW"))
        if v > 0
    ]
    if lost:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_lost_lbl"))}:</span> '
            + " · ".join(lost)
        )
    pj_mods = _format_stat_mods_line(fight.stat_mods_player)
    if pj_mods:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_mods_pj"))}:</span> {pj_mods}'
        )
    en_mods = _format_stat_mods_line(fight.stat_mods_enemies)
    if en_mods:
        lines.append(
            f'<span style="color:#9ea7b2;">{html.escape(tr("ctrl_mods_enem"))}:</span> {en_mods}'
        )
    return "<br/>".join(lines)


_SMASH_HERO_BG_CACHE: dict[tuple[int, int, str], QPixmap] = {}


def paint_smash_hero_backdrop(
    p: QPainter, rect: QRectF, accent: QColor | str = "#45c9d8"
) -> None:
    """Paint a cached Super Smash Bros. Ultimate painterly brush-stroke gradient backdrop."""
    w = max(16, int(round(rect.width())))
    h = max(16, int(round(rect.height())))
    acc = QColor(accent) if isinstance(accent, str) else QColor(accent)
    if not acc.isValid():
        acc = QColor("#45c9d8")
    key = (w, h, acc.name())
    pm = _SMASH_HERO_BG_CACHE.get(key)
    if pm is None:
        if len(_SMASH_HERO_BG_CACHE) >= 32:
            _SMASH_HERO_BG_CACHE.clear()
        pm = QPixmap(w, h)
        pm.fill(Qt.transparent)
        bp = QPainter(pm)
        bp.setRenderHint(QPainter.Antialiasing, True)
        bp.setPen(Qt.NoPen)

        wf, hf = float(w), float(h)
        ar, ag, ab = acc.red(), acc.green(), acc.blue()

        # 1. Deep diagonal obsidian -> Wakfu-teal -> accent Smash canvas
        base = QLinearGradient(0.0, 0.0, wf, hf)
        base.setColorAt(0.0, QColor(12, 17, 27, 255))
        base.setColorAt(0.45, QColor(max(14, ar // 4), max(28, ag // 3), max(38, ab // 3), 255))
        base.setColorAt(0.78, QColor(14, 24, 36, 255))
        base.setColorAt(1.0, QColor(8, 11, 18, 255))
        bp.fillRect(QRectF(0.0, 0.0, wf, hf), base)

        # 2. Dramatic radial fighter spotlight behind character silhouette
        spot = QRadialGradient(QPointF(wf * 0.50, hf * 0.44), max(wf, hf) * 0.62)
        spot.setColorAt(0.0, QColor(min(255, ar + 55), min(255, ag + 55), min(255, ab + 40), 145))
        spot.setColorAt(0.45, QColor(ar, ag, ab, 68))
        spot.setColorAt(1.0, QColor(ar, ag, ab, 0))
        bp.fillRect(QRectF(0.0, 0.0, wf, hf), spot)

        def _brush_stroke(
            y_left: float,
            y_right: float,
            thickness: float,
            col_a: QColor,
            col_b: QColor,
            jagged: tuple[float, ...],
        ) -> None:
            pts_top: list[QPointF] = []
            pts_bot: list[QPointF] = []
            n = len(jagged)
            for i, j in enumerate(jagged):
                t = i / max(1, n - 1)
                x = -wf * 0.12 + wf * 1.24 * t
                yc = y_left * (1.0 - t) + y_right * t
                taper = 0.55 + 0.45 * (1.0 - abs(t - 0.5) * 1.35)
                half = thickness * 0.5 * max(0.28, taper)
                pts_top.append(QPointF(x, yc - half * (1.0 + j)))
                pts_bot.append(QPointF(x, yc + half * (1.0 - j * 0.75)))
            path = QPainterPath()
            path.moveTo(pts_top[0])
            for pt in pts_top[1:]:
                path.lineTo(pt)
            for pt in reversed(pts_bot):
                path.lineTo(pt)
            path.closeSubpath()
            sg = QLinearGradient(0.0, y_left, wf, y_right)
            sg.setColorAt(0.0, col_a)
            sg.setColorAt(0.55, col_b)
            sg.setColorAt(1.0, QColor(col_b.red(), col_b.green(), col_b.blue(), 18))
            bp.fillPath(path, sg)

        # 3. Expressive Smash Ultimate jagged dry-brush paint sweeps
        _brush_stroke(
            hf * 0.72,
            hf * 0.16,
            hf * 0.34,
            QColor(18, 92, 110, 165),
            QColor(ar, ag, ab, 150),
            (0.18, -0.14, 0.24, -0.08, 0.20, -0.22, 0.15, -0.10, 0.26, -0.16),
        )
        _brush_stroke(
            hf * 0.84,
            hf * 0.34,
            hf * 0.16,
            QColor(250, 224, 132, 170),
            QColor(255, 244, 194, 135),
            (-0.15, 0.28, -0.18, 0.22, -0.26, 0.16, -0.12, 0.24, -0.20, 0.14),
        )
        _brush_stroke(
            hf * 0.48,
            hf * 0.04,
            hf * 0.11,
            QColor(92, 224, 238, 125),
            QColor(255, 250, 225, 95),
            (0.22, -0.20, 0.14, -0.24, 0.18, -0.12, 0.26, -0.18, 0.12, -0.22),
        )
        # Bold dark ink slash accent for dramatic painterly contrast
        _brush_stroke(
            hf * 0.62,
            hf * 0.24,
            hf * 0.045,
            QColor(6, 10, 16, 185),
            QColor(10, 14, 22, 110),
            (-0.20, 0.15, -0.25, 0.18, -0.15, 0.22, -0.18, 0.12),
        )

        # 4. Dry-brush bristle streak lines & painterly paint splatters (deterministic)
        bristle_pen = QPen(QColor(255, 246, 208, 92), 1.3)
        bp.setPen(bristle_pen)
        for dy_frac in (-0.05, 0.02, 0.08):
            bp.drawLine(
                QPointF(-wf * 0.04, hf * (0.76 + dy_frac)),
                QPointF(wf * 1.04, hf * (0.22 + dy_frac)),
            )
        bp.setPen(Qt.NoPen)
        splatters = (
            (0.14, 0.68, 3.6, (250, 228, 146, 190)),
            (0.22, 0.56, 2.2, (92, 224, 238, 180)),
            (0.18, 0.42, 1.8, (255, 248, 215, 165)),
            (0.31, 0.78, 2.8, (ar, ag, ab, 190)),
            (0.76, 0.24, 3.8, (250, 228, 146, 200)),
            (0.84, 0.34, 2.4, (92, 224, 238, 185)),
            (0.88, 0.18, 2.0, (255, 248, 215, 175)),
            (0.68, 0.16, 2.6, (ar, ag, ab, 185)),
            (0.82, 0.52, 2.1, (250, 228, 146, 155)),
            (0.12, 0.28, 2.3, (ar, ag, ab, 155)),
            (0.90, 0.44, 1.7, (255, 244, 198, 145)),
            (0.28, 0.24, 1.9, (250, 228, 146, 140)),
        )
        for sx, sy, sr, (cr, cg, cb, ca) in splatters:
            bp.setBrush(QColor(cr, cg, cb, ca))
            bp.drawEllipse(QPointF(wf * sx, hf * sy), sr, sr * 0.85)

        # 5. Soft edge vignette so character PNG pops cleanly off the stage
        vig = QLinearGradient(0.0, 0.0, 0.0, hf)
        vig.setColorAt(0.0, QColor(8, 11, 18, 108))
        vig.setColorAt(0.26, QColor(8, 11, 18, 0))
        vig.setColorAt(0.74, QColor(8, 11, 18, 32))
        vig.setColorAt(1.0, QColor(7, 10, 16, 215))
        bp.fillRect(QRectF(0.0, 0.0, wf, hf), vig)

        bp.end()
        _SMASH_HERO_BG_CACHE[key] = pm

    p.drawPixmap(int(round(rect.left())), int(round(rect.top())), pm)


def render_fight_card_png(
    fight: FightStats,
    player_name: str,
    player_breed: int | None,
    player_sex: int,
    custom_img: str,
    base_dir: Path,
    dofus_key: str = "emeraude",
) -> QPixmap:
    """Render an authentic 780x470 Wakfu Neo-UI summary card QPixmap ready to save for Discord."""
    W, H = 780, 470
    pm = QPixmap(W, H)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    accent = dofus_accent(dofus_key)
    acc_c = QColor(accent)

    # Outer Smash Ultimate x Wakfu chamfered card
    outer = QPainterPath()
    cut = 16.0
    outer.moveTo(1.0, 1.0)
    outer.lineTo(W - cut, 1.0)
    outer.lineTo(W - 1.0, cut)
    outer.lineTo(W - 1.0, H - 1.0)
    outer.lineTo(cut, H - 1.0)
    outer.lineTo(1.0, H - cut)
    outer.closeSubpath()

    won = not fight.player_ko
    res_col = QColor("#6ee888") if won else QColor("#ea6670")
    res_txt = f"🏆 {tr('victory').upper()}" if won else f"☠ {tr('defeat').upper()}"

    p.save()
    p.setClipPath(outer)
    bg = QLinearGradient(0, 0, W, H)
    bg.setColorAt(0.0, QColor(28, 34, 46, 255))
    bg.setColorAt(0.55, QColor(17, 21, 30, 255))
    bg.setColorAt(1.0, QColor(11, 14, 21, 255))
    p.fillPath(outer, bg)

    # Signature Smash diagonal geometric backdrop planes
    p.setPen(Qt.NoPen)
    for x_frac, width_px, alpha_s, col_s in (
        (0.46, 150.0, 16, QColor("#45c9d8")),
        (0.68, 36.0, 20, QColor("#fae492")),
        (0.82, 110.0, 12, res_col),
    ):
        sl = QPainterPath()
        x0 = W * x_frac
        sl.moveTo(x0, 0.0)
        sl.lineTo(x0 + width_px, 0.0)
        sl.lineTo(x0 + width_px - H * 0.45, H)
        sl.lineTo(x0 - H * 0.45, H)
        sl.closeSubpath()
        p.fillPath(sl, QColor(col_s.red(), col_s.green(), col_s.blue(), alpha_s))

    # Top Smash Ultimate header bar with slanted Victory/Defeat energy slashes
    top_bar = QLinearGradient(0, 0, W, 0)
    top_bar.setColorAt(0.0, QColor(26, 98, 110, 248))
    top_bar.setColorAt(0.45, QColor(22, 46, 58, 246))
    top_bar.setColorAt(1.0, QColor(18, 22, 32, 248))
    p.fillRect(QRectF(0, 0, W, 46), top_bar)
    for x_frac, w_px, col_s in (
        (0.0, 14.0, QColor("#fae492")),
        (0.32, 54.0, QColor(res_col.red(), res_col.green(), res_col.blue(), 42)),
        (0.40, 14.0, QColor(246, 220, 126, 54)),
        (0.74, 62.0, QColor(69, 201, 216, 28)),
    ):
        sl = QPainterPath()
        x0 = W * x_frac
        sl.moveTo(x0, 0.0)
        sl.lineTo(x0 + w_px, 0.0)
        sl.lineTo(x0 + w_px - 24.0, 46.0)
        sl.lineTo(x0 - 24.0, 46.0)
        sl.closeSubpath()
        p.fillPath(sl, col_s)
    rim_top = QLinearGradient(0, 46, W, 46)
    rim_top.setColorAt(0.0, QColor("#fae492"))
    rim_top.setColorAt(0.45, res_col)
    rim_top.setColorAt(1.0, QColor("#45c9d8"))
    p.setPen(QPen(rim_top, 2.0))
    p.drawLine(0, 46, W, 46)

    # Helper for Smash chamfered card panels inside the PNG
    def _draw_smash_panel(r: QRectF, accent_hex: str, cut_px: float = 9.0, slash_w: float = 8.0) -> None:
        cp = QPainterPath()
        cp.moveTo(r.left(), r.top())
        cp.lineTo(r.right() - cut_px, r.top())
        cp.lineTo(r.right(), r.top() + cut_px)
        cp.lineTo(r.right(), r.bottom())
        cp.lineTo(r.left() + cut_px, r.bottom())
        cp.lineTo(r.left(), r.bottom() - cut_px)
        cp.closeSubpath()
        ac = QColor(accent_hex)
        p.save()
        p.setClipPath(cp)
        cbg = QLinearGradient(r.left(), r.top(), r.right(), r.bottom())
        cbg.setColorAt(0.0, QColor(32, 38, 50, 242))
        cbg.setColorAt(0.6, QColor(21, 25, 34, 244))
        cbg.setColorAt(1.0, QColor(14, 18, 25, 248))
        p.fillPath(cp, cbg)
        wash = QLinearGradient(r.left(), r.top(), r.left() + r.width() * 0.55, r.bottom())
        wash.setColorAt(0.0, QColor(ac.red(), ac.green(), ac.blue(), 46))
        wash.setColorAt(1.0, QColor(ac.red(), ac.green(), ac.blue(), 0))
        p.fillPath(cp, wash)
        if slash_w > 0:
            sb = QPainterPath()
            sb.moveTo(r.left(), r.top())
            sb.lineTo(r.left() + slash_w, r.top())
            sb.lineTo(r.left() + max(2.5, slash_w * 0.35), r.bottom())
            sb.lineTo(r.left(), r.bottom())
            sb.closeSubpath()
            p.setPen(Qt.NoPen)
            p.fillPath(sb, ac)
        p.restore()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(ac.red(), ac.green(), ac.blue(), 155), 1.3))
        p.drawPath(cp)

    # --- LEFT HERO PANEL (x=14..220, y=56..390) ---
    hero_rect = QRectF(14, 56, 206, 334)
    hp_path = QPainterPath()
    hcut = 12.0
    hp_path.moveTo(hero_rect.left(), hero_rect.top())
    hp_path.lineTo(hero_rect.right() - hcut, hero_rect.top())
    hp_path.lineTo(hero_rect.right(), hero_rect.top() + hcut)
    hp_path.lineTo(hero_rect.right(), hero_rect.bottom())
    hp_path.lineTo(hero_rect.left() + hcut, hero_rect.bottom())
    hp_path.lineTo(hero_rect.left(), hero_rect.bottom() - hcut)
    hp_path.closeSubpath()
    p.save()
    p.setClipPath(hp_path)
    paint_smash_hero_backdrop(p, hero_rect, acc_c)

    hero_img = load_full_character_art(
        player_breed, player_sex, custom_img, base_dir=base_dir
    )
    if hero_img is not None:
        hpm = pil_to_qpixmap(hero_img)
        if not hpm.isNull():
            sh = hpm.scaled(
                int(hero_rect.width() - 10),
                int(hero_rect.height() - 62),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            hx = int(hero_rect.left() + (hero_rect.width() - sh.width()) / 2)
            hy = int(hero_rect.top() + 8)
            p.drawPixmap(hx, hy, sh)

    # Bottom scrim inside hero frame for player name, class & Victory/Defeat Smash badge
    scrim = QLinearGradient(0, hero_rect.bottom() - 102, 0, hero_rect.bottom())
    scrim.setColorAt(0.0, QColor(12, 15, 22, 0))
    scrim.setColorAt(0.45, QColor(12, 15, 22, 220))
    scrim.setColorAt(1.0, QColor(10, 13, 19, 252))
    p.fillRect(QRectF(hero_rect.left(), hero_rect.bottom() - 102, hero_rect.width(), 102), scrim)

    info = load_class_info(player_breed, lang=get_language())
    cls_name = info["name"] if player_breed is not None else tr("adventurer")
    f_name = QFont("Segoe UI", 14, QFont.Bold)
    p.setFont(f_name)
    p.setPen(QColor("#fff8e4"))
    p.drawText(
        QRectF(hero_rect.left() + 12, hero_rect.bottom() - 68, hero_rect.width() - 24, 24),
        Qt.AlignLeft | Qt.AlignVCenter,
        player_name or tr("adventurer"),
    )
    f_cls = QFont("Segoe UI", 9, QFont.Bold)
    p.setFont(f_cls)
    p.setPen(QColor("#d9cca6"))
    p.drawText(
        QRectF(hero_rect.left() + 12, hero_rect.bottom() - 45, hero_rect.width() - 24, 18),
        Qt.AlignLeft | Qt.AlignVCenter,
        cls_name,
    )

    badge_r = QRectF(hero_rect.left() + 12, hero_rect.bottom() - 25, 110, 19)
    p.setPen(QPen(QColor("#fae492"), 1.2))
    bg_b = QLinearGradient(badge_r.left(), 0, badge_r.right(), 0)
    bg_b.setColorAt(0.0, QColor(res_col.red(), res_col.green(), res_col.blue(), 190))
    bg_b.setColorAt(1.0, QColor(42, 36, 24, 220))
    p.setBrush(bg_b)
    p.drawRoundedRect(badge_r, 4.0, 4.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#fff9e6"))
    p.drawText(badge_r, Qt.AlignCenter, res_txt)
    p.restore()

    hero_trim = QLinearGradient(hero_rect.left(), hero_rect.top(), hero_rect.right(), hero_rect.bottom())
    hero_trim.setColorAt(0.0, QColor("#fae492"))
    hero_trim.setColorAt(0.5, acc_c)
    hero_trim.setColorAt(1.0, res_col)
    p.setPen(QPen(hero_trim, 1.6))
    p.setBrush(Qt.NoBrush)
    p.drawPath(hp_path)

    # --- TOP HEADER BAR CONTENT ---
    dpm = load_dofus_qpixmap(dofus_key, 26)
    if dpm is not None and not dpm.isNull():
        p.drawPixmap(20, 10, dpm)
    dur = fight.duration(None if not fight.active else time.monotonic())
    dps = fight.dps(None if not fight.active else time.monotonic())
    p.setFont(QFont("Segoe UI", 13, QFont.Bold))
    p.setPen(QColor("#fff8e4"))
    loc_enemies = localized_enemy_summary(fight)
    hdr_title = f"#{fight.number} · {loc_enemies}" if fight.number else loc_enemies
    p.drawText(QRectF(54, 7, 505, 32), Qt.AlignLeft | Qt.AlignVCenter, hdr_title)

    p.setFont(QFont("Segoe UI", 9, QFont.Bold))
    p.setPen(QColor("#fae492"))
    p.drawText(
        QRectF(565, 7, 196, 32),
        Qt.AlignRight | Qt.AlignVCenter,
        f"⏱ {fmt_duration(dur)}  ·  {fight.turns} {tr('turns_word')}",
    )

    # --- RIGHT STAGE: 3 GIANT CHAMFERED SMASH KPI SLABS (x=234..764, y=56..128) ---
    single_el = _single_element_or_empty(fight.by_element)
    dmg_col = ELEM_COLORS.get(single_el, "#fae492")
    dmg_sub_txt = _format_elements_compact_text(fight.by_element, fight.damage_dealt)
    kpi_specs = [
        (tr("kpi_dmg_total").upper(), fmt_int(fight.damage_dealt), dmg_sub_txt, dmg_col),
        (tr("kpi_dps").upper(), f"{fmt_int(dps)}/s", f"{fight.hits} hits", "#5cc8f0"),
        (
            tr("kpi_best_hit").upper(),
            fmt_int(fight.best_hit[0]) if fight.best_hit[0] > 0 else "—",
            spell_display_name(fight.best_hit[1])[:20] if fight.best_hit[0] > 0 else "",
            "#fae492",
        ),
    ]
    kw = 170
    for idx, (klbl, kval, ksub, kcol) in enumerate(kpi_specs):
        kr = QRectF(234 + idx * (kw + 10), 56, kw, 72)
        _draw_smash_panel(kr, kcol, cut_px=9.0, slash_w=9.0)

        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.setPen(QColor("#b8c8d4"))
        p.drawText(QRectF(kr.left() + 14, kr.top() + 7, kr.width() - 22, 14), Qt.AlignLeft, klbl)
        p.setFont(QFont("Segoe UI", 17, QFont.Bold))
        p.setPen(QColor(kcol))
        p.drawText(QRectF(kr.left() + 14, kr.top() + 23, kr.width() - 22, 28), Qt.AlignLeft, kval)
        if ksub:
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#d6dee6"))
            p.drawText(QRectF(kr.left() + 14, kr.top() + 52, kr.width() - 22, 15), Qt.AlignLeft, ksub)

    # --- MIDDLE LEFT: TOP 4 SPELLS (x=234..526, y=138..304) ---
    sp_box = QRectF(234, 138, 292, 166)
    _draw_smash_panel(sp_box, "#45c9d8", cut_px=8.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#fae492"))
    p.drawText(QRectF(sp_box.left() + 12, sp_box.top() + 7, sp_box.width() - 20, 16), Qt.AlignLeft, tr("sec_spells").upper())

    top_spells = sorted(
        fight.spells.items(), key=lambda kv: (kv[1].damage, kv[1].uses), reverse=True
    )[:4]
    total_d = max(1, fight.damage_dealt)
    for idx, (sname, sp) in enumerate(top_spells):
        ry = sp_box.top() + 28 + idx * 33
        spm = load_spell_qpixmap(sname, size=22)
        if spm is not None and not spm.isNull():
            p.drawPixmap(int(sp_box.left() + 12), int(ry), spm)
        el = sp.dominant_element()
        ecol = QColor(ELEM_COLORS.get(el, "#e8d189"))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor("#fbf5e6"))
        disp_sn = spell_display_name(sname, lang=get_language())
        if len(disp_sn) > 22:
            disp_sn = disp_sn[:21] + "…"
        p.drawText(QRectF(sp_box.left() + 40, ry - 1, 172, 16), Qt.AlignLeft | Qt.AlignVCenter, disp_sn)
        p.setPen(ecol)
        p.drawText(QRectF(sp_box.right() - 78, ry - 1, 68, 16), Qt.AlignRight | Qt.AlignVCenter, fmt_int(sp.damage))
        frac = min(1.0, sp.damage / total_d)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(12, 16, 22, 230))
        p.drawRoundedRect(QRectF(sp_box.left() + 40, ry + 18, 240, 5.5), 2.5, 2.5)
        bw = max(4.0, 240.0 * frac)
        bg_bar = QLinearGradient(sp_box.left() + 40, 0, sp_box.left() + 40 + bw, 0)
        bg_bar.setColorAt(0.0, ecol)
        bg_bar.setColorAt(1.0, QColor("#fff2c2"))
        p.setBrush(bg_bar)
        p.drawRoundedRect(QRectF(sp_box.left() + 40, ry + 18, bw, 5.5), 2.5, 2.5)

    # --- MIDDLE RIGHT: COMBAT & CONTROL STATS (x=536..764, y=138..304) ---
    st_box = QRectF(536, 138, 228, 166)
    _draw_smash_panel(st_box, "#fae492", cut_px=8.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#fae492"))
    p.drawText(QRectF(st_box.left() + 12, st_box.top() + 7, st_box.width() - 20, 16), Qt.AlignLeft, tr("sec_combat").upper())

    crit_pct = int(round((fight.crits * 100) / fight.casts)) if fight.casts else 0
    stat_rows = [
        (tr("stat_dmg_taken"), fmt_int(fight.damage_taken), "#ea727a"),
        (tr("stat_heals"), fmt_int(fight.healing), "#7ee08f"),
        (tr("stat_armor"), fmt_int(fight.armor), "#56d4c8"),
        (tr("stat_crits"), f"{fight.crits}/{fight.casts} ({crit_pct}%)", "#fae492"),
        (tr("stat_kills"), str(fight.kills), "#fbf5e6"),
    ]
    rem_txt = " ".join(
        f"-{v}{k}"
        for v, k in ((fight.ap_removed, "PA"), (fight.mp_removed, "PM"), (fight.wp_removed, "PW"))
        if v > 0
    )
    if rem_txt:
        stat_rows.append((tr("ctrl_removed_lbl"), rem_txt, "#5cc8f0"))
    for idx, (slbl, sval, scol) in enumerate(stat_rows[:6]):
        ry = st_box.top() + 28 + idx * 22
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#b6c2ce"))
        p.drawText(QRectF(st_box.left() + 12, ry, 120, 18), Qt.AlignLeft | Qt.AlignVCenter, slbl)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(scol))
        p.drawText(QRectF(st_box.right() - 102, ry, 92, 18), Qt.AlignRight | Qt.AlignVCenter, sval)

    # --- BOTTOM STRIP: REWARDS & CONFIRMED DROPS (x=234..764, y=314..390) ---
    bot_box = QRectF(234, 314, 530, 76)
    _draw_smash_panel(bot_box, "#6ee888", cut_px=8.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#8cf09e"))
    rew_hdr = f"+{fmt_compact(fight.xp)} XP  ·  {'+' if fight.kamas >= 0 else ''}{fmt_compact(fight.kamas)} K"
    p.drawText(QRectF(bot_box.left() + 12, bot_box.top() + 7, 250, 16), Qt.AlignLeft, tr("sec_rewards").upper())
    p.setPen(QColor("#fae492"))
    p.drawText(QRectF(bot_box.right() - 250, bot_box.top() + 7, 240, 16), Qt.AlignRight, rew_hdr)

    drop_entries = []
    for dnm, dqty in fight.drops_by_item.items():
        rars = load_item_rarity(dnm)
        rlbl, rcol = format_item_rarity(rars, tr)
        drop_entries.append((-(rars[0] if len(rars) == 1 else 0), dnm, dqty, rlbl, rcol))
    drop_entries.sort()

    if drop_entries:
        dx = bot_box.left() + 12
        dy = bot_box.top() + 30
        for _rk, dnm, dqty, rlbl, rcol in drop_entries[:3]:
            ipm = load_item_qpixmap(dnm, size=20)
            if ipm is not None and not ipm.isNull():
                p.drawPixmap(int(dx), int(dy + 4), ipm)
            disp_d = item_display_name(dnm)
            short_d = disp_d if len(disp_d) <= 18 else disp_d[:17] + "…"
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#fbf5e6"))
            p.drawText(QRectF(dx + 24, dy if rlbl else dy + 6, 144, 15), Qt.AlignLeft, f"{dqty}x {short_d}")
            if rlbl:
                p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                p.setPen(QColor(rcol))
                p.drawText(QRectF(dx + 24, dy + 15, 144, 14), Qt.AlignLeft, rlbl)
            dx += 172
    else:
        el_parts = [
            f"{tr_element(e)} {int(round(v * 100 / total_d))}%"
            for e, v in sorted(fight.by_element.items(), key=lambda kv: -kv[1])[:4]
            if v > 0
        ]
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor("#c4d0da"))
        p.drawText(
            QRectF(bot_box.left() + 12, bot_box.top() + 34, bot_box.width() - 24, 22),
            Qt.AlignLeft | Qt.AlignVCenter,
            "   ·   ".join(el_parts) if el_parts else tr("loot_empty_fight"),
        )

    # --- ENEMIES DEFEATED STRIP (x=234..764, y=398..438) ---
    foes = sorted(fight.enemy_ko_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    foe_box = QRectF(234, 398, 530, 40)
    _draw_smash_panel(foe_box, "#e8d189", cut_px=7.0, slash_w=5.0)
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#fae492"))
    p.drawText(
        QRectF(foe_box.left() + 12, foe_box.top() + 11, 96, 16),
        Qt.AlignLeft | Qt.AlignVCenter,
        tr("metric_enemies").upper(),
    )
    if foes:
        pitch = (foe_box.width() - 114) / 5.0
        fx = foe_box.left() + 110
        fy = foe_box.top() + 5
        shown = foes[:5]
        for ename, ecnt in shown:
            fpm = load_monster_qpixmap(name=ename, size=24)
            if fpm is not None and not fpm.isNull():
                p.drawPixmap(int(fx), int(fy + 2), fpm)
            disp_en = monster_display_name(ename, breed_id=fight.enemy_breeds.get(ename))
            short_en = disp_en if len(disp_en) <= 15 else disp_en[:14] + "…"
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#fbf5e6"))
            p.drawText(
                QRectF(fx + 28, fy + 1, pitch - 30, 13),
                Qt.AlignLeft | Qt.AlignVCenter,
                short_en,
            )
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#fae492"))
            p.drawText(
                QRectF(fx + 28, fy + 14, pitch - 30, 12),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"×{ecnt}",
            )
            fx += pitch
        if len(foes) > 5:
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.setPen(QColor("#9ea8b4"))
            p.drawText(
                QRectF(fx, fy + 9, foe_box.right() - fx - 6, 14),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"+{len(foes) - 5}",
            )
    else:
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor("#8ea0a8"))
        p.drawText(
            QRectF(foe_box.left() + 112, foe_box.top() + 12, foe_box.width() - 120, 16),
            Qt.AlignLeft | Qt.AlignVCenter,
            "—",
        )

    # Footer watermark
    p.setFont(QFont("Segoe UI", 8, QFont.Bold))
    p.setPen(QColor("#8d9aa6"))
    stamp = fight.recorded_at[:16].replace("T", " ") if fight.recorded_at else fight.start_clock
    p.drawText(
        QRectF(20, H - 24, W - 40, 18),
        Qt.AlignLeft | Qt.AlignVCenter,
        "KrosmoLens · 100% Pasivo · Wakfu",
    )
    p.drawText(QRectF(20, H - 24, W - 40, 18), Qt.AlignRight | Qt.AlignVCenter, stamp)
    p.restore()

    # Metallic dual-tone Smash outer frame
    outer_rim = QLinearGradient(0, 0, W, H)
    outer_rim.setColorAt(0.0, QColor("#fae492"))
    outer_rim.setColorAt(0.5, QColor("#45c9d8"))
    outer_rim.setColorAt(1.0, QColor("#fae492"))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(outer_rim, 2.0))
    p.drawPath(outer)
    p.end()
    return pm


def _clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())


class _FitWidthScrollArea(QScrollArea):
    """Scroll area clamping child width to viewport while preserving full comfortable height."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fitting = False
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        if self.viewport() is not None:
            self.viewport().setStyleSheet("background: transparent;")

    def setWidget(self, widget: QWidget) -> None:  # type: ignore[override]
        super().setWidget(widget)
        if widget is not None:
            widget.installEventFilter(self)
        self._fit_child()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_child()

    def eventFilter(self, obj, event) -> bool:
        if (
            not self._fitting
            and obj is self.widget()
            and event.type() == QEvent.LayoutRequest
        ):
            self._fit_child()
        return super().eventFilter(obj, event)

    def _fit_child(self) -> None:
        if self._fitting:
            return
        w = self.widget()
        if w is not None and self.viewport() is not None:
            vw = self.viewport().width()
            if vw > 40:
                self._fitting = True
                try:
                    if w.minimumWidth() != vw or w.maximumWidth() != vw:
                        w.setMinimumWidth(vw)
                        w.setMaximumWidth(vw)
                    lay = w.layout()
                    if lay is not None:
                        lay.activate()
                        h = lay.heightForWidth(vw) if lay.hasHeightForWidth() else lay.sizeHint().height()
                        if h > 0 and w.minimumHeight() != h:
                            w.setMinimumHeight(h)
                finally:
                    self._fitting = False


def _animations_enabled() -> bool:
    return os.environ.get("QT_QPA_PLATFORM", "").lower() != "offscreen"


def get_official_legal_urls(lang: str | None = None) -> dict[str, str]:
    """Return official Ankama & Wakfu legal/CGU URLs localized to ES/EN/FR/PT."""
    lc = (lang or get_language() or "es").lower()
    if lc not in ("es", "en", "fr", "pt"):
        lc = "es"
    ankama_cgu = {
        "es": "https://www.ankama.com/es/cgu",
        "en": "https://www.ankama.com/en/tou",
        "fr": "https://www.ankama.com/fr/cgu",
        "pt": "https://www.ankama.com/en/tou",
    }[lc]
    wakfu_legal = {
        "es": "https://www.wakfu.com/es/mentions-legales",
        "en": "https://www.wakfu.com/en/legal",
        "fr": "https://www.wakfu.com/fr/mentions-legales",
        "pt": "https://www.wakfu.com/en/legal",
    }[lc]
    return {
        "wakfu_cgu": f"https://www.wakfu.com/{lc}/cgu",
        "ankama_cgu": ankama_cgu,
        "wakfu_legal": wakfu_legal,
        "ankama_privacy": "https://account.ankama.com/en/privacy-policy",
        "ankama_takedown": (
            "https://github.com/Vlakolven/KrosmoLens/issues/new"
            "?title=%5BAnkama%20Notice%5D%20Content%20%2F%20Compliance%20Request"
            "&labels=ankama-legal"
        ),
        "ankama_takedown_email": (
            "mailto:vladimirkolven@gmail.com"
            "?subject=KrosmoLens%20-%20Ankama%20Content%20%2F%20Compliance%20Request"
        ),
    }


def open_external_url(url: str) -> bool:
    """Open an official external web URL or local file path safely in the OS default handler."""
    if not url:
        return False
    qurl = QUrl.fromLocalFile(url) if os.path.exists(url) else QUrl(url)
    return bool(QDesktopServices.openUrl(qurl))


class _WakfuCopperBar(QFrame):
    """Smash Ultimate x Wakfu angled metallic ribbon header used across all cards."""

    def __init__(self, parent: QWidget | None = None, height: int = 30) -> None:
        super().__init__(parent)
        self.setFixedHeight(height)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w, h = float(self.width()), float(self.height())
        path = QPainterPath()
        r = 6.0
        path.moveTo(0.0, h)
        path.lineTo(0.0, r)
        path.quadTo(0.0, 0.0, r, 0.0)
        path.lineTo(w - r, 0.0)
        path.quadTo(w, 0.0, w, r)
        path.lineTo(w, h)
        path.closeSubpath()
        p.setClipPath(path)

        # Deep obsidian-bronze Smash ribbon base
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, QColor(74, 64, 46, 246))
        grad.setColorAt(0.32, QColor(44, 40, 36, 246))
        grad.setColorAt(0.75, QColor(28, 33, 42, 246))
        grad.setColorAt(1.0, QColor(21, 25, 33, 248))
        p.fillPath(path, grad)

        # Subtle Smash Ultimate diagonal speed-slash bands
        p.setPen(Qt.NoPen)
        slash1 = QPainterPath()
        slash1.moveTo(w * 0.42, 0.0)
        slash1.lineTo(w * 0.56, 0.0)
        slash1.lineTo(w * 0.56 - h * 0.9, h)
        slash1.lineTo(w * 0.42 - h * 0.9, h)
        slash1.closeSubpath()
        p.fillPath(slash1, QColor(232, 209, 137, 14))

        slash2 = QPainterPath()
        slash2.moveTo(w * 0.62, 0.0)
        slash2.lineTo(w * 0.68, 0.0)
        slash2.lineTo(w * 0.68 - h * 0.9, h)
        slash2.lineTo(w * 0.62 - h * 0.9, h)
        slash2.closeSubpath()
        p.fillPath(slash2, QColor(95, 201, 178, 15))

        # Bold slanted left Wakfu gold accent wedge
        wedge = QPainterPath()
        wedge.moveTo(0.0, 0.0)
        wedge.lineTo(10.5, 0.0)
        wedge.lineTo(4.0, h)
        wedge.lineTo(0.0, h)
        wedge.closeSubpath()
        wg = QLinearGradient(0.0, 0.0, 0.0, h)
        wg.setColorAt(0.0, QColor("#fff4c4"))
        wg.setColorAt(0.45, QColor("#fae492"))
        wg.setColorAt(1.0, QColor("#b88832"))
        p.fillPath(wedge, wg)

        # Signature kxm slanted right champagne-gold tooth
        tooth = QPainterPath()
        tooth.moveTo(w - 6.0, 0.0)
        tooth.lineTo(w, 0.0)
        tooth.lineTo(w, h)
        tooth.lineTo(w - 2.5, h)
        tooth.closeSubpath()
        p.fillPath(tooth, QColor(255, 229, 116, 165))

        # Subtle top specular glint + bold angled gold-cyan bottom trim
        p.setPen(QPen(QColor(255, 250, 226, 62), 1.0))
        p.drawLine(0, 1, self.width(), 1)
        bot_g = QLinearGradient(0.0, h - 1.0, w, h - 1.0)
        bot_g.setColorAt(0.0, QColor(255, 232, 134, 235))
        bot_g.setColorAt(0.45, QColor(232, 209, 137, 150))
        bot_g.setColorAt(1.0, QColor(72, 201, 224, 130))
        p.setPen(QPen(bot_g, 1.6))
        p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)


class _WakfuAnimatedTabBar(QFrame):
    """Horizontal Wakfu Neo-UI tab bar with smooth gliding champagne-gold indicator."""

    def __init__(
        self,
        on_changed: Callable[[int], None],
        compact: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_changed = on_changed
        self._compact = compact
        self._current_idx = 0
        self._buttons: list[QPushButton] = []
        self._keys: list[str] = []
        self._i18n_keys: list[str] = []
        self._ind_x: float = 0.0
        self._ind_w: float = 0.0
        self._ind_ready: bool = False

        self.setObjectName("wakfuTabBar")
        self.setStyleSheet(
            "QFrame#wakfuTabBar { background: rgba(20, 23, 29, 235); "
            "border: 1px solid #353b45; border-radius: 5px; }"
        )
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(3, 3, 3, 4)
        self._lay.setSpacing(2 if compact else 3)

        self._anim_x = QVariantAnimation(self)
        self._anim_x.setDuration(175)
        self._anim_x.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_x.valueChanged.connect(self._on_anim_x)

        self._anim_w = QVariantAnimation(self)
        self._anim_w.setDuration(175)
        self._anim_w.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_w.valueChanged.connect(self._on_anim_w)

    def _on_anim_x(self, val: Any) -> None:
        self._ind_x = float(val)
        self.update()

    def _on_anim_w(self, val: Any) -> None:
        self._ind_w = float(val)
        self.update()

    def add_tab(
        self,
        tab_key: str,
        icon_name: str | None,
        label_key_or_text: str,
    ) -> QPushButton:
        idx = len(self._buttons)
        is_k = has_key(label_key_or_text)
        txt = tr(label_key_or_text) if is_k else label_key_or_text
        btn = QPushButton(txt)
        tip_k = f"tip_{label_key_or_text}" if is_k and has_key(f"tip_{label_key_or_text}") else None
        if is_k or tip_k:
            _bind_i18n(btn, label_key_or_text if is_k else "", tip_key=tip_k)
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(25 if self._compact else 31)
        if icon_name:
            pm = load_game_qpixmap(icon_name, 12 if self._compact else 14, "#efe4c6")
            if pm is not None and not pm.isNull():
                btn.setIcon(QIcon(pm))
                btn.setIconSize(pm.size())
        btn.clicked.connect(lambda _c=False, i=idx: self.set_current(i, animate=True))
        self._buttons.append(btn)
        self._keys.append(tab_key)
        self._i18n_keys.append(label_key_or_text if is_k else "")
        self._lay.addWidget(btn)
        self._apply_btn_styles()
        return btn

    def add_right_widget(self, widget: QWidget) -> None:
        self._lay.addWidget(widget)

    def add_stretch(self) -> None:
        self._lay.addStretch(1)

    def current_index(self) -> int:
        return self._current_idx

    def current_key(self) -> str:
        if 0 <= self._current_idx < len(self._keys):
            return self._keys[self._current_idx]
        return ""

    def index_of_key(self, tab_key: str) -> int:
        try:
            return self._keys.index(tab_key)
        except ValueError:
            return -1

    def button(self, index: int) -> QPushButton:
        return self._buttons[index]

    def set_tab_visible(self, index: int, visible: bool) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setVisible(visible)
            QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def set_tab_text(self, index: int, text: str) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setText(text)
            QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def _apply_btn_styles(self) -> None:
        fs = "9px" if self._compact else "10.5px"
        pad = "2px 5px" if self._compact else "4px 11px"
        for i, btn in enumerate(self._buttons):
            active = i == self._current_idx
            if btn.isChecked() != active:
                btn.setChecked(active)
            btn.setStyleSheet(
                f"QPushButton {{ background: transparent; color: #fff8e2; "
                f"border: none; border-radius: 4px; "
                f"font-size: {fs}; font-weight: bold; letter-spacing: 0.4px; padding: {pad}; }}"
                if active
                else f"QPushButton {{ background: transparent; color: #9ea8b6; "
                f"border: none; border-radius: 4px; "
                f"font-size: {fs}; font-weight: bold; letter-spacing: 0.3px; padding: {pad}; }}"
                "QPushButton:hover { background: rgba(95, 201, 178, 28); color: #f6eed8; }"
            )

    def _snap_indicator(self, animate: bool) -> None:
        if not (0 <= self._current_idx < len(self._buttons)):
            return
        btn = self._buttons[self._current_idx]
        if not btn.isVisible() or btn.width() <= 0:
            return
        tx = float(btn.x())
        tw = float(max(18, btn.width()))
        if (not self._ind_ready) or (not animate) or (not _animations_enabled()) or (not self.isVisible()):
            self._anim_x.stop()
            self._anim_w.stop()
            self._ind_x = tx
            self._ind_w = tw
            self._ind_ready = True
            self.update()
            return
        self._anim_x.stop()
        self._anim_x.setStartValue(self._ind_x)
        self._anim_x.setEndValue(tx)
        self._anim_x.start()
        self._anim_w.stop()
        self._anim_w.setStartValue(self._ind_w)
        self._anim_w.setEndValue(tw)
        self._anim_w.start()

    def set_current(self, index: int, animate: bool = True, emit: bool = True) -> None:
        if not (0 <= index < len(self._buttons)):
            return
        self._current_idx = index
        self._apply_btn_styles()
        self._snap_indicator(animate=animate)
        if emit:
            self._on_changed(index)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._snap_indicator(animate=False)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(0, lambda: self._snap_indicator(animate=False))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self._ind_w <= 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        h = float(self.height())
        skew = 6.0 if not self._compact else 4.0
        x0 = self._ind_x + 2.0
        x1 = self._ind_x + self._ind_w - 2.0
        y0 = 2.5
        y1 = h - 2.5

        # Smash Ultimate slanted parallelogram gliding active plate
        poly = QPainterPath()
        poly.moveTo(x0 + skew, y0)
        poly.lineTo(x1 + skew * 0.35, y0)
        poly.lineTo(x1 - skew * 0.65, y1)
        poly.lineTo(x0, y1)
        poly.closeSubpath()

        fill_g = QLinearGradient(x0, y0, x1, y1)
        fill_g.setColorAt(0.0, QColor(142, 114, 58, 205))
        fill_g.setColorAt(0.52, QColor(74, 88, 76, 185))
        fill_g.setColorAt(1.0, QColor(36, 102, 114, 198))
        p.setPen(QPen(QColor(250, 226, 146, 215), 1.3))
        p.setBrush(fill_g)
        p.drawPath(poly)

        # Crisp kxm top specular hairline + bright angled gold-cyan energy underline
        p.setPen(QPen(QColor(255, 250, 226, 95), 1.0))
        p.drawLine(QPointF(x0 + skew + 3.0, y0 + 1.0), QPointF(x1 + skew * 0.35 - 4.0, y0 + 1.0))
        bar_grad = QLinearGradient(x0, y1, x1, y1)
        bar_grad.setColorAt(0.0, QColor("#ffe574"))
        bar_grad.setColorAt(0.55, QColor("#fff7d2"))
        bar_grad.setColorAt(1.0, QColor("#48c9e0"))
        p.setPen(Qt.NoPen)
        p.setBrush(bar_grad)
        p.drawRoundedRect(QRectF(x0 + 2.0, h - 3.6, max(8.0, (x1 - x0) - 6.0), 2.8), 1.4, 1.4)


class _WakfuAnimatedStack(QStackedWidget):
    """QStackedWidget with crisp 140ms OutCubic opacity reveal (bypassed offscreen)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fade_anim: QVariantAnimation | None = None
        self._fade_widget: QWidget | None = None
        self._fade_eff: QGraphicsOpacityEffect | None = None

    def switch_to(self, index: int, animate: bool = True) -> None:
        if not (0 <= index < self.count()):
            return
        prev = self.currentIndex()
        self._cleanup_fade()
        self.setCurrentIndex(index)
        if prev == index or (not animate) or (not _animations_enabled()) or (not self.isVisible()):
            return
        w = self.currentWidget()
        if w is None:
            return
        eff = QGraphicsOpacityEffect(w)
        eff.setOpacity(0.18)
        w.setGraphicsEffect(eff)
        anim = QVariantAnimation(self)
        anim.setDuration(140)
        anim.setStartValue(0.18)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda v: eff.setOpacity(float(v)) if self._fade_eff is eff else None)
        anim.finished.connect(self._cleanup_fade)
        self._fade_widget = w
        self._fade_eff = eff
        self._fade_anim = anim
        anim.start()

    def _cleanup_fade(self) -> None:
        if self._fade_anim is not None:
            self._fade_anim.stop()
            self._fade_anim = None
        if self._fade_widget is not None:
            self._fade_widget.setGraphicsEffect(None)
            self._fade_widget = None
        self._fade_eff = None


def _make_section_header(
    title: str,
    icon_name: str | None = None,
    icon_tint: str | None = "#e8d189",
) -> QWidget:
    row_w = QWidget()
    row_w.setStyleSheet("background: transparent; border: none;")
    row = QHBoxLayout(row_w)
    row.setContentsMargins(2, 3, 2, 2)
    row.setSpacing(6)

    line_l = QFrame()
    line_l.setFrameShape(QFrame.HLine)
    line_l.setFixedHeight(1)
    line_l.setStyleSheet(
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        "stop:0 rgba(124, 111, 90, 22), stop:1 rgba(212, 188, 128, 145)); border: none;"
    )
    row.addWidget(line_l, 1)

    if icon_name:
        pm = load_game_qpixmap(icon_name, 12, tint=icon_tint)
        if pm is not None and not pm.isNull():
            ico = QLabel()
            ico.setPixmap(pm)
            ico.setFixedSize(12, 12)
            ico.setStyleSheet("background: transparent; border: none;")
            row.addWidget(ico)

    is_key = has_key(title)
    disp = tr(title) if is_key else title
    lbl = QLabel(disp.upper())
    if is_key:
        _bind_i18n(lbl, title, upper=True)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        "color: #e6dac0; font-size: 9px; font-weight: bold; "
        "letter-spacing: 0.7px; background: transparent; border: none;"
    )
    row.addWidget(lbl)

    line_r = QFrame()
    line_r.setFrameShape(QFrame.HLine)
    line_r.setFixedHeight(1)
    line_r.setStyleSheet(
        "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        "stop:0 rgba(212, 188, 128, 145), stop:1 rgba(124, 111, 90, 22)); border: none;"
    )
    row.addWidget(line_r, 1)

    return row_w


def _mini_pill(label: str, value: str, color: str = "#f2ead9") -> str:
    lbl_esc = html.escape(label)
    val_esc = html.escape(value)
    return f'<span style="color:#8fa0a8;">{lbl_esc}</span> <b style="color:{color};">{val_esc}</b>'


def _parse_element_key(elem_key: str) -> tuple[str, str | None]:
    if elem_key.startswith("Luz (") and elem_key.endswith(")"):
        return "Luz", elem_key[5:-1]
    return elem_key, None


def _element_color(elem_key: str) -> str:
    base, _ = _parse_element_key(elem_key)
    return ELEM_COLORS.get(base, "#f2ead9")


def _apply_game_icon(
    btn: QPushButton,
    icon_name: str,
    fallback: str,
    size: int = 12,
    tint: str | None = "#e8f2f4",
) -> None:
    pm = load_game_qpixmap(icon_name, size=size, tint=tint)
    if pm is not None and not pm.isNull():
        btn.setIcon(QIcon(pm))
        btn.setIconSize(pm.size())
        btn.setText("")
    else:
        btn.setIcon(QIcon())
        btn.setText(fallback)


def _inline_icon_html(
    icon_name: str,
    alt: str = "",
    size: int = 12,
    tint: str | None = None,
) -> str:
    uri = game_icon_data_uri(icon_name, size=size, tint=tint)
    if uri:
        alt_attr = f' alt="{html.escape(alt)}"' if alt else ""
        return f'<img src="{uri}" width="{size}" height="{size}"{alt_attr}/>'
    return html.escape(alt)


def _element_badge_html(elem_key: str, compact: bool = False) -> str:
    if not elem_key:
        return ""
    base, sub = _parse_element_key(elem_key)
    ico_name = ELEM_ICON_NAMES.get(base)
    ico = f"{_inline_icon_html(ico_name, size=12)} " if ico_name else ""
    base_disp = tr_element(base)
    if base == "Luz" and sub:
        sub_col = ELEM_COLORS.get(sub, "#e5c86b")
        sub_ico_name = ELEM_ICON_NAMES.get(sub)
        sub_ico = _inline_icon_html(sub_ico_name, size=11) if sub_ico_name else ""
        sub_disp = tr_element(sub)
        if compact:
            return (
                f'{ico}<span style="color:#f2dc7e;">✦{html.escape(base_disp)}</span>'
                f'{sub_ico}<b style="color:{sub_col};">({html.escape(sub_disp)})</b>'
            )
        return (
            f'{ico}<b style="color:#f2dc7e;">✦ {html.escape(base_disp)}</b> '
            f'{sub_ico}<b style="color:{sub_col};">({html.escape(sub_disp)})</b>'
        )
    if base == "Luz":
        return f'{ico}<b style="color:#f2dc7e;">✦ {html.escape(base_disp)}</b>'
    return f'{ico}<b style="color:{_element_color(elem_key)};">{html.escape(tr_element(elem_key))}</b>'


def _format_damage_html(
    amount_txt: str, elem_key: str, show_light_badge: bool = True
) -> str:
    base, sub = _parse_element_key(elem_key)
    col = _element_color(elem_key) if elem_key else "#f2ead9"
    base_disp = tr_element(base)
    if base == "Luz" and sub and show_light_badge:
        sub_col = ELEM_COLORS.get(sub, "#e5c86b")
        luz_ico = _inline_icon_html("elem_luz", size=11)
        sub_ico_name = ELEM_ICON_NAMES.get(sub)
        sub_ico = _inline_icon_html(sub_ico_name, size=11) if sub_ico_name else ""
        luz_pfx = f"{luz_ico} " if luz_ico else ""
        return (
            f'<b style="color:#f2dc7e;">{html.escape(amount_txt)}</b> '
            f'{luz_pfx}<span style="color:#f2dc7e;font-size:9px;">✦{html.escape(base_disp)}</span>'
            f'{sub_ico}<b style="color:{sub_col};font-size:9px;">({html.escape(tr_element(sub))})</b>'
        )
    if base == "Luz" and show_light_badge:
        luz_ico = _inline_icon_html("elem_luz", size=11)
        luz_pfx = f"{luz_ico} " if luz_ico else ""
        return (
            f'<b style="color:#f2dc7e;">{html.escape(amount_txt)}</b> '
            f'{luz_pfx}<span style="color:#f2dc7e;font-size:9px;">✦{html.escape(base_disp)}</span>'
        )
    return f'<b style="color:{col};">{html.escape(amount_txt)}</b>'


class _SmashKpiTile(QFrame):
    """Smash Bros. Ultimate x Wakfu slanted stat slab with hover diagonal glint animation."""

    def __init__(self, accent_color: str) -> None:
        super().__init__()
        self._accent = QColor(accent_color)
        self._hover_t: float = 0.0
        self._sheen_t: float = -1.0
        self.setProperty("hud_role", "kpi")
        self.setProperty("kpi_accent", accent_color)
        self.setAttribute(Qt.WA_Hover, True)
        self.setStyleSheet("background: transparent; border: none;")

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

        self._sheen_anim = QVariantAnimation(self)
        self._sheen_anim.setDuration(380)
        self._sheen_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._sheen_anim.valueChanged.connect(self._on_sheen_val)

    def _on_hover_val(self, val: Any) -> None:
        self._hover_t = float(val)
        self.update()

    def _on_sheen_val(self, val: Any) -> None:
        self._sheen_t = float(val)
        self.update()

    def enterEvent(self, event) -> None:
        if _animations_enabled():
            self._hover_anim.stop()
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(1.0)
            self._hover_anim.start()
            self._sheen_anim.stop()
            self._sheen_anim.setStartValue(0.0)
            self._sheen_anim.setEndValue(1.0)
            self._sheen_anim.start()
        else:
            self._hover_t = 1.0
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if _animations_enabled():
            self._hover_anim.stop()
            self._hover_anim.setStartValue(self._hover_t)
            self._hover_anim.setEndValue(0.0)
            self._hover_anim.start()
        else:
            self._hover_t = 0.0
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w < 12 or h < 12:
            return
        cut = 9.0
        rect = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        # Chamfered Brawl/Ultimate card silhouette (angled top-right & bottom-left cuts)
        path = QPainterPath()
        path.moveTo(rect.left(), rect.top())
        path.lineTo(rect.right() - cut, rect.top())
        path.lineTo(rect.right(), rect.top() + cut)
        path.lineTo(rect.right(), rect.bottom())
        path.lineTo(rect.left() + cut, rect.bottom())
        path.lineTo(rect.left(), rect.bottom() - cut)
        path.closeSubpath()

        p.save()
        p.setClipPath(path)

        bg = QLinearGradient(0.0, 0.0, w, h)
        bg.setColorAt(0.0, QColor(34, 40, 54, 246))
        bg.setColorAt(0.55, QColor(19, 23, 33, 248))
        bg.setColorAt(1.0, QColor(24, 24, 36, 250))
        p.fillPath(path, bg)

        # Diagonal colored accent wash + faint kxm speed-slash bands
        wash = QLinearGradient(0.0, 0.0, w * 0.72, h * 0.45)
        a_wash = int(round(52 + 38 * self._hover_t))
        wash.setColorAt(0.0, QColor(self._accent.red(), self._accent.green(), self._accent.blue(), a_wash))
        wash.setColorAt(1.0, QColor(self._accent.red(), self._accent.green(), self._accent.blue(), 0))
        p.fillPath(path, wash)

        p.setPen(Qt.NoPen)
        for x_frac, width_frac, col_a in ((0.52, 0.14, 15), (0.72, 0.07, 13)):
            sl = QPainterPath()
            sl.moveTo(w * x_frac, 0.0)
            sl.lineTo(w * (x_frac + width_frac), 0.0)
            sl.lineTo(w * (x_frac + width_frac) - h * 0.45, h)
            sl.lineTo(w * x_frac - h * 0.45, h)
            sl.closeSubpath()
            p.fillPath(sl, QColor(255, 242, 196, col_a))

        # Bold slanted left metallic Smash accent blade
        stripe = QPainterPath()
        stripe.moveTo(rect.left(), rect.top())
        stripe.lineTo(rect.left() + 9.5, rect.top())
        stripe.lineTo(rect.left() + 3.5, rect.bottom())
        stripe.lineTo(rect.left(), rect.bottom())
        stripe.closeSubpath()
        bg_b = QLinearGradient(0.0, rect.top(), 0.0, rect.bottom())
        bg_b.setColorAt(0.0, QColor("#fff7d6"))
        bg_b.setColorAt(0.35, self._accent)
        bg_b.setColorAt(1.0, self._accent.darker(145))
        p.fillPath(stripe, bg_b)

        # Signature kxm right champagne-gold tooth
        tooth = QPainterPath()
        tooth.moveTo(rect.right() - 5.5, rect.top() + cut)
        tooth.lineTo(rect.right(), rect.top() + cut)
        tooth.lineTo(rect.right(), rect.bottom())
        tooth.lineTo(rect.right() - 2.2, rect.bottom())
        tooth.closeSubpath()
        p.fillPath(tooth, QColor(255, 229, 116, int(145 + 75 * self._hover_t)))

        # Crisp top specular hairline
        p.setPen(QPen(QColor(255, 250, 226, 56), 1.0))
        p.drawLine(QPointF(rect.left() + 10.0, rect.top() + 1.0), QPointF(rect.right() - cut, rect.top() + 1.0))

        # Animated diagonal hover sheen sweep
        if 0.0 <= self._sheen_t < 1.0:
            sx = -40.0 + (w + 80.0) * self._sheen_t
            sh = QLinearGradient(sx - 24.0, 0.0, sx + 24.0, h)
            sh.setColorAt(0.0, QColor(255, 255, 255, 0))
            sh.setColorAt(0.5, QColor(255, 246, 214, 62))
            sh.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(rect, sh)
        p.restore()

        # Dual-tone metallic border (accent -> champagne gold) brightening on hover
        b_grad = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        b_grad.setColorAt(
            0.0,
            QColor(self._accent.red(), self._accent.green(), self._accent.blue(), int(round(145 + 100 * self._hover_t))),
        )
        b_grad.setColorAt(1.0, QColor(255, 229, 116, int(round(105 + 115 * self._hover_t))))
        p.setPen(QPen(b_grad, 1.45 if self._hover_t > 0.2 else 1.2))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


def _make_kpi_tile(
    title: str,
    accent_color: str,
    icon_name: str | None = None,
    icon_tint: str | None = None,
) -> tuple[QFrame, QLabel, QLabel]:
    tile = _SmashKpiTile(accent_color)
    vbox = QVBoxLayout(tile)
    vbox.setContentsMargins(16, 8, 12, 8)
    vbox.setSpacing(3)

    hdr_row = QHBoxLayout()
    hdr_row.setContentsMargins(0, 0, 0, 0)
    hdr_row.setSpacing(5)
    hdr_row.addStretch()
    if icon_name:
        pm = load_game_qpixmap(icon_name, 14, tint=icon_tint or accent_color)
        if pm is not None and not pm.isNull():
            ico_lbl = QLabel()
            ico_lbl.setPixmap(pm)
            ico_lbl.setFixedSize(14, 14)
            ico_lbl.setStyleSheet("background: transparent; border: none;")
            hdr_row.addWidget(ico_lbl)
    is_key = has_key(title)
    top_lbl = QLabel((tr(title) if is_key else title).upper())
    if is_key:
        _bind_i18n(top_lbl, title, upper=True)
    top_lbl.setAlignment(Qt.AlignCenter)
    top_lbl.setStyleSheet(
        "color: #becad4; font-size: 9.5px; font-weight: bold; letter-spacing: 0.7px; "
        "background: transparent; border: none;"
    )
    hdr_row.addWidget(top_lbl)
    hdr_row.addStretch()

    val_lbl = QLabel("—")
    val_lbl.setAlignment(Qt.AlignCenter)
    val_lbl.setTextFormat(Qt.RichText)
    val_lbl.setStyleSheet(
        "color: #fff8e6; font-size: 22px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    sub_lbl = QLabel("")
    sub_lbl.setAlignment(Qt.AlignCenter)
    sub_lbl.setTextFormat(Qt.RichText)
    sub_lbl.setStyleSheet(
        "color: #b4c4ce; font-size: 10px; font-weight: bold; background: transparent; border: none;"
    )
    vbox.addLayout(hdr_row)
    vbox.addWidget(val_lbl)
    vbox.addWidget(sub_lbl)
    return tile, val_lbl, sub_lbl


def _make_stat_pair(
    grid: QGridLayout,
    row: int,
    col_pair: int,
    label_text: str,
    val_color: str = "#f2ead9",
    span_value: bool = False,
    font_px: int = 10,
    icon_name: str | None = None,
    icon_tint: str | None = None,
) -> QLabel:
    base_col = col_pair * 2
    pm = load_game_qpixmap(icon_name, 12, tint=icon_tint) if icon_name else None
    is_key = has_key(label_text)
    disp_label = tr(label_text) if is_key else label_text
    if pm is not None and not pm.isNull():
        key_w = QWidget()
        key_w.setStyleSheet("background: transparent; border: none;")
        kh = QHBoxLayout(key_w)
        kh.setContentsMargins(0, 0, 0, 0)
        kh.setSpacing(4)
        ico_lbl = QLabel()
        ico_lbl.setPixmap(pm)
        ico_lbl.setFixedSize(12, 12)
        ico_lbl.setStyleSheet("background: transparent; border: none;")
        lbl_txt = QLabel(disp_label)
        if is_key:
            _bind_i18n(lbl_txt, label_text)
        lbl_txt.setMinimumWidth(0)
        lbl_txt.setStyleSheet(
            "color: #8fa0a8; font-size: 10px; background: transparent; border: none;"
        )
        kh.addWidget(ico_lbl)
        kh.addWidget(lbl_txt, 1)
        grid.addWidget(key_w, row, base_col)
    else:
        key_lbl = QLabel(disp_label)
        if is_key:
            _bind_i18n(key_lbl, label_text)
        key_lbl.setMinimumWidth(0)
        key_lbl.setStyleSheet(
            "color: #8fa0a8; font-size: 10px; background: transparent; border: none;"
        )
        grid.addWidget(key_lbl, row, base_col)

    val_lbl = QLabel("—")
    val_lbl.setMinimumWidth(0)
    val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
    val_lbl.setStyleSheet(
        f"color: {val_color}; font-size: {font_px}px; font-weight: bold; "
        "background: transparent; border: none;"
    )
    grid.addWidget(val_lbl, row, base_col + 1, 1, 3 if span_value else 1)
    return val_lbl


def _single_element_or_empty(by_element: dict[str, int]) -> str:
    """Return the element key only if 100% of damage came from one element."""
    pos = [k for k, v in by_element.items() if v > 0]
    return pos[0] if len(pos) == 1 else ""


def _render_elements_compact_html(
    by_element: dict[str, int], total_damage: int, max_items: int = 3
) -> str:
    """Compact multi-element breakdown for Total Damage KPIs (never reduces multi-element damage to one)."""
    entries = [
        (elem, dmg)
        for elem, dmg in sorted(by_element.items(), key=lambda kv: kv[1], reverse=True)
        if dmg > 0
    ]
    if not entries:
        return ""
    if len(entries) == 1:
        return _element_badge_html(entries[0][0], compact=True)
    parts: list[str] = []
    for elem, dmg in entries[:max_items]:
        pct = int(round((dmg * 100) / total_damage)) if total_damage > 0 else 0
        parts.append(f'{_element_badge_html(elem, compact=True)} <span style="color:#9eb0ba;">{pct}%</span>')
    if len(entries) > max_items:
        parts.append(f'<span style="color:#8fa0a8;">+{len(entries) - max_items}</span>')
    return '<span style="color:#586770;"> · </span>'.join(parts)


def _format_elements_compact_text(
    by_element: dict[str, int], total_damage: int, max_items: int = 3
) -> str:
    """Plain-text element breakdown for the Discord Fight PNG KPI subtitle."""
    entries = [
        (elem, dmg)
        for elem, dmg in sorted(by_element.items(), key=lambda kv: kv[1], reverse=True)
        if dmg > 0
    ]
    if not entries:
        return ""
    if len(entries) == 1:
        return tr_element(entries[0][0])
    parts: list[str] = []
    for elem, dmg in entries[:max_items]:
        pct = int(round((dmg * 100) / total_damage)) if total_damage > 0 else 0
        base, sub = _parse_element_key(elem)
        short = tr_element(sub if (base == "Luz" and sub) else base)[:3]
        parts.append(f"{short} {pct}%")
    return " · ".join(parts)


def _turn_casts_by_spell(turn: Any) -> dict[str, list[Any]]:
    """Group individual per-turn casts by spell name, preserving cast order."""
    grouped: dict[str, list[Any]] = {}
    for tc in getattr(turn, "cast_list", None) or ():
        grouped.setdefault(tc.spell, []).append(tc)
    return grouped


def _format_turn_casts_html(casts: list[Any], fallback_elem: str = "") -> str:
    """Format individual cast damages for a spell cast multiple times in one turn."""
    if len(casts) <= 1:
        return ""
    chips: list[str] = []
    for tc in casts:
        el = _single_element_or_empty(tc.by_element) if getattr(tc, "by_element", None) else ""
        if not el:
            el = tc.dominant_element() if hasattr(tc, "dominant_element") else fallback_elem
        col = _element_color(el) if el else "#f2ead9"
        crit_pfx = '<span style="color:#f5d378;">★</span>' if getattr(tc, "is_crit", False) else ""
        if tc.damage > 0:
            chips.append(f'{crit_pfx}<b style="color:{col};">{fmt_int(tc.damage)}</b>')
        else:
            chips.append(f'{crit_pfx}<span style="color:#788c94;">—</span>')
    return '<span style="color:#586770;"> · </span>'.join(chips)


def _render_elements_html(by_element: dict[str, int], total_damage: int) -> str:
    entries = [
        (elem, dmg)
        for elem, dmg in sorted(by_element.items(), key=lambda kv: kv[1], reverse=True)
        if dmg > 0
    ]
    if not entries:
        return f'<span style="color:#76868f;">{html.escape(tr("no_elements"))}</span>'
    parts: list[str] = []
    for elem, dmg in entries:
        col = _element_color(elem)
        pct = int(round((dmg * 100) / total_damage)) if total_damage > 0 else 0
        parts.append(
            f'{_element_badge_html(elem)} '
            f'<span style="color:{col};">{fmt_compact(dmg)}</span> '
            f'<span style="color:#8fa0a8;">({pct}%)</span>'
        )
    return '<span style="color:#586770;"> · </span>'.join(parts)


class _SpellTipPopup(QWidget):
    """Borderless rich hover card for spell rows: icon, official description and measured stats."""

    _instance: "_SpellTipPopup | None" = None
    _filter: "_SpellTipFilter | None" = None

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setObjectName("spellTipPopup")
        self.setStyleSheet(
            "QWidget#spellTipPopup { background: rgba(15, 19, 26, 250); "
            "border: 1px solid #6b5f45; border-radius: 8px; }"
        )
        self._body = QLabel()
        self._body.setWordWrap(True)
        self._body.setTextFormat(Qt.RichText)
        self._body.setStyleSheet(
            "QLabel { background: transparent; border: none; color: #e8e2d2; font-size: 10px; }"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 9)
        lay.setSpacing(5)
        lay.addWidget(self._body)
        self.hide()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 8.0, 8.0)
        p.fillPath(path, QColor(15, 19, 26, 250))
        p.setPen(QPen(QColor("#6b5f45"), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        super().paintEvent(event)

    @classmethod
    def shared(cls) -> "_SpellTipPopup":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def show_for(self, anchor: QWidget, payload: dict[str, Any]) -> None:
        name = str(payload.get("name", ""))
        desc = str(payload.get("desc", ""))
        stats_html = str(payload.get("stats_html", ""))
        elem_col = str(payload.get("elem_col", "#e8d189"))
        icon_pm = load_spell_qpixmap(name, 40)
        icon_uri = ""
        if icon_pm is not None and not icon_pm.isNull():
            import base64

            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            icon_pm.toImage().save(buf, "PNG")
            buf.close()
            icon_uri = "data:image/png;base64," + base64.b64encode(bytes(buf.data())).decode()
        icon_html = (
            f'<img src="{icon_uri}" width="40" height="40"/><br/>' if icon_uri else ""
        )
        desc_html = (
            f'<div style="color:#aab6bd; font-size:9.5px; margin-top:2px;">{html.escape(desc)}</div>'
            if desc
            else ""
        )
        self._body.setText(
            f'<div style="text-align:center;">{icon_html}'
            f'<b style="color:#f2dc7e; font-size:11px;">{html.escape(name)}</b></div>'
            f'{desc_html}'
            f'<div style="color:{elem_col}; font-size:9px; margin-top:3px;">{stats_html}</div>'
        )
        self.adjustSize()
        self.setFixedWidth(300)
        self.adjustSize()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        screen = QApplication.screenAt(anchor.mapToGlobal(anchor.rect().center()))
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            if pos.x() + self.width() > geo.right():
                pos.setX(max(geo.left(), anchor.mapToGlobal(QPoint(0, 0)).x() - self.width() + anchor.width()))
            if pos.y() + self.height() > geo.bottom():
                pos.setY(anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 6)
            pos.setX(max(geo.left() + 4, min(pos.x(), geo.right() - self.width() - 4)))
            pos.setY(max(geo.top() + 4, min(pos.y(), geo.bottom() - self.height() - 4)))
        self.move(pos)
        if not self.isVisible():
            self.show()
        self.raise_()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)


class _SpellTipRow(QWidget):
    """Spell table row with kxm proportional damage backdrop + artistic tooltip card on hover."""

    def __init__(
        self,
        payload: dict[str, Any],
        parent: QWidget | None = None,
        dmg_ratio: float = 0.0,
        accent_hex: str = "#f2ead9",
    ) -> None:
        super().__init__(parent)
        self._tip_payload = payload
        self._dmg_ratio = max(0.0, min(1.0, float(dmg_ratio)))
        self._accent_col = QColor(accent_hex or "#f2ead9")
        self._hovered = False
        self.setCursor(Qt.WhatsThisCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)
        _SpellTipPopup.shared().show_for(self, self._tip_payload)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)
        _SpellTipPopup.shared().hide()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if w < 12 or h < 12:
            return
        cut = 6.0
        r = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        path = QPainterPath()
        path.moveTo(r.left(), r.top())
        path.lineTo(r.right() - cut, r.top())
        path.lineTo(r.right(), r.top() + cut)
        path.lineTo(r.right(), r.bottom())
        path.lineTo(r.left() + cut, r.bottom())
        path.lineTo(r.left(), r.bottom() - cut)
        path.closeSubpath()

        p.save()
        p.setClipPath(path)
        bg = QLinearGradient(0.0, 0.0, w, h)
        bg.setColorAt(0.0, QColor(32, 38, 50, 232) if self._hovered else QColor(24, 29, 39, 224))
        bg.setColorAt(1.0, QColor(18, 22, 30, 238) if self._hovered else QColor(15, 19, 26, 232))
        p.fillPath(path, bg)

        # Proportional elemental damage wash across row width
        if self._dmg_ratio > 0.005:
            fw = max(12.0, (w - 8.0) * self._dmg_ratio)
            fill_g = QLinearGradient(6.0, 0.0, 6.0 + fw, 0.0)
            fill_g.setColorAt(0.0, QColor(self._accent_col.red(), self._accent_col.green(), self._accent_col.blue(), 46))
            fill_g.setColorAt(0.8, QColor(self._accent_col.red(), self._accent_col.green(), self._accent_col.blue(), 22))
            fill_g.setColorAt(1.0, QColor(self._accent_col.red(), self._accent_col.green(), self._accent_col.blue(), 0))
            p.fillRect(QRectF(6.0, 0.0, fw, h), fill_g)

        # Slanted kxm elemental left blade
        blade = QPainterPath()
        blade.moveTo(r.left(), r.top())
        blade.lineTo(r.left() + 6.5, r.top())
        blade.lineTo(r.left() + 2.5, r.bottom())
        blade.lineTo(r.left(), r.bottom())
        blade.closeSubpath()
        p.fillPath(blade, self._accent_col)
        p.restore()

        b_col = QColor(246, 220, 126, 170) if self._hovered else QColor(68, 78, 94, 145)
        p.setPen(QPen(b_col, 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


def _seal_spell_row(row_w: QWidget) -> None:
    """Make row children mouse-transparent so hover enter/leave reach the row."""
    for ch in row_w.findChildren(QWidget):
        ch.setAttribute(Qt.WA_TransparentForMouseEvents, True)


def _create_spell_table_widget(
    scroll_min_height: int = 86,
) -> tuple[QWidget, QVBoxLayout]:
    container = QFrame()
    container.setStyleSheet(_PANEL_QSS)
    container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    outer = QVBoxLayout(container)
    outer.setContentsMargins(8, 7, 8, 7)
    outer.setSpacing(5)

    hdr = QHBoxLayout()
    hdr.setContentsMargins(6, 0, 8, 2)
    hdr.setSpacing(4)
    hdr_css = (
        "color: #93a6b2; font-size: 9px; font-weight: bold; letter-spacing: 0.3px; "
        "background: transparent; border: none;"
    )
    for text, width, align in (
        ("col_spell", 0, Qt.AlignLeft),
        ("col_uses", 30, Qt.AlignRight),
        ("col_crit", 30, Qt.AlignRight),
        ("col_dmg", 58, Qt.AlignRight),
        ("%", 34, Qt.AlignRight),
    ):
        is_key = has_key(text)
        lbl = QLabel((tr(text) if is_key else text).upper())
        if is_key:
            _bind_i18n(lbl, text, upper=True)
        lbl.setStyleSheet(hdr_css)
        lbl.setAlignment(align | Qt.AlignVCenter)
        if width:
            lbl.setFixedWidth(width)
            hdr.addWidget(lbl)
        else:
            lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            hdr.addWidget(lbl, 1)
    outer.addLayout(hdr)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setMinimumHeight(scroll_min_height)
    scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    scroll.setStyleSheet(_SCROLLBAR_QSS)

    inner = QWidget()
    rows_layout = QVBoxLayout(inner)
    rows_layout.setContentsMargins(0, 0, 3, 0)
    rows_layout.setSpacing(6)
    rows_layout.addStretch()
    scroll.setWidget(inner)
    outer.addWidget(scroll, 1)
    return container, rows_layout


def _populate_spell_table(
    rows_layout: QVBoxLayout,
    spells: dict[str, SpellStats],
    total_damage: int,
    breed_id: int | None = None,
) -> None:
    _clear_layout(rows_layout)
    if not spells:
        empty = QLabel(tr("no_dmg_spells"))
        empty.setStyleSheet(
            "color: #76868f; font-size: 10px; background: transparent; border: none;"
        )
        empty.setAlignment(Qt.AlignCenter)
        rows_layout.addWidget(empty)
        rows_layout.addStretch()
        return

    ordered = sorted(
        spells.items(),
        key=lambda kv: (kv[1].damage, kv[1].uses, kv[1].hits),
        reverse=True,
    )
    max_dmg = max((sp.damage for _, sp in ordered), default=0)

    for name, sp in ordered:
        dom = sp.dominant_element()
        base_elem, sub_elem = _parse_element_key(dom)
        dmg_col = _element_color(dom) if (sp.damage > 0 and dom) else "#f2ead9"

        disp_name = spell_display_name(name, lang=get_language())
        sp_desc = spell_description(
            disp_name, lang=get_language(), breed_id=breed_id
        )
        stat_bits = [
            f"{tr('col_uses')}: {sp.uses}",
            f"{tr('col_crit')}: {sp.crits}",
            f"{tr('kpi_best_hit')}: {fmt_int(sp.max_hit)}",
            f"{tr('col_dmg')}: {fmt_int(sp.damage)}",
        ]
        if sp.by_element:
            stat_bits.append(
                " · ".join(
                    f"{tr_element(ek)} {fmt_int(ev)}"
                    for ek, ev in sorted(
                        sp.by_element.items(), key=lambda kv: kv[1], reverse=True
                    )
                    if ev > 0
                )
            )
        dmg_ratio = (float(sp.damage) / float(max_dmg)) if (max_dmg > 0 and sp.damage > 0) else 0.0
        row_w = _SpellTipRow(
            {
                "name": disp_name,
                "desc": sp_desc,
                "stats_html": html.escape("  ·  ".join(stat_bits)),
                "elem_col": dmg_col,
            },
            dmg_ratio=dmg_ratio,
            accent_hex=dmg_col,
        )
        row_w.setMinimumHeight(40)
        row_w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row_w.setStyleSheet("background: transparent; border: none;")
        avg_dmg = sp.avg_damage()
        elem_tip = (
            " · ".join(
                f"{tr_element(ek)} {fmt_int(ev)}"
                for ek, ev in sorted(
                    sp.by_element.items(), key=lambda kv: kv[1], reverse=True
                )
                if ev > 0
            )
            if sp.by_element
            else tr("no_dmg_lbl")
        )
        vbox = QVBoxLayout(row_w)
        vbox.setContentsMargins(7, 5, 7, 5)
        vbox.setSpacing(4)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(4)

        sp_pm = load_spell_qpixmap(disp_name, 22)
        if sp_pm is not None:
            icon_lbl = QLabel()
            icon_lbl.setFixedSize(22, 22)
            icon_lbl.setPixmap(sp_pm)
            icon_lbl.setStyleSheet("background: transparent; border: none;")
            top.addWidget(icon_lbl)

        name_html = f'<b style="color:#f5efe0;">{html.escape(disp_name)}</b>'
        if base_elem == "Luz" and sub_elem:
            sub_col = ELEM_COLORS.get(sub_elem, "#e5c86b")
            name_html += (
                f' <span style="color:#f2dc7e;font-size:9.5px;">✦Luz</span>'
                f'<b style="color:{sub_col};font-size:9.5px;">({html.escape(sub_elem)})</b>'
            )
        elif base_elem == "Luz":
            name_html += ' <span style="color:#f2dc7e;font-size:9.5px;">✦Luz</span>'

        name_lbl = QLabel(name_html)
        name_lbl.setTextFormat(Qt.RichText)
        name_lbl.setMinimumHeight(18)
        name_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        name_lbl.setStyleSheet(
            "color: #f5efe0; font-size: 11px; background: transparent; border: none;"
        )
        top.addWidget(name_lbl, 1)

        uses_txt = f"×{sp.uses}" if sp.uses > 0 else "—"
        crit_txt = f"★{sp.crits}" if sp.crits > 0 else ("0" if sp.uses > 0 else "—")
        dmg_txt = fmt_int(sp.damage) if sp.damage > 0 else "—"
        pct_val = (
            int(round((sp.damage * 100) / total_damage))
            if (total_damage > 0 and sp.damage > 0)
            else 0
        )
        pct_txt = f"{pct_val}%" if sp.damage > 0 else "—"

        for txt, width, color, fsz, is_b in (
            (uses_txt, 30, "#b8c7d0", "10px", True),
            (crit_txt, 30, "#f6dc7e" if sp.crits > 0 else "#6e7d85", "10px", sp.crits > 0),
            (dmg_txt, 58, dmg_col if sp.damage > 0 else "#6e7d85", "12px", sp.damage > 0),
            (pct_txt, 34, "#66c8e8" if sp.damage > 0 else "#6e7d85", "10px", sp.damage > 0),
        ):
            val = QLabel(txt)
            val.setFixedWidth(width)
            val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            val.setStyleSheet(
                f"color: {color}; font-size: {fsz}; font-weight: {'bold' if is_b else 'normal'}; "
                "background: transparent; border: none;"
            )
            top.addWidget(val)

        vbox.addLayout(top)

        bar = QProgressBar()
        bar.setTextVisible(False)
        bar.setFixedHeight(5)
        bar.setRange(0, max(1, max_dmg))
        bar.setValue(sp.damage if max_dmg > 0 else 0)
        if base_elem == "Luz" and sub_elem:
            sub_col = ELEM_COLORS.get(sub_elem, "#e5c86b")
            chunk_bg = (
                f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f2dc7e, stop:1 {sub_col})"
            )
        elif sp.damage > 0 and dom:
            chunk_bg = f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {dmg_col}, stop:1 #fff2c2)"
        else:
            chunk_bg = "#2ca8b8"
        bar.setStyleSheet(
            "QProgressBar { background: rgba(12, 16, 22, 230); border: none; border-radius: 2px; }"
            f"QProgressBar::chunk {{ background: {chunk_bg}; border-radius: 2px; }}"
        )
        vbox.addWidget(bar)
        _seal_spell_row(row_w)
        rows_layout.addWidget(row_w)

    rows_layout.addStretch()


def _choose_custom_image_path(
    parent: QWidget,
    base_dir: Path,
    title: str = "Seleccionar imagen",
) -> str | None:
    """Open file picker and return path normalized relative to base_dir when inside it."""
    path, _ = QFileDialog.getOpenFileName(
        parent,
        title,
        str(base_dir),
        tr("file_filter_images"),
    )
    if not path:
        return None
    p = Path(path)
    try:
        return str(p.resolve().relative_to(base_dir.resolve())).replace("\\", "/")
    except ValueError:
        return str(p)


def _get_player_art_prefs(
    cfg: dict[str, Any],
    player_name: str | None,
    fallback_sex: int = 0,
) -> tuple[str, int, str]:
    """Return (player_key, effective_sex, custom_image_path)."""
    key = player_name or "default"
    art_map = cfg.get("character_art", {})
    entry = art_map.get(key) if isinstance(art_map, dict) else {}
    if not isinstance(entry, dict):
        entry = {}
    eff_sex = int(entry["sex"]) if "sex" in entry else int(fallback_sex)
    return key, eff_sex, str(entry.get("custom_image", ""))


def _save_player_art_pref(
    cfg: dict[str, Any],
    cfg_path: Path,
    player_key: str,
    **updates: Any,
) -> None:
    """Persist per-character sex or custom artwork override in config.json."""
    art_map = cfg.setdefault("character_art", {})
    entry = dict(art_map.get(player_key, {}))
    entry.update(updates)
    art_map[player_key] = entry
    save_config(cfg_path, cfg)


def snap_widget_position(
    moving_size: tuple[int, int],
    proposed_pos: QPoint,
    sibling_rects: list[QRect],
    screen_rect: QRect | None = None,
    threshold: int = 12,
    gap: int = 6,
) -> QPoint:
    """Magnetically snap proposed top-left position to sibling widgets and screen edges."""
    w = max(1, int(moving_size[0]))
    h = max(1, int(moving_size[1]))
    px, py = proposed_pos.x(), proposed_pos.y()

    cand_x: list[int] = []
    cand_y: list[int] = []
    if screen_rect is not None and screen_rect.isValid():
        cand_x.extend((screen_rect.x() + 8, screen_rect.x() + screen_rect.width() - w - 8))
        cand_y.extend((screen_rect.y() + 8, screen_rect.y() + screen_rect.height() - h - 8))

    for sb in sibling_rects:
        if not sb.isValid():
            continue
        sx, sy, sw, sh = sb.x(), sb.y(), sb.width(), sb.height()
        cand_x.extend((sx + sw + gap, sx - w - gap, sx, sx + sw - w))
        cand_y.extend((sy + sh + gap, sy - h - gap, sy, sy + sh - h))

    best_x = min(cand_x, key=lambda cx: abs(cx - px)) if cand_x else px
    best_y = min(cand_y, key=lambda cy: abs(cy - py)) if cand_y else py
    out_x = best_x if abs(best_x - px) <= threshold else px
    out_y = best_y if abs(best_y - py) <= threshold else py
    return QPoint(out_x, out_y)


def player_label(cfg: dict[str, Any], name: str | None) -> str:
    """Display label for the local character, honoring the hide-name privacy option."""
    if name and cfg.get("hide_player_name"):
        return tr("adventurer")
    return name or ""


def privacy_name(cfg: dict[str, Any], name: str, is_self: bool) -> str:
    """Mask `name` when it belongs to the local player and hide-name is enabled."""
    if is_self and cfg.get("hide_player_name"):
        return tr("adventurer")
    return name


def build_character_entries(state: WakfuState) -> list[dict[str, Any]]:
    """Build picker rows for every character profile seen this session."""
    entries: list[dict[str, Any]] = []
    for name in state.character_names():
        prof = state.characters.get(name)
        breed_id = prof.breed_id if prof is not None else None
        sex = int(getattr(prof, "sex", 0) or 0)
        sub_parts = [breed_name(breed_id) if breed_id is not None else "", "♀" if sex else "♂"]
        fights = int(getattr(getattr(prof, "session", None), "fights", 0) or 0)
        if fights > 0:
            sub_parts.append(f"{fights} {tr('combats_word')}")
        entries.append(
            {
                "name": name,
                "breed_id": breed_id,
                "sex": sex,
                "sub": " · ".join(p for p in sub_parts if p),
            }
        )
    return entries


class _CharacterPickerRow(QFrame):
    """Single selectable row inside the character picker popup."""

    def __init__(
        self,
        entry: dict[str, Any],
        active: bool,
        accent: str,
        on_pick: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("charPickRow")
        self.setCursor(Qt.PointingHandCursor)
        self._on_pick = on_pick
        self._name = str(entry.get("name") or "")
        self._hover = False
        self._active = bool(active)
        self._accent = accent

        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 5, 10, 5)
        lay.setSpacing(9)

        icon = QLabel()
        icon.setFixedSize(24, 24)
        icon.setStyleSheet("background: transparent; border: none;")
        pm = load_breed_icon(entry.get("breed_id"), tint=accent)
        if pm is not None:
            icon.setPixmap(
                pil_to_qpixmap(pm).scaled(
                    24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
        lay.addWidget(icon)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        nm = QLabel(self._name)
        nm.setStyleSheet(
            "color: #f4ead2; font-size: 11px; font-weight: bold; "
            "background: transparent; border: none;"
        )
        sub = QLabel(str(entry.get("sub") or ""))
        sub.setStyleSheet(
            "color: #9aa7b0; font-size: 9px; background: transparent; border: none;"
        )
        col.addWidget(nm)
        col.addWidget(sub)
        lay.addLayout(col, 1)
        self._apply_style()

    def _apply_style(self) -> None:
        if self._active:
            bg, border = "rgba(104, 86, 48, 215)", self._accent
        elif self._hover:
            bg, border = "rgba(70, 60, 44, 180)", "transparent"
        else:
            bg, border = "transparent", "transparent"
        self.setStyleSheet(
            "#charPickRow { background: %s; border: none; border-left: 3px solid %s; "
            "border-radius: 4px; }" % (bg, border)
        )

    def enterEvent(self, event) -> None:
        self._hover = True
        self._apply_style()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self._apply_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._on_pick(self._name)
        super().mousePressEvent(event)


class _CharacterPickerPopup(QFrame):
    """Frameless card-style popup listing session characters with breed icons."""

    def __init__(
        self,
        entries: list[dict[str, Any]],
        active_name: str,
        on_pick: Callable[[str], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.setObjectName("charPickerPopup")
        self.setStyleSheet(
            "QFrame#charPickerPopup { background: #14181f; border: 1px solid #6f644d; "
            "border-radius: 8px; }"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(3)

        title = QLabel(f"{tr('char_picker_title')} · {len(entries)}")
        title.setStyleSheet(
            "color: #e8d189; font-size: 9px; font-weight: bold; letter-spacing: 1px; "
            "background: transparent; border: none; padding: 0 4px 4px 4px;"
        )
        lay.addWidget(title)

        accent = "#e8d189"
        rows: list[QWidget] = []
        for e in entries:
            nm = str(e.get("name") or "")
            rows.append(
                _CharacterPickerRow(
                    e,
                    active=(nm == active_name),
                    accent=accent,
                    on_pick=lambda n=nm: on_pick(n),
                    parent=self,
                )
            )
        if len(rows) > 8:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setStyleSheet(_SCROLLBAR_QSS)
            scroll.setFixedHeight(300)
            inner = QWidget()
            il = QVBoxLayout(inner)
            il.setContentsMargins(0, 0, 0, 0)
            il.setSpacing(3)
            for r in rows:
                il.addWidget(r)
            il.addStretch()
            scroll.setWidget(inner)
            lay.addWidget(scroll)
        else:
            for r in rows:
                lay.addWidget(r)

    def show_below(self, anchor: QWidget) -> None:
        """Position the popup under `anchor`, flipping/clamping to the anchor's screen."""
        self.ensurePolished()
        self.adjustSize()
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 5))
        screen = QApplication.screenAt(anchor.mapToGlobal(anchor.rect().center()))
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            if pos.x() + self.width() > geo.right():
                pos.setX(
                    max(
                        geo.left() + 4,
                        anchor.mapToGlobal(QPoint(0, 0)).x() - self.width() + anchor.width(),
                    )
                )
            if pos.y() + self.height() > geo.bottom():
                pos.setY(
                    max(
                        geo.top() + 4,
                        anchor.mapToGlobal(QPoint(0, 0)).y() - self.height() - 5,
                    )
                )
            pos.setX(max(geo.left() + 4, min(pos.x(), geo.right() - self.width() - 4)))
            pos.setY(max(geo.top() + 4, min(pos.y(), geo.bottom() - self.height() - 4)))
        self.move(pos)
        self.show()
        self.raise_()


class CharacterPickerButton(QPushButton):
    """Wakfu-styled character switcher button opening the card-style picker popup."""

    char_selected = pyqtSignal(str)

    def __init__(self, accent: str = "#e8d189", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = accent
        self._entries: list[dict[str, Any]] = []
        self._active_name = ""
        self._popup: _CharacterPickerPopup | None = None
        self.setCursor(Qt.PointingHandCursor)
        self._apply_style()
        self.clicked.connect(self._open_picker)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            "QPushButton { background: rgba(20, 24, 31, 225); color: #f4ead2; "
            f"border: 1px solid {self._accent}; border-radius: 4px; "
            "padding: 2px 10px 2px 8px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { border-color: #fae492; background: rgba(52, 44, 30, 235); }"
        )

    def count(self) -> int:
        """Number of character entries (compat with the old QComboBox selector API)."""
        return len(self._entries)

    def set_characters(
        self,
        entries: list[dict[str, Any]],
        active_name: str,
        label: str,
    ) -> None:
        """Refresh entries/active character; button shows only when 2+ characters exist."""
        self._entries = list(entries)
        self._active_name = active_name
        self.setText(f"{label}  ▾")
        active = next((e for e in self._entries if e.get("name") == active_name), None)
        pm = load_breed_icon(active.get("breed_id") if active else None, tint=self._accent)
        if pm is not None:
            self.setIcon(QIcon(pil_to_qpixmap(pm)))
            self.setIconSize(QSize(16, 16))
        else:
            self.setIcon(QIcon())
        self.setVisible(len(self._entries) > 1)

    def _open_picker(self) -> None:
        if len(self._entries) < 2:
            return
        if self._popup is not None:
            self._popup.close()
            self._popup.deleteLater()
            self._popup = None

        def _pick(n: str) -> None:
            self._close_popup()
            if n != self._active_name:
                self.char_selected.emit(n)

        self._popup = _CharacterPickerPopup(
            self._entries, self._active_name, _pick, parent=self
        )
        self._popup.show_below(self)

    def _close_popup(self) -> None:
        if self._popup is not None:
            self._popup.close()
            self._popup.deleteLater()
            self._popup = None

    def hideEvent(self, event) -> None:
        self._close_popup()
        super().hideEvent(event)


class _WakfuHeaderBar(QFrame):
    """Ornate Wakfu header banner textured with HeaderSmall/Medium and gold filigree."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._transparent_mode = False
        self._hovered = False

    def set_transparent_mode(self, enabled: bool) -> None:
        self._transparent_mode = bool(enabled)
        self.update()

    def set_hovered(self, hovered: bool) -> None:
        self._hovered = bool(hovered)
        self.update()

    def paintEvent(self, event) -> None:
        if self._transparent_mode and not self._hovered:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w = float(self.width())
        h = float(self.height())
        path = QPainterPath()
        r = 5.5
        path.moveTo(0.0, h)
        path.lineTo(0.0, r)
        path.quadTo(0.0, 0.0, r, 0.0)
        path.lineTo(w - r, 0.0)
        path.quadTo(w, 0.0, w, r)
        path.lineTo(w, h)
        path.closeSubpath()
        p.setClipPath(path)

        if self._transparent_mode:
            glass = QLinearGradient(0, 0, 0, h)
            glass.setColorAt(0.0, QColor(14, 34, 42, 185))
            glass.setColorAt(1.0, QColor(9, 18, 24, 165))
            p.fillPath(path, glass)
            p.setPen(QPen(QColor(238, 206, 124, 155), 1.0))
            p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)
            return

        grad = QLinearGradient(0, 0, w, h)
        grad.setColorAt(0.0, QColor(24, 96, 108, 250))
        grad.setColorAt(0.35, QColor(18, 66, 78, 250))
        grad.setColorAt(0.72, QColor(22, 34, 48, 250))
        grad.setColorAt(1.0, QColor(16, 22, 31, 252))
        p.fillPath(path, grad)

        tex = load_texture_qpixmap("header_medium" if self.width() > 420 else "header_small")
        if tex is not None and not tex.isNull():
            p.setOpacity(0.45)
            scaled = tex.scaled(
                max(1, self.width()),
                max(1, self.height()),
                Qt.IgnoreAspectRatio,
                Qt.SmoothTransformation,
            )
            p.drawPixmap(0, 0, scaled)
            p.setOpacity(1.0)

        # Signature Smash Ultimate diagonal teal & champagne-gold speed-slashes
        p.setPen(Qt.NoPen)
        for x_frac, width_px, col_s in (
            (0.0, 12.0, QColor(246, 220, 126, 235)),
            (0.28, 64.0, QColor(72, 206, 218, 34)),
            (0.36, 16.0, QColor(246, 220, 126, 42)),
            (0.70, 88.0, QColor(72, 206, 218, 22)),
            (0.78, 12.0, QColor(246, 220, 126, 36)),
        ):
            sl = QPainterPath()
            x0 = w * x_frac
            sl.moveTo(x0, 0.0)
            sl.lineTo(x0 + width_px, 0.0)
            sl.lineTo(x0 + width_px - h * 0.55, h)
            sl.lineTo(x0 - h * 0.55, h)
            sl.closeSubpath()
            p.fillPath(sl, col_s)

        # Top specular sheen
        p.setPen(QPen(QColor(216, 248, 252, 80), 1.0))
        p.drawLine(8, 1, max(8, self.width() - 8), 1)

        # Bottom golden-teal Smash metallic rim
        gold_line = QLinearGradient(0, h - 1, w, h - 1)
        gold_line.setColorAt(0.0, QColor(246, 220, 126, 240))
        gold_line.setColorAt(0.35, QColor(72, 206, 218, 200))
        gold_line.setColorAt(0.75, QColor(246, 220, 126, 210))
        gold_line.setColorAt(1.0, QColor(72, 206, 218, 130))
        p.setPen(QPen(gold_line, 1.8))
        p.drawLine(0, int(h) - 1, self.width(), int(h) - 1)


class _WakfuShellFrame(QFrame):
    """Dark Wakfu slate shell with beveled teal-gold filigree, or soft feathered scrim when borderless."""

    def __init__(self, parent: QWidget | None = None, opacity: float = 0.92) -> None:
        super().__init__(parent)
        self._opacity = opacity
        self._transparent_mode = False
        self._scrim_top_offset = 0
        self._skin_key = "default"
        self._skin_base_dir: Path | None = None

    def set_skin(self, skin_key: str, base_dir: Path | None = None) -> None:
        k = str(skin_key or "default").strip().lower()
        if k != self._skin_key or base_dir != self._skin_base_dir:
            self._skin_key = k
            self._skin_base_dir = base_dir
            self.update()

    def set_transparent_mode(self, enabled: bool) -> None:
        self._transparent_mode = bool(enabled)
        self.update()

    def set_scrim_top_offset(self, offset_px: int) -> None:
        val = max(0, int(offset_px))
        if val != self._scrim_top_offset:
            self._scrim_top_offset = val
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        if self._transparent_mode:
            # Feathered smoked gradient mist hugging only visible widgets (zero hard boxes)
            rect = QRectF(self.rect()).adjusted(0.0, float(self._scrim_top_offset), 0.0, 0.0)
            if rect.width() <= 12 or rect.height() <= 12:
                return
            p.setPen(Qt.NoPen)
            for inset, alpha, rad in (
                (0.0, 8, 16.0),
                (2.5, 16, 14.0),
                (5.0, 24, 12.0),
                (7.5, 32, 10.0),
                (10.0, 42, 8.0),
            ):
                r_in = rect.adjusted(inset, inset, -inset, -inset)
                if r_in.width() > 8 and r_in.height() > 8:
                    mist = QLinearGradient(0, r_in.top(), 0, r_in.bottom())
                    mist.setColorAt(0.0, QColor(8, 12, 17, max(4, alpha - 6)))
                    mist.setColorAt(0.18, QColor(8, 12, 17, alpha))
                    mist.setColorAt(0.85, QColor(8, 12, 17, alpha))
                    mist.setColorAt(1.0, QColor(8, 12, 17, max(4, alpha - 8)))
                    p.setBrush(mist)
                    p.drawRoundedRect(r_in, rad, rad)
            return

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 6.0, 6.0)
        p.setClipPath(clip)

        alpha = int(round(max(0.25, min(1.0, self._opacity)) * 246))
        bg = QLinearGradient(0, 0, 0, rect.height())
        bg.setColorAt(0.0, QColor(28, 32, 39, alpha))
        bg.setColorAt(0.55, QColor(23, 26, 33, alpha))
        bg.setColorAt(1.0, QColor(18, 21, 27, min(255, alpha + 8)))
        p.fillPath(clip, bg)

        # Authentic Wakfu Neo-UI hand-textured obsidian slate surface (NP-window-1.tga) or custom Skin backdrop
        if self._skin_key and self._skin_key != "default":
            from skins import get_skin, load_skin_pixmap

            spec = get_skin(self._skin_key)
            spix = load_skin_pixmap(self._skin_key, self._skin_base_dir)
            if not spix.isNull():
                scaled = spix.scaled(
                    max(1, self.width()),
                    max(1, self.height()),
                    Qt.KeepAspectRatioByExpanding,
                    Qt.SmoothTransformation,
                )
                sx = (self.width() - scaled.width()) // 2
                sy = (self.height() - scaled.height()) // 2
                p.setOpacity(min(0.95, self._opacity))
                p.drawPixmap(sx, sy, scaled)
                p.setOpacity(1.0)
                vr, vg, vb, va = spec.get("veil", (10, 14, 22, 168))
                p.fillPath(clip, QColor(vr, vg, vb, va))
                p.setPen(QPen(QColor(spec.get("accent", "#f6dc7e")), 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(rect, 6.0, 6.0)
        else:
            win_tex = load_texture_qpixmap("np_window" if self.width() > 360 else "np_window_small")
            if win_tex is not None and not win_tex.isNull():
                p.setOpacity(min(0.45, self._opacity * 0.48))
                p.drawPixmap(
                    0,
                    0,
                    win_tex.scaled(
                        max(1, self.width()),
                        max(1, self.height()),
                        Qt.IgnoreAspectRatio,
                        Qt.SmoothTransformation,
                    ),
                )
                p.setOpacity(1.0)

        if self.height() > 140:
            # Smash Bros. Ultimate diagonal geometric backdrop light-planes (Wakfu teal & gold)
            w_f, h_f = rect.width(), rect.height()
            p.setPen(Qt.NoPen)
            band1 = QPainterPath()
            band1.moveTo(w_f * 0.52, 0.0)
            band1.lineTo(w_f * 0.76, 0.0)
            band1.lineTo(w_f * 0.40, h_f)
            band1.lineTo(w_f * 0.16, h_f)
            band1.closeSubpath()
            p.fillPath(band1, QColor(72, 206, 218, 14))

            band2 = QPainterPath()
            band2.moveTo(w_f * 0.78, 0.0)
            band2.lineTo(w_f * 0.87, 0.0)
            band2.lineTo(w_f * 0.51, h_f)
            band2.lineTo(w_f * 0.42, h_f)
            band2.closeSubpath()
            p.fillPath(band2, QColor(246, 220, 126, 13))

            engraving = load_texture_qpixmap("endturn_engraving")
            if engraving is not None and not engraving.isNull():
                p.setOpacity(0.05)
                p.drawPixmap(
                    max(0, self.width() - engraving.width() - 6),
                    max(0, self.height() - engraving.height() - 6),
                    engraving,
                )
                p.setOpacity(1.0)

        p.setClipping(False)
        # Crisp metallic dual-tone Smash shell border + warm gold corner slashes
        shell_rim = QLinearGradient(0, 0, rect.width(), rect.height())
        shell_rim.setColorAt(0.0, QColor(232, 209, 137, 175))
        shell_rim.setColorAt(0.5, QColor(68, 128, 142, 155))
        shell_rim.setColorAt(1.0, QColor(232, 209, 137, 155))
        p.setPen(QPen(shell_rim, 1.4))
        p.drawRoundedRect(rect, 6.0, 6.0)
        p.setPen(QPen(QColor(218, 194, 132, 52), 1.0))
        p.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), 5.0, 5.0)

        # Bold Wakfu x Smash corner chevrons
        p.setPen(QPen(QColor(246, 220, 126, 195), 1.6))
        x1, y1, x2, y2 = int(rect.left()) + 3, int(rect.top()) + 3, int(rect.right()) - 3, int(rect.bottom()) - 3
        pin = 10
        for cx, cy, dx, dy in (
            (x1, y1, pin, pin),
            (x2, y1, -pin, pin),
            (x1, y2, pin, -pin),
            (x2, y2, -pin, -pin),
        ):
            p.drawLine(cx, cy, cx + dx, cy)
            p.drawLine(cx, cy, cx, cy + dy)
        p.setBrush(QColor(238, 206, 126, 145))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPoint(self.width() // 2, y2 + 1), 2, 2)



class DungeonStopwatch:
    """Independent stopwatch for dungeons/runs with optional combat auto-start and per-room splits."""

    def __init__(self, auto_start: bool = True) -> None:
        self.running: bool = False
        self.accumulated: float = 0.0
        self.started_wall: float | None = None
        self.auto_start: bool = auto_start
        self.manual_started: bool = False
        self.zone_name: str = ""
        self.room_splits: list[dict[str, Any]] = []

    def start(self, now_wall: float | None = None, manual: bool = True) -> None:
        if not self.running:
            self.started_wall = time.monotonic() if now_wall is None else now_wall
            self.running = True
        if manual:
            self.manual_started = True

    def pause(self, now_wall: float | None = None) -> None:
        if self.running:
            now = time.monotonic() if now_wall is None else now_wall
            if self.started_wall is not None:
                self.accumulated += max(0.0, now - self.started_wall)
            self.started_wall = None
            self.running = False

    def toggle(self, now_wall: float | None = None) -> None:
        if self.running:
            self.pause(now_wall)
        else:
            self.start(now_wall, manual=True)

    def reset(self) -> None:
        self.running = False
        self.accumulated = 0.0
        self.started_wall = None
        self.manual_started = False
        self.room_splits.clear()

    def record_room_clear(
        self,
        label: str,
        fight_dur: float,
        now_wall: float | None = None,
        fight_num: int | None = None,
    ) -> None:
        """Record a completed room split while the dungeon stopwatch is active (deduped by fight_num)."""
        if not self.running and self.accumulated <= 0.0:
            return
        if fight_num is not None and any(r.get("fight_num") == fight_num for r in self.room_splits):
            return
        self.room_splits.append(
            {
                "room": len(self.room_splits) + 1,
                "fight_num": fight_num,
                "label": str(label or "").strip() or f"Sala {len(self.room_splits) + 1}",
                "room_s": round(max(0.0, float(fight_dur)), 2),
                "split_s": round(max(0.0, float(self.elapsed(now_wall))), 2),
            }
        )
        if len(self.room_splits) > 20:
            del self.room_splits[:-20]

    def elapsed(self, now_wall: float | None = None) -> float:
        now = time.monotonic() if now_wall is None else now_wall
        if self.running and self.started_wall is not None:
            return self.accumulated + max(0.0, now - self.started_wall)
        return self.accumulated

    def on_combat_started(self, now_wall: float | None = None) -> None:
        if self.auto_start and not self.running and self.accumulated == 0.0:
            self.start(now_wall, manual=False)


