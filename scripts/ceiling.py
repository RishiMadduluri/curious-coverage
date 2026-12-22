"""Diagnosis (seed 99, not part of any comparison): is the policy starved of lessons, or unable to learn from them?  ceiling.py <lessons>
Lessons come from the stand-in demonstrator, spread evenly over the task space, so this is an upper bound for practice, not a method."""
import os, sys, json, time; sys.path.insert(0, ".")
import numpy as np
from cc import space as sp, world as w
from cc.loop import handful, study, exam
from cc.policy import Memory, Policy, finetune
if __name__ == "__main__":
    n = int(sys.argv[1]); t0 = time.time(); pool = w.Pool(11); pi = Policy(); mem = Memory(); G = sp.grid(); rng = np.random.default_rng(99); study(pool, pi, mem, handful(pool, 10), True)
    X = sp.sobol(99, 2 * n); A = pool.map(w._expert, [(x, 5000 + i) for i, x in enumerate(X)]); L = [(x, 5000 + i, a) for i, (x, a) in enumerate(zip(X, A)) if a is not None][:n]; print(len(L), "lessons, solved", np.mean([a is not None for a in A]).round(2), f"{time.time() - t0:.0f}s", flush=True)
    for k in range(0, len(L), 60): study(pool, pi, mem, L[k:k + 60])
    out = []; done = 0
    for s in (1000, 2000, 3000): l = finetune(pi, mem, s, 1e-4, rng); done += s; e = exam(pool, pi, G); out.append([done, float(e.mean())]); print(f"{len(L)} lessons, {done} steps: exam {e.mean():.3f}, loss {l[-1]:.3f}, {time.time() - t0:.0f}s", flush=True)
    json.dump(out, open(f"{sys.argv[2]}/ceiling_{n}.json", "w"))
