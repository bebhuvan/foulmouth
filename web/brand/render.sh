#!/bin/sh
# Renders brand/card.html to the PNG icons and social card in public/. Needs Chromium and ImageMagick.
# Run from web/ after `node scripts/fonts.mjs`, and commit the PNGs it writes.
set -e
for part in icon mask og; do
  sed "s|<body>|<body class=\"only-$part\"><style>#icon,#mask,#og{display:none}.only-$part #$part{display:flex}</style>|" brand/card.html > "brand/.$part.html"
done
c() { chromium --headless=new --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor="$3" \
  --window-size="$2" --screenshot="$4" "file://$PWD/brand/.$1.html" 2>/dev/null; }
c icon 512,512 1 public/icon-512.png
for size in 192 180 32; do magick public/icon-512.png -resize "${size}x${size}" "public/icon-$size.png"; done
c mask 512,512 1 public/icon-maskable-512.png
c og 1200,630 1 public/og/default.png
rm -f brand/.icon.html brand/.mask.html brand/.og.html
