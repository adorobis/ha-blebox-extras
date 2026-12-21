"""BleBox Extras icon: a wall switch with a settings gear in the corner.
Light and dark variants, 256 and 512 px."""

import math
from pathlib import Path
import sys

import cairosvg

OUT = Path(sys.argv[1])


def gear(cx: float, cy: float, r: float, teeth: int, fill: str, hole: str) -> str:
    pts = []
    for i in range(teeth * 2):
        a = math.pi * i / teeth
        rr = r if i % 2 == 0 else r * 0.78
        for da in (-0.17, 0.17):
            pts.append((cx + rr * math.cos(a + da), cy + rr * math.sin(a + da)))
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
    return (
        f'<path d="{path}" fill="{fill}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * 0.34:.1f}" fill="{hole}"/>'
    )


def svg(dark: bool) -> str:
    plate = "#263238" if dark else "#ECEFF1"
    edge = "#90A4AE" if dark else "#546E7A"
    key = "#37474F" if dark else "#FFFFFF"
    led = "#18BCF2" if dark else "#1E88E5"
    gear_fill = "#FFB300"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <rect x="28" y="20" width="160" height="200" rx="26" fill="{plate}" stroke="{edge}" stroke-width="8"/>
  <rect x="52" y="46" width="112" height="70" rx="12" fill="{key}" stroke="{edge}" stroke-width="6"/>
  <rect x="52" y="124" width="112" height="70" rx="12" fill="{key}" stroke="{edge}" stroke-width="6"/>
  <circle cx="108" cy="64" r="7" fill="{led}"/>
  <circle cx="108" cy="142" r="7" fill="{led}"/>
  {gear(190, 190, 54, 8, gear_fill, plate)}
</svg>"""


OUT.mkdir(parents=True, exist_ok=True)
for dark in (False, True):
    prefix = "dark_icon" if dark else "icon"
    src = svg(dark)
    (Path(__file__).parent / f"{prefix}.svg").write_text(src)
    for size, suffix in ((256, ""), (512, "@2x")):
        cairosvg.svg2png(
            bytestring=src.encode(),
            write_to=str(OUT / f"{prefix}{suffix}.png"),
            output_width=size,
            output_height=size,
        )
print("written to", OUT)
