"""Reference line: how many exam starts can the stand-in demonstrator solve?  It sees the true brick position; no practising robot does."""
import os, sys, json; sys.path.insert(0, ".")
import numpy as np
from cc import space as sp, world as w
if __name__ == "__main__":
    G = sp.grid(); pool = w.Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 3)) - 1); A = pool.map(w._expert, [(x, i) for i, x in enumerate(G)]); ok = [int(a is not None) for a in A]
    json.dump(dict(where="SIMULATION", grid=np.asarray(G).tolist(), ok=ok), open(sys.argv[1], "w")); print("demonstrator", sum(ok), "of", len(ok))
