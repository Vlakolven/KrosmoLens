<p align="center">
  <img src="docs/screenshots/krosmolens-logo.png" alt="KrosmoLens" width="760"/>
</p>

# KrosmoLens

**Idioma:** [English](README.md) · [Español](README.es.md) · [Français](README.fr.md) · [Português](README.pt.md)

**KrosmoLens** (*Krosmoz + Lens*) é um companheiro passivo de análise de combates e telemetria de sessão para **Wakfu**, projetado para oferecer métricas claras em tempo real sem interferir no cliente oficial nem suplantar elementos de sua interface.

## Capturas de tela

> As capturas oficiais serão adicionadas em `docs/screenshots/`. Por enquanto, esta é a ideia geral do app:

| Visão | O que mostra |
|---|---|
| ![Dashboard](docs/screenshots/Dashboard.png) | Centro de comando: combate ao vivo, sessão, saque, histórico e painel tático do grupo |
| ![Pílulas HUD](docs/screenshots/Pills%20HUD.png) | Cartões flutuantes nos 4 cantos da tela (ranking, saque, estados, vez passada) |
| ![Theorycraft](docs/screenshots/Theorycraft.png) | Calculadora de dano Wakfu, análise empírica e comparador de builds |
| ![PNG de combate compartilhável](docs/screenshots/Shared%20Combat%20PNG.png) | Cartão de combate exportável em PNG (Discord, capturas, redes) |
| ![PNG de theorycraft compartilhável](docs/screenshots/Shared%20Theorycraft%20PNG.png) | Cartão comparativo de builds do theorycraft exportável em PNG |

## Arquitetura 100% Passiva

- **Leitura passiva do log padrão**: lê apenas novas linhas de `wakfu.log` (e consulta arquivos locais `.jar`/`bdata` do Wakfu em modo somente leitura para ícones, descrições e raridades).
- **Zero leitura de memória / zero injeção**: nunca lê a RAM do processo Wakfu, não injeta DLLs nem hooks, nem intercepta pacotes de rede.
- **Zero automação**: não envia entradas ao jogo nem executa ações em seu nome.
- **Sem suplantação do HUD nativo**: não exibe vida, PA, PM, PW nem armadura atual em tempo real nem substitui janelas do cliente oficial.
- **100% local**: não envia telemetria nem dados a nenhum servidor. Tudo fica em `config.json` e `history.json` na sua máquina.

## Funcionalidades principais

- **Combate ao vivo e autópsia**: dano total, DPS, detalhamento por elemento (incluindo sub-elementos de Luz), tabela de feitiços com descrição oficial e ícones do jogo, visão turno a turno com linha do tempo interativa e autópsia do dano recebido.
- **Painel tático do grupo**: estado de cada aliado (vivo/K.O., estados ativos, dano recebido, cura recebida, armadura) com dicas automáticas de tanque, suporte e DPS — sempre visível no trilho lateral sem trocar de aba.
- **Pílulas HUD flutuantes**: cartões em qualquer um dos 4 cantos da tela com ranking de dano, saque com raridade oficial, estados críticos e aviso de vez passada. Canais ativáveis individualmente, posição espelhada automática, modo "só meu dano" para streams.
- **Narrador de combates**: avisos por voz e legendas de eventos (primeiro sangue, multikill, críticos, K.O., vitória/derrota, PB), com opção "só minha narração" e anti-spam.
- **Saque e raridades**: drops agrupados com ícones oficiais e raridade real consultada nos dados estáticos do jogo, filtro por raridade mínima e meta de farm com ETA de XP.
- **Histórico persistente**: combates concluídos salvos entre sessões por personagem, com limpeza por intervalo de datas ou total.
- **Multi-personagem e Sessão Global**: troca automática de PJ, estatísticas isoladas por personagem e totais de conta (Kamas, drops, desafios, bestiário pessoal).
- **Theorycraft**: calculadora de dano com a fórmula oficial do Wakfu, análise empírica dos seus combates reais, comparador de builds e etiquetas personalizadas.
- **4 idiomas completos (ES / EN / FR / PT)**: interface traduzida ao vivo e análise de logs do cliente nos 4 idiomas.
- **Emblema Dofus personalizável**: os 6 Dofus Primordiais para o botão flutuante, a barra de tarefas e o atalho do Windows.
- **Tutorial guiado**: percurso de 12 etapas explicando cada aba e funcionalidade na primeira vez.

## Como abrir o KrosmoLens

### Opção A — Sem `.exe` (a partir do código-fonte com Python)

Requisitos: Python 3.10+ (`pip install -r requirements.txt`).

- **Clique duplo sem console**: abra `KrosmoLens.pyw` ou execute `Start_KrosmoLens.bat`.
- **Pelo terminal**:

```powershell
pip install -r requirements.txt
python krosmolens.py            # Inicia no Modo Overlay / HUB
python krosmolens.py --window   # Abre direto no Modo Centro de Comando (2ª tela)
```

### Opção B — Executável Windows (`.exe`)

Baixe `KrosmoLens.exe` em [Releases](../../releases) (não requer Python instalado).

Para compilá-lo você mesmo:

```powershell
pip install -r requirements.txt
pip install pyinstaller
python -m PyInstaller KrosmoLens.spec --noconfirm
```

### Testes automatizados

```powershell
python test_krosmolens.py
```

## Estrutura do projeto

| Arquivo | Papel |
|---|---|
| `krosmolens.py` | Janela principal, overlay, pílulas HUD, todos os módulos de UI |
| `parser.py` | Parser de `wakfu.log`: combates, turnos, dano, estados, drops |
| `dashboard.py` | Centro de comando (janela completa / 2ª tela) |
| `art.py` | Ícones, retratos e textos oficiais lidos dos jars do Wakfu |
| `theorycraft.py` | Calculadora de dano e análise empírica |
| `narrator.py` / `audio.py` | Narrador por voz/legendas e avisos sonoros |
| `i18n.py` | Traduções da interface (ES/EN/FR/PT) |
| `builder_ui.py` + `wakfu_builder_data.py` | Equipador de builds |
| `test_krosmolens.py` | Suíte de testes |

## Aviso Legal

**Wakfu**, **Dofus**, o universo **Krosmoz** e todos os seus ícones, ilustrações, bandeiras, emblemas de classe, retratos e recursos gráficos são propriedade exclusiva da **Ankama Games**. O KrosmoLens é uma ferramenta comunitária externa, gratuita e de código aberto, **sem afiliação oficial** à Ankama.

O KrosmoLens é **100% passivo e somente leitura**: não lê memória do jogo, não injeta código, não modifica arquivos do cliente, não automatiza entradas e não envia dados a nenhum servidor. Os recursos gráficos do jogo são lidos exclusivamente da instalação local do Wakfu do próprio usuário, em modo leitura, sem redistribuição.

O uso de ferramentas externas recai sob a responsabilidade do usuário conforme os [CGU do Wakfu](https://www.wakfu.com/pt/cgu) e [da Ankama](https://www.ankama.com/pt/cgu) vigentes. Se a Ankama solicitar alterações ou desaprovar alguma função, o usuário deve respeitar sempre as diretrizes oficiais.

> [!IMPORTANT]
> **Ao fazer fork ou modificar o projeto com agentes de IA:** garanta que o agente respeite rigorosamente os [CGU do Wakfu](https://www.wakfu.com/pt/cgu) e os [CGU da Ankama](https://www.ankama.com/pt/cgu). **Não** permita que uma IA adicione leitura de memória RAM, injeção de DLLs/hooks gráficos, inspeção de pacotes de rede, modificação de arquivos do cliente, automação de entradas/macros, redistribuição de recursos da Ankama ou simulação do HUD nativo do Wakfu. Peça ao agente que leia primeiro [ARCHITECTURE.pt.md](ARCHITECTURE.pt.md) e [LEGAL.md](LEGAL.md) para manter toda nova função 100% passiva e baseada em logs.

Consulte o aviso legal completo em [LEGAL.md](LEGAL.md).

---

*Feito com ❤️ para a comunidade Wakfu.*
