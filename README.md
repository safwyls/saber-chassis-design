# saber-chassis-design

A skill for Claude that helps design, check and document high-end lightsaber electronics chassis: an SLS nylon sled dressed in lost-wax brass, built around whichever soundboard, battery, speaker, blade connector and extras you choose.

It comes from one complete chassis build and several rounds of review by its maker. That build's parts appear as worked examples; nothing in the skill depends on them. It covers the whole job, from measuring a hilt to ordering prints, and includes scripts that check the design against the real hilt.

> **Not yet proven in print.** The clearances and fits were checked in CAD, but no printed chassis has confirmed them yet. Print a full set in cheap nylon and test it in your hilt before paying for brass.

## Install

With [Node.js](https://nodejs.org) and Git installed, run:

```sh
npx skills add safwyls/saber-chassis-design -g -a claude-code
```

That makes it available to Claude Code in every project. Leave out `-g` to add it to the current project only, or leave out `-a claude-code` to choose from the other agents the [skills installer](https://github.com/vercel-labs/skills) supports.

To update or remove it later:

```sh
npx skills update saber-chassis-design -g
npx skills remove saber-chassis-design -g
```

<details>
<summary>Install with Git alone</summary>

The skill's files are at the top level of this repo, so you can clone it straight into your skills folder.

Windows (PowerShell):

```powershell
git clone https://github.com/safwyls/saber-chassis-design.git "$HOME\.claude\skills\saber-chassis-design"
```

macOS or Linux:

```sh
git clone https://github.com/safwyls/saber-chassis-design.git ~/.claude/skills/saber-chassis-design
```

</details>

Once it's installed, start a new session, then ask for something like "design a chassis for this hilt" or "check whether this chassis fits". You can also call it by name with `/saber-chassis-design`.

## What's inside

| Path | What it holds |
|---|---|
| [`SKILL.md`](SKILL.md) | The workflow: gather facts, plan, build, check, review, deliver |
| [`references/design-language.md`](references/design-language.md) | What makes a chassis look like a master build and not a metal sleeve |
| [`references/fits-and-hardware.md`](references/fits-and-hardware.md) | Clearances, wall limits, screws, magnets, wiring, and how to hold each component |
| [`references/checks.md`](references/checks.md) | How to set up the checks and read their results |
| [`references/solidcraft.md`](references/solidcraft.md) | Building parts in SolidCraft, with known traps |
| [`references/deliverables.md`](references/deliverables.md) | Print files, assembly guide, renders and animation |
| [`references/working-efficiently.md`](references/working-efficiently.md) | Keeping token use down over a long project |
| [`assets/`](assets) | A complete example config, a small example part, a status note template and the component index |
| [`scripts/`](scripts) | The tools below |

## Component models

Models of common parts (cells and contacts, blade connectors, soundboards, speakers, displays, switches, LEDs) live in a separate repo, [saber-chassis-components](https://github.com/safwyls/saber-chassis-components). The skill carries only an index of their sizes and fetches the ones a chassis needs:

```sh
python scripts/components.py list speaker
python scripts/components.py get Aiyima KeepPower18650 --to components
```

It needs nothing but Python. To use a clone you already have, set `CHASSIS_COMPONENTS` to its folder.

## Scripts

These work on STL files from any CAD program:

| Script | Question it answers |
|---|---|
| `parts.py` | Are the units, positions and sizes sensible? |
| `walls.py` | Is each part one closed solid with thick enough walls? |
| `links.py` | Does a long part hang on thin rods? |
| `hilt_fit.py` | Does the chassis fit the hilt, slide in, and stay put? |
| `insertion.py`, `hinge.py` | Can every part be fitted, in order? |
| `wire_room.py` | Is there room for the wires, and did the last change take any away? |
| `rotor_sweep.py` | Does a spinning crystal or other rotor clear everything around it? |
| `sections.py` | What does this spot look like in cross-section? |

The others need more software:

- **SolidCraft:** `sc_build.py`, `sc_clearance.py` and `sc_export.py` build parts, measure exact gaps and export print files.
- **Blender:** `blender_scene.py` renders the chassis with glowing LEDs.
- **Windows PowerShell 5.1:** `pdf_pages.ps1` turns a PDF into page images for proofreading.

### Setup

You need Python 3.11 or newer.

```sh
pip install numpy scipy trimesh pillow
```

Two of the checks run on a bare STL file with no setup:

```sh
python scripts/walls.py --min 0.8 part.stl
python scripts/links.py --files part.stl
```

Most of the rest read a `chassis.json` that names your parts and hilt. Copy [`assets/example-chassis.json`](assets/example-chassis.json), replace the names and numbers, and follow [`references/checks.md`](references/checks.md). Each script explains its options at the top of its file.

## Before you rely on it

- The numbers in the example config belong to one hilt. Measure yours.
- Wall limits vary by printer, material and finish. Run your printer's own analysis as well as these scripts.
- Measure your real boards, switches and screws. CAD models often show a different version.

## License

[MIT](LICENSE)
