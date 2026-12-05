<p align="center">
  <img src="docs/screenshots/krosmolens-logo.png" alt="KrosmoLens" width="760"/>
</p>

# KrosmoLens

**Idioma:** [English](README.md) · [Español](README.es.md) · [Français](README.fr.md) · [Português](README.pt.md)

**KrosmoLens** (*Krosmoz + Lens*) es un compañero pasivo de análisis de combates y telemetría de sesión para **Wakfu**, diseñado para ofrecer métricas claras en tiempo real sin interferir con el cliente oficial ni suplantar elementos de su interfaz.

## Capturas de pantalla

> Las capturas oficiales se irán añadiendo en `docs/screenshots/`. Mientras tanto, esta es la idea general de la app:

| Vista | Qué muestra |
|---|---|
| ![Dashboard](docs/screenshots/Dashboard.png) | Centro de mando: combate en vivo, sesión, botín, historial y panel táctico de grupo |
| ![Píldoras HUD](docs/screenshots/Pills%20HUD.png) | Tarjetas flotantes en las 4 esquinas de pantalla (ranking, botín, estados, paso de turno) |
| ![Theorycraft](docs/screenshots/Theorycraft.png) | Calculadora de daño Wakfu, análisis empírico y comparador de builds |
| ![PNG de combate compartible](docs/screenshots/Shared%20Combat%20PNG.png) | Tarjeta de combate exportable en PNG (Discord, capturas, redes) |
| ![PNG de theorycraft compartible](docs/screenshots/Shared%20Theorycraft%20PNG.png) | Tarjeta comparativa de builds del theorycraft exportable en PNG |

## Arquitectura 100% Pasiva

- **Lectura pasiva del log estándar**: solo lee líneas nuevas de `wakfu.log` (y consulta archivos locales `.jar`/`bdata` de Wakfu en modo solo-lectura para iconos, descripciones y rarezas).
- **Cero lectura de memoria / cero inyección**: no lee memoria RAM del proceso Wakfu, no inyecta DLLs ni hooks, ni intercepta paquetes de red.
- **Cero automatización**: no envía entradas al juego ni ejecuta acciones en tu nombre.
- **Sin suplantación del HUD nativo**: no muestra vida, PA, PM, PW ni armadura actual en tiempo real ni reemplaza ventanas del cliente oficial.
- **100% local**: no envía telemetría ni datos a ningún servidor. Todo queda en `config.json` e `history.json` en tu equipo.

## Funciones principales

- **Combate en vivo y autopsia**: daño total, DPS, desglose por elemento (incluidos sub-elementos de Luz), tabla de hechizos con descripción oficial e iconos del juego, vista turno a turno con línea temporal interactiva y autopsia del daño recibido.
- **Panel táctico de grupo**: estado de cada aliado (vivo/K.O., estados activos, daño recibido, curación recibida, armadura) con consejos automáticos de tanque, soporte y DPS — siempre visible en el riel lateral sin cambiar de pestaña.
- **Píldoras HUD flotantes**: tarjetas en cualquiera de las 4 esquinas de pantalla con ranking de daño, botín con rareza oficial, estados críticos y aviso de paso de turno. Canales activables por separado, posición espejo automática, modo "solo mi daño" para streams.
- **Narrador de combates**: avisos por voz y subtítulos de eventos (primer sangre, multikill, críticas, K.O., victoria/derrota, PB), con switch "solo mi narración" y anti-spam.
- **Botín y rarezas**: drops agrupados con iconos oficiales y rareza real consultada en los datos estáticos del juego, filtro por rareza mínima y meta de farmeo con ETA de XP.
- **Historial persistente**: combates completados guardados entre sesiones por personaje, con borrado por rango de fechas o completo.
- **Multi-personaje y Sesión Global**: cambio automático de PJ, estadísticas aisladas por personaje y totales de cuenta (Kamas, drops, retos, bestiario personal).
- **Theorycraft**: calculadora de daño con la fórmula oficial de Wakfu, análisis empírico de tus combates reales, comparador de builds y etiquetas personalizadas.
- **4 idiomas completos (ES / EN / FR / PT)**: interfaz traducida en vivo y parseo de logs del cliente en los 4 idiomas.
- **Emblema Dofus personalizable**: los 6 Dofus Primordiales para el botón flotante, la barra de tareas y el acceso directo de Windows.
- **Tutorial guiado**: recorrido de 12 pasos que explica cada pestaña y función la primera vez.

## Cómo abrir KrosmoLens

### Opción A — Sin `.exe` (desde código fuente con Python)

Requisitos: Python 3.10+ (`pip install -r requirements.txt`).

- **Doble clic sin consola**: abre `KrosmoLens.pyw` o ejecuta `Start_KrosmoLens.bat`.
- **Desde terminal**:

```powershell
pip install -r requirements.txt
python krosmolens.py            # Inicia en Modo Overlay / HUB
python krosmolens.py --window   # Abre directo en Modo Centro de Mando (2ª pantalla)
```

### Opción B — Ejecutable Windows (`.exe`)

Descarga `KrosmoLens.exe` desde [Releases](../../releases) (no requiere Python instalado).

Para compilarlo tú mismo:

```powershell
pip install -r requirements.txt
pip install pyinstaller
python -m PyInstaller KrosmoLens.spec --noconfirm
```

### Pruebas automatizadas

```powershell
python test_krosmolens.py
```

## Estructura del proyecto

| Archivo | Rol |
|---|---|
| `krosmolens.py` | Ventana principal, overlay, píldoras HUD, todos los módulos de UI |
| `parser.py` | Parser de `wakfu.log`: combates, turnos, daño, estados, drops |
| `dashboard.py` | Centro de mando (ventana completa / 2ª pantalla) |
| `art.py` | Iconos, retratos y textos oficiales leídos de los jars de Wakfu |
| `theorycraft.py` | Calculadora de daño y análisis empírico |
| `narrator.py` / `audio.py` | Narrador por voz/subtítulos y avisos sonoros |
| `i18n.py` | Traducciones de la interfaz (ES/EN/FR/PT) |
| `builder_ui.py` + `wakfu_builder_data.py` | Equipador de builds |
| `test_krosmolens.py` | Suite de tests |

## Aviso Legal

**Wakfu**, **Dofus**, el universo **Krosmoz** y todos sus iconos, ilustraciones, banderas, emblemas de clase, retratos y recursos gráficos son propiedad exclusiva de **Ankama Games**. KrosmoLens es una herramienta comunitaria externa, gratuita y de código abierto, **sin afiliación oficial** a Ankama.

KrosmoLens es **100% pasivo y de solo lectura**: no lee memoria del juego, no inyecta código, no modifica archivos del cliente, no automatiza entradas y no envía datos a ningún servidor. Los recursos gráficos del juego se leen únicamente desde la instalación local de Wakfu del propio usuario, en modo lectura, sin redistribuirlos.

El uso de herramientas externas recae bajo la responsabilidad del usuario conforme a las [CGU de Wakfu](https://www.wakfu.com/es/cgu) y [de Ankama](https://www.ankama.com/es/cgu) vigentes. Si Ankama solicita cambios o desaprueba alguna función, el usuario debe respetar siempre las directrices oficiales.

> [!IMPORTANT]
> **Si vas a hacer un fork o modificar el proyecto con agentes de IA:** asegúrate de que el agente respete estrictamente las [CGU de Wakfu](https://www.wakfu.com/es/cgu) y las [CGU de Ankama](https://www.ankama.com/es/cgu). **No** permitas que una IA añada lectura de memoria RAM, inyección de DLLs/hooks gráficos, inspección de paquetes de red, modificación de archivos del cliente, automatización de entradas/macros, redistribución de recursos de Ankama ni suplantación del HUD nativo de Wakfu. Indica al agente que lea primero [ARCHITECTURE.es.md](ARCHITECTURE.es.md) y [LEGAL.md](LEGAL.md) para que toda función nueva siga siendo 100% pasiva y basada en logs.

Consulta el aviso legal completo en [LEGAL.md](LEGAL.md).

---

*Hecho con ❤️ para la comunidad de Wakfu.*
