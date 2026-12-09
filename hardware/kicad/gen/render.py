"""Render PCB layers to a cropped PNG: render.py board.kicad_pcb layers out.png [width]"""
import subprocess, sys, cairosvg
from PIL import Image, ImageChops
pcb, layers, out = sys.argv[1:4]
w = int(sys.argv[4]) if len(sys.argv) > 4 else 1600
subprocess.run(["kicad-cli", "pcb", "export", "svg", "--layers", layers, "--exclude-drawing-sheet", "--page-size-mode", "2",
                "-o", "/tmp/_r.svg", pcb], check=True, capture_output=True)
cairosvg.svg2png(url="/tmp/_r.svg", write_to=out, output_width=w, background_color="white")
im = Image.open(out).convert("RGB")
bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
if bb:
    im.crop((max(0, bb[0] - 10), max(0, bb[1] - 10), bb[2] + 10, bb[3] + 10)).save(out)
print(out, Image.open(out).size)
