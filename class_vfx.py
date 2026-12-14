"""Signature per-class animated combat VFX engine (spritesheet playback + kxm choreography)."""

from __future__ import annotations

import ctypes
import math
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PyQt5.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
    QTransform,
)
from PyQt5.QtWidgets import QApplication, QWidget

from i18n import get_language
from pills_hud import (
    _get_smash_text_path,
    _paint_smash_slash_ribbon,
    _paint_smash_vector_glyph,
    _smash_palette_from_hex,
)


def _fold_text(text: str) -> str:
    """Lowercase ASCII-folded string for accent-insensitive 4-language log matching."""
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower().strip()


@dataclass(frozen=True)
class ClassVfxSpec:
    key: str
    breed_id: int
    kind: str  # "dragon" | "osamodas_symbiosa" | "osamodas_jamajam" | "half_mask_right" | "half_mask_left" | "sacro_blood_wave" | "sacro_rock_martyr" | "sacro_sacrifice" | "uginak_rage"
    sprite_file: str
    title_i18n: dict[str, str]
    subtitle_i18n: dict[str, str]
    accent_hex: str
    secondary_hex: str
    particle_style: str
    duration_s: float = 1.95
    sheet_cols: int = 1
    sheet_rows: int = 1
    frame_seq: tuple[int, ...] = (0,)


_DRAGON_ANIM_SEQ: tuple[int, ...] = tuple(range(18))

# Catalog: Belíade (20), Sacrógrito (11), Osamodas (2), Zobal (14), Uginak (15)
CLASS_VFX_SPECS: dict[str, ClassVfxSpec] = {
    "beliade_aguabrial": ClassVfxSpec(
        key="beliade_aguabrial",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_aguabrial.png",
        title_i18n={"es": "AGUABRIAL", "en": "AGUABRIAL", "fr": "AGUABRIAL", "pt": "AGUABRIAL"},
        subtitle_i18n={
            "es": "BELAURA TURQUESA",
            "en": "TURQUOISE BELLAURA",
            "fr": "BÉLAURA TURQUOISE",
            "pt": "BELAURA TURQUESA",
        },
        accent_hex="#38e2ff",
        secondary_hex="#1496d4",
        particle_style="water",
        duration_s=1.95,
        sheet_cols=6,
        sheet_rows=3,
        frame_seq=_DRAGON_ANIM_SEQ,
    ),
    "beliade_aerafal": ClassVfxSpec(
        key="beliade_aerafal",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_aerafal.png",
        title_i18n={"es": "AERAFAL", "en": "AERAFAL", "fr": "AERAFAL", "pt": "AERAFAL"},
        subtitle_i18n={
            "es": "BELAURA ESMERALDA",
            "en": "EMERALD BELLAURA",
            "fr": "BÉLAURA ÉMERAUDE",
            "pt": "BELAURA ESMERALDA",
        },
        accent_hex="#4ef292",
        secondary_hex="#18b874",
        particle_style="wind",
        duration_s=1.95,
        sheet_cols=6,
        sheet_rows=3,
        frame_seq=_DRAGON_ANIM_SEQ,
    ),
    "beliade_ignemikhal": ClassVfxSpec(
        key="beliade_ignemikhal",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_ignemikhal.png",
        title_i18n={"es": "IGNEMIKHAL", "en": "IGNEMIKHAL", "fr": "IGNEMIKHAL", "pt": "IGNEMIKHAL"},
        subtitle_i18n={
            "es": "BELAURA PÚRPURA",
            "en": "CRIMSON BELLAURA",
            "fr": "BÉLAURA POURPRE",
            "pt": "BELAURA PÚRPURA",
        },
        accent_hex="#ff782e",
        secondary_hex="#ffe058",
        particle_style="fire",
        duration_s=1.95,
        sheet_cols=6,
        sheet_rows=3,
        frame_seq=_DRAGON_ANIM_SEQ,
    ),
    "beliade_terrakourial": ClassVfxSpec(
        key="beliade_terrakourial",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_terrakourial.png",
        title_i18n={
            "es": "TERRAKOURIAL",
            "en": "TERRAKOURIAL",
            "fr": "TERRAKOURIAL",
            "pt": "TERRAKOURIAL",
        },
        subtitle_i18n={
            "es": "BELAURA OCRE",
            "en": "OCHRE BELLAURA",
            "fr": "BÉLAURA OCRE",
            "pt": "BELAURA OCRE",
        },
        accent_hex="#f0b248",
        secondary_hex="#b56c24",
        particle_style="earth",
        duration_s=1.95,
        sheet_cols=7,
        sheet_rows=3,
        frame_seq=tuple(range(21)),
    ),
    "beliade_dardondakal": ClassVfxSpec(
        key="beliade_dardondakal",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_dardondakal.png",
        title_i18n={
            "es": "DARDONDAKAL",
            "en": "DARDONDAKAL",
            "fr": "DARDONDAKAL",
            "pt": "DARDONDAKAL",
        },
        subtitle_i18n={
            "es": "BELAURA MARFIL",
            "en": "IVORY BELLAURA",
            "fr": "BÉLAURA IVOIRE",
            "pt": "BELAURA MARFIM",
        },
        accent_hex="#fff0c2",
        secondary_hex="#7cd8f0",
        particle_style="light",
        duration_s=1.95,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "beliade_grougalorasalar": ClassVfxSpec(
        key="beliade_grougalorasalar",
        breed_id=20,
        kind="dragon",
        sprite_file="sheet_grougalorasalar.png",
        title_i18n={
            "es": "GROUGALORASALAR",
            "en": "GROUGALORASALAR",
            "fr": "GROUGALORASALAR",
            "pt": "GROUGALORASALAR",
        },
        subtitle_i18n={
            "es": "BELAURA ÉBANO",
            "en": "EBONY BELLAURA",
            "fr": "BÉLAURA ÉBÈNE",
            "pt": "BELAURA ÉBANO",
        },
        accent_hex="#c462ff",
        secondary_hex="#f03868",
        particle_style="shadow",
        duration_s=1.95,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "sacro_corazon_sanguineo": ClassVfxSpec(
        key="sacro_corazon_sanguineo",
        breed_id=11,
        kind="sacro_blood_wave",
        sprite_file="sheet_sacro_corazon.png",
        title_i18n={
            "es": "CORAZÓN SANGUÍNEO",
            "en": "HOT-BLOODED HEART",
            "fr": "CŒUR SANGUIN",
            "pt": "CORAÇÃO SANGUÍNEO",
        },
        subtitle_i18n={
            "es": "TATUAJE SACRÓGRITO",
            "en": "SACRIER TATTOO",
            "fr": "TATOUAGE SACRIEUR",
            "pt": "TATUAGEM SACRIER",
        },
        accent_hex="#ff263a",
        secondary_hex="#8a0c1c",
        particle_style="fire",
        duration_s=2.15,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "sacro_martir": ClassVfxSpec(
        key="sacro_martir",
        breed_id=11,
        kind="sacro_rock_martyr",
        sprite_file="sheet_sacro_martir.png",
        title_i18n={
            "es": "MÁRTIR",
            "en": "MARTYR",
            "fr": "MARTYR",
            "pt": "MÁRTIR",
        },
        subtitle_i18n={
            "es": "CORAZÓN DE ROCA",
            "en": "STONE HEART",
            "fr": "CŒUR DE PIERRE",
            "pt": "CORAÇÃO DE PEDRA",
        },
        accent_hex="#34f07e",
        secondary_hex="#545f6b",
        particle_style="earth",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "sacro_sacrificio": ClassVfxSpec(
        key="sacro_sacrificio",
        breed_id=11,
        kind="sacro_sacrifice",
        sprite_file="",
        title_i18n={
            "es": "SACRIFICIO",
            "en": "SACRIFICE",
            "fr": "SACRIFICE",
            "pt": "SACRIFÍCIO",
        },
        subtitle_i18n={
            "es": "SACRÓGRITO",
            "en": "SACRIER",
            "fr": "SACRIEUR",
            "pt": "SACRIER",
        },
        accent_hex="#ff3648",
        secondary_hex="#ffffff",
        particle_style="light",
        duration_s=2.05,
        sheet_cols=1,
        sheet_rows=1,
        frame_seq=(0,),
    ),
    "osamodas_dragon_m": ClassVfxSpec(
        key="osamodas_dragon_m",
        breed_id=2,
        kind="osamodas_symbiosa",
        sprite_file="sheet_osamodas_dragon_m.png",
        title_i18n={
            "es": "SIMBIOSIS",
            "en": "SYMBIOSA",
            "fr": "SYMBIOSE",
            "pt": "SIMBIOSE",
        },
        subtitle_i18n={
            "es": "FORMA DRACÓNICA",
            "en": "DRAGON FORM",
            "fr": "FORME DRACONIQUE",
            "pt": "FORMA DRACÔNICA",
        },
        accent_hex="#44e8ff",
        secondary_hex="#1d6f9e",
        particle_style="light",
        duration_s=2.15,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "osamodas_dragon_f": ClassVfxSpec(
        key="osamodas_dragon_f",
        breed_id=2,
        kind="osamodas_symbiosa",
        sprite_file="sheet_osamodas_dragon_f.png",
        title_i18n={
            "es": "SIMBIOSIS",
            "en": "SYMBIOSA",
            "fr": "SYMBIOSE",
            "pt": "SIMBIOSE",
        },
        subtitle_i18n={
            "es": "FORMA DRACÓNICA",
            "en": "DRAGON FORM",
            "fr": "FORME DRACONIQUE",
            "pt": "FORMA DRACÔNICA",
        },
        accent_hex="#44e8ff",
        secondary_hex="#1d6f9e",
        particle_style="light",
        duration_s=2.15,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "osamodas_jamajam": ClassVfxSpec(
        key="osamodas_jamajam",
        breed_id=2,
        kind="osamodas_jamajam",
        sprite_file="sheet_osamodas_jamajam.png",
        title_i18n={
            "es": "JAMAJAM",
            "en": "GOBGOB",
            "fr": "GOBGOB",
            "pt": "JAMAJAM",
        },
        subtitle_i18n={
            "es": "INVOCACIÓN",
            "en": "SUMMON",
            "fr": "INVOCATION",
            "pt": "INVOCAÇÃO",
        },
        accent_hex="#64f2ff",
        secondary_hex="#257fa8",
        particle_style="light",
        duration_s=1.75,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "zobal_saikopat": ClassVfxSpec(
        key="zobal_saikopat",
        breed_id=14,
        kind="half_mask_right",
        sprite_file="sheet_zobal_saikopat.png",
        title_i18n={
            "es": "SÁIKOPAT",
            "en": "PSYCHOPATH",
            "fr": "PSYCHOPATHE",
            "pt": "PSICOPATA",
        },
        subtitle_i18n={
            "es": "MÁSCARA ZOBAL",
            "en": "MASQUERAIDER MASK",
            "fr": "MASQUE ZOBAL",
            "pt": "MÁSCARA ZOBAL",
        },
        accent_hex="#ff2e38",
        secondary_hex="#ff9e36",
        particle_style="fire",
        duration_s=1.85,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "zobal_eskerdikat": ClassVfxSpec(
        key="zobal_eskerdikat",
        breed_id=14,
        kind="half_mask_left",
        sprite_file="sheet_zobal_eskerdikat.png",
        title_i18n={
            "es": "ESKÉRDIKAT",
            "en": "COWARD",
            "fr": "PLEUTRE",
            "pt": "COVARDE",
        },
        subtitle_i18n={
            "es": "MÁSCARA ZOBAL",
            "en": "MASQUERAIDER MASK",
            "fr": "MASQUE ZOBAL",
            "pt": "MÁSCARA ZOBAL",
        },
        accent_hex="#ff4f5e",
        secondary_hex="#fff0d4",
        particle_style="wind",
        duration_s=1.85,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "zobal_classic": ClassVfxSpec(
        key="zobal_classic",
        breed_id=14,
        kind="half_mask_right",
        sprite_file="sheet_zobal_classic.png",
        title_i18n={
            "es": "MÁSCARA ZOBAL",
            "en": "CLASSIC MASK",
            "fr": "MASQUE ZOBAL",
            "pt": "MÁSCARA ZOBAL",
        },
        subtitle_i18n={
            "es": "CLÁSICA",
            "en": "CLASSIC",
            "fr": "CLASSE",
            "pt": "CLÁSSICA",
        },
        accent_hex="#f2c464",
        secondary_hex="#e63846",
        particle_style="light",
        duration_s=1.85,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "uginak_were": ClassVfxSpec(
        key="uginak_were",
        breed_id=15,
        kind="uginak_rage",
        sprite_file="sheet_uginak_were.png",
        title_i18n={
            "es": "UGINIKÁNTROPO",
            "en": "WERE-OUGINAK",
            "fr": "OUGIGAROU",
            "pt": "KILORFISOMEM",
        },
        subtitle_i18n={
            "es": "AURA DE RABIA",
            "en": "RAGE AURA",
            "fr": "AURA DE RAGE",
            "pt": "AURA DE RAIVA",
        },
        accent_hex="#ff9a1f",
        secondary_hex="#d91826",
        particle_style="fire",
        duration_s=2.15,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "anutrof_drhell_1": ClassVfxSpec(
        key="anutrof_drhell_1",
        breed_id=3,
        kind="anutrof_kama",
        sprite_file="sheet_anutrof_drhell_1.png",
        title_i18n={
            "es": "PERFÓRSERKER",
            "en": "DRHELLZERKER",
            "fr": "PHORZERKER",
            "pt": "PERFORZERKER",
        },
        subtitle_i18n={
            "es": "ETAPA I",
            "en": "STAGE I",
            "fr": "PALIER I",
            "pt": "FASE I",
        },
        accent_hex="#f4c842",
        secondary_hex="#356e5c",
        particle_style="light",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "anutrof_drhell_2": ClassVfxSpec(
        key="anutrof_drhell_2",
        breed_id=3,
        kind="anutrof_kama",
        sprite_file="sheet_anutrof_drhell_2.png",
        title_i18n={
            "es": "PERFÓRSERKER",
            "en": "DRHELLZERKER",
            "fr": "PHORZERKER",
            "pt": "PERFORZERKER",
        },
        subtitle_i18n={
            "es": "ETAPA II",
            "en": "STAGE II",
            "fr": "PALIER II",
            "pt": "FASE II",
        },
        accent_hex="#f6c93b",
        secondary_hex="#244a3a",
        particle_style="light",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "anutrof_drhell_3": ClassVfxSpec(
        key="anutrof_drhell_3",
        breed_id=3,
        kind="anutrof_kama",
        sprite_file="sheet_anutrof_drhell_3.png",
        title_i18n={
            "es": "PERFÓRSERKER",
            "en": "DRHELLZERKER",
            "fr": "PHORZERKER",
            "pt": "PERFORZERKER",
        },
        subtitle_i18n={
            "es": "ETAPA III",
            "en": "STAGE III",
            "fr": "PALIER III",
            "pt": "FASE III",
        },
        accent_hex="#ffca28",
        secondary_hex="#1d3328",
        particle_style="light",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "anutrof_drhell_4": ClassVfxSpec(
        key="anutrof_drhell_4",
        breed_id=3,
        kind="anutrof_kama",
        sprite_file="sheet_anutrof_drhell_4.png",
        title_i18n={
            "es": "PERFÓRSERKER",
            "en": "DRHELLZERKER",
            "fr": "PHORZERKER",
            "pt": "PERFORZERKER",
        },
        subtitle_i18n={
            "es": "ETAPA IV",
            "en": "STAGE IV",
            "fr": "PALIER IV",
            "pt": "FASE IV",
        },
        accent_hex="#f5b82e",
        secondary_hex="#5c4632",
        particle_style="light",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "anutrof_drhell_5": ClassVfxSpec(
        key="anutrof_drhell_5",
        breed_id=3,
        kind="anutrof_kama",
        sprite_file="sheet_anutrof_drhell_5.png",
        title_i18n={
            "es": "PERFÓRSERKER",
            "en": "DRHELLZERKER",
            "fr": "PHORZERKER",
            "pt": "PERFORZERKER",
        },
        subtitle_i18n={
            "es": "ETAPA V · ORO",
            "en": "STAGE V · GOLD",
            "fr": "PALIER V · OR",
            "pt": "FASE V · OURO",
        },
        accent_hex="#ffd740",
        secondary_hex="#e6c88a",
        particle_style="light",
        duration_s=2.20,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "steamer_steamerator": ClassVfxSpec(
        key="steamer_steamerator",
        breed_id=16,
        kind="steamer_stasis_pipes",
        sprite_file="",
        title_i18n={
            "es": "STEAMERATOR",
            "en": "FOGGINATOR",
            "fr": "STEAMERATOR",
            "pt": "STEAMERADOR",
        },
        subtitle_i18n={
            "es": "SOBRECARGA STASIS",
            "en": "STASIS OVERDRIVE",
            "fr": "SURCHARGE STASIS",
            "pt": "SOBRECARGA STASIS",
        },
        accent_hex="#e84dff",
        secondary_hex="#e6a82e",
        particle_style="dark",
        duration_s=2.15,
        sheet_cols=1,
        sheet_rows=1,
        frame_seq=(),
    ),
    "steamer_torreta": ClassVfxSpec(
        key="steamer_torreta",
        breed_id=16,
        kind="steamer_machine",
        sprite_file="sheet_steamer_torreta.png",
        title_i18n={
            "es": "TORRETA",
            "en": "TURRET",
            "fr": "TOURELLE",
            "pt": "TORRE",
        },
        subtitle_i18n={
            "es": "DESPLIEGUE STASIS",
            "en": "STASIS DEPLOY",
            "fr": "DÉPLOIEMENT STASIS",
            "pt": "DESPLIEGUE STASIS",
        },
        accent_hex="#f055ff",
        secondary_hex="#e6a82e",
        particle_style="dark",
        duration_s=2.25,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
    "steamer_canonero": ClassVfxSpec(
        key="steamer_canonero",
        breed_id=16,
        kind="steamer_machine",
        sprite_file="sheet_steamer_canonero.png",
        title_i18n={
            "es": "CAÑONERO",
            "en": "GUNNER",
            "fr": "CANONNIER",
            "pt": "CANHONEIRO",
        },
        subtitle_i18n={
            "es": "ARTILLERÍA STASIS",
            "en": "STASIS ARTILLERY",
            "fr": "ARTILLERIE STASIS",
            "pt": "ARTILHARIA STASIS",
        },
        accent_hex="#e84dff",
        secondary_hex="#d89626",
        particle_style="dark",
        duration_s=2.25,
        sheet_cols=4,
        sheet_rows=4,
        frame_seq=tuple(range(16)),
    ),
}

# Fallback single-frame files if a 6-frame sheet hasn't been generated yet
_SHEET_FALLBACK_SPRITES: dict[str, str] = {
    "sheet_terrakourial.png": "dragon_terrakourial.png",
    "sheet_dardondakal.png": "dragon_dardondakal.png",
    "sheet_grougalorasalar.png": "dragon_grougalorasalar.png",
    "sheet_aguabrial.png": "dragon_aguabrial.png",
    "sheet_aerafal.png": "dragon_aerafal.png",
    "sheet_ignemikhal.png": "dragon_ignemikhal.png",
}

CLASS_VFX_ORDER: tuple[str, ...] = tuple(CLASS_VFX_SPECS.keys())
SUPPORTED_VFX_BREEDS: frozenset[int] = frozenset(spec.breed_id for spec in CLASS_VFX_SPECS.values())

_BELAURA_TOKENS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("beliade_aguabrial", ("turquesa", "turquoise", "turqueza", "aguabrial")),
    ("beliade_aerafal", ("esmeralda", "emerald", "emeraude", "aerafal")),
    ("beliade_ignemikhal", ("purpura", "crimson", "pourpre", "carmesim", "ignemikhal")),
    ("beliade_terrakourial", ("ocre", "ochre", "terrakourial")),
    ("beliade_dardondakal", ("marfil", "ivory", "ivoire", "marfim", "dardondakal")),
    ("beliade_grougalorasalar", ("ebano", "ebony", "ebene", "grougalorasalar")),
)

_ELEMENT_TO_DRAGON: dict[str, str] = {
    "agua": "beliade_aguabrial",
    "aire": "beliade_aerafal",
    "fuego": "beliade_ignemikhal",
    "tierra": "beliade_terrakourial",
    "luz": "beliade_dardondakal",
    "stasis": "beliade_grougalorasalar",
    "otro": "beliade_grougalorasalar",
}


def resolve_beliade_dragon_from_text(text: str) -> str | None:
    """Resolve Belíade primordial dragon key from a Belaura/lineage state or aura name."""
    folded = _fold_text(text)
    if not folded:
        return None
    has_aura_ctx = any(k in folded for k in ("belaura", "bellaura", "canto", "linaje", "lineage", "lignee"))
    for key, tokens in _BELAURA_TOKENS:
        if any(tok in folded for tok in tokens):
            if has_aura_ctx or tokens[-1] in folded:
                return key
    return None


def resolve_beliade_dragon_from_element(element: str) -> str:
    """Fallback primordial dragon key derived from the dominant spell element."""
    folded = _fold_text(element)
    for k, v in _ELEMENT_TO_DRAGON.items():
        if k in folded:
            return v
    return "beliade_ignemikhal"


_OSAMODAS_DRAGON_TOKENS: tuple[str, ...] = (
    "forma draconica",
    "dragon form",
    "forme draconique",
    "simbiosis",
    "symbiosa",
    "symbiose",
    "simbiose",
)

_OSAMODAS_JAMAJAM_TOKENS: tuple[str, ...] = (
    "jamajam",
    "gobgob",
)

_ZOBAL_SAIKOPAT_TOKENS: tuple[str, ...] = (
    "saikopat",
    "psychopath",
    "psychopathe",
    "psicopata",
)

_ZOBAL_ESKERDIKAT_TOKENS: tuple[str, ...] = (
    "eskerdikat",
    "coward",
    "pleutre",
    "covarde",
)

_ZOBAL_CLASSIC_TOKENS: tuple[str, ...] = (
    "mascara zobal",
    "classic mask",
    "masque de classe",
    "masque zobal",
    "mascara clasica",
    "mascara classica",
)


_SACRO_CORAZON_TOKENS: tuple[str, ...] = (
    "corazon sanguineo",
    "coracao sanguineo",
    "hot-blooded heart",
    "hot blooded heart",
    "coeur sanguin",
    "cœur sanguin",
)
_SACRO_MARTIR_RE = re.compile(r"\b(?:martir|martyr)\b")
_SACRO_SACRIFICIO_RE = re.compile(r"\b(?:sacrificio|sacrifice)\b")
_SACRO_SACRIFICIO_EXCLUDE: tuple[str, ...] = (
    "munequero",
    "dolly",
    "poupesque",
    "bonecal",
    "animal",
    "ghul",
    "goules",
    "carnical",
    "supremo",
    "supreme",
    "rabioso",
    "enraged",
    "enrage",
    "furioso",
)


def _resolve_sacro_vfx_from_text(folded: str) -> str | None:
    if any(tok in folded for tok in _SACRO_CORAZON_TOKENS):
        return "sacro_corazon_sanguineo"
    if _SACRO_MARTIR_RE.search(folded):
        return "sacro_martir"
    if _SACRO_SACRIFICIO_RE.search(folded) and not any(ex in folded for ex in _SACRO_SACRIFICIO_EXCLUDE):
        return "sacro_sacrificio"
    return None


_UGINAK_WERE_TOKENS: tuple[str, ...] = (
    "uginikantropo",
    "were-ouginak",
    "were ouginak",
    "ougigarou",
    "kilorfisomem",
    "forma bestial eterna",
    "eternal animal form",
    "forme bestiale eternelle",
)
_UGINAK_RAGE_SPELL_RE = re.compile(r"^(?:rabia|fury|rage|raiva)$")


def _resolve_uginak_vfx_from_text(folded: str, *, allow_exact_rage_spell: bool = False) -> str | None:
    if any(tok in folded for tok in _UGINAK_WERE_TOKENS):
        return "uginak_were"
    if allow_exact_rage_spell and _UGINAK_RAGE_SPELL_RE.match(folded):
        return "uginak_were"
    return None


_ANUTROF_DRHELL_TOKENS: tuple[str, ...] = (
    "perforserker",
    "perforoserker",
    "drhellzerker",
    "phorzerker",
    "phorserker",
    "perforzerker",
)
_ANUTROF_CYCLE_ORDER: tuple[int, ...] = (5, 1, 2, 3, 4)


def _resolve_anutrof_drhell_key(state_level: int = 0, variant_cycle: int = 0) -> str:
    lvl = int(state_level or 0)
    if 2 <= lvl <= 5:
        stage = lvl
    elif lvl >= 6:
        if lvl < 50:
            stage = 1
        elif lvl < 100:
            stage = 2
        elif lvl < 150:
            stage = 3
        elif lvl < 200:
            stage = 4
        else:
            stage = 5
    else:
        stage = _ANUTROF_CYCLE_ORDER[int(variant_cycle or 0) % len(_ANUTROF_CYCLE_ORDER)]
    return f"anutrof_drhell_{stage}"


_STEAMER_STEAMERATOR_TOKENS: tuple[str, ...] = (
    "steamerator",
    "fogginator",
    "steamerador",
)
_STEAMER_CANONERO_TOKENS: tuple[str, ...] = (
    "canonero",
    "gunner",
    "canonnier",
    "canhoneiro",
)
_STEAMER_TORRETA_RE = re.compile(r"(?:\b(?:torreta|turret|tourelle)\b|^torre$)")


def _resolve_steamer_vfx_from_text(folded: str) -> str | None:
    if any(tok in folded for tok in _STEAMER_STEAMERATOR_TOKENS):
        return "steamer_steamerator"
    if any(tok in folded for tok in _STEAMER_CANONERO_TOKENS):
        return "steamer_canonero"
    if _STEAMER_TORRETA_RE.search(folded):
        return "steamer_torreta"
    return None


def _resolve_zobal_mask_from_text(folded: str) -> str | None:
    if any(tok in folded for tok in _ZOBAL_SAIKOPAT_TOKENS):
        return "zobal_saikopat"
    if any(tok in folded for tok in _ZOBAL_ESKERDIKAT_TOKENS):
        return "zobal_eskerdikat"
    if any(tok in folded for tok in _ZOBAL_CLASSIC_TOKENS):
        return "zobal_classic"
    return None


def infer_breed_from_state_text(state_name: str) -> int | None:
    """Infer player breed_id from unmistakable class-exclusive states (survives mid-fight log rotation)."""
    folded = _fold_text(state_name)
    if not folded:
        return None
    if folded == "aurora" or any(
        tok in folded
        for tok in (
            "belaura",
            "bellaura",
            "potencia draconica",
            "carga draconica",
            "draconic power",
            "draconic charge",
            "puissance draconique",
            "charge draconique",
        )
    ):
        return 20
    if any(tok in folded for tok in _SACRO_CORAZON_TOKENS):
        return 11
    if any(
        tok in folded
        for tok in (
            "coagulac",
            "coagulat",
            "rechazo a la muerte",
            "clinging to life",
            "cling to life",
            "refus de la mort",
            "agarrado a vida",
        )
    ):
        return 11
    if any(tok in folded for tok in _OSAMODAS_DRAGON_TOKENS + _OSAMODAS_JAMAJAM_TOKENS):
        return 2
    if _resolve_zobal_mask_from_text(folded) is not None:
        return 14
    if any(tok in folded for tok in ("uginikantropo", "were-ouginak", "were ouginak", "ougigarou", "kilorfisomem")):
        return 15
    if any(tok in folded for tok in _ANUTROF_DRHELL_TOKENS):
        return 3
    if any(tok in folded for tok in _STEAMER_STEAMERATOR_TOKENS + _STEAMER_CANONERO_TOKENS) or any(
        tok in folded for tok in ("torreta", "turret", "tourelle")
    ):
        return 16
    return None


def resolve_class_state_vfx(
    breed_id: int | None,
    state_name: str,
    is_aura: bool = False,
    delta: int = 0,
    active_dragon: str = "",
    player_sex: int = 0,
    state_level: int = 0,
    variant_cycle: int = 0,
) -> tuple[str | None, str]:
    """Map a local player aura/state line to (vfx_key, updated_active_dragon)."""
    eff_breed = breed_id if breed_id in SUPPORTED_VFX_BREEDS else infer_breed_from_state_text(state_name)
    if eff_breed not in SUPPORTED_VFX_BREEDS:
        return (None, active_dragon)
    folded = _fold_text(state_name)
    if not folded:
        return (None, active_dragon)

    if eff_breed == 20:  # Belíade: arm active Belaura color ONLY (activates strictly on Aurora or end-of-turn!)
        direct = resolve_beliade_dragon_from_text(folded)
        if direct:
            return (None, direct)
        return (None, active_dragon)

    if eff_breed == 11:  # Sacrógrito (strictly Corazón Sanguíneo, Mártir, or Sacrificio)
        s_vfx = _resolve_sacro_vfx_from_text(folded)
        if s_vfx:
            return (s_vfx, active_dragon)
        return (None, active_dragon)

    if eff_breed == 2:  # Osamodas (strictly Dragon Form / Symbiosa or Jamajam state)
        if any(tok in folded for tok in _OSAMODAS_DRAGON_TOKENS):
            return ("osamodas_dragon_f" if int(player_sex or 0) == 1 else "osamodas_dragon_m", active_dragon)
        if any(tok in folded for tok in _OSAMODAS_JAMAJAM_TOKENS):
            return ("osamodas_jamajam", active_dragon)
    if eff_breed == 14:  # Zobal (strictly equipping one of the 3 signature masks)
        z_mask = _resolve_zobal_mask_from_text(folded)
        if z_mask:
            return (z_mask, active_dragon)
    if eff_breed == 15:  # Uginak (strictly Were-Ouginak / Uginikántropo transformation — zero minor Rabia stack spam!)
        u_vfx = _resolve_uginak_vfx_from_text(folded, allow_exact_rage_spell=False)
        if u_vfx:
            return (u_vfx, active_dragon)
    if eff_breed == 3:  # Anutrof (strictly Perfórserker / Drhellzerker transformation — zero spam on shovels/mines!)
        if any(tok in folded for tok in _ANUTROF_DRHELL_TOKENS):
            return (_resolve_anutrof_drhell_key(state_level=state_level, variant_cycle=variant_cycle), active_dragon)
    if eff_breed == 16:  # Steamer (strictly Steamerator, Cañonero, or Torreta — zero basic-spell spam!)
        stm_vfx = _resolve_steamer_vfx_from_text(folded)
        if stm_vfx:
            return (stm_vfx, active_dragon)
    return (None, active_dragon)


def resolve_class_action_vfx(
    breed_id: int | None,
    trigger: str,
    *,
    active_dragon: str = "",
    element: str = "",
    hp_dmg: int = 0,
    spell_name: str = "",
    player_sex: int = 0,
    variant_cycle: int = 0,
) -> str | None:
    """Map dedicated class combat actions (summon, signature spell, damage_taken, armor, crit, enemy_ko) to VFX."""
    eff_breed = breed_id if breed_id in SUPPORTED_VFX_BREEDS else (
        infer_breed_from_state_text(spell_name) if spell_name else None
    )
    if eff_breed == 20:  # Belíade: strictly when Belaura activates (Aurora cast OR end-of-turn without Aurora!)
        if trigger == "player_spell" and spell_name and _fold_text(spell_name) == "aurora":
            return active_dragon if active_dragon in CLASS_VFX_SPECS else "beliade_aguabrial"
        if trigger == "turn_end" and active_dragon in CLASS_VFX_SPECS:
            return active_dragon
        return None
    if eff_breed == 11:  # Sacrógrito (strictly Corazón Sanguíneo, Mártir, or Sacrificio — zero basic-hit spam!)
        if trigger == "player_spell" and spell_name:
            return _resolve_sacro_vfx_from_text(_fold_text(spell_name))
        return None
    if eff_breed == 2:  # Osamodas (strictly summon or Dragon Form / Symbiosa / Jamajam cast — zero basic-hit spam)
        if trigger == "player_summon":
            return "osamodas_jamajam"
        if trigger == "player_spell" and spell_name:
            folded = _fold_text(spell_name)
            if any(tok in folded for tok in _OSAMODAS_DRAGON_TOKENS):
                return "osamodas_dragon_f" if int(player_sex or 0) == 1 else "osamodas_dragon_m"
            if any(tok in folded for tok in _OSAMODAS_JAMAJAM_TOKENS):
                return "osamodas_jamajam"
        return None
    if eff_breed == 14:  # Zobal (strictly mask cast — zero spam on attacks/heals/armor)
        if trigger == "player_spell" and spell_name:
            return _resolve_zobal_mask_from_text(_fold_text(spell_name))
    if eff_breed == 15:  # Uginak (strictly Uginikántropo / exact Rabia transformation spell — zero basic-hit spam!)
        if trigger == "player_spell" and spell_name:
            return _resolve_uginak_vfx_from_text(_fold_text(spell_name), allow_exact_rage_spell=True)
    if eff_breed == 3:  # Anutrof (strictly Perfórserker / Drhellzerker transformation — zero spam on shovels/mines!)
        if trigger == "player_spell" and spell_name:
            folded = _fold_text(spell_name)
            if any(tok in folded for tok in _ANUTROF_DRHELL_TOKENS):
                return _resolve_anutrof_drhell_key(state_level=0, variant_cycle=variant_cycle)
    if eff_breed == 16:  # Steamer (strictly Steamerator, Cañonero, or Torreta — zero basic-spell spam!)
        if trigger == "player_spell" and spell_name:
            return _resolve_steamer_vfx_from_text(_fold_text(spell_name))
        if trigger == "player_summon" and spell_name:
            if _STEAMER_TORRETA_RE.search(_fold_text(spell_name)):
                return "steamer_torreta"
    return None


def preview_choices_for_ui(lang: str | None = None) -> list[tuple[str, str]]:
    """Return [(key, display_label), ...] for the Modos preview dropdown."""
    lc = lang or get_language()
    auto_lbl = {
        "es": "Auto (mi clase)",
        "en": "Auto (my class)",
        "fr": "Auto (ma classe)",
        "pt": "Auto (minha classe)",
    }.get(lc, "Auto (my class)")
    breed_labels = {
        20: {"es": "Belíade", "en": "Bellaphone", "fr": "Bellaphone", "pt": "Beléfone"},
        11: {"es": "Sacrógrito", "en": "Sacrier", "fr": "Sacrieur", "pt": "Sacrier"},
        2: {"es": "Osamodas", "en": "Osamodas", "fr": "Osamodas", "pt": "Osamodas"},
        14: {"es": "Zobal", "en": "Masqueraider", "fr": "Zobal", "pt": "Zobal"},
        15: {"es": "Uginak", "en": "Ouginak", "fr": "Ouginak", "pt": "Kilorf"},
        3: {"es": "Anutrof", "en": "Enutrof", "fr": "Enutrof", "pt": "Enutrof"},
        16: {"es": "Steamer", "en": "Foggernaut", "fr": "Steamer", "pt": "Steamer"},
    }
    rows: list[tuple[str, str]] = [("auto", auto_lbl)]
    for key in CLASS_VFX_ORDER:
        spec = CLASS_VFX_SPECS[key]
        cls_lbl = breed_labels.get(spec.breed_id, {}).get(lc, "Class")
        t_lbl = spec.title_i18n.get(lc, spec.title_i18n["es"]).title()
        if key == "osamodas_dragon_m":
            t_lbl = f"{t_lbl} (♂)"
        elif key == "osamodas_dragon_f":
            t_lbl = f"{t_lbl} (♀)"
        rows.append((key, f"{cls_lbl} · {t_lbl}"))
    return rows


class ClassVfxOverlayWindow(QWidget):
    """Click-through peripheral animated spritesheet class VFX overlay (60 FPS cached frames, 0% CPU idle)."""

    _PARTICLE_SEEDS: tuple[tuple[float, float, float, float, float], ...] = (
        (0.08, 0.25, 1.05, 5.5, 0.0),
        (0.16, 0.42, 0.92, 4.2, 0.14),
        (0.24, 0.30, 1.18, 6.2, 0.28),
        (0.32, 0.55, 0.85, 3.8, 0.41),
        (0.41, 0.36, 1.12, 5.0, 0.55),
        (0.49, 0.62, 0.96, 4.5, 0.68),
        (0.57, 0.28, 1.24, 5.8, 0.82),
        (0.66, 0.48, 0.88, 3.6, 0.12),
        (0.74, 0.34, 1.08, 4.9, 0.36),
        (0.82, 0.58, 0.94, 4.0, 0.59),
        (0.89, 0.39, 1.15, 5.3, 0.74),
        (0.95, 0.52, 0.90, 3.9, 0.91),
        (0.21, 0.68, 1.02, 4.6, 0.23),
        (0.63, 0.66, 1.10, 4.3, 0.47),
    )

    def __init__(self, base_dir: Path | None = None) -> None:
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

        self._base_dir: Path = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
        # Cache pre-sliced animation frame tuples: (spec_key, mirror_x, mirror_y) -> tuple[QPixmap, ...]
        self._frames_cache: dict[tuple[str, bool, bool], tuple[QPixmap, ...]] = {}
        self._active_spec: ClassVfxSpec | None = None
        self._age: float = 0.0
        self._last_tick: float | None = None
        self._painted_once: bool = False
        self._last_trigger_wall: dict[str, float] = {}
        self._screen_index: int = 0
        self._demo_cycle_idx: int = 0

        self._anim_timer = QTimer(self)
        self._anim_timer.setTimerType(Qt.PreciseTimer)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick)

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

    def _resolve_sprite_path(self, filename: str) -> tuple[Path | None, bool]:
        """Resolve spritesheet path, returning (path, is_spritesheet)."""
        if not filename:
            return (None, False)
        meipass = getattr(sys, "_MEIPASS", None)
        roots: list[Path] = []
        if meipass:
            roots.append(Path(meipass) / "skins" / "class_vfx")
        roots.append(self._base_dir / "skins" / "class_vfx")
        roots.append(Path(__file__).resolve().parent / "skins" / "class_vfx")
        for r in roots:
            p = r / filename
            if p.is_file():
                return (p, True)
        fb = _SHEET_FALLBACK_SPRITES.get(filename)
        if fb:
            for r in roots:
                p = r / fb
                if p.is_file():
                    return (p, False)
        return (None, False)

    def _get_frames(
        self, spec: ClassVfxSpec, mirror_x: bool = False, mirror_y: bool = False
    ) -> tuple[QPixmap, ...]:
        """Load and pre-slice spritesheet frames once into bounded in-memory QPixmap tuple."""
        ckey = (spec.key, bool(mirror_x), bool(mirror_y))
        cached = self._frames_cache.get(ckey)
        if cached is not None:
            return cached
        p, is_sheet = self._resolve_sprite_path(spec.sprite_file)
        if p is None:
            self._frames_cache[ckey] = ()
            return ()
        pm = QPixmap(str(p))
        if pm.isNull():
            self._frames_cache[ckey] = ()
            return ()

        sx = -1.0 if mirror_x else 1.0
        sy = -1.0 if mirror_y else 1.0
        need_flip = bool(mirror_x or mirror_y)
        frames: list[QPixmap] = []
        cols = max(1, spec.sheet_cols) if is_sheet else 1
        rows = max(1, spec.sheet_rows) if is_sheet else 1
        if cols > 1 or rows > 1:
            cw = pm.width() // cols
            ch = pm.height() // rows
            for r in range(rows):
                for c in range(cols):
                    fr = pm.copy(c * cw, r * ch, cw, ch)
                    if need_flip:
                        fr = fr.transformed(QTransform().scale(sx, sy), Qt.SmoothTransformation)
                    frames.append(fr)
        else:
            fr = pm.transformed(QTransform().scale(sx, sy), Qt.SmoothTransformation) if need_flip else pm
            frames.append(fr)

        tup = tuple(frames)
        self._frames_cache[ckey] = tup
        return tup

    def _select_frame(self, spec: ClassVfxSpec, frames: tuple[QPixmap, ...], elapsed: float) -> QPixmap | None:
        """Select a single crisp opaque spritesheet frame (zero double-frame alpha flicker)."""
        if not frames:
            return None
        if len(frames) == 1:
            return frames[0]
        seq = spec.frame_seq or tuple(range(len(frames)))
        n = len(seq)
        prog = max(0.0, min(0.9999, elapsed / max(0.05, spec.duration_s)))
        idx = seq[min(n - 1, int(prog * n))]
        return frames[max(0, min(len(frames) - 1, idx))]

    def _screen_rect(self, screen_index: int) -> QRect:
        screens = QApplication.screens()
        if screens:
            idx = max(0, min(int(screen_index), len(screens) - 1))
            return screens[idx].geometry()
        return QRect(0, 0, 1280, 720)

    def trigger(
        self,
        vfx_key: str,
        *,
        screen_index: int = 0,
        cooldown_s: float = 0.0,
        now_wall: float | None = None,
        record_cooldown: bool = True,
    ) -> bool:
        """Start an animated class VFX burst on screen_index. Returns True iff triggered."""
        spec = CLASS_VFX_SPECS.get(str(vfx_key or ""))
        if spec is None:
            return False
        now = time.monotonic() if now_wall is None else float(now_wall)
        if cooldown_s > 0.0:
            prev = self._last_trigger_wall.get(spec.key, -999.0)
            if (now - prev) < cooldown_s:
                return False
        if record_cooldown:
            self._last_trigger_wall[spec.key] = now
        self._active_spec = spec
        self._age = 0.0
        self._last_tick = None
        self._painted_once = False
        self._screen_index = int(screen_index)

        rect = self._screen_rect(screen_index)
        if self.geometry() != rect:
            self.setGeometry(rect)
        self.show()
        self.raise_()
        if not self._anim_timer.isActive():
            self._anim_timer.start()
        self.update()
        return True

    def trigger_sample(
        self,
        variant_key: str = "auto",
        *,
        breed_id: int | None = None,
        active_dragon: str = "",
        player_sex: int = 0,
        screen_index: int = 0,
    ) -> str | None:
        """Trigger a specific class VFX or cycle cleanly through the active class's effects."""
        chosen = str(variant_key or "auto").strip()
        if chosen in CLASS_VFX_SPECS:
            self.trigger(chosen, screen_index=screen_index, cooldown_s=0.0, record_cooldown=False)
            return chosen

        if breed_id == 20:
            pool = [k for k in CLASS_VFX_ORDER if CLASS_VFX_SPECS[k].breed_id == 20]
            if active_dragon in pool and self._demo_cycle_idx == 0:
                chosen = active_dragon
            else:
                chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        elif breed_id == 11:
            pool = [k for k in CLASS_VFX_ORDER if CLASS_VFX_SPECS[k].breed_id == 11]
            chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        elif breed_id == 2:
            pool = ["osamodas_dragon_f" if int(player_sex or 0) == 1 else "osamodas_dragon_m", "osamodas_jamajam"]
            chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        elif breed_id == 14:
            pool = [k for k in CLASS_VFX_ORDER if CLASS_VFX_SPECS[k].breed_id == 14]
            chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        elif breed_id == 15:
            chosen = "uginak_were"
        elif breed_id == 3:
            pool = [k for k in CLASS_VFX_ORDER if CLASS_VFX_SPECS[k].breed_id == 3]
            chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        elif breed_id == 16:
            pool = [k for k in CLASS_VFX_ORDER if CLASS_VFX_SPECS[k].breed_id == 16]
            chosen = pool[self._demo_cycle_idx % len(pool)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(pool)
        else:
            chosen = CLASS_VFX_ORDER[self._demo_cycle_idx % len(CLASS_VFX_ORDER)]
            self._demo_cycle_idx = (self._demo_cycle_idx + 1) % len(CLASS_VFX_ORDER)
        self.trigger(chosen, screen_index=screen_index, cooldown_s=0.0, record_cooldown=False)
        return chosen

    def stop(self) -> None:
        self._anim_timer.stop()
        self._active_spec = None
        self._last_tick = None
        self.hide()

    def _tick(self) -> None:
        if self._active_spec is None:
            self.stop()
            return
        now = time.monotonic()
        if not self._painted_once:
            self._last_tick = now
            self.update()
            return
        if self._last_tick is None:
            self._last_tick = now
            self.update()
            return
        dt = min(0.035, max(0.0, now - self._last_tick))
        self._last_tick = now
        self._age += dt
        if self._age >= self._active_spec.duration_s:
            self.stop()
            return
        self.update()

    def _paint_particles(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        radius: float,
        t: float,
        style: str,
        acc: QColor,
        sec: QColor,
        alpha: float,
    ) -> None:
        if alpha <= 0.02:
            return
        p.save()
        for ang_f, rad_f, spd, sz, ph in self._PARTICLE_SEEDS:
            prog = (t * spd + ph) % 1.0
            fade = math.sin(prog * math.pi) * alpha
            if fade <= 0.02:
                continue
            ang = -2.35 + ang_f * 2.15
            dist = radius * (0.28 + rad_f * 0.72 + prog * 0.45)
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist - prog * (34.0 if style in ("fire", "shadow", "light") else 14.0)

            col = QColor(acc if (int(ph * 10) % 2 == 0) else sec)
            col.setAlpha(int(round(230 * fade)))
            p.setPen(Qt.NoPen)
            p.setBrush(col)

            if style == "water":
                p.save()
                p.translate(px, py)
                p.rotate(math.degrees(ang))
                p.drawEllipse(QPointF(0.0, 0.0), sz * 1.45, sz * 0.72)
                p.restore()
            elif style == "wind":
                p.setPen(QPen(col, max(1.4, sz * 0.45), Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(px - sz * 2.2, py + sz * 0.8), QPointF(px + sz * 2.4, py - sz * 0.9))
            elif style == "earth":
                dia = QPolygonF([
                    QPointF(px, py - sz * 1.1),
                    QPointF(px + sz * 0.85, py),
                    QPointF(px, py + sz * 1.1),
                    QPointF(px - sz * 0.85, py),
                ])
                p.drawPolygon(dia)
            elif style == "light":
                s_o = sz * 1.35
                s_i = sz * 0.35
                star = QPolygonF([
                    QPointF(px, py - s_o),
                    QPointF(px + s_i, py - s_i),
                    QPointF(px + s_o, py),
                    QPointF(px + s_i, py + s_i),
                    QPointF(px, py + s_o),
                    QPointF(px - s_i, py + s_i),
                    QPointF(px - s_o, py),
                    QPointF(px - s_i, py - s_i),
                ])
                p.drawPolygon(star)
            elif style.startswith("ink"):
                ink_c = QColor(14, 12, 18, int(round(238 * fade)))
                p.setBrush(ink_c)
                p.drawEllipse(QPointF(px, py), sz * 1.15, sz * 0.85)
                if int(ph * 10) % 3 == 0:
                    p.setBrush(col)
                    p.drawEllipse(QPointF(px, py), sz * 0.55, sz * 0.55)
            else:
                p.drawEllipse(QPointF(px, py), sz * 0.95, sz * 0.95)
        p.restore()

    def _paint_kxm_tag(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        title: str,
        subtitle: str,
        acc_hex: str,
        glint_t: float,
        alpha: float,
    ) -> None:
        acc, acc_hi, acc_lo, acc_glw = _smash_palette_from_hex(acc_hex)
        p.save()
        p.setOpacity(p.opacity() * alpha)
        _paint_smash_slash_ribbon(p, cx, cy + 2.0, 268.0, 22.0, acc, acc_hi, rot_deg=-5.5)

        t_glyph, t_rect = _get_smash_text_path(title, 19, 250.0)
        _paint_smash_vector_glyph(
            p,
            t_glyph,
            t_rect,
            cx,
            cy,
            1.0,
            -5.5,
            glint_t,
            1.0,
            stroke_scale=0.34,
            top_col=QColor("#fffef6"),
            mid_hi_col=acc_hi,
            mid_lo_col=acc,
            bot_col=acc_lo,
            glow_col=acc_glw,
        )

        if subtitle:
            p.save()
            p.translate(cx + 4.0, cy + 22.0)
            p.rotate(-5.5)
            f_sub = QFont("Segoe UI", 9, QFont.Black)
            f_sub.setPointSizeF(8.5)
            f_sub.setItalic(True)
            f_sub.setHintingPreference(QFont.PreferNoHinting)
            p.setFont(f_sub)
            fm = QFontMetricsF(f_sub)
            tw = fm.horizontalAdvance(subtitle)
            pw = tw + 18.0
            ph = 17.0
            sk = 4.0
            bx, by = -pw * 0.5, -ph * 0.5
            bp = QPainterPath()
            bp.moveTo(bx + sk, by)
            bp.lineTo(bx + pw, by)
            bp.lineTo(bx + pw - sk, by + ph)
            bp.lineTo(bx, by + ph)
            bp.closeSubpath()
            p.setBrush(QColor(10, 12, 20, 225))
            p.setPen(QPen(QColor(acc_hi.red(), acc_hi.green(), acc_hi.blue(), 195), 1.15))
            p.drawPath(bp)
            rect = QRectF(-pw * 0.5, -ph * 0.55, pw, ph * 1.08)
            p.setPen(QColor(3, 5, 10, 238))
            p.drawText(rect.translated(1.4, 1.6), Qt.AlignCenter, subtitle)
            p.setPen(acc_hi)
            p.drawText(rect, Qt.AlignCenter, subtitle)
            p.restore()
        p.restore()

    def _paint_dragon_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.28:
            u = el / 0.28
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.10 + 0.90 * e
            scale = 0.74 + 0.28 * e
            slide_x = (1.0 - e) * -54.0
            slide_y = (1.0 - e) * 40.0
        elif el < dur - 0.48:
            alpha = 1.0
            settle = max(0.0, 1.0 - (el - 0.28) / 0.24)
            scale = 1.0 + 0.025 * settle
            slide_x = 0.0
            slide_y = math.sin((el - 0.28) * 5.2) * 4.5
        else:
            u = min(1.0, (el - (dur - 0.48)) / 0.48)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.05 * e
            slide_x = e * 14.0
            slide_y = -e * 26.0

        acc = QColor(spec.accent_hex)
        sec = QColor(spec.secondary_hex)
        spr_size = min(335.0, max(230.0, min(w, h) * 0.36))
        cx = max(155.0, min(w * 0.155, 240.0)) + slide_x
        cy = h - spr_size * 0.54 - 38.0 + slide_y

        p.save()
        p.setOpacity(alpha)

        # 0. Belíade exclusive: elemental Belaura rising up BOTH left & right lateral screen edges!
        if spec.breed_id == 20:
            self._paint_beliade_lateral_aura(p, spec, w, h, el, dur, acc, sec)

        # 1. Soft feathered elemental aura bloom
        aura_r = spr_size * 0.76
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 115))
        aura.setColorAt(0.45, QColor(sec.red(), sec.green(), sec.blue(), 52))
        aura.setColorAt(0.82, QColor(8, 10, 18, 22))
        aura.setColorAt(1.0, QColor(8, 10, 18, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        # 2. Expanding entrance shockwave ring
        if 0.04 <= el <= 0.54:
            ru = (el - 0.04) / 0.50
            re = 1.0 - (1.0 - ru) ** 3
            ring_r = spr_size * (0.22 + 0.54 * re)
            rc = QColor(acc)
            rc.setAlpha(int(round(190 * (1.0 - ru))))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(rc, max(1.2, 4.5 * (1.0 - ru))))
            p.drawEllipse(QPointF(cx, cy), ring_r, ring_r)

        # 3. Crisp flicker-free animated Primordial Dragon spritesheet + 60 FPS continuous spring physics
        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            # Subtle 60 FPS organic wingbeat / roar squash-and-stretch + dynamic entrance swoop tilt
            breath = math.sin(el * 8.2)
            sx = 1.0 + 0.024 * breath
            sy = 1.0 - 0.020 * breath
            tilt_deg = (
                (-14.0 * ((1.0 - el / 0.28) ** 2))
                if el < 0.28
                else (math.sin((el - 0.28) * 5.0) * 2.4)
            )
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.rotate(tilt_deg)
            p.scale(sx, sy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        # 4. Elemental particle trails + synchronized kinetic accents in the OTHER 3 screen corners
        self._paint_particles(p, cx, cy, spr_size * 0.48, el / dur, spec.particle_style, acc, sec, alpha)
        self._paint_peripheral_corners(
            p,
            w,
            h,
            el,
            dur,
            acc,
            sec,
            spec.particle_style,
            spec.accent_hex,
            alpha,
            skip_corners=("bl",),
        )

        # 5. Open floating kxm Dragon Lineage Crest beneath dragon
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.26) / 0.52 if 0.26 <= el <= 0.78 else -1.0
        self._paint_kxm_tag(p, cx + 10.0, cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_beliade_lateral_aura(
        self,
        p: QPainter,
        spec: ClassVfxSpec,
        w: float,
        h: float,
        el: float,
        dur: float,
        acc: QColor,
        sec: QColor,
    ) -> None:
        """Belíade Belaura: elemental aura emerging HORIZONTALLY OUT from left & right edges and retracting smoothly back in."""
        style = spec.particle_style
        lat_w = min(168.0, max(108.0, w * 0.128))
        # Smooth emerge (0..0.38s) -> dynamic hold (0.38..1.24s) -> smooth retract back into lateral edges (1.24..dur)
        if el < 0.38:
            u = el / 0.38
            ext = 1.0 - (1.0 - u) ** 3
        elif el < dur - 0.68:
            ext = 1.0 + 0.055 * math.sin((el - 0.38) * 7.8)
        else:
            u = min(1.0, (el - (dur - 0.68)) / 0.68)
            ext = max(0.0, 1.0 - (u * u * (3.0 - 2.0 * u)))
        if ext <= 0.015:
            return

        cur_w = max(4.0, lat_w * ext)
        pulse = 0.86 + 0.14 * math.sin(el * 10.5)

        p.save()
        # 1. Elemental lateral atmosphere veil sliding OUT from left & right edges and pulling back in
        p.setPen(Qt.NoPen)
        for is_right in (False, True):
            x0 = w if is_right else 0.0
            x1 = (w - cur_w * 1.18) if is_right else (cur_w * 1.18)
            rect = QRectF(w - cur_w * 1.18, 0.0, cur_w * 1.18, h) if is_right else QRectF(0.0, 0.0, cur_w * 1.18, h)
            lg = QLinearGradient(QPointF(x0, h * 0.5), QPointF(x1, h * 0.5))
            if style == "light":
                lg.setColorAt(0.0, QColor(255, 255, 255, int(round(218 * pulse))))
                lg.setColorAt(0.32, QColor(148, 212, 255, int(round(138 * pulse))))
                lg.setColorAt(0.68, QColor(56, 128, 216, int(round(68 * pulse))))
                lg.setColorAt(1.0, QColor(36, 92, 182, 0))
            elif style == "shadow":
                lg.setColorAt(0.0, QColor(12, 3, 22, int(round(224 * pulse))))
                lg.setColorAt(0.34, QColor(118, 28, 186, int(round(150 * pulse))))
                lg.setColorAt(0.70, QColor(196, 84, 255, int(round(66 * pulse))))
                lg.setColorAt(1.0, QColor(42, 8, 68, 0))
            else:
                lg.setColorAt(0.0, QColor(sec.red(), sec.green(), sec.blue(), int(round(184 * pulse))))
                lg.setColorAt(0.38, QColor(acc.red(), acc.green(), acc.blue(), int(round(112 * pulse))))
                lg.setColorAt(0.75, QColor(acc.red(), acc.green(), acc.blue(), int(round(36 * pulse))))
                lg.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 0))
            p.setBrush(lg)
            p.drawRect(rect)

        # 2. Bespoke horizontal emerge-and-retract elemental geometry per Primordial Dragon
        if style == "water":
            # AGUABRIAL: dual layered turquoise ocean waves surging INWARD from left & right edges, then receding back out!
            steps = 28
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0

                def _water_layer(ph: float, depth_sc: float) -> tuple[QPainterPath, QPainterPath]:
                    pts: list[QPointF] = []
                    c_pts: list[QPointF] = []
                    for i in range(steps + 1):
                        y = h * (i / float(steps))
                        swell = 0.62 + 0.28 * math.sin(y * 0.022 - el * 9.5 + ph + s_idx * 1.7) + 0.16 * math.cos(y * 0.052 + el * 13.0)
                        th = max(2.0, cur_w * depth_sc * swell)
                        pts.append(QPointF(edge_x + inw * th, y))
                        c_pts.append(QPointF(edge_x + inw * (th * 0.80), y))
                    wp = QPainterPath()
                    wp.moveTo(edge_x, 0.0)
                    wp.lineTo(pts[0])
                    for i in range(1, len(pts) - 1):
                        mid = QPointF((pts[i].x() + pts[i + 1].x()) * 0.5, (pts[i].y() + pts[i + 1].y()) * 0.5)
                        wp.quadTo(pts[i], mid)
                    wp.lineTo(pts[-1])
                    wp.lineTo(edge_x, h)
                    wp.closeSubpath()
                    fp = QPainterPath()
                    fp.moveTo(c_pts[0])
                    for i in range(1, len(c_pts) - 1):
                        mid = QPointF((c_pts[i].x() + c_pts[i + 1].x()) * 0.5, (c_pts[i].y() + c_pts[i + 1].y()) * 0.5)
                        fp.quadTo(c_pts[i], mid)
                    fp.lineTo(c_pts[-1])
                    return wp, fp

                back_w, _ = _water_layer(1.4, 0.72)
                front_w, foam_w = _water_layer(0.0, 0.54)
                p.setPen(Qt.NoPen)
                g_b = QLinearGradient(QPointF(edge_x, 0.0), QPointF(edge_x + inw * cur_w, 0.0))
                g_b.setColorAt(0.0, QColor(10, 96, 158, 195))
                g_b.setColorAt(1.0, QColor(36, 206, 248, 128))
                p.setBrush(g_b)
                p.drawPath(back_w)
                g_f = QLinearGradient(QPointF(edge_x, 0.0), QPointF(edge_x + inw * cur_w * 0.75, 0.0))
                g_f.setColorAt(0.0, QColor(20, 156, 224, 208))
                g_f.setColorAt(1.0, QColor(118, 246, 255, 178))
                p.setBrush(g_f)
                p.drawPath(front_w)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(225, 253, 255, 205), 2.4, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(foam_w)

                # Glossy bubbles & droplets drifting horizontally out and pulling back with ext
                p.setPen(QPen(QColor(232, 255, 255, 220), 1.15))
                p.setBrush(QColor(156, 246, 255, 155))
                for k in range(11):
                    by = h * (0.06 + (k / 10.5) * 0.88) + math.sin(el * 5.0 + k) * 9.0
                    reach = cur_w * (0.35 + 0.78 * (((k * 29) % 10) / 9.0))
                    bx = edge_x + inw * reach
                    br = (2.6 + (k % 4) * 1.4) * min(1.0, ext * 1.25)
                    p.drawEllipse(QPointF(bx, by), br, br)

        elif style == "wind":
            # AERAFAL: sweeping emerald gale ribbons & real wind curls gusting INWARD from left/right edges, then receding back in!
            outer_wind = QPainterPath()
            inner_wind = QPainterPath()
            fleck_path = QPainterPath()
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                for g_i in range(6):
                    gy = h * (0.09 + g_i * 0.165) + math.sin(el * 5.2 + g_i * 1.4 + s_idx) * 12.0
                    g_len = cur_w * (0.76 + (g_i % 3) * 0.28)
                    tilt_y = (-24.0 if g_i % 2 == 0 else 24.0) + (g_i % 3 - 1) * 12.0
                    wave_y = (22.0 if g_i % 2 == 0 else -22.0) * (0.75 + 0.25 * math.sin(el * 9.0 + g_i))
                    x_tip = edge_x + inw * g_len
                    y_tip = gy + tilt_y
                    outer_wind.moveTo(edge_x, gy)
                    outer_wind.cubicTo(
                        edge_x + inw * (g_len * 0.36), gy - wave_y,
                        edge_x + inw * (g_len * 0.72), y_tip + wave_y * 0.85,
                        x_tip, y_tip,
                    )
                    cr = min(22.0, 17.0 * ext)
                    dir_y = -1.0 if g_i % 2 == 0 else 1.0
                    outer_wind.cubicTo(
                        x_tip + inw * cr, y_tip + dir_y * cr,
                        x_tip - inw * (cr * 0.75), y_tip + dir_y * (cr * 1.5),
                        x_tip - inw * (cr * 0.62), y_tip + dir_y * (cr * 0.45),
                    )
                    inner_wind.moveTo(edge_x, gy + 2.0)
                    inner_wind.cubicTo(
                        edge_x + inw * (g_len * 0.36), gy - wave_y * 0.85,
                        edge_x + inw * (g_len * 0.72), y_tip + wave_y * 0.70,
                        x_tip - inw * 4.0, y_tip,
                    )

                for k in range(10):
                    fy = h * (0.06 + (k / 9.5) * 0.88) + math.sin(el * 7.5 + k * 1.7) * 11.0
                    fx = edge_x + inw * (cur_w * (0.24 + ((k * 37) % 85) / 100.0))
                    fleck_path.moveTo(fx - inw * 6.0, fy)
                    fleck_path.lineTo(fx, fy - 3.6)
                    fleck_path.lineTo(fx + inw * 7.0, fy)
                    fleck_path.lineTo(fx, fy + 3.6)
                    fleck_path.closeSubpath()

            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(30, 214, 124, 168), 5.6, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(outer_wind)
            p.setPen(QPen(QColor(202, 255, 226, 232), 2.1, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(inner_wind)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(138, 255, 192, 218))
            p.drawPath(fleck_path)

        elif style == "fire":
            # IGNEMIKHAL: 3-tier blazing dragon flames flaring HORIZONTALLY INWARD from left & right edges, then retracting back in!
            f_out = QPainterPath()
            f_out.setFillRule(Qt.WindingFill)
            f_mid = QPainterPath()
            f_mid.setFillRule(Qt.WindingFill)
            f_core = QPainterPath()
            f_core.setFillRule(Qt.WindingFill)
            embers = QPainterPath()
            n_t = 13
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                for k in range(n_t):
                    by = h * ((k + 0.5) / float(n_t))
                    flick = 0.72 + 0.34 * math.sin(el * 17.0 + k * 1.65 + s_idx * 2.1)
                    h_inw = cur_w * (0.64 + 0.34 * (((k * 13) % 5) / 4.0)) * flick
                    sway_y = math.sin(el * 12.0 + k * 1.8) * 16.0
                    half_y = (h / float(n_t)) * 0.76

                    def _fire_tongue(target: QPainterPath, sc_x: float, sc_y: float) -> None:
                        hx = h_inw * sc_x
                        hy = half_y * sc_y
                        sy = sway_y * sc_x
                        p_bot = QPointF(edge_x, min(h, by + hy))
                        p_top = QPointF(edge_x, max(0.0, by - hy))
                        tip = QPointF(edge_x + inw * hx, by + sy)
                        c1 = QPointF(edge_x + inw * (hx * 0.45), by + hy * 0.32 + sy * 0.35)
                        c2 = QPointF(edge_x + inw * (hx * 0.45), by - hy * 0.32 + sy * 0.35)
                        target.moveTo(p_bot)
                        target.quadTo(c1, tip)
                        target.quadTo(c2, p_top)
                        target.closeSubpath()

                    _fire_tongue(f_out, 1.00, 1.00)
                    _fire_tongue(f_mid, 0.72, 0.78)
                    _fire_tongue(f_core, 0.44, 0.52)

                for k in range(11):
                    ey = h * (0.05 + (k / 10.5) * 0.90) + math.sin(el * 8.0 + k) * 9.0
                    ex = edge_x + inw * (cur_w * (0.42 + ((k * 29) % 72) / 100.0))
                    er = max(1.5, (4.2 - (k % 3) * 0.8) * min(1.0, ext * 1.25))
                    embers.addEllipse(QPointF(ex, ey), er * 1.55, er * 0.82)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(218, 42, 16, 168))
            p.drawPath(f_out)
            p.setBrush(QColor(255, 118, 28, 198))
            p.drawPath(f_mid)
            p.setBrush(QColor(255, 224, 88, 228))
            p.drawPath(f_core)
            p.setBrush(QColor(255, 228, 96, 232))
            p.drawPath(embers)

        elif style == "earth":
            # TERRAKOURIAL: billowing ochre dust clouds + faceted 3D rocks thrusting OUT from left & right edges, then retracting back in!
            pebbles = QPainterPath()
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                p.setPen(Qt.NoPen)
                # Soft billowing ochre-amber dust puffs emerging from the lateral walls behind the rocks
                for d_i in range(7):
                    dy = h * (0.07 + d_i * 0.14) + math.sin(el * 4.2 + d_i) * 8.0
                    dx = edge_x + inw * (cur_w * (0.22 + (d_i % 3) * 0.16))
                    dr = (32.0 + (d_i % 3) * 14.0) * (0.45 + 0.55 * min(1.0, ext))
                    dg = QRadialGradient(QPointF(dx, dy), dr)
                    dg.setColorAt(0.0, QColor(224, 158, 56, 118))
                    dg.setColorAt(0.55, QColor(148, 86, 28, 62))
                    dg.setColorAt(1.0, QColor(90, 48, 14, 0))
                    p.setBrush(dg)
                    p.drawEllipse(QPointF(dx, dy), dr * 1.25, dr * 0.85)

                # 9 faceted ochre-brown boulders emerging horizontally out of the left & right edges and pulling back in!
                for k in range(9):
                    ry = h * (0.07 + (k / 8.5) * 0.86) + math.sin(el * 3.8 + k) * 6.0
                    reach = cur_w * (0.24 + 0.70 * (((k * 37) % 10) / 9.0))
                    rx = edge_x + inw * reach
                    rad = (10.5 + (k % 4) * 5.4) * (0.45 + 0.55 * min(1.0, ext))
                    ang = el * (1.1 if k % 2 == 0 else -1.0) + k * 0.9
                    verts: list[QPointF] = []
                    for v_i in range(6):
                        va = ang + v_i * (math.tau / 6.0)
                        vr = rad * (0.76 + 0.34 * (((k + v_i * 3) % 4) / 3.0))
                        verts.append(QPointF(rx + math.cos(va) * vr, ry + math.sin(va) * vr))
                    rp = QPolygonF(verts)
                    p.setBrush(QColor(102, 66, 30, 238))
                    p.setPen(QPen(QColor(34, 18, 8, 235), 1.5, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin))
                    p.drawPolygon(rp)
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(232, 174, 76, 224))
                    p.drawPolygon(QPolygonF([verts[0], verts[1], verts[2], QPointF(rx, ry)]))
                    p.setBrush(QColor(58, 34, 14, 195))
                    p.drawPolygon(QPolygonF([verts[3], verts[4], verts[5], QPointF(rx, ry)]))

                for k in range(14):
                    py = h * (0.05 + (k / 13.5) * 0.90)
                    px = edge_x + inw * (cur_w * (0.18 + ((k * 43) % 88) / 100.0))
                    pebbles.addRect(QRectF(px - 2.6, py - 2.6, 5.2, 5.2))

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(246, 198, 96, 215))
            p.drawPath(pebbles)

        elif style == "light":
            # DARDONDAKAL: feathered celestial pure-white rays with cool sky-blue shadows streaming HORIZONTALLY INWARD and retracting back!
            stars = QPainterPath()
            p.setPen(Qt.NoPen)
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                for r_i in range(7):
                    yr = h * (0.08 + r_i * 0.14) + math.sin(el * 3.4 + r_i) * 6.0
                    r_len = cur_w * (0.88 + (r_i % 3) * 0.28)
                    x_tip = edge_x + inw * r_len
                    bh = 10.5 + (r_i % 2) * 5.0

                    # Cool sky-blue shadowed outer light shaft fading cleanly inward
                    bg_ray = QLinearGradient(QPointF(edge_x, yr), QPointF(x_tip, yr))
                    bg_ray.setColorAt(0.0, QColor(88, 168, 250, 178))
                    bg_ray.setColorAt(0.55, QColor(58, 134, 232, 128))
                    bg_ray.setColorAt(1.0, QColor(120, 198, 255, 0))
                    sp_b = QPainterPath()
                    sp_b.moveTo(edge_x, yr - bh)
                    sp_b.quadTo(edge_x + inw * (r_len * 0.52), yr - bh * 0.45, x_tip, yr)
                    sp_b.quadTo(edge_x + inw * (r_len * 0.52), yr + bh * 0.45, edge_x, yr + bh)
                    sp_b.closeSubpath()
                    p.setBrush(bg_ray)
                    p.drawPath(sp_b)

                    # Radiant pure-white celestial inner beam
                    wg_ray = QLinearGradient(QPointF(edge_x, yr), QPointF(x_tip, yr))
                    wg_ray.setColorAt(0.0, QColor(255, 255, 255, 242))
                    wg_ray.setColorAt(0.62, QColor(246, 252, 255, 212))
                    wg_ray.setColorAt(1.0, QColor(255, 255, 255, 0))
                    wh = bh * 0.46
                    sp_w = QPainterPath()
                    sp_w.moveTo(edge_x, yr - wh)
                    sp_w.quadTo(edge_x + inw * (r_len * 0.5), yr - wh * 0.4, x_tip - inw * 10.0, yr)
                    sp_w.quadTo(edge_x + inw * (r_len * 0.5), yr + wh * 0.4, edge_x, yr + wh)
                    sp_w.closeSubpath()
                    p.setBrush(wg_ray)
                    p.drawPath(sp_w)

                for k in range(10):
                    sy = h * (0.06 + (k / 9.5) * 0.88) + math.sin(el * 4.5 + k) * 8.0
                    sx = edge_x + inw * (cur_w * (0.22 + ((k * 31) % 85) / 100.0))
                    sr = (4.8 + (k % 3) * 2.8) * min(1.0, ext * 1.2)
                    stars.moveTo(sx, sy - sr)
                    stars.lineTo(sx + sr * 0.26, sy - sr * 0.26)
                    stars.lineTo(sx + sr, sy)
                    stars.lineTo(sx + sr * 0.26, sy + sr * 0.26)
                    stars.lineTo(sx, sy + sr)
                    stars.lineTo(sx - sr * 0.26, sy + sr * 0.26)
                    stars.lineTo(sx - sr, sy)
                    stars.lineTo(sx - sr * 0.26, sy - sr * 0.26)
                    stars.closeSubpath()

            p.setPen(QPen(QColor(255, 255, 255, int(round(238 * min(1.0, ext * 1.3)))), 3.0))
            p.drawLine(QPointF(1.5, 0.0), QPointF(1.5, h))
            p.drawLine(QPointF(w - 1.5, 0.0), QPointF(w - 1.5, h))
            p.setPen(QPen(QColor(102, 186, 255, 215), 1.2))
            p.setBrush(QColor(255, 255, 255, 245))
            p.drawPath(stars)

        else:
            # GROUGALORASALAR (shadow): dark churning shadow miasma & spectral purple tendrils reaching HORIZONTALLY INWARD and retracting back!
            miasma_dark = QPainterPath()
            miasma_dark.setFillRule(Qt.WindingFill)
            miasma_purple = QPainterPath()
            miasma_purple.setFillRule(Qt.WindingFill)
            tendrils = QPainterPath()
            mot_path = QPainterPath()

            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                p.setPen(Qt.NoPen)
                for k in range(10):
                    my = h * (0.06 + (k / 9.5) * 0.88) + math.sin(el * 4.5 + k * 1.4 + s_idx) * 11.0
                    mx = edge_x + inw * (cur_w * (0.18 + ((k * 23) % 52) / 100.0))
                    rr = (34.0 + (k % 4) * 12.0) * (0.45 + 0.55 * min(1.0, ext))
                    sg = QRadialGradient(QPointF(mx, my), rr)
                    sg.setColorAt(0.0, QColor(10, 2, 18, 218))
                    sg.setColorAt(0.45, QColor(42, 10, 74, 172))
                    sg.setColorAt(0.78, QColor(158, 48, 238, 88))
                    sg.setColorAt(1.0, QColor(120, 24, 190, 0))
                    p.setBrush(sg)
                    p.drawEllipse(QPointF(mx, my), rr * 1.15, rr * 0.92)

                n_w = 12
                for k in range(n_w):
                    by = h * ((k + 0.5) / float(n_w))
                    sway = math.sin(el * 10.5 + k * 1.7 + s_idx * 2.0)
                    h_inw = cur_w * (0.48 + 0.34 * (((k * 11) % 5) / 4.0)) * (0.82 + 0.22 * sway)
                    curl_y = math.cos(el * 8.5 + k) * 22.0
                    hy = (h / float(n_w)) * 0.84
                    tip_p = QPointF(edge_x + inw * (h_inw * 1.12), by + curl_y)
                    miasma_purple.moveTo(edge_x, min(h, by + hy))
                    miasma_purple.quadTo(edge_x + inw * (h_inw * 0.62), by + hy * 0.22 + curl_y * 0.4, tip_p.x(), tip_p.y())
                    miasma_purple.quadTo(edge_x + inw * (h_inw * 0.38), by - hy * 0.36 + curl_y * 0.4, edge_x, max(0.0, by - hy))
                    miasma_purple.closeSubpath()
                    tip_d = QPointF(edge_x + inw * (h_inw * 0.72), by + curl_y * 0.72)
                    miasma_dark.moveTo(edge_x, min(h, by + hy * 0.76))
                    miasma_dark.quadTo(edge_x + inw * (h_inw * 0.42), by + hy * 0.16 + curl_y * 0.3, tip_d.x(), tip_d.y())
                    miasma_dark.quadTo(edge_x + inw * (h_inw * 0.22), by - hy * 0.28 + curl_y * 0.3, edge_x, max(0.0, by - hy * 0.76))
                    miasma_dark.closeSubpath()

                for t_i in range(6):
                    ty = h * (0.09 + t_i * 0.165) + math.sin(el * 5.2 + t_i) * 10.0
                    t_len = cur_w * (0.82 + (t_i % 3) * 0.24)
                    drift_y = (-34.0 if t_i % 2 == 0 else 30.0) + math.sin(el * 4.5 + t_i * 1.3) * 14.0
                    wy = (28.0 if t_i % 2 == 0 else -28.0)
                    tendrils.moveTo(edge_x, ty)
                    tendrils.cubicTo(
                        edge_x + inw * (t_len * 0.34), ty - wy,
                        edge_x + inw * (t_len * 0.68), ty + drift_y + wy * 0.7,
                        edge_x + inw * t_len, ty + drift_y,
                    )

                for k in range(10):
                    py = h * (0.06 + (k / 9.5) * 0.88) + math.sin(el * 6.5 + k) * 9.0
                    px = edge_x + inw * (cur_w * (0.26 + ((k * 37) % 78) / 100.0))
                    pr = max(1.6, 4.2 * min(1.0, ext * 1.25))
                    mot_path.addEllipse(QPointF(px, py), pr * 1.35, pr)

            p.setPen(Qt.NoPen)
            p.setBrush(QColor(156, 48, 240, 154))
            p.drawPath(miasma_purple)
            p.setBrush(QColor(14, 4, 26, 208))
            p.drawPath(miasma_dark)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(214, 118, 255, 222), 3.0, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(tendrils)
            p.setPen(QPen(QColor(246, 72, 148, 165), 1.3, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(tendrils)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(216, 128, 255, 212))
            p.drawPath(mot_path)

        p.restore()

    def _paint_peripheral_corners(
        self,
        p: QPainter,
        w: float,
        h: float,
        el: float,
        dur: float,
        acc: QColor,
        sec: QColor,
        style: str,
        acc_hex: str,
        alpha: float,
        skip_corners: tuple[str, ...] = (),
    ) -> None:
        """Frame the remaining 2-3 screen corners with feathered glow, Smash slashes, and particles (center 100% clear)."""
        if alpha <= 0.03:
            return
        pulse = 0.80 + 0.20 * math.sin(el * 9.5)
        rad = min(280.0, max(175.0, min(w, h) * 0.28))
        corners = {
            "tl": (0.0, 0.0, 28.0),
            "tr": (w, 0.0, -28.0),
            "bl": (0.0, h, -28.0),
            "br": (w, h, 28.0),
        }
        p.save()
        for cid, (cx, cy, rot) in corners.items():
            if cid in skip_corners:
                continue
            cg = QRadialGradient(QPointF(cx, cy), rad)
            cg.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), int(round(92 * pulse))))
            cg.setColorAt(0.45, QColor(sec.red(), sec.green(), sec.blue(), int(round(38 * pulse))))
            cg.setColorAt(1.0, QColor(8, 10, 18, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx, cy), rad, rad)

        # Diagonal Smash kinetic slash accents in opposite corners on entrance impact (0.04..0.78s)
        if 0.04 <= el <= 0.78:
            su = min(1.0, (el - 0.04) / 0.24)
            s_alpha = max(0.0, 1.0 - max(0.0, (el - 0.30) / 0.48))
            if s_alpha > 0.02:
                _, acc_hi, _, _ = _smash_palette_from_hex(acc_hex)
                p.save()
                p.setOpacity(p.opacity() * s_alpha * 0.88)
                for cid, (cx, cy, rot) in corners.items():
                    if cid in skip_corners:
                        continue
                    dx = 96.0 if cx == 0.0 else -96.0
                    dy = 64.0 if cy == 0.0 else -64.0
                    _paint_smash_slash_ribbon(p, cx + dx, cy + dy, 210.0 * su, 11.0, acc, acc_hi, rot_deg=rot)
                p.restore()

        # Subtle opposite-corner elemental particles (never crossing center battlefield)
        for cid in ("tr", "br", "tl"):
            if cid in skip_corners:
                continue
            cx, cy, _ = corners[cid]
            px = cx + (68.0 if cx == 0.0 else -68.0)
            py = cy + (68.0 if cy == 0.0 else -68.0)
            p.save()
            p.translate(px, py)
            if cx > 0.0:
                p.scale(-1.0, 1.0)
            if cy == 0.0:
                p.scale(1.0, -1.0)
            self._paint_particles(p, 0.0, 0.0, rad * 0.44, (el / dur + (0.29 if cid == "tr" else 0.61)) % 1.0, style, acc, sec, alpha * 0.72)
            p.restore()
            break  # Keep opposite-corner particles crisp and lightweight
        p.restore()

    def _paint_half_mask_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Persona/Smash-style dramatic half-mask edge cut-in peeking from the left or right screen border."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        is_right = spec.kind == "half_mask_right"
        spr_size = min(520.0, max(340.0, h * 0.56))

        if el < 0.24:
            u = el / 0.24
            # Punchy ease-out-back overshoot so the half-mask snaps sharply out from the screen edge
            c1 = 1.35
            c3 = c1 + 1.0
            e = 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)
            alpha = min(1.0, 0.15 + 0.85 * min(1.0, u * 1.4))
            slide = (1.0 - e) * spr_size * 0.54
            scale = 0.90 + 0.10 * min(1.0, u)
        elif el < dur - 0.42:
            alpha = 1.0
            slide = 0.0
            scale = 1.0 + 0.018 * math.sin((el - 0.24) * 6.5)
        else:
            u = min(1.0, (el - (dur - 0.42)) / 0.42)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            slide = e * spr_size * 0.58
            scale = 1.0 + 0.03 * e

        acc = QColor(spec.accent_hex)
        sec = QColor(spec.secondary_hex)
        cy = h * 0.48
        # Center sits right at the screen border (+/- slight peek offset) -> ~52% of the mask peeks in cleanly!
        edge_x = w if is_right else 0.0
        cx = (w - 14.0 + slide) if is_right else (14.0 - slide)

        p.save()
        p.setOpacity(alpha)

        # 1. Deep comic-book theatrical vignette blooming along the active screen edge (exact Maskemane mood!)
        vig_r = spr_size * 1.05
        vig = QRadialGradient(QPointF(edge_x, cy), vig_r)
        vig.setColorAt(0.0, QColor(acc.red(), acc.green(), acc.blue(), 145))
        vig.setColorAt(0.38, QColor(14, 6, 12, 150))
        vig.setColorAt(0.68, QColor(8, 5, 10, 48))
        vig.setColorAt(0.88, QColor(8, 5, 10, 10))
        vig.setColorAt(1.0, QColor(8, 5, 10, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(vig)
        p.drawEllipse(QPointF(edge_x, cy), vig_r * 0.88, vig_r * 1.08)

        # 2. Opposite-side corners come alive with synchronized slashes, corner glow, and particles
        skip = ("tr", "br") if is_right else ("tl", "bl")
        self._paint_peripheral_corners(p, w, h, el, dur, acc, sec, spec.particle_style, spec.accent_hex, alpha, skip_corners=skip)

        # 3. Huge crisp 16-frame animated canon Zobal mask peeking half out of the screen edge!
        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            base_tilt = -5.5 if is_right else 5.5
            tremor = (
                math.sin(el * 38.0) * (2.6 if spec.key == "zobal_saikopat" else 1.8) * max(0.0, 1.0 - el / 0.42)
                if el < 0.42
                else math.sin(el * 4.5) * 1.4
            )
            p.save()
            p.translate(cx, cy)
            p.rotate(base_tilt + tremor * 0.35)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        # 4. Crisp particles drifting near the peeking half-mask edge
        p_cx = (w - spr_size * 0.26) if is_right else (spr_size * 0.26)
        self._paint_particles(p, p_cx, cy, spr_size * 0.38, el / dur, spec.particle_style, acc, sec, alpha)

        # 5. Open floating kxm Mask Callout beside the lower edge of the peeking mask
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.22) / 0.50 if 0.22 <= el <= 0.72 else -1.0
        tag_x = (w - max(155.0, spr_size * 0.36)) if is_right else max(155.0, spr_size * 0.36)
        self._paint_kxm_tag(p, tag_x, min(h - 62.0, cy + spr_size * 0.42), title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_sacro_blood_wave_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Corazón Sanguíneo: high-craft layered gradient vector blood waves crashing along all 4 borders -> colliding top-right."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.24:
            u = el / 0.24
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.14 + 0.86 * e
            scale = 0.72 + 0.30 * e
        elif el < dur - 0.44:
            alpha = 1.0
            scale = 1.0 + 0.045 * max(0.0, math.sin((el - 0.24) * 10.5)) ** 2
        else:
            u = min(1.0, (el - (dur - 0.44)) / 0.44)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.04 * e

        acc = QColor(spec.accent_hex)
        spr_size = min(300.0, max(210.0, min(w, h) * 0.33))
        cx = max(148.0, min(w * 0.145, 220.0))
        cy = h - spr_size * 0.54 - 38.0

        p.save()
        p.setOpacity(alpha)

        # 1. Dual 3-layer shader-style liquid crimson waves racing from bottom-left (0,h) -> colliding at top-right (w,0)
        #    NO harsh flat black outlines — pure multi-stop arterial depth gradients + translucent fluid crests + glossy sheen!
        total_len = w + h
        prog = max(0.0, min(1.0, (el - 0.04) / 0.98))
        head_dist = total_len * (1.0 - (1.0 - prog) ** 1.32)
        base_thick = max(32.0, min(56.0, min(w, h) * 0.064))

        def _perim(d: float, cw: bool) -> tuple[QPointF, QPointF, QPointF]:
            if cw:
                if d <= h:
                    pt = QPointF(0.0, h - d)
                    inw, tan = QPointF(1.0, 0.0), QPointF(0.0, -1.0)
                    if h - d < 54.0:
                        k = 1.0 - (h - d) / 54.0
                        inw = QPointF(1.0, k * 0.78)
                else:
                    u = min(w, d - h)
                    pt = QPointF(u, 0.0)
                    inw, tan = QPointF(0.0, 1.0), QPointF(1.0, 0.0)
                    if u < 54.0:
                        k = 1.0 - u / 54.0
                        inw = QPointF(k * 0.78, 1.0)
            else:
                if d <= w:
                    pt = QPointF(d, h)
                    inw, tan = QPointF(0.0, -1.0), QPointF(1.0, 0.0)
                    if w - d < 54.0:
                        k = 1.0 - (w - d) / 54.0
                        inw = QPointF(-k * 0.78, -1.0)
                else:
                    u = min(h, d - w)
                    pt = QPointF(w, h - u)
                    inw, tan = QPointF(-1.0, 0.0), QPointF(0.0, -1.0)
                    if u < 54.0:
                        k = 1.0 - u / 54.0
                        inw = QPointF(-1.0, -k * 0.78)
            return pt, inw, tan

        def _smooth_open(pts: list[QPointF]) -> QPainterPath:
            path = QPainterPath()
            if not pts:
                return path
            path.moveTo(pts[0])
            for idx in range(1, len(pts) - 1):
                mid = QPointF((pts[idx].x() + pts[idx + 1].x()) * 0.5, (pts[idx].y() + pts[idx + 1].y()) * 0.5)
                path.quadTo(pts[idx], mid)
            if len(pts) > 1:
                path.lineTo(pts[-1])
            return path

        def _wave_ribbon(cw: bool, ph_off: float, speed_mul: float, thick_mul: float, curl_mul: float) -> tuple[QPainterPath, QPainterPath]:
            steps = 58
            outer_pts: list[QPointF] = []
            inner_pts: list[QPointF] = []
            sheen_pts: list[QPointF] = []
            for i in range(steps + 1):
                frac = i / float(steps)
                d = head_dist * frac
                pt, inw, tan = _perim(d, cw)
                outer_pts.append(pt)
                tail_env = min(1.0, frac * 6.0)
                if prog < 0.995:
                    head_taper = min(1.0, max(0.0, (1.0 - frac) / 0.14)) ** 0.65
                    head_surge = math.exp(-(((frac - 0.87) / 0.075) ** 2)) * 1.15
                    curl_push = math.exp(-(((frac - 0.89) / 0.058) ** 2)) * 30.0 * curl_mul
                else:
                    head_taper = 1.0
                    head_surge = 0.22 * math.exp(-(((1.0 - frac) / 0.12) ** 2))
                    curl_push = 0.0
                # Multi-harmonic crashing fluid surge with forward-breaking crests
                w1 = math.sin(d * 0.019 - el * 13.0 * speed_mul + ph_off)
                w2 = math.sin(d * 0.047 - el * 21.0 * speed_mul + ph_off * 1.6)
                w3 = math.cos(d * 0.092 + el * 8.5 + ph_off)
                crest_lean = max(0.0, w1) * 14.0 * curl_mul
                wave_h = max(0.14, 0.54 + 0.34 * w1 + 0.20 * w2 + 0.10 * w3 + head_surge)
                th = max(0.0, base_thick * thick_mul * tail_env * head_taper * wave_h)
                ix = pt.x() + inw.x() * th + tan.x() * (curl_push + crest_lean)
                iy = pt.y() + inw.y() * th + tan.y() * (curl_push + crest_lean)
                inner_pts.append(QPointF(ix, iy))
                sheen_pts.append(
                    QPointF(
                        pt.x() + inw.x() * (th * 0.78) + tan.x() * ((curl_push + crest_lean) * 0.75),
                        pt.y() + inw.y() * (th * 0.78) + tan.y() * ((curl_push + crest_lean) * 0.75),
                    )
                )
            body = _smooth_open(inner_pts)
            body.lineTo(outer_pts[-1])
            for op in reversed(outer_pts):
                body.lineTo(op)
            body.closeSubpath()
            return body, _smooth_open(sheen_pts)

        if head_dist > 14.0:
            # Soft perimeter crimson atmospheric glow strictly behind traversed edges
            p.setPen(Qt.NoPen)
            for cw, ph in ((True, 0.0), (False, 2.05)):
                # Layer A: Soft misty arterial glow under-wave
                mist_body, _ = _wave_ribbon(cw, ph - 0.6, 0.82, 1.55, 0.55)
                p.setBrush(QColor(175, 10, 28, 42))
                p.drawPath(mist_body)

                # Layer B: Deep dark wine-ruby background wave (parallax depth!)
                back_body, _ = _wave_ribbon(cw, ph + 1.15, 0.90, 1.12, 0.82)
                g_back = QLinearGradient(QPointF(0.0, h), QPointF(w, 0.0))
                g_back.setColorAt(0.0, QColor(72, 4, 14, 210))
                g_back.setColorAt(0.5, QColor(126, 8, 24, 198))
                g_back.setColorAt(1.0, QColor(92, 6, 18, 215))
                p.setBrush(g_back)
                p.drawPath(back_body)

                # Layer C: Main glossy translucent arterial-crimson breaking wave
                main_body, sheen_path = _wave_ribbon(cw, ph, 1.08, 0.86, 1.15)
                g_main = QLinearGradient(QPointF(0.0, h), QPointF(w, 0.0))
                g_main.setColorAt(0.0, QColor(168, 12, 30, 218))
                g_main.setColorAt(0.55, QColor(224, 24, 46, 212))
                g_main.setColorAt(1.0, QColor(246, 44, 68, 224))
                p.setBrush(g_main)
                p.drawPath(main_body)

                # Layer D: Inner silky scarlet-rose fluid specular highlight + soft translucent rim
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(255, 108, 124, 138), 4.2, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(sheen_path)
                p.setPen(QPen(QColor(255, 226, 232, 192), 1.5, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(sheen_path)
                p.setPen(Qt.NoPen)

                # Tapered liquid spray streaks & glossy mist droplets flying off the crashing crests (no black outlines!)
                for k in range(1, 13):
                    df = min(0.96, (k * 0.082 + el * 0.36) % 0.97)
                    d_pos = head_dist * df
                    pt, inw, tan = _perim(d_pos, cw)
                    leap = base_thick * (1.02 + 0.68 * math.sin(k * 2.3 + el * 13.0))
                    dp = QPointF(pt.x() + inw.x() * leap + tan.x() * 14.0, pt.y() + inw.y() * leap + tan.y() * 14.0)
                    r_d = 2.4 + (k % 3) * 1.4
                    dg = QRadialGradient(QPointF(dp.x() - r_d * 0.3, dp.y() - r_d * 0.3), r_d * 1.5)
                    dg.setColorAt(0.0, QColor(255, 212, 220, 235))
                    dg.setColorAt(0.35, QColor(238, 28, 52, 225))
                    dg.setColorAt(1.0, QColor(120, 6, 18, 0))
                    p.setBrush(dg)
                    p.drawEllipse(dp, r_d * 1.45, r_d * 0.90)

                # Leading liquid surge spray leaping ahead of the curling tip while traveling
                if prog < 0.995:
                    h_pt, h_inw, h_tan = _perim(head_dist * 0.93, cw)
                    hg = QRadialGradient(h_pt, base_thick * 1.45)
                    hg.setColorAt(0.0, QColor(255, 74, 94, 165))
                    hg.setColorAt(0.5, QColor(190, 14, 34, 78))
                    hg.setColorAt(1.0, QColor(90, 4, 14, 0))
                    p.setBrush(hg)
                    p.drawEllipse(h_pt, base_thick * 1.45, base_thick * 1.45)
                    for m in range(4):
                        off_f = 16.0 + m * 20.0
                        off_i = base_thick * (0.48 + m * 0.32)
                        sp = QPointF(h_pt.x() + h_inw.x() * off_i + h_tan.x() * off_f, h_pt.y() + h_inw.y() * off_i + h_tan.y() * off_f)
                        sr_d = max(2.2, 5.4 - m * 0.9)
                        p.setBrush(QColor(246, 42, 66, 220 - m * 25))
                        p.drawEllipse(sp, sr_d * 1.4, sr_d * 0.75)

        # 2. High-craft explosive vector blood-wave collision splash at TOP-RIGHT corner (w, 0)!
        if el >= 0.92:
            cu = min(1.0, (el - 0.92) / 0.88)
            ce = 1.0 - (1.0 - cu) ** 3
            c_fade = max(0.0, 1.0 - max(0.0, (cu - 0.42) / 0.58))
            if c_fade > 0.02:
                p.save()
                p.setOpacity(alpha * c_fade)
                p.setPen(Qt.NoPen)
                # Multi-stop radiant arterial impact bloom
                sr = 270.0 * (0.35 + 0.88 * ce)
                sg = QRadialGradient(QPointF(w, 0.0), sr)
                sg.setColorAt(0.0, QColor(255, 232, 236, int(round(245 * (1.0 - 0.58 * cu)))))
                sg.setColorAt(0.18, QColor(255, 42, 68, 222))
                sg.setColorAt(0.52, QColor(156, 10, 28, 118))
                sg.setColorAt(1.0, QColor(40, 4, 10, 0))
                p.setBrush(sg)
                p.drawEllipse(QPointF(w, 0.0), sr, sr)

                # 9 graceful curved liquid splash whips (filled with translucent crimson->rose-white gradient, zero Paint black stroke!)
                for idx in range(9):
                    ang_deg = 96.0 + idx * 9.8
                    ang = math.radians(ang_deg)
                    ray_len = (115.0 + (idx % 3) * 62.0) * ce
                    bend = (1.0 if idx % 2 == 0 else -1.0) * (24.0 + (idx % 3) * 14.0) * ce
                    perp = QPointF(-math.sin(ang), math.cos(ang))
                    mid = QPointF(w + math.cos(ang) * (ray_len * 0.48) + perp.x() * bend, math.sin(ang) * (ray_len * 0.48) + perp.y() * bend)
                    tip = QPointF(w + math.cos(ang) * ray_len + perp.x() * (bend * 0.32), math.sin(ang) * ray_len + perp.y() * (bend * 0.32))
                    w_base = (15.0 + (idx % 2) * 6.0) * (1.0 - 0.32 * cu)
                    plume = QPainterPath()
                    plume.moveTo(w + perp.x() * w_base, perp.y() * w_base)
                    plume.quadTo(mid.x() + perp.x() * 5.0, mid.y() + perp.y() * 5.0, tip.x(), tip.y())
                    plume.quadTo(mid.x() - perp.x() * 5.0, mid.y() - perp.y() * 5.0, w - perp.x() * w_base, -perp.y() * w_base)
                    plume.closeSubpath()
                    pg = QLinearGradient(QPointF(w, 0.0), tip)
                    pg.setColorAt(0.0, QColor(255, 192, 202, 232))
                    pg.setColorAt(0.32, QColor(232, 24, 48, 224))
                    pg.setColorAt(1.0, QColor(128, 8, 24, 175))
                    p.setBrush(pg)
                    p.drawPath(plume)
                    # Glossy detached splash droplets flying past the curling whip tip
                    for d_k in range(2):
                        d_dist = (14.0 + d_k * 24.0) * (0.4 + cu)
                        dp = QPointF(tip.x() + math.cos(ang) * d_dist, tip.y() + math.sin(ang) * d_dist)
                        dr = max(2.0, (5.8 - d_k * 1.8) * (1.0 - 0.32 * cu))
                        p.setBrush(QColor(255, 62, 86, 224 - d_k * 45))
                        p.drawEllipse(dp, dr * 1.35, dr * 0.78)

                # Soft glowing double shockwave rings
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(255, 138, 152, int(round(205 * (1.0 - cu)))), max(1.4, 4.6 * (1.0 - cu))))
                p.drawEllipse(QPointF(w, 0.0), 28.0 + 230.0 * ce, 28.0 + 230.0 * ce)
                p.setPen(QPen(QColor(255, 234, 238, int(round(165 * (1.0 - cu)))), max(1.0, 2.0 * (1.0 - cu))))
                p.drawEllipse(QPointF(w, 0.0), 16.0 + 148.0 * ce, 16.0 + 148.0 * ce)
                p.restore()

        # 3. Bottom-left crimson heart aura + 16-frame animated Blood Heart + kxm tag
        aura_r = spr_size * 0.72
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(245, 28, 52, 130))
        aura.setColorAt(0.50, QColor(120, 10, 22, 65))
        aura.setColorAt(1.0, QColor(12, 4, 8, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.46, el / dur, "water", acc, QColor("#ff7888"), alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.24) / 0.54 if 0.24 <= el <= 0.78 else -1.0
        self._paint_kxm_tag(p, max(220.0, cx + 46.0), cy + spr_size * 0.45, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_sacro_rock_martyr_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Mártir: 3-plane faceted basalt crystal border with glowing emerald magma fissures & gradient-shaded dripping green blood."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.26:
            u = el / 0.26
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.14 + 0.86 * e
            scale = 0.76 + 0.26 * e
        elif el < dur - 0.46:
            alpha = 1.0
            scale = 1.0
        else:
            u = min(1.0, (el - (dur - 0.46)) / 0.46)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0

        petrify = 1.0 - (1.0 - max(0.0, min(1.0, (el - 0.04) / 0.52))) ** 3
        spr_size = min(300.0, max(210.0, min(w, h) * 0.33))
        cx = max(148.0, min(w * 0.145, 220.0))
        cy = h - spr_size * 0.54 - 38.0
        thud = (
            math.sin((el - 0.40) * 52.0) * 3.4 * max(0.0, 1.0 - (el - 0.40) / 0.28)
            if 0.40 <= el <= 0.68
            else 0.0
        )

        p.save()
        p.setOpacity(alpha)

        # 1. Deep granite-emerald atmospheric border aura behind the petrified crystals
        aura_d = min(112.0, max(76.0, min(w, h) * 0.125))
        p.setPen(Qt.NoPen)
        for p0, p1, rc in (
            (QPointF(0.0, 0.0), QPointF(0.0, aura_d), QRectF(0.0, 0.0, w, aura_d)),
            (QPointF(0.0, h), QPointF(0.0, h - aura_d), QRectF(0.0, h - aura_d, w, aura_d)),
            (QPointF(0.0, 0.0), QPointF(aura_d, 0.0), QRectF(0.0, 0.0, aura_d, h)),
            (QPointF(w, 0.0), QPointF(w - aura_d, 0.0), QRectF(w - aura_d, 0.0, aura_d, h)),
        ):
            eg = QLinearGradient(p0, p1)
            eg.setColorAt(0.0, QColor(12, 18, 22, int(round(195 * petrify))))
            eg.setColorAt(0.42, QColor(24, 152, 76, int(round(78 * petrify))))
            eg.setColorAt(1.0, QColor(14, 22, 24, 0))
            p.setBrush(eg)
            p.drawRect(rc)

        # 2. Translucent gradient-shaded viscous emerald blood oozing FROM UNDERNEATH the stone crystals (NO flat Paint outlines!)
        if el > 0.22:
            dt = el - 0.22
            # Natural irregular clusters hanging from top rock seams (x_frac, width, max_len, speed, phase)
            top_drips = (
                (0.075, 8.2, 118.0, 1.05, 0.00),
                (0.105, 4.8, 56.0, 0.78, 0.14),
                (0.215, 7.0, 92.0, 0.94, 0.05),
                (0.340, 8.8, 132.0, 1.12, 0.02),
                (0.372, 4.6, 52.0, 0.80, 0.18),
                (0.495, 6.6, 78.0, 0.88, 0.08),
                (0.635, 8.4, 126.0, 1.08, 0.03),
                (0.665, 4.4, 48.0, 0.74, 0.16),
                (0.785, 7.2, 98.0, 0.96, 0.06),
                (0.895, 7.8, 116.0, 1.04, 0.01),
            )
            for idx, (fx, hw, max_l, spd, ph) in enumerate(top_drips):
                lt = max(0.0, dt - ph)
                if lt <= 0.01:
                    continue
                gx = w * fx
                root_y = 18.0 * petrify
                run_l = min(max_l, (20.0 + hw * 2.2) + lt * 72.0 * spd)
                sway = math.sin(idx * 2.1 + el * 2.2) * 3.0
                tx = gx + sway
                ty = root_y + run_l
                br = hw * 0.92
                nw = hw * 0.38
                drip = QPainterPath()
                drip.moveTo(gx - hw * 2.0, root_y)
                drip.cubicTo(gx - hw * 0.82, root_y + run_l * 0.22, tx - nw, ty - br * 2.6, tx - br, ty - br * 0.25)
                drip.cubicTo(tx - br * 1.05, ty + br * 0.95, tx + br * 1.05, ty + br * 0.95, tx + br, ty - br * 0.25)
                drip.cubicTo(tx + nw, ty - br * 2.6, gx + hw * 0.82, root_y + run_l * 0.22, gx + hw * 2.0, root_y)
                drip.closeSubpath()
                # Soft emerald glow halo + vertical liquid depth gradient (deep forest green -> luminous neon emerald!)
                dg = QLinearGradient(QPointF(gx, root_y), QPointF(tx, ty + br))
                dg.setColorAt(0.0, QColor(12, 96, 44, 195))
                dg.setColorAt(0.55, QColor(32, 224, 108, 228))
                dg.setColorAt(1.0, QColor(102, 255, 162, 242))
                p.setPen(Qt.NoPen)
                p.setBrush(dg)
                p.drawPath(drip)
                # Crisp pale-mint wet liquid specular crescent inside the droplet bulb
                p.setBrush(QColor(224, 255, 236, 220))
                p.drawEllipse(QPointF(tx - br * 0.30, ty - br * 0.14), br * 0.26, br * 0.48)
                # Detached falling glowing emerald drop with soft vertical smear
                if max_l > 85.0 and lt > 0.32:
                    fall = ((lt - 0.32) * (175.0 + (idx % 3) * 38.0)) % 210.0
                    dy = ty + br + 12.0 + fall
                    if dy < h * 0.48:
                        dfade = max(0.0, 1.0 - fall / 210.0)
                        fg = QRadialGradient(QPointF(tx - 1.2, dy - 1.5), 7.5)
                        fg.setColorAt(0.0, QColor(220, 255, 234, int(235 * dfade)))
                        fg.setColorAt(0.45, QColor(42, 242, 122, int(218 * dfade)))
                        fg.setColorAt(1.0, QColor(14, 110, 52, 0))
                        p.setBrush(fg)
                        p.drawEllipse(QPointF(tx, dy), 4.8, 7.6)

        # 3. Faceted 3-plane 3D-lit dark basalt/granite stone crystal prisms + glowing emerald magma seams (fast ~5ms!)
        if petrify > 0.04:
            rim_green = QPainterPath()
            seams = QPainterPath()
            pen_rock = QPen(QColor(10, 14, 18, 232), 1.4, Qt.SolidLine, Qt.FlatCap, Qt.MiterJoin)
            br_base = QColor(38, 46, 56, 240)
            br_lit = QColor(90, 102, 116, 178)
            br_dark = QColor(16, 20, 26, 172)

            def _draw_crystal_edge(p0: QPointF, p1: QPointF, inw: QPointF, n_shards: int, seed_k: int) -> None:
                dx = p1.x() - p0.x()
                dy = p1.y() - p0.y()
                seg = math.hypot(dx, dy) / float(n_shards)
                tx = dx / max(1.0, math.hypot(dx, dy))
                ty = dy / max(1.0, math.hypot(dx, dy))
                for k in range(n_shards):
                    f = (k + 0.5) / float(n_shards)
                    c_boost = 1.0 + 1.25 * (abs(f - 0.5) * 2.0) ** 2.4
                    bx = p0.x() + dx * f
                    by = p0.y() + dy * f
                    h_main = (28.0 + ((k * 19 + seed_k * 7) % 24)) * c_boost * petrify
                    half_w = seg * (0.64 + 0.14 * ((k + seed_k) % 3) * 0.5)
                    skew = (((k * 13 + seed_k) % 5) - 2) * 5.0
                    p_l = QPointF(bx - tx * half_w, by - ty * half_w)
                    p_r = QPointF(bx + tx * half_w, by + ty * half_w)
                    p_ls = QPointF(bx - tx * (half_w * 0.62) + inw.x() * (h_main * 0.58), by - ty * (half_w * 0.62) + inw.y() * (h_main * 0.58))
                    p_rs = QPointF(bx + tx * (half_w * 0.58) + inw.x() * (h_main * 0.52), by + ty * (half_w * 0.58) + inw.y() * (h_main * 0.52))
                    p_tip = QPointF(bx + tx * skew + inw.x() * h_main, by + ty * skew + inw.y() * h_main)
                    p_ridge = QPointF(bx + tx * (skew * 0.45) + inw.x() * (h_main * 0.44), by + ty * (skew * 0.45) + inw.y() * (h_main * 0.44))

                    p.setPen(pen_rock)
                    p.setBrush(br_base)
                    p.drawPolygon(QPolygonF([p_l, p_ls, p_tip, p_rs, p_r]))
                    p.setPen(Qt.NoPen)
                    p.setBrush(br_lit)
                    p.drawPolygon(QPolygonF([p_l, p_ls, p_tip, p_ridge]))
                    p.setBrush(br_dark)
                    p.drawPolygon(QPolygonF([p_r, p_rs, p_tip, p_ridge]))
                    if petrify > 0.32:
                        rim_green.moveTo(p_ls)
                        rim_green.lineTo(p_tip)
                        seams.moveTo(QPointF(bx - tx * (half_w * 0.15), by - ty * (half_w * 0.15)))
                        seams.lineTo(p_ridge)
                        seams.lineTo(p_tip)
                        if k % 2 == 0:
                            seams.moveTo(p_ridge)
                            seams.lineTo(p_rs)

            _draw_crystal_edge(QPointF(0.0, thud * 0.25), QPointF(w, thud * 0.25), QPointF(0.0, 1.0), 14, 1)
            _draw_crystal_edge(QPointF(w, h - thud * 0.25), QPointF(0.0, h - thud * 0.25), QPointF(0.0, -1.0), 14, 2)
            _draw_crystal_edge(QPointF(0.0, h), QPointF(0.0, 0.0), QPointF(1.0, 0.0), 9, 3)
            _draw_crystal_edge(QPointF(w, 0.0), QPointF(w, h), QPointF(-1.0, 0.0), 9, 4)

            if petrify > 0.32 and not seams.isEmpty():
                cr_k = min(1.0, (petrify - 0.32) / 0.42)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(52, 242, 128, int(round(115 * cr_k))), 1.25))
                p.drawPath(rim_green)
                p.setPen(QPen(QColor(22, 210, 96, int(round(78 * cr_k))), 5.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(seams)
                p.setPen(QPen(QColor(52, 246, 128, int(round(218 * cr_k))), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(seams)
                p.setPen(QPen(QColor(214, 255, 228, int(round(235 * cr_k))), 1.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(seams)

        # 4. Bottom-left petrified Martyr Heart + granite-emerald bloom + kxm tag
        aura_r = spr_size * 0.74
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(48, 236, 122, 118))
        aura.setColorAt(0.48, QColor(54, 62, 72, 95))
        aura.setColorAt(1.0, QColor(14, 18, 22, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx + thud, cy - abs(thud) * 0.4)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.46, el / dur, "earth", QColor("#34f07e"), QColor("#707d8c"), alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.30) / 0.54 if 0.30 <= el <= 0.84 else -1.0
        self._paint_kxm_tag(p, cx + 12.0, cy + spr_size * 0.45, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_sacro_sacrifice_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Sacrificio: ethereal PURE WHITE lateral illumination + shader-shaded ruby-glass falling blood drops & translucent splashes (zero Paint outlines!)."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.22:
            u = el / 0.22
            alpha = 0.12 + 0.88 * (1.0 - (1.0 - u) ** 3)
        elif el < dur - 0.42:
            alpha = 1.0
        else:
            u = min(1.0, (el - (dur - 0.42)) / 0.42)
            alpha = max(0.0, 1.0 - u * u * u)

        lat_w = min(168.0, max(108.0, w * 0.125))
        pulse = 0.88 + 0.12 * math.sin(el * 8.5)

        p.save()
        p.setOpacity(alpha)

        # 1. Pure WHITE holy lateral illumination STRICTLY along LEFT & RIGHT edges + soft vertical angelic light rays
        p.setPen(Qt.NoPen)
        for is_right in (False, True):
            x0 = w if is_right else 0.0
            x1 = (w - lat_w) if is_right else lat_w
            inw = -1.0 if is_right else 1.0
            rect = QRectF(w - lat_w, 0.0, lat_w, h) if is_right else QRectF(0.0, 0.0, lat_w, h)
            g = QLinearGradient(QPointF(x0, 0.0), QPointF(x1, 0.0))
            g.setColorAt(0.0, QColor(255, 255, 255, int(round(234 * pulse))))
            g.setColorAt(0.32, QColor(248, 250, 255, int(round(142 * pulse))))
            g.setColorAt(0.70, QColor(240, 245, 255, int(round(42 * pulse))))
            g.setColorAt(1.0, QColor(240, 245, 255, 0))
            p.setBrush(g)
            p.drawRect(rect)

            # Soft luminous pure-white vertical silk rays inside the lateral illumination
            for r_i in range(3):
                xr = x0 + inw * (lat_w * (0.14 + r_i * 0.22))
                rw = 14.0 + r_i * 4.0
                rg_s = QLinearGradient(QPointF(xr, 0.0), QPointF(xr, h))
                rg_s.setColorAt(0.0, QColor(255, 255, 255, int(round(115 * pulse))))
                rg_s.setColorAt(0.5, QColor(255, 255, 255, int(round(48 * pulse))))
                rg_s.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.setBrush(rg_s)
                p.drawRect(QRectF(xr - rw * 0.5, 0.0, rw, h))

            tg = QRadialGradient(QPointF(x0, 0.0), lat_w * 1.15)
            tg.setColorAt(0.0, QColor(255, 255, 255, int(round(240 * pulse))))
            tg.setColorAt(0.55, QColor(255, 236, 240, int(round(88 * pulse))))
            tg.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(tg)
            p.drawEllipse(QPointF(x0, 0.0), lat_w * 1.15, lat_w * 1.15)

        p.setPen(QPen(QColor(255, 255, 255, int(round(244 * pulse))), 3.0))
        p.drawLine(QPointF(1.5, 0.0), QPointF(1.5, h))
        p.drawLine(QPointF(w - 1.5, 0.0), QPointF(w - 1.5, h))

        # 2. Painterly shader-gradient crimson blood drops falling from top-left/top-right -> splashing at bottom lateral edges!
        drop_specs = (
            (0.09, 0.00, 1.06, 6.2),
            (0.20, 0.14, 0.92, 4.8),
            (0.32, 0.05, 1.20, 6.8),
            (0.45, 0.25, 0.98, 5.4),
            (0.58, 0.11, 1.14, 4.6),
            (0.69, 0.34, 0.88, 5.6),
            (0.15, 0.44, 1.22, 5.2),
            (0.38, 0.54, 1.04, 6.4),
            (0.62, 0.64, 0.94, 4.8),
            (0.26, 0.76, 1.16, 5.6),
            (0.50, 0.86, 1.00, 4.6),
        )
        for side_idx, is_right in enumerate((False, True)):
            inw = -1.0 if is_right else 1.0
            edge_x = w if is_right else 0.0

            # Translucent weeping crimson meniscus along the top-left / top-right corner (gradient-filled, zero Paint black stroke!)
            p.setPen(Qt.NoPen)
            for k in range(4):
                wx = lat_w * (0.10 + k * 0.19)
                dx_w = edge_x + inw * wx
                w_len = (18.0 + (k % 3) * 12.0) + 7.0 * math.sin(el * 4.5 + k * 1.4 + side_idx)
                br = 4.6 + (k % 2) * 1.2
                wp = QPainterPath()
                wp.moveTo(dx_w - br * 1.85, 0.0)
                wp.cubicTo(dx_w - br * 0.7, w_len * 0.28, dx_w - br * 0.42, w_len - br * 1.5, dx_w - br, w_len - br * 0.18)
                wp.cubicTo(dx_w - br * 1.05, w_len + br * 0.95, dx_w + br * 1.05, w_len + br * 0.95, dx_w + br, w_len - br * 0.18)
                wp.cubicTo(dx_w + br * 0.42, w_len - br * 1.5, dx_w + br * 0.7, w_len * 0.28, dx_w + br * 1.85, 0.0)
                wp.closeSubpath()
                wg = QLinearGradient(QPointF(dx_w, 0.0), QPointF(dx_w, w_len + br))
                wg.setColorAt(0.0, QColor(92, 6, 16, 215))
                wg.setColorAt(0.55, QColor(198, 16, 36, 232))
                wg.setColorAt(1.0, QColor(246, 48, 72, 240))
                p.setBrush(wg)
                p.drawPath(wp)
                p.setBrush(QColor(255, 228, 234, 215))
                p.drawEllipse(QPointF(dx_w - br * 0.28, w_len - br * 0.05), br * 0.24, br * 0.44)

            for idx, (x_frac, delay, spd, rad) in enumerate(drop_specs):
                x_off = lat_w * (0.07 + x_frac * 0.74)
                dx = edge_x + inw * x_off
                phase_t = el * spd * 0.76 + delay * 0.86 + side_idx * 0.09
                cycle = phase_t % 1.0
                y_pos = (cycle * cycle * 0.38 + cycle * 0.62) * (h + 18.0)

                # Silky translucent ruby velocity streak
                trail_len = min(y_pos, 46.0 + rad * 8.5)
                tr_grad = QLinearGradient(QPointF(dx, max(0.0, y_pos - trail_len)), QPointF(dx, y_pos))
                tr_grad.setColorAt(0.0, QColor(186, 14, 30, 0))
                tr_grad.setColorAt(0.65, QColor(214, 18, 38, 155))
                tr_grad.setColorAt(1.0, QColor(242, 34, 56, 224))
                p.setPen(QPen(tr_grad, max(1.6, rad * 0.40), Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(dx, max(0.0, y_pos - trail_len)), QPointF(dx, min(h, y_pos)))

                # 3D-shaded ruby-glass falling blood drop (multi-stop radial depth + glossy highlight, zero black Paint outline!)
                if y_pos <= h - 4.0:
                    drop = QPainterPath()
                    drop.moveTo(dx, y_pos - rad * 2.35)
                    drop.cubicTo(dx + rad * 1.18, y_pos - rad * 0.35, dx + rad * 1.08, y_pos + rad * 1.05, dx, y_pos + rad * 1.05)
                    drop.cubicTo(dx - rad * 1.08, y_pos + rad * 1.05, dx - rad * 1.18, y_pos - rad * 0.35, dx, y_pos - rad * 2.35)
                    drop.closeSubpath()
                    dg = QRadialGradient(QPointF(dx - rad * 0.28, y_pos + rad * 0.05), rad * 1.85)
                    dg.setColorAt(0.0, QColor(255, 118, 134, 244))
                    dg.setColorAt(0.38, QColor(214, 16, 36, 240))
                    dg.setColorAt(0.82, QColor(112, 6, 18, 236))
                    dg.setColorAt(1.0, QColor(68, 2, 12, 225))
                    p.setPen(Qt.NoPen)
                    p.setBrush(dg)
                    p.drawPath(drop)
                    # Crisp glossy liquid crescent reflection
                    p.setBrush(QColor(255, 242, 246, 235))
                    p.drawEllipse(QPointF(dx - rad * 0.30, y_pos + rad * 0.08), rad * 0.24, rad * 0.46)

                # Translucent liquid splash crown & arching fine crimson beads along bottom-left / bottom-right!
                if y_pos >= h - 64.0:
                    sp_u = max(0.0, min(1.0, (y_pos - (h - 64.0)) / 80.0))
                    sp_a = max(0.0, 1.0 - sp_u)
                    if sp_a > 0.04:
                        p.setPen(Qt.NoPen)
                        sg = QRadialGradient(QPointF(dx, h - 2.0), 8.0 + 28.0 * sp_u)
                        sg.setColorAt(0.0, QColor(246, 48, 72, int(round(205 * sp_a))))
                        sg.setColorAt(0.55, QColor(186, 14, 32, int(round(135 * sp_a))))
                        sg.setColorAt(1.0, QColor(110, 6, 18, 0))
                        p.setBrush(sg)
                        p.drawEllipse(QPointF(dx, h - 2.5), 7.0 + 26.0 * sp_u, 3.0 + 7.5 * sp_a)
                        # 4 fine arcing liquid splash droplets leaping gracefully upward
                        p.setBrush(QColor(238, 32, 56, int(round(225 * sp_a))))
                        for s_dir, s_h, s_w in ((-1.0, 26.0, 18.0), (-0.45, 34.0, 9.0), (0.45, 31.0, 10.0), (1.0, 22.0, 17.0)):
                            bx_s = dx + s_dir * (3.0 + s_w * sp_u)
                            by_s = h - 4.0 - s_h * math.sin(sp_u * math.pi)
                            br_s = max(1.3, 3.0 * sp_a)
                            p.drawEllipse(QPointF(bx_s, by_s), br_s, br_s * 1.25)

        # 3. Open floating kxm callout at lower-left
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.22) / 0.50 if 0.22 <= el <= 0.72 else -1.0
        self._paint_kxm_tag(p, max(190.0, lat_w + 48.0), h - 60.0, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_uginak_rage_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Uginikántropo: perimeter crimson-gold berserker Rage Aura + triple flaming claw slashes in the other 3 corners."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.24:
            u = el / 0.24
            c1 = 1.45
            c3 = c1 + 1.0
            e = 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)
            alpha = min(1.0, 0.14 + 0.86 * min(1.0, u * 1.35))
            scale = 0.74 + 0.28 * e
        elif el < dur - 0.44:
            alpha = 1.0
            scale = 1.0 + 0.024 * math.sin((el - 0.24) * 9.5)
        else:
            u = min(1.0, (el - (dur - 0.44)) / 0.44)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.03 * e

        acc = QColor(spec.accent_hex)
        sec = QColor(spec.secondary_hex)
        spr_size = min(335.0, max(235.0, min(w, h) * 0.37))
        cx = max(168.0, min(w * 0.165, 245.0))
        cy = h - spr_size * 0.58 - 44.0
        rage_pulse = 0.85 + 0.15 * math.sin(el * 12.5)
        # Feral roar & slash tremor synchronized with Frames 2..4 of the Uginak spritesheet
        roar_shake = (
            math.sin((el - 0.42) * 58.0) * 3.8 * max(0.0, 1.0 - abs(el - 0.72) / 0.36)
            if 0.36 <= el <= 1.08
            else 0.0
        )

        p.save()
        p.setOpacity(alpha)

        # 1. Perimeter Berserker Rage Heat Vignette along all 4 edges (center 100% open & readable!)
        edge_d = min(108.0, max(68.0, min(w, h) * 0.125))
        p.setPen(Qt.NoPen)
        for g_p0, g_p1, rect in (
            (QPointF(0.0, 0.0), QPointF(0.0, edge_d), QRectF(0.0, 0.0, w, edge_d)),
            (QPointF(0.0, h), QPointF(0.0, h - edge_d), QRectF(0.0, h - edge_d, w, edge_d)),
            (QPointF(0.0, 0.0), QPointF(edge_d * 1.15, 0.0), QRectF(0.0, 0.0, edge_d * 1.15, h)),
            (QPointF(w, 0.0), QPointF(w - edge_d * 1.15, 0.0), QRectF(w - edge_d * 1.15, 0.0, edge_d * 1.15, h)),
        ):
            eg = QLinearGradient(g_p0, g_p1)
            eg.setColorAt(0.0, QColor(196, 14, 24, int(round(192 * rage_pulse))))
            eg.setColorAt(0.32, QColor(242, 68, 16, int(round(108 * rage_pulse))))
            eg.setColorAt(0.68, QColor(255, 162, 24, int(round(34 * rage_pulse))))
            eg.setColorAt(1.0, QColor(255, 162, 24, 0))
            p.setBrush(eg)
            p.drawRect(rect)

        # Intense crimson-gold rage corner blooms in ALL 3 extra corners (TL, TR, BR)
        c_rad = min(265.0, max(175.0, min(w, h) * 0.28))
        for cx_c, cy_c in ((0.0, 0.0), (w, 0.0), (w, h)):
            cg = QRadialGradient(QPointF(cx_c, cy_c), c_rad)
            cg.setColorAt(0.0, QColor(255, 188, 36, int(round(158 * rage_pulse))))
            cg.setColorAt(0.32, QColor(224, 24, 34, int(round(112 * rage_pulse))))
            cg.setColorAt(0.68, QColor(135, 8, 18, int(round(42 * rage_pulse))))
            cg.setColorAt(1.0, QColor(16, 4, 6, 0))
            p.setBrush(cg)
            p.drawEllipse(QPointF(cx_c, cy_c), c_rad, c_rad)

        # 2. Razor-Sharp Anime Berserker Ki / Flame Rage Aura Tongues licking inward along all 4 borders!
        #    (Concave sharp anime flame tips matching Uginak's fiery yellow-orange mane, zero corner overlap lines!)
        outer_aura = QPainterPath()
        outer_aura.setFillRule(Qt.WindingFill)
        mid_aura = QPainterPath()
        mid_aura.setFillRule(Qt.WindingFill)
        core_aura = QPainterPath()
        core_aura.setFillRule(Qt.WindingFill)
        ember_path = QPainterPath()
        ignite = min(1.0, el / 0.26)

        def _add_ki_flames(
            p0: QPointF, p1: QPointF, inw: QPointF, n_tongues: int, seed_off: float
        ) -> None:
            dx = p1.x() - p0.x()
            dy = p1.y() - p0.y()
            seg_len = math.hypot(dx, dy) / float(n_tongues)
            tx = dx / max(1.0, math.hypot(dx, dy))
            ty = dy / max(1.0, math.hypot(dx, dy))

            for k in range(n_tongues):
                f_mid = (k + 0.5) / float(n_tongues)
                bx = p0.x() + dx * f_mid
                by = p0.y() + dy * f_mid
                # Dramatic taller blazing anime aura tongues near the 4 corners, fierce sleek spikes along center edges
                c_boost = 1.0 + 1.45 * (abs(f_mid - 0.5) * 2.0) ** 2.2
                flick = 0.68 + 0.38 * math.sin(el * 19.0 + k * 1.75 + seed_off) + 0.18 * math.cos(el * 29.0 - k * 2.3)
                h_out = (30.0 + ((k * 17) % 19)) * c_boost * flick * ignite
                half_w = seg_len * (0.64 + 0.18 * ((k * 7) % 3) * 0.5)
                # Lean flame tips slightly outward toward the nearer corner for ferocious explosive energy!
                dir_lean = (1.0 if f_mid >= 0.5 else -1.0) * (10.0 + 14.0 * abs(f_mid - 0.5) * 2.0) + math.sin(el * 14.0 + k) * 7.0

                def _spike(target: QPainterPath, h_sc: float, w_sc: float, lean_sc: float) -> None:
                    hs = h_out * h_sc
                    hw = half_w * w_sc
                    ln = dir_lean * lean_sc
                    l_pt = QPointF(bx - tx * hw, by - ty * hw)
                    r_pt = QPointF(bx + tx * hw, by + ty * hw)
                    tip = QPointF(bx + inw.x() * hs + tx * ln, by + inw.y() * hs + ty * ln)
                    c_l = QPointF(bx - tx * (hw * 0.25) + inw.x() * (hs * 0.42) + tx * (ln * 0.35), by - ty * (hw * 0.25) + inw.y() * (hs * 0.42) + ty * (ln * 0.35))
                    c_r = QPointF(bx + tx * (hw * 0.25) + inw.x() * (hs * 0.42) + tx * (ln * 0.35), by + ty * (hw * 0.25) + inw.y() * (hs * 0.42) + ty * (ln * 0.35))
                    target.moveTo(l_pt)
                    target.quadTo(c_l, tip)
                    target.quadTo(c_r, r_pt)
                    target.closeSubpath()

                _spike(outer_aura, 1.00, 1.00, 1.00)
                _spike(mid_aura, 0.72, 0.74, 0.85)
                _spike(core_aura, 0.44, 0.48, 0.65)

                # Floating fiery embers whipping inward off every 2nd flame tip
                if k % 2 == 0:
                    eb_t = (el * 1.35 + k * 0.23 + seed_off * 0.1) % 1.0
                    dist_e = h_out * (0.95 + eb_t * 1.15)
                    ex = bx + inw.x() * dist_e + tx * (dir_lean * (1.0 + eb_t * 0.6))
                    ey = by + inw.y() * dist_e + ty * (dir_lean * (1.0 + eb_t * 0.6))
                    er = max(1.4, (3.8 - eb_t * 2.2))
                    ember_path.addEllipse(QPointF(ex, ey), er * 1.35, er * 0.78)

        _add_ki_flames(QPointF(0.0, 0.0), QPointF(w, 0.0), QPointF(0.0, 1.0), 22, 0.2)
        _add_ki_flames(QPointF(w, h), QPointF(0.0, h), QPointF(0.0, -1.0), 22, 2.4)
        _add_ki_flames(QPointF(0.0, h), QPointF(0.0, 0.0), QPointF(1.0, 0.0), 13, 4.1)
        _add_ki_flames(QPointF(w, 0.0), QPointF(w, h), QPointF(-1.0, 0.0), 13, 5.7)

        # Single fast batched paint for 3-tier glowing anime berserker flame aura (crimson -> fiery orange -> blazing gold core!)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(212, 18, 30, 148))
        p.drawPath(outer_aura)
        p.setBrush(QColor(255, 86, 18, 178))
        p.drawPath(mid_aura)
        p.setBrush(QColor(255, 212, 58, 215))
        p.drawPath(core_aura)
        p.setBrush(QColor(255, 204, 56, 224))
        p.drawPath(ember_path)

        # 3. Additional Corner Effects: Savage Triple Flaming Claw-Slash Tears in TL, TR, and BR corners!
        corner_slashes = (
            # (cx_c, cy_c, dir_deg, t_start, size_scale)
            (w - 118.0, 112.0, 136.0, 0.34, 1.08),   # Top-Right (primary ferocious claw rip!)
            (114.0, 108.0, 42.0, 0.54, 0.94),        # Top-Left
            (w - 122.0, h - 108.0, -138.0, 0.74, 0.98),  # Bottom-Right
        )
        for sx, sy, ang_deg, t0, sc in corner_slashes:
            st = el - t0
            if st <= 0.0 or st >= 1.15:
                continue
            whip = min(1.0, st / 0.16)
            whip_e = 1.0 - (1.0 - whip) ** 3
            fade_s = max(0.0, 1.0 - max(0.0, (st - 0.42) / 0.73))
            if fade_s <= 0.02:
                continue
            p.save()
            p.setOpacity(alpha * fade_s)
            p.translate(sx, sy)
            p.rotate(ang_deg)
            slash_outer = QPainterPath()
            slash_core = QPainterPath()
            for claw_i, (y_off, len_k, thick_k, curve_k) in enumerate(
                ((-24.0, 0.84, 0.85, -16.0), (0.0, 1.06, 1.12, -10.0), (24.0, 0.88, 0.88, -14.0))
            ):
                sl = 195.0 * sc * len_k * whip_e
                x_s = -sl * 0.48
                x_e = x_s + sl
                xm = (x_s + x_e) * 0.5
                th = 9.5 * sc * thick_k * (1.0 - 0.25 * max(0.0, (st - 0.22) / 0.9))
                # Outer crimson-black curved crescent gouge
                slash_outer.moveTo(x_s, y_off)
                slash_outer.quadTo(xm, y_off + curve_k - th, x_e, y_off + 4.0)
                slash_outer.quadTo(xm, y_off + curve_k + th, x_s, y_off)
                slash_outer.closeSubpath()
                # Inner blazing golden-white slash streak
                th_c = th * 0.42
                slash_core.moveTo(x_s + sl * 0.10, y_off)
                slash_core.quadTo(xm, y_off + curve_k - th_c, x_e - sl * 0.06, y_off + 3.0)
                slash_core.quadTo(xm, y_off + curve_k + th_c, x_s + sl * 0.10, y_off)
                slash_core.closeSubpath()
            p.setBrush(QColor(218, 22, 34, 240))
            p.setPen(QPen(QColor(46, 4, 10, 242), 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(slash_outer)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 224, 96, 242))
            p.drawPath(slash_core)
            # Fiery sparks shooting out along the claw slash direction
            for sp_i in range(4):
                s_prog = min(1.0, st * (1.5 + sp_i * 0.35))
                px = -40.0 + (155.0 + sp_i * 22.0) * s_prog * sc
                py = (-26.0 + sp_i * 18.0) + math.sin(sp_i * 2.0 + st * 9.0) * 10.0
                p.setBrush(QColor(255, 210 - sp_i * 28, 52, int(round(235 * (1.0 - s_prog * 0.7)))))
                p.drawEllipse(QPointF(px, py), 4.6 * (1.0 - s_prog * 0.4), 2.4 * (1.0 - s_prog * 0.4))
            p.restore()

        # 4. Bottom-left crimson-gold feral bloom + 16-frame animated Uginikántropo + fire sparks + kxm tag
        aura_r = spr_size * 0.74
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(255, 178, 34, 148))
        aura.setColorAt(0.45, QColor(204, 22, 34, 92))
        aura.setColorAt(1.0, QColor(14, 4, 8, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx + roar_shake, cy - abs(roar_shake) * 0.35)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.50, el / dur, "fire", acc, sec, alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.24) / 0.54 if 0.24 <= el <= 0.78 else -1.0
        self._paint_kxm_tag(p, max(205.0, cx + 32.0), cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_osamodas_symbiosa_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Osamodas Simbiosis / Forma Dracónica: Temple petrol-gold lateral energy + twin armored vertical-slit dragon eyes & translucent wings in top corners + tapered arrow-tail whip."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.24:
            u = el / 0.24
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.12 + 0.88 * e
            scale = 0.74 + 0.28 * e
            slide_x = (1.0 - e) * -46.0
            slide_y = (1.0 - e) * 32.0
        elif el < dur - 0.46:
            alpha = 1.0
            scale = 1.0 + 0.02 * math.sin((el - 0.24) * 6.5)
            slide_x = 0.0
            slide_y = math.sin((el - 0.24) * 5.0) * 4.0
        else:
            u = min(1.0, (el - (dur - 0.46)) / 0.46)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.04 * e
            slide_x = e * 12.0
            slide_y = -e * 20.0

        # Horizontal emerge-and-retract envelope for lateral temple aura & top-corner wings
        if el < 0.36:
            ext = 1.0 - (1.0 - el / 0.36) ** 3
        elif el < dur - 0.64:
            ext = 1.0 + 0.04 * math.sin((el - 0.36) * 7.2)
        else:
            u_r = min(1.0, (el - (dur - 0.64)) / 0.64)
            ext = max(0.0, 1.0 - (u_r * u_r * (3.0 - 2.0 * u_r)))

        acc = QColor(spec.accent_hex)
        spr_size = min(335.0, max(230.0, min(w, h) * 0.36))
        cx = max(162.0, min(w * 0.16, 240.0)) + slide_x
        cy = h - spr_size * 0.54 - 38.0 + slide_y
        lat_w = min(158.0, max(102.0, w * 0.12))
        cur_w = max(2.0, lat_w * ext)
        pulse = 0.88 + 0.12 * math.sin(el * 11.0)

        p.save()
        p.setOpacity(alpha)

        # 1. Lateral Osamodas Temple Petrol-Teal Veil + Carved Inlaid-Gold Wall Bars + Organic Symbiosis Plasma Arcs
        if ext > 0.02:
            p.setPen(Qt.NoPen)
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                vw = cur_w * 1.25
                rect = QRectF(w - vw, 0.0, vw, h) if is_right else QRectF(0.0, 0.0, vw, h)
                lg = QLinearGradient(QPointF(edge_x, h * 0.5), QPointF(edge_x + inw * vw, h * 0.5))
                lg.setColorAt(0.0, QColor(12, 46, 66, int(round(212 * pulse))))
                lg.setColorAt(0.28, QColor(24, 114, 152, int(round(135 * pulse))))
                lg.setColorAt(0.62, QColor(68, 224, 255, int(round(46 * pulse))))
                lg.setColorAt(1.0, QColor(20, 82, 112, 0))
                p.setBrush(lg)
                p.drawRect(rect)

                # Sculpted petrol-stone + luminous inlaid gold temple wall pillars with stepped gold bevel diamonds
                for b_i, (frac_x, bw, a_mul) in enumerate(((0.10, 5.2, 1.0), (0.24, 2.2, 0.78))):
                    bx = edge_x + inw * (cur_w * frac_x)
                    gg = QLinearGradient(QPointF(bx, 0.0), QPointF(bx, h))
                    gg.setColorAt(0.0, QColor(246, 198, 66, 0))
                    gg.setColorAt(0.18, QColor(218, 162, 42, int(round(175 * pulse * a_mul))))
                    gg.setColorAt(0.50, QColor(255, 242, 158, int(round(230 * pulse * a_mul))))
                    gg.setColorAt(0.82, QColor(218, 162, 42, int(round(175 * pulse * a_mul))))
                    gg.setColorAt(1.0, QColor(246, 198, 66, 0))
                    p.setBrush(gg)
                    p.drawRect(QRectF(bx - bw * 0.5, 0.0, bw, h))
                    if b_i == 0:
                        # Subtle carved gold-ivory temple diamond clasps along the main pillar
                        p.setBrush(QColor(255, 232, 132, int(round(195 * pulse))))
                        for dy_f in (0.30, 0.50, 0.70):
                            dy = h * dy_f
                            p.drawPolygon(QPolygonF([
                                QPointF(bx, dy - 10.0),
                                QPointF(bx + 5.5, dy),
                                QPointF(bx, dy + 10.0),
                                QPointF(bx - 5.5, dy),
                            ]))

                # Organic crackling cyan Symbiosis fusion energy arcs streaming vertically along the borders (0.14..1.32s)
                if 0.14 <= el <= 1.32:
                    arc_k = min(1.0, (el - 0.14) / 0.18) * max(0.0, 1.0 - max(0.0, (el - 0.80) / 0.52))
                    if arc_k > 0.04:
                        bolts = QPainterPath()
                        forks = QPainterPath()
                        phase_step = int(el * 16.0)
                        for b_k in range(2):
                            y0 = h * (0.20 + b_k * 0.34)
                            y_end = h * (0.50 + b_k * 0.32)
                            segs = 7
                            prev_x = edge_x + inw * (cur_w * 0.18)
                            prev_y = y0
                            bolts.moveTo(prev_x, prev_y)
                            for si in range(1, segs + 1):
                                frac = si / segs
                                env = math.sin(frac * math.pi)
                                ny = y0 + (y_end - y0) * frac
                                jitter = math.sin(phase_step * 2.7 + si * 3.9 + b_k * 5.1 + s_idx * 1.7)
                                nx = edge_x + inw * (cur_w * (0.16 + 0.58 * env) + jitter * 16.0 * env)
                                bolts.lineTo(nx, ny)
                                if si in (3, 5) and env > 0.45:
                                    forks.moveTo(nx, ny)
                                    fx1 = nx + inw * (16.0 + 10.0 * abs(jitter))
                                    fy1 = ny + (-14.0 if si == 3 else 16.0)
                                    forks.lineTo(fx1, fy1)
                                    forks.lineTo(fx1 + inw * 12.0, fy1 + (-8.0 if si == 3 else 10.0))
                        p.setBrush(Qt.NoBrush)
                        p.setPen(QPen(QColor(52, 224, 255, int(round(92 * arc_k))), 6.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        p.drawPath(bolts)
                        p.setPen(QPen(QColor(134, 246, 255, int(round(195 * arc_k))), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        p.drawPath(bolts)
                        p.setPen(QPen(QColor(242, 254, 255, int(round(238 * arc_k))), 1.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        p.drawPath(bolts)
                        p.setPen(QPen(QColor(126, 244, 255, int(round(145 * arc_k))), 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                        p.drawPath(forks)
                        p.setPen(Qt.NoPen)

        # 2. Top-Left & Top-Right Corners: Translucent Draconic Wings + Sculpted Ivory Temple Horns + Armored Dragon Gaze!
        wing_u = max(0.0, min(1.0, (el - 0.24) / 0.34))
        wing_ext = (1.0 - (1.0 - wing_u) ** 3) * ext
        # Eyes snap open during symbiosis fusion (0.30..0.52s), gleam fiercely, and close gently on exit
        if el < 0.30:
            eye_open = 0.0
        elif el < 0.52:
            u_e = (el - 0.30) / 0.22
            eye_open = 1.0 - (1.0 - u_e) ** 3
        elif el < dur - 0.48:
            eye_open = 0.90 + 0.10 * math.sin((el - 0.52) * 6.0)
        else:
            u_e = min(1.0, (el - (dur - 0.48)) / 0.48)
            eye_open = max(0.0, 1.0 - u_e * u_e)

        glint_flash = 0.0
        if 0.36 <= el <= 0.84:
            gu = (el - 0.36) / 0.48
            glint_flash = math.sin(gu * math.pi) ** 1.6

        for is_right in (False, True):
            sx = -1.0 if is_right else 1.0
            cx_top = w if is_right else 0.0
            p.save()
            p.translate(cx_top, 0.0)
            p.scale(sx, 1.0)  # Local coords: (0,0) is top corner, +X goes inward, +Y goes down!

            # 2A. Layered translucent spectral draconic wing unfolding from top corner (no harsh outline!)
            if wing_ext > 0.04:
                w_sc = min(1.04, wing_ext) * min(1.14, max(0.82, min(w, h) / 720.0))
                p.save()
                p.scale(w_sc, w_sc)

                # Outer dark-petrol wing shadow veil
                wing_outer = QPainterPath()
                wing_outer.moveTo(0.0, 0.0)
                wing_outer.cubicTo(124.0, 4.0, 248.0, 26.0, 320.0, 86.0)
                wing_outer.quadTo(252.0, 96.0, 224.0, 154.0)
                wing_outer.quadTo(166.0, 132.0, 140.0, 194.0)
                wing_outer.quadTo(82.0, 158.0, 46.0, 214.0)
                wing_outer.quadTo(20.0, 160.0, 0.0, 192.0)
                wing_outer.closeSubpath()
                wg_bg = QLinearGradient(QPointF(0.0, 0.0), QPointF(290.0, 185.0))
                wg_bg.setColorAt(0.0, QColor(12, 42, 60, 215))
                wg_bg.setColorAt(0.45, QColor(24, 118, 156, 158))
                wg_bg.setColorAt(0.82, QColor(74, 226, 255, 76))
                wg_bg.setColorAt(1.0, QColor(110, 246, 255, 18))
                p.setPen(Qt.NoPen)
                p.setBrush(wg_bg)
                p.drawPath(wing_outer)

                # Luminous inner scalloped wing membrane highlight (adds real depth between wing ribs!)
                wing_in = QPainterPath()
                wing_in.moveTo(16.0, 12.0)
                wing_in.cubicTo(118.0, 16.0, 220.0, 36.0, 286.0, 82.0)
                wing_in.quadTo(222.0, 92.0, 196.0, 138.0)
                wing_in.quadTo(148.0, 120.0, 122.0, 172.0)
                wing_in.quadTo(72.0, 142.0, 38.0, 186.0)
                wing_in.closeSubpath()
                wg_in = QLinearGradient(QPointF(24.0, 20.0), QPointF(250.0, 155.0))
                wg_in.setColorAt(0.0, QColor(94, 242, 255, 88))
                wg_in.setColorAt(0.55, QColor(36, 172, 210, 48))
                wg_in.setColorAt(1.0, QColor(246, 206, 84, 14))
                p.setBrush(wg_in)
                p.drawPath(wing_in)

                # Tapered inlaid-gold & dark-teal sculpted wing fingers (drawn as thin tapered polygons, not plain lines!)
                for tip_x, tip_y, base_w in ((316.0, 86.0, 5.2), (222.0, 152.0, 3.8), (138.0, 190.0, 3.2), (46.0, 208.0, 2.8)):
                    ang_r = math.atan2(tip_y - 4.0, tip_x - 4.0)
                    nx_r, ny_r = -math.sin(ang_r) * base_w, math.cos(ang_r) * base_w
                    rib = QPolygonF([
                        QPointF(4.0 + nx_r, 4.0 + ny_r),
                        QPointF(tip_x, tip_y),
                        QPointF(4.0 - nx_r, 4.0 - ny_r),
                    ])
                    rg_r = QLinearGradient(QPointF(4.0, 4.0), QPointF(tip_x, tip_y))
                    rg_r.setColorAt(0.0, QColor(248, 208, 86, 220))
                    rg_r.setColorAt(0.65, QColor(142, 244, 255, 165))
                    rg_r.setColorAt(1.0, QColor(235, 254, 255, 90))
                    p.setBrush(rg_r)
                    p.drawPolygon(rib)

                # Soft glowing cyan leading-edge highlight along wing crest
                lead = QPainterPath()
                lead.moveTo(0.0, 2.0)
                lead.cubicTo(124.0, 6.0, 248.0, 28.0, 320.0, 86.0)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(156, 248, 255, 175), 1.8, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(lead)

                # Twin beveled ivory Temple Fangs nestled in the upper corner crest (3-plane light/shadow bevel!)
                p.setPen(Qt.NoPen)
                for fx0, fx1, ftx, fty in ((6.0, 36.0, 14.0, 74.0), (34.0, 56.0, 44.0, 46.0)):
                    fmid = (fx0 + fx1) * 0.5
                    # Lit ivory facet
                    p.setBrush(QColor(244, 236, 214, 212))
                    p.drawPolygon(QPolygonF([QPointF(fx0, 2.0), QPointF(fmid, 2.0), QPointF(ftx, fty)]))
                    # Shaded teal-slate facet
                    p.setBrush(QColor(118, 152, 166, 178))
                    p.drawPolygon(QPolygonF([QPointF(fmid, 2.0), QPointF(fx1, 2.0), QPointF(ftx, fty)]))
                p.restore()

            # 2B. Fierce Armored Temple Dragon Eye (sculpted brow shadow + glowing gold/cyan striated iris + razor slit pupil!)
            if eye_open > 0.03:
                ex, ey = 126.0, 78.0
                ew, eh = 54.0, 23.0 * eye_open
                p.save()
                p.translate(ex, ey)
                p.rotate(16.0)

                # Soft atmospheric golden-cyan eye glow radiating into the wing shadow
                eg = QRadialGradient(QPointF(0.0, 0.0), ew * 1.48)
                eg.setColorAt(0.0, QColor(110, 248, 255, int(round(170 * eye_open))))
                eg.setColorAt(0.38, QColor(246, 198, 72, int(round(98 * eye_open))))
                eg.setColorAt(0.75, QColor(18, 74, 102, int(round(42 * eye_open))))
                eg.setColorAt(1.0, QColor(10, 24, 36, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(eg)
                p.drawEllipse(QPointF(0.0, 0.0), ew * 1.48, ew * 1.02)

                # Sculpted upper draconic brow ridge & lower eyelid socket (integrates eye organically, ZERO cartoon outline!)
                socket = QPainterPath()
                socket.moveTo(-ew * 1.24, -4.0)
                socket.quadTo(-ew * 0.10, -eh * 1.95 - 8.0, ew * 1.26, -2.0)
                socket.quadTo(ew * 0.15, eh * 1.72 + 6.0, -ew * 1.24, -4.0)
                socket.closeSubpath()
                sg_eye = QLinearGradient(QPointF(0.0, -eh * 1.8), QPointF(0.0, eh * 1.6))
                sg_eye.setColorAt(0.0, QColor(7, 22, 34, 215))
                sg_eye.setColorAt(0.55, QColor(12, 38, 54, 165))
                sg_eye.setColorAt(1.0, QColor(12, 38, 54, 0))
                p.setBrush(sg_eye)
                p.drawPath(socket)

                # Sharp tapered draconic sclera/iris aperture
                eye_path = QPainterPath()
                eye_path.moveTo(-ew, 1.0)
                eye_path.cubicTo(-ew * 0.42, -eh * 1.38, ew * 0.46, -eh * 1.24, ew, 0.0)
                eye_path.cubicTo(ew * 0.42, eh * 1.18, -ew * 0.44, eh * 1.28, -ew, 1.0)
                eye_path.closeSubpath()

                ig = QRadialGradient(QPointF(0.0, 0.0), ew * 0.92)
                ig.setColorAt(0.0, QColor(255, 255, 250, 252))
                ig.setColorAt(0.32, QColor(136, 248, 255, 246))
                ig.setColorAt(0.68, QColor(248, 206, 82, 238))
                ig.setColorAt(1.0, QColor(210, 128, 28, 220))
                p.setBrush(ig)
                p.drawPath(eye_path)

                # Clipped interior: subtle iris shadow under upper brow + fine radial glow + razor vertical slit pupil
                p.save()
                p.setClipPath(eye_path)
                # Upper brow cast-shadow gradient for dramatic depth
                brow_sh = QLinearGradient(QPointF(0.0, -eh * 1.2), QPointF(0.0, eh * 0.35))
                brow_sh.setColorAt(0.0, QColor(8, 26, 40, 145))
                brow_sh.setColorAt(0.45, QColor(14, 52, 74, 48))
                brow_sh.setColorAt(1.0, QColor(14, 52, 74, 0))
                p.setBrush(brow_sh)
                p.drawRect(QRectF(-ew, -eh * 1.4, ew * 2.0, eh * 1.8))

                # Fierce narrowing vertical slit pupil with golden-white rim glow
                slit_w = max(2.2, 6.2 * (1.0 - 0.44 * max(0.0, eye_open - 0.55)))
                slit_glow = QPainterPath()
                slit_glow.moveTo(0.0, -eh * 1.05)
                slit_glow.quadTo(slit_w * 1.9, 0.0, 0.0, eh * 1.05)
                slit_glow.quadTo(-slit_w * 1.9, 0.0, 0.0, -eh * 1.05)
                slit_glow.closeSubpath()
                p.setBrush(QColor(255, 255, 245, 130))
                p.drawPath(slit_glow)

                slit = QPainterPath()
                slit.moveTo(0.0, -eh * 1.08)
                slit.quadTo(slit_w, 0.0, 0.0, eh * 1.08)
                slit.quadTo(-slit_w, 0.0, 0.0, -eh * 1.08)
                slit.closeSubpath()
                p.setBrush(QColor(7, 18, 28, 250))
                p.drawPath(slit)

                # Crisp diagonal cornea catchlight
                p.setBrush(QColor(255, 255, 255, 240))
                p.drawEllipse(QPointF(-slit_w * 1.8, -eh * 0.24), 4.2, 2.1)
                p.restore()

                # Delicate inlaid-gold upper eyelid rim crease (subtle Wakfu temple ornament)
                brow_rim = QPainterPath()
                brow_rim.moveTo(-ew * 1.08, -1.0)
                brow_rim.cubicTo(-ew * 0.42, -eh * 1.52, ew * 0.48, -eh * 1.38, ew * 1.10, -2.0)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(246, 206, 86, int(round(190 * eye_open))), 1.7, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(brow_rim)

                # Anime lens-flare cyan-white gleam flash when the dragon eye snaps open!
                if glint_flash > 0.04:
                    fl_w = ew * (1.2 + 0.9 * glint_flash)
                    fl_h = 3.2 * glint_flash
                    fg_l = QLinearGradient(QPointF(-fl_w, 0.0), QPointF(fl_w, 0.0))
                    fg_l.setColorAt(0.0, QColor(110, 248, 255, 0))
                    fg_l.setColorAt(0.5, QColor(240, 254, 255, int(round(225 * glint_flash))))
                    fg_l.setColorAt(1.0, QColor(110, 248, 255, 0))
                    p.setPen(Qt.NoPen)
                    p.setBrush(fg_l)
                    p.drawPolygon(QPolygonF([
                        QPointF(-fl_w, 0.0),
                        QPointF(0.0, -fl_h),
                        QPointF(fl_w, 0.0),
                        QPointF(0.0, fl_h),
                    ]))
                p.restore()
            p.restore()

        # 3. Bottom-Right Corner: Tapered Sculpted Osamodas Arrow-Tail Whip Flourish!
        if 0.44 <= el <= dur - 0.22:
            tu = min(1.0, (el - 0.44) / 0.28)
            te = 1.0 - (1.0 - tu) ** 3
            tfade = max(0.0, 1.0 - max(0.0, (el - (dur - 0.62)) / 0.40))
            if tfade > 0.02:
                p.save()
                p.setOpacity(alpha * tfade)
                p_start = QPointF(w + 14.0, h - 10.0)
                p_c1 = QPointF(w - 78.0 * te, h - 4.0)
                p_c2 = QPointF(w - 142.0 * te, h - 118.0 * te)
                p_tip = QPointF(w - 224.0 * te, h - 160.0 * te)

                # Tapered thick-to-thin draconic tail body ribbon
                tail_body = QPainterPath()
                tail_body.moveTo(p_start.x(), p_start.y() - 11.0)
                tail_body.cubicTo(p_c1.x() + 4.0, p_c1.y() - 8.5, p_c2.x() + 4.0, p_c2.y() - 5.0, p_tip.x(), p_tip.y())
                tail_body.cubicTo(p_c2.x() - 4.0, p_c2.y() + 5.0, p_c1.x() - 5.0, p_c1.y() + 9.5, p_start.x(), p_start.y() + 12.0)
                tail_body.closeSubpath()
                tg = QLinearGradient(p_start, p_tip)
                tg.setColorAt(0.0, QColor(14, 54, 76, 228))
                tg.setColorAt(0.55, QColor(30, 134, 174, 215))
                tg.setColorAt(1.0, QColor(112, 244, 255, 220))
                p.setPen(Qt.NoPen)
                p.setBrush(tg)
                p.drawPath(tail_body)

                # Luminous cyan energy wake + inlaid golden dorsal ridge along the curve
                tail_center = QPainterPath()
                tail_center.moveTo(p_start)
                tail_center.cubicTo(p_c1, p_c2, p_tip)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(72, 234, 255, 86), 14.0, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(tail_center)
                p.setPen(QPen(QColor(246, 206, 82, 232), 3.4, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(tail_center)
                p.setPen(QPen(QColor(255, 252, 232, 220), 1.2, Qt.SolidLine, Qt.RoundCap))
                p.drawPath(tail_center)

                # Beveled Osamodas temple arrow-pinnacle barb head (lit ivory-gold top half + deep teal lower half!)
                ang = math.atan2(p_tip.y() - p_c2.y(), p_tip.x() - p_c2.x())
                p.translate(p_tip)
                p.rotate(math.degrees(ang))
                p.setPen(Qt.NoPen)
                # Soft halo around arrowhead
                ah = QRadialGradient(QPointF(8.0, 0.0), 30.0)
                ah.setColorAt(0.0, QColor(124, 248, 255, 145))
                ah.setColorAt(0.55, QColor(246, 206, 82, 68))
                ah.setColorAt(1.0, QColor(20, 82, 112, 0))
                p.setBrush(ah)
                p.drawEllipse(QPointF(8.0, 0.0), 30.0, 22.0)
                # Upper lit gold-ivory facet
                p.setBrush(QColor(250, 226, 134, 245))
                p.drawPolygon(QPolygonF([QPointF(30.0, 0.0), QPointF(-12.0, -15.0), QPointF(-3.0, 0.0)]))
                # Lower shaded petrol-teal facet
                p.setBrush(QColor(22, 92, 124, 240))
                p.drawPolygon(QPolygonF([QPointF(30.0, 0.0), QPointF(-3.0, 0.0), QPointF(-12.0, 15.0)]))
                # Crisp luminous spear ridge
                p.setPen(QPen(QColor(255, 254, 240, 235), 1.4, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(-3.0, 0.0), QPointF(28.0, 0.0))
                p.restore()

        # 4. Bottom-Left Hero: Petrol-Cyan-Gold Temple Aura + 16-Frame Symbiosis Transformation + kxm Tag
        aura_r = spr_size * 0.78
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(88, 240, 255, 132))
        aura.setColorAt(0.42, QColor(244, 198, 68, 66))
        aura.setColorAt(0.75, QColor(18, 64, 88, 42))
        aura.setColorAt(1.0, QColor(8, 14, 22, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.48, el / dur, "light", acc, QColor("#f4c542"), alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.26) / 0.52 if 0.26 <= el <= 0.78 else -1.0
        self._paint_kxm_tag(p, cx + 10.0, cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_osamodas_jamajam_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Osamodas Jamajam Summon: Seamless Temple Summoning Altar bounce rings on bottom edge + carved leaping beast paw prints along right flank."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.20:
            u = el / 0.20
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.14 + 0.86 * e
            scale = 0.78 + 0.24 * e
        elif el < dur - 0.40:
            alpha = 1.0
            scale = 1.0 + 0.02 * math.sin((el - 0.20) * 7.5)
        else:
            u = min(1.0, (el - (dur - 0.40)) / 0.40)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.03 * e

        acc = QColor(spec.accent_hex)
        spr_size = min(305.0, max(215.0, min(w, h) * 0.33))
        cx = max(150.0, min(w * 0.15, 225.0))
        cy = h - spr_size * 0.54 - 38.0

        p.save()
        p.setOpacity(alpha)

        # 1. Bottom Edge: Seamless Feathered Temple Summoning Altar Glow + Perspective Runic Bounce Rings (ZERO hard clip edge!)
        if el >= 0.16:
            bu = min(1.0, (el - 0.16) / 0.98)
            be = 1.0 - (1.0 - bu) ** 3
            bfade = max(0.0, 1.0 - max(0.0, (bu - 0.46) / 0.54))
            if bfade > 0.02:
                p.save()
                p.setOpacity(alpha * bfade)
                # Squash coordinate space vertically so the radial gradient fades to alpha=0 completely inside the ellipse!
                altar_rx = w * (0.26 + 0.58 * be)
                altar_ry = min(115.0, max(76.0, h * 0.145))
                p.save()
                p.translate(cx, h)
                p.scale(1.0, altar_ry / max(1.0, altar_rx))
                ag = QRadialGradient(QPointF(0.0, 0.0), altar_rx)
                ag.setColorAt(0.0, QColor(255, 246, 156, 205))
                ag.setColorAt(0.28, QColor(112, 242, 255, 132))
                ag.setColorAt(0.58, QColor(244, 198, 66, 56))
                ag.setColorAt(0.84, QColor(24, 96, 128, 18))
                ag.setColorAt(1.0, QColor(20, 72, 92, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(ag)
                p.drawEllipse(QPointF(0.0, 0.0), altar_rx, altar_rx)
                p.restore()

                # Expanding concentric golden-cyan perspective runic bounce waves across bottom edge
                ring_a = max(0.0, 1.0 - bu * 0.92)
                rx1, ry1 = 44.0 + w * 0.56 * be, 14.0 + 48.0 * be
                rx2, ry2 = 26.0 + w * 0.40 * be, 9.0 + 34.0 * be
                p.setBrush(Qt.NoBrush)
                # Soft outer glow halo on primary shockwave ring
                p.setPen(QPen(QColor(110, 242, 255, int(round(78 * ring_a))), max(3.5, 9.5 * ring_a)))
                p.drawEllipse(QPointF(cx, h - 2.0), rx1, ry1)
                # Crisp golden core ring
                p.setPen(QPen(QColor(255, 238, 138, int(round(220 * ring_a))), max(1.2, 3.2 * ring_a)))
                p.drawEllipse(QPointF(cx, h - 2.0), rx1, ry1)
                # Inner bright cyan ring
                p.setPen(QPen(QColor(156, 250, 255, int(round(205 * ring_a))), max(1.0, 2.0 * ring_a)))
                p.drawEllipse(QPointF(cx, h - 2.0), rx2, ry2)

                # Small glowing Temple chevron diamonds orbiting along the outer summoning arc
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 248, 200, int(round(225 * ring_a))))
                for k_d in range(5):
                    ang_d = -math.pi * (0.10 + k_d * 0.20) - bu * 0.32
                    dx_r = cx + math.cos(ang_d) * rx1
                    dy_r = (h - 2.0) + math.sin(ang_d) * ry1
                    if 10.0 <= dx_r <= w - 10.0 and dy_r <= h - 4.0:
                        dr = 4.6 * (0.65 + 0.35 * ring_a)
                        p.drawPolygon(QPolygonF([
                            QPointF(dx_r, dy_r - dr),
                            QPointF(dx_r + dr * 1.1, dy_r),
                            QPointF(dx_r, dy_r + dr),
                            QPointF(dx_r - dr * 1.1, dy_r),
                        ]))
                p.restore()

        # 2. Right Lateral Edge: Soft Temple Veil + Gold Inlay + 5 Leaping Carved Beast Paw Prints (BR -> TR)!
        if el >= 0.34:
            su = min(1.0, (el - 0.34) / 0.30)
            if el < dur - 0.48:
                r_ext = 1.0 - (1.0 - su) ** 3
            else:
                u_r = min(1.0, (el - (dur - 0.48)) / 0.48)
                r_ext = max(0.0, 1.0 - u_r * u_r)

            if r_ext > 0.02:
                lat_w = min(156.0, max(104.0, w * 0.12)) * r_ext
                p.setPen(Qt.NoPen)
                rg = QLinearGradient(QPointF(w, h * 0.5), QPointF(w - lat_w, h * 0.5))
                rg.setColorAt(0.0, QColor(16, 66, 90, int(round(182 * r_ext))))
                rg.setColorAt(0.42, QColor(68, 212, 242, int(round(94 * r_ext))))
                rg.setColorAt(0.76, QColor(246, 206, 82, int(round(36 * r_ext))))
                rg.setColorAt(1.0, QColor(20, 78, 104, 0))
                p.setBrush(rg)
                p.drawRect(QRectF(w - lat_w, 0.0, lat_w, h))

                # Delicate inlaid-gold vertical temple trim accent near the right edge
                gx = w - 14.0 * r_ext
                gg_r = QLinearGradient(QPointF(gx, 0.0), QPointF(gx, h))
                gg_r.setColorAt(0.0, QColor(246, 206, 82, 0))
                gg_r.setColorAt(0.25, QColor(246, 206, 82, int(round(170 * r_ext))))
                gg_r.setColorAt(0.75, QColor(255, 240, 152, int(round(170 * r_ext))))
                gg_r.setColorAt(1.0, QColor(246, 206, 82, 0))
                p.setBrush(gg_r)
                p.drawRect(QRectF(gx - 1.5, 0.0, 3.0, h))

                # 5 Staggered Leaping Beast Paw Prints stamping up along the right flank (contrasting dark-teal temple backing + glowing gold-cyan core!)
                paw_steps = (
                    (w - 72.0, h - 94.0, -32.0, 0.38, 0.92),
                    (w - 118.0, h * 0.70, -14.0, 0.48, 1.00),
                    (w - 66.0, h * 0.50, -36.0, 0.58, 1.04),
                    (w - 114.0, h * 0.30, -18.0, 0.68, 0.96),
                    (w - 70.0, 92.0, -40.0, 0.78, 0.90),
                )
                for px, py, rot_d, t_on, p_sc in paw_steps:
                    pt_el = el - t_on
                    if pt_el <= 0.0:
                        continue
                    pop = min(1.0, pt_el / 0.14)
                    pop_s = (0.58 + 0.48 * (1.0 - (1.0 - pop) ** 3)) * p_sc
                    p_fade = max(0.0, 1.0 - max(0.0, (pt_el - 0.52) / 0.56))
                    if p_fade <= 0.02:
                        continue
                    p.save()
                    p.setOpacity(alpha * p_fade)
                    p.translate(px, py)
                    p.rotate(rot_d)
                    p.scale(pop_s, pop_s)

                    # Soft glowing gold-cyan temple aura beneath each paw print
                    pg = QRadialGradient(QPointF(0.0, 0.0), 38.0)
                    pg.setColorAt(0.0, QColor(255, 232, 118, 165))
                    pg.setColorAt(0.50, QColor(88, 240, 255, 92))
                    pg.setColorAt(1.0, QColor(20, 82, 108, 0))
                    p.setPen(Qt.NoPen)
                    p.setBrush(pg)
                    p.drawEllipse(QPointF(0.0, 0.0), 38.0, 38.0)

                    # Expanding stamp ripple ring right when the paw hits!
                    if pt_el < 0.34:
                        ru = pt_el / 0.34
                        p.setBrush(Qt.NoBrush)
                        p.setPen(QPen(QColor(140, 248, 255, int(round(190 * (1.0 - ru)))), max(1.0, 2.4 * (1.0 - ru))))
                        p.drawEllipse(QPointF(0.0, -2.0), 18.0 + 26.0 * ru, 18.0 + 26.0 * ru)
                        p.setPen(Qt.NoPen)

                    palm = QPainterPath()
                    palm.moveTo(0.0, -4.0)
                    palm.cubicTo(12.0, -6.0, 15.0, 8.0, 8.0, 13.0)
                    palm.quadTo(0.0, 10.0, -8.0, 13.0)
                    palm.cubicTo(-15.0, 8.0, -12.0, -6.0, 0.0, -4.0)
                    palm.closeSubpath()

                    # Deep petrol-teal carved stone recess backing (ensures crisp readability on light AND dark maps!)
                    p.save()
                    p.translate(0.0, 2.0)
                    p.scale(1.16, 1.16)
                    p.setBrush(QColor(12, 46, 66, 208))
                    p.drawPath(palm)
                    for tx_p, ty_p, tr_a in ((-13.0, -12.0, -24.0), (0.0, -18.0, 0.0), (13.0, -12.0, 24.0)):
                        p.save()
                        p.translate(tx_p, ty_p)
                        p.rotate(tr_a)
                        p.drawEllipse(QPointF(0.0, 0.0), 4.8, 7.4)
                        p.restore()
                    p.restore()

                    # Luminous gold-ivory-cyan glowing paw print core
                    pad_g = QLinearGradient(QPointF(0.0, -22.0), QPointF(0.0, 16.0))
                    pad_g.setColorAt(0.0, QColor(255, 253, 236, 248))
                    pad_g.setColorAt(0.52, QColor(248, 208, 82, 242))
                    pad_g.setColorAt(1.0, QColor(96, 240, 255, 232))
                    p.setBrush(pad_g)
                    p.drawPath(palm)
                    for tx_p, ty_p, tr_a in ((-13.0, -12.0, -24.0), (0.0, -18.0, 0.0), (13.0, -12.0, 24.0)):
                        p.save()
                        p.translate(tx_p, ty_p)
                        p.rotate(tr_a)
                        p.drawEllipse(QPointF(0.0, 0.0), 4.5, 7.1)
                        p.restore()
                    p.restore()

                # Delicate twinkling white-cyan summon stars drifting across right flank
                stars = QPainterPath()
                for k in range(8):
                    sy = h * (0.12 + k * 0.11) + math.sin(el * 6.0 + k) * 8.0
                    sx = w - (26.0 + ((k * 37) % 92)) * r_ext
                    sr = (4.2 + (k % 3) * 2.4) * r_ext
                    stars.moveTo(sx, sy - sr)
                    stars.lineTo(sx + sr * 0.25, sy - sr * 0.25)
                    stars.lineTo(sx + sr, sy)
                    stars.lineTo(sx + sr * 0.25, sy + sr * 0.25)
                    stars.lineTo(sx, sy + sr)
                    stars.lineTo(sx - sr * 0.25, sy + sr * 0.25)
                    stars.lineTo(sx - sr, sy)
                    stars.lineTo(sx - sr * 0.25, sy - sr * 0.25)
                    stars.closeSubpath()
                p.setBrush(QColor(240, 254, 255, 236))
                p.drawPath(stars)

        # 3. Bottom-Left Hero: Warm Summoning Altar Glow + 16-Frame Bouncy Jamajam + kxm Tag
        aura_r = spr_size * 0.74
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(116, 246, 255, 138))
        aura.setColorAt(0.48, QColor(246, 206, 84, 72))
        aura.setColorAt(1.0, QColor(12, 24, 34, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.46, el / dur, "light", acc, QColor("#f4c542"), alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.22) / 0.48 if 0.22 <= el <= 0.70 else -1.0
        self._paint_kxm_tag(p, cx + 10.0, cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    @staticmethod
    def _paint_kama_coin(
        p: QPainter,
        cx: float,
        cy: float,
        r: float,
        tilt_phase: float,
        spin_deg: float,
        alpha_k: float,
    ) -> None:
        """Render a high-craft 3D-foreshortened Wakfu Kama coin (milled rim + recessed dish + crossed-K emblem)."""
        if alpha_k <= 0.02 or r < 4.0:
            return
        # Smooth 3D coin tumble foreshortening (never flattens to 0px)
        fy = 0.34 + 0.66 * abs(math.cos(tilt_phase))
        thick = r * (0.24 + 0.16 * (1.0 - fy))
        p.save()
        p.setOpacity(p.opacity() * alpha_k)
        p.translate(cx, cy)
        p.rotate(spin_deg)

        # 1. Soft dark-bronze drop shadow for crisp contrast on bright & dark Wakfu maps
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(42, 22, 4, 96))
        p.drawEllipse(QPointF(2.0, thick + 3.0), r * 1.04, r * fy * 1.04)

        # 2. 3D Milled/Reeded Coin Thickness Edge (extruded lower rim matching Wakfu Kama reference!)
        rim_path = QPainterPath()
        rim_path.moveTo(-r, 0.0)
        rim_path.lineTo(-r, thick)
        rim_path.arcTo(QRectF(-r, thick - r * fy, 2.0 * r, 2.0 * r * fy), 180.0, 180.0)
        rim_path.lineTo(r, 0.0)
        rim_path.arcTo(QRectF(-r, -r * fy, 2.0 * r, 2.0 * r * fy), 0.0, -180.0)
        rim_path.closeSubpath()
        eg = QLinearGradient(QPointF(-r, 0.0), QPointF(r, 0.0))
        eg.setColorAt(0.0, QColor(126, 70, 8, 250))
        eg.setColorAt(0.24, QColor(248, 198, 36, 252))
        eg.setColorAt(0.48, QColor(172, 102, 14, 250))
        eg.setColorAt(0.76, QColor(255, 224, 82, 252))
        eg.setColorAt(1.0, QColor(112, 60, 6, 250))
        p.setBrush(eg)
        p.drawPath(rim_path)

        # Crisp vertical milled ridges along the coin thickness edge
        p.setPen(QPen(QColor(96, 52, 6, 155), max(0.8, r * 0.055), Qt.SolidLine, Qt.FlatCap))
        n_ridges = 9
        for i_r in range(1, n_ridges):
            ang_r = math.pi * (i_r / n_ridges)
            rx_r = -math.cos(ang_r) * r * 0.94
            ry_top = math.sin(ang_r) * r * fy * 0.95
            p.drawLine(QPointF(rx_r, ry_top), QPointF(rx_r, ry_top + thick * 0.92))

        # 3. Top Coin Face: Outer Beveled Sunlit Gold Rim
        p.setPen(Qt.NoPen)
        fg = QLinearGradient(QPointF(-r, -r * fy), QPointF(r, r * fy))
        fg.setColorAt(0.0, QColor(255, 246, 152, 255))
        fg.setColorAt(0.32, QColor(255, 214, 46, 255))
        fg.setColorAt(0.72, QColor(226, 152, 18, 255))
        fg.setColorAt(1.0, QColor(158, 92, 10, 255))
        p.setBrush(fg)
        p.drawEllipse(QPointF(0.0, 0.0), r, r * fy)

        # 4. Recessed Inner Circular Medallion Dish (warm deep amber-gold inner bevel!)
        ri = r * 0.78
        p.setBrush(QColor(138, 78, 8, 235))
        p.drawEllipse(QPointF(0.0, -r * fy * 0.03), ri * 1.03, ri * fy * 1.03)
        dg = QLinearGradient(QPointF(-ri, -ri * fy), QPointF(ri, ri * fy))
        dg.setColorAt(0.0, QColor(186, 114, 14, 252))
        dg.setColorAt(0.45, QColor(224, 154, 20, 252))
        dg.setColorAt(1.0, QColor(252, 204, 46, 252))
        p.setBrush(dg)
        p.drawEllipse(QPointF(0.0, r * fy * 0.02), ri, ri * fy)

        # 5. Iconic Wakfu Angular Crossed-'K' Kama Emblem inside the foreshortened face!
        p.save()
        p.scale(r / 20.0, (r * fy) / 20.0)
        k_sym = QPainterPath()
        # Main bold vertical-slanted stem of the Wakfu Kama K
        k_sym.addPolygon(QPolygonF([
            QPointF(-5.5, -10.5),
            QPointF(-0.8, -10.5),
            QPointF(-2.6, 10.5),
            QPointF(-7.4, 10.5),
        ]))
        # Upper diagonal wing of K
        k_sym.addPolygon(QPolygonF([
            QPointF(-2.0, -1.2),
            QPointF(7.6, -10.4),
            QPointF(11.0, -8.2),
            QPointF(1.2, 1.4),
        ]))
        # Lower diagonal kick of K
        k_sym.addPolygon(QPolygonF([
            QPointF(-1.4, -0.5),
            QPointF(2.6, -1.6),
            QPointF(10.8, 9.6),
            QPointF(5.8, 10.6),
        ]))
        # Twin Wakfu currency cross-bars slicing across the K!
        k_sym.addPolygon(QPolygonF([
            QPointF(-11.2, -3.6),
            QPointF(7.8, -3.6),
            QPointF(6.8, -0.8),
            QPointF(-10.4, -0.8),
        ]))
        k_sym.addPolygon(QPolygonF([
            QPointF(-10.6, 1.6),
            QPointF(8.6, 1.6),
            QPointF(7.8, 4.4),
            QPointF(-9.8, 4.4),
        ]))
        k_sym.setFillRule(Qt.WindingFill)
        # Embossed bronze shadow + gleaming sunlit yellow-gold face
        p.save()
        p.translate(0.9, 1.2)
        p.setBrush(QColor(118, 64, 6, 178))
        p.drawPath(k_sym)
        p.restore()
        kg = QLinearGradient(QPointF(-10.0, -10.0), QPointF(10.0, 10.0))
        kg.setColorAt(0.0, QColor(255, 252, 186, 255))
        kg.setColorAt(0.55, QColor(255, 232, 84, 255))
        kg.setColorAt(1.0, QColor(242, 184, 34, 255))
        p.setBrush(kg)
        p.drawPath(k_sym)
        p.restore()

        # 6. Crisp white-gold specular glint dots on the upper-left & right rim (iconic reference highlight!)
        glint_pulse = 0.65 + 0.35 * abs(math.sin(tilt_phase * 1.4))
        p.setBrush(QColor(255, 255, 236, int(round(238 * glint_pulse))))
        p.drawEllipse(QPointF(-r * 0.66, -r * fy * 0.42), r * 0.16, r * fy * 0.12)
        p.drawEllipse(QPointF(r * 0.72, r * fy * 0.22), r * 0.11, r * fy * 0.09)
        p.restore()

    def _paint_anutrof_kama_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Anutrof Perfórserker: Golden vault lateral gleam + cascading 3D Wakfu Kama coins pouring from top corners to bottom corners + 16-frame animated Perfórserker."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.24:
            u = el / 0.24
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.12 + 0.88 * e
            scale = 0.74 + 0.28 * e
            slide_x = (1.0 - e) * -48.0
            slide_y = (1.0 - e) * 34.0
        elif el < dur - 0.46:
            alpha = 1.0
            scale = 1.0 + 0.02 * math.sin((el - 0.24) * 7.2)
            slide_x = 0.0
            slide_y = math.sin((el - 0.24) * 5.2) * 3.5
        else:
            u = min(1.0, (el - (dur - 0.46)) / 0.46)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.04 * e
            slide_x = e * 12.0
            slide_y = -e * 18.0

        # Horizontal emerge-and-retract envelope for lateral treasure-gold edge glow
        if el < 0.34:
            ext = 1.0 - (1.0 - el / 0.34) ** 3
        elif el < dur - 0.56:
            ext = 1.0 + 0.04 * math.sin((el - 0.34) * 6.8)
        else:
            u_r = min(1.0, (el - (dur - 0.56)) / 0.56)
            ext = max(0.0, 1.0 - (u_r * u_r * (3.0 - 2.0 * u_r)))

        acc = QColor(spec.accent_hex)
        sec = QColor(spec.secondary_hex)
        spr_size = min(335.0, max(230.0, min(w, h) * 0.36))
        cx = max(164.0, min(w * 0.16, 240.0)) + slide_x
        cy = h - spr_size * 0.54 - 38.0 + slide_y
        lat_w = min(168.0, max(108.0, w * 0.13))
        cur_w = max(2.0, lat_w * ext)
        pulse = 0.88 + 0.12 * math.sin(el * 10.5)

        p.save()
        p.setOpacity(alpha)

        # 1. Lateral Warm Treasure-Gold Veil + Top-Corner Vault Sunbeams (center stays 100% open!)
        if ext > 0.02:
            p.setPen(Qt.NoPen)
            for is_right in (False, True):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                vw = cur_w * 1.18
                rect = QRectF(w - vw, 0.0, vw, h) if is_right else QRectF(0.0, 0.0, vw, h)
                lg = QLinearGradient(QPointF(edge_x, h * 0.5), QPointF(edge_x + inw * vw, h * 0.5))
                lg.setColorAt(0.0, QColor(112, 66, 8, int(round(178 * pulse))))
                lg.setColorAt(0.32, QColor(232, 168, 28, int(round(108 * pulse))))
                lg.setColorAt(0.68, QColor(255, 226, 98, int(round(40 * pulse))))
                lg.setColorAt(1.0, QColor(232, 168, 28, 0))
                p.setBrush(lg)
                p.drawRect(rect)

                # Soft sunlit golden vault flare radiating out of TL & TR corners (circular radius = seamless alpha=0 fade!)
                flare_r = cur_w * 1.50
                cg = QRadialGradient(QPointF(edge_x, 0.0), flare_r)
                cg.setColorAt(0.0, QColor(255, 248, 178, int(round(190 * pulse))))
                cg.setColorAt(0.38, QColor(246, 194, 48, int(round(102 * pulse))))
                cg.setColorAt(0.74, QColor(186, 118, 16, int(round(28 * pulse))))
                cg.setColorAt(1.0, QColor(186, 118, 16, 0))
                p.setBrush(cg)
                p.drawEllipse(QPointF(edge_x, 0.0), flare_r, flare_r)

                # Subtle diagonal vault shimmer rays slanting down from each top corner
                for r_i, (ang_x, ray_w, ray_len) in enumerate(((0.22, 34.0, 260.0), (0.62, 22.0, 210.0))):
                    tip_x = edge_x + inw * (cur_w * (0.55 + ang_x * 0.95))
                    tip_y = ray_len * ext
                    ray = QPolygonF([
                        QPointF(edge_x, 0.0),
                        QPointF(tip_x - inw * ray_w * 0.5, tip_y),
                        QPointF(tip_x + inw * ray_w * 0.5, tip_y * 0.92),
                    ])
                    rg = QLinearGradient(QPointF(edge_x, 0.0), QPointF(tip_x, tip_y))
                    rg.setColorAt(0.0, QColor(255, 248, 186, int(round(115 * pulse))))
                    rg.setColorAt(0.6, QColor(252, 206, 62, int(round(48 * pulse))))
                    rg.setColorAt(1.0, QColor(252, 206, 62, 0))
                    p.setBrush(rg)
                    p.drawPolygon(ray)

        # 2. Cascading 3D Wakfu Kama Coins pouring from TOP-LEFT -> BOTTOM-LEFT and TOP-RIGHT -> BOTTOM-RIGHT!
        # Tuple: (side_right, t_start, fall_dur, x_top_off, x_bot_off, radius, tilt_spd, spin_base, phase0)
        kama_streams = (
            # Left flank cascade (TL -> BL)
            (False, 0.02, 1.18, 28.0, 48.0, 21.0, 6.2, -16.0, 0.2),
            (False, 0.14, 1.24, 92.0, 128.0, 16.5, 7.4, 18.0, 1.4),
            (False, 0.26, 1.14, 54.0, 82.0, 24.5, 5.4, -10.0, 2.5),
            (False, 0.40, 1.22, 126.0, 152.0, 14.5, 8.2, 24.0, 0.9),
            (False, 0.54, 1.16, 36.0, 62.0, 19.5, 6.6, -22.0, 3.3),
            (False, 0.70, 1.18, 86.0, 118.0, 22.5, 5.8, 12.0, 4.1),
            (False, 0.88, 1.12, 46.0, 74.0, 17.0, 7.2, -14.0, 2.0),
            (False, 1.06, 1.08, 112.0, 140.0, 15.5, 6.8, 20.0, 5.0),
            # Right flank cascade (TR -> BR)
            (True, 0.00, 1.16, 34.0, 54.0, 23.0, 5.8, 15.0, 0.7),
            (True, 0.12, 1.22, 98.0, 134.0, 17.5, 7.6, -18.0, 2.1),
            (True, 0.24, 1.12, 58.0, 88.0, 25.5, 5.2, 11.0, 3.5),
            (True, 0.36, 1.24, 132.0, 158.0, 15.0, 8.4, -24.0, 1.2),
            (True, 0.50, 1.15, 40.0, 68.0, 20.5, 6.4, 21.0, 4.4),
            (True, 0.66, 1.18, 92.0, 122.0, 23.5, 5.6, -13.0, 2.9),
            (True, 0.82, 1.14, 50.0, 78.0, 18.0, 7.0, 17.0, 0.4),
            (True, 1.00, 1.10, 116.0, 146.0, 16.0, 6.9, -19.0, 3.8),
        )
        # Render distant/smaller coins first, larger hero coins on top for clean depth!
        for is_right, t0, fdur, x_top, x_bot, r_coin, t_spd, sp_base, ph0 in sorted(kama_streams, key=lambda c: c[5]):
            local_t = el - t0
            if local_t < 0.0 or local_t > fdur + 0.16:
                continue
            u_f = min(1.0, local_t / fdur)
            # Gravity-accelerated drop from top corner to bottom corner with gentle natural sway
            y_pos = -34.0 + (u_f ** 1.36) * (h + 62.0)
            inw = -1.0 if is_right else 1.0
            edge_x = w if is_right else 0.0
            sway = math.sin(local_t * 5.2 + ph0) * 14.0
            x_off = x_top + (x_bot - x_top) * u_f + sway * (0.4 + 0.6 * u_f)
            x_pos = edge_x + inw * x_off

            c_fade = min(1.0, local_t / 0.12) * max(0.0, 1.0 - max(0.0, (local_t - fdur * 0.86) / (fdur * 0.18 + 0.14)))
            if c_fade <= 0.02:
                continue

            # Silky golden motion-wake ribbon trailing upward behind each falling Kama
            trail_len = 28.0 + 54.0 * u_f
            tg = QLinearGradient(QPointF(x_pos, y_pos), QPointF(x_pos - inw * 10.0, y_pos - trail_len))
            tg.setColorAt(0.0, QColor(255, 224, 86, int(round(115 * c_fade))))
            tg.setColorAt(0.55, QColor(246, 184, 34, int(round(48 * c_fade))))
            tg.setColorAt(1.0, QColor(246, 184, 34, 0))
            p.setPen(QPen(QBrush(tg), max(2.0, r_coin * 0.42), Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x_pos, y_pos), QPointF(x_pos - inw * 8.0, y_pos - trail_len))

            tilt_p = ph0 + local_t * t_spd
            spin_d = sp_base + math.sin(local_t * 3.8 + ph0) * 18.0
            self._paint_kama_coin(p, x_pos, y_pos, r_coin, tilt_p, spin_d, c_fade)

            # Bottom-corner golden clink sparkle & expanding shimmer ring when a Kama lands near the bottom edge!
            if y_pos >= h - 54.0 and y_pos <= h + 28.0:
                sp_u = max(0.0, min(1.0, (y_pos - (h - 54.0)) / 82.0))
                sp_a = math.sin(sp_u * math.pi)
                if sp_a > 0.05:
                    p.save()
                    p.setOpacity(alpha * sp_a)
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor(255, 236, 128, int(round(185 * sp_a))), max(1.0, 2.2 * (1.0 - sp_u))))
                    p.drawEllipse(QPointF(x_pos, min(h - 8.0, y_pos)), 10.0 + 28.0 * sp_u, 4.0 + 10.0 * sp_u)
                    sr = 8.0 + 7.0 * sp_a
                    sy_c = min(h - 14.0, y_pos - 6.0)
                    star = QPainterPath()
                    star.moveTo(x_pos, sy_c - sr)
                    star.lineTo(x_pos + sr * 0.24, sy_c - sr * 0.24)
                    star.lineTo(x_pos + sr, sy_c)
                    star.lineTo(x_pos + sr * 0.24, sy_c + sr * 0.24)
                    star.lineTo(x_pos, sy_c + sr)
                    star.lineTo(x_pos - sr * 0.24, sy_c + sr * 0.24)
                    star.lineTo(x_pos - sr, sy_c)
                    star.lineTo(x_pos - sr * 0.24, sy_c - sr * 0.24)
                    star.closeSubpath()
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 252, 214, 240))
                    p.drawPath(star)
                    p.restore()

        # 3. Bottom-Right Seamless Golden Treasure Clink Glow (scaled coordinate space -> zero clip edge!)
        if ext > 0.04:
            br_rx = cur_w * 1.25
            br_ry = cur_w * 0.72
            p.save()
            p.translate(w - 56.0, h - 8.0)
            p.scale(1.0, br_ry / max(1.0, br_rx))
            p.setPen(Qt.NoPen)
            br_g = QRadialGradient(QPointF(0.0, 0.0), br_rx)
            br_g.setColorAt(0.0, QColor(255, 236, 126, int(round(140 * ext * pulse))))
            br_g.setColorAt(0.45, QColor(232, 162, 24, int(round(62 * ext * pulse))))
            br_g.setColorAt(0.80, QColor(148, 86, 10, int(round(16 * ext * pulse))))
            br_g.setColorAt(1.0, QColor(148, 86, 10, 0))
            p.setBrush(br_g)
            p.drawEllipse(QPointF(0.0, 0.0), br_rx, br_rx)
            p.restore()

        # 4. Bottom-Left Hero: Warm Treasure-Gold Aura + 16-Frame Animated Perfórserker + kxm Tag
        aura_r = spr_size * 0.78
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(255, 232, 118, 138))
        aura.setColorAt(0.44, QColor(sec.red(), sec.green(), sec.blue(), 82))
        aura.setColorAt(0.76, QColor(156, 98, 12, 42))
        aura.setColorAt(1.0, QColor(18, 12, 4, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.48, el / dur, "light", acc, QColor("#fff199"), alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.24) / 0.52 if 0.24 <= el <= 0.76 else -1.0
        self._paint_kxm_tag(p, max(205.0, cx + 22.0), cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    @staticmethod
    def _paint_steampunk_collar(
        p: QPainter,
        cx: float,
        cy: float,
        w_col: float,
        h_col: float,
        *,
        with_rivets: bool = True,
    ) -> None:
        """Render a 3D cylindrical steampunk gold-and-black riveted pipe collar/flange."""
        x0 = cx - w_col * 0.5
        y0 = cy - h_col * 0.5
        # Soft drop shadow behind collar
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(8, 5, 14, 155))
        p.drawRoundedRect(QRectF(x0 + 1.5, y0 + 2.5, w_col, h_col), 3.0, 3.0)

        # Outer dark-iron locking rims (top & bottom black-steel bands)
        ir_g = QLinearGradient(QPointF(x0, cy), QPointF(x0 + w_col, cy))
        ir_g.setColorAt(0.0, QColor(14, 12, 18, 250))
        ir_g.setColorAt(0.28, QColor(58, 54, 68, 252))
        ir_g.setColorAt(0.55, QColor(24, 21, 30, 252))
        ir_g.setColorAt(0.84, QColor(48, 44, 58, 250))
        ir_g.setColorAt(1.0, QColor(10, 8, 14, 250))
        p.setBrush(ir_g)
        p.drawRoundedRect(QRectF(x0, y0, w_col, h_col), 3.0, 3.0)

        # Raised metallic bronze-gold center flange band
        band_h = h_col * 0.58
        band_y = cy - band_h * 0.5
        gg = QLinearGradient(QPointF(x0 - 2.0, cy), QPointF(x0 + w_col + 2.0, cy))
        gg.setColorAt(0.0, QColor(82, 50, 8, 252))
        gg.setColorAt(0.24, QColor(238, 178, 48, 255))
        gg.setColorAt(0.42, QColor(255, 242, 162, 255))
        gg.setColorAt(0.68, QColor(198, 134, 24, 255))
        gg.setColorAt(1.0, QColor(64, 38, 6, 252))
        p.setBrush(gg)
        p.drawRoundedRect(QRectF(x0 - 2.0, band_y, w_col + 4.0, band_h), 2.5, 2.5)

        # Crisp dark-steel bolts / rivets across the gold band
        if with_rivets:
            for rx_f in (-0.34, 0.0, 0.34):
                rx = cx + w_col * rx_f
                p.setBrush(QColor(22, 16, 24, 240))
                p.drawEllipse(QPointF(rx, cy), 2.3, 2.3)
                p.setBrush(QColor(255, 244, 188, 215))
                p.drawEllipse(QPointF(rx - 0.6, cy - 0.6), 0.9, 0.9)

    def _paint_steamer_stasis_pipes_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Steamer Steamerator: Steampunk gold-and-black riveted glass conduits emerging from both sides with pressurized neon-magenta Stasis flowing & bubbling inside."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.22:
            u = el / 0.22
            alpha = 0.14 + 0.86 * (1.0 - (1.0 - u) ** 3)
        elif el < dur - 0.44:
            alpha = 1.0
        else:
            u = min(1.0, (el - (dur - 0.44)) / 0.44)
            alpha = max(0.0, 1.0 - u * u * u)

        # Horizontal emerge from left & right screen edges, hold with mechanical throb, then retract back into edges!
        if el < 0.34:
            ext = 1.0 - (1.0 - el / 0.34) ** 3
        elif el < dur - 0.56:
            ext = 1.0 + 0.025 * math.sin((el - 0.34) * 9.0)
        else:
            u_r = min(1.0, (el - (dur - 0.56)) / 0.56)
            ext = max(0.0, 1.0 - (u_r * u_r * (3.0 - 2.0 * u_r)))

        # Stasis pressurized fill surge (races bottom->top during first 0.42s, then pumps steadily!)
        fill_frac = min(1.0, max(0.0, el / 0.42) ** 0.72)
        pulse = 0.86 + 0.14 * math.sin(el * 13.0)
        lat_w = min(144.0, max(96.0, w * 0.105))
        slide_off = (1.0 - ext) * (lat_w + 26.0)

        p.save()
        p.setOpacity(alpha)

        if ext > 0.02:
            for s_idx, is_right in enumerate((False, True)):
                inw = -1.0 if is_right else 1.0
                edge_x = w if is_right else 0.0
                p.save()
                # Slide the entire lateral pipe rig smoothly OUT of the screen edge and BACK IN!
                p.translate(-inw * slide_off, 0.0)

                # 1. Soft Neon-Magenta Stasis Atmospheric Edge Glow (fades smoothly to alpha=0, center stays 100% open!)
                vw = lat_w * 1.42
                vrect = QRectF(w - vw, 0.0, vw, h) if is_right else QRectF(0.0, 0.0, vw, h)
                lg = QLinearGradient(QPointF(edge_x, h * 0.5), QPointF(edge_x + inw * vw, h * 0.5))
                lg.setColorAt(0.0, QColor(36, 10, 56, int(round(196 * pulse))))
                lg.setColorAt(0.32, QColor(186, 32, 232, int(round(112 * pulse))))
                lg.setColorAt(0.68, QColor(246, 108, 255, int(round(40 * pulse))))
                lg.setColorAt(1.0, QColor(120, 20, 160, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(lg)
                p.drawRect(vrect)

                # 2. Horizontal Black-Iron & Gold Feeder Pipes connecting screen edge -> Main & Secondary glass conduits
                x_main = edge_x + inw * (lat_w * 0.36)
                x_sub = edge_x + inw * (lat_w * 0.72)
                w_main = 28.0
                w_sub = 13.5
                y_top_m, y_bot_m = 36.0, h - 36.0
                y_top_s, y_bot_s = 128.0, h - 128.0

                for fy_f in (0.12, 0.36, 0.64, 0.88):
                    fy = h * fy_f
                    x_end = x_sub if 0.20 <= fy_f <= 0.80 else x_main
                    x_min, x_max = min(edge_x - inw * 16.0, x_end), max(edge_x - inw * 16.0, x_end)
                    # Black iron feeder tube with gold center highlight
                    fh = 12.0 if fy_f in (0.12, 0.88) else 9.0
                    fg_h = QLinearGradient(QPointF(x_min, fy - fh * 0.5), QPointF(x_min, fy + fh * 0.5))
                    fg_h.setColorAt(0.0, QColor(14, 12, 18, 248))
                    fg_h.setColorAt(0.35, QColor(64, 58, 72, 250))
                    fg_h.setColorAt(0.55, QColor(224, 162, 42, 245))
                    fg_h.setColorAt(0.82, QColor(34, 28, 38, 250))
                    fg_h.setColorAt(1.0, QColor(10, 8, 14, 248))
                    p.setBrush(fg_h)
                    p.drawRect(QRectF(x_min, fy - fh * 0.5, x_max - x_min, fh))

                # 3. Transparent Cylindrical Glass Conduits (Main + Secondary) filled with live pressurized Stasis!
                for t_idx, (tx, tw, ty0, ty1, spd_mul) in enumerate((
                    (x_main, w_main, y_top_m, y_bot_m, 1.0),
                    (x_sub, w_sub, y_top_s, y_bot_s, 1.42),
                )):
                    th = ty1 - ty0
                    tx0 = tx - tw * 0.5
                    tube_rect = QRectF(tx0, ty0, tw, th)

                    # Soft Stasis radiance bleeding outward from the glowing glass pipe
                    glow_w = tw * 2.5
                    tg_out = QLinearGradient(QPointF(tx - glow_w * 0.5, ty0), QPointF(tx + glow_w * 0.5, ty0))
                    tg_out.setColorAt(0.0, QColor(218, 42, 255, 0))
                    tg_out.setColorAt(0.5, QColor(236, 78, 255, int(round(98 * fill_frac * pulse))))
                    tg_out.setColorAt(1.0, QColor(218, 42, 255, 0))
                    p.setBrush(tg_out)
                    p.drawRect(QRectF(tx - glow_w * 0.5, ty0, glow_w, th))

                    # Dark smoked-glass interior backing (gives real cylinder depth on light AND dark maps!)
                    bk_g = QLinearGradient(QPointF(tx0, ty0), QPointF(tx0 + tw, ty0))
                    bk_g.setColorAt(0.0, QColor(12, 8, 20, 228))
                    bk_g.setColorAt(0.25, QColor(36, 16, 52, 165))
                    bk_g.setColorAt(0.75, QColor(28, 12, 44, 175))
                    bk_g.setColorAt(1.0, QColor(10, 6, 18, 232))
                    p.setBrush(bk_g)
                    p.drawRoundedRect(tube_rect, tw * 0.25, tw * 0.25)

                    # Clipped Stasis fluid interior: surging neon-magenta plasma, traveling pressure pulses, energy core, bubbles!
                    p.save()
                    clip_p = QPainterPath()
                    clip_p.addRoundedRect(QRectF(tx0 + 2.0, ty0 + 2.0, tw - 4.0, th - 4.0), tw * 0.20, tw * 0.20)
                    p.setClipPath(clip_p)

                    fluid_h = th * fill_frac
                    fluid_top = ty1 - fluid_h
                    # Base pressurized Stasis liquid fill
                    fl_g = QLinearGradient(QPointF(tx0, ty0), QPointF(tx0 + tw, ty0))
                    fl_g.setColorAt(0.0, QColor(104, 12, 168, 225))
                    fl_g.setColorAt(0.32, QColor(224, 48, 255, 240))
                    fl_g.setColorAt(0.56, QColor(255, 164, 255, 245))
                    fl_g.setColorAt(0.84, QColor(196, 30, 238, 236))
                    fl_g.setColorAt(1.0, QColor(88, 10, 148, 225))
                    p.setBrush(fl_g)
                    p.drawRect(QRectF(tx0, fluid_top, tw, fluid_h + 4.0))

                    # Traveling bright white-magenta Stasis pressure surges pumping upward inside the glass!
                    wave_step = 152.0 if t_idx == 0 else 112.0
                    flow_off = (el * 430.0 * spd_mul) % wave_step
                    y_w = ty1 + wave_step - flow_off
                    while y_w > fluid_top - 48.0:
                        wg = QLinearGradient(QPointF(tx, y_w - 36.0), QPointF(tx, y_w + 36.0))
                        wg.setColorAt(0.0, QColor(255, 192, 255, 0))
                        wg.setColorAt(0.45, QColor(255, 234, 255, 210))
                        wg.setColorAt(0.65, QColor(246, 98, 255, 110))
                        wg.setColorAt(1.0, QColor(220, 40, 255, 0))
                        p.setBrush(wg)
                        p.drawRect(QRectF(tx0, y_w - 36.0, tw, 72.0))
                        y_w -= wave_step

                    # Undulating bright plasma filament snaking up the center of the main conduit
                    if t_idx == 0 and fluid_h > 20.0:
                        core_p = QPainterPath()
                        segs = 18
                        for si in range(segs + 1):
                            sf = si / segs
                            cy_s = ty1 - sf * fluid_h
                            cx_s = tx + math.sin(sf * 11.0 - el * 14.0 + s_idx * 1.9) * (tw * 0.22)
                            if si == 0:
                                core_p.moveTo(cx_s, cy_s)
                            else:
                                core_p.lineTo(cx_s, cy_s)
                        p.setBrush(Qt.NoBrush)
                        p.setPen(QPen(QColor(255, 232, 255, 205), 2.2, Qt.SolidLine, Qt.RoundCap))
                        p.drawPath(core_p)
                        p.setPen(Qt.NoPen)

                    # Pressurized Stasis bubbles rising inside the transparent glass tube!
                    n_bub = 9 if t_idx == 0 else 6
                    for bi in range(n_bub):
                        b_spd = (195.0 + (bi % 4) * 58.0) * spd_mul
                        by = ty1 - ((el * b_spd + bi * 87.0 + s_idx * 43.0) % max(40.0, th))
                        if by < fluid_top + 4.0:
                            continue
                        br = (2.6 + (bi % 3) * 1.6) if t_idx == 0 else (1.5 + (bi % 2) * 1.0)
                        bx = tx + math.sin(el * 5.0 + bi * 2.1 + s_idx) * (tw * 0.26)
                        p.setBrush(QColor(255, 218, 255, 190))
                        p.drawEllipse(QPointF(bx, by), br, br)
                        p.setBrush(QColor(255, 255, 255, 235))
                        p.drawEllipse(QPointF(bx - br * 0.32, by - br * 0.32), br * 0.38, br * 0.38)
                    p.restore()

                    # Transparent Cylindrical Glass Sheen Overlay (crisp specular streak + glass wall highlights!)
                    gl_g = QLinearGradient(QPointF(tx0, ty0), QPointF(tx0 + tw, ty0))
                    gl_g.setColorAt(0.0, QColor(20, 14, 28, 175))
                    gl_g.setColorAt(0.11, QColor(255, 245, 255, 175))
                    gl_g.setColorAt(0.22, QColor(255, 255, 255, 42))
                    gl_g.setColorAt(0.50, QColor(255, 255, 255, 0))
                    gl_g.setColorAt(0.84, QColor(255, 228, 255, 58))
                    gl_g.setColorAt(0.94, QColor(255, 248, 255, 130))
                    gl_g.setColorAt(1.0, QColor(18, 12, 26, 185))
                    p.setPen(QPen(QColor(28, 22, 36, 215), 1.4))
                    p.setBrush(gl_g)
                    p.drawRoundedRect(tube_rect, tw * 0.24, tw * 0.24)
                    p.setPen(Qt.NoPen)

                    # Crisp narrow specular reflection strip down the lit side of the glass cylinder
                    spec_x = tx0 + tw * 0.16
                    p.setBrush(QColor(255, 252, 255, 145))
                    p.drawRect(QRectF(spec_x, ty0 + 8.0, max(1.6, tw * 0.09), th - 16.0))

                # 4. Steampunk Gold-and-Black Riveted Pipe Collars & End Caps clamping both glass conduits!
                for cy_f in (0.06, 0.30, 0.52, 0.74, 0.94):
                    self._paint_steampunk_collar(p, x_main, h * cy_f, w_main + 14.0, 20.0, with_rivets=True)
                for cy_f in (0.19, 0.50, 0.81):
                    self._paint_steampunk_collar(p, x_sub, h * cy_f, w_sub + 9.0, 14.0, with_rivets=False)

                # 5. Subtle Pressurized Steam Puffs & Magenta Stasis Sparks hissing from the golden valves!
                if 0.22 <= el <= dur - 0.36:
                    stm_k = min(1.0, (el - 0.22) / 0.20) * max(0.0, 1.0 - max(0.0, (el - (dur - 0.82)) / 0.46))
                    if stm_k > 0.04:
                        for vi, vy_f in enumerate((0.30, 0.74)):
                            vy = h * vy_f
                            for pi in range(3):
                                pu = ((el * 1.45 + pi * 0.33 + vi * 0.21) % 1.0)
                                px_v = x_main + inw * (w_main * 0.55 + pu * 58.0)
                                py_v = vy - pu * 22.0 + math.sin(pu * 6.0 + pi) * 4.0
                                pr = 8.0 + 18.0 * pu
                                pa = math.sin(pu * math.pi) * stm_k
                                sg = QRadialGradient(QPointF(px_v, py_v), pr)
                                sg.setColorAt(0.0, QColor(252, 232, 255, int(round(125 * pa))))
                                sg.setColorAt(0.55, QColor(232, 164, 255, int(round(52 * pa))))
                                sg.setColorAt(1.0, QColor(210, 120, 255, 0))
                                p.setBrush(sg)
                                p.drawEllipse(QPointF(px_v, py_v), pr, pr)

                        # Crisp glowing magenta-white Stasis sparks drifting off the pipes
                        sparks = QPainterPath()
                        for ki in range(6):
                            su_k = (el * 0.9 + ki * 0.17 + s_idx * 0.31) % 1.0
                            sy_k = h * (0.14 + ki * 0.14) - su_k * 36.0
                            sx_k = x_sub + inw * (12.0 + su_k * 38.0 + math.sin(el * 7.0 + ki) * 6.0)
                            sr_k = (3.4 + (ki % 3) * 1.8) * math.sin(su_k * math.pi) * stm_k
                            if sr_k > 0.4:
                                sparks.moveTo(sx_k, sy_k - sr_k)
                                sparks.lineTo(sx_k + sr_k * 0.26, sy_k - sr_k * 0.26)
                                sparks.lineTo(sx_k + sr_k, sy_k)
                                sparks.lineTo(sx_k + sr_k * 0.26, sy_k + sr_k * 0.26)
                                sparks.lineTo(sx_k, sy_k + sr_k)
                                sparks.lineTo(sx_k - sr_k * 0.26, sy_k + sr_k * 0.26)
                                sparks.lineTo(sx_k - sr_k, sy_k)
                                sparks.lineTo(sx_k - sr_k * 0.26, sy_k - sr_k * 0.26)
                                sparks.closeSubpath()
                        p.setBrush(QColor(255, 224, 255, 236))
                        p.drawPath(sparks)
                p.restore()

        # 6. Bottom-Left Compact kxm Tag (no hero sprite — pipes own the frame cleanly!)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.22) / 0.50 if 0.22 <= el <= 0.72 else -1.0
        self._paint_kxm_tag(p, max(230.0, lat_w + 110.0), h - 68.0, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def _paint_steamer_machine_vfx(self, p: QPainter, spec: ClassVfxSpec, w: float, h: float) -> None:
        """Steamer Torreta & Cañonero: Billowing volumetric Stasis smoke flowing from BOTH bottom corners and gathering into the assembling machine."""
        dur = spec.duration_s
        el = max(0.0, self._age)
        if el < 0.22:
            u = el / 0.22
            e = 1.0 - (1.0 - u) ** 3
            alpha = 0.14 + 0.86 * e
            scale = 0.84 + 0.16 * e
        elif el < dur - 0.44:
            alpha = 1.0
            scale = 1.0 + 0.014 * math.sin((el - 0.22) * 6.8)
        else:
            u = min(1.0, (el - (dur - 0.44)) / 0.44)
            e = u * u * u
            alpha = max(0.0, 1.0 - e)
            scale = 1.0 + 0.03 * e

        # Bottom-edge Stasis smoke gathering envelope: surges smoothly from corners, feeds assembly, then dissipates
        if el < 0.34:
            g_ext = 1.0 - (1.0 - el / 0.34) ** 3
        elif el < dur - 0.60:
            g_ext = 1.0
        else:
            u_r = min(1.0, (el - (dur - 0.60)) / 0.60)
            g_ext = max(0.0, 1.0 - u_r * u_r * (3.0 - 2.0 * u_r))

        acc = QColor(spec.accent_hex)
        sec = QColor(spec.secondary_hex)
        is_canon = spec.key == "steamer_canonero"
        spr_size = min(398.0, max(272.0, min(w, h) * 0.43)) if is_canon else min(355.0, max(240.0, min(w, h) * 0.38))
        cx = max(186.0 if is_canon else 172.0, min(w * (0.185 if is_canon else 0.17), 268.0 if is_canon else 250.0))
        cy = h - spr_size * 0.50 - (40.0 if is_canon else 34.0)
        cy_base = h - 54.0
        pulse = 0.88 + 0.12 * math.sin(el * 9.5)

        p.save()
        p.setOpacity(alpha)

        # 1. Seamless Low-Lying Stasis Mist Bed along the entire bottom edge (0 -> w, center stays 100% open!)
        if g_ext > 0.02:
            bot_h = min(132.0, max(88.0, h * 0.155)) * (0.45 + 0.55 * g_ext)
            p.setPen(Qt.NoPen)
            bg_v = QLinearGradient(QPointF(w * 0.5, h), QPointF(w * 0.5, h - bot_h))
            bg_v.setColorAt(0.0, QColor(34, 8, 52, int(round(188 * g_ext * pulse))))
            bg_v.setColorAt(0.38, QColor(148, 22, 198, int(round(98 * g_ext * pulse))))
            bg_v.setColorAt(0.75, QColor(228, 76, 255, int(round(28 * g_ext * pulse))))
            bg_v.setColorAt(1.0, QColor(96, 16, 138, 0))
            p.setBrush(bg_v)
            p.drawRect(QRectF(0.0, h - bot_h, w, bot_h))

            # Helper: draw one elongated, softly rotated volumetric smoke puff (zero hard edges!)
            def _smoke_puff(
                px: float,
                py: float,
                rx: float,
                ry: float,
                rot_d: float,
                c_in: QColor,
                c_mid: QColor,
                c_out: QColor,
            ) -> None:
                if rx < 4.0 or ry < 4.0:
                    return
                p.save()
                p.translate(px, py)
                p.rotate(rot_d)
                p.scale(1.0, ry / rx)
                rg = QRadialGradient(QPointF(0.0, 0.0), rx)
                rg.setColorAt(0.0, c_in)
                rg.setColorAt(0.46, c_mid)
                rg.setColorAt(1.0, c_out)
                p.setBrush(rg)
                p.drawEllipse(QPointF(0.0, 0.0), rx, rx)
                p.restore()

            # 2. Layer 1 — Dense Dark-Violet & Deep-Magenta Rolling Stasis Smoke Plumes flowing from BR -> cx and BL -> cx!
            # Continuous stream of billowing clouds accelerating smoothly along the floor into the assembling machine!
            smoke_fade = g_ext * max(0.0, 1.0 - max(0.0, (el - (dur - 0.66)) / 0.58))
            if smoke_fade > 0.03:
                for i in range(20):
                    from_right = i < 15
                    period = 1.05 + (i % 5) * 0.16
                    # Continuous flow phase, shifted so smoke starts near the corners right at el=0
                    raw_t = el * 1.08 + i * 0.135
                    u = (raw_t % period) / period
                    # Smooth gravity-pull curve toward (cx, cy_base)
                    ue = u * (0.52 + 0.48 * u)
                    sx0 = (w + 40.0) if from_right else -36.0
                    tx1 = cx + ((i % 5) - 2) * 22.0
                    px = sx0 + (tx1 - sx0) * ue
                    # Gently rises as smoke curls up into the machine's base!
                    lift = (ue ** 2.1) * (46.0 + (i % 3) * 24.0)
                    billow = math.sin(u * 7.5 + i * 1.9) * (10.0 + (i % 4) * 5.0)
                    py = h - 14.0 - (i % 4) * 11.0 - lift + billow
                    # Fade in at corner, billow thick in transit, dissolve smoothly into the machine
                    env_a = math.sin(min(1.0, u) * math.pi) ** 0.72 * smoke_fade
                    if env_a <= 0.03:
                        continue
                    rx = (58.0 + (i % 4) * 24.0) * (0.72 + 0.42 * math.sin(u * math.pi))
                    ry = rx * (0.50 + (i % 3) * 0.08)
                    rot_d = (-8.0 if from_right else 8.0) + math.sin(el * 2.5 + i) * 7.0
                    _smoke_puff(
                        px,
                        py,
                        rx,
                        ry,
                        rot_d,
                        QColor(46, 10, 72, int(round(168 * env_a))),
                        QColor(118, 18, 164, int(round(92 * env_a))),
                        QColor(34, 8, 52, 0),
                    )

                # 3. Layer 2 — Luminous Swirling Neon-Magenta Stasis Vapor Wisps riding on top of the dark smoke!
                for i in range(18):
                    from_right = i < 13
                    period = 0.88 + (i % 4) * 0.15
                    u = ((el * 1.24 + i * 0.165) % period) / period
                    ue = u * (0.44 + 0.56 * u)
                    sx0 = (w + 24.0) if from_right else -24.0
                    tx1 = cx + ((i % 5) - 2) * 18.0
                    px = sx0 + (tx1 - sx0) * ue
                    lift = (ue ** 2.2) * (58.0 + (i % 4) * 24.0)
                    swirl = math.sin(u * 9.0 + i * 2.3) * (12.0 + (i % 3) * 6.0)
                    py = h - 18.0 - (i % 3) * 12.0 - lift + swirl
                    env_a = math.sin(u * math.pi) ** 0.80 * smoke_fade
                    if env_a <= 0.03:
                        continue
                    rx = (44.0 + (i % 4) * 18.0) * (0.68 + 0.45 * math.sin(u * math.pi))
                    ry = rx * (0.44 + (i % 2) * 0.10)
                    rot_d = (-12.0 if from_right else 12.0) + math.cos(el * 3.2 + i) * 9.0
                    _smoke_puff(
                        px,
                        py,
                        rx,
                        ry,
                        rot_d,
                        QColor(238, 72, 255, int(round(145 * env_a * pulse))),
                        QColor(186, 26, 232, int(round(78 * env_a * pulse))),
                        QColor(120, 16, 168, 0),
                    )

                # 4. Layer 3 — Soft Glowing Pink-White Stasis Smoke Cores & Delicate Wispy Vapor Trails curling into the base!
                for i in range(10):
                    from_right = i < 7
                    period = 0.78 + (i % 3) * 0.18
                    u = ((el * 1.38 + i * 0.23) % period) / period
                    ue = u * u * (0.40 + 0.60 * u)
                    sx0 = (w + 10.0) if from_right else -10.0
                    tx1 = cx + ((i % 3) - 1) * 16.0
                    px = sx0 + (tx1 - sx0) * ue
                    lift = (ue ** 2.0) * (66.0 + (i % 3) * 26.0)
                    py = h - 16.0 - (i % 3) * 10.0 - lift + math.sin(u * 10.0 + i) * 9.0
                    env_a = math.sin(u * math.pi) * smoke_fade
                    if env_a <= 0.04:
                        continue
                    rx = 26.0 + (i % 3) * 12.0
                    _smoke_puff(
                        px,
                        py,
                        rx,
                        rx * 0.48,
                        -10.0 if from_right else 10.0,
                        QColor(255, 228, 255, int(round(138 * env_a))),
                        QColor(246, 112, 255, int(round(62 * env_a))),
                        QColor(216, 42, 255, 0),
                    )

                # 5. Rising Swirling Stasis Smoke Plumes wrapping upward around the assembling machine's base!
                for ri in range(6):
                    ru = ((el * 1.15 + ri * 0.17) % 1.0)
                    ra = math.sin(ru * math.pi) * smoke_fade
                    if ra <= 0.03:
                        continue
                    ang_s = ri * 1.05 + el * 3.8
                    rpx = cx + math.cos(ang_s) * (58.0 * (1.0 - 0.55 * ru))
                    rpy = cy_base + 14.0 - ru * (spr_size * 0.52)
                    rrx = (36.0 + (ri % 3) * 14.0) * (0.75 + 0.35 * ru)
                    _smoke_puff(
                        rpx,
                        rpy,
                        rrx,
                        rrx * 0.68,
                        math.sin(ang_s) * 18.0,
                        QColor(244, 108, 255, int(round(132 * ra))),
                        QColor(168, 26, 218, int(round(64 * ra))),
                        QColor(96, 16, 138, 0),
                    )

                # Subtle floating Stasis embers/motes drifting inside the smoke (delicate, no rigid straight lines!)
                for mi in range(14):
                    from_right = mi < 10
                    period = 0.92 + (mi % 4) * 0.14
                    u = ((el * 1.2 + mi * 0.21) % period) / period
                    ue = u * (0.48 + 0.52 * u)
                    sx0 = (w + 6.0) if from_right else -6.0
                    mx = sx0 + (cx + ((mi % 5) - 2) * 20.0 - sx0) * ue
                    my = h - 18.0 - (mi % 4) * 14.0 - (ue ** 2.1) * 76.0 + math.sin(u * 12.0 + mi) * 10.0
                    ma = math.sin(u * math.pi) * smoke_fade
                    if ma <= 0.05:
                        continue
                    mr = 2.0 + (mi % 3) * 1.3
                    p.setBrush(QColor(255, 232, 255, int(round(225 * ma))))
                    p.drawEllipse(QPointF(mx, my), mr, mr)

            # 6. Soft Golden-Magenta Ignition Smoke Burst right beneath the pedestal when the machine powers on (el >= 0.86s)!
            if el >= 0.86:
                iu = min(1.0, (el - 0.86) / 0.72)
                ie = 1.0 - (1.0 - iu) ** 3
                ia = math.sin(iu * math.pi) * g_ext
                if ia > 0.03:
                    _smoke_puff(
                        cx,
                        cy_base + 8.0,
                        95.0 + 185.0 * ie,
                        36.0 + 42.0 * ie,
                        0.0,
                        QColor(255, 228, 255, int(round(145 * ia))),
                        QColor(242, 162, 72, int(round(76 * ia))),
                        QColor(180, 32, 224, 0),
                    )

        # 7. Bottom-Left Hero: Warm Stasis-Brass Aura + 16-Frame Assembling Machine + kxm Tag
        aura_r = spr_size * 0.72
        aura = QRadialGradient(QPointF(cx, cy), aura_r)
        aura.setColorAt(0.0, QColor(244, 102, 255, 118))
        aura.setColorAt(0.45, QColor(sec.red(), sec.green(), sec.blue(), 66))
        aura.setColorAt(0.78, QColor(86, 18, 122, 32))
        aura.setColorAt(1.0, QColor(14, 6, 22, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(aura)
        p.drawEllipse(QPointF(cx, cy), aura_r, aura_r)

        frames = self._get_frames(spec, mirror_x=False)
        fr = self._select_frame(spec, frames, el)
        if fr is not None:
            pw, ph = float(fr.width()), float(fr.height())
            fit = (spr_size / max(1.0, max(pw, ph))) * scale
            dw, dh = pw * fit, ph * fit
            p.save()
            p.translate(cx, cy)
            p.drawPixmap(QRectF(-dw * 0.5, -dh * 0.5, dw, dh), fr, QRectF(0.0, 0.0, pw, ph))
            p.restore()

        self._paint_particles(p, cx, cy, spr_size * 0.48, el / dur, "dark", acc, sec, alpha)
        lc = get_language()
        title = spec.title_i18n.get(lc, spec.title_i18n["es"])
        sub = spec.subtitle_i18n.get(lc, spec.subtitle_i18n["es"])
        glint_t = (el - 0.26) / 0.52 if 0.26 <= el <= 0.78 else -1.0
        self._paint_kxm_tag(p, max(205.0, cx + 18.0), cy + spr_size * 0.44, title, sub, spec.accent_hex, glint_t, 1.0)
        p.restore()

    def paintEvent(self, _event) -> None:
        self._painted_once = True
        spec = self._active_spec
        if spec is None or self._age >= spec.duration_s:
            return
        w, h = float(self.width()), float(self.height())
        if w < 100 or h < 100:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if spec.kind == "dragon":
            self._paint_dragon_vfx(p, spec, w, h)
        elif spec.kind == "osamodas_symbiosa":
            self._paint_osamodas_symbiosa_vfx(p, spec, w, h)
        elif spec.kind == "osamodas_jamajam":
            self._paint_osamodas_jamajam_vfx(p, spec, w, h)
        elif spec.kind in ("half_mask_right", "half_mask_left"):
            self._paint_half_mask_vfx(p, spec, w, h)
        elif spec.kind == "sacro_blood_wave":
            self._paint_sacro_blood_wave_vfx(p, spec, w, h)
        elif spec.kind == "sacro_rock_martyr":
            self._paint_sacro_rock_martyr_vfx(p, spec, w, h)
        elif spec.kind == "sacro_sacrifice":
            self._paint_sacro_sacrifice_vfx(p, spec, w, h)
        elif spec.kind == "uginak_rage":
            self._paint_uginak_rage_vfx(p, spec, w, h)
        elif spec.kind == "anutrof_kama":
            self._paint_anutrof_kama_vfx(p, spec, w, h)
        elif spec.kind == "steamer_stasis_pipes":
            self._paint_steamer_stasis_pipes_vfx(p, spec, w, h)
        elif spec.kind == "steamer_machine":
            self._paint_steamer_machine_vfx(p, spec, w, h)
        p.end()
