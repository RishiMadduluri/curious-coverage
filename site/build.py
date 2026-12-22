"""Project page from real result files.  build.py <showcase run.json> <out.html> [video]     (reads results/first.json, second.json, followups.json, runs/hpc/reference.json)
Every number is read from the files; each finding's wording follows the sign and interval of its result."""
import sys, json; sys.path[:0] = [".", "film"]
import numpy as np
from cc import space as sp
from textures import field, history, lattice, per_round
S1, S, Q = (json.load(open(f"results/{f}.json")) for f in ("first", "second", "followups")); run = json.load(open(sys.argv[1])); out = sys.argv[2]; video = sys.argv[3] if len(sys.argv) > 3 else ""; ref = json.load(open("runs/hpc/reference.json"))
ok = next(v for v in ref.values() if isinstance(v, list) and len(v) == len(run["grid"]) and not isinstance(v[0], list)); demo = float(np.mean(ok))
H = history(run); n = 26; Lt = lattice(n); E = run["args"]["episodes"]; M = per_round(run); frames = []
for r in range(len(run["maps"])):
    for j in range(4): k = int(M * (r + j / 4)); p, u, _ = field(run, H, k, r, Lt); frames.append(dict(n=k * E // M, k=k, p=(p * 99).round().astype(int).ravel().tolist(), u=(np.clip(u, 0, .5) * 198).round().astype(int).ravel().tolist()))
p, u, _ = field(run, H, len(run["log"]), len(run["maps"]) - 1, Lt); frames.append(dict(n=E * len(run["maps"]), k=len(run["log"]), p=(p * 99).round().astype(int).ravel().tolist(), u=(np.clip(u, 0, .5) * 198).round().astype(int).ravel().tolist()))
A = S["arms"]; c = A["curious"]; d = S["paired"]["curious - uniform"]["auc"]; pct = lambda v: f"{100 * v:.0f}%"; iv = lambda d, k=1: f"95% interval {100 * d['lo']:+.{k}f} to {100 * d['hi']:+.{k}f}"          # noqa: E731
line = lambda a, name, col: dict(name=name, c=col, x=a["episodes"], m=[v["mean"] for v in a["curve"]], lo=[v["lo"] for v in a["curve"]], hi=[v["hi"] for v in a["curve"]])                             # noqa: E731
if d["lo"] > 0: ct, vd = "Curiosity helped", f"Choosing where to practice beat an even sweep by {100 * d['mean']:.1f} points on average over the budget ({iv(d)})."
elif d["hi"] < 0: ct, vd = "An even sweep taught it more than curiosity", f"Choosing where to practice was {-100 * d['mean']:.1f} points worse on average than an even sweep ({iv(d)})."
else: ct, vd = "Curiosity did not beat an even sweep", f"I let the map pick the places where a lesson should open the most new ground. Over the whole budget it scored {100 * d['mean']:+.1f} points against an even sweep ({iv(d)}), and it finished level with random places too."
r2 = S["paired"]["curious - random"]["auc"]; assert r2["lo"] < 0 < r2["hi"], "the sentence about random places needs rewriting"
ctl = Q["control"]; blind = ctl["blind"] if ctl["diff"] else None; b = blind or S1["arms"]["uniform"]; df = ctl["diff"] and ctl["diff"]["final"]
if df: control = f"With the same number of training steps and the same seeds, self-placed practice ended {100 * df['mean']:.0f} points ahead of blind practice ({iv(df, 0)})."; note = f"Both lines practice on an even sweep of the table. Self-placed: {A['uniform']['final']['n']} seeds. Blind: {b['final']['n']} seeds, same training steps."
else: control = ""; note = f"Both lines practice on an even sweep of the table. The blind runs ({b['final']['n']} seeds) used 400 training steps a round and the self-placed runs 1,200, so part of the gap could come from training longer."
lg = Q["long"]; long = ""
if lg["diff"]:
    u, v, x = lg["uniform"]["final"], lg["curious"]["final"], lg["diff"]["final"]; ep = lg["uniform"]["episodes"][-1]; say = "Curiosity did pull ahead there" if x["lo"] > 0 else "The even sweep stayed ahead there" if x["hi"] < 0 else "That did not separate them either"
    long = f"With three times the budget ({ep:,} episodes, {x['n']} seeds) the arm reached {pct(v['mean'])} curious and {pct(u['mean'])} uniform. {say} ({100 * x['mean']:+.1f} points, {iv(x)})."
ak, W = Q["ask"], Q["reach"]; (gave, asked), cm = ak["delivered"]["ask"], [100 * x for x in W["x"]]; far = [100 * q["x"][0] for q in ak["requests"]]; assert gave == 0 and W["demonstrator"][-1] == 0 and min(W["demonstrator"][:-2]) == 1, "the section on asking needs rewriting"
asktxt = f"After each round the arm can ask for one demo, at a place where its own lessons keep failing and a demo should open the most new ground. Over {ak['ask']['final']['n']} runs it asked {asked} times, always at the far edge of the table, {min(far):.0f} to {max(far):.0f} cm in front of its base. In simulation the answer comes from a stand-in for me, a program that bends one of my real demos to the new spot, and it failed at every one of those places.</p><p>The exam shows the same edge. The stand-in solves every start up to {cm[-3]:.0f} cm out, {pct(W['demonstrator'][-2])} at {cm[-2]:.0f} cm and none at {cm[-1]:.0f} cm. So the arm found where its teacher stops, but no requested demo was ever delivered, and I can't say yet whether asking helps. Practice did reach a little past that edge: in the farthest row the arm went from {pct(W['start'][-1])} to {pct(W['practised'][-1])}."
seen, asks = set(), []
for q in sorted(ak["requests"], key=lambda q: -q["tried"]):
    if q["seed"] not in seen and len(asks) < 1: seen.add(q["seed"]); c100 = 100 * q["crack_chance"]; asks.append(f"I tried {q['tried']} lessons around here and none worked. I give the next one {'less than a 1%' if c100 < 1 else f'a {c100:.0f}%'} chance. Please show me once.")
L = Q["lessons"]; B0 = "latest tests' average"
data = dict(nx=n, ny=len(Lt[1]), frames=frames, ok=sp.valid(Lt[2][0]).astype(int).tolist(), tries=[[round(h["x"][0], 3), round(h["x"][1], 3), h["ok"], i] for i, h in enumerate(run["log"])], lo=sp.LO.tolist(), hi=sp.HI.tolist(), bowl=[sp.BOWL["x"], sp.BOWL["y"], sp.BOWL["rim_radius"]], demos=sp.DEMO[:, 1:3].round(3).tolist(), asks=asks, ref=demo, trust=Q["trust"], rel=S["reliability"],
    main=[line(A["uniform"], "Self-placed", "--c1"), line(b, "Blind", "--c2")], arms=[line(A["curious"], "Curious", "--c1"), line(A["uniform"], "Uniform", "--c2"), line(A["random"], "Random", "--c3")])
T = open("site/template.html").read(); vid = f'<video controls playsinline preload="metadata" poster="poster.jpg" src="{video}"></video>' if video else ""
for k, v in dict(CURTITLE=ct, VERDICT=vd, BASE=pct(c["curve"][0]["mean"]), END=pct(np.mean([A[a]["final"]["mean"] for a in A])), BUDGET=f"{c['episodes'][-1]:,}", BLINDHIT=pct(Q["blind_tries"]["worked"]), PLACED=pct(L["placed"] / L["tried"]), AIMED=pct(L["worked"] / L["placed"]), CONTROL=control, CONTROLNOTE=note, LONG=long, SEEDS=str(c["final"]["n"]), CELLS=str(len(run["grid"])), MOST=pct(Q["trust"]["most"]["mean"]), LEAST=pct(Q["trust"]["least"]["mean"]), B1=f"{Q['brier']['ours']:.3f}", B2=f"{Q['brier'][B0]:.3f}", ASK=asktxt, VIDEO=vid, DATA=json.dumps(data, separators=(",", ":")).replace("</", "<\\/")).items(): T = T.replace("{{" + k + "}}", v)
assert "{{" not in T; open(out, "w").write(T); print(out, len(T) // 1024, "KB |", ct, "|", vd, "|", control, "|", long, "| demonstrator", round(demo, 3))
