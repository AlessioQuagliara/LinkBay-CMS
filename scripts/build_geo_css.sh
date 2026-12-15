#!/usr/bin/env bash
# Compila il CSS Tailwind dei siti pubblici.
#
#   ./scripts/build_geo_css.sh
#
# Richiede node >= 20 (solo per la build; il repo non ha dipendenze npm).
# Il file di output porta il digest nel nome (geo-<hash>.css) così il browser
# può cacharlo per sempre: config.py lo risolve da solo al boot.
# Ricordare di commitare il file generato (l'app Docker non ha node).
set -euo pipefail
cd "$(dirname "$0")/.."

SRC="app/static/css/geo.src.css"
OUT_DIR="app/static/css"
TMP="$OUT_DIR/.geo.build.css"

npx -y @tailwindcss/cli@4.1.18 \
  --input "$SRC" \
  --content "app/geo/templates/page.html.j2" \
  --output "$TMP" \
  --minify

HASH=$(shasum -a 256 "$TMP" | cut -c1-12)
OUT="$OUT_DIR/geo-$HASH.css"
mv "$TMP" "$OUT"
# Un solo file versionato: rimuovi i digest vecchi.
find "$OUT_DIR" -name 'geo-*.css' ! -name "$(basename "$OUT")" -delete
echo "Creato $OUT"
echo "GEO_CSS_FILE viene risolto automaticamente da config.py (glob su geo-*.css)."
