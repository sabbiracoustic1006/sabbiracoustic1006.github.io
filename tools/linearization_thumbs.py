# Draws the two small pictures for the linearization papers (600 x 450, white background).
# Input: sim.json from sim.py (new runs of the bistable map from the papers).
import json, math, sys

data = json.load(open(sys.argv[1]))
out_dir = sys.argv[2]

INK = "#15201e"
GREY = "#7d8986"
LINE = "#d9d4c8"
TEAL = "#0f766e"
TEAL_D = "#0b5a54"
PANEL = "#faf8f3"
FONT = "-apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
(PW, PH, PY) = (272, 300, 34)
PX = (20, 308)

def page(body):
    return ("<!doctype html><meta charset='utf-8'><style>html,body{margin:0;background:#fff}</style>"
            f"<svg xmlns='http://www.w3.org/2000/svg' width='600' height='450' viewBox='0 0 600 450' "
            f"font-family=\"{FONT}\">" + "".join(body) + "</svg>")

def panel(x, key):
    stroke = TEAL if key else LINE
    return f"<rect x='{x}' y='{PY}' width='{PW}' height='{PH}' rx='14' fill='{PANEL}' stroke='{stroke}' stroke-width='3'/>"

def labels(left, right):
    y = 408
    return [
        f"<text x='{PX[0] + PW / 2}' y='{y}' font-size='50' font-weight='600' fill='{INK}' text-anchor='middle'>{left}</text>",
        f"<text x='{PX[1] + PW / 2}' y='{y}' font-size='50' font-weight='700' fill='{TEAL_D}' text-anchor='middle'>{right}</text>",
    ]

def arrow():
    # a short arrow in the gap between the two panels
    y = PY + PH / 2
    return (f"<circle cx='300' cy='{y}' r='21' fill='#fff' stroke='{TEAL}' stroke-width='3'/>"
            f"<path d='M290 {y} H309 M302 {y - 8} L310 {y} L302 {y + 8}' fill='none' stroke='{TEAL}' "
            "stroke-width='4' stroke-linecap='round' stroke-linejoin='round'/>")

def spatial():
    b = []
    for (k, x0) in enumerate(PX):
        pairs = data["pairs1"] if k == 0 else data["pairs100"]
        lim = 8.4 if k == 0 else 10.5
        pad = 16
        def px(v, x0=x0, lim=lim):
            return x0 + PW / 2 + v / lim * (PW / 2 - pad)
        def py(v, lim=lim):
            return PY + PH / 2 - v / lim * (PH / 2 - pad)
        b.append(panel(x0, k == 1))
        b.append(f"<line x1='{x0 + 12}' y1='{PY + PH / 2}' x2='{x0 + PW - 12}' y2='{PY + PH / 2}' stroke='{LINE}' stroke-width='2'/>")
        b.append(f"<line x1='{x0 + PW / 2}' y1='{PY + 12}' x2='{x0 + PW / 2}' y2='{PY + PH - 12}' stroke='{LINE}' stroke-width='2'/>")
        color = GREY if k == 0 else TEAL
        for (a, c) in pairs:
            if abs(a) < lim and abs(c) < lim:
                b.append(f"<circle cx='{px(a):.1f}' cy='{py(c):.1f}' r='3.4' fill='{color}' fill-opacity='0.42'/>")
        if k == 0:
            # the true map of one subsystem: 10x / (1 + x^2)
            pts = []
            i = -76
            while i <= 76:
                v = i / 10
                pts.append(f"{px(v):.1f},{py(10 * v / (1 + v * v)):.1f}")
                i += 1
            b.append(f"<polyline points='{' '.join(pts)}' fill='none' stroke='{INK}' stroke-width='5' stroke-linejoin='round' stroke-linecap='round'/>")
        else:
            n = len(pairs)
            mx = sum(p[0] for p in pairs) / n
            my = sum(p[1] for p in pairs) / n
            sxy = sum((p[0] - mx) * (p[1] - my) for p in pairs)
            sxx = sum((p[0] - mx) ** 2 for p in pairs)
            slope = sxy / sxx
            icpt = my - slope * mx
            (a0, a1) = (-9.3, 9.3)
            b.append(f"<line x1='{px(a0):.1f}' y1='{py(slope * a0 + icpt):.1f}' x2='{px(a1):.1f}' y2='{py(slope * a1 + icpt):.1f}' "
                     f"stroke='{TEAL_D}' stroke-width='6' stroke-linecap='round'/>")
            print("spatial fit slope %.3f intercept %.3f" % (slope, icpt))
    b.append(arrow())
    b += labels("N = 1", "N = 100")
    return page(b)

def histogram(values, lim, bins):
    counts = [0] * bins
    for v in values:
        if -lim < v < lim:
            counts[int((v + lim) / (2 * lim) * bins)] += 1
    return counts

def temporal():
    b = []
    sets = [(data["hist1"], 8.5, 34, GREY), (data["avg5000"], 3.4, 34, TEAL)]
    for (k, x0) in enumerate(PX):
        (values, lim_sd, bins, color) = sets[k]
        if k == 1:
            n = len(values)
            mean = sum(values) / n
            sd = math.sqrt(sum((v - mean) ** 2 for v in values) / n)
            values = [(v - mean) / sd for v in values]      # in units of one standard deviation
        counts = histogram(values, lim_sd, bins)
        top = max(counts)
        pad = 18
        base = PY + PH - 26
        span = PW - 2 * pad
        b.append(panel(x0, k == 1))
        bw = span / bins
        for (i, c) in enumerate(counts):
            h = c / top * (PH - 78)
            if h > 0.5:
                b.append(f"<rect x='{x0 + pad + i * bw + 0.8:.1f}' y='{base - h:.1f}' width='{bw - 1.6:.1f}' height='{h:.1f}' "
                         f"rx='1.5' fill='{color}' fill-opacity='{0.75 if k == 0 else 0.5}'/>")
        if k == 1:
            # the Gaussian curve with the same mean and spread
            total = sum(counts)
            width = 2 * lim_sd / bins
            pts = []
            for i in range(0, 121):
                z = -lim_sd + i / 120 * 2 * lim_sd
                dens = total * width * math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
                pts.append(f"{x0 + pad + (z + lim_sd) / (2 * lim_sd) * span:.1f},{base - dens / top * (PH - 78):.1f}")
            b.append(f"<polyline points='{' '.join(pts)}' fill='none' stroke='{TEAL_D}' stroke-width='6' stroke-linejoin='round' stroke-linecap='round'/>")
        b.append(f"<line x1='{x0 + 12}' y1='{base}' x2='{x0 + PW - 12}' y2='{base}' stroke='{INK if k == 0 else TEAL_D}' stroke-width='3' stroke-linecap='round'/>")
    b.append(arrow())
    b += labels("T = 1", "T = 5000")
    return page(b)

open(out_dir + "/spatial.html", "w").write(spatial())
open(out_dir + "/temporal.html", "w").write(temporal())
