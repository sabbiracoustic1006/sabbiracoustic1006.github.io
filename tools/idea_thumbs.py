# Draws the small "key idea" pictures for the Publications page (600 x 450, white background).
# These are sketches of the idea, not data.
#
# Use:  python3 tools/idea_thumbs.py OUT_DIR      -> writes one HTML file per picture into OUT_DIR
# Then take a 600 x 450 screenshot of each file (headless Chrome, scale factor 2) and save it in
# assets/img_papers/<name>_idea.png.
import random
import sys

INK = "#15201e"
GREY = "#7d8986"
GREY_L = "#b9c1bf"
LINE = "#d9d4c8"
TEAL = "#0f766e"
TEAL_D = "#0b5a54"
TEAL_L = "#8fcdc4"
TEAL_S = "#e2f0ed"
RED = "#b3261e"
RED_S = "#fbeae8"
PANEL = "#faf8f3"
FONT = "-apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
(PW, PH, PY) = (272, 300, 34)
PX = (20, 308)


def page(body):
    return ("<!doctype html><meta charset='utf-8'><style>html,body{margin:0;background:#fff}</style>"
            f"<svg xmlns='http://www.w3.org/2000/svg' width='600' height='450' viewBox='0 0 600 450' "
            f"font-family=\"{FONT}\">" + "".join(body) + "</svg>")


def panel(x, key, fill=PANEL):
    stroke = TEAL if key else LINE
    return f"<rect x='{x}' y='{PY}' width='{PW}' height='{PH}' rx='14' fill='{fill}' stroke='{stroke}' stroke-width='3'/>"


def labels(left, right, size=50):
    y = 408
    return [
        f"<text x='{PX[0] + PW / 2}' y='{y}' font-size='{size}' font-weight='600' fill='{INK}' text-anchor='middle'>{left}</text>",
        f"<text x='{PX[1] + PW / 2}' y='{y}' font-size='{size}' font-weight='700' fill='{TEAL_D}' text-anchor='middle'>{right}</text>",
    ]


def arrow():
    # a short arrow in the gap between the two panels
    y = PY + PH / 2
    return (f"<circle cx='300' cy='{y}' r='21' fill='#fff' stroke='{TEAL}' stroke-width='3'/>"
            f"<path d='M290 {y} H309 M302 {y - 8} L310 {y} L302 {y + 8}' fill='none' stroke='{TEAL}' "
            "stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/>")


def cells(x, y, cols, rows, size, gap, fill, opacity=1.0):
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append(f"<rect x='{x + c * (size + gap)}' y='{y + r * (size + gap)}' width='{size}' height='{size}' "
                       f"rx='4' fill='{fill}' fill-opacity='{opacity}'/>")
    return "".join(out)


# ---------------------------------------------------------------- INSPIRE
# Idea: the big weights stay in the cloud. The sensor holds only a tiny code and rebuilds the weights.
def inspire():
    b = [panel(PX[0], False), panel(PX[1], True)]
    # left: the full weight matrix
    (size, gap, n) = (29, 6, 6)
    span = n * size + (n - 1) * gap
    b.append(cells(PX[0] + (PW - span) / 2, PY + (PH - span) / 2, n, n, size, gap, GREY, 0.8))
    # right: a sensor chip with a tiny code inside
    (cw, ch) = (168, 168)
    cx = PX[1] + (PW - cw) / 2
    cy = PY + (PH - ch) / 2
    for i in range(5):
        off = 24 + i * 30
        b.append(f"<line x1='{cx + off}' y1='{cy - 22}' x2='{cx + off}' y2='{cy}' stroke='{TEAL_D}' stroke-width='7' stroke-linecap='round'/>")
        b.append(f"<line x1='{cx + off}' y1='{cy + ch}' x2='{cx + off}' y2='{cy + ch + 22}' stroke='{TEAL_D}' stroke-width='7' stroke-linecap='round'/>")
        b.append(f"<line x1='{cx - 22}' y1='{cy + off}' x2='{cx}' y2='{cy + off}' stroke='{TEAL_D}' stroke-width='7' stroke-linecap='round'/>")
        b.append(f"<line x1='{cx + cw}' y1='{cy + off}' x2='{cx + cw + 22}' y2='{cy + off}' stroke='{TEAL_D}' stroke-width='7' stroke-linecap='round'/>")
    b.append(f"<rect x='{cx}' y='{cy}' width='{cw}' height='{ch}' rx='18' fill='{TEAL_S}' stroke='{TEAL_D}' stroke-width='6'/>")
    b.append(cells(cx + cw / 2 - 32, cy + ch / 2 - 49.5, 2, 3, 29, 6, TEAL))
    b.append(arrow())
    b += labels("cloud", "sensor")
    return page(b)


# ---------------------------------------------------------------- DeepCompress-ViT
# Idea: a big weight matrix W is stored as a small code z times the decoder weights.
def dcvit():
    b = [panel(PX[0], False), panel(PX[1], True)]
    (size, gap, n) = (25, 5, 7)
    span = n * size + (n - 1) * gap
    b.append(cells(PX[0] + (PW - span) / 2, PY + (PH - span) / 2, n, n, size, gap, GREY, 0.8))
    # right: a thin tall code, a times sign, and a short wide decoder
    (s2, g2) = (22, 5)
    tall = 7 * s2 + 6 * g2
    zx = PX[1] + 40
    zy = PY + (PH - tall) / 2
    b.append(cells(zx, zy, 2, 7, s2, g2, TEAL))
    mx = zx + 2 * s2 + g2 + 20
    my = PY + PH / 2
    b.append(f"<path d='M{mx} {my - 9} L{mx + 18} {my + 9} M{mx + 18} {my - 9} L{mx} {my + 9}' stroke='{INK}' stroke-width='5' stroke-linecap='round'/>")
    b.append(cells(mx + 36, my - (2 * s2 + g2) / 2, 4, 2, s2, g2, TEAL_D))
    b.append(arrow())
    b += labels("W", "z &#215; W<tspan font-size='30' dy='10'>D</tspan>")
    return page(b)


# ---------------------------------------------------------------- UAP
# Idea: server and clients pull the features of each class to the same anchors.
def uap():
    random.seed(4)
    colors = [TEAL, "#d97706", "#4f46e5"]
    b = [panel(PX[0], False), panel(PX[1], True)]
    centers = [(-62, -58), (64, -34), (-8, 72)]

    def dot(x, y, color, hollow):
        if hollow:
            return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='7.5' fill='#fff' stroke='{color}' stroke-width='4'/>"
        return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='9' fill='{color}'/>"

    # left: features of the three classes are mixed
    for k in range(3):
        for j in range(11):
            x = PX[0] + 30 + random.random() * (PW - 60)
            y = PY + 30 + random.random() * (PH - 60)
            b.append(dot(x, y, colors[k], j % 2 == 1))
    # right: each class sits inside its anchor
    mid_x = PX[1] + PW / 2
    mid_y = PY + PH / 2
    for k in range(3):
        (ax, ay) = (mid_x + centers[k][0], mid_y + centers[k][1])
        b.append(f"<circle cx='{ax}' cy='{ay}' r='58' fill='{colors[k]}' fill-opacity='0.10' stroke='{colors[k]}' "
                 "stroke-width='3.5' stroke-dasharray='9 7'/>")
        for j in range(11):
            while True:
                dx = random.gauss(0, 27)
                dy = random.gauss(0, 27)
                if dx * dx + dy * dy < 43 * 43:
                    break
            b.append(dot(ax + dx, ay + dy, colors[k], j % 2 == 1))
    b.append(arrow())
    b += labels("mixed", "aligned")
    return page(b)


# ---------------------------------------------------------------- MixA
# Idea: bar length = cost of the attention in one layer. Only the few critical layers stay quadratic.
def mixa():
    b = [panel(PX[0], False), panel(PX[1], True)]
    rows = 7
    (bh, gap) = (25, 12)
    top = PY + (PH - (rows * bh + (rows - 1) * gap)) / 2
    full = PW - 56
    critical = (1, 5)
    for i in range(rows):
        y = top + i * (bh + gap)
        b.append(f"<rect x='{PX[0] + 28}' y='{y}' width='{full}' height='{bh}' rx='7' fill='{GREY}' fill-opacity='0.85'/>")
        if i in critical:
            b.append(f"<rect x='{PX[1] + 28}' y='{y}' width='{full}' height='{bh}' rx='7' fill='{TEAL_D}'/>")
        else:
            b.append(f"<rect x='{PX[1] + 28}' y='{y}' width='{round(full * 0.3)}' height='{bh}' rx='7' fill='{TEAL_L}'/>")
    b.append(arrow())
    b += labels("all N&#178;", "few N&#178;")
    return page(b)


# ---------------------------------------------------------------- SSDA (a defense)
# Idea: channels with a very high spectral norm are the risky ones. SSDA sets them to zero.
def ssda():
    b = [panel(PX[0], False), panel(PX[1], True)]
    heights = [70, 96, 58, 196, 84, 64, 206, 90, 74]
    risky = (3, 6)
    (bw, gap) = (19, 8)
    span = len(heights) * bw + (len(heights) - 1) * gap
    base = PY + PH - 34
    limit = base - 128
    for k in range(2):
        x0 = PX[k] + (PW - span) / 2
        for (i, h) in enumerate(heights):
            x = x0 + i * (bw + gap)
            if i in risky:
                if k == 0:
                    b.append(f"<rect x='{x}' y='{base - h}' width='{bw}' height='{h}' rx='5' fill='{RED}'/>")
                else:
                    b.append(f"<rect x='{x}' y='{base - h}' width='{bw}' height='{h}' rx='5' fill='none' stroke='{GREY_L}' "
                             "stroke-width='3' stroke-dasharray='6 6'/>")
            else:
                color = GREY if k == 0 else TEAL
                b.append(f"<rect x='{x}' y='{base - h}' width='{bw}' height='{h}' rx='5' fill='{color}' fill-opacity='0.85'/>")
        b.append(f"<line x1='{PX[k] + 14}' y1='{limit}' x2='{PX[k] + PW - 14}' y2='{limit}' stroke='{INK}' stroke-width='3' "
                 "stroke-dasharray='10 8' stroke-linecap='round'/>")
        b.append(f"<line x1='{PX[k] + 16}' y1='{base + 3}' x2='{PX[k] + PW - 16}' y2='{base + 3}' stroke='{INK if k == 0 else TEAL_D}' "
                 "stroke-width='3' stroke-linecap='round'/>")
    # a check mark on the safe side
    (cx, cy) = (PX[1] + 52, PY + 54)
    b.append(f"<circle cx='{cx}' cy='{cy}' r='27' fill='{TEAL_D}'/>")
    b.append(f"<path d='M{cx - 12} {cy + 1} L{cx - 3} {cy + 10} L{cx + 13} {cy - 9}' fill='none' stroke='#fff' stroke-width='6' "
             "stroke-linecap='round' stroke-linejoin='round'/>")
    b.append(arrow())
    b += labels("untrusted", "secure", 46)
    return page(b)


# ---------------------------------------------------------------- DFR-TSD
# Idea: bad weather hides the sign. Clean the image first, then the detector finds the sign.
def sign(cx, cy):
    return (f"<rect x='{cx - 7}' y='{cy + 50}' width='14' height='92' fill='#8b9391'/>"
            f"<circle cx='{cx}' cy='{cy}' r='66' fill='#fff' stroke='#c62828' stroke-width='17'/>"
            f"<text x='{cx}' y='{cy + 23}' font-size='66' font-weight='700' fill='#111' text-anchor='middle'>60</text>")


def dfrtsd():
    random.seed(2)
    b = ["<defs><filter id='blur' x='-20%' y='-20%' width='140%' height='140%'><feGaussianBlur stdDeviation='5'/></filter>"
         f"<clipPath id='left'><rect x='{PX[0]}' y='{PY}' width='{PW}' height='{PH}' rx='14'/></clipPath></defs>"]
    b.append(panel(PX[0], False, "#c9cfce"))
    b.append(panel(PX[1], True, "#eaf3f7"))
    (lx, rx, cy) = (PX[0] + PW / 2, PX[1] + PW / 2, PY + 128)
    # left: the sign behind haze and rain
    b.append(f"<g clip-path='url(#left)'><g filter='url(#blur)' opacity='0.55'>{sign(lx, cy)}</g>")
    b.append(f"<rect x='{PX[0]}' y='{PY}' width='{PW}' height='{PH}' fill='#c9cfce' fill-opacity='0.45'/>")
    for _ in range(34):
        x = PX[0] + random.random() * (PW + 40)
        y = PY + random.random() * PH
        b.append(f"<line x1='{x:.0f}' y1='{y:.0f}' x2='{x - 13:.0f}' y2='{y + 34:.0f}' stroke='#f4f7f8' stroke-width='4' "
                 "stroke-linecap='round' opacity='0.9'/>")
    b.append("</g>")
    b.append(f"<rect x='{PX[0]}' y='{PY}' width='{PW}' height='{PH}' rx='14' fill='none' stroke='{LINE}' stroke-width='3'/>")
    # right: the clean image, with the detection box
    b.append(sign(rx, cy))
    b.append(f"<rect x='{rx - 88}' y='{cy - 88}' width='176' height='176' rx='10' fill='none' stroke='{TEAL}' stroke-width='7'/>")
    b.append(arrow())
    b += labels("weather", "detected", 46)
    return page(b)


PICTURES = {"inspire": inspire, "dcvit": dcvit, "uap": uap, "mixa": mixa, "ssda": ssda, "dfrtsd": dfrtsd}

if __name__ == "__main__":
    out_dir = sys.argv[1]
    for (name, fn) in PICTURES.items():
        open(f"{out_dir}/{name}.html", "w").write(fn())
        print("wrote", name)
