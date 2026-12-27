"""Does the finished chassis fit the hilt: seated, while sliding in, turned, and pushed along?
hilt_fit.py <chassis.json> [--step 0.25] [--twist]

chassis.json "hilt":
  "chassis":  everything that slides in as one unit (printed parts, speaker, switches, screws that stand proud)
  "parts":    the hilt's own parts
  "removed":  hilt parts taken off or backed out before the chassis goes in (pommel, retention screw...)
  "insert":   "+z" if the chassis moves toward +Z going in, "-z" if the other way
  "bore_r":   optional, largest radius to look at; never less than the chassis itself plus 1 mm

Always runs a control: the slide is repeated with the removed parts left on, which should collide. If the control finds nothing,
do not trust the pass above it: something is misnamed, misplaced or in the wrong units."""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, H, grid, occupied, workers

C = HL = XS = None


def init(path, half, ch, hl):
    global C, HL, XS
    cfg = Config(path)
    XS = grid(half)
    C, HL = [cfg.tris(n) for n in ch], {n: cfg.tris(n) for n in hl}


def cut(z):
    c = occupied(C, z, XS)
    h = {n: occupied([t], z, XS) for n, t in HL.items()}
    return z, np.packbits(c), {n: np.packbits(o) for n, o in h.items() if o.any()}


def un(b):
    return np.unpackbits(b, count=len(XS) ** 2).astype(bool).reshape(len(XS), len(XS))


def gap(job):
    z, cb, hs = job
    c = un(cb)
    if not c.any():
        return []
    d = distance_transform_edt(~c) * H
    out = []
    for n, b in hs.items():
        o = un(b)
        i = np.unravel_index(np.where(o, d, 9e9).argmin(), o.shape)
        out.append((n, z, float((o & c).sum()) * H * H, float(d[i]), float(XS[i[0]]), float(XS[i[1]])))
    return out


def turned(job):
    z, cb, hs, a = job
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    ij = np.argwhere(un(cb))
    x, y = XS[ij[:, 0]], XS[ij[:, 1]]
    i, j = (np.rint((q - XS[0]) / H).astype(int) for q in (c * x - s * y, s * x + c * y))
    ok = (i >= 0) & (j >= 0) & (i < len(XS)) & (j < len(XS))
    return a, [(n, int(un(b)[i[ok], j[ok]].sum()) * H * H) for n, b in hs.items()]


def cloud(m):
    return np.vstack([trimesh.sample.sample_surface(m, int(min(60000, 500 + m.area * 25)), seed=1)[0], m.vertices])


def culprit(P, r, up, sliding):
    """The chassis part nearest the worst point; while sliding, only what passes that height counts"""
    best = (9e9, "?")
    for n, p in P.items():
        dz = p[:, 2] - r[1]
        q = p[(dz > -.3 if up else dz < .3) if sliding else abs(dz) < .3]
        if len(q):
            best = min(best, (float(np.hypot(q[:, 0] - r[4], q[:, 1] - r[5]).min()), n))
    return best[1]


def report(title, res, step, P, up, sliding=False):
    print(title)
    total = 0
    for n in sorted({r[0] for r in res}):
        q = [r for r in res if r[0] == n]
        v = sum(r[2] for r in q) * step
        total += v
        m = min(q, key=lambda r: (-r[2], r[3]))
        print(f"  {n:22s} " + (f"OVERLAP {v:.2f} mm3 from z {min(r[1] for r in q if r[2]):.1f} to {max(r[1] for r in q if r[2]):.1f}, worst" if v else f"clear, tightest {m[3]:.2f} mm")
              + f" at x {m[4]:.1f} y {m[5]:.1f} z {m[1]:.1f}, by {culprit(P, m, up, sliding)}")
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--twist", action="store_true", help="also turn the seated chassis and push it along, to see what holds it")
    a = ap.parse_args()
    cfg = Config(a.config)
    q = cfg["hilt"]
    ch, hl, off = cfg.names(q["chassis"]), cfg.names(q["parts"]), set(cfg.names(q["removed"])) if q.get("removed") else set()
    up = q["insert"] == "+z"
    P = {n: cloud(cfg.mesh(n)) for n in ch}
    b = np.array([cfg.mesh(n).bounds for n in ch])
    hb = np.array([cfg.mesh(n).bounds for n in hl])
    z0, z1 = b[:, 0, 2].min(), b[:, 1, 2].max()
    zs = np.arange(min(z0, hb[:, 0, 2].min()) if up else z0, z1 if up else max(z1, hb[:, 1, 2].max()), a.step)
    print(f"{len(ch)} chassis parts, z {z0:.1f} to {z1:.1f}; {len(hl)} hilt parts, {len(off)} of them removed for the slide; {len(zs)} stations")
    widest = max(float(np.hypot(*cfg.mesh(n).vertices[:, :2].T).max()) for n in ch)
    half = max(q.get("bore_r", 0), widest + 1)  # anything outside this window would be missed, so it must hold the whole chassis
    print(f"chassis reaches radius {widest:.2f}; looking out to {half:.1f}")
    args = (a.config, half, ch, hl)
    init(*args)
    with ProcessPoolExecutor(workers(), initializer=init, initargs=args) as ex:
        S = sorted(ex.map(cut, [float(z) for z in zs], chunksize=4), key=lambda s: s[0])
        run, slide = np.zeros((len(XS),) * 2, bool), []
        for z, c, h in (reversed(S) if up else S):  # going in, a hilt station sees every bit of chassis that ends up beyond it
            run |= un(c)
            slide.append((z, np.packbits(run), h))
        flat = lambda js: [r for x in ex.map(gap, js, chunksize=8) for r in x]
        seated = report("SEATED", flat(S), a.step, P, up)
        sliding = report("SLIDING IN", flat([(z, c, {n: o for n, o in h.items() if n not in off}) for z, c, h in slide]), a.step, P, up, True)
        works = True
        if off:
            v = report("CONTROL (removed parts left on: this must collide)", flat([(z, c, {n: o for n, o in h.items() if n in off}) for z, c, h in slide]), a.step, P, up, True)
            works = v > 0
            print("  control works" if v else "  CONTROL FAILED TO COLLIDE: do not trust the results above")
        if a.twist and seated:
            print("TURNED, PUSHED ALONG: skipped, they mean nothing until it fits seated")
        elif a.twist:
            print("TURNED (seated, everything fitted)")
            tight = {r[1] for r in flat(S) if r[3] < 3}  # only stations where something is within 3 mm can matter
            near = [s for s in S if s[0] in tight]
            ang = [-20, -10, -5, -3, -2, -1.5, -1, -.5, .5, 1, 1.5, 2, 3, 5, 10, 20]
            tot = {}
            for g, r in ex.map(turned, [(*s, g) for g in ang for s in near], chunksize=16):
                for n, v in r:
                    tot[g, n] = tot.get((g, n), 0) + v * a.step
            for g in ang:
                w = sorted(((v, n) for (h, n), v in tot.items() if h == g and v > .05), reverse=True)
                print(f"  {g:+5.1f} deg: " + ("; ".join(f"{n} {v:.2f} mm3" for v, n in w[:4]) or "free"))
            print("PUSHED ALONG (seated)")
            full = {round(z / a.step): c for z, c, _ in S}
            for sgn, name in ((1, "+Z"), (-1, "-Z")):
                hitby = None
                for k in range(0, int(8 / a.step) + 1):
                    o = {}
                    for z, _, h in S:
                        c = full.get(round(z / a.step) - sgn * k)
                        if c is not None:
                            m = un(c)
                            for n, x in h.items():
                                o[n] = o.get(n, 0) + float((un(x) & m).sum()) * H * H * a.step
                    if max(o.values(), default=0) > .05:
                        hitby = max(o, key=o.get)
                        break
                print(f"  toward {name}: " + (f"{hitby} stops it within {k * a.step:.2f} mm" if hitby else "nothing stops it in 8 mm"))
    print("RESULT:", "no overlap" if not seated + sliding else f"overlap to explain or fix: {seated:.2f} mm3 seated, {sliding:.2f} mm3 while sliding in", "" if works else "(but the control failed)")
    sys.exit(bool(seated or sliding or not works))


if __name__ == "__main__":
    main()
