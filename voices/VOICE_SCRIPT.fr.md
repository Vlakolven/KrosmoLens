# Script de Voix — Annonceur de Temps Forts KrosmoLens

Système d'**annonces plates par temps forts** (aucun remplissage entre les tours ordinaires).
Il ne se déclenche que lorsqu'un record du combat est battu, que le leader de dégâts change ou qu'un vrai temps fort survient.
Il ne joue jamais à la connexion, à la reconnexion ou au changement de personnage sans combat réel en cours.

## Dossiers (`voices/`)
- `voices/events/<categorie>_01.wav` — courtes annonces (ex. `start_combat_01.wav`, `first_blood_01.wav`, `best_crit_01.wav`).
- Variantes : `<categorie>_01.wav`, `_02.wav`, `_03.wav`… jouées **dans l'ordre séquentiel** (puis on reboucle).
- `voices/elements/elem_<element>_01.wav` *(optionnel)* — repli élémentaire (`elem_agua_01.wav`, etc.).
- `voices/spells/<sort>.wav` *(optionnel)* — clip exclusif quand ce sort bat un record (`hidrolisis.wav`).
- `voices/mobs/<monstre>.wav` *(optionnel)* — clip pour boss ou monstres (`general_crujidor.wav`).
- Priorité de recherche : vos enregistrements dans `voices/` l'emportent toujours sur ceux inclus dans le `.exe`.

> `multikill` se déclenche à 3 éliminations ou plus dans une fenêtre glissante de 15 s.

---

## 1. Début, éliminations et séries

### `start_combat` (`voices/events/`)
- `start_combat_01.wav` — *"Le combat commence."* → `DÉBUT DU COMBAT · {enemigo}`

### `first_blood` (`voices/events/`)
- `first_blood_01.wav` — *"Premier sang."* → `PREMIER SANG · {actor} → {enemigo}`

### `multikill` (`voices/events/`)
- `multikill_01.wav` — *"Multi-élimination."* → `{multi_label} (T{turno}) · {actor}`

## 2. Records du combat et leadership

### `damage_leader` (`voices/events/`)
- `damage_leader_01.wav` — *"Nouveau leader des dégâts."* → `LEADER DÉGÂTS · {actor} ({daño})`

### `best_crit` (`voices/events/`)
- `best_crit_01.wav` — *"Nouveau record de critique."* → `MEILLEUR CRIT · {actor} · {daño} ({hechizo})`

### `best_hit` (`voices/events/`)
- `best_hit_01.wav` — *"Nouveau plus gros coup."* → `PLUS GROS COUP · {actor} · {daño} ({hechizo})`

### `best_heal` (`voices/events/`)
- `best_heal_01.wav` — *"Meilleur soin du combat."* → `MEILLEUR SOIN · {actor} · +{daño} PdV`

### `best_armor` (`voices/events/`)
- `best_armor_01.wav` — *"Meilleure armure du combat."* → `MEILLEURE ARMURE · {actor} · +{daño}`

## 3. Alertes critiques et progression

### `ally_ko` (`voices/events/`)
- `ally_ko_01.wav` — *"Allié hors combat."* → `ALLIÉ K.O. · {aliado} (T{turno})`

### `player_ko` (`voices/events/`)
- `player_ko_01.wav` — *"Vous êtes tombé au combat."* → `K.O. · Hors combat (T{turno})`

### `challenge_won` (`voices/events/`)
- `challenge_won_01.wav` — *"Défi réussi."* → `CHALLENGE RÉUSSI · {reto}`

### `challenge_lost` (`voices/events/`)
- `challenge_lost_01.wav` — *"Défi échoué."* → `CHALLENGE ÉCHOUÉ · {reto}`

### `level_up` (`voices/events/`)
- `level_up_01.wav` — *"Niveau supérieur."* → `NIVEAU SUPÉRIEUR · +{n}`

### `pb_record` (`voices/events/`)
- `pb_record_01.wav` — *"Nouveau record personnel."* → `NOUVEAU PB · {tiempo}`

## 4. Placement et clôture

### `placement` (`voices/events/`)
- `placement_01.wav` — *"Placement."* → `PLACEMENT · {enemigo}`

### `victory` (`voices/events/`)
- `victory_01.wav` — *"Victoire."* → `VICTOIRE · {turno}t · {tiempo}`

### `defeat` (`voices/events/`)
- `defeat_01.wav` — *"Défaite."* → `DÉFAITE · {turno}t · {tiempo}`

**Total d'annonces de base :** 17 courts clips.
