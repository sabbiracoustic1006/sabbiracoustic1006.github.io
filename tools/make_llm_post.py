# Builds the article blogs/llm-in-cuda.html from the real results and the real kernel files
# of the lab folder (default: ~/projects/llm-cuda-lab). Nothing is typed by hand twice:
# numbers come from results/*.json, code blocks come from kernels/*.cu.
#
# Use:  python3 tools/make_llm_post.py [LAB_DIR]
import html
import json
import os
import re
import sys

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/projects/llm-cuda-lab")
REPO = "https://github.com/sabbiracoustic1006/llm-cuda-lab"


def load(name, folder="results"):
    path = os.path.join(LAB, folder, name)
    if not os.path.exists(path):
        return None
    return json.load(open(path))


def esc(s):
    return html.escape(str(s), quote=False)


# ---------------------------------------------------------------- code blocks from the real files
def wrap_signature(text, width=92):
    """If the first line (the function signature) is too wide for the page, break it at commas."""
    lines = text.split("\n")
    first = lines[0]
    if len(first) <= width or "(" not in first:
        return text
    open_at = first.index("(") + 1
    pad = " " * open_at
    out = []
    row = first[:open_at]
    for arg in first[open_at:].split(", "):
        piece = arg if row.endswith("(") or row == pad else ", " + arg
        if len(row) + len(piece) > width and row.strip():
            out.append(row + ",")
            row = pad + arg
        else:
            row += piece
    out.append(row)
    return "\n".join(out + lines[1:])


def c_function(path, name):
    """The text of one function of a .cu file: from its first line to the closing brace in column 0."""
    src = open(os.path.join(LAB, path)).read()
    m = re.search(r"^[^\n/]*\b" + re.escape(name) + r"\s*\([^)]*\)\s*\{.*?^\}", src, re.S | re.M)
    assert m, f"{name} not found in {path}"
    text = m.group(0)
    brace = text.index("{")
    signature = " ".join(text[:brace].split())          # the signature on one line, also if the file wraps it
    return wrap_signature(signature + " " + text[brace:])


def py_block(path, start, end):
    """Lines of a Python file from the line that starts with `start` up to (not including) `end`."""
    lines = open(os.path.join(LAB, path)).read().split("\n")
    i = next(k for (k, line) in enumerate(lines) if line.startswith(start))
    j = next(k for (k, line) in enumerate(lines) if k > i and line.startswith(end))
    return "\n".join(lines[i:j]).rstrip()


def code(text, label):
    """A code block. Comments get their own colour: // in CUDA files, # in Python files."""
    mark = "#" if (".py" in label or "PyTorch" in label) else "//"
    lines = []
    for line in esc(text).split("\n"):
        at = line.find(mark)
        if at >= 0 and not (mark == "#" and line.lstrip().startswith("#include")):
            line = line[:at] + '<span class="cm">' + line[at:] + "</span>"
        lines.append(line)
    return (f'<figure class="post-code"><figcaption>{esc(label)}</figcaption>'
            f'<pre><code>{chr(10).join(lines)}</code></pre></figure>')


# ---------------------------------------------------------------- small charts (inline SVG)
def line_chart(series, x_label, y_label, y_min=None, y_max=None, width=680, height=250, y_fmt="{:.2f}"):
    """series: list of (name, [(x, y), ...], css class). Returns an SVG."""
    (left, right, top, bottom) = (52, 16, 30, 40)
    xs = [p[0] for (_, pts, _) in series for p in pts]
    ys = [p[1] for (_, pts, _) in series for p in pts]
    (x0, x1) = (0, max(xs))                              # steps start at 0: round tick labels
    lo = min(ys) if y_min is None else y_min
    hi = max(ys) if y_max is None else y_max
    if hi == lo:
        hi = lo + 1

    def px(x):
        return round(left + (x - x0) / (x1 - x0) * (width - left - right), 1)

    def py(y):
        return round(top + (hi - y) / (hi - lo) * (height - top - bottom), 1)

    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(y_label)} against {esc(x_label)}">']
    for k in range(5):
        y = lo + (hi - lo) * k / 4
        out.append(f'<line x1="{left}" y1="{py(y)}" x2="{width - right}" y2="{py(y)}" class="ch-grid"/>')
        out.append(f'<text x="{left - 8}" y="{py(y) + 4}" class="ch-t" text-anchor="end">{y_fmt.format(y)}</text>')
    for k in range(5):
        x = x0 + (x1 - x0) * k / 4
        out.append(f'<text x="{px(x)}" y="{height - bottom + 16}" class="ch-t" text-anchor="middle">{round(x)}</text>')
    out.append(f'<text x="{(left + width - right) / 2}" y="{height - 6}" class="ch-t" text-anchor="middle">{esc(x_label)}</text>')
    out.append(f'<text x="12" y="13" class="ch-t" text-anchor="start">{esc(y_label)}</text>')
    legend_x = width - right - 8
    for (k, (name, pts, cls)) in enumerate(series):
        path = " ".join(f"{px(x)},{py(y)}" for (x, y) in pts)
        out.append(f'<polyline points="{path}" class="ch-line {cls}"/>')
        if len(pts) <= 12:
            for (x, y) in pts:
                out.append(f'<circle cx="{px(x)}" cy="{py(y)}" r="3.2" class="ch-dot {cls}"/>')
        if name:
            out.append(f'<text x="{legend_x}" y="{top + 14 + k * 16}" class="ch-t ch-legend {cls}" text-anchor="end">{esc(name)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def smooth(values, window):
    """Mean of the last `window` values, as (step, mean) points. Starts at the first full window."""
    out = []
    for i in range(window - 1, len(values)):
        part = values[i - window + 1:i + 1]
        out.append((i + 1, sum(part) / len(part)))
    return out


def big(value):
    """A perplexity as short text: 9.56, or 1.5 million."""
    if value >= 1e6:
        return f"{value / 1e6:.1f} million" if value < 1e7 else f"{value / 1e6:.0f} million"
    if value >= 1000:
        return f"{value:,.0f}"
    return f"{value:.2f}"


def bar_chart(rows, cap, unit="", width=680):
    """rows: list of (label, value, kind) with kind in 'base' | 'ok' | 'broken'. Bars longer than cap are cut."""
    (left, right, row_h, top) = (150, 190, 30, 6)
    height = top + row_h * len(rows) + 6
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Bar chart">']
    for (k, (label, value, kind)) in enumerate(rows):
        y = top + k * row_h
        w = min(value, cap) / cap * (width - left - right)
        out.append(f'<text x="{left - 10}" y="{y + 18}" class="ch-t ch-name" text-anchor="end">{esc(label)}</text>')
        out.append(f'<rect x="{left}" y="{y + 5}" width="{round(w, 1)}" height="{row_h - 12}" rx="3" class="ch-bar ch-{kind}"/>')
        shown = big(value)
        note = " = broken" if kind == "broken" else ""
        out.append(f'<text x="{round(left + w + 8, 1)}" y="{y + 18}" class="ch-t ch-val ch-{kind}" text-anchor="start">{shown}{unit}{note}</text>')
    out.append("</svg>")
    return "\n".join(out)


def figure(svg, caption):
    return f'<figure class="post-fig"><div class="post-fig-scroll">{svg}</div><figcaption>{caption}</figcaption></figure>'


def table(head, rows):
    out = ['<div class="post-table-scroll"><table class="post-table"><thead><tr>']
    out += [f"<th>{h}</th>" for h in head]
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def kpis(items):
    cells = "".join(f'<li><b>{esc(v)}</b><span>{esc(k)}</span></li>' for (k, v) in items)
    return f'<ul class="post-kpis">{cells}</ul>'


def pct(x):
    return f"{100 * x:.1f}%"


# ---------------------------------------------------------------- sections
def section_setup(quant):
    model = quant["model"].split("/")[-1]
    bridge = '''# cuda_lib.py (short form)
subprocess.run(["nvcc", "-O3", "-shared", "-Xcompiler", "-fPIC", "-o", "libkernels.so", *cu_files])
lib = ctypes.CDLL("libkernels.so")

def ptr(t):                               # PyTorch owns the GPU memory.
    return ctypes.c_void_p(t.data_ptr())  # The kernel gets the raw address.

lib.quant_int8(ptr(w), ptr(q), ptr(scales), group_size, n)'''
    return f'''
<section id="setup">
<h2>The setup</h2>
<p>One model, one GPU, one rule. The model is <b>{esc(model)}</b> ({quant["params_billion"]} billion parameters). The GPU is one
NVIDIA L4 (24 GB) on Google Colab. The rule: the part that makes each method what it is must be <b>my own CUDA kernel</b>,
not a library call.</p>
<p>The kernels live in plain <code>.cu</code> files. <code>nvcc</code> builds them into one shared library. Python calls them
with the memory address of a PyTorch tensor, so there is no copy. PyTorch still does the heavy matrix products of the frozen
model and the optimizer step.</p>
{code(bridge, "How a kernel is called from PyTorch")}
<p><b>Every kernel is checked against PyTorch</b> on random inputs before it is used: same output, same gradient, to about 6 digits.
The checks are in <a href="{REPO}/blob/main/test_kernels.py" target="_blank" rel="noopener">test_kernels.py</a>.</p>
</section>'''


def section_quant(quant):
    rows = quant["rows"]
    by = {r["name"]: r for r in rows}
    base = by["FP16 (baseline)"]
    chart_rows = []
    for r in rows:
        kind = "base" if r["bits"] == 16 else ("broken" if r["perplexity"] > 100 else "ok")
        chart_rows.append((r["name"].replace(" (baseline)", ""), r["perplexity"], kind))
    trows = []
    for r in rows:
        ppl = big(r["perplexity"])
        trows.append([esc(r["name"]), f'{r["bits_per_weight"]:.2f}', f'{r["size_gb"]:.2f} GB', f'{100 * r["rel_error"]:.1f}%', ppl])
    g128 = by["INT4 group128"]
    g32 = by["INT4 group32"]
    i8 = by["INT8 group128"]
    kernel = c_function("kernels/quant.cu", "quantize_int4_packed") + "\n\n" + c_function("kernels/quant.cu", "dequantize_int4_packed")
    return f'''
<section id="quantization">
<h2>1. Quantization: fewer bits per weight</h2>
<p><b>Idea.</b> A weight is a 16-bit number. Store it as a small integer instead: <code>q = round(w / scale)</code>. To use it,
multiply back: <code>w ≈ q · scale</code>. With 8 bits the integer goes from −127 to 127. With 4 bits it goes from −7 to 7, and
two weights fit in one byte.</p>
<p><b>The one decision that matters: who shares a scale?</b> The scale is the largest weight of a group, divided by 127 or 7.
One large weight makes the scale large, and then all small weights of the group round to zero. So smaller groups are safer.
I test the three options of the <i>CUDA for LLMs</i> book with one rule, <code>scale = scales[i / group_size]</code>:
one scale for the whole matrix (tensor-wise), one per output row (channel-wise), one per 128 or 32 neighbours (group-wise).</p>
{code(kernel, "kernels/quant.cu: pack two weights into one byte, and unpack them")}
<p><b>Test.</b> I quantize all {quant["quantized_weights_billion"]} billion weights of the transformer blocks, put the rebuilt
weights back, and measure perplexity on WikiText-2 (lower is better; 40 windows of 1,024 tokens).</p>
{figure(bar_chart(chart_rows, 18), "Perplexity on WikiText-2 after the round trip. Bars are cut at 18. Lower is better.")}
{table(["Setting", "Bits per weight", "Size", "Weight error", "Perplexity"], trows)}
<ul class="post-points">
<li><b>8 bits are almost free.</b> With one scale per 128 weights: {i8["perplexity"]:.3f} against {base["perplexity"]:.3f} for 16 bits, at half the size.</li>
<li><b>4 bits need small groups.</b> With this plain rounding, one scale per matrix or per row destroys the model. One scale per 128 weights gives
{g128["perplexity"]:.2f}, and one per 32 gives {g32["perplexity"]:.2f} (but the extra scales cost 1 bit per weight).</li>
<li><b>This is plain rounding.</b> Methods such as GPTQ and AWQ also use calibration data to choose what to round, and they get closer to the 16-bit model at 4 bits.</li>
</ul>
</section>'''


def section_lora(lora):
    k1 = c_function("kernels/lora.cu", "project_down") + "\n\n" + c_function("kernels/lora.cu", "project_up")
    k2 = c_function("kernels/lora.cu", "sum_over_tokens")
    pts = smooth([x["loss"] for x in lora["loss_log"]], 25)
    share = 100 * lora["lora"]["trainable_params"] / 3.086e9
    return f'''
<section id="lora">
<h2>2. LoRA: train a small side path</h2>
<p><b>Idea.</b> Freeze the big weight matrix <code>W</code>. Add a small detour next to it: squeeze the input down to 8 numbers
with <code>A</code>, then expand back with <code>B</code>. Only <code>A</code> and <code>B</code> learn.
<code>y = x Wᵀ + s · (x Aᵀ) Bᵀ</code>. <code>B</code> starts at zero, so training starts from the unchanged model.</p>
{code(k1, "kernels/lora.cu: the forward pass, down to rank 8 and back up")}
<p><b>The backward pass is the same idea in reverse.</b> The gradient of a weight is a sum over all tokens of
"what went in" times "what came back": <code>dB = s · gᵀ h</code> and <code>dA = (s · g B)ᵀ x</code>. One kernel does both.</p>
{code(k2, "kernels/lora.cu: the weight gradient is a sum over tokens")}
<p><b>Test.</b> Banking77: a customer message, 77 possible intents, the model must write the exact intent name.
LoRA rank {lora["lora"]["rank"]} on the query and value layers, {lora["steps"]} steps of {lora["batch"]} examples.</p>
{kpis([("accuracy before", pct(lora["accuracy_before"])), ("accuracy after", pct(lora["accuracy_after"])),
       ("weights trained", f"{share:.2f}%"), ("training time", f'{lora["train_minutes"]} min')])}
{figure(line_chart([("", pts, "ch-key")], "training step", "loss (mean of last 25 steps)", y_min=0), f'Training loss. {lora["train_examples"]:,} examples seen once; test on {lora["test_examples"]} new messages.')}
</section>'''


def section_qlora(lora, qlora):
    src = open(os.path.join(LAB, "cuda_lib.py")).read()
    start = src.index("class QuantLinearFn")
    end = src.find("\n\n\n", start)                     # the class ends at the next blank block
    fn = src[start:end if end > 0 else len(src)].rstrip()
    a = smooth([x["loss"] for x in lora["loss_log"]], 25)
    b = smooth([x["loss"] for x in qlora["loss_log"]], 25)
    series = [("LoRA, 16-bit base", a, "ch-ink"), ("QLoRA, 4-bit base", b, "ch-key")]
    rows = [
        ["Base weights on the GPU", f'{lora["base_gpu_gb"]:.2f} GB', f'{qlora["base_gpu_gb"]:.2f} GB'],
        ["Peak memory in training", f'{lora["peak_train_gpu_gb"]:.2f} GB', f'{qlora["peak_train_gpu_gb"]:.2f} GB'],
        ["Time per step", f'{lora["seconds_per_step"]:.2f} s', f'{qlora["seconds_per_step"]:.2f} s'],
        ["Accuracy before training", pct(lora["accuracy_before"]), pct(qlora["accuracy_before"])],
        ["<b>Accuracy after training</b>", f'<b>{pct(lora["accuracy_after"])}</b>', f'<b>{pct(qlora["accuracy_after"])}</b>'],
    ]
    return f'''
<section id="qlora">
<h2>3. QLoRA: the same, on a 4-bit model</h2>
<p><b>Idea.</b> Join the first two parts. Keep the frozen weights in 4 bits (the packed INT4 of part 1), and train LoRA on top.
The 16-bit weights are deleted. When a layer runs, the kernel rebuilds its weights, uses them once, and drops them.
In the backward pass it rebuilds them again. So the full-size weights of a layer exist only for a moment.</p>
{code(fn, "cuda_lib.py: a frozen layer that lives in 4 bits")}
<p><b>Test.</b> Same task, same steps, same LoRA settings as part 2. The base is INT4 with one scale per {qlora["base_storage"].split("group size ")[1].split(" ")[0]} weights.</p>
{table(["", "LoRA (16-bit base)", "QLoRA (4-bit base)"], rows)}
{figure(line_chart(series, "training step", "loss (mean of last 25 steps)", y_min=0), "The two loss curves. The small LoRA path also learns to repair the rounding error of the 4-bit base.")}
<p><b>Note.</b> The QLoRA paper uses a special 4-bit code (NF4) and quantizes the scales too. I use the plain INT4 of part 1, so the idea is the same and the numbers are my own.</p>
</section>'''


def section_dpo(dpo):
    kernel = c_function("kernels/dpo.cu", "dpo_loss")
    evals = dpo["evals"]
    pts = [(e["step"], 100 * e["positive_share"]) for e in evals]
    examples = ""
    if dpo.get("examples_before") and dpo.get("examples_after"):
        rows = [[esc(a.split("\n")[0]) + " &hellip;", esc(b.split("\n")[0]) + " &hellip;"]
                for (a, b) in zip(dpo["examples_before"][:2], dpo["examples_after"][:2])]
        examples = table(["Before DPO", "After DPO"], rows)
    return f'''
<section id="dpo">
<h2>4. DPO: learn from "this answer is better than that one"</h2>
<p><b>Idea.</b> No reward model, no sampling loop. Each training item is a pair for the same prompt: a chosen answer and a
rejected answer. The loss asks one thing: compared with the start model, raise the chosen answer more than the rejected one.</p>
<p><code>h = β · [(log p(chosen) − log p₀(chosen)) − (log p(rejected) − log p₀(rejected))]</code>, and
<code>loss = −log sigmoid(h)</code>. Here <code>p</code> is the model in training and <code>p₀</code> is the frozen start model.</p>
{code(kernel, "kernels/dpo.cu: the loss and its gradient, one thread per pair")}
<p><b>Test.</b> The first experiment of the DPO paper, in small: make movie-review text more positive. The start model writes 4
continuations for each of {dpo["train_prefixes"]:,} IMDb review openings. A sentiment classifier picks the most positive one as
"chosen" and the most negative one as "rejected" ({dpo["pairs"]} clear pairs). Then {dpo["steps"]} DPO steps train a LoRA path
(β = {dpo["beta"]}). Test: {dpo["test_prefixes"]} new openings, greedy continuation, same classifier.</p>
{kpis([("positive before", pct(evals[0]["positive_share"])), ("positive after", pct(evals[-1]["positive_share"])),
       ("pairs", str(dpo["pairs"])), ("training time", f'{dpo["train_minutes"]} min')])}
{figure(line_chart([("", pts, "ch-key")], "training step", "positive continuations (%)", y_min=50, y_max=100, y_fmt="{:.1f}"), "Share of test continuations that the classifier calls positive.")}
{examples}
</section>'''


def section_speed(bench):
    names = ["LoRA, one layer: forward + backward", "Token log-probability: forward + backward",
             "INT4: quantize + dequantize 22.5 M weights"]
    rows = []
    for (name, r) in zip(names, bench["rows"]):
        ratio = r["ours_ms"] / r["pytorch_ms"]
        verdict = f"{ratio:.1f}&times; slower" if ratio > 1.05 else (f"{1 / ratio:.1f}&times; faster" if ratio < 0.95 else "same")
        rows.append([name, f'{r["ours_ms"]:.2f} ms', f'{r["pytorch_ms"]:.2f} ms', verdict])
    slow = bench["rows"][1]
    return f'''
<section id="speed">
<h2>How fast are the simple kernels?</h2>
<p>I wrote every kernel in the plain way: one thread per output number, one loop for the sum. Here they are next to PyTorch
on the same L4, for the shapes of the real runs.</p>
{table(["Step", "My kernel", "PyTorch", ""], rows)}
<p>The LoRA kernels are close to PyTorch, because rank 8 keeps the sums short. The INT4 kernel is faster, because it does the
whole job in one pass. The log-probability kernel is {slow["ours_ms"] / slow["pytorch_ms"]:.0f}&times; slower: one thread walks all
151,936 tokens of the vocabulary alone. A parallel sum over the row is the next thing to write.</p>
</section>'''


def page(sections, toc, methods):
    count = {4: "four", 5: "five"}[len(methods)]
    names = ", ".join(methods[:-1]) + " and " + methods[-1]
    links = "".join(f'<a href="#{i}">{esc(t)}</a>' for (i, t) in toc)
    return f'''<!DOCTYPE html>
<html lang="en" class="sa">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>LLM methods with my own CUDA kernels | Sabbir Ahmed</title>
    <meta name="description" content="{names} on a 3B language model, each with a hand-written CUDA kernel, tested on one Colab GPU.">
    <link rel="canonical" href="https://sabbiracoustic1006.github.io/blogs/llm-in-cuda.html">
    <meta property="og:title" content="LLM methods with my own CUDA kernels">
    <meta property="og:description" content="{names} on a 3B model, each with a hand-written CUDA kernel.">
    <meta property="og:image" content="https://sabbiracoustic1006.github.io/assets/img_misc/share-card.png">
    <meta name="twitter:card" content="summary_large_image">
    <link rel="icon" href="/favicon.svg" type="image/svg+xml">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&display=swap">
    <link rel="stylesheet" href="/assets/styles/site.css?v=20261201a">
</head>
<body>
<a class="sa-skip" href="#main">Skip to content</a>
<header class="sa-header">
    <div class="sa-wrap">
        <a class="sa-brand" href="/">Sabbir Ahmed</a>
        <nav class="sa-nav" aria-label="Main">
            <a href="/publications/">Research</a>
            <a href="/projects/">Projects</a>
            <a href="/blogs/" aria-current="page">Writing</a>
            <a href="/assets/cv/Sabbir_CV.pdf">CV</a>
            <a href="mailto:sahmed9@binghamton.edu">Contact</a>
        </nav>
    </div>
</header>
<main id="main" class="sa-wrap">
    <div class="page-head">
        <p class="eyebrow">Writing · December 2026</p>
        <h1>LLM methods with my own CUDA kernels</h1>
        <p>I rebuilt the core of {count} LLM methods as small CUDA kernels and tested each one on a 3-billion-parameter model.
        This is a learning project: short code, real runs, honest numbers.</p>
        <p class="post-links"><a href="{REPO}" target="_blank" rel="noopener">Code on GitHub &nearr;</a></p>
    </div>
    <article class="page-body post">
        <nav class="post-toc" aria-label="Sections">{links}</nav>
        {"".join(sections)}
    </article>
</main>
<footer class="sa-footer">
    <div class="sa-wrap">
        <span>&copy; 2026 Sabbir Ahmed. Last updated December 2026.</span>
        <span>
            <a href="https://scholar.google.com/citations?user=TVcMzOAAAAAJ&hl=en" target="_blank" rel="noopener">Scholar</a>
            <a href="https://github.com/sabbiracoustic1006" target="_blank" rel="noopener">GitHub</a>
            <a href="https://www.linkedin.com/in/sabbirahmed1006/" target="_blank" rel="noopener">LinkedIn</a>
        </span>
    </div>
</footer>
</body>
</html>
'''


def main():
    quant = load("quant.json")
    lora = load("lora.json")
    qlora = load("qlora.json")
    dpo = load("dpo.json")
    bench = load("bench.json")
    sections = [section_setup(quant), section_quant(quant)]
    toc = [("setup", "Setup"), ("quantization", "1. Quantization")]
    if lora:
        sections.append(section_lora(lora))
        toc.append(("lora", "2. LoRA"))
    if lora and qlora:
        sections.append(section_qlora(lora, qlora))
        toc.append(("qlora", "3. QLoRA"))
    if dpo:
        sections.append(section_dpo(dpo))
        toc.append(("dpo", "4. DPO"))
    methods = ["Quantization", "LoRA", "QLoRA", "DPO"]
    tail = []
    if bench:
        tail.append((section_speed(bench), ("speed", "Speed")))
    grpo_path = os.path.join(SITE, "tools", "llm_post_grpo.py")
    if os.path.exists(grpo_path):
        scope = {"LAB": LAB, "REPO": REPO, "code": code, "figure": figure, "line_chart": line_chart, "table": table,
                 "kpis": kpis, "pct": pct, "esc": esc, "smooth": smooth, "c_function": c_function}
        exec(open(grpo_path).read(), scope)
        section = scope["section_grpo"]()
        if section:
            sections.append(section)
            toc.append(("grpo", "5. GRPO for code"))
            methods.append("GRPO")
    for (section, entry) in tail:
        sections.append(section)
        toc.append(entry)
    out = os.path.join(SITE, "blogs", "llm-in-cuda.html")
    open(out, "w").write(page(sections, toc, methods))
    print("wrote", out, "with sections:", [t for (_, t) in toc])


if __name__ == "__main__":
    main()
