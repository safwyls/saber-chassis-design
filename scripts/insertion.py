"""Can every part actually be fitted, in build order?
insertion.py <chassis.json> [step name ...]

chassis.json "assembly" is a list in build order:
  {"name": "motor back 11 mm", "moving": [...], "fitted": [...], "moves": [MOVE, ...], "expected": "why a block here is fine"}
  Give a step that has to be impossible "must_block": true instead; it fails if the way turns out to be clear.
MOVE is a straight REMOVAL direction (fitting is the same path backwards); the step passes if any one move is clear:
  {"dir": [x, y, z]}  or  {"deg": 81}  radially outward at that angle from +X
  "length": mm        stop after that far (leave out to go all the way out)
  "start": [x, y, z]  begin from this offset, for the second leg of a two-leg path
Panels that hook in and swing are checked by hinge.py instead.

Both surfaces are point-sampled. A block narrower than about 0.25 mm is ignored, so thread bite and clip lips do show up: give those an "expected"."""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import ndimage

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, workers

PX, DENS, SLACK = 0.08, 900, 0.06
CFG = None


def points(names, seed, dens=DENS, box=None, basis=None):
    out, rng = [], np.random.default_rng(seed)
    for n in names:
        t = CFG.tris(n).astype(np.float64)
        if box is not None:
            uv = t @ basis[:, :2]
            t = t[(uv.max(1) > box[0]).all(1) & (uv.min(1) < box[1]).all(1)]
        if not len(t):
            continue
        a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        q = t[np.repeat(np.arange(len(t)), rng.poisson(a * dens))]
        r, s = np.sqrt(rng.random(len(q)))[:, None], rng.random(len(q))[:, None]
        out.append((1 - r) * q[:, 0] + r * (1 - s) * q[:, 1] + r * s * q[:, 2])
    return np.vstack(out) if out else np.zeros((0, 3))


def straight(moving, fitted, d, length, start):
    d = np.array(d, float) / np.linalg.norm(d)
    u = np.cross([0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0], d)
    u /= np.linalg.norm(u)
    B = np.column_stack([u, np.cross(d, u), d])
    M = (points(moving, 1) + np.array(start)) @ B
    lo, hi = M[:, :2].min(0) - PX, M[:, :2].max(0) + PX
    F = points(fitted, 2, box=(lo, hi), basis=B) @ B
    if not len(F):
        return "clear"
    sh = np.ceil((hi - lo) / PX).astype(int) + 1
    f = np.floor((F[:, :2] - lo) / PX).astype(int)
    ok = (f >= 0).all(1) & (f < sh).all(1)
    f, F = f[ok], F[ok]
    if not len(F):
        return "clear"
    m = np.floor((M[:, :2] - lo) / PX).astype(int)
    kf, km, n = f[:, 0] * sh[1] + f[:, 1], m[:, 0] * sh[1] + m[:, 1], sh[0] * sh[1]
    low = np.full(n, np.inf)
    np.minimum.at(low, km, M[:, 2])
    dep = np.zeros(n)
    if length is None:
        top = np.full(n, -np.inf)
        np.maximum.at(top, kf, F[:, 2])
        dep = np.where(np.isfinite(low) & np.isfinite(top), top - low, 0)
        dep[dep < SLACK] = 0
    else:
        o = np.sort(kf * 1e4 + F[:, 2] + 2000)
        q = km * 1e4 + M[:, 2] + 2000
        j = np.searchsorted(o, q + SLACK)
        g = np.where(j < len(o), o[np.minimum(j, len(o) - 1)] - q, 1e9)
        np.maximum.at(dep, km[g < length], (length - g)[g < length])
    h = ndimage.binary_opening(ndimage.binary_closing(dep.reshape(sh) > 0), structure=np.ones((3, 3)))
    if not h.any():
        return "clear"
    lab, k = ndimage.label(h)
    b = int(np.argmax(ndimage.sum(h, lab, range(1, k + 1)))) + 1
    ij = np.argwhere(lab == b)
    ij = ij[np.argmin(((ij - ij.mean(0)) ** 2).sum(1))]
    w = low[ij[0] * sh[1] + ij[1]]
    at = np.round(B @ np.array([*(lo + (ij + .5) * PX), w if np.isfinite(w) else 0]), 1).tolist()
    return f"BLOCKED over {h.sum() * PX * PX:.2f} mm2, {np.percentile(dep.reshape(sh)[h], 95):.2f} mm deep, biggest near {at}"


def run(job):
    global CFG
    path, i = job
    CFG = CFG or Config(path)
    s = CFG["assembly"][i]
    mv, fx = CFG.names(s["moving"]), CFG.names(s["fitted"])
    fx = [n for n in fx if n not in mv]
    out, good = [], False
    for m in s["moves"]:
        d = m["dir"] if "dir" in m else [np.cos(np.radians(m["deg"])), np.sin(np.radians(m["deg"])), 0]
        r = straight(mv, fx, d, m.get("length"), m.get("start", [0, 0, 0]))
        label = "out along " + (f"{m['deg']} deg" if "deg" in m else str(m["dir"])) + (f" for {m['length']} mm" if m.get("length") else "")
        good |= r == "clear"
        out.append(f"     {label}: {r}")
    must = s.get("must_block")
    word = ("NOT BLOCKED, BUT SHOULD BE:" if good else "blocked, as it must be:") if must else "ok      " if good else "expected" if s.get("expected") else "BLOCKED "
    return good if must else not good and not s.get("expected"), f"{word} {s['name']}" + (f"  ({s['expected']})" if not good and s.get("expected") else "") + "\n" + "\n".join(out)


def main():
    path, want = sys.argv[1], sys.argv[2:]
    steps = Config(path)["assembly"]
    ix = [i for i, s in enumerate(steps) if not want or s["name"] in want]
    if not ix:
        raise SystemExit("no such step; there are: " + ", ".join(s["name"] for s in steps))
    with ProcessPoolExecutor(workers(6)) as ex:
        res = list(ex.map(run, [(path, i) for i in ix]))
    print("\n".join(t for _, t in res))
    n = sum(b for b, _ in res)
    print(f"RESULT: {len(res)} steps, " + (f"{n} WRONG" if n else "all as they should be"))
    sys.exit(bool(n))


if __name__ == "__main__":
    main()
