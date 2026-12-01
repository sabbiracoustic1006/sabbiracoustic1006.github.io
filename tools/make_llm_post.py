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
def wrap_signature(text, width=88):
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


MARKS = {"cu": "//", "py": "#"}
LISTING = [0]                      # running number of the listings on the page


def split_comment(line, mark):
    """(code, comment) of one line. comment is None when the line has none."""
    at = line.find(mark)
    if at < 0 or line.lstrip().startswith("#include"):
        return line, None
    return line[:at].rstrip(), line[at + len(mark):].strip()


def listing(title, text, lang="cu"):
    """A numbered code listing in the style of the book: the code stays clean, each end-of-line
    comment of the real file becomes a numbered mark, and the comments are listed under the code."""
    LISTING[0] += 1
    rows, notes = [], []
    for line in text.split("\n"):
        (body, note) = split_comment(line, MARKS[lang])
        if note is None:
            rows.append(esc(line))
        elif not body.strip():
            rows.append(f'<span class="cm">{esc(line)}</span>')              # a comment on its own line stays
        else:
            notes.append(note)
            rows.append(f'{esc(body)}  <span class="co">{len(notes)}</span>')
    legend = ""
    if notes:
        legend = '<ol class="post-code-notes">' + "".join("<li>" + re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(n)) + "</li>" for n in notes) + "</ol>"
    return (f'<figure class="post-code"><figcaption><b>Listing {LISTING[0]}</b> {esc(title)}</figcaption>'
            f'<pre><code>{chr(10).join(rows)}</code></pre>{legend}</figure>')


def fill(template, **values):
    """Put values into the @@name@@ fields of a text. Plain braces stay free for LaTeX."""
    for (name, value) in values.items():
        template = template.replace("@@" + name + "@@", str(value))
    left = re.findall(r"@@\w+@@", template)
    assert not left, f"fields without a value: {left}"
    return template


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
# The text of each section is a plain string with @@name@@ fields, so LaTeX can use braces freely.
# Inline math is \( ... \), display math is \[ ... \]. KaTeX renders both in the browser.

def kernel(path, *names):
    """The real text of one or more functions of a .cu file."""
    return "\n\n".join(c_function(path, name) for name in names)


INTRO = r'''
<section id="why">
<h2>Why write the kernels myself?</h2>
<p>Quantization, LoRA and DPO are one line of code today. One flag loads a model in 4 bits, one function call adds LoRA,
and a trainer class runs DPO. That is the right way to get work done. However, it also means that I could use all of these
methods for years and still not know what the GPU does when I call them.</p>
<p>In my PhD I worked on model compression and on the security of model weights. In both lines of work the interesting part
was always below the library call: which bits of a weight are stored, where they live in memory, and what a small change in
them does to the output of the model. Large language models are now the place where these questions matter most, so I gave
myself an exercise to learn them properly.</p>
<p>The exercise has three rules.</p>
<ul class="post-points">
<li><b>One real model.</b> All experiments use @@model@@ with @@params@@ billion parameters. A toy network hides the problems
that make these methods hard, such as a vocabulary of 151,936 tokens or weight matrices with a few very large entries.</li>
<li><b>The part that makes a method what it is must be my own CUDA kernel.</b> This is the rounding in quantization, the two
low-rank products in LoRA, and the loss with its gradient in DPO and GRPO. PyTorch keeps the jobs that are the same in every
method: the large matrix products of the frozen model, the chain rule between layers, and the optimizer step.</li>
<li><b>Every kernel is first checked against PyTorch.</b> It must give the same output and the same gradient on random
inputs before it runs in an experiment.</li>
</ul>
<p>The result is five small studies, one for each method. Each study has the same four parts: the problem that the method
solves, the equations, the kernel, and an experiment with its numbers. I kept the kernels in their simplest form, one thread
for one output number, because the aim is to understand the methods and not to beat a tuned library. The last part of the
article measures what this simplicity costs.</p>
</section>'''


SETUP = r'''
<section id="setup">
<h2>The setup</h2>
<p>The kernels live in plain <code>.cu</code> files. The compiler <code>nvcc</code> builds them into one shared library, and
Python loads this library with <code>ctypes</code>. A kernel does not get a copy of the data. It gets the memory address of a
PyTorch tensor that is already on the GPU, and it reads and writes that memory in place.</p>
@@bridge@@
<p>For a kernel that is part of training, I wrap the call in a <code>torch.autograd.Function</code>. Its forward method calls
the forward kernel, and its backward method calls the gradient kernel. So PyTorch still walks the graph, but the numbers of
that node come from my code.</p>
<p>All kernels below start with the same two lines. The first line turns the block and thread numbers into one global index,
and the second line stops the threads that have no work, because the GPU starts threads in blocks of 256 and the last block is
seldom full. I explain these two lines here once. In the listings, the note on the first line only says what one thread owns.</p>
<p><b>The check.</b> Before a kernel is used, a test compares it with the same math written in PyTorch on random inputs. The
outputs and the gradients agree to about 6 digits, which is the precision of 32-bit floats. The tests are in
<a href="@@repo@@/blob/main/test_kernels.py" target="_blank" rel="noopener">test_kernels.py</a>.</p>
<p>Parts 1 to 4 ran on one NVIDIA L4 (24 GB) on Google Colab. Part 5 ran on a T4 (16 GB), because Colab had no free L4 on
that day.</p>
</section>'''

BRIDGE = '''flags = ["-O3", "-shared", "-Xcompiler", "-fPIC"]
subprocess.run(["nvcc"] + flags + ["-o", "libkernels.so"] + cu_files)   # Build all .cu files into one library
lib = ctypes.CDLL("libkernels.so")                                 # Load it into the Python process

def ptr(t):
    return ctypes.c_void_p(t.data_ptr())                           # The address of the tensor's memory on the GPU

lib.quant_int8(ptr(w), ptr(q), ptr(scales), group_size, n)         # The kernel works on PyTorch's memory. No copy'''


QUANT = r'''
<section id="quantization">
<h2>1. Quantization: fewer bits for each weight</h2>
<h3>The problem</h3>
<p>The model stores each weight as a 16-bit number. With @@params@@ billion weights this is @@base_gb@@ GB before the first
token is processed. Quantization stores a weight as a small integer instead, so the same model needs a half or a quarter of
the memory. The integer has only a few levels, so the stored weight is no longer the true weight. The whole question of
quantization is how to keep this error small enough that the model does not notice.</p>
<h3>The method</h3>
<p>I use symmetric quantization. A group of weights shares one positive number, the scale \(s\). Each weight \(w\) is divided
by the scale, rounded to the nearest integer and clamped to the range of the integer type:</p>
<div class="post-eq">\[ q = \operatorname{clamp}\!\left(\operatorname{round}\!\left(\frac{w}{s}\right),\, -q_{\max},\, q_{\max}\right),
\qquad \hat{w} = q \cdot s. \tag{1} \]</div>
<p>Here \(q\) is the stored integer, \(\hat{w}\) is the weight that the model uses later, and \(q_{\max}\) is the largest
level: 127 for 8 bits and 7 for 4 bits. The scale is chosen so that the largest weight of the group lands exactly on the
largest level:</p>
<div class="post-eq">\[ s = \frac{\max_{i \in \text{group}} |w_i|}{q_{\max}}. \tag{2} \]</div>
<p>With this scale no weight is clamped, and rounding moves a weight by at most half a step. So the error of each weight is
bounded by</p>
<div class="post-eq">\[ |w - \hat{w}| \;\le\; \frac{s}{2} \;=\; \frac{\max_i |w_i|}{2\, q_{\max}}. \tag{3} \]</div>
<p>Equation 3 holds the main lesson of this part. The error of <i>every</i> weight in a group is set by the <i>largest</i>
weight in that group. One large weight makes the step large for all of its neighbours.</p>
<div class="post-ex"><p class="lbl">A small example</p>
<p>Take four weights, \([0.02,\; -0.01,\; 0.03,\; 0.90]\), and 4 bits. With one scale for all four, \(s = 0.90 / 7 = 0.129\).
The first three weights divided by 0.129 are 0.16, −0.08 and 0.23, and all of them round to 0. Only the large weight
survives: the stored weights are \([0,\; 0,\; 0,\; 0.90]\).</p>
<p>Now give the first three weights their own scale, \(s = 0.03 / 7 = 0.0043\). They become the levels 5, −2 and 7, and the
stored weights are \([0.021,\; -0.009,\; 0.030]\). Nothing about the rounding changed. Only the question "who shares a scale?"
changed.</p></div>
<p>Hence the one design choice that I test is the size of the group. The <i>CUDA for LLMs</i> book describes three options, and
all three follow from one rule in the kernel, <code>scale = scales[i / group_size]</code>: one scale for the whole matrix
(tensor-wise), one scale for each output row (channel-wise), or one scale for each run of \(G\) neighbouring weights
(group-wise). Smaller groups are safer, but each scale is a 32-bit number that must be stored too. With \(b\) bits for a
weight and one scale for \(G\) weights, the real cost is</p>
<div class="post-eq">\[ \text{bits per weight} = b + \frac{32}{G}. \tag{4} \]</div>
<p>For 4 bits and \(G = 128\) this is 4.25 bits. For \(G = 32\) it is 5 bits, so the scales alone cost one extra bit.</p>
<h3>The kernels</h3>
<p>The first kernel finds the largest absolute weight of each group. One thread owns one group and walks over its weights.</p>
@@k_absmax@@
<p>The 8-bit kernel is Equation 1 written out, with one thread for each weight.</p>
@@k_int8@@
<p>A byte is the smallest unit of memory that a program can address, so a 4-bit weight cannot be stored alone. The 4-bit
kernel packs two weights into each byte: the first one into the high 4 bits and the second one into the low 4 bits. One
thread writes one byte, so two threads never write into the same byte.</p>
@@k_int4@@
<p>Unpacking needs one detail that is easy to miss. The levels are signed, and a 4-bit pattern alone does not carry its sign
into an 8-bit integer. Take the levels 5 and −2 from the example above. In 4 bits they are <code>0101</code> and
<code>1110</code>, and the byte is <code>0101 1110</code>. When the low half is read back as an 8-bit number it is
<code>0000 1110</code>, which is 14 and not −2. The kernel checks the sign bit of the 4-bit value and, when it is set, fills
the upper four bits with ones. This gives <code>1111 1110</code>, which is −2 again.</p>
@@k_unpack@@
<h3>The experiment</h3>
<p>I quantize all @@q_weights@@ billion weights of the transformer blocks, write the rebuilt weights \(\hat{w}\) back into the
model, and measure the perplexity on the first 40,920 tokens of the WikiText-2 test set, in windows of 1,024 tokens. Perplexity tells how surprised the
model is by real text, so lower is better. The embeddings and the output layer stay in 16 bits.</p>
@@chart@@
@@table@@
<h3>What the numbers say</h3>
<p><b>Eight bits are almost free.</b> With one scale for 128 weights the perplexity is @@i8_ppl@@ against @@base_ppl@@ for
the 16-bit model, at about half of the size. Even one scale for a whole matrix gives @@i8_tensor_ppl@@. With 255 levels, a
large weight in the group still leaves enough levels for the small ones.</p>
<p><b>Four bits are a different regime.</b> With only 15 levels, the effect of the small example above appears in the real
model. One scale for a matrix gives a relative weight error of @@i4_tensor_err@@ and a perplexity of @@i4_tensor_ppl@@, and
one scale for a row is not much better at @@i4_channel_ppl@@. The model is destroyed in both cases. With one scale for 128
weights the perplexity returns to @@i4_g128_ppl@@, and with one scale for 32 weights to @@i4_g32_ppl@@.</p>
<p><b>The weight error alone does not predict the damage.</b> Between the row-wise and the 128-group setting the weight error
only falls from @@i4_channel_err@@ to @@i4_g128_err@@, yet the perplexity falls by five orders of magnitude. The error of one
layer becomes the input error of the next layer, and the model has 36 blocks, so there seems to be a point below which the
errors stay small and above which they grow from layer to layer.</p>
<p><b>The limit of this study.</b> I use plain rounding with no data. Methods such as GPTQ and AWQ look at real activations
to decide which weights may be rounded more roughly, and they get much closer to the 16-bit model at 4 bits. The gap between
@@i4_g128_ppl@@ and @@base_ppl@@ is the room that these methods work in.</p>
</section>'''


LORA = r'''
<section id="lora">
<h2>2. LoRA: train a small path next to a frozen layer</h2>
<h3>The problem</h3>
<p>To fine-tune all @@params@@ billion weights, the GPU must hold a gradient for each weight and, with the Adam optimizer, two
more numbers for each weight. This does not fit on one 24 GB card. LoRA rests on one observation: the <i>change</i> that
fine-tuning makes to a weight matrix can be approximated well by a matrix of very low rank. So it is enough to train that
small change and to leave the matrix itself frozen.</p>
<h3>The method</h3>
<p>Let a frozen layer compute \(y = x W^{\top}\), where \(x \in \mathbb{R}^{n \times d_{\text{in}}}\) holds the \(n\) tokens of
the batch as rows and \(W \in \mathbb{R}^{d_{\text{out}} \times d_{\text{in}}}\). LoRA adds a second path next to it:</p>
<div class="post-eq">\[ h = x A^{\top}, \qquad y = x W^{\top} + s \cdot h B^{\top}, \qquad s = \frac{\alpha}{r}. \tag{5} \]</div>
<p>The matrix \(A \in \mathbb{R}^{r \times d_{\text{in}}}\) squeezes each token down to \(r\) numbers, and
\(B \in \mathbb{R}^{d_{\text{out}} \times r}\) expands them back. Only \(A\) and \(B\) are trained. \(B\) starts at zero, so at
the first step the second path adds nothing and training starts exactly from the original model. The factor \(s\) keeps the
size of the update stable when the rank \(r\) is changed.</p>
<p>The saving is easy to count. In @@model@@ the query layer maps 2,048 numbers to 2,048 numbers and the value layer maps
2,048 to 256. With \(r = @@rank@@\), the two paths of one block have \(8 \cdot (2048 + 2048) + 8 \cdot (2048 + 256) = 51{,}200\)
weights. The model has 36 blocks, which gives @@trainable@@ trainable weights, or @@share@@ of the model.</p>
<p>For the backward pass I follow the chain backward from the loss \(L\). Let \(g = \partial L / \partial y\) be the gradient
that arrives at the output of the layer, with one row for each token. A change in \(B\) changes \(y\) through \(h\), and a
change in \(A\) changes \(h\) first. So there are four results:</p>
<div class="post-eq">\[ \begin{aligned}
g_h &amp;= s \cdot g\, B &amp;&amp; \in \mathbb{R}^{n \times r} &amp;&amp; \text{the gradient, carried back to the small space} \\[8pt]
\frac{\partial L}{\partial B} &amp;= s \cdot g^{\top} h &amp;&amp; \in \mathbb{R}^{d_{\text{out}} \times r} \\[8pt]
\frac{\partial L}{\partial A} &amp;= g_h^{\top}\, x &amp;&amp; \in \mathbb{R}^{r \times d_{\text{in}}} \\[8pt]
\frac{\partial L}{\partial x} &amp;= g_h\, A &amp;&amp; \in \mathbb{R}^{n \times d_{\text{in}}} &amp;&amp; \text{sent on to the layer below}
\end{aligned} \tag{6} \]</div>
<p>The shapes are a useful check. \(\partial L / \partial B\) must have the shape of \(B\), which is \(d_{\text{out}} \times r\),
and the only way to build this from \(g\) (\(n \times d_{\text{out}}\)) and \(h\) (\(n \times r\)) is \(g^{\top} h\). The
product sums over the \(n\) tokens. This is the general pattern for the gradient of any weight matrix: what came back from
the loss, times what went into the layer, summed over all tokens.</p>
<h3>The kernels</h3>
<p>The forward pass is two small matrix products. In both kernels one thread computes one output number as a dot product.</p>
@@k_forward@@
<p>The loop in the first kernel runs over 2,048 input features. The loop in the second one runs over only \(r = 8\) terms,
which is why the low-rank path is cheap.</p>
<p>Because both weight gradients in Equation 6 have the same form, one kernel computes both. It is called once with
\((g, h)\) to get the gradient of \(B\), and once with \((g_h, x)\) to get the gradient of \(A\).</p>
@@k_grad@@
<p><b>The loss.</b> Training needs one more piece: the log-probability that the model gives to the correct next token. For a
row of logits \(z \in \mathbb{R}^{V}\) over a vocabulary of \(V\) tokens and a target token \(y\),</p>
<div class="post-eq">\[ \log p(y) = z_y - \log \sum_{v=1}^{V} e^{z_v}, \qquad
\frac{\partial L}{\partial z_v} = \frac{\partial L}{\partial \log p(y)} \cdot \big( \mathbf{1}[v = y] - p(v) \big). \tag{7} \]</div>
<p>Computed directly, \(e^{z_v}\) overflows a 32-bit float as soon as a logit passes 88. The standard remedy is to subtract
the largest logit of the row first. Then every exponent is zero or negative, the sum cannot overflow, and the largest logit
is added back after the logarithm. The cross-entropy loss is the mean of \(-\log p(y)\) over the tokens, and the losses of
parts 4 and 5 are built from the same kernel.</p>
@@k_logprob@@
<h3>The experiment</h3>
<p>The task is Banking77: a customer writes a message to a bank, and the model must write the exact name of one of 77
intents, for example <code>card_arrival</code>. I add LoRA with rank @@rank@@ to the query and value layers and train for
@@steps@@ steps with @@batch@@ examples in each step, so the model sees @@train_examples@@ examples once. The test uses
@@test_examples@@ messages that are not in the training set.</p>
@@kpis@@
@@chart@@
<h3>What the numbers say</h3>
<p>The accuracy goes from @@acc_before@@ to @@acc_after@@ in @@minutes@@ minutes of training, with @@share@@ of the weights.
The untrained model already knows what the messages mean. What it lacks is the exact list of 77 names, and this is the kind
of narrow knowledge that a low-rank update can hold. The loss falls quickly in the first 50 steps and then slowly, which fits
this reading: the output format is learned first, and the fine differences between similar intents take longer.</p>
<p>The frozen base takes @@base_gb@@ GB, but the peak memory in training is @@peak_gb@@ GB. The difference is not the LoRA
weights, which are a few megabytes. It is the activations of all layers, which must be kept for the backward pass. LoRA
removes the cost of the weight gradients. It does not remove the cost of the activations.</p>
</section>'''


QLORA = r'''
<section id="qlora">
<h2>3. QLoRA: the same training on a 4-bit model</h2>
<h3>The problem</h3>
<p>In part 2 the frozen weights still take @@lora_base_gb@@ GB in 16 bits, although they never change. Part 1 showed that 4
bits with small groups keep the model usable. QLoRA joins the two ideas: the frozen base is stored in 4 bits, and LoRA is
trained on top of it.</p>
<h3>The method</h3>
<p>The layer of Equation 5 keeps its form, with the rebuilt weights in place of the original ones:</p>
<div class="post-eq">\[ y = x\, \hat{W}^{\top} + s \cdot (x A^{\top}) B^{\top}, \qquad \hat{W} = Q \odot S. \tag{8} \]</div>
<p>Here \(Q\) holds the packed 4-bit levels and \(S\) holds the scale of each group, both from part 1. The 16-bit weights are
deleted. There is no gradient for \(Q\), because integers cannot move by a small step. The gradient only passes
<i>through</i> the layer to the layers below, as \(\partial L / \partial x = g\, \hat{W}\).</p>
<p>The challenge is that both the forward product and this backward product need \(\hat{W}\) in full size. If every layer
kept its rebuilt weights from the forward pass until the backward pass, all of them would be in memory at the same time, and
nothing would be saved. Hence the layer rebuilds its weights twice: once in the forward pass and once more in the backward
pass. Each time it uses them for one product and lets them go. At any moment the full-size weights of at most one layer
exist.</p>
@@k_layer@@
<h3>The experiment</h3>
<p>The task, the steps and the LoRA settings are those of part 2. The base is INT4 with one scale for @@group@@ weights.</p>
@@table@@
@@chart@@
<h3>What the numbers say</h3>
<p><b>Memory.</b> The base shrinks from @@lora_base_gb@@ GB to @@qlora_base_gb@@ GB. The peak in training falls by about the
same amount, from @@lora_peak_gb@@ GB to @@qlora_peak_gb@@ GB, because the activations are as large as before.</p>
<p><b>Time.</b> A step takes @@qlora_sps@@ s in place of @@lora_sps@@ s. This is the price of rebuilding the weights of each
layer two times in each step.</p>
<p><b>Accuracy.</b> Before training, the 4-bit model is clearly worse than the 16-bit model: @@qlora_before@@ against
@@lora_before@@. This is the rounding damage of part 1. After training the two are level, @@qlora_after@@ against
@@lora_after@@. The LoRA path was not told to repair the rounding error, but it sits next to the damaged weights and receives
the gradient of the task loss, so it learns the task and the repair together.</p>
<p><b>A note on the name.</b> The QLoRA paper uses a 4-bit code called NF4, with levels placed where normally distributed
weights are dense, and it quantizes the scales as well. I use the plain INT4 of part 1. The idea is the same, and the numbers
here are my own.</p>
</section>'''


DPO = r'''
<section id="dpo">
<h2>4. DPO: learn from "this answer is better than that one"</h2>
<h3>The problem</h3>
<p>Often there is no single correct answer to train on, but people can say which of two answers they prefer. The classic way
to use such preferences is to first train a reward model on them and then improve the language model against that reward
with reinforcement learning. This needs a second model and a sampling loop, and it is known to be unstable. DPO (Direct
Preference Optimization) shows that the same goal can be written as one simple loss on the pairs themselves.</p>
<h3>The method</h3>
<p>Each training item is a prompt \(x\) with a chosen answer \(y_w\) and a rejected answer \(y_l\). Let \(\pi_\theta\) be the
model in training and \(\pi_{\text{ref}}\) a frozen copy of the model from before training. DPO first measures how much the
log-probability of each answer has grown since the start, and takes the difference:</p>
<div class="post-eq">\[ m = \beta \left[ \log \frac{\pi_\theta(y_w \mid x)}{\pi_{\text{ref}}(y_w \mid x)}
 - \log \frac{\pi_\theta(y_l \mid x)}{\pi_{\text{ref}}(y_l \mid x)} \right], \qquad L = -\log \sigma(m). \tag{9} \]</div>
<p>I call \(m\) the margin, and \(\sigma\) is the sigmoid function. The margin is positive when the chosen answer has gained
more than the rejected one. The loss does not ask the chosen answer to be likely in absolute terms. It asks for a relative
change against the start model, and \(\beta\) sets how far the model may move away from it.</p>
<p>The log-probability of an answer is the sum of the log-probabilities of its tokens (Equation 7), so the model enters the
loss only through two numbers for each pair. The gradient with respect to these two numbers is</p>
<div class="post-eq">\[ \frac{\partial L}{\partial \log \pi_\theta(y_w \mid x)} = -\beta\, \big(1 - \sigma(m)\big), \qquad
\frac{\partial L}{\partial \log \pi_\theta(y_l \mid x)} = +\beta\, \big(1 - \sigma(m)\big). \tag{10} \]</div>
<p>The factor \(1 - \sigma(m)\) is what makes the method work well. It is near 1 for a pair that the model still orders
wrongly and near 0 for a pair that it already orders correctly by a wide margin. So the model spends its updates on the pairs
it gets wrong, and the pairs it already gets right stop pulling on it.</p>
<h3>The kernels</h3>
<p>The first kernel turns the token log-probabilities into one number for each answer. A mask selects the tokens of the
answer, so the tokens of the prompt and the padding do not count.</p>
@@k_sum@@
<p>The second kernel is Equations 9 and 10 with one thread for each pair. Written directly, \(-\log \sigma(m)\) fails for a
large negative margin, because \(e^{-m}\) overflows. The kernel uses the equal form
\(\max(-m, 0) + \log\!\big(1 + e^{-|m|}\big)\), in which the exponent is never positive.</p>
@@k_loss@@
<h3>The experiment</h3>
<p>I repeat the first experiment of the DPO paper at a small scale: make the model write more positive movie reviews. The
start model writes 4 continuations for each of @@train_prefixes@@ openings of IMDb reviews. A sentiment classifier scores
them, and the most positive and the most negative one become the chosen and the rejected answer. I keep only the pairs with
a clear difference, which leaves @@pairs@@ pairs. Then @@steps@@ DPO steps train a LoRA path with \(\beta = @@beta@@\). The
test uses @@test_prefixes@@ new openings, greedy decoding and the same classifier.</p>
@@kpis@@
@@chart@@
@@examples@@
<h3>What the numbers say</h3>
<p>The share of positive continuations rises from @@pos_before@@ to @@pos_after@@ with @@pairs@@ pairs and @@minutes@@
minutes of training. Most of the change happens between step 100 and step 150. Before that the margins are small and all
pairs pull with almost the same strength. Once the model starts to order most pairs correctly, the remaining updates
concentrate on the few pairs that are still wrong.</p>
<p>Two limits should be stated. First, the classifier that judges the test is the one that built the pairs, so the model is
rewarded for exactly what that classifier likes. Second, I measure sentiment and not the quality of the text. The examples
show the cost: after training, the continuations move to general praise ("great story, great performances") and lose some of
the detail that the start model wrote. A larger \(\beta\) would keep the model closer to its start.</p>
</section>'''


GRPO = r'''
<section id="grpo">
<h2>5. GRPO: train a coding model with rewards from a sandbox</h2>
<h3>The problem</h3>
<p>DPO needs pairs of answers that someone has already ranked. For code there is a more direct signal: run the program and
count the tests that pass. This is a reward and not a label. It says how good an answer is, but not what the correct answer
would have been. Policy-gradient methods learn from such rewards, and GRPO (Group Relative Policy Optimization) is a simple
member of this family that needs no second network to estimate values.</p>
<h3>The method</h3>
<p>For each problem the model samples a group of \(G\) answers, and a sandbox gives each answer a reward \(r_i\) between 0 and
1. GRPO compares each answer only with the other answers to the <i>same</i> problem:</p>
<div class="post-eq">\[ A_i = \frac{r_i - \mu}{\sigma + \epsilon}, \qquad \mu = \frac{1}{G} \sum_{j=1}^{G} r_j, \qquad
\sigma = \sqrt{\frac{1}{G} \sum_{j=1}^{G} (r_j - \mu)^2}. \tag{11} \]</div>
<p>The number \(A_i\) is called the advantage. It is positive for an answer that is better than the mean of its group. The
group mean takes the place of the value network of other methods: an easy problem gives high rewards to all answers, and
after the mean is removed only the difference between the answers is left.</p>
<div class="post-ex"><p class="lbl">A small example</p>
<p>Four answers to one problem pass 3, 1, 0 and 3 of the 3 tests, so the rewards are \([1,\; 0.33,\; 0,\; 1]\). The mean is
0.58 and the standard deviation is 0.43. The advantages are \([+0.96,\; -0.58,\; -1.35,\; +0.96]\). The two correct answers
are pushed up, and the answer that passes one test is pushed down, although its reward is above zero.</p></div>
<p>The loss raises the probability of the tokens of an answer in proportion to its advantage. To stop one lucky answer from
moving the model too far, GRPO uses the clipped objective of PPO. Let
\(\rho_t = \pi_\theta(a_t) / \pi_{\text{old}}(a_t)\) be the ratio between the probability of token \(a_t\) under the current
model and under the model that sampled the answer. For each token of answer \(i\),</p>
<div class="post-eq">\[ \ell_t = -\min\!\big( \rho_t A_i,\; \operatorname{clip}(\rho_t,\, 1 - \varepsilon,\, 1 + \varepsilon)\, A_i \big)
 + \beta\, \mathrm{KL}_t, \tag{12} \]</div>
<p>and the loss is the mean of \(\ell_t\) over all answer tokens. The gradient with respect to \(\log \pi_\theta(a_t)\) has two
cases, because \(\partial \rho_t / \partial \log \pi_\theta(a_t) = \rho_t\):</p>
<div class="post-eq">\[ \frac{\partial\, (\text{first term})}{\partial \log \pi_\theta(a_t)} =
\begin{cases} -A_i\, \rho_t &amp; \text{if the unclipped term is the smaller one,} \\
0 &amp; \text{if the clipped term is the smaller one.} \end{cases} \tag{13} \]</div>
<p>The second case is the safety mechanism. When a token has already moved by more than \(\varepsilon\) in the direction that
its advantage asks for, its gradient becomes zero and it stops pulling. The last term holds the model near a frozen reference
model \(\pi_{\text{ref}}\). With \(d_t = \log \pi_{\text{ref}}(a_t) - \log \pi_\theta(a_t)\), I use the estimator
\(\mathrm{KL}_t = e^{d_t} - d_t - 1\), which is never negative and is zero only when the two models agree on the token.</p>
<h3>The kernels</h3>
<p>The advantage kernel uses one thread for each problem. The thread reads the rewards of its group twice, once for the mean
and once for the spread, and then writes the advantages.</p>
@@k_adv@@
<p>The loss kernel uses one thread for each token and computes the loss and the gradient of Equations 12 and 13 in the same
pass. The loss value is a sum over all tokens, so many threads add into the same number. A plain addition would lose
updates when two threads write at the same moment, and <code>atomicAdd</code> makes each addition safe.</p>
@@k_loss@@
<h3>The experiment</h3>
<p>The benchmark is MBPP, a set of short Python problems with 3 tests each. The prompt shows the task and only 1 of the 3
tests, so an answer that hard-codes the visible test gets a reward of only 1/3. In each step the model writes @@group@@
answers for each of @@prompts@@ problems. A sandbox runs each answer in its own process with limits on time, memory and
output, and the reward is the share of tests that pass. Training runs for @@steps@@ steps on @@n_train@@ problems with a LoRA
path of rank @@rank@@, \(\varepsilon = @@clip@@\) and \(\beta = @@beta@@\). It took @@hours@@ hours on a T4. The score is the
share of @@n_eval@@ held-out problems that are solved by one greedy answer.</p>
@@kpis@@
@@chart_reward@@
@@chart_eval@@
@@example@@
<h3>What the numbers say</h3>
<p><b>The gain is real for this run.</b> The model solves @@passed_before@@ of the @@n_eval@@ held-out problems before
training and @@passed_after@@ after it. Training fixed @@fixed@@ problems and broke @@broken@@. A paired test on these counts
gives \(p = @@p_value@@\), so the difference is unlikely to be noise. It is still one run with one random seed.</p>
<p><b>A part of the gain is benchmark habit.</b> When I read the fixed problems, 3 of the @@fixed@@ were cases where MBPP
expects an exact output string, and the model had learned that string. The prompt format is also my own, so this score cannot
be compared with published MBPP scores.</p>
<p><b>The model sees the training problems twice.</b> From step @@second_pass@@ the same problems come again. The reward on
sampled answers keeps rising after this point, and a part of that rise is memory of the training problems. The held-out
score is the number to trust.</p>
<p><b>The sandbox is simple.</b> It is a separate process with resource limits and a user without rights. It is not a
container, and I would not run untrusted code from the internet in it.</p>
</section>'''


SPEED = r'''
<section id="speed">
<h2>What the simple kernels cost</h2>
<p>I wrote every kernel in the plainest way: one thread for one output number and one loop for the sum. The table compares
them with PyTorch on the same L4, for the shapes of the real runs.</p>
@@table@@
<p>The three rows tell three different stories.</p>
<p><b>LoRA is close to PyTorch.</b> The low rank keeps most of the sums short, so a naive kernel loses little. A tuned
kernel would process the data in tiles and keep them in shared memory, but with \(r = 8\) there is not much left to win.</p>
<p><b>The 4-bit round trip is @@int4_gain@@ faster.</b> My kernel divides, clamps, rounds and packs in one pass over the
weights. The PyTorch version does these steps as separate operations, and each one reads and writes all the weights again. It
also does not pack the bits, so it does less work and is still slower. Here the simple kernel wins because it touches the
memory once.</p>
<p><b>The log-probability kernel is @@logprob_loss@@ slower.</b> One thread walks over all 151,936 logits of a row alone,
while the other threads of the GPU have nothing to do. This is the wrong shape for a GPU. The correct design lets many
threads share one row and combines their partial sums in a tree. This is the first kernel that I would rewrite.</p>
</section>'''


CLOSING = r'''
<section id="learned">
<h2>What I take from this</h2>
<p><b>The core of each method is small.</b> Each of the five methods comes down to a few lines of arithmetic for each thread.
The difficult parts are elsewhere: memory, numerical range, and the question of which thread owns which output.</p>
<p><b>The same three numerical problems return in every part.</b> An exponent that can overflow (the log-probability, the DPO
loss), a sign that can be lost (the 4-bit unpacking), and a sum that many threads share (the GRPO loss). Each one has a short
standard answer, and I now recognise the pattern when I read other kernels.</p>
<p><b>Where the bits go matters more than how many there are.</b> The step from 8 to 4 bits did not break the model. One
shared scale for too many weights did.</p>
<p><b>Limits.</b> Every number in this article comes from one run, on one model and one GPU. The kernels are the naive
versions. The quantization uses no calibration data, and the two preference methods are tested on small tasks with automatic
judges. I see these studies as a base to build on, not as results to compare with the papers.</p>
<p>All code, the tests and the raw result files are in the <a href="@@repo@@" target="_blank" rel="noopener">repository</a>.</p>
</section>'''


def section_intro(quant):
    return fill(INTRO, model=esc(quant["model"].split("/")[-1]), params=quant["params_billion"])


def section_setup():
    return fill(SETUP, bridge=listing("How Python calls a kernel (cuda_lib.py, short form)", BRIDGE, "py"), repo=REPO)


def section_quant(quant):
    rows = quant["rows"]
    by = {r["name"]: r for r in rows}
    chart_rows, trows = [], []
    for r in rows:
        kind = "base" if r["bits"] == 16 else ("broken" if r["perplexity"] > 100 else "ok")
        chart_rows.append((r["name"].replace(" (baseline)", ""), r["perplexity"], kind))
        trows.append([esc(r["name"]), f'{r["bits_per_weight"]:.2f}', f'{r["size_gb"]:.2f} GB',
                      f'{100 * r["rel_error"]:.1f}%', big(r["perplexity"])])
    path = "kernels/quant.cu"
    return fill(
        QUANT, params=quant["params_billion"], q_weights=quant["quantized_weights_billion"],
        base_gb=f'{by["FP16 (baseline)"]["size_gb"]:.2f}',
        k_absmax=listing("Largest absolute weight of each group (kernels/quant.cu)", kernel(path, "group_absmax")),
        k_int8=listing("FP32 to INT8 (kernels/quant.cu)", kernel(path, "quantize_int8")),
        k_int4=listing("FP32 to packed INT4: two weights in one byte (kernels/quant.cu)",
                       kernel(path, "to_int4", "quantize_int4_packed")),
        k_unpack=listing("Packed INT4 back to FP32 (kernels/quant.cu)", kernel(path, "dequantize_int4_packed")),
        chart=figure(bar_chart(chart_rows, 18),
                     "Perplexity on WikiText-2 after the weights are quantized and rebuilt. Bars are cut at 18. Lower is better."),
        table=table(["Setting", "Bits per weight", "Size", "Weight error", "Perplexity"], trows),
        base_ppl=f'{by["FP16 (baseline)"]["perplexity"]:.3f}', i8_ppl=f'{by["INT8 group128"]["perplexity"]:.3f}',
        i8_tensor_ppl=f'{by["INT8 tensor"]["perplexity"]:.2f}',
        i4_tensor_err=f'{100 * by["INT4 tensor"]["rel_error"]:.0f}%', i4_tensor_ppl=big(by["INT4 tensor"]["perplexity"]),
        i4_channel_ppl=big(by["INT4 channel"]["perplexity"]), i4_channel_err=f'{100 * by["INT4 channel"]["rel_error"]:.0f}%',
        i4_g128_err=f'{100 * by["INT4 group128"]["rel_error"]:.1f}%', i4_g128_ppl=f'{by["INT4 group128"]["perplexity"]:.2f}',
        i4_g32_ppl=f'{by["INT4 group32"]["perplexity"]:.2f}')


def section_lora(quant, lora):
    pts = smooth([x["loss"] for x in lora["loss_log"]], 25)
    share = f'{100 * lora["lora"]["trainable_params"] / (quant["params_billion"] * 1e9):.2f}%'
    return fill(
        LORA, params=quant["params_billion"], model=esc(quant["model"].split("/")[-1]), rank=lora["lora"]["rank"],
        trainable=f'{lora["lora"]["trainable_params"]:,}', share=share,
        k_forward=listing("The LoRA forward pass: down to rank r and back up (kernels/lora.cu)",
                          kernel("kernels/lora.cu", "project_down", "project_up")),
        k_grad=listing("One kernel for both weight gradients (kernels/lora.cu)", kernel("kernels/lora.cu", "sum_over_tokens")),
        k_logprob=listing("Log-probability of the target token (kernels/logprob.cu)", kernel("kernels/logprob.cu", "token_logprob")),
        steps=lora["steps"], batch=lora["batch"], train_examples=f'{lora["train_examples"]:,}', test_examples=lora["test_examples"],
        kpis=kpis([("accuracy before", pct(lora["accuracy_before"])), ("accuracy after", pct(lora["accuracy_after"])),
                   ("weights trained", share), ("training time", f'{lora["train_minutes"]} min')]),
        chart=figure(line_chart([("", pts, "ch-key")], "training step", "loss (mean of last 25 steps)", y_min=0),
                     "Training loss of LoRA on Banking77."),
        acc_before=pct(lora["accuracy_before"]), acc_after=pct(lora["accuracy_after"]), minutes=lora["train_minutes"],
        base_gb=f'{lora["base_gpu_gb"]:.2f}', peak_gb=f'{lora["peak_train_gpu_gb"]:.2f}')


def section_qlora(lora, qlora):
    src = open(os.path.join(LAB, "cuda_lib.py")).read()
    start = src.index("class QuantLinearFn")
    end = src.find("\n\n\n", start)                     # the class ends at the next blank block
    layer = src[start:end if end > 0 else len(src)].rstrip()
    a = smooth([x["loss"] for x in lora["loss_log"]], 25)
    b = smooth([x["loss"] for x in qlora["loss_log"]], 25)
    rows = [
        ["Base weights on the GPU", f'{lora["base_gpu_gb"]:.2f} GB', f'{qlora["base_gpu_gb"]:.2f} GB'],
        ["Peak memory in training", f'{lora["peak_train_gpu_gb"]:.2f} GB', f'{qlora["peak_train_gpu_gb"]:.2f} GB'],
        ["Time per step", f'{lora["seconds_per_step"]:.2f} s', f'{qlora["seconds_per_step"]:.2f} s'],
        ["Accuracy before training", pct(lora["accuracy_before"]), pct(qlora["accuracy_before"])],
        ["<b>Accuracy after training</b>", f'<b>{pct(lora["accuracy_after"])}</b>', f'<b>{pct(qlora["accuracy_after"])}</b>'],
    ]
    return fill(
        QLORA, k_layer=listing("A frozen layer that lives in 4 bits (cuda_lib.py)", layer, "py"),
        group=qlora["base_storage"].split("group size ")[1].split(" ")[0],
        table=table(["", "LoRA (16-bit base)", "QLoRA (4-bit base)"], rows),
        chart=figure(line_chart([("LoRA, 16-bit base", a, "ch-ink"), ("QLoRA, 4-bit base", b, "ch-key")],
                                "training step", "loss (mean of last 25 steps)", y_min=0),
                     "The two loss curves. The 4-bit run starts higher and then follows the 16-bit run."),
        lora_base_gb=f'{lora["base_gpu_gb"]:.2f}', qlora_base_gb=f'{qlora["base_gpu_gb"]:.2f}',
        lora_peak_gb=f'{lora["peak_train_gpu_gb"]:.2f}', qlora_peak_gb=f'{qlora["peak_train_gpu_gb"]:.2f}',
        lora_sps=f'{lora["seconds_per_step"]:.2f}', qlora_sps=f'{qlora["seconds_per_step"]:.2f}',
        lora_before=pct(lora["accuracy_before"]), qlora_before=pct(qlora["accuracy_before"]),
        lora_after=pct(lora["accuracy_after"]), qlora_after=pct(qlora["accuracy_after"]))


def section_dpo(dpo):
    evals = dpo["evals"]
    pts = [(e["step"], 100 * e["positive_share"]) for e in evals]
    examples = ""
    if dpo.get("examples_before") and dpo.get("examples_after"):
        rows = [[esc(a.split("\n")[0]) + " &hellip;", esc(b.split("\n")[0]) + " &hellip;"]
                for (a, b) in zip(dpo["examples_before"][:2], dpo["examples_after"][:2])]
        examples = table(["Before DPO", "After DPO"], rows)
    return fill(
        DPO, k_sum=listing("Log-probability of a whole answer (kernels/dpo.cu)", kernel("kernels/dpo.cu", "sequence_sum")),
        k_loss=listing("The DPO loss and its gradient (kernels/dpo.cu)", kernel("kernels/dpo.cu", "dpo_loss")),
        train_prefixes=f'{dpo["train_prefixes"]:,}', pairs=dpo["pairs"], steps=dpo["steps"], beta=dpo["beta"],
        test_prefixes=dpo["test_prefixes"],
        kpis=kpis([("positive before", pct(evals[0]["positive_share"])), ("positive after", pct(evals[-1]["positive_share"])),
                   ("pairs", str(dpo["pairs"])), ("training time", f'{dpo["train_minutes"]} min')]),
        chart=figure(line_chart([("", pts, "ch-key")], "training step", "positive continuations (%)", y_min=50, y_max=100,
                                y_fmt="{:.1f}"), "Share of the test continuations that the classifier calls positive."),
        examples=examples, pos_before=pct(evals[0]["positive_share"]), pos_after=pct(evals[-1]["positive_share"]),
        minutes=dpo["train_minutes"])


BEFORE_AFTER = '''# Before training: it answers "are all items different?", the opposite question.
# It passes 0 of 3 tests.
def test_duplicate(arr):
    return len(arr) == len(set(arr))

# After 80 GRPO steps: it passes 3 of 3 tests.
def test_duplicate(arr):
    return len(arr) != len(set(arr))'''


def section_grpo():
    path = os.path.join(LAB, "rl_coding", "results", "grpo_coding.json")
    if not os.path.exists(path):
        return ""
    g = json.load(open(path))
    cfg, held = g["config"], g["held_out"]
    before, after, pair = held["before"], held["after"], held["paired_step80_vs_step0"]
    reward = smooth([s["mean_reward"] for s in g["steps"]], 10)
    passed = smooth([s["pass_rate"] for s in g["steps"]], 10)
    evals = [(e["step"], 100 * e["pass@1"]) for e in held["all_evals"]]
    cu = "rl_coding/kernels/grpo.cu"
    return fill(
        GRPO, k_adv=listing("Group-relative advantage (rl_coding/kernels/grpo.cu)", kernel(cu, "group_advantage_kernel")),
        k_loss=listing("The clipped loss and its gradient (rl_coding/kernels/grpo.cu)", kernel(cu, "grpo_loss_kernel")),
        group=cfg["group_size"], prompts=cfg["prompts_per_step"], steps=cfg["steps"], n_train=g["n_train_prompts"],
        rank=cfg["lora_r"], clip=cfg["clip_eps"], beta=cfg["beta"], hours=f'{g["total_seconds"] / 3600:.1f}', n_eval=after["n"],
        kpis=kpis([("held-out solved, before", pct(before["pass@1"])), ("held-out solved, after", pct(after["pass@1"])),
                   ("problems fixed / broken", f'{pair["fixed"]} / {pair["broken"]}'), ("training steps", str(cfg["steps"]))]),
        chart_reward=figure(line_chart([("mean reward", reward, "ch-key"), ("answers that pass all tests", passed, "ch-ink")],
                                       "training step", "sampled answers on training problems (mean of 10 steps)",
                                       y_min=0.5, y_max=0.9), "The reward of the sampled answers during training."),
        chart_eval=figure(line_chart([("", evals, "ch-key")], "training step", "held-out problems solved (%)", y_min=50,
                                     y_max=62, y_fmt="{:.1f}"), "The score on the held-out problems, measured three times."),
        example=listing("One held-out problem, MBPP 19: does the array contain a duplicate?", BEFORE_AFTER, "py"),
        passed_before=before["n_passed"], passed_after=after["n_passed"], fixed=pair["fixed"], broken=pair["broken"],
        p_value=pair["exact_mcnemar_p"], second_pass=round(g["training_curve_summary"]["steps_per_epoch_over_train_prompts"]))


def section_speed(bench):
    names = ["LoRA, one layer: forward and backward", "Token log-probability: forward and backward",
             "INT4: quantize and rebuild 22.5 M weights"]
    rows = []
    for (name, r) in zip(names, bench["rows"]):
        ratio = r["ours_ms"] / r["pytorch_ms"]
        verdict = f"{ratio:.1f}&times; slower" if ratio > 1.05 else (f"{1 / ratio:.1f}&times; faster" if ratio < 0.95 else "same")
        rows.append([name, f'{r["ours_ms"]:.2f} ms', f'{r["pytorch_ms"]:.2f} ms', verdict])
    (slow, fast) = (bench["rows"][1], bench["rows"][2])
    return fill(SPEED, table=table(["Step", "My kernel", "PyTorch", ""], rows),
                int4_gain=f'{fast["pytorch_ms"] / fast["ours_ms"]:.0f}&times;',
                logprob_loss=f'{slow["ours_ms"] / slow["pytorch_ms"]:.0f}&times;')


KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9"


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
    <link rel="stylesheet" href="{KATEX}/katex.min.css">
    <link rel="stylesheet" href="/assets/styles/site.css?v=20261201b">
    <script defer src="{KATEX}/katex.min.js"></script>
    <script defer src="{KATEX}/contrib/auto-render.min.js"
        onload="renderMathInElement(document.body, {{delimiters: [{{left: '\\\\[', right: '\\\\]', display: true}}, {{left: '\\\\(', right: '\\\\)', display: false}}]}});"></script>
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
        <p>{names}: I rebuilt the core of these {count} methods as small CUDA kernels and tested each one on a
        3-billion-parameter language model. For each method this article gives the problem, the equations, the kernel and the
        numbers of a real run.</p>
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
    sections = [section_intro(quant), section_setup(), section_quant(quant)]
    toc = [("why", "Why"), ("setup", "Setup"), ("quantization", "1. Quantization")]
    methods = ["Quantization"]
    if lora:
        sections.append(section_lora(quant, lora))
        toc.append(("lora", "2. LoRA"))
        methods.append("LoRA")
    if lora and qlora:
        sections.append(section_qlora(lora, qlora))
        toc.append(("qlora", "3. QLoRA"))
        methods.append("QLoRA")
    if dpo:
        sections.append(section_dpo(dpo))
        toc.append(("dpo", "4. DPO"))
        methods.append("DPO")
    grpo = section_grpo()
    if grpo:
        sections.append(grpo)
        toc.append(("grpo", "5. GRPO"))
        methods.append("GRPO")
    if bench:
        sections.append(section_speed(bench))
        toc.append(("speed", "Speed"))
    sections.append(fill(CLOSING, repo=REPO))
    toc.append(("learned", "What I take from this"))
    out = os.path.join(SITE, "blogs", "llm-in-cuda.html")
    open(out, "w").write(page(sections, toc, methods))
    print("wrote", out, "with sections:", [t for (_, t) in toc])


if __name__ == "__main__":
    main()
