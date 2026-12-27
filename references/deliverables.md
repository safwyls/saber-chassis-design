# Deliverables

## Print files

`sc_export.py` writes STL and STEP for each part, sorted by material, reads both back, compares them with the CAD solid, and makes a print list with sizes and weights. Export from the files the assembly links to.

Add to the print list by hand: finish for each part, places under the printer's guideline with their thickness and height, and any etching shallower than 0.35. Suggest printing everything in cheap nylon first.

## Assembly guide

Write it only once the design has settled, and give it a revision number that matches the design. Update it whenever a part changes; a stale guide is worse than none.

**Contents, in order**
1. What it is: one labelled full-length picture, pommel to blade.
2. Parts, bought components, hardware with exact sizes and counts, tools, supplies.
3. Before you start: which stand-ins to measure, cleaning, test fits, tapping holes, inserts.
4. Where glue is used, and nowhere else.
5. Wiring plan: each wire, gauge, from, to, channel.
6. Steps. One action each, with a picture of the parts as they are at that step and one line on how to tell it's right.
7. Bench test, placed before anything covers the wiring.
8. Fitting into the hilt, and taking it out.
9. Later: changing each part that wears out or gets swapped (cell, card, lights, crystal), and what has to come off.
10. What was checked in CAD and what wasn't.

**A build order that worked for the reference build's parts:** inserts, frame magnets, panel magnets, battery contacts with leads, front motor sleeve and washer, motor, light ring, strips and filaments, USB and display and switches, speaker guard then speaker, blade wires, solder and fit the board, crystal in socket, rotor, cage, tubes and coils, nozzle and its LED, blade connector, crown, **bench test**, brass sides, control panel, cell, cell guard, board cover, into the hilt. Derive yours from this build's parts and `insertion.py`, not from this list.

**Bench test:** no short between the contacts, from each contact to every metal part, or from each speaker tab to metal. Power from a current-limited supply. Then try everything this build has: each light and switch, sound, display, charging, card access. Run any motor for a minute and listen.

**Making the PDF:** write HTML with print CSS, then headless Edge or Chrome with `--print-to-pdf`. Turn the pages into pictures with `pdf_pages.ps1` and look at every one: cropped labels, a step split from its picture, and pictures showing parts not yet fitted are the usual faults.

## Still renders

`blender_scene.py` takes the assembly as GLB. Start at 25 % size and 32 samples, read which bodies kept their CAD colour, fix the name patterns, then do the finals.

What made it look real:
- cast metal needs a little grain, softened edges and darker recesses, or all the relief detail vanishes
- LEDs as emissive material, with bloom added afterwards, in a dim room
- one warm key light, one cool rim light, dark floor
- a long lens (110 mm), so that the chassis doesn't bulge

Useful set: two full-length views, the hero volume, the control panel, the blade end, one lying down. Say which parts of a picture are invented, such as a display readout or a crystal's glow.

## Animation

Agree the content first: a spinning rotor and a full camera tour are very different jobs. Then:

- Check the rotor clears through a full turn before animating it, and use the real motor speed.
- Make everything loop in whole cycles: rotor turns, light pulses, display, camera.
- Move the camera on one smooth curve through a few key views, and let the lights travel with it.
- Drive an animated display from one sprite sheet and a moving texture offset. Swapping an image each frame made rendering crawl.
- Only turn on motion blur for the parts that move. Keep render data between frames, denoise on the GPU, about 48 samples.
- Render a dozen small frames across the whole path and look before the full run. Then render every eighth frame, then the gaps, so that a fault shows early.
- Time one full-size frame and one tiny frame before the full run. If they take about the same time, the cost is loading the scene, not rendering. Merge the meshes inside each moving part (a circuit board can import as hundreds): in one build 604 meshes became 86 and frames went from about 6 seconds to 2.5, with the same picture.
- Render as one animation, not one render call per frame. With overwrite off and placeholders on, a stopped run can be continued and two Blenders can share a folder. Delete empty placeholder files before continuing. If you do render frame by frame, write each under a temporary name and rename it when complete.
- Read the finished video back: frame count, size, no jumps, and the join between last and first frame.
- Keep a copy under 30 MB for viewing on a phone.

**Exploded view and assembly video.** Put the timeline in one plain file (part, time, offset, tilt, plus camera and captions) that both the 3D script and the caption script read. Use the paths that passed `insertion.py` and `hinge.py`, and the guide's step numbers and wording, so the video can't show a fit that doesn't work. Spread the exploded parts in layers until the sled is clear, and label them from their projected positions. Black nylon needs a mid-grey backdrop. Add titles to the finished frames, not in 3D, so a wording fix doesn't need a new render. Say on screen if wires aren't shown.
