"""README charts from results/*.json -> media/*.png"""
import json
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
S, S1, Q = (json.load(open(f"results/{f}.json")) for f in ("second", "first", "followups")); INK, SOFT, BLUE, ORANGE, GREEN = "#14161a", "#565c66", "#0f3ccf", "#d1440c", "#0b7a45"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "axes.edgecolor": "#c9ccd1", "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e3e5e8", "axes.axisbelow": True, "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlepad": 14, "xtick.major.size": 0, "ytick.major.size": 0})
REF = 100 * np.mean(json.load(open("results/reference.json"))["ok"])
def curves(ax, arms, title):
    ends = []
    for a, name, c in arms: x = a["episodes"]; m, lo, hi = (100 * np.array([v[k] for v in a["curve"]]) for k in ("mean", "lo", "hi")); ax.fill_between(x, lo, hi, color=c, alpha=.13, lw=0); ax.plot(x, m, color=c, lw=2.2, label=name); ends.append([m[-1], m[-1], name, c, x[-1]])
    ends.sort()
    for i, e in enumerate(ends):
        if i: e[1] = max(e[1], ends[i - 1][1] + 5)
        ax.annotate(f"{e[0]:.0f}% {e[2]}", (e[4], e[1]), xytext=(8, 0), textcoords="offset points", va="center", color=INK); ax.plot([e[4]], [e[0]], "o", ms=6, color=e[3], clip_on=False)
    ax.axhline(REF, color=SOFT, lw=1.2, ls=(0, (4, 3))); ax.text(20, REF - 1.5, f"demonstrator, {REF:.0f}%", color=SOFT, fontsize=11, va="top"); len(arms) > 2 and ax.legend(frameon=False, loc="lower right"); ax.set(ylim=(0, 85), xlim=(0, 3000), yticks=(0, 20, 40, 60, 80), xticks=(0, 1000, 2000, 3000), xlabel="practice episodes", title=title); ax.yaxis.set_major_formatter("{x:.0f}%"); ax.xaxis.set_major_formatter("{x:,.0f}")
def save(f, n): f.savefig(f"media/{n}.png", dpi=170, facecolor="white", bbox_inches="tight", pad_inches=.2); plt.close(f)
A = S["arms"]; f, ax = plt.subplots(figsize=(8.6, 4.4)); curves(ax, [(A["uniform"], "self-placed", BLUE), (Q["control"]["blind"], "blind", ORANGE)], "Unseen starts solved"); save(f, "self_placed_vs_blind")
f, ax = plt.subplots(figsize=(8.6, 4.4)); curves(ax, [(A["curious"], "curious", BLUE), (A["uniform"], "even sweep", ORANGE), (A["random"], "random", GREEN)], "Unseen starts solved, by how practice places are chosen"); save(f, "choosing_places")
f, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2), width_ratios=(1.7, 1), gridspec_kw=dict(wspace=.22)); W = Q["reach"]; x = np.arange(len(W["x"]))
for k, n, c, o in (("demonstrator", "demonstrator", "#b4b8bf", -.21), ("practised", "arm after 3,000 episodes", BLUE, .21)):
    v = 100 * np.array(W[k]); a.bar(x + o, v, .39, color=c, label=n)
    for i, y in enumerate(v): a.text(i + o, y + 1.5, f"{y:.0f}", ha="center", fontsize=10.5, color=SOFT)
a.set(xticks=x, xticklabels=[f"{100 * d:.0f} cm" for d in W["x"]], ylim=(0, 118), yticks=(0, 25, 50, 75, 100), xlabel="distance from the arm's base", title="Unseen starts solved, by distance"); a.yaxis.set_major_formatter("{x:.0f}%"); a.legend(frameon=False, loc="upper right", ncols=2, fontsize=11, borderaxespad=0)
t = [100 * Q["trust"][k]["mean"] for k in ("least", "all", "most")]; b.bar(range(3), t, .56, color=["#a9bbf0", "#5f7fe0", BLUE]); [b.text(i, y + 1.5, f"{y:.0f}%", ha="center", color=INK) for i, y in enumerate(t)]
b.set(xticks=range(3), xticklabels=["least trusted\nquarter", "all starts", "most trusted\nquarter"], ylim=(0, 118), yticks=(0, 25, 50, 75, 100), title="What the map trusts, it solves"); b.yaxis.set_major_formatter("{x:.0f}%"); save(f, "distance_and_trust")
