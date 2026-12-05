<p align="center">
  <img src="docs/screenshots/krosmolens-logo.png" alt="KrosmoLens" width="760"/>
</p>

# KrosmoLens

**Langue :** [English](README.md) · [Español](README.es.md) · [Français](README.fr.md) · [Português](README.pt.md)

**KrosmoLens** (*Krosmoz + Lens*) est un compagnon passif d'analyse de combat et de télémétrie de session pour **Wakfu**, conçu pour offrir des métriques claires en temps réel sans interférer avec le client officiel ni usurper aucun de ses éléments d'interface.

## Captures d'écran

> Les captures officielles seront ajoutées dans `docs/screenshots/`. En attendant, voici l'idée générale de l'application :

| Vue | Ce qu'elle affiche |
|---|---|
| ![Tableau de bord](docs/screenshots/Dashboard.png) | Centre de commandement : combat en direct, session, butin, historique et panneau tactique du groupe |
| ![Pilules HUD](docs/screenshots/Pills%20HUD.png) | Cartes flottantes dans les 4 coins de l'écran (classement, butin, états, tour passé) |
| ![Theorycraft](docs/screenshots/Theorycraft.png) | Calculateur de dégâts Wakfu, analyse empirique et comparateur de builds |
| ![PNG de combat partageable](docs/screenshots/Shared%20Combat%20PNG.png) | Carte de combat exportable en PNG (Discord, captures, réseaux) |
| ![PNG theorycraft partageable](docs/screenshots/Shared%20Theorycraft%20PNG.png) | Carte comparative de builds theorycraft exportable en PNG |

## Architecture 100 % passive

- **Lecture passive du journal standard** : lit uniquement les nouvelles lignes de `wakfu.log` (et consulte les fichiers locaux `.jar`/`bdata` de Wakfu en lecture seule pour les icônes, descriptions et raretés).
- **Zéro lecture mémoire / zéro injection** : ne lit jamais la RAM du processus Wakfu, n'injecte ni DLL ni hooks et n'intercepte aucun paquet réseau.
- **Zéro automatisation** : n'envoie aucune entrée au jeu et n'effectue aucune action en votre nom.
- **Aucune usurpation du HUD natif** : n'affiche ni PV, PA, PM, PW ni armure en temps réel et ne remplace aucune fenêtre du client officiel.
- **100 % local** : n'envoie aucune télémétrie ni donnée à aucun serveur. Tout reste dans `config.json` et `history.json` sur votre machine.

## Fonctionnalités principales

- **Combat en direct et autopsie** : dégâts totaux, DPS, répartition par élément (sous-éléments de Lumière inclus), tableau des sorts avec descriptions officielles et icônes du jeu, vue tour par tour avec frise interactive et autopsie des dégâts subis.
- **Panneau tactique du groupe** : état de chaque allié (vivant/K.O., états actifs, dégâts subis, soins reçus, armure) avec conseils automatiques pour tanks, supports et DPS — toujours visible sur le rail latéral sans changer d'onglet.
- **Pilules HUD flottantes** : cartes dans n'importe lequel des 4 coins de l'écran avec classement des dégâts, butin avec rareté officielle, états critiques et annonce de passage de tour. Canaux activables individuellement, position miroir automatique, mode « mes dégâts uniquement » pour les streams.
- **Narrateur de combat** : annonces vocales et sous-titrées des événements (premier sang, multi-kill, critiques, K.O., victoire/défaite, PB), avec option « ma narration uniquement » et anti-spam.
- **Butin et raretés** : drops regroupés avec icônes officielles et rareté réelle issue des données statiques du jeu, filtre par rareté minimale et objectif de farm avec ETA d'XP.
- **Historique persistant** : combats terminés sauvegardés entre les sessions par personnage, avec effacement par plage de dates ou complet.
- **Multi-personnage et session globale** : changement automatique de PJ, statistiques isolées par personnage et totaux de compte (Kamas, drops, défis, bestiaire personnel).
- **Theorycraft** : calculateur de dégâts avec la formule officielle de Wakfu, analyse empirique de vos vrais combats, comparateur de builds et étiquettes personnalisées.
- **4 langues complètes (ES / EN / FR / PT)** : interface traduite en direct et analyse des journaux du client dans les 4 langues.
- **Emblème de Dofus personnalisable** : les 6 Dofus Primordiaux pour le bouton flottant, la barre des tâches et le raccourci Windows.
- **Tutoriel guidé** : parcours en 12 étapes expliquant chaque onglet et fonctionnalité au premier lancement.

## Comment lancer KrosmoLens

### Option A — Sans `.exe` (depuis les sources avec Python)

Prérequis : Python 3.10+ (`pip install -r requirements.txt`).

- **Double-clic sans console** : ouvrez `KrosmoLens.pyw` ou exécutez `Start_KrosmoLens.bat`.
- **Depuis le terminal** :

```powershell
pip install -r requirements.txt
python krosmolens.py            # Démarre en mode Overlay / HUB
python krosmolens.py --window   # Ouvre directement le Centre de commandement (2e écran)
```

### Option B — Exécutable Windows (`.exe`)

Téléchargez `KrosmoLens.exe` depuis [Releases](../../releases) (Python non requis).

Pour le compiler vous-même :

```powershell
pip install -r requirements.txt
pip install pyinstaller
python -m PyInstaller KrosmoLens.spec --noconfirm
```

### Tests automatisés

```powershell
python test_krosmolens.py
```

## Structure du projet

| Fichier | Rôle |
|---|---|
| `krosmolens.py` | Fenêtre principale, overlay, pilules HUD, tous les modules d'UI |
| `parser.py` | Analyseur de `wakfu.log` : combats, tours, dégâts, états, drops |
| `dashboard.py` | Centre de commandement (fenêtre complète / 2e écran) |
| `art.py` | Icônes, portraits et textes officiels lus depuis les jars de Wakfu |
| `theorycraft.py` | Calculateur de dégâts et analyse empirique |
| `narrator.py` / `audio.py` | Narrateur vocal/sous-titré et alertes sonores |
| `i18n.py` | Traductions de l'interface (ES/EN/FR/PT) |
| `builder_ui.py` + `wakfu_builder_data.py` | Équipeur de builds |
| `test_krosmolens.py` | Suite de tests |

## Mentions légales

**Wakfu**, **Dofus**, l'univers **Krosmoz** et toutes leurs icônes, illustrations, drapeaux, emblèmes de classe, portraits et ressources graphiques sont la propriété exclusive d'**Ankama Games**. KrosmoLens est un outil communautaire externe, gratuit et open source, **sans affiliation officielle** avec Ankama.

KrosmoLens est **100 % passif et en lecture seule** : il ne lit jamais la mémoire du jeu, n'injecte aucun code, ne modifie aucun fichier du client, n'automatise aucune entrée et n'envoie aucune donnée à aucun serveur. Les ressources graphiques du jeu sont lues uniquement depuis l'installation locale de Wakfu de l'utilisateur, en lecture seule, sans redistribution.

L'utilisation d'outils tiers relève de la responsabilité de l'utilisateur conformément aux [CGU de Wakfu](https://www.wakfu.com/fr/cgu) et [d'Ankama](https://www.ankama.com/fr/cgu) en vigueur. Si Ankama demande des modifications ou désapprouve une fonctionnalité, l'utilisateur doit toujours respecter les directives officielles.

> [!IMPORTANT]
> **Si vous forkez ou modifiez le projet avec des agents IA :** veillez à ce que l'agent respecte strictement les [CGU de Wakfu](https://www.wakfu.com/fr/cgu) et les [CGU d'Ankama](https://www.ankama.com/fr/cgu). Ne laissez **jamais** une IA ajouter la lecture de mémoire RAM, l'injection de DLL/hooks graphiques, l'inspection de paquets réseau, la modification des fichiers du client, l'automatisation d'entrées/macros, la redistribution d'assets Ankama ou l'usurpation du HUD natif de Wakfu. Demandez à l'agent de lire d'abord [ARCHITECTURE.fr.md](ARCHITECTURE.fr.md) et [LEGAL.md](LEGAL.md) afin que toute nouvelle fonctionnalité reste 100 % passive et basée sur les logs.

Consultez l'avis légal complet dans [LEGAL.md](LEGAL.md).

---

*Fait avec ❤️ pour la communauté Wakfu.*
