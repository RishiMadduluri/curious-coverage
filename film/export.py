"""Recorded commands -> world transforms of every visible part, for Blender.  export.py <actions.npz|expert> <index> <out.npz> [x y yaw]"""
import sys, os, json; sys.path.insert(0, ".")
import numpy as np, mujoco
from cc import BASE, space as sp
out = os.path.abspath(sys.argv[3]); src, i = sys.argv[1], int(sys.argv[2])
if src == "expert": x = sp.DEMO[i, 1:4]; os.chdir(BASE); import generate as g; A = g.E[int(sp.DEMO[i, 0])][0]
else: d = np.load(src); A = d["actions"][i]; x = np.array(json.load(open(os.path.join(os.path.dirname(src), "run.json")))["log"][i]["x"][:3])
os.chdir(BASE); from twin.env import Twin; from twin import scene as s; from scipy.spatial.transform import Rotation as Rn
e = Twin(brick_friction=1.); e.reset(x); m, d = e.m, e.d; Q = [d.qpos.copy()]
for a in A: e.step(np.asarray(a, np.float32)); Q.append(d.qpos.copy())
parts = [k for k in range(m.ngeom) if m.geom_type[k] == 7 and m.geom_group[k] in (1, 2)]; D = {}; P = np.zeros((len(Q), len(parts), 3), np.float32); W = np.zeros((len(Q), len(parts), 4), np.float32)
for t, q in enumerate(Q):
    d.qpos[:] = q; mujoco.mj_kinematics(m, d)
    for j, k in enumerate(parts): P[t, j] = d.geom_xpos[k]; o = np.zeros(4); mujoco.mju_mat2Quat(o, d.geom_xmat[k]); W[t, j] = o
for j, k in enumerate(parts): h = m.geom_dataid[k]; a, n = m.mesh_vertadr[h], m.mesh_vertnum[h]; f, fn = m.mesh_faceadr[h], m.mesh_facenum[h]; D[f"v{j}"] = m.mesh_vert[a:a + n]; D[f"f{j}"] = m.mesh_face[f:f + fn]
np.savez_compressed(out, pos=P, quat=W, names=[m.mesh(m.geom_dataid[k]).name for k in parts], mats=[m.mat(m.geom_matid[k]).name if m.geom_matid[k] >= 0 else "" for k in parts], table=s.TABLE, lo=sp.LO, hi=sp.HI, ok=e.success, **D); print(P.shape, "success", e.success)
