# Checks

## Set up once per project

0. Run `parts.py <mesh folder>` and read the table: units, height, largest radius, closed. Compare repeated parts with each other. A coil 0.4 mm off its three siblings shows here before any check is set up.
1. Make a mesh folder and export every printed part, screw, magnet and bought component as `<name>.stl`, all in assembly coordinates (mm, hilt axis on Z). `sc_build.py` writes the printed ones.
2. Export the hilt's parts one file each, with a shared prefix such as `h_`. Leave out anything that isn't there when the chassis goes in, or list it under `removed`.
3. Copy `assets/example-chassis.json` beside them and replace the names and numbers. Delete the sections for things this build doesn't have, such as `rotor` when nothing spins; each script reads only its own section.

A name can be a part, a prefix ending in `*`, or `@group`. A name that matches nothing stops the run, so a renamed part can't be skipped silently. In PowerShell put quotes round every `'@group'` on a command line: without them the shell drops it with no error, and the parts are simply missing from the picture. After every rebuild, export again before checking: old meshes give convincing wrong answers.

Meshes on two different origins are the usual reason for a strange result. Run `sections.py` across the whole assembly first and look.

## Checking someone's finished files

1. `parts.py`, then `sections.py` across the whole assembly, so you know which part is which. Ask about anything you can't identify.
2. Write the config and run walls, hilt fit, rotor and insertion.
3. `sc_clearance.py` needs CAD files (`.sc` or STEP). With only STLs, use `sections.py` through every mating face and say that exact gaps weren't checked.
4. Prove a suspected fix before suggesting it. Save the moved or changed mesh under the same name in a new folder, put that folder first in `meshes` (the first match wins), and run the check again. The original files stay untouched.
5. Magnets, screws or stand-in models that are missing from the files are part of the answer: say what couldn't be judged.

## Sections of chassis.json

| Section | Used by | Holds |
|---|---|---|
| `meshes`, `groups` | all | folders and named sets |
| `walls` | `walls.py` | minimum thickness per part or group |
| `hilt` | `hilt_fit.py` | `chassis`, `parts`, `removed`, `insert` (`+z` or `-z`) |
| `wires` | `wire_room.py` | `parts` that take up space, `sizes`, `runs` with `z`, `box`, `r` |
| `assembly` | `insertion.py` | build steps in order |
| `hinges` | `hinge.py` | panels that hook in and swing |
| `rotor` | `rotor_sweep.py` | `turning`, `still`, `centre`, `limit` |
| `clearance` | `sc_clearance.py` | file pairs, `limit`, `intended` overlaps |
| `prints` | `sc_export.py` | material, density and parts per file |
| `render` | `blender_scene.py` | GLB, materials, glow, shots |

The exact fields are described at the top of each script.

## Reading the results

**walls.py.** 20,000 to 60,000 sample rays per part. A wall drawn at 0.8 reads 0.77-0.80, so readings within 0.04 of the limit pass. A thin patch is often the width of a small raised land, or an edge meeting another at a sharp angle, and not a wall. Section it before changing anything. The list shows the largest patches first and then the thinnest of the rest, because one long run of 0.7 can otherwise hide a small 0.4 shelf. Use the real minimum for each material: a nylon limit of 0.8 fills the list with walls that are fine. Add `--large 1.0` to list big walls separately, because for nylon the size of a thin wall matters more than its thickness. `FEATHER` marks a wedge that runs down to nothing. The usual cause is an opening cut straight through a curved skin; cut its sides radially. Countersinks also read as feathers and are fine. Sampling is random, so tiny patches move between runs on changed parts; compare like with like. CAD thickness tools that sample few points can miss real thin spots.

**links.py.** Finds stretches where a part holds together only through thin rods. In the reference build it flags the old ignition side's four 1.25 mm conductors and passes the version with three at 1.4 and a 1.5 rod. The total metal there hardly changed, so thicker rods help against snapping one by one but don't make the part stiff; for that, add a plate or a wider rail. A panel with big windows shows up too: decide whether its rails are screwed down closely enough.

**sc_clearance.py.** Exact gaps from the CAD solids. Slow for big parts (about a minute a pair), so it runs pairs in parallel. If pairs are reported as not checked, split them further. List inserts, threads and crush ribs under `intended`, with a reason in your notes. Gaps of exactly 0.1 appear in the list: they are at the limit, not over it. `--wiggle 0.08` shifts parts by that much and shows which directions bite. Use it on boards, contacts and switches in pockets.

**hilt_fit.py.** Tests the seated position, then the whole slide by giving every hilt height the full outline of the chassis that passes it. The control puts the removed parts back and must collide. If it doesn't, find out why before believing anything else. Each line ends with the chassis part nearest the worst point; that is the one to look at first. If the chassis overlaps when seated, the turning test is skipped, because it means nothing until the chassis fits. `--twist` turns the chassis and pushes it along, and names what stops it. A result of free at every angle means nothing holds it.

**wire_room.py.** Packs circles into the free area at each height. The tightest height matters, and so does the way from one channel into the next, which it doesn't see: check those openings with sections. The packed number is a ceiling; plan to use about two thirds of it. Keep the previous revision's STLs and pass them as `--before`.

**insertion.py.** Straight moves only, tested by removing the part. A step passes if one of its directions is clear. Blocks narrower than about 0.25 mm are ignored. Clips that flex, screw threads and catches show as blocked: give them `expected` with the reason. `expected` doesn't demand a block, it only excuses one. For two-leg paths write two steps, the second with `start`. It doesn't test fingers or drivers; think those through.

Include a step you know is impossible, such as fitting a cage over coils that are already on, with `"must_block": true`. It fails if the way turns out clear, so it proves the test works, and it records why the order matters.

**hinge.py.** Searches tilt and shift together and prints a path. If a panel is blocked, look at the hook pocket first. It is usually too short along the axis.

**rotor_sweep.py.** Spins the rotor into a solid and finds the nearest point of each still part, sideways and endways. Leave the motor out of `still`: its shaft turns with the rotor and would read as a clash. Section that fit instead.

## The printer's own analysis

Your checks don't replace the printer's. In the reference build, Materialise OnSite coloured feather edges that this skill's wall check had missed, because it ignored faces meeting at 45 degrees. Ask the user to upload every part and send screenshots with the part, material and check name. Then sort each spot:

1. **Fix:** feather edges, pointed tips that thin towards the point, large flat walls under the recommended value, thin rods joining two heavy areas.
2. **Leave, and say why:** small walls held along both edges, slat edges, countersinks, coils, and parts trapped between two fixed sizes.
3. **Ask the printer:** anything where a refusal or a broken part would cost money.

Measure each spot in the model before deciding; a screenshot shows where, not why. If the printer found something your scripts didn't, fix the script as well as the part. Then rerun every check on the changed parts, because thicker walls eat wire room and clearance.

The check names "Bridges" and "Connected models" came up for a long part joined by thin rods. No public explanation was found, so reading them as thin links is a guess: ask the printer.

## Also worth testing

- Rebuild after changing one parameter, to be sure the part isn't held together by luck.
- Open a copy of the saved assembly and compare body count and total volume.
- After a late fix for fit, run the visual pass again.
- For long parts, take lengthwise sections in pieces (a 40 mm window), or detail is too small to read.
- Bodies left over from earlier versions: more than one solid with a similar name usually means the assembly shows an old part.

## Speed

The mesh checks took 3 to 45 seconds each on a 24-core machine for a 45-part assembly. Run light ones together. Give `hilt_fit.py` the machine to itself, or pass `--step 0.5` while iterating and 0.25 for the record. Run at most three or four checks at once, and `sc_clearance.py` with nothing heavy beside it: six together used up 64 GB of memory and the clearance check stopped.
