"""Project page from real result files.  build.py <results/summary.json> <run.json of the showcase curious run> <out.html> [video]
Every number on the page is read from the files; the wording of the headline finding follows the sign and interval of the result."""
import sys, json, os; sys.path[:0] = [".", "film"]
import numpy as np
from cc import space as sp
from textures import field, history, lattice
S = json.load(open(sys.argv[1])); run = json.load(open(sys.argv[2])); out = sys.argv[3]; video = sys.argv[4] if len(sys.argv) > 4 else ""; H = history(run); n = 26; L = lattice(n); E = run["args"]["episodes"]; frames = []
for r in range(len(run["maps"])):
    for j in range(4): k = int(E * (r + j / 4)); p, u, ok = field(run, H, k, r, L); frames.append(dict(n=k, p=(p * 99).round().astype(int).ravel().tolist(), u=(np.clip(u, 0, .5) * 198).round().astype(int).ravel().tolist()))
A = S["arms"]; c, un, ra = (A.get(k) for k in ("curious", "uniform", "random")); P = S["paired"]; pct = lambda v: f"{100 * v:.0f}%"                       # noqa: E731
d = P.get("curious - uniform", {}).get("auc"); base = c["curve"][0]["mean"]; end = c["final"]["mean"]
if d and d["lo"] > 0: title = "A robot that maps its own ignorance, then practices there"; verdict = f"Choosing where to practice beat an even sweep by {100 * d['mean']:.1f} points on average over the practice budget (95% interval {100 * d['lo']:.1f} to {100 * d['hi']:.1f})."
elif d and d["hi"] < 0: title = "A robot that maps its own ignorance. An even sweep still taught it more"; verdict = f"Choosing where to practice was {-100 * d['mean']:.1f} points worse on average than an even sweep (95% interval {-100 * d['hi']:.1f} to {-100 * d['lo']:.1f} worse)."
else: title = "A robot that maps its own ignorance, then practices there"; verdict = "Choosing where to practice was not clearly better or worse than an even sweep." + (f" The difference was {100 * d['mean']:+.1f} points (95% interval {100 * d['lo']:+.1f} to {100 * d['hi']:+.1f})." if d else "")
data = dict(nx=n, ny=len(L[1]), frames=frames, ok=sp.valid(L[2][0]).astype(int).tolist(), tries=[[round(h["x"][0], 3), round(h["x"][1], 3), h["ok"], i] for i, h in enumerate(run["log"])], lo=sp.LO.tolist(), hi=sp.HI.tolist(), bowl=[sp.BOWL["x"], sp.BOWL["y"], sp.BOWL["rim_radius"]], demos=sp.DEMO[:, 1:3].round(3).tolist(), asks=[q for q in S.get("requests", []) if q.get("given") and "tried" in q][:6],
    arms=[dict(name=nm, x=A[k]["episodes"], m=[v["mean"] for v in A[k]["curve"]], lo=[v["lo"] for v in A[k]["curve"]], hi=[v["hi"] for v in A[k]["curve"]]) for k, nm in (("curious", "Curious"), ("uniform", "Uniform sweep"), ("random", "Random")) if k in A], rel=S.get("reliability", []), cal=S.get("calibration", {}))
T = open("site/template.html").read(); vid = f'<video controls playsinline preload="metadata" poster="poster.jpg" src="{video}"></video>' if video else ""
for k, v in dict(TITLE=title, VERDICT=verdict, BASE=pct(base), END=pct(end), SEEDS=str(c["final"]["n"]), BUDGET=f"{c['episodes'][-1]:,}", CELLS=str(len(run["grid"])), VIDEO=vid, DATA=json.dumps(data, separators=(",", ":")).replace("</", "<\\/")).items(): T = T.replace("{{" + k + "}}", v)
open(out, "w").write(T); print(out, len(T) // 1024, "KB |", title, "|", verdict)
