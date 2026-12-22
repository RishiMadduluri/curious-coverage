"""Follow-ups in docs/PLAN.md: matched control, longer budget, demo requests, and whether the map's confidence means anything.  followups.py <results branch dir> -> results/followups.json"""
import sys, json, glob; sys.path[:0] = [".", "scripts"]
import numpy as np
from scipy import stats
from analyze import ci, auc
d = sys.argv[1]; out = dict(where="SIMULATION")
def runs(name): return {r["seed"]: r for r in (json.load(open(f)) for f in sorted(glob.glob(f"{d}/{name}_s*/run.json"))) if len(r["exam"]) == r["args"]["rounds"] + 1}
curve = lambda r: np.array(r["exam"], float).mean(1)                                                 # noqa: E731
def arm(R): E = [curve(r) for r in R.values()]; return dict(episodes=next(iter(R.values()))["episodes"], curve=[ci(v) for v in np.array(E).T], final=ci([e[-1] for e in E]), auc=ci([auc(e) for e in E]), seeds=sorted(R)) if E else None
def pair(A, B):
    s = sorted(set(A) & set(B))
    if len(s) < 2: return None
    v = {"final": [curve(A[k])[-1] - curve(B[k])[-1] for k in s], "auc": [auc(curve(A[k])) - auc(curve(B[k])) for k in s]}; return {m: dict(ci(x), p=float(stats.ttest_1samp(x, 0).pvalue)) for m, x in v.items()}
P = {a: runs(f"placed_{a}") for a in ("curious", "uniform", "random")}; blind = runs("blind1200"); LU, LC = runs("plong_uniform"), runs("plong_curious"); ask, rd = runs("placed_ask"), runs("placed_rdemo")
out["control"] = dict(blind=arm(blind), diff=pair(P["uniform"], blind)); out["long"] = dict(uniform=arm(LU), curious=arm(LC), diff=pair(LC, LU))
out["ask"] = dict(ask=arm(ask), random=arm(rd), diff=pair(ask, rd), none=pair(ask, P["curious"]), requests=[dict(q, seed=s) for s, r in ask.items() for q in r["requests"]])
RF = json.load(open(f"{d}/reference.json")); G = np.array(RF["grid"]); xs = np.unique(G[:, 0].round(6)); row = lambda y: [float(np.asarray(y, float)[np.isclose(G[:, 0], x, atol=1e-5)].mean()) for x in xs]     # exploratory: exam success by distance from the base  # noqa: E731
out["reach"] = dict(x=xs.tolist(), demonstrator=row(RF["ok"]), start=row(np.mean([r["exam"][0] for a in P for r in P[a].values()], 0)), practised=row(np.mean([r["exam"][-1] for a in P for r in P[a].values()], 0)), last=ci([row(r["exam"][-1])[-1] for a in P for r in P[a].values()]))
out["ask"]["delivered"] = {n: [sum(bool(q.get("given")) for r in R.values() for q in r["requests"]), sum(len(r["requests"]) for r in R.values())] for n, R in (("ask", ask), ("random", rd))}
q = []                                                                                               # exploratory: exam success in the quarter of cells the map trusts most / least, last map of each run (it predicts the policy going into round 10)
for a in P:
    for r in P[a].values(): p, y = np.array(r["maps"][-1]["exam_p"]), np.array(r["exam"][-2], float); o = np.argsort(-p); n = len(o) // 4; q.append([y[o[:n]].mean(), y.mean(), y[o[-n:]].mean()])
out["trust"] = {k: ci(v) for k, v in zip(("most", "all", "least"), np.array(q).T)}
B = {"ours": [], "latest tests' average": []}                                                        # a fairer simple rival than the all-time average: only the newest round's probes
for a in P:
    for r in P[a].values():
        for k in range(1, len(r["exam"]) - 1): y = np.array(r["exam"][k], float); B["ours"].append(((np.array(r["maps"][k]["exam_p"]) - y) ** 2).mean()); B["latest tests' average"].append(((np.mean([h["ok"] for h in r["log"] if h["round"] == k - 1 and h["k"] == 0]) - y) ** 2).mean())
out["brier"] = {k: float(np.mean(v)) for k, v in B.items()}; print(out["brier"])
L = [h for a in P for r in P[a].values() for h in r["log"] if h["k"]]; out["lessons"] = dict(tried=len(L), placed=sum(h["placed"] for h in L), worked=sum(h["ok"] for h in L))
V = [h["ok"] for a in P for f in glob.glob(f"{d}/{a}_s[0-9]/run.json") for h in json.load(open(f))["log"] if h["k"]]; out["blind_tries"] = dict(n=len(V), worked=float(np.mean(V)))      # varied attempts in the first comparison
def places(R):                                                                                       # exploratory: where each way of choosing spent its lessons, and what came of them
    Z = [(np.array([h["x"][0] for h in r["log"] if h["k"]]), np.array([h["ok"] for h in r["log"] if h["k"]], float)) for r in R]; m = lambda f: float(np.mean([f(x, y) for x, y in Z]))      # noqa: E731
    return dict(far_share=m(lambda x, y: (x > .32).mean()), worked=m(lambda x, y: y.sum()), by_distance={f"{100 * a:.0f}-{100 * b:.0f} cm": m(lambda x, y: y[(x >= a) & (x < b)].mean()) for a, b in ((.17, .22), (.22, .27), (.27, .32), (.32, .38))})
out["places"] = {a: places(P[a].values()) for a in P}; print(out["places"])
json.dump(out, open("results/followups.json", "w"), indent=1)
for k in ("control", "long", "ask"): print(k, {n: (f"{v['final']['mean']:.3f} [{v['final']['lo']:.3f},{v['final']['hi']:.3f}] n={v['final']['n']}" if v and "final" in v else v if n not in ("requests", "delivered") else len(v)) for n, v in out[k].items()})
print(out["ask"]["delivered"], {k: np.round(v, 2).tolist() for k, v in out["reach"].items() if k != "last"}, out["reach"]["last"])
print({k: round(v["mean"], 3) for k, v in out["trust"].items()}, out["lessons"], out["blind_tries"])
