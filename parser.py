"""Read-only parser, export helpers, and handle-free tailer for Wakfu local logs."""

from __future__ import annotations

import csv
import json
import os
import re
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

_SKIP_SUBSTRINGS = (
    "Null sound id",
    "MapInstance is null",
    " - [Comunidad",
    " - [Community",
    " - [Communauté",
    " - [Comunidade",
    " - [Cercano]",
    " - [Vicinity]",
    " - [Proximité]",
    " - [Perto]",
    " - [Local]",
)

_CHAT_ALERT_TAGS = (
    " - [Privado]",
    " - [Private]",
    " - [Privé]",
    " - [Comercio]",
    " - [Trade]",
    " - [Commerce]",
    " - [Comércio]",
    " - [Reclutamiento",
    " - [Recruitment",
    " - [Recrutement",
    " - [Recrutamento",
    " - [Gremio]",
    " - [Guild]",
    " - [Guilde]",
    " - [Guilda]",
    " - [Grupo]",
    " - [Group]",
    " - [Groupe]",
)

_TS_RE = re.compile(r"^\s*(?:INFO|WARN|ERROR)\s+(\d{2}):(\d{2}):(\d{2}),(\d{3})")
_LEFT_WORLD_RE = re.compile(r"on quitte le monde (\d+)")
_PROTECTOR_RE = re.compile(r"Update de la satisfaction du protecteur (\d+)\.")
_FIGHT_CREATE_RE = re.compile(r" - CREATION DU COMBAT\b")
_FL_RE = re.compile(
    r"\[_FL_\] fightId=(\d+) (.+?) breed : (\d+) \[(-?\d+)\] isControlledByAI=(true|false)"
    r"(?:\s+obstacleId\s*:\s*(-?\d+))?"
)
_RIFT_EFFECT_RE = re.compile(
    r"\((?:Artefacto Stasis|Stasis Artifact|Artéfact Stasis|Artefato Stasis)\)",
    re.I,
)
_RIFT_ITEM_RE = re.compile(
    r"\b(?:brecha dimensional|llave de la brecha|brecha de |dimensional rift|rift key|brèche dimensionnelle|cl[eé]f? de la brèche|brèche de |fenda dimensional|chave da fenda|fenda de )",
    re.I,
)
_FIGHT_END_RE = re.compile(r"\[FIGHT\] End fight with id (\d+)")
_GFX_RE = re.compile(r"acteur gfxId=(\d+)")
_UNSERIALIZE_RE = re.compile(r"Unserializing effects for fighter (\d+)")
_COMBAT_TAG = "[Información (combate)] "
_GAME_TAG = "[Información (juego)] "
_COMBAT_TAGS = (
    "[Información (combate)] ",
    "[Fight Log] ",
    "[Information (combat)] ",
    "[Registro de Lutas] ",
)
_GAME_TAGS = (
    "[Información (juego)] ",
    "[Game Log] ",
    "[Information (jeu)] ",
    "[Registro de Jogo] ",
)
_FIGHT_END_PREFIXES = (
    "Combate terminado",
    "The fight is over",
    "Combat terminé",
    "O combate terminou",
)
_CRIT_SUFFIXES = ("(Crítico)", "(Critical)", "(Critique)", "(Critiques)")

_NUM_GRP = r"(\d(?:[\d.,\xa0\u202f ]*\d)?)"

_SPELL_CAST_RE = re.compile(
    r"^(.+?)\s+(?:lanza el hechizo|casts|lance le sort|lança)\s+(.+?)\.?"
    r"(?:\s+\((?:Crítico|Critical|Critiques?)\))?$"
)
_PDV_RE = re.compile(rf"^(.+?)\s*:\s*([+-]){_NUM_GRP}\s+(?:PdV|HP|PV)\b(.*)$")
_ARMOR_RE = re.compile(rf"^(.+?)\s*:\s*{_NUM_GRP}\s+(?:Armadura|Armor|Armure)\b")
_KO_RE = re.compile(
    r"^¡?(.+?)(?:\s*:\s+|\s+)(?:está (?:fuera de combate|K\.O\.)|has left the battle|is ko'd|est (?:hors[- ]combat|ko)|abandonou a batalha|foi nocauteado)\s*!?$",
    re.I,
)
_XP_RE = re.compile(
    rf"^(.+?)\s*:\s*\+{_NUM_GRP}\s+(?:puntos de XP|XP points|points d'XP|pontos de EXP)\."
    r"(?:\s+\+(\d+)\s+(?:nivel(?:es)?|levels?|niveaux?|níve(?:l|is))\.)?"
    rf"(?:\s+(?:Próximo nivel en|Next level in|Prochain niveau dans|Próximo nível em)\s*:\s*{_NUM_GRP}\.)?"
)
_TURN_END_RE = re.compile(
    r"^(\d+)\s+(?:segundos? devueltos? para el siguiente turno"
    r"|seconds? carried over to the next turn"
    r"|secondes? reportées? pour le tour suivant"
    r"|segundos? adiados? para o turno seguinte)\.$"
)
_STATE_SET_RE = re.compile(r"^(.+?)\s*:\s+(.+?)\s+\((?:Niv\.|Lvl\.|Nv\.)\s*(\d+)\)$")
_STATE_DELTA_RE = re.compile(r"^(.+?)\s*:\s+(.+?)\s+\(([+-]\d+)\s+(?:niv\.|Lvl\.|Nv\.)\)$")
_AURA_RE = re.compile(
    r"^(.+?)\s*:\s+(?:Aplica el aura|Applies the|Applique l'aura|Aplica a aura)\s+(.+?)$"
)
_STATE_REMOVE_RE = re.compile(
    r"^(.+?)\s*:\s+(?:ya no se encuentra bajo el estado|is no longer under the influence of|n'est plus sous l'emprise de|não está mais sob a influência de)\s+'([^']+)'"
)
_SUMMON_RE = re.compile(
    r"^(.+?)\s*:\s*(?:Invoca un(?:\(a\)|a)?|Invoca um(?:\(a\))?|Summons a(?:\(n\)|n)?|Invoque un(?:\(e\)|e)?)\s+(.+?)\s*$",
    re.I,
)
_CLASS_SUMMON_BREED_TO_OWNER: dict[int, int] = {
    1620: 2, 4299: 2, 5457: 2,        # Osamodas: Gobgob / Jamajam
    1384: 3,                          # Enutrof: Drheller / Perforatroz
    1422: 5, 5766: 5, 5846: 5,        # Xelor: Sinistro
    3790: 5, 3791: 5, 5444: 5,        # Xelor: Cog, Dial, Regulator
    2616: 6, 3789: 6, 3801: 6,        # Ecaflip: Bow Meow, Cat Tree, Buddy Hully
    182: 7, 1775: 7,                  # Eniripsa: Coney, Super Coney
    3793: 8,                          # Iop: Bravery Standard
    3798: 9, 3799: 9, 3800: 9,        # Cra: Alignment/Contact/Destruction Beacons
    3746: 10, 3747: 10, 3748: 10,     # Sadida: Ultra-Powerful, Sacrificial, Greedy
    3749: 10, 3750: 10, 3751: 10,     # Sadida: Inflatable, Madoll, Block
    3907: 10,                         # Sadida: Seed
    3794: 12,                         # Pandawa: Barrel
    1236: 13, 3795: 13, 3796: 13, 3797: 13,  # Rogue: Boombot + 3 Bombs
    2011: 16, 2045: 16, 3792: 16,     # Foggernaut: Turret, Motherfogger, Blockade
    4743: 19,                         # Huppermage: Will-o'-the-Wisp
}
_ROGUE_BOMB_NAMES: frozenset[str] = frozenset(
    {
        "bomba cegadora",
        "bomba inmolante",
        "bomba paralizante",
        "blinding bomb",
        "burning bomb",
        "paralyzing bomb",
        "bombe aveuglante",
        "bombe immolante",
        "bombe paralysante",
        "bomba ofuscante",
        "bomba imolante",
        "bomba paralisante",
    }
)

_KAMAS_RE = re.compile(
    rf"^(?:Has|You've|Vous avez|Você)\s+(ganado|perdido|earned|lost|gagné|perdu|ganhou|perdeu)\s+{_NUM_GRP}\s+kamas?\.?$"
)
_DROP_RE = re.compile(
    r"^(?:Has recogido|You have picked up|You've picked up|Vous avez ramassé|Você pegou)\s+(\d+)x\s+(.+?)\s*\.$"
)
_ITEM_LOST_RE = re.compile(
    r"^(?:Has perdido|You have lost|You've lost|Vous avez perdu|Você perdeu)\s+(\d+)x\s+(.+?)\s*\.$"
)
_PENDING_DROP_RE = re.compile(
    r"^(?:Tienes|You have|Vous avez|Você tem)\s+(\d+)\s+.*?(?:en espera|waiting|en attente|em espera)\s*:\s*(.+?)\.$"
)
_CHALLENGE_RE = re.compile(
    r"^(Se ha superado|No se ha superado|You have completed|You have failed|Le challenge|Você concluiu|Você fracassou)"
    r".*?(?:reto|challenge|desafio)\s+\"?(.+?)\"?(?:\s+(?:est réussi|a échoué))?\.?$"
)
_QUEST_RE = re.compile(
    r"^(?:Has completado con éxito la misión|You have completed the quest|Vous avez réussi la quête|Você concluiu a missão)\s+(.+?)\.$"
)
_RECYCLE_RE = re.compile(
    r"^(?:Has destruido|You have destroyed|Vous avez détruit|Você destruiu)\s+(\d+)\s+.*?(?:conseguido|recovered|récupéré|obteve)\s+(\d+)\s+"
)
_ACHIEVEMENT_RE = re.compile(r"! Achievement unlocked ! : (\d+)")

_TRADE_START_RE = re.compile(
    r"\[Trade\] Starting an exchange between (.+?) \(id=\d+\) and (.+?) \(id=\d+\)"
)
_TRADE_ADD_RE = re.compile(r"\[Trade\] Le joueur (.+?) ajoute (\d+)x(.+?) \(refId=\d+\)")
_TRADE_GIVE_RE = re.compile(r"\[Trade\] le joueur (.+?) donne : (.*)")
_TRADE_END_RE = re.compile(r"\[Trade\] Ending the exchange")

_CHAT_LINE_RE = re.compile(
    r" - \[(Privado|Private|Privé|Comercio|Trade|Commerce|Comércio"
    r"|Reclutamiento[^]]*|Recruitment[^]]*|Recrutement[^]]*|Recrutamento[^]]*"
    r"|Gremio|Guild|Guilde|Guilda|Grupo|Group|Groupe)\]\s+(.*)"
)
_PRIV_FROM_RE = re.compile(r'^FROM "([^"]+)"\s*:\s*(.*)$')
_PRIV_TO_RE = re.compile(r'^TO "([^"]+)"\s*:\s*(.*)$')
_PRIVATE_CHANNELS = {"Privado", "Private", "Privé"}
_FRIEND_JOIN_RE = re.compile(
    r"^(.+?)\s+(?:se ha unido a nuestro mundo|has (?:just )?joined (?:our|the) world"
    r"|vient de rejoindre notre monde|(?:acabou de entrar|entrou) no nosso mundo)\.?$",
    re.I,
)
_FRIEND_LEAVE_RE = re.compile(
    r"^(.+?)\s+(?:acaba de salir de nuestro mundo|has (?:just )?left (?:our|the) world"
    r"|vient de quitter notre monde|acabou de sair do nosso mundo)\.?$",
    re.I,
)
_CHAR_PREF_RE = re.compile(r"characterPreferences-([^\\/]+?)\.properties", re.I)
_PARTY_JOIN_RE = re.compile(
    r"^(.+?)\s+(?:se ha unido al grupo|has joined the group"
    r"|a rejoint le groupe|entrou no grupo)\.?$",
    re.I,
)
_ACHIEVEMENTS_DESER_RE = re.compile(
    r"D[eé]serialisation des achievements\s*:\s*size=\d+", re.I
)
_AP_MP_WP_RE = re.compile(
    r"^(.+?):\s*([+-]?\d+)\s+(PA|PM|PW|AP|MP|WP)(?:\s+m[aá]x\.?)?(?:\s*\(.*\))?$"
)
_STAT_MOD_RE = re.compile(
    r"^(.+?):\s*([+-]?\d+)(%?)\s+(?:de\s+)?"
    r"(daños infligidos|damage inflicted|dommages infligés|danos infligidos"
    r"|golpe crítico|critical hit|coup critique"
    r"|resistencia[^(\n]*|resistance[^(\n]*|résistance[^(\n]*|resistência[^(\n]*"
    r"|dominio[^(\n]*|mastery[^(\n]*|maîtrise[^(\n]*|domínio[^(\n]*"
    r"|esquiva|dodge|esquive|placaje|lock|tacle|bloqueio|alcance|range|portée)"
    r"(?:\s*\(.*\))?$",
    re.I,
)


def _normalize_stat_mod_key(raw_label: str) -> str:
    low = (raw_label or "").strip().lower()
    if "inflig" in low or "damage inflicted" in low:
        return "dmg_pct"
    if "crítico" in low or "critical" in low or "critique" in low:
        return "crit_pct"
    if "resist" in low or "résist" in low:
        return "heal_res" if ("cura" in low or "heal" in low or "soin" in low) else "res_elem"
    if "domini" in low or "mastery" in low or "maîtrise" in low or "domínio" in low:
        return "mastery"
    if "esquiv" in low or "dodge" in low:
        return "dodge"
    if "placaj" in low or "lock" in low or "tacle" in low or "bloqueio" in low:
        return "lock"
    if "alcanc" in low or "range" in low or "portée" in low:
        return "range"
    return ""
_PARRY_TOKENS = ("Anticipación", "Block", "Parade", "Parada")

_ELEM_RE = re.compile(
    r"^(fuego|fire|feu|fogo|agua|water|eau|água|tierra|earth|terre|terra|aire|air|ar|luz|light|lumière|stasis|neutral|neutre|neutro)\b",
    re.I,
)
_ELEM_NORM_MAP: dict[str, str] = {
    "fuego": "Fuego",
    "fire": "Fuego",
    "feu": "Fuego",
    "fogo": "Fuego",
    "agua": "Agua",
    "water": "Agua",
    "eau": "Agua",
    "água": "Agua",
    "tierra": "Tierra",
    "earth": "Tierra",
    "terre": "Tierra",
    "terra": "Tierra",
    "aire": "Aire",
    "air": "Aire",
    "ar": "Aire",
    "luz": "Luz",
    "light": "Luz",
    "lumière": "Luz",
    "stasis": "Stasis",
    "neutral": "Neutral",
    "neutre": "Neutral",
    "neutro": "Neutral",
}
_PAREN_RE = re.compile(r"\(([^)]+)\)")

_DISCONNECT_MARKERS = (
    "Unloading All !",
    "cleanUp() de la ProxyClientEntity",
    "Sending DisconnectionMessage to Servers",
)
_WORLD_ENTER_MARKER = "Loading chat file."


def _is_disconnect_line(line: str) -> bool:
    return any(tok in line for tok in _DISCONNECT_MARKERS[:2]) or (
        _DISCONNECT_MARKERS[2] in line and "{Dispatch}" not in line
    )
_GAME_STATE_REMOVE_RE = _STATE_REMOVE_RE
_BREED_NAME_TO_ID: dict[str, int] = {
    "Feca": 1,
    "Féca": 1,
    "Osamodas": 2,
    "Anutrof": 3,
    "Enutrof": 3,
    "Sram": 4,
    "Xelor": 5,
    "Xélor": 5,
    "Zurcarák": 6,
    "Ecaflip": 6,
    "Aniripsa": 7,
    "Eniripsa": 7,
    "Yopuka": 8,
    "Iop": 8,
    "Ocra": 9,
    "Cra": 9,
    "Crâ": 9,
    "Sadida": 10,
    "Sacrógrito": 11,
    "Sacrier": 11,
    "Sacrieur": 11,
    "Sacrier": 11,
    "Pandawa": 12,
    "Tymador": 13,
    "Rogue": 13,
    "Roublard": 13,
    "Ladino": 13,
    "Zobal": 14,
    "Masqueraider": 14,
    "Uginak": 15,
    "Ouginak": 15,
    "Steamer": 16,
    "Foggernaut": 16,
    "Selotrop": 18,
    "Eliotrope": 18,
    "Hipermago": 19,
    "Huppermage": 19,
    "Belíade": 20,
    "Bellaphone": 20,
    "Beléfone": 20,
}
_USER_ERR_RE = re.compile(
    r"User\s*:\s*(.+?)\s+(" + "|".join(_BREED_NAME_TO_ID.keys()) + r")\b"
)
_DEATH_PLAYER_RE = re.compile(
    r"\[DEATH\].*?pour le joueur\s+(.+?)\s+(" + "|".join(_BREED_NAME_TO_ID.keys()) + r")\b"
)


def _split_tagged_msg(line: str, tags: tuple[str, ...]) -> str | None:
    for tag in tags:
        if tag in line:
            return line.split(tag, 1)[1].strip()
    return None


def _normalize_element_tag(tag: str) -> str:
    head = tag.split(" - ")[0].strip().lower().split()[0]
    return _ELEM_NORM_MAP.get(head, tag.split(" - ")[0].strip().capitalize())


def wakfu_log_candidates() -> list[Path]:
    """Return possible Wakfu wakfu.log paths (Ankama Launcher 2 `zaap2` first, then legacy `zaap`)."""
    out: list[Path] = []
    appdata = os.environ.get("APPDATA", "")
    if appdata:
        zaap2 = Path(appdata) / "zaap2"
        if zaap2.is_dir():
            try:
                found = sorted(zaap2.glob("repositories/production/wakfu/**/wakfu.log"))
            except OSError:
                found = []
            out.extend(found)
            rel_logs = [
                "repositories/production/wakfu/main/windows/logs/logs/wakfu.log",
                "repositories/production/wakfu/windows/main/logs/logs/wakfu.log",
            ]
            out.extend(zaap2.joinpath(*rel.split("/")) for rel in rel_logs)
    out.append(Path(os.path.expandvars(r"%APPDATA%\zaap\gamesLogs\wakfu\logs\wakfu.log")))
    return out


def default_log_path() -> Path:
    """Return the freshest existing Wakfu log candidate, else the preferred path for the installed launcher."""
    cands = wakfu_log_candidates()
    best: Path | None = None
    best_mtime = -1.0
    for c in cands:
        try:
            if c.is_file():
                mt = c.stat().st_mtime
                if mt > best_mtime:
                    best, best_mtime = c, mt
        except OSError:
            continue
    if best is not None:
        return best
    return cands[0]


def parse_timestamp(line: str) -> float | None:
    """Parse log line timestamp as seconds since midnight."""
    m = _TS_RE.match(line)
    if not m:
        return None
    h, mn, s, ms = m.groups()
    return int(h) * 3600 + int(mn) * 60 + int(s) + int(ms) / 1000.0


def parse_clock(line: str) -> str:
    """Parse leading HH:MM clock string from a log line."""
    m = _TS_RE.match(line)
    return f"{m.group(1)}:{m.group(2)}" if m else ""


def _parse_int(raw: str) -> int:
    return int(re.sub(r"[\s.,\xa0\u202f]+", "", raw))


def _dominant_element(by_element: dict[str, int]) -> str:
    positive = [(k, v) for k, v in by_element.items() if v > 0]
    if not positive:
        return ""
    return max(positive, key=lambda kv: kv[1])[0]


@dataclass
class SpellStats:
    uses: int = 0
    crits: int = 0
    hits: int = 0
    damage: int = 0
    max_hit: int = 0
    by_element: dict[str, int] = field(default_factory=dict)

    def avg_damage(self) -> float:
        """Return average damage per cast (or per hit for procs)."""
        if self.uses > 0:
            return self.damage / self.uses
        if self.hits > 0:
            return self.damage / self.hits
        return 0.0

    def dominant_element(self) -> str:
        """Return element key with the highest damage for this spell."""
        return _dominant_element(self.by_element)


@dataclass
class TurnCast:
    """One individual spell cast (or DoT/proc tick) inside a turn."""

    spell: str
    damage: int = 0
    hits: int = 0
    is_crit: bool = False
    by_element: dict[str, int] = field(default_factory=dict)

    def dominant_element(self) -> str:
        return _dominant_element(self.by_element)


@dataclass
class TurnStats:
    number: int = 1
    damage_dealt: int = 0
    damage_taken: int = 0
    healing: int = 0
    armor: int = 0
    hits: int = 0
    casts: int = 0
    crits: int = 0
    best_hit: tuple[int, str, str] = (0, "", "")
    best_hit_element: str = ""
    spells: dict[str, SpellStats] = field(default_factory=dict)
    cast_list: list[TurnCast] = field(default_factory=list)
    by_element: dict[str, int] = field(default_factory=dict)
    damage_taken_by: dict[str, int] = field(default_factory=dict)
    deaths: list[str] = field(default_factory=list)
    failed_challenges: list[str] = field(default_factory=list)
    notable_states: list[str] = field(default_factory=list)

    def dominant_element(self) -> str:
        """Return element key with the highest damage in this turn."""
        return _dominant_element(self.by_element)

    def has_player_activity(self) -> bool:
        """Return True once the player acts or takes/mitigates combat effects."""
        return (
            self.casts > 0
            or self.damage_dealt > 0
            or self.healing > 0
            or self.armor > 0
        )


@dataclass
class ChatAlert:
    clock: str
    channel: str
    sender: str
    message: str
    reason: str


@dataclass
class ActiveState:
    target: str
    is_player: bool
    name: str
    level: int = 1
    is_aura: bool = False
    applied_turn: int = 1
    duration_mode: str = "auto"  # "auto" | "infinite" | "turns"
    max_turns: int | None = None
    remaining_turns: int | None = None
    last_clock: str = ""
    _alerted_level: int = 0
    _alerted_rem: int | None = None


@dataclass
class PartyMemberStats:
    name: str
    breed_id: int | None = None
    is_local_player: bool = False
    damage_dealt: int = 0
    damage_taken: int = 0
    healing_done: int = 0
    healing_received: int = 0
    armor: int = 0
    hits: int = 0
    casts: int = 0
    crits: int = 0
    ko: bool = False
    best_hit: tuple[int, str] = (0, "")
    by_element: dict[str, int] = field(default_factory=dict)

    def dominant_element(self) -> str:
        """Return element key with the highest damage for this ally."""
        return _dominant_element(self.by_element)


@dataclass
class FightStats:
    fight_id: str | None = None
    number: int = 0
    active: bool = True
    placement_phase: bool = True
    start_ts: float | None = None
    combat_start_ts: float | None = None
    combat_wall_start: float | None = None
    end_ts: float | None = None
    last_ts: float | None = None
    start_clock: str = ""
    wall_start: float = field(default_factory=time.monotonic)
    last_event_wall: float = field(default_factory=time.monotonic)
    zone_protectors: set[int] = field(default_factory=set)
    players: set[str] = field(default_factory=set)
    ally_breeds: dict[str, int] = field(default_factory=dict)
    party_members: dict[str, PartyMemberStats] = field(default_factory=dict)
    enemies: set[str] = field(default_factory=set)
    enemy_breeds: dict[str, int] = field(default_factory=dict)
    # shortcut: combat log lines omit fighter UIDs, so mirror PvP fights with both ally and enemy summons of the same name share one display name
    ally_summons: set[str] = field(default_factory=set)
    ally_summon_owners: dict[str, str] = field(default_factory=dict)
    _pending_summon_owner: dict[str, tuple[str, bool]] = field(default_factory=dict)
    enemy_ko_counts: dict[str, int] = field(default_factory=dict)
    enemy_damage_taken: dict[str, int] = field(default_factory=dict)
    enemy_damage_dealt: dict[str, int] = field(default_factory=dict)
    enemy_damage_by_actor: dict[str, dict[str, int]] = field(default_factory=dict)
    enemy_damage_by_spell: dict[str, dict[str, int]] = field(default_factory=dict)
    initial_enemy_uids: set[str] = field(default_factory=set)
    initial_enemy_names: list[str] = field(default_factory=list)
    remaining_initial_enemies: list[str] = field(default_factory=list)
    turns: int = 1
    current_turn: TurnStats = field(default_factory=lambda: TurnStats(number=1))
    turn_history: list[TurnStats] = field(default_factory=list)
    last_caster: str | None = None
    last_spell: str | None = None
    last_cast_crit: bool = False
    last_cast_ts: float | None = None
    turn_actor: str | None = None
    last_turn_actor: str | None = None
    local_turn_ends: int = 0
    last_turn_carry_s: int = 0
    damage_dealt: int = 0
    damage_taken: int = 0
    healing: int = 0
    armor: int = 0
    # shortcut: passive Wakfu logs do not emit timed shield expiry, so local_armor_pool tracks gained armor consumed by hits in this fight
    local_armor_pool: int = 0
    hits: int = 0
    casts: int = 0
    crits: int = 0
    enemy_parries: int = 0
    player_parries: int = 0
    kills: int = 0
    player_ko: bool = False
    ended_counted: bool = False
    best_hit: tuple[int, str, str] = (0, "", "")
    best_hit_element: str = ""
    spells: dict[str, SpellStats] = field(default_factory=dict)
    by_element: dict[str, int] = field(default_factory=dict)
    incoming_by_source: dict[str, SpellStats] = field(default_factory=dict)
    last_hits_taken: list[tuple[int, str, str, str]] = field(default_factory=list)
    xp: int = 0
    level_ups: int = 0
    is_rift: bool = False
    rift_waves: int = 0
    _mid_spawn_cluster_ts: float | None = None
    _mid_spawn_cluster_n: int = 0
    _mid_spawn_cluster_counted: bool = False
    kamas: int = 0
    challenges_won: int = 0
    challenges_total: int = 0
    challenge_names: list[tuple[str, bool]] = field(default_factory=list)
    quests_done: int = 0
    drops_count: int = 0
    drops: list[tuple[int, str]] = field(default_factory=list)
    drops_by_item: dict[str, int] = field(default_factory=dict)
    ap_removed: int = 0
    mp_removed: int = 0
    wp_removed: int = 0
    ap_gained: int = 0
    mp_gained: int = 0
    wp_gained: int = 0
    ap_lost: int = 0
    mp_lost: int = 0
    wp_lost: int = 0
    stat_mods_player: dict[str, int] = field(default_factory=dict)
    stat_mods_enemies: dict[str, int] = field(default_factory=dict)
    active_states: dict[tuple[str, str], ActiveState] = field(default_factory=dict)
    recent_expired_states: list[tuple[str, str, bool, str]] = field(default_factory=list)
    recorded_at: str = ""
    saved_duration_s: float | None = None
    build_tag: str = ""
    ranking_damage: dict[str, tuple[int, bool]] = field(default_factory=dict)
    ranking_best_crit: tuple[int, str, str, bool] = (0, "", "", False)
    ranking_best_hit: tuple[int, str, str, bool] = (0, "", "", False)
    ranking_best_heal: tuple[int, str, bool] = (0, "", False)
    ranking_best_armor: tuple[int, str, bool] = (0, "", False)

    def record_ranking(
        self,
        kind: str,
        actor: str,
        amount: int,
        spell: str = "",
        is_crit: bool = False,
        is_enemy: bool = False,
    ) -> None:
        """Track live per-combatant leaders & single-hit records (allies and monsters)."""
        amt = int(amount)
        who = (actor or "").strip()
        if amt <= 0 or not who:
            return
        if kind == "damage":
            prev_tot, prev_en = self.ranking_damage.get(who, (0, is_enemy))
            self.ranking_damage[who] = (prev_tot + amt, prev_en or is_enemy)
            if is_crit:
                if amt > self.ranking_best_crit[0]:
                    self.ranking_best_crit = (amt, who, spell, is_enemy)
            else:
                if amt > self.ranking_best_hit[0]:
                    self.ranking_best_hit = (amt, who, spell, is_enemy)
        elif kind == "heal":
            if amt > self.ranking_best_heal[0]:
                self.ranking_best_heal = (amt, who, is_enemy)
        elif kind == "armor":
            if amt > self.ranking_best_armor[0]:
                self.ranking_best_armor = (amt, who, is_enemy)

    def ranking_snapshot(self) -> dict[str, Any]:
        """Return compact live combat ranking snapshot including both allies and monsters."""
        top_dmg = sorted(
            ((name, tot, is_en) for name, (tot, is_en) in self.ranking_damage.items() if tot > 0),
            key=lambda x: (-x[1], x[0].lower()),
        )[:3]
        return {
            "turns": self.turns,
            "round_turn": self.local_turn_ends + 1,
            "top_damage": top_dmg,
            "best_crit": self.ranking_best_crit,
            "best_hit": self.ranking_best_hit,
            "best_heal": self.ranking_best_heal,
            "best_armor": self.ranking_best_armor,
        }

    def ally_podium(self, local_name: str = "") -> list[dict[str, Any]]:
        """Return all participating allies sorted by damage dealt descending (with fallback for older history)."""
        entries: list[dict[str, Any]] = []
        if self.party_members:
            for m in self.party_ranking():
                entries.append(
                    {
                        "name": m.name,
                        "damage": int(m.damage_dealt),
                        "healing": int(m.healing_done),
                        "armor": int(m.armor),
                        "best_hit": int(m.best_hit[0]) if m.best_hit else 0,
                        "is_local": bool(m.is_local_player or (local_name and m.name == local_name)),
                        "breed_id": m.breed_id,
                    }
                )
        elif self.ranking_damage:
            for nm, (tot, is_en) in self.ranking_damage.items():
                if not is_en and tot > 0:
                    entries.append(
                        {
                            "name": nm,
                            "damage": int(tot),
                            "healing": 0,
                            "armor": 0,
                            "best_hit": 0,
                            "is_local": bool(local_name and nm == local_name),
                            "breed_id": self.ally_breeds.get(nm),
                        }
                    )
            entries.sort(key=lambda e: (-e["damage"], e["name"].lower()))
        elif self.damage_dealt > 0 or self.healing > 0 or self.armor > 0:
            nm = local_name or (sorted(self.players)[0] if self.players else "")
            if nm:
                entries.append(
                    {
                        "name": nm,
                        "damage": int(self.damage_dealt),
                        "healing": int(self.healing),
                        "armor": int(self.armor),
                        "best_hit": int(self.best_hit[0]) if self.best_hit else 0,
                        "is_local": True,
                        "breed_id": self.ally_breeds.get(nm),
                    }
                )
        total_dmg = sum(e["damage"] for e in entries)
        for e in entries:
            e["share_pct"] = (e["damage"] * 100.0 / total_dmg) if total_dmg > 0 else 0.0
        return entries

    def recorded_date_str(self) -> str:
        """Return YYYY-MM-DD local date when recorded_at is set, else empty string."""
        raw = (self.recorded_at or "").strip()
        if len(raw) >= 10 and raw[4] == "-" and raw[7] == "-":
            return raw[:10]
        return ""

    @property
    def by_spell(self) -> dict[str, int]:
        """Return mapping of spell name to total damage dealt."""
        return {k: v.damage for k, v in self.spells.items() if v.damage > 0}

    @property
    def display_turn(self) -> TurnStats:
        """Return current turn if active with player input, else last completed turn."""
        if self.current_turn.has_player_activity() or not self.turn_history:
            return self.current_turn
        return self.turn_history[-1]

    def mark_combat_started(self, ts: float | None) -> bool:
        """Transition out of placement phase and anchor the post-placement combat timer."""
        if not self.placement_phase:
            return False
        self.placement_phase = False
        self.combat_start_ts = ts
        now = time.monotonic()
        self.combat_wall_start = now
        self.last_event_wall = now
        return True

    def combat_duration(self, live_wall: float | None = None) -> float:
        """Return post-placement combat duration in seconds (0.0 during placement)."""
        if self.placement_phase:
            return 0.0
        if (not self.active) and self.saved_duration_s is not None:
            base_ts = self.combat_start_ts if self.combat_start_ts is not None else self.start_ts
            if self.end_ts is None or base_ts is None:
                return max(1.0, float(self.saved_duration_s))
        base_ts = self.combat_start_ts if self.combat_start_ts is not None else self.start_ts
        if self.end_ts is not None and base_ts is not None:
            return max(1.0, (self.end_ts - base_ts) % 86400)
        log_elapsed = (
            (self.last_ts - base_ts) % 86400
            if (base_ts is not None and self.last_ts is not None)
            else 0.0
        )
        if live_wall is not None:
            idle_elapsed = max(0.0, live_wall - self.last_event_wall)
            return max(0.0, log_elapsed + idle_elapsed)
        return max(1.0, log_elapsed)

    def duration(self, live_wall: float | None = None) -> float:
        """Return fight duration in seconds after placement phase."""
        return self.combat_duration(live_wall)

    def dps(self, live_wall: float | None = None) -> float:
        """Return post-placement damage per second for this fight."""
        return self.damage_dealt / max(1.0, self.duration(live_wall))

    def top_spell(self) -> tuple[str, int] | None:
        """Return (spell_name, total_damage) for the highest-damage spell."""
        dmg_spells = [(k, v.damage) for k, v in self.spells.items() if v.damage > 0]
        if not dmg_spells:
            return None
        return max(dmg_spells, key=lambda kv: kv[1])

    def dominant_element(self) -> str:
        """Return element key with the highest damage in this fight."""
        return _dominant_element(self.by_element)

    def enemy_summary(self) -> str:
        """Return concise summary of enemies encountered in this fight."""
        names = self.initial_enemy_names or sorted(self.enemies)
        if not names:
            return "Combate"
        counts = Counter(names)
        items = list(counts.items())
        if len(items) == 1:
            name, cnt = items[0]
            return f"{name} x{cnt}" if cnt > 1 else name
        if len(items) == 2:
            return ", ".join(f"{n} x{c}" if c > 1 else n for n, c in items)
        first_n, first_c = items[0]
        head = f"{first_n} x{first_c}" if first_c > 1 else first_n
        extra = sum(c for _, c in items[1:])
        return f"{head} +{extra}"

    def enemy_roster(self) -> list[tuple[str, int | None, int, int]]:
        """Return (name, breed_id, total_count, ko_count) for fight enemies."""
        names = self.initial_enemy_names or sorted(self.enemies)
        if not names:
            return []
        counts = Counter(names)
        return [
            (name, self.enemy_breeds.get(name), cnt, self.enemy_ko_counts.get(name, 0))
            for name, cnt in counts.items()
        ]

    def primary_enemy(self) -> tuple[str, int | None]:
        """Return the featured/boss enemy (name, breed_id) for portraits & cards."""
        roster = self.enemy_roster()
        if not roster:
            return ("Combate", None)
        if len(roster) > 1:
            for name, bid, cnt, _ko in roster:
                if cnt == 1:
                    return (name, bid)
        return (roster[0][0], roster[0][1])

    def split_key(self) -> str:
        """Return canonical record/split key for this fight, or empty string."""
        if not self.initial_enemy_names and not self.enemies:
            return ""
        return f"fight:{self.enemy_summary()}"

    def local_player_breed_id(self) -> int | None:
        """Return the local player's breed ID when known from party stats."""
        for m in self.party_members.values():
            if m.is_local_player and m.breed_id is not None:
                return int(m.breed_id)
        return None

    def party_ranking(self) -> list[PartyMemberStats]:
        """Return allies sorted by damage dealt descending (then healing done)."""
        return sorted(
            self.party_members.values(),
            key=lambda m: (m.damage_dealt, m.healing_done, 1 if m.is_local_player else 0),
            reverse=True,
        )

    def recent_damage_taken(self, name: str, turns_back: int = 2) -> int:
        """Damage received by a player-side combatant over the last N turns."""
        src = list(self.turn_history[-max(1, turns_back) :]) + [self.current_turn]
        return sum(t.damage_taken_by.get(name, 0) for t in src)

    @staticmethod
    def _state_sort_key(st: ActiveState) -> tuple[int, int, str, str]:
        if st.duration_mode == "turns" and st.remaining_turns is not None:
            return (0, st.remaining_turns, st.name.lower(), st.target.lower())
        if st.duration_mode == "auto":
            return (1, -st.level, st.name.lower(), st.target.lower())
        return (2, -st.level, st.name.lower(), st.target.lower())

    def player_states(self) -> list[ActiveState]:
        """Return sorted active states currently affecting the player."""
        return sorted(
            (st for st in self.active_states.values() if st.is_player),
            key=self._state_sort_key,
        )

    def enemy_states(self) -> list[ActiveState]:
        """Return sorted active states currently affecting enemies."""
        return sorted(
            (st for st in self.active_states.values() if not st.is_player),
            key=self._state_sort_key,
        )

    def enemy_breakdown(self, enemy_name: str) -> dict[str, Any]:
        """Return damage breakdown dealt to a specific enemy by actor and by spell."""
        total = int(self.enemy_damage_taken.get(enemy_name, 0))
        by_actor = sorted(
            (self.enemy_damage_by_actor.get(enemy_name) or {}).items(),
            key=lambda kv: (-kv[1], kv[0].lower()),
        )
        by_spell = sorted(
            (self.enemy_damage_by_spell.get(enemy_name) or {}).items(),
            key=lambda kv: (-kv[1], kv[0].lower()),
        )
        return {
            "enemy": enemy_name,
            "breed_id": self.enemy_breeds.get(enemy_name),
            "total_damage": total,
            "by_actor": by_actor,
            "by_spell": by_spell,
        }

    def build_timeline(self) -> list[dict[str, Any]]:
        """Return chronological per-turn timeline rows for replay and review."""
        turns = list(self.turn_history)
        if (
            self.current_turn not in turns
            and (
                self.current_turn.has_player_activity()
                or self.current_turn.damage_taken > 0
                or self.current_turn.deaths
                or self.current_turn.failed_challenges
                or self.current_turn.notable_states
                or not turns
            )
        ):
            turns.append(self.current_turn)
        rows: list[dict[str, Any]] = []
        for t in turns:
            top_spells = sorted(
                ((sn, sp.damage, sp.uses, sp.crits) for sn, sp in t.spells.items()),
                key=lambda x: (-x[1], -x[2], x[0].lower()),
            )[:4]
            rows.append(
                {
                    "turn": t.number,
                    "damage_dealt": t.damage_dealt,
                    "damage_taken": t.damage_taken,
                    "healing": t.healing,
                    "armor": t.armor,
                    "casts": t.casts,
                    "crits": t.crits,
                    "best_hit": t.best_hit,
                    "top_spells": top_spells,
                    "deaths": list(t.deaths),
                    "failed_challenges": list(t.failed_challenges),
                    "notable_states": list(t.notable_states),
                }
            )
        return rows


@dataclass
class SessionStats:
    start_wall: float = field(default_factory=time.monotonic)
    fights: int = 0
    wins: int = 0
    defeats: int = 0
    total_damage: int = 0
    total_damage_taken: int = 0
    total_healing: int = 0
    total_armor: int = 0
    total_casts: int = 0
    total_crits: int = 0
    total_hits: int = 0
    total_enemy_parries: int = 0
    total_player_parries: int = 0
    total_turns: int = 0
    total_fight_duration: float = 0.0
    kills: int = 0
    xp: int = 0
    xp_this_level: int = 0
    xp_to_next_level: int | None = None
    last_xp_source: str = ""
    level_ups: int = 0
    kamas: int = 0
    challenges_won: int = 0
    challenges_total: int = 0
    quests_done: int = 0
    drops_count: int = 0
    recent_drops: list[tuple[int, str]] = field(default_factory=list)
    drops_by_item: dict[str, int] = field(default_factory=dict)
    lost_by_item: dict[str, int] = field(default_factory=dict)
    party_damage: dict[str, int] = field(default_factory=dict)
    party_healing: dict[str, int] = field(default_factory=dict)
    party_breeds: dict[str, int] = field(default_factory=dict)
    recycled_items: int = 0
    recycled_resources: int = 0
    achievements: list[str] = field(default_factory=list)
    trades: list[dict[str, Any]] = field(default_factory=list)
    best_hit: tuple[int, str, str] = (0, "", "")
    best_hit_element: str = ""
    spells: dict[str, SpellStats] = field(default_factory=dict)
    by_element: dict[str, int] = field(default_factory=dict)

    def xp_per_hour(self, now_wall: float | None = None) -> float:
        """Return session XP gained per hour."""
        now = time.monotonic() if now_wall is None else now_wall
        elapsed = max(1.0, now - self.start_wall)
        return (self.xp * 3600.0) / elapsed

    def kamas_per_hour(self, now_wall: float | None = None) -> float:
        """Return net session kamas gained per hour."""
        now = time.monotonic() if now_wall is None else now_wall
        elapsed = max(1.0, now - self.start_wall)
        return (self.kamas * 3600.0) / elapsed

    def avg_dps(self) -> float:
        """Return cumulative combat DPS across completed fights."""
        if self.total_fight_duration <= 0:
            return 0.0
        return self.total_damage / max(1.0, self.total_fight_duration)

    def dominant_element(self) -> str:
        """Return element key with the highest damage across the session."""
        return _dominant_element(self.by_element)


@dataclass
class CharacterProfile:
    name: str
    breed_id: int | None = None
    sex: int = 0
    sex_detected: bool = False
    session: SessionStats = field(default_factory=SessionStats)
    fight_history: list[FightStats] = field(default_factory=list)
    last_fight: FightStats | None = None


@dataclass
class GlobalSessionSummary:
    duration_s: float
    characters_count: int
    fights: int
    wins: int
    defeats: int
    kills: int
    kamas: int
    kamas_per_hour: float
    challenges_won: int
    challenges_total: int
    quests_done: int
    drops_count: int
    drops_by_item: dict[str, int]
    recycled_items: int
    recycled_resources: int
    achievements: list[str]
    trades: list[dict[str, Any]]
    total_fight_duration: float
    per_character: list[dict[str, Any]]


class WakfuState:
    """In-memory state derived solely from read-only Wakfu log lines."""

    _MAX_HISTORY = 500
    _MAX_ALERTS = 30
    _MAX_TRADES = 20

    def __init__(self) -> None:
        self.session_start_wall: float = time.monotonic()
        self._active_profile: CharacterProfile = CharacterProfile(name="")
        self.characters: dict[str, CharacterProfile] = {}
        self.player_name: str | None = None
        self.player_breed: int | None = None
        self.player_sex: int = 0
        self.player_sex_detected: bool = False
        self._recent_gfx_by_breed: dict[int, int] = {}
        self.owned_characters: set[str] = set()
        self._owned_characters_lower: set[str] = set()
        self._recent_party_joins: list[tuple[float, str]] = []
        self.in_fight: bool = False
        self.current_fight: FightStats | None = None
        self.last_fight: FightStats | None = None
        self.fight_history: list[FightStats] = self._active_profile.fight_history
        self.session: SessionStats = self._active_profile.session
        self.awaiting_character: bool = False
        self.character_switch_seq: int = 0
        self.current_protectors: set[int] = set()
        self.last_left_world: int | None = None
        self.zone_seq: int = 0
        self.version: int = 0

        self.alert_keywords: list[str] = []
        self.alert_excludes: list[str] = []
        self.alert_channels: list[str] = []
        self.alert_cooldown_s: float = 30.0
        self.muted_alert_senders: set[str] = set()
        self._alert_last_wall: dict[tuple[str, str], float] = {}
        self.alert_on_private: bool = True
        self.friend_watchlist: list[str] = []
        self.chat_alerts: list[ChatAlert] = []
        self.alert_seq: int = 0
        self.private_threads: dict[str, list[tuple[str, str, str]]] = {}
        self.private_seq: int = 0
        self.friend_presence: dict[str, tuple[str, str, str]] = {}
        self.friend_seq: int = 0
        self._active_trade: dict[str, Any] | None = None

        self.state_rules: dict[str, dict[str, Any]] = {}
        self.state_rules_version: int = 0
        self.state_expire_seq: int = 0
        self.last_expired_state: tuple[str, str, bool] | None = None
        self.state_alert_seq: int = 0
        self.last_state_alert: dict[str, Any] | None = None
        self.combat_events: list[dict[str, Any]] = []
        self.combat_event_seq: int = 0
        self.floating_deltas: deque[dict[str, Any]] = deque(maxlen=64)
        self.floating_delta_seq: int = 0
        self.xp_gain_seq: int = 0
        self.last_xp_event: dict[str, Any] | None = None
        self.active_build_tag: str = ""

    def _emit_floating_delta(
        self, kind: str, amount: int, bootstrap: bool = False, **extra: Any
    ) -> None:
        """Record an ephemeral local-player hit/heal/armor event for the HUD & vignette overlays."""
        if bootstrap or self.awaiting_character or amount <= 0:
            return
        self.floating_delta_seq += 1
        ev: dict[str, Any] = {
            "seq": self.floating_delta_seq,
            "kind": kind,
            "amount": int(amount),
            "wall": time.monotonic(),
        }
        if extra:
            ev.update(extra)
        self.floating_deltas.append(ev)

    def _emit_combat_event(
        self, kind: str, bootstrap: bool = False, **payload: Any
    ) -> None:
        """Append a passive live combat event for optional commentators/tickers."""
        if bootstrap or self.awaiting_character:
            return
        self.combat_event_seq += 1
        ev: dict[str, Any] = {
            "seq": self.combat_event_seq,
            "kind": kind,
            "wall": time.monotonic(),
        }
        ev.update(payload)
        self.combat_events.append(ev)
        if len(self.combat_events) > 96:
            del self.combat_events[:-96]

    def _mark_fight_started_and_emit(
        self, fight: FightStats, ts: float | None, bootstrap: bool = False
    ) -> bool:
        """Leave placement phase and emit a single fight_start event with roster info."""
        was_placement = fight.placement_phase
        started = fight.mark_combat_started(ts)
        if was_placement and started:
            primary_enemy, _ = fight.primary_enemy()
            self._emit_combat_event(
                "fight_start",
                bootstrap=bootstrap,
                enemy=primary_enemy or "",
                enemy_count=max(len(fight.initial_enemy_names), len(fight.enemies)),
                allies_count=len(fight.players),
            )
        return started

    def configure_alerts(
        self,
        keywords: list[str],
        on_private: bool,
        friend_watchlist: list[str] | None = None,
        excludes: list[str] | None = None,
        channels: list[str] | None = None,
        cooldown_s: float | None = None,
        muted_senders: list[str] | set[str] | None = None,
    ) -> None:
        """Update passive chat alert keywords, exclusions, channel filters, cooldown, and watched friends."""
        self.alert_keywords = [str(k).strip().lower() for k in keywords if str(k).strip()]
        self.alert_on_private = bool(on_private)
        if friend_watchlist is not None:
            self.friend_watchlist = [
                str(f).strip().lower() for f in friend_watchlist if str(f).strip()
            ]
        if excludes is not None:
            self.alert_excludes = [str(x).strip().lower() for x in excludes if str(x).strip()]
        if channels is not None:
            self.alert_channels = [str(c).strip().lower() for c in channels if str(c).strip()]
        if cooldown_s is not None:
            self.alert_cooldown_s = max(0.0, float(cooldown_s))
        if muted_senders is not None:
            self.muted_alert_senders = {
                str(m).strip().lower() for m in muted_senders if str(m).strip()
            }

    def load_known_friends(self, known: dict[str, Any] | None) -> None:
        """Restore persisted friends into friend_presence as offline until seen online."""
        if not isinstance(known, dict):
            return
        added = False
        for nm, info in known.items():
            clean = str(nm or "").strip()
            if not clean or clean in self.friend_presence:
                continue
            if isinstance(info, dict):
                last_seen = str(info.get("last_seen", "") or "")
                meta = str(info.get("meta", "") or "")
            else:
                last_seen, meta = "", ""
            self.friend_presence[clean] = ("offline", last_seen, meta)
            added = True
        if added:
            self.friend_seq += 1

    def push_custom_alert(self, channel: str, sender: str, message: str, reason: str, clock: str = "") -> None:
        """Insert a non-chat alert (e.g., rare drop or farm goal reached) into chat_alerts."""
        if not clock:
            clock = time.strftime("%H:%M")
        self.chat_alerts.insert(
            0,
            ChatAlert(
                clock=clock,
                channel=channel,
                sender=sender,
                message=message,
                reason=reason,
            ),
        )
        del self.chat_alerts[self._MAX_ALERTS :]
        self.alert_seq += 1
        self.version += 1

    def _match_alert_keyword(self, haystack: str) -> str | None:
        """Match alert keywords (supporting '+' AND terms) while respecting alert_excludes."""
        if not self.alert_keywords:
            return None
        if self.alert_excludes and any(ex in haystack for ex in self.alert_excludes):
            return None
        for kw in self.alert_keywords:
            if "+" in kw:
                terms = [t.strip() for t in kw.split("+") if t.strip()]
                if terms and all(t in haystack for t in terms):
                    return kw
            elif kw in haystack:
                return kw
        return None

    def _apply_rule_to_state(self, st: ActiveState, reset_remaining: bool = False) -> None:
        rule = self.state_rules.get(st.name.lower())
        mode = str(rule.get("mode", "auto")) if isinstance(rule, dict) else "auto"
        if mode == "infinite":
            st.duration_mode = "infinite"
            st.max_turns = None
            st.remaining_turns = None
        elif mode == "turns":
            raw_turns = rule.get("turns", 2) if isinstance(rule, dict) else 2
            turns = max(1, min(30, int(raw_turns)))
            old_mode = st.duration_mode
            old_max = st.max_turns
            st.duration_mode = "turns"
            st.max_turns = turns
            if reset_remaining or old_mode != "turns" or old_max != turns or st.remaining_turns is None:
                st.remaining_turns = turns
        else:
            st.duration_mode = "auto"
            st.max_turns = None
            st.remaining_turns = None

    def configure_state_rules(self, rules: dict[str, Any]) -> None:
        """Update per-state duration/infinite overrides and refresh live states."""
        clean: dict[str, dict[str, Any]] = {}
        if isinstance(rules, dict):
            for k, v in rules.items():
                key = str(k).strip().lower()
                if not key or not isinstance(v, dict):
                    continue
                mode = str(v.get("mode", "auto"))
                if mode not in {"auto", "infinite", "turns"}:
                    mode = "auto"
                entry: dict[str, Any] = {"mode": mode}
                if mode == "turns":
                    entry["turns"] = max(1, min(30, int(v.get("turns", 2))))
                al_lvl = max(0, min(9999, int(v.get("alert_level", 0) or 0)))
                al_rem = max(0, min(30, int(v.get("alert_remaining", 0) or 0)))
                if al_lvl > 0:
                    entry["alert_level"] = al_lvl
                if al_rem > 0:
                    entry["alert_remaining"] = al_rem
                if al_lvl > 0 or al_rem > 0:
                    entry["alert_flash"] = bool(v.get("alert_flash", True))
                clean[key] = entry
        self.state_rules = clean
        if self.current_fight is not None:
            for st in self.current_fight.active_states.values():
                self._apply_rule_to_state(st, reset_remaining=False)
        self.state_rules_version += 1
        self.version += 1

    def _check_state_alert(
        self, fight: FightStats, st: ActiveState, bootstrap: bool = False
    ) -> None:
        """Fire custom alert when a watched state hits its configured level or remaining-turn threshold."""
        rule = self.state_rules.get(st.name.lower())
        if not isinstance(rule, dict):
            return
        al_lvl = int(rule.get("alert_level", 0) or 0)
        al_rem = int(rule.get("alert_remaining", 0) or 0)
        al_flash = bool(rule.get("alert_flash", True))
        fired_reason = ""
        if al_lvl > 0 and st.level >= al_lvl and st.level > st._alerted_level:
            st._alerted_level = st.level
            fired_reason = "level"
        elif (
            al_rem > 0
            and st.duration_mode == "turns"
            and st.remaining_turns is not None
            and 0 < st.remaining_turns <= al_rem
            and st._alerted_rem != st.remaining_turns
        ):
            st._alerted_rem = st.remaining_turns
            fired_reason = "remaining"
        if not fired_reason:
            return
        note_tag = (
            f"{st.name} (Niv. {st.level})"
            if fired_reason == "level"
            else f"{st.name} ({st.remaining_turns}t)"
        )
        cur_t = fight.current_turn
        if cur_t is not None and note_tag not in cur_t.notable_states:
            cur_t.notable_states.append(note_tag)
        if bootstrap:
            return
        self.state_alert_seq += 1
        self.last_state_alert = {
            "seq": self.state_alert_seq,
            "state": st.name,
            "target": st.target,
            "is_player": st.is_player,
            "level": st.level,
            "remaining_turns": st.remaining_turns,
            "reason": fired_reason,
            "flash": al_flash,
        }

    def _record_state_expired(
        self,
        fight: FightStats,
        target: str,
        name: str,
        is_player: bool,
        clock: str,
        bootstrap: bool = False,
    ) -> None:
        rule = self.state_rules.get(name.strip().lower())
        if isinstance(rule, dict) and rule.get("mode") == "infinite":
            return
        fight.recent_expired_states.insert(0, (target, name, is_player, clock))
        del fight.recent_expired_states[8:]
        self.last_expired_state = (target, name, is_player)
        if not bootstrap:
            self.state_expire_seq += 1

    def _record_gfx(self, gfx_id: int) -> bool:
        if 10 <= gfx_id <= 300:
            self._recent_gfx_by_breed[gfx_id // 10] = gfx_id % 10
        if self.player_breed is not None and gfx_id in (
            self.player_breed * 10,
            self.player_breed * 10 + 1,
        ):
            new_sex = gfx_id % 10
            changed = (new_sex != self.player_sex) or (not self.player_sex_detected)
            self.player_sex = new_sex
            self.player_sex_detected = True
            self._active_profile.sex = new_sex
            self._active_profile.sex_detected = True
            return changed
        return False

    @property
    def active_or_last_fight(self) -> FightStats | None:
        """Return the active fight, or the most recently finished fight."""
        return self.current_fight if self.in_fight else self.last_fight

    def _sync_active_profile_fields(self) -> None:
        prof = self._active_profile
        prof.breed_id = self.player_breed
        prof.sex = self.player_sex
        prof.sex_detected = self.player_sex_detected
        prof.last_fight = self.last_fight

    def character_names(self) -> list[str]:
        """Return ordered list of character names seen in this session."""
        return list(self.characters.keys())

    def switch_character(
        self,
        name: str,
        breed_id: int | None = None,
        reset_existing: bool = False,
        keep_active_fight: bool = False,
    ) -> bool:
        """Bind or switch the active CharacterProfile without losing other characters' history."""
        clean = (name or "").strip()
        if not clean:
            return False
        self.register_owned_character(clean)

        if self.player_name is None and not self.characters:
            prof = self._active_profile
            prof.name = clean
            if breed_id is not None:
                prof.breed_id = breed_id
                self.player_breed = breed_id
            self.characters[clean] = prof
            self.player_name = clean
            self.awaiting_character = False
            self.version += 1
            return False

        if clean == self.player_name and not reset_existing:
            self._active_profile.name = clean
            self.characters.setdefault(clean, self._active_profile)
            if breed_id is not None and self.player_breed != breed_id:
                self.player_breed = breed_id
                self._active_profile.breed_id = breed_id
                self.version += 1
            if self.awaiting_character:
                self.awaiting_character = False
                self.version += 1
            return False

        self._sync_active_profile_fields()
        if clean in self.characters and not reset_existing:
            prof = self.characters[clean]
            if breed_id is not None:
                prof.breed_id = breed_id
        else:
            prof = CharacterProfile(name=clean, breed_id=breed_id)
            self.characters[clean] = prof

        self._active_profile = prof
        self.player_name = prof.name
        self.player_breed = prof.breed_id
        self.player_sex = prof.sex
        self.player_sex_detected = prof.sex_detected
        self.session = prof.session
        self.fight_history = prof.fight_history
        self.last_fight = prof.last_fight
        if not keep_active_fight:
            self.current_fight = None
            self.in_fight = False
        self.awaiting_character = False
        self.character_switch_seq += 1
        self.version += 1
        return True

    def global_session_summary(self, now_wall: float | None = None) -> GlobalSessionSummary:
        """Return multi-character session rollup keeping per-character XP separated."""
        now = time.monotonic() if now_wall is None else now_wall
        self._sync_active_profile_fields()
        profiles = list(self.characters.values()) or [self._active_profile]

        elapsed = max(1.0, now - self.session_start_wall)
        drops_agg: dict[str, int] = {}
        ach_all: list[str] = []
        trades_all: list[dict[str, Any]] = []
        per_char: list[dict[str, Any]] = []

        fights = wins = defeats = kills = kamas = cw = ct = qd = drops = r_it = r_res = 0
        total_f_dur = 0.0

        for prof in profiles:
            ses = prof.session
            fights += ses.fights
            wins += ses.wins
            defeats += ses.defeats
            kills += ses.kills
            kamas += ses.kamas
            cw += ses.challenges_won
            ct += ses.challenges_total
            qd += ses.quests_done
            drops += ses.drops_count
            r_it += ses.recycled_items
            r_res += ses.recycled_resources
            total_f_dur += ses.total_fight_duration
            for item_nm, qty in ses.drops_by_item.items():
                drops_agg[item_nm] = drops_agg.get(item_nm, 0) + qty
            ach_all.extend(ses.achievements)
            trades_all.extend(ses.trades)
            if prof.name or ses.fights > 0 or ses.xp > 0 or ses.drops_count > 0 or ses.kamas != 0:
                per_char.append(
                    {
                        "name": prof.name or "Sin detectar",
                        "breed_id": prof.breed_id,
                        "fights": ses.fights,
                        "wins": ses.wins,
                        "defeats": ses.defeats,
                        "damage": ses.total_damage,
                        "avg_dps": ses.avg_dps(),
                        "xp": ses.xp,
                        "xp_per_hour": ses.xp_per_hour(now),
                        "kamas": ses.kamas,
                        "drops_count": ses.drops_count,
                        "is_active": prof is self._active_profile,
                    }
                )

        return GlobalSessionSummary(
            duration_s=elapsed,
            characters_count=len(per_char),
            fights=fights,
            wins=wins,
            defeats=defeats,
            kills=kills,
            kamas=kamas,
            kamas_per_hour=(kamas * 3600.0) / elapsed,
            challenges_won=cw,
            challenges_total=ct,
            quests_done=qd,
            drops_count=drops,
            drops_by_item=drops_agg,
            recycled_items=r_it,
            recycled_resources=r_res,
            achievements=ach_all,
            trades=trades_all[: self._MAX_TRADES],
            total_fight_duration=total_f_dur,
            per_character=per_char,
        )

    def reset_session(self, scope: str = "character", clear_history: bool = True) -> None:
        """Reset active character stats or the multi-character session, optionally keeping history."""
        if scope == "all":
            self.session_start_wall = time.monotonic()
            if clear_history:
                self.characters.clear()
                cur_name = self.player_name or ""
                fresh = CharacterProfile(
                    name=cur_name,
                    breed_id=self.player_breed,
                    sex=self.player_sex,
                    sex_detected=self.player_sex_detected,
                )
                if cur_name:
                    self.characters[cur_name] = fresh
                self._active_profile = fresh
                self.session = fresh.session
                self.fight_history = fresh.fight_history
                self.last_fight = None
            else:
                for prof in list(self.characters.values()):
                    prof.session = SessionStats()
                    prof.last_fight = None
                self._active_profile.session = SessionStats()
                self._active_profile.last_fight = None
                self.session = self._active_profile.session
                self.last_fight = None
            self.version += 1
            return

        fresh_ses = SessionStats()
        self._active_profile.session = fresh_ses
        self._active_profile.last_fight = None
        if clear_history:
            self._active_profile.fight_history.clear()
        self.session = fresh_ses
        self.fight_history = self._active_profile.fight_history
        self.last_fight = None
        self.version += 1

    def _history_profiles(self, scope: str = "character") -> list[CharacterProfile]:
        if scope == "all":
            profs = list(self.characters.values())
            if self._active_profile not in profs:
                profs.append(self._active_profile)
            return profs
        return [self._active_profile]

    def level_up_eta(
        self,
        now_wall: float,
        recent_xp_hint: int = 0,
        xp_source_hint: str = "",
    ) -> dict[str, Any]:
        """Compute fights & minutes to next level, separating normal combats from Dimensional Rifts."""
        ses = self.session
        xp_next = ses.xp_to_next_level

        normal_fights = [f for f in self.fight_history if f.xp > 0 and not f.is_rift][-5:]
        rift_fights = [f for f in self.fight_history if f.xp > 0 and f.is_rift][-3:]
        cur = self.current_fight
        if cur is not None and cur.xp > 0 and cur not in self.fight_history:
            if cur.is_rift:
                rift_fights = (rift_fights + [cur])[-3:]
            else:
                normal_fights = (normal_fights + [cur])[-5:]

        def _bucket_stats(
            bucket: list[FightStats], hint_xp: int = 0
        ) -> tuple[float, int | None, int | None]:
            if bucket:
                avg_x = sum(f.xp for f in bucket) / len(bucket)
                durs = [f.duration(now_wall if f.active else None) for f in bucket]
                avg_dur_s = sum(d for d in durs if d > 0) / max(1, sum(1 for d in durs if d > 0))
            elif hint_xp > 0:
                avg_x = float(hint_xp)
                avg_dur_s = (
                    (ses.total_fight_duration / ses.fights)
                    if (ses.total_fight_duration > 0 and ses.fights > 0)
                    else 0.0
                )
            else:
                avg_x = 0.0
                avg_dur_s = 0.0
            f_left: int | None = None
            m_left: int | None = None
            if xp_next is not None and xp_next > 0 and avg_x > 0:
                f_left = max(1, int((xp_next + avg_x - 1) // avg_x))
                if avg_dur_s > 0:
                    m_left = max(1, int(round((f_left * avg_dur_s) / 60.0)))
            return (avg_x, f_left, m_left)

        src = (xp_source_hint or ses.last_xp_source or "").strip().lower()
        normal_hint = recent_xp_hint if (recent_xp_hint > 0 and src not in ("rift", "quest")) else 0
        rift_hint = recent_xp_hint if (recent_xp_hint > 0 and src == "rift") else 0
        normal_avg, normal_left, normal_mins = _bucket_stats(normal_fights, hint_xp=normal_hint)
        rift_avg, rifts_left, rift_mins = _bucket_stats(rift_fights, hint_xp=rift_hint)

        # Fallback to legacy session avg only when no per-fight history exists and source wasn't quest/rift
        if normal_avg <= 0 and rift_avg <= 0 and src != "quest" and ses.xp > 0 and ses.fights > 0:
            normal_avg = ses.xp / max(1, ses.fights)
            if xp_next is not None and xp_next > 0:
                normal_left = max(1, int((xp_next + normal_avg - 1) // normal_avg))
                if ses.total_fight_duration > 0:
                    normal_mins = max(
                        1, int(round((normal_left * (ses.total_fight_duration / ses.fights)) / 60.0))
                    )

        xph = ses.xp_per_hour(now_wall)
        if normal_left is not None and normal_mins is None and xph > 0 and not rift_fights:
            normal_mins = max(1, int(round((xp_next / xph) * 60.0)))  # type: ignore[operator]

        use_rift = (src == "rift" and rift_avg > 0) or (normal_avg <= 0 and rift_avg > 0)
        mode = "rift" if use_rift else "normal"
        avg_xp = rift_avg if use_rift else normal_avg
        fights_left = rifts_left if use_rift else normal_left
        mins_left = rift_mins if use_rift else normal_mins

        progress_pct = 0
        if xp_next is not None and xp_next > 0 and ses.xp_this_level > 0:
            progress_pct = min(
                99, max(2, int(round((ses.xp_this_level * 100.0) / (ses.xp_this_level + xp_next))))
            )

        return {
            "xp_to_next": xp_next,
            "avg_xp_fight": int(round(avg_xp)),
            "fights_left": fights_left,
            "mins_left": mins_left,
            "xph": xph,
            "progress_pct": progress_pct,
            "mode": mode,
            "last_xp_source": src,
            "normal_avg_xp": int(round(normal_avg)),
            "normal_fights_left": normal_left,
            "normal_mins_left": normal_mins,
            "rift_avg_xp": int(round(rift_avg)),
            "rifts_left": rifts_left,
            "rift_mins_left": rift_mins,
        }

    def ranking_history_summary(self, only_groups: bool = False) -> dict[str, Any]:
        """Aggregate combat winners (#1 MVPs), Top-3 podium counts, and per-fight podiums across history."""
        local_name = str(self.player_name or "")
        agg: dict[str, dict[str, Any]] = {}
        fight_rows: list[dict[str, Any]] = []

        for f in reversed(self.fight_history):
            podium = f.ally_podium(local_name=local_name)
            if not podium:
                continue
            group_size = max(len(podium), len(f.players))
            if only_groups and group_size < 2:
                continue
            has_dmg = podium[0]["damage"] > 0
            winner = podium[0] if has_dmg else None
            for rank_idx, entry in enumerate(podium):
                nm = entry["name"]
                rec = agg.get(nm)
                if rec is None:
                    rec = {
                        "name": nm,
                        "wins": 0,
                        "podiums": 0,
                        "fights": 0,
                        "total_damage": 0,
                        "total_healing": 0,
                        "best_hit": 0,
                        "is_local": bool(entry["is_local"]),
                        "breed_id": entry.get("breed_id"),
                    }
                    agg[nm] = rec
                rec["fights"] += 1
                rec["total_damage"] += int(entry["damage"])
                rec["total_healing"] += int(entry["healing"])
                if int(entry["best_hit"]) > rec["best_hit"]:
                    rec["best_hit"] = int(entry["best_hit"])
                if entry.get("is_local"):
                    rec["is_local"] = True
                if rec["breed_id"] is None and entry.get("breed_id") is not None:
                    rec["breed_id"] = entry["breed_id"]
                if has_dmg and entry["damage"] > 0:
                    if rank_idx == 0:
                        rec["wins"] += 1
                    if rank_idx < 3:
                        rec["podiums"] += 1

            fight_rows.append(
                {
                    "fight": f,
                    "number": f.number,
                    "clock": f.start_clock,
                    "recorded_at": f.recorded_at,
                    "group_size": group_size,
                    "winner": winner,
                    "top3": podium[:3],
                    "all_ranked": podium,
                    "best_crit": f.ranking_best_crit,
                    "best_hit": f.ranking_best_hit,
                    "best_heal": f.ranking_best_heal,
                    "best_armor": f.ranking_best_armor,
                }
            )

        winners = sorted(
            agg.values(),
            key=lambda r: (-r["wins"], -r["podiums"], -r["total_damage"], r["name"].lower()),
        )
        return {
            "winners": winners,
            "fights": fight_rows,
            "total_fights": len(fight_rows),
        }

    @staticmethod
    def _normalize_date_bounds(
        start_date: str | None, end_date: str | None
    ) -> tuple[str | None, str | None]:
        s = (start_date or "").strip() or None
        e = (end_date or "").strip() or None
        if s and e and s > e:
            return (e, s)
        return (s, e)

    @staticmethod
    def _fight_in_date_range(
        fight: FightStats, start_date: str | None, end_date: str | None
    ) -> bool:
        if start_date is None and end_date is None:
            return True
        fdate = fight.recorded_date_str()
        if not fdate:
            return False
        if start_date and fdate < start_date:
            return False
        if end_date and fdate > end_date:
            return False
        return True

    def history_date_bounds(self, scope: str = "character") -> tuple[str | None, str | None]:
        """Return (earliest_YYYY_MM_DD, latest_YYYY_MM_DD) across matching history."""
        dates = [
            d
            for prof in self._history_profiles(scope)
            for f in prof.fight_history
            if (d := f.recorded_date_str())
        ]
        return (min(dates), max(dates)) if dates else (None, None)

    def total_history_count(self, scope: str = "all") -> int:
        """Return total stored completed fights for the requested scope."""
        return sum(len(prof.fight_history) for prof in self._history_profiles(scope))

    def count_history_matches(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        scope: str = "character",
    ) -> int:
        """Return how many stored fights match the date filter without modifying state."""
        s, e = self._normalize_date_bounds(start_date, end_date)
        return sum(
            1
            for prof in self._history_profiles(scope)
            for f in prof.fight_history
            if self._fight_in_date_range(f, s, e)
        )

    def clear_history(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        scope: str = "character",
    ) -> int:
        """Delete stored fights matching [start_date, end_date] (or all if both None)."""
        s, e = self._normalize_date_bounds(start_date, end_date)
        removed = 0
        for prof in self._history_profiles(scope):
            kept = [
                f for f in prof.fight_history if not self._fight_in_date_range(f, s, e)
            ]
            diff = len(prof.fight_history) - len(kept)
            if diff > 0:
                removed += diff
                prof.fight_history[:] = kept
                if prof.last_fight is not None and self._fight_in_date_range(prof.last_fight, s, e):
                    prof.last_fight = kept[-1] if kept else None
                    if prof is self._active_profile:
                        self.last_fight = prof.last_fight
        if removed > 0:
            self.version += 1
        return removed

    def load_history_store(self, store: dict[str, Any]) -> int:
        """Restore persisted multi-character combat history into this WakfuState."""
        if not isinstance(store, dict):
            return 0
        chars = store.get("characters")
        if not isinstance(chars, dict):
            return 0

        loaded = 0
        for raw_name, entry in chars.items():
            if not isinstance(entry, dict):
                continue
            name = str(raw_name).strip()
            raw_fights = entry.get("fights")
            if not isinstance(raw_fights, list):
                continue
            parsed_fights = [
                fight_from_dict(fd) for fd in raw_fights if isinstance(fd, dict)
            ]
            if not name and not parsed_fights:
                continue
            if name:
                self.register_owned_character(name)

            if not name:
                prof = self._active_profile if not self._active_profile.name else None
            elif self.player_name and name == self.player_name:
                self._active_profile.name = name
                prof = self._active_profile
                self.characters.setdefault(name, prof)
                if self.player_breed is None:
                    b_raw = entry.get("breed_id")
                    restored_breed = int(b_raw) if isinstance(b_raw, int) else None
                    if restored_breed is None:
                        for pf in reversed(parsed_fights):
                            if name in pf.ally_breeds:
                                restored_breed = int(pf.ally_breeds[name])
                                break
                    if restored_breed is not None:
                        self.player_breed = restored_breed
                        self._active_profile.breed_id = restored_breed
            else:
                prof = self.characters.get(name)
                if prof is None:
                    b_raw = entry.get("breed_id")
                    breed = int(b_raw) if isinstance(b_raw, int) else None
                    sex = 1 if int(entry.get("sex", 0) or 0) else 0
                    prof = CharacterProfile(name=name, breed_id=breed, sex=sex)
                    self.characters[name] = prof

            if prof is None:
                continue
            existing_keys = {
                (f.recorded_at, f.number, f.start_clock, f.enemy_summary())
                for f in prof.fight_history
            }
            prepend = [
                f
                for f in parsed_fights
                if (f.recorded_at, f.number, f.start_clock, f.enemy_summary())
                not in existing_keys
            ]
            if prepend:
                prof.fight_history[:] = (prepend + prof.fight_history)[-self._MAX_HISTORY :]
                loaded += len(prepend)
            if prof.last_fight is None and prof.fight_history:
                prof.last_fight = prof.fight_history[-1]

        if self.player_name is None:
            pref_name = str(store.get("last_character", "") or "").strip()
            pick: CharacterProfile | None = None
            if pref_name and pref_name in self.characters and self.characters[pref_name].fight_history:
                pick = self.characters[pref_name]
            else:
                for cand in self.characters.values():
                    if cand.fight_history:
                        pick = cand
                        break
            if pick is not None:
                self._active_profile = pick
                self.player_name = pick.name
                self.player_breed = pick.breed_id
                self.player_sex = pick.sex
                self.player_sex_detected = pick.sex_detected
                self.session = pick.session
                self.fight_history = pick.fight_history
                self.last_fight = pick.last_fight
                self.awaiting_character = True
                self.character_switch_seq += 1

        self.fight_history = self._active_profile.fight_history
        if self.last_fight is None:
            self.last_fight = self._active_profile.last_fight
        if loaded > 0:
            self.version += 1
        return loaded

    def clear_alerts(self) -> None:
        """Clear stored passive chat alerts and whisper inbox threads."""
        self.chat_alerts.clear()
        self.private_threads.clear()
        self.private_seq += 1
        self.version += 1

    def bestiary_summary(self, scope: str = "all") -> list[dict[str, Any]]:
        """Aggregate personal encounter records, W/L, fastest clear, max hit, and drops per monster/boss."""
        entries: dict[str, dict[str, Any]] = {}
        seen_ids: set[tuple[str, int, str]] = set()
        for prof in self._history_profiles(scope):
            for f in prof.fight_history:
                sig = (prof.name, f.number, f.recorded_at or f.start_clock)
                if sig in seen_ids:
                    continue
                seen_ids.add(sig)
                names = list(f.enemies) or list(f.initial_enemy_names)
                if not names:
                    continue
                dur = f.combat_duration(None)
                won = not f.player_ko
                for raw_nm in set(names):
                    nm = str(raw_nm).strip()
                    if not nm:
                        continue
                    key = nm.lower()
                    cur = entries.get(key)
                    if cur is None:
                        cur = {
                            "name": nm,
                            "breed_id": f.enemy_breeds.get(nm),
                            "fights": 0,
                            "wins": 0,
                            "defeats": 0,
                            "best_s": None,
                            "best_hit": 0,
                            "damage_to": 0,
                            "damage_from": 0,
                            "kills": 0,
                            "first_seen": "",
                            "last_seen": "",
                            "drops": {},
                        }
                        entries[key] = cur
                    if cur["breed_id"] is None and nm in f.enemy_breeds:
                        cur["breed_id"] = f.enemy_breeds[nm]
                    seen_ts = f.recorded_at or f.start_clock or ""
                    if seen_ts:
                        if not cur["first_seen"] or seen_ts < cur["first_seen"]:
                            cur["first_seen"] = seen_ts
                        if seen_ts > cur["last_seen"]:
                            cur["last_seen"] = seen_ts
                    cur["fights"] += 1
                    if won:
                        cur["wins"] += 1
                        if dur >= 0.5 and (cur["best_s"] is None or dur < cur["best_s"]):
                            cur["best_s"] = round(float(dur), 2)
                    else:
                        cur["defeats"] += 1
                    if f.best_hit[0] > cur["best_hit"]:
                        cur["best_hit"] = int(f.best_hit[0])
                    cur["damage_to"] += int(f.enemy_damage_taken.get(nm, 0) or 0)
                    cur["damage_from"] += int(f.enemy_damage_dealt.get(nm, 0) or 0)
                    cur["kills"] += int(f.enemy_ko_counts.get(nm, 0) or 0)
                    for d_nm, d_qty in f.drops_by_item.items():
                        cur["drops"][d_nm] = cur["drops"].get(d_nm, 0) + int(d_qty)
        return sorted(entries.values(), key=lambda e: (-e["fights"], e["name"].lower()))

    def zone_profitability_summary(
        self,
        scope: str = "character",
        item_prices: dict[str, int] | None = None,
    ) -> list[dict[str, Any]]:
        """Group fight history by zone/encounter and compute XP/h, Kamas/h, Drops/h, and est. drop value/h."""
        groups: dict[str, dict[str, Any]] = {}
        seen_ids: set[tuple[str, int, str]] = set()
        for prof in self._history_profiles(scope):
            for f in prof.fight_history:
                sig = (prof.name, f.number, f.recorded_at or f.start_clock)
                if sig in seen_ids:
                    continue
                seen_ids.add(sig)
                p_name, p_bid = f.primary_enemy()
                label = p_name or f.enemy_summary() or "Combate"
                key = label.lower()
                g = groups.get(key)
                if g is None:
                    g = {
                        "label": label,
                        "breed_id": p_bid,
                        "fights": 0,
                        "wins": 0,
                        "duration_s": 0.0,
                        "xp": 0,
                        "kamas": 0,
                        "drops": 0,
                        "est_drops_kamas": 0,
                    }
                    groups[key] = g
                if g["breed_id"] is None and p_bid is not None:
                    g["breed_id"] = p_bid
                g["fights"] += 1
                if not f.player_ko:
                    g["wins"] += 1
                g["duration_s"] += max(1.0, float(f.duration()))
                g["xp"] += int(f.xp)
                g["kamas"] += int(f.kamas)
                g["drops"] += int(f.drops_count)
                if item_prices:
                    g["est_drops_kamas"] += estimate_drops_value(f.drops_by_item, item_prices)
        out: list[dict[str, Any]] = []
        for g in groups.values():
            hrs = max(g["duration_s"] / 3600.0, 1.0 / 3600.0)
            tot_k = g["kamas"] + g["est_drops_kamas"]
            g["xp_per_hour"] = g["xp"] / hrs
            g["kamas_per_hour"] = tot_k / hrs
            g["drops_per_hour"] = g["drops"] / hrs
            out.append(g)
        return sorted(
            out,
            key=lambda r: (-r["kamas_per_hour"], -r["xp_per_hour"], -r["fights"], r["label"].lower()),
        )

    def _is_player(self, name: str, fight: FightStats | None = None) -> bool:
        if fight is not None and fight.players:
            return name in fight.players
        return self.player_name is not None and name == self.player_name

    @staticmethod
    def _is_ally_summon(name: str, fight: FightStats | None = None) -> bool:
        return fight is not None and name.strip().lower() in fight.ally_summons

    def _classify_ally_class_summon(
        self, fight: FightStats, name: str, breed_id: int
    ) -> tuple[bool, str | None]:
        low = name.strip().lower()
        pending = fight._pending_summon_owner.pop(low, None)
        owner_breed = _CLASS_SUMMON_BREED_TO_OWNER.get(breed_id)
        if owner_breed is None:
            return (False, None)
        if pending is not None:
            summoner, is_ally = pending
            return (is_ally, summoner if is_ally else None)
        for p_name, p_breed in fight.ally_breeds.items():
            if p_breed == owner_breed:
                return (True, p_name)
        if self.player_breed == owner_breed:
            return (True, self.player_name)
        return (False, None)

    def register_owned_character(self, name: str) -> bool:
        """Record a character belonging to the local Wakfu account (main or Hero)."""
        clean = (name or "").strip()
        if not clean:
            return False
        low = clean.lower()
        if low in self._owned_characters_lower:
            return False
        self._owned_characters_lower.add(low)
        self.owned_characters.add(clean)
        return True

    def seed_owned_characters_from_log_path(self, log_path: Path | str | None) -> int:
        """Scan sibling Wakfu preferences/characterPreferences-*.properties for account-owned Heroes."""
        if not log_path:
            return 0
        try:
            base = Path(log_path).resolve()
            pref_dirs = [
                base.parent.parent / "preferences",
                base.parent.parent.parent / "preferences",
                base.parent / "preferences",
            ]
            seen: set[str] = set()
            added = 0
            for pref_dir in pref_dirs:
                key = str(pref_dir).lower()
                if key in seen or not pref_dir.is_dir():
                    continue
                seen.add(key)
                for fp in pref_dir.glob("characterPreferences-*.properties"):
                    m = _CHAR_PREF_RE.search(fp.name)
                    if m and self.register_owned_character(m.group(1)):
                        added += 1
            return added
        except Exception:
            return 0

    def _note_party_join(self, name: str, ts: float | None = None) -> None:
        clean = (name or "").strip()
        if not clean:
            return
        stamp = float(ts) if ts is not None else time.monotonic()
        self._recent_party_joins.append((stamp, clean))
        if len(self._recent_party_joins) > 6:
            del self._recent_party_joins[:-6]

    def _confirm_recent_hero_joins(self, ts: float | None = None) -> int:
        """Promote recent party joins followed immediately by achievement deserialization as owned Heroes."""
        if not self._recent_party_joins:
            return 0
        now_t = float(ts) if ts is not None else time.monotonic()
        added = 0
        kept: list[tuple[float, str]] = []
        for stamp, nm in self._recent_party_joins:
            if abs(now_t - stamp) <= 3.0:
                if self.register_owned_character(nm):
                    added += 1
            elif now_t - stamp < 15.0:
                kept.append((stamp, nm))
        self._recent_party_joins = kept
        return added

    def is_owned_hero(self, name: str, fight: FightStats | None = None) -> bool:
        """Return True when `name` is the local player or one of the account's own Heroes."""
        clean = (name or "").strip()
        if not clean:
            return False
        if self._is_local_player(clean, fight):
            return True
        if clean.lower() in self._owned_characters_lower:
            return True
        return clean in self.characters

    def _is_local_player(self, name: str, fight: FightStats | None = None) -> bool:
        if self.player_name is not None:
            if fight is not None and fight.players and self.player_name in fight.players:
                return name == self.player_name
            if name == self.player_name:
                return True
            if fight is not None and name in fight.players and len(fight.players) > 1:
                return False
        return self._is_player(name, fight)

    def _note_turn_actor(
        self, fight: FightStats, name: str, authoritative: bool = True
    ) -> None:
        """Record which combatant currently owns the open turn segment."""
        clean = (name or "").strip()
        if not clean:
            return
        if authoritative:
            fight.turn_actor = clean
        elif fight.turn_actor is None and self.is_owned_hero(clean, fight):
            # Resource aura ticks (e.g. Belaura marfil on summons/mobs) must never overwrite the turn owner.
            fight.turn_actor = clean

    def _ensure_party_member(
        self, fight: FightStats, name: str, breed_id: int | None = None
    ) -> PartyMemberStats:
        is_local = self._is_local_player(name, fight)
        pm = fight.party_members.get(name)
        if pm is None:
            pm = PartyMemberStats(
                name=name,
                breed_id=breed_id if breed_id is not None else fight.ally_breeds.get(name),
                is_local_player=is_local,
            )
            fight.party_members[name] = pm
        else:
            if breed_id is not None:
                pm.breed_id = breed_id
            pm.is_local_player = is_local
        eff_breed = pm.breed_id
        if eff_breed is not None:
            self.session.party_breeds[name] = eff_breed
        return pm

    def _new_fight(self, ts: float | None, clock: str) -> FightStats:
        now = time.monotonic()
        return FightStats(
            active=True,
            placement_phase=True,
            start_ts=ts,
            last_ts=ts,
            start_clock=clock,
            wall_start=now,
            last_event_wall=now,
            zone_protectors=set(self.current_protectors),
            build_tag=self.active_build_tag,
        )

    def available_build_tags(self) -> list[str]:
        """Return sorted unique non-empty build tags across the active character's fights."""
        tags: set[str] = set()
        if self.active_build_tag:
            tags.add(self.active_build_tag)
        for f in self.fight_history:
            if f.build_tag:
                tags.add(f.build_tag)
        if self.current_fight is not None and self.current_fight.build_tag:
            tags.add(self.current_fight.build_tag)
        return sorted(tags, key=str.lower)

    def tag_recent_fights(self, tag: str, count: int = 10) -> int:
        """Assign a build tag to the most recent `count` fights for quick A/B comparison."""
        clean = str(tag or "").strip()[:32]
        n = max(1, int(count))
        targets = self.fight_history[-n:]
        for f in targets:
            f.build_tag = clean
        if self.current_fight is not None:
            self.current_fight.build_tag = clean
        if targets:
            self.version += 1
        return len(targets)

    def _finalize_fight(
        self, ts: float | None, bootstrap: bool, suppress_events: bool = False
    ) -> None:
        fight = self.current_fight
        if fight is None:
            if self.last_fight is not None and ts is not None:
                self.last_fight.end_ts = ts
                self.version += 1
            self.in_fight = False
            return

        fight.active = False
        if ts is not None:
            fight.end_ts = ts
            fight.last_ts = ts
        if (
            fight.current_turn not in fight.turn_history
            and (
                fight.current_turn.has_player_activity()
                or fight.current_turn.damage_taken > 0
                or not fight.turn_history
            )
        ):
            fight.turn_history.append(fight.current_turn)
        fight.turns = max(1, len(fight.turn_history))

        self.in_fight = False
        fight.active_states.clear()
        self.last_fight = fight
        self._active_profile.last_fight = fight
        self.current_fight = None

        final_kos: list[str] = []
        if not suppress_events and not fight.player_ko and fight.remaining_initial_enemies:
            final_kos = list(fight.remaining_initial_enemies)
            missing = len(final_kos)
            for ename in final_kos:
                fight.enemy_ko_counts[ename] = fight.enemy_ko_counts.get(ename, 0) + 1
            fight.kills += missing
            fight.remaining_initial_enemies.clear()
            if not bootstrap:
                self.session.kills += missing

        if not bootstrap and not suppress_events and not fight.ended_counted:
            fight.ended_counted = True
            if not fight.recorded_at:
                fight.recorded_at = datetime.now().isoformat(timespec="seconds")
            fight.saved_duration_s = round(fight.duration(), 2)
            self.session.fights += 1
            prev_max_num = self.fight_history[-1].number if self.fight_history else 0
            fight.number = max(self.session.fights, prev_max_num + 1)
            if fight.player_ko:
                self.session.defeats += 1
            else:
                self.session.wins += 1
            self.session.total_fight_duration += fight.duration()
            self.session.total_turns += fight.turns
            self.fight_history.append(fight)
            if len(self.fight_history) > self._MAX_HISTORY:
                del self.fight_history[:-self._MAX_HISTORY]
            primary_enemy, _ = fight.primary_enemy()
            ally_kos = sum(
                1
                for pm in fight.party_members.values()
                if pm.ko and not self._is_local_player(pm.name, fight)
            )
            mvp_name = ""
            mvp_damage = 0
            if len(fight.party_members) >= 2:
                top_pm = max(fight.party_members.values(), key=lambda m: m.damage_dealt)
                if top_pm.damage_dealt > 0:
                    mvp_name = top_pm.name
                    mvp_damage = top_pm.damage_dealt
            self._emit_combat_event(
                "fight_end",
                bootstrap=bootstrap,
                victory=not fight.player_ko,
                turns=fight.turns,
                duration_s=fight.duration(),
                damage=fight.damage_dealt,
                ally_kos=ally_kos,
                enemy=primary_enemy or "",
                mvp_name=mvp_name,
                mvp_damage=mvp_damage,
                final_kos=final_kos,
            )

        self.version += 1

    def feed_line(self, line: str, bootstrap: bool = False) -> None:
        """Parse a single Wakfu log line and update state."""
        if not line or any(sub in line for sub in _SKIP_SUBSTRINGS):
            return

        if "[Trade]" in line and (
            "Starting an exchange" in line
            or "Ending the exchange" in line
            or "Le joueur " in line
            or "le joueur " in line
        ):
            if not bootstrap and self._handle_trade_line(line):
                self.version += 1
            return

        if any(tag in line for tag in _CHAT_ALERT_TAGS):
            if not bootstrap:
                self._handle_chat_line(line)
            return

        ts = parse_timestamp(line)
        if self.current_fight is not None:
            if ts is not None:
                self.current_fight.last_ts = ts
            self.current_fight.last_event_wall = time.monotonic()

        if not bootstrap and _is_disconnect_line(line):
            if self.current_fight is not None:
                self._finalize_fight(ts, bootstrap, suppress_events=True)
            self.combat_events.clear()
            self._sync_active_profile_fields()
            self.current_protectors.clear()
            self.awaiting_character = True
            self.version += 1
            return

        if not bootstrap and _WORLD_ENTER_MARKER in line:
            if self.current_fight is not None:
                self._finalize_fight(ts, bootstrap, suppress_events=True)
            self.combat_events.clear()
            self.awaiting_character = True
            self.version += 1
            return

        if not bootstrap and (
            ("Expected exception" in line and "User :" in line)
            or ("[DEATH]" in line and "pour le joueur" in line)
        ):
            m_err = _USER_ERR_RE.search(line) or _DEATH_PLAYER_RE.search(line)
            if m_err:
                uname, ubreed = m_err.groups()
                uname = uname.strip()
                bid_new = _BREED_NAME_TO_ID.get(ubreed)
                if self.awaiting_character or self.player_name is None:
                    self.switch_character(
                        uname,
                        breed_id=bid_new,
                        keep_active_fight=bool(self.current_fight),
                    )
                elif self.player_name == uname and self.player_breed is None and bid_new is not None:
                    self.player_breed = bid_new
                    self._active_profile.breed_id = bid_new
                    self.version += 1
            return

        if "on quitte le monde " in line:
            m = _LEFT_WORLD_RE.search(line)
            if m:
                self.last_left_world = int(m.group(1))
                self.current_protectors.clear()
                self.zone_seq += 1
                self.version += 1
                return

        if "protecteur " in line:
            m = _PROTECTOR_RE.search(line)
            if m:
                pid = int(m.group(1))
                if pid not in self.current_protectors:
                    self.current_protectors.add(pid)
                    self.zone_seq += 1
                    self.version += 1
                return

        if "CREATION DU COMBAT" in line and _FIGHT_CREATE_RE.search(line):
            if (
                self.current_fight is not None
                and (self.current_fight.casts > 0 or self.current_fight.hits > 0)
            ):
                self._finalize_fight(ts, bootstrap)
            self.current_fight = self._new_fight(ts, parse_clock(line))
            self.in_fight = True
            self.version += 1
            return

        if "[_FL_]" in line:
            m = _FL_RE.search(line)
            if m:
                fid, name, breed, uid, is_ai, raw_obs = m.groups()
                obs_id = int(raw_obs) if raw_obs is not None else None
                if not self.in_fight or self.current_fight is None:
                    self.current_fight = self._new_fight(ts, parse_clock(line))
                    self.in_fight = True
                fight = self.current_fight
                fight.fight_id = fid
                if is_ai == "false":
                    new_breed = int(breed)
                    if self.awaiting_character or self.player_name is None:
                        self.switch_character(
                            name, breed_id=new_breed, keep_active_fight=True
                        )
                    fight.players.add(name)
                    fight.ally_breeds[name] = new_breed
                    self._ensure_party_member(fight, name, new_breed)
                    if name == self.player_name and self.player_breed != new_breed:
                        self.player_breed = new_breed
                        self._active_profile.breed_id = new_breed
                        if (
                            not self.player_sex_detected
                            and new_breed in self._recent_gfx_by_breed
                        ):
                            self.player_sex = self._recent_gfx_by_breed[new_breed]
                            self.player_sex_detected = True
                            self._active_profile.sex = self.player_sex
                            self._active_profile.sex_detected = True
                else:
                    b_id = int(breed)
                    is_ally_sum, sum_owner = self._classify_ally_class_summon(
                        fight, name, b_id
                    )
                    if is_ally_sum:
                        low_nm = name.strip().lower()
                        fight.ally_summons.add(low_nm)
                        if sum_owner:
                            fight.ally_summon_owners[low_nm] = sum_owner
                    else:
                        fight.enemies.add(name)
                        fight.enemy_breeds[name] = b_id
                        if (
                            fight.casts == 0
                            and fight.hits == 0
                            and uid not in fight.initial_enemy_uids
                        ):
                            fight.initial_enemy_uids.add(uid)
                            fight.initial_enemy_names.append(name)
                            fight.remaining_initial_enemies.append(name)
                        elif (
                            not fight.placement_phase
                            and (obs_id is None or obs_id >= 1)
                            and name.strip().lower() not in fight._pending_summon_owner
                        ):
                            # Dimensional Rift waves spawn 2-6 AI enemies simultaneously after placement
                            if (
                                fight._mid_spawn_cluster_ts is not None
                                and ts is not None
                                and 0.0 <= ((ts - fight._mid_spawn_cluster_ts) % 86400) <= 2.5
                            ):
                                fight._mid_spawn_cluster_n += 1
                            else:
                                fight._mid_spawn_cluster_ts = ts
                                fight._mid_spawn_cluster_n = 1
                                fight._mid_spawn_cluster_counted = False
                            if fight._mid_spawn_cluster_n >= 2 and not fight._mid_spawn_cluster_counted:
                                fight._mid_spawn_cluster_counted = True
                                fight.rift_waves = (
                                    (fight.rift_waves + 1) if fight.rift_waves > 0 else 2
                                )
                            if fight._mid_spawn_cluster_n >= 3 or fight.rift_waves >= 3:
                                fight.is_rift = True
                if fight.placement_phase and fight.enemies:
                    p_enemy, _ = fight.primary_enemy()
                    self._emit_combat_event(
                        "fight_placement",
                        bootstrap=bootstrap,
                        enemy=p_enemy or "",
                        enemy_count=max(len(fight.initial_enemy_names), len(fight.enemies)),
                        allies_count=len(fight.players),
                    )
                self.version += 1
                return

        if "Unserializing effects for fighter" in line:
            if (
                self.current_fight is not None
                and _UNSERIALIZE_RE.search(line)
                and self._mark_fight_started_and_emit(self.current_fight, ts, bootstrap)
            ):
                self.version += 1
            return

        if "[FIGHT] End fight with id" in line:
            m = _FIGHT_END_RE.search(line)
            if m:
                if self.current_fight is not None and not self.current_fight.fight_id:
                    self.current_fight.fight_id = m.group(1)
                elif self.last_fight is not None and not self.last_fight.fight_id:
                    self.last_fight.fight_id = m.group(1)
                self._finalize_fight(ts, bootstrap)
                return

        if "characterPreferences-" in line:
            m_pref = _CHAR_PREF_RE.search(line)
            if m_pref:
                self.register_owned_character(m_pref.group(1))
            return

        if "achievements" in line.lower() and _ACHIEVEMENTS_DESER_RE.search(line):
            self._confirm_recent_hero_joins(ts)
            return

        if "! Achievement unlocked !" in line:
            if not bootstrap:
                m = _ACHIEVEMENT_RE.search(line)
                if m:
                    self.session.achievements.append(m.group(1))
                    self.version += 1
            return

        combat_msg = _split_tagged_msg(line, _COMBAT_TAGS)
        if combat_msg is not None:
            if combat_msg.startswith(_FIGHT_END_PREFIXES):
                self._finalize_fight(ts, bootstrap)
                return
            if bootstrap:
                m_xp = _XP_RE.match(combat_msg)
                if m_xp:
                    self.register_owned_character(m_xp.group(1))
                    if self.player_name is None:
                        self.switch_character(m_xp.group(1), keep_active_fight=True)
                return
            if self._handle_combat_info(combat_msg, ts, line, bootstrap=bootstrap):
                self.version += 1
            return

        if "acteur gfxId=" in line:
            m = _GFX_RE.search(line)
            if m and self._record_gfx(int(m.group(1))):
                self.version += 1
            return

        if not bootstrap:
            game_msg = _split_tagged_msg(line, _GAME_TAGS)
            if game_msg is not None and self._handle_game_info(
                game_msg, clock=parse_clock(line), ts=ts
            ):
                self.version += 1

    def _ensure_fight(self, ts: float | None, line: str = "") -> FightStats:
        if self.current_fight is None:
            self.current_fight = self._new_fight(ts, parse_clock(line))
            self.in_fight = True
        return self.current_fight

    def _handle_chat_line(self, line: str) -> None:
        m = _CHAT_LINE_RE.search(line)
        if not m:
            return
        channel, rest = m.group(1), m.group(2).strip()
        clock = parse_clock(line)

        if channel in _PRIVATE_CHANNELS:
            if rest.startswith("TO "):
                tm = _PRIV_TO_RE.match(rest)
                if tm:
                    target_p, out_msg = tm.group(1).strip(), tm.group(2).strip()
                    thread = self.private_threads.setdefault(target_p, [])
                    thread.append((clock, "out", out_msg))
                    if len(thread) > 25:
                        del thread[:-25]
                    self.private_seq += 1
                    self.version += 1
                return
            pm = _PRIV_FROM_RE.match(rest)
            if pm:
                sender, message = pm.group(1), pm.group(2).strip()
            elif " : " in rest:
                sender, message = rest.split(" : ", 1)
            else:
                sender, message = channel, rest
            thread = self.private_threads.setdefault(sender, [])
            thread.append((clock, "in", message))
            if len(thread) > 25:
                del thread[:-25]
            self.private_seq += 1
            haystack = f"{sender} {message}".lower()
            if sender.lower() in self.muted_alert_senders:
                self.version += 1
                return
            matched_kw = self._match_alert_keyword(haystack)
            if not self.alert_on_private and matched_kw is None:
                self.version += 1
                return
            reason = f"{channel} ({matched_kw})" if matched_kw else channel
        else:
            if " : " not in rest:
                return
            sender, message = rest.split(" : ", 1)
            sender = sender.strip()
            message = message.strip()
            if sender.lower() in self.muted_alert_senders:
                return
            if self.alert_channels:
                ch_low = channel.lower()
                if not any(cf in ch_low for cf in self.alert_channels):
                    return
            if not self.alert_keywords:
                return
            haystack = f"{sender} {message}".lower()
            matched_kw = self._match_alert_keyword(haystack)
            if matched_kw is None:
                return
            reason = matched_kw
            if self.alert_cooldown_s > 0:
                ck = (sender.lower(), reason)
                now_m = time.monotonic()
                prev_m = self._alert_last_wall.get(ck)
                if prev_m is not None and (now_m - prev_m) < self.alert_cooldown_s:
                    return
                self._alert_last_wall[ck] = now_m

        self.chat_alerts.insert(
            0,
            ChatAlert(
                clock=clock,
                channel=channel,
                sender=sender,
                message=message,
                reason=reason,
            ),
        )
        del self.chat_alerts[self._MAX_ALERTS :]
        self.alert_seq += 1
        self.version += 1

    def _handle_trade_line(self, line: str) -> bool:
        m_start = _TRADE_START_RE.search(line)
        if m_start:
            self._active_trade = {
                "clock": parse_clock(line),
                "p1": m_start.group(1).strip(),
                "p2": m_start.group(2).strip(),
                "items": [],
                "gives": [],
            }
            return False

        m_add = _TRADE_ADD_RE.search(line)
        if m_add and self._active_trade is not None:
            who, qty, item = m_add.groups()
            self._active_trade["items"].append(f"{who.strip()}: {qty}x {item.strip()}")
            return False

        m_give = _TRADE_GIVE_RE.search(line)
        if m_give and self._active_trade is not None:
            who, summary = m_give.groups()
            self._active_trade["gives"].append(f"{who.strip()}: {summary.strip()}")
            return False

        if _TRADE_END_RE.search(line):
            if self._active_trade is not None:
                self.session.trades.insert(0, self._active_trade)
                del self.session.trades[self._MAX_TRADES :]
                self._active_trade = None
                return True
        return False

    def _handle_combat_info(
        self, msg: str, ts: float | None, line: str, bootstrap: bool = False
    ) -> bool:
        if self.current_fight is not None and self.current_fight.placement_phase:
            self._mark_fight_started_and_emit(self.current_fight, ts, bootstrap)

        m_xp = _XP_RE.match(msg)
        if m_xp:
            who, raw_xp, raw_lvl, raw_next = m_xp.groups()
            xp_who = who.strip()
            xp_amt = _parse_int(raw_xp)
            lvls = int(raw_lvl) if raw_lvl else 0
            if xp_who:
                self.register_owned_character(xp_who)
            ref_fight = self.current_fight or self.last_fight
            is_co_hero = bool(
                self.player_name
                and xp_who
                and xp_who != self.player_name
                and ref_fight is not None
                and self.player_name in ref_fight.players
                and xp_who in ref_fight.players
            )
            if is_co_hero:
                # Secondary Hero XP line in multi-Hero mode: record ownership without switching active profile/XP bar.
                return True
            if not bootstrap and xp_who and xp_who != self.player_name:
                self.switch_character(xp_who, keep_active_fight=True)
            elif self.player_name is None and xp_who:
                self.switch_character(xp_who, keep_active_fight=True)
            prev_this_lvl = int(self.session.xp_this_level or 0)
            prev_rem = int(self.session.xp_to_next_level or 0)
            self.session.xp += xp_amt
            self.session.level_ups += lvls
            if lvls > 0:
                self.session.xp_this_level = (
                    max(0, xp_amt - prev_rem) if lvls == 1 and prev_rem > 0 else 0
                )
            else:
                self.session.xp_this_level += xp_amt
            if raw_next:
                self.session.xp_to_next_level = _parse_int(raw_next)
            if self.current_fight is not None:
                self.current_fight.xp += xp_amt
                self.current_fight.level_ups += lvls
                xp_source = "rift" if self.current_fight.is_rift else "normal"
                rift_waves = int(self.current_fight.rift_waves) if self.current_fight.is_rift else 0
            else:
                xp_source = "quest"
                rift_waves = 0
            self.session.last_xp_source = xp_source
            if not bootstrap and not self.awaiting_character and xp_amt > 0:
                new_rem = int(self.session.xp_to_next_level or 0)
                new_this_lvl = int(self.session.xp_this_level or 0)
                if lvls > 0:
                    prev_tot = prev_this_lvl + prev_rem
                    prev_pct = (prev_this_lvl / prev_tot) if prev_tot > 0 else 0.0
                    new_pct = 1.0
                else:
                    new_tot = new_this_lvl + new_rem
                    prev_tot = prev_this_lvl + (prev_rem if prev_rem > 0 else (new_rem + xp_amt))
                    prev_pct = (prev_this_lvl / prev_tot) if prev_tot > 0 else 0.0
                    new_pct = (new_this_lvl / new_tot) if new_tot > 0 else 0.0
                self.xp_gain_seq += 1
                self.last_xp_event = {
                    "seq": self.xp_gain_seq,
                    "xp": xp_amt,
                    "levels": lvls,
                    "xp_to_next": new_rem,
                    "prev_pct": max(0.0, min(1.0, prev_pct)),
                    "new_pct": max(0.0, min(1.0, new_pct)),
                    "source": xp_source,
                    "rift_waves": rift_waves,
                    "wall": time.monotonic(),
                }
            if lvls > 0:
                self._emit_combat_event("level_up", bootstrap=bootstrap, levels=lvls)
            return True

        m_turn_end = _TURN_END_RE.match(msg)
        if m_turn_end:
            if self.current_fight is not None:
                fight = self.current_fight
                fight.last_turn_carry_s = int(m_turn_end.group(1))
                actor = (
                    (fight.turn_actor or "").strip()
                    or (self.player_name or "").strip()
                    or (fight.last_caster or "").strip()
                )
                fight.last_turn_actor = actor or None
                is_local_turn = bool(actor and self._is_local_player(actor, fight))
                is_owned_turn = bool(actor and (is_local_turn or self.is_owned_hero(actor, fight)))
                if is_local_turn:
                    fight.local_turn_ends += 1
                fight.turn_actor = None
                fight.last_spell = None
                fight.last_caster = None
                fight.last_cast_crit = False
                closed_turn = fight.current_turn
                fight.turn_history.append(closed_turn)
                next_num = len(fight.turn_history) + 1
                fight.current_turn = TurnStats(number=next_num)
                fight.turns = next_num
                self._emit_combat_event(
                    "turn_end",
                    bootstrap=bootstrap,
                    turn=closed_turn.number,
                    is_local=is_local_turn,
                    is_owned=is_owned_turn,
                    actor=actor,
                    breed_id=fight.ally_breeds.get(actor) if actor else None,
                    is_hero=bool(is_owned_turn and not is_local_turn),
                    damage=closed_turn.damage_dealt,
                    healing=closed_turn.healing,
                    armor=closed_turn.armor,
                    crits=closed_turn.crits,
                    casts=closed_turn.casts,
                )
                clk = parse_clock(line)
                expired_keys: list[tuple[str, str]] = []
                for key, st in fight.active_states.items():
                    if st.duration_mode == "turns" and st.remaining_turns is not None:
                        st.remaining_turns -= 1
                        if st.remaining_turns <= 0:
                            expired_keys.append(key)
                        else:
                            self._check_state_alert(fight, st, bootstrap=bootstrap)
                for key in expired_keys:
                    st = fight.active_states.pop(key)
                    self._record_state_expired(
                        fight, st.target, st.name, st.is_player, clk, bootstrap=bootstrap
                    )
                return True
            return False

        m_summon = _SUMMON_RE.match(msg)
        if m_summon:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            summoner, summoned = m_summon.group(1).strip(), m_summon.group(2).strip()
            is_ally_summoner = self._is_player(summoner, fight)
            low_sum = summoned.lower()
            fight._pending_summon_owner[low_sum] = (summoner, is_ally_summoner)
            if is_ally_summoner and low_sum in _ROGUE_BOMB_NAMES:
                fight.ally_summons.add(low_sum)
                fight.ally_summon_owners[low_sum] = summoner
            is_loc_sum = self._is_local_player(summoner, fight)
            if is_loc_sum or self.is_owned_hero(summoner, fight):
                self._emit_combat_event(
                    "player_summon",
                    bootstrap=bootstrap,
                    name=summoned,
                    actor=summoner,
                    breed_id=fight.ally_breeds.get(summoner) or (self.player_breed if is_loc_sum else None),
                    is_hero=not is_loc_sum,
                )
            return False

        m_cast = _SPELL_CAST_RE.match(msg)
        if m_cast:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            caster, spell = m_cast.groups()
            if self._is_ally_summon(caster, fight):
                owner = fight.ally_summon_owners.get(caster.strip().lower())
                if owner:
                    fight.last_caster = owner
                    fight.last_spell = spell
                    fight.last_cast_crit = msg.endswith(_CRIT_SUFFIXES)
                    fight.last_cast_ts = ts
                return False
            is_crit = msg.endswith(_CRIT_SUFFIXES)
            fight.last_caster = caster
            fight.last_spell = spell
            fight.last_cast_crit = is_crit
            fight.last_cast_ts = ts
            self._note_turn_actor(fight, caster)
            if self._is_player(caster, fight):
                pm = self._ensure_party_member(fight, caster, fight.ally_breeds.get(caster))
                pm.casts += 1
                if is_crit:
                    pm.crits += 1
                is_loc_cast = self._is_local_player(caster, fight)
                if is_loc_cast:
                    turn = fight.current_turn
                    fight.casts += 1
                    turn.casts += 1
                    self.session.total_casts += 1
                    f_sp = fight.spells.setdefault(spell, SpellStats())
                    t_sp = turn.spells.setdefault(spell, SpellStats())
                    s_sp = self.session.spells.setdefault(spell, SpellStats())
                    f_sp.uses += 1
                    t_sp.uses += 1
                    s_sp.uses += 1
                    turn.cast_list.append(TurnCast(spell=spell, is_crit=is_crit))
                    if is_crit:
                        fight.crits += 1
                        turn.crits += 1
                        self.session.total_crits += 1
                        f_sp.crits += 1
                        t_sp.crits += 1
                        s_sp.crits += 1
                if is_loc_cast or self.is_owned_hero(caster, fight):
                    self._emit_combat_event(
                        "player_spell",
                        bootstrap=bootstrap,
                        name=spell,
                        is_crit=is_crit,
                        actor=caster,
                        breed_id=fight.ally_breeds.get(caster) or (self.player_breed if is_loc_cast else None),
                        is_hero=not is_loc_cast,
                    )
            return True

        m_pdv = _PDV_RE.match(msg)
        if m_pdv:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            turn = fight.current_turn
            target, sign, raw_amt, tail = m_pdv.groups()
            if (not fight.is_rift) and "stasis" in tail.lower() and _RIFT_EFFECT_RE.search(tail):
                fight.is_rift = True
                fight.rift_waves = max(1, fight.rift_waves)
            if self._is_ally_summon(target, fight):
                return False
            amount = _parse_int(raw_amt)
            tags = _PAREN_RE.findall(tail)
            is_parry = any(any(pt in t for pt in _PARRY_TOKENS) for t in tags)
            elem_tags = [
                _normalize_element_tag(t)
                for t in tags
                if _ELEM_RE.match(t)
            ]
            primary_elem = elem_tags[0] if elem_tags else "Otro"
            sub_elem = (
                elem_tags[1]
                if (primary_elem == "Luz" and len(elem_tags) >= 2 and elem_tags[1] != "Luz")
                else None
            )
            elem_key = f"Luz ({sub_elem})" if sub_elem else primary_elem
            proc_tags = [
                t
                for t in tags
                if not any(pt in t for pt in _PARRY_TOKENS) and not _ELEM_RE.match(t)
            ]
            is_player_target = self._is_player(target, fight)
            is_local_target = self._is_local_player(target, fight)

            if sign == "-":
                if is_player_target:
                    pm_t = self._ensure_party_member(
                        fight, target, fight.ally_breeds.get(target)
                    )
                    pm_t.damage_taken += amount
                    turn.damage_taken_by[target] = (
                        turn.damage_taken_by.get(target, 0) + amount
                    )
                    if (
                        fight.last_caster
                        and not self._is_player(fight.last_caster, fight)
                    ):
                        fight.enemy_damage_dealt[fight.last_caster] = (
                            fight.enemy_damage_dealt.get(fight.last_caster, 0) + amount
                        )
                        en_sp = fight.last_spell or (proc_tags[-1] if proc_tags else "")
                        fight.record_ranking(
                            "damage",
                            fight.last_caster,
                            amount,
                            spell=en_sp,
                            is_crit=bool(fight.last_cast_crit and fight.last_spell == en_sp),
                            is_enemy=True,
                        )
                    if is_local_target:
                        fight.damage_taken += amount
                        turn.damage_taken += amount
                        self.session.total_damage_taken += amount
                        armor_hit = min(fight.local_armor_pool, amount)
                        hp_hit = max(0, amount - armor_hit)
                        fight.local_armor_pool = max(0, fight.local_armor_pool - armor_hit)
                        self._emit_floating_delta(
                            "damage_taken",
                            amount,
                            bootstrap=bootstrap,
                            armor_dmg=armor_hit,
                            hp_dmg=hp_hit,
                        )
                        if is_parry:
                            fight.player_parries += 1
                            self.session.total_player_parries += 1
                        if (
                            fight.last_caster
                            and fight.last_spell
                            and not self._is_player(fight.last_caster, fight)
                        ):
                            src_label = f"{fight.last_caster} · {fight.last_spell}"
                        elif proc_tags:
                            src_label = proc_tags[-1]
                        else:
                            src_label = "Daño recibido"
                        inc = fight.incoming_by_source.setdefault(src_label, SpellStats())
                        inc.hits += 1
                        inc.damage += amount
                        if amount > inc.max_hit:
                            inc.max_hit = amount
                        inc.by_element[elem_key] = inc.by_element.get(elem_key, 0) + amount
                        fight.last_hits_taken.append(
                            (amount, src_label, elem_key, parse_clock(line))
                        )
                        del fight.last_hits_taken[:-6]
                        self._emit_combat_event(
                            "player_taken",
                            bootstrap=bootstrap,
                            amount=amount,
                            source=src_label,
                            element=elem_key,
                            is_parry=is_parry,
                            turn=fight.turns,
                        )
                    else:
                        self._emit_combat_event(
                            "ally_taken",
                            bootstrap=bootstrap,
                            ally=target,
                            amount=amount,
                            element=elem_key,
                            turn=fight.turns,
                        )
                else:
                    fight.enemy_damage_taken[target] = (
                        fight.enemy_damage_taken.get(target, 0) + amount
                    )
                    other_ally_caster = (
                        fight.last_caster
                        if (
                            fight.last_caster is not None
                            and self._is_player(fight.last_caster, fight)
                            and not self._is_local_player(fight.last_caster, fight)
                        )
                        else None
                    )
                    if other_ally_caster is not None:
                        pm_a = self._ensure_party_member(
                            fight,
                            other_ally_caster,
                            fight.ally_breeds.get(other_ally_caster),
                        )
                        pm_a.damage_dealt += amount
                        pm_a.hits += 1
                        pm_a.by_element[elem_key] = pm_a.by_element.get(elem_key, 0) + amount
                        sp_nm = fight.last_spell or (proc_tags[-1] if proc_tags else "Ataque")
                        t_act = fight.enemy_damage_by_actor.setdefault(target, {})
                        t_act[pm_a.name] = t_act.get(pm_a.name, 0) + amount
                        t_sp = fight.enemy_damage_by_spell.setdefault(target, {})
                        t_sp[sp_nm] = t_sp.get(sp_nm, 0) + amount
                        if amount > pm_a.best_hit[0]:
                            pm_a.best_hit = (amount, sp_nm)
                        self.session.party_damage[pm_a.name] = (
                            self.session.party_damage.get(pm_a.name, 0) + amount
                        )
                        is_ally_crit = bool(fight.last_cast_crit and fight.last_spell == sp_nm)
                        fight.record_ranking(
                            "damage",
                            pm_a.name,
                            amount,
                            spell=sp_nm,
                            is_crit=is_ally_crit,
                            is_enemy=False,
                        )
                        self._emit_combat_event(
                            "ally_hit",
                            bootstrap=bootstrap,
                            ally=pm_a.name,
                            actor=pm_a.name,
                            spell=sp_nm,
                            target=target,
                            amount=amount,
                            total_damage=pm_a.damage_dealt,
                            is_crit=is_ally_crit,
                            element=elem_key,
                            turn=fight.turns,
                        )
                        return True

                    fight.damage_dealt += amount
                    fight.hits += 1
                    turn.damage_dealt += amount
                    turn.hits += 1
                    self.session.total_damage += amount
                    self.session.total_hits += 1
                    if is_parry:
                        fight.enemy_parries += 1
                        self.session.total_enemy_parries += 1
                    fight.by_element[elem_key] = fight.by_element.get(elem_key, 0) + amount
                    turn.by_element[elem_key] = turn.by_element.get(elem_key, 0) + amount
                    self.session.by_element[elem_key] = (
                        self.session.by_element.get(elem_key, 0) + amount
                    )

                    if fight.last_spell and (
                        fight.last_caster is not None
                        and self._is_player(fight.last_caster, fight)
                    ):
                        spell_label = fight.last_spell
                    elif proc_tags:
                        spell_label = proc_tags[-1]
                    else:
                        spell_label = "Efecto/DoT"

                    local_name = self.player_name or next(iter(fight.players), "Jugador")
                    t_act = fight.enemy_damage_by_actor.setdefault(target, {})
                    t_act[local_name] = t_act.get(local_name, 0) + amount
                    t_sp = fight.enemy_damage_by_spell.setdefault(target, {})
                    t_sp[spell_label] = t_sp.get(spell_label, 0) + amount
                    pm_l = self._ensure_party_member(
                        fight,
                        local_name,
                        fight.ally_breeds.get(local_name) or self.player_breed,
                    )
                    pm_l.damage_dealt += amount
                    pm_l.hits += 1
                    pm_l.by_element[elem_key] = pm_l.by_element.get(elem_key, 0) + amount
                    if amount > pm_l.best_hit[0]:
                        pm_l.best_hit = (amount, spell_label)
                    self.session.party_damage[pm_l.name] = (
                        self.session.party_damage.get(pm_l.name, 0) + amount
                    )

                    for sp_map in (fight.spells, turn.spells, self.session.spells):
                        sp = sp_map.setdefault(spell_label, SpellStats())
                        sp.hits += 1
                        sp.damage += amount
                        sp.by_element[elem_key] = sp.by_element.get(elem_key, 0) + amount
                        if amount > sp.max_hit:
                            sp.max_hit = amount
                    if (
                        turn.cast_list
                        and turn.cast_list[-1].spell == spell_label
                        and fight.last_spell == spell_label
                    ):
                        tc = turn.cast_list[-1]
                        tc.damage += amount
                        tc.hits += 1
                        tc.by_element[elem_key] = tc.by_element.get(elem_key, 0) + amount
                    else:
                        turn.cast_list.append(
                            TurnCast(
                                spell=spell_label,
                                damage=amount,
                                hits=1,
                                is_crit=bool(fight.last_cast_crit and fight.last_spell == spell_label),
                                by_element={elem_key: amount},
                            )
                        )

                    prev_fight_best = fight.best_hit[0]
                    is_new_best = amount > prev_fight_best and prev_fight_best > 0
                    if amount > fight.best_hit[0]:
                        fight.best_hit = (amount, spell_label, target)
                        fight.best_hit_element = elem_key
                    if amount > turn.best_hit[0]:
                        turn.best_hit = (amount, spell_label, target)
                        turn.best_hit_element = elem_key
                    if amount > self.session.best_hit[0]:
                        self.session.best_hit = (amount, spell_label, target)
                        self.session.best_hit_element = elem_key
                    is_loc_crit = bool(fight.last_cast_crit and fight.last_spell == spell_label)
                    fight.record_ranking(
                        "damage",
                        local_name,
                        amount,
                        spell=spell_label,
                        is_crit=is_loc_crit,
                        is_enemy=False,
                    )
                    self._emit_combat_event(
                        "player_hit",
                        bootstrap=bootstrap,
                        actor=local_name,
                        spell=spell_label,
                        target=target,
                        amount=amount,
                        total_damage=pm_l.damage_dealt,
                        element=elem_key,
                        is_crit=is_loc_crit,
                        is_best_hit=is_new_best,
                        turn=fight.turns,
                    )
                return True
            if sign == "+" and is_player_target:
                pm_t = self._ensure_party_member(
                    fight, target, fight.ally_breeds.get(target)
                )
                pm_t.healing_received += amount
                if fight.last_caster and self._is_player(fight.last_caster, fight):
                    healer = self._ensure_party_member(
                        fight,
                        fight.last_caster,
                        fight.ally_breeds.get(fight.last_caster),
                    )
                    healer.healing_done += amount
                    self.session.party_healing[healer.name] = (
                        self.session.party_healing.get(healer.name, 0) + amount
                    )
                if is_local_target:
                    fight.healing += amount
                    turn.healing += amount
                    self.session.total_healing += amount
                    self._emit_floating_delta("heal", amount, bootstrap=bootstrap)
                    if not (fight.last_caster and self._is_player(fight.last_caster, fight)):
                        pm_t.healing_done += amount
                        self.session.party_healing[pm_t.name] = (
                            self.session.party_healing.get(pm_t.name, 0) + amount
                        )
                healer_name = fight.last_caster or target
                fight.record_ranking(
                    "heal",
                    healer_name,
                    amount,
                    is_enemy=bool(fight.last_caster and not self._is_player(fight.last_caster, fight)),
                )
                self._emit_combat_event(
                    "heal",
                    bootstrap=bootstrap,
                    target=target,
                    healer=healer_name,
                    amount=amount,
                    is_local=is_local_target,
                    turn=fight.turns,
                )
                return True
            if sign == "+" and not is_player_target:
                healer_name = fight.last_caster or target
                fight.record_ranking(
                    "heal",
                    healer_name,
                    amount,
                    is_enemy=not self._is_player(healer_name, fight),
                )
                return True
            return False

        m_armor = _ARMOR_RE.match(msg)
        if m_armor:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, raw_amt = m_armor.groups()
            if self._is_ally_summon(target, fight):
                return False
            amt = _parse_int(raw_amt)
            if self._is_player(target, fight):
                pm_a = self._ensure_party_member(
                    fight, target, fight.ally_breeds.get(target)
                )
                pm_a.armor += amt
                is_loc = self._is_local_player(target, fight)
                if is_loc:
                    fight.armor += amt
                    fight.local_armor_pool += amt
                    fight.current_turn.armor += amt
                    self.session.total_armor += amt
                    self._emit_floating_delta("armor", amt, bootstrap=bootstrap)
                caster_nm = (
                    fight.last_caster
                    if fight.last_caster and self._is_player(fight.last_caster, fight)
                    else target
                )
                fight.record_ranking("armor", caster_nm, amt, is_enemy=False)
                self._emit_combat_event(
                    "armor",
                    bootstrap=bootstrap,
                    target=target,
                    caster=caster_nm,
                    amount=amt,
                    is_local=is_loc,
                    turn=fight.turns,
                )
                return True
            en_caster = (
                fight.last_caster
                if fight.last_caster and not self._is_player(fight.last_caster, fight)
                else target
            )
            fight.record_ranking("armor", en_caster, amt, is_enemy=True)
            return True

        m_ko = _KO_RE.match(msg)
        if m_ko:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target = m_ko.group(1).strip()
            if self._is_ally_summon(target, fight):
                for k in [k for k in fight.active_states if k[0] == target]:
                    fight.active_states.pop(k, None)
                return False
            if self._is_player(target, fight):
                pm_k = self._ensure_party_member(
                    fight, target, fight.ally_breeds.get(target)
                )
                pm_k.ko = True
                cur_t = fight.current_turn
                if cur_t is not None and target not in cur_t.deaths:
                    cur_t.deaths.append(target)
                if self._is_local_player(target, fight):
                    fight.player_ko = True
                    self._emit_combat_event("player_ko", bootstrap=bootstrap, turn=fight.turns)
                else:
                    self._emit_combat_event(
                        "ally_ko", bootstrap=bootstrap, ally=target, turn=fight.turns
                    )
            else:
                fight.kills += 1
                self.session.kills += 1
                fight.enemy_ko_counts[target] = fight.enemy_ko_counts.get(target, 0) + 1
                if target in fight.remaining_initial_enemies:
                    fight.remaining_initial_enemies.remove(target)
                for k in [k for k in fight.active_states if k[0] == target]:
                    fight.active_states.pop(k, None)
                recent_cast = (
                    fight.last_caster is not None
                    and self._is_player(fight.last_caster, fight)
                    and (
                        ts is None
                        or fight.last_cast_ts is None
                        or (ts - fight.last_cast_ts) <= 3.5
                    )
                )
                self._emit_combat_event(
                    "enemy_ko",
                    bootstrap=bootstrap,
                    target=target,
                    killer=fight.last_caster if recent_cast else "",
                    turn=fight.turns,
                    kills=fight.kills,
                )
            return True

        m_rm = _STATE_REMOVE_RE.match(msg)
        if m_rm:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target = m_rm.group(1).strip()
            if self._is_ally_summon(target, fight):
                return False
            sname = m_rm.group(2).strip()
            key = (target, sname.lower())
            removed = fight.active_states.pop(key, None)
            if removed is not None:
                self._record_state_expired(
                    fight,
                    target,
                    removed.name,
                    removed.is_player,
                    parse_clock(line),
                    bootstrap=bootstrap,
                )
                return True
            return False

        m_set = _STATE_SET_RE.match(msg)
        if m_set:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, sname, raw_lvl = m_set.groups()
            target = target.strip()
            if self._is_ally_summon(target, fight):
                return False
            sname = sname.strip()
            lvl = int(raw_lvl)
            key = (target, sname.lower())
            if lvl <= 0:
                removed = fight.active_states.pop(key, None)
                if removed is not None:
                    self._record_state_expired(
                        fight, target, removed.name, removed.is_player, parse_clock(line), bootstrap=bootstrap
                    )
                return True
            st = fight.active_states.get(key)
            if st is None:
                st = ActiveState(
                    target=target,
                    is_player=self._is_player(target, fight),
                    name=sname,
                    level=lvl,
                    applied_turn=fight.turns,
                    last_clock=parse_clock(line),
                )
                fight.active_states[key] = st
            else:
                st.name = sname
                st.level = lvl
                st.is_player = self._is_player(target, fight)
                st.applied_turn = fight.turns
                st.last_clock = parse_clock(line)
            self._apply_rule_to_state(st, reset_remaining=True)
            self._check_state_alert(fight, st, bootstrap=bootstrap)
            is_loc_st = self._is_local_player(target, fight)
            if is_loc_st or self.is_owned_hero(target, fight):
                self._emit_combat_event(
                    "player_state",
                    bootstrap=bootstrap,
                    name=sname,
                    level=lvl,
                    delta=0,
                    is_aura=False,
                    actor=target,
                    breed_id=fight.ally_breeds.get(target) or (self.player_breed if is_loc_st else None),
                    is_hero=not is_loc_st,
                )
            return True

        m_delta = _STATE_DELTA_RE.match(msg)
        if m_delta:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, sname, raw_delta = m_delta.groups()
            target = target.strip()
            if self._is_ally_summon(target, fight):
                return False
            sname = sname.strip()
            delta = int(raw_delta)
            key = (target, sname.lower())
            st = fight.active_states.get(key)
            if st is None:
                if delta <= 0:
                    return False
                st = ActiveState(
                    target=target,
                    is_player=self._is_player(target, fight),
                    name=sname,
                    level=delta,
                    applied_turn=fight.turns,
                    last_clock=parse_clock(line),
                )
                fight.active_states[key] = st
                self._apply_rule_to_state(st, reset_remaining=True)
                self._check_state_alert(fight, st, bootstrap=bootstrap)
                is_loc_d1 = self._is_local_player(target, fight)
                if (is_loc_d1 or self.is_owned_hero(target, fight)) and delta > 0:
                    self._emit_combat_event(
                        "player_state",
                        bootstrap=bootstrap,
                        name=sname,
                        level=st.level,
                        delta=delta,
                        is_aura=False,
                        actor=target,
                        breed_id=fight.ally_breeds.get(target) or (self.player_breed if is_loc_d1 else None),
                        is_hero=not is_loc_d1,
                    )
            else:
                new_lvl = st.level + delta
                if new_lvl <= 0:
                    fight.active_states.pop(key, None)
                    self._record_state_expired(
                        fight, target, st.name, st.is_player, parse_clock(line), bootstrap=bootstrap
                    )
                else:
                    st.level = new_lvl
                    st.applied_turn = fight.turns
                    st.last_clock = parse_clock(line)
                    self._apply_rule_to_state(st, reset_remaining=True)
                    self._check_state_alert(fight, st, bootstrap=bootstrap)
                    is_loc_d2 = self._is_local_player(target, fight)
                    if (is_loc_d2 or self.is_owned_hero(target, fight)) and delta > 0:
                        self._emit_combat_event(
                            "player_state",
                            bootstrap=bootstrap,
                            name=sname,
                            level=st.level,
                            delta=delta,
                            is_aura=False,
                            actor=target,
                            breed_id=fight.ally_breeds.get(target) or (self.player_breed if is_loc_d2 else None),
                            is_hero=not is_loc_d2,
                        )
            return True

        m_aura = _AURA_RE.match(msg)
        if m_aura:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, sname = m_aura.groups()
            target = target.strip()
            if self._is_ally_summon(target, fight):
                return False
            sname = sname.strip()
            if sname.lower().endswith(" aura"):
                sname = sname[:-5].strip()
            key = (target, sname.lower())
            st = fight.active_states.get(key)
            if st is None:
                st = ActiveState(
                    target=target,
                    is_player=self._is_player(target, fight),
                    name=sname,
                    level=1,
                    is_aura=True,
                    applied_turn=fight.turns,
                    last_clock=parse_clock(line),
                )
                fight.active_states[key] = st
            else:
                st.is_aura = True
                st.applied_turn = fight.turns
                st.last_clock = parse_clock(line)
            self._apply_rule_to_state(st, reset_remaining=True)
            is_loc_au = self._is_local_player(target, fight)
            if is_loc_au or self.is_owned_hero(target, fight):
                if "belaura" in sname.lower() or "bellaura" in sname.lower():
                    self._note_turn_actor(fight, target, authoritative=True)
                self._emit_combat_event(
                    "player_state",
                    bootstrap=bootstrap,
                    name=sname,
                    level=st.level,
                    delta=0,
                    is_aura=True,
                    actor=target,
                    breed_id=fight.ally_breeds.get(target) or (self.player_breed if is_loc_au else None),
                    is_hero=not is_loc_au,
                )
            return True

        m_res = _AP_MP_WP_RE.match(msg)
        if m_res:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, raw_val, kind = m_res.groups()
            target = target.strip()
            if self._is_ally_summon(target, fight):
                return False
            self._note_turn_actor(fight, target, authoritative=False)
            val = int(raw_val)
            if val == 0:
                return False
            res_k = {"AP": "PA", "MP": "PM", "WP": "PW"}.get(kind.upper(), kind.upper())
            is_loc_res = self._is_local_player(target, fight)
            is_owned_res = is_loc_res or self.is_owned_hero(target, fight)
            if is_owned_res and val > 0:
                for tag_p in _PAREN_RE.findall(msg):
                    low_p = tag_p.lower()
                    if any(k in low_p for k in ("belaura", "bellaura", "dracón", "dracon")):
                        self._emit_combat_event(
                            "player_state",
                            bootstrap=bootstrap,
                            name=tag_p.strip(),
                            level=val,
                            delta=0,
                            is_aura=False,
                            actor=target,
                            breed_id=fight.ally_breeds.get(target) or (self.player_breed if is_loc_res else None),
                            is_hero=not is_loc_res,
                        )
            if is_loc_res:
                if val > 0:
                    if res_k == "PA":
                        fight.ap_gained += val
                    elif res_k == "PM":
                        fight.mp_gained += val
                    elif res_k == "PW":
                        fight.wp_gained += val
                else:
                    amt = abs(val)
                    if res_k == "PA":
                        fight.ap_lost += amt
                    elif res_k == "PM":
                        fight.mp_lost += amt
                    elif res_k == "PW":
                        fight.wp_lost += amt
                return True
            if not self._is_player(target, fight) and val < 0:
                amt = abs(val)
                if res_k == "PA":
                    fight.ap_removed += amt
                elif res_k == "PM":
                    fight.mp_removed += amt
                elif res_k == "PW":
                    fight.wp_removed += amt
                return True
            return False

        m_mod = _STAT_MOD_RE.match(msg)
        if m_mod:
            fight = self._ensure_fight(ts, line)
            fight.mark_combat_started(ts)
            target, raw_val, _pct, raw_stat = m_mod.groups()
            target = target.strip()
            if self._is_ally_summon(target, fight):
                return False
            val = int(raw_val)
            skey = _normalize_stat_mod_key(raw_stat)
            if val == 0 or not skey:
                return False
            bucket = (
                fight.stat_mods_player
                if self._is_local_player(target, fight)
                else (fight.stat_mods_enemies if not self._is_player(target, fight) else None)
            )
            if bucket is not None:
                # Keep largest signed peak magnitude to avoid false inflation on per-turn aura ticks
                prev_v = bucket.get(skey, 0)
                if abs(val) >= abs(prev_v):
                    bucket[skey] = val
                return True
            return False

        return False

    def _record_drop(self, qty: int, item: str) -> None:
        self.session.drops_count += qty
        self.session.drops_by_item[item] = self.session.drops_by_item.get(item, 0) + qty
        self.session.recent_drops.insert(0, (qty, item))
        del self.session.recent_drops[5:]
        if self.current_fight is not None:
            self.current_fight.drops_count += qty
            self.current_fight.drops.append((qty, item))
            self.current_fight.drops_by_item[item] = (
                self.current_fight.drops_by_item.get(item, 0) + qty
            )
            if (not self.current_fight.is_rift) and _RIFT_ITEM_RE.search(item):
                self.current_fight.is_rift = True
                self.current_fight.rift_waves = max(1, self.current_fight.rift_waves)

    def _handle_game_info(self, msg: str, clock: str = "", ts: float | None = None) -> bool:
        m_kamas = _KAMAS_RE.match(msg)
        if m_kamas:
            verb, raw_amt = m_kamas.groups()
            amt = _parse_int(raw_amt)
            delta = amt if verb in {"ganado", "earned", "gagné", "ganhou"} else -amt
            self.session.kamas += delta
            if self.current_fight is not None:
                self.current_fight.kamas += delta
            return True

        m_drop = _DROP_RE.match(msg)
        if m_drop:
            self._record_drop(int(m_drop.group(1)), m_drop.group(2).strip())
            return True

        m_lost = _ITEM_LOST_RE.match(msg)
        if m_lost:
            qty_l = int(m_lost.group(1))
            nm_l = m_lost.group(2).strip()
            if qty_l > 0 and nm_l:
                self.session.lost_by_item[nm_l] = self.session.lost_by_item.get(nm_l, 0) + qty_l
            return True

        m_pending = _PENDING_DROP_RE.match(msg)
        if m_pending:
            self._record_drop(int(m_pending.group(1)), m_pending.group(2).strip())
            return True

        m_recycle = _RECYCLE_RE.match(msg)
        if m_recycle:
            self.session.recycled_items += int(m_recycle.group(1))
            self.session.recycled_resources += int(m_recycle.group(2))
            return True

        m_chal = _CHALLENGE_RE.match(msg)
        if m_chal:
            lead = m_chal.group(1)
            won = lead in {"Se ha superado", "You have completed", "Você concluiu"} or (
                lead == "Le challenge" and msg.rstrip(".").endswith("est réussi")
            )
            chal_name = m_chal.group(2).strip()
            self.session.challenges_total += 1
            if won:
                self.session.challenges_won += 1
            if self.current_fight is not None:
                self.current_fight.challenges_total += 1
                if won:
                    self.current_fight.challenges_won += 1
                self.current_fight.challenge_names.append((chal_name, won))
                if not won:
                    cur_t = self.current_fight.current_turn
                    if cur_t is not None and chal_name not in cur_t.failed_challenges:
                        cur_t.failed_challenges.append(chal_name)
            self._emit_combat_event("challenge", name=chal_name, won=won)
            return True

        if _QUEST_RE.match(msg):
            self.session.quests_done += 1
            if self.current_fight is not None:
                self.current_fight.quests_done += 1
            return True

        m_gs_rm = _GAME_STATE_REMOVE_RE.match(msg)
        if m_gs_rm:
            target_nm = m_gs_rm.group(1).strip()
            if self.awaiting_character or self.player_name is None:
                self.switch_character(target_nm, keep_active_fight=bool(self.current_fight))
                return True

        m_fj = _FRIEND_JOIN_RE.match(msg)
        if m_fj:
            raw_who = m_fj.group(1).strip()
            char_nm = raw_who.split("(", 1)[0].strip() or raw_who
            meta = raw_who[len(char_nm) :].strip()
            self.friend_presence[char_nm] = ("online", clock, meta)
            self.friend_seq += 1
            low_who = raw_who.lower()
            matched = next((w for w in self.friend_watchlist if w in low_who), None)
            if matched is not None:
                self.chat_alerts.insert(
                    0,
                    ChatAlert(
                        clock=clock,
                        channel="Amigos",
                        sender=char_nm,
                        message=msg.rstrip("."),
                        reason=f"friend:{matched}",
                    ),
                )
                del self.chat_alerts[self._MAX_ALERTS :]
                self.alert_seq += 1
            return True

        m_fl = _FRIEND_LEAVE_RE.match(msg)
        if m_fl:
            raw_who = m_fl.group(1).strip()
            char_nm = raw_who.split("(", 1)[0].strip() or raw_who
            meta = raw_who[len(char_nm) :].strip()
            self.friend_presence[char_nm] = ("offline", clock, meta)
            self.friend_seq += 1
            return True

        m_pj = _PARTY_JOIN_RE.match(msg)
        if m_pj:
            self._note_party_join(m_pj.group(1), ts)
            return False

        return False


def _spell_to_dict(sp: SpellStats) -> dict[str, Any]:
    return {
        "uses": sp.uses,
        "crits": sp.crits,
        "hits": sp.hits,
        "damage": sp.damage,
        "max_hit": sp.max_hit,
        "by_element": dict(sp.by_element),
    }


def _spell_from_dict(raw: Any) -> SpellStats:
    d = raw if isinstance(raw, dict) else {}
    return SpellStats(
        uses=int(d.get("uses", 0) or 0),
        crits=int(d.get("crits", 0) or 0),
        hits=int(d.get("hits", 0) or 0),
        damage=int(d.get("damage", 0) or 0),
        max_hit=int(d.get("max_hit", 0) or 0),
        by_element={str(k): int(v) for k, v in (d.get("by_element") or {}).items()},
    )


def fight_to_dict(fight: FightStats) -> dict[str, Any]:
    """Serialize a completed FightStats record losslessly for JSON persistence."""
    return {
        "fight_id": fight.fight_id,
        "number": fight.number,
        "recorded_at": fight.recorded_at or datetime.now().isoformat(timespec="seconds"),
        "start_clock": fight.start_clock,
        "saved_duration_s": round(
            fight.saved_duration_s if fight.saved_duration_s is not None else fight.duration(),
            2,
        ),
        "placement_phase": fight.placement_phase,
        "players": sorted(fight.players),
        "ally_breeds": dict(fight.ally_breeds),
        "party_members": {
            nm: {
                "name": m.name,
                "breed_id": m.breed_id,
                "is_local_player": m.is_local_player,
                "damage_dealt": m.damage_dealt,
                "damage_taken": m.damage_taken,
                "healing_done": m.healing_done,
                "healing_received": m.healing_received,
                "armor": m.armor,
                "hits": m.hits,
                "casts": m.casts,
                "crits": m.crits,
                "ko": m.ko,
                "best_hit": list(m.best_hit),
                "by_element": dict(m.by_element),
            }
            for nm, m in fight.party_members.items()
        },
        "enemies": sorted(fight.enemies),
        "enemy_breeds": dict(fight.enemy_breeds),
        "enemy_ko_counts": dict(fight.enemy_ko_counts),
        "enemy_damage_taken": dict(fight.enemy_damage_taken),
        "enemy_damage_dealt": dict(fight.enemy_damage_dealt),
        "enemy_damage_by_actor": {
            str(e): {str(a): int(v) for a, v in m.items()}
            for e, m in fight.enemy_damage_by_actor.items()
        },
        "enemy_damage_by_spell": {
            str(e): {str(s): int(v) for s, v in m.items()}
            for e, m in fight.enemy_damage_by_spell.items()
        },
        "initial_enemy_names": list(fight.initial_enemy_names),
        "turns": fight.turns,
        "turn_history": [
            {
                "number": t.number,
                "damage_dealt": t.damage_dealt,
                "damage_taken": t.damage_taken,
                "healing": t.healing,
                "armor": t.armor,
                "hits": t.hits,
                "casts": t.casts,
                "crits": t.crits,
                "best_hit": list(t.best_hit),
                "best_hit_element": t.best_hit_element,
                "by_element": dict(t.by_element),
                "deaths": list(t.deaths),
                "failed_challenges": list(t.failed_challenges),
                "notable_states": list(t.notable_states),
                "spells": {sn: _spell_to_dict(sp) for sn, sp in t.spells.items()},
                "cast_list": [
                    {
                        "s": c.spell,
                        "d": c.damage,
                        "h": c.hits,
                        "c": c.is_crit,
                        "e": dict(c.by_element),
                    }
                    for c in t.cast_list
                ],
            }
            for t in fight.turn_history
        ],
        "damage_dealt": fight.damage_dealt,
        "damage_taken": fight.damage_taken,
        "healing": fight.healing,
        "armor": fight.armor,
        "hits": fight.hits,
        "casts": fight.casts,
        "crits": fight.crits,
        "enemy_parries": fight.enemy_parries,
        "player_parries": fight.player_parries,
        "kills": fight.kills,
        "player_ko": fight.player_ko,
        "ended_counted": fight.ended_counted,
        "best_hit": list(fight.best_hit),
        "best_hit_element": fight.best_hit_element,
        "spells": {sn: _spell_to_dict(sp) for sn, sp in fight.spells.items()},
        "by_element": dict(fight.by_element),
        "incoming_by_source": {sn: _spell_to_dict(sp) for sn, sp in fight.incoming_by_source.items()},
        "last_hits_taken": [list(item) for item in fight.last_hits_taken],
        "xp": fight.xp,
        "level_ups": fight.level_ups,
        "is_rift": bool(fight.is_rift),
        "rift_waves": int(fight.rift_waves),
        "kamas": fight.kamas,
        "challenges_won": fight.challenges_won,
        "challenges_total": fight.challenges_total,
        "challenge_names": [[str(c[0]), bool(c[1])] for c in fight.challenge_names],
        "quests_done": fight.quests_done,
        "drops_count": fight.drops_count,
        "drops": [[int(q), str(nm)] for q, nm in fight.drops],
        "drops_by_item": dict(fight.drops_by_item),
        "ap_removed": fight.ap_removed,
        "mp_removed": fight.mp_removed,
        "wp_removed": fight.wp_removed,
        "ap_gained": fight.ap_gained,
        "mp_gained": fight.mp_gained,
        "wp_gained": fight.wp_gained,
        "ap_lost": fight.ap_lost,
        "mp_lost": fight.mp_lost,
        "wp_lost": fight.wp_lost,
        "stat_mods_player": dict(fight.stat_mods_player),
        "stat_mods_enemies": dict(fight.stat_mods_enemies),
        "build_tag": fight.build_tag,
        "ranking_damage": {
            str(k): [int(v[0]), bool(v[1])] for k, v in fight.ranking_damage.items()
        },
        "ranking_best_crit": [
            int(fight.ranking_best_crit[0]),
            str(fight.ranking_best_crit[1]),
            str(fight.ranking_best_crit[2]),
            bool(fight.ranking_best_crit[3]),
        ],
        "ranking_best_hit": [
            int(fight.ranking_best_hit[0]),
            str(fight.ranking_best_hit[1]),
            str(fight.ranking_best_hit[2]),
            bool(fight.ranking_best_hit[3]),
        ],
        "ranking_best_heal": [
            int(fight.ranking_best_heal[0]),
            str(fight.ranking_best_heal[1]),
            bool(fight.ranking_best_heal[2]),
        ],
        "ranking_best_armor": [
            int(fight.ranking_best_armor[0]),
            str(fight.ranking_best_armor[1]),
            bool(fight.ranking_best_armor[2]),
        ],
    }


def fight_from_dict(data: dict[str, Any]) -> FightStats:
    """Reconstruct a historical FightStats object defensively from serialized JSON."""
    raw_turns = data.get("turn_history") or []
    turns: list[TurnStats] = []
    for td in raw_turns:
        if not isinstance(td, dict):
            continue
        bh = td.get("best_hit") or [0, "", ""]
        turns.append(
            TurnStats(
                number=int(td.get("number", len(turns) + 1) or (len(turns) + 1)),
                damage_dealt=int(td.get("damage_dealt", 0) or 0),
                damage_taken=int(td.get("damage_taken", 0) or 0),
                healing=int(td.get("healing", 0) or 0),
                armor=int(td.get("armor", 0) or 0),
                hits=int(td.get("hits", 0) or 0),
                casts=int(td.get("casts", 0) or 0),
                crits=int(td.get("crits", 0) or 0),
                best_hit=(
                    int(bh[0]) if len(bh) > 0 else 0,
                    str(bh[1]) if len(bh) > 1 else "",
                    str(bh[2]) if len(bh) > 2 else "",
                ),
                best_hit_element=str(td.get("best_hit_element", "") or ""),
                spells={
                    str(sn): _spell_from_dict(sp)
                    for sn, sp in (td.get("spells") or {}).items()
                },
                cast_list=[
                    TurnCast(
                        spell=str(cd.get("s", "")),
                        damage=int(cd.get("d", 0) or 0),
                        hits=int(cd.get("h", 0) or 0),
                        is_crit=bool(cd.get("c", False)),
                        by_element={
                            str(k): int(v) for k, v in (cd.get("e") or {}).items()
                        },
                    )
                    for cd in (td.get("cast_list") or [])
                    if isinstance(cd, dict) and cd.get("s")
                ],
                by_element={
                    str(k): int(v) for k, v in (td.get("by_element") or {}).items()
                },
                deaths=[str(x) for x in (td.get("deaths") or []) if x],
                failed_challenges=[str(x) for x in (td.get("failed_challenges") or []) if x],
                notable_states=[str(x) for x in (td.get("notable_states") or []) if x],
            )
        )

    pm_map: dict[str, PartyMemberStats] = {}
    for nm, md in (data.get("party_members") or {}).items():
        if not isinstance(md, dict):
            continue
        mbh = md.get("best_hit") or [0, ""]
        pm_map[str(nm)] = PartyMemberStats(
            name=str(md.get("name", nm)),
            breed_id=(int(md["breed_id"]) if isinstance(md.get("breed_id"), int) else None),
            is_local_player=bool(md.get("is_local_player", False)),
            damage_dealt=int(md.get("damage_dealt", 0) or 0),
            damage_taken=int(md.get("damage_taken", 0) or 0),
            healing_done=int(md.get("healing_done", 0) or 0),
            healing_received=int(md.get("healing_received", 0) or 0),
            armor=int(md.get("armor", 0) or 0),
            hits=int(md.get("hits", 0) or 0),
            casts=int(md.get("casts", 0) or 0),
            crits=int(md.get("crits", 0) or 0),
            ko=bool(md.get("ko", False)),
            best_hit=(
                int(mbh[0]) if len(mbh) > 0 else 0,
                str(mbh[1]) if len(mbh) > 1 else "",
            ),
            by_element={str(k): int(v) for k, v in (md.get("by_element") or {}).items()},
        )

    fbh = data.get("best_hit") or [0, "", ""]
    dur_raw = data.get("saved_duration_s")
    fight = FightStats(
        fight_id=data.get("fight_id"),
        number=int(data.get("number", 1) or 1),
        active=False,
        placement_phase=bool(data.get("placement_phase", False)),
        start_clock=str(data.get("start_clock", "") or ""),
        recorded_at=str(data.get("recorded_at", "") or ""),
        saved_duration_s=float(dur_raw) if dur_raw is not None else None,
        players={str(x) for x in (data.get("players") or [])},
        ally_breeds={str(k): int(v) for k, v in (data.get("ally_breeds") or {}).items()},
        party_members=pm_map,
        enemies={str(x) for x in (data.get("enemies") or [])},
        enemy_breeds={str(k): int(v) for k, v in (data.get("enemy_breeds") or {}).items()},
        enemy_ko_counts={str(k): int(v) for k, v in (data.get("enemy_ko_counts") or {}).items()},
        enemy_damage_taken={str(k): int(v) for k, v in (data.get("enemy_damage_taken") or {}).items()},
        enemy_damage_dealt={str(k): int(v) for k, v in (data.get("enemy_damage_dealt") or {}).items()},
        enemy_damage_by_actor={
            str(e): {str(a): int(v) for a, v in (m or {}).items()}
            for e, m in (data.get("enemy_damage_by_actor") or {}).items()
            if isinstance(m, dict)
        },
        enemy_damage_by_spell={
            str(e): {str(s): int(v) for s, v in (m or {}).items()}
            for e, m in (data.get("enemy_damage_by_spell") or {}).items()
            if isinstance(m, dict)
        },
        initial_enemy_names=[str(x) for x in (data.get("initial_enemy_names") or [])],
        turns=max(1, int(data.get("turns", len(turns) or 1) or 1)),
        turn_history=turns,
        damage_dealt=int(data.get("damage_dealt", 0) or 0),
        damage_taken=int(data.get("damage_taken", 0) or 0),
        healing=int(data.get("healing", 0) or 0),
        armor=int(data.get("armor", 0) or 0),
        hits=int(data.get("hits", 0) or 0),
        casts=int(data.get("casts", 0) or 0),
        crits=int(data.get("crits", 0) or 0),
        enemy_parries=int(data.get("enemy_parries", 0) or 0),
        player_parries=int(data.get("player_parries", 0) or 0),
        kills=int(data.get("kills", 0) or 0),
        player_ko=bool(data.get("player_ko", False)),
        ended_counted=bool(data.get("ended_counted", True)),
        best_hit=(
            int(fbh[0]) if len(fbh) > 0 else 0,
            str(fbh[1]) if len(fbh) > 1 else "",
            str(fbh[2]) if len(fbh) > 2 else "",
        ),
        best_hit_element=str(data.get("best_hit_element", "") or ""),
        spells={str(sn): _spell_from_dict(sp) for sn, sp in (data.get("spells") or {}).items()},
        by_element={str(k): int(v) for k, v in (data.get("by_element") or {}).items()},
        incoming_by_source={
            str(sn): _spell_from_dict(sp)
            for sn, sp in (data.get("incoming_by_source") or {}).items()
        },
        last_hits_taken=[
            (
                int(it[0]) if len(it) > 0 else 0,
                str(it[1]) if len(it) > 1 else "",
                str(it[2]) if len(it) > 2 else "",
                str(it[3]) if len(it) > 3 else "",
            )
            for it in (data.get("last_hits_taken") or [])
            if isinstance(it, (list, tuple))
        ],
        xp=int(data.get("xp", 0) or 0),
        level_ups=int(data.get("level_ups", 0) or 0),
        is_rift=bool(data.get("is_rift", False)),
        rift_waves=int(data.get("rift_waves", 0) or 0),
        kamas=int(data.get("kamas", 0) or 0),
        challenges_won=int(data.get("challenges_won", 0) or 0),
        challenges_total=int(data.get("challenges_total", 0) or 0),
        challenge_names=[
            (str(c[0]), bool(c[1]))
            for c in (data.get("challenge_names") or [])
            if isinstance(c, (list, tuple)) and len(c) >= 2
        ],
        quests_done=int(data.get("quests_done", 0) or 0),
        drops_count=int(data.get("drops_count", 0) or 0),
        drops=[
            (int(d[0]), str(d[1]))
            for d in (data.get("drops") or [])
            if isinstance(d, (list, tuple)) and len(d) >= 2
        ],
        drops_by_item={str(k): int(v) for k, v in (data.get("drops_by_item") or {}).items()},
        ap_removed=int(data.get("ap_removed", 0) or 0),
        mp_removed=int(data.get("mp_removed", 0) or 0),
        wp_removed=int(data.get("wp_removed", 0) or 0),
        ap_gained=int(data.get("ap_gained", 0) or 0),
        mp_gained=int(data.get("mp_gained", 0) or 0),
        wp_gained=int(data.get("wp_gained", 0) or 0),
        ap_lost=int(data.get("ap_lost", 0) or 0),
        mp_lost=int(data.get("mp_lost", 0) or 0),
        wp_lost=int(data.get("wp_lost", 0) or 0),
        stat_mods_player={
            str(k): int(v) for k, v in (data.get("stat_mods_player") or {}).items()
        },
        stat_mods_enemies={
            str(k): int(v) for k, v in (data.get("stat_mods_enemies") or {}).items()
        },
        build_tag=str(data.get("build_tag", "") or ""),
    )
    raw_rd = data.get("ranking_damage")
    if isinstance(raw_rd, dict):
        for k, v in raw_rd.items():
            if isinstance(v, (list, tuple)) and len(v) >= 2:
                fight.ranking_damage[str(k)] = (int(v[0]), bool(v[1]))
    rbc = data.get("ranking_best_crit")
    if isinstance(rbc, (list, tuple)) and len(rbc) >= 4:
        fight.ranking_best_crit = (int(rbc[0]), str(rbc[1]), str(rbc[2]), bool(rbc[3]))
    rbh = data.get("ranking_best_hit")
    if isinstance(rbh, (list, tuple)) and len(rbh) >= 4:
        fight.ranking_best_hit = (int(rbh[0]), str(rbh[1]), str(rbh[2]), bool(rbh[3]))
    rbhl = data.get("ranking_best_heal")
    if isinstance(rbhl, (list, tuple)) and len(rbhl) >= 3:
        fight.ranking_best_heal = (int(rbhl[0]), str(rbhl[1]), bool(rbhl[2]))
    rba = data.get("ranking_best_armor")
    if isinstance(rba, (list, tuple)) and len(rba) >= 3:
        fight.ranking_best_armor = (int(rba[0]), str(rba[1]), bool(rba[2]))
    if turns:
        fight.current_turn = turns[-1]
    return fight


def load_persisted_history(path: Path) -> dict[str, Any]:
    """Load persisted multi-character combat history JSON safely."""
    p = Path(path)
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_persisted_history(path: Path, state: WakfuState) -> None:
    """Persist per-character fight history atomically to disk as JSON."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    state._sync_active_profile_fields()
    chars_out: dict[str, Any] = {}
    profiles = list(state.characters.values())
    if state._active_profile not in profiles and state._active_profile.fight_history:
        profiles.append(state._active_profile)
    for prof in profiles:
        if not prof.fight_history:
            continue
        chars_out[prof.name] = {
            "breed_id": prof.breed_id,
            "sex": prof.sex,
            "fights": [fight_to_dict(f) for f in prof.fight_history[-state._MAX_HISTORY :]],
        }
    payload = {
        "version": 1,
        "last_character": state.player_name or "",
        "characters": chars_out,
    }
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def export_session_json(state: WakfuState, path: Path) -> None:
    """Export current session summary and completed fight history as JSON."""
    ses = state.session
    payload = {
        "player": state.player_name,
        "breed": state.player_breed,
        "session": {
            "fights": ses.fights,
            "wins": ses.wins,
            "defeats": ses.defeats,
            "kills": ses.kills,
            "total_damage": ses.total_damage,
            "total_damage_taken": ses.total_damage_taken,
            "total_healing": ses.total_healing,
            "total_armor": ses.total_armor,
            "avg_dps": round(ses.avg_dps(), 2),
            "xp": ses.xp,
            "xp_per_hour": round(ses.xp_per_hour(), 1),
            "kamas": ses.kamas,
            "kamas_per_hour": round(ses.kamas_per_hour(), 1),
            "challenges_won": ses.challenges_won,
            "challenges_total": ses.challenges_total,
            "quests_done": ses.quests_done,
            "drops_count": ses.drops_count,
            "drops_by_item": dict(ses.drops_by_item),
            "recycled_items": ses.recycled_items,
            "recycled_resources": ses.recycled_resources,
            "achievements": list(ses.achievements),
            "trades": list(ses.trades),
            "by_element": dict(ses.by_element),
            "spells": {
                k: {
                    "uses": v.uses,
                    "crits": v.crits,
                    "hits": v.hits,
                    "damage": v.damage,
                    "max_hit": v.max_hit,
                    "by_element": dict(v.by_element),
                }
                for k, v in ses.spells.items()
            },
        },
        "fights": [
            {
                "number": f.number,
                "fight_id": f.fight_id,
                "recorded_at": f.recorded_at,
                "clock": f.start_clock,
                "enemies": f.enemy_summary(),
                "outcome": "derrota" if f.player_ko else "victoria",
                "duration_s": round(f.duration(), 2),
                "turns": f.turns,
                "damage_dealt": f.damage_dealt,
                "dps": round(f.dps(), 2),
                "damage_taken": f.damage_taken,
                "healing": f.healing,
                "armor": f.armor,
                "kills": f.kills,
                "xp": f.xp,
                "kamas": f.kamas,
                "drops": list(f.drops),
                "by_element": dict(f.by_element),
                "spells": {
                    k: {"uses": v.uses, "crits": v.crits, "damage": v.damage, "max_hit": v.max_hit}
                    for k, v in f.spells.items()
                },
                "incoming_by_source": {
                    k: {"hits": v.hits, "damage": v.damage, "max_hit": v.max_hit}
                    for k, v in f.incoming_by_source.items()
                },
                "turn_history": [
                    {
                        "turn": t.number,
                        "damage_dealt": t.damage_dealt,
                        "damage_taken": t.damage_taken,
                        "healing": t.healing,
                        "armor": t.armor,
                        "casts": t.casts,
                    }
                    for t in f.turn_history
                ],
            }
            for f in state.fight_history
        ],
    }
    Path(path).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def export_session_csv(state: WakfuState, path: Path) -> None:
    """Export completed fight rows as UTF-8 BOM CSV for Excel compatibility."""
    headers = [
        "numero",
        "hora",
        "enemigos",
        "resultado",
        "duracion_s",
        "turnos",
        "dano",
        "dps",
        "recibido",
        "curas",
        "armadura",
        "bajas",
        "criticos",
        "lanzamientos",
        "xp",
        "kamas",
        "drops",
        "hechizo_top",
    ]
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        for f in state.fight_history:
            top = f.top_spell()
            writer.writerow(
                [
                    f.number,
                    f.start_clock,
                    f.enemy_summary(),
                    "derrota" if f.player_ko else "victoria",
                    round(f.duration(), 2),
                    f.turns,
                    f.damage_dealt,
                    round(f.dps(), 2),
                    f.damage_taken,
                    f.healing,
                    f.armor,
                    f.kills,
                    f.crits,
                    f.casts,
                    f.xp,
                    f.kamas,
                    f.drops_count,
                    top[0] if top else "",
                ]
            )


class LogTailer:
    """Handle-free file tailer that never keeps wakfu.log open between polls."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.offset: int = 0
        self.last_mtime: float = 0.0

    def bootstrap(self, state: WakfuState, max_bytes: int = 262_144) -> None:
        """Seed player/zone and any ongoing fight from the log tail without locking."""
        state.seed_owned_characters_from_log_path(self.path)
        try:
            st = os.stat(self.path)
        except FileNotFoundError:
            self.offset = 0
            self.last_mtime = 0.0
            return

        file_size = st.st_size
        start = max(0, file_size - max_bytes)
        with open(self.path, "rb") as fh:
            if start:
                fh.seek(start)
            data = fh.read()

        if start > 0 and b"\n" in data:
            data = data.split(b"\n", 1)[1]

        lines = data.decode("utf-8", errors="replace").splitlines()
        last_create_idx = -1
        last_end_idx = -1
        for idx, line in enumerate(lines):
            if "CREATION DU COMBAT" in line and _FIGHT_CREATE_RE.search(line):
                last_create_idx = idx
            elif (
                "[FIGHT] End fight with id" in line
                or _is_disconnect_line(line)
                or _WORLD_ENTER_MARKER in line
                or any(
                    tag in line and any(pref in line for pref in _FIGHT_END_PREFIXES)
                    for tag in _COMBAT_TAGS
                )
            ):
                last_end_idx = idx

        if last_create_idx > last_end_idx and last_create_idx >= 0:
            for line in lines[:last_create_idx]:
                self._bootstrap_meta_line(state, line)
            for line in lines[last_create_idx:]:
                state.feed_line(line, bootstrap=False)
            state.combat_events.clear()
        else:
            for line in lines:
                self._bootstrap_meta_line(state, line)

        self.offset = file_size
        self.last_mtime = st.st_mtime

    @staticmethod
    def _bootstrap_meta_line(state: WakfuState, line: str) -> None:
        """Extract only zone and current player identity without populating fight/session stats."""
        if not line or any(sub in line for sub in _SKIP_SUBSTRINGS):
            return
        if _is_disconnect_line(line) or _WORLD_ENTER_MARKER in line:
            state.current_protectors.clear()
            if state.player_name is not None:
                state.awaiting_character = True
                state.version += 1
            return
        if "characterPreferences-" in line:
            m_pref = _CHAR_PREF_RE.search(line)
            if m_pref:
                state.register_owned_character(m_pref.group(1))
            return
        if "achievements" in line.lower() and _ACHIEVEMENTS_DESER_RE.search(line):
            state._confirm_recent_hero_joins(parse_timestamp(line))
            return
        if "on quitte le monde " in line:
            m = _LEFT_WORLD_RE.search(line)
            if m:
                state.last_left_world = int(m.group(1))
                state.current_protectors.clear()
                state.zone_seq += 1
                state.version += 1
        elif "protecteur " in line:
            m = _PROTECTOR_RE.search(line)
            if m:
                pid = int(m.group(1))
                if pid not in state.current_protectors:
                    state.current_protectors.add(pid)
                    state.zone_seq += 1
                    state.version += 1
        elif "[_FL_]" in line:
            m = _FL_RE.search(line)
            if m and m.group(5) == "false":
                name = m.group(2)
                new_breed = int(m.group(3))
                if (
                    state.player_name != name
                    or state.player_breed != new_breed
                    or state.awaiting_character
                ):
                    state.player_name = name
                    state.player_breed = new_breed
                    if (
                        not state.player_sex_detected
                        and new_breed in state._recent_gfx_by_breed
                    ):
                        state.player_sex = state._recent_gfx_by_breed[new_breed]
                        state.player_sex_detected = True
                    state._active_profile.name = name
                    state._sync_active_profile_fields()
                    state.characters = {name: state._active_profile}
                    state.awaiting_character = False
                    state.version += 1
        elif "acteur gfxId=" in line:
            m = _GFX_RE.search(line)
            if m and state._record_gfx(int(m.group(1))):
                state.version += 1
        elif (
            ("Expected exception" in line and "User :" in line)
            or ("[DEATH]" in line and "pour le joueur" in line)
        ):
            m_id = _USER_ERR_RE.search(line) or _DEATH_PLAYER_RE.search(line)
            if m_id:
                uname, ubreed = m_id.groups()
                uname = uname.strip()
                new_breed = _BREED_NAME_TO_ID.get(ubreed)
                if new_breed is not None and (
                    state.player_name is None
                    or state.awaiting_character
                    or (state.player_name == uname and state.player_breed is None)
                ):
                    state.player_name = uname
                    state.player_breed = new_breed
                    state._active_profile.name = uname
                    state._active_profile.breed_id = new_breed
                    state._sync_active_profile_fields()
                    state.characters[uname] = state._active_profile
                    state.awaiting_character = False
                    state.version += 1
        elif (combat_msg := _split_tagged_msg(line, _COMBAT_TAGS)) is not None:
            m_xp = _XP_RE.match(combat_msg)
            if m_xp:
                name = m_xp.group(1).strip()
                state.register_owned_character(name)
                if state.player_name is None or state.awaiting_character:
                    state.player_name = name
                    state._active_profile.name = name
                    state._sync_active_profile_fields()
                    state.characters = {name: state._active_profile}
                    state.awaiting_character = False
                    state.version += 1
        elif (game_msg := _split_tagged_msg(line, _GAME_TAGS)) is not None:
            m_pj = _PARTY_JOIN_RE.match(game_msg)
            if m_pj:
                state._note_party_join(m_pj.group(1), parse_timestamp(line))

    def poll(self, state: WakfuState) -> int:
        """Read complete newly appended lines since last poll and feed them to state."""
        try:
            st = os.stat(self.path)
        except FileNotFoundError:
            return 0

        if st.st_size < self.offset:
            # Log4j rotated or truncated wakfu.log.
            self.offset = 0
        elif st.st_size == self.offset and st.st_mtime == self.last_mtime:
            return 0

        with open(self.path, "rb") as fh:
            fh.seek(self.offset)
            data = fh.read()

        last_nl = data.rfind(b"\n")
        if last_nl == -1:
            return 0

        complete = data[: last_nl + 1]
        self.offset += last_nl + 1
        self.last_mtime = st.st_mtime

        lines = complete.decode("utf-8", errors="replace").splitlines()
        for line in lines:
            state.feed_line(line)
        return len(lines)


def estimate_drops_value(
    drops_by_item: dict[str, int] | None,
    item_prices: dict[str, int] | None,
) -> int:
    """Estimate total kamas value of drops using user-configured per-item manual unit prices."""
    if not drops_by_item or not item_prices:
        return 0
    norm = {str(k).strip().lower(): max(0, int(v)) for k, v in item_prices.items() if str(k).strip()}
    total = 0
    for nm, qty in drops_by_item.items():
        unit = norm.get(str(nm).strip().lower(), 0)
        if unit > 0 and int(qty) > 0:
            total += unit * int(qty)
    return total


def format_discord_party_summary(
    fight: FightStats,
    *,
    local_name: str = "",
    hide_name: bool = False,
    item_prices: dict[str, int] | None = None,
) -> str:
    """Format a Discord-ready Markdown group summary with DPS/heal/armor podium, challenges, and drops."""
    def _mask(nm: str, is_local: bool = False) -> str:
        if hide_name and (is_local or (local_name and nm == local_name)):
            return "Jugador"
        return nm

    dur_s = max(0.0, float(fight.duration()))
    mins, secs = divmod(int(round(dur_s)), 60)
    dur_txt = f"{mins}m {secs:02d}s" if mins else f"{secs}s"
    status = "💀 Derrota" if fight.player_ko else "🏆 Victoria"
    enemies = fight.enemy_summary() or "Combate"
    lines = [
        f"**KrosmoLens · {status} — {enemies}**",
        f"⏱️ `{dur_txt}` · 🔄 `{fight.turns} turnos` · 🎯 Retos: `{fight.challenges_won}/{fight.challenges_total}`",
    ]
    ranked = fight.party_ranking()
    medals = ("🥇", "🥈", "🥉")
    if ranked:
        tot_party_dmg = max(1, sum(m.damage_dealt for m in ranked))
        lines.append("**⚔️ Podio DPS**")
        for idx, m in enumerate(ranked[:3]):
            pct = int(round((m.damage_dealt * 100.0) / tot_party_dmg))
            lines.append(
                f"{medals[idx]} **{_mask(m.name, m.is_local_player)}** — `{m.damage_dealt:,}` ({pct}%)"
            )
        healers = sorted((m for m in ranked if m.healing_done > 0), key=lambda m: -m.healing_done)[:2]
        if healers:
            h_txt = " · ".join(f"{_mask(m.name, m.is_local_player)}: `{m.healing_done:,}`" for m in healers)
            lines.append(f"💚 **Curas:** {h_txt}")
        armors = sorted((m for m in ranked if m.armor > 0), key=lambda m: -m.armor)[:2]
        if armors:
            a_txt = " · ".join(f"{_mask(m.name, m.is_local_player)}: `{m.armor:,}`" for m in armors)
            lines.append(f"🛡️ **Armadura:** {a_txt}")
    else:
        lines.append(f"⚔️ **Daño:** `{fight.damage_dealt:,}` · 💚 **Curas:** `{fight.healing:,}` · 🛡️ **Armadura:** `{fight.armor:,}`")

    if fight.drops_by_item:
        top_drops = sorted(fight.drops_by_item.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
        d_txt = ", ".join(f"{qty}x {nm}" for nm, qty in top_drops)
        est_v = estimate_drops_value(fight.drops_by_item, item_prices)
        val_tail = f" (~`{est_v:,}` k)" if est_v > 0 else ""
        lines.append(f"🎒 **Drops:** {d_txt}{val_tail}")
    if fight.kamas:
        lines.append(f"💰 **Kamas:** `{fight.kamas:+,}`")
    return "\n".join(lines)
