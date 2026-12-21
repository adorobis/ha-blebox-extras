"""BleBox Extras icon: the BleBox brand icon with a "+" badge in the corner.

The base image is the core BleBox icon from brands.home-assistant.io (blebox/icon@2x.png).
Writes icon, icon@2x, dark_icon and dark_icon@2x (256 and 512 px) into the given folder.
"""

import base64
from pathlib import Path
import sys

import cairosvg

HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
BASE = base64.b64encode((HERE / "blebox_icon@2x.png").read_bytes()).decode()

BADGE = "#F28C1C"  # orange: stands apart from the BleBox blue and grey


def svg(dark: bool) -> str:
    ring = "#1C1C1C" if dark else "#FFFFFF"
    cx = cy = 404
    r = 92
    arm, w = 52, 26
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<image href="data:image/png;base64,{BASE}" width="512" height="512"/>
<circle cx="{cx}" cy="{cy}" r="{r + 14}" fill="{ring}"/>
<circle cx="{cx}" cy="{cy}" r="{r}" fill="{BADGE}"/>
<rect x="{cx - arm}" y="{cy - w / 2}" width="{2 * arm}" height="{w}" rx="{w / 2}" fill="#FFFFFF"/>
<rect x="{cx - w / 2}" y="{cy - arm}" width="{w}" height="{2 * arm}" rx="{w / 2}" fill="#FFFFFF"/>
</svg>"""


for dark in (False, True):
    prefix = "dark_icon" if dark else "icon"
    for size, suffix in ((256, ""), (512, "@2x")):
        cairosvg.svg2png(
            bytestring=svg(dark).encode(),
            write_to=str(OUT / f"{prefix}{suffix}.png"),
            output_width=size,
            output_height=size,
        )
