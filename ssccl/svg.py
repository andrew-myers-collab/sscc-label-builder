"""Draw the label as SVG: from block, text block, barcode block (SSCC lowest)."""
from xml.sax.saxutils import escape

from .layout import SIZES

MARGIN = 5.0
HRI_SPACE = 5.0  # room under the bars for the HRI text
GAP = 3.0        # space between two symbols


def _n(v):
    """Format a number in mm with no float noise."""
    return f"{v:.3f}".rstrip("0").rstrip(".")


def _text(x, y, size, s, anchor="start", bold=False):
    weight = ' font-weight="bold"' if bold else ""
    return (f'<text x="{_n(x)}" y="{_n(y)}" font-family="monospace" font-size="{_n(size)}"'
            f' text-anchor="{anchor}"{weight}>{escape(s)}</text>')


def _bars(modules, x0, y, x_dim, height):
    """Return one rect per bar; widths alternate bar, space, bar..."""
    out, pos = [], 0
    for i, w in enumerate(modules):
        w = int(w)
        if i % 2 == 0:
            out.append(f'<rect class="bar" x="{_n(x0 + pos * x_dim)}" y="{_n(y)}"'
                       f' width="{_n(w * x_dim)}" height="{_n(height)}"/>')
        pos += w
    return out


def render(p, barcode_only=False):
    """Return the SVG text for a plan from layout.plan."""
    w, h = SIZES[p["size"]]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(w)}mm" height="{_n(h)}mm"'
           f' viewBox="0 0 {_n(w)} {_n(h)}">',
           f'<rect x="0" y="0" width="{_n(w)}" height="{_n(h)}" fill="white" stroke="black" stroke-width="0.3"/>']
    if not barcode_only:
        y = MARGIN + 2.5
        out.append(_text(MARGIN, y, 2.2, "FROM"))
        for line in p["from"]:
            y += 3.6
            out.append(_text(MARGIN, y, 3.0, line))
        y += 2.5
        out.append(f'<line x1="0" y1="{_n(y)}" x2="{_n(w)}" y2="{_n(y)}" stroke="black" stroke-width="0.3"/>')
        col = (w - 2 * MARGIN) / 2
        for i, (title, value) in enumerate(p["text"]):
            # SSCC gets the full first row; other fields fill two columns.
            row, c = (0, 0) if i == 0 else ((i + 1) // 2, (i + 1) % 2)
            tx, ty = MARGIN + c * col, y + 4.0 + row * 8.0
            out.append(_text(tx, ty, 2.2, title))
            out.append(_text(tx, ty + 3.8, 3.4, value, bold=True))
    # Barcode block: symbols[0] is the SSCC and sits lowest.
    base = h - MARGIN
    for s in p["symbols"]:
        out.append(_text(w / 2, base - 1.0, 3.0, s["hri"], anchor="middle"))
        top = base - HRI_SPACE - p["h"]
        x0 = (w - s["width_mm"]) / 2 + 10 * p["x"]  # skip the left quiet zone
        out += _bars(s["modules"], x0, top, p["x"], p["h"])
        base = top - GAP
    out.append("</svg>")
    return "\n".join(out) + "\n"
