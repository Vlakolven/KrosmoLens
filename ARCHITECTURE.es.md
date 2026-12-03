# KrosmoLens — Arquitectura y Guía Técnica para Agentes de IA

**Idioma:** [English](ARCHITECTURE.md) · [Español](ARCHITECTURE.es.md) · [Français](ARCHITECTURE.fr.md) · [Português](ARCHITECTURE.pt.md)

> **Propósito:** Documento de referencia rápida para que cualquier agente de IA nuevo entienda la arquitectura completa, módulos, flujos de datos, persistencia, pruebas y compilación de **KrosmoLens** sin tener que leer todo el código fuente.

---

## 1. Principios de Diseño y Límites Legales

- **100% lectura pasiva:** KrosmoLens lee únicamente el archivo de texto público `wakfu.log` (y recursos estáticos de solo lectura del cliente local de Wakfu si están presentes, como `gui.jar`, `i18n_*.jar` y `bdata`).
- **Prohibido:** lectura de memoria RAM, inyección de DLLs/hooks gráficos, inspección de paquetes de red, modificación de archivos del juego, automatización de entradas/macros, redistribución de recursos de Ankama o suplantación del HUD nativo de Wakfu.
- **Regla obligatoria para forks con agentes de IA:** cualquier agente de IA que trabaje en este repositorio o en un fork **no debe romper jamás las [CGU de Wakfu](https://www.wakfu.com/es/cgu) ni las [CGU de Ankama](https://www.ankama.com/es/cgu)**. Mantén todas las funciones estrictamente pasivas y basadas en logs, y conserva los canales de retirada/contacto de Ankama (`get_official_legal_urls()`: issue de GitHub `ankama_takedown` + correo directo `ankama_takedown_email` en `LegalNoticeDialog`, pie del Dashboard y Hub).
- **Datos externos:**
  - Catálogo de objetos, engarces y sublimaciones: CDN público oficial de Ankama (`https://wakfu.cdn.ankama.com/gamedata/`).
  - Descripciones localizadas de sublimaciones: datos abiertos de **WakForge** (licencia MIT), cacheados localmente en `gamedata_cache/wakfu_equip_catalog.json` (esquema v3).
- **Datos de usuario que nunca deben sobrescribirse:** `config.json`, `history.json`, `dist/config.json`, `dist/history.json`.

---

## 2. Mapa de Módulos (`*.py`)

| Archivo | Responsabilidad principal |
| :--- | :--- |
| `krosmolens.py` | Punto de entrada (`main()`), guardia de instancia única (`_SingleInstanceGuard` vía `QLocalServer`/`QLocalSocket`), `OverlayWindow` (controlador principal, tailer de `wakfu.log`, icono en bandeja `QSystemTrayIcon`, comprobación manual de actualizaciones, selector de carpeta Wakfu, onboarding), `DofusOrbWindow`, `WakfuHubWindow`, `SplitsView` (Récords y Bestiario con carrusel coverflow animado de 3 tarjetas `_BestiaryCarouselWidget`), `FightDetailView` (conmutación automática entre `_LiveTacticalStage` y Resumen Post-Combate con `_ElementBarWidget`, gráfica nativa `_MiniMetricChart` por turno e Inspector con pestañas), `HistoryView` (búsqueda, filtros de resultado/etiqueta y comparador `FightCompareDialog` A vs B), `SessionTabView` (con gráfica nativa de tendencia DPS), `PartyView` y `StatesView`. Re-exporta `ui_common`, `pills_hud` y `dialogs`. |
| `ui_common.py` | Módulo compartido sin dependencias circulares: `APP_VERSION`, `_UpdateCheckWorker` (solo manual), `DungeonStopwatch`, constantes/formatters (`ELEM_COLORS`, `fmt_int`, `fmt_compact`, `fmt_duration`), helpers i18n/Qt (`_bind_i18n`, `_retranslate_tree`, `_WakfuShellFrame`, `_WakfuHeaderBar`, `_WakfuAnimatedTabBar`, `_WakfuAnimatedStack`, `_FitWidthScrollArea`), tooltip de hechizos (`_SpellTipPopup`/`_SpellTipRow`), exportador PNG de combate (`render_fight_card_png`, 780×470) y `get_official_legal_urls()` (incl. enlaces de retirada Ankama en GitHub y correo). |
| `pills_hud.py` | `PillHudWindow` (tarjetas flotantes *click-through*: `_WakfuRankingPillCard`, `_WakfuLootBundleCard`, `_WakfuStatPill`, `_CountdownCardBase`), `NarratorToastWindow` y `NarratorTickerView`. |
| `dialogs.py` | Diálogos modales con estilo Wakfu (`WakfuDialog`): `NoticeDialog` / `_notify()`, `RunSplitDialog`, `ClearHistoryDialog`, `LegalNoticeDialog`, `LanguagePickerDialog` y `DofusPickerDialog`. |
| `dashboard.py` | `DashboardWindow` — cabina principal 16:9 *frameless* para segundo monitor / ventana completa. Contiene la barra superior simplificada, cinta de telemetría de `36 px`, barra del anunciador de `28 px`, carril izquierdo de héroe (retrato + píldora XP/h sin truncar + cajón unificado `[Estados | Grupo]` `rail_tactical_card`), 8 pestañas (`Combate`, `Personaje y Botín`, `Sesión Global`, `Historial`, `Grupo y Alertas`, `Récords y Notas`, `Theorycraft`, `Modos / Centro` con selector de carpeta Wakfu y botón manual de versión), versión `v{APP_VERSION}` + enlaces legales/retirada en el pie y `_TutorialOverlay` (modo enfoque). |
| `parser.py` | `WakfuState`, `FightStats`, `SessionStats`, `PartyMemberStats`, `SpellStats`, `ActiveState`. Parsea líneas de `wakfu.log` en ES/EN/FR/PT: combates, turnos, hechizos, daño/curas/armadura por actor (aliados y monstruos), críticos, KOs, XP/ETA de subida de nivel, botín, kamas, retos, estados y susurros/alertas. Incluye guardas de desconexión/entrada al mundo/bootstrap (`awaiting_character`, `_is_disconnect_line`, `suppress_events=True`) para evitar bajas o audios fantasma al conectar/reconectar. `FightStats` también registra daño por enemigo (`enemy_damage_dealt`/`enemy_damage_taken`) y `bestiary_summary()` agrega encuentros, V/D, mejor marca, mayor golpe, daño, bajas, primera/última vez y drops por monstruo. |
| `narrator.py` | `NarratorEngine` — anunciador plano por hitos (`start_combat`, `first_blood`, `multikill` con ventana móvil de 3 bajas `MULTIKILL_WINDOW_S = 15.0`, `damage_leader`, `best_crit`, `best_hit`, `best_heal`, `best_armor`, `ally_ko`, `player_ko`, `challenge_won/lost`, `level_up`, `pb_record`, `placement`, `victory`, `defeat`). Incluye resolución de clips locales (`voices/spells > mobs > elements > events`) con reproducción secuencial de variantes `_01 → _02 → _03`, modo "solo mi narración" (`narrator_only_self`), motor DSP en tiempo real no destructivo (`process_voice_wav_fx`, `play_voice_wav`) con 7 presets (`none`, `arena`, `deep`, `bass`, `echo`, `titan`, `radio`), escalado por volumen maestro y cola priorizada (`_VoicePlaybackQueue`) para no pisar clips consecutivos. |
| `theorycraft.py` | `TheorycraftView` (pestaña 6 del dashboard) con 4 sub-pestañas: `0=Equipador` (`BuilderView`), `1=Análisis Empírico`, `2=Comparador A/B`, `3=Calculadora Wakfu` (fórmula oficial de daño y conversión de rating de resistencia `wakfu_res_rating_to_pct`). Importa primitivos desde `ui_common` sin ciclos. |
| `wakfu_builder_data.py` | Motor de datos del Equipador (esquema v3): descarga y cachea catálogo Ankama + descripciones WakForge (`fetch_and_cache_catalog`), `BuilderCatalog`, reglas de 14 ranuras (Reliquia 1/1, Épica 1/1, arma 2M, anillos únicos), 15 engarces activos + bonos `×2` por slot, 477 sublimaciones (398 normales con patrón de 3 colores + comodín blanco `4`, 32 épicas, 47 reliquias), aptitudes por nivel (`1..245`), `compute_build_totals()` y códigos compartibles validados `KRL1:` (`encode_build_code`/`decode_build_code`). |
| `builder_ui.py` | Interfaz visual del Equipador (`BuilderView`): muñeco de 14 ranuras, selector directo de clase (19 clases) y género (`♂/♀`), `_ItemPickerDialog`, `_EnchantDialog`, `_AptitudesDialog`, hoja de totales, exportador Discord PNG (`render_build_card_png`, `1160×660` + portapapeles) y copiar/importar código de build `KRL1:`. |
| `art.py` | Cargador de solo lectura de `gui.jar` / `bdata` con autodetección (Ankama/Zaap/Steam) y selector manual (`discover_wakfu_contents_dir`, `set_wakfu_dir`), caché de handles `ZipFile` y listado de entradas con cierre automático tras 4 s de inactividad (`close_jar_caches`), precalentamiento asíncrono thread-safe (`warmup_game_indices_async`), la clase base **`WakfuDialog`** (*frameless*) y el índice i18n multi-idioma (`spell_description`, `spell_display_name`, `state_description`, `load_*_qpixmap`). |
| `audio.py` | `DEFAULT_CONFIG`, `load_config` (`copy.deepcopy` + recuperación ante JSON corrupto con respaldo `.corrupt`), `save_config` (escritura atómica `.tmp` + `replace`), `ensure_defaults` y timbres sintetizados cacheados en `%TEMP%/krosmolens_chimes/` con reproducción `SND_FILENAME \| SND_ASYNC` (`play_alert_chime`, `play_state_expire_chime`, `play_vip_loot_chime`). |
| `i18n.py` | Diccionario de traducciones en **4 idiomas** (`es`, `en`, `fr`, `pt`) con paridad estricta de claves (919 claves). Idioma por defecto inicial: `en`. |
| `test_krosmolens.py` | Suite de **51 tests unitarios** (`unittest`) que cubren parser, multi-idioma, estados, narrador (volumen + cola priorizada), timbres en Windows, persistencia atómica de `config.json`, supresión de audios fantasma al reconectar, voces DSP, píldoras, carrusel del bestiario, pestaña de combate En vivo vs Resumen, filtros/comparador de historial, códigos `KRL1:`, gráficas nativas, instancia única, caché/warmup de `gui.jar`, enlaces legales/retirada, theorycraft, equipador, diálogos `WakfuDialog`, onboarding y exportación PNG. |

---

## 3. Flujo de Arranque y Ciclo de Vida

1. `main()` en `krosmolens.py` crea `QApplication`, adquiere `_SingleInstanceGuard` (si ya hay una instancia abierta, la trae al frente y sale), determina `base_dir` (carpeta del `.exe` si `sys.frozen`, si no el workspace), instancia `OverlayWindow(base_dir=frozen_base)` (que configura la bandeja `QSystemTrayIcon` y programa `warmup_game_indices_async` a los 50 ms) y llama a `win.launch(window_mode=mode_override)`.
2. En modo ventana (`--window`, por defecto), `open_dashboard(hide_overlay=True)` abre `DashboardWindow`.
3. `QTimer.singleShot(250, win.run_first_launch_onboarding)` ejecuta el onboarding si es la primera vez:
   - Si `not cfg["first_run_language_chosen"]`: abre `LanguagePickerDialog` (con idioma inicial `en`), aplica `self.set_language(...)` y guarda `first_run_language_chosen = True`.
   - Si `not cfg["tutorial_completed"]`: abre `_TutorialOverlay` sobre `DashboardWindow` (tutorial guiado de 12 pasos con foco/spotlight y cambio automático de pestañas).
4. Un `QTimer` periódico en `OverlayWindow` lee nuevas líneas de `wakfu.log` (`WakfuState.feed_line`), emite eventos de combate a `NarratorEngine`, actualiza `DashboardWindow`, `PillHudWindow` y `NarratorToastWindow`.

---

## 4. Detalles Clave por Subsistema

### 4.1. Píldoras Flotantes (`PillHudWindow` en `pills_hud.py`)
Cuatro canales configurables en `cfg["pills_metrics"]` (`["states", "farm", "alerts", "turns"]`):
- **`states` (Ranking del Combate):** `_WakfuRankingPillCard` muestra en tiempo real el Top 3 de daño acumulado y récords de Crítico, Golpe, Cura y Armadura del combate actual, **incluyendo aliados y monstruos** (`☠`). El badge `T{n}` muestra `round_turn` (ronda inferida de los turnos del jugador local, no el contador por combatiente). Con `cfg["pills_ranking_only_self"]` activo la tarjeta se filtra a las estadísticas del propio jugador (útil para streams). En modo `combat_fixed` queda fija durante el combate; en `reactive` aparece 12 s al cambiar el ranking.
- **`turns` (Paso de turno):** tarjeta de 6 s al cerrarse cada turno ("N segundos devueltos") con el nombre de quien pasó turno, la ronda del jugador y badge `T{n}`.
- **`farm` (Botín + XP/ETA):** `_WakfuLootBundleCard` agrupa drops por rareza, kamas, splits PB y barra de progreso XP con estimación de combates/minutos restantes (`WakfuState.level_up_eta()`).
- **`alerts` (Susurros y Chat):** tarjetas de mensajes privados y palabras clave (limitadas a 2 para no desalojar otras píldoras).
- La posición es configurable vía `cfg["pills_position"]` (`left` por defecto, más `bottom_right`, `top_right`, `bottom_left`); `flip_x` refleja la orientación de las tarjetas en ubicaciones izquierdas.

### 4.2. Voces, Hitos y Efectos DSP (`narrator.py`, `parser.py`)
- `NarratorEngine.resolve_voice_clip()` busca primero en `voices/` del usuario y luego dentro del exe (`sys._MEIPASS/voices/`) — las grabaciones del usuario siempre tienen prioridad (`voices/spells/`, `voices/mobs/`, `voices/elements/`, `voices/events/`). Las variantes múltiples (`*_01.wav`, `*_02.wav`, `*_03.wav`) se reproducen **en orden secuencial** (con reinicio cíclico) en lugar de aleatorio.
- Los hitos incluyen `start_combat` al iniciar el combate y una ventana móvil de 3 bajas para `multikill` (`NarratorEngine.MULTIKILL_WINDOW_S = 15.0`).
- **Supresión de audios fantasma al conectar/reconectar:** `WakfuState._emit_combat_event` omite eventos mientras `bootstrap` o `awaiting_character` están activos; las líneas de desconexión o entrada al mundo (`_is_disconnect_line`, `_WORLD_ENTER_MARKER`) activan `awaiting_character = True`, cierran cualquier combate abierto con `suppress_events=True` (sin contar enemigos restantes como bajas) y limpian `combat_events`; `LogTailer.bootstrap` limpia `combat_events` tras reconstruir un combate en curso; `OverlayWindow.tick` sincroniza `narrator.last_event_seq = state.combat_event_seq` al cambiar de personaje.
- El narrador soporta modo **"solo mi narración"** (`narrator_only_self`) que filtra daño/curas/KOs de aliados para que en streams solo se anuncien las hazañas del jugador local.
- **Importante en Windows:** `winsound.PlaySound` **falla** con `SND_MEMORY | SND_ASYNC` (`RuntimeError`). Por eso `play_voice_wav()` aplica el filtro DSP y volumen maestro con `numpy` (o fallback stdlib para volumen) vía `process_voice_wav_fx()`, cachea el WAV en `%TEMP%/krosmolens_voice_fx/*.wav` y lo encola en `_VoicePlaybackQueue` (reproducción secuencial priorizada en hilo daemon con `SND_FILENAME | SND_NODEFAULT`); de igual modo `audio.py` cachea los timbres sintetizados en `%TEMP%/krosmolens_chimes/*.wav` con `SND_FILENAME | SND_ASYNC`.

### 4.3. Diálogos Personalizados (`WakfuDialog` en `art.py`)
- Todos los `QDialog` de la app (`builder_ui.py` y `krosmolens.py`) heredan de `WakfuDialog` para evitar la barra nativa de Windows.
- Los widgets hijos deben agregarse a `self.body_layout` (no a `QVBoxLayout(self)`).
- `NoticeDialog` + `_notify()` proporcionan popups de confirmación/aviso con estilo Wakfu que reemplazaron todos los `QMessageBox` nativos.

### 4.4. Theorycraft y Equipador (`wakfu_builder_data.py`, `builder_ui.py`)
- `CATALOG_SCHEMA_VERSION = 3`. La caché vive en `gamedata_cache/wakfu_equip_catalog.json`.
- `BuilderView` persiste los sets en `cfg["builder_builds"]` (`level`, `breed`, `sex`, `slots`, `enchants`, `epic_sub`, `relic_sub`, `aptitudes`).
- `export_build_png()` genera `1160×660` PNG con `render_build_card_png()`, lo copia al portapapeles (`QApplication.clipboard().setPixmap`) y ofrece guardarlo.

### 4.5. Localización de Nombres de Hechizos/Estados/Items (`art.py`)
- Los i18n jars indexan nombres y descripciones en los 4 idiomas para hechizos (`_SPELL_ID_TO_NAME`, `_SPELL_ID_TO_DESC`), estados (`_STATE_ID_TO_NAME`, `_STATE_ID_TO_DESC`), monstruos (`_MONSTER_ID_TO_NAME`) y objetos (`_ITEM_ID_TO_NAME`).
- `spell_display_name()`, `monster_display_name()`, `item_display_name()`, `state_display_name()`, `spell_description()` y `state_description()` resuelven cualquier nombre reportado por el log (en el idioma del cliente del juego) al idioma de la app mediante sus IDs de Wakfu, de modo que Historial, Botín, Bestiario, Combate, Estados, Píldoras, Narrador, Theorycraft y tarjetas PNG muestran nombres y descripciones traducidos mientras las stats y claves guardadas conservan el texto crudo del log.
- Los nombres de hechizos duplicados entre clases (ej. "Céfiro" de Cuerbax y Belie) se desambiguan con `_SPELL_NAME_TO_DESC_CANDIDATES` (todos los pares nombre → `(id, desc)` por idioma) más `_SPELL_BREED_SID_PREF` (raza → IDs de hechizo preferidos); `spell_description(..., breed_id=...)` elige la variante según `FightStats.local_player_breed_id()`.
- `_SpellTipPopup` (tarjeta compartida sin bordes con fondo redondeado pintado manualmente) aparece al pasar el mouse sobre `_SpellTipRow` en la tabla de hechizos; se ajusta a la pantalla que contiene el ancla vía `QApplication.screenAt`, así nunca salta al monitor principal.
- Diagnóstico de crashes: `main()` activa `faulthandler` + un `excepthook` que escribe en `krosmolens_crash.log` junto al exe para crashes nativos de Qt.

### 4.6. Récords, Splits y Bestiario (`SplitsView` en `krosmolens.py`)
- Dos sub-modos con `btn_mode_records`/`btn_mode_bestiary`: **Récords** (PBs automáticos de combates + splits manuales de mazmorra) y **Bestiario** (códice personal de monstruos con búsqueda).
- La lista de récords se divide en `MAZMORRAS` (icono de mazmorra, `kind="dungeon"`, tooltip con splits por sala) y `COMBATES SUELTOS` (retrato de monstruo, `kind="fight"`), con tope de 15/25 entradas.
- `_save_dungeon_split` abre `RunNameDialog` (prompt `QLineEdit` con estilo Wakfu precargado con enemigos o `#protector`) para que cada run guardada tenga nombre manual; cancelar no guarda nada.
- El bestiario se renderiza como **carrusel coverflow animado de 3 tarjetas** (`_BestiaryCarouselWidget`): una tarjeta central `_BestiaryHeroCard` (ilustración enmarcada de 128 px, combates, V/D, mejor golpe, daño infligido/recibido, bajas, primera→última vez, badge PB y `_bestiary_drops_row` con top 8 drops) flanqueada por vecinas interactivas atenuadas/desenfocadas `_BestiaryPeekCard` (ocultas automáticamente en anchos estrechos), indicador de puntos `_BestiaryDotBar` y animaciones de deslizamiento `_BestiaryTransitionOverlay`. Soporta botones `◀`/`▶`, clic en tarjetas laterales, rueda del mouse y flechas Izquierda/Derecha (`_best_nav`, con wrap-around); el buscador filtra y resetea al índice 0.
- Los datos del bestiario vienen de `WakfuState.bestiary_summary("all")` sobre `fight_history` (con scope por personaje); `FightStats` serializa los nuevos dicts de daño por enemigo en `history.json` (`fight_to_dict`/`fight_from_dict`), así los registros antiguos simplemente muestran menos stats.
- Las exportaciones JSON/CSV del historial viven como botones dentro de `HistoryView` (se quitaron del menú de acciones, junto al botón de tarjeta PNG que permanece en el encabezado del combate).

### 4.7. Cabina del Dashboard y Separación En Vivo vs Post-Combate (`dashboard.py`, `krosmolens.py`)
- **Marco superior simplificado y Carril Izquierdo de Héroe:** Cinta de telemetría compacta de `36 px` (sin recuadro interior) y barra del anunciador de `28 px` liberan espacio vertical. Debajo del retrato del personaje, una píldora compacta de `XP/h` sin truncar (detalle completo en tooltip) se ubica sobre `rail_tactical_card`, un cajón unificado `[Estados | Grupo]` con `QStackedWidget`, contadores en vivo y señal de alerta de aliado.
- **Pestaña de Combate En Vivo vs Post-Combate (`FightDetailView`):** En modo cabina horizontal (`show_session_compare=True`), una barra de modo `[ ● En vivo | Resumen ]` controla `_view_stack`, cambiando automáticamente a **En vivo** al iniciar un combate y regresando a **Resumen** al finalizar (con cambio manual en cualquier momento):
  - **`● En vivo` (`_LiveTacticalStage`):** Diseñada para vistazos en segunda pantalla durante el combate — banner de pulso en vivo (estado, cronómetro, delta PB en vivo contra `records`, daño/DPS en vivo, fichas de enemigos con daño y K.O.), 4 tarjetas grandes del turno actual + hechizos lanzados **solo en este turno** + franja de control en vivo, y columna derecha con estado táctico del Grupo en vivo (`⚠`/`K.O.`) y feed de Daño Entrante Reciente (últimos 3 golpes).
  - **`Resumen` (Post-Combate):** Encabezado unificado (resultado, duración/turnos, `Guardar PNG`, fichas de enemigos, barra elemental proporcional `_ElementBarWidget`, 3 KPIs), columna izquierda (tabla completa de hechizos, tira de supervivencia/XP en 1 línea, banner de control) y columna derecha con Inspector en pestañas (`Turnos` | `Autopsia y Detalles` | `Recompensas`).
- **Retirada Ankama y Contacto Directo:** `get_official_legal_urls()` expone `ankama_takedown` (plantilla de issue en GitHub) y `ankama_takedown_email` (`mailto:vladimirkolven@gmail.com`), visibles en `LegalNoticeDialog`, el pie del Dashboard y `HubWindow`.

---

## 5. Comandos de Verificación y Compilación

### Ejecutar tests (modo headless/offscreen en PowerShell)
```powershell
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QPA_FONTDIR="C:\Windows\Fonts"
$env:PYTHONPATH="."
python test_krosmolens.py
```

### Verificar paridad i18n (4 idiomas)
```powershell
python -c "import i18n; print({k: len(v) for k, v in i18n._TRANSLATIONS.items()})"
```

### Compilar `dist/KrosmoLens.exe` (PyInstaller)
> Asegúrate de que `KrosmoLens.exe` no esté en ejecución antes de compilar.
```powershell
python -m PyInstaller KrosmoLens.spec --noconfirm
```

El spec empaqueta `voices/` vía `datas` para que las voces del narrador vayan dentro del exe; `narrator.py` resuelve primero `voices/` del usuario y luego `sys._MEIPASS`.
