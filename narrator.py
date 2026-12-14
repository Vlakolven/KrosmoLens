"""Passive flat milestone announcer & optional local WAV voice engine for KrosmoLens."""

from __future__ import annotations

import array
import hashlib
import html
import io
import random
import re
import sys
import tempfile
import threading
import time
import unicodedata
import wave
from collections import OrderedDict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from i18n import get_language, tr_element

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]

try:
    import winsound
except ImportError:  # pragma: no cover - non-Windows platforms
    winsound = None  # type: ignore[assignment]


@dataclass(frozen=True)
class NarrationBeat:
    """Single emitted combat milestone notice with optional resolved local WAV clip."""

    category: str
    priority: int  # 0=interrupt, 1=milestone, 2=bookend
    subtitle: str
    detail_chip: str
    accent: str
    voice_path: Path | None
    wall: float
    subtitle_html: str = ""
    icon_name: str = "sword"


# Priority tiers (0 interrupts immediately; 1/2 respect short anti-spam spacing)
_PRIORITY: dict[str, int] = {
    "first_blood": 0,
    "multikill": 0,
    "player_ko": 0,
    "ally_ko": 0,
    "level_up": 0,
    "pb_record": 0,
    "victory": 0,
    "defeat": 0,
    "challenge_won": 1,
    "challenge_lost": 1,
    "damage_leader": 1,
    "best_crit": 1,
    "best_hit": 1,
    "best_heal": 1,
    "best_armor": 1,
    "placement": 2,
    "start_combat": 2,
}

_GLOBAL_COOLDOWN_BY_PRIO: dict[int, float] = {
    0: 0.0,
    1: 1.8,
    2: 2.0,
}

_CATEGORY_COOLDOWN: dict[str, float] = {
    "damage_leader": 8.0,
    "best_crit": 3.5,
    "best_hit": 5.0,
    "best_heal": 6.0,
    "best_armor": 7.0,
    "placement": 3.0,
    "start_combat": 3.0,
}

_ACCENT_BY_CATEGORY: dict[str, str] = {
    "placement": "#5cd4e6",
    "start_combat": "#7ee08f",
    "first_blood": "#f26b6b",
    "multikill": "#ff8f40",
    "damage_leader": "#f0c869",
    "best_crit": "#ffd85c",
    "best_hit": "#ffae52",
    "best_heal": "#6be09a",
    "best_armor": "#7cc6f5",
    "ally_ko": "#e85d5d",
    "player_ko": "#e04848",
    "challenge_won": "#7ee08f",
    "challenge_lost": "#d4885c",
    "level_up": "#ffd966",
    "pb_record": "#f7d463",
    "victory": "#6be09a",
    "defeat": "#e06c6e",
}

_ICON_BY_CATEGORY: dict[str, str] = {
    "placement": "timer",
    "start_combat": "battle",
    "first_blood": "skull",
    "multikill": "skull",
    "damage_leader": "trophy",
    "best_crit": "crit",
    "best_hit": "damage",
    "best_heal": "heal",
    "best_armor": "armor",
    "ally_ko": "skull",
    "player_ko": "skull",
    "challenge_won": "trophy",
    "challenge_lost": "bell",
    "level_up": "xp",
    "pb_record": "trophy",
    "victory": "trophy",
    "defeat": "skull",
}

_ELEM_CATEGORY_MAP: dict[str, str] = {
    "Agua": "elem_agua",
    "Fuego": "elem_fuego",
    "Aire": "elem_aire",
    "Tierra": "elem_tierra",
    "Luz": "elem_luz",
}

_ELEM_HTML_COLOR: dict[str, str] = {
    "Agua": "#5ec6f2",
    "Fuego": "#f27d5f",
    "Aire": "#c896f5",
    "Tierra": "#9ad15c",
    "Luz": "#f7e38c",
}

# Short announcer-style voice scripts + flat scannable Spanish display templates
VOICE_CATALOG: dict[str, tuple[tuple[str, str], ...]] = {
    "placement": (
        ("Posicionamiento.", "POSICIONAMIENTO · {enemigo}"),
    ),
    "start_combat": (
        ("Comienza el combate.", "COMIENZA EL COMBATE · {enemigo}"),
    ),
    "first_blood": (
        ("Primera sangre.", "PRIMERA SANGRE · {actor} → {enemigo}"),
    ),
    "multikill": (
        ("Baja múltiple.", "{multi_label} (T{turno}) · {actor}"),
    ),
    "damage_leader": (
        ("Nuevo líder de daño.", "LÍDER DE DAÑO · {actor} ({daño})"),
    ),
    "best_crit": (
        ("Nuevo récord de crítico.", "MEJOR CRÍTICO · {actor} · {daño} ({hechizo})"),
    ),
    "best_hit": (
        ("Nuevo mayor golpe.", "MAYOR GOLPE · {actor} · {daño} ({hechizo})"),
    ),
    "best_heal": (
        ("Mejor curación del combate.", "MEJOR CURACIÓN · {actor} · +{daño} PdV"),
    ),
    "best_armor": (
        ("Mejor armadura del combate.", "MEJOR ARMADURA · {actor} · +{daño}"),
    ),
    "ally_ko": (
        ("Aliado fuera de combate.", "ALIADO K.O. · {aliado} (T{turno})"),
    ),
    "player_ko": (
        ("Has caído en combate.", "K.O. · Has caído (T{turno})"),
    ),
    "challenge_won": (
        ("Reto superado.", "RETO SUPERADO · {reto}"),
    ),
    "challenge_lost": (
        ("Reto fallado.", "RETO FALLADO · {reto}"),
    ),
    "level_up": (
        ("Subida de nivel.", "SUBIDA DE NIVEL · +{n}"),
    ),
    "pb_record": (
        ("Nuevo récord personal.", "NUEVO PB · {tiempo}"),
    ),
    "victory": (
        ("Victoria.", "VICTORIA · {turno}t · {tiempo}"),
    ),
    "defeat": (
        ("Derrota.", "DERROTA · {turno}t · {tiempo}"),
    ),
}

_TEMPLATES_I18N: dict[str, dict[str, str]] = {
    "es": {
        "placement": "POSICIONAMIENTO · {enemigo}",
        "placement_multi": "POSICIONAMIENTO · {enemigo} (+{n})",
        "start_combat": "COMIENZA EL COMBATE · {enemigo}",
        "start_combat_no_enemy": "COMIENZA EL COMBATE",
        "first_blood": "PRIMERA SANGRE · {actor} → {enemigo}",
        "first_blood_no_actor": "PRIMERA SANGRE · {enemigo}",
        "multikill": "{multi_label} (T{turno}) · {actor}",
        "multikill_no_actor": "{multi_label} (T{turno})",
        "damage_leader": "LÍDER DE DAÑO · {actor} ({daño})",
        "best_crit": "MEJOR CRÍTICO · {actor} · {daño} ({hechizo})",
        "best_hit": "MAYOR GOLPE · {actor} · {daño} ({hechizo})",
        "best_heal": "MEJOR CURACIÓN · {actor} · +{daño} PdV",
        "best_armor": "MEJOR ARMADURA · {actor} · +{daño}",
        "ally_ko": "ALIADO K.O. · {aliado} (T{turno})",
        "player_ko": "K.O. · Has caído (T{turno})",
        "challenge_won": "RETO SUPERADO · {reto}",
        "challenge_lost": "RETO FALLADO · {reto}",
        "level_up": "SUBIDA DE NIVEL · +{n}",
        "pb_record": "NUEVO PB · {tiempo}",
        "victory": "VICTORIA · {turno}t · {tiempo}",
        "victory_mvp": "VICTORIA · {turno}t · {tiempo} · MVP: {actor}",
        "defeat": "DERROTA · {turno}t · {tiempo}",
    },
    "en": {
        "placement": "PLACEMENT · {enemigo}",
        "placement_multi": "PLACEMENT · {enemigo} (+{n})",
        "start_combat": "COMBAT STARTED · {enemigo}",
        "start_combat_no_enemy": "COMBAT STARTED",
        "first_blood": "FIRST BLOOD · {actor} → {enemigo}",
        "first_blood_no_actor": "FIRST BLOOD · {enemigo}",
        "multikill": "{multi_label} (T{turno}) · {actor}",
        "multikill_no_actor": "{multi_label} (T{turno})",
        "damage_leader": "DAMAGE LEADER · {actor} ({daño})",
        "best_crit": "BEST CRIT · {actor} · {daño} ({hechizo})",
        "best_hit": "TOP HIT · {actor} · {daño} ({hechizo})",
        "best_heal": "TOP HEAL · {actor} · +{daño} HP",
        "best_armor": "TOP ARMOR · {actor} · +{daño}",
        "ally_ko": "ALLY K.O. · {aliado} (T{turno})",
        "player_ko": "K.O. · You fell (T{turno})",
        "challenge_won": "CHALLENGE WON · {reto}",
        "challenge_lost": "CHALLENGE FAILED · {reto}",
        "level_up": "LEVEL UP · +{n}",
        "pb_record": "NEW PB · {tiempo}",
        "victory": "VICTORY · {turno}t · {tiempo}",
        "victory_mvp": "VICTORY · {turno}t · {tiempo} · MVP: {actor}",
        "defeat": "DEFEAT · {turno}t · {tiempo}",
    },
    "fr": {
        "placement": "PLACEMENT · {enemigo}",
        "placement_multi": "PLACEMENT · {enemigo} (+{n})",
        "start_combat": "DÉBUT DU COMBAT · {enemigo}",
        "start_combat_no_enemy": "DÉBUT DU COMBAT",
        "first_blood": "PREMIER SANG · {actor} → {enemigo}",
        "first_blood_no_actor": "PREMIER SANG · {enemigo}",
        "multikill": "{multi_label} (T{turno}) · {actor}",
        "multikill_no_actor": "{multi_label} (T{turno})",
        "damage_leader": "LEADER DÉGÂTS · {actor} ({daño})",
        "best_crit": "MEILLEUR CRIT · {actor} · {daño} ({hechizo})",
        "best_hit": "PLUS GROS COUP · {actor} · {daño} ({hechizo})",
        "best_heal": "MEILLEUR SOIN · {actor} · +{daño} PdV",
        "best_armor": "MEILLEURE ARMURE · {actor} · +{daño}",
        "ally_ko": "ALLIÉ K.O. · {aliado} (T{turno})",
        "player_ko": "K.O. · Hors combat (T{turno})",
        "challenge_won": "CHALLENGE RÉUSSI · {reto}",
        "challenge_lost": "CHALLENGE ÉCHOUÉ · {reto}",
        "level_up": "NIVEAU SUPÉRIEUR · +{n}",
        "pb_record": "NOUVEAU PB · {tiempo}",
        "victory": "VICTOIRE · {turno}t · {tiempo}",
        "victory_mvp": "VICTOIRE · {turno}t · {tiempo} · MVP : {actor}",
        "defeat": "DÉFAITE · {turno}t · {tiempo}",
    },
    "pt": {
        "placement": "POSICIONAMENTO · {enemigo}",
        "placement_multi": "POSICIONAMENTO · {enemigo} (+{n})",
        "start_combat": "COMBATE INICIADO · {enemigo}",
        "start_combat_no_enemy": "COMBATE INICIADO",
        "first_blood": "PRIMEIRO ABATE · {actor} → {enemigo}",
        "first_blood_no_actor": "PRIMEIRO ABATE · {enemigo}",
        "multikill": "{multi_label} (T{turno}) · {actor}",
        "multikill_no_actor": "{multi_label} (T{turno})",
        "damage_leader": "LÍDER DE DANO · {actor} ({daño})",
        "best_crit": "MELHOR CRÍTICO · {actor} · {daño} ({hechizo})",
        "best_hit": "MAIOR GOLPE · {actor} · {daño} ({hechizo})",
        "best_heal": "MELHOR CURA · {actor} · +{daño} PV",
        "best_armor": "MELHOR ARMADURA · {actor} · +{daño}",
        "ally_ko": "ALIADO K.O. · {aliado} (T{turno})",
        "player_ko": "K.O. · Você caiu (T{turno})",
        "challenge_won": "DESAFIO CONCLUÍDO · {reto}",
        "challenge_lost": "DESAFIO FALHOU · {reto}",
        "level_up": "SUBIU DE NÍVEL · +{n}",
        "pb_record": "NOVO PB · {tiempo}",
        "victory": "VITÓRIA · {turno}t · {tiempo}",
        "victory_mvp": "VITÓRIA · {turno}t · {tiempo} · MVP: {actor}",
        "defeat": "DERROTA · {turno}t · {tiempo}",
    },
}

_MULTIKILL_LABELS: dict[str, dict[int, str]] = {
    "es": {2: "DOBLE BAJA", 3: "TRIPLE BAJA", 4: "CUÁDRUPLE BAJA", 5: "QUÍNTUPLE BAJA"},
    "en": {2: "DOUBLE KILL", 3: "TRIPLE KILL", 4: "QUADRA KILL", 5: "PENTA KILL"},
    "fr": {2: "DOUBLE K.O.", 3: "TRIPLE K.O.", 4: "QUADRUPLE K.O.", 5: "QUINTUPLE K.O."},
    "pt": {2: "ABATE DUPLO", 3: "ABATE TRIPLO", 4: "ABATE QUÁDRUPLO", 5: "ABATE QUÍNTUPLO"},
}


def _multikill_label(count: int, lang: str) -> str:
    table = _MULTIKILL_LABELS.get(lang, _MULTIKILL_LABELS["es"])
    if count in table:
        return table[count]
    if lang == "en":
        return f"MULTI KILL x{count}"
    if lang == "fr":
        return f"MULTI K.O. x{count}"
    if lang == "pt":
        return f"MEGA ABATE x{count}"
    return f"MEGA BAJA x{count}"


def slugify_voice_key(name: str) -> str:
    """Normalize any spell or monster name to an ASCII snake_case voice filename slug."""
    norm = unicodedata.normalize("NFKD", str(name or "").strip().lower())
    ascii_only = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "_", ascii_only).strip("_")


def _fmt_num(val: int | float) -> str:
    return f"{int(round(val)):,}".replace(",", ".")


def _fmt_time(sec: float) -> str:
    total = max(0, int(round(sec)))
    m, s = divmod(total, 60)
    return f"{m}:{s:02d}"


VOICE_LANG_FOLDERS: dict[str, str] = {
    "es": "spanish",
    "en": "english",
}
VOICE_LANG_ORDER: tuple[str, ...] = ("es", "en")


def normalize_voice_lang(lang: str | None) -> str:
    """Normalize a narrator voice language code/folder to 'es' or 'en'."""
    low = str(lang or "").strip().lower()
    if low in ("es", "spanish", "es-es", "es-la"):
        return "es"
    if low in ("en", "english", "en-us", "en-gb"):
        return "en"
    return "es" if get_language() == "es" else "en"


def has_voice_pack_for(lang: str | None) -> bool:
    """Return True when KrosmoLens ships a dedicated narrator voice pack for `lang`."""
    low = str(lang or "").strip().lower()
    return low in ("es", "spanish", "en", "english")


def ensure_voice_folders(base_dir: Path) -> Path:
    """Create the voices/ folder hierarchy cleanly and return voices root path."""
    root = Path(base_dir) / "voices"
    for sub in ("spanish", "english", "events", "elements", "spells", "mobs"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def _bundled_voices_dir() -> Path | None:
    """Return the voices/ folder bundled inside a frozen (PyInstaller) exe, if any."""
    meipass = getattr(sys, "_MEIPASS", None)
    if not meipass:
        return None
    cand = Path(meipass) / "voices"
    return cand if cand.is_dir() else None


def _voice_roots(base_dir: Path) -> list[Path]:
    """Voices lookup order: user folder first (custom recordings), bundled clips last."""
    roots = [Path(base_dir) / "voices"]
    bundled = _bundled_voices_dir()
    if bundled is not None:
        roots.append(bundled)
    return roots


_SCRIPT_SPOKEN: dict[str, dict[str, str]] = {
    "es": {
        "placement": "Posicionamiento.", "start_combat": "Comienza el combate.",
        "first_blood": "Primera sangre.", "multikill": "Baja múltiple.",
        "damage_leader": "Nuevo líder de daño.", "best_crit": "Nuevo récord de crítico.",
        "best_hit": "Nuevo mayor golpe.", "best_heal": "Mejor curación del combate.",
        "best_armor": "Mejor armadura del combate.", "ally_ko": "Aliado fuera de combate.",
        "player_ko": "Has caído en combate.", "challenge_won": "Reto superado.",
        "challenge_lost": "Reto fallado.", "level_up": "Subida de nivel.",
        "pb_record": "Nuevo récord personal.", "victory": "Victoria.", "defeat": "Derrota.",
    },
    "en": {
        "placement": "Placement phase.", "start_combat": "Combat started.",
        "first_blood": "First blood.", "multikill": "Multi kill.",
        "damage_leader": "New damage leader.", "best_crit": "New critical record.",
        "best_hit": "New top hit.", "best_heal": "Best heal of the fight.",
        "best_armor": "Best armor of the fight.", "ally_ko": "Ally down.",
        "player_ko": "You have fallen.", "challenge_won": "Challenge complete.",
        "challenge_lost": "Challenge failed.", "level_up": "Level up.",
        "pb_record": "New personal best.", "victory": "Victory.", "defeat": "Defeat.",
    },
    "fr": {
        "placement": "Placement.", "start_combat": "Le combat commence.",
        "first_blood": "Premier sang.", "multikill": "Multi-élimination.",
        "damage_leader": "Nouveau leader des dégâts.", "best_crit": "Nouveau record de critique.",
        "best_hit": "Nouveau plus gros coup.", "best_heal": "Meilleur soin du combat.",
        "best_armor": "Meilleure armure du combat.", "ally_ko": "Allié hors combat.",
        "player_ko": "Vous êtes tombé au combat.", "challenge_won": "Défi réussi.",
        "challenge_lost": "Défi échoué.", "level_up": "Niveau supérieur.",
        "pb_record": "Nouveau record personnel.", "victory": "Victoire.", "defeat": "Défaite.",
    },
    "pt": {
        "placement": "Posicionamento.", "start_combat": "O combate começou.",
        "first_blood": "Primeiro abate.", "multikill": "Abate múltiplo.",
        "damage_leader": "Novo líder de dano.", "best_crit": "Novo recorde de crítico.",
        "best_hit": "Novo maior golpe.", "best_heal": "Melhor cura do combate.",
        "best_armor": "Melhor armadura do combate.", "ally_ko": "Aliado fora de combate.",
        "player_ko": "Você caiu em combate.", "challenge_won": "Desafio concluído.",
        "challenge_lost": "Desafio falhou.", "level_up": "Subiu de nível.",
        "pb_record": "Novo recorde pessoal.", "victory": "Vitória.", "defeat": "Derrota.",
    },
}

_SCRIPT_UI: dict[str, dict[str, Any]] = {
    "es": {
        "title": "# Guion de Voces — Anunciador de Hitos KrosmoLens",
        "intro": [
            "Sistema de **avisos planos por hitos** (cero relleno entre turnos normales).",
            "Solo salta cuando se rompe un récord del combate, cambia el líder de daño o cae un hito real.",
            "Nunca suena al conectar, reconectar o cambiar de personaje sin un combate real en curso.",
        ],
        "folders": "## Carpetas (`voices/`)",
        "f_events": "- `voices/events/<categoria>_01.wav` — avisos cortos de anunciador (ej. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).",
        "f_variants": "- Variantes: `<categoria>_01.wav`, `_02.wav`, `_03.wav`… se reproducen **en orden secuencial** (y vuelven a empezar).",
        "f_elements": "- `voices/elements/elem_<elemento>_01.wav` *(opcional)* — respaldo elemental (`elem_agua_01.wav`, etc.).",
        "f_spells": "- `voices/spells/<hechizo>.wav` *(opcional)* — clip exclusivo cuando ese hechizo rompe récord (`hidrolisis.wav`).",
        "f_mobs": "- `voices/mobs/<monstruo>.wav` *(opcional)* — clip para jefes o monstruos (`general_crujidor.wav`).",
        "f_prio": "- Prioridad de búsqueda: tus grabaciones en `voices/` siempre ganan a las incluidas en el `.exe`.",
        "multikill_note": "> `multikill` salta con 3 o más bajas dentro de una ventana móvil de 15 s.",
        "sections": ("1. Inicio, bajas y rachas", "2. Récords del combate y liderazgo", "3. Alertas críticas y progresión", "4. Posicionamiento y cierre"),
        "total": "**Total de avisos base:** {n} clips cortos.",
    },
    "en": {
        "title": "# Voice Script — KrosmoLens Milestone Announcer",
        "intro": [
            "A **flat milestone announcer** (zero filler between ordinary turns).",
            "It only fires when a fight record is broken, the damage leader changes, or a real milestone happens.",
            "It never plays on login, reconnect or character switch unless a real fight is in progress.",
        ],
        "folders": "## Folders (`voices/`)",
        "f_events": "- `voices/events/<category>_01.wav` — short announcer clips (e.g. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).",
        "f_variants": "- Variants: `<category>_01.wav`, `_02.wav`, `_03.wav`… play **in sequential order** (then loop).",
        "f_elements": "- `voices/elements/elem_<element>_01.wav` *(optional)* — elemental fallback (`elem_agua_01.wav`, etc.).",
        "f_spells": "- `voices/spells/<spell>.wav` *(optional)* — exclusive clip when that spell breaks a record (`hidrolisis.wav`).",
        "f_mobs": "- `voices/mobs/<monster>.wav` *(optional)* — clip for bosses or monsters (`general_crujidor.wav`).",
        "f_prio": "- Lookup priority: your recordings in `voices/` always win over the ones bundled in the `.exe`.",
        "multikill_note": "> `multikill` fires on 3 or more kills inside a rolling 15 s window.",
        "sections": ("1. Start, kills and streaks", "2. Fight records and leadership", "3. Critical alerts and progression", "4. Placement and wrap-up"),
        "total": "**Total base clips:** {n} short clips.",
    },
    "fr": {
        "title": "# Script de Voix — Annonceur de Temps Forts KrosmoLens",
        "intro": [
            "Système d'**annonces plates par temps forts** (aucun remplissage entre les tours ordinaires).",
            "Il ne se déclenche que lorsqu'un record du combat est battu, que le leader de dégâts change ou qu'un vrai temps fort survient.",
            "Il ne joue jamais à la connexion, à la reconnexion ou au changement de personnage sans combat réel en cours.",
        ],
        "folders": "## Dossiers (`voices/`)",
        "f_events": "- `voices/events/<categorie>_01.wav` — courtes annonces (ex. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).",
        "f_variants": "- Variantes : `<categorie>_01.wav`, `_02.wav`, `_03.wav`… jouées **dans l'ordre séquentiel** (puis on reboucle).",
        "f_elements": "- `voices/elements/elem_<element>_01.wav` *(optionnel)* — repli élémentaire (`elem_agua_01.wav`, etc.).",
        "f_spells": "- `voices/spells/<sort>.wav` *(optionnel)* — clip exclusif quand ce sort bat un record (`hidrolisis.wav`).",
        "f_mobs": "- `voices/mobs/<monstre>.wav` *(optionnel)* — clip pour boss ou monstres (`general_crujidor.wav`).",
        "f_prio": "- Priorité de recherche : vos enregistrements dans `voices/` l'emportent toujours sur ceux inclus dans le `.exe`.",
        "multikill_note": "> `multikill` se déclenche à 3 éliminations ou plus dans une fenêtre glissante de 15 s.",
        "sections": ("1. Début, éliminations et séries", "2. Records du combat et leadership", "3. Alertes critiques et progression", "4. Placement et clôture"),
        "total": "**Total d'annonces de base :** {n} courts clips.",
    },
    "pt": {
        "title": "# Roteiro de Vozes — Anunciador de Marcos KrosmoLens",
        "intro": [
            "Sistema de **avisos planos por marcos** (zero enchimento entre turnos comuns).",
            "Só dispara quando um recorde do combate é quebrado, o líder de dano muda ou ocorre um marco real.",
            "Nunca toca ao conectar, reconectar ou trocar de personagem sem um combate real em andamento.",
        ],
        "folders": "## Pastas (`voices/`)",
        "f_events": "- `voices/events/<categoria>_01.wav` — avisos curtos do anunciador (ex. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).",
        "f_variants": "- Variantes: `<categoria>_01.wav`, `_02.wav`, `_03.wav`… tocam em **ordem sequencial** (e reiniciam).",
        "f_elements": "- `voices/elements/elem_<elemento>_01.wav` *(opcional)* — reserva elemental (`elem_agua_01.wav`, etc.).",
        "f_spells": "- `voices/spells/<feitiço>.wav` *(opcional)* — clipe exclusivo quando esse feitiço quebra um recorde (`hidrolisis.wav`).",
        "f_mobs": "- `voices/mobs/<monstro>.wav` *(opcional)* — clipe para chefes ou monstros (`general_crujidor.wav`).",
        "f_prio": "- Prioridade de busca: suas gravações em `voices/` sempre vencem as incluídas no `.exe`.",
        "multikill_note": "> `multikill` dispara com 3 ou mais abates dentro de uma janela móvel de 15 s.",
        "sections": ("1. Início, abates e sequências", "2. Recordes do combate e liderança", "3. Alertas críticos e progressão", "4. Posicionamento e encerramento"),
        "total": "**Total de avisos base:** {n} clipes curtos.",
    },
}


def generate_voice_script_markdown(lang: str = "es") -> str:
    """Build the localized announcer recording script from VOICE_CATALOG + localized templates."""
    code = lang if lang in _SCRIPT_UI else "es"
    ui = _SCRIPT_UI[code]
    spoken = _SCRIPT_SPOKEN[code]
    tpls = _TEMPLATES_I18N.get(code, _TEMPLATES_I18N["es"])
    groups = (
        ("start_combat", "first_blood", "multikill"),
        ("damage_leader", "best_crit", "best_hit", "best_heal", "best_armor"),
        ("ally_ko", "player_ko", "challenge_won", "challenge_lost", "level_up", "pb_record"),
        ("placement", "victory", "defeat"),
    )
    lines: list[str] = [ui["title"], "", *ui["intro"], "", ui["folders"]]
    lines += [ui["f_events"], ui["f_variants"], ui["f_elements"], ui["f_spells"], ui["f_mobs"], ui["f_prio"]]
    lines += ["", ui["multikill_note"], "", "---", ""]
    total = 0
    for title, cats in zip(ui["sections"], groups):
        lines += [f"## {title}", ""]
        for cat in cats:
            if cat not in VOICE_CATALOG:
                continue
            lines.append(f"### `{cat}` (`voices/events/`)")
            lines.append(f"- `{cat}_01.wav` — *\"{spoken[cat]}\"* → `{tpls.get(cat, '')}`")
            lines.append("")
            total += 1
    lines.append(ui["total"].format(n=total))
    return "\n".join(lines) + "\n"


def build_rich_subtitle_html(
    tpl: str,
    safe_vars: dict[str, str],
    accent: str,
    element: str = "",
) -> str:
    """Format a flat milestone template into crisp Wakfu RichText with an uppercase tag."""
    base_elem = element.split(" (", 1)[0].strip() if element else ""
    elem_col = _ELEM_HTML_COLOR.get(base_elem, "#f6e292")
    styled = {
        "actor": f'<b style="color:#6ee4d2;">{html.escape(safe_vars.get("actor", ""))}</b>',
        "enemigo": f'<b style="color:#ffd1b8;">{html.escape(safe_vars.get("enemigo", ""))}</b>',
        "hechizo": f'<b style="color:#f6e292;">{html.escape(safe_vars.get("hechizo", ""))}</b>',
        "daño": f'<b style="color:{elem_col};">{html.escape(safe_vars.get("daño", ""))}</b>',
        "elemento": f'<b style="color:{elem_col};">{html.escape(safe_vars.get("elemento", ""))}</b>',
        "aliado": f'<b style="color:#6ee4d2;">{html.escape(safe_vars.get("aliado", ""))}</b>',
        "turno": f'<b style="color:#f5e3a4;">{html.escape(safe_vars.get("turno", ""))}</b>',
        "n": f'<b style="color:#f5e3a4;">{html.escape(safe_vars.get("n", ""))}</b>',
        "tiempo": f'<b style="color:#f5e3a4;">{html.escape(safe_vars.get("tiempo", ""))}</b>',
        "reto": f'<b style="color:#a8ebb8;">{html.escape(safe_vars.get("reto", ""))}</b>',
        "multi_label": html.escape(safe_vars.get("multi_label", "DOBLE BAJA")),
    }
    esc_tpl = html.escape(tpl)
    if " · " in esc_tpl:
        head, tail = esc_tpl.split(" · ", 1)
        esc_tpl = f'<b style="color:{accent};">{head}</b> <span style="color:#788191;">·</span> {tail}'
    else:
        esc_tpl = f'<b style="color:{accent};">{esc_tpl}</b>'
    try:
        return esc_tpl.format(**styled)
    except Exception:
        return html.escape(tpl)


class NarratorEngine:
    """Flat combat milestone announcer: First Blood, Turn Multikills, Damage Leader, Records & Alerts."""

    COALESCE_HIT_S: float = 0.42
    COALESCE_KO_S: float = 0.40
    COALESCE_PLACEMENT_S: float = 0.35
    MULTIKILL_WINDOW_S: float = 15.0

    def __init__(
        self,
        base_dir: Path,
        rng: random.Random | None = None,
        voice_lang: str | None = None,
    ) -> None:
        self.base_dir = Path(base_dir)
        self._rng = rng or random.Random()
        self.voice_lang: str = normalize_voice_lang(voice_lang)
        self.last_event_seq: int = 0
        self.last_beat: NarrationBeat | None = None

        self._last_any_wall: float = -999.0
        self._last_cat_wall: dict[str, float] = {}
        self._variant_cursor: dict[str, int] = {}

        # Per-fight milestone state (reset on every new fight / reset_fight_memory)
        self._first_blood_done: bool = False
        self._turn_kills: dict[int, int] = {}
        self._recent_kill_walls: deque[float] = deque()
        self._actor_damage: dict[str, int] = {}
        self._current_leader: str = ""
        self._best_crit_dmg: int = 0
        self._best_hit_dmg: int = 0
        self._best_heal_dmg: int = 0
        self._best_armor_dmg: int = 0

        # Coalescing buffers for placement, multi-hit / AoE spells, and simultaneous KOs
        self._pending_placement: dict[str, Any] | None = None
        self._pending_hit: dict[str, Any] | None = None
        self._pending_ko: dict[str, Any] | None = None
        self._name_mask: tuple[str, str] | None = None

    def set_voice_lang(self, lang: str | None) -> str:
        """Select active narrator voice pack ('es' -> voices/spanish, 'en' -> voices/english)."""
        self.voice_lang = normalize_voice_lang(lang)
        return self.voice_lang

    def reset_fight_memory(self) -> None:
        """Clear per-fight milestone records and transient coalescing buffers."""
        self._pending_placement = None
        self._pending_hit = None
        self._pending_ko = None
        self._first_blood_done = False
        self._turn_kills.clear()
        self._recent_kill_walls.clear()
        self._actor_damage.clear()
        self._current_leader = ""
        self._best_crit_dmg = 0
        self._best_hit_dmg = 0
        self._best_heal_dmg = 0
        self._best_armor_dmg = 0

    def _pick_wav_from(self, bucket_key: str, paths: list[Path]) -> Path | None:
        if not paths:
            return None
        paths = sorted(paths)
        if len(paths) == 1:
            return paths[0]
        # Play variants in filename order (01 -> 02 -> 03 -> ...) so base clips play before "Un nuevo..."
        idx = self._variant_cursor.get(bucket_key, 0) % len(paths)
        self._variant_cursor[bucket_key] = idx + 1
        return paths[idx]

    def resolve_voice_clip(
        self,
        category: str,
        spell: str = "",
        enemy: str = "",
        element: str = "",
        count: int | None = None,
        voice_lang: str | None = None,
    ) -> Path | None:
        """Resolve local Option-A WAV clip: spell > mob > element > exact multikill tier > language folder > events fallback."""
        vroots = _voice_roots(self.base_dir)
        vlang = normalize_voice_lang(voice_lang if voice_lang is not None else self.voice_lang)
        lang_folder = VOICE_LANG_FOLDERS.get(vlang, "spanish")
        # Priority: selected language folder (voices/spanish or voices/english) -> legacy voices/events/
        event_dirs = (lang_folder, "events")

        def _find_exact(subdirs: tuple[str, ...], stem: str) -> Path | None:
            low = stem.lower()
            for subdir in subdirs:
                names = (f"{low}_{subdir}.wav", f"{low}.wav") if subdir in ("spanish", "english") else (f"{low}.wav",)
                for vroot in vroots:
                    sdir = vroot / subdir
                    if not sdir.is_dir():
                        continue
                    for fname in names:
                        cand = sdir / fname
                        if cand.is_file():
                            return cand
            return None

        def _find(subdirs: tuple[str, ...], key: str) -> Path | None:
            for subdir in subdirs:
                for vroot in vroots:
                    sdir = vroot / subdir
                    if not sdir.is_dir():
                        continue
                    matches = [
                        p
                        for p in sdir.glob("*.wav")
                        if p.stem.lower() == key or p.stem.lower().startswith(f"{key}_")
                    ]
                    if matches:
                        return self._pick_wav_from(f"{subdir}:{key}", matches)
            return None

        if spell and category in {"best_crit", "best_hit"}:
            slug = slugify_voice_key(spell)
            if slug:
                hit = _find(("spells",), slug)
                if hit is not None:
                    return hit

        if enemy and category in {"placement", "first_blood", "multikill"}:
            slug = slugify_voice_key(enemy)
            if slug:
                hit = _find(("mobs",), slug)
                if hit is not None:
                    return hit

        base_elem = element.split(" (", 1)[0].strip() if element else ""
        elem_cat = _ELEM_CATEGORY_MAP.get(base_elem, "")
        if elem_cat and category in {"best_crit", "best_hit"}:
            hit = _find(("elements",), elem_cat)
            if hit is not None:
                return hit

        # Dedicated multikill clips by exact kill count: 3->02, 4->03, 5->04 (01 generic fallback)
        if category == "multikill" and count is not None:
            tier_stems: tuple[str, ...]
            if count == 3:
                tier_stems = ("multikill_02", "multikill_01")
            elif count == 4:
                tier_stems = ("multikill_03", "multikill_01")
            elif count == 5:
                tier_stems = ("multikill_04", "multikill_01")
            else:
                tier_stems = ("multikill_01", "multikill_04")
            for stem in tier_stems:
                exact = _find_exact(event_dirs, stem)
                if exact is not None:
                    return exact

        return _find(event_dirs, category)

    def resolve_kill_voice(self, is_boss: bool = False, voice_lang: str | None = None) -> Path | None:
        """Resolve bosskill clip for bosses or alternating enemykill_01/02 clips for normal single kills."""
        return self.resolve_voice_clip("bosskill" if is_boss else "enemykill", voice_lang=voice_lang)

    def _can_emit(self, category: str, now_wall: float) -> bool:
        prio = _PRIORITY.get(category, 1)
        if prio == 0:
            last_same = self._last_cat_wall.get(category, -999.0)
            return (now_wall - last_same) >= 0.4
        if (now_wall - self._last_any_wall) < _GLOBAL_COOLDOWN_BY_PRIO.get(prio, 1.8):
            return False
        if (now_wall - self._last_cat_wall.get(category, -999.0)) < _CATEGORY_COOLDOWN.get(
            category, 2.0
        ):
            return False
        return True

    def _build_beat(
        self,
        category: str,
        now_wall: float,
        fmt_vars: dict[str, Any],
        template_key: str | None = None,
        detail_chip: str = "",
        spell: str = "",
        enemy: str = "",
        element: str = "",
        voice_count: int | None = None,
    ) -> NarrationBeat | None:
        if not self._can_emit(category, now_wall):
            return None

        lang = get_language()
        lang_map = _TEMPLATES_I18N.get(lang, _TEMPLATES_I18N["es"])
        tkey = template_key or category
        tpl = lang_map.get(tkey) or _TEMPLATES_I18N["es"].get(tkey)
        if not tpl:
            return None

        raw_enemy = str(fmt_vars.get("enemigo") or "")
        raw_spell = str(fmt_vars.get("hechizo") or "")
        disp_enemy = raw_enemy or "rival"
        disp_spell = raw_spell or "Attack"
        if raw_enemy or raw_spell:
            try:
                from art import monster_display_name, spell_display_name

                if raw_enemy:
                    disp_enemy = monster_display_name(raw_enemy, lang=lang)
                if raw_spell:
                    disp_spell = spell_display_name(raw_spell, lang=lang)
            except Exception:
                pass

        actor_val = str(fmt_vars.get("actor") or "")
        aliado_val = str(fmt_vars.get("aliado") or "Aliado")
        mask = getattr(self, "_name_mask", None)
        if mask is not None:
            real_name, shown_name = mask
            if actor_val.strip() == real_name:
                actor_val = shown_name
            if aliado_val.strip() == real_name:
                aliado_val = shown_name
        safe_vars = {
            "actor": actor_val,
            "enemigo": disp_enemy,
            "hechizo": disp_spell,
            "daño": str(fmt_vars.get("daño") or "0"),
            "elemento": tr_element(str(fmt_vars.get("elemento") or "")),
            "aliado": aliado_val,
            "turno": str(fmt_vars.get("turno") or 1),
            "n": str(fmt_vars.get("n") or 1),
            "tiempo": str(fmt_vars.get("tiempo") or "0:00"),
            "reto": str(fmt_vars.get("reto") or ""),
            "multi_label": str(fmt_vars.get("multi_label") or _multikill_label(2, lang)),
        }
        accent = _ACCENT_BY_CATEGORY.get(category, "#e8d189")
        try:
            subtitle = tpl.format(**safe_vars)
        except Exception:
            subtitle = tpl
        subtitle_html = build_rich_subtitle_html(tpl, safe_vars, accent, element=element)

        wav_path = self.resolve_voice_clip(
            category, spell=spell, enemy=enemy, element=element, count=voice_count
        )
        prio = _PRIORITY.get(category, 1)
        self._last_any_wall = now_wall
        self._last_cat_wall[category] = now_wall

        beat = NarrationBeat(
            category=category,
            priority=prio,
            subtitle=subtitle,
            detail_chip=detail_chip,
            accent=accent,
            voice_path=wav_path,
            wall=now_wall,
            subtitle_html=subtitle_html,
            icon_name=_ICON_BY_CATEGORY.get(category, "sword"),
        )
        self.last_beat = beat
        return beat

    def _flush_pending_placement(
        self, now_wall: float, force: bool = False
    ) -> NarrationBeat | None:
        buf = self._pending_placement
        if buf is None:
            return None
        if not force and (now_wall - float(buf["last_wall"])) < self.COALESCE_PLACEMENT_S:
            return None
        self._pending_placement = None
        enemy = str(buf.get("enemy") or "enemigo")
        e_cnt = max(1, int(buf.get("enemy_count", 1)))
        tkey = "placement_multi" if e_cnt > 1 else "placement"
        return self._build_beat(
            "placement",
            now_wall,
            {"enemigo": enemy, "n": max(1, e_cnt - 1)},
            template_key=tkey,
            enemy=enemy,
        )

    def _check_damage_leader(self, now_wall: float) -> NarrationBeat | None:
        if len(self._actor_damage) < 2:
            return None
        ranked = sorted(self._actor_damage.items(), key=lambda kv: kv[1], reverse=True)
        top_actor, top_dmg = ranked[0]
        second_dmg = ranked[1][1]
        if top_dmg < 400 or top_actor == self._current_leader:
            return None
        if self._current_leader and top_dmg < int(second_dmg * 1.10):
            return None
        chip_actor = top_actor
        mask = getattr(self, "_name_mask", None)
        if mask is not None and top_actor.strip() == mask[0]:
            chip_actor = mask[1]
        beat = self._build_beat(
            "damage_leader",
            now_wall,
            {"actor": top_actor, "daño": _fmt_num(top_dmg)},
            detail_chip=f"{chip_actor} · {_fmt_num(top_dmg)}",
        )
        if beat is not None:
            self._current_leader = top_actor
        return beat

    def _flush_pending_hit(
        self, now_wall: float, force: bool = False
    ) -> list[NarrationBeat]:
        buf = self._pending_hit
        if buf is None:
            return []
        if not force and (now_wall - float(buf["last_wall"])) < self.COALESCE_HIT_S:
            return []
        self._pending_hit = None

        total_dmg = int(buf["total_damage"])
        actor = str(buf.get("actor") or "")
        spell = str(buf.get("spell") or "Ataque")
        elem = str(buf.get("element") or "")
        base_elem = elem.split(" (", 1)[0].strip() if elem else ""
        is_crit = bool(buf.get("is_crit", False))
        targets = list(buf.get("targets") or [])
        primary_target = targets[0] if targets else "enemigo"

        emitted: list[NarrationBeat] = []
        hit_beat: NarrationBeat | None = None

        if is_crit:
            threshold = 150 if self._best_crit_dmg == 0 else int(self._best_crit_dmg * 1.10)
            if total_dmg >= threshold and total_dmg > self._best_crit_dmg:
                self._best_crit_dmg = total_dmg
                if total_dmg > self._best_hit_dmg:
                    self._best_hit_dmg = total_dmg
                hit_beat = self._build_beat(
                    "best_crit",
                    now_wall,
                    {
                        "actor": actor or "Jugador",
                        "hechizo": spell,
                        "daño": _fmt_num(total_dmg),
                        "enemigo": primary_target,
                        "elemento": base_elem,
                    },
                    detail_chip=f"{spell} · {_fmt_num(total_dmg)}",
                    spell=spell,
                    enemy=primary_target,
                    element=base_elem,
                )
        else:
            if self._best_hit_dmg == 0:
                # Establish first non-crit hit silently as fight baseline
                self._best_hit_dmg = total_dmg
            elif total_dmg >= max(300, int(self._best_hit_dmg * 1.25)):
                self._best_hit_dmg = total_dmg
                hit_beat = self._build_beat(
                    "best_hit",
                    now_wall,
                    {
                        "actor": actor or "Jugador",
                        "hechizo": spell,
                        "daño": _fmt_num(total_dmg),
                        "enemigo": primary_target,
                        "elemento": base_elem,
                    },
                    detail_chip=f"{spell} · {_fmt_num(total_dmg)}",
                    spell=spell,
                    enemy=primary_target,
                    element=base_elem,
                )

        if hit_beat is not None:
            emitted.append(hit_beat)
        else:
            lead_beat = self._check_damage_leader(now_wall)
            if lead_beat is not None:
                emitted.append(lead_beat)
        return emitted

    def _flush_pending_ko(
        self, now_wall: float, force: bool = False
    ) -> NarrationBeat | None:
        buf = self._pending_ko
        if buf is None:
            return None
        if not force and (now_wall - float(buf["last_wall"])) < self.COALESCE_KO_S:
            return None
        self._pending_ko = None

        targets = list(buf["targets"])
        turn = int(buf["turn"])
        killer = str(buf.get("killer") or "")
        turn_total = int(buf.get("turn_total", len(targets)))
        streak_total = int(buf.get("streak_total", len(targets)))
        had_first_blood = bool(buf.get("is_first_blood", False))

        if streak_total >= 3:
            if streak_total >= 5:
                self._recent_kill_walls.clear()
            lang = get_language()
            tkey = "multikill" if killer else "multikill_no_actor"
            return self._build_beat(
                "multikill",
                now_wall,
                {
                    "multi_label": _multikill_label(streak_total, lang),
                    "turno": turn,
                    "actor": killer,
                    "n": streak_total,
                    "enemigo": targets[0],
                },
                template_key=tkey,
                detail_chip=f"{streak_total}x K.O. · T{turn}",
                enemy=targets[0],
                voice_count=streak_total,
            )
        if had_first_blood:
            tkey = "first_blood" if killer else "first_blood_no_actor"
            return self._build_beat(
                "first_blood",
                now_wall,
                {"actor": killer, "enemigo": targets[0], "turno": turn},
                template_key=tkey,
                detail_chip=f"1st Blood · {targets[0]}",
                enemy=targets[0],
            )
        return None

    def trigger_pb_record(self, duration_s: float, now_wall: float) -> NarrationBeat | None:
        """Emit an immediate P0 celebration when a new Personal Best split is recorded."""
        t_txt = _fmt_time(duration_s)
        return self._build_beat(
            "pb_record",
            now_wall,
            {"tiempo": t_txt},
            detail_chip=f"PB · {t_txt}",
        )

    def process_events(
        self,
        events: list[dict[str, Any]],
        now_wall: float,
        dungeon_active: bool = False,
        only_self: bool = False,
        local_name: str = "",
        display_name: str = "",
    ) -> list[NarrationBeat]:
        """Consume newly emitted WakfuState combat_events and emit crisp milestone notices."""
        del dungeon_active
        beats: list[NarrationBeat] = []
        self_name = (local_name or "").strip()
        disp_self = (display_name or "").strip()
        self._name_mask = (self_name, disp_self) if self_name and disp_self and disp_self != self_name else None

        for ev in events:
            seq = int(ev.get("seq", 0))
            if seq <= self.last_event_seq:
                continue
            self.last_event_seq = seq
            ev_wall = float(ev.get("wall", now_wall))
            kind = str(ev.get("kind", ""))

            if kind == "fight_placement":
                self.reset_fight_memory()
                self._pending_placement = {
                    "enemy": str(ev.get("enemy") or "enemigo"),
                    "enemy_count": max(1, int(ev.get("enemy_count", 1))),
                    "last_wall": ev_wall,
                }
                continue

            if kind == "fight_start":
                self._pending_placement = None
                enemy_nm = str(ev.get("enemy") or "").strip()
                tkey = "start_combat" if enemy_nm else "start_combat_no_enemy"
                b_sc = self._build_beat(
                    "start_combat",
                    ev_wall,
                    {"enemigo": enemy_nm},
                    template_key=tkey,
                    enemy=enemy_nm,
                )
                if b_sc is not None:
                    beats.append(b_sc)
                continue

            if kind in {"player_hit", "ally_hit"}:
                if only_self and kind == "ally_hit":
                    continue
                actor = str(ev.get("actor") or ev.get("ally") or "Jugador")
                spell = str(ev.get("spell") or "Ataque")
                target = str(ev.get("target") or "")
                amt = int(ev.get("amount", 0))
                if amt <= 0:
                    continue
                tot_dmg = int(ev.get("total_damage", 0))
                if tot_dmg > 0:
                    self._actor_damage[actor] = max(self._actor_damage.get(actor, 0), tot_dmg)
                else:
                    self._actor_damage[actor] = self._actor_damage.get(actor, 0) + amt

                if (
                    self._pending_hit is not None
                    and self._pending_hit["actor"] == actor
                    and self._pending_hit["spell"] == spell
                    and (ev_wall - float(self._pending_hit["last_wall"])) <= self.COALESCE_HIT_S
                ):
                    self._pending_hit["total_damage"] += amt
                    if target and target not in self._pending_hit["targets"]:
                        self._pending_hit["targets"].append(target)
                    self._pending_hit["is_crit"] = bool(
                        self._pending_hit["is_crit"] or ev.get("is_crit")
                    )
                    self._pending_hit["last_wall"] = ev_wall
                else:
                    beats.extend(self._flush_pending_hit(ev_wall, force=True))
                    self._pending_hit = {
                        "actor": actor,
                        "spell": spell,
                        "targets": [target] if target else [],
                        "total_damage": amt,
                        "element": str(ev.get("element", "")),
                        "is_crit": bool(ev.get("is_crit", False)),
                        "last_wall": ev_wall,
                    }
                continue

            if kind == "enemy_ko":
                target = str(ev.get("target") or "enemigo")
                turn = int(ev.get("turn", 1))
                killer = str(ev.get("killer") or "")
                is_fb = not self._first_blood_done
                self._first_blood_done = True
                if only_self and self_name:
                    ev_killer = str(ev.get("killer") or "").strip()
                    if ev_killer and ev_killer != self_name:
                        continue
                turn_total = self._turn_kills.get(turn, 0) + 1
                self._turn_kills[turn] = turn_total
                while self._recent_kill_walls and (ev_wall - self._recent_kill_walls[0]) > self.MULTIKILL_WINDOW_S:
                    self._recent_kill_walls.popleft()
                self._recent_kill_walls.append(ev_wall)
                streak_total = len(self._recent_kill_walls)

                if (
                    self._pending_ko is not None
                    and int(self._pending_ko["turn"]) == turn
                    and (ev_wall - float(self._pending_ko["last_wall"])) <= self.COALESCE_KO_S
                ):
                    self._pending_ko["targets"].append(target)
                    self._pending_ko["turn_total"] = turn_total
                    self._pending_ko["streak_total"] = max(
                        int(self._pending_ko.get("streak_total", 1)), streak_total
                    )
                    if killer:
                        self._pending_ko["killer"] = killer
                    self._pending_ko["is_first_blood"] = bool(
                        self._pending_ko["is_first_blood"] or is_fb
                    )
                    self._pending_ko["last_wall"] = ev_wall
                else:
                    flushed_ko = self._flush_pending_ko(ev_wall, force=True)
                    if flushed_ko is not None:
                        beats.append(flushed_ko)
                    self._pending_ko = {
                        "targets": [target],
                        "turn": turn,
                        "killer": killer,
                        "turn_total": turn_total,
                        "streak_total": streak_total,
                        "is_first_blood": is_fb,
                        "last_wall": ev_wall,
                    }
                continue

            if kind in {"fight_end", "turn_end", "ally_ko", "player_ko"}:
                b_ko = self._flush_pending_ko(ev_wall, force=True)
                if b_ko is not None:
                    beats.append(b_ko)
                if kind == "turn_end":
                    beats.extend(self._flush_pending_hit(ev_wall, force=True))
                    continue

            beat: NarrationBeat | None = None
            if kind == "fight_end":
                self._pending_hit = None
                self._pending_ko = None
                victory = bool(ev.get("victory", True))
                turns = max(1, int(ev.get("turns", 1)))
                dur_s = float(ev.get("duration_s", 0.0))
                mvp_name = str(ev.get("mvp_name") or "")
                if only_self and self_name and mvp_name and mvp_name != self_name:
                    mvp_name = ""
                if not victory:
                    beat = self._build_beat(
                        "defeat",
                        ev_wall,
                        {"turno": turns, "tiempo": _fmt_time(dur_s)},
                        detail_chip=f"{turns}t · {_fmt_time(dur_s)}",
                    )
                else:
                    tkey = "victory_mvp" if mvp_name else "victory"
                    beat = self._build_beat(
                        "victory",
                        ev_wall,
                        {"turno": turns, "tiempo": _fmt_time(dur_s), "actor": mvp_name},
                        template_key=tkey,
                        detail_chip=f"{turns}t · {_fmt_time(dur_s)}",
                    )

            elif kind == "ally_ko":
                ally = str(ev.get("ally") or "Aliado")
                chip_ally = ally
                mask = getattr(self, "_name_mask", None)
                if mask is not None and ally.strip() == mask[0]:
                    chip_ally = mask[1]
                beat = self._build_beat(
                    "ally_ko",
                    ev_wall,
                    {"aliado": ally, "turno": int(ev.get("turn", 1))},
                    detail_chip=f"K.O. · {chip_ally}",
                )

            elif kind == "player_ko":
                beat = self._build_beat(
                    "player_ko",
                    ev_wall,
                    {"turno": int(ev.get("turn", 1))},
                    detail_chip="K.O.",
                )

            elif kind == "heal":
                amt = int(ev.get("amount", 0))
                actor = str(ev.get("healer") or ev.get("target") or "Jugador")
                if only_self and self_name and actor.strip() != self_name:
                    continue
                threshold = 250 if self._best_heal_dmg == 0 else int(self._best_heal_dmg * 1.15)
                if amt >= threshold and amt > self._best_heal_dmg:
                    self._best_heal_dmg = amt
                    beat = self._build_beat(
                        "best_heal",
                        ev_wall,
                        {"actor": actor, "daño": _fmt_num(amt)},
                        detail_chip=f"+{_fmt_num(amt)} PdV",
                    )

            elif kind == "armor":
                amt = int(ev.get("amount", 0))
                actor = str(ev.get("caster") or ev.get("target") or "Jugador")
                if only_self and self_name and actor.strip() != self_name:
                    continue
                threshold = 300 if self._best_armor_dmg == 0 else int(self._best_armor_dmg * 1.20)
                if amt >= threshold and amt > self._best_armor_dmg:
                    self._best_armor_dmg = amt
                    beat = self._build_beat(
                        "best_armor",
                        ev_wall,
                        {"actor": actor, "daño": _fmt_num(amt)},
                        detail_chip=f"+{_fmt_num(amt)}",
                    )

            elif kind == "challenge":
                won = bool(ev.get("won", False))
                cname = str(ev.get("name") or "")
                beat = self._build_beat(
                    "challenge_won" if won else "challenge_lost",
                    ev_wall,
                    {"reto": cname},
                    detail_chip=cname[:24],
                )

            elif kind == "level_up":
                lvls = max(1, int(ev.get("levels", 1)))
                beat = self._build_beat(
                    "level_up",
                    ev_wall,
                    {"n": lvls},
                    detail_chip=f"+{lvls} Lvl",
                )

            if beat is not None:
                beats.append(beat)

        # Time-based flush for coalesced placement, KOs, and hits
        b_pl = self._flush_pending_placement(now_wall, force=False)
        if b_pl is not None:
            beats.append(b_pl)
        b_ko = self._flush_pending_ko(now_wall, force=False)
        if b_ko is not None:
            beats.append(b_ko)
        beats.extend(self._flush_pending_hit(now_wall, force=False))

        return beats


VOICE_FX_PRESETS: tuple[tuple[str, str], ...] = (
    ("none", "narrator_fx_none"),
    ("arena", "narrator_fx_arena"),
    ("deep", "narrator_fx_deep"),
    ("bass", "narrator_fx_bass"),
    ("echo", "narrator_fx_echo"),
    ("titan", "narrator_fx_titan"),
    ("radio", "narrator_fx_radio"),
)
VALID_VOICE_FX: frozenset[str] = frozenset(k for k, _ in VOICE_FX_PRESETS)

_FX_WAV_CACHE: OrderedDict[tuple[str, int, str, int], bytes] = OrderedDict()
_FX_CACHE_MAX = 48


def _dsp_eq_channel(
    sig: Any,
    sr: int,
    bass_db: float = 0.0,
    bass_fc: float = 190.0,
    high_db: float = 0.0,
    high_fc: float = 3400.0,
    lowpass_fc: float = 0.0,
    highpass_fc: float = 0.0,
) -> Any:
    """Linear-phase FFT shelf/bandpass EQ for crisp zero-ringing voice shaping."""
    n = len(sig)
    if n < 16:
        return sig
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / float(sr))
    gain = np.ones_like(freqs, dtype=np.float64)
    if bass_db != 0.0:
        b_lin = 10.0 ** (bass_db / 20.0)
        gain *= 1.0 + (b_lin - 1.0) / (1.0 + (freqs / max(40.0, bass_fc)) ** 2)
    if high_db != 0.0:
        h_lin = 10.0 ** (high_db / 20.0)
        gain *= 1.0 + (h_lin - 1.0) / (1.0 + (max(500.0, high_fc) / np.maximum(freqs, 1.0)) ** 2)
    if highpass_fc > 0.0:
        gain *= 1.0 / (1.0 + (highpass_fc / np.maximum(freqs, 1.0)) ** 4)
    if lowpass_fc > 0.0:
        gain *= 1.0 / (1.0 + (freqs / lowpass_fc) ** 4)
    return np.fft.irfft(spec * gain, n=n).astype(np.float32)


def _dsp_apply_preset(samples: Any, sr: int, fx_preset: str) -> Any:
    """Apply a named announcer FX chain to float32 (frames, channels) audio in [-1, 1]."""
    # Pitch/timbre lowering via linear resampling (short announcer lines stay crisp & heavy)
    pitch_map = {"deep": 0.88, "titan": 0.84}
    rate = pitch_map.get(fx_preset, 1.0)
    if rate != 1.0 and samples.shape[0] > 32:
        n_in = samples.shape[0]
        n_out = max(32, int(round(n_in / rate)))
        x_old = np.linspace(0.0, 1.0, n_in, dtype=np.float64)
        x_new = np.linspace(0.0, 1.0, n_out, dtype=np.float64)
        resampled = np.empty((n_out, samples.shape[1]), dtype=np.float32)
        for ch in range(samples.shape[1]):
            resampled[:, ch] = np.interp(x_new, x_old, samples[:, ch]).astype(np.float32)
        samples = resampled

    out = samples.copy()
    if fx_preset == "bass":
        for ch in range(out.shape[1]):
            out[:, ch] = _dsp_eq_channel(out[:, ch], sr, bass_db=7.5, bass_fc=210.0, high_db=1.5, high_fc=3800.0)
        out = np.tanh(out * 1.25) / np.tanh(1.25)
    elif fx_preset == "deep":
        for ch in range(out.shape[1]):
            out[:, ch] = _dsp_eq_channel(out[:, ch], sr, bass_db=5.5, bass_fc=175.0, high_db=1.0, high_fc=3500.0)
        out = np.tanh(out * 1.2) / np.tanh(1.2)
    elif fx_preset == "arena":
        for ch in range(out.shape[1]):
            out[:, ch] = _dsp_eq_channel(out[:, ch], sr, bass_db=4.5, bass_fc=190.0, high_db=2.0, high_fc=3600.0)
        taps = ((0.065, 0.26), (0.145, 0.17), (0.250, 0.10), (0.380, 0.05))
        tail = int(0.45 * sr)
        wet = np.zeros((out.shape[0] + tail, out.shape[1]), dtype=np.float32)
        wet[: out.shape[0]] = out
        damped = np.empty_like(out)
        for ch in range(out.shape[1]):
            damped[:, ch] = _dsp_eq_channel(out[:, ch], sr, lowpass_fc=2600.0)
        for delay_s, g in taps:
            d = int(delay_s * sr)
            if d < wet.shape[0]:
                end = min(wet.shape[0], d + damped.shape[0])
                wet[d:end] += damped[: end - d] * g
        out = wet
    elif fx_preset == "echo":
        taps = ((0.115, 0.40), (0.235, 0.27), (0.365, 0.18), (0.505, 0.11), (0.650, 0.05))
        tail = int(0.75 * sr)
        wet = np.zeros((out.shape[0] + tail, out.shape[1]), dtype=np.float32)
        wet[: out.shape[0]] = out
        damped = np.empty_like(out)
        for ch in range(out.shape[1]):
            damped[:, ch] = _dsp_eq_channel(out[:, ch], sr, lowpass_fc=2400.0)
        for delay_s, g in taps:
            d = int(delay_s * sr)
            if d < wet.shape[0]:
                end = min(wet.shape[0], d + damped.shape[0])
                wet[d:end] += damped[: end - d] * g
        out = wet
    elif fx_preset == "titan":
        for ch in range(out.shape[1]):
            out[:, ch] = _dsp_eq_channel(out[:, ch], sr, bass_db=6.5, bass_fc=170.0, high_db=1.5, high_fc=3200.0)
        taps = ((0.018, 0.28), (0.095, 0.30), (0.210, 0.18), (0.355, 0.09))
        tail = int(0.45 * sr)
        wet = np.zeros((out.shape[0] + tail, out.shape[1]), dtype=np.float32)
        wet[: out.shape[0]] = out
        damped = np.empty_like(out)
        for ch in range(out.shape[1]):
            damped[:, ch] = _dsp_eq_channel(out[:, ch], sr, lowpass_fc=2200.0)
        for delay_s, g in taps:
            d = int(delay_s * sr)
            if d < wet.shape[0]:
                end = min(wet.shape[0], d + damped.shape[0])
                wet[d:end] += (out[: end - d] if delay_s < 0.03 else damped[: end - d]) * g
        out = np.tanh(wet * 1.25) / np.tanh(1.25)
    elif fx_preset == "radio":
        for ch in range(out.shape[1]):
            out[:, ch] = _dsp_eq_channel(out[:, ch], sr, highpass_fc=340.0, lowpass_fc=3100.0)
        out = np.tanh(out * 2.2) / np.tanh(2.2)
        d = int(0.042 * sr)
        if d > 0 and d < out.shape[0]:
            out[d:] += out[:-d] * 0.14

    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > 1e-5:
        target = 0.92 if peak > 0.92 else min(0.92, peak * 1.05)
        out = out * (target / peak)
    return np.clip(out, -1.0, 1.0)


def process_voice_wav_fx(
    path: Path, fx_preset: str, volume: float = 1.0
) -> bytes | None:
    """Return non-destructive in-memory 16-bit PCM WAV bytes with `fx_preset` and `volume` applied (cached)."""
    fx = str(fx_preset or "none").strip().lower()
    vol = max(0.0, min(1.0, float(volume)))
    vol_pct = int(round(vol * 100))
    if fx not in VALID_VOICE_FX or not path.is_file():
        return None
    if fx == "none" and vol_pct >= 100:
        return None
    if fx != "none" and np is None:
        if vol_pct >= 100:
            return None
        fx = "none"
    try:
        mtime = int(path.stat().st_mtime_ns)
    except OSError:
        return None
    ckey = (str(path), mtime, fx, vol_pct)
    cached = _FX_WAV_CACHE.get(ckey)
    if cached is not None:
        _FX_WAV_CACHE.move_to_end(ckey)
        return cached
    try:
        with wave.open(str(path), "rb") as wf:
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            nframes = wf.getnframes()
            if sw != 2 or nch not in (1, 2) or sr < 8000 or nframes <= 0:
                return None
            raw = wf.readframes(nframes)
        if np is not None:
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
            samples = arr.reshape(-1, nch)
            processed = _dsp_apply_preset(samples, sr, fx) if fx != "none" else samples
            if vol_pct < 100:
                processed = np.clip(processed * vol, -1.0, 1.0)
            pcm16 = np.round(processed * 32767.0).astype("<i2").tobytes()
        else:
            pcm = array.array("h")
            pcm.frombytes(raw)
            if sys.byteorder != "little":
                pcm.byteswap()
            scaled = array.array(
                "h", (max(-32767, min(32767, int(round(s * vol)))) for s in pcm)
            )
            if sys.byteorder != "little":
                scaled.byteswap()
            pcm16 = scaled.tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out_wf:
            out_wf.setnchannels(nch)
            out_wf.setsampwidth(2)
            out_wf.setframerate(sr)
            out_wf.writeframes(pcm16)
        wav_bytes = buf.getvalue()
        _FX_WAV_CACHE[ckey] = wav_bytes
        while len(_FX_WAV_CACHE) > _FX_CACHE_MAX:
            _FX_WAV_CACHE.popitem(last=False)
        return wav_bytes
    except Exception:
        return None


def _fx_cache_file(
    path: Path, mtime: int, fx: str, fx_bytes: bytes, vol_pct: int = 100
) -> Path:
    """Persist processed FX WAV to OS temp cache so winsound can play it with SND_FILENAME."""
    cache_dir = Path(tempfile.gettempdir()) / "krosmolens_voice_fx"
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(
        f"{path}:{mtime}:{fx}:{vol_pct}".encode("utf-8", errors="ignore")
    ).hexdigest()[:16]
    out = cache_dir / f"{digest}_{fx}_{vol_pct}.wav"
    if not out.is_file() or out.stat().st_size != len(fx_bytes):
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(fx_bytes)
        tmp.replace(out)
    return out


class _VoicePlaybackQueue:
    """Short prioritized playback queue so consecutive narrator clips do not cut each other off."""

    _MAX_PENDING = 3
    _MAX_AGE_S = 6.0

    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._pending: list[tuple[int, int, float, Path]] = []
        self._seq = 0
        self._playing = False
        self._worker: threading.Thread | None = None

    def enqueue(self, target: Path, priority: int = 1) -> None:
        with self._cond:
            self._seq += 1
            self._pending.append((int(priority), self._seq, time.monotonic(), target))
            while len(self._pending) > self._MAX_PENDING:
                # Drop oldest clip from the lowest-importance tier first.
                victim = max(self._pending, key=lambda item: (item[0], -item[1]))
                self._pending.remove(victim)
            self._pending.sort(key=lambda item: (item[0], item[1]))
            if self._worker is None or not self._worker.is_alive():
                self._worker = threading.Thread(
                    target=self._run, name="KrosmoLensVoiceQueue", daemon=True
                )
                self._worker.start()
            self._cond.notify()

    def wait_idle(self, timeout: float = 2.0) -> bool:
        deadline = time.monotonic() + max(0.0, float(timeout))
        with self._cond:
            while self._playing or self._pending:
                rem = deadline - time.monotonic()
                if rem <= 0:
                    return False
                self._cond.wait(rem)
            return True

    def _run(self) -> None:
        while True:
            with self._cond:
                while not self._pending:
                    self._playing = False
                    self._cond.notify_all()
                    self._cond.wait()
                _, _, enqueued_at, target = self._pending.pop(0)
                if (time.monotonic() - enqueued_at) > self._MAX_AGE_S:
                    continue
                self._playing = True
            try:
                if winsound is not None and target.is_file():
                    winsound.PlaySound(
                        str(target),
                        winsound.SND_FILENAME | winsound.SND_NODEFAULT,
                    )
            except Exception:
                pass


_VOICE_QUEUE = _VoicePlaybackQueue()


def wait_voice_queue_idle(timeout: float = 2.0) -> bool:
    """Wait until queued voice clips finish playing (useful for tests/shutdown)."""
    return _VOICE_QUEUE.wait_idle(timeout=timeout)


def play_voice_wav(
    path: Path | None,
    fx_preset: str = "none",
    volume: float = 1.0,
    priority: int = 1,
) -> bool:
    """Queue a local Option-A WAV clip asynchronously with optional DSP FX and master volume."""
    if path is None or winsound is None or not path.is_file():
        return False
    vol = max(0.0, min(1.0, float(volume)))
    if vol <= 0.001:
        return False
    try:
        fx = str(fx_preset or "none").strip().lower()
        vol_pct = int(round(vol * 100))
        target = path
        fx_bytes = process_voice_wav_fx(path, fx, volume=vol)
        if fx_bytes is not None:
            mtime = int(path.stat().st_mtime_ns)
            target = _fx_cache_file(path, mtime, fx, fx_bytes, vol_pct=vol_pct)
        _VOICE_QUEUE.enqueue(target, priority=priority)
        return True
    except Exception:
        return False
