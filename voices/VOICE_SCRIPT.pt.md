# Roteiro de Vozes — Anunciador de Marcos KrosmoLens

Sistema de **avisos planos por marcos** (zero enchimento entre turnos comuns).
Só dispara quando um recorde do combate é quebrado, o líder de dano muda ou ocorre um marco real.
Nunca toca ao conectar, reconectar ou trocar de personagem sem um combate real em andamento.

## Pastas (`voices/`)
- `voices/events/<categoria>_01.wav` — avisos curtos do anunciador (ex. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).
- Variantes: `<categoria>_01.wav`, `_02.wav`, `_03.wav`… tocam em **ordem sequencial** (e reiniciam).
- `voices/elements/elem_<elemento>_01.wav` *(opcional)* — reserva elemental (`elem_agua_01.wav`, etc.).
- `voices/spells/<feitiço>.wav` *(opcional)* — clipe exclusivo quando esse feitiço quebra um recorde (`hidrolisis.wav`).
- `voices/mobs/<monstro>.wav` *(opcional)* — clipe para chefes ou monstros (`general_crujidor.wav`).
- Prioridade de busca: suas gravações em `voices/` sempre vencem as incluídas no `.exe`.

> `multikill` dispara com 3 ou mais abates dentro de uma janela móvel de 15 s.

---

## 1. Início, abates e sequências

### `start_combat` (`voices/events/`)
- `start_combat_01.wav` — *"O combate começou."* → `COMBATE INICIADO · {enemigo}`

### `first_blood` (`voices/events/`)
- `first_blood_01.wav` — *"Primeiro abate."* → `PRIMEIRO ABATE · {actor} → {enemigo}`

### `multikill` (`voices/events/`)
- `multikill_01.wav` — *"Abate múltiplo."* → `{multi_label} (T{turno}) · {actor}`

## 2. Recordes do combate e liderança

### `damage_leader` (`voices/events/`)
- `damage_leader_01.wav` — *"Novo líder de dano."* → `LÍDER DE DANO · {actor} ({daño})`

### `best_crit` (`voices/events/`)
- `best_crit_01.wav` — *"Novo recorde de crítico."* → `MELHOR CRÍTICO · {actor} · {daño} ({hechizo})`

### `best_hit` (`voices/events/`)
- `best_hit_01.wav` — *"Novo maior golpe."* → `MAIOR GOLPE · {actor} · {daño} ({hechizo})`

### `best_heal` (`voices/events/`)
- `best_heal_01.wav` — *"Melhor cura do combate."* → `MELHOR CURA · {actor} · +{daño} PV`

### `best_armor` (`voices/events/`)
- `best_armor_01.wav` — *"Melhor armadura do combate."* → `MELHOR ARMADURA · {actor} · +{daño}`

## 3. Alertas críticos e progressão

### `ally_ko` (`voices/events/`)
- `ally_ko_01.wav` — *"Aliado fora de combate."* → `ALIADO K.O. · {aliado} (T{turno})`

### `player_ko` (`voices/events/`)
- `player_ko_01.wav` — *"Você caiu em combate."* → `K.O. · Você caiu (T{turno})`

### `challenge_won` (`voices/events/`)
- `challenge_won_01.wav` — *"Desafio concluído."* → `DESAFIO CONCLUÍDO · {reto}`

### `challenge_lost` (`voices/events/`)
- `challenge_lost_01.wav` — *"Desafio falhou."* → `DESAFIO FALHOU · {reto}`

### `level_up` (`voices/events/`)
- `level_up_01.wav` — *"Subiu de nível."* → `SUBIU DE NÍVEL · +{n}`

### `pb_record` (`voices/events/`)
- `pb_record_01.wav` — *"Novo recorde pessoal."* → `NOVO PB · {tiempo}`

## 4. Posicionamento e encerramento

### `placement` (`voices/events/`)
- `placement_01.wav` — *"Posicionamento."* → `POSICIONAMENTO · {enemigo}`

### `victory` (`voices/events/`)
- `victory_01.wav` — *"Vitória."* → `VITÓRIA · {turno}t · {tiempo}`

### `defeat` (`voices/events/`)
- `defeat_01.wav` — *"Derrota."* → `DERROTA · {turno}t · {tiempo}`

**Total de avisos base:** 17 clipes curtos.
