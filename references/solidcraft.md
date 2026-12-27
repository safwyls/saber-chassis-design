# Working in SolidCraft

For work in the user's open design, load SolidCraft's own `solidcraft-modeling` skill reference first for command shapes. For a simple part built with `sc_build.py`, `prelude.ts` and the example part are enough. This file covers what the reference build taught on top of it. The app updates itself, so check a trap still exists before working around it.

## Workflow that worked

1. Inspect the open design once: components, bodies, coordinates, which end is which. Leave the hilt and the user's own components as they are.
2. Write one `<part>.ts` per printed part. Build with `sc_build.py <work folder> <part>:+x:+y:70,20,-110,50`; views are named by the side you look from, so `+x` is the control side. It runs a headless session, so the user's window isn't blocked, and gives a `.sc`, an STL and pictures in 5-40 seconds.
3. Look at the pictures. Fix. Repeat.
4. Run the mesh checks on the STLs.
5. Copy the `.sc` into the project's chassis folder and compare file hashes, so that the assembly never links to scratch files.
6. In the open design, delete the old component and `component.insert_design {path, name, parent}` the new one. The link means the main file stays small.
7. Ask before saving over the user's main file. Afterwards confirm the file's date changed.

Working only in the live document with one long history was much slower: later edits hit the time limit, and a failed step could undo a lot.

## run_script

- TypeScript. `cmd("id", {params})` or the typed functions. The value of the last expression is returned.
- Each call is separate: constants and helpers have to be sent again. `sc_build.py` handles this. Split long parts with `//---` lines.
- 120 s limit per call. A failed script rolls back everything it did.
- A command that goes past the limit keeps running. Use the `pending` tool and wait; sending it again runs it twice.
- `dry_run` really does the work first, so it's no faster.
- `**` and `Date` aren't available. Pass `deltas: false` for long scripts.

## Recipes (all in scripts/prelude.ts)

- **Fuse once.** Make every piece as a new body with a common prefix, pattern them, then one `solid.combine` join, rename, then cut. Joining piece by piece gets slower with each piece.
- **Pipes.** 3D sketch, line through points, fillet each bend, `solid.pipe`. Three points in a straight line fail. Sink ends 0.3 mm or more into what they meet.
- **Glands.** A hex bar's corners reach its width across flats / 1.73 from its centre. Keep that inside the face it stands in, or the corners break through as slivers.
- **Curved plate.** Revolve an r-z rectangle about Z by an angle, symmetric about the plate's middle.
- **Detail on a curved face.** Sketch on a plane tangent to the cylinder, or sweep an r-z profile. Extrude from below the surface so that no gap is left at the edges.
- **Rail round a flat.** `Drail` makes real bent corners.
- **Screw seat.** `seat` cuts the hole and cone from outside inward. Add a flat first when the face is curved.

## Traps

- A cut that misses the part still reports success. Compare volume before and after, or look.
- Faces that almost coincide (within about 0.02 mm) cause slivers, open bodies or failed joins. Move one by 0.05 or more, or sink it in.
- A region selected as "new" from a sketch with several outlines makes several bodies. Fuse them or they show up as pieces.
- `occurrence.move` takes its angle in **radians**, and the first component needs `move_grounded: true`. `solid.move` handles rotation of bodies.
- `solid.torus` takes no axis: revolve a circle instead. On the XZ plane, sketch y runs along -Z.
- `solid.revolve` takes a custom axis as `{origin, dir}`.
- `inspect.thickness` samples too few points. Use `walls.py`.
- A cut that splits a body leaves `Name` and `Name (1)`. The next cut with `targets: ["Name"]` reaches only one half, with no error. Name both, or make that cut first.
- `inspect.sweep_clearance` and interference over everything time out. Use the mesh scripts, or `sc_clearance.py` pair by pair.
- Interference passes parts that touch. Ask for clearance.
- Files can be written only to allowed folders, and names starting with `aux.` are refused.
- `file.save_as` in the user's window changes which file their tab points to. Use it only in headless sessions.
- Before taking a screenshot, clear any section view the user left on, but only if it's yours to clear; otherwise draw the part headless. For clean pictures: model source, no grid, no axes, narrow field of view.

## Keep the main file light

Old versions kept in the assembly slow it badly. In the reference build three superseded chassis (185 bodies) made the file take about 15 minutes to open and stopped it saving its cache ("Model cache not saved: it could not be encoded within the record and body limits"). That message doesn't mean the save failed. Confirm by opening a copy, then:

1. Copy the file under a clear name as a backup and compare hashes.
2. Delete the old components in one call: `selection.delete {components: [ids]}`.
3. Compare the remaining bodies with a list made before.
4. Save, then time a fresh open of a copy.

## Showing glow

SolidCraft's interface has no emissive material. Its CPU ray tracer accepts one through commands, but was far too slow for finished pictures. Export a GLB and use `blender_scene.py`.
