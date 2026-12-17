#!/usr/bin/env bash
# Renders the README images from the HTML sources in this folder with headless Chrome (macOS fonts: Avenir Next).
#   assets/src/render.sh            all images
#   assets/src/render.sh banner     one image
# Each image is rendered in English (name.png) and Italian (name.it.png, from the data-it texts); LANGS=en limits it.
set -euo pipefail
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
# name  width  height  output
IMAGES="banner 1280 640 banner.png
how 1600 940 how-it-works.png
dashboard 1600 1440 dashboard.png
install 1600 360 install.png
useit 1600 360 use-it.png"
echo "$IMAGES" | while read -r name w h out; do
  [ $# -gt 0 ] && [ "$1" != "$name" ] && continue
  for lang in ${LANGS:-en it}; do
    file="$out"; [ "$lang" = en ] || file="${out%.png}.$lang.png"
    "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
      --run-all-compositor-stages-before-draw --allow-file-access-from-files --virtual-time-budget=3000 \
      --window-size="$w,$h" --screenshot="$PWD/../$file" "file://$PWD/$name.html?lang=$lang" >/dev/null 2>&1
    echo "assets/$file"
  done
done
