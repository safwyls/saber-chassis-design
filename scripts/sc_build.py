"""Build chassis parts headless, several at once:   sc_build.py <work folder> <part>[:view[:view]] ...
<work folder>/<part>.ts is TypeScript for SolidCraft's run_script. Its first line names things:  //@ B=BodyName PX=XX_
  B   the finished body's name      PX  prefix for every feature and tool body of this part
Lines holding only //--- split the file into separate calls (each has SolidCraft's 120 s limit; constants do not carry over a split).
prelude.ts from this skill is put in front of every call. Writes out/<part>.sc and out/<BodyName>.stl.
Views also write out/<part>_<n>.png:  +x -x +y -y look from that side at the part's centre;  angle,pitch,z,width such as 140,18,-158,50 looks
from that angle (degrees from +X, seen from above, anticlockwise) at the hilt axis at height z, with that width in mm in frame."""
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True  # keep the skill folder clean
import sc_session  # noqa: E402

PRE = (Path(__file__).parent / "prelude.ts").read_text(encoding="utf-8")
NAMED = {"+x": 0, "+y": 90, "-x": 180, "-y": -90}


def build(work, part):
    t0, out, said = time.time(), work / "out", []
    out.mkdir(exist_ok=True)
    head, body = (work / f"{part}.ts").read_text(encoding="utf-8").split("\n", 1)
    if not head.startswith("//@"):
        return f"## {part} FAILED: the first line must be  //@ B=BodyName PX=XX_", None
    kv = dict(x.split("=") for x in head[3:].split())
    with sc_session.Session(work) as s:
        for i, chunk in enumerate(body.split("\n//---")):
            first = f'const B = "{kv["B"]}", PX = "{kv["PX"]}", K0 = {i * 1000};\n' + PRE + "\n"
            r = s.script(first + chunk)
            if not r.get("ok"):
                return f"## {part} FAILED in section {i + 1} after {time.time() - t0:.0f}s (line in that section = reported line - {first.count(chr(10))})\n{json.dumps(r.get('error'))[:1500]}\n{str(r.get('output', ''))[:500]}", None
            if r.get("value") is not None:
                said.append(json.dumps(r["value"])[:1500])
        L = s.bodies()
        s.value('browser.visibility({ visible: false, folder: "sketches" }); 1')
        for b in L:
            s.command("file.export_stl", {"path": (out / f"{b['name']}.stl").resolve().as_posix(), "bodies": [b["name"]], "chord": 0.03})
        s.command("file.save_as", {"path": (out / f"{part}.sc").resolve().as_posix(), "overwrite": True})
    names = [b["name"] for b in L]
    warn = [f"NOT CLOSED: {b['name']}" for b in L if not b["closed"]] + [f"LEFT OVER (join or remove it): {n}" for n in names if n.startswith(kv["PX"])]
    if kv["B"] not in names:
        warn.append(f"no body called {kv['B']}")
    rows = [f"   {b['name']}: {b['vol']:.1f} mm3, " + ", ".join(f"{a} {p:.2f}..{q:.2f}" for a, p, q in zip("xyz", b["lo"], b["hi"])) for b in L]
    box = [[min(b["lo"][i] for b in L) for i in range(3)], [max(b["hi"][i] for b in L) for i in range(3)]]
    return "\n".join([f"## {part} built in {time.time() - t0:.0f}s", *said, *rows, *(f"   {w}" for w in warn)]), box


def shot(work, part, i, view, box):
    if view in NAMED:
        deg, pitch, at = NAMED[view], 8, [(a + b) / 2 for a, b in zip(*box)]
        width = max(b - a for a, b in zip(box[0][:2], box[1][:2])) * 1.2
        h = (box[1][2] - box[0][2]) * 1.2
    else:
        deg, pitch, z, width = map(float, view.split(","))
        at, h = [0, 0, z], width * 1.25
    W, Ht = (900, 1200) if h < 60 else (700, 1500)
    f, dist = work / "out" / f"{part}_{i}.png", 400
    h = max(h, width * Ht / W)
    cam = {"target": at, "yaw": math.radians(-90 - deg), "pitch": math.radians(pitch), "distance": dist, "fov": 2 * math.atan(h / 2 / dist)}
    r = subprocess.run([sc_session.CLI, "snapshot", "--in", str(work / "out" / f"{part}.sc"), "--out", str(f), "--width", str(W), "--height", str(Ht), "--no-grid", "--no-axes", "--camera", json.dumps(cam)], capture_output=True, text=True)
    return f"   picture {f.name}" + ("" if r.returncode == 0 else " FAILED " + r.stderr[-300:])


def job(work, arg):
    part, *views = arg.split(":")
    try:
        t, box = build(work, part)
    except Exception as e:
        return f"## {part} FAILED {e}"
    return "\n".join([t, *(shot(work, part, i, v, box) for i, v in enumerate(views, 1) if box)])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    w = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(5) as ex:
        res = list(ex.map(lambda a: job(w, a), sys.argv[2:]))
    print("\n".join(res))
    sys.exit(any(k in r for r in res for k in ("FAILED", "NOT CLOSED", "LEFT OVER", "no body called")))
