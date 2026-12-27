"""Exact gaps between parts, from the CAD solids:   sc_clearance.py <chassis.json> <folder with .sc/.step files> [--wiggle mm]

chassis.json "clearance":
  "limit":    report anything closer than this (0.1)
  "jobs":     [[left, right], ...]   each side a file name without extension, or a list; right may be "self"
  "intended": body-name pieces whose overlap is meant (inserts, screw threads, crush ribs)
Overlap alone is not the test: parts touching at zero gap pass a clash check and still will not go together, so read the gaps too.
--wiggle also shifts the left side by that much along each axis and lists the directions that bite: use it on pocketed electronics,
where a resting face hides how much side play there is."""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config
from sc_session import Session

listed = lambda v: [v] if isinstance(v, str) else v


def job(folder, left, right, lim, intended, wig):
    t0 = time.time()
    title = f"## {', '.join(listed(left))}  against  {', '.join(listed(right))}"

    def find(n):
        for e in (".sc", ".step", ".stp"):
            if (folder / (n + e)).exists():
                return folder / (n + e)
        raise RuntimeError(f"no {n}.sc or {n}.step in {folder}")
    try:
        with Session(folder) as s:
            A = sum((s.load(find(n)) for n in listed(left)), [])
            F = [] if right == "self" else sum((s.load(find(n)) for n in listed(right)), [])
            q = {"bodies": A, "clearance": lim, **({"against": F} if F else {})}
            v = s.value(f'''const r: any = cmd("inspect.clearance", {json.dumps(q)}); const at = (p: any) => p ? p.map((x: number) => +x.toFixed(1)).join(", ") : "";
({{ o: r.overlaps.map((i: any) => [i.a, i.b, +i.volume_mm3.toFixed(3), at(i.bbox.min)]), n: r.near.map((i: any) => [i.a, i.b, +(i.distance_mm || 0).toFixed(3), at(i.from)]), u: r.unchecked.length, p: r.pairs_tested }})''')
            ok = lambda a, b: any(k in a or k in b for k in intended)
            L = [f"   OVERLAP {a} / {b}: {x} mm3 near {p}" for a, b, x, p in v["o"] if not ok(a, b)]
            L += [f"   {'TOUCHES' if d == 0 else f'gap {d}'} {a} / {b} near {p}" for a, b, d, p in sorted(v["n"], key=lambda i: i[2]) if not ok(a, b)]
            L = L or [f"   everything at least {lim} mm apart"]
            n = sum(ok(a, b) for a, b, *_ in v["o"])
            if wig:
                w = s.value(f'''const A = {json.dumps(A)}, F = {json.dumps(F)}, o: any = {{}}; let at = [0, 0, 0]; const D: any = {{ rest: [0, 0, 0], "+X": [1, 0, 0], "-X": [-1, 0, 0], "+Y": [0, 1, 0], "-Y": [0, -1, 0], "+Z": [0, 0, 1], "-Z": [0, 0, -1] }};
for (const k of Object.keys(D)) {{ const to = D[k].map((v: number) => v * {wig}), t = to.map((v: number, i: number) => v - at[i]); if (t.some((v: number) => v !== 0)) solid.move({{ bodies: A, translate: t, name: "W" + k }} as any); at = to;
  const v = (cmd("inspect.interference", {{ bodies: A, against: F }}) as any).interferences.reduce((q: number, i: any) => q + i.volume_mm3, 0); if (v > .002) o[k] = +v.toFixed(3); }} o''')
                L.append(f"   shifted {wig} mm it bites: " + (", ".join(f"{k} {x} mm3" for k, x in w.items()) or "nowhere"))
        return "\n".join([f"{title}   {v['p']} pairs, {time.time() - t0:.0f}s" + (f", {v['u']} NOT CHECKED: split this job" if v["u"] else "") + (f", {n} intended overlaps" if n else ""), *L])
    except Exception as e:
        return f"{title}\n   FAILED {e}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("folder")
    ap.add_argument("--wiggle", type=float, default=0)
    a = ap.parse_args()
    c = Config(a.config)["clearance"]
    jobs = [(l, r) for l, rs in c["jobs"] for r in listed(rs)]  # one pair of files per session: smaller jobs, all in parallel
    bad = False
    with ThreadPoolExecutor(6) as ex:
        for t in ex.map(lambda j: job(Path(a.folder).resolve(), j[0], j[1], c.get("limit", .1), c.get("intended", []), a.wiggle if j[1] != "self" else 0), jobs):
            bad |= any(k in t for k in ('OVERLAP', 'TOUCHES', 'FAILED', 'NOT CHECKED'))
            print(t, flush=True)
    sys.exit(bad)
