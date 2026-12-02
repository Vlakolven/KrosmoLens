# Guion de Voces — Anunciador de Hitos KrosmoLens

Sistema de **avisos planos por hitos** (cero relleno entre turnos normales).
Solo salta cuando se rompe un récord del combate, cambia el líder de daño o cae un hito real.
Nunca suena al conectar, reconectar o cambiar de personaje sin un combate real en curso.

## Carpetas (`voices/`)
- `voices/events/<categoria>_01.wav` — avisos cortos de anunciador (ej. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).
- Variantes: `<categoria>_01.wav`, `_02.wav`, `_03.wav`… se reproducen **en orden secuencial** (y vuelven a empezar).
- `voices/elements/elem_<elemento>_01.wav` *(opcional)* — respaldo elemental (`elem_agua_01.wav`, etc.).
- `voices/spells/<hechizo>.wav` *(opcional)* — clip exclusivo cuando ese hechizo rompe récord (`hidrolisis.wav`).
- `voices/mobs/<monstruo>.wav` *(opcional)* — clip para jefes o monstruos (`general_crujidor.wav`).
- Prioridad de búsqueda: tus grabaciones en `voices/` siempre ganan a las incluidas en el `.exe`.

> `multikill` salta con 3 o más bajas dentro de una ventana móvil de 15 s.

---

## 1. Inicio, bajas y rachas

### `start_combat` (`voices/events/`)
- `start_combat_01.wav` — *"Comienza el combate."* → `COMIENZA EL COMBATE · {enemigo}`

### `first_blood` (`voices/events/`)
- `first_blood_01.wav` — *"Primera sangre."* → `PRIMERA SANGRE · {actor} → {enemigo}`

### `multikill` (`voices/events/`)
- `multikill_01.wav` — *"Baja múltiple."* → `{multi_label} (T{turno}) · {actor}`

## 2. Récords del combate y liderazgo

### `damage_leader` (`voices/events/`)
- `damage_leader_01.wav` — *"Nuevo líder de daño."* → `LÍDER DE DAÑO · {actor} ({daño})`

### `best_crit` (`voices/events/`)
- `best_crit_01.wav` — *"Nuevo récord de crítico."* → `MEJOR CRÍTICO · {actor} · {daño} ({hechizo})`

### `best_hit` (`voices/events/`)
- `best_hit_01.wav` — *"Nuevo mayor golpe."* → `MAYOR GOLPE · {actor} · {daño} ({hechizo})`

### `best_heal` (`voices/events/`)
- `best_heal_01.wav` — *"Mejor curación del combate."* → `MEJOR CURACIÓN · {actor} · +{daño} PdV`

### `best_armor` (`voices/events/`)
- `best_armor_01.wav` — *"Mejor armadura del combate."* → `MEJOR ARMADURA · {actor} · +{daño}`

## 3. Alertas críticas y progresión

### `ally_ko` (`voices/events/`)
- `ally_ko_01.wav` — *"Aliado fuera de combate."* → `ALIADO K.O. · {aliado} (T{turno})`

### `player_ko` (`voices/events/`)
- `player_ko_01.wav` — *"Has caído en combate."* → `K.O. · Has caído (T{turno})`

### `challenge_won` (`voices/events/`)
- `challenge_won_01.wav` — *"Reto superado."* → `RETO SUPERADO · {reto}`

### `challenge_lost` (`voices/events/`)
- `challenge_lost_01.wav` — *"Reto fallado."* → `RETO FALLADO · {reto}`

### `level_up` (`voices/events/`)
- `level_up_01.wav` — *"Subida de nivel."* → `SUBIDA DE NIVEL · +{n}`

### `pb_record` (`voices/events/`)
- `pb_record_01.wav` — *"Nuevo récord personal."* → `NUEVO PB · {tiempo}`

## 4. Posicionamiento y cierre

### `placement` (`voices/events/`)
- `placement_01.wav` — *"Posicionamiento."* → `POSICIONAMIENTO · {enemigo}`

### `victory` (`voices/events/`)
- `victory_01.wav` — *"Victoria."* → `VICTORIA · {turno}t · {tiempo}`

### `defeat` (`voices/events/`)
- `defeat_01.wav` — *"Derrota."* → `DERROTA · {turno}t · {tiempo}`

**Total de avisos base:** 17 clips cortos.
