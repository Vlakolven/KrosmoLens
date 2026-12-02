# Aviso Legal y Condiciones de Uso — KrosmoLens

**Idioma:** [English](LEGAL.md) · [Español](LEGAL.es.md) · [Français](LEGAL.fr.md) · [Português](LEGAL.pt.md)

**KrosmoLens** es una herramienta comunitaria externa, gratuita y de código abierto diseñada exclusivamente como compañero pasivo de análisis de combates y telemetría de sesión para **Wakfu**.

---

## 1. No afiliación y Propiedad Intelectual de Ankama

- **Wakfu**, **Dofus**, el universo **Krosmoz** y todos sus iconos, ilustraciones de personajes, retratos de monstruos, emblemas de clase, texturas de interfaz, nombres de hechizos, banderas y recursos gráficos son propiedad exclusiva de **Ankama Games**.
- **KrosmoLens** no está afiliado, patrocinado, respaldado ni aprobado oficialmente por **Ankama Games**.
- KrosmoLens **no redistribuye** archivos ni recursos gráficos de Ankama: cualquier recurso visual mostrado dentro del programa se carga únicamente en modo de solo lectura desde la instalación local de Wakfu del propio usuario.

## 2. Arquitectura 100% Pasiva y Respeto a las CGU

KrosmoLens ha sido diseñado respetando estrictamente las reglas de integridad del cliente:

- **Solo lectura de archivos de registro locales (`wakfu.log`)**: analiza texto público que el cliente oficial escribe de forma estándar en el equipo del jugador.
- **Cero modificación de archivos del juego**: jamás edita, parchea, sustituye ni reempaqueta archivos del cliente ni del audio de Wakfu.
- **Cero lectura de memoria / cero inyección / cero paquetes de red**: no lee memoria RAM del proceso de Wakfu, no inyecta DLLs ni hooks gráficos (DirectX/OpenGL) y no intercepta ni modifica tráfico de red.
- **Cero automatización (anti-bot)**: no envía entradas de teclado/ratón al juego ni automatiza acciones de combate, movimiento o comercio.
- **Sin suplantación del HUD oficial**: no muestra estadísticas internas en tiempo real como PdV, PA, PM, PW o armadura actual ni reemplaza ventanas del cliente oficial.

## 3. Privacidad y Datos Locales

- KrosmoLens funciona **100% en local**: no envía telemetría, estadísticas, logs, nombres de personaje ni datos personales a servidores externos.
- Toda configuración (`config.json`) e historial de combates (`history.json`) permanecen exclusivamente en la carpeta local del usuario y pueden eliminarse en cualquier momento desde el propio programa.

## 4. Descargo de Responsabilidad ("Tal Cual")

- KrosmoLens se ofrece **"tal cual" (*as-is*)**, sin garantías de ningún tipo.
- El uso de cualquier herramienta externa de terceros recae bajo la responsabilidad exclusiva del usuario conforme a las Condiciones Generales de Uso (CGU) vigentes de Ankama. Si Ankama solicita cambios o desaprueba alguna función, el usuario debe respetar en todo momento las directrices oficiales de Ankama.

## 5. Enlaces Oficiales de Ankama y Wakfu

- **Condiciones Generales de Uso (CGU) — Wakfu**:
  - English: https://www.wakfu.com/en/cgu
  - Español: https://www.wakfu.com/es/cgu
  - Français: https://www.wakfu.com/fr/cgu
  - Português: https://www.wakfu.com/pt/cgu
- **Condiciones Generales de Uso (CGU) — Ankama**:
  - English: https://www.ankama.com/en/tou
  - Español: https://www.ankama.com/es/cgu
  - Français: https://www.ankama.com/fr/cgu
- **Aviso Legal / Mentions Légales — Wakfu**:
  - English: https://www.wakfu.com/en/legal
  - Español: https://www.wakfu.com/es/mentions-legales
  - Français: https://www.wakfu.com/fr/mentions-legales
- **Política de Privacidad — Ankama**:
  - https://account.ankama.com/en/privacy-policy

## 6. Datos Comunitarios Abiertos (Licencia MIT)

- El catálogo de objetos del Equipador proviene del CDN oficial público de Ankama (`wakfu.cdn.ankama.com/gamedata`).
- Las descripciones localizadas de estados de sublimación se obtienen de los archivos de datos abiertos de **WakForge** (https://github.com/Tmktahu/WakForge), distribuidos bajo **Licencia MIT**.
