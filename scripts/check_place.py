"""How well can the arm place a brick by itself, and how often does the aimed pickup then work?  check_place.py <n> <workers>"""
import sys, time; sys.path.insert(0, ".")
import numpy as np
from cc import space as sp, world as w
if __name__ == "__main__":
    n = int(sys.argv[1]); pool = w.Pool(int(sys.argv[2])); X = sp.sobol(99, n); t = time.time(); Y = pool.map(w._place, [(x, 300 + i) for i, x in enumerate(X)]); k = [i for i, y in enumerate(Y) if y is not None]; print("placed", len(k), "of", n, f"{time.time() - t:.0f}s", flush=True)
    if k:
        D = np.array([np.r_[(Y[i][:2] - X[i][:2]) * 1000, sp.dyaw(Y[i][2], X[i][2])] for i in k]); print("placing error mm, mm, deg: median", np.median(abs(D), 0).round(1), "90%", np.percentile(abs(D), 90, 0).round(1)); A = pool.map(w._aimed, [(Y[i], X[i], 900 + i, 0) for i in k]); print("aimed pickup works", sum(bool(a and a["ok"]) for a in A), "lifts", sum(bool(a and a["lifted"]) for a in A), "of", len(k), f"{time.time() - t:.0f}s")
        E = pool.map(w._aimed, [(X[i], X[i], 900 + i, 0) for i in k]); print("same with perfect knowledge", sum(bool(a and a["ok"]) for a in E))
