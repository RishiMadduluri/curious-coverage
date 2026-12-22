"""The task space the robot is curious about: brick x, y (m), rotation (deg, repeats every 90) and light (1 = as in the demos)."""
import json
import numpy as np
from . import BASE, ROOT

LO = np.array([.17, -.115, -45., .2]); HI = np.array([.37, .125, 45., 1.2]); T = 450
BOWL = json.loads((BASE / "results/camera_front.json").read_text())["bowl"]
DEMO = (lambda B: B[np.isfinite(B[:, 1])])(np.load(BASE / "data/brick_start.npy"))              # episode, x, y, yaw, ... of the measured real demos

def valid(X):
    """Starts that count: clear of the bowl and inside the arm's comfortable reach (the limits the source project uses)."""
    X = np.atleast_2d(X); return (np.hypot(X[:, 0] - BOWL["x"], X[:, 1] - BOWL["y"]) > BOWL["rim_radius"] + .032) & (np.hypot(X[:, 0], X[:, 1]) < .37)

def sample(rng, n):
    out = np.empty((0, 4))
    while len(out) < n: X = rng.uniform(LO, HI, (4 * n, 4)); out = np.r_[out, X[valid(X)]]
    return out[:n]

def sobol(seed, n):
    """Uniform practice: an even, scrambled low-discrepancy sweep."""
    from scipy.stats import qmc
    X = qmc.scale(qmc.Sobol(4, seed=seed).random(4096), LO, HI); return X[valid(X)][:n]

def grid(nx=6, ny=7, nyaw=3, lights=(.3, .65, 1.)):
    """The fixed exam: cell centres nobody practises on. Never shown to any method."""
    c = lambda i, n: LO[i] + (np.arange(n) + .5) * (HI[i] - LO[i]) / n                          # noqa: E731
    G = np.stack(np.meshgrid(c(0, nx), c(1, ny), c(2, nyaw), lights, indexing="ij"), -1).reshape(-1, 4); return G[valid(G)]

def dyaw(a, b): return (a - b + 45) % 90 - 45
