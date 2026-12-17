"""Stack diagrams for every project, drawn once, used twice.

python3 tools/diagrams.py
  -> ../arzdaksa.github.io/assets/diagrams.js   (window.DIAGRAMS = {id: svg})
  -> pastes each SVG between <!--diagram:id--> ... <!--/diagram--> in compositions/*.html

Columns run left to right. Edges join every node of a column to every node of the next,
unless a diagram lists its own. The route is the path the job dot travels.
"""
import json, re, pathlib
from html import escape

HERE = pathlib.Path(__file__).resolve().parent.parent
SITE = HERE.parent / "arzdaksa.github.io" / "assets" / "diagrams.js"

# layer -> (fill, label colour, sub colour)
LAYER = {
    "in":   ("#1f1b16", "#f7f4ee", "#b9b0a3"),
    "ai":   ("#ff5a1f", "#1f1b16", "#4a2410"),
    "tool": ("#2f6bff", "#ffffff", "#dbe5ff"),
    "out":  ("#13804a", "#ffffff", "#d3f0df"),
    "you":  ("#fdfbf7", "#1f1b16", "#6f665a"),   # a human step: outlined, dashed
}

D = {
    "factory": [
        ("1 · Start", [("in", "Scheduled task", "cron, per machine")]),
        ("2 · Read", [("ai", "Claude Code", "reads FACTORY.md")]),
        ("3 · Run", [("tool", "Shop pipeline", "daily 10:00"), ("tool", "Apparel shop", "daily 08:30"), ("tool", "MT5 check", "mon–fri 23:30")]),
        ("4 · Log", [("tool", "factory_log.md", "one line a run")]),
        ("5 · Show", [("out", "Calendar", "live status")]),
        ("6 · Flag", [("you", "Me", "money + posting")]),
    ],
    "shop": [
        ("1 · Start", [("in", "Scheduled task", "daily 10:00")]),
        ("2 · Plan", [("ai", "Claude Code", "plans 2 versions")]),
        ("3 · Model", [("tool", "Fusion 360", "models + slices")]),
        ("4 · Photos", [("tool", "Nano Banana", "real-life photos")]),
        ("5 · Check", [("you", "Me", "approve")]),
        ("6 · Sell", [("out", "Cults3D", "print files"), ("out", "Etsy", "listing")]),
    ],
    "video": [
        ("1 · Start", [("in", "An idea", "product or topic")]),
        ("2 · Write", [("ai", "Claude Code", "hooks + script")]),
        ("3 · Build", [("tool", "HTML scenes", "GSAP animation")]),
        ("4 · Render", [("tool", "HyperFrames", "frame by frame")]),
        ("5 · Deliver", [("out", "Vertical reels", "9:16 MP4"), ("out", "Caption", "per platform")]),
        ("6 · Post", [("you", "Me", "post by hand")]),
    ],
    "david": [
        ("1 · Watch", [("in", "MT5", "every M15 candle")]),
        ("2 · Find", [("tool", "Fair-value gap", "≥ 0.2 × ATR")]),
        ("3 · Score", [("tool", "Gap score", "trend, size, age")]),
        ("4 · Guard", [("tool", "Risk guard", "prop-firm limits")]),
        ("5 · Enter", [("tool", "Limit order", "1% risk")]),
        ("6 · Exit", [("out", "Target", "1.5R"), ("out", "Stop", "2.5 × ATR")]),
    ],
    "glide": [
        ("1 · Touch", [("you", "Me", "swipe on iPhone")]),
        ("2 · Find", [("tool", "Bonjour", "finds the Mac")]),
        ("3 · Pair", [("tool", "4-digit code", "is the TLS key")]),
        ("4 · Send", [("tool", "Wi-Fi", "encrypted")]),
        ("5 · Act", [("tool", "Menu-bar app", "CGEvent")]),
        ("6 · Result", [("out", "macOS", "mouse, keys, media")]),
    ],
    "mmm": [
        ("1 · Visit", [("in", "Visitor", "Arabic or Hebrew")]),
        ("2 · Sign up", [("tool", "Workshop site", "static, Vercel"), ("tool", "Money app", "PWA, Vercel")]),
        ("3 · Store", [("tool", "Supabase", "RLS, insert-only")]),
        ("4 · Check", [("you", "Manager", "approves app users")]),
        ("5 · Use", [("out", "Sign-up list", "for the workshop"), ("out", "Money app", "account opens")]),
    ],
    "dakse": [
        ("1 · Arrive", [("in", "Visitor", "Hebrew site")]),
        ("2 · Scroll", [("tool", "Scroll journey", "GSAP + Lenis")]),
        ("3 · Explore", [("tool", "Floor plan", "zoom into a flat")]),
        ("4 · Tour", [("tool", "Video tours", "walk the rooms")]),
        ("5 · Contact", [("out", "WhatsApp", "one tap")]),
        ("6 · Rent", [("you", "My father", "answers + rents")]),
    ],
    "gitlife": [
        ("1 · Sign in", [("in", "User", "Google, GitHub, email")]),
        ("2 · Plan", [("tool", "Life tree", "React + Konva")]),
        ("3 · Save", [("tool", "API", "Node + Express")]),
        ("4 · Store", [("tool", "Postgres", "Supabase")]),
        ("5 · Plan size", [("out", "Free", "4 live branches"), ("out", "Pro", "Lemon Squeezy")]),
    ],
}

GAP_Y, GAP_X, HEAD = 20, 52, 44


def svg(did, cols, film=False):
    """film: label only, sized for 1080p video (labels 26px, no sub line)."""
    NODE_H = 72 if film else 76
    width = (lambda l, s: len(l) * 15.5 + 48) if film else (lambda l, s: max(len(l) * 12, len(s) * 8.6, 84) + 40)
    widths = [max(width(l, s) for _, l, s in nodes) for _, nodes in cols]
    rows = max(len(nodes) for _, nodes in cols)
    H = HEAD + rows * NODE_H + (rows - 1) * GAP_Y
    W = sum(widths) + GAP_X * (len(cols) - 1)
    x, boxes, parts = 0, [], []
    for (head, nodes), w in zip(cols, widths):
        parts.append(f'<text class="dg-head" x="{x}" y="18">{escape(head)}</text>')
        h = len(nodes) * NODE_H + (len(nodes) - 1) * GAP_Y
        y0 = HEAD + (H - HEAD - h) / 2
        col = []
        for i, (layer, label, sub) in enumerate(nodes):
            y = y0 + i * (NODE_H + GAP_Y)
            col.append((x, y, w))
            fill, ink, ink2 = LAYER[layer]
            text = (f'<text x="{x + 24}" y="{y + 45:.0f}" fill="{ink}" class="dg-l">{escape(label)}</text>' if film else
                    f'<text x="{x + 18}" y="{y + 33:.0f}" fill="{ink}" class="dg-l">{escape(label)}</text>'
                    f'<text x="{x + 18}" y="{y + 57:.0f}" fill="{ink2}" class="dg-s">{escape(sub)}</text>')
            edge = ' stroke="#1f1b16" stroke-width="1.5" stroke-dasharray="5 4"' if layer == "you" else ""
            parts.append(f'<g class="dg-node" data-col="{len(boxes)}"><rect x="{x}" y="{y:.0f}" width="{w:.0f}" height="{NODE_H}" rx="12" fill="{fill}"{edge}/>{text}</g>')
        boxes.append(col)
        x += w + GAP_X
    wires = []
    for c in range(len(boxes) - 1):
        for (ax, ay, aw) in boxes[c]:
            for (bx, by, bw) in boxes[c + 1]:
                sx, sy, ex, ey = ax + aw, ay + NODE_H / 2, bx, by + NODE_H / 2
                wires.append(f'<path class="dg-wire" data-col="{c}" d="M{sx:.0f} {sy:.0f} C{sx + 40:.0f} {sy:.0f} {ex - 40:.0f} {ey:.0f} {ex - 2:.0f} {ey:.0f}" marker-end="url(#ah-{did})"/>')
    # the route: through the middle node of every column
    pts = [(bx, by + NODE_H / 2, bw) for bx, by, bw in (col[(len(col) - 1) // 2] for col in boxes)]
    d = f"M{pts[0][0] + 8:.0f} {pts[0][1]:.0f} L{pts[0][0] + pts[0][2]:.0f} {pts[0][1]:.0f}"
    for (ax, ay, aw), (bx, by, bw) in zip(pts, pts[1:]):
        d += f" C{ax + aw + 40:.0f} {ay:.0f} {bx - 40:.0f} {by:.0f} {bx:.0f} {by:.0f} L{bx + bw:.0f} {by:.0f}"
    route = f'<path id="{did}-route" class="dg-route" d="{d}"/>'
    dot = f'<circle class="dg-dot" id="{did}-dot" r="7" cx="0" cy="0"/>'
    return (f'<svg class="dg" id="dg-{did}" viewBox="-4 0 {W + 8:.0f} {H}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="{escape(did)} stack"><defs><marker id="ah-{did}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="rgba(31,27,22,.4)"/></marker></defs>{"".join(wires)}{route}{dot}{"".join(parts)}</svg>')


film = {k: svg(k, v, film=True) for k, v in D.items()}
out = {k: svg(k, v) for k, v in D.items()}   # the site: step-by-step flows with a sub line per node
SITE.parent.is_dir() and SITE.write_text("window.DIAGRAMS = " + json.dumps(out) + ";\n")
for f in (HERE / "compositions").glob("*.html"):
    s = f.read_text()
    n = re.sub(r"<!--diagram:(\w+)-->.*?<!--/diagram-->", lambda m: f"<!--diagram:{m[1]}-->{film[m[1]]}<!--/diagram-->", s, flags=re.S)
    if n != s:
        f.write_text(n)
print("diagrams:", ", ".join(out))
