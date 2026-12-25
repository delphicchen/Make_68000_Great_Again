#!/bin/bash
# 把 work 板子各層輸出成一張 PNG（預覽用）：render.sh <pcb> <out.png>
PCB=${1:-work/68000sbc.kicad_pcb}; OUT=${2:-/tmp/claude-1000/s/045042978905/scratchpad/v4.png}
T=$(mktemp -d)
kicad-cli pcb export svg --layers F.Cu,B.Cu,F.SilkS,F.Fab,F.CrtYd,Edge.Cuts --mode-single --fit-page-to-board --exclude-drawing-sheet -o $T/a.svg "$PCB" >/dev/null 2>&1
magick -density 220 -background white $T/a.svg -flatten "$OUT"
rm -rf $T; echo "$OUT"
