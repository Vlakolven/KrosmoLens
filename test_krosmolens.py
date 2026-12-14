"""Verification suite for KrosmoLens parser, tailer, multi-language i18n, and Wakfu UI."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from art import (
    BREED_NAMES,
    DOFUS_CATALOG,
    LANG_FLAG_PATHS,
    breed_name,
    default_gui_jar_path,
    default_i18n_es_jar_path,
    dofus_accent,
    game_icon_data_uri,
    load_breed_background,
    load_breed_icon,
    load_character_art,
    load_class_info,
    load_dofus_icon,
    load_dofus_qpixmap,
    load_full_character_art,
    load_game_icon,
    load_lang_flag_qpixmap,
    load_spell_icon,
    load_state_icon,
    load_texture_qpixmap,
    pil_to_qpixmap,
    save_dofus_ico,
    state_description,
)
from audio import ensure_defaults, load_config
from i18n import LANGS, set_language, tr
from parser import (
    LogTailer,
    WakfuState,
    default_log_path,
    export_session_csv,
    export_session_json,
)


class TestWakfuParser(unittest.TestCase):
    def setUp(self) -> None:
        set_language("es")

    def test_synthetic_fight_spells_turns_rewards_and_session(self) -> None:
        state = WakfuState()
        lines = [
            " INFO 16:48:01,100 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 16:48:01,105 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1600059900 Belíade del linaje Esmeralda breed : 5941 [-1759218601550532] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (105, 313, -1)}",
            " INFO 16:48:01,106 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1600059900 Huevo marfil breed : 5978 [-1759218601543339] isControlledByAI=true obstacleId : 1 join the fight at {Point3 : (105, 307, -1)}",
            " INFO 16:48:01,110 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1600059900 PlayerOne breed : 20 [6740818] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (111, 310, -1)}",
            " INFO 16:48:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Aurora.",
            " INFO 16:48:03,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo ¡Fondo!. (Crítico)",
            " INFO 16:48:03,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade del linaje Esmeralda: -1.340 PdV  (agua)",
            " INFO 16:48:03,800 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 41 segundos devueltos para el siguiente turno.",
            " INFO 16:48:04,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
            " INFO 16:48:04,300 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade del linaje Esmeralda: -900 PdV  (agua) (¡Anticipación!)",
            " INFO 16:48:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade del linaje Esmeralda lanza el hechizo Pirólisis.",
            " INFO 16:48:05,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade del linaje Esmeralda: -196 PdV  (fuego) (Nogdra)",
            " INFO 16:48:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: -1.251 PdV  (tierra) (¡Anticipación!)",
            " INFO 16:48:06,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +1.266 PdV (neutral) (Esfera de vida)",
            " INFO 16:48:07,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: 1.563 Armadura",
            " INFO 16:48:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Belíade del linaje Esmeralda está fuera de combate!",
            " INFO 16:48:08,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Huevo marfil: está fuera de combate",
            " INFO 16:48:10,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡PlayerOne está K.O.!",
            " INFO 16:48:11,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 15 kamas.",
            " INFO 16:48:11,010 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has perdido 800 kamas.",
            " INFO 16:48:11,015 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Tienes 15 nuevos objetos en espera: Hueso congelado.",
            " INFO 16:48:11,020 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 15x 1 kama de hielo .",
            " INFO 16:48:11,030 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Botas de Gradiatrool .",
            " INFO 16:48:11,040 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Se ha superado el reto Maníaco.",
            " INFO 16:48:11,050 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] No se ha superado el reto Nómada.",
            " INFO 16:48:11,060 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has completado con éxito la misión Linaje Púrpura I.",
            " INFO 16:48:11,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +505.184.785 puntos de XP.  +10 nivel. Próximo nivel en: 63.690.868.",
            " INFO 16:48:11,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Combate terminado, haz clic aquí para abrir la pantalla de fin de combate.",
            " INFO 16:48:11,110 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 1600059900",
        ]
        for line in lines:
            state.feed_line(line)

        self.assertEqual(state.player_name, "PlayerOne")
        self.assertFalse(state.in_fight)
        self.assertEqual(len(state.fight_history), 1)
        fight = state.last_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        self.assertEqual(fight.fight_id, "1600059900")
        self.assertEqual(fight.number, 1)
        self.assertEqual(fight.start_clock, "16:48")
        self.assertEqual(fight.turns, 2)
        self.assertEqual(fight.damage_dealt, 1340 + 900 + 196)
        self.assertEqual(fight.damage_taken, 1251)
        self.assertEqual(fight.healing, 1266)
        self.assertEqual(fight.armor, 1563)
        self.assertEqual(fight.hits, 3)
        self.assertEqual(fight.casts, 3)
        self.assertEqual(fight.crits, 1)
        self.assertEqual(fight.enemy_parries, 1)
        self.assertEqual(fight.player_parries, 1)
        self.assertEqual(fight.kills, 2)
        self.assertTrue(fight.player_ko)
        self.assertEqual(fight.best_hit, (1340, "¡Fondo!", "Belíade del linaje Esmeralda"))

        # Per-spell breakdown including 0-damage buff spell Aurora
        self.assertEqual(fight.spells["Aurora"].uses, 1)
        self.assertEqual(fight.spells["Aurora"].damage, 0)
        self.assertEqual(fight.spells["¡Fondo!"].uses, 1)
        self.assertEqual(fight.spells["¡Fondo!"].crits, 1)
        self.assertEqual(fight.spells["¡Fondo!"].damage, 1340)
        self.assertEqual(fight.spells["Hidrólisis"].uses, 1)
        self.assertEqual(fight.spells["Hidrólisis"].damage, 900)
        self.assertEqual(fight.spells["Nogdra"].uses, 0)
        self.assertEqual(fight.spells["Nogdra"].damage, 196)
        self.assertEqual(fight.by_spell["¡Fondo!"], 1340)
        self.assertEqual(fight.by_element["Agua"], 2240)
        self.assertEqual(fight.by_element["Fuego"], 196)
        self.assertAlmostEqual(fight.duration(), 9.11, places=2)
        self.assertEqual(len(fight.turn_history), 2)
        self.assertEqual(fight.turn_history[0].damage_dealt, 1340)
        self.assertEqual(fight.turn_history[1].damage_dealt, 1096)
        self.assertEqual(fight.turn_history[1].damage_taken, 1251)
        self.assertEqual(fight.turn_history[1].deaths, ["PlayerOne"])
        self.assertEqual(fight.turn_history[1].failed_challenges, ["Nómada"])
        self.assertEqual(fight.last_hits_taken[-1][0], 1251)

        # Per-fight rewards
        self.assertEqual(fight.xp, 505184785)
        self.assertEqual(fight.level_ups, 10)
        self.assertEqual(fight.kamas, -785)
        self.assertEqual(fight.challenges_won, 1)
        self.assertEqual(fight.challenges_total, 2)
        self.assertEqual(fight.quests_done, 1)
        self.assertEqual(fight.drops_count, 31)

        ses = state.session
        self.assertEqual(ses.fights, 1)
        self.assertEqual(ses.wins, 0)
        self.assertEqual(ses.defeats, 1)
        self.assertEqual(ses.total_damage, 2436)
        self.assertEqual(ses.total_damage_taken, 1251)
        self.assertEqual(ses.total_healing, 1266)
        self.assertEqual(ses.total_armor, 1563)
        self.assertEqual(ses.total_casts, 3)
        self.assertEqual(ses.total_crits, 1)
        self.assertEqual(ses.total_turns, 2)
        self.assertEqual(ses.kills, 2)
        self.assertEqual(ses.xp, 505184785)
        self.assertEqual(ses.level_ups, 10)
        self.assertEqual(ses.xp_to_next_level, 63690868)
        self.assertEqual(ses.kamas, -785)
        self.assertEqual(ses.challenges_won, 1)
        self.assertEqual(ses.challenges_total, 2)
        self.assertEqual(ses.quests_done, 1)
        self.assertEqual(ses.drops_count, 31)
        self.assertEqual(ses.recent_drops[0], (1, "Botas de Gradiatrool"))
        self.assertEqual(ses.recent_drops[1], (15, "1 kama de hielo"))
        self.assertEqual(ses.recent_drops[2], (15, "Hueso congelado"))

    def test_final_blow_kill_accuracy_victory_vs_defeat(self) -> None:
        state = WakfuState()
        # Victory where enemy dies from final blow WITHOUT "está fuera de combate"
        for line in (
            " INFO 18:56:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 18:56:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 Belíade Ébano breed : 5944 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 18:56:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 18:56:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Alios.",
            " INFO 18:56:02,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade Ébano: -747 PdV  (tierra)",
            " INFO 18:56:04,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Combate terminado, haz clic aquí para abrir la pantalla de fin de combate.",
            " INFO 18:56:04,010 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 1",
        ):
            state.feed_line(line)

        self.assertEqual(state.last_fight.kills, 1)
        self.assertEqual(state.session.wins, 1)
        self.assertEqual(state.session.kills, 1)

        # Defeat with surviving enemy must NOT inflate kills
        for line in (
            " INFO 18:57:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 18:57:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2 Jefe breed : 99 [-2] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 18:57:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 18:57:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡PlayerOne está K.O.!",
            " INFO 18:57:02,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 2",
        ):
            state.feed_line(line)

        self.assertEqual(state.last_fight.kills, 0)
        self.assertEqual(state.session.defeats, 1)
        self.assertEqual(state.session.kills, 1)

    def test_multi_fight_history_reset_and_session_accumulation(self) -> None:
        state = WakfuState()
        # Fight 1
        for line in (
            " INFO 10:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 10:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=101 Jalató breed : 5 [-10] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 10:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=101 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 10:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
            " INFO 10:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -500 PdV  (agua)",
            " INFO 10:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 20 kamas.",
            " INFO 10:00:02,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +1.000 puntos de XP.  Próximo nivel en: 5.000.",
            " INFO 10:00:02,200 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 101",
        ):
            state.feed_line(line)

        # Out-of-combat reward
        state.feed_line(" INFO 10:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 100 kamas.")
        state.feed_line(" INFO 10:00:05,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +500 puntos de XP.  Próximo nivel en: 4.500.")

        # Fight 2 starts -> current_fight resets cleanly to 0!
        for line in (
            " INFO 10:01:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 10:01:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=102 Tofu breed : 6 [-11] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 10:01:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=102 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
        ):
            state.feed_line(line)

        self.assertTrue(state.in_fight)
        self.assertIsNotNone(state.current_fight)
        assert state.current_fight is not None
        self.assertEqual(state.current_fight.damage_dealt, 0)
        self.assertEqual(state.current_fight.xp, 0)
        self.assertEqual(state.current_fight.kamas, 0)
        self.assertEqual(state.current_fight.spells, {})

        # Fight 2 finishes
        for line in (
            " INFO 10:01:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Alios.",
            " INFO 10:01:01,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Tofu: -300 PdV  (tierra)",
            " INFO 10:01:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +2.000 puntos de XP.  Próximo nivel en: 2.500.",
            " INFO 10:01:02,100 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 102",
        ):
            state.feed_line(line)

        self.assertEqual(len(state.fight_history), 2)
        self.assertEqual(state.fight_history[0].xp, 1000)
        self.assertEqual(state.fight_history[0].kamas, 20)
        self.assertEqual(state.fight_history[0].damage_dealt, 500)
        self.assertEqual(state.fight_history[1].xp, 2000)
        self.assertEqual(state.fight_history[1].kamas, 0)
        self.assertEqual(state.fight_history[1].damage_dealt, 300)

        self.assertEqual(state.session.fights, 2)
        self.assertEqual(state.session.xp, 3500)
        self.assertEqual(state.session.kamas, 120)
        self.assertEqual(state.session.total_damage, 800)
        self.assertEqual(state.session.xp_to_next_level, 2500)

    def test_zone_detection_and_exit(self) -> None:
        state = WakfuState()
        state.feed_line(" INFO 17:13:01,823 [AWT-EventQueue-0] (cll:405) - on quitte le monde 967")
        self.assertEqual(state.last_left_world, 967)
        self.assertEqual(state.current_protectors, set())

        for pid in (357, 358, 355, 356):
            state.feed_line(
                f" INFO 17:13:01,854 [AWT-EventQueue-0] (fzr:263) - Update de la satisfaction du protecteur {pid}. Nouvelle satisfaction : 2"
            )
        self.assertEqual(state.current_protectors, {355, 356, 357, 358})

        state.feed_line(" INFO 17:14:00,000 [AWT-EventQueue-0] (cll:405) - on quitte le monde 1137")
        self.assertEqual(state.current_protectors, set())

    def test_tailer_partial_rotation_handle_free_and_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_file = tmp_path / "wakfu.log"
            log_file.write_text(
                " INFO 16:00:00,000 [AWT-EventQueue-0] (fzr:263) - Update de la satisfaction du protecteur 355. Nouvelle satisfaction : 1\n"
                " INFO 16:00:01,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                " INFO 16:00:01,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=10 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                " WARN 16:00:01,200 [AWT-EventQueue-0] (bxa:67) - acteur gfxId=201 n'a pas une anim AnimStatique02-Debut valide\n"
                " INFO 16:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jefe: -500 PdV  (fuego)\n"
                " INFO 16:00:02,100 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] No se ha superado el reto Nómada.\n",
                encoding="utf-8",
            )

            state = WakfuState()
            tailer = LogTailer(log_file)
            tailer.bootstrap(state)
            self.assertTrue(state.in_fight)
            self.assertEqual(state.player_name, "PlayerOne")
            self.assertEqual(state.player_breed, 20)
            self.assertEqual(state.player_sex, 1)
            self.assertTrue(state.player_sex_detected)
            self.assertEqual(state.current_protectors, {355})
            self.assertIsNotNone(state.current_fight)
            assert state.current_fight is not None
            self.assertEqual(state.current_fight.damage_dealt, 500)
            self.assertEqual(state.current_fight.current_turn.failed_challenges, ["Nómada"])
            # Bootstrap must not queue stale narration events (e.g. first_blood / victory)
            self.assertEqual(state.combat_events, [])

            with open(log_file, "ab") as fh:
                fh.write(b" INFO 16:00:03,000 [AWT-EventQueue-0] (aOr:174) - [Informaci")
            self.assertEqual(tailer.poll(state), 0)

            with open(log_file, "ab") as fh:
                fh.write(b"\xc3\xb3n (combate)] Jefe: -250 PdV  (agua)\n")
            self.assertEqual(tailer.poll(state), 1)
            self.assertEqual(state.current_fight.damage_dealt, 750)

            rotated = tmp_path / "wakfu.log.1"
            os.replace(log_file, rotated)
            log_file.write_text(
                " INFO 16:00:05,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 10\n",
                encoding="utf-8",
            )
            self.assertEqual(tailer.poll(state), 1)
            self.assertFalse(state.in_fight)
            self.assertEqual(state.session.fights, 1)

    def test_real_wakfu_log_readonly_smoke(self) -> None:
        real_log = default_log_path()
        if not real_log.exists():
            self.skipTest("wakfu.log not found on machine")
        state = WakfuState()
        with open(real_log, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                state.feed_line(line)
        self.assertEqual(len(state.fight_history), state.session.fights)
        self.assertGreaterEqual(state.session.kills, 0)
        self.assertGreaterEqual(state.session.total_damage, 0)
        if state.session.fights >= 1:
            self.assertIsNotNone(state.player_name)
            self.assertGreaterEqual(state.session.kills, state.session.wins)

    def test_light_sub_element_tracking_and_ui_coloring(self) -> None:
        state = WakfuState()
        for line in (
            " INFO 16:48:01,100 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 16:48:01,105 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 Belíade Marfil breed : 5945 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 16:48:01,110 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 16:48:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Drosera.",
            " INFO 16:48:02,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade Marfil: -990 PdV  (luz) (Fuego)",
            " INFO 16:48:02,210 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade Marfil: -72 PdV  (luz) (Fuego) (Nogdra)",
            " INFO 16:48:03,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
            " INFO 16:48:03,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Belíade Marfil: -400 PdV  (agua)",
        ):
            state.feed_line(line)

        fight = state.current_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        self.assertEqual(fight.by_element["Luz (Fuego)"], 1062)
        self.assertEqual(fight.by_element["Agua"], 400)
        self.assertEqual(fight.spells["Drosera"].by_element["Luz (Fuego)"], 1062)
        self.assertEqual(fight.spells["Drosera"].dominant_element(), "Luz (Fuego)")
        self.assertEqual(fight.best_hit_element, "Luz (Fuego)")
        self.assertEqual(state.session.best_hit_element, "Luz (Fuego)")

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        elem_html = krosmolens._render_elements_html(fight.by_element, fight.damage_dealt)
        self.assertIn("#f2dc7e", elem_html)
        self.assertIn("#d96b43", elem_html)
        self.assertIn("Fuego", elem_html)

        dmg_html = krosmolens._format_damage_html("990", "Luz (Fuego)")
        self.assertIn("#f2dc7e", dmg_html)
        self.assertIn("#d96b43", dmg_html)
        self.assertIn("Luz", dmg_html)
        self.assertIn("Fuego", dmg_html)

        fview = krosmolens.FightDetailView(show_session_compare=True)
        fview.update_fight(fight, state.session, True, 0.0)
        # Multi-element total damage uses neutral ivory color and lists all contributing elements
        self.assertIn("#f2ead9", fview.dmg_val.text())
        self.assertIn("#d96b43", fview.dmg_sub.text())
        self.assertIn("Fuego", fview.dmg_sub.text())
        self.assertIn("Agua", fview.dmg_sub.text())
        self.assertIn("#f2dc7e", fview.best_val.text())

        sview = krosmolens.SessionTabView()
        sview.update_session(state.session, True, 0.0)
        self.assertIn("#f2ead9", sview.dmg_val.text())
        self.assertIn("#d96b43", sview.best_val.text())
        app.processEvents()

    def test_art_loading_and_custom_image(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication

        _ = QApplication.instance() or QApplication(sys.argv)
        self.assertEqual(breed_name(20), "Belíade")

        with tempfile.TemporaryDirectory() as tmp:
            custom = Path(tmp) / "custom.png"
            Image.new("RGBA", (64, 32), (40, 160, 180, 255)).save(custom)
            img_custom = load_character_art(20, 0, custom_path=str(custom))
            self.assertIsNotNone(img_custom)
            assert img_custom is not None
            pm_custom = pil_to_qpixmap(img_custom)
            self.assertFalse(pm_custom.isNull())
            self.assertEqual((pm_custom.width(), pm_custom.height()), (64, 32))

        jar = default_gui_jar_path()
        if jar.is_file():
            for sex in (0, 1):
                art_img = load_character_art(20, sex=sex, jar_path=jar)
                self.assertIsNotNone(art_img)
                assert art_img is not None
                pm = pil_to_qpixmap(art_img)
                self.assertFalse(pm.isNull())
                self.assertGreater(pm.width(), 100)
            icon_img = load_breed_icon(20, jar_path=jar)
            self.assertIsNotNone(icon_img)

    def test_headless_pyqt_tabs_resize_art_and_modular_panels(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.show()

            with open(log_file, "a", encoding="utf-8") as fh:
                for fid, enemy in ((1, "Jalató"), (2, "Tofu")):
                    fh.write(
                        f" INFO 12:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                        f" INFO 12:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId={fid} {enemy} breed : 5 [-{fid}] isControlledByAI=true obstacleId : -1 join the fight at {{Point3 : (1, 1, 0)}}\n"
                        f" INFO 12:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId={fid} PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {{Point3 : (2, 2, 0)}}\n"
                        f" WARN 12:00:00,100 [AWT-EventQueue-0] (bxa:67) - acteur gfxId=200 n'a pas une anim AnimStatique02-Debut valide\n"
                        f" INFO 12:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                        f" INFO 12:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] {enemy}: -400 PdV  (agua)\n"
                        f" INFO 12:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +100.000 puntos de XP.  Próximo nivel en: 500.000.\n"
                        f" INFO 12:00:02,100 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id {fid}\n"
                    )

            win.tick()
            self.assertEqual(len(win.state.fight_history), 2)
            self.assertEqual(win.module_cards["history"].title_lbl.text(), "Historial (2)")
            self.assertEqual(win.char_banner.class_lbl.text(), "Belíade")
            if default_gui_jar_path().is_file():
                self.assertIsNotNone(win.char_banner._art_pm)

            # Free resize larger and smaller
            win.resize(480, 680)
            app.processEvents()
            self.assertEqual((win.width(), win.height()), (480, 680))
            win.resize(320, 340)
            app.processEvents()
            self.assertEqual((win.width(), win.height()), (320, 340))

            # Docked module cards expand + history detail
            win.focus_module("session")
            self.assertTrue(win.module_cards["session"].is_expanded())
            win.focus_module("history")
            self.assertTrue(win.module_cards["history"].is_expanded())
            win._open_history_detail(0)
            self.assertEqual(win.history_stack.currentIndex(), 1)
            win._close_history_detail()
            self.assertEqual(win.history_stack.currentIndex(), 0)
            win.focus_module("combat")

            # Collapse/expand restores size
            win._toggle_collapse()
            self.assertTrue(win.mini_lbl.isVisible())
            win._toggle_collapse()
            self.assertFalse(win.mini_lbl.isVisible())
            self.assertEqual(win.height(), 340)

            # Spawn detached combat, custom metrics, and note windows
            detached = win._spawn_panel({"kind": "combat"})
            custom = win._spawn_panel(
                {
                    "kind": "custom",
                    "title": "Mi DPS",
                    "metrics": ["art", "combat_dmg", "combat_spells", "xp"],
                }
            )
            note = win._spawn_panel({"kind": "note", "title": "Notas", "text": "Hola Wakfu"})
            self.assertEqual(len(win.child_windows), 3)
            win.tick()
            detached.resize(420, 500)
            custom.resize(350, 380)
            note.editor.setPlainText("Checklist mazmorra")
            note._flush_text()
            app.processEvents()
            win.close()

            cfg_saved = load_config(base / "config.json")
            self.assertEqual(len(cfg_saved["panels"]), 3)

            # Reload into fresh window and verify panels restore cleanly
            win2 = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win2.show()
            self.assertEqual(len(win2.child_windows), 3)
            restored_notes = [
                w for w in win2.child_windows.values() if isinstance(w, krosmolens.WakfuNoteWindow)
            ]
            self.assertEqual(len(restored_notes), 1)
            self.assertEqual(restored_notes[0].editor.toPlainText(), "Checklist mazmorra")
            app.processEvents()
            win2.close()

    def test_minimized_priority_views(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text(
                " INFO 12:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                " INFO 12:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=5 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                " INFO 12:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=5 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                " INFO 12:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                " INFO 12:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -750 PdV  (agua)\n"
                " INFO 12:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 25 kamas.\n"
                " INFO 12:00:02,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +120.000 puntos de XP.  Próximo nivel en: 400.000.\n"
                " INFO 12:00:02,200 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 5\n",
                encoding="utf-8",
            )
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.show()
            win.tick()
            # Replay lines directly via poll by feeding them as new content
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(
                    " INFO 12:05:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                    " INFO 12:05:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=6 Tofu breed : 6 [-6] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                    " INFO 12:05:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=6 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                    " INFO 12:05:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                    " INFO 12:05:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Tofu: -900 PdV  (agua)\n"
                    " INFO 12:05:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 30 kamas.\n"
                    " INFO 12:05:02,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +150.000 puntos de XP.  Próximo nivel en: 250.000.\n"
                    " INFO 12:05:02,200 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 6\n"
                )
            win.tick()

            expanded_h = win.height()
            win._toggle_collapse()
            self.assertTrue(win.mini_banner.isVisible())
            self.assertTrue(win.mini_lbl.isVisible())
            self.assertGreaterEqual(win.height(), 100)
            self.assertLess(win.height(), expanded_h)
            self.assertIn("Combates", win.mini_lbl.text())
            self.assertIn("XP", win.mini_lbl.text())

            w_combat = win._spawn_panel({"kind": "combat"})
            w_session = win._spawn_panel({"kind": "session"})
            w_history = win._spawn_panel({"kind": "history"})
            w_art = win._spawn_panel({"kind": "art"})
            w_custom_a = win._spawn_panel(
                {"kind": "custom", "title": "Solo Dmg", "metrics": ["combat_dmg", "kamas"]}
            )
            w_custom_b = win._spawn_panel(
                {"kind": "custom", "title": "Arte+XP", "metrics": ["art", "xp"]}
            )
            w_note = win._spawn_panel(
                {"kind": "note", "title": "Ruta", "text": "\n<Jefe> & Oro\nSegunda línea\n"}
            )
            win.tick()

            for cw in (w_combat, w_session, w_history, w_art, w_custom_a, w_custom_b, w_note):
                cw._toggle_collapse()

            self.assertIn("Daño", w_combat.mini_lbl.text())
            self.assertIn("Hidrólisis", w_combat.mini_lbl.text())
            self.assertIn("1V", w_session.mini_lbl.text())
            self.assertIn(">1<", w_history.mini_lbl.text())
            self.assertIn("Tofu", w_history.mini_lbl.text())
            self.assertIsNotNone(w_art.mini_banner)
            assert w_art.mini_banner is not None
            self.assertTrue(w_art.mini_banner.isVisible())
            self.assertFalse(w_art.mini_lbl.isVisible())

            self.assertIn("Daño", w_custom_a.mini_lbl.text())
            self.assertIn("Kamas", w_custom_a.mini_lbl.text())
            self.assertNotIn("Retos", w_custom_a.mini_lbl.text())
            self.assertIsNotNone(w_custom_b.mini_banner)
            assert w_custom_b.mini_banner is not None
            self.assertTrue(w_custom_b.mini_banner.isVisible())
            self.assertIn("XP", w_custom_b.mini_lbl.text())

            self.assertIn("&lt;Jefe&gt; &amp; Oro", w_note.mini_lbl.text())
            self.assertIn("+1 línea", w_note.mini_lbl.text())

            app.processEvents()
            win.close()

    def test_post_placement_timer_and_turns_breakdown(self) -> None:
        state = WakfuState()
        for line in (
            " INFO 10:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 10:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 10:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
        ):
            state.feed_line(line)

        fight = state.current_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        self.assertTrue(fight.placement_phase)
        self.assertEqual(fight.combat_duration(live_wall=fight.wall_start + 30.0), 0.0)

        # Transition out of placement when fight initializes fighters
        state.feed_line(
            " INFO 10:00:05,000 [AWT-EventQueue-0] (fgq:99) - Unserializing effects for fighter 1"
        )
        self.assertFalse(fight.placement_phase)
        self.assertGreaterEqual(fight.combat_duration(live_wall=fight.combat_wall_start + 4.0), 3.9)

        # Turn 1 deals damage, then turn rolls over, then enemy hits player
        for line in (
            " INFO 10:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
            " INFO 10:00:06,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -500 PdV  (agua)",
            " INFO 10:00:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 30 segundos devueltos para el siguiente turno.",
            " INFO 10:00:09,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató lanza el hechizo Mordisco.",
            " INFO 10:00:09,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: -220 PdV  (tierra)",
            " INFO 10:00:12,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 77",
        ):
            state.feed_line(line)

        self.assertAlmostEqual(fight.duration(), 7.0, places=2)
        self.assertEqual(fight.turn_history[0].damage_dealt, 500)
        self.assertEqual(fight.turn_history[1].damage_taken, 220)
        self.assertEqual(fight.incoming_by_source["Jalató · Mordisco"].damage, 220)
        self.assertEqual(fight.last_hits_taken[-1][0], 220)

    def test_ranking_round_turn_follows_local_player_turns(self) -> None:
        state = WakfuState()
        state.switch_character("PlayerOne")
        for line in (
            " INFO 10:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 10:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 10:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            # Round 1: player turn
            " INFO 10:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
            " INFO 10:00:06,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: 4 PW (Carga Dracónica)",
            " INFO 10:00:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 30 segundos devueltos para el siguiente turno.",
            # Enemy turn (must NOT advance the round counter)
            " INFO 10:00:09,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató lanza el hechizo Mordisco.",
            " INFO 10:00:09,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: 0 PW (Belaura ébano)",
            " INFO 10:00:11,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 25 segundos devueltos para el siguiente turno.",
            # Round 2: player turn again
            " INFO 10:00:12,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Pirólisis.",
            " INFO 10:00:14,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 20 segundos devueltos para el siguiente turno.",
        ):
            state.feed_line(line)

        fight = state.current_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        snap = fight.ranking_snapshot()
        # Raw per-combatant turn counter = 4 (3 closed + 1 in progress),
        # but the round follows the local player: 2 ends + 1 upcoming turn
        self.assertEqual(snap["turns"], 4)
        self.assertEqual(snap["round_turn"], 3)
        self.assertEqual(fight.local_turn_ends, 2)
        self.assertEqual(fight.last_turn_actor, "PlayerOne")

    def test_economy_alerts_and_export(self) -> None:
        import csv
        import json

        state = WakfuState()
        state.configure_alerts(["archimonstruo", "dungeons"], on_private=True)
        for line in (
            " INFO 11:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 11:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=88 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (0, 0, 0)}",
            " INFO 11:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Pirólisis.",
            " INFO 11:00:05,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 88",
            " INFO 11:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 12.500 kamas.",
            " INFO 11:00:07,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has destruido 58 objetos y has conseguido 43 recursos",
            " INFO 11:00:08,000 [AWT-EventQueue-0] (bXc:100) - ! Achievement unlocked ! : 1542",
            ' INFO 11:00:09,000 [AWT-EventQueue-0] (cYd:10) - [Privado] FROM "Amigo" : vamos a mazmo',
            ' INFO 11:00:10,000 [AWT-EventQueue-0] (cYd:10) - [Privado] TO "Amigo" : voy',
            " INFO 11:00:11,000 [AWT-EventQueue-0] (cYd:10) - [Comercio] Mercader : vendo algo random",
            " INFO 11:00:12,000 [AWT-EventQueue-0] (cYd:10) - [Reclutamiento (ES)] BuscoGrupos : vendo archimonstruo Astrub",
            " INFO 11:00:13,000 [AWT-EventQueue-0] (trd:1) - [Trade] Starting an exchange between PlayerOne (id=1) and Amigo (id=2)",
            " INFO 11:00:13,500 [AWT-EventQueue-0] (trd:2) - [Trade] Le joueur PlayerOne ajoute 2xHueso congelado (refId=123)",
            " INFO 11:00:14,000 [AWT-EventQueue-0] (trd:2) - [Trade] le joueur Amigo donne : 500 kamas",
            " INFO 11:00:15,000 [AWT-EventQueue-0] (trd:3) - [Trade] Ending the exchange",
        ):
            state.feed_line(line)

        ses = state.session
        self.assertEqual(ses.kamas, 12500)
        self.assertGreater(ses.kamas_per_hour(ses.start_wall + 1800.0), 24000.0)
        self.assertEqual(ses.recycled_items, 58)
        self.assertEqual(ses.recycled_resources, 43)
        self.assertEqual(ses.achievements, ["1542"])
        self.assertEqual(len(ses.trades), 1)
        self.assertEqual(len(state.chat_alerts), 2)
        self.assertEqual(state.chat_alerts[0].sender, "BuscoGrupos")
        self.assertEqual(state.chat_alerts[1].channel, "Privado")

        with tempfile.TemporaryDirectory() as tmp:
            jpath = Path(tmp) / "out.json"
            cpath = Path(tmp) / "out.csv"
            export_session_json(state, jpath)
            export_session_csv(state, cpath)

            payload = json.loads(jpath.read_text(encoding="utf-8"))
            self.assertEqual(payload["session"]["kamas"], 12500)
            self.assertEqual(len(payload["fights"]), 1)
            with open(cpath, "r", encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["numero"], "1")
            self.assertEqual(rows[0]["resultado"], "victoria")
            self.assertEqual(rows[0]["turnos"], "1")

    def test_spell_icon_mapping_from_game_jars(self) -> None:
        gui = default_gui_jar_path()
        i18n = default_i18n_es_jar_path()
        if not gui or not i18n or not gui.exists() or not i18n.exists():
            self.skipTest("Wakfu local jars not present")
        img = load_spell_icon("Hidrólisis", gui_jar=gui, i18n_jar=i18n)
        self.assertIsNotNone(img)
        assert img is not None
        self.assertGreaterEqual(img.width, 16)

    def test_new_ui_modules_turn_timer_alerts_and_minimized(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.show()

            # Feed a live placement fight, then start combat, then send an alert
            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(
                    " INFO 13:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                    " INFO 13:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Jefazo breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                    " INFO 13:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                )
            win.tick()
            self.assertIn("Posicionamiento", win.timer_strip.combat_lbl.text())
            self.assertFalse(win.stopwatch.running)

            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(
                    " INFO 13:00:04,000 [AWT-EventQueue-0] (fgq:99) - Unserializing effects for fighter 1\n"
                    " INFO 13:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                    " INFO 13:00:05,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jefazo: -650 PdV  (agua)\n"
                    " INFO 13:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jefazo lanza el hechizo Garra.\n"
                    " INFO 13:00:06,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: -140 PdV  (tierra)\n"
                    ' INFO 13:00:07,000 [AWT-EventQueue-0] (cYd:10) - [Privado] FROM "Tester" : hola\n'
                )
            win.tick()
            self.assertTrue(win.stopwatch.running)
            self.assertIn("Combate", win.timer_strip.combat_lbl.text())
            self.assertEqual(win._unread_alerts, 1)

            w_turn = win._spawn_panel({"kind": "turn"})
            w_timer = win._spawn_panel({"kind": "timer"})
            w_alerts = win._spawn_panel({"kind": "alerts"})
            w_custom = win._spawn_panel(
                {
                    "kind": "custom",
                    "title": "Todo Nuevo",
                    "metrics": ["turn_stats", "timers", "autopsy", "economy"],
                }
            )
            win.tick()
            self.assertEqual(win._unread_alerts, 0)

            for cw in (w_turn, w_timer, w_alerts, w_custom):
                cw._toggle_collapse()

            self.assertIn("T#1", w_turn.mini_lbl.text())
            self.assertIn("650", w_turn.mini_lbl.text())
            self.assertIn("🏰", w_timer.mini_lbl.text())
            self.assertIn("Tester", w_alerts.mini_lbl.text())
            self.assertIn("Rec", w_custom.mini_lbl.text())

            app.processEvents()
            win.close()

    def test_game_icons_and_state_icons_from_jars(self) -> None:
        gui = default_gui_jar_path()
        i18n = default_i18n_es_jar_path()
        if not gui or not i18n or not gui.exists() or not i18n.exists():
            self.skipTest("Wakfu local jars not present")

        for key in ("elem_agua", "elem_fuego", "elem_luz", "armor", "sword", "plus", "dungeon"):
            img = load_game_icon(key, tint="#e8f2f4" if key in ("sword", "plus", "dungeon") else None, jar_path=gui)
            self.assertIsNotNone(img, key)
            assert img is not None
            self.assertEqual(img.width, img.height)

        uri = game_icon_data_uri("elem_agua", size=12)
        self.assertTrue(uri.startswith("data:image/png;base64,"))

        st_img = load_state_icon("Potencia Dracónica", gui_jar=gui, i18n_jar=i18n)
        self.assertIsNotNone(st_img)
        desc = state_description("Preparación", gui_jar=gui, i18n_jar=i18n)
        self.assertIn("Aumenta", desc)

    def test_states_tracking_rules_infinite_and_expiration(self) -> None:
        state = WakfuState()
        state.configure_state_rules(
            {
                "preparación": {"mode": "turns", "turns": 2},
                "bendición marfil": {"mode": "infinite"},
            }
        )
        for line in (
            " INFO 14:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 14:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=101 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 14:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=101 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 14:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: Preparación (+30 niv.)",
            " INFO 14:00:01,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: Bendición Marfil (Niv. 1)",
            " INFO 14:00:01,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: 2 PA (Belaura marfil)",
            " INFO 14:00:01,300 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: Istmo (Niv. 2)",
            " INFO 14:00:01,400 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: Aplica el aura Belaura marfil",
        ):
            state.feed_line(line)

        fight = state.current_fight
        assert fight is not None
        p_map = {st.name: st for st in fight.player_states()}
        e_map = {st.name: st for st in fight.enemy_states()}
        self.assertEqual(p_map["Preparación"].level, 30)
        self.assertEqual(p_map["Preparación"].remaining_turns, 2)
        self.assertEqual(p_map["Bendición Marfil"].duration_mode, "infinite")
        self.assertTrue(p_map["Belaura marfil"].is_aura)
        self.assertNotIn("2 PA (Belaura marfil)", p_map)
        self.assertEqual(e_map["Istmo"].level, 2)
        self.assertEqual(state.state_expire_seq, 0)

        # Turn 1 ends -> Preparación drops to 1t remaining (not expired yet)
        state.feed_line(" INFO 14:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 40 segundos devueltos para el siguiente turno.")
        p_map = {st.name: st for st in fight.player_states()}
        self.assertEqual(p_map["Preparación"].remaining_turns, 1)
        self.assertEqual(state.state_expire_seq, 0)

        # Infinite removal must NOT increment state_expire_seq; turn 2 end expires Preparación
        state.feed_line(" INFO 14:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: ya no se encuentra bajo el estado 'Bendición Marfil'")
        self.assertEqual(state.state_expire_seq, 0)
        state.feed_line(" INFO 14:00:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 35 segundos devueltos para el siguiente turno.")
        self.assertNotIn(("PlayerOne", "preparación"), fight.active_states)
        self.assertEqual(state.state_expire_seq, 1)

        # Duplicate ghost removal does not double-chime; KO clears enemy states; End fight clears remaining
        state.feed_line(" INFO 14:00:09,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: ya no se encuentra bajo el estado 'Preparación'")
        self.assertEqual(state.state_expire_seq, 1)
        state.feed_line(" INFO 14:00:10,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Jalató está fuera de combate!")
        self.assertEqual(fight.enemy_states(), [])
        state.feed_line(" INFO 14:00:11,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 101")
        self.assertEqual(len(fight.active_states), 0)

    def test_detachable_subsection_tree_and_states_ui(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.show()

            with open(log_file, "a", encoding="utf-8") as fh:
                fh.write(
                    " INFO 15:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                    " INFO 15:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=202 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                    " INFO 15:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=202 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                    " INFO 15:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                    " INFO 15:00:02,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -700 PdV  (agua)\n"
                    " INFO 15:00:02,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: Potencia Dracónica (+5 niv.)\n"
                    " INFO 15:00:02,600 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: Istmo (Niv. 1)\n"
                )
            win.tick()
            win.focus_module("states")
            self.assertTrue(win.module_cards["states"].is_expanded())
            self.assertIn("Estados (2)", win.module_cards["states"].title_lbl.text())

            all_sub_kinds = (
                "art_portrait",
                "art_xp",
                "timer_combat",
                "timer_dungeon",
                "combat_kpi",
                "combat_stats",
                "combat_elements",
                "combat_spells",
                "combat_rewards",
                "combat_autopsy",
                "states",
                "states_player",
                "states_enemies",
                "session_kpi",
                "session_combat",
                "session_economy",
                "session_spells",
            )
            spawned = [win._spawn_panel({"kind": k}) for k in all_sub_kinds]
            win.tick()
            for cw in spawned:
                cw._toggle_collapse()

            by_kind = {cw.kind: cw for cw in spawned}
            self.assertIn("XP", by_kind["art_xp"].mini_lbl.text())
            self.assertIn("700", by_kind["combat_kpi"].mini_lbl.text())
            self.assertIn("Potencia Dracónica", by_kind["states_player"].mini_lbl.text())
            self.assertIn("Istmo", by_kind["states_enemies"].mini_lbl.text())
            self.assertIn("Hidrólisis", by_kind["session_spells"].mini_lbl.text())

            app.processEvents()
            win.close()

    def test_dofus_catalog_and_extended_hud_icons(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication

        _ = QApplication.instance() or QApplication(sys.argv)
        gui = default_gui_jar_path()
        if not gui or not gui.exists():
            self.skipTest("Wakfu local gui.jar not present")

        self.assertEqual(len(DOFUS_CATALOG), 6)
        self.assertEqual(
            [d[0] for d in DOFUS_CATALOG],
            ["emeraude", "turquoise", "pourpre", "ocre", "ivoire", "ebene"],
        )
        for dkey, _label, _path, _accent in DOFUS_CATALOG:
            img = load_dofus_icon(dkey, jar_path=gui)
            self.assertIsNotNone(img, dkey)
            assert img is not None
            self.assertEqual((img.width, img.height), (64, 64))
            pm = load_dofus_qpixmap(dkey, 28)
            self.assertIsNotNone(pm)
            assert pm is not None
            self.assertFalse(pm.isNull())
        self.assertEqual(dofus_accent("turquoise"), "#35c0d6")

        for code in LANGS:
            self.assertIn(code, LANG_FLAG_PATHS)
            fpm = load_lang_flag_qpixmap(code, 22, 15, jar_path=gui)
            self.assertIsNotNone(fpm, code)
            assert fpm is not None
            self.assertFalse(fpm.isNull(), code)

        for hkey in ("battle", "history", "chest", "chat", "flag", "compass", "cog", "edit", "male", "female", "collect", "hud_btn_bg"):
            img = load_game_icon(hkey, jar_path=gui)
            self.assertIsNotNone(img, hkey)

    def test_dofus_orb_hub_presets_and_auto_open_on_close_all(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.launch()

            # Orb visible by default; switching Dofus updates config and HUB state
            self.assertTrue(win.orb_window.isVisible())
            win._set_dofus("turquoise")
            cfg_saved = load_config(base / "config.json")
            self.assertEqual(cfg_saved["hub_dofus"], "turquoise")

            # Construct DofusPickerDialog without blocking on exec_ (6 Primordial Dofus + .lnk + Close)
            dlg = krosmolens.DofusPickerDialog(win, win.cfg, win.base_dir, win._set_dofus)
            self.assertGreaterEqual(len(dlg.findChildren(type(win.reset_btn))), 8)
            dlg.close()

            # Closing main window when no widgets are open triggers HUB Central automatically
            win._on_main_close_clicked()
            self.assertFalse(win.isVisible())
            self.assertTrue(win.hub_window.isVisible())
            self.assertIn("Turquesa", win.hub_window.hero_sub_lbl.text())

            # Preset "combat_compact" spawns 4 slim edge widgets and hides HUB + main window
            win._apply_preset("combat_compact")
            self.assertFalse(win.isVisible())
            self.assertFalse(win.hub_window.isVisible())
            self.assertEqual(len(win.child_windows), 4)

            # Closing all widgets individually returns to HUB automatically once the last closes
            for cw in list(win.child_windows.values()):
                cw.close()
            self.assertEqual(len(win.child_windows), 0)
            self.assertTrue(win.hub_window.isVisible())

            # Toggling back to full panel
            win.show_main_window()
            self.assertTrue(win.isVisible())

            app.processEvents()
            win.close()

    def test_full_body_art_backgrounds_ornaments_and_class_info(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication

        _ = QApplication.instance() or QApplication(sys.argv)
        gui = default_gui_jar_path()
        i18n = default_i18n_es_jar_path()
        if not gui or not i18n or not gui.exists() or not i18n.exists():
            self.skipTest("Wakfu local jars not present")

        for bid in (20, 8):
            for sex in (0, 1):
                full_img = load_full_character_art(bid, sex=sex, jar_path=gui)
                self.assertIsNotNone(full_img, (bid, sex))
                assert full_img is not None
                self.assertGreater(full_img.height, 250)
            bg = load_breed_background(bid, jar_path=gui)
            self.assertIsNotNone(bg, bid)

        for tex_name in ("header_small", "fancy_ornament", "hero_border", "achievement_ornament"):
            pm = load_texture_qpixmap(tex_name, jar_path=gui)
            self.assertIsNotNone(pm, tex_name)
            assert pm is not None
            self.assertFalse(pm.isNull(), tex_name)

        for bid in BREED_NAMES:
            info = load_class_info(bid, gui_jar=gui, i18n_jar=i18n)
            self.assertTrue(info["name"], bid)
            self.assertTrue(info["title"], bid)
            self.assertNotIn("[#1]", info["title"])
            self.assertTrue(info["description"], bid)
            self.assertTrue(info["roles"], bid)
            self.assertTrue(info["elements"], bid)

        bel = load_class_info(20, gui_jar=gui, i18n_jar=i18n)
        self.assertEqual(bel["title"], "El Linaje Belíade")
        self.assertIn("dragones", bel["description"].lower())

        fallback = load_class_info(None)
        self.assertEqual(fallback["name"], "Aventurero")

    def test_dock_undock_magnetic_snap_and_showcase_hub(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtCore import QPoint, QRect
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)

        # Pure magnetic snap helper snaps cleanly to adjacent widget edge and screen edge
        sibling = QRect(10, 10, 200, 100)
        snapped = krosmolens.snap_widget_position(
            (180, 90), QPoint(213, 12), [sibling], screen_rect=QRect(0, 0, 1920, 1080)
        )
        self.assertEqual((snapped.x(), snapped.y()), (216, 10))
        scr_snap = krosmolens.snap_widget_position(
            (180, 90), QPoint(14, 13), [], screen_rect=QRect(0, 0, 1920, 1080)
        )
        self.assertEqual((scr_snap.x(), scr_snap.y()), (8, 8))

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text(
                " INFO 16:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                " INFO 16:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=303 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                " INFO 16:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=303 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                " INFO 16:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                " INFO 16:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -500 PdV  (agua)\n",
                encoding="utf-8",
            )
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            win.launch()
            win.tick()

            # Showcase HUB shows full-body hero art, class title, and Spanish lore
            win.show_hub()
            self.assertEqual(win.hub_window.showcase.hero_player_lbl.text(), "PlayerOne")
            self.assertEqual(win.hub_window.showcase.hero_title_lbl.text(), "Belíade · El Linaje Belíade")
            if default_i18n_es_jar_path().is_file():
                self.assertIn("dragones", win.hub_window.showcase.hero_lore_lbl.text().lower())
            if default_gui_jar_path().is_file():
                self.assertIsNotNone(win.hub_window.showcase.stage._hero_pm)
                self.assertIsNotNone(win.hub_window.showcase.stage._bg_pm)

            # Undocking combat hides the card in dock, shows redock bar, spawns floating widget with dock button
            self.assertTrue(win.module_cards["combat"].isVisible())
            floating = win.undock_module("combat")
            self.assertFalse(win.module_cards["combat"].isVisible())
            self.assertTrue(win.redock_bar.isVisible())
            self.assertIsInstance(floating, krosmolens.DetachedModuleWindow)
            self.assertIsNotNone(floating.dock_btn)
            self.assertIn("combat", win.cfg["undocked_modules"])

            # Docking back closes floating widget, restores and expands card cleanly
            win.dock_module(floating.panel_cfg["id"])
            self.assertEqual(len(win.child_windows), 0)
            self.assertTrue(win.module_cards["combat"].isVisible())
            self.assertTrue(win.module_cards["combat"].is_expanded())
            self.assertFalse(win.redock_bar.isVisible())
            self.assertEqual(win.cfg["undocked_modules"], [])

            app.processEvents()
            win.close()

    def test_transparent_widget_mode_and_hub_no_minimize(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text(
                " INFO 17:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                " INFO 17:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=404 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                " INFO 17:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=404 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                " INFO 17:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                " INFO 17:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -550 PdV  (agua)\n",
                encoding="utf-8",
            )
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.launch()
            win.tick()
            win.show_hub()

            # HUB cannot be minimized — only closed via X or Dofus orb
            self.assertFalse(win.hub_window.collapse_btn.isVisible())
            win.hub_window._toggle_collapse()
            self.assertFalse(win.hub_window._collapsed)

            w_combat = win.undock_module("combat")
            win.set_transparent_widgets(True)
            cfg_saved = load_config(base / "config.json")
            self.assertTrue(cfg_saved["transparent_widgets"])
            self.assertTrue(win._transparent_mode)
            self.assertTrue(w_combat._transparent_mode)
            self.assertFalse(win.hub_window._transparent_mode)
            self.assertTrue(win.hub_window.transparent_btn.isChecked())

            # Header chrome is hidden until hovered
            self.assertFalse(w_combat._header_inner.isVisible())
            w_combat._hovered = True
            w_combat._sync_chrome_visibility()
            self.assertTrue(w_combat._header_inner.isVisible())
            w_combat._hovered = False
            w_combat._sync_chrome_visibility()
            self.assertFalse(w_combat._header_inner.isVisible())

            # Verify inner labels & scrollbars retain their colors/QSS (not stripped as QFrame)
            from PyQt5.QtWidgets import QLabel, QScrollArea
            self.assertFalse(any("QFrame {" in lbl.styleSheet() for lbl in w_combat.findChildren(QLabel)))
            self.assertTrue(all("QScrollArea" in sc.styleSheet() for sc in w_combat.findChildren(QScrollArea)))

            # Newly spawned widgets inherit transparent mode automatically
            w_custom = win._spawn_panel({"kind": "custom", "title": "Mini", "metrics": ["combat_dmg"]})
            w_note = win._spawn_panel({"kind": "note", "title": "Nota", "text": "Prueba"})
            self.assertTrue(w_custom._transparent_mode)
            self.assertTrue(w_note._transparent_mode)
            self.assertFalse(w_custom._header_inner.isVisible())

            # Turning off restores solid chrome and card styles cleanly
            win.set_transparent_widgets(False)
            self.assertFalse(win._transparent_mode)
            self.assertFalse(w_combat._transparent_mode)
            self.assertTrue(w_combat._header_inner.isVisible())
            self.assertFalse(win.hub_window.transparent_btn.isChecked())

            app.processEvents()
            win.close()

    def test_bdata_monster_and_item_icons(self) -> None:
        from art import (
            default_bdata_dir,
            default_gui_jar_path,
            default_i18n_es_jar_path,
            load_bellaphone_border_qpixmap,
            load_item_icon,
            load_monster_icon,
        )

        if (
            not default_gui_jar_path().is_file()
            or not default_i18n_es_jar_path().is_file()
            or not default_bdata_dir().is_dir()
        ):
            self.skipTest("Wakfu local jars/bdata not installed on this machine")

        from PyQt5.QtWidgets import QApplication

        _app = QApplication.instance() or QApplication(sys.argv)
        for bid, nm in ((5, "Jalató"), (2074, "Susurrador infantería")):
            img = load_monster_icon(breed_id=bid, name=nm)
            self.assertIsNotNone(img)
            self.assertGreater(img.width, 16)
            self.assertGreater(img.height, 16)

        by_name = load_monster_icon(name="Sargento abanderado")
        self.assertIsNotNone(by_name)

        item_img = load_item_icon("Tejido ópalo")
        self.assertIsNotNone(item_img)
        self.assertEqual(item_img.size, (64, 64))

        border = load_bellaphone_border_qpixmap("emeraude")
        self.assertIsNotNone(border)
        self.assertFalse(border.isNull())

    def test_party_dps_healing_ko_and_solo_isolation(self) -> None:
        state = WakfuState()
        lines = [
            " INFO 19:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 19:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=900 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 19:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=900 AliadoYop breed : 8 [11] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 1, 0)}",
            " INFO 19:00:00,030 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=900 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (3, 1, 0)}",
            " INFO 19:00:00,040 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=900 Crujidor breed : 2093 [-6] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (4, 1, 0)}",
            " INFO 19:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis. (Crítico)",
            " INFO 19:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -900 PdV  (agua)",
            " INFO 19:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Jalató está fuera de combate!",
            " INFO 19:00:03,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] AliadoYop lanza el hechizo Ira de Yopuka.",
            " INFO 19:00:03,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Crujidor: -1.400 PdV  (fuego)",
            " INFO 19:00:04,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Istmo.",
            " INFO 19:00:04,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] AliadoYop: +220 PdV  (agua)",
            " INFO 19:00:06,000 [AWT-EventQueue-0] (fgq:1404) - [FIGHT] End fight with id 900",
            " INFO 19:00:06,100 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 3x Tejido ópalo .",
            " INFO 19:00:06,200 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 2x Tejido ópalo .",
        ]
        for ln in lines:
            state.feed_line(ln)

        self.assertEqual(state.player_name, "PlayerOne")
        self.assertEqual(state.player_breed, 20)
        f = state.last_fight
        self.assertIsNotNone(f)
        self.assertEqual(f.damage_dealt, 900)
        self.assertEqual(f.enemy_ko_counts.get("Jalató"), 1)
        self.assertEqual(f.enemy_ko_counts.get("Crujidor"), 1)
        self.assertEqual(f.primary_enemy(), ("Jalató", 5))
        self.assertEqual(state.session.drops_by_item.get("Tejido ópalo"), 5)

        self.assertEqual(f.party_members["PlayerOne"].damage_dealt, 900)
        self.assertEqual(f.party_members["PlayerOne"].healing_done, 220)
        self.assertEqual(f.party_members["PlayerOne"].crits, 1)
        self.assertEqual(f.party_members["AliadoYop"].damage_dealt, 1400)
        self.assertEqual(f.party_members["AliadoYop"].breed_id, 8)
        self.assertFalse(f.party_members["AliadoYop"].is_local_player)
        self.assertEqual(f.party_ranking()[0].name, "AliadoYop")

    def test_records_splits_and_pb_delta(self) -> None:
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)

            for offset_h, dur_s in ((10, 120), (11, 85)):
                end_m, end_s = divmod(dur_s, 60)
                for ln in (
                    f" INFO {offset_h:02d}:00:00,000 [AWT] - CREATION DU COMBAT",
                    f" INFO {offset_h:02d}:00:00,010 [AWT] - [_FL_] fightId={offset_h} Crujidor breed : 2093 [-6] isControlledByAI=true obstacleId : -1 join the fight",
                    f" INFO {offset_h:02d}:00:00,020 [AWT] - [_FL_] fightId={offset_h} PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight",
                    f" INFO {offset_h:02d}:00:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Istmo.",
                    f" INFO {offset_h:02d}:{end_m:02d}:{end_s:02d},000 [AWT] - [Información (combate)] Crujidor: -800 PdV  (tierra)",
                    f" INFO {offset_h:02d}:{end_m:02d}:{end_s + 1:02d},000 [AWT] - [FIGHT] End fight with id {offset_h}",
                ):
                    win.state.feed_line(ln)
                win.tick()

            recs = win.cfg.get("records", {})
            self.assertIn("fight:Crujidor", recs)
            self.assertEqual(recs["fight:Crujidor"]["runs"], 2)
            self.assertLess(recs["fight:Crujidor"]["best_s"], 90.0)
            self.assertEqual(win._last_pb_fight_num, 2)
            self.assertIn("PB", win.timer_strip.combat_lbl.text())

            # Test live active fight delta display + manual dungeon split + deletion
            for ln in (
                " INFO 12:00:00,000 [AWT] - CREATION DU COMBAT",
                " INFO 12:00:00,010 [AWT] - [_FL_] fightId=12 Crujidor breed : 2093 [-6] isControlledByAI=true obstacleId : -1 join the fight",
                " INFO 12:00:00,020 [AWT] - [_FL_] fightId=12 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight",
                " INFO 12:00:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Istmo.",
                " INFO 12:00:30,000 [AWT] - [Información (combate)] Crujidor: -300 PdV  (tierra)",
            ):
                win.state.feed_line(ln)
            win.tick()
            self.assertIn("(-", win.timer_strip.combat_lbl.text())

            win.stopwatch.accumulated = 245.0
            win._save_dungeon_split()
            self.assertTrue(any(k.startswith("dungeon:") for k in win.cfg["records"]))
            win._delete_record("fight:Crujidor")
            self.assertNotIn("fight:Crujidor", win.cfg["records"])

            app.processEvents()
            win.close()

    def test_click_through_ghost_mode_and_safety(self) -> None:
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.launch()
            win.show_hub()
            w_loot = win.undock_module("loot")

            # Enabling click-through while unlocked does NOT make widget ghost
            win.set_click_through_locked(True)
            self.assertFalse(bool(w_loot.windowFlags() & Qt.WindowTransparentForInput))

            # Locking the floating widget activates ghost click-through; HUB/Orb stay clickable
            w_loot.set_locked(True)
            self.assertTrue(bool(w_loot.windowFlags() & Qt.WindowTransparentForInput))
            win.hub_window.set_locked(True)
            self.assertFalse(bool(win.hub_window.windowFlags() & Qt.WindowTransparentForInput))
            self.assertFalse(bool(win.orb_window.windowFlags() & Qt.WindowTransparentForInput))

            # Emergency unlock clears lock & ghost flags across all widgets
            win.unlock_all_widgets()
            self.assertFalse(w_loot._locked)
            self.assertFalse(bool(w_loot.windowFlags() & Qt.WindowTransparentForInput))

            app.processEvents()
            win.close()

    def test_dashboard_no_overlay_window_mode(self) -> None:
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QApplication, QMainWindow
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text(
                " INFO 20:00:00,000 [AWT] - CREATION DU COMBAT\n"
                " INFO 20:00:00,010 [AWT] - [_FL_] fightId=500 Susurrador infantería breed : 2074 [-5] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:00:00,020 [AWT] - [_FL_] fightId=500 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight\n"
                " INFO 20:00:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                " INFO 20:00:01,500 [AWT] - [Información (combate)] Susurrador infantería: -620 PdV  (agua)\n",
                encoding="utf-8",
            )
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.launch()
            win.undock_module("loot")
            self.assertEqual(len(win.cfg["panels"]), 1)

            dash = win.open_dashboard(hide_overlay=True)
            self.assertIsInstance(dash, QMainWindow)
            self.assertFalse(bool(dash.windowFlags() & Qt.WindowStaysOnTopHint))
            self.assertEqual(dash.windowFlags() & Qt.WindowType_Mask, Qt.Window)
            self.assertTrue(dash.isVisible())
            self.assertFalse(win.isVisible())
            self.assertFalse(win.orb_window.isVisible())
            self.assertFalse(win.hub_window.isVisible())
            self.assertEqual(win.cfg["launch_mode"], "window")
            # Preserves saved floating panel layout when switching back to overlay
            self.assertEqual(len(win.cfg["panels"]), 1)
            import art as _art_dash

            self.assertEqual(dash.top_player_lbl.text(), "PlayerOne")
            self.assertEqual(
                dash.combat_enemy_badge.text(),
                _art_dash.monster_display_name("Susurrador infantería"),
            )

            win.switch_to_overlay_mode()
            self.assertEqual(win.cfg["launch_mode"], "overlay")
            self.assertFalse(dash.isVisible())
            self.assertTrue(win.orb_window.isVisible())
            self.assertTrue(any(w.isVisible() for w in win.child_windows.values()))

            app.processEvents()
            win.close()

    def test_character_switch_per_character_profiles_and_global_session(self) -> None:
        import parser as wp

        st = wp.WakfuState()
        # Dispatch handshake occurs mid-login and must NOT mark disconnect
        st.feed_line(" INFO 20:00:00,000 [Net] - Sending DisconnectionMessage to Servers. Reason : {Dispatch}")
        self.assertFalse(st.awaiting_character)

        # Character 1: PlayerOne (Beliade / breed 20)
        st.feed_line(" INFO 20:00:01,000 [AWT] - CREATION DU COMBAT")
        st.feed_line(" INFO 20:00:01,010 [AWT] - [_FL_] fightId=701 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight")
        st.feed_line(" INFO 20:00:01,020 [AWT] - [_FL_] fightId=701 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight")
        st.feed_line(" INFO 20:00:02,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.")
        st.feed_line(" INFO 20:00:02,200 [AWT] - [Información (combate)] Jalató: -1.500 PdV  (agua)")
        st.feed_line(" INFO 20:00:02,500 [AWT] - [Información (combate)] ¡Jalató está fuera de combate!")
        st.feed_line(" INFO 20:00:03,000 [AWT] - [FIGHT] End fight with id 701")
        st.feed_line(" INFO 20:00:03,100 [AWT] - [Información (combate)] PlayerOne: +12.000 puntos de XP.")
        st.feed_line(" INFO 20:00:03,200 [AWT] - [Información (juego)] Has ganado 500 kamas.")
        st.feed_line(" INFO 20:00:03,300 [AWT] - [Información (juego)] Has recogido 2x Lana de jalató .")

        self.assertEqual(st.player_name, "PlayerOne")
        self.assertEqual(st.player_breed, 20)
        self.assertEqual(st.session.xp, 12000)
        self.assertEqual(st.session.kamas, 500)
        self.assertEqual(st.session.drops_count, 2)
        self.assertEqual(len(st.fight_history), 1)

        # Disconnect / return to character selection (must not emit victory or stale first_blood)
        st.feed_line(" INFO 20:04:00,000 [AWT] - CREATION DU COMBAT")
        st.feed_line(" INFO 20:04:00,010 [AWT] - [_FL_] fightId=799 Tofu breed : 12 [-6] isControlledByAI=true obstacleId : -1 join the fight")
        st.feed_line(" INFO 20:05:00,000 [Net] - Sending DisconnectionMessage to Servers. Reason : {User}")
        st.feed_line(" INFO 20:05:00,200 [AWT] - Unloading All !")
        self.assertTrue(st.awaiting_character)
        self.assertFalse(st.in_fight)
        self.assertIsNone(st.current_fight)
        self.assertEqual(st.combat_events, [])

        # Stray enemy_ko + disconnect in same batch or while awaiting_character must not emit first_blood
        st_iso = WakfuState()
        st_iso.feed_line(" INFO 20:04:00,000 [AWT] - CREATION DU COMBAT")
        st_iso.feed_line(" INFO 20:04:00,010 [AWT] - [_FL_] fightId=799 Tofu breed : 12 [-6] isControlledByAI=true obstacleId : -1 join the fight")
        st_iso.feed_line(" INFO 20:04:01,000 [AWT] - [Información (combate)] ¡Tofu está fuera de combate!")
        st_iso.feed_line(" INFO 20:05:00,000 [Net] - Sending DisconnectionMessage to Servers. Reason : {User}")
        self.assertEqual(st_iso.combat_events, [])
        st_iso.feed_line(" INFO 20:05:05,000 [AWT] - [Información (combate)] ¡Tofu está fuera de combate!")
        self.assertEqual(st_iso.combat_events, [])

        # Bootstrap must not resurrect an abandoned fight followed by a disconnect marker
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "wakfu.log"
            lp.write_text(
                " INFO 20:04:00,000 [AWT] - CREATION DU COMBAT\n"
                " INFO 20:04:00,010 [AWT] - [_FL_] fightId=799 Tofu breed : 12 [-6] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:05:00,000 [Net] - Sending DisconnectionMessage to Servers. Reason : {User}\n",
                encoding="utf-8",
            )
            st_boot = WakfuState()
            LogTailer(lp).bootstrap(st_boot)
            self.assertFalse(st_boot.in_fight)
            self.assertIsNone(st_boot.current_fight)

        # Character 2: AltOcra (Ocra / breed 9)
        st.feed_line(" INFO 20:06:00,000 [AWT] - CREATION DU COMBAT")
        st.feed_line(" INFO 20:06:00,010 [AWT] - [_FL_] fightId=702 Pío breed : 12 [-6] isControlledByAI=true obstacleId : -1 join the fight")
        st.feed_line(" INFO 20:06:00,020 [AWT] - [_FL_] fightId=702 AltOcra breed : 9 [11] isControlledByAI=false obstacleId : -1 join the fight")
        st.feed_line(" INFO 20:06:01,000 [AWT] - [Información (combate)] AltOcra lanza el hechizo Flecha Azotadora.")
        st.feed_line(" INFO 20:06:01,200 [AWT] - [Información (combate)] Pío: -900 PdV  (tierra)")
        st.feed_line(" INFO 20:06:01,500 [AWT] - [Información (combate)] ¡Pío está fuera de combate!")
        st.feed_line(" INFO 20:06:02,000 [AWT] - [FIGHT] End fight with id 702")
        st.feed_line(" INFO 20:06:02,100 [AWT] - [Información (combate)] AltOcra: +4.500 puntos de XP.")
        st.feed_line(" INFO 20:06:02,200 [AWT] - [Información (juego)] Has ganado 350 kamas.")
        st.feed_line(" INFO 20:06:02,300 [AWT] - [Información (juego)] Has recogido 1x Pluma de pío .")

        self.assertFalse(st.awaiting_character)
        self.assertEqual(st.player_name, "AltOcra")
        self.assertEqual(st.player_breed, 9)
        self.assertEqual(st.character_names(), ["PlayerOne", "AltOcra"])
        self.assertEqual(st.session.xp, 4500)
        self.assertEqual(len(st.fight_history), 1)
        self.assertIn("Flecha Azotadora", st.session.spells)
        self.assertNotIn("Hidrólisis", st.session.spells)

        glb = st.global_session_summary()
        self.assertEqual(glb.characters_count, 2)
        self.assertEqual(glb.fights, 2)
        self.assertEqual(glb.kills, 2)
        self.assertEqual(glb.kamas, 850)
        self.assertEqual(glb.drops_count, 3)
        self.assertFalse(hasattr(glb, "xp"))
        per_char = {c["name"]: c for c in glb.per_character}
        self.assertEqual(per_char["PlayerOne"]["xp"], 12000)
        self.assertEqual(per_char["AltOcra"]["xp"], 4500)

        # Manual switch restores PlayerOne's isolated profile and allows per-character reset
        st.switch_character("PlayerOne")
        self.assertEqual(st.player_name, "PlayerOne")
        self.assertEqual(st.session.xp, 12000)
        self.assertEqual(len(st.fight_history), 1)
        st.reset_session(scope="character")
        self.assertEqual(st.session.xp, 0)
        self.assertEqual(len(st.fight_history), 0)
        glb_after = st.global_session_summary()
        self.assertEqual(glb_after.kamas, 350)

    def test_breed_icon_opaque_hud_glyph(self) -> None:
        import art

        jar = art.default_gui_jar_path()
        if not jar.exists():
            self.skipTest("gui.jar de Wakfu no disponible en este entorno")
        img = art.load_breed_icon(20, tint="#f6e092")
        self.assertIsNotNone(img)
        _min_a, max_a = img.getchannel("A").getextrema()
        self.assertGreaterEqual(max_a, 200)

    def test_dashboard_frameless_themed_and_zero_horizontal_overflow(self) -> None:
        import time
        from PyQt5.QtCore import Qt
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            log_file.write_text(
                " INFO 20:00:00,000 [AWT] - CREATION DU COMBAT\n"
                " INFO 20:00:00,010 [AWT] - [_FL_] fightId=801 Jalató breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:00:00,020 [AWT] - [_FL_] fightId=801 PlayerOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight\n"
                " INFO 20:00:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                " INFO 20:00:01,200 [AWT] - [Información (combate)] Jalató: -1.400 PdV  (agua)\n"
                " INFO 20:00:02,000 [AWT] - [FIGHT] End fight with id 801\n"
                " INFO 20:00:02,100 [AWT] - [Información (combate)] PlayerOne: +9.900 puntos de XP.\n"
                " INFO 20:00:02,200 [AWT] - [Información (juego)] Has ganado 400 kamas.\n"
                " INFO 20:01:00,000 [Net] - Sending DisconnectionMessage to Servers. Reason : {User}\n"
                " INFO 20:02:00,000 [AWT] - CREATION DU COMBAT\n"
                " INFO 20:02:00,010 [AWT] - [_FL_] fightId=802 General crujidor susurrado breed : 2142 [-10] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:02:00,020 [AWT] - [_FL_] fightId=802 Crujibola susurrado breed : 2075 [-11] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:02:00,030 [AWT] - [_FL_] fightId=802 Crujibola susurrado breed : 2075 [-12] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:02:00,040 [AWT] - [_FL_] fightId=802 Susurrador abanderado breed : 2074 [-13] isControlledByAI=true obstacleId : -1 join the fight\n"
                " INFO 20:02:00,050 [AWT] - [_FL_] fightId=802 AltOcra breed : 9 [20] isControlledByAI=false obstacleId : -1 join the fight\n"
                " INFO 20:02:01,000 [AWT] - [Información (combate)] AltOcra lanza el hechizo Flecha Explosiva.\n"
                " INFO 20:02:01,200 [AWT] - [Información (combate)] General crujidor susurrado: -2.100 PdV  (fuego)\n",
                encoding="utf-8",
            )
            win.tick()
            dash = win.open_dashboard(hide_overlay=True)
            dash.resize(1060, 720)
            dash.refresh(True, time.monotonic())
            app.processEvents()

            flags = dash.windowFlags()
            self.assertTrue(bool(flags & Qt.FramelessWindowHint))
            self.assertEqual(flags & Qt.WindowType_Mask, Qt.Window)
            self.assertFalse(bool(flags & Qt.WindowStaysOnTopHint))
            self.assertFalse(bool(flags & Qt.WindowTransparentForInput))

            self.assertIsNotNone(dash.title_bar)
            self.assertIsNotNone(dash.min_btn)
            self.assertIsNotNone(dash.max_btn)
            self.assertIsNotNone(dash.close_win_btn)
            self.assertIn("Ankama", dash.ip_footer_lbl.text())
            self.assertTrue(dash.char_selector.isVisible())
            self.assertEqual(dash.char_selector.count(), 2)
            self.assertLessEqual(
                dash.combat_view.width(),
                dash.combat_scroll.viewport().width() + 2,
            )

            dash.upper_deck.select_tab(2)
            app.processEvents()
            self.assertIn("2 PJ", dash.global_session_view.hdr_lbl.text())
            # 2 character cards + trailing stretch item
            self.assertEqual(dash.global_session_view.chars_layout.count(), 3)

            win.select_character_profile("PlayerOne")
            dash.refresh(True, time.monotonic())
            self.assertEqual(dash.top_player_lbl.text(), "PlayerOne")

            app.processEvents()
            win.close()

    def test_multilang_log_parsing_en_fr_pt(self) -> None:
        # English Wakfu log
        st_en = WakfuState()
        for ln in (
            " INFO 10:00:00,000 [AWT] - CREATION DU COMBAT",
            " INFO 10:00:00,010 [AWT] - [_FL_] fightId=901 Gobball breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight",
            " INFO 10:00:00,020 [AWT] - [_FL_] fightId=901 HeroEn breed : 9 [1] isControlledByAI=false obstacleId : -1 join the fight",
            " INFO 10:00:01,000 [AWT] - [Fight Log] HeroEn casts Storm Arrow. (Critical)",
            " INFO 10:00:01,200 [AWT] - [Fight Log] Gobball: -1,250 HP  (air) (Block)",
            " INFO 10:00:01,300 [AWT] - [Fight Log] HeroEn: 300 Armor",
            " INFO 10:00:01,500 [AWT] - [Fight Log] Gobball has left the battle!",
            " INFO 10:00:02,000 [AWT] - [FIGHT] End fight with id 901",
            " INFO 10:00:02,100 [AWT] - [Fight Log] HeroEn: +8,400 XP points.  Next level in: 120,000.",
            " INFO 10:00:02,200 [AWT] - [Game Log] You've earned 250 kamas.",
            " INFO 10:00:02,300 [AWT] - [Game Log] You have picked up 2x Gobball Wool .",
        ):
            st_en.feed_line(ln)
        self.assertEqual(st_en.player_name, "HeroEn")
        self.assertEqual(len(st_en.fight_history), 1)
        f_en = st_en.fight_history[0]
        self.assertEqual(f_en.damage_dealt, 1250)
        self.assertEqual(f_en.armor, 300)
        self.assertEqual(f_en.crits, 1)
        self.assertEqual(f_en.enemy_parries, 1)
        self.assertEqual(f_en.kills, 1)
        self.assertEqual(st_en.session.xp, 8400)
        self.assertEqual(st_en.session.kamas, 250)
        self.assertEqual(st_en.session.drops_count, 2)

        # French Wakfu log
        st_fr = WakfuState()
        for ln in (
            " INFO 11:00:00,000 [AWT] - CREATION DU COMBAT",
            " INFO 11:00:00,010 [AWT] - [_FL_] fightId=902 Bouftou breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight",
            " INFO 11:00:00,020 [AWT] - [_FL_] fightId=902 HeroFr breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight",
            " INFO 11:00:01,000 [AWT] - [Information (combat)] HeroFr lance le sort Hydrolyse.",
            " INFO 11:00:01,200 [AWT] - [Information (combat)] Bouftou: -980 PV  (eau)",
            " INFO 11:00:01,500 [AWT] - [Information (combat)] Bouftou est hors-combat !",
            " INFO 11:00:02,000 [AWT] - [FIGHT] End fight with id 902",
            " INFO 11:00:02,100 [AWT] - [Information (combat)] HeroFr: +5 500 points d'XP.",
            " INFO 11:00:02,200 [AWT] - [Information (jeu)] Vous avez gagné 140 kamas.",
            " INFO 11:00:02,300 [AWT] - [Information (jeu)] Vous avez ramassé 3x Laine de Bouftou .",
        ):
            st_fr.feed_line(ln)
        self.assertEqual(st_fr.player_name, "HeroFr")
        self.assertEqual(st_fr.fight_history[0].damage_dealt, 980)
        self.assertEqual(st_fr.session.xp, 5500)
        self.assertEqual(st_fr.session.kamas, 140)
        self.assertEqual(st_fr.session.drops_count, 3)

        # Portuguese Wakfu log
        st_pt = WakfuState()
        for ln in (
            " INFO 12:00:00,000 [AWT] - CREATION DU COMBAT",
            " INFO 12:00:00,010 [AWT] - [_FL_] fightId=903 Papatudo breed : 5 [-5] isControlledByAI=true obstacleId : -1 join the fight",
            " INFO 12:00:00,020 [AWT] - [_FL_] fightId=903 HeroPt breed : 19 [1] isControlledByAI=false obstacleId : -1 join the fight",
            " INFO 12:00:01,000 [AWT] - [Registro de Lutas] HeroPt lança Flujo.",
            " INFO 12:00:01,200 [AWT] - [Registro de Lutas] Papatudo: -640 PV  (terra) (Parada)",
            " INFO 12:00:01,300 [AWT] - [Registro de Lutas] HeroPt: 180 Armadura",
            " INFO 12:00:01,500 [AWT] - [Registro de Lutas] Papatudo abandonou a batalha!",
            " INFO 12:00:02,000 [AWT] - [FIGHT] End fight with id 903",
            " INFO 12:00:02,100 [AWT] - [Registro de Lutas] HeroPt: +3.200 pontos de EXP.",
            " INFO 12:00:02,200 [AWT] - [Registro de Jogo] Você ganhou 90 kamas.",
            " INFO 12:00:02,300 [AWT] - [Registro de Jogo] Você pegou 1x Lã de Papatudo .",
        ):
            st_pt.feed_line(ln)
        self.assertEqual(st_pt.player_name, "HeroPt")
        self.assertEqual(st_pt.fight_history[0].damage_dealt, 640)
        self.assertEqual(st_pt.fight_history[0].armor, 180)
        self.assertEqual(st_pt.fight_history[0].enemy_parries, 1)
        self.assertEqual(st_pt.session.xp, 3200)
        self.assertEqual(st_pt.session.kamas, 90)
        self.assertEqual(st_pt.session.drops_count, 1)

    def test_ui_language_switching_and_dofus_ico_export(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            dash = win.open_dashboard(hide_overlay=False)
            w_loot = win.undock_module("loot")

            try:
                for code in ("en", "fr", "pt", "es"):
                    win.set_language(code)
                    app.processEvents()
                    self.assertEqual(win.cfg["language"], code)
                    self.assertEqual(win.hub_window.header_title_lbl.text(), tr("hub_title"))
                    self.assertIn(tr("feat_combat"), win.hub_window._featured_btns["combat"].card_title_lbl.text())
                    self.assertEqual(w_loot.header_title_lbl.text(), tr("mod_loot"))
                    self.assertEqual(dash.windowTitle(), tr("dashboard_title"))

                gui = default_gui_jar_path()
                if gui and gui.exists():
                    ico_out = base / "test_turquoise.ico"
                    saved = save_dofus_ico("turquoise", ico_out, jar_path=gui)
                    self.assertIsNotNone(saved)
                    self.assertTrue(ico_out.is_file())
                    self.assertGreater(ico_out.stat().st_size, 100)
                    with Image.open(ico_out) as im:
                        self.assertEqual(im.format, "ICO")
            finally:
                app.processEvents()
                win.close()

    def test_turn_card_redesign_navigation_and_i18n(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")
        st = WakfuState()
        for ln in (
            " INFO 10:00:00,000 [AWT] - CREATION DU COMBAT",
            " INFO 10:00:00,010 [AWT] - [_FL_] fightId=710 Tofu breed : 5 [-1] isControlledByAI=true obstacleId : -1 join",
            " INFO 10:00:00,020 [AWT] - [_FL_] fightId=710 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join",
            " INFO 10:00:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Istmo.",
            " INFO 10:00:01,100 [AWT] - [Información (combate)] Tofu: -500 PdV  (aire)",
            " INFO 10:00:02,000 [AWT] - [Información (combate)] 10 segundos devueltos para el siguiente turno.",
            " INFO 10:00:03,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis. (Crítico)",
            " INFO 10:00:03,100 [AWT] - [Información (combate)] Tofu: -1.400 PdV  (agua)",
            " INFO 10:00:03,200 [AWT] - [Información (combate)] PlayerOne: +240 PdV",
            " INFO 10:00:03,300 [AWT] - [Información (combate)] PlayerOne: 180 Armadura",
            " INFO 10:00:04,000 [AWT] - [Información (combate)] 15 segundos devueltos para el siguiente turno.",
            " INFO 10:00:05,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Ánima.",
            " INFO 10:00:05,100 [AWT] - [Información (combate)] Tofu: -800 PdV  (tierra)",
            " INFO 10:00:06,000 [AWT] - [FIGHT] End fight with id 710",
        ):
            st.feed_line(ln)

        fight = st.fight_history[0]
        card = krosmolens.TurnCardWidget()
        card.update_turn(fight)
        self.assertTrue(card.kpi_container.isVisibleTo(card))
        self.assertTrue(card.pips_widget.isVisibleTo(card))
        self.assertEqual(card.pips_layout.count(), 4)  # 3 pips + stretch
        self.assertIn("800", card._dmg_val.text())
        self.assertIn("Ánima", card.spells_lbl.text())

        # Step back to Turn 2 (peak turn with heals + armor)
        card._step(-1)
        self.assertIn("1.400", card._dmg_val.text())
        self.assertIn("240", card._heal_val.text())
        self.assertIn("+180", card._heal_val.text())
        self.assertIn("1/1", card._crit_val.text())
        self.assertEqual(card._dmg_bar.value(), 100)

        # Step back to Turn 1 via pip helper
        card._select_turn(0)
        self.assertIn("500", card._dmg_val.text())

        # Live language switch updates card labels immediately
        i18n.set_language("en")
        card.update_turn(fight)
        self.assertIn("Turn #1/3", card.turn_title.text())
        i18n.set_language("es")

    def test_per_turn_repeat_spell_casts_separate_damage(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens
        from parser import fight_from_dict, fight_to_dict

        _ = QApplication.instance() or QApplication(sys.argv)
        st = WakfuState()
        for line in (
            " INFO 16:40:00,000 [AWT] - CREATION DU COMBAT",
            " INFO 16:40:00,010 [AWT] - [_FL_] fightId=711 Jalató breed : 5 [-1] isControlledByAI=true obstacleId : -1 join",
            " INFO 16:40:00,020 [AWT] - [_FL_] fightId=711 PlayerOne breed : 8 [1] isControlledByAI=false obstacleId : -1 join",
            " INFO 16:40:01,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Espada de Yopuka.",
            " INFO 16:40:01,100 [AWT] - [Información (combate)] Jalató: -1.200 PdV  (fuego)",
            " INFO 16:40:02,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Espada de Yopuka. (Crítico)",
            " INFO 16:40:02,100 [AWT] - [Información (combate)] Jalató: -1.850 PdV  (fuego)",
            " INFO 16:40:03,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Espada de Yopuka.",
            " INFO 16:40:03,100 [AWT] - [Información (combate)] Jalató: -1.100 PdV  (fuego)",
            " INFO 16:40:05,000 [AWT] - [Información (combate)] 10 segundos devueltos para el siguiente turno.",
            " INFO 16:40:10,000 [AWT] - [Información (combate)] PlayerOne lanza el hechizo Espada de Yopuka.",
            " INFO 16:40:10,100 [AWT] - [Información (combate)] Jalató: -950 PdV  (fuego)",
        ):
            st.feed_line(line)

        fight = st.current_fight
        assert fight is not None
        t1 = fight.turn_history[0]
        t2 = fight.current_turn
        self.assertEqual([c.damage for c in t1.cast_list], [1200, 1850, 1100])
        self.assertEqual([c.is_crit for c in t1.cast_list], [False, True, False])
        self.assertEqual([c.damage for c in t2.cast_list], [950])

        # Serialization round-trip keeps per-turn cast breakdown
        restored = fight_from_dict(fight_to_dict(fight))
        self.assertEqual([c.damage for c in restored.turn_history[0].cast_list], [1200, 1850, 1100])

        # TurnCardWidget shows Turn 1's 3 individual cast damages separately, and Turn 2 shows only 950
        card = krosmolens.TurnCardWidget()
        card.update_turn(fight)
        self.assertIn("950", card.spells_lbl.text())
        self.assertNotIn("1.850", card.spells_lbl.text())
        card._select_turn(0)
        self.assertIn("1.200", card.spells_lbl.text())
        self.assertIn("1.850", card.spells_lbl.text())
        self.assertIn("1.100", card.spells_lbl.text())

    def test_persistent_history_save_load_and_date_clear(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens
        from parser import (
            FightStats,
            TurnStats,
            SpellStats,
            load_persisted_history,
            save_persisted_history,
        )

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")

            st = WakfuState()
            st.switch_character("PlayerOne", breed_id=20)
            for idx, (dt, foe, dmg, dur) in enumerate(
                (
                    ("2026-11-20T18:00:00", "Tofu", 600, 18.5),
                    ("2026-11-25T20:15:00", "Jalató", 1200, 32.0),
                    ("2026-11-29T02:40:00", "Crujidor", 2500, 74.0),
                ),
                start=1,
            ):
                sp = SpellStats(uses=2, crits=1, hits=2, damage=dmg, max_hit=dmg // 2, by_element={"Agua": dmg})
                t1 = TurnStats(number=1, damage_dealt=dmg, casts=2, crits=1, spells={"Hidrólisis": sp}, by_element={"Agua": dmg})
                f = FightStats(
                    fight_id=str(100 + idx),
                    number=idx,
                    active=False,
                    placement_phase=False,
                    recorded_at=dt,
                    start_clock=dt[11:19],
                    saved_duration_s=dur,
                    enemies={foe},
                    initial_enemy_names=[foe],
                    turns=1,
                    turn_history=[t1],
                    damage_dealt=dmg,
                    spells={"Hidrólisis": sp},
                    by_element={"Agua": dmg},
                    xp=1000 * idx,
                )
                st.fight_history.append(f)

            st.switch_character("Yugo", breed_id=18)
            st.fight_history.append(
                FightStats(
                    fight_id="201",
                    number=1,
                    active=False,
                    placement_phase=False,
                    recorded_at="2026-11-24T12:00:00",
                    start_clock="12:00:00",
                    saved_duration_s=12.0,
                    enemies={"Pío"},
                    initial_enemy_names=["Pío"],
                    damage_dealt=400,
                )
            )
            st.switch_character("PlayerOne")

            hist_path = base / "history.json"
            save_persisted_history(hist_path, st)

            # Re-open app from disk without waking Wakfu logs -> history survives
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                self.assertEqual(len(win.state.fight_history), 3)
                self.assertEqual(round(win.state.fight_history[1].duration(), 1), 32.0)
                self.assertEqual(len(win.state.fight_history[0].turn_history), 1)
                self.assertEqual(win.state.total_history_count("all"), 4)
                self.assertTrue(win.history_view.clear_btn.isEnabled())

                # Resetting session keeps persisted combat history intact
                win._reset_session()
                self.assertEqual(len(win.state.fight_history), 3)

                # Clear date range 2026-11-22..2026-11-26 removes middle PlayerOne fight only
                removed_range = win.state.clear_history("2026-11-22", "2026-11-26", scope="character")
                self.assertEqual(removed_range, 1)
                self.assertEqual(
                    [f.recorded_date_str() for f in win.state.fight_history],
                    ["2026-11-20", "2026-11-29"],
                )
                self.assertEqual(len(win.state.characters["Yugo"].fight_history), 1)

                # Clear all across all characters
                removed_all = win.state.clear_history(None, None, scope="all")
                self.assertEqual(removed_all, 3)
                save_persisted_history(hist_path, win.state)
                reloaded = WakfuState()
                reloaded.load_history_store(load_persisted_history(hist_path))
                self.assertEqual(reloaded.total_history_count("all"), 0)

                dlg = krosmolens.ClearHistoryDialog(win, st)
                dlg.range_radio.setChecked(True)
                dlg.from_edit.setDate(dlg.from_edit.date().fromString("2026-11-20", "yyyy-MM-dd"))
                dlg.to_edit.setDate(dlg.to_edit.date().fromString("2026-11-25", "yyyy-MM-dd"))
                dlg.all_chars_chk.setChecked(False)
                s_d, e_d, scope = dlg.selection()
                self.assertEqual((s_d, e_d, scope), ("2026-11-20", "2026-11-25", "character"))
                self.assertEqual(st.count_history_matches(s_d, e_d, scope=scope), 2)
            finally:
                app.processEvents()
                win.close()

    def test_hub_window_shrinkable_and_clamped_to_visible_screen(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtCore import QRect
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                hub = win.hub_window
                hub.resize(1900, 1200)
                hub.move(4000, 3000)
                visible = QRect(0, 0, 1280, 680)
                hub.clamp_to_visible_screen(screen_rect=visible)
                app.processEvents()

                msh = hub.minimumSizeHint()
                self.assertLessEqual(msh.width(), 680)
                self.assertLessEqual(msh.height(), 460)
                self.assertTrue(visible.contains(hub.geometry()))
                self.assertLessEqual(hub.width(), visible.width() - 16)
                self.assertLessEqual(hub.height(), visible.height() - 16)
            finally:
                app.processEvents()
                win.close()

    def test_non_exe_launch_target_and_shortcut_signature(self) -> None:
        from unittest.mock import patch
        from art import resolve_launch_target, update_windows_shortcut_icon

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pyw_launcher = base / "KrosmoLens.pyw"
            pyw_launcher.write_text("from krosmolens import main\n", encoding="utf-8")
            with patch.object(sys, "frozen", False, create=True):
                exe, args, work = resolve_launch_target(base)
            self.assertIn("python", exe.name.lower())
            self.assertEqual(args, f'"{pyw_launcher.resolve()}"')
            self.assertEqual(work, base.resolve())

            lnk = base / "KrosmoLens.lnk"
            ico = base / "krosmolens_icon.ico"
            with patch("art.subprocess.run") as mock_run:
                mock_run.return_value.returncode = 0
                if os.name == "nt":
                    update_windows_shortcut_icon(
                        target_path=exe,
                        ico_path=ico,
                        shortcut_path=lnk,
                        create_if_missing=True,
                        arguments=args,
                        working_dir=work,
                        description="KrosmoLens - Passive Wakfu Companion",
                    )
                    self.assertTrue(mock_run.called)

    def test_legal_notice_dialog_and_official_urls(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens

        repo_root = Path(__file__).resolve().parent
        legal_md = repo_root / "LEGAL.md"
        self.assertTrue(legal_md.is_file(), "LEGAL.md must exist in workspace root")
        legal_text = legal_md.read_text(encoding="utf-8")
        self.assertIn("Ankama", legal_text)
        self.assertIn("wakfu.com", legal_text)

        for lc in i18n.LANGS:
            urls = krosmolens.get_official_legal_urls(lc)
            self.assertEqual(
                set(urls.keys()),
                {
                    "wakfu_cgu",
                    "ankama_cgu",
                    "wakfu_legal",
                    "ankama_privacy",
                    "ankama_takedown",
                    "ankama_takedown_email",
                },
            )
            self.assertTrue(urls["wakfu_cgu"].startswith("https://www.wakfu.com/"))
            self.assertTrue(urls["ankama_cgu"].startswith("https://www.ankama.com/"))
            self.assertTrue(urls["wakfu_legal"].startswith("https://www.wakfu.com/"))
            self.assertTrue(urls["ankama_privacy"].startswith("https://account.ankama.com/"))
            self.assertTrue(urls["ankama_takedown"].startswith("https://github.com/Vlakolven/KrosmoLens/issues/new"))
            self.assertTrue(urls["ankama_takedown_email"].startswith("mailto:vladimirkolven@gmail.com"))

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                hub = win.hub_window
                self.assertTrue(hasattr(hub, "legal_hub_btn"))
                self.assertTrue(hasattr(hub, "wakfu_cgu_btn"))
                self.assertTrue(hasattr(hub, "ankama_cgu_btn"))

                dlg = krosmolens.LegalNoticeDialog(hub, base_dir=repo_root)
                self.assertIn("KrosmoLens", dlg.windowTitle())
                dlg.close()

                dash = win.open_dashboard(hide_overlay=False)
                self.assertTrue(hasattr(dash, "legal_dash_btn"))
                self.assertTrue(hasattr(dash, "wakfu_cgu_dash_btn"))
                self.assertTrue(hasattr(dash, "ankama_cgu_dash_btn"))
            finally:
                app.processEvents()
                win.close()

    def test_widescreen_16_9_hub_dock_and_dashboard_tabs(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                with open(log_file, "a", encoding="utf-8") as fh:
                    fh.write(
                        " INFO 12:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                        " INFO 12:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 Jalató breed : 5 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                        " INFO 12:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                        " INFO 12:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.\n"
                        " INFO 12:00:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jalató: -500 PdV  (agua)\n"
                        " INFO 12:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +100.000 puntos de XP.  Próximo nivel en: 500.000.\n"
                        " INFO 12:00:02,100 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 1\n"
                    )
                win.tick()
                # 1. Central HUB: 3 horizontal animated tabs + 4x2 featured overlays + 16:9 height
                hub = win.hub_window
                self.assertEqual(hub.hub_stack.count(), 3)
                self.assertEqual(len(hub._featured_btns), 8)
                self.assertLessEqual(hub.height(), 540)
                hub.hub_tabs.set_current(2, animate=False, emit=True)
                self.assertEqual(hub.hub_stack.currentIndex(), 2)

                # 2. Horizontal Tabbed Overlay Dock: 8 tabs + shrinkable to 320x340 + redock
                self.assertEqual(win.dock_stack.count(), 8)
                self.assertTrue(win.combat_detail._landscape)
                win.focus_module("history")
                self.assertTrue(win.module_cards["history"].is_expanded())
                win.resize(320, 340)
                app.processEvents()
                self.assertLessEqual(win.width(), 340)

                # 3. 16:9 8-tab Dashboard + horizontal Master-Detail History
                dash = win.open_dashboard(hide_overlay=False)
                self.assertEqual(dash.main_stack.count(), 8)
                self.assertTrue(dash.combat_view._landscape)
                self.assertIs(dash.history_view._external_detail, dash.history_detail_view)
                dash.main_tabs.set_current(2, animate=False, emit=True)
                app.processEvents()
                self.assertEqual(dash.main_stack.currentIndex(), 2)
                self.assertEqual(dash.history_view.currentIndex(), 0)
                self.assertIn("#1", dash.history_detail_view.title_lbl.text())
            finally:
                app.processEvents()
                win.close()

    def test_narrator_anti_spam_hybrid_voices_and_ticker_ui(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import random
        from PyQt5.QtWidgets import QApplication
        import krosmolens
        import narrator

        repo_root = Path(__file__).resolve().parent
        script_md = repo_root / "voices" / "VOICE_SCRIPT.md"
        self.assertTrue(script_md.is_file(), "voices/VOICE_SCRIPT.md must exist")
        self.assertGreaterEqual(len(narrator.VOICE_CATALOG), 15)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            vroot = narrator.ensure_voice_folders(base)
            # Create dummy WAVs at every tier to test spell > mob > element > event priority
            (vroot / "events" / "best_crit_01.wav").write_bytes(b"RIFF0000WAVE")
            (vroot / "elements" / "elem_agua_01.wav").write_bytes(b"RIFF0000WAVE")
            (vroot / "spells" / "hidrolisis.wav").write_bytes(b"RIFF0000WAVE")
            (vroot / "mobs" / "general_crujidor.wav").write_bytes(b"RIFF0000WAVE")

            eng = narrator.NarratorEngine(base, rng=random.Random(7))
            # 1. Voice resolution priority: spell > element > event, and mob > event
            self.assertEqual(
                eng.resolve_voice_clip("best_crit", spell="Hidrólisis", element="Agua").name,
                "hidrolisis.wav",
            )
            self.assertEqual(
                eng.resolve_voice_clip("best_hit", spell="Otro", element="Agua").name,
                "elem_agua_01.wav",
            )
            self.assertEqual(
                eng.resolve_voice_clip("best_crit", spell="Otro", element="Fuego").name,
                "best_crit_01.wav",
            )
            self.assertEqual(
                eng.resolve_voice_clip("first_blood", enemy="General crujidor").name,
                "general_crujidor.wav",
            )

            # 2. Best Crit coalescing across AoE hits (4x 600 crit -> 1 single best_crit 2.400)
            crit_events = [
                {
                    "seq": i,
                    "kind": "player_hit",
                    "wall": 10.0 + i * 0.02,
                    "actor": "PlayerOne",
                    "spell": "Hidrólisis",
                    "target": f"Mob{i}",
                    "amount": 600,
                    "total_damage": 600 * i,
                    "element": "Agua",
                    "is_crit": True,
                    "turn": 1,
                }
                for i in range(1, 5)
            ]
            self.assertEqual(eng.process_events(crit_events, now_wall=10.10), [])
            flushed = eng.process_events([], now_wall=10.60)
            self.assertEqual(len(flushed), 1)
            self.assertEqual(flushed[0].category, "best_crit")
            self.assertIn("2.400", flushed[0].subtitle)
            self.assertIn("PlayerOne", flushed[0].subtitle)

            # 3. Non-record poke is silent; Damage Leader triggers when an ally overtakes #1
            quiet = eng.process_events(
                [
                    {
                        "seq": 5,
                        "kind": "player_hit",
                        "wall": 11.2,
                        "actor": "PlayerOne",
                        "spell": "Céfiro",
                        "target": "Jalató",
                        "amount": 500,
                        "total_damage": 2900,
                        "element": "Aire",
                        "is_crit": False,
                        "turn": 1,
                    }
                ],
                now_wall=11.8,
            )
            self.assertEqual(quiet, [])

            leader_beats = eng.process_events(
                [
                    {
                        "seq": 6,
                        "kind": "ally_hit",
                        "wall": 14.0,
                        "actor": "AllyOne",
                        "ally": "AllyOne",
                        "spell": "Ira de Yopuka",
                        "target": "Jalató",
                        "amount": 1600,
                        "total_damage": 3500,
                        "element": "Fuego",
                        "is_crit": False,
                        "turn": 1,
                    }
                ],
                now_wall=14.6,
            )
            self.assertEqual(len(leader_beats), 1)
            self.assertEqual(leader_beats[0].category, "damage_leader")
            self.assertIn("AllyOne", leader_beats[0].subtitle)

            # 4. Best Heal milestone & P0 Ally KO immediate interrupt
            heal_beats = eng.process_events(
                [{"seq": 7, "kind": "heal", "wall": 18.0, "healer": "Aniripsa", "target": "PlayerOne", "amount": 1500, "turn": 1}],
                now_wall=18.1,
            )
            self.assertEqual(len(heal_beats), 1)
            self.assertEqual(heal_beats[0].category, "best_heal")
            self.assertIn("Aniripsa", heal_beats[0].subtitle)

            p0_beats = eng.process_events(
                [{"seq": 8, "kind": "ally_ko", "wall": 18.2, "ally": "AllyOne", "turn": 1}],
                now_wall=18.25,
            )
            self.assertEqual(len(p0_beats), 1)
            self.assertEqual(p0_beats[0].category, "ally_ko")
            self.assertIn("AllyOne", p0_beats[0].subtitle)

            # 5. First Blood followed by 2 more kills within 15s -> Triple Kill!
            fb_early = eng.process_events(
                [{"seq": 9, "kind": "enemy_ko", "wall": 20.0, "target": "Tofu", "killer": "PlayerOne", "turn": 2}],
                now_wall=20.1,
            )
            self.assertEqual(fb_early, [])
            fb_beats = eng.process_events([], now_wall=20.6)
            self.assertEqual(len(fb_beats), 1)
            self.assertEqual(fb_beats[0].category, "first_blood")
            self.assertIn("PlayerOne", fb_beats[0].subtitle)

            k2_early = eng.process_events(
                [{"seq": 10, "kind": "enemy_ko", "wall": 24.0, "target": "Jalató", "killer": "PlayerOne", "turn": 2}],
                now_wall=24.1,
            )
            self.assertEqual(k2_early, [])
            # 2 kills is not a multikill yet
            self.assertEqual(eng.process_events([], now_wall=24.6), [])

            mk_early = eng.process_events(
                [{"seq": 11, "kind": "enemy_ko", "wall": 28.0, "target": "Pío", "killer": "PlayerOne", "turn": 2}],
                now_wall=28.1,
            )
            self.assertEqual(mk_early, [])
            mk_beats = eng.process_events([], now_wall=28.6)
            self.assertEqual(len(mk_beats), 1)
            self.assertEqual(mk_beats[0].category, "multikill")
            self.assertIn("TRIPLE BAJA", mk_beats[0].subtitle)
            self.assertIn("PlayerOne", mk_beats[0].subtitle)

            # 5. End-to-end Ticker widget inside OverlayWindow
            app = QApplication.instance() or QApplication(sys.argv)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                win.toggle_panel_kind("narrator")
                nw = next(
                    (
                        w
                        for w in win.child_windows.values()
                        if getattr(w, "kind", "") == "narrator"
                    ),
                    None,
                )
                self.assertIsNotNone(nw)
                self.assertIsNotNone(nw.narrator_view)
                with open(log_file, "a", encoding="utf-8") as fh:
                    fh.write(
                        " INFO 12:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                        " INFO 12:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 Jalató breed : 5 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                        " INFO 12:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                        " INFO 12:00:00,030 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=1 AllyOne breed : 10 [2] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (3, 3, 0)}\n"
                        " INFO 12:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] AllyOne está fuera de combate!\n"
                    )
                win.tick()
                app.processEvents()
                self.assertIsNotNone(win.narrator.last_beat)
                self.assertEqual(win.narrator.last_beat.category, "ally_ko")
                self.assertIn("AllyOne", nw.narrator_view.subtitle_lbl.text())
            finally:
                app.processEvents()
                win.close()

    def test_full_window_narrator_bar_and_independent_monitor_toast(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtCore import QRect
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                # 1. Open Full-Window Mode (overlays hidden), verify Narrator bar controls exist
                dash = win.open_dashboard(hide_overlay=True)
                self.assertTrue(hasattr(dash, "narrator_bar"))
                self.assertTrue(hasattr(dash, "narrator_screen_combo"))
                self.assertTrue(hasattr(dash, "narrator_popup_btn"))
                self.assertTrue(hasattr(dash, "narrator_pos_btn"))
                self.assertTrue(hasattr(dash, "narrator_test_btn"))
                self.assertFalse(win.narrator_toast.isVisible())

                # 2. Verify independent dual-monitor positioning (all 4 anchors)
                mon0 = QRect(0, 0, 1366, 768)
                mon1 = QRect(-225, -1080, 1920, 1080)
                g_top_m0 = win.narrator_toast.position_on_screen(
                    0, "top", screen_rects_override=[mon0, mon1]
                )
                g_tl_m0 = win.narrator_toast.position_on_screen(
                    0, "top_left", screen_rects_override=[mon0, mon1]
                )
                g_tr_m0 = win.narrator_toast.position_on_screen(
                    0, "top_right", screen_rects_override=[mon0, mon1]
                )
                g_bot_m1 = win.narrator_toast.position_on_screen(
                    1, "bottom", screen_rects_override=[mon0, mon1]
                )
                for g, m in ((g_top_m0, mon0), (g_tl_m0, mon0), (g_tr_m0, mon0), (g_bot_m1, mon1)):
                    self.assertTrue(m.contains(g))
                self.assertLess(g_tl_m0.left(), g_top_m0.left())
                self.assertGreater(g_tr_m0.right(), g_top_m0.right())

                # 3. Auto-started stopwatch must NOT misclassify a normal fight as dungeon;
                # placement phase must emit a placement alert before combat starts!
                self.assertFalse(win.stopwatch.manual_started)
                with open(log_file, "a", encoding="utf-8") as fh:
                    fh.write(
                        " INFO 12:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT\n"
                        " INFO 12:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=9 Malapiel breed : 1167 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}\n"
                        " INFO 12:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=9 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}\n"
                    )
                win.tick()
                pl_beats = win.narrator.process_events([], time.monotonic() + 1.0, dungeon_active=False)
                self.assertEqual(len(pl_beats), 1)
                self.assertEqual(pl_beats[0].category, "placement")
                self.assertIn("<b ", pl_beats[0].subtitle_html)

                # 4. Triggering test narration while in Full-Window Mode shows ornate toast (no detail pill) & updates Dashboard bar
                beat = win.trigger_test_narration()
                app.processEvents()
                self.assertTrue(win.narrator_toast.isVisible())
                self.assertFalse(hasattr(win.narrator_toast, "detail_lbl"))
                self.assertIn("<b ", beat.subtitle_html)
                import art as _art_nar

                self.assertIn(
                    _art_nar.spell_display_name("Hidrólisis"), dash.narrator_text_lbl.text()
                )

                # 5. Disabling popups hides toast; cycling position & voice FX updates config + DSP
                win.set_narrator_popup_enabled(False)
                self.assertFalse(win.narrator_toast.isVisible())
                win.set_narrator_popup_position("top_right")
                self.assertEqual(win.cfg["narrator_popup_position"], "top_right")

                # 6. Non-destructive real-time WAV voice FX presets + Modes combo sync
                import io as _io
                import math as _math
                import struct as _struct
                import wave as _wave
                import narrator as _nar

                win.set_narrator_voice_fx("titan")
                self.assertEqual(win.cfg["narrator_voice_fx"], "titan")
                self.assertEqual(dash.modes_narrator_fx_combo.currentData(), "titan")
                win.set_narrator_voice_fx("invalid_fx")
                self.assertEqual(win.cfg["narrator_voice_fx"], "none")

                sample_wav = base / "voices" / "events" / "first_blood_01.wav"
                sample_wav.parent.mkdir(parents=True, exist_ok=True)
                sr_test = 22050
                n_in = int(sr_test * 0.4)
                pcm = b"".join(
                    _struct.pack("<h", int(12000 * _math.sin(2.0 * _math.pi * 220.0 * i / sr_test)))
                    for i in range(n_in)
                )
                with _wave.open(str(sample_wav), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sr_test)
                    wf.writeframes(pcm)
                orig_bytes = sample_wav.read_bytes()

                self.assertIsNone(_nar.process_voice_wav_fx(sample_wav, "none"))
                for preset in ("arena", "deep", "bass", "echo", "titan", "radio"):
                    fx_bytes = _nar.process_voice_wav_fx(sample_wav, preset)
                    self.assertIsNotNone(fx_bytes, f"preset {preset} returned None")
                    with _wave.open(_io.BytesIO(fx_bytes), "rb") as rwf:
                        self.assertEqual(rwf.getnchannels(), 1)
                        self.assertEqual(rwf.getsampwidth(), 2)
                        self.assertEqual(rwf.getframerate(), sr_test)
                        out_frames = rwf.getnframes()
                        if preset in ("arena", "echo", "titan", "deep"):
                            self.assertGreater(out_frames, n_in)
                # Cache returns exact identical bytes & original file on disk is untouched
                self.assertIs(
                    _nar.process_voice_wav_fx(sample_wav, "arena"),
                    _nar.process_voice_wav_fx(sample_wav, "arena"),
                )
                # 7. First-run EN default, LanguagePickerDialog, Spotlight TutorialOverlay, and Replay button
                import audio as _aud
                self.assertEqual(_aud.DEFAULT_CONFIG["language"], "en")
                self.assertFalse(_aud.DEFAULT_CONFIG["first_run_language_chosen"])
                self.assertFalse(_aud.DEFAULT_CONFIG["tutorial_completed"])

                lp = krosmolens.LanguagePickerDialog(dash, current_lang="en")
                self.assertEqual(lp.selected_lang, "en")
                lp._choose("es")
                self.assertEqual(lp.selected_lang, "es")
                lp.close()

                self.assertTrue(hasattr(dash, "modes_replay_tutorial_btn"))
                dash.modes_replay_tutorial_btn.click()
                app.processEvents()
                ov = dash._tutorial_overlay
                self.assertTrue(ov.isVisible())
                self.assertEqual(ov._step_idx, 0)
                for _ in range(9):
                    ov.next_step()
                    app.processEvents()
                # Step 10 (idx=9) automatically switches to Theorycraft tab (6)
                self.assertEqual(dash.main_tabs.current_index(), 6)
                ov.finish()
                app.processEvents()
                self.assertFalse(ov.isVisible())
                self.assertTrue(win.cfg["tutorial_completed"])
            finally:
                app.processEvents()
                win.close()

    def test_unified_full_window_states_under_portrait_modes_tab_and_pills_hud(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import json
        import time
        from PyQt5.QtCore import QRect
        from PyQt5.QtWidgets import QApplication
        import art
        import audio
        import i18n
        import krosmolens

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")

        # 0. Real read-only bdata item rarity extraction (if Wakfu jars are installed locally)
        if art.default_gui_jar_path().is_file() and art.default_bdata_dir().is_dir():
            self.assertEqual(art.load_item_rarity("Tela de cacterro"), (1,))
            self.assertEqual(art.load_item_rarity("Bolso de cacterro"), (2,))
            self.assertEqual(
                art.load_item_rarity("Fragmento de poderoso cinturón fulgurante"), (3,)
            )
            self.assertEqual(art.load_item_rarity("Gelanillo"), (5,))
            # Multi-rarity modern gear drops legacy 0 and exposes exact live tier tuple
            cap_rars = art.load_item_rarity("Capacterro")
            self.assertEqual(cap_rars, (2, 3, 4))
            lbl_m, col_m = art.format_item_rarity((3,), i18n.tr)
            self.assertEqual((lbl_m, col_m), ("Mítico", "#f28c28"))
            lbl_rng, col_rng = art.format_item_rarity(cap_rars, i18n.tr)
            # Multi-rarity gear cannot be identified from log name alone -> omit badge (no false Legendary hype)
            self.assertEqual(lbl_rng, "")
            self.assertEqual(col_rng, "#c8d4de")

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            # Legacy generic stat keys in config.json must migrate cleanly to the 3 purposeful channels
            cfg_file = base / "config.json"
            cfg_file.write_text(
                json.dumps({"pills_metrics": ["damage", "taken", "heal", "loot_xp"]}),
                encoding="utf-8",
            )
            migrated = audio.load_config(cfg_file)
            self.assertEqual(migrated["pills_metrics"], ["farm", "alerts", "turns", "states"])

            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            try:
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()

                # 1. Unified 8-tab Full-Window layout + Contextual Left Rail adapting to all 8 tabs
                self.assertEqual(dash.main_stack.count(), 8)
                hero_rail = dash.hero_stage.parentWidget()
                self.assertIsNotNone(hero_rail)
                self.assertTrue(hero_rail.isAncestorOf(dash.rail_context_card))
                self.assertEqual(dash.rail_context_stack.count(), 8)
                for tab_i in range(8):
                    dash.main_tabs.set_current(tab_i, animate=False, emit=True)
                    self.assertEqual(dash.rail_context_stack.currentIndex(), tab_i)
                dash.main_tabs.set_current(0, animate=False, emit=True)
                self.assertTrue(dash.rail_context_card.isVisibleTo(dash))
                self.assertTrue(hasattr(dash, "modes_test_all_btn"))
                self.assertIsNotNone(dash.legal_dash_btn.menu())
                self.assertGreaterEqual(len(dash.legal_dash_btn.menu().actions()), 5)
                self.assertIsNotNone(dash.combat_view._insp_stack)
                self.assertEqual(dash.combat_view.view_mode(), "summary")
                dash.combat_view.set_view_mode("live")
                self.assertEqual(dash.combat_view.view_mode(), "live")
                dash.combat_view.set_view_mode("summary")
                self.assertEqual(dash.combat_view.view_mode(), "summary")
                dash.combat_view._set_insp_tab(1)
                self.assertEqual(dash.combat_view._insp_stack.currentIndex(), 1)
                dash.combat_view._set_insp_tab(2)
                self.assertEqual(dash.combat_view._insp_stack.currentIndex(), 2)
                dash.combat_view._set_insp_tab(0)
                dash.upper_deck.select_tab(2)
                self.assertEqual(dash.main_stack.currentIndex(), 2)
                # Tab 7 = Modos / Centro exposes the 3 purposeful Pill channels; top bar stays uncluttered
                self.assertFalse(hasattr(dash, "overlay_mode_btn"))
                self.assertEqual(len(dash.lang_btn.menu().actions()), 4)
                self.assertEqual(len(dash.top_actions_btn.menu().actions()), 2)
                dash.main_tabs.set_current(7, animate=False, emit=True)
                self.assertEqual(dash.main_stack.currentIndex(), 7)
                self.assertEqual(
                    set(dash._pills_metric_checks.keys()),
                    {"states", "farm", "alerts", "turns"},
                )

                # 2. PillHudWindow 4-corner dual-monitor positioning + Fase 1 UI controls
                self.assertTrue(hasattr(dash, "modes_pills_pos_btn"))
                self.assertTrue(hasattr(dash, "modes_pills_rarity_btn"))
                self.assertTrue(hasattr(dash, "modes_pills_hold_btn"))
                self.assertTrue(hasattr(dash, "modes_pills_vip_btn"))
                self.assertTrue(hasattr(dash, "modes_focus_btn"))
                self.assertTrue(hasattr(dash, "replay_summary_btn"))

                mon0 = QRect(0, 0, 1366, 768)
                mon1 = QRect(-225, -1080, 1920, 1080)
                t0 = time.monotonic() + 100.0
                for scr_idx, mon in ((0, mon0), (1, mon1)):
                    for pos in ("bottom_right", "top_right", "bottom_left", "left"):
                        win.pill_hud.trigger_sample(
                            t0,
                            screen_index=scr_idx,
                            position=pos,
                            screen_rects_override=[mon0, mon1],
                        )
                        g = win.pill_hud.geometry()
                        self.assertTrue(mon.contains(g))
                        if pos in ("bottom_right", "top_right"):
                            self.assertGreater(g.left(), mon.center().x())
                        else:
                            self.assertLess(g.left(), mon.center().x())

                # 3. Grouped Loot plaque (14s, zero ellipsis), rarity filter, VIP chime & full Whisper (12s)
                win.pill_hud.reset_tracking()
                win.set_pills_enabled(True)
                win.set_pills_behavior("reactive")
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 5.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=False,
                )
                self.assertFalse(win.pill_hud.isVisible())

                vip_hits: list[int] = []
                long_whisper = (
                    "¿Vamos a mazmorra de Cacterros cuando termines ese combate? "
                    "Avísame por gremio si necesitas tanque."
                )
                win.state.feed_line(
                    " INFO 12:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 4x Tela de cacterro ."
                )
                win.state.feed_line(
                    " INFO 12:00:01,050 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Fragmento de poderoso cinturón fulgurante ."
                )
                win.state.feed_line(
                    f' INFO 12:00:01,500 [AWT-EventQueue-0] (cYd:10) - [Privado] FROM "AllyOne" : {long_whisper}'
                )
                # Filter min_rarity='rare' excludes Común (Tela) while keeping Mítico (Fragmento) & triggers VIP chime
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 10.0,
                    screen_rects_override=[mon0, mon1],
                    min_rarity="rare",
                    hold_in_combat=False,
                    on_vip_event=lambda: vip_hits.append(1),
                )
                self.assertTrue(win.pill_hud.isVisible())
                self.assertIn("farm_loot_bundle", win.pill_hud._reactive_items)
                bundle = win.pill_hud._reactive_items["farm_loot_bundle"]
                if art.default_gui_jar_path().is_file() and art.default_bdata_dir().is_dir():
                    row_names = [r["name"] for r in bundle["rows"]]
                    self.assertIn("Fragmento de poderoso cinturón fulgurante", row_names)
                    self.assertNotIn("Tela de cacterro", row_names)
                    self.assertEqual(bundle["rows"][0]["rarity_label"], "Mítico")
                    self.assertEqual(bundle["accent"], "#f28c28")
                    self.assertEqual(len(vip_hits), 1)
                # Full whisper message preserved with zero ellipsis truncation
                alert_item = next(
                    v for k, v in win.pill_hud._reactive_items.items() if k.startswith("alert:")
                )
                self.assertEqual(alert_item["body"], long_whisper)
                self.assertIn("12:00", alert_item["title"])

                # Still visible at +11.0s (14s loot TTL & 12s alert TTL)
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 21.0,
                    screen_rects_override=[mon0, mon1],
                    min_rarity="rare",
                    hold_in_combat=False,
                )
                self.assertTrue(win.pill_hud.isVisible())
                self.assertIn("farm_loot_bundle", win.pill_hud._reactive_items)

                # Auto-hides after 14.0s TTL expires, then Replay brings it right back!
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 10.0 + win.pill_hud.LOOT_TTL_S + 0.5,
                    screen_rects_override=[mon0, mon1],
                    min_rarity="rare",
                    hold_in_combat=False,
                )
                self.assertFalse(win.pill_hud.isVisible())
                replayed = win.pill_hud.replay_last_summary(
                    t0 + 30.0,
                    screen_index=0,
                    position="bottom_right",
                    screen_rects_override=[mon0, mon1],
                )
                self.assertTrue(replayed)
                self.assertTrue(win.pill_hud.isVisible())

                # 4. Turn-paced hold in combat: hold whisper & drops mid-turn -> flush whisper on turn pass -> flush loot on fight end
                win.pill_hud.reset_tracking()
                win.state.feed_line(" INFO 12:00:05,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(" INFO 12:00:05,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=55 Jalató breed : 5 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}")
                win.state.feed_line(" INFO 12:00:05,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=55 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}")
                # Baseline inside combat
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=1,
                    now_wall=t0 + 40.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=True,
                )
                # Whisper & drop arrive mid-turn -> held silently (not shown during player's turn!)
                win.state.feed_line(
                    ' INFO 12:00:06,000 [AWT-EventQueue-0] (cYd:10) - [Privado] FROM "Amigo" : te espero en el zaap'
                )
                win.state.feed_line(
                    " INFO 12:00:06,200 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Gelanillo ."
                )
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=1,
                    now_wall=t0 + 41.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=True,
                )
                self.assertFalse(win.pill_hud.isVisible())
                self.assertTrue(len(win.pill_hud._queued_items) >= 1)

                # Player passes turn (segundos devueltos) -> queued whisper flushes while enemies act!
                win.state.feed_line(
                    " INFO 12:00:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 28 segundos devueltos para el siguiente turno."
                )
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=1,
                    now_wall=t0 + 42.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=True,
                )
                self.assertTrue(win.pill_hud.isVisible())
                self.assertTrue(
                    any(k.startswith("alert:") for k in win.pill_hud._reactive_items)
                )
                # Loot stays pending until combat ends
                self.assertNotIn("farm_loot_bundle", win.pill_hud._reactive_items)

                # Combat ends -> grouped Loot plaque flushes with Gelanillo (Reliquia)!
                win.state.feed_line(" INFO 12:00:10,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 55")
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=1,
                    now_wall=t0 + 45.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=True,
                )
                self.assertTrue(win.pill_hud.isVisible())
                self.assertIn("farm_loot_bundle", win.pill_hud._reactive_items)

                # 4b. Regression: drops logged 2s BEFORE kamas/XP/End fight (with hold_in_combat=False)
                # must MERGE into one complete card instead of XP overwriting & erasing resources!
                win.pill_hud.reset_tracking()
                win.state.feed_line(" INFO 12:05:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(" INFO 12:05:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 Abráknido oscuro breed : 5 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}")
                win.state.feed_line(" INFO 12:05:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=77 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}")
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 50.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=False,
                )
                # Tick 1: resources drop during kill spell animation
                win.state.feed_line(" INFO 12:05:10,441 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 2x Raíz sombría .")
                win.state.feed_line(" INFO 12:05:10,445 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Abraknillo .")
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 51.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=False,
                )
                # Tick 2 (2s later): kamas, XP, and End fight arrive
                win.state.feed_line(" INFO 12:05:12,511 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 233 kamas.")
                win.state.feed_line(" INFO 12:05:12,513 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +12.256.681 puntos de XP. Próximo nivel en: 120.000.000.")
                win.state.feed_line(" INFO 12:05:12,519 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 77")
                win.pill_hud.sync_from_state(
                    win.state,
                    enabled=True,
                    behavior="reactive",
                    metrics=["states", "farm", "alerts"],
                    screen_index=0,
                    now_wall=t0 + 53.0,
                    screen_rects_override=[mon0, mon1],
                    hold_in_combat=False,
                )
                merged_b = win.pill_hud._reactive_items["farm_loot_bundle"]
                merged_names = {r["name"] for r in merged_b["rows"]}
                self.assertIn("Raíz sombría", merged_names)
                self.assertIn("Abraknillo", merged_names)
                # XP gain now lives in the dedicated centered XP banner, NOT inside the Loot pill
                self.assertIsNone(merged_b.get("xp_block"))
                self.assertTrue(any("233 K" in f for f in merged_b["footer_parts"]))
                dash.refresh(True, t0 + 53.0)
                self.assertIn("10", dash.hero_xp_eta_lbl.text())
                self.assertGreater(dash.hero_xp_bar.value(), 0)

                # 5. Combat-fixed mode + combinable Narrator + config persistence
                win.set_pills_position("top_right")
                self.assertEqual(win.cfg["pills_position"], "top_right")
                win.set_pills_min_rarity("mythic")
                self.assertEqual(win.cfg["pills_min_rarity"], "mythic")
                win.set_pills_hold_in_combat(False)
                self.assertFalse(win.cfg["pills_hold_in_combat"])
                win.set_pills_vip_sound(False)
                self.assertFalse(win.cfg["pills_vip_sound"])
                win.set_pills_only_when_wakfu_focused(True)
                self.assertTrue(win.cfg["pills_only_when_wakfu_focused"])
                win.set_pills_only_when_wakfu_focused(False)
                win.set_pills_metric_enabled("alerts", False)
                self.assertNotIn("alerts", win.cfg["pills_metrics"])
                win.set_pills_metric_enabled("alerts", True)
                self.assertIn("alerts", win.cfg["pills_metrics"])
            finally:
                app.processEvents()
                win.close()

    def test_phase2_loot_rarities_farm_goal_xp_eta_whispers_and_friends_radar(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtWidgets import QApplication
        import art
        import i18n
        import krosmolens
        from parser import FightStats

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            try:
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()

                # 1. Watch a friend by Ankama handle ("AllyTwo") + simulate real Wakfu login/logout & whispers
                win.add_watched_friend("AllyTwo")
                self.assertIn("AllyTwo", win.cfg["friend_watchlist"])

                lines = [
                    " INFO 21:40:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 21:40:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=81 Cactifloro breed : 1167 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 21:40:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=81 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
                    " INFO 21:40:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 4x Tela de cacterro .",
                    " INFO 21:40:05,010 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Bolso de cacterro .",
                    " INFO 21:40:05,020 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 2x Fragmento de poderoso cinturón fulgurante .",
                    " INFO 21:40:05,030 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] PlayerOne: +250.000 puntos de XP.  Próximo nivel en: 2.500.000.",
                    " INFO 21:40:05,100 [AWT-EventQueue-0] - [FIGHT] End fight with id 81",
                    ' INFO 21:41:00,000 [AWT-EventQueue-0] (cYd:10) - [Privado] FROM "AllyOne" : ¿vamos a mazmo?',
                    ' INFO 21:41:05,000 [AWT-EventQueue-0] (cYd:10) - [Privado] TO "AllyOne" : dame 2 min y voy',
                    " INFO 21:42:00,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] AllyThree (ally2### - AllyTwo) se ha unido a nuestro mundo.",
                    " INFO 21:43:00,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Foxcra (foxlawhs## - Fox) acaba de salir de nuestro mundo.",
                ]
                for ln in lines:
                    win.state.feed_line(ln)

                # 2. Whisper threads capture BOTH incoming & outgoing, while TO doesn't create an alert
                self.assertIn("AllyOne", win.state.private_threads)
                self.assertEqual(len(win.state.private_threads["AllyOne"]), 2)
                self.assertEqual(win.state.private_threads["AllyOne"][0][1], "in")
                self.assertEqual(win.state.private_threads["AllyOne"][1][1], "out")

                # 3. Friend presence tracks online/offline AND watched handle triggered [Amigos] alert
                self.assertEqual(win.state.friend_presence["AllyThree"][0], "online")
                self.assertEqual(win.state.friend_presence["Foxcra"][0], "offline")
                self.assertTrue(
                    any(a.channel == "Amigos" and a.sender == "AllyThree" for a in win.state.chat_alerts)
                )

                # 4. Farm Goal persists & calculates rate + fights ETA cleanly
                win.set_farm_goal("Fragmento de poderoso cinturón fulgurante", 20)
                self.assertEqual(
                    win.cfg["farm_goal"],
                    {"item": "Fragmento de poderoso cinturón fulgurante", "target": 20},
                )
                dash.refresh(rebuild_lists=True, now_wall=time.monotonic())
                app.processEvents()

                # Hero XP card shows live level-up ETA (~10 comb.)
                self.assertIn("~10 comb.", dash.hero_xp_lbl.text())

                # LootView goal progress bar + rate ETA visible & accurate (2/20 = 10%, 2.00/comb, ~9 comb.)
                self.assertTrue(dash.loot_view.goal_bar.isVisibleTo(dash.loot_view))
                self.assertIn("2/20 (10%)", dash.loot_view.goal_status_lbl.text())
                self.assertIn("~9 comb.", dash.loot_view.goal_status_lbl.text())

                # Rarity filter inside LootView narrows displayed items cleanly
                if art.default_gui_jar_path().is_file() and art.default_bdata_dir().is_dir():
                    dash.loot_view._set_rarity_filter("mythic")
                    # 1 matching item (Fragmento Mítico) + 1 trailing stretch = 2 layout items
                    self.assertEqual(dash.loot_view.list_layout.count(), 2)
                    dash.loot_view._set_rarity_filter("all")
                    self.assertEqual(dash.loot_view.list_layout.count(), 4)

                # 5. AlertsView renders grouped Whispers & Friends Radar tabs cleanly
                dash.alerts_view._set_mode("whispers")
                self.assertEqual(dash.alerts_view.list_layout.count(), 2)  # AllyOne thread + stretch
                dash.alerts_view._set_mode("friends")
                self.assertTrue(dash.alerts_view.friend_bar.isVisibleTo(dash.alerts_view))
                self.assertEqual(dash.alerts_view.list_layout.count(), 4)  # AllyThree + AllyTwo (watched) + Foxcra + stretch
                self.assertIn("AllyTwo", dash.alerts_view.friend_watch_lbl.text())
            finally:
                app.processEvents()
                win.close()

    def test_phase3_control_mods_room_splits_bestiary_and_discord_png(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtGui import QPixmap
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens
        from parser import fight_from_dict, fight_to_dict

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            win.set_language("es")
            try:
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()

                # Start dungeon stopwatch manually to track multi-room splits
                t0 = time.monotonic() - 45.0
                win.stopwatch.start(now_wall=t0, manual=True)

                # Room 1: Cactifloro (with PA/PM/PW control & peak stat modifiers + drops)
                for ln in (
                    " INFO 22:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 22:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=91 Cactifloro breed : 1167 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 22:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=91 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
                    " INFO 22:00:02,000 [AWT-EventQueue-0] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
                    " INFO 22:00:02,100 [AWT-EventQueue-0] - [Información (combate)] Cactifloro: -2 170 PdV  (agua)",
                    " INFO 22:00:02,200 [AWT-EventQueue-0] - [Información (combate)] Cactifloro: -2 PA",
                    " INFO 22:00:02,210 [AWT-EventQueue-0] - [Información (combate)] Cactifloro: -3 PM",
                    " INFO 22:00:02,220 [AWT-EventQueue-0] - [Información (combate)] Cactifloro: -100 resistencia elemental (Belaura ébano)",
                    " INFO 22:00:02,230 [AWT-EventQueue-0] - [Información (combate)] PlayerOne: 1 PA (Asesino)",
                    " INFO 22:00:02,240 [AWT-EventQueue-0] - [Información (combate)] PlayerOne: 1 PW",
                    " INFO 22:00:02,250 [AWT-EventQueue-0] - [Información (combate)] PlayerOne: 25% de daños infligidos (Belaura púrpura)",
                    " INFO 22:00:02,260 [AWT-EventQueue-0] - [Información (combate)] PlayerOne: 25% de golpe crítico (Belaura púrpura)",
                    " INFO 22:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 1x Fragmento de poderoso cinturón fulgurante .",
                    " INFO 22:00:12,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 91",
                ):
                    win.state.feed_line(ln)
                f1 = win.state.fight_history[-1]
                win._record_fight_split(f1)

                # Verify PA/PM/PW control & peak stat modifiers + JSON round-trip persistence
                self.assertEqual(f1.ap_removed, 2)
                self.assertEqual(f1.mp_removed, 3)
                self.assertEqual(f1.ap_gained, 1)
                self.assertEqual(f1.wp_gained, 1)
                self.assertEqual(f1.stat_mods_player.get("dmg_pct"), 25)
                self.assertEqual(f1.stat_mods_player.get("crit_pct"), 25)
                self.assertEqual(f1.stat_mods_enemies.get("res_elem"), -100)
                rt = fight_from_dict(fight_to_dict(f1))
                self.assertEqual((rt.ap_removed, rt.mp_removed, rt.wp_gained), (2, 3, 1))
                self.assertEqual(rt.stat_mods_enemies.get("res_elem"), -100)
                # Room 2: Pampactus
                for ln in (
                    " INFO 22:01:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 22:01:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=92 Pampactus breed : 1168 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 22:01:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=92 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
                    " INFO 22:01:02,000 [AWT-EventQueue-0] - [Información (combate)] PlayerOne lanza el hechizo Flecha de Luz.",
                    " INFO 22:01:02,100 [AWT-EventQueue-0] - [Información (combate)] Pampactus: -3 800 PdV  (luz)",
                    " INFO 22:01:18,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 92",
                ):
                    win.state.feed_line(ln)
                f2 = win.state.fight_history[-1]
                win._record_fight_split(f2)
                # Multi-room splits recorded & persisted into dungeon PB
                self.assertEqual(len(win.stopwatch.room_splits), 2)
                win._save_dungeon_split()
                dg_rec = next(
                    v for v in win.cfg["records"].values() if v.get("kind") == "dungeon"
                )
                self.assertEqual(len(dg_rec["best_rooms"]), 2)
                # FightDetailView auto-switches Live Tactical during active fight & Post-Combat Summary on end
                live_f = win.state._new_fight(time.monotonic(), "22:02")
                live_f.active = True
                dash.combat_view.update_fight(live_f, win.state.session, True, time.monotonic())
                self.assertEqual(dash.combat_view.view_mode(), "live")
                # Finished fight auto-switches back to Post-Combat Summary and renders Control panel for f1
                dash.combat_view.update_fight(f1, win.state.session, True, time.monotonic())
                self.assertEqual(dash.combat_view.view_mode(), "summary")
                self.assertTrue(dash.combat_view.control_panel.isVisibleTo(dash.combat_view))
                self.assertIn("-2 PA", dash.combat_view.control_lbl.text())
                self.assertIn("-100", dash.combat_view.control_lbl.text())

                # Personal Bestiary coverflow carousel aggregates both monsters, navigates & filters
                best = win.state.bestiary_summary("all")
                self.assertEqual({e["name"] for e in best}, {"Cactifloro", "Pampactus"})
                dash.refresh(rebuild_lists=True, now_wall=time.monotonic())
                dash.splits_view._set_mode("bestiary")
                car = dash.splits_view.bestiary_carousel
                self.assertEqual(len(dash.splits_view._best_entries), 2)
                self.assertEqual(car.current_index(), 0)
                self.assertEqual(car._counter_lbl.text(), "1 / 2")
                self.assertEqual(car._dot_bar._count, 2)
                # Navigate forward wraps and updates index, hero name, and counter cleanly
                dash.splits_view._best_nav(1)
                self.assertEqual(dash.splits_view._best_idx, 1)
                self.assertEqual(car.current_index(), 1)
                self.assertEqual(car._counter_lbl.text(), "2 / 2")
                import art as _art_p3

                e1 = dash.splits_view._best_entries[1]
                self.assertEqual(
                    car._hero_card._name_lbl.text(),
                    _art_p3.monster_display_name(e1["name"], breed_id=e1.get("breed_id")),
                )
                # Dot-bar jump_to returns to index 0
                car.jump_to(0, animate=False)
                self.assertEqual(dash.splits_view._best_idx, 0)
                # Search filters entries and resets index cleanly
                dash.splits_view.bestiary_search.setText("Cacti")
                self.assertEqual(len(dash.splits_view._best_entries), 1)
                self.assertEqual(
                    car._hero_card._name_lbl.text(),
                    _art_p3.monster_display_name("Cactifloro"),
                )
                self.assertEqual(car._counter_lbl.text(), "1 / 1")
                self.assertFalse(car._left_peek.isVisible())
                self.assertFalse(car._right_peek.isVisible())
                # Discord PNG Summary Card exports a valid 780x470 PNG file
                out_png = base / "discord_card.png"
                saved = win.export_fight_png(fight=f1, out_path=out_png)
                self.assertEqual(saved, out_png)
                self.assertTrue(out_png.is_file())
                self.assertGreater(out_png.stat().st_size, 10_000)
                loaded_pm = QPixmap(str(out_png))
                self.assertEqual((loaded_pm.width(), loaded_pm.height()), (780, 470))
            finally:
                app.processEvents()
                win.close()

    def test_theorycraft_empirical_ab_comparator_and_wakfu_damage_calc(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens
        import parser as wakfu_parser
        import theorycraft

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")

        # 1. Official Wakfu damage formula accuracy (normal, x1.25 crit, expected, orientation, resistance)
        r = theorycraft.compute_wakfu_damage(
            base_dmg=100,
            elem_mastery=1500,
            sec_mastery=500,
            crit_mastery=400,
            dmg_inflicted_pct=50,
            crit_chance_pct=50,
            res_pct=50,
            orientation_mult=1.25,
        )
        # normal = 100 * 21.0 * 1.5 * 1.25 * 0.5 = 1968.75 -> 1969
        # crit   = 100 * 25.0 * 1.5 * 1.25 * 1.25 * 0.5 = 2929.6875 -> 2930
        self.assertEqual(r["normal"], 1969)
        self.assertEqual(r["crit"], 2930)
        self.assertEqual(r["expected"], 2449)
        self.assertEqual(theorycraft.wakfu_res_rating_to_pct(311), 50)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                dash = win.open_dashboard(hide_overlay=True)

                # Fight 1 under Build "Agua/Dist"
                win.set_active_build_tag("Agua/Dist")
                for ln in (
                    " INFO 20:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 20:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=201 Abráknido breed : 1167 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 20:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=201 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
                    " INFO 20:00:02,000 [AWT-EventQueue-0] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis. (Crítico)",
                    " INFO 20:00:02,100 [AWT-EventQueue-0] - [Información (combate)] Abráknido: -2 400 PdV  (agua)",
                    " INFO 20:00:04,000 [AWT-EventQueue-0] - [Información (combate)] PlayerOne lanza el hechizo Hidrólisis.",
                    " INFO 20:00:04,100 [AWT-EventQueue-0] - [Información (combate)] Abráknido: -1 600 PdV  (agua)",
                    " INFO 20:00:12,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 201",
                ):
                    win.state.feed_line(ln)

                # Fight 2 under Build "Fuego/Crít"
                win.set_active_build_tag("Fuego/Crít")
                for ln in (
                    " INFO 20:01:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 20:01:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=202 Abráknido breed : 1167 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 20:01:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=202 PlayerOne breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
                    " INFO 20:01:02,000 [AWT-EventQueue-0] - [Información (combate)] PlayerOne lanza el hechizo Luz Mala. (Crítico)",
                    " INFO 20:01:02,100 [AWT-EventQueue-0] - [Información (combate)] Abráknido: -5 200 PdV  (fuego)",
                    " INFO 20:01:12,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 202",
                ):
                    win.state.feed_line(ln)

                self.assertEqual(win.state.fight_history[0].build_tag, "Agua/Dist")
                self.assertEqual(win.state.fight_history[1].build_tag, "Fuego/Crít")
                # Round-trip JSON persistence of build_tag
                rt = wakfu_parser.fight_from_dict(wakfu_parser.fight_to_dict(win.state.fight_history[1]))
                self.assertEqual(rt.build_tag, "Fuego/Crít")

                # Empirical summary metrics
                emp = theorycraft.summarize_fights(theorycraft.select_bucket_fights(win.state, "all"))
                self.assertEqual(emp["fights"], 2)
                self.assertEqual(emp["spells"][0]["name"], "Luz Mala")
                self.assertEqual(emp["top_turns"][0]["damage"], 5200)
                self.assertEqual(emp["enemy_elements"][0]["enemy"], "Abráknido")

                # Switch Dashboard to Tab 5 (Theorycraft) & exercise all 4 sub-tabs + calc persistence
                dash.main_tabs.set_current(5, animate=False, emit=True)
                self.assertEqual(dash.main_stack.currentIndex(), 5)
                dash.refresh(rebuild_lists=True, now_wall=time.monotonic())
                tc = dash.theorycraft_view
                self.assertEqual(set(win.state.available_build_tags()), {"Agua/Dist", "Fuego/Crít"})
                tc._select_sub(1, trigger_catalog=False)
                self.assertEqual(tc.sub_stack.currentIndex(), 1)
                tc._select_sub(2, trigger_catalog=False)
                self.assertEqual(tc.sub_stack.currentIndex(), 2)
                tc._select_sub(3, trigger_catalog=False)
                self.assertEqual(tc.sub_stack.currentIndex(), 3)
                tc.calc_base_spin.setValue(120)
                self.assertEqual(win.cfg["theorycraft_calc"]["base_dmg"], 120)
                import art as _art_tc

                self.assertIn(_art_tc.spell_display_name("Luz Mala"), tc.calc_calib_lbl.text())

                # 2. Visual 14-Slot Equipment Builder (Paso 1): synthetic Ankama catalog,
                # Relic/Epic/2H/Unique-Ring rules, total stats + Send to Build A bridge
                import wakfu_builder_data as wb

                raw_etypes = [
                    {"definition": {"id": 134, "equipmentPositions": ["HEAD"], "equipmentDisabledPositions": []}},
                    {"definition": {"id": 103, "equipmentPositions": ["LEFT_HAND", "RIGHT_HAND"], "equipmentDisabledPositions": []}},
                    {"definition": {"id": 101, "equipmentPositions": ["FIRST_WEAPON"], "equipmentDisabledPositions": ["SECOND_WEAPON"]}},
                    {"definition": {"id": 189, "equipmentPositions": ["SECOND_WEAPON"], "equipmentDisabledPositions": []}},
                    {"definition": {"id": 133, "equipmentPositions": ["BELT"], "equipmentDisabledPositions": []}},
                    {"definition": {"id": 582, "equipmentPositions": ["PET"], "equipmentDisabledPositions": []}},
                ]
                raw_items = [
                    {
                        "definition": {
                            "item": {"id": 1, "level": 230, "baseParameters": {"itemTypeId": 134, "rarity": 4, "maximumShardSlotNumber": 4}, "graphicParameters": {"gfxId": 13429164}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 20, "params": [600.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 1053, "params": [280.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 149, "params": [240.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 80, "params": [40.0, 0.0]}}},
                            ],
                        },
                        "title": {"es": "BenK'asco", "en": "BenHelm", "fr": "BenCasque", "pt": "BenElmo"},
                    },
                    {
                        "definition": {
                            "item": {"id": 2, "level": 200, "baseParameters": {"itemTypeId": 103, "rarity": 5, "maximumShardSlotNumber": 3}, "graphicParameters": {"gfxId": 103001}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 31, "params": [1.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 150, "params": [10.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 1068, "params": [200.0, 0.0, 2.0, 0.0]}}},
                            ],
                        },
                        "title": {"es": "Gelanillo Reliquia", "en": "Gelano Relic", "fr": "Gelano", "pt": "Gelano"},
                    },
                    {
                        "definition": {
                            "item": {"id": 3, "level": 230, "baseParameters": {"itemTypeId": 133, "rarity": 5, "maximumShardSlotNumber": 4}, "graphicParameters": {"gfxId": 133001}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 31, "params": [1.0, 0.0]}}},
                            ],
                        },
                        "title": {"es": "Cinturón Reliquia 2", "en": "Relic Belt 2", "fr": "Ceinture Relique", "pt": "Cinto Relíquia"},
                    },
                    {
                        "definition": {
                            "item": {"id": 4, "level": 230, "baseParameters": {"itemTypeId": 101, "rarity": 7, "maximumShardSlotNumber": 4}, "graphicParameters": {"gfxId": 101001}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 120, "params": [450.0, 0.0]}}},
                                {"effect": {"definition": {"actionId": 80, "params": [271.0, 0.0]}}},
                            ],
                        },
                        "title": {"es": "Hacha Épica 2M", "en": "Epic 2H Axe", "fr": "Hache Épique", "pt": "Machado Épico"},
                    },
                    {
                        "definition": {
                            "item": {"id": 5, "level": 230, "baseParameters": {"itemTypeId": 189, "rarity": 4, "maximumShardSlotNumber": 3}, "graphicParameters": {"gfxId": 189001}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 875, "params": [15.0, 0.0]}}},
                            ],
                        },
                        "title": {"es": "Escudo Estelar", "en": "Star Shield", "fr": "Bouclier", "pt": "Escudo"},
                    },
                    {
                        "definition": {
                            "item": {"id": 6, "level": 0, "baseParameters": {"itemTypeId": 582, "rarity": 2, "maximumShardSlotNumber": 0}, "graphicParameters": {"gfxId": 58212127}},
                            "equipEffects": [
                                {"effect": {"definition": {"actionId": 20, "params": [15.0, 1.5]}}},
                            ],
                        },
                        "title": {"es": "Miaumiau Angora", "en": "Angora Bow Meow", "fr": "Chachagora", "pt": "Miaumiau"},
                    },
                ]
                parsed_cat = wb.parse_ankama_items(raw_items, raw_etypes, "1.94.test")
                cat = wb.BuilderCatalog(parsed_cat)
                # Pet scales to level 50: 15 + 1.5*50 = 90 HP
                self.assertEqual(cat.by_id[6]["s"]["hp"], 90)
                self.assertEqual(len(cat.search("HEAD", query="benk", max_lvl=230)), 1)

                bv = tc.builder_view
                bv.catalog = cat
                bv.level_spin.setValue(230)
                bv.equip_item("HEAD", 1)
                bv.equip_item("SECOND_WEAPON", 5)
                # Equipping 2H Axe automatically clears & locks SECOND_WEAPON
                notes_2h = bv.equip_item("FIRST_WEAPON", 4)
                self.assertTrue(notes_2h)
                self.assertNotIn("SECOND_WEAPON", bv._current_slots)
                self.assertTrue(bv.slot_buttons["SECOND_WEAPON"]._locked)
                # Equipping Relic #2 replaces Relic #1 automatically
                bv.equip_item("LEFT_HAND", 2)
                notes_rel = bv.equip_item("BELT", 3)
                self.assertTrue(notes_rel)
                self.assertNotIn("LEFT_HAND", bv._current_slots)
                self.assertEqual(bv._current_slots.get("BELT"), 3)
                # Equip pet + check totals (Res = 40 + 271 = 311 -> 50% official!)
                bv.equip_item("PET", 6)
                tots = bv._last_totals
                self.assertEqual(tots["totals"]["ap"], 7)  # 6 base + 1 belt
                self.assertEqual(tots["eff_res_pct"]["fire"], 50)
                self.assertEqual(tots["eff_mastery"]["fire"], 450)
                self.assertEqual(tots["totals"]["hp"], 50 + 2300 + 600 + 90)
                # Save preset persists to config.json & Send to Build A fills Calculator!
                bv.preset_combo.setCurrentText("Selíade 230")
                bv._save_current_preset()
                self.assertIn("Selíade 230", win.cfg["builder_builds"]["presets"])
                bv._send_to_calc("a")
                self.assertEqual(tc.sub_stack.currentIndex(), 3)
                self.assertEqual(tc._calc_spins["a"]["elem"].value(), 450)
                self.assertEqual(tc._calc_spins["a"]["sec"].value(), 280)
                self.assertEqual(tc._calc_spins["a"]["crit_m"].value(), 240)

                # 3. Paso 2: Shards (x2 double-bonus per slot), Sublimation pattern matching
                # (including White wildcards), Epic/Relic sublimations, & Official Aptitudes!
                self.assertEqual(wb.max_shard_level_for_item(230), 11)
                self.assertEqual(wb.max_shard_level_for_item(175), 9)
                self.assertTrue(wb.sublimation_matches_sockets([1, 2, 3], [1, 2, 3]))
                self.assertTrue(wb.sublimation_matches_sockets([1, 2, 3], [3, 1, 4, 3]))  # 4 = White wildcard
                self.assertFalse(wb.sublimation_matches_sockets([1, 1, 1], [1, 2, 1, 2]))

                # Add synthetic normal/epic/relic sublimations into catalog
                cat.sublimations = [
                    {"id": 9001, "gfx": 0, "kind": "normal", "pat": [1, 1, 1], "t": {"es": "Ruina II", "en": "Ruin II", "fr": "Ruine II", "pt": "Ruína II"}},
                    {"id": 9002, "gfx": 0, "kind": "epic", "pat": [], "t": {"es": "Inflexibilidad", "en": "Inflexibility", "fr": "Inflexibilité", "pt": "Inflexibilidade"}},
                    {"id": 9003, "gfx": 0, "kind": "relic", "pat": [], "t": {"es": "Robusto", "en": "Sturdy", "fr": "Robuste", "pt": "Robusto"}},
                ]
                cat.subs_by_id = {s["id"]: s for s in cat.sublimations}
                cat.normal_subs = [cat.sublimations[0]]
                cat.epic_subs = [cat.sublimations[1]]
                cat.relic_subs = [cat.sublimations[2]]

                # Distance shard (27098, red, val=1) on FIRST_WEAPON (in dbl!) at Lv.11 -> 1 * 11 * 2 = +22 each!
                # 3 red sockets -> +66 Distance Mastery + matches Ruina II ([1, 1, 1])!
                bv.set_enchants(
                    {
                        "FIRST_WEAPON": {
                            "sockets": [
                                {"color": 1, "shard_id": 27098, "level": 11},
                                {"color": 1, "shard_id": 27098, "level": 11},
                                {"color": 1, "shard_id": 27098, "level": 11},
                            ],
                            "sub_id": 9001,
                        }
                    },
                    epic_sub_id=9002,
                    relic_sub_id=9003,
                )
                self.assertEqual(bv._last_totals["shards_count"], 3)
                self.assertEqual(bv._last_totals["piece_subs_count"], 1)
                self.assertEqual(bv._last_totals["epic_sub_id"], 9002)
                self.assertEqual(bv._last_totals["relic_sub_id"], 9003)
                # Distance mastery = 280 (helm) + 66 (3x doubled Lv11 shards) = 346!
                self.assertEqual(bv._last_totals["totals"]["dist_mastery"], 346)
                self.assertTrue(bv.slot_buttons["FIRST_WEAPON"]._has_sub)

                # Aptitudes: Lv.230 budgets (58/57/57/57/4 = 233: L-1 regular + 4 Major), apply DD Distance preset!
                import builder_ui
                self.assertEqual(wb.aptitude_budgets(230), {"int": 58, "str": 57, "agi": 57, "cha": 57, "maj": 4})
                apt_dlg = builder_ui._AptitudesDialog(230, {})
                apt_dlg._apply_preset("dist")
                bv.set_aptitudes(apt_dlg.aptitudes)
                tots_p2 = bv._last_totals
                self.assertEqual(tots_p2["apts_spent"], 233)
                self.assertEqual(tots_p2["totals"]["ap"], 8)  # 6 base + 1 relic belt + 1 Major AP
                self.assertEqual(tots_p2["totals"]["mp"], 4)  # 3 base + 1 Major MP
                self.assertEqual(tots_p2["totals"]["di"], 10)  # +10% Major DI
                # Send to Build B -> Calculator receives Major +10% DI and increased Dist/Elem/Crit!
                bv._send_to_calc("b")
                self.assertEqual(tc._calc_spins["b"]["di"].value(), 10)
                self.assertGreater(tc._calc_spins["b"]["sec"].value(), 346)
                # Persistence in config.json retains enchants, epic/relic subs, and aptitudes
                saved_p = win.cfg["builder_builds"]["presets"]["Selíade 230"]
                self.assertEqual(saved_p["epic_sub"], 9002)
                self.assertEqual(saved_p["relic_sub"], 9003)
                self.assertEqual(saved_p["aptitudes"]["maj_di"], 1)

                # Step 3 polish: WakForge MIT sublimation descriptions, custom frameless WakfuDialog,
                # direct class/gender picker, and shareable Theorycraft Build PNG card!
                wf_mock = {
                    "states": {
                        5980: {
                            "id": "5980",
                            "descriptionData": [{"indented": False, "text": "5980_0", "num_0": {"level_1": 5, "level_2": 10}}],
                        }
                    },
                    "langs": {"es": {"5980_0": "{num_0}% de daños indirectos"}, "en": {"5980_0": "{num_0}% indirect damage"}},
                }
                sub_raw = [
                    {
                        "definition": {
                            "item": {
                                "id": 9001,
                                "level": 1,
                                "baseParameters": {"itemTypeId": 812, "rarity": 3},
                                "graphicParameters": {"gfxId": 81228823},
                                "sublimationParameters": {"slotColorPattern": [1, 1, 1], "isEpic": False, "isRelic": False},
                            },
                            "equipEffects": [{"effect": {"definition": {"actionId": 304, "params": [5980.0, 0.0, 2.0]}}}],
                        },
                        "title": {"es": "Ruina II", "en": "Ruin II", "fr": "Ruine II", "pt": "Ruína II"},
                        "description": {"es": "Acumular hasta nivel 6.", "en": "Stack up to level 6."},
                    }
                ]
                cat_desc = wb.BuilderCatalog(wb.parse_ankama_items(sub_raw, raw_etypes, "1.94.test", state_descs=wf_mock))
                self.assertEqual(cat_desc.sublimation_desc(cat_desc.subs_by_id[9001], "es"), "10% de daños indirectos")
                self.assertEqual(cat_desc.sublimation_max_level(cat_desc.subs_by_id[9001]), 6)

                # All custom dialogs use shared frameless WakfuDialog
                from PyQt5.QtCore import Qt
                from PyQt5.QtGui import QPixmap
                import art as wakfu_art
                self.assertIsInstance(apt_dlg, wakfu_art.WakfuDialog)
                self.assertTrue(bool(apt_dlg.windowFlags() & Qt.FramelessWindowHint))
                dp_dlg = krosmolens.DofusPickerDialog(None, win.cfg, base, lambda *_a: None)
                self.assertIsInstance(dp_dlg, wakfu_art.WakfuDialog)
                self.assertTrue(bool(dp_dlg.windowFlags() & Qt.FramelessWindowHint))
                dp_dlg.close()
                apt_dlg.close()

                # Direct class & gender picker in Equipador + Build PNG export
                ix_cra = bv.breed_combo.findData(9)  # Ocra
                self.assertGreater(ix_cra, 0)
                bv.breed_combo.setCurrentIndex(ix_cra)
                bv._on_sex_toggle()
                self.assertEqual(bv._effective_character(), (9, 1))
                self.assertEqual(win.cfg["builder_builds"]["presets"]["Selíade 230"]["breed"], 9)
                self.assertEqual(win.cfg["builder_builds"]["presets"]["Selíade 230"]["sex"], 1)

                png_out = base / "test_build_card.png"
                saved_png = bv.export_build_png(dest_path=png_out, copy_clipboard=False)
                self.assertEqual(saved_png, png_out)
                self.assertTrue(png_out.is_file() and png_out.stat().st_size > 8000)
                pm_check = QPixmap(str(png_out))
                self.assertEqual((pm_check.width(), pm_check.height()), (1160, 660))
            finally:
                app.processEvents()
                win.close()

    def test_full_multilang_checkbox_entities_and_ui_localization(self) -> None:
        """Verify QCheckBox retranslation, entity localization (monsters/items/states), 'PJ'/'Combate' fixes, and zero i18n duplicates."""
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import ast
        import time
        from PyQt5.QtWidgets import QApplication, QLabel
        import art
        import i18n
        import krosmolens
        from parser import FightStats

        # 1. i18n.py has zero duplicate keys and exact 4-language parity + real PT tutorial
        tree = ast.parse(Path("i18n.py").read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "_TRANSLATIONS":
                for k_node, v_node in zip(node.value.keys, node.value.values):
                    seen: set[str] = set()
                    for kk in v_node.keys:
                        self.assertNotIn(kk.value, seen, f"Duplicate i18n key {k_node.value}.{kk.value}")
                        seen.add(kk.value)
        es_keys = set(i18n._TRANSLATIONS["es"])
        for lang in i18n.LANGS:
            self.assertEqual(set(i18n._TRANSLATIONS[lang]), es_keys)
        self.assertEqual(i18n._TRANSLATIONS["pt"]["tut_s3_title"], "Combate ao vivo")

        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                # Start in Spanish, open dashboard, then switch to English/French/Portuguese
                win.set_language("es")
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()

                # Seed 2 fights: one with Abráknido Ancestral + Spanish loot, one with no enemies ("Combate")
                f_named = FightStats(
                    number=1,
                    active=False,
                    start_clock="13:45",
                    damage_dealt=14141,
                    initial_enemy_names=["Abráknido Ancestral"],
                    enemies={"Abráknido Ancestral"},
                    enemy_breeds={"Abráknido Ancestral": 4886},
                    drops=[(1, "Fragmento de sombrero de Roble Blando"), (5, "Raíz sombría")],
                    drops_by_item={"Fragmento de sombrero de Roble Blando": 1, "Raíz sombría": 5},
                    drops_count=6,
                )
                f_unnamed = FightStats(number=2, active=False, start_clock="12:34", damage_dealt=9100)
                win.state.player_name = "PlayerOne"
                win.state.fight_history = [f_named, f_unnamed]
                win.state.last_fight = f_unnamed
                win.state.session.fights = 2
                win.state.session.wins = 2
                win.state.session.drops_by_item = dict(f_named.drops_by_item)
                win.state.session.drops_count = 6

                # Switch ES -> EN and verify QCheckBox labels, telemetry ribbon, History & Loot all translate!
                win.set_language("en")
                dash.refresh(True, time.monotonic())
                app.processEvents()

                for mkey, ikey in (
                    ("states", "pills_ch_states"),
                    ("farm", "pills_ch_farm"),
                    ("alerts", "pills_ch_alerts"),
                    ("turns", "pills_ch_turns"),
                ):
                    self.assertEqual(
                        dash._pills_metric_checks[mkey].text(),
                        i18n._TRANSLATIONS["en"][ikey],
                    )

                ribbon_txt = dash.telemetry_summary_lbl.text()
                self.assertNotIn(" PJ", ribbon_txt)
                self.assertIn("1 char", ribbon_txt)
                self.assertIn("Record", ribbon_txt)

                hist_texts = [lbl.text() for lbl in dash.history_view.findChildren(QLabel)]
                self.assertTrue(any("Combat" in t and "Combate" not in t for t in hist_texts))

                # When local Wakfu i18n jars exist, verify real monster/item/state/description localization
                if art.default_gui_jar_path().is_file() and art.default_i18n_jar_path("en").is_file():
                    self.assertEqual(
                        art.monster_display_name("Abráknido Ancestral", breed_id=4886, lang="en"),
                        "Ancestral Treechnid",
                    )
                    self.assertEqual(
                        art.item_display_name("Fragmento de sombrero de Roble Blando", lang="en"),
                        "Soft Oak Hat Fragment",
                    )
                    self.assertEqual(art.state_display_name("Estabilizado", lang="en"), "Stabilized")
                    self.assertIn("cannot be moved", art.state_description("Estabilizado", lang="en").lower())
                    self.assertTrue(any("Ancestral Treechnid" in t for t in hist_texts))
                    loot_texts = [lbl.text() for lbl in dash.loot_view.findChildren(QLabel)]
                    self.assertIn("Soft Oak Hat Fragment", loot_texts)
                    self.assertIn("Dark Root", loot_texts)

                # Switch to French and verify checkboxes + ribbon ("1 perso") retranslate too
                win.set_language("fr")
                dash.refresh(True, time.monotonic())
                app.processEvents()
                self.assertEqual(
                    dash._pills_metric_checks["states"].text(),
                    i18n._TRANSLATIONS["fr"]["pills_ch_states"],
                )
                self.assertIn("1 perso", dash.telemetry_summary_lbl.text())
            finally:
                app.processEvents()
                win.close()


    def test_audio_chimes_use_cached_file_async_playback(self) -> None:
        from types import SimpleNamespace
        from unittest import mock
        import audio

        calls: list[tuple[str, int]] = []
        fake_ws = SimpleNamespace(
            SND_FILENAME=0x20000,
            SND_ASYNC=0x1,
            SND_NODEFAULT=0x2,
            SND_MEMORY=0x4,
            PlaySound=lambda path, flags: calls.append((path, flags)),
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            with mock.patch.object(audio, "winsound", fake_ws), mock.patch.object(
                audio.tempfile, "gettempdir", return_value=tmp_dir
            ):
                audio.play_alert_chime(0.25)
                audio.play_alert_chime(0.25)
                audio.play_state_expire_chime(0.22)
                audio.play_vip_loot_chime(0.28)

            self.assertEqual(len(calls), 4)
            # Identical chime + volume reuses the exact same cached WAV file
            self.assertEqual(calls[0][0], calls[1][0])
            expected_flags = fake_ws.SND_FILENAME | fake_ws.SND_ASYNC | fake_ws.SND_NODEFAULT
            for wav_path, flags in calls:
                self.assertEqual(flags, expected_flags)
                self.assertFalse(flags & fake_ws.SND_MEMORY)
                p = Path(wav_path)
                self.assertTrue(p.is_file())
                self.assertTrue(p.read_bytes().startswith(b"RIFF"))

    def test_config_atomic_save_corrupt_recovery_and_deepcopy(self) -> None:
        import audio

        with tempfile.TemporaryDirectory() as tmp_dir:
            cfg_path = Path(tmp_dir) / "config.json"
            cfg1 = audio.load_config(cfg_path)
            cfg1["builder_builds"]["slot_a"] = {"id": 99}
            cfg1["theorycraft_calc"]["base_dmg"] = 123
            self.assertEqual(audio.DEFAULT_CONFIG["builder_builds"], {})
            self.assertEqual(audio.DEFAULT_CONFIG["theorycraft_calc"], {})

            audio.save_config(cfg_path, cfg1)
            self.assertFalse(cfg_path.with_suffix(".json.tmp").exists())
            reloaded = audio.load_config(cfg_path)
            self.assertEqual(reloaded["builder_builds"]["slot_a"]["id"], 99)

            # Corrupt JSON falls back cleanly and saves a .corrupt backup
            cfg_path.write_text("{corrupt_json", encoding="utf-8")
            recovered = audio.load_config(cfg_path)
            self.assertEqual(recovered["language"], audio.DEFAULT_CONFIG["language"])
            self.assertTrue(cfg_path.with_suffix(".json.corrupt").is_file())

    def test_narrator_voice_volume_and_priority_queue(self) -> None:
        import array
        import io
        import threading
        import wave
        from types import SimpleNamespace
        from unittest import mock
        import narrator as _nar

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            # Generate 4 small distinct 16-bit mono WAV files
            wavs: dict[str, Path] = {}
            pcm_full = array.array("h", [16000, -16000] * 400).tobytes()
            for name in ("first", "low", "mid", "crit", "crit2"):
                p = tmp / f"{name}.wav"
                with wave.open(str(p), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(22050)
                    wf.writeframes(pcm_full)
                wavs[name] = p

            # Volume scaling: 1.0 + none stays None; 0.25 scales amplitude down cleanly
            self.assertIsNone(_nar.process_voice_wav_fx(wavs["first"], "none", volume=1.0))
            quiet_bytes = _nar.process_voice_wav_fx(wavs["first"], "none", volume=0.25)
            self.assertIsNotNone(quiet_bytes)
            assert quiet_bytes is not None
            with wave.open(io.BytesIO(quiet_bytes), "rb") as wf:
                q_samples = array.array("h")
                q_samples.frombytes(wf.readframes(wf.getnframes()))
            peak = max(abs(s) for s in q_samples)
            self.assertGreater(peak, 3000)
            self.assertLess(peak, 5000)

            # Queue ordering, bounded overflow drop, and mute at volume=0
            played: list[str] = []
            first_started = threading.Event()
            release_first = threading.Event()

            def fake_play(path_str: str, flags: int) -> None:
                stem = Path(path_str).stem
                played.append(stem)
                if stem == "first":
                    first_started.set()
                    release_first.wait(timeout=2.0)

            fake_ws = SimpleNamespace(
                SND_FILENAME=0x20000,
                SND_NODEFAULT=0x2,
                PlaySound=fake_play,
            )
            with mock.patch.object(_nar, "winsound", fake_ws), mock.patch.object(
                _nar.tempfile, "gettempdir", return_value=tmp_dir
            ):
                self.assertFalse(_nar.play_voice_wav(wavs["first"], volume=0.0))
                self.assertTrue(_nar.play_voice_wav(wavs["first"], volume=1.0, priority=1))
                self.assertTrue(first_started.wait(timeout=2.0))
                # Enqueue 4 clips while "first" is playing -> cap=3 drops "low" (priority=2)
                _nar.play_voice_wav(wavs["low"], volume=1.0, priority=2)
                _nar.play_voice_wav(wavs["mid"], volume=1.0, priority=1)
                _nar.play_voice_wav(wavs["crit"], volume=1.0, priority=0)
                _nar.play_voice_wav(wavs["crit2"], volume=1.0, priority=0)
                release_first.set()
                self.assertTrue(_nar.wait_voice_queue_idle(timeout=2.0))

            self.assertEqual(played, ["first", "crit", "crit2", "mid"])

    def test_block2_wakfu_dir_single_instance_history_filters_build_code_charts_and_version(self) -> None:
        import os
        import time
        from PyQt5.QtWidgets import QApplication
        import art
        import builder_ui
        import krosmolens as kl
        import parser as wakfu_parser
        import wakfu_builder_data as wb

        app = QApplication.instance() or QApplication([])

        # 1. Wakfu folder discovery & set_wakfu_dir normalization
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir) / "SteamWakfu"
            jar = root / "contents" / "gui_jar" / "gui.jar"
            jar.parent.mkdir(parents=True, exist_ok=True)
            jar.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
            self.assertEqual(art._normalize_wakfu_contents(root), root / "contents")
            self.assertEqual(art._normalize_wakfu_contents(jar), root / "contents")
            self.assertIsNone(art._normalize_wakfu_contents(Path(tmp_dir) / "empty"))
            prev_custom = art._CUSTOM_WAKFU_DIR
            try:
                self.assertEqual(art.set_wakfu_dir(root), root / "contents")
                self.assertEqual(art.default_gui_jar_path(), jar)
            finally:
                art.set_wakfu_dir(prev_custom)

        # 2. Single-instance guard IPC
        srv_name = f"KrosmoLens.TestGuard.{os.getpid()}.{time.time_ns()}"
        g1 = kl._SingleInstanceGuard(srv_name)
        g2 = kl._SingleInstanceGuard(srv_name)
        signaled: list[bool] = []
        g1.set_callback(lambda: signaled.append(True))
        try:
            self.assertTrue(g1.try_acquire())
            self.assertFalse(g2.try_acquire())
            for _ in range(15):
                app.processEvents()
                if signaled:
                    break
                time.sleep(0.02)
            self.assertTrue(signaled)
        finally:
            g2.close()
            g1.close()

        # 3. HistoryView search, outcome/tag filters & FightCompareDialog
        st = wakfu_parser.WakfuState()
        f1 = wakfu_parser.FightStats(number=1, damage_dealt=4000, damage_taken=500, turns=3, xp=1200, kamas=150, build_tag="Fuego")
        f1.enemies.add("Jalató")
        f1.spells["Hidrólisis"] = wakfu_parser.SpellStats(uses=2, hits=2, damage=2500)
        f1.turn_history = [
            wakfu_parser.TurnStats(number=1, damage_dealt=1500, healing=200, damage_taken=100),
            wakfu_parser.TurnStats(number=2, damage_dealt=2500, healing=0, damage_taken=400),
        ]
        f2 = wakfu_parser.FightStats(number=2, damage_dealt=9500, damage_taken=1200, turns=4, xp=3500, kamas=600, player_ko=True, build_tag="Agua")
        f2.enemies.add("Abráknido")
        f2.spells["¡Fondo!"] = wakfu_parser.SpellStats(uses=3, hits=3, damage=5100)
        st.fight_history.extend([f1, f2])

        hv = kl.HistoryView()
        hv.update_history(st, True, time.monotonic())
        self.assertEqual(len(hv._card_frames), 2)
        hv.search_edit.setText("abrák")
        self.assertEqual(list(hv._card_frames.keys()), [1])
        hv.search_edit.clear()
        hv.outcome_combo.setCurrentIndex(hv.outcome_combo.findData("win"))
        self.assertEqual(list(hv._card_frames.keys()), [0])
        hv.outcome_combo.setCurrentIndex(hv.outcome_combo.findData("all"))
        hv.tag_combo.setCurrentIndex(hv.tag_combo.findData("Agua"))
        self.assertEqual(list(hv._card_frames.keys()), [1])
        hv.tag_combo.setCurrentIndex(0)
        hv.toggle_compare_pick(0)
        self.assertFalse(hv.compare_btn.isEnabled())
        hv.toggle_compare_pick(1)
        self.assertTrue(hv.compare_btn.isEnabled())
        cmp_dlg = hv.open_compare_dialog()
        self.assertIsNotNone(cmp_dlg)
        if cmp_dlg is not None:
            cmp_dlg.close()

        # 4. Shareable build code KRL1 round-trip & validation
        snap = {
            "level": 230,
            "breed": 20,
            "sex": 1,
            "slots": {"HEAD": 1001, "BELT": 2002},
            "enchants": {"HEAD": {"sockets": [{"color": 1, "shard_id": 10, "level": 9}], "sub_id": 555}},
            "epic_sub": 777,
            "relic_sub": 888,
            "aptitudes": {"int_res": 10, "str_elem": 20},
        }
        code = wb.encode_build_code(snap, name="Ouginak Crit")
        self.assertTrue(code.startswith("KRL1:"))
        dec_name, dec_entry = wb.decode_build_code(code)
        self.assertEqual(dec_name, "Ouginak Crit")
        self.assertEqual(dec_entry["slots"], {"HEAD": 1001, "BELT": 2002})
        self.assertEqual(dec_entry["epic_sub"], 777)
        self.assertEqual(dec_entry["aptitudes"]["int_res"], 10)
        with self.assertRaises(ValueError):
            wb.decode_build_code("INVALID:abc")

        with tempfile.TemporaryDirectory() as tmp_b:
            bv = builder_ui.BuilderView(base_dir=Path(tmp_b))
            self.assertTrue(bv.import_build_code(code))
            self.assertEqual(bv._current_level, 230)
            self.assertEqual(bv._current_slots.get("HEAD"), 1001)
            re_code = bv.export_build_code(copy_clipboard=False)
            self.assertTrue(re_code.startswith("KRL1:"))
            self.assertFalse(bv.import_build_code("BROKEN"))
            bv.close()

        # 5. Native QPainter charts render cleanly in both modes
        t_chart = kl._MiniMetricChart("turns")
        t_chart.set_turn_series(f1)
        self.assertTrue(t_chart.isVisibleTo(t_chart) or not t_chart.isHidden())
        t_chart.resize(260, 88)
        self.assertFalse(t_chart.grab().isNull())

        s_chart = kl._MiniMetricChart("session")
        s_chart.set_session_series([f1, f2])
        self.assertFalse(s_chart.isHidden())
        s_chart.resize(260, 88)
        self.assertFalse(s_chart.grab().isNull())

        # 6. Semver comparison, centralized APP_VERSION, and 4-language WhatsNewDialog release banner
        self.assertTrue(kl._parse_semver("v1.2.0") > kl._parse_semver(kl.APP_VERSION))
        self.assertFalse(kl._parse_semver(f"v{kl.APP_VERSION}") > kl._parse_semver(kl.APP_VERSION))
        import dialogs
        import i18n

        prev_lang = i18n.get_language()
        try:
            for lc in ("es", "en", "fr", "pt"):
                i18n.set_language(lc)
                wn = dialogs.WhatsNewDialog("v1.1.0", release_notes="Test notes")
                self.assertIsNotNone(wn.banner_path)
                self.assertEqual(wn.banner_path.name, f"whats_new_v1.1.0_{lc}.png")
                self.assertIsNotNone(wn.banner_label)
                self.assertFalse(wn.grab().isNull())
                wn.close()
        finally:
            i18n.set_language(prev_lang)

    def test_art_jar_cache_idle_close_and_async_warmup(self) -> None:
        import threading
        import zipfile
        import art

        # 1. Temp jars are never left locked on Windows
        with tempfile.TemporaryDirectory() as tmp_dir:
            zpath = Path(tmp_dir) / "mini.jar"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("hello.txt", b"ok")
            names = art._jar_namelist(zpath)
            self.assertIn("hello.txt", names)
            self.assertEqual(art._read_jar_entry(zpath, "hello.txt"), b"ok")
            self.assertNotIn(str(zpath), art._JAR_HANDLES)

        # 2. Real gui.jar (when present) caches namelist, closes cleanly, and warms asynchronously
        jar = art.default_gui_jar_path()
        if jar.is_file():
            art.close_jar_caches(clear_names=True)
            names = art._jar_namelist(jar)
            self.assertGreater(len(names), 100)
            self.assertIn(str(jar), art._JAR_HANDLES)
            art.close_jar_caches()
            self.assertEqual(len(art._JAR_HANDLES), 0)

            done = threading.Event()
            t = art.warmup_game_indices_async(on_ready=done.set)
            self.assertIsNotNone(t)
            self.assertTrue(done.wait(timeout=15.0))
            self.assertTrue(len(art._LOADED_I18N_JARS) >= 1)
            self.assertIsNotNone(art._BDATA_INDEX_KEY)
            art.close_jar_caches()

    def test_modes_redesign_settings_tab_universal_solo_filter_and_startup(self) -> None:
        import time
        from PyQt5.QtWidgets import QApplication
        import art
        import krosmolens as kl
        import parser as wakfu_parser

        app = QApplication.instance() or QApplication([])

        # 1. Windows startup registry helper (isolated test key, never touches real Run key)
        if sys.platform == "win32":
            test_reg = r"Software\KrosmoLensTestStartup"
            try:
                self.assertFalse(art.is_windows_startup_enabled("KLTest", reg_path=test_reg))
                self.assertTrue(
                    art.set_windows_startup_enabled(True, Path("."), "KLTest", reg_path=test_reg)
                )
                self.assertTrue(art.is_windows_startup_enabled("KLTest", reg_path=test_reg))
                self.assertTrue(
                    art.set_windows_startup_enabled(False, Path("."), "KLTest", reg_path=test_reg)
                )
                self.assertFalse(art.is_windows_startup_enabled("KLTest", reg_path=test_reg))
            finally:
                try:
                    import winreg

                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, test_reg)
                except OSError:
                    pass

        # 2. Integrated Global Session sub-tab, redesigned Modes, Settings tab & Universal/Individual Solo Filter
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = kl.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                dash = win.open_dashboard(hide_overlay=True)
                self.assertEqual(dash.main_stack.count(), 8)

                # Tab 1 merges Character/Loot and Global Session via sub-switch
                dash.main_tabs.set_current(1, animate=False, emit=True)
                self.assertEqual(dash.char_sub_stack.currentIndex(), 0)
                dash._set_char_sub_tab(1)
                self.assertEqual(dash.char_sub_stack.currentIndex(), 1)
                dash._set_char_sub_tab(0)

                # Universal Solo-Self button toggles all 3 individual flags, and individual flags remain independent
                self.assertEqual(win.universal_only_self_state(), "none")
                win.set_universal_only_self(True)
                self.assertEqual(win.universal_only_self_state(), "all")
                self.assertTrue(win.cfg["narrator_only_self"])
                self.assertTrue(win.cfg["pills_ranking_only_self"])
                self.assertTrue(win.cfg["states_only_self"])

                win.set_narrator_only_self(False)
                self.assertEqual(win.universal_only_self_state(), "custom")
                self.assertFalse(win.cfg["narrator_only_self"])
                self.assertTrue(win.cfg["pills_ranking_only_self"])
                self.assertTrue(win.cfg["states_only_self"])

                # States & Party filtering respects states_only_self
                f = wakfu_parser.FightStats(number=1, active=True)
                f.active_states[("Héroe", "Furia")] = wakfu_parser.ActiveState(
                    target="Héroe", name="Furia", is_player=True, level=1, remaining_turns=2
                )
                f.active_states[("Jalató", "Lana")] = wakfu_parser.ActiveState(
                    target="Jalató", name="Lana", is_player=False, level=1, remaining_turns=2
                )
                f.party_members["Héroe"] = wakfu_parser.PartyMemberStats(name="Héroe", is_local_player=True, damage_dealt=1200)
                f.party_members["Aliado"] = wakfu_parser.PartyMemberStats(name="Aliado", is_local_player=False, damage_dealt=900)
                win.state.player_name = "Héroe"
                win.state.in_fight = True
                win.state.current_fight = f
                win.states_view.update_states(win.state, win.cfg, f, force=True)
                self.assertIn("1", win.states_view.summary_lbl.text())
                win.party_view.update_party(f, win.state.session, time.monotonic(), rebuild=True, local_name="Héroe", only_self=True)
                self.assertIn("1", win.party_view.summary_lbl.text())

                # Quick display presets & Settings controls
                win.apply_display_preset("window_only")
                self.assertFalse(win.cfg["narrator_popup_enabled"])
                self.assertFalse(win.cfg["pills_enabled"])
                win.apply_display_preset("streamer_solo")
                self.assertEqual(win.universal_only_self_state(), "all")
                win.apply_display_preset("full_hud")
                self.assertEqual(win.universal_only_self_state(), "none")

                dash.main_tabs.set_current(7, animate=False, emit=True)
                dash.cfg_volume_slider.setValue(72)
                self.assertAlmostEqual(win.cfg["volume"], 0.72, places=2)
                app.processEvents()
            finally:
                app.processEvents()
                win.close()

    def test_rift_turn_sync_floating_deltas_and_xp_banner(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens as kl
        import parser as wakfu_parser

        app = QApplication.instance() or QApplication(sys.argv)
        i18n.set_language("es")

        # 1. Dimensional Rift turn-sync: end-of-turn aura AP tick on another entity must NOT steal turn_actor,
        # while an authoritative enemy spell cast still does NOT increment local_turn_ends.
        st = wakfu_parser.WakfuState()
        st.feed_line(" INFO 21:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
        st.feed_line(
            " INFO 21:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=901 "
            "Abráknido Ancestral breed : 5 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
        )
        st.feed_line(
            " INFO 21:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=901 "
            "Leunaam breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}"
        )
        # Turn 1: local player casts, gets PA/PM/PW/heal/armor, aura ticks on enemy, then turn ends
        for ln in (
            " INFO 21:00:02,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam lanza el hechizo Hidrólisis.",
            " INFO 21:00:02,050 [AWT-EventQueue-0] - [Información (combate)] Leunaam: 2 PA (Asesino)",
            " INFO 21:00:02,060 [AWT-EventQueue-0] - [Información (combate)] Leunaam: 1 PM",
            " INFO 21:00:02,070 [AWT-EventQueue-0] - [Información (combate)] Leunaam: 1 PW",
            " INFO 21:00:02,080 [AWT-EventQueue-0] - [Información (combate)] Leunaam: +1 250 PdV",
            " INFO 21:00:02,090 [AWT-EventQueue-0] - [Información (combate)] Leunaam: 640 Armadura",
            " INFO 21:00:02,100 [AWT-EventQueue-0] - [Información (combate)] Abráknido Ancestral: 2 PA (Belaura marfil)",
            " INFO 21:00:05,000 [AWT-EventQueue-0] - [Información (combate)] 18 segundos devueltos para el siguiente turno.",
        ):
            st.feed_line(ln)
        f = st.current_fight
        self.assertIsNotNone(f)
        self.assertEqual(f.turns, 2)
        self.assertEqual(f.local_turn_ends, 1)
        self.assertEqual(f.local_turn_ends + 1, f.turns)

        # Enemy casts a spell before a turn-end line -> must NOT increment local_turn_ends
        st.feed_line(
            " INFO 21:00:06,000 [AWT-EventQueue-0] - [Información (combate)] Abráknido Ancestral lanza el hechizo Raíz."
        )
        st.feed_line(
            " INFO 21:00:07,000 [AWT-EventQueue-0] - [Información (combate)] 10 segundos devueltos para el siguiente turno."
        )
        self.assertEqual(f.local_turn_ends, 1)

        # Turn 2: local player idles/passes turn (turn_actor is None) -> fallback to local player increments
        st.feed_line(
            " INFO 21:00:10,000 [AWT-EventQueue-0] - [Información (combate)] 25 segundos devueltos para el siguiente turno."
        )
        self.assertEqual(f.local_turn_ends, 2)

        # Floating deltas exclude PA/PM/PW and track heal, armor, and incoming damage (with Armor vs HP split)
        kinds_amounts = [(d["kind"], d["amount"]) for d in st.floating_deltas]
        self.assertEqual(
            kinds_amounts,
            [("heal", 1250), ("armor", 640)],
        )
        # Incoming hit exceeding local armor pool (640) splits into 640 armor + 360 HP (total 1000)
        st.feed_line(
            " INFO 21:00:11,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam: -1.000 PdV  (tierra)"
        )
        ev_split = st.floating_deltas[-1]
        self.assertEqual(ev_split["kind"], "damage_taken")
        self.assertEqual(ev_split["amount"], 1000)
        self.assertEqual(ev_split["armor_dmg"], 640)
        self.assertEqual(ev_split["hp_dmg"], 360)
        self.assertEqual(f.local_armor_pool, 0)
        # Subsequent hit with 0 armor goes 100% to HP
        st.feed_line(
            " INFO 21:00:12,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam: -450 PdV  (tierra)"
        )
        ev_hp = st.floating_deltas[-1]
        self.assertEqual((ev_hp["amount"], ev_hp["armor_dmg"], ev_hp["hp_dmg"]), (450, 0, 450))
        # New armor + smaller hit -> 100% absorbed by armor (0 HP lost, remaining armor tracked)
        st.feed_line(
            " INFO 21:00:13,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam: 800 Armadura"
        )
        st.feed_line(
            " INFO 21:00:13,500 [AWT-EventQueue-0] - [Información (combate)] Leunaam: -300 PdV  (tierra)"
        )
        ev_arm = st.floating_deltas[-1]
        self.assertEqual((ev_arm["amount"], ev_arm["armor_dmg"], ev_arm["hp_dmg"]), (300, 300, 0))
        self.assertEqual(f.local_armor_pool, 500)

        # XP gain event emitted for centered XP banner
        st.feed_line(
            " INFO 21:00:15,000 [AWT-EventQueue-0] - [Información (combate)] "
            "Leunaam: +18.000.000 puntos de XP.  Próximo nivel en: 90.000.000."
        )
        self.assertEqual(st.xp_gain_seq, 1)
        self.assertIsNotNone(st.last_xp_event)
        self.assertEqual(st.last_xp_event["xp"], 18_000_000)
        self.assertGreater(st.last_xp_event["new_pct"], 0.0)

        # 2. UI windows (FloatingDeltaOverlayWindow, XpProgressBannerWindow) & Modos controls
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = kl.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                dash = win.open_dashboard(hide_overlay=True)
                t0 = time.monotonic()

                # Coalescing within 0.16s (combining armor/HP breakdown) & paint verification
                win.delta_overlay.push_delta("damage_taken", 1000, now_wall=t0, armor_dmg=640, hp_dmg=360)
                win.delta_overlay.push_delta("damage_taken", 450, now_wall=t0 + 0.05, armor_dmg=0, hp_dmg=450)
                self.assertEqual(len(win.delta_overlay._items), 1)
                self.assertEqual(win.delta_overlay._items[0]["amount"], 1450)
                self.assertEqual(win.delta_overlay._items[0]["armor_dmg"], 640)
                self.assertEqual(win.delta_overlay._items[0]["hp_dmg"], 810)
                self.assertIn("640", win.delta_overlay._items[0]["subtext"])
                self.assertIn("810", win.delta_overlay._items[0]["subtext"])
                win.delta_overlay.trigger_sample(now_wall=t0 + 0.5)
                self.assertFalse(win.delta_overlay.grab().isNull())

                # Screen-edge vignette flash renders for hit (red), heal (green) & armor (cyan)
                for fk in ("damage_taken", "heal", "armor"):
                    win.screen_vignette.flash(fk, screen_index=0)
                    win.screen_vignette._age = win.screen_vignette.RAMP_IN_S
                    self.assertTrue(win.screen_vignette.isVisible())
                    self.assertFalse(win.screen_vignette.grab().isNull())
                win.screen_vignette.stop()
                self.assertFalse(win.screen_vignette.isVisible())

                # Calibration mode opens 3 real-pill previews (268x62), supports Grouped container vs Separate toggle,
                # saves coordinates, hides all handles + container cleanly on save, and supports top-down animation side
                win.toggle_delta_overlay_calibrate()
                self.assertTrue(win.delta_overlay.is_calibrating())
                self.assertEqual(len(win.delta_overlay._handles), 3)
                self.assertTrue(all(h.isVisible() for h in win.delta_overlay._handles.values()))
                self.assertTrue(all((h.width(), h.height()) == (268, 62) for h in win.delta_overlay._handles.values()))
                self.assertTrue(win.delta_overlay._save_bar.isVisible())
                self.assertTrue(win.delta_overlay.is_group_mode())
                self.assertTrue(win.delta_overlay._group_container.isVisible())
                before_pts = {k: h.anchor_pos() for k, h in win.delta_overlay._handles.items()}
                win.delta_overlay._move_all_handles_by(24, -18)
                for k, (bx, by) in before_pts.items():
                    self.assertEqual(win.delta_overlay._handles[k].anchor_pos(), (bx + 24, by - 18))
                # Toggle to Separate mode -> container hides, individual anchors move freely
                win.delta_overlay.toggle_group_mode()
                self.assertFalse(win.delta_overlay.is_group_mode())
                self.assertFalse(win.delta_overlay._group_container.isVisible())
                win.delta_overlay.set_lane_anchor("damage_taken", 320, 610)
                win.delta_overlay.set_lane_anchor("heal", 150, 590)
                win.toggle_delta_overlay_calibrate()
                self.assertFalse(win.delta_overlay.is_calibrating())
                self.assertFalse(any(h.isVisible() for h in win.delta_overlay._handles.values()))
                self.assertFalse(win.delta_overlay._group_container.isVisible())
                self.assertFalse(win.delta_overlay._save_bar.isVisible())
                self.assertEqual(win.cfg["delta_overlay_pos"]["damage_taken"], {"x": 320, "y": 610})
                self.assertEqual(win.cfg["delta_overlay_pos"]["heal"], {"x": 150, "y": 590})
                win.reset_delta_overlay_positions()
                self.assertEqual(win.cfg["delta_overlay_pos"], {})

                # Top-down floating pill side: horizontal top anchors + clean top-down render + cycle right->left->top->right
                win.set_delta_overlay_side("top")
                self.assertEqual(win.cfg["delta_overlay_side"], "top")
                top_pos = win.delta_overlay.positions_dict()
                self.assertEqual(top_pos["damage_taken"]["y"], top_pos["heal"]["y"])
                self.assertLess(top_pos["damage_taken"]["x"], top_pos["heal"]["x"])
                self.assertLess(top_pos["heal"]["x"], top_pos["armor"]["x"])
                win.delta_overlay.push_delta("damage_taken", 980, now_wall=t0 + 1.0, armor_dmg=400, hp_dmg=580)
                self.assertFalse(win.delta_overlay.grab("damage_taken").isNull())
                win.set_delta_overlay_side("right")
                dash._toggle_delta_side()
                self.assertEqual(win.cfg["delta_overlay_side"], "left")
                dash._toggle_delta_side()
                self.assertEqual(win.cfg["delta_overlay_side"], "top")
                dash._toggle_delta_side()
                self.assertEqual(win.cfg["delta_overlay_side"], "right")

                # Centered XP banner starts cleanly at frame 0 (never half-skipped) and renders cleanly
                win.xp_banner.trigger_sample()
                self.assertEqual(win.xp_banner._anim_t, 0.0)
                self.assertIn("6", win.xp_banner._right_text)
                self.assertFalse(win.xp_banner.grab().isNull())
                win.xp_banner.show_xp_gain(xp_gained=50_000_000, levels=1, prev_pct=0.8, new_pct=1.0)
                self.assertFalse(win.xp_banner.grab().isNull())

                # Modos tab toggles persist settings cleanly
                dash.main_tabs.set_current(6, animate=False, emit=True)
                dash.modes_delta_toggle.click()
                self.assertFalse(win.cfg["delta_overlay_enabled"])
                dash.modes_delta_toggle.click()
                self.assertTrue(win.cfg["delta_overlay_enabled"])
                dash.modes_xp_banner_toggle.click()
                self.assertFalse(win.cfg["xp_banner_enabled"])
                dash.modes_xp_banner_toggle.click()
                self.assertTrue(win.cfg["xp_banner_enabled"])

                # Dedicated Ranking floating toggle syncs cleanly with pills_metrics['states']
                self.assertIn("states", win.cfg["pills_metrics"])
                dash.modes_ranking_toggle.click()
                self.assertNotIn("states", win.cfg["pills_metrics"])
                dash.modes_ranking_toggle.click()
                self.assertIn("states", win.cfg["pills_metrics"])

                # Redesigned animated Ranking pill updates IN-PLACE (zero widget teardown!)
                win.pill_hud.reset_tracking()
                r_snap1 = {
                    "round_turn": 1,
                    "top_damage": [("Leunaam", 4200, False), ("Aliado2", 2900, False), ("Aliado3", 1800, False)],
                    "best_crit": (2100, "Leunaam", "Hidrólisis", False),
                    "best_hit": (1600, "Aliado2", "Flecha", False),
                    "best_heal": (950, "Aliado4", False),
                    "best_armor": (1200, "Aliado5", False),
                }
                win.pill_hud._render_pills(
                    [{"kind": "ranking", "order": 1, "accent": "#f0c869", "ranking": r_snap1, "created_at": t0, "expires": t0 + 12.0}],
                    screen_index=0,
                    position="left",
                )
                first_card = win.pill_hud._cards[0]
                self.assertFalse(first_card.grab().isNull())
                r_snap2 = dict(r_snap1)
                r_snap2["round_turn"] = 2
                r_snap2["top_damage"] = [("Aliado2", 6100, False), ("Leunaam", 4200, False), ("Aliado3", 2300, False)]
                win.pill_hud._render_pills(
                    [{"kind": "ranking", "order": 1, "accent": "#f0c869", "ranking": r_snap2, "created_at": t0, "expires": t0 + 12.0}],
                    screen_index=0,
                    position="left",
                )
                self.assertIs(win.pill_hud._cards[0], first_card)
                # Non-floating HUD pills support Smash slide-in/out & glint animation cleanly
                win.pill_hud._on_slide_step(0.5)
                win.pill_hud._on_glint_step(0.5)
                self.assertAlmostEqual(first_card._glint_t, 0.5, places=2)
                win.pill_hud._on_slide_step(1.0)
                self.assertFalse(win.pill_hud.grab().isNull())

                # 6-player group fight podium + Winners history + JSON round-trip persistence
                gf = wakfu_parser.FightStats(number=10, active=False, start_clock="21:30")
                gf.enemies.add("Ogrest")
                for nm, dmg, loc in (
                    ("Leunaam", 18500, True),
                    ("Kuro", 22400, False),
                    ("Sora", 14200, False),
                    ("Mina", 9100, False),
                    ("Taro", 6300, False),
                    ("Zed", 4100, False),
                ):
                    gf.players.add(nm)
                    gf.party_members[nm] = wakfu_parser.PartyMemberStats(
                        name=nm, is_local_player=loc, damage_dealt=dmg, healing_done=1200 if nm == "Mina" else 0
                    )
                    gf.record_ranking("damage", nm, dmg, spell="Golpe", is_crit=(nm == "Kuro"), is_enemy=False)
                rt_gf = wakfu_parser.fight_from_dict(wakfu_parser.fight_to_dict(gf))
                self.assertEqual(rt_gf.ranking_best_crit[1], "Kuro")
                win.state.player_name = "Leunaam"
                win.state.fight_history.append(rt_gf)
                summary = win.state.ranking_history_summary(only_groups=True)
                self.assertEqual(summary["total_fights"], 1)
                self.assertEqual(summary["winners"][0]["name"], "Kuro")
                self.assertEqual(summary["winners"][0]["wins"], 1)
                self.assertEqual([e["name"] for e in summary["fights"][0]["top3"]], ["Kuro", "Leunaam", "Sora"])
                self.assertEqual(len(summary["fights"][0]["all_ranked"]), 6)

                # Dashboard Tab 2 -> Ranking & Winners sub-tab renders cleanly
                dash.main_tabs.set_current(2, animate=False, emit=True)
                dash._set_hist_sub_tab(1)
                self.assertEqual(dash.hist_sub_stack.currentIndex(), 1)
                self.assertIn("Kuro", dash.ranking_history_view.summary_lbl.text())
                app.processEvents()

                # Hover fade transparency on both PillHudWindow and floating delta lane
                win.pill_hud.set_hover_faded(True)
                self.assertLess(win.pill_hud._hover_alpha, 0.3)
                win.pill_hud.set_hover_faded(False)
                self.assertGreater(win.pill_hud._hover_alpha, 0.9)

                lane = win.delta_overlay._lanes["damage_taken"]
                lane.push(420, now_wall=10.0)
                lane._hover_override = True
                lane._last_tick = 10.0
                lane._tick_anim()
                self.assertLess(lane._hover_alpha, 0.3)
                lane._hover_override = False
                lane._tick_anim()
                self.assertGreater(lane._hover_alpha, 0.9)

                # Close behavior config + CloseChoiceDialog + tray minimize
                self.assertEqual(win.cfg.get("close_behavior"), "ask")
                dlg = kl.CloseChoiceDialog(dash)
                dlg.remember_chk.setChecked(True)
                dlg._pick("tray")
                self.assertEqual(dlg.choice, "tray")
                self.assertTrue(dlg.remember)
                win.set_close_behavior("tray")
                self.assertEqual(win.cfg["close_behavior"], "tray")
                dash.show()
                self.assertEqual(win.handle_close_request(dash), "tray")
                self.assertFalse(dash.isVisible())
                win.set_close_behavior("ask")
                self.assertEqual(win.cfg["close_behavior"], "ask")
            finally:
                app.processEvents()
                win.close()

    def test_ally_rogue_bombs_not_classified_as_enemies(self) -> None:
        # 1. Allied Rogue (party member) summons all 3 bomb breeds before local player acts
        state = WakfuState()
        state.switch_character("Leunaam", breed_id=20)
        for line in (
            " INFO 19:52:22,193 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 19:52:22,200 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Desemplegüino breed : 5244 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 19:52:22,210 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Fox-Pe breed : 13 [655] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 19:52:22,220 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Leunaam breed : 20 [674] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (3, 3, 0)}",
            " INFO 19:52:51,371 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Fox-Pe: Invoca un(a) Bomba cegadora ",
            " INFO 19:52:51,372 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Bomba cegadora breed : 3795 [-10] isControlledByAI=true obstacleId : 4 join the fight at {Point3 : (4, 4, 0)}",
            " INFO 19:52:51,385 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Bomba cegadora: Bomba Cegadora (Niv. 2)",
            # Fallback without summon line (relies on ally_breeds containing Rogue breed 13)
            " INFO 19:52:57,107 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Bomba paralizante breed : 3797 [-11] isControlledByAI=true obstacleId : 6 join the fight at {Point3 : (5, 5, 0)}",
            " INFO 19:53:06,954 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Fox-Pe: Invoca un(a) Bomba inmolante ",
            " INFO 19:53:06,956 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Bomba inmolante breed : 3796 [-12] isControlledByAI=true obstacleId : 2 join the fight at {Point3 : (6, 6, 0)}",
            # Enemy hitting an allied bomb must not register as enemy damage or fake local DPS
            " INFO 19:53:07,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Desemplegüino lanza el hechizo Salto.",
            " INFO 19:53:07,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Bomba inmolante: -891 PdV (tierra)",
            # Ally detonating bomb against real enemy still attributes real enemy damage
            " INFO 19:53:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Fox-Pe lanza el hechizo Detonación.",
            " INFO 19:53:08,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Desemplegüino: -3.799 PdV  (aire) (Bomba Cegadora)",
            " INFO 19:53:08,200 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Bomba cegadora está fuera de combate!",
            " INFO 19:53:08,300 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Bomba paralizante está fuera de combate!",
            " INFO 19:53:08,400 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Bomba inmolante está fuera de combate!",
            # Allied Tymobot (breed 1236) cast attributes explosion damage to its owner Fox-Pe
            " INFO 19:53:08,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Fox-Pe: Invoca un(a) Tymobot ",
            " INFO 19:53:08,505 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Tymobot breed : 1236 [-14] isControlledByAI=true obstacleId : 3 join the fight at {Point3 : (6, 7, 0)}",
            " INFO 19:53:08,600 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Desemplegüino lanza el hechizo Salto.",
            " INFO 19:53:08,650 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Tymobot: -262 PdV (agua)",
            " INFO 19:53:08,700 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Tymobot lanza el hechizo Detonación.",
            " INFO 19:53:08,750 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Desemplegüino: -1.201 PdV (fuego) (Bomba Inmolante)",
            " INFO 19:53:08,800 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Tymobot está fuera de combate!",
            # Dungeon monster bomb (breed 4974) is still an enemy even with an allied Rogue
            " INFO 19:53:09,000 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=99 Bomba tymadora breed : 4974 [-13] isControlledByAI=true obstacleId : 7 join the fight at {Point3 : (7, 7, 0)}",
        ):
            state.feed_line(line)

        fight = state.current_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        self.assertEqual(fight.enemies, {"Desemplegüino", "Bomba tymadora"})
        self.assertNotIn("Bomba cegadora", fight.enemy_breeds)
        self.assertNotIn("Bomba inmolante", fight.enemy_breeds)
        self.assertNotIn("Bomba paralizante", fight.enemy_breeds)
        self.assertNotIn("Tymobot", fight.enemy_breeds)
        self.assertEqual(fight.initial_enemy_names, ["Desemplegüino", "Bomba tymadora"])
        self.assertEqual(fight.enemy_damage_taken, {"Desemplegüino": 5000})
        self.assertEqual(fight.damage_dealt, 0)
        self.assertEqual(fight.party_members["Fox-Pe"].damage_dealt, 5000)
        self.assertEqual(fight.kills, 0)
        self.assertEqual(fight.enemy_ko_counts, {})
        self.assertEqual(fight.enemy_states(), [])
        self.assertFalse(any(ev.get("kind") in ("enemy_ko", "ally_ko") for ev in state.combat_events))

        # 2. Enemy-summoned Rogue bomb (no allied Rogue) MUST still be classified as an enemy
        st_enemy = WakfuState()
        for line in (
            " INFO 20:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 20:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=100 Tymador dominante breed : 5018 [-20] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 20:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=100 Leunaam breed : 20 [674] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}",
            " INFO 20:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Fight Log] Tymador dominante: Summons a(n) Blinding Bomb ",
            " INFO 20:00:01,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=100 Blinding Bomb breed : 3795 [-21] isControlledByAI=true obstacleId : 4 join the fight at {Point3 : (3, 3, 0)}",
        ):
            st_enemy.feed_line(line)
        self.assertIsNotNone(st_enemy.current_fight)
        assert st_enemy.current_fight is not None
        self.assertIn("Blinding Bomb", st_enemy.current_fight.enemies)
        self.assertEqual(st_enemy.current_fight.enemy_breeds.get("Blinding Bomb"), 3795)

    def test_crash_log_rotation_and_hud_shortcut_dashboard_refresh(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import krosmolens

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cl = base / "krosmolens_crash.log"
            cl.write_bytes(b"x" * 100)
            krosmolens._rotate_crash_log(cl, max_bytes=200)
            self.assertTrue(cl.exists())
            self.assertFalse((base / "krosmolens_crash.log.old").exists())

            cl.write_bytes(b"y" * 300)
            krosmolens._rotate_crash_log(cl, max_bytes=200)
            self.assertFalse(cl.exists())
            self.assertTrue((base / "krosmolens_crash.log.old").exists())

            app = QApplication.instance() or QApplication(sys.argv)
            lf = base / "wakfu.log"
            lf.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=lf, enable_audio=False)
            try:
                win.open_dashboard(hide_overlay=True)
                win.set_hud_shortcut("notes", visible=True)
                win.set_hud_shortcut("notes", visible=False)
            finally:
                app.processEvents()
                win.close()

    def test_v1_1_features_breakdown_timeline_alerts_profit_prices_discord_profiles_backup(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtWidgets import QApplication
        import audio
        import krosmolens
        from parser import (
            estimate_drops_value,
            fight_from_dict,
            fight_to_dict,
            format_discord_party_summary,
        )

        # 1. Target breakdown, timeline, critical state alerts, zone profitability, drop value & Discord summary
        st = WakfuState()
        st.configure_state_rules(
            {
                "preparación": {
                    "mode": "turns",
                    "turns": 2,
                    "alert_level": 4,
                    "alert_remaining": 1,
                    "alert_flash": True,
                }
            }
        )
        for line in (
            " INFO 18:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
            " INFO 18:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=501 Jefe Jalató breed : 1001 [-1] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
            " INFO 18:00:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=501 Add Jalató breed : 1002 [-2] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (2, 1, 0)}",
            " INFO 18:00:00,030 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=501 HeroOne breed : 20 [10] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (3, 1, 0)}",
            " INFO 18:00:00,040 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=501 AllyTwo breed : 13 [11] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (4, 1, 0)}",
            " INFO 18:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] HeroOne: Preparación (Niv. 5)",
            " INFO 18:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] HeroOne lanza el hechizo Hidrólisis.",
            " INFO 18:00:02,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jefe Jalató: -2.000 PdV (agua)",
            " INFO 18:00:03,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] AllyTwo lanza el hechizo Ejecución.",
            " INFO 18:00:03,100 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] Jefe Jalató: -3.500 PdV (fuego)",
            " INFO 18:00:04,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] 20 segundos devueltos para el siguiente turno.",
            " INFO 18:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has ganado 1.000 kamas.",
            " INFO 18:00:05,100 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Has recogido 2x Lana de Jalató .",
            " INFO 18:00:05,200 [AWT-EventQueue-0] (aOr:174) - [Información (juego)] Se ha superado el reto Maníaco.",
            " INFO 18:00:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] HeroOne: +10.000 puntos de XP.",
            " INFO 18:00:10,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 501",
        ):
            st.feed_line(line)

        # Level alert + remaining-turn alert fired cleanly
        self.assertGreaterEqual(st.state_alert_seq, 2)
        self.assertIsNotNone(st.last_state_alert)

        fight = st.last_fight
        self.assertIsNotNone(fight)
        assert fight is not None
        bd = fight.enemy_breakdown("Jefe Jalató")
        self.assertEqual(bd["total_damage"], 5500)
        self.assertEqual(dict(bd["by_actor"]), {"AllyTwo": 3500, "HeroOne": 2000})
        self.assertEqual(dict(bd["by_spell"]), {"Ejecución": 3500, "Hidrólisis": 2000})

        # Round-trip serialization preserves breakdown + notable_states timeline
        rt = fight_from_dict(fight_to_dict(fight))
        self.assertEqual(rt.enemy_breakdown("Jefe Jalató")["by_actor"], bd["by_actor"])
        tl = rt.build_timeline()
        self.assertGreaterEqual(len(tl), 1)
        self.assertTrue(any("Preparación" in s for row in tl for s in row["notable_states"]))

        # Drop price estimation + Zone profitability + Discord party summary
        prices = {"lana de jalató": 5000}
        self.assertEqual(estimate_drops_value(fight.drops_by_item, prices), 10000)
        prof = st.zone_profitability_summary(item_prices=prices)
        self.assertEqual(len(prof), 1)
        self.assertEqual(prof[0]["est_drops_kamas"], 10000)
        self.assertGreater(prof[0]["kamas_per_hour"], 0)
        md = format_discord_party_summary(fight, local_name="HeroOne", item_prices=prices)
        self.assertIn("AllyTwo", md)
        self.assertIn("HeroOne", md)
        self.assertIn("Lana de Jalató", md)
        self.assertIn("10,000", md)

        # 2. Backup .zip export/import + Activity profiles + UI views
        app = QApplication.instance() or QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            lf = base / "wakfu.log"
            lf.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=lf, enable_audio=False)
            try:
                dash = win.open_dashboard(hide_overlay=True)
                win.set_item_price("Lana de Jalató", 5000)
                self.assertEqual(win.cfg["item_prices"]["lana de jalató"], 5000)
                win.save_activity_profile("farm")
                self.assertIn("farm", win.cfg["activity_profiles"])
                win.apply_activity_profile("chill")
                self.assertEqual(win.cfg["active_activity_profile"], "chill")

                # Backup & restore zip (rejects traversal/unrelated files safely)
                bak_zip = base / "my_backup.zip"
                written = audio.export_backup_zip(base, bak_zip)
                self.assertIn("config.json", written)
                win.cfg["item_prices"] = {}
                audio.save_config(win.cfg_path, win.cfg)
                restored = audio.import_backup_zip(bak_zip, base)
                self.assertIn("config.json", restored)
                reloaded_cfg = audio.load_config(win.cfg_path)
                self.assertEqual(reloaded_cfg["item_prices"]["lana de jalató"], 5000)

                # Dashboard Profitability tab + Timeline tab + Discord summary copy work cleanly
                win.state.fight_history.append(fight)
                dash._set_hist_sub_tab(2)
                self.assertEqual(dash.hist_sub_stack.currentIndex(), 2)
                dash.combat_view.update_fight(fight, win.state.session, True, time.monotonic())
                dash.combat_view._set_insp_tab(3)
                self.assertEqual(dash.combat_view._insp_stack.currentIndex(), 3)
                copied = win.copy_discord_summary(fight=fight, notify=False)
                self.assertIn("KrosmoLens", copied)

                # Combat-only Timeline overlay shows only while in_fight=True and hides after combat ends
                win.cfg["pills_only_when_wakfu_focused"] = False
                win.timeline_overlay.update_from_fight(
                    None, in_fight=False, enabled=True, hud_allowed=True, now_wall=time.monotonic()
                )
                self.assertFalse(win.timeline_overlay.isVisible())
                win.timeline_overlay.update_from_fight(
                    fight, in_fight=True, enabled=True, hud_allowed=True, now_wall=time.monotonic()
                )
                self.assertTrue(win.timeline_overlay.isVisible())
                win.timeline_overlay.update_from_fight(
                    fight, in_fight=False, enabled=True, hud_allowed=True, now_wall=time.monotonic()
                )
                self.assertFalse(win.timeline_overlay.isVisible())
                win.set_timeline_overlay_position({"x": 900, "y": 140})
                self.assertEqual(win.cfg["timeline_overlay_pos"], {"x": 900, "y": 140})
                win.reset_timeline_overlay_position()
                self.assertEqual(win.cfg["timeline_overlay_pos"], {})
            finally:
                app.processEvents()
                win.close()

    def test_combat_vfx_multilayer_armor_block_shatter_and_boss_smash_ko(self) -> None:
        """Verify multi-layer combat VFX (block/shatter/hit, heal, armor hex, subtle KO vs Boss Smash K.O.)."""
        import art as _art
        import krosmolens
        import pills_hud as _ph
        from PyQt5.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        # Name fallback works even without Wakfu jars (e.g., Linux CI)
        self.assertEqual(_art.monster_ko_tier(breed_id=None, name="Jefe Jalató"), "epic")
        self.assertEqual(_art.monster_ko_tier(breed_id=None, name="Excarnus"), "epic")
        self.assertEqual(_art.monster_ko_tier(breed_id=None, name="Pío Rojo"), "normal")

        vig = _ph.ScreenVignetteOverlayWindow()
        try:
            # Multi-layer simultaneous blending without cancelling prior effects
            vig.flash("damage_taken", amount=1200, armor_dmg=1200, hp_dmg=0)
            self.assertEqual(vig._layers[-1]["variant"], "block")
            vig.flash("damage_taken", amount=2400, armor_dmg=700, hp_dmg=1700)
            self.assertEqual(vig._layers[-1]["variant"], "shatter")
            vig.flash("armor", amount=900)
            vig.flash("heal", amount=1350)
            self.assertEqual(len(vig._layers), 4)

            # Normal KO coalesces rapid kills into Multi-KO count and cycles distinct color themes across separate KOs
            vig.flash("ko_normal", label="Pío Rojo")
            vig.flash("ko_normal", label="Jalató")
            ko_norm = [x for x in vig._layers if x["kind"] == "ko_normal"]
            self.assertEqual(len(ko_norm), 1)
            self.assertEqual(ko_norm[0]["ko_count"], 2)
            first_theme = ko_norm[0]["ko_theme"]["name"]
            vig.stop()
            vig.flash("ko_normal", label="Tofu")
            second_theme = vig._layers[-1]["ko_theme"]["name"]
            self.assertNotEqual(first_theme, second_theme)

            # Verify exact multikill 3->02, 4->03, 5->04, alternating enemykill_01/02, and bosskill_01
            import narrator as _nar

            with tempfile.TemporaryDirectory() as vtmp:
                vbase = Path(vtmp)
                ev_dir = vbase / "voices" / "events"
                ev_dir.mkdir(parents=True, exist_ok=True)
                for fn in (
                    "first_blood_01.wav",
                    "multikill_01.wav",
                    "multikill_02.wav",
                    "multikill_03.wav",
                    "multikill_04.wav",
                    "enemykill_01.wav",
                    "enemykill_02.wav",
                    "bosskill_01.wav",
                ):
                    (ev_dir / fn).write_bytes(b"RIFF")
                eng = _nar.NarratorEngine(vbase)
                self.assertEqual(eng.resolve_kill_voice(is_boss=False).name, "enemykill_01.wav")
                self.assertEqual(eng.resolve_kill_voice(is_boss=False).name, "enemykill_02.wav")
                self.assertEqual(eng.resolve_kill_voice(is_boss=False).name, "enemykill_01.wav")
                self.assertEqual(eng.resolve_kill_voice(is_boss=True).name, "bosskill_01.wav")

                # Consecutive 5 kills inside 15s -> kill 3 uses 02, kill 4 uses 03, kill 5 uses 04!
                for idx_k, (wt, exp_wav) in enumerate(
                    ((1.0, None), (3.0, None), (5.0, "multikill_02.wav"), (7.0, "multikill_03.wav"), (9.0, "multikill_04.wav")),
                    start=1,
                ):
                    eng.process_events(
                        [{"seq": idx_k, "kind": "enemy_ko", "wall": wt, "target": f"Mob{idx_k}", "killer": "Hero", "turn": 1}],
                        now_wall=wt + 0.05,
                    )
                    flushed = eng.process_events([], now_wall=wt + 0.6)
                    if exp_wav is not None:
                        self.assertEqual(len(flushed), 1)
                        self.assertEqual(flushed[0].category, "multikill")
                        self.assertEqual(flushed[0].voice_path.name, exp_wav)

            # Boss Smash K.O. renders across K-slam, O-slam, hold, and exit frames without error
            vig.flash("ko_epic", label="Jalató Real", breed_id=44)
            epic = [x for x in vig._layers if x["kind"] == "ko_epic"][0]
            for age_s in (0.05, 0.14, 0.28, 0.52, 1.10, 2.05):
                epic["age"] = age_s
                epic["started"] = True
                self.assertFalse(vig.grab().isNull())
            vig.stop()
            self.assertEqual(len(vig._layers), 0)
            self.assertFalse(vig.isVisible())
        finally:
            vig.close()

        # Live tick() routes enemy_ko events to ko_normal vs ko_epic
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_p = base / "wakfu_chat.log"
            log_p.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base, log_p, enable_audio=False)
            try:
                win.cfg["screen_flash_enabled"] = True
                win.cfg["pills_only_when_wakfu_focused"] = False
                win.state.feed_line(
                    " INFO 10:00:00,000 [AWT-EventQueue-0] (aUV:91) - CREATION DU COMBAT"
                )
                win.state.feed_line(
                    " INFO 10:00:00,100 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=777 Hero breed : 9 [1000] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (2, 2, 0)}"
                )
                win.state.feed_line(
                    " INFO 10:00:00,200 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=777 Pío Rojo breed : 1 [-2001] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (4, 4, 0)}"
                )
                win.state.feed_line(
                    " INFO 10:00:00,300 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=777 Jefe Jalató breed : 44 [-2002] isControlledByAI=true obstacleId : -1 join the fight at {Point3 : (5, 5, 0)}"
                )
                win.state.feed_line(
                    " INFO 10:00:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] ¡Pío Rojo está fuera de combate!"
                )
                win.tick()
                self.assertTrue(any(l["kind"] == "ko_normal" for l in win.screen_vignette._layers))
                # Final blow Boss kill where Wakfu ends fight without printing 'está fuera de combate'
                win.state.feed_line(
                    " INFO 10:00:05,000 [AWT-EventQueue-0] (aUV:91) - [FIGHT] End fight with id 777"
                )
                win.tick()
                self.assertTrue(any(l["kind"] == "ko_epic" for l in win.screen_vignette._layers))
            finally:
                app.processEvents()
                win.close()

    def test_unified_smash_open_header_overlays_and_cache(self) -> None:
        import time
        from PyQt5.QtWidgets import QApplication
        from i18n import set_language
        import pills_hud as ph

        app = QApplication.instance() or QApplication([])
        set_language("es")
        # 1. Dynamic rarity loot headline + cached Smash vector path identity
        self.assertEqual(
            ph._loot_smash_headline([{"qty": 1, "rarity_label": "Mítico", "color": "#f28c28", "rank": 3}]),
            "¡MÍTICO!",
        )
        self.assertEqual(
            ph._loot_smash_headline([{"qty": 2, "rarity_label": "Común", "color": "#dedad0", "rank": 1}]),
            "¡BOTÍN!",
        )
        p1, r1 = ph._get_smash_text_path("RANKING", 18, 140.0)
        p2, _ = ph._get_smash_text_path("RANKING", 18, 140.0)
        self.assertIs(p1, p2)
        self.assertLessEqual(r1.width(), 145.0)

        # 2. Delta visual split keeps breakdown or localized unit line
        self.assertEqual(
            ph._split_delta_visual_text("damage_taken", "-1.450", "🛡 600 Arm. · ❤ 850 PdV"),
            ("-1.450", "🛡 600 Arm. · ❤ 850 PdV"),
        )
        self.assertEqual(ph._split_delta_visual_text("heal", "+1.250 PdV", "")[0], "+1.250")
        self.assertEqual(ph._split_delta_visual_text("armor", "+650 Arm.", "")[0], "+650")

        # 2b. Zigzag XP conduit sub-path hits exact endpoints & 50% elbow milestone
        pts = ph.XpProgressBannerWindow._TUBE_PTS
        _, tip0 = ph._zigzag_subpath(pts, 0.0, 0.0)
        _, tip50 = ph._zigzag_subpath(pts, 0.0, 0.5)
        _, tip100 = ph._zigzag_subpath(pts, 0.0, 1.0)
        self.assertAlmostEqual(tip0.x(), pts[0].x(), places=1)
        self.assertAlmostEqual(tip50.x(), pts[2].x(), places=1)
        self.assertAlmostEqual(tip50.y(), pts[2].y(), places=1)
        self.assertAlmostEqual(tip100.y(), pts[-1].y(), places=1)

        # 3. All 5 redesigned overlays paint cleanly with compact unified dimensions
        now = time.monotonic()
        rk = ph._WakfuRankingPillCard({"turns": 2, "top_damage": [("Hero", 3200, False)]}, now, now + 10.0)
        lt = ph._WakfuLootBundleCard(
            "#f28c28",
            [{"qty": 1, "name": "Cinturón", "rarity_label": "Mítico", "color": "#f28c28", "rank": 3}],
            ["+100 K"],
            1,
            now,
            now + 10.0,
        )
        ch = ph._WakfuStatPill("bell", "#c78cf5", "23:45 · AllyOne", "", "Privado", "#ddb3ff", body="Hola!", created_at=now, expires=now + 10.0)
        tl = ph.CombatTimelineOverlayWindow()
        tl._load_sample_data()
        dh = ph._DeltaHandleWindow("damage_taken", "#f25464", "Daño", lambda *_: None, lambda: None)
        try:
            self.assertEqual(rk.width(), 248)
            self.assertEqual(lt.width(), 318)
            self.assertEqual(ch.width(), 306)
            self.assertEqual(tl.width(), 228)
            self.assertEqual((dh.width(), dh.height()), (268, 62))
            for w in (rk, lt, ch, tl, dh):
                self.assertFalse(w.grab().isNull())
        finally:
            for w in (rk, lt, ch, tl, dh):
                w.close()
            app.processEvents()

    def test_monster_cdn_portrait_cache_fallback_and_contextual_rail(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import io
        import threading
        import time
        from PIL import Image
        from PyQt5.QtWidgets import QApplication
        import art
        import krosmolens

        app = QApplication.instance() or QApplication([])

        # Build a tiny valid 64x64 RGBA PNG in memory as simulated official Wakfu CDN render
        buf = io.BytesIO()
        sample = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        for x in range(12, 52):
            for y in range(10, 54):
                sample.putpixel((x, y), (94, 232, 150, 255))
        sample.save(buf, format="PNG")
        valid_png = buf.getvalue()

        prev_dir = art._MONSTER_CACHE_DIR
        prev_enabled = art._MONSTER_CDN_ENABLED
        prev_fetcher = art._MONSTER_CDN_FETCHER
        prev_failed = set(art._MONSTER_CDN_FAILED)
        done_ev = threading.Event()
        got_gids: list[int] = []
        fetch_calls: list[int] = []

        def _fake_fetch(gid: int) -> bytes | None:
            fetch_calls.append(gid)
            if gid == 999001:
                return b"not-a-valid-png"
            if gid == 999002:
                return valid_png
            return None

        def _on_loaded(gid: int) -> None:
            got_gids.append(gid)
            done_ev.set()

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cache_dir = base / "monster_cache"
            art.register_monster_art_listener(_on_loaded)
            try:
                art.set_monster_cache_dir(cache_dir)
                art.set_monster_cdn_enabled(True)
                art._MONSTER_CDN_FAILED.clear()
                art._MONSTER_CDN_FETCHER = _fake_fetch

                # Inject synthetic multi-variant monster mapping (variant 1 corrupt -> falls through to variant 2!)
                art._MONSTER_ID_TO_GFX[99001] = 999001
                art._MONSTER_ID_TO_GFX[99002] = 999002
                art._MONSTER_NAME_TO_ID["mockboss"] = 99001
                art._MONSTER_NAME_TO_IDS["mockboss"] = [99001, 99002]

                art._schedule_monster_cdn_fetch((999001, 999002))
                self.assertTrue(done_ev.wait(timeout=3.0))
                self.assertEqual(got_gids, [999002])
                self.assertTrue((cache_dir / "999002.png").is_file())
                self.assertFalse((cache_dir / "999001.png").is_file())
                self.assertEqual(art.monster_cache_count(), 1)

                # Subsequent disk-cache read returns cropped full-body RGBA image with zero extra fetches
                cached_im = art._read_cached_cdn_monster(999002)
                self.assertIsNotNone(cached_im)
                assert cached_im is not None
                self.assertEqual(cached_im.size, (44, 48))

                # Disabling CDN respects offline toggle cleanly
                art.set_monster_cdn_enabled(False)
                self.assertFalse(art.is_monster_cdn_enabled())

                # Dashboard contextual rail + full HUD test + CDN toggle persistence
                log_file = base / "wakfu.log"
                log_file.write_text("", encoding="utf-8")
                win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
                try:
                    win.set_language("es")
                    dash = win.open_dashboard(hide_overlay=True)
                    app.processEvents()
                    self.assertTrue(win.cfg["monster_cdn_portraits"])
                    dash.cfg_monster_cdn_chk.setChecked(False)
                    self.assertFalse(win.cfg["monster_cdn_portraits"])
                    self.assertFalse(art.is_monster_cdn_enabled())
                    dash.cfg_monster_cdn_chk.setChecked(True)
                    self.assertTrue(win.cfg["monster_cdn_portraits"])

                    # Switch through all 8 tabs and ensure contextual header updates cleanly
                    seen_titles: set[str] = set()
                    for idx in range(8):
                        dash.main_tabs.set_current(idx, animate=False, emit=True)
                        app.processEvents()
                        seen_titles.add(dash._rail_ctx_title.text())
                    self.assertEqual(len(seen_titles), 8)

                    # 1-click full HUD preview triggers cleanly without error
                    win.trigger_test_full_hud()
                    app.processEvents()
                finally:
                    app.processEvents()
                    win.close()
            finally:
                art.unregister_monster_art_listener(_on_loaded)
                art._MONSTER_CDN_FETCHER = prev_fetcher
                art._MONSTER_CDN_FAILED.clear()
                art._MONSTER_CDN_FAILED.update(prev_failed)
                art._MONSTER_ID_TO_GFX.pop(99001, None)
                art._MONSTER_ID_TO_GFX.pop(99002, None)
                art._MONSTER_NAME_TO_ID.pop("mockboss", None)
                art._MONSTER_NAME_TO_IDS.pop("mockboss", None)
                art.set_monster_cache_dir(prev_dir)
                art.set_monster_cdn_enabled(prev_enabled)

    def test_narrator_spanish_english_voice_packs_and_language_sync_prompt(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import narrator
        import krosmolens

        app = QApplication.instance() or QApplication([])

        # 1. Real shipped voices/spanish/*_spanish.wav & voices/english/*_english.wav resolve cleanly
        repo_root = Path(__file__).resolve().parent
        for vlang, folder in (("es", "spanish"), ("en", "english")):
            eng = narrator.NarratorEngine(repo_root, voice_lang=vlang)
            p_start = eng.resolve_voice_clip("start_combat")
            self.assertIsNotNone(p_start)
            assert p_start is not None
            self.assertEqual(p_start.parent.name, folder)
            self.assertEqual(p_start.name, f"start_combat_01_{folder}.wav")
            for cnt, tier in ((3, "02"), (4, "03"), (5, "04")):
                pm = eng.resolve_voice_clip("multikill", count=cnt)
                self.assertIsNotNone(pm)
                assert pm is not None
                self.assertEqual(pm.name, f"multikill_{tier}_{folder}.wav")
            self.assertEqual(eng.resolve_kill_voice(is_boss=False).name, f"enemykill_01_{folder}.wav")
            self.assertEqual(eng.resolve_kill_voice(is_boss=False).name, f"enemykill_02_{folder}.wav")
            self.assertEqual(eng.resolve_kill_voice(is_boss=True).name, f"bosskill_01_{folder}.wav")

        # 2. Prompt decision rules: only asks when new UI lang has a voice pack AND differs from current voice
        self.assertTrue(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("en", "es"))
        self.assertTrue(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("es", "en"))
        self.assertFalse(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("es", "es"))
        self.assertFalse(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("en", "en"))
        self.assertFalse(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("fr", "es"))
        self.assertFalse(krosmolens.OverlayWindow.should_prompt_voice_lang_sync("pt", "en"))

        # 3. Independent selector in Settings + prompt accept / decline / skip-same-language behavior
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                win.set_language("es")
                win.set_narrator_voice_lang("es")
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()

                # Independent switch in Settings changes voice without changing UI language
                en_idx = dash.cfg_voice_lang_combo.findData("en")
                self.assertGreaterEqual(en_idx, 0)
                dash.cfg_voice_lang_combo.setCurrentIndex(en_idx)
                self.assertEqual(win.cfg["language"], "es")
                self.assertEqual(win.cfg["narrator_voice_lang"], "en")
                self.assertEqual(win.narrator.voice_lang, "en")

                # Real voice-sync dialog must construct cleanly (guards against invalid WakfuDialog kwargs/styles)
                dlg = win._build_voice_sync_dialog("es", "en", parent=dash)
                try:
                    self.assertEqual(dlg.width(), 420)
                    self.assertTrue(bool(dlg.windowTitle()))
                    self.assertTrue(bool(dlg._btn_keep.text()))
                    self.assertTrue(bool(dlg._btn_switch.text()))
                finally:
                    dlg.close()

                prompt_calls: list[str] = []
                prompt_answer = [False]

                def _fake_prompt(target_lang: str, parent: Any = None) -> bool:
                    prompt_calls.append(target_lang)
                    return prompt_answer[0]

                win._prompt_sync_narrator_voice = _fake_prompt  # type: ignore[method-assign]

                # Switching UI to EN when voice is ALREADY EN -> must NOT prompt!
                win.set_language("en", prompt_voice=True)
                self.assertEqual(prompt_calls, [])
                self.assertEqual(win.cfg["narrator_voice_lang"], "en")

                # Switching UI to ES when voice is EN, user declines -> prompts once & keeps EN
                prompt_answer[0] = False
                win.set_language("es", prompt_voice=True)
                self.assertEqual(prompt_calls, ["es"])
                self.assertEqual(win.cfg["language"], "es")
                self.assertEqual(win.cfg["narrator_voice_lang"], "en")

                # Switching UI to ES again when voice is EN, user accepts -> switches voice to ES
                prompt_answer[0] = True
                win.set_language("es", prompt_voice=True)
                self.assertEqual(prompt_calls, ["es", "es"])
                self.assertEqual(win.cfg["narrator_voice_lang"], "es")
                self.assertEqual(win.narrator.voice_lang, "es")
            finally:
                app.processEvents()
                win.close()

    def test_rift_vs_normal_xp_eta_and_history_badge(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import time
        from PyQt5.QtWidgets import QApplication
        import i18n
        import krosmolens
        import parser as wp

        app = QApplication.instance() or QApplication([])
        i18n.set_language("es")

        st = wp.WakfuState()
        # 1. Two normal combats (~27M XP each, 2 min each) + 1 out-of-combat quest XP (146M)
        for fid, t0_s, t1_s, xp_txt, next_txt in (
            (1001, "14:40:00", "14:42:00", "26.600.000", "180.000.000"),
            (1002, "14:43:00", "14:45:00", "27.400.000", "152.600.000"),
        ):
            st.feed_line(f" INFO {t0_s},000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
            st.feed_line(
                f" INFO {t0_s},010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId={fid} "
                f"Leunaam breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {{Point3 : (1, 1, 0)}}"
            )
            st.feed_line(
                f" INFO {t0_s},020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId={fid} "
                f"Chaqueador breed : 4000 [-10] isControlledByAI=true obstacleId : 1 join the fight at {{Point3 : (2, 2, 0)}}"
            )
            st.feed_line(
                f" INFO {t0_s},500 [AWT-EventQueue-0] - [Información (combate)] Leunaam lanza el hechizo Chubasco."
            )
            st.feed_line(
                f" INFO {t1_s},000 [AWT-EventQueue-0] - [Información (combate)] "
                f"Leunaam: +{xp_txt} puntos de XP.  Próximo nivel en: {next_txt}."
            )
            st.feed_line(f" INFO {t1_s},100 [AWT-EventQueue-0] - [FIGHT] End fight with id {fid}")

        # Out-of-combat quest XP must NOT corrupt normal combat average
        st.feed_line(
            " INFO 14:46:00,000 [AWT-EventQueue-0] - [Información (juego)] "
            "Has completado con éxito la misión El disidente pandisidente."
        )
        st.feed_line(
            " INFO 14:46:00,010 [AWT-EventQueue-0] - [Información (combate)] "
            "Leunaam: +146.000.000 puntos de XP.  Próximo nivel en: 6.600.000."
        )
        self.assertEqual(st.session.last_xp_source, "quest")
        self.assertEqual(len(st.fight_history), 2)
        self.assertTrue(all(not f.is_rift for f in st.fight_history))

        # 2. Dimensional Rift (30 min, wave reinforcement burst + Artefacto Stasis + 4.4B XP, +3 lvl)
        st.feed_line(" INFO 14:55:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
        st.feed_line(
            " INFO 14:55:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2001 "
            "Leunaam breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
        )
        for oi in (1, 2, 3, 4):
            st.feed_line(
                f" INFO 14:55:00,0{15 + oi} [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2001 "
                f"Kaníbola vudú breed : 3857 [-{oi}] isControlledByAI=true obstacleId : {oi} join the fight at {{Point3 : (2, {oi}, 0)}}"
            )
        st.feed_line(
            " INFO 14:55:05,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam lanza el hechizo Chubasco."
        )
        # Wave 2 & Wave 3 simultaneous bursts
        for w_ts, base_uid in (("14:57:10", 20), ("14:59:10", 30)):
            for oi in (1, 2, 3, 4):
                st.feed_line(
                    f" INFO {w_ts},0{10 + oi} [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2001 "
                    f"Kaníbola zeprot breed : 3856 [-{base_uid + oi}] isControlledByAI=true obstacleId : {oi} join the fight at {{Point3 : (3, {oi}, 0)}}"
                )
        st.feed_line(
            " INFO 14:59:11,000 [AWT-EventQueue-0] - [Información (combate)] "
            "Kaníbola zeprot: -741 PdV (neutral) (Artefacto Stasis)"
        )
        st.feed_line(
            " INFO 15:25:00,000 [AWT-EventQueue-0] - [Información (combate)] "
            "Leunaam: +4.417.574.335 puntos de XP.  +3 nivel. Próximo nivel en: 591.869.381."
        )
        st.feed_line(" INFO 15:25:01,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 2001")

        rift_f = st.fight_history[-1]
        self.assertTrue(rift_f.is_rift)
        self.assertEqual(rift_f.rift_waves, 3)

        # Round-trip history JSON persistence preserves is_rift & rift_waves
        restored = wp.fight_from_dict(wp.fight_to_dict(rift_f))
        self.assertTrue(restored.is_rift)
        self.assertEqual(restored.rift_waves, 3)

        # Right after Brecha: primary mode is 'rift' (~1 brecha), while normal ETA stays uncontaminated (~22 combates!)
        eta_rift = st.level_up_eta(time.monotonic())
        self.assertEqual(eta_rift["mode"], "rift")
        self.assertEqual(eta_rift["rifts_left"], 1)
        self.assertEqual(eta_rift["fights_left"], 1)
        self.assertEqual(eta_rift["normal_fights_left"], 22)
        self.assertAlmostEqual(eta_rift["normal_avg_xp"], 27_000_000, delta=5)
        self.assertGreaterEqual(eta_rift["rift_mins_left"], 25)
        self.assertGreaterEqual(eta_rift["normal_mins_left"], 35)

        # 3. Next NORMAL combat after Brecha -> switches back to normal mode (~21 combates, NOT ~1!)
        st.feed_line(" INFO 15:30:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
        st.feed_line(
            " INFO 15:30:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2002 "
            "Leunaam breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
        )
        st.feed_line(
            " INFO 15:30:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=2002 "
            "Chaqueador breed : 4000 [-99] isControlledByAI=true obstacleId : 1 join the fight at {Point3 : (2, 2, 0)}"
        )
        st.feed_line(
            " INFO 15:30:05,000 [AWT-EventQueue-0] - [Información (combate)] Leunaam lanza el hechizo Chubasco."
        )
        st.feed_line(
            " INFO 15:32:05,000 [AWT-EventQueue-0] - [Información (combate)] "
            "Leunaam: +27.000.000 puntos de XP.  Próximo nivel en: 564.869.381."
        )
        st.feed_line(" INFO 15:32:05,100 [AWT-EventQueue-0] - [FIGHT] End fight with id 2002")

        self.assertFalse(st.fight_history[-1].is_rift)
        eta_norm = st.level_up_eta(time.monotonic())
        self.assertEqual(eta_norm["mode"], "normal")
        self.assertEqual(eta_norm["fights_left"], 21)
        self.assertEqual(eta_norm["rifts_left"], 1)

        # 4. UI verification: Hero XP card, Zigzag XP banner (rift & normal), and History card badge
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                win.set_language("es")
                dash = win.open_dashboard(hide_overlay=True)
                win.state = st
                # Show rift state first
                st.session.last_xp_source = "rift"
                dash.refresh(rebuild_lists=True, now_wall=time.monotonic())
                app.processEvents()
                self.assertIn("BRECHA", dash.hero_xp_title_lbl.text())
                self.assertIn("1 brecha", dash.hero_xp_eta_lbl.text())
                self.assertIn("21", dash.hero_xp_lbl.text())

                # Switch back to normal state -> shows 21 combates + subtle 'o ~1 brecha' reference
                st.session.last_xp_source = "normal"
                dash.refresh(rebuild_lists=True, now_wall=time.monotonic())
                app.processEvents()
                self.assertIn("21 combates", dash.hero_xp_eta_lbl.text())
                self.assertIn("1 brecha", dash.hero_xp_lbl.text())

                # Zigzag XP banner renders Rift dual ETA cleanly without crashing
                win.xp_banner.show_xp_gain(
                    xp_gained=4_417_574_335,
                    levels=3,
                    prev_pct=0.25,
                    new_pct=1.0,
                    eta_fights=1,
                    eta_minutes=31.0,
                    xp_to_next=591_869_381,
                    is_rift=True,
                    rift_waves=15,
                    alt_normal_fights=21,
                )
                self.assertIn("1 brecha", win.xp_banner._right_text)
                self.assertIn("21", win.xp_banner._right_text)
                self.assertFalse(win.xp_banner.grab().isNull())
                # Non-levelup rift banner shows BRECHA crest
                win.xp_banner.show_xp_gain(
                    xp_gained=850_000_000,
                    levels=0,
                    prev_pct=0.10,
                    new_pct=0.62,
                    eta_fights=1,
                    eta_minutes=20.0,
                    xp_to_next=520_000_000,
                    is_rift=True,
                    rift_waves=10,
                    alt_normal_fights=19,
                )
                self.assertFalse(win.xp_banner.grab().isNull())
            finally:
                app.processEvents()
                win.close()

    def test_class_vfx_beliade_dragons_and_sacro_living_ink(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication
        import class_vfx
        import i18n
        import krosmolens
        import parser as wp

        app = QApplication.instance() or QApplication([])
        i18n.set_language("es")

        # 1. All 15 specs resolve cleanly to multi-frame flicker-free canon animated spritesheets (0 frames for pure-vector Sacrificio)
        ov_check = class_vfx.ClassVfxOverlayWindow(base_dir=Path(__file__).resolve().parent)
        expected_frames = {
            "beliade_aguabrial": 18,
            "beliade_aerafal": 18,
            "beliade_ignemikhal": 18,
            "beliade_terrakourial": 21,
            "beliade_dardondakal": 16,
            "beliade_grougalorasalar": 16,
            "sacro_corazon_sanguineo": 16,
            "sacro_martir": 16,
            "sacro_sacrificio": 0,
            "osamodas_dragon_m": 16,
            "osamodas_dragon_f": 16,
            "osamodas_jamajam": 16,
            "zobal_saikopat": 16,
            "zobal_eskerdikat": 16,
            "zobal_classic": 16,
            "uginak_were": 16,
            "anutrof_drhell_1": 16,
            "anutrof_drhell_2": 16,
            "anutrof_drhell_3": 16,
            "anutrof_drhell_4": 16,
            "anutrof_drhell_5": 16,
            "steamer_steamerator": 0,
            "steamer_torreta": 16,
            "steamer_canonero": 16,
        }
        for key, spec in class_vfx.CLASS_VFX_SPECS.items():
            frames = ov_check._get_frames(spec, mirror_x=False)
            self.assertEqual(len(frames), expected_frames[key], f"Unexpected frame count for {key}")
            if expected_frames[key] > 0:
                f0 = ov_check._select_frame(spec, frames, 0.05)
                f_mid = ov_check._select_frame(spec, frames, spec.duration_s * 0.45)
                self.assertIsNotNone(f0)
                self.assertIsNotNone(f_mid)
                self.assertNotEqual(f0.cacheKey(), f_mid.cacheKey())

        # Class-exclusive signatures still resolve even if player_breed is None (mid-fight log rotation!)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Belaura turquesa"), 20)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Aurora"), 20)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Coagulación"), 11)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Corazón Sanguíneo"), 11)
        # Belaura application arms active dragon WITHOUT firing VFX yet (strictly activates on Aurora or turn_end!)
        self.assertEqual(
            class_vfx.resolve_class_state_vfx(None, "Belaura turquesa", is_aura=True),
            (None, "beliade_aguabrial"),
        )
        self.assertEqual(
            class_vfx.resolve_class_state_vfx(None, "Corazón Sanguíneo", is_aura=False)[0],
            "sacro_corazon_sanguineo",
        )

        # 2. Belíade (breed 20): all 6 Belauras arm their exact Primordial Dragon WITHOUT firing until Aurora or turn_end!
        for aura_txt, expected in (
            ("Belaura turquesa", "beliade_aguabrial"),
            ("Belaura esmeralda", "beliade_aerafal"),
            ("Belaura púrpura", "beliade_ignemikhal"),
            ("Belaura ocre", "beliade_terrakourial"),
            ("Belaura marfil", "beliade_dardondakal"),
            ("Belaura ébano", "beliade_grougalorasalar"),
            ("Emerald Bellaura", "beliade_aerafal"),
            ("Ivory Bellaura", "beliade_dardondakal"),
        ):
            vk, dr = class_vfx.resolve_class_state_vfx(20, aura_txt, is_aura=True)
            self.assertIsNone(vk)
            self.assertEqual(dr, expected)

        # Potencia/Carga Dracónica, crits, enemy_ko, and ordinary spells MUST NOT trigger Belíade VFX!
        vk_pow, dr_pow = class_vfx.resolve_class_state_vfx(
            20, "Potencia Dracónica", delta=14, active_dragon="beliade_aguabrial"
        )
        self.assertIsNone(vk_pow)
        self.assertEqual(dr_pow, "beliade_aguabrial")
        self.assertIsNone(class_vfx.resolve_class_action_vfx(20, "enemy_ko", active_dragon="beliade_aguabrial"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(20, "big_crit", active_dragon="beliade_aguabrial"))
        self.assertIsNone(
            class_vfx.resolve_class_action_vfx(
                20, "player_spell", active_dragon="beliade_aguabrial", spell_name="Hidrólisis"
            )
        )
        # Strictly Aurora cast OR end-of-turn activates the armed Belaura dragon!
        self.assertEqual(
            class_vfx.resolve_class_action_vfx(
                20, "player_spell", active_dragon="beliade_aguabrial", spell_name="Aurora"
            ),
            "beliade_aguabrial",
        )
        self.assertEqual(
            class_vfx.resolve_class_action_vfx(20, "turn_end", active_dragon="beliade_aerafal"),
            "beliade_aerafal",
        )

        # 3. Sacrógrito (breed 11): strictly Corazón Sanguíneo, Mártir, or Sacrificio — ZERO basic-hit/armor/KO spam!
        for sp_txt, exp_key in (
            ("Corazón Sanguíneo", "sacro_corazon_sanguineo"),
            ("Hot-Blooded Heart", "sacro_corazon_sanguineo"),
            ("Cœur sanguin", "sacro_corazon_sanguineo"),
            ("Coração Sanguíneo", "sacro_corazon_sanguineo"),
            ("Mártir", "sacro_martir"),
            ("Martyr", "sacro_martir"),
            ("Sacrificio", "sacro_sacrificio"),
            ("Sacrifice", "sacro_sacrificio"),
            ("Sacrifício", "sacro_sacrificio"),
        ):
            self.assertEqual(
                class_vfx.resolve_class_action_vfx(11, "player_spell", spell_name=sp_txt),
                exp_key,
                f"Failed spell match for {sp_txt}",
            )
            self.assertEqual(
                class_vfx.resolve_class_state_vfx(11, sp_txt)[0],
                exp_key,
                f"Failed state match for {sp_txt}",
            )
        # Strict negative / non-spam checks for Sacrógrito
        self.assertIsNone(class_vfx.resolve_class_action_vfx(11, "damage_taken", hp_dmg=450))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(11, "armor"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(11, "big_crit"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(11, "enemy_ko"))
        for bad_txt in ("Martirio", "Sacrificio Muñequero", "Dolly Sacrifice", "Sacrificio animal", "Coagulación", "Furia sanguinaria", "Asalto"):
            self.assertIsNone(class_vfx.resolve_class_action_vfx(11, "player_spell", spell_name=bad_txt), f"False positive spell: {bad_txt}")
            self.assertIsNone(class_vfx.resolve_class_state_vfx(11, bad_txt)[0], f"False positive state: {bad_txt}")

        # 3b. Osamodas (breed 2): strictly Dragon Form / Symbiosa (auto ♂/♀) and Summon / Jamajam — ZERO basic-hit spam!
        self.assertEqual(class_vfx.infer_breed_from_state_text("Forma Dracónica"), 2)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Jamajam"), 2)
        self.assertEqual(
            class_vfx.resolve_class_state_vfx(2, "Forma Dracónica", player_sex=0)[0],
            "osamodas_dragon_m",
        )
        self.assertEqual(
            class_vfx.resolve_class_state_vfx(2, "Dragon Form", player_sex=1)[0],
            "osamodas_dragon_f",
        )
        self.assertEqual(
            class_vfx.resolve_class_action_vfx(2, "player_spell", spell_name="Simbiosis", player_sex=1),
            "osamodas_dragon_f",
        )
        self.assertEqual(
            class_vfx.resolve_class_action_vfx(2, "player_summon", spell_name="Tofu"),
            "osamodas_jamajam",
        )
        # Strict non-spam check: ordinary Osamodas attacks, crits, armor, damage taken MUST return None!
        self.assertIsNone(class_vfx.resolve_class_action_vfx(2, "damage_taken", hp_dmg=400))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(2, "armor"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(2, "big_crit"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(2, "enemy_ko"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(2, "player_spell", spell_name="Látigo"))

        # 3c. Zobal (breed 14): strictly the 3 signature masks (half-mask edge cut-ins) — ZERO basic-hit spam!
        self.assertEqual(class_vfx.infer_breed_from_state_text("Máscara Sáikopat"), 14)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Coward Mask"), 14)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Máscara Zobal"), 14)
        self.assertEqual(class_vfx.resolve_class_state_vfx(14, "Máscara Sáikopat")[0], "zobal_saikopat")
        self.assertEqual(class_vfx.resolve_class_state_vfx(14, "Máscara Eskérdikat")[0], "zobal_eskerdikat")
        self.assertEqual(class_vfx.resolve_class_state_vfx(14, "Classic Mask")[0], "zobal_classic")
        self.assertEqual(
            class_vfx.resolve_class_action_vfx(14, "player_spell", spell_name="Máscara Sáikopat"),
            "zobal_saikopat",
        )
        self.assertIsNone(class_vfx.resolve_class_action_vfx(14, "damage_taken", hp_dmg=300))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(14, "armor"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(14, "big_crit"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(14, "player_spell", spell_name="Psicosis"))

        # 3d. Uginak (breed 15): strictly Uginikántropo / Were-Ouginak / Ougigarou / Kilorfisomem — ZERO basic-hit / minor Rabia spam!
        self.assertEqual(class_vfx.infer_breed_from_state_text("Uginikántropo"), 15)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Were-Ouginak"), 15)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Ougigarou"), 15)
        self.assertEqual(class_vfx.infer_breed_from_state_text("Kilorfisomem"), 15)
        for u_txt in ("Uginikántropo", "Were-Ouginak", "Ougigarou", "Kilorfisomem", "Forma Bestial Eterna"):
            self.assertEqual(class_vfx.resolve_class_state_vfx(15, u_txt)[0], "uginak_were")
            self.assertEqual(class_vfx.resolve_class_action_vfx(15, "player_spell", spell_name=u_txt), "uginak_were")
        self.assertEqual(class_vfx.resolve_class_action_vfx(15, "player_spell", spell_name="Rabia"), "uginak_were")
        # Minor Rabia state ticks, monster Rabia variants, and ordinary attacks/hits MUST return None!
        self.assertIsNone(class_vfx.resolve_class_state_vfx(15, "Rabia")[0])
        self.assertIsNone(class_vfx.resolve_class_state_vfx(15, "Presa")[0])
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "damage_taken", hp_dmg=400))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "armor"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "big_crit"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "enemy_ko"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "player_spell", spell_name="Mordisco"))
        self.assertIsNone(class_vfx.resolve_class_action_vfx(15, "player_spell", spell_name="Rabia de Jabalí"))

        # 4. Parser emits player_state events for real Belíade Belaura lines
        st = wp.WakfuState()
        st.feed_line(" INFO 15:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
        st.feed_line(
            " INFO 15:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=555 "
            "Leunaam breed : 20 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
        )
        st.feed_line(
            " INFO 15:00:02,000 [AWT-EventQueue-0] - [Información (combate)] "
            "Leunaam: Aplica el aura Belaura turquesa"
        )
        st_evs = [e for e in st.combat_events if e.get("kind") == "player_state"]
        self.assertTrue(any(e.get("name") == "Belaura turquesa" and e.get("is_aura") for e in st_evs))

        # 5. Live OverlayWindow + Modos toggle + rendering all 9 specs cleanly without error
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            log_file = base / "wakfu.log"
            log_file.write_text("", encoding="utf-8")
            win = krosmolens.OverlayWindow(base_dir=base, log_path=log_file, enable_audio=False)
            try:
                win.set_language("es")
                dash = win.open_dashboard(hide_overlay=True)
                app.processEvents()
                self.assertTrue(win.cfg["class_vfx_enabled"])
                dash.main_tabs.set_current(6, animate=False, emit=True)
                app.processEvents()
                dash.modes_class_vfx_toggle.click()
                self.assertFalse(win.cfg["class_vfx_enabled"])
                dash.modes_class_vfx_toggle.click()
                self.assertTrue(win.cfg["class_vfx_enabled"])
                self.assertEqual(dash.modes_class_vfx_combo.count(), 1 + len(class_vfx.CLASS_VFX_ORDER))

                for k in class_vfx.CLASS_VFX_ORDER:
                    ok = win.class_vfx_overlay.trigger(k, cooldown_s=0.0)
                    self.assertTrue(ok)
                    for t_age in (0.35, 0.88, 1.18):
                        win.class_vfx_overlay._age = t_age
                        self.assertFalse(win.class_vfx_overlay.grab().isNull())
                win.class_vfx_overlay.stop()
                self.assertFalse(win.class_vfx_overlay.isVisible())

                # 6. End-to-end live tick(): Belíade Belaura fires STRICTLY on Aurora OR local turn_end without Aurora
                #    (never on Belaura arming, never on Potencia Dracónica, and never double-fires at turn_end after Aurora!).
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.cfg["pills_only_when_wakfu_focused"] = False
                win.state.player_name = "Leunaam"
                win.state.player_breed = None
                win.state.feed_line(" INFO 17:06:58,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:06:59,264 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Leunaam: Aplica el aura Belaura turquesa"
                )
                win.tick()
                self.assertEqual(win.state.player_breed, 20)
                self.assertEqual(win._active_beliade_dragon, "beliade_aguabrial")
                self.assertTrue(win._beliade_belaura_pending)
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                # Casting Aurora triggers Aguabrial immediately and consumes pending Belaura
                win.state.feed_line(
                    " INFO 17:07:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Leunaam lanza el hechizo Aurora."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "beliade_aguabrial")
                self.assertFalse(win._beliade_belaura_pending)
                win.class_vfx_overlay.stop()

                # Post-Aurora Potencia Dracónica / resource Belaura proc + turn_end MUST NOT double-trigger!
                win.state.feed_line(
                    " INFO 17:07:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Leunaam: Potencia Dracónica (+4 niv.)"
                )
                win.state.feed_line(
                    " INFO 17:07:01,700 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Leunaam: 1 PA (Belaura marfil)"
                )
                win.state.feed_line(
                    " INFO 17:07:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "39 segundos devueltos para el siguiente turno."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)
                self.assertFalse(win._beliade_belaura_pending)

                # Next turn after enemy attacks: arm Belaura esmeralda, cast no Aurora (pass turn directly) -> fires Aerafal on turn_end!
                win.state.feed_line(
                    " INFO 17:07:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Samaracito lanza el hechizo Samarsalto."
                )
                win.state.feed_line(
                    " INFO 17:07:10,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Leunaam: Aplica el aura Belaura esmeralda"
                )
                win.tick()
                self.assertEqual(win._active_beliade_dragon, "beliade_aerafal")
                self.assertTrue(win._beliade_belaura_pending)
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                win.state.feed_line(
                    " INFO 17:07:14,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "45 segundos devueltos para el siguiente turno."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "beliade_aerafal")
                self.assertFalse(win._beliade_belaura_pending)
                win.class_vfx_overlay.stop()

                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.player_name = "SacroTest"
                win.state.player_breed = 11
                win.state.feed_line(" INFO 17:20:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:20:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=777 "
                    "SacroTest breed : 11 [2] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                # Ordinary damage taken & non-tattoo spell MUST NOT trigger VFX
                win.state.feed_line(
                    " INFO 17:20:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "SacroTest: -450 PdV  (tierra)"
                )
                win.state.feed_line(
                    " INFO 17:20:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "SacroTest lanza el hechizo Martirio."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                for sp_txt, exp_key in (
                    ("Corazón Sanguíneo", "sacro_corazon_sanguineo"),
                    ("Mártir", "sacro_martir"),
                    ("Sacrificio", "sacro_sacrificio"),
                ):
                    win.state.feed_line(
                        f" INFO 17:20:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                        f"SacroTest lanza el hechizo {sp_txt}."
                    )
                    win.tick()
                    self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                    self.assertEqual(win.class_vfx_overlay._active_spec.key, exp_key)
                    win.class_vfx_overlay.stop()

                # 7. Osamodas live tick(): summon -> Jamajam, Symbiosa -> ♂/♀ auto-dispatch, basic spell -> nothing!
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.player_name = "OsaHero"
                win.state.player_breed = 2
                win.state.player_sex = 1  # Female Osamodas
                win.state.feed_line(" INFO 17:30:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:30:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=888 "
                    "OsaHero breed : 2 [3] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                win.state.feed_line(
                    " INFO 17:30:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "OsaHero lanza el hechizo Látigo."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                win.state.feed_line(
                    " INFO 17:30:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "OsaHero: Invoca un(a) Jalató "
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "osamodas_jamajam")
                win.class_vfx_overlay.stop()

                win.state.feed_line(
                    " INFO 17:30:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "OsaHero lanza el hechizo Forma Dracónica."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "osamodas_dragon_f")
                win.class_vfx_overlay.stop()

                win.state.player_sex = 0  # Male Osamodas
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.feed_line(
                    " INFO 17:30:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "OsaHero lanza el hechizo Simbiosis."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "osamodas_dragon_m")
                win.class_vfx_overlay.stop()

                # 8. Zobal live tick(): switching masks triggers exact half-mask cut-in, normal spells trigger nothing!
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.player_name = "ZobHero"
                win.state.player_breed = 14
                win.state.feed_line(" INFO 17:40:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:40:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=889 "
                    "ZobHero breed : 14 [4] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                win.state.feed_line(
                    " INFO 17:40:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "ZobHero lanza el hechizo Psicosis."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                for sp_txt, exp_key in (
                    ("Máscara Sáikopat", "zobal_saikopat"),
                    ("Máscara Eskérdikat", "zobal_eskerdikat"),
                    ("Máscara Zobal", "zobal_classic"),
                ):
                    win.state.feed_line(
                        f" INFO 17:40:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                        f"ZobHero lanza el hechizo {sp_txt}."
                    )
                    win.tick()
                    self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                    self.assertEqual(win.class_vfx_overlay._active_spec.key, exp_key)
                    win.class_vfx_overlay.stop()

                # 9. Uginak live tick(): ordinary bites & minor Rabia state trigger nothing; Uginikántropo fires Rage Aura!
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.player_name = "UgiHero"
                win.state.player_breed = 15
                win.state.feed_line(" INFO 17:50:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:50:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=890 "
                    "UgiHero breed : 15 [5] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                win.state.feed_line(
                    " INFO 17:50:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "UgiHero lanza el hechizo Mordisco."
                )
                win.state.feed_line(
                    " INFO 17:50:01,500 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "UgiHero: Rabia (+15 Niv.)"
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                win.state.feed_line(
                    " INFO 17:50:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "UgiHero lanza el hechizo Uginikántropo."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "uginak_were")
                win.class_vfx_overlay.stop()

                # 10. Anutrof (breed 3): strictly Perfórserker / Drhellzerker / Phorzerker / Perforzerker — ZERO shovel/mine spam!
                for a_txt in ("Perfórserker", "Drhellzerker", "Phorzerker", "Phorserker", "Perforzerker"):
                    self.assertEqual(class_vfx.infer_breed_from_state_text(a_txt), 3)
                    self.assertEqual(
                        class_vfx.resolve_class_action_vfx(3, "player_spell", spell_name=a_txt),
                        "anutrof_drhell_5",
                    )
                    self.assertEqual(
                        class_vfx.resolve_class_state_vfx(3, a_txt, state_level=3)[0],
                        "anutrof_drhell_3",
                    )
                self.assertEqual(class_vfx.resolve_class_state_vfx(3, "Perfórserker", state_level=20)[0], "anutrof_drhell_1")
                self.assertEqual(class_vfx.resolve_class_state_vfx(3, "Perfórserker", state_level=75)[0], "anutrof_drhell_2")
                self.assertEqual(class_vfx.resolve_class_state_vfx(3, "Perfórserker", state_level=120)[0], "anutrof_drhell_3")
                self.assertEqual(class_vfx.resolve_class_state_vfx(3, "Perfórserker", state_level=175)[0], "anutrof_drhell_4")
                self.assertEqual(class_vfx.resolve_class_state_vfx(3, "Perfórserker", state_level=215)[0], "anutrof_drhell_5")
                self.assertIsNone(class_vfx.resolve_class_action_vfx(3, "player_spell", spell_name="Pala Masacrante"))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(3, "damage_taken", hp_dmg=400))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(3, "big_crit"))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(3, "enemy_ko"))

                win.class_vfx_overlay._last_trigger_wall.clear()
                win._anutrof_drhell_cycle = 0
                win.state.player_name = "AnuHero"
                win.state.player_breed = 3
                win.state.feed_line(" INFO 17:55:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 17:55:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=891 "
                    "AnuHero breed : 3 [6] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                win.state.feed_line(
                    " INFO 17:55:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "AnuHero lanza el hechizo Pala Masacrante."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                win.state.feed_line(
                    " INFO 17:55:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "AnuHero lanza el hechizo Perfórserker."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "anutrof_drhell_5")
                win.class_vfx_overlay.stop()

                # Next Perfórserker activation cycles smoothly to Stage 1 so all 5 variants appear in combat
                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.feed_line(
                    " INFO 17:55:10,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "AnuHero lanza el hechizo Perfórserker."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "anutrof_drhell_1")
                win.class_vfx_overlay.stop()

                # 11. Steamer (breed 16): strictly Steamerator, Torreta, and Cañonero across ES/EN/FR/PT — ZERO basic-spell spam!
                for st_txt, exp_key in (
                    ("Steamerator", "steamer_steamerator"),
                    ("Fogginator", "steamer_steamerator"),
                    ("Steamerador", "steamer_steamerator"),
                    ("Torreta", "steamer_torreta"),
                    ("Turret", "steamer_torreta"),
                    ("Tourelle", "steamer_torreta"),
                    ("Torre", "steamer_torreta"),
                    ("Cañonero", "steamer_canonero"),
                    ("Gunner", "steamer_canonero"),
                    ("Canonnier", "steamer_canonero"),
                    ("Canhoneiro", "steamer_canonero"),
                ):
                    self.assertEqual(
                        class_vfx.resolve_class_action_vfx(16, "player_spell", spell_name=st_txt),
                        exp_key,
                        f"Failed Steamer spell match: {st_txt}",
                    )
                    self.assertEqual(
                        class_vfx.resolve_class_state_vfx(16, st_txt)[0],
                        exp_key,
                        f"Failed Steamer state match: {st_txt}",
                    )
                self.assertEqual(class_vfx.infer_breed_from_state_text("Steamerator"), 16)
                self.assertEqual(class_vfx.infer_breed_from_state_text("Cañonero"), 16)
                self.assertEqual(class_vfx.infer_breed_from_state_text("Torreta"), 16)
                self.assertEqual(
                    class_vfx.resolve_class_action_vfx(16, "player_summon", spell_name="Torreta"),
                    "steamer_torreta",
                )
                self.assertIsNone(class_vfx.resolve_class_action_vfx(16, "player_spell", spell_name="Corazón de Vapor"))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(16, "player_spell", spell_name="Microbot"))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(16, "big_crit"))
                self.assertIsNone(class_vfx.resolve_class_action_vfx(16, "enemy_ko"))

                win.class_vfx_overlay._last_trigger_wall.clear()
                win.state.player_name = "SteamHero"
                win.state.player_breed = 16
                win.state.feed_line(" INFO 18:00:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT")
                win.state.feed_line(
                    " INFO 18:00:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=892 "
                    "SteamHero breed : 16 [7] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}"
                )
                win.state.feed_line(
                    " INFO 18:00:01,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "SteamHero lanza el hechizo Corazón de Vapor."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                for sp_txt, exp_key in (
                    ("Steamerator", "steamer_steamerator"),
                    ("Torreta", "steamer_torreta"),
                    ("Cañonero", "steamer_canonero"),
                ):
                    win.state.feed_line(
                        f" INFO 18:00:05,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                        f"SteamHero lanza el hechizo {sp_txt}."
                    )
                    win.tick()
                    self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                    self.assertEqual(win.class_vfx_overlay._active_spec.key, exp_key)
                    win.class_vfx_overlay.stop()
            finally:
                app.processEvents()
                win.close()

    def test_multi_hero_automatic_detection_and_class_vfx(self) -> None:
        """Heroes owned by the local account fire their own Class VFX; external allies do not."""
        from PyQt5.QtWidgets import QApplication
        from krosmolens import OverlayWindow

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs_dir = root / "logs"
            pref_dir = root / "preferences"
            logs_dir.mkdir()
            pref_dir.mkdir()
            # Disk preferences seed local-account Heroes automatically
            (pref_dir / "characterPreferences-Raikamas.properties").write_text("", encoding="utf-8")
            (pref_dir / "characterPreferences-Manukex.properties").write_text("", encoding="utf-8")
            log_path = logs_dir / "wakfu.log"
            log_path.write_text("", encoding="utf-8")

            win = OverlayWindow(root / "app", log_path=log_path, enable_audio=False)
            try:
                # Seeded from preferences dir
                self.assertTrue(win.state.is_owned_hero("Raikamas"))
                self.assertTrue(win.state.is_owned_hero("Manukex"))
                self.assertFalse(win.state.is_owned_hero("AmigoOnline"))

                # Live Hero added via characterPreferences creation + party join + achievements deserialization
                win.state.feed_line(
                    " INFO 19:00:01,000 [AWT-EventQueue-0] - Fichier de préférences "
                    "C:\\wakfu\\preferences\\characterPreferences-BelHero.properties inexistant, on le crée"
                )
                win.state.feed_line(
                    " INFO 19:00:02,000 [AWT-EventQueue-0] - [Información (juego)] Raigy se ha unido al grupo."
                )
                win.state.feed_line(
                    " INFO 19:00:02,200 [AWT-EventQueue-0] - Déserialisation des achievements : size=18142"
                )
                # External player joins WITHOUT achievements deserialization -> NOT owned
                win.state.feed_line(
                    " INFO 19:00:10,000 [AWT-EventQueue-0] - [Información (juego)] AmigoOnline se ha unido al grupo."
                )
                self.assertTrue(win.state.is_owned_hero("BelHero"))
                self.assertTrue(win.state.is_owned_hero("Raigy"))
                self.assertFalse(win.state.is_owned_hero("AmigoOnline"))

                # Multi-Hero combat: Raikamas (Anutrof 3) + Manukex (Zobal 14) + BelHero (Beliade 20) + AmigoOnline (Zobal 14)
                win.cfg["pills_only_when_wakfu_focused"] = False
                win.class_vfx_overlay._last_trigger_wall.clear()
                for ln in (
                    " INFO 19:01:00,000 [AWT-EventQueue-0] (aVZ:47) - CREATION DU COMBAT",
                    " INFO 19:01:00,010 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=950 Raikamas breed : 3 [1] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 1, 0)}",
                    " INFO 19:01:00,020 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=950 Manukex breed : 14 [2] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 2, 0)}",
                    " INFO 19:01:00,030 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=950 BelHero breed : 20 [3] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 3, 0)}",
                    " INFO 19:01:00,040 [AWT-EventQueue-0] (fgq:1404) - [_FL_] fightId=950 AmigoOnline breed : 14 [4] isControlledByAI=false obstacleId : -1 join the fight at {Point3 : (1, 4, 0)}",
                ):
                    win.state.feed_line(ln)
                self.assertEqual(win.state.player_name, "Raikamas")
                self.assertEqual(win.state.player_breed, 3)

                # 1. External online ally Zobal casts Máscara del Saikopat -> MUST NOT fire VFX
                win.state.feed_line(
                    " INFO 19:01:02,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "AmigoOnline lanza el hechizo Máscara del Saikopat."
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)

                # 2. Owned Hero Zobal (Manukex) casts Máscara del Saikopat -> FIRES zobal_saikopat!
                win.state.feed_line(
                    " INFO 19:01:04,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Manukex lanza el hechizo Máscara del Saikopat."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "zobal_saikopat")
                # Main player's stats & breed must remain untouched
                self.assertEqual(win.state.player_breed, 3)
                self.assertEqual(win.state.current_fight.casts, 0)
                win.class_vfx_overlay.stop()

                # 3. Main Anutrof (Raikamas) activates Perfórserker -> FIRES anutrof_drhell_5
                win.state.feed_line(
                    " INFO 19:01:06,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "Raikamas lanza el hechizo Perfórserker."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "anutrof_drhell_5")
                win.class_vfx_overlay.stop()

                # 4. Owned Hero Belíade (BelHero) gains Belaura ébano & casts Aurora -> FIRES beliade_grougalorasalar
                win.state.feed_line(
                    " INFO 19:01:08,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "BelHero: Aplica el aura Belaura ébano"
                )
                win.tick()
                self.assertIsNone(win.class_vfx_overlay._active_spec)
                win.state.feed_line(
                    " INFO 19:01:09,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "BelHero lanza el hechizo Aurora."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "beliade_grougalorasalar")
                win.class_vfx_overlay.stop()

                # 5. Owned Hero Belíade gains Belaura turquesa & ends turn without Aurora -> FIRES beliade_aguabrial
                win.state.feed_line(
                    " INFO 19:01:12,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "BelHero: Aplica el aura Belaura turquesa"
                )
                win.state.feed_line(
                    " INFO 19:01:13,000 [AWT-EventQueue-0] (aOr:174) - [Información (combate)] "
                    "12 segundos devueltos para el siguiente turno."
                )
                win.tick()
                self.assertIsNotNone(win.class_vfx_overlay._active_spec)
                self.assertEqual(win.class_vfx_overlay._active_spec.key, "beliade_aguabrial")
                win.class_vfx_overlay.stop()

                # 6. Post-fight multi-Hero XP lines must NOT switch away from main character or corrupt main XP bar
                win.state.feed_line(" INFO 19:01:15,000 [AWT-EventQueue-0] - [FIGHT] End fight with id 950")
                win.state.feed_line(
                    " INFO 19:01:15,100 [AWT-EventQueue-0] - [Información (combate)] "
                    "Manukex: +582.132 puntos de XP. Próximo nivel en: 3.151.151.363."
                )
                win.state.feed_line(
                    " INFO 19:01:15,200 [AWT-EventQueue-0] - [Información (combate)] "
                    "Raikamas: +2.914.078 puntos de XP. Próximo nivel en: 1.071.111.268."
                )
                self.assertEqual(win.state.player_name, "Raikamas")
                self.assertEqual(win.state.session.xp, 2914078)
                self.assertEqual(win.state.session.xp_to_next_level, 1071111268)
            finally:
                app.processEvents()
                win.close()

    def test_accumulated_whats_new_releases_and_banner(self) -> None:
        """Users jumping across versions get all accumulated release notes plus the newest intermediate banner."""
        from PyQt5.QtWidgets import QApplication
        from dialogs import WhatsNewDialog
        from i18n import get_language, set_language
        from ui_common import collect_accumulated_release_notes

        app = QApplication.instance() or QApplication([])
        sample_releases = [
            {"tag_name": "v1.1.2-rc1", "name": "Draft RC", "body": "rc", "prerelease": True, "html_url": "https://ex/rc"},
            {"tag_name": "v1.1.1", "name": "KrosmoLens v1.1.1", "body": "- Multi-Hero VFX\n- Accumulated updates", "html_url": "https://ex/1.1.1"},
            {"tag_name": "v1.1.0", "name": "KrosmoLens v1.1.0", "body": "- 7 classes VFX\n- kxm UI", "html_url": "https://ex/1.1.0"},
            {"tag_name": "v1.0.13", "name": "KrosmoLens v1.0.13", "body": "- Old release", "html_url": "https://ex/1.0.13"},
        ]

        # Jump from v1.0.13 -> v1.1.1 combines BOTH v1.1.1 and v1.1.0 (excludes v1.0.13 & prerelease)
        tag_j, body_j, url_j = collect_accumulated_release_notes(sample_releases, "1.0.13", "1.1.1")
        self.assertEqual(tag_j, "v1.1.1")
        self.assertEqual(url_j, "https://ex/1.1.1")
        self.assertIn("KrosmoLens v1.1.1", body_j)
        self.assertIn("KrosmoLens v1.1.0", body_j)
        self.assertIn("---", body_j)
        self.assertNotIn("Old release", body_j)
        self.assertNotIn("Draft RC", body_j)

        # Single-step update v1.1.0 -> v1.1.1 shows ONLY v1.1.1
        tag_s, body_s, _ = collect_accumulated_release_notes(sample_releases, "1.1.0", "1.1.1")
        self.assertEqual(tag_s, "v1.1.1")
        self.assertIn("Multi-Hero VFX", body_s)
        self.assertNotIn("7 classes VFX", body_s)

        prev_lang = get_language()
        try:
            # Jumping v1.0.13 -> v1.1.1 MUST show the v1.1.0 localized 4-language banner
            for lc in ("es", "en", "fr", "pt"):
                set_language(lc)
                dlg_jump = WhatsNewDialog("v1.1.1", body_j, html_url=url_j, prev_version="1.0.13")
                try:
                    self.assertIsNotNone(dlg_jump.banner_path, f"Missing accumulated v1.1.0 banner for {lc}")
                    self.assertEqual(dlg_jump.banner_path.name, f"whats_new_v1.1.0_{lc}.png")
                    self.assertIsNotNone(dlg_jump.banner_label)
                finally:
                    dlg_jump.close()

            # Updating v1.1.0 -> v1.1.1 must NOT re-show the v1.1.0 banner
            set_language("es")
            dlg_step = WhatsNewDialog("v1.1.1", body_s, html_url=url_j, prev_version="1.1.0")
            try:
                self.assertIsNone(dlg_step.banner_path)
            finally:
                dlg_step.close()
        finally:
            set_language(prev_lang)
            app.processEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
