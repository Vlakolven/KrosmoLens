"""Visual Skin system (Nations & Iconic Zones) for KrosmoLens."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from PyQt5.QtGui import QPixmap

SKINS: dict[str, dict[str, Any]] = {
    "default": {
        "label_key": "skin_default",
        "accent": "#f6dc7e",
        "accent2": "#3fd2e2",
        "border": "#6b582e",
        "veil": (10, 14, 22, 0),
        "image": "",
    },
    "amakna": {
        "label_key": "skin_amakna",
        "accent": "#e8c468",
        "accent2": "#62c97a",
        "border": "#7a6632",
        "veil": (14, 18, 12, 165),
        "image": "amakna.jpg",
    },
    "bonta": {
        "label_key": "skin_bonta",
        "accent": "#7ec8f6",
        "accent2": "#f5e2a4",
        "border": "#4a6f96",
        "veil": (12, 18, 28, 168),
        "image": "bonta.jpg",
    },
    "brakmar": {
        "label_key": "skin_brakmar",
        "accent": "#e85a4f",
        "accent2": "#f29b4b",
        "border": "#7d312c",
        "veil": (20, 10, 12, 172),
        "image": "brakmar.jpg",
    },
    "sufokia": {
        "label_key": "skin_sufokia",
        "accent": "#38d9c8",
        "accent2": "#5eb8f5",
        "border": "#2a6e75",
        "veil": (8, 18, 24, 168),
        "image": "sufokia.jpg",
    },
    "zinit": {
        "label_key": "skin_zinit",
        "accent": "#6cb8ff",
        "accent2": "#f6dc7e",
        "border": "#3c5882",
        "veil": (10, 14, 26, 172),
        "image": "zinit.jpg",
    },
    "sadida": {
        "label_key": "skin_sadida",
        "accent": "#72d67a",
        "accent2": "#d9c878",
        "border": "#3f6e44",
        "veil": (10, 20, 14, 168),
        "image": "sadida.jpg",
    },
}

SKIN_ORDER: tuple[str, ...] = (
    "default",
    "amakna",
    "bonta",
    "brakmar",
    "sufokia",
    "zinit",
    "sadida",
)

_PIXMAP_CACHE: dict[str, QPixmap] = {}


def get_skin(key: str | None) -> dict[str, Any]:
    k = str(key or "default").strip().lower()
    return SKINS.get(k, SKINS["default"])


def _skins_dir(base_dir: Path | None = None) -> Path:
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        cand = Path(meipass) / "skins"
        if cand.is_dir():
            return cand
    if base_dir is not None:
        cand = Path(base_dir) / "skins"
        if cand.is_dir():
            return cand
    return Path(__file__).resolve().parent / "skins"


def load_skin_pixmap(key: str | None, base_dir: Path | None = None) -> QPixmap:
    """Load and cache the 16:9 backdrop pixmap for a skin (returns null QPixmap for 'default')."""
    k = str(key or "default").strip().lower()
    if k in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[k]
    spec = get_skin(k)
    img_name = str(spec.get("image") or "").strip()
    if not img_name:
        pm = QPixmap()
        _PIXMAP_CACHE[k] = pm
        return pm
    path = _skins_dir(base_dir) / img_name
    pm = QPixmap(str(path)) if path.is_file() else QPixmap()
    _PIXMAP_CACHE[k] = pm
    return pm


def clear_skin_cache() -> None:
    _PIXMAP_CACHE.clear()
