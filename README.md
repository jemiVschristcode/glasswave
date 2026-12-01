# Glasswave

Glasswave est un lecteur audio desktop local pour Linux, avec une interface sombre, translucide et flottante. Il indexe les fichiers audio du dossier choisi, lit la musique avec Qt Multimedia et conserve bibliothèque, favoris et préférences dans une base SQLite locale.

## Fonctionnalités

- Lecture de MP3, FLAC, WAV, OGG et M4A, selon les codecs installés.
- Scan récursif d'un dossier musical et lecture de ses métadonnées.
- Lecture, pause, piste précédente/suivante, recherche dans le morceau et volume.
- Modes aléatoire et répétition (désactivé, liste, piste).
- Favoris persistants, filtrage par recherche et sélection du dossier musical.
- Raccourcis clavier : `Espace` lecture/pause, `Ctrl+O` choisir un dossier, `Ctrl+R` rescanner.
- Interface Qt sans barre de titre, coins arrondis, panneaux alpha et dock de lecture détaché.

## Stack et transparence Linux

Glasswave utilise Python 3, PySide6 / Qt Multimedia et Mutagen. Cette combinaison évite une chaîne de compilation front-end et délègue le son au backend multimédia Qt disponible dans la distribution. Selon la version et le backend Qt, celui-ci s'appuie sur FFmpeg ou GStreamer ; les codecs effectivement disponibles dépendent de ce backend et de ses bibliothèques.

La fenêtre utilise `WA_TranslucentBackground` et des couleurs RGBA : cela donne une transparence native quand un compositeur est actif. Le flou derrière la fenêtre n'est pas une fonction portable que l'application peut activer elle-même : il dépend du compositeur et de sa configuration (par exemple XFCE avec picom, GNOME/Mutter ou le compositeur Wayland). Sans prise en charge du flou par le compositeur, les panneaux restent translucides et lisibles, sans flou simulé.

## Installation sur Kali Linux

Depuis la racine du dépôt :

```bash
chmod +x install_kali.sh run.sh
./install_kali.sh
```

Le script installe Python, les bibliothèques Qt/Linux et les plugins GStreamer, puis crée `.venv` et installe les dépendances Python. Les plugins GStreamer sont utiles si le backend Qt de la distribution les utilise. Dans un environnement Kali avec PEP 668, l'utilisation du venv est recommandée.

Installation manuelle équivalente :

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip \
  libgl1 libegl1 libxkbcommon-x11-0 libdbus-1-3 \
  libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-randr0 \
  libxcb-render-util0 libxcb-xinerama0 \
  gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
  gstreamer1.0-plugins-bad gstreamer1.0-libav
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Sur une installation Kali minimale, ajoutez les plugins GStreamer nécessaires aux codecs présents dans votre collection.

Lancement :

```bash
./run.sh
```

Ou directement :

```bash
.venv/bin/python -m glasswave
```

Au premier démarrage, Glasswave crée sa base de données dans `~/.local/share/glasswave/` et propose de choisir un dossier musical. Le choix du dossier et le scan sont aussi accessibles depuis le rail gauche.

## Paquet Debian (.deb)

Le workflow GitHub Actions construit un paquet Debian autonome avec PyInstaller à chaque push sur `main`. Le fichier `.deb` est téléchargeable dans les artefacts du workflow (conservés 30 jours). Pour une Release GitHub permanente, poussez un tag de version, par exemple `v1.0.0` ; le workflow joint alors le paquet à la Release.

Après téléchargement, installez-le ainsi :

```bash
sudo apt install ./glasswave_1.0.0_amd64.deb
```

Le paquet inclut l'application et ses dépendances Python/Qt embarquées ; APT installe les bibliothèques système requises pour l'affichage et l'audio. Le script `packaging/build_deb.sh` permet aussi de produire le paquet sur Debian/Kali avec `dpkg-deb` et PyInstaller installés.

## Structure

```text
glasswave/
  __init__.py
  __main__.py
  database.py       # SQLite, paramètres et favoris
  library.py        # Scan récursif et extraction Mutagen
  models.py         # Modèle Track
  player.py         # Contrôles Qt Multimedia
  theme.py          # Palette et styles Qt
  window.py         # Interface desktop
packaging/
  build_deb.sh      # Construction du paquet .deb
  launcher.py       # Point d'entrée PyInstaller
.github/workflows/
  build-deb.yml     # Build CI et publication de la Release
install_kali.sh
run.sh
requirements.txt
```

## Dépannage

- **Pas de son ou codec non pris en charge** : installez les plugins GStreamer/FFmpeg adaptés au backend Qt et vérifiez que PipeWire/PulseAudio ou ALSA fonctionne dans la session.
- **Fenêtre opaque** : activez le compositing dans XFCE/GNOME ou le compositeur de votre environnement.
- **Pas de flou** : configurez une règle de flou dans le compositeur compatible. La prise en charge varie selon X11/Wayland et le compositeur.
- **Wayland** : Qt utilise la plateforme disponible dans la session. Si nécessaire, installez le plugin de plateforme Qt correspondant à votre environnement.

## Feuille de route

- Affichage d'une bibliothèque multi-artistes et vues d'albums dédiées.
- Récupération et mise en cache d'illustrations depuis les fichiers audio.
- Contrôles MPRIS pour l'intégration desktop Linux.
- Paquets reproductibles (Flatpak/AppImage) et tests automatisés.

## Licence

MIT — voir [LICENSE](LICENSE).
