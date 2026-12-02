"""Tiny helpers shared by the SVG generators (fonts, palette)."""
from fontdata import FONTS

BG = "#07060d"
TILE = "#0e0d19"
LINE = "#ffffff"
TEAL, VIOLET, PINK, SKY, LIME = "#2dd4bf", "#a78bfa", "#f472b6", "#38bdf8", "#bef264"
TXT, MUTED = "#f1f0fa", "#9a98b5"

def font_style():
    css = ""
    for fam, b64 in FONTS.items():
        css += "@font-face{font-family:'%s';src:url(data:font/woff2;base64,%s) format('woff2');}" % (fam, b64)
    css += ".d{font-family:'OAnton','Impact',sans-serif;letter-spacing:.5px}"
    css += ".m{font-family:'OMono','Courier New',monospace}.mb{font-family:'OMonoB','Courier New',monospace;font-weight:700}"
    css += ".t{font-family:'ODM','Segoe UI',Arial,sans-serif;font-weight:500}"
    return "<style>%s</style>" % css

def gradient(id_, stops, x2="1", y2="0"):
    s = "".join('<stop offset="%s" stop-color="%s"/>' % (o, c) for o, c in stops)
    return '<linearGradient id="%s" x1="0" y1="0" x2="%s" y2="%s">%s</linearGradient>' % (id_, x2, y2, s)

AURORA = [("0", TEAL), ("0.5", VIOLET), ("1", PINK)]

def tile(x, y, w, h, rx=26, fill=TILE, op="0.78", stroke_op="0.09"):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" fill-opacity="%s" '
            'stroke="#fff" stroke-opacity="%s" stroke-width="1.2"/>' % (x, y, w, h, rx, fill, op, stroke_op))
