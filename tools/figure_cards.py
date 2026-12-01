# Makes the "figure cards" for the Publications page.
# One card = the real figure from the paper + clear labels on top + one key-idea line below.
#
# Use:  python3 tools/figure_cards.py OUT_DIR
#       -> writes one HTML file per card into OUT_DIR (1080 px wide)
# Then take a screenshot of each file with headless Chrome, trim it, and save it as
# assets/img_papers/<name>_card.png.
import os
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(SITE, "assets", "img_papers")

CSS = """
html, body { margin: 0; background: #ffffff; }
body { width: 1080px; font-family: -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif; color: #15201e; }
.card { padding: 18px 20px 20px; }
.heads { display: flex; gap: 14px; margin-bottom: 14px; }
.head { font-size: 43px; font-weight: 700; line-height: 1.15; padding: 14px 10px; border-radius: 14px; text-align: center;
        box-sizing: border-box; white-space: nowrap; }
.bad  { background: #fbeae8; color: #9f1f18; border: 3px solid #e9b4ae; }
.good { background: #e2f0ed; color: #0b5a54; border: 3px solid #0f766e; }
.ink  { background: #f3f0e8; color: #15201e; border: 3px solid #d9d4c8; }
.fig { position: relative; display: flex; }
.fig .side { position: relative; flex: none; }
.fig .side span { position: absolute; left: 50%; transform: translate(-50%, -50%) rotate(-90deg); white-space: nowrap;
                  font-size: 36px; font-weight: 700; color: #3f4d4a; }
.fig .pic { position: relative; flex: 1; min-width: 0; }
.fig img { display: block; width: 100%; height: auto; }
.fig svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
.take { margin: 20px 0 0; padding: 14px 18px 14px 22px; border-left: 10px solid #0f766e; background: #faf8f3;
        border-radius: 0 14px 14px 0; font-size: 42px; line-height: 1.22; font-weight: 600; }
"""


def note(x, y, lines, color="#0b5a54", size=36, anchor="start"):
    """Text with a white plate behind it, in the pixel units of the figure."""
    width = max(len(s) for s in lines) * size * 0.54 + 24
    height = len(lines) * size * 1.2 + 14
    left = x - 12
    if anchor == "middle":
        left = x - width / 2
    out = [f"<rect x='{left:.0f}' y='{y - size - 6:.0f}' width='{width:.0f}' height='{height:.0f}' rx='10' fill='#ffffff' "
           f"fill-opacity='0.94' stroke='{color}' stroke-width='2.5'/>"]
    for (i, s) in enumerate(lines):
        out.append(f"<text x='{x}' y='{y + i * size * 1.2:.0f}' font-size='{size}' font-weight='700' fill='{color}' "
                   f"text-anchor='{anchor}'>{s}</text>")
    return "".join(out)


def pointer(x1, y1, x2, y2, color="#0b5a54"):
    return (f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='5' stroke-linecap='round'/>"
            f"<circle cx='{x2}' cy='{y2}' r='9' fill='{color}'/>")


CARDS = {
    "inspire": {
        "img": "inspire.png", "size": (1000, 362),
        "heads": [("Usual sensor", "bad", 44), ("INSPIRE sensor", "good", 56)],
        "take": "The sensor rebuilds the weights from a tiny code.",
    },
    "uap": {
        "img": "uap.png", "size": (1000, 520),
        "heads": [("Labeled server + unlabeled clients", "ink", 100)],
        "take": "Both pull each class to the same anchor.",
    },
    "mixa": {
        "img": "mixa.png", "size": (995, 855),
        "heads": [("Quadratic: slow", "bad", 50), ("Linear: fast", "good", 50)],
        "take": "Quadratic attention only where it matters.",
    },
    "dcvit": {
        "img": "deep_compress_vit.png", "size": (1500, 1376),
        "heads": [("Three ways to shrink a ViT", "ink", 100)],
        # a soft veil over the two older methods, and a frame around the new one
        "overlay": ("<rect x='0' y='0' width='1500' height='858' fill='#ffffff' fill-opacity='0.42'/>"
                    "<rect x='4' y='866' width='1492' height='516' rx='22' fill='none' stroke='#0f766e' stroke-width='10'/>"),
        "take": "A tiny code and a decoder replace the weights. Accuracy stays high.",
    },
    "ssda": {
        "img": "ssda_threat.png", "size": (1000, 429),
        "heads": [("Usual: backdoor stays", "bad", 50), ("SSDA: backdoor gone", "good", 50)],
        "take": "SSDA makes an untrusted source model safe.",
    },
    "dfrtsd": {
        "img": "dfrtsd_weather.jpg", "size": (1000, 768),
        "heads": [("Worse weather &#8594; the sign fades", "bad", 100)],
        "take": "Clean the image first. Then find the sign.",
    },
    "spatial_averaging": {
        "img": "spatial_averaging.jpg", "size": (1020, 718),
        "heads": [("1 system: nonlinear", "bad", 50), ("100 averaged: linear", "good", 50)],
        "side": [("bistable", 25), ("chaotic", 75)],
        "take": "Many nonlinear systems, averaged, act linear.",
    },
    "temporal_averaging": {
        "img": "temporal_averaging.png", "size": (1024, 626),
        "heads": [("How fast does the past fade?", "ink", 100)],
        "overlay": (note(452, 104, ["straight line on a log scale", "= exponential decay"])
                    + pointer(444, 112, 312, 172)
                    + note(560, 372, ["below this line:", "noise of the estimate"], "#3f4d4a", 32)
                    + pointer(700, 330, 700, 252, "#3f4d4a")),
        "take": "The past fades fast, so the average is linear.",
    },
}


def card(name):
    c = CARDS[name]
    (w, h) = c["size"]
    heads = "".join(f"<div class='head {cls}' style='flex: {share} 1 0'>{label}</div>" for (label, cls, share) in c["heads"])
    side = ""
    if "side" in c:
        spans = "".join(f"<span style='top: {y}%'>{label}</span>" for (label, y) in c["side"])
        side = f"<div class='side' style='width: 54px'>{spans}</div>"
    overlay = ""
    if "overlay" in c:
        overlay = f"<svg viewBox='0 0 {w} {h}' preserveAspectRatio='none'>{c['overlay']}</svg>"
    src = "file://" + os.path.join(IMG, c["img"])
    return ("<!doctype html><meta charset='utf-8'><style>" + CSS + "</style><div class='card'>"
            f"<div class='heads'>{heads}</div>"
            f"<div class='fig'>{side}<div class='pic'><img src='{src}' alt=''>{overlay}</div></div>"
            f"<p class='take'>{c['take']}</p></div>")


if __name__ == "__main__":
    out_dir = sys.argv[1]
    for name in CARDS:
        open(os.path.join(out_dir, name + ".html"), "w").write(card(name))
        print("wrote", name)
