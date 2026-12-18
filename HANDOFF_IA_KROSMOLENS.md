# KrosmoLens — Documento de Handoff, Estándares y Prompts para IA (Base `v1.1.1`)

> **Propósito:** permitir que otra IA (o desarrollador) continúe exactamente donde se dejó KrosmoLens `v1.1.1`, respetando al 100% la arquitectura, legalidad, calidad visual, rendimiento y proceso de verificación ya establecidos.

---

## 1. Ubicación del Proyecto y Reglas Innegociables

- **Repositorio activo:** `c:\Users\manuk\OneDrive\Documentos\X-Ost` (Python 3.13 + PyQt5 + Pillow + OpenCV + NumPy + PyInstaller).
- **Fuera de alcance estricto:** **NO tocar `KrosmoLens-Rust`** (tiene otra interfaz y no se desarrolla en paralelo).
- **Legalidad Wakfu (100% obligatoria):**
  - Solo lectura pasiva de `wakfu.log` / `wakfu_chat.log`, extracción de recursos de los `.jar` locales de Wakfu (`i18n`, iconos) y retratos públicos del CDN oficial de Ankama.
  - **PROHIBIDO** leer memoria del juego, inyectar DLLs, interceptar paquetes de red o automatizar clics/acciones dentro de Wakfu.
- **Filosofía de cambios (mínimo diff completo):**
  - Resolver el problema con el menor código nuevo posible, sin sobre-ingeniería ni dependencias extra.
  - No hacer `git commit`, `git push`, bump de `APP_VERSION` ni publicar releases salvo petición explícita del usuario.
- **Espacio en disco `C:`:** suele haber poco espacio libre (~1 GB). **SIEMPRE borrar `build\KrosmoLens` antes Y después de compilar con PyInstaller.**

---

## 2. Estándares Visuales y Técnicos Obligatorios

### 2.1 Efectos de Bordes y Esquinas (Vectores Qt Puros de Alta Artesanía)
- **SIEMPRE usar vectores Qt puros (`QPainter`)** para efectos perimetrales, laterales y de esquinas:
  - Gradientes multi-parada, capas translúcidas con paralaje, sombreado 3D en cristales/monedas/tuberías, halos atmosféricos y humo volumétrico.
  - **PROHIBIDO** usar PNG rasterizados para texturas de borde (fueron explícitamente rechazados por el usuario).
  - **PROHIBIDO** usar rellenos planos tipo MS Paint o contornos negros gruesos caricaturescos.
  - **CERO cortes duros en gradientes radiales:** cuando se dibuje un `QRadialGradient` elíptico, **escalar el espacio de coordenadas** (`p.scale(1.0, ry / rx)`) y dibujar un círculo de radio `rx` igual al del gradiente, o usar radio circular idéntico, para que se desvanezca al 100% (`alpha = 0`) sin arcos visibles.
  - **Centro del combate 100% despejado:** todos los efectos deben abrazar bordes/esquinas (y el sprite principal en la esquina inferior izquierda, o media máscara lateral en Zobal) sin obstruir el tablero central.
  - **Contraste dual:** debe leerse nítido tanto sobre mapas oscuros (`#12141a`) como claros (`#d6d0c2`).
  - **Rendimiento objetivo:** `< 15 ms/frame` en renderizado Qt offscreen por software (`1280×720`) para garantizar 60 fps fluidos in-game.

### 2.2 Pipeline de Spritesheets Animados (`3×2` o `4×2` → `4×4 = 16 frames` sin parpadeo)
- **Formato de generación en Flow:** `3×2` (6 keyframes) para ciclos directos (dragones, máscaras, Jamajam, Perfórserker, Torreta). **`4×2` (8 keyframes) para ensamblajes mecánicos/transformaciones largas (Cañonero, Esfera de Xelor)**: dos pasos extra evitan saltos bruscos.
- **Horneado desde `4×2`:** dividir en 4 columnas × 2 filas por valles, 1 intermedio `0.5` por par consecutivo (`7 pares × 2 + 1 = 15`) + 1 frame final de hold → **16 frames exactos** (`4×4`, `992×992`), manteniendo `frames=16` en `ClassVfxSpec`.
El usuario genera los spritesheets `3×2` (6 frames en RGBA transparente `1024×576` sobre fondo limpio) en **Flow (Omni Flash 1.2)** usando los prompts que le prepara la IA.
- **Estilo visual de los prompts de Flow (crítico):**
  - Estilo oficial **Ankama / Wakfu Flash-vector in-game**: contornos ultra-finos coloreados del mismo tono más oscuro de cada material, sombreado cel-shaded limpio en 2 tonos, brillos mágicos suaves **sin bordes negros gruesos tipo cómic** (a menos que sea un elemento intencional como zarcillos de Stasis).
  - **Cuadrícula estricta `3 columnas × 2 filas`**, fondo `#FFFFFF` sólido, margen generoso, **un solo ángulo de cámara 3/4 coherente** en los 6 frames (nunca mezclar isométrico arriba con frontal), sin suelo, sin sombras proyectadas ni texto.
  - Si hay varias variantes de una misma clase (como las 5 etapas del Perfórserker), generar primero una variante perfecta y usarla como **Ref 2 (solo guía de poses)** junto a la **Ref 1 (captura in-game de la variante)**.
- **Horneado sin parpadeo (`skins/class_vfx/sheet_<clase>_<variante>.png`):**
  - Usar flujo óptico cel-shaded (`_cel_flow_inbetween` con 2 intermedios `1/3` y `2/3` entre cada par consecutivo de los 6 keyframes → `5×3 + 1 = 16 frames` en cuadrícula `4×4`, `992×992` RGBA, `cell_sz=248`, `pad=8`).
  - **Escala uniforme única** en los 6 frames (calculada sobre el frame más grande) y anclaje por línea base inferior + centro X de la base/pedestal/piernas (para que en ensamblajes mecánicos o transformaciones el suelo/pedestal quede clavado al píxel sin encogerse ni saltar).
  - Verificar que la opacidad media (`alpha`) por frame se mantenga estable (`~223..252`) para eliminar cualquier parpadeo.
  - Referencia de scripts de horneado probados (en el directorio scratch de esta sesión): `bake_all_dragons_flickerfree.py`, `bake_osamodas.py`, `bake_uginak.py`, `bake_anutrof.py`, `bake_steamer.py`. Si se empieza en otra máquina sin acceso a ese scratch, reimplementar `_split_3x2_by_valleys` + `_resize_premul` + `cv2.calcOpticalFlowFarneback` blend premultiplicado (sin crossfade plano que baja el alpha al 50%).

### 2.2.1 Plantilla Maestra de Prompts para Flow (Estilo Ankama / Wakfu Flash-Vector)
```text
2D game VFX sprite sheet in official Wakfu / Ankama Flash-vector in-game art style, strict 4 columns by 2 rows grid (8 equally spaced frames, top row left-to-right then bottom row left-to-right) on a pure solid flat white #FFFFFF background.
ART STYLE (CRITICAL): clean cel-shading with 2-tone shading and crisp specular highlights; ultra-thin colored outlines matching a darker shade of each material (warm dark bronze on brass, deep slate on metal) — NO thick black comic outlines, NO sketchy lines, NO painterly brushwork, NO chibi distortion. ONE locked 3/4 camera angle, identical base footprint and bottom-center anchor in every cell. No grid lines, borders, floor tiles, cast shadows, text, or UI; generous white padding.
```

### 2.2.2 Prompt Mejorado `4×2` — Steamer Cañonero (ensamblaje progresivo, sin saltos)
- **Ref 1:** `ref_canonero_wakfu_soft.png` (máquina sin personaje). **Ref 2:** spritesheet aprobado de la Torreta (solo grosor de línea y sombreado).

```text
2D game VFX sprite sheet in official Wakfu / Ankama Flash-vector in-game art style (match Ref 2's ultra-thin colored outlines and clean cel-shading, NO thick black outlines), strict 4 columns by 2 rows grid (8 sequential frames, top row 1-4 left to right, bottom row 5-8 left to right) on a pure solid flat white #FFFFFF background.

SUBJECT: unmanned Steamer "Gunner / Cañonero" steampunk turret-mech rig from Ref 1 assembling step by step with logical hydraulic/clockwork progression. COMPLETELY UNMANNED — empty leather pilot seat, NO character, NO pilot, NO person anywhere. Burnished gold-brass armor, riveted dark bronze mechanics, brown leather seat, glowing neon magenta-purple Stasis glass bulbs, delicate dark filigree scroll on the muzzle.

STRICT CAMERA & ANCHOR: identical locked 3/4 front-right camera (cannon aiming toward bottom-right), exact same circular brass pedestal position, scale and bottom-center anchor in all 8 frames. Each part unfolds smoothly from the previous frame — nothing teleports in.

FRAMES:
1 (top-left): compact collapsed state — only the bolted circular pedestal with a folded central core and tucked side drum-pods; tiny steam puffs. No seat back, no rear arm, no cannon yet.
2: base locks engage; the two side drum-pods swing outward on brass hinges while seat base and backrest unfold halfway (~50%); small steam puffs at the joints.
3: seat and armrests lock upright (100%), side pods settle with unlit dark-violet lenses; behind the seat the dorsal crane arm unfolds upward (~55%, mid-swing) carrying its folded twin glass chambers.
4: dorsal arm locks upright at full height with twin unlit dark-violet bulbs; the front mounting yoke and folded cannon breech hinge forward from under the seat (~35% deployed, barrel still retracted).
5 (bottom-left): the tapered brass cannon telescopes forward (~75% extended) out of the yoke, showing nested recoil rings and cheek-plates, tiny venting steam; Stasis chambers still dim.
6: assembly COMPLETE (100%) — long cannon locked forward with front scroll guard and muzzle intact; all Stasis bulbs ignite from dim lavender to violet (~40% charge).
7: PEAK STASIS CHARGE — all chambers blaze neon magenta-purple, magenta-pink energy arcs flow from the rear bulbs along the barrel toward the muzzle, slight mechanical brace.
8 (bottom-right): ARMED BATTLE-IDLE — same footprint, all chambers glowing steadily with a soft pink shimmer and a curl of steam off the barrel tip.

CLEAN OUTPUT: pure #FFFFFF background, generous margin per frame, no grid lines, borders, floor, cast shadows, text, numbers, or humans.
```

### 2.3 Disparo Estricto y Verificación `i18n` Oficial de Wakfu
- **NUNCA adivinar nombres de hechizos o estados en ES/EN/FR/PT.** Consultar SIEMPRE los `.jar` locales de Wakfu en `%LOCALAPPDATA%\Ankama\Wakfu\contents\i18n\i18n_{es,en,fr,pt}.jar` (`texts_<lang>.properties`: `content.3.<id>` = hechizos, `content.8.<id>` = estados, `content.4.<id>` / `content.9.<id>` = descripciones).
- **CERO spam:** los efectos de clase solo deben dispararse con las pasivas, transformaciones, invocaciones o hechizos emblemáticos dedicados de cada clase — **nunca** con golpes básicos, armadura genérica, críticos aleatorios ni KOs (salvo que una clase tenga mecánica explícita de ejecución/KO).
- Usar `_fold_text()` (minúsculas sin tildes) y regex con límites de palabra (`\b`) o exclusiones cuando existan colisiones (ejemplo: `Sacrificio` excluyendo `Sacrificio Muñequero` / `Sacrificio animal`; `Torre` en PT con `^torre$`).

---

## 3. Estado Actual (`v1.1.1`) — 7 de 19 Clases Completadas (`22` Spritesheets)

| # | Clase | `breed_id` | Spec keys en `class_vfx.py` | Spritesheets (`skins/class_vfx/`) | Disparadores estrictos | Efecto vectorial complementario |
|---|---|---|---|---|---|---|
| 1 | **Belíade** | `20` | `beliade_aguabrial`, `beliade_aerafal`, `beliade_ignemikhal`, `beliade_terrakourial`, `beliade_dardondakal`, `beliade_grougalorasalar` | 6 sheets (`18/18/18/21/16/16` f) | Solo al activarse la Belaura: hechizo **`Aurora`** o **`turn_end` local** si quedó pendiente sin usar `Aurora` | Auras elementales laterales que emergen y se retraen horizontalmente (agua, viento, fuego, rocas, luz blanca-azul, miasma oscuro-púrpura) |
| 2 | **Sacrógrito** | `11` | `sacro_corazon_sanguineo`, `sacro_martir`, `sacro_sacrificio` | 2 sheets (`16` f c/u) + 1 vectorial puro (`0` f) | `Corazón Sanguíneo`, `Mártir`, `Sacrificio` (4 idiomas, con exclusiones) | Oleaje de sangre perimetral + choque en esquina sup-der; cristales de roca 3D con grietas esmeralda y sangre verde goteando; laterales blancos iluminados con gotas de sangre rubí |
| 3 | **Osamodas** | `2` | `osamodas_dragon_m`, `osamodas_dragon_f`, `osamodas_jamajam` | 3 sheets (`16` f c/u) | `Simbiosis` / `Forma Dracónica` (auto ♂/♀ según sexo) e invocación / `Jamajam` | Inspirado en el Templo Osamodas: columnas petróleo-oro + rayos cian + alas translúcidas y ojos de dragón verticales en esquinas sup + cola flecha inf-der; altar de invocación inferior + 5 huellas talladas en flanco der |
| 4 | **Zobal** | `14` | `zobal_saikopat`, `zobal_eskerdikat`, `zobal_classic` | 3 sheets (`16` f c/u) | `Máscara Sáikopat`, `Máscara Eskérdikat`, `Máscara Zobal` (4 idiomas) | Cut-ins de media máscara emergiendo desde los bordes laterales |
| 5 | **Uginak** | `15` | `uginak_were` | 1 sheet (`16` f) | `Uginikántropo` / `Forma Bestial Eterna` / hechizo exacto `Rabia` (cero spam por acumulaciones `Rabia (+X Niv.)`) | Aura perimetral de llamas de rabia en los 4 bordes + 3 zarpazos llameantes en esquinas |
| 6 | **Anutrof** | `3` | `anutrof_drhell_1` .. `anutrof_drhell_5` | 5 sheets (`16` f c/u, etapas I–V) | `Perfórserker` / `Drhellzerker` / `Phorzerker` / `Phorserker` / `Perforzerker` | Cascada de 16 monedas **Kama 3D** vectoriales (canto estriado + emblema `K` cruzada) cayendo de esquinas superiores a inferiores con rayos dorados y chispas |
| 7 | **Steamer** | `16` | `steamer_steamerator`, `steamer_torreta`, `steamer_canonero` | 2 sheets (`16` f c/u) + 1 vectorial puro (`0` f) | `Steamerator`, `Torreta` (hechizo/estado/invocación), `Cañonero` (4 idiomas) | Tubos steampunk dorados con negro y cristal transparente con Stasis fluyendo en laterales; humo volumétrico de Stasis en 3 capas reuniéndose de esquina a esquina inferior hacia la máquina |

**Otros sistemas ya completos en `v1.1.1`:**
- **Detección automática de Héroes + VFX multi-Héroe:** `characterPreferences-*.properties` (solo nombres de archivo), unión al grupo + `Déserialisation des achievements`, líneas de XP propias; estado independiente por Héroe; aliados externos ignorados.
- **Notas y póster acumulados al actualizar** (`collect_accumulated_release_notes`, `WhatsNewDialog(prev_version=...)`).
- Releases publicadas: `v1.1.0` y `v1.1.1`.
- Estilo de diseño **`kxm` (KrosmoLens × Smash)** unificado en toda la app (dashboard, pestañas Modos y Configuración, panel contextual bajo retrato, scrollbar llamativo, barra de XP en zigzag con distinción **Brecha vs Combate normal**, timeline de combate vertical orgánico, píldoras de ranking/botín/chat/deltas y K.O. estilo Smash).
- **Narrador bilingüe (`voices/spanish/` y `voices/english/`)** con selector de voz independiente del idioma de la app, diálogo de confirmación al cambiar idioma si no coincide, y nuevas variantes de audio (`enemykill` x2, `bosskill`, `multikill` 3/4/5 bajas).
- **Bestiario HD** con caché local + CDN público de Ankama y **fix de bombas de Tymador aliado** para que nunca cuenten como enemigos.

---

## 4. Qué Falta por Terminar (Roadmap Priorizado)

### 4.1 Prioridad Alta — Las 12 Clases Jugables Restantes de Wakfu (`7/19` → `19/19`)
*(Nota: `breed_id = 17` es `Disembodied`, no es clase jugable; las 19 clases jugables son `1..16, 18, 19, 20`).*

Antes de diseñar cada clase, **preguntar siempre al usuario** si le gusta la propuesta y verificar los nombres reales en `i18n_{es,en,fr,pt}.jar` + pedirle capturas in-game de referencia cuando hagan falta spritesheets:

| `breed_id` | Clase (ES / EN) | Mecánica / Disparadores sugeridos (verificar en `i18n`!) | Propuesta visual (Spritesheet + Vectores en bordes/esquinas) |
|---|---|---|---|
| `1` | **Feca / Feca** | Glifos / Armadura de la Paz / Inmunidad / Paz Interior | Escudo hexagonal/rúnico Feca vectorial en bordes (azul/dorado brillante) + sprite opcional de Glifo o escudo cristalino desplegándose |
| `4` | **Sram / Sram** | Invisibilidad / Doble / Ejecución (Hemorragia / Estafa) | Sombra violeta-negra y humo espectral cerrándose en esquinas + dagas/trampas vectoriales + sprite opcional del Doble o silueta sombría |
| `5` | **Xelor / Xelor** | Esfera de Xelor (`Dial` / `Cadran`) / Momificación / Tic-Tac | Reloj/engranajes dorados y manecillas vectoriales girando en esquinas + distorsión temporal azul-oro + sprite animado de la Esfera de Xelor armándose |
| `6` | **Zurcarák / Ecaflip** | Tarot de Zurcarák (carta buena vs mala) / Ruleta / Golpe de Suerte | Lluvia de cartas/dados dorados y esmeralda vectoriales desde esquinas + sprite de cartas del Tarot girando/revelándose |
| `7` | **Aniripsa / Eniripsa** | Contra Natura (Ángel vs Sombra) / Invocación Conejo (`Coney`) | Alas etéreas cian-rosa (curación) vs aura púrpura-oscura (Contra Natura) en laterales + sprite del Conejo o transición de alas |
| `8` | **Yopuka / Iop** | Ira de Yopuka / Potencia / Preparación / Postura defensiva | Onda de choque sísmica roja-naranja + grietas incandescentes en bordes + destello cruzado de espada/puño estilo anime |
| `9` | **Ocra / Cra** | Balizas (Destrucción/Alineación/Viento) / Precisión / Flecha Destructora | Retícula de arquero / estelas de flechas luminosas cruzando bordes superiores→inferiores + sprite de Baliza desplegándose |
| `10` | **Sadida / Sadida** | Invocación de Muñecas (Bloqueadora, Loca, Sacrificada, Hinchable) / Árbol | Enredaderas, hojas y esporas esmeralda creciendo por los bordes + sprites de Muñecas brotando de semilla |
| `12` | **Pandawa / Pandawa** | Tonel / Achispado / Emborrachado / Imbibido | Salpicaduras y burbujas ámbar/leche de bambú + hojas de bambú en esquinas + sprite del Tonel rebotando |
| `13` | **Tymador / Rogue** | Muro de Bombas / Detonación / Polvorín / Bombas (Fuego/Aire/Tierra) | Chispas de mecha recorriendo bordes + explosión vectorial con humo pirotécnico + sprites de Bombas armándose/detonando |
| `18` | **Selotrop / Eliotrope** | Portales / Exaltación vs Serenidad | Dos portales Wakfu cian luminosos abriéndose en esquinas opuestas con arcos de Wakfu conectando los bordes |
| `19` | **Hipermago / Huppermage** | Corazón de Luz (`Heart of Light`) / Cuadramental / Brisa Cuadramental | Prisma tetracromático (fuego/agua/tierra/aire) convergiendo en luz blanca-dorada por los 4 bordes + runas cuadramentales |

### 4.2 Mejoras Opcionales / Pulido Post-`v1.1.1`
0. **Re-hornear Steamer Cañonero desde el nuevo spritesheet `4×2`** cuando el usuario lo genere en Flow (prompt en §2.2.2); reemplazar `skins/class_vfx/sheet_steamer_canonero.png` manteniendo 16 frames.
1. **Pruebas en vivo dentro de Wakfu** para las clases recién añadidas (Anutrof, Steamer, Belíade regla estricta de Belaura, Osamodas Templo, Uginak, Zobal, Sacrógrito) para validar tiempos y coincidencia exacta de logs en combates reales.
2. **Selector opcional de etapa fija para Anutrof Perfórserker** (actualmente si el log no trae nivel > 1, alterna entre las 5 etapas empezando por la Etapa V dorada; si el usuario quiere fijar una etapa específica para su personaje, añadir un combo pequeño por perfil solo si lo pide).
3. **Verificación de paridad completa de voces en inglés** (`voices/english/`) frente a `voices/spanish/` para asegurar que todos los eventos de `narrator.py` tienen su `.wav` en ambos idiomas.
4. **Publicación de `v1.1.0` en GitHub:** cuando el usuario dé el visto bueno, revisar `git status`, limpiar cualquier archivo temporal/handoff que no quiera versionar, hacer `git commit`, tag `v1.1.0`, `git push` y crear la GitHub Release adjuntando `dist/KrosmoLens.exe` y `KrosmoLens_v1.1.0_Release.png`.

---

## 5. Checklist Exacto para Implementar Cada Nueva Clase (Paso a Paso)

1. **Consultar `i18n` real de Wakfu** (ES/EN/FR/PT) para los hechizos (`content.3.*`) y estados (`content.8.*`) de la clase. Verificar que no haya falsos positivos con hechizos de monstruos u otras clases.
2. **Definir los efectos con el usuario:** si necesita spritesheet, redactar el prompt para Flow (`3×2` ciclos directos o `4×2` ensamblajes/transformaciones complejas, estilo Flash-vector Wakfu sin bordes negros gruesos, fondo `#FFFFFF`, cámara fija 3/4) indicando las capturas de referencia.
3. **Hornear los spritesheets recibidos (`3×2`=6 keyframes o `4×2`=8 keyframes, ver §2.2)** a `skins/class_vfx/sheet_<clase>_<variante>.png` (`4×4 = 16 frames`, `992×992` RGBA, escala uniforme, pedestal/pies fijos, flujo óptico `_cel_flow_inbetween`). Inspeccionar visualmente el preview del spritesheet horneado.
4. **Registrar la clase en `class_vfx.py`:**
   - Añadir cada `ClassVfxSpec` a `CLASS_VFX_SPECS` (`CLASS_VFX_ORDER` y `SUPPORTED_VFX_BREEDS` se derivan automáticamente).
   - Añadir tokens/regex y resolver estricto en `infer_breed_from_state_text()`, `resolve_class_state_vfx()` y `resolve_class_action_vfx()`.
   - Añadir el nombre localizado de la clase en `breed_labels` dentro de `preview_choices_for_ui()`.
   - Añadir la rama `elif breed_id == <ID>:` en `trigger_preview()` para ciclar en modo Auto.
   - Implementar `_paint_<clase>_vfx(self, p, spec, w, h)` (vectores puros de alta artesanía + sprite + `_paint_kxm_tag`) y conectarlo en `paintEvent()`.
5. **Conectar en `krosmolens.py`:**
   - Incluir el prefijo `"<clase>_"` en las tuplas de prioridad (`prio = 3`) y cooldown (`1.6–1.8s`) dentro del bucle `combat_events` de `OverlayWindow.tick()` (alrededor de las líneas `14275–14315`).
   - Si la clase requiere estado por turno (como `_beliade_belaura_pending`) o ciclo de variantes (como `_anutrof_drhell_cycle`), inicializarlo en `__init__` y resetearlo en cambio de combate si aplica.
6. **Verificación visual obligatoria (`1280×720`):**
   - Renderizar offscreen (`QT_QPA_PLATFORM=offscreen`) al menos 2 instantes clave sobre fondo oscuro (`#12141a`) y fondo claro (`#d6d0c2`).
   - Medir `ms/frame` (objetivo `< 15 ms/frame`).
   - **Abrir e inspeccionar visualmente CADA PNG generado** para detectar cortes de gradiente, contornos feos, solapamientos o baja legibilidad sobre claro/oscuro, y pulir hasta que quede impecable.
7. **Tests automatizados (`test_krosmolens.py`):**
   - Añadir los nuevos keys y su conteo de frames (`16` o `0` si es vectorial puro) en `expected_frames` dentro de `test_class_vfx_beliade_dragons_and_sacro_living_ink`.
   - Añadir tests positivos en los 4 idiomas, tests negativos de no-spam y prueba end-to-end con `win.tick()`.
   - Ejecutar:
     ```powershell
     python -m py_compile parser.py class_vfx.py krosmolens.py test_krosmolens.py
     $env:QT_QPA_PLATFORM='offscreen'; python -m unittest test_krosmolens -v
     ```
   - Confirmar `65/65 OK` (o más si se agregan nuevos métodos de test).
8. **Compilación y smoke test aislado de `dist\KrosmoLens.exe`:**
   ```powershell
   Get-Process KrosmoLens -ErrorAction SilentlyContinue | Stop-Process -Force
   if (Test-Path build\KrosmoLens) { Remove-Item -Recurse -Force build\KrosmoLens }
   python -m PyInstaller --noconfirm --clean KrosmoLens.spec
   if (Test-Path build\KrosmoLens) { Remove-Item -Recurse -Force build\KrosmoLens }
   ```
   - Ejecutar smoke test aislando `TEMP` y `TMP` a un directorio temporal (`kl_verify_*`), esperando ~6–8 s a que descomprima `_MEI*/skins/class_vfx`, comprobando `ALIVE=True`, `NEW_CRASH=False`, `COUNT=<total spritesheets>`, matando el árbol con `taskkill /F /T /PID <pid>` y verificando `TMP_CLEAN=True`.

---

## 6. Mapa Rápido de Archivos Clave del Repositorio

- `ui_common.py`: `APP_VERSION` (`"1.1.1"`), constantes `kxm`, helpers Qt/i18n, actualizador y notas acumuladas (`collect_accumulated_release_notes`).
- `class_vfx.py`: motor completo de Efectos de Clase (`CLASS_VFX_SPECS`, resolvers 4 idiomas, pintores vectoriales y reproducción de spritesheets).
- `krosmolens.py`: `OverlayWindow`, bucle principal `tick()`, integración de overlays, narrador, timeline, XP banner y disparadores de `class_vfx_overlay`.
- `parser.py`: `WakfuState`, parseo multilingüe de `wakfu.log`/`wakfu_chat.log`, eventos de combate (`player_state`, `player_spell`, `player_summon`, `turn_end`, `enemy_ko`, etc.), ETA de XP Brecha vs Normal.
- `pills_hud.py`: estética `kxm`, píldoras de ranking/botín/chat/deltas, K.O. estilo Smash, timeline vertical orgánico y barra de XP en zigzag.
- `dashboard.py`: cabina principal 16:9, pestañas Modos y Configuración, carril contextual bajo retrato.
- `narrator.py`: motor de voces bilingüe (`voices/spanish/`, `voices/english/`) y cola con prioridades.
- `art.py`: `BREED_ROLES`, nombres de razas (`breed_name`), lectura de `.jar` locales de Wakfu y retratos HD del Bestiario.
- `KrosmoLens.spec`: empaquetado PyInstaller (`skins/class_vfx` se incluye automáticamente).
- `test_krosmolens.py`: suite de 65 pruebas unitarias e integración headless.
