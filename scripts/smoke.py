"""Small end-to-end check of the rollout engine: demo starts, the stand-in expert, exact replay, and a varied attempt."""
import sys, time; sys.path.insert(0, ".")
import numpy as np
from cc import space as sp, world as w, policy as p
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6; t = time.time(); pool = w.Pool(2); pi = p.Policy(); print(f"up {time.time() - t:.0f}s {pi.dev}", flush=True)
    D = np.c_[sp.DEMO[:n, 1:4], np.ones(n)]; t = time.time(); R = pool.rollout(pi, D, batch=n); print("demo starts", [int(r["ok"]) for r in R], f"{time.time() - t:.0f}s", flush=True)
    t = time.time(); q = pool.map(w._replay, [(r["x"], r["seed"], r["actions"], {0, 120}) for r in R]); print("replay agrees", [a == r["ok"] for (a, _), r in zip(q, R)], "states match", [bool(np.allclose(o[1][1], r["states"][120], atol=1e-4)) for (_, o), r in zip(q, R)], f"{time.time() - t:.0f}s", flush=True)
    X = sp.sample(np.random.default_rng(0), n); t = time.time(); E = pool.map(w._expert, [(x, i) for i, x in enumerate(X)]); print("expert", [int(a is not None) for a in E], f"{time.time() - t:.0f}s", flush=True)
    V = np.tile([.025, 0, 0], (n, 1)); t = time.time(); R2 = pool.rollout(pi, D, V, batch=n); from twin import scene as sc; import generate as g
    lo = [(g.fk(sc.to_sim(r["actions"][k]))[0] - g.fk(sc.to_sim(s["actions"][k]))[0]).round(4) for r, s in zip(R2, R) for k in [80]]; print("25 mm shift moves the plan by", np.array(lo).mean(0), "still in bowl:", [int(r["ok"]) for r in R2], f"{time.time() - t:.0f}s")
