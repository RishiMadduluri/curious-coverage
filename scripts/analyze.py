"""All comparisons in docs/PLAN.md from finished runs.  analyze.py <runs dir> <out.json>   (one comparison per directory: runs/first = blind practice, runs/second = self-placed)"""
import sys, json, glob, os; sys.path.insert(0, ".")
import numpy as np
from scipy import stats
from cc import gp, space as sp
sys.path.insert(0, "film"); from textures import history
def ci(v): v = np.asarray(v, float); n = len(v); h = stats.t.ppf(.975, n - 1) * v.std(ddof=1) / n ** .5 if n > 1 else np.nan; return dict(mean=float(v.mean()), lo=float(v.mean() - h), hi=float(v.mean() + h), n=n, each=v.round(4).tolist())
def load(d):
    R = {}
    for f in sorted(glob.glob(f"{d}/*/run.json")):
        r = json.load(open(f))
        if r["seed"] >= 90 or len(r["exam"]) < r["args"]["rounds"] + 1: continue
        R.setdefault(r["arm"] + ("" if r["demos"] == "none" else "+" + r["demos"]), {})[r["seed"]] = r
    return R
def auc(e): return float(np.trapezoid(e, dx=1 / (len(e) - 1)))
if __name__ == "__main__":
    R = load(sys.argv[1]); out = dict(where="SIMULATION", arms={}, paired={}, calibration={}); any_ = next(iter(next(iter(R.values())).values())); G = np.array(any_["grid"]); C0 = np.c_[sp.DEMO[:, 1:4], np.ones(len(sp.DEMO))]; far = gp.near(G, C0, np.array([.02, .02, 15., .5])) ; far = far > np.median(far)
    for a, S in R.items():
        E = {s: np.array(r["exam"], float) for s, r in S.items()}; out["arms"][a] = dict(episodes=any_["episodes"], curve=[ci([e[k].mean() for e in E.values()]) for k in range(len(any_["episodes"]))], auc=ci([auc(e.mean(1)) for e in E.values()]), final=ci([e[-1].mean() for e in E.values()]), far=ci([e[-1][far].mean() for e in E.values()]), cells=np.mean([e for e in E.values()], 0).round(3).tolist(), kept=ci([sum(h["ok"] for h in r["log"]) for r in S.values()]))
    for a, b in (("curious", "uniform"), ("curious", "random"), ("curious", "uncertain"), ("curious", "failure"), ("curious+ask", "curious+random"), ("curious+ask", "curious")):
        s = sorted(set(R.get(a, {})) & set(R.get(b, {})))
        if len(s) > 1: f = lambda r: np.array(r["exam"], float).mean(1); d = {m: [g(f(R[a][k])) - g(f(R[b][k])) for k in s] for m, g in (("auc", auc), ("final", lambda e: e[-1]))}; out["paired"][f"{a} - {b}"] = {m: dict(ci(v), p=float(stats.ttest_1samp(v, 0).pvalue)) for m, v in d.items()}   # noqa: E731
    B = {"ours": [], "plain GP": [], "always the average": []}; LL = {k: [] for k in B}; bins = []
    for a in ("curious", "uniform", "random"):
        for r in R.get(a, {}).values():
            X, rd, Y, K, C = history(r)
            for k in range(1, len(r["exam"]) - 1):
                u = (rd < k) & (K == 0); y = np.array(r["exam"][k], float); P = {"always the average": np.full(len(y), np.clip(Y[u].mean(), .01, .99))}
                P["ours"] = np.clip(r["maps"][k]["exam_p"], 1e-6, 1 - 1e-6); m = gp.Map(plain=True).fit(X[u], rd[u], Y[u], C[: k + 1]); P["plain GP"] = np.clip(m.predict(G, C[k], k)[0], 1e-6, 1 - 1e-6)      # ours: as the robot predicted at the time
                for n, p in P.items(): B[n].append(((p - y) ** 2).mean()); LL[n].append(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean())
                bins.append(np.c_[P["ours"], y])
    out["calibration"] = {n: dict(brier=float(np.mean(B[n])), logloss=float(np.mean(LL[n])), maps=len(B[n])) for n in B if B[n]}
    if bins: Z = np.concatenate(bins); q = np.clip((Z[:, 0] * 10).astype(int), 0, 9); out["reliability"] = [[float(Z[q == i, 0].mean()), float(Z[q == i, 1].mean()), int((q == i).sum())] for i in range(10) if (q == i).sum() > 30]
    out["requests"] = [dict(q, seed=s) for s, r in R.get("curious+ask", {}).items() for q in r["requests"]]; json.dump(out, open(sys.argv[2], "w"), indent=1)
    for a, v in out["arms"].items(): print(f"{a:16s} n={v['final']['n']} final {v['final']['mean']:.3f} [{v['final']['lo']:.3f}, {v['final']['hi']:.3f}]  area {v['auc']['mean']:.3f}  far {v['far']['mean']:.3f}  kept {v['kept']['mean']:.0f}  curve", [round(c["mean"], 2) for c in v["curve"]])
    for k, v in out["paired"].items(): print(f"{k}: " + "; ".join(f"{m} {d['mean']:+.3f} [{d['lo']:+.3f}, {d['hi']:+.3f}] p={d['p']:.3f}" for m, d in v.items()))
    print(out["calibration"])
