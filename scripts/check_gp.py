"""Does the map recover a known synthetic skill region, and is it better calibrated than a plain GP? No robot involved."""
import sys, time; sys.path.insert(0, ".")
import numpy as np
from cc import gp, space as sp
rng = np.random.default_rng(0); L = np.array([.03, .03, 18., .7]); C = [np.c_[sp.DEMO[:, 1:4], np.ones(len(sp.DEMO))]]; X, r, y = np.empty((0, 4)), [], []; truth = lambda x, c: gp.sig(3 - 2.2 * gp.near(x, c, L)); Z = sp.sample(rng, 800); print("grid cells", len(sp.grid()))  # noqa: E731
for k in range(4):
    x = sp.sample(rng, 40); s = rng.random(40) < truth(x, C[k]); X = np.r_[X, x]; r += [k] * 40; y += list(s); C.append(np.r_[C[k], x[rng.random(40) < .3]]); T = truth(Z, C[k + 1]); o = rng.random(800) < T; m = {}
    for n, g in (("ours", gp.Map()), ("plain", gp.Map(plain=True))): t = time.time(); g.fit(X, r, y, C); p, _ = g.predict(Z, C[k + 1], k + 1); m[n] = (round(float(((p - o) ** 2).mean()), 4), round(float(-(o * np.log(p + 1e-9) + (1 - o) * np.log(1 - p + 1e-9)).mean()), 3), f"{time.time() - t:.1f}s")
    print("round", k, "true mean", T.mean().round(3), "Brier, log loss, fit time:", m, flush=True)
g = gp.Map().fit(X, r, y, C); t = time.time(); i, v, info = gp.expected_gain(g, gp.Map(b0=[-1., -.6]), sp.sample(rng, 1200), sp.sample(rng, 700), C[-1], 4, 30); print("pick 30:", f"{time.time() - t:.1f}s", "value first/last", v[0].round(5), v[-1].round(5))
