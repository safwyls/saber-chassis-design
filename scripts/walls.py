"""Wall thickness, plus closed / one-piece, for printed parts.
walls.py <chassis.json> [part ...]          uses "walls": {"<part or @group>": minimum mm, ...}
walls.py --min 0.8 file.stl [file.stl ...]  without a config
Add --large <mm> to also list big walls thinner than that, e.g. --large 1.0 for nylon: a printer's own analysis colours these first.

Shoots 20,000 to 60,000 rays inward per part and joins neighbouring thin readings that face the same way into one patch, so a patch is a
wall, not a dot. Size matters as much as thickness: a small thin web survives, a large thin wall gets broken in blasting and tumbling.
A wall drawn at exactly 0.8 reads 0.77-0.80 through the mesh, so 0.04 mm is allowed before a spot counts as thin.
FEATHER marks a patch whose thickness runs down towards nothing: a sharp wedge, usually where a straight cut leaves a curved skin.
Printers flag those in red. Cut the opening's sides square to the skin instead.
Exit code 1 if a part is open or in pieces; thin spots need judgement, so they don't set it."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, workers  # noqa: E402

REACH, SLACK = 1.5, 0.04


def first_hit(o, d, v0, e1, e2):
    best, face = np.full(len(o), np.inf), np.full(len(o), -1)
    for i in range(0, len(o), 16):
        oo, dd = o[i:i + 16, None], d[i:i + 16, None]
        p = np.cross(dd, e2[None])
        det = (e1[None] * p).sum(-1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        t0 = oo - v0[None]
        u = (t0 * p).sum(-1) * inv
        q = np.cross(t0, e1[None])
        v = (dd * q).sum(-1) * inv
        t = (e2[None] * q).sum(-1) * inv
        t = np.where(ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-3), t, np.inf)
        k = t.argmin(1)
        best[i:i + 16], face[i:i + 16] = t[np.arange(len(k)), k], k
    return best, face


def patches(p, nn):
    """Label thin points: neighbours within 0.9 mm that face the same way belong together."""
    pr = cKDTree(p).query_pairs(.9, output_type="ndarray")
    if len(pr):
        pr = pr[(nn[pr[:, 0]] * nn[pr[:, 1]]).sum(1) > .8]
    return connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(p),) * 2), directed=False)[1]


def describe(p, th, lab, per, pick):
    out = []
    for g in pick:
        q = lab == g
        t, a, b = th[q], p[q].min(0), p[q].max(0)
        lo = np.percentile(t, 5)
        feather = "  FEATHER" if lo < .3 and t.max() > 2 * lo and q.sum() > 5 else ""
        x, y, z = np.median(p[q], 0)
        out.append(f"   {q.sum() * per:6.1f} mm2, typically {np.median(t):.2f}, thinnest {t.min():.2f}, near x {x:.1f} y {y:.1f} z {z:.1f} (r {np.hypot(x, y):.1f}, "
                   f"{np.degrees(np.arctan2(y, x)):.0f} deg), {b[2] - a[2]:.1f} tall{feather}")
    return out


def check(job):
    path, lim, large = job
    m = trimesh.load(path, process=True)
    m.merge_vertices()
    N = int(np.clip(m.area * 5, 20000, 60000))
    pts, fid = trimesh.sample.sample_surface(m, N, seed=2)
    n, tri = m.face_normals, m.triangles
    v0, e1, e2 = (a.astype(np.float32) for a in (tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    o, d = (pts - n[fid] * 1e-4).astype(np.float32), -n[fid].astype(np.float32)
    lo, hi = tri.min(1), tri.max(1)
    t, hit = np.full(N, np.inf), np.zeros(N, int)
    cid = np.unique((o // 4).astype(int), axis=0, return_inverse=True)[1].ravel()
    order = np.argsort(cid, kind="stable")
    for rays in np.split(order, np.flatnonzero(np.diff(cid[order])) + 1):
        a, b = o[rays].min(0) - REACH, o[rays].max(0) + REACH
        near = np.flatnonzero(((lo <= b) & (hi >= a)).all(1))
        th, fc = first_hit(o[rays], d[rays], v0[near], e1[near], e2[near])
        t[rays], hit[rays] = th, near[fc]
    # -0.6 and not nearer -1: the faces of a 45 degree feather are only 135 degrees apart, and a stricter test misses it
    facing = (n[fid] * n[hit]).sum(1) < -.6
    per, lumps = m.area / N, m.body_count
    bad = facing & (t < lim - SLACK) & (t >= .1)
    out = [f"{Path(path).stem}: {'closed' if m.is_watertight else 'NOT CLOSED'}, {'one piece' if lumps == 1 else f'{lumps} PIECES'}, {m.volume:.0f} mm3, "
           f"under {lim} mm: {100 * bad.mean():.2f}% of the surface ({bad.sum() * per:.1f} mm2)"]
    if bad.any():
        p, th = pts[bad], t[bad]
        lab = patches(p, n[fid][bad])
        size = np.bincount(lab)
        big = list(np.argsort(-size)[:6])
        rest = [g for g in range(len(size)) if g not in big and size[g] > 2]
        thin = sorted(rest, key=lambda g: np.median(th[lab == g]))[:6]
        out += describe(p, th, lab, per, big)
        if thin:
            out += ["   thinnest of the rest:"] + describe(p, th, lab, per, thin)
        if len(rest) > len(thin):
            out.append(f"   and {len(rest) - len(thin)} more small patches not listed")
    if large:
        q = facing & (t < large - SLACK) & (t >= .1)
        if q.any():
            p, th = pts[q], t[q]
            lab = patches(p, n[fid][q])
            size = np.bincount(lab) * per
            out += [f"   walls over 40 mm2 and under {large} mm:"] + describe(p, th, lab, per, [g for g in np.argsort(-size)[:10] if size[g] > 40])
    return not m.is_watertight or lumps != 1, "\n".join(out)


def main():
    a, large = sys.argv[1:], 0
    if "--large" in a:
        i = a.index("--large")
        large = float(a[i + 1])
        del a[i:i + 2]
    if a[0] == "--min":
        jobs = [(f, float(a[1]), large) for f in a[2:]]
    else:
        cfg = Config(a[0])
        lim = {n: v for k, v in cfg["walls"].items() for n in cfg.names(k)}
        jobs = [(str(cfg.files[n]), v, large) for n, v in lim.items() if not a[1:] or n in a[1:]]
        if len(a) > 1 and len(jobs) != len(a) - 1:
            raise SystemExit("not all of those parts are under \"walls\"")
    with ProcessPoolExecutor(workers(6)) as ex:
        bad = 0
        for b, r in ex.map(check, jobs):
            bad += b
            print(r, flush=True)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
