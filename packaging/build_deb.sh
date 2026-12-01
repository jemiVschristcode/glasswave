#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VERSION="${1:-$(python -c 'from glasswave import __version__; print(__version__)')}"
if [[ ! "$VERSION" =~ ^[0-9][A-Za-z0-9.+:~_-]*$ ]]; then
    echo "Version Debian invalide: $VERSION" >&2
    exit 1
fi

PACKAGE_ROOT="$ROOT/build/deb-root"
PYINSTALLER_DIST="$ROOT/build/pyinstaller-dist"
OUTPUT_DIR="$ROOT/build/packages"
ARCH="$(dpkg --print-architecture)"
OUTPUT="$OUTPUT_DIR/glasswave_${VERSION}_${ARCH}.deb"

rm -rf -- "$PACKAGE_ROOT" "$PYINSTALLER_DIST"
mkdir -p "$PACKAGE_ROOT/opt/glasswave" "$PACKAGE_ROOT/DEBIAN" \
    "$PACKAGE_ROOT/usr/bin" "$PACKAGE_ROOT/usr/share/applications" \
    "$PACKAGE_ROOT/usr/share/doc/glasswave" "$OUTPUT_DIR"

pyinstaller --noconfirm --clean --name glasswave \
    --paths "$ROOT" \
    --distpath "$PYINSTALLER_DIST" \
    --workpath "$ROOT/build/pyinstaller-work" \
    --specpath "$ROOT/build/pyinstaller-spec" \
    --hidden-import PySide6.QtMultimedia \
    --collect-all mutagen \
    "$ROOT/packaging/launcher.py"

cp -a "$PYINSTALLER_DIST/glasswave/." "$PACKAGE_ROOT/opt/glasswave/"
cat > "$PACKAGE_ROOT/usr/bin/glasswave" <<'EOF'
#!/bin/sh
exec /opt/glasswave/glasswave "$@"
EOF
chmod 0755 "$PACKAGE_ROOT/usr/bin/glasswave"

cat > "$PACKAGE_ROOT/usr/share/applications/glasswave.desktop" <<'EOF'
[Desktop Entry]
Name=Glasswave
Comment=Lecteur audio local
Exec=glasswave
Icon=multimedia-player
Terminal=false
Type=Application
Categories=AudioVideo;Audio;Player;
StartupNotify=true
EOF

install -m 0644 LICENSE "$PACKAGE_ROOT/usr/share/doc/glasswave/copyright"
install -m 0644 README.md "$PACKAGE_ROOT/usr/share/doc/glasswave/README.md"

cat > "$PACKAGE_ROOT/DEBIAN/control" <<EOF
Package: glasswave
Version: $VERSION
Section: sound
Priority: optional
Architecture: $ARCH
Maintainer: jemiVschristcode <jemiVschristcode@users.noreply.github.com>
Depends: libasound2, libdbus-1-3, libegl1, libfontconfig1, libgl1, libglib2.0-0, libpulse0, libva-drm2, libva2, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xinerama0, libx11-6, libx11-xcb1, libxcb1, libxext6, libxrender1, libxi6, libsm6, libice6, libxkbcommon-x11-0, libxkbcommon0
Description: Lecteur audio desktop local avec interface translucide
 Glasswave lit une bibliothèque audio locale et conserve les favoris
 et les préférences dans une base de données SQLite.
EOF

chmod 0755 "$PACKAGE_ROOT/opt/glasswave/glasswave"
rm -f -- "$OUTPUT"
dpkg-deb --root-owner-group --build "$PACKAGE_ROOT" "$OUTPUT"
echo "Paquet créé : $OUTPUT"
