# KrosmoLens — Arquitetura e Guia Técnico para Agentes de IA

**Idioma:** [English](ARCHITECTURE.md) · [Español](ARCHITECTURE.es.md) · [Français](ARCHITECTURE.fr.md) · [Português](ARCHITECTURE.pt.md)

> **Propósito:** Documento de referência rápida para que qualquer agente de IA novo entenda a arquitetura completa, módulos, fluxos de dados, persistência, testes e compilação de **KrosmoLens** sem ter que ler todo o código-fonte.

---

## 1. Princípios de Design e Limites Legais

- **100% leitura passiva:** o KrosmoLens lê apenas o arquivo de texto público `wakfu.log` (e recursos estáticos somente leitura do cliente local do Wakfu, se presentes, como `gui.jar`, `i18n_*.jar` e `bdata`).
- **Proibido:** leitura de memória RAM, injeção de DLLs/hooks gráficos, inspeção de pacotes de rede, modificação de arquivos do jogo, automação de entradas/macros, redistribuição de recursos da Ankama ou simulação do HUD nativo do Wakfu.
- **Regra obrigatória para forks assistidos por IA:** qualquer agente de IA atuando neste repositório ou em um fork **nunca deve violar os [CGU do Wakfu](https://www.wakfu.com/pt/cgu) nem os [CGU da Ankama](https://www.ankama.com/pt/cgu)**. Mantenha todas as funções estritamente passivas e baseadas em logs, e preserve os canais de remoção/contato da Ankama (`get_official_legal_urls()`: issue GitHub `ankama_takedown` + e-mail direto `ankama_takedown_email` em `LegalNoticeDialog`, rodapé do Dashboard e Hub).
- **Dados externos:**
  - Catálogo de itens, encantos e sublimações: CDN público oficial da Ankama (`https://wakfu.cdn.ankama.com/gamedata/`).
  - Descrições localizadas de sublimações: dados abertos do **WakForge** (licença MIT), em cache localmente em `gamedata_cache/wakfu_equip_catalog.json` (esquema v3).
- **Dados do usuário que nunca devem ser sobrescritos:** `config.json`, `history.json`, `dist/config.json`, `dist/history.json`.

---

## 2. Mapa de Módulos (`*.py`)

| Arquivo | Responsabilidade principal |
| :--- | :--- |
| `krosmolens.py` | Ponto de entrada (`main()`), guarda de instância única (`_SingleInstanceGuard` via `QLocalServer`/`QLocalSocket`), `OverlayWindow` (controlador principal, tailer do `wakfu.log`, ícone na bandeja `QSystemTrayIcon`, verificação manual de atualizações, seletor de pasta Wakfu, onboarding), `DofusOrbWindow`, `WakfuHubWindow`, `SplitsView` (Records e Bestiário com carrossel coverflow animado de 3 cartões `_BestiaryCarouselWidget`), `FightDetailView` (alternância automática `_LiveTacticalStage` vs Resumo Pós-Combate com `_ElementBarWidget`, gráfico nativo `_MiniMetricChart` por turno e Inspetor em abas), `HistoryView` (busca, filtros de resultado/build e comparador `FightCompareDialog` A vs B), `SessionTabView` (com gráfico nativo de tendência DPS), `PartyView` e `StatesView`. Re-exporta `ui_common`, `pills_hud` e `dialogs`. |
| `ui_common.py` | Módulo compartilhado sem ciclos: `APP_VERSION`, `_UpdateCheckWorker` (apenas manual), `DungeonStopwatch`, constantes/formatadores (`ELEM_COLORS`, `fmt_int`, `fmt_compact`, `fmt_duration`), helpers i18n/Qt (`_bind_i18n`, `_retranslate_tree`, `_WakfuShellFrame`, `_WakfuHeaderBar`, `_WakfuAnimatedTabBar`, `_WakfuAnimatedStack`, `_FitWidthScrollArea`), tooltip de feitiços (`_SpellTipPopup`/`_SpellTipRow`), exportador PNG de combate (`render_fight_card_png`, 780×470) e `get_official_legal_urls()` (incl. links de remoção Ankama no GitHub e e-mail). |
| `pills_hud.py` | `PillHudWindow` (cartões flutuantes *click-through*: `_WakfuRankingPillCard`, `_WakfuLootBundleCard`, `_WakfuStatPill`, `_CountdownCardBase`), `NarratorToastWindow` e `NarratorTickerView`. |
| `dialogs.py` | Diálogos modais no estilo Wakfu (`WakfuDialog`): `NoticeDialog` / `_notify()`, `RunSplitDialog`, `ClearHistoryDialog`, `LegalNoticeDialog`, `LanguagePickerDialog` e `DofusPickerDialog`. |
| `dashboard.py` | `DashboardWindow` — cockpit principal 16:9 *frameless* para segundo monitor / janela completa. Contém a barra superior simplificada, faixa de telemetria de `36 px`, barra do anunciador de `28 px`, painel esquerdo do herói (retrato + pílula XP/h sem truncamento + gaveta unificada `[Estados | Grupo]` `rail_tactical_card`), 8 abas (`Combate`, `Personagem e Loot`, `Sessão Global`, `Histórico`, `Grupo e Alertas`, `Records e Notas`, `Theorycraft`, `Modos / Hub` com seletor de pasta Wakfu e botão manual de versão), versão `v{APP_VERSION}` + links legais/remoção no rodapé e `_TutorialOverlay` (modo foco). |
| `parser.py` | `WakfuState`, `FightStats`, `SessionStats`, `PartyMemberStats`, `SpellStats`, `ActiveState`. Faz parse das linhas do `wakfu.log` em ES/EN/FR/PT: combates, turnos, feitiços, dano/cura/armadura por ator (aliados e monstros), críticos, KOs, XP/ETA de nível, loot, kamas, desafios, estados e sussurros/alertas. Inclui guardas de desconexão/entrada no mundo/bootstrap (`awaiting_character`, `_is_disconnect_line`, `suppress_events=True`) para evitar baixas ou áudios fantasma ao conectar/reconectar. `FightStats` também rastreia dano por inimigo (`enemy_damage_dealt`/`enemy_damage_taken`) e `bestiary_summary()` agrega encontros, V/D, melhor tempo, maior golpe, dano, baixas, primeira/última vez e drops por monstro. |
| `narrator.py` | `NarratorEngine` — anunciador plano por marcos (`start_combat`, `first_blood`, `multikill` com janela móvel de 3 baixas `MULTIKILL_WINDOW_S = 15.0`, `damage_leader`, `best_crit`, `best_hit`, `best_heal`, `best_armor`, `ally_ko`, `player_ko`, `challenge_won/lost`, `level_up`, `pb_record`, `placement`, `victory`, `defeat`). Inclui resolução de clips locais (`voices/spells > mobs > elements > events`) com reprodução sequencial de variantes `_01 → _02 → _03`, modo "só minha narração" (`narrator_only_self`), motor DSP em tempo real não destrutivo (`process_voice_wav_fx`, `play_voice_wav`) com 7 presets (`none`, `arena`, `deep`, `bass`, `echo`, `titan`, `radio`), volume mestre e fila priorizada (`_VoicePlaybackQueue`). |
| `theorycraft.py` | `TheorycraftView` (aba 6 do dashboard) com 4 sub-abas: `0=Equipador` (`BuilderView`), `1=Análise Empírica`, `2=Comparador A/B`, `3=Calculadora Wakfu` (fórmula oficial de dano e conversão de rating de resistência `wakfu_res_rating_to_pct`). Importa primitivos de `ui_common` sem ciclos. |
| `wakfu_builder_data.py` | Motor de dados do Equipador (esquema v3): baixa e faz cache do catálogo Ankama + descrições WakForge (`fetch_and_cache_catalog`), `BuilderCatalog`, regras de 14 slots (Relíquia 1/1, Épica 1/1, arma 2M, anéis únicos), 15 encantos ativos + bônus `×2` por slot, 477 sublimações (398 normais com padrão de 3 cores + coringa branco `4`, 32 épicas, 47 relíquias), aptidões por nível (`1..245`), `compute_build_totals()` e códigos compartilháveis validados `KRL1:` (`encode_build_code`/`decode_build_code`). |
| `builder_ui.py` | Interface visual do Equipador (`BuilderView`): manequim de 14 slots, seletor direto de classe (19 classes) e gênero (`♂/♀`), `_ItemPickerDialog`, `_EnchantDialog`, `_AptitudesDialog`, ficha de totais, exportador PNG Discord (`render_build_card_png`, `1160×660` + área de transferência) e copiar/importar código `KRL1:`. |
| `art.py` | Carregador somente leitura de `gui.jar` / `bdata` com detecção automática (Ankama/Zaap/Steam) e seleção manual (`discover_wakfu_contents_dir`, `set_wakfu_dir`), cache de handles `ZipFile` e lista de entradas com fechamento automático após 4 s de inatividade (`close_jar_caches`), pré-aquecimento assíncrono thread-safe (`warmup_game_indices_async`), classe base **`WakfuDialog`** (*frameless*) e índice i18n multi-idioma (`spell_description`, `spell_display_name`, `state_description`, `load_*_qpixmap`). |
| `audio.py` | `DEFAULT_CONFIG`, `load_config` (`copy.deepcopy` + recuperação de JSON corrompido com backup `.corrupt`), `save_config` (escrita atômica `.tmp` + `replace`), `ensure_defaults` e toques sintetizados em cache em `%TEMP%/krosmolens_chimes/` com `SND_FILENAME \| SND_ASYNC` (`play_alert_chime`, `play_state_expire_chime`, `play_vip_loot_chime`). |
| `i18n.py` | Dicionário de traduções em **4 idiomas** (`es`, `en`, `fr`, `pt`) com paridade estrita de chaves (919 chaves). Idioma padrão inicial: `en`. |
| `test_krosmolens.py` | Suíte de **51 testes unitários** (`unittest`) cobrindo parser, multi-idioma, estados, narrador (volume + fila priorizada), toques no Windows, persistência atômica de `config.json`, supressão de áudio fantasma ao reconectar, vozes DSP, pills, carrossel do bestiário, aba de combate Ao vivo vs Resumo, filtros/comparador do histórico, códigos `KRL1:`, gráficos nativos, instância única, cache/aquecimento de `gui.jar`, links legais/remoção, theorycraft, equipador, diálogos `WakfuDialog`, onboarding e exportação PNG. |

---

## 3. Fluxo de Inicialização e Ciclo de Vida

1. `main()` em `krosmolens.py` cria `QApplication`, adquire `_SingleInstanceGuard` (trazendo a instância já aberta para frente se existir), determina `base_dir` (pasta do `.exe` se `sys.frozen`, senão o workspace), instancia `OverlayWindow(base_dir=frozen_base)` (configura `QSystemTrayIcon` e agenda `warmup_game_indices_async` após 50 ms) e chama `win.launch(window_mode=mode_override)`.
2. No modo janela (`--window`, padrão), `open_dashboard(hide_overlay=True)` abre `DashboardWindow`.
3. `QTimer.singleShot(250, win.run_first_launch_onboarding)` executa o onboarding na primeira abertura:
   - Se `not cfg["first_run_language_chosen"]`: abre `LanguagePickerDialog` (idioma inicial `en`), aplica `self.set_language(...)` e salva `first_run_language_chosen = True`.
   - Se `not cfg["tutorial_completed"]`: abre `_TutorialOverlay` sobre `DashboardWindow` (tutorial guiado de 12 passos com foco/spotlight e troca automática de abas).
4. Um `QTimer` periódico em `OverlayWindow` lê novas linhas do `wakfu.log` (`WakfuState.feed_line`), emite eventos de combate para `NarratorEngine` e atualiza `DashboardWindow`, `PillHudWindow` e `NarratorToastWindow`.

---

## 4. Detalhes Chave por Subsistema

### 4.1. Pills Flutuantes (`PillHudWindow` em `pills_hud.py`)
Quatro canais configuráveis em `cfg["pills_metrics"]` (`["states", "farm", "alerts", "turns"]`):
- **`states` (Ranking do Combate):** `_WakfuRankingPillCard` mostra em tempo real o Top 3 de dano acumulado e records de Crítico, Golpe, Cura e Armadura do combate atual, **incluindo aliados e monstros** (`☠`). O badge `T{n}` mostra `round_turn` (rodada inferida dos turnos do jogador local, não o contador por combatente). Com `cfg["pills_ranking_only_self"]` ativo o cartão filtra apenas as stats do próprio jogador (útil para streams). No modo `combat_fixed` fica fixo durante o combate; em `reactive` aparece por 12 s quando o ranking muda.
- **`turns` (Passagem de turno):** cartão de 6 s ao fechar cada turno ("N segundos devolvidos") com o nome de quem passou turno, a rodada do jogador e badge `T{n}`.
- **`farm` (Loot + XP/ETA):** `_WakfuLootBundleCard` agrupa drops por raridade, kamas, splits PB e barra de progresso XP com estimativa de combates/minutos restantes (`WakfuState.level_up_eta()`).
- **`alerts` (Sussurros e Chat):** cartões de mensagens privadas e palavras-chave (limitados a 2 para não expulsar outras pills).
- A posição é configurável via `cfg["pills_position"]` (`left` por padrão, mais `bottom_right`, `top_right`, `bottom_left`); `flip_x` espelha a orientação dos cartões em posições à esquerda.

### 4.2. Vozes, Marcos e Efeitos DSP (`narrator.py`, `parser.py`)
- `NarratorEngine.resolve_voice_clip()` busca primeiro em `voices/` do usuário e depois dentro do exe (`sys._MEIPASS/voices/`) — as gravações do usuário sempre têm prioridade (`voices/spells/`, `voices/mobs/`, `voices/elements/`, `voices/events/`). Variantes múltiplas (`*_01.wav`, `*_02.wav`, `*_03.wav`) são reproduzidas **em ordem sequencial** (com reinício cíclico) em vez de aleatório.
- Os marcos incluem `start_combat` na entrada em combate e uma janela móvel de 3 baixas para `multikill` (`NarratorEngine.MULTIKILL_WINDOW_S = 15.0`).
- **Supressão de áudios fantasma ao conectar/reconectar:** `WakfuState._emit_combat_event` ignora eventos enquanto `bootstrap` ou `awaiting_character` estiver ativo; linhas de desconexão ou entrada no mundo (`_is_disconnect_line`, `_WORLD_ENTER_MARKER`) ativam `awaiting_character = True`, encerram qualquer combate aberto com `suppress_events=True` (sem contar inimigos restantes como baixas) e limpam `combat_events`; `LogTailer.bootstrap` limpa `combat_events` após reconstruir um combate em andamento; `OverlayWindow.tick` sincroniza `narrator.last_event_seq = state.combat_event_seq` ao trocar de personagem.
- O narrador suporta o modo **"só minha narração"** (`narrator_only_self`) que filtra dano/cura/KOs de aliados para que em streams só se anunciem as proezas do jogador local.
- **Importante no Windows:** `winsound.PlaySound` **falha** com `SND_MEMORY | SND_ASYNC` (`RuntimeError`). Por isso `play_voice_wav()` aplica o filtro DSP e volume mestre com `numpy` (ou fallback stdlib para volume) via `process_voice_wav_fx()`, faz cache do WAV em `%TEMP%/krosmolens_voice_fx/*.wav` e enfileira em `_VoicePlaybackQueue` (reprodução sequencial priorizada em thread daemon com `SND_FILENAME | SND_NODEFAULT`); igualmente `audio.py` faz cache dos toques sintetizados em `%TEMP%/krosmolens_chimes/*.wav` com `SND_FILENAME | SND_ASYNC`.

### 4.3. Diálogos Personalizados (`WakfuDialog` em `art.py`)
- Todos os `QDialog` do app (`builder_ui.py` e `krosmolens.py`) herdam de `WakfuDialog` para evitar a barra nativa do Windows.
- Widgets filhos devem ser adicionados a `self.body_layout` (não a `QVBoxLayout(self)`).
- `NoticeDialog` + `_notify()` fornecem popups de confirmação/aviso com estilo Wakfu que substituíram todos os `QMessageBox` nativos.

### 4.4. Theorycraft e Equipador (`wakfu_builder_data.py`, `builder_ui.py`)
- `CATALOG_SCHEMA_VERSION = 3`. O cache fica em `gamedata_cache/wakfu_equip_catalog.json`.
- `BuilderView` persiste os sets em `cfg["builder_builds"]` (`level`, `breed`, `sex`, `slots`, `enchants`, `epic_sub`, `relic_sub`, `aptitudes`).
- `export_build_png()` gera PNG `1160×660` com `render_build_card_png()`, copia para a área de transferência (`QApplication.clipboard().setPixmap`) e oferece salvar.

### 4.5. Localização de Nomes de Feitiços/Estados/Itens (`art.py`)
- Os i18n jars indexam nomes e descrições nos 4 idiomas para feitiços (`_SPELL_ID_TO_NAME`, `_SPELL_ID_TO_DESC`), estados (`_STATE_ID_TO_NAME`, `_STATE_ID_TO_DESC`), monstros (`_MONSTER_ID_TO_NAME`) e itens (`_ITEM_ID_TO_NAME`).
- `spell_display_name()`, `monster_display_name()`, `item_display_name()`, `state_display_name()`, `spell_description()` e `state_description()` resolvem nomes vindos do log (sempre no idioma do cliente do jogo) para o idioma do app via seus IDs do Wakfu, para que Histórico, Loot, Bestiário, Combate, Estados, Pílulas, Narrador, Theorycraft e cartões PNG exibam nomes e descrições traduzidos mantendo as chaves brutas do log nas stats.
- Nomes de feitiços duplicados entre classes (ex. "Céfiro" de Cuerbax e Belie) são desambiguados por `_SPELL_NAME_TO_DESC_CANDIDATES` (todos os pares nome → `(id, desc)` por idioma) mais `_SPELL_BREED_SID_PREF` (raça → IDs de feitiços preferidos); `spell_description(..., breed_id=...)` escolhe a variante conforme `FightStats.local_player_breed_id()`.
- `_SpellTipPopup` (cartão compartilhado sem borda, fundo arredondado pintado manualmente) aparece ao passar o mouse sobre `_SpellTipRow` na tabela de feitiços; é ajustado à tela que contém a âncora via `QApplication.screenAt`, nunca pula para o monitor principal.
- Diagnóstico de crashes: `main()` ativa `faulthandler` + um `excepthook` que escreve em `krosmolens_crash.log` ao lado do exe para crashes nativos do Qt.

### 4.6. Records, Splits e Bestiário (`SplitsView` em `krosmolens.py`)
- Dois sub-modos via `btn_mode_records`/`btn_mode_bestiary`: **Records** (PBs automáticos de combates + splits manuais de masmorra) e **Bestiário** (códice pessoal de monstros com busca).
- A lista de records é dividida em `MAZMORRAS` (ícone de masmorra, `kind="dungeon"`, tooltip com splits por sala) e `COMBATES`/`COMBATES AVULSOS` (retrato de monstro, `kind="fight"`), com teto de 15/25 entradas.
- `_save_dungeon_split` abre `RunNameDialog` (prompt `QLineEdit` com estilo Wakfu pré-preenchido com inimigos ou `#protector`) para que cada run salva tenha nome manual; cancelar não salva nada.
- O bestiário renderiza como **carrossel coverflow animado de 3 cartões** (`_BestiaryCarouselWidget`): um cartão central `_BestiaryHeroCard` (ilustração emoldurada de 128 px, combates, V/D, melhor golpe, dano causado/recebido, baixas, primeira→última vez, badge PB e `_bestiary_drops_row` com top 8 drops) ladeado por vizinhos interativos esmaecidos/desfocados `_BestiaryPeekCard` (ocultados automaticamente em larguras estreitas), indicador de pontos `_BestiaryDotBar` e animações de deslize `_BestiaryTransitionOverlay`. Suporta botões `◀`/`▶`, clique nos cartões laterais, roda do mouse e setas Esquerda/Direita (`_best_nav`, com wrap-around); a busca filtra e reseta ao índice 0.
- Os dados do bestiário vêm de `WakfuState.bestiary_summary("all")` sobre `fight_history` (escopo por personagem suportado); `FightStats` serializa os novos dicts de dano por inimigo em `history.json` (`fight_to_dict`/`fight_from_dict`), assim registros antigos simplesmente exibem menos stats.
- As exportações JSON/CSV do histórico ficam como botões dentro de `HistoryView` (removidas do menu de ações, junto com o botão de cartão PNG que permanece no cabeçalho do combate).

### 4.7. Cockpit do Dashboard e Separação Ao Vivo vs Pós-Combate (`dashboard.py`, `krosmolens.py`)
- **Topo simplificado e Painel Esquerdo do Herói:** Faixa de telemetria compacta de `36 px` (sem borda interna) e barra do anunciador de `28 px` liberam espaço vertical. Abaixo do retrato do personagem, uma pílula compacta de `XP/h` sem truncamento (detalhes completos no tooltip) fica acima de `rail_tactical_card`, uma gaveta unificada `[Estados | Grupo]` com `QStackedWidget`, contadores ao vivo e indicador de alerta de aliado.
- **Aba de Combate Ao Vivo vs Pós-Combate (`FightDetailView`):** No modo cockpit horizontal (`show_session_compare=True`), uma barra `[ ● Ao vivo | Resumo ]` controla `_view_stack`, alternando automaticamente para **Ao vivo** ao iniciar um combate e voltando para **Resumo** ao terminar (com troca manual a qualquer momento):
  - **`● Ao vivo` (`_LiveTacticalStage`):** Feita para leitura rápida em segunda tela durante o combate — banner de pulso ao vivo (status, cronômetro, delta PB ao vivo contra `records`, dano/DPS, chips de inimigos com dano e K.O.), 4 blocos grandes do turno atual + feitiços lançados **neste turno apenas** + faixa de controle ao vivo, e coluna direita com status tático do Grupo (`⚠`/`K.O.`) e feed de Dano Recebido Recente (últimos 3 golpes).
  - **`Resumo` (Pós-Combate):** Cabeçalho unificado (resultado, duração/turnos, `Salvar PNG`, chips de inimigos, barra elemental proporcional `_ElementBarWidget`, 3 KPIs), coluna esquerda (tabela completa de feitiços, faixa de sobrevivência/XP em 1 linha, banner de controle) e coluna direita com Inspetor em abas (`Turnos` | `Autópsia e Detalhes` | `Recompensas`).
- **Remoção Ankama e Contato Direto:** `get_official_legal_urls()` expõe `ankama_takedown` (modelo de issue no GitHub) e `ankama_takedown_email` (`mailto:vladimirkolven@gmail.com`), visíveis em `LegalNoticeDialog`, rodapé do Dashboard e `HubWindow`.

---

## 5. Comandos de Verificação e Compilação

### Executar testes (modo headless/offscreen no PowerShell)
```powershell
$env:QT_QPA_PLATFORM="offscreen"
$env:QT_QPA_FONTDIR="C:\Windows\Fonts"
$env:PYTHONPATH="."
python test_krosmolens.py
```

### Verificar paridade i18n (4 idiomas)
```powershell
python -c "import i18n; print({k: len(v) for k, v in i18n._TRANSLATIONS.items()})"
```

### Compilar `dist/KrosmoLens.exe` (PyInstaller)
> Certifique-se de que `KrosmoLens.exe` não esteja em execução antes de compilar.
```powershell
python -m PyInstaller KrosmoLens.spec --noconfirm
```

O spec empacota `voices/` via `datas` para que as vozes do narrador vão dentro do exe; `narrator.py` resolve primeiro `voices/` do usuário e depois `sys._MEIPASS`.
