"""Can a hooked panel (battery door, cell guard) be swung open and unhooked?   hinge.py <chassis.json> [name ...]

chassis.json "hinges": [{"name": ..., "moving": [...], "fitted": [...],
  "face": 180,          the way the panel lifts off, in degrees from +X
  "pivot": [r, z],      the hook: radius along that direction, and height
  "to": 15,             furthest tilt to try, degrees
  "slide": [-0.3, 2.7], how far it may slide along Z while tilting
  "clear": 2.4}]        how far the hook must come out to count as free
Searches every tilt and shift for a connected path from shut to free, and prints it. Leave the battery out of "fitted" only if it comes
out first. A pose is allowed while no surface point sits more than 0.08 mm inside a fitted part."""
import sys
import tempfile
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, H, grid, occupied, workers

SZ, ST, TOL = .15, .15, .08
T = XS = None


def turn(p, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    q = np.array(p, float)
    q[..., 0], q[..., 1] = c * p[..., 0] - s * p[..., 1], s * p[..., 0] + c * p[..., 1]
    return q


def init(path, names, face, half):
    global T, XS
    cfg = Config(path)
    T, XS = [turn(cfg.tris(n), -face) for n in names], grid(half)


def depth(job):
    z, i0 = job
    near = [t[(t[:, :, 2].min(1) < z + .01) & (t[:, :, 2].max(1) > z - .01)] for t in T]
    o = occupied([t for t in near if len(t)], z, XS)[i0:]
    return np.minimum(distance_transform_edt(o) * H, 2).astype(np.float32)


def tilt(job):
    f, a, P, piv, half, i0, z0, DX, DZ = job
    D = np.load(f, mmap_mode="r")
    n = int(round(2 * half / H))
    s = np.sign(P[:, 2].mean() - piv[1]) or 1
    c, k = np.cos(np.radians(a)), s * np.sin(np.radians(a))
    x, z = P[:, 0] - piv[0], P[:, 2] - piv[1]
    x, z = c * x + k * z + piv[0], -k * x + c * z + piv[1]
    iy = np.floor((P[:, 1] + half) / H).astype(int)
    out = np.zeros((len(DX), len(DZ)))
    for i, dx in enumerate(DX):
        ix = np.floor((x + dx + half) / H).astype(int) - i0
        for j, dz in enumerate(DZ):
            iz = np.rint((z + dz - z0) / SZ).astype(int)
            ok = (ix >= 0) & (ix < n - i0) & (iy >= 0) & (iy < n) & (iz >= 0) & (iz < len(D))
            out[i, j] = D[iz[ok], ix[ok], iy[ok]].max(initial=0)
    return out


def solve(path, cfg, h):
    face, piv = h["face"], h["pivot"]
    mv, fx = cfg.names(h["moving"]), [n for n in cfg.names(h["fitted"]) if n not in cfg.names(h["moving"])]
    P = []
    for n in mv:
        m = cfg.mesh(n)
        P += [trimesh.sample.sample_surface(m, int(m.area * 40), seed=1)[0], m.vertices[::3]]
    P = turn(np.vstack(P), -face)
    A = [a for a in (0, .5, 1, 2, 3, 4, 6, 8, 10, 12, 15, 20, 25, 30) if a <= h["to"]]
    DX = np.round(np.arange(-2 * ST, h["clear"] + ST / 2, ST), 2)
    lo, hi = h["slide"]
    DZ = np.round(np.arange(np.floor(lo / ST + 1e-6), np.ceil(hi / ST - 1e-6) + 1) * ST, 2)
    half = float(np.abs(P[:, :2]).max()) + 1
    i0 = max(0, int((P[:, 0].min() - 1 + half) / H))
    z0 = float(P[:, 2].min() - 3)
    zs = np.arange(z0, P[:, 2].max() + 3, SZ)
    with tempfile.TemporaryDirectory() as tmp, ProcessPoolExecutor(workers(8), initializer=init, initargs=(path, fx, face, half)) as ex:
        f = str(Path(tmp) / "d.npy")
        np.save(f, np.array(list(ex.map(depth, [(float(z), i0) for z in zs], chunksize=12))))
        R = list(ex.map(tilt, [(f, a, P, piv, half, i0, z0, DX, DZ) for a in A]))
    free = np.array(R) <= TOL
    st = (0, int(np.argmin(abs(DX))), int(np.argmin(abs(DZ))))
    print(f"{h['name']}: shut, it sits {R[0][st[1:]]:.2f} mm into the fitted parts at worst")
    if not free[st]:
        return print("   RESULT: it already clashes when shut; fix that first") or False
    seen, q = {st: None}, deque([st])
    while q:
        u = q.popleft()
        for d in np.ndindex(3, 3, 3):
            v = tuple(int(a + b - 1) for a, b in zip(u, d))
            if v not in seen and all(0 <= a < n for a, n in zip(v, free.shape)) and free[v]:
                seen[v] = u
                q.append(v)
    goal = [v for v in seen if v[1] == len(DX) - 1]
    print(f"   furthest tilt reached {A[max(v[0] for v in seen)]} deg")
    if not goal:
        return print(f"   RESULT: BLOCKED, the hook never comes {h['clear']} mm clear") or False
    v, p = min(goal, key=lambda v: v[0]), []
    while v:
        p.append((A[v[0]], float(DX[v[1]]), float(DZ[v[2]])))
        v = seen[v]
    print("   path (tilt deg, out mm, along mm): " + " > ".join(f"{a:g}, {x:g}, {z:g}" for a, x, z in p[::-1]))
    print("   RESULT: it comes off")
    return True


if __name__ == "__main__":
    C = Config(sys.argv[1])
    ok = [solve(sys.argv[1], C, h) for h in C["hinges"] if not sys.argv[2:] or h["name"] in sys.argv[2:]]
    sys.exit(not ok or not all(ok))
