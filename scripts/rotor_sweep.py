"""Does the turning set clear every still part over a full turn?   rotor_sweep.py <chassis.json>
chassis.json "rotor": {"turning": [...], "still": [...], "centre": [x, y], "limit": 0.5}
Spins the turning set into a solid of revolution and finds the nearest point of each still part, sideways or endways, so all angles are covered.
Leave the motor out of "still": its shaft turns with the rotor and sits inside it, so it would always read as a clash. Check that fit with sections.py.
Exit code 1 if anything is closer than the limit."""
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config

D = 0.1


def cloud(m, c):
    p = np.r_[trimesh.sample.sample_surface(m, int(min(400000, 4000 + m.area * 250)), seed=1)[0], m.vertices]
    return np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]), p[:, 2]


def main():
    cfg = Config(sys.argv[1])
    q = cfg["rotor"]
    c, lim = q.get("centre", [0, 0]), q.get("limit", .5)
    turning = cfg.names(q["turning"])
    r, z = (np.concatenate(v) for v in zip(*(cloud(cfg.mesh(n), c) for n in turning)))
    k = np.floor(z / D).astype(int)
    k0 = k.min()
    out, core = np.full(k.max() - k0 + 1, -1.), np.full(k.max() - k0 + 1, 99.)
    np.maximum.at(out, k - k0, r)
    np.minimum.at(core, k - k0, r)
    tree = cKDTree(np.c_[r, z])
    print(f"turning: {', '.join(turning)}, out to {r.max():.2f} mm, z {z.min():.1f} to {z.max():.1f}")
    res = []
    for n in cfg.names(q["still"]):
        if n in turning:
            continue
        sr, sz = cloud(cfg.mesh(n), c)
        near = (sz > z.min() - 3) & (sz < z.max() + 3) & (sr < r.max() + 3)
        if not near.any():
            continue
        sr, sz = sr[near], sz[near]
        d = tree.query(np.c_[sr, sz])[0]
        i = np.floor(sz / D).astype(int) - k0
        ok = (i >= 0) & (i < len(out))
        inside = np.zeros(len(sr), bool)
        inside[ok] = (sr[ok] < out[i[ok]]) & (sr[ok] > core[i[ok]])
        d[inside] *= -1
        j = d.argmin()
        res.append((float(d[j]), n, float(sz[j]), float(sr[j])))
    for g, n, zz, rr in sorted(res)[:12]:
        word = "HITS     " if g < 0 else "TOO CLOSE" if g < lim else "ok       "
        print(f"  {word} {g:6.2f} mm  {n}  at z {zz:.1f}, radius {rr:.2f}")
    print("RESULT:", "nothing within 3 mm of the rotor" if not res else f"nearest still part {min(res)[0]:.2f} mm away, limit {lim}")
    sys.exit(bool(res) and min(res)[0] < lim)


if __name__ == "__main__":
    main()
