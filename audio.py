"""Config management and lightweight synthesized notification chimes for KrosmoLens."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import struct
import tempfile
import wave
import zipfile
from pathlib import Path
from typing import Any

try:
    import winsound
except ImportError:  # pragma: no cover - non-Windows platforms
    winsound = None  # type: ignore[assignment]

DEFAULT_CONFIG: dict[str, Any] = {
    "log_path": "",
    "wakfu_dir": "",
    "language": "en",
    "first_run_language_chosen": False,
    "tutorial_completed": False,
    "volume": 0.45,
    "opacity": 0.9,
    "app_skin": "default",
    "window": {},
    "show_art_banner": True,
    "show_timer_strip": True,
    "dungeon_timer_auto": True,
    "character_art": {},
    "panels": [],
    "alert_keywords": [],
    "alert_on_private": True,
    "alert_sound": True,
    "state_rules": {},
    "state_expire_sound": True,
    "hub_dofus": "emeraude",
    "show_dofus_orb": True,
    "show_main_window": True,
    "orb": {},
    "hub_window": {},
    "undocked_modules": [],
    "transparent_widgets": False,
    "click_through_locked": False,
    "records": {},
    "dashboard_window": {},
    "launch_mode": "overlay",
    "dashboard_notes": "",
    "narrator_voice_enabled": True,
    "narrator_voice_lang": "",
    "narrator_voice_fx": "arena",
    "narrator_popup_enabled": True,
    "narrator_only_self": False,
    "narrator_screen_index": 0,
    "narrator_popup_position": "bottom",
    "narrator_popup_anim": "slide",  # "slide" | "impact" | "fade" | "side_sweep" | "none"
    "pills_enabled": True,
    "pills_behavior": "combat_fixed",  # "reactive" | "combat_fixed"
    "pills_screen_index": 0,
    "pills_position": "left",  # "bottom_right" | "top_right" | "bottom_left" | "left"
    "pills_min_rarity": "all",  # "all" | "rare" | "mythic"
    "pills_hold_in_combat": False,
    "pills_vip_sound": True,
    "pills_ranking_only_self": False,
    "states_only_self": False,
    "only_self_universal": False,
    "start_with_windows": False,
    "close_behavior": "ask",  # "ask" | "tray" | "quit"
    "pills_only_when_wakfu_focused": True,
    "hide_player_name": False,
    "pills_metrics": ["farm", "alerts", "turns", "states"],
    "delta_overlay_enabled": True,
    "delta_overlay_side": "top",  # "left" | "right" | "top"
    "delta_overlay_pos": {},
    "screen_flash_enabled": True,
    "class_vfx_enabled": True,
    "xp_banner_enabled": True,
    "timeline_overlay_enabled": True,
    "timeline_overlay_pos": {},
    "monster_cdn_portraits": True,
    "farm_goal": {},
    "friend_watchlist": [],
    "active_build_tag": "",
    "theorycraft_calc": {},
    "builder_builds": {},
    "item_prices": {},
    "activity_profiles": {},
    "active_activity_profile": "",
}

_VALID_PILL_CHANNELS = frozenset({"states", "farm", "alerts", "turns"})


def load_config(path: Path) -> dict[str, Any]:
    """Load JSON config and fill in any missing default keys."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
        except (OSError, ValueError):
            # Preserve unreadable config for inspection before falling back to defaults.
            try:
                corrupt_bak = path.with_suffix(path.suffix + ".corrupt")
                if not corrupt_bak.exists():
                    corrupt_bak.write_bytes(path.read_bytes())
            except OSError:
                pass
    raw_pm = cfg.get("pills_metrics")
    if not isinstance(raw_pm, list) or any(k not in _VALID_PILL_CHANNELS for k in raw_pm):
        # Migrate legacy generic stat pill keys cleanly to the 3 purposeful channels
        cfg["pills_metrics"] = list(DEFAULT_CONFIG["pills_metrics"])
    vlang = str(cfg.get("narrator_voice_lang", "") or "").strip().lower()
    if vlang in ("spanish", "es"):
        cfg["narrator_voice_lang"] = "es"
    elif vlang in ("english", "en"):
        cfg["narrator_voice_lang"] = "en"
    else:
        ui_lang = str(cfg.get("language", "en") or "en").strip().lower()
        cfg["narrator_voice_lang"] = "es" if ui_lang == "es" else "en"
    return cfg


def _synthesize_wav_bytes(tones: tuple[tuple[float, float, float], ...], volume: float) -> bytes:
    """Build an in-memory 16-bit mono PCM WAV buffer with stdlib only (no game assets)."""
    gain = max(0.02, min(0.55, float(volume)))
    sr = 22050
    samples = bytearray()
    for freq, dur, decay in tones:
        count = max(1, int(dur * sr))
        for i in range(count):
            t = i / sr
            amp = math.sin(2.0 * math.pi * freq * t) * math.exp(-decay * t) * gain
            val = max(-32767, min(32767, int(amp * 32767.0)))
            samples.extend(struct.pack("<h", val))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(samples))
    return buf.getvalue()


def _chime_cache_file(tones: tuple[tuple[float, float, float], ...], volume: float) -> Path:
    """Persist synthesized chime WAV to OS temp cache for SND_FILENAME | SND_ASYNC playback."""
    gain = round(max(0.02, min(0.55, float(volume))), 3)
    cache_dir = Path(tempfile.gettempdir()) / "krosmolens_chimes"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(f"{tones}:{gain:.3f}".encode("ascii")).hexdigest()[:16]
    out = cache_dir / f"chime_{digest}.wav"
    if not out.is_file() or out.stat().st_size == 0:
        wav_data = _synthesize_wav_bytes(tones, gain)
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(wav_data)
        tmp.replace(out)
    return out


def _play_tones(tones: tuple[tuple[float, float, float], ...], volume: float) -> None:
    if winsound is None:
        return
    try:
        # Windows winsound rejects SND_MEMORY | SND_ASYNC, so play from a cached temp WAV.
        wav_path = _chime_cache_file(tones, volume)
        winsound.PlaySound(
            str(wav_path),
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
        )
    except Exception:
        pass


def play_alert_chime(volume: float = 0.25) -> None:
    """Play a gentle synthesized 2-tone notification bell without blocking."""
    _play_tones(((880.0, 0.11, 16.0), (1320.0, 0.13, 14.0)), volume)


def play_state_expire_chime(volume: float = 0.22) -> None:
    """Play a gentle descending 2-tone chime when a tracked buff/debuff ends."""
    _play_tones(((660.0, 0.09, 18.0), (494.0, 0.12, 16.0)), volume)


def play_vip_loot_chime(volume: float = 0.28) -> None:
    """Play a bright synthesized 3-note chime on Mythic/Relic/Epic drops or New PB."""
    _play_tones(((659.25, 0.08, 16.0), (880.0, 0.09, 14.0), (1318.5, 0.17, 10.0)), volume)


def play_whisper_chime(volume: float = 0.25) -> None:
    """Play a soft rising 2-note chime for incoming private whispers."""
    _play_tones(((784.0, 0.08, 16.0), (1174.66, 0.14, 12.0)), volume)


def play_friend_chime(volume: float = 0.24) -> None:
    """Play a warm 2-note chord chime when a watched friend comes online."""
    _play_tones(((523.25, 0.09, 16.0), (783.99, 0.14, 12.0)), volume)


def play_alert_sound(kind: str = "keyword", volume: float = 0.25) -> None:
    """Dispatch differentiated chime by alert category."""
    if kind == "whisper":
        play_whisper_chime(volume)
    elif kind == "friend":
        play_friend_chime(volume)
    elif kind in ("rare_drop", "farm_goal"):
        play_vip_loot_chime(max(volume, 0.26))
    else:
        play_alert_chime(volume)


def save_config(path: Path, cfg: dict[str, Any]) -> None:
    """Persist config dictionary to JSON atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def ensure_defaults(base_dir: Path) -> tuple[Path, dict[str, Any]]:
    """Create config.json if absent, returning (cfg_path, cfg)."""
    base_dir = Path(base_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = base_dir / "config.json"
    if not cfg_path.exists():
        cfg = load_config(cfg_path)
        save_config(cfg_path, cfg)
        return cfg_path, cfg
    return cfg_path, load_config(cfg_path)


_BACKUP_ALLOWED_FILES = ("config.json", "history.json")


def export_backup_zip(base_dir: Path, out_zip: Path) -> list[str]:
    """Bundle config.json and history.json into a portable .zip backup archive."""
    base_dir = Path(base_dir)
    out_zip = Path(out_zip)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    tmp = out_zip.with_suffix(out_zip.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in _BACKUP_ALLOWED_FILES:
            src = base_dir / fname
            if src.is_file():
                zf.write(src, arcname=fname)
                written.append(fname)
    if not written:
        tmp.unlink(missing_ok=True)
        raise FileNotFoundError("No config.json or history.json found to back up")
    tmp.replace(out_zip)
    return written


def import_backup_zip(zip_path: Path, base_dir: Path) -> list[str]:
    """Validate and atomically restore config.json and/or history.json from a backup .zip."""
    zip_path = Path(zip_path)
    base_dir = Path(base_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    parsed: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            arc = info.filename.replace("\\", "/")
            if "/" in arc or arc not in _BACKUP_ALLOWED_FILES:
                continue
            raw = zf.read(info)
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"Invalid JSON root in {arc}")
            parsed[arc] = data
    if not parsed:
        raise ValueError("Archive does not contain a valid config.json or history.json")
    restored: list[str] = []
    for fname, data in parsed.items():
        dest = base_dir / fname
        if dest.is_file():
            try:
                dest.with_suffix(dest.suffix + ".pre_restore.bak").write_bytes(dest.read_bytes())
            except OSError:
                pass
        save_config(dest, data)
        restored.append(fname)
    return restored
