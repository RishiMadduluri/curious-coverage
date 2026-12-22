"""My cached-feature forward pass must equal LeRobot's own policy, and chunked save/restore must equal an uninterrupted simulation."""
import os, sys; sys.path.insert(0, ".")
import numpy as np, torch
from cc import space as sp, world as w, policy as p, BASE
if __name__ == "__main__":
    os.chdir(BASE); import evaluate as ev; from twin.env import Twin
    pi = p.Policy(); e = Twin(brick_friction=1.); x0 = np.r_[sp.DEMO[0, 1:4], 1.]; e.rng = np.random.default_rng([0, 0]); st = e.reset(x0[:3]); f, wr = e.images()
    ref = ev.Policy(p.ckpt(), pi.dev); a = ref.chunk(st, f, wr); b = pi.act([(st, f, wr)])[0]; print("LeRobot vs mine, max abs difference (deg):", np.abs(a - b).max(), "| cams", pi.cams, "| stats", [k for k in pi.s if "mean" in k])
    Q = [st]
    for k in range(100): Q.append(e.step(a[k].astype(np.float32)))
    w.W["env"] = Twin(brick_friction=1.); s, im, _, _ = w._advance((dict(x=x0, var=np.zeros(3), seed=0), None, (), True)); print("first image equal", np.abs(im[1].astype(int) - f).max(), "state", np.abs(im[0] - st).max())
    s, im, _, _ = w._advance((s, a[:50], (), True)); s, im, _, _ = w._advance((s, a[50:], (), True)); print("chunked vs continuous state difference:", np.abs(np.array(s["st"]) - np.array(Q)).max())
