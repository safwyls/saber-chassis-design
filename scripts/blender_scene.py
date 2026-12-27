"""Studio renders of a chassis in Blender (tested with 5.3):
blender --background --factory-startup --python blender_scene.py -- <chassis.json> <size %> <samples> <shot> [<shot> ...] [save]

chassis.json "render":
  "glb":       the assembly exported from CAD as GLB (metres, Y up: Blender turns it Z up by itself)
  "out":       folder for <shot>.png and the saved scene
  "materials": [["name regex", "material"], ...]   first match wins; unmatched bodies keep their CAD colour
               built in: brass nickel copper coil gold screw nylon pcb glass, plus every name under "glow"
  "glow":      {"name": [r, g, b, strength]}   LEDs. About 9 for strips, 26 for bare LEDs, 160 for a small core inside a crystal
  "screen":    {"image": file, "centre": [x, y, z], "size": [along Z, across], "faces": degrees from +X}   optional lit display, mm
  "shots":     {"name": {"yaw", "pitch", "at": [x, y, z], "height": mm in frame, "size": [w, h], "lying": false, "fstop": 0}}
First run at 25 % and 32 samples to check materials and framing; the final needs about 100 % and 256-512."""
import json
import math
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
CFG = Path(A[0]).resolve()
Q = json.loads(CFG.read_text(encoding="utf-8"))["render"]
OUT = (CFG.parent / Q["out"]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
PCT, SPP, SHOTS = int(A[1]), int(A[2]), [a for a in A[3:] if a != "save"]
for k in SHOTS:
    if k not in Q["shots"]:
        raise SystemExit(f"no shot {k}; there are: {', '.join(Q['shots'])}")
U = 0.1  # Blender units per mm


def nodes(m):
    m.use_nodes = True
    return m.node_tree, m.node_tree.nodes["Principled BSDF"]


def metal(name, col, dark, rough, bump=0.12):
    """Cast metal: soft edges, fine casting grain, darker and rougher in the recesses. Without the darkening, relief detail disappears."""
    m = bpy.data.materials.new(name)
    t, b = nodes(m)
    N, L = t.nodes.new, t.links.new
    bev, co, n1, bp = N("ShaderNodeBevel"), N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise"), N("ShaderNodeBump")
    bev.samples = 4
    bev.inputs["Radius"].default_value = 0.006
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 60, 4
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.004
    L(co.outputs["Object"], n1.inputs["Vector"])
    L(n1.outputs[0], bp.inputs["Height"])
    L(bev.outputs[0], bp.inputs["Normal"])
    L(bp.outputs[0], b.inputs["Normal"])
    ao, r, mr = N("ShaderNodeAmbientOcclusion"), N("ShaderNodeValToRGB"), N("ShaderNodeMapRange")
    ao.samples = 6
    ao.inputs["Distance"].default_value = 0.12
    e = r.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = 0.25, 0.8, (*dark, 1), (*col, 1)
    for n, v in (("From Min", .2), ("From Max", .9), ("To Min", rough + .28), ("To Max", rough)):
        mr.inputs[n].default_value = v
    L(ao.outputs["AO"], r.inputs[0])
    L(r.outputs[0], b.inputs["Base Color"])
    L(ao.outputs["AO"], mr.inputs["Value"])
    L(mr.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 1
    return m


def plain(name, col, rough, metallic=0.0, grain=0.0):
    m = bpy.data.materials.new(name)
    t, b = nodes(m)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*col, 1), rough, metallic
    if grain:
        co, n1, bp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeBump")
        n1.inputs["Scale"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 110, grain, 0.006
        t.links.new(co.outputs["Object"], n1.inputs["Vector"])
        t.links.new(n1.outputs[0], bp.inputs["Height"])
        t.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def glow(name, r, g, b, k):
    m = plain(name, (.02, .02, .02), .4)
    n = m.node_tree.nodes["Principled BSDF"]
    n.inputs["Emission Color"].default_value, n.inputs["Emission Strength"].default_value = (r, g, b, 1), k
    return m


def glass():
    m = plain("glass", (.30, .62, 1), 0)
    b = m.node_tree.nodes["Principled BSDF"]
    for n, v in (("IOR", 1.54), ("Transmission Weight", 1), ("Emission Color", (.02, .16, 1, 1)), ("Emission Strength", .35)):
        b.inputs[n].default_value = v
    return m


def screen(q):
    a = math.radians(q.get("faces", 0))
    c, out, side = Vector(q["centre"]) * U, Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    hh, hw = q["size"][0] / 2 * U, q["size"][1] / 2 * U
    z = Vector((0, 0, 1))
    me = bpy.data.meshes.new("readout")
    me.from_pydata([tuple(c + out * .02 * U + side * s * hw + z * h * hh) for s, h in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, p in enumerate(((0, 1), (0, 0), (1, 0), (1, 1))):  # text runs along the chassis toward +Z
        uv.data[i].uv = p
    o = bpy.data.objects.new("readout", me)
    S.collection.objects.link(o)
    m = plain("readout", (0, 0, 0), .2)
    t = m.node_tree
    im = t.nodes.new("ShaderNodeTexImage")
    im.image, im.interpolation = bpy.data.images.load(str((CFG.parent / q["image"]).resolve())), "Closest"
    t.links.new(im.outputs[0], t.nodes["Principled BSDF"].inputs["Emission Color"])
    t.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5
    me.materials.append(m)


t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str((CFG.parent / Q["glb"]).resolve()))
MAKE = {"brass": lambda: metal("brass", (.83, .53, .20), (.16, .075, .02), .20), "nickel": lambda: metal("nickel", (.66, .63, .59), (.10, .095, .09), .17),
        "copper": lambda: metal("copper", (.86, .40, .22), (.22, .08, .04), .18, .03), "coil": lambda: metal("coil", (.88, .47, .28), (.25, .10, .05), .16, 0),
        "gold": lambda: plain("gold", (.9, .62, .22), .18, 1), "screw": lambda: plain("screw", (.05, .05, .055), .3, 1),
        "nylon": lambda: plain("nylon", (.012, .012, .013), .62, 0, .5), "pcb": lambda: plain("pcb", (.008, .010, .012), .35), "glass": glass}
for n, v in Q.get("glow", {}).items():
    MAKE[n] = lambda n=n, v=v: glow(n, *v)
M, RULES, count, left = {}, [(re.compile(r), m) for r, m in Q["materials"]], {}, []
for _, m in RULES:
    if m not in MAKE:
        raise SystemExit(f"unknown material {m}")
root = bpy.data.objects.new("chassis", None)
S.collection.objects.link(root)
for o in [x for x in bpy.data.objects if x.type == "MESH"]:
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = Matrix.Scale(1000 * U, 4) @ mw
    m = next((m for r, m in RULES if r.search(o.name)), None)
    count[m] = count.get(m, 0) + 1
    if m:
        M.setdefault(m, None)
        M[m] = M[m] or MAKE[m]()
        o.data.materials.clear()
        o.data.materials.append(M[m])
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    else:
        left.append(o.name)
print("P bodies per material:", {str(k): v for k, v in count.items()})
print("P kept their CAD colour:", ", ".join(left[:25]) + (" ..." if len(left) > 25 else ""))
if Q.get("screen"):
    screen(Q["screen"])
bpy.context.view_layer.update()
pts = []
for o in [x for x in bpy.data.objects if x.type == "MESH"]:
    a = np.empty(len(o.data.vertices) * 3, "f")
    o.data.vertices.foreach_get("co", a)
    mw = np.array(o.matrix_world)
    pts.append(a.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    mw = o.matrix_world.copy()
    o.parent = root
    o.matrix_world = mw
for e in [x for x in bpy.data.objects if x.type == "EMPTY" and x is not root]:
    bpy.data.objects.remove(e)
ALL = np.concatenate(pts)
print("P chassis mm", *(np.round(v.astype(float) / U, 1).tolist() for v in (ALL.min(0), ALL.max(0))))

bpy.ops.mesh.primitive_plane_add(size=600)
floor = bpy.context.object
floor.data.materials.append(plain("floor", (.030, .033, .040), .32))
S.world = bpy.data.worlds.new("w")
S.world.use_nodes = True
S.world.node_tree.nodes["Background"].inputs[0].default_value = (.030, .036, .050, 1)


def lamp(name, col, watts, sx, sy):
    d = bpy.data.lights.new(name, "AREA")
    d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", sx, sy, watts, col
    o = bpy.data.objects.new(name, d)
    S.collection.objects.link(o)
    return o


key, rim, fill, back = lamp("key", (1, .93, .84), 3400, 7, 26), lamp("rim", (.62, .78, 1), 3000, 4, 26), lamp("fill", (.85, .9, 1), 1500, 16, 20), lamp("top", (1, .96, .9), 1200, 14, 14)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.lens, cam.data.sensor_fit, cam.data.sensor_height, cam.data.clip_end = 110, "VERTICAL", 24, 5000


def aim(o, pos, at):
    d = (at - pos).normalized()
    r = d.cross(Vector((0, 0, 1))).normalized()
    o.matrix_world = Matrix.Translation(pos) @ Matrix((r, r.cross(d), -d)).transposed().to_4x4()


def stage(k):
    v = Q["shots"][k]
    fh, lay, fstop, (w, h) = v["height"], v.get("lying", False), v.get("fstop", 0), v["size"]
    y, p = math.radians(v["yaw"]), math.radians(v["pitch"])
    R = Matrix.Identity(4)
    if lay:  # roll the wanted side toward the camera, then lay the chassis along X
        R = Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Rotation(math.radians(-90) - y, 4, "Z")
        y = math.radians(-90)
    root.matrix_world = R
    at = R @ (Vector(v["at"]) * U)
    floor.location = (0, 0, float((ALL @ np.array(R)[2, :3]).min()) - .002)
    floor.hide_render = fh < 150 and not lay
    d = fh * U / (2 * math.tan(cam.data.angle_y / 2))
    aim(cam, at + Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))) * d, at)
    side, f, z = Vector((-math.sin(y), math.cos(y), 0)), Vector((math.cos(y), math.sin(y), 0)), Vector((0, 0, 1))
    g = 19 if fh > 100 or lay else 13
    if lay:
        for o in (key, rim):
            o.data.size, o.data.size_y = 26, 5
        aim(key, at + f * g * .7 + z * g, at)
        aim(rim, at - f * g * .9 + z * g * .55, at)
        aim(fill, at + f * g * 1.2 + side * 6 + z * 3, at)
        aim(back, at + z * g * 1.2 + side * 9, at)
    else:
        for o, wd in ((key, 5), (rim, 4)):
            o.data.size, o.data.size_y = wd, 26
        aim(key, at + f * g * .45 - side * g * .9 + z * 5, at)
        aim(rim, at - f * g * .35 + side * g + z * 3, at)
        aim(fill, at + f * g * 1.3 + side * 8 + z * 4, at)
        aim(back, at - f * 6 - side * 8 + z * g, at)
    cam.data.dof.use_dof = fstop > 0
    if fstop:
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = d - 9 * U, fstop * .1
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, PCT


S.render.engine = "CYCLES"
C = S.cycles
P = bpy.context.preferences.addons["cycles"].preferences
gpu = None
for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        P.compute_device_type = kind
        P.refresh_devices()
    except TypeError:
        continue
    if any(d.type == kind for d in P.devices):
        gpu = kind
        for d in P.devices:
            d.use = d.type == kind
        break
C.device = "GPU" if gpu else "CPU"
C.samples, C.use_adaptive_sampling, C.adaptive_threshold, C.use_denoising, C.denoiser = SPP, True, .012, True, "OPENIMAGEDENOISE"
C.max_bounces, C.transmission_bounces, C.sample_clamp_indirect, C.blur_glossy, C.caustics_reflective = 12, 10, 8, .6, False
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.render.image_settings.file_format = "PNG"
T = bpy.data.node_groups.new("bloom", "CompositorNodeTree")
S.compositing_node_group = T
T.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl, gl, go = T.nodes.new("CompositorNodeRLayers"), T.nodes.new("CompositorNodeGlare"), T.nodes.new("NodeGroupOutput")
for n, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 2.0), ("Strength", .30), ("Size", .45), ("Maximum", 12), ("Clamp", True)):
    gl.inputs[n].default_value = v
T.links.new(rl.outputs["Image"], gl.inputs["Image"])
T.links.new(gl.outputs[0], go.inputs[0])
print(f"P ready in {time.time() - t0:.0f}s on {gpu or 'CPU'}")
for k in SHOTS:
    t1 = time.time()
    stage(k)
    S.render.filepath = str(OUT / f"{k}.png")
    bpy.ops.render.render(write_still=True)
    print(f"P {k} {time.time() - t1:.0f}s", flush=True)
if "save" in A:
    stage(next(iter(Q["shots"])))
    S.render.resolution_percentage, C.samples = 100, 512
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "chassis_render.blend"), compress=True)
    print("P saved the scene")
