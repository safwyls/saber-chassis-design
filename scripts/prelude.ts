// Geometry helpers for SolidCraft run_script. sc_build.py puts this in front of every section and supplies B (finished body), PX (prefix) and K0.
// In the app, paste it at the top of each run_script call with:  const B = "Part", PX = "PT_", K0 = 0;
// Coordinates: r = radius from the hilt axis (Z), d = degrees from +X, z = height. Each shape helper makes a NEW body and returns its name;
// build them all, then fuse() once, then cut. That order is many times faster than joining one piece at a time.
let k = K0;
const rot = (d: number) => { const a = d * Math.PI / 180; return [Math.cos(a), Math.sin(a)]; };
const hy = (r: number, x: number) => Math.sqrt(r * r - x * x);
const C = (r: number, d: number, z: number) => { const [c, s] = rot(d); return [r * c, r * s, z]; };
const nw = (p: any) => { p.operation = "new"; p.body_name = p.name; return p; };
const id = (t: string) => PX + t + (++k);
// planes: TAN = tangent to the cylinder at (d, z, r), sketch x runs round, y runs along Z.  HALF = the r-z half plane at angle d
const TAN = (d: number, z: number, r: number) => { const [c, s] = rot(d); return { origin: [r * c, r * s, z], x_dir: [-s, c, 0], y_dir: [0, 0, 1] }; };
const HALF = (d: number) => { const [c, s] = rot(d); return { origin: [0, 0, 0], x_dir: [c, s, 0], y_dir: [0, 0, 1] }; };
const sk = (n: string, plane: any, draw: () => void, offset?: number) => { const p: any = { plane, name: n + "s" }; if (offset !== undefined) p.offset = offset; sketch.create(p); draw(); sketch.finish({}); return n + "s"; };
const poly = (p: number[][]) => sketch.line({ points: p, closed: true } as any);
const circ = (r: number, x = 0, y = 0) => sketch.circle.center({ center: [x, y], radius: r });
const hexPts = (af: number, cx = 0, cy = 0, a0 = 0) => [0, 1, 2, 3, 4, 5].map(j => { const [c, s] = rot(a0 + 60 * j), R = af / Math.sqrt(3); return [cx + R * c, cy + R * s]; });
// rectangle in the r-z half plane with its two outer corners rounded by f
const rr = (r0: number, r1: number, z0: number, z1: number, f: number) => { const q = f * (1 - Math.SQRT1_2), L = (...p: number[][]) => sketch.line({ points: p } as any); L([r1 - f, z0], [r0, z0], [r0, z1], [r1 - f, z1]); L([r1, z0 + f], [r1, z1 - f]);
  sketch.arc.three_point({ start: [r1 - f, z0], through: [r1 - q, z0 + q], end: [r1, z0 + f] } as any); sketch.arc.three_point({ start: [r1, z1 - f], through: [r1 - q, z1 - q], end: [r1 - f, z1] } as any); };
// curved plates, angle a0 to a1, one per [r0, r1, z0, z1]
const band = (a0: number, a1: number, rs: number[][], f = .3) => { const n = id("b"); sk(n, HALF((a0 + a1) / 2), () => { for (const q of rs) rr(q[0], q[1], q[2], q[3], f); }); solid.revolve(nw({ sketch: n + "s", axis: "Z", angle: (a1 - a0) + " deg", direction: "symmetric", name: n })); return n; };
// round hoops, angle a0 to a1, one per [r, z, diameter]
const arcrod = (a0: number, a1: number, rs: number[][]) => { const n = id("c"); sk(n, HALF((a0 + a1) / 2), () => { for (const [r, z, d] of rs) circ(d / 2, r, z); }); solid.revolve(nw({ sketch: n + "s", axis: "Z", angle: (a1 - a0) + " deg", direction: "symmetric", name: n })); return n; };
// pipe through 3D points with bend radius R. Three points in a straight line fail: drop the middle one or nudge it.
const path3 = (n: string, pts: number[][], R: number) => { sketch.create3d({ name: n + "s" }); const l: any = cmd("sketch.line3d", { points: pts }), w: string[] = l.created.wires, path = [w[0]]; for (let i = 1; i < w.length; i++) { const f: any = cmd("sketch.fillet", { a: w[i - 1], b: w[i], radius: R }); path.push(f.created.wires[0], w[i]); } sketch.finish({}); return path; };
const pipe = (pts: number[][], dia: number, R: number) => { const n = id("p"), path = path3(n, pts, R); cmd("solid.pipe", nw({ path_sketch: n + "s", path, diameter: dia, name: n })); return n; };
const cz = (r: number, d: number, z0: number, z1: number, dia: number) => { const n = id("z"); solid.cylinder(nw({ base: C(r, d, z0), axis: "Z", diameter: dia, height: z1 - z0, name: n })); return n; };
const cn = (r: number, d: number, z0: number, z1: number, d0: number, d1: number) => { const n = id("k"); solid.cone(nw({ base: C(r, d, z0), axis: "Z", radius: d0 / 2, top_radius: d1 / 2, height: z1 - z0, name: n })); return n; };
const rad = (d: number, z: number, r0: number, r1: number, dia: number) => { const n = id("r"), [c, s] = rot(d); solid.cylinder(nw({ base: C(r0, d, z), axis: [c, s, 0], diameter: dia, height: r1 - r0, name: n })); return n; };
const hexZ = (r: number, d: number, z0: number, z1: number, af: number) => { const n = id("h"), [x, y] = C(r, d, 0); sk(n, "XY", () => poly(hexPts(af, x, y, d + 30)), z0); solid.extrude(nw({ sketch: n + "s", distance: z1 - z0, name: n })); return n; };
const hexR = (d: number, z: number, r0: number, h: number, af: number) => { const n = id("x"); sk(n, TAN(d, z, r0), () => poly(hexPts(af))); solid.extrude(nw({ sketch: n + "s", distance: h, name: n })); return n; };
// from point p to point q: cyA = cylinder, or a cone when d2 is given.  hexA = hex bar (glands, unions, terminal blocks); its corners reach af / 1.73 from the centre, so keep that inside the face it stands in
const cyA = (p: number[], q: number[], d: number, d2 = 0) => { const v = q.map((x, i) => x - p[i]), L = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]), n = id("a"), ax = v.map(x => x / L); if (d2) solid.cone(nw({ base: p, axis: ax, radius: d / 2, top_radius: d2 / 2, height: L, name: n })); else solid.cylinder(nw({ base: p, axis: ax, diameter: d, height: L, name: n })); return n; };
const hexA = (p: number[], q: number[], af: number) => { const v = q.map((x, i) => x - p[i]), L = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]), n = id("g"), a = v.map(x => x / L), t = Math.abs(a[2]) < .9 ? [0, 0, 1] : [1, 0, 0]; let x = [a[1] * t[2] - a[2] * t[1], a[2] * t[0] - a[0] * t[2], a[0] * t[1] - a[1] * t[0]]; const m = Math.sqrt(x[0] * x[0] + x[1] * x[1] + x[2] * x[2]); x = x.map(q => q / m); const y = [a[1] * x[2] - a[2] * x[1], a[2] * x[0] - a[0] * x[2], a[0] * x[1] - a[1] * x[0]]; sk(n, { origin: p, x_dir: x, y_dir: y }, () => poly(hexPts(af))); solid.extrude(nw({ sketch: n + "s", distance: L, name: n })); return n; };
// recessed panel inside a raised picture frame: floor r0..r1, frame out to rim, frame width wd in mm
const frame = (a0: number, a1: number, z0: number, z1: number, r0: number, r1: number, rim: number, wd: number) => { const w = wd * 180 / Math.PI / r1; band(a0, a1, [[r0, r1, z0, z1]], .1); band(a0, a1, [[r0, rim, z0, z0 + wd], [r0, rim, z1 - wd, z1]], .3); band(a0, a0 + w, [[r0, rim, z0, z1]], .3); band(a1 - w, a1, [[r0, rim, z0, z1]], .3); };
// join every loose PX body into core and name it B. If the one-shot join fails, goes piece by piece and names what will not join.
const loose = (not: string[]) => inspect.measure({}).bodies.map((b: any) => b.name).filter((n: string) => n.indexOf(PX) === 0 && not.indexOf(n) < 0);
const fuse = (core: string) => {
  try { solid.combine({ target: core, tools: loose([core]), operation: "join", name: PX + "fuse" } as any); }
  catch (e: any) {
    let left = loose([core]);
    for (let pass = 0; pass < 2 && left.length; pass++) { const next: string[] = []; for (const n of left) { try { solid.combine({ target: core, tools: [n], operation: "join", name: PX + "f_" + n + pass } as any); } catch (x: any) { next.push(n); } } left = next; }
    if (left.length) throw new Error("will not join: " + left.join(", ")); }
  cmd("body.rename", { body: core, name: B }); };
// cuts on the finished body
const cutC = (n: string, base: number[], axis: any, d: any, h: number, t = B) => solid.cylinder({ base, axis, diameter: d, height: h, operation: "cut", targets: [t], name: PX + n } as any);
const cutAll = (tools: string[], t = B) => solid.combine({ target: t, tools, operation: "cut", name: id("cut") } as any);
// M1.6 countersunk seat at angle d, height z: head just under radius rf; flat = diameter of a spot face to cut first (0 = none)
const seat = (n: string, d: number, z: number, rf: number, flat = 0) => { const [c, s] = rot(d); if (flat) cutC(n + "f", C(rf, d, z), [c, s, 0], flat, 1.5); cutC(n + "h", C(rf + 1.3, d, z), [-c, -s, 0], 1.8, 5.5); solid.cone({ base: C(rf + .02, d, z), axis: [-c, -s, 0], radius: 1.6, top_radius: .85, height: .76, operation: "cut", targets: [B], name: PX + n + "c" } as any); };
// raised hex heads on the finished part, one per [deg, z, r0, height, af, recess?]
const bolts = (L: number[][]) => { const rec = L.filter(q => q[5]).map(([d, z, r0, , af]) => rad(d, z, r0, r0 + 2, af + 1)); if (rec.length) cutAll(rec); const h = L.map(([d, z, r0, t, af]) => hexR(d, z, r0 - .3, t + .3, af)); solid.combine({ target: B, tools: h, operation: "join", name: id("heads") } as any); };
// D outline: circle of radius r cut by a flat at x = f
const Dp = (r: number, f: number) => { const h = hy(r, f); sketch.line({ points: [[f, -h], [f, h]] } as any); sketch.arc.three_point({ start: [f, h], through: [-r, 0], end: [f, -h] } as any); };
// round rail that follows a D line with true bent corners of radius q: use it instead of slicing a flat off a round ring
const Drail = (z: number, r: number, f: number, d: number, q = 2) => { const cx = f - q, cy = hy(r - q, cx), t = Math.atan2(cy, cx) * 180 / Math.PI, n0 = id("e"), arcAt = (n: string, x: number, y: number, R: number, a0: number, a1: number) => { const [c, s] = rot((a0 + a1) / 2); sk(n, { origin: [x, y, 0], x_dir: [c, s, 0], y_dir: [0, 0, 1] }, () => circ(d / 2, R, z)); solid.revolve(nw({ sketch: n + "s", axis: { origin: [x, y, 0], dir: [0, 0, 1] }, angle: (a1 - a0) + " deg", direction: "symmetric", name: n })); };
  arcAt(n0, 0, 0, r, t, 360 - t); arcAt(id("e"), cx, cy, q, 0, t); arcAt(id("e"), cx, -cy, q, -t, 0); const n = id("e"); solid.cylinder(nw({ base: [f, -cy, z], axis: "Y", diameter: d, height: 2 * cy, name: n })); return n0; };
const look = (b: string[], color: string, m: number, r: number) => appearance.assign({ bodies: b, color, opacity: 1, pbr: { metallic: m, roughness: r, dielectric_ior: 1.5 } } as any);
const brass = (...b: string[]) => look(b, "#e3bd6a", .75, .32), nickel = (...b: string[]) => look(b, "#d9dade", .75, .28), copper = (...b: string[]) => look(b, "#d0764a", .75, .3), nylon = (...b: string[]) => look(b, "#1b1c1f", 0, .85);
