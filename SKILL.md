---
name: saber-chassis-design
description: Design, review, check and document high-end multi-material lightsaber electronics chassis (typically an SLS nylon sled with lost-wax brass) for any hilt and any set of components, whichever soundboard, cell, speaker, blade connector or in-hilt LED, switches, display and crystal chamber the build uses. Use this skill whenever the user mentions a saber chassis, electronics sled, crystal chamber, master or grand master chassis, hilt internals, or fitting a soundboard (Proffieboard, CFX, Golden Harvest or other), battery, speaker, motor or blade connector into a hilt, and for follow-up work on such a design - review notes on screenshots, wire room, fit or clearance checks, brass or nylon print limits, assembly guides, print files, renders or animations - even if they never say "chassis design". Includes tested scripts for hilt fit, walls, wire room, assembly order, rotor clearance, SolidCraft builds, print exports and Blender renders.
---

# Saber chassis design

The goal is a chassis that is both a working machine and a display piece: every part looks as if it does something, everything can be fitted by hand in a known order, and it slides into the real hilt. The lessons here come from one complete build (a 200 mm chassis in a 28 mm bore, 14 printed parts) and several rounds of review by its maker. Numbers from that build are examples; measure each new hilt.

**Its components are examples too.** Design around the parts this user has or wants. The crystal chamber, motor, display and light strips in the examples are optional: leave out what isn't on the user's list, along with the steps and checks that go with it, and suggest an extra only as a suggestion.

## Read these when you reach them

| File | Read it |
|---|---|
| `references/design-language.md` | before the first concept, and again before every review of how something looks |
| `references/fits-and-hardware.md` | before laying out parts: clearances, wall limits, screw and magnet sizes, how each component is held |
| `references/checks.md` | before the first check: the `chassis.json` format, each script, pass values, what the results mean |
| `references/solidcraft.md` | before modelling in SolidCraft: build workflow, recipes, traps |
| `references/deliverables.md` | for the assembly guide, print files, renders and animation |
| `references/working-efficiently.md` | at the start of a new chassis, and when a phase ends |

`assets/example-chassis.json` is a complete worked config. `assets/example-part.ts` is a small part that builds. `assets/STATUS-template.md` is the handover note between sessions.

**Continuing a chassis?** Look for `STATUS.md` in the project first, and open only the files it names.

**Keep it lean.** Long conversations are what makes this work expensive, because every step re-reads all of it. Give each phase its own session, keep part sources and `STATUS.md` in the project folder, hold deliverables until the design is frozen, and print only the lines you need. Never save by skipping a check.

**Only asked to check a finished chassis?** Skip to section 5, starting from "Checking someone's finished files" in `references/checks.md`. Read `fits-and-hardware.md` for the limits.

## 1. Gather facts first

Look at everything the user supplied (component models, past chassis, inspiration pictures, spreadsheets, notes) before proposing anything. Past chassis by the same maker show how they like to hold parts; copy those methods unless there is a reason not to. Study inspiration for its logic, and never copy another maker's details.

Settle these, by measuring models where they exist and by asking only for what can't be measured:

- **Hilt:** bore radius at every height, steps, which end the chassis goes in from, what comes off to let it in, what closes behind it, and everything that reaches into the bore (clamp screws, buttons, retention screw, threads). Section it with `scripts/sections.py`.
- **Components:** ask which parts are required, which are optional and which the user would like suggestions for. Then write one row per part, with exact version, real size and how it's held, using the table in section 4 of `references/fits-and-hardware.md`. If the user has no models of a part, look in the public library: `scripts/components.py list` shows its measured parts (cells and contacts, blade connectors, boards, speakers, displays, switches, LEDs, motor, USB), and `get <part> ... --to <project>/components` fetches just the ones you name. Use the user's own models first where they have them. List every stand-in model (an older version of the board, a generic switch, a guessed diameter) and keep that list visible until the user has measured the real thing. Shop pages often refuse automated reading; ask for a caliper measurement instead of guessing.
- **Buttons and display:** where the hilt's controls sit, their travel, and where a window would show.
- **Materials and printer:** nylon type, brass plated or not, which service. Ask for its limits if its page can't be read.
- **Wire:** gauges and insulation. Ask, or follow the board's documentation. For scale, the reference build used 22 AWG for battery to board and board to blade, 28-32 AWG for the rest, all PTFE.
- **Coordinates:** hilt axis on Z, blade end up, control side on +X. Write down the height of every station.

## 2. Tell one story

Give each component this build really has a role in a single fictional machine, in order from pommel to blade. The reference build ran resonator (speaker), fuel cell (battery), feed rails (wires and light strips), regulator (soundboard), spun-crystal reactor, plasma gate, emitter crown. The story decides what connects to what, which is what stops the detail looking random. Send the user a short table of station, real part, fictional role and material before modelling in detail.

Then place one bright hero volume and arrange calm plates and dense mechanical zones around it. A crystal chamber is the usual hero, but a build without one can use a lit core, an exposed board or the cell behind a window. See `references/design-language.md`.

## 3. Lay out the insides before the outsides

1. Place the parts that have least choice first: whatever must meet the blade, the hilt's buttons, a port or a window, then the biggest ones (usually cell, board, speaker, and a crystal and motor if there are any).
2. Decide how each one is held and in which order it goes in. Do the assembly review now, not at the end. In the reference build, leaving it late turned up a crystal socket that couldn't pass its own claws, a sleeve that was too long to insert, magnet pockets trapped behind the frame, and a door that couldn't unhook.
3. Reserve wire channels as wide as the structure allows, with a route to every component including each light. Once a channel exists, never make it smaller; compare with `wire_room.py --before`.
4. Decide what stops the chassis turning and sliding in the hilt. In a round bore, usually only a screw does. A guide track that lets the chassis slide out with the screw left in is worth building in from the start.
5. Set the boundaries between printed parts: which brass parts carry load, where screws land, which panels lift off on magnets.

Get the user's agreement on layout and story before detailing. Changing either later means redoing most parts.

## 4. Build

Model each printed part as its own file, from a script, so it can be rebuilt after every note. In SolidCraft use `scripts/sc_build.py`, which builds parts in a separate headless session, several at once, while the user's window stays usable. Link the finished files into the main assembly.

Work from interfaces outward: seats, screws and mating faces first, then the main shape, then detail. Design clearance into both parts from shared dimensions. Don't subtract the metal parts from the nylon: the result fits only in the model, leaves ragged pockets, and looks careless.

After each change, look at pictures of the part from several sides before running numbers. Then check that:

- every pipe ends in something and nothing cuts through it
- no edge, stub, sliver or functional cut has been left unfinished
- patterns are mirrored where the eye expects it

## 5. Check every revision

Copy the example config to the project, replace the names, and export all parts plus the hilt as STL in the same coordinates. Run `parts.py` first: its one table shows wrong units, stray origins and parts that stick out. Independent checks can run at the same time.

| Question | Tool | Pass |
|---|---|---|
| One closed solid per part, walls thick enough? | `walls.py --large 1.0` | closed, one piece; every thin patch looked at; no large nylon wall under 1.0 |
| Does a long part hang on thin rods? | `links.py` | no thin links, or each one looked at and accepted |
| Real gaps between parts? | `sc_clearance.py` | at least 0.1 mm everywhere except listed intended overlaps |
| Fits the hilt, seated and sliding in? | `hilt_fit.py` | no overlap, and the control case does collide |
| What stops it turning and sliding? | `hilt_fit.py --twist` | a part you chose, at an angle you accept |
| Room for the wires? | `wire_room.py` | every run holds its bundle with slack; nothing lost since last time |
| Can every part be fitted, in order? | `insertion.py`, `hinge.py` | each step clear, or blocked for a stated reason; one impossible step that does block |
| Does anything that spins clear? | `rotor_sweep.py` | 0.5 mm or more |
| Is this detail right? | `sections.py` | you looked |

A clash check alone isn't enough: parts that touch with zero gap pass it and still won't go together. Any check that can pass by accident needs a case that must fail. `hilt_fit.py` has one built in. The scripts exit with an error code when something is wrong, except that thin walls only get listed, because they need a look.

Report results as they are. If something wasn't checked, or relies on a stand-in model, say so in the same message.

## 6. Review with the user

- When the user says they're sending notes and will say when they're finished, hold all changes until they do. Answer each note in a line or two with what you understood and how you'd fix it.
- Work out what each screenshot shows by measuring the model before replying. Don't state what a feature is or does until you've checked it.
- Treat a note about one spot as a rule for the whole design. "Fillet some of these sharper corners" applies everywhere.
- Offer your own view when a note has a cost (structure, wire room, weight), then do what they decide.
- After a fix made for fit, look at the result again as a design. Late functional edits are where parts start to look half finished.
- Do the review before renders, exports or guides. Those are wasted work on a design that is still changing.
- If you find you told the user something wrong, correct it plainly.
- Don't save over the user's main file without their go-ahead, and keep a backup when removing anything from it.

## 7. Deliver

Order: final checks, save, reopen a copy of the saved file to prove it loads, print files, the printer's own analysis, assembly guide, renders. Details in `references/deliverables.md`.

Before the user pays for brass, tell them:

- to print the whole set in cheap nylon first and assemble it in the real hilt
- to upload every part to the printer's online analysis and send back whatever it colours (see "The printer's own analysis" in `references/checks.md`); do this before the guide and renders, because it changes parts
- which spots are under the printer's guideline, so the printer can approve them
- which parts were designed around stand-ins and must be measured

## Setting up the scripts

They need Python 3.11 or newer with `numpy scipy trimesh pillow`. Make an environment outside the project folder, for example `uv venv <scratch>/cad` then `uv pip install --python <scratch>/cad numpy scipy trimesh pillow`. The `sc_*.py` scripts need SolidCraft's command line program, and `blender_scene.py` runs inside Blender. Every script prints its usage at the top of its file.
