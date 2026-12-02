# Voice Script — KrosmoLens Milestone Announcer

A **flat milestone announcer** (zero filler between ordinary turns).
It only fires when a fight record is broken, the damage leader changes, or a real milestone happens.
It never plays on login, reconnect or character switch unless a real fight is in progress.

## Folders (`voices/`)
- `voices/events/<category>_01.wav` — short announcer clips (e.g. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).
- Variants: `<category>_01.wav`, `_02.wav`, `_03.wav`… play **in sequential order** (then loop).
- `voices/elements/elem_<element>_01.wav` *(optional)* — elemental fallback (`elem_agua_01.wav`, etc.).
- `voices/spells/<spell>.wav` *(optional)* — exclusive clip when that spell breaks a record (`hidrolisis.wav`).
- `voices/mobs/<monster>.wav` *(optional)* — clip for bosses or monsters (`general_crujidor.wav`).
- Lookup priority: your recordings in `voices/` always win over the ones bundled in the `.exe`.

> `multikill` fires on 3 or more kills inside a rolling 15 s window.

---

## 1. Start, kills and streaks

### `start_combat` (`voices/events/`)
- `start_combat_01.wav` — *"Combat started."* → `COMBAT STARTED · {enemigo}`

### `first_blood` (`voices/events/`)
- `first_blood_01.wav` — *"First blood."* → `FIRST BLOOD · {actor} → {enemigo}`

### `multikill` (`voices/events/`)
- `multikill_01.wav` — *"Multi kill."* → `{multi_label} (T{turno}) · {actor}`

## 2. Fight records and leadership

### `damage_leader` (`voices/events/`)
- `damage_leader_01.wav` — *"New damage leader."* → `DAMAGE LEADER · {actor} ({daño})`

### `best_crit` (`voices/events/`)
- `best_crit_01.wav` — *"New critical record."* → `BEST CRIT · {actor} · {daño} ({hechizo})`

### `best_hit` (`voices/events/`)
- `best_hit_01.wav` — *"New top hit."* → `TOP HIT · {actor} · {daño} ({hechizo})`

### `best_heal` (`voices/events/`)
- `best_heal_01.wav` — *"Best heal of the fight."* → `TOP HEAL · {actor} · +{daño} HP`

### `best_armor` (`voices/events/`)
- `best_armor_01.wav` — *"Best armor of the fight."* → `TOP ARMOR · {actor} · +{daño}`

## 3. Critical alerts and progression

### `ally_ko` (`voices/events/`)
- `ally_ko_01.wav` — *"Ally down."* → `ALLY K.O. · {aliado} (T{turno})`

### `player_ko` (`voices/events/`)
- `player_ko_01.wav` — *"You have fallen."* → `K.O. · You fell (T{turno})`

### `challenge_won` (`voices/events/`)
- `challenge_won_01.wav` — *"Challenge complete."* → `CHALLENGE WON · {reto}`

### `challenge_lost` (`voices/events/`)
- `challenge_lost_01.wav` — *"Challenge failed."* → `CHALLENGE FAILED · {reto}`

### `level_up` (`voices/events/`)
- `level_up_01.wav` — *"Level up."* → `LEVEL UP · +{n}`

### `pb_record` (`voices/events/`)
- `pb_record_01.wav` — *"New personal best."* → `NEW PB · {tiempo}`

## 4. Placement and wrap-up

### `placement` (`voices/events/`)
- `placement_01.wav` — *"Placement phase."* → `PLACEMENT · {enemigo}`

### `victory` (`voices/events/`)
- `victory_01.wav` — *"Victory."* → `VICTORY · {turno}t · {tiempo}`

### `defeat` (`voices/events/`)
- `defeat_01.wav` — *"Defeat."* → `DEFEAT · {turno}t · {tiempo}`

**Total base clips:** 17 short clips.
