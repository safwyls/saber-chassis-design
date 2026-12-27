"""How much room does each wire run have, and did the last change take any away?
wire_room.py <chassis.json> [--before <folder of earlier STLs>] [--step 1]

chassis.json "wires":
  "parts":  everything that takes up space along the runs (printed parts, cell, board, switches, motor, contacts...)
  "sizes":  outside diameters of this build's wires, insulation included (default 1.3 and 0.9: 22 AWG and 28-32 AWG in PTFE)
  "runs":   {"name": {"z": [from, to], "box": [x0, x1, y0, y1], "r": how far from the axis wires may go}}
With --before, parts found in that folder replace today's, and every station that lost more than 0.3 mm2 is listed."""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config, H, grid, occupied, workers

SETS = RUNS = SIZES = XS = None


def init(path, before):
    global SETS, RUNS, SIZES, XS
    cfg = Config(path)
    w = cfg["wires"]
    RUNS, SIZES = w["runs"], w.get("sizes", [1.3, 0.9])
    for n, r in RUNS.items():
        if not r.get("r"):
            raise SystemExit(f"wire run \"{n}\" needs \"r\", how far from the axis its wires may go: the bore radius less a little clearance")
    XS = grid(max(r["r"] for r in RUNS.values()) + .5)
    names = cfg.names(w["parts"])
    SETS = [[cfg.tris(n) for n in names]]
    if before:
        old = {p.stem: p for p in Path(before).glob("*.stl")}
        SETS.append([np.asarray(trimesh.load(old[n], process=False).triangles) if n in old else t for n, t in zip(names, SETS[0])])


def pack(free, dia):
    n, r, f = 0, dia / 2 / H, np.pad(free, 1)
    gx, gy = np.ogrid[:f.shape[0], :f.shape[1]]
    while n < 60:
        ok = np.argwhere(distance_transform_edt(f) >= r)
        if not len(ok):
            break
        i, j = ok[np.lexsort((ok[:, 0], ok[:, 1]))[0]]
        f[(gx - i) ** 2 + (gy - j) ** 2 < r * r] = False
        n += 1
    return n


def station(z):
    todo = {n: r for n, r in RUNS.items() if r["z"][0] <= z <= r["z"][1]}
    X, Y = np.meshgrid(XS, XS, indexing="ij")
    out = {}
    for k, T in enumerate(SETS if todo else []):
        free = ~occupied(T, z, XS)
        for n, r in todo.items():
            a, b, c, d = r["box"]
            w = free & (np.hypot(X, Y) < r["r"])
            sub = w[np.ix_((XS > a) & (XS < b), (XS > c) & (XS < d))]
            area = float(sub.sum()) * H * H
            out[n, k] = (area, 2 * H * float(distance_transform_edt(np.pad(sub, 1)).max()), [pack(sub, s) for s in SIZES]) if k == 0 else (area,)
    return z, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--before")
    ap.add_argument("--step", type=float, default=1)
    a = ap.parse_args()
    init(a.config, a.before)
    lo, hi = min(r["z"][0] for r in RUNS.values()), max(r["z"][1] for r in RUNS.values())
    with ProcessPoolExecutor(workers(8), initializer=init, initargs=(a.config, a.before)) as ex:
        res = list(ex.map(station, [float(z) for z in np.arange(lo, hi + 1e-6, a.step)], chunksize=2))
    lost = False
    for n in RUNS:
        v = [(z, *o[n, 0], o.get((n, 1), (None,))[0]) for z, o in res if (n, 0) in o]
        t = min(v, key=lambda q: (q[3][0], q[1]))
        print(f"{n}: tightest at z {t[0]:.0f}, {t[1]:.1f} mm2, round bundle {t[2]:.1f} mm")
        for i, s in enumerate(SIZES):
            c = [q[3][i] for q in v]
            print(f"   {s} mm wires: {min(c)} at the tightest station, {int(np.median(c))} typical" + (" (counting stops at 60)" if max(c) >= 60 else ""))
        if a.before:
            less = [f"z {q[0]:.0f}: {q[4]:.1f} -> {q[1]:.1f}" for q in v if q[1] < q[4] - .3]
            lost |= bool(less)
            print("   lost room at " + "; ".join(less) if less else "   no station lost room")
    sys.exit(lost)


if __name__ == "__main__":
    main()
