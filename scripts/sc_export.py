"""Print files, exported and then checked:   sc_export.py <chassis.json> <folder with the final .sc files> <output folder>

chassis.json "prints": {"materials": {"Nylon": {"density": 1.0, "parts": {"<file>": "*" or "Body" or ["Body", ...]}}, ...}}
Writes <output>/<material>/<Body>.stl (0.005 mm chord) and .step, reads both back, compares them with the CAD solid, and writes PRINT_LIST.txt.
Run it on the files the assembly is linked to, not on scratch copies. <output> must be inside the folder with the .sc files, or beside it."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import trimesh

sys.dont_write_bytecode = True  # keep the skill folder clean
from meshkit import Config
from sc_session import Session


def one(root, out, mat, dens, file, want):
    rows = []
    with Session(root) as s:
        s.command("doc.open", {"path": (SRC / f"{file}.sc").resolve().as_posix()})
        have = s.bodies()
        pick = [b for b in have if want == "*" or b["name"] in ([want] if isinstance(want, str) else want)]
        if not pick or (want != "*" and len(pick) != len([want] if isinstance(want, str) else want)):
            return [f"BAD {file}: wanted {want}, it holds {[b['name'] for b in have]}"]
        d = out / mat
        d.mkdir(parents=True, exist_ok=True)
        for b in pick:
            stl, step = d / f"{b['name']}.stl", d / f"{b['name']}.step"
            for f in (stl, step):
                f.unlink(missing_ok=True)
            s.command("file.export_stl", {"path": stl.as_posix(), "bodies": [b["name"]], "chord": 0.005})
            s.command("file.export_step", {"path": step.as_posix(), "bodies": [b["name"]]})
    for b in pick:
        stl, step = d / f"{b['name']}.stl", d / f"{b['name']}.step"
        size = [q - p for p, q in zip(b["lo"], b["hi"])]
        bad = [] if b["closed"] else ["CAD body is not closed"]
        if not (stl.exists() and step.exists()):
            rows.append(f"BAD {b['name']}: export wrote nothing")
            continue
        m = trimesh.load(stl)
        if not (m.is_watertight and m.is_winding_consistent and m.body_count == 1):
            bad.append("STL is not one closed piece")
        if abs(m.volume / b["vol"] - 1) > .003 or max(abs(p - q) for p, q in zip(m.extents, size)) > .03:
            bad.append("STL differs from the CAD")
        with Session(root) as s:
            s.load(step)
            r = s.bodies()
        if len(r) != 1 or not r[0]["closed"] or abs(r[0]["vol"] / b["vol"] - 1) > .001:
            bad.append("STEP reads back differently")
        rows.append((mat, b["name"], size, b["vol"] * dens / 1000, dens) if not bad else f"BAD {b['name']}: {'; '.join(bad)}")
    return rows


if __name__ == "__main__":
    cfg, SRC, OUT = Config(sys.argv[1]), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
    root = Path(os.path.commonpath([SRC, OUT]))
    jobs = [(root, OUT, mat, m["density"], f, w) for mat, m in cfg["prints"]["materials"].items() for f, w in m["parts"].items()]
    with ThreadPoolExecutor(4) as ex:
        res = [r for rows in ex.map(lambda j: one(*j), jobs) for r in rows]
    good, bad = [r for r in res if isinstance(r, tuple)], [r for r in res if isinstance(r, str)]
    L = ["PRINT LIST", "", "Units are millimetres. Print one of each. Every part comes as STL and STEP; send the STEP if the printer takes it.", ""]
    for mat in dict.fromkeys(r[0] for r in good):
        q = [r for r in good if r[0] == mat]
        L += [f"{mat} (weights assume {q[0][4]} g/cm3)"] + [f"  {n:18s}{' x '.join(f'{v:.1f}' for v in s):24s}{g:6.1f} g" for _, n, s, g, _ in q] + [f"  {'Total':42s}{sum(r[3] for r in q):6.1f} g", ""]
    OUT.mkdir(exist_ok=True)
    (OUT / "PRINT_LIST.txt").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L + bad))
    print(f"RESULT: {len(good)} parts exported and read back correctly, {len(bad)} bad")
    sys.exit(bool(bad))
