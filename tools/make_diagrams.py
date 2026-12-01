"""Build method diagrams as inline SVG and put them into the Research and Projects pages.

Mechanics only: boxes, arrows, small grids. All colours come from the site CSS variables,
so the diagrams follow light and dark mode.
"""
import math
import random
import re

W = 880


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def sub(base, s):
    # base with a small lowered index, then back to the normal line
    return f'{base}<tspan class="dg-sub" dy="3">{s}</tspan><tspan dy="-3"> </tspan>'


def text(x, y, s, cls="dg-s", anchor="middle", raw=False):
    body = s if raw else esc(s)
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{body}</text>'


def box(x, y, w, h, title, lines=(), cls="dg-box", tcls="dg-t", raw=False):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="{cls}"/>']
    n = len(lines)
    cx = x + w / 2
    total = 15 + 14 * n                     # height of the text block
    ty = y + (h - total) / 2 + 12
    out.append(text(cx, round(ty, 1), title, tcls, raw=raw))
    for i in range(n):
        out.append(text(cx, round(ty + 15 + 14 * i, 1), lines[i], "dg-s", raw=raw))
    return "\n".join(out)


def arrow(x1, y1, x2, y2, kind="ink", dashed=False):
    d = ' stroke-dasharray="5 4"' if dashed else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="dg-line dg-{kind}"'
            f'{d} marker-end="url(#dg-arrow-{kind})"/>')


def path(d, kind="ink", dashed=False):
    da = ' stroke-dasharray="5 4"' if dashed else ""
    return f'<path d="{d}" class="dg-line dg-{kind}"{da} marker-end="url(#dg-arrow-{kind})"/>'


def grid(x, y, cols, rows, cell=9, cls="dg-cell"):
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append(f'<rect x="{x + c * cell}" y="{y + r * cell}" width="{cell - 1.5}" '
                       f'height="{cell - 1.5}" rx="1" class="{cls}"/>')
    return "\n".join(out)


def panel(x, y, w, h, label, cls="dg-panel", lcls="dg-cap"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{cls}"/>\n'
            + text(x + 12, y - 7, label, lcls, anchor="start"))


def svg(h, title, desc, parts):
    body = "\n".join(parts)
    return (f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="{esc(title)}">\n'
            f'<title>{esc(title)}</title>\n<desc>{esc(desc)}</desc>\n{body}\n</svg>')


# ---------------------------------------------------------------- INSPIRE
def inspire():
    p = []
    p.append(panel(16, 30, 340, 164, "CLOUD · TRAIN ONCE"))
    p.append(panel(436, 30, 428, 164, "VISION SENSOR · EVERY FRAME", "dg-panel dg-panel-key", "dg-cap dg-kt"))
    p.append(grid(36, 70, 6, 6))
    p.append(text(63, 142, "ViT weights W"))
    p.append(arrow(96, 97, 118, 97))
    p.append(box(122, 74, 100, 46, "Compressor F"))
    p.append(arrow(226, 97, 248, 97))
    p.append(grid(254, 70, 2, 6, cls="dg-cell dg-cell-key"))
    p.append(text(263, 142, "small code z", "dg-s dg-kt"))
    p.append(text(186, 166, "F and decompressor G learn together", "dg-m"))
    p.append(text(186, 181, "loss = MSE + cross-entropy + distillation", "dg-m"))
    p.append(arrow(360, 97, 430, 97, "key"))
    p.append(text(396, 84, "only z + G", "dg-m dg-kt"))
    p.append(text(396, 116, "low", "dg-m"))
    p.append(text(396, 129, "bandwidth", "dg-m"))
    p.append(box(452, 70, 112, 54, "On-chip memory", ["holds z and G"]))
    p.append(arrow(568, 97, 586, 97))
    p.append(box(590, 70, 152, 54, "Decompress in sensor",
                 [sub("ŵ", "i") + " = " + sub("z", "i") + " · " + sub("W", "D")], "dg-key", "dg-t dg-kt", raw=True))
    p.append(arrow(746, 97, 762, 97))
    p.append(box(766, 70, 88, 54, "ViT layer i", [sub("x", "i") + " · " + sub("ŵ", "i")], raw=True))
    p.append(text(650, 158, "a silicon-photonic core next to the pixel array", "dg-m"))
    p.append(text(650, 173, "rebuilds the weights layer by layer", "dg-m"))
    return svg(206, "INSPIRE method",
               "The cloud compresses the ViT weights once. The sensor stores the small code and the "
               "decompressor, and rebuilds each layer's weights next to the pixel array.", p)


# ---------------------------------------------------------------- UAP
def cluster(cx, cy, dots_cls):
    out = []
    spots = [(cx - 44, cy - 14), (cx + 6, cy + 20), (cx + 46, cy - 18)]
    for (x, y) in spots:
        out.append(f'<circle cx="{x}" cy="{y}" r="19" class="dg-anchor"/>')
        for (dx, dy) in [(-7, -4), (5, -7), (-2, 6), (8, 5)]:
            out.append(f'<circle cx="{x + dx}" cy="{y + dy}" r="2.6" class="{dots_cls}"/>')
    return "\n".join(out)


def uap():
    p = []
    p.append(panel(16, 30, 320, 150, "SERVER · A FEW LABELED IMAGES"))
    p.append(panel(544, 30, 320, 150, "CLIENTS · UNLABELED IMAGES, OTHER DOMAINS"))
    p.append(box(32, 78, 84, 46, "Model F"))
    p.append(arrow(120, 101, 146, 101))
    p.append(cluster(232, 100, "dg-dot"))
    p.append(text(176, 166, "Stage 1: pull each class to its Gaussian anchor", "dg-s"))
    p.append(box(560, 78, 84, 46, "Model F"))
    p.append(arrow(648, 101, 674, 101))
    p.append(cluster(760, 100, "dg-dot dg-dot-key"))
    p.append(text(704, 166, "Stage 2: pull client features to the same anchors", "dg-s"))
    p.append(arrow(342, 84, 538, 84, "key"))
    p.append(text(440, 62, "model + anchors", "dg-m dg-kt"))
    p.append(text(440, 75, "(inside the weights, no extra cost)", "dg-m"))
    p.append(arrow(538, 126, 342, 126))
    p.append(text(440, 143, "client models, averaged", "dg-m"))
    p.append(text(440, 172, "repeat each round", "dg-m"))
    p.append('<circle cx="38" cy="201" r="9" class="dg-anchor"/>')
    p.append(text(54, 205, "Gaussian anchor of one class. Its mean is the classifier weight of that class.",
                  "dg-m", anchor="start"))
    return svg(214, "Unified Alignment Protocol method",
               "The server aligns labeled features of each class to a Gaussian anchor. It sends the model "
               "with the anchors inside the weights. Clients align their unlabeled features to the same anchors.", p)


# ---------------------------------------------------------------- MixA
def mixa():
    p = []
    score = [0.35, 0.9, 0.3, 0.45, 0.25, 0.8, 0.3, 0.2, 0.4, 0.28, 0.95, 0.5]   # a sketch, not data
    keep = [s >= 0.75 for s in score]
    p.append(box(16, 82, 150, 56, "Pretrained ViT", ["softmax attention", "in every layer"]))
    p.append(arrow(170, 110, 196, 110))
    p.append(text(282, 22, "1  Score each attention layer", "dg-t"))
    for i in range(12):
        y = 32 + i * 14
        w = round(150 * score[i])
        cls = "dg-bar dg-bar-key" if keep[i] else "dg-bar"
        p.append(f'<rect x="206" y="{y}" width="{w}" height="10" rx="2" class="{cls}"/>')
    p.append(text(282, 212, "importance score (sketch)", "dg-m"))
    p.append(arrow(372, 110, 398, 110))
    p.append(text(470, 22, "2  Mix the attention", "dg-t"))
    for i in range(12):
        y = 32 + i * 14
        cls = "dg-layer dg-layer-key" if keep[i] else "dg-layer"
        p.append(f'<rect x="408" y="{y}" width="124" height="10" rx="2" class="{cls}"/>')
    p.append(text(470, 212, "12 layers", "dg-m"))
    p.append('<rect x="572" y="52" width="16" height="12" rx="2" class="dg-layer dg-layer-key"/>')
    p.append(text(598, 62, "Critical layers", "dg-t dg-kt", anchor="start"))
    p.append(text(598, 79, "quadratic attention with ReLU,  O(N²d)", "dg-s", anchor="start"))
    p.append('<rect x="572" y="110" width="16" height="12" rx="2" class="dg-layer"/>')
    p.append(text(598, 120, "All other layers", "dg-t", anchor="start"))
    p.append(text(598, 137, "SteLLA: stable linear attention,  O(Nd²)", "dg-s", anchor="start"))
    p.append(text(572, 172, "No softmax in the final model.", "dg-m", anchor="start"))
    p.append(text(572, 187, "N = tokens, d = head dimension.", "dg-m", anchor="start"))
    return svg(222, "MixA method",
               "MixA scores every attention layer of a pretrained ViT. The critical layers use quadratic "
               "attention with ReLU. All other layers use SteLLA, a stable linear attention.", p)


# ---------------------------------------------------------------- DeepCompress-ViT
def dcvit():
    p = []
    p.append(panel(16, 30, 430, 164, "TRAIN · UNIFIED COMPRESSION TRAINING"))
    p.append(panel(470, 30, 394, 164, "RUN · OPTIMIZED TEST-TIME DECODING", "dg-panel dg-panel-key", "dg-cap dg-kt"))
    p.append(grid(32, 66, 6, 6))
    p.append(text(59, 138, "weights W"))
    p.append(arrow(92, 93, 110, 93))
    p.append(box(114, 70, 86, 46, "Encoder F"))
    p.append(arrow(204, 93, 222, 93))
    p.append(grid(228, 66, 2, 6, cls="dg-cell dg-cell-key"))
    p.append(text(237, 138, "code z", "dg-s dg-kt"))
    p.append(arrow(252, 93, 270, 93))
    p.append(box(274, 70, 86, 46, "Decoder G"))
    p.append(arrow(364, 93, 382, 93))
    p.append(grid(388, 66, 6, 6))
    p.append(text(415, 138, "rebuilt Ŵ"))
    p.append(text(231, 164, "one loss for F, G and the ViT:", "dg-m"))
    p.append(text(231, 179, "MSE(W, Ŵ) + cross-entropy + distillation", "dg-m"))
    p.append(text(486, 56, "Keep only the code z and the decoder weights " + sub("W", "D"), "dg-s", anchor="start", raw=True))
    p.append(box(486, 68, 214, 44, "Decode first", ["x × (z × " + sub("W", "D") + ")"], "dg-box", "dg-t", raw=True))
    p.append(arrow(704, 90, 722, 90))
    p.append(box(726, 72, 124, 36, "extra FLOPs", [], "dg-box dg-box-bad", "dg-t dg-bt"))
    p.append(box(486, 124, 214, 44, "Multiply first (ours)", ["(x × z) × " + sub("W", "D")], "dg-key", "dg-t dg-kt", raw=True))
    p.append(arrow(704, 146, 722, 146, "key"))
    p.append(box(726, 128, 124, 36, "no extra FLOPs", [], "dg-key", "dg-t dg-kt"))
    p.append(text(668, 185, "same output: matrix multiplication is associative", "dg-m"))
    return svg(206, "DeepCompress-ViT method",
               "An encoder and a decoder are trained with the ViT loss to store the weights as a small code. "
               "At run time the input is multiplied by the code first, then by the decoder weights.", p)


# ---------------------------------------------------------------- SSDA (a defense)
def ssda():
    p = []
    p.append(box(16, 92, 150, 54, "Source model", ["from an untrusted owner"], "dg-box dg-box-bad"))
    p.append(path("M170 108 C 196 108, 190 55, 216 55"))
    p.append(path("M170 130 C 196 130, 190 175, 216 175", "key"))
    p.append(box(220, 30, 214, 50, "Auxiliary target model", ["adapted as usual, not compressed"]))
    p.append(arrow(438, 55, 492, 55))
    p.append(box(496, 30, 130, 50, "Pseudo labels"))
    p.append(arrow(561, 84, 561, 146))
    p.append(text(569, 119, "knowledge transfer", "dg-m", anchor="start"))
    p.append(box(220, 150, 214, 50, "SSDC: compress once", ["zero channels with a high spectral norm"], "dg-key", "dg-t dg-kt"))
    for i in range(12):
        risky = i in (3, 8)
        cls = "dg-layer dg-chan-off" if risky else "dg-layer"
        p.append(f'<rect x="{243 + i * 14}" y="208" width="10" height="14" rx="2" class="{cls}"/>')
    p.append(text(327, 236, "channels: the two marked ones are set to zero", "dg-m"))
    p.append(arrow(438, 175, 472, 175, "key"))
    p.append(box(476, 150, 170, 50, "Primary target model",
                 ["loss: " + sub("L", "KT") + " + λ · " + sub("L", "snorm")], "dg-key", "dg-t dg-kt", raw=True))
    p.append(arrow(650, 175, 684, 175, "key"))
    p.append(box(688, 150, 176, 50, "Secure target model", ["safe and still accurate"], "dg-key", "dg-t dg-kt"))
    p.append(text(776, 222, "spectral norm penalty keeps", "dg-m"))
    p.append(text(776, 236, "risky channels quiet in training", "dg-m"))
    return svg(246, "SSDA method",
               "SSDA sets source channels with a high spectral norm to zero. The primary target model then learns "
               "from pseudo labels of an auxiliary model, with a spectral norm penalty.", p)


# ---------------------------------------------------------------- DFR-TSD
def dfrtsd():
    p = []
    y = 74
    p.append(box(16, y, 112, 56, "Road image", ["rain, haze, snow,", "dirty lens, blur"]))
    p.append(arrow(132, y + 28, 156, y + 28))
    p.append(box(160, y, 150, 56, "Challenge classifier", ["which problem is it?"]))
    p.append(arrow(314, y + 28, 338, y + 28))
    p.append(f'<rect x="352" y="{y - 10}" width="150" height="56" rx="8" class="dg-key dg-stack"/>')
    p.append(f'<rect x="347" y="{y - 5}" width="150" height="56" rx="8" class="dg-key dg-stack"/>')
    p.append(box(342, y, 150, 56, "Enhance-Net", ["one net per challenge"], "dg-key", "dg-t dg-kt"))
    p.append(arrow(506, y + 28, 530, y + 28))
    p.append(box(534, y, 140, 56, "Sign localizer", ["SegU-Net mask"]))
    p.append(arrow(678, y + 28, 702, y + 28))
    p.append(box(706, y, 158, 56, "Sign classifier", ["sign type + position"]))
    p.append(path(f"M235 {y - 4} C 235 26, 604 26, 604 {y - 4}", "ink", dashed=True))
    p.append(text(420, 30, "no challenge: skip the enhancement", "dg-m"))
    p.append(text(420, 160, "Enhance-Net is trained to restore the sign regions,", "dg-m dg-kt"))
    p.append(text(420, 175, "with the detection loss in the loop.", "dg-m dg-kt"))
    return svg(190, "DFR-TSD method",
               "A classifier names the weather challenge. The matching Enhance-Net cleans the image. "
               "Then the sign is located and classified.", p)


# ---------------------------------------------------------------- Linearizing effect of averaging
def bar(ch):
    # a letter with a bar on top (the averaged signal)
    return ch + "̄"


def bistable_step(x):
    # the bistable map used in both papers: x(t+1) = 10 x / (1 + x^2) + w,  w ~ N(0, 1)
    return 10 * x / (1 + x * x) + random.gauss(0, 1)


def population_pairs(n, dots, burn=40):
    """One dot = one population of n independent copies: (average now, average one step later)."""
    out = []
    for _ in range(dots):
        now = 0.0
        nxt = 0.0
        for _ in range(n):
            x = random.gauss(0, 3)
            for _ in range(burn):
                x = bistable_step(x)
            now += x
            nxt += bistable_step(x)
        out.append((now / math.sqrt(n), nxt / math.sqrt(n)))
    return out


def scatter(x, y, w, h, pairs, key=False):
    """A small scatter plot in its own frame. Returns the SVG and the map from data to pixels."""
    lim = 1.08 * max(max(abs(a), abs(b)) for (a, b) in pairs)
    pad = 8

    def px(a):
        return round(x + pad + (a + lim) / (2 * lim) * (w - 2 * pad), 1)

    def py(b):
        return round(y + h - pad - (b + lim) / (2 * lim) * (h - 2 * pad), 1)

    frame = "dg-plot dg-plot-key" if key else "dg-plot"
    dot = "dg-dot dg-dot-key dg-pt" if key else "dg-dot dg-pt"
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{frame}"/>',
           f'<line x1="{x + 4}" y1="{py(0)}" x2="{x + w - 4}" y2="{py(0)}" class="dg-axis"/>',
           f'<line x1="{px(0)}" y1="{y + 4}" x2="{px(0)}" y2="{y + h - 4}" class="dg-axis"/>']
    for (a, b) in pairs:
        out.append(f'<circle cx="{px(a)}" cy="{py(b)}" r="1.7" class="{dot}"/>')
    return "\n".join(out), px, py, lim


def fit_line(pairs):
    # least-squares line through the dots
    n = len(pairs)
    mx = sum(a for (a, b) in pairs) / n
    my = sum(b for (a, b) in pairs) / n
    sxx = sum((a - mx) ** 2 for (a, b) in pairs)
    sxy = sum((a - mx) * (b - my) for (a, b) in pairs)
    slope = sxy / sxx
    return slope, my - slope * mx


def spatial():
    random.seed(7)                      # same dots on every build
    xb = bar("x")
    wb = bar("w")
    p = []
    y, h = 44, 62
    p.append(f'<rect x="26" y="{y - 10}" width="184" height="{h}" rx="8" class="dg-box dg-stack"/>')
    p.append(f'<rect x="21" y="{y - 5}" width="184" height="{h}" rx="8" class="dg-box dg-stack"/>')
    p.append(box(16, y, 184, h, "N nonlinear subsystems",
                 [sub("x", "i") + "(t+1) = f(" + sub("x", "i") + "(t), " + sub("w", "i") + "(t))",
                  "independent, same f"], raw=True))
    p.append(arrow(214, y + 31, 236, y + 31))
    p.append(box(240, y, 178, h, "Spatial average",
                 [xb + "(t) = (1/√N) · Σ " + sub("x", "i") + "(t)", "mean removed first"], raw=True))
    p.append(arrow(422, y + 31, 444, y + 31, "key"))
    p.append(box(448, y, 196, h, "Central limit theorem",
                 [xb + "(t), " + xb + "(t+1), " + wb + "(t) become", "jointly Gaussian as N → ∞"],
                 "dg-key", "dg-t dg-kt"))
    p.append(arrow(648, y + 31, 670, y + 31, "key"))
    p.append(box(674, y, 190, h, "Linear dynamics",
                 ["E[" + xb + "(t+1) | " + xb + "(t), " + wb + "(t)]",
                  "→ A(t) " + xb + "(t) + B(t) " + wb + "(t)"], "dg-key", "dg-t dg-kt"))
    p.append(text(864, y + h + 16, "time-varying at first, time-invariant in steady state", "dg-m", anchor="end"))

    # bottom row: the effect in a simulation
    py0, ph, pw = 158, 112, 150
    p.append(text(16, py0 + 12, "The effect, simulated", "dg-t", anchor="start"))
    p.append(text(16, py0 + 31, "Each subsystem is the bistable map", "dg-s", anchor="start"))
    p.append(text(16, py0 + 46, "x(t+1) = 10 x(t) / (1 + x(t)²) + w(t).", "dg-s", anchor="start"))
    p.append(text(16, py0 + 68, "One dot = one population.", "dg-m", anchor="start"))
    p.append(text(16, py0 + 82, "Across: its average now, " + xb + "(t).", "dg-m", anchor="start"))
    p.append(text(16, py0 + 96, "Up: its average one step later, " + xb + "(t+1).", "dg-m", anchor="start"))
    xs = [270, 474, 678]
    sizes = [1, 10, 100]
    for i in range(3):
        pairs = population_pairs(sizes[i], 220)
        key = sizes[i] == 100
        (plot, px, py, lim) = scatter(xs[i], py0, pw, ph, pairs, key)
        p.append(plot)
        cls = "dg-t dg-kt" if key else "dg-t"
        p.append(text(xs[i] + pw / 2, py0 - 8, "N = " + str(sizes[i]), cls))
        if key:
            (slope, icpt) = fit_line(pairs)
            a = 0.92 * lim
            p.append(f'<line x1="{px(-a)}" y1="{py(-a * slope + icpt)}" x2="{px(a)}" y2="{py(a * slope + icpt)}" class="dg-fit"/>')
        if i < 2:
            p.append(arrow(xs[i] + pw + 12, py0 + ph / 2, xs[i + 1] - 12, py0 + ph / 2))
    p.append(text(xs[0] + pw / 2, py0 + ph + 16, "two tilted clouds: nonlinear", "dg-m"))
    p.append(text(xs[1] + pw / 2, py0 + ph + 16, "the clouds merge", "dg-m"))
    p.append(text(xs[2] + pw / 2, py0 + ph + 16, "one straight line fits: linear", "dg-m dg-kt"))
    return svg(292, "Linearizing effect of spatial averaging",
               "N independent nonlinear subsystems are averaged. By the central limit theorem the average now and "
               "the average one step later become jointly Gaussian, so the average follows linear dynamics. "
               "A simulation shows two tilted clouds for one subsystem and one straight cloud for 100.", p)


def temporal():
    random.seed(15)                     # same trajectory on every build
    xb = bar("x")
    wb = bar("w")
    p = []
    y, h = 34, 62
    p.append(box(16, y, 168, h, "One nonlinear system",
                 ["x(t+1) = f(x(t), w(t))", "noise w, bounded variance"]))
    p.append(arrow(188, y + 31, 206, y + 31))
    p.append(box(210, y, 206, h, "Temporal average",
                 [xb + "(t) = (1/√T) · Σ x(τ),  τ = t … t+T−1", "a low-pass filter of width T"]))
    p.append(arrow(420, y + 31, 438, y + 31, "key"))
    p.append(box(442, y, 208, h, "New central limit theorem",
                 ["for exponentially ρ-mixing", "sequences, stationary or not"], "dg-key", "dg-t dg-kt"))
    p.append(arrow(654, y + 31, 672, y + 31, "key"))
    p.append(box(676, y, 188, h, "Linear, time-invariant",
                 ["E[" + xb + "(t+1) | " + xb + "(t), " + wb + "(t)]",
                  "→ A " + xb + "(t) + B " + wb + "(t)  as T → ∞"], "dg-key", "dg-t dg-kt"))

    # left plot: one trajectory of the bistable map, with the averaging window
    (ax, ay, aw, ah) = (16, 150, 430, 104)
    steps = 240
    x = 3.0
    tr = []
    for _ in range(steps):
        x = bistable_step(x)
        tr.append(x)
    lim = 1.1 * max(abs(v) for v in tr)

    def tx(i):
        return round(ax + 8 + i / (steps - 1) * (aw - 16), 1)

    def ty(v):
        return round(ay + ah / 2 - v / lim * (ah / 2 - 8), 1)

    (w0, w1) = (96, 156)                # the window: T = 60 steps
    p.append(text(ax, ay - 10, "THE SIGNAL · ONE RUN OF THE BISTABLE MAP", "dg-cap", anchor="start"))
    p.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="6" class="dg-plot"/>')
    p.append(f'<rect x="{tx(w0)}" y="{ay + 3}" width="{round(tx(w1) - tx(w0), 1)}" height="{ah - 6}" rx="3" class="dg-win"/>')
    p.append(f'<line x1="{ax + 4}" y1="{ty(0)}" x2="{ax + aw - 4}" y2="{ty(0)}" class="dg-axis"/>')
    pts = " ".join(f"{tx(i)},{ty(tr[i])}" for i in range(steps))
    p.append(f'<polyline points="{pts}" class="dg-trace"/>')
    mid = round((tx(w0) + tx(w1)) / 2, 1)
    p.append(text(mid, ay + 15, "window of T steps", "dg-m dg-kt"))
    p.append(arrow(round(tx(w1) + 6, 1), ay + ah - 12, round(tx(w1) + 40, 1), ay + ah - 12, "key"))
    p.append(text(ax + aw - 8, ay + ah + 15, "time t", "dg-m", anchor="end"))
    p.append(text(ax, ay + ah + 15, "The window slides. A wider window gives more linear dynamics.", "dg-m", anchor="start"))

    # right plot: the assumption, as a sketch
    (bx, by, bw, bh) = (500, 150, 222, 104)
    p.append(text(bx, by - 10, "THE ASSUMPTION · EXPONENTIAL ρ-MIXING (SKETCH)", "dg-cap", anchor="start"))
    p.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="6" class="dg-plot dg-plot-key"/>')
    curve = []
    for i in range(0, 41):
        n = i / 40
        v = 0.86 ** (n * 40 / 2.2)      # C·r^n, only the shape matters
        curve.append(f"{round(bx + 12 + n * (bw - 24), 1)},{round(by + bh - 10 - v * (bh - 22), 1)}")
    p.append(f'<polyline points="{" ".join(curve)}" class="dg-fit"/>')
    p.append(f'<line x1="{bx + 8}" y1="{by + bh - 10}" x2="{bx + bw - 8}" y2="{by + bh - 10}" class="dg-axis"/>')
    p.append(text(bx + 70, by + 30, "ρ(n) ≤ C · rⁿ", "dg-t dg-kt", anchor="start"))
    p.append(text(bx + bw - 8, by + bh + 15, "n = steps apart", "dg-m", anchor="end"))
    p.append(text(736, by + 20, "Samples that are", "dg-s", anchor="start"))
    p.append(text(736, by + 35, "far apart in time", "dg-s", anchor="start"))
    p.append(text(736, by + 50, "are almost", "dg-s", anchor="start"))
    p.append(text(736, by + 65, "independent.", "dg-s", anchor="start"))
    p.append(text(736, by + 87, "Then the sum over", "dg-m", anchor="start"))
    p.append(text(736, by + 101, "a window behaves", "dg-m", anchor="start"))
    p.append(text(736, by + 115, "like an i.i.d. sum.", "dg-m", anchor="start"))
    return svg(282, "Linearizing effect of temporal averaging",
               "One nonlinear system is averaged over a sliding window of T steps, which is a low-pass filter. "
               "If the dependence between samples decays exponentially with their distance in time, a new central "
               "limit theorem applies, and the averaged signal follows linear time-invariant dynamics as T grows.", p)



# ================================================================ PROJECTS PAGE
def chain(items, y, h, gap=26, x0=None):
    """A left-to-right row of boxes with arrows. items = (width, title, lines, is_key)."""
    total = sum(i[0] for i in items) + gap * (len(items) - 1)
    x = (W - total) / 2 if x0 is None else x0
    out = []
    for n in range(len(items)):
        (w, title, lines, key) = items[n]
        if key:
            out.append(box(round(x), y, w, h, title, lines, "dg-key", "dg-t dg-kt"))
        else:
            out.append(box(round(x), y, w, h, title, lines))
        if n < len(items) - 1:
            nxt_key = items[n + 1][3]
            kind = "ink"
            if key and nxt_key:
                kind = "key"
            out.append(arrow(round(x + w + 4), y + h / 2, round(x + w + gap - 4), y + h / 2, kind))
        x += w + gap
    return "\n".join(out)


def ebay25():
    p = []
    p.append(chain([
        (104, "Labeled titles", ["5,000, German", "car parts"], False),
        (168, "Clean the labels", ["5 folds × 7 seeds: a span", "no run predicts becomes O"], True),
        (146, "Train DeBERTa-v3", ["small, base, large", "5 folds each"], False),
        (146, "Threshold per class", ["tuned on the", "held-out fold"], True),
        (168, "Vote", ["majority votes, then the", "overlap of 2 ensembles"], True),
    ], 40, 66))
    p.append(text(440, 136, "Metric F0.2: a wrong tag costs much more than a missed tag.", "dg-s"))
    p.append(text(440, 152, "The three marked steps remove false positives.", "dg-s dg-kt"))
    return svg(168, "eBay 2025 method",
               "Labels are cleaned with out-of-fold predictions. DeBERTa-v3 models are trained on folds. "
               "A threshold per class and ensemble votes keep only confident tags.", p)


def ebay24():
    p = []
    p.append(chain([
        (96, "eBay listing", ["raw HTML"], False),
        (92, "HTML to text", [], False),
        (148, "Clean the text", ["Qwen2.5-32B-Instruct", "removes the noise"], True),
        (166, "Fine-tune with LoRA", ["Mistral-Nemo, Qwen2.5-14B", "k folds each"], True),
        (106, "Majority vote", ["over the k-fold", "models"], False),
        (128, "Fitment data", ["the vehicles that", "the part fits"], False),
    ], 36, 66, gap=22))
    return svg(138, "eBay 2024 method",
               "The listing HTML becomes text. An LLM cleans the text. Two LLMs are fine-tuned with LoRA on k folds. "
               "A majority vote gives the fitment data.", p)


def ebay23():
    p = []
    y, h = 50, 58
    p.append(text(16, 26, "Runs once for XLM-RoBERTa-large and once for German ELECTRA-large, 10 folds each.", "dg-m", anchor="start"))
    p.append(box(12, y, 120, h, "Labeled titles", ["5,000"]))
    p.append(arrow(136, y + 29, 156, y + 29))
    p.append(box(160, y, 120, h, "Teachers", ["one per fold"]))
    p.append(arrow(284, y + 29, 304, y + 29))
    p.append(box(308, y, 124, h, "Pseudo labels", ["teachers tag the", "unlabeled titles"]))
    p.append(arrow(436, y + 29, 456, y + 29, "key"))
    p.append(box(460, y, 150, h, "Uncertainty filter", ["MC dropout finds", "the unsure titles"], "dg-key", "dg-t dg-kt"))
    p.append(arrow(614, y + 29, 634, y + 29, "key"))
    p.append(box(638, y, 110, h, "Students", ["one per fold"]))
    p.append(arrow(752, y + 29, 772, y + 29))
    p.append(box(776, y, 92, h, "Ensemble", ["20 students,", "weighted"]))
    p.append(box(308, 152, 124, 48, "Unlabeled titles", ["10 million"]))
    p.append(arrow(370, 148, 370, y + h + 4))
    p.append(text(535, 128, "the model predicts many times;", "dg-m dg-kt"))
    p.append(text(535, 142, "if the answers change, the title is dropped", "dg-m dg-kt"))
    p.append(path(f"M72 {y + h + 2} L72 220 L693 220 L693 {y + h + 6}", "ink", dashed=True))
    p.append(text(560, 213, "the labeled titles also train the students", "dg-m"))
    return svg(234, "eBay 2023 method",
               "Teachers tag the unlabeled titles. MC dropout finds the titles where a teacher is unsure, and those are "
               "dropped. Students learn from the rest and from the labeled titles. An ensemble gives the final tags.", p)


def pacman():
    p = []
    p.append(box(16, 82, 130, 60, "Game screen", ["last 4 frames,", "84×84, gray"]))
    p.append(arrow(150, 112, 172, 112))
    p.append(box(176, 82, 130, 60, "CNN body", ["shared by", "all heads"]))
    p.append(path("M310 104 C 326 104, 320 46, 336 46"))
    p.append(arrow(310, 112, 336, 112, "key"))
    p.append(path("M310 120 C 326 120, 320 178, 336 178", "key"))
    p.append(box(340, 22, 204, 48, "Q-head", ["DDQN or Dueling DDQN, 9 moves"]))
    p.append(box(340, 88, 204, 48, "Helper head 1", ["are the ghosts scared?"], "dg-key", "dg-t dg-kt"))
    p.append(box(340, 154, 204, 48, "Helper head 2", ["how many power pills are left?"], "dg-key", "dg-t dg-kt"))
    p.append(box(640, 18, 224, 56, "Shaped reward", ["no progress: −1", "life lost: −200"], "dg-key", "dg-t dg-kt"))
    p.append(arrow(636, 46, 548, 46, "key"))
    p.append(text(592, 38, "trains Q", "dg-m dg-kt"))
    p.append(box(640, 112, 224, 66, "Free labels", ["read from the reward stream,", "no hand labels"]))
    p.append(path("M636 136 C 600 136, 590 112, 548 112", "ink", dashed=True))
    p.append(path("M636 154 C 600 154, 590 178, 548 178", "ink", dashed=True))
    return svg(214, "Ms. Pac-Man method",
               "The last four game frames go through a shared CNN. A Q-head picks the move. Two helper heads predict "
               "the ghost state and the power pills left. The reward separates no progress from a lost life.", p)


DIAGRAMS = {
    "inspire": (inspire, "The cloud compresses the weights once. The sensor keeps only the small code z and the "
                         "decompressor G, and rebuilds the weights of each layer next to the pixels."),
    "uap": (uap, "Server and clients take turns. Both pull the features of each class to the same Gaussian anchors, "
                 "so labeled and unlabeled data agree."),
    "mixa": (mixa, "MixA scores each attention layer of a pretrained ViT. Critical layers keep quadratic attention; "
                   "all other layers get SteLLA, a stable linear attention."),
    "dcvit": (dcvit, "An encoder and a decoder learn with the ViT loss to store the weights as a small code z. "
                     "At run time the input meets z first, so decoding adds no extra work."),
    "ssda": (ssda, "SSDA sets the source channels with a high spectral norm to zero. Then the target model learns from "
                   "the pseudo labels of a second model, with a spectral norm penalty."),
    "dfrtsd": (dfrtsd, "A classifier names the weather problem. The matching Enhance-Net cleans the image. "
                       "Then the sign is located and classified."),
    "temporal": (temporal, "A low-pass filter is an average over time. If samples far apart in time are almost "
                           "independent, a new central limit theorem makes the averaged signal follow linear, "
                           "time-invariant dynamics."),
    "spatial": (spatial, "Average N independent nonlinear subsystems. The central limit theorem makes the average "
                         "Gaussian. For jointly Gaussian signals, the best prediction of the next value is "
                         "linear. The dots come from a new run of the bistable map from the paper."),
    "ebay25": (ebay25, "The metric punishes a wrong tag much more than a missed tag. So three steps remove false "
                       "positives: label cleaning, a threshold per class, and votes."),
    "ebay24": (ebay24, "An LLM cleans the listing text. Two LLMs are fine-tuned with LoRA on k folds. "
                       "A majority vote gives the final answer."),
    "ebay23": (ebay23, "Teachers tag the unlabeled titles. Titles where a teacher is unsure are dropped. "
                       "Students learn from the rest, and an ensemble gives the final tags."),
    "pacman": (pacman, "Two changes to the baseline: a reward that separates no progress from a lost life, "
                       "and two helper heads that make the network see the ghost state."),
}

# which diagrams go on which page
PAGES = {
    "publications/index.html": ["inspire", "uap", "mixa", "dcvit", "ssda", "temporal", "spatial", "dfrtsd"],
    "projects/index.html": ["ebay25", "ebay24", "ebay23", "pacman"],
}

DEFS = ('<svg class="dg-defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>\n'
        + "\n".join(
            f'<marker id="dg-arrow-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" class="dg-head dg-{k}"/></marker>'
            for k in ("ink", "key", "bad"))
        + "\n</defs></svg>")


def figure(key):
    fn, cap = DIAGRAMS[key]
    return (f'<!-- method:{key} -->\n<figure class="method">\n<p class="method-label">Method</p>\n'
            f'<div class="method-scroll">\n{fn()}\n</div>\n<figcaption>{esc(cap)}</figcaption>\n</figure>\n'
            f'<!-- /method:{key} -->')


def build(html_path, keys):
    s = open(html_path).read()
    # shared arrow heads, once, right after <main ...>
    s = re.sub(r'<!-- dg-defs -->.*?<!-- /dg-defs -->\n?', '', s, flags=re.S)
    s = s.replace('<main id="main" class="sa-wrap">',
                  '<main id="main" class="sa-wrap">\n<!-- dg-defs -->' + DEFS + '<!-- /dg-defs -->', 1)
    for key in keys:
        block = figure(key)
        pat = re.compile(rf'<!-- method:{key} -->.*?<!-- /method:{key} -->', re.S)
        assert len(pat.findall(s)) == 1, key
        s = pat.sub(lambda m: block, s)
    open(html_path, "w").write(s)
    print(html_path, "->", ", ".join(keys))


if __name__ == "__main__":
    # run from the site folder:  python3 tools/make_diagrams.py
    for (page, keys) in PAGES.items():
        build(page, keys)
