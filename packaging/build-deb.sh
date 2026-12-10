#!/usr/bin/env bash
# desktop-snow .deb paketini sudo gerektirmeden üretir: dist/desktop-snow_<sürüm>_all.deb
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/desktop_snow/__init__.py")"
PKG="desktop-snow"
BUILD="$(mktemp -d)"
STAGE="$BUILD/${PKG}_${VERSION}_all"
trap 'rm -rf "$BUILD"' EXIT

# Uygulama dosyaları
install -d "$STAGE/usr/lib/$PKG/desktop_snow" "$STAGE/usr/lib/$PKG/data"
install -m 0644 "$ROOT"/desktop_snow/*.py "$STAGE/usr/lib/$PKG/desktop_snow/"
install -m 0644 "$ROOT"/data/*.svg "$STAGE/usr/lib/$PKG/data/"

# Başlatıcı, uygulama menüsü ve ikon hazır dosyalardan kopyalanır.
# Autostart sistem geneline konmaz; ilk çalıştırmada kullanıcının ~/.config/autostart'ına yazılır.
install -d "$STAGE/usr/bin" "$STAGE/usr/share/applications" "$STAGE/usr/share/icons/hicolor/scalable/apps"
install -m 0755 "$ROOT/packaging/desktop-snow.launcher" "$STAGE/usr/bin/$PKG"
install -m 0644 "$ROOT/packaging/desktop-snow.desktop" "$STAGE/usr/share/applications/$PKG.desktop"
install -m 0644 "$ROOT/data/desktop-snow.svg" "$STAGE/usr/share/icons/hicolor/scalable/apps/$PKG.svg"

# Belgeler
install -d "$STAGE/usr/share/doc/$PKG"
install -m 0644 "$ROOT/README.md" "$STAGE/usr/share/doc/$PKG/README.md"
install -m 0644 "$ROOT/CHANGELOG.md" "$STAGE/usr/share/doc/$PKG/CHANGELOG.md"
install -m 0644 "$ROOT/packaging/copyright" "$STAGE/usr/share/doc/$PKG/copyright"

# Paket bilgisi (sürüm ve boyut burada doldurulur)
install -d "$STAGE/DEBIAN"
SIZE="$(du -sk "$STAGE/usr" | cut -f1)"
sed -e "s/@VERSION@/$VERSION/" -e "s/@SIZE@/$SIZE/" "$ROOT/packaging/control.in" > "$STAGE/DEBIAN/control"
install -m 0755 "$ROOT/packaging/postinst" "$STAGE/DEBIAN/postinst"

find "$STAGE" -type d -exec chmod 0755 {} +
mkdir -p "$ROOT/dist"
OUT="$ROOT/dist/${PKG}_${VERSION}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$STAGE" "$OUT" >/dev/null
(cd "$ROOT/dist" && sha256sum "$(basename "$OUT")" > SHA256SUMS)
echo "$OUT"
