# New runs of the bistable map S1 from the two papers: x(t+1) = 10x/(1+x^2) + w, w ~ N(0,1)
import json, sys
import numpy as np
rng = np.random.default_rng(3)

def step(x):
    return 10 * x / (1 + x * x) + rng.standard_normal(x.shape)

out = {}

# 1) dependence against distance in time (ensemble of independent runs)
M = 1_000_000
x = rng.normal(0, 3, M)
for _ in range(300):
    x = step(x)
x0 = x.copy()
funcs = {"x": lambda v: v, "sign": np.sign, "tanh": np.tanh, "cube": lambda v: v ** 3,
         "mix": lambda v: v + 0.3 * v * v}
g0 = {k: f(x0) for k, f in funcs.items()}
rho = {k: [1.0] for k in funcs}
L = 420
for n in range(1, L + 1):
    x = step(x)
    for k, f in funcs.items():
        rho[k].append(float(abs(np.corrcoef(g0[k], f(x))[0, 1])))
out["rho"] = rho
out["floor"] = 2.5 / np.sqrt(M)
r = np.array(rho["x"])
sl = np.polyfit(np.arange(20, 200), np.log(r[20:200]), 1)
print("decay fit: rho ~ %.3f * %.5f^n  (time constant %.1f steps)" % (np.exp(sl[1]), np.exp(sl[0]), -1 / sl[0]))
print("rho x at 0,1,5,50,100,200,300,400:", [round(r[i], 5) for i in (0, 1, 5, 50, 100, 200, 300, 400)])
print("floor", out["floor"])

# 2) histograms: raw value (T = 1) and the time average over T steps
def kurt(v):
    v = v - v.mean()
    return float((v ** 4).mean() / (v ** 2).mean() ** 2)
K = 20000
x = rng.normal(0, 3, K)
for _ in range(300):
    x = step(x)
out["hist1"] = x[:20000].tolist()
print("T=1 kurtosis", kurt(x), "std", x.std())
s = np.zeros(K)
marks = {100: None, 1000: None, 2000: None, 5000: None}
for t in range(1, 5001):
    x = step(x)
    s += x
    if t in marks:
        marks[t] = (s / np.sqrt(t)).copy()
        print("T=%d kurtosis %.3f (Gaussian = 3) std %.2f" % (t, kurt(marks[t]), marks[t].std()))
for t, v in marks.items():
    out["avg%d" % t] = np.round(v, 3).tolist()
out["hist1"] = np.round(np.array(out["hist1"]), 3).tolist()

# 3) scatter pairs for the population average (as in the first paper's figure)
def pairs(n, dots):
    x = rng.normal(0, 3, (dots, n))
    for _ in range(300):
        x = step(x)
    nxt = step(x)
    return np.round(np.stack([x.sum(1), nxt.sum(1)], 1) / np.sqrt(n), 3).tolist()
out["pairs1"] = pairs(1, 700)
out["pairs100"] = pairs(100, 700)
json.dump(out, open(sys.argv[1], "w"))
