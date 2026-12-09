#!/usr/bin/env bash
# Re-render the diagrams. Run from Git Bash: bash diagrams/render.sh
# Installs mermaid-cli into $TEMP/mmdc on first use (uses the installed Chrome, no Chromium download).
set -e
cd "$(dirname "$0")"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
T="$TEMP/mmdc"
if [ ! -x "$T/node_modules/.bin/mmdc" ]; then
  mkdir -p "$T" && (cd "$T" && npm init -y >/dev/null && PUPPETEER_SKIP_DOWNLOAD=1 npm install @mermaid-js/mermaid-cli@11)
fi
printf '{"executablePath":"C:/Program Files/Google/Chrome/Application/chrome.exe","args":["--no-sandbox"]}' > "$T/pp.json"
for f in 1_hardware 2_firmware 4_flow; do
  "$T/node_modules/.bin/mmdc" -p "$T/pp.json" -i $f.mmd -o $f.svg -b white
  "$T/node_modules/.bin/mmdc" -p "$T/pp.json" -i $f.mmd -o $f.png -b white -s 2
done
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1.5 \
  --window-size=1880,1400 --screenshot="$(cygpath -w "$PWD")\3_pc_software.png" \
  "file:///$(cygpath -m "$PWD")/3_pc_software.html"

# controller board (generated SVG -> PNG). make_board.py prints "wrote <path> <width> x <height>"
WH=$(python make_board.py | awk '{print $3 "," $5}')
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1.25 \
  --window-size="$WH" --screenshot="$(cygpath -m "$PWD")/5_controller_board.png" \
  "file:///$(cygpath -m "$PWD")/5_controller_board.svg"
# PCB floor plan (generated SVG -> PNG)
WH=$(python make_floorplan.py | awk '{print $3 "," $5}')
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1.3 \
  --window-size="$WH" --screenshot="$(cygpath -m "$PWD")/6_pcb_floorplan.png" \
  "file:///$(cygpath -m "$PWD")/6_pcb_floorplan.svg"
