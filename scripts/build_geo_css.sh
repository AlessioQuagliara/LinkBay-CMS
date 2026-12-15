#!/usr/bin/env bash
# Compila il CSS Tailwind dei siti pubblici.
#
#   npm install            # una tantum: porta @tailwindcss/cli in node_modules
#   ./scripts/build_geo_css.sh
#
# Richiede node (solo per la build; l'app runtime non ha dipendenze JS:
# package.json esiste unicamente per questo script).
# L'output porta il digest nel nome (geo-<hash>.css) così il browser può
# cacharlo per sempre: config.py lo risolve da solo al boot.
# Ricordare di commitare il file generato (l'immagine Docker non ha node).
set -euo pipefail
cd "$(dirname "$0")/.."

SRC="app/static/css/geo.src.css"
OUT_DIR="app/static/css"
TMP="$OUT_DIR/.geo.build.css"

if [[ ! -x node_modules/.bin/tailwindcss ]]; then
  echo "node_modules/.bin/tailwindcss mancante: esegui prima 'npm install'" >&2
  exit 1
fi

node_modules/.bin/tailwindcss \
  --input "$SRC" \
  --content "app/geo/templates/page.html.j2" \
  --output "$TMP" \
  --minify

HASH=$(shasum -a 256 "$TMP" | cut -c1-12)
OUT="$OUT_DIR/geo-$HASH.css"
mv "$TMP" "$OUT"
# Un solo file versionato: rimuovi i digest vecchi.
find "$OUT_DIR" -name 'geo-*.css' ! -name "$(basename "$OUT")" -delete
echo "Creato $OUT ($(wc -c < "$OUT" | tr -d ' ') byte)"
echo "GEO_CSS_FILE viene risolto automaticamente da config.py (glob su geo-*.css)."
