# Fits, limits and holding parts

All in mm. "Used" means it was modelled and checked in the reference build; none of it has been confirmed on a printed chassis yet. Prefer the user's own experience and the chosen printer's limits.

## Contents
1. Clearances
2. Material limits
3. Screws, inserts and magnets
4. How to hold each component
5. Wiring
6. Holding the chassis in the hilt
7. Motor noise
8. What to confirm every time

## 1. Clearances

| Between | Gap |
|---|---|
| Printed part to printed part | 0.1-0.2, by location and shape; 0.15 is a good default |
| Short faces that locate a part | 0.1 |
| Long or curved faces, magnetic panels | 0.2 |
| Gaps inside one casting | 0.3 or more, or they may fuse |
| Metal to electronics | 0.2-0.3 plus polyimide tape |
| Metal to solder pads | 0.5 or more, plus tape |
| Rotor to anything still | 0.5 or more |
| Chassis to hilt bore | 0.25-0.3 all round; one short spot at 0.18 was accepted |

Design the gap into both parts from the same dimensions. Don't create it by subtracting one part from the other.

## 2. Material limits

| | Guide | Notes |
|---|---|---|
| Lost-wax brass, plated | walls 0.8 | small lands of 0.7 that carry no load were kept, flagged for the printer |
| Lost-wax brass, natural | walls 0.6 | |
| Brass wires and pipes | 0.8-1.2 | |
| Engraved or raised detail | 0.35-0.4 | 0.2 deep etching may soften in polishing and plating |
| SLS nylon, small or supported walls | 0.7 | the maker's experience: 0.7 generally prints without trouble |
| SLS nylon, large flat walls | 1.0 or more | large 0.7 walls get broken or damaged in sandblasting and tumbling |
| i.materialise brass, largest part | 88 x 88 x 125 | long chassis need the metal split; check the current limit |

Materialise recommends 1.0 for SLS PA12 and 0.6 for lost-wax brass. Its OnSite analysis coloured nylon under 1.0 and brass under 0.8. It doesn't remake or refund parts with walls under its recommended values, so anything thinner is the user's risk to accept.

Shapes that cause thin spots:

- **Openings in a curved skin.** Straight sides leave a feather at each edge, 0.15-0.5 thick in the reference build. Cut the sides along the radius.
- **Pointed details.** A triangle or chevron thins out towards its tip. Give the tip full-depth backing.
- **Thin rods between heavy blocks.** Make them 1.4 or more; 1.25 was flagged. When rods get thicker, move them outward so that the wire room behind them stays the same, and check that straps still wrap over them.
- **Two cuts that nearly meet.** They leave a sliver or a pointed tongue. Extend one cut until it's gone.

Weights: brass 8.4 g/cm3, nylon about 1.0. The reference build came to 129 g of brass and 16 g of nylon.

## 3. Screws, inserts and magnets

| Item | Hole | Seat |
|---|---|---|
| M2 countersunk | 2.2 | cone to about 3.9 across, 0.8-0.95 deep |
| M1.6 countersunk | 1.75-1.8 | cone 3.2 down to 1.7, 0.76 deep |
| M2 into nylon, fitted once | 1.6 pilot | |
| M1.6 into nylon, fitted once | 1.35 pilot | |
| M1.6 x 0.35 tapped in brass | 1.25 | |
| M2 x 3 heat-set insert, 3.2 outside | 2.9 | for any screw undone often |
| 3 mm magnet | 3.1 | 2 thick in the frame, 1 thick in panels |

Model the real screw and check that hole, head and thread all match it. Mismatched hole sizes are one of the first things a maker spots. Check that a driver can reach every screw at its build step. Insert magnets must be able to enter their pockets with the frame as printed; mark polarity before gluing.

## 4. How to hold each component

**Start from this build's parts list, never from this file.** Nothing below has to be in a chassis. A type that isn't mentioned gets the same questions as one that is.

Write one row per component before laying anything out, and keep the table in `STATUS.md`:

| Column | What to settle |
|---|---|
| Part and version | exact model, and whether the CAD model is the real part or a stand-in |
| Size | outer box, including connector, solder joints and where the wires leave |
| Held | what stops it in each of six directions, and which printed part does it |
| Pushed | what loads it: plugging, a button press, spring contacts, the cell's spring |
| Reached | card slot, buttons, port, solder pads, screws |
| Live or hot | bare pads, tabs or a hot face near metal |
| Moves, shines, sounds | clearance to turn, a path for light, an opening for sound |
| In and out | the way it goes in, what has to be fitted first, what comes off to replace it |

"Every part holds without glue is an ideal." Use glue where avoiding it would weaken or spoil the design.

Models for many parts are in the library behind `scripts/components.py`. Its sizes are the models' outer boxes, so they say what was drawn, not what arrived in the post: measure the real part before printing metal. Import STEP files, not STL: an STL doesn't say whether it's in millimetres, inches or metres.

### Patterns by type

Those marked * are general practice and weren't tried in the reference build.

**Power**
- **Cell, any size.** Cradle wrapping past half way, open side toward a removable door. Keep metal away from the wrap, or line it. Size the cradle from the actual cell: protected and button-top cells are several millimetres longer than bare ones, and diameters vary by brand.
- **Cell contacts.** Slide into a slot with side walls and catch in a window. Cut a channel behind each one for wire and solder, running into the wire route. Check the direction: the cell must slide over the bend and not snag on the free edge. Allow for the spring squeezed, not as drawn. Check polarity against the actual cell.
- **Cell soldered in or in its own holder.*** Leave room for the holder's ends and wires, and settle how it's charged and replaced.
- **Switching off.** Agree early how the power is cut: lifting the cell out, a kill switch, or a recharge port that disconnects when something is plugged in.* Each one needs reach and wire room.

**Boards**
- **Soundboard, charger or Bluetooth board.** Nylon lips and snap clips over bare edges, end stops fore and aft. Leave the card slot, buttons and solder pads reachable. Don't press metal on it, and check the tallest component on both faces. Keep metal off a Bluetooth antenna.*
- **USB or recharge port.** Must survive plugging and unplugging: a solid shoulder behind it for push, a lip in front for pull. The load goes into the chassis, not the board's solder joints.
- **Switch boards and bare switches.** One small screw or a clip, plus a locating edge that takes the press. Check height against the hilt's real button and its travel. A slide or toggle switch also needs room for its lever at both ends.*

**Sound**
- **Speaker, any diameter.** Crush ribs in a nylon cup, lip against a guard. Solder tabs are live and often stick out past the rim: turn them toward free space, give them room and heat shrink. Make the guard one closed ring down to the speaker's lip; thin nylon spokes around the tabs will break. Give the sound a way out, and keep the front and back of the cone apart.*

**Blade end**
- **Pogo-pin blade connector.** Press-fit nylon seat with a step behind it that takes the whole pogo force, and wire room behind the step. Push on the board's edge when fitting, not on the pins. Confirm which half goes in the hilt and that the pins match the blade side.
- **In-hilt LED module.*** It makes heat: seat it on metal that reaches the hilt, keep it square to the blade, and hold lens and board together.
- **Joints between chassis halves.*** Locate the halves with the printed parts, not the connector. Key them so they only go together one way.

**Display and light**
- **Display.** Pocket for the board, window clamp from the panel, tape along edges near metal. Measure the lit area and where it sits on the board: it often isn't centred.
- **Any LED or board next to metal.** Put it in a nylon cup or behind a nylon wall. A bare board in a brass part is a short.
- **LED strip.** A seat with walls, held by a side piece. Leave about 1 mm at the wired end for the wires to turn, and cut the strip shorter rather than longer. Cover the end with a plate.
- **LED filament.** Groove with gentle bends. Test the real filament's bend limit first.
- **Light ring.** A ring board or bent filament in a nylon seat, with its own wire route.

**Showpieces**
- **Crystal.** Hold it positively: a nylon socket shaped to the crystal, with metal claws over it. A new crystal then needs only a new socket. Decorative claws that don't touch hold nothing.
- **Motor.** Silicone sleeves front and rear and a thin washer, so that the motor touches only silicone. Check the shaft's flat against the rotor's bore, and how deep the shaft engages. A shallow fit needs a pinhead of low-strength threadlocker. Key whatever turns to the rotor.
- **Magnetic panels.** Magnets take the weight; a hook, lip or seat takes the side loads. Give a thumb notch.

### Worked example: the reference build

These sizes belong to one set of parts. Copy the method, not the numbers.

| Component | What was used |
|---|---|
| Cell | KeepPower 18650, protected button top, 18.7 x 68.8 |
| Contacts | Keystone 1010-1 / 1016-1, bottom tabs removed; channel behind each 3.5 wide, 3 deep; spring at the pommel end |
| Board | modelled as a Proffieboard V2, built for a V3.9: a stand-in to measure |
| Speaker | 28 mm, flange 27.8; tabs reach r 13.6, turned to the sides of the cell |
| Blade connector | 17.5 across and 1.6 thick, 5 mm pogo pins, in a 17.6 seat |
| Display | 0.91 inch 128 x 32, lit area 22.38 x 5.58 |
| Switch boards | one M2 pan-head Phillips screw each |
| Motor | 47 rpm crystal motor, about 2 mm of shaft in the rotor |
| Light ring | 16.1 outside, 10.6 inside, 1.0 thick, eight 2020 LEDs, three wires |

## 5. Wiring

Use the gauges the user or the board's documentation asks for. Power wires must suit the current of this board and blade, so don't carry a gauge over from another build. Measure the real insulation; these are PTFE sizes used in the reference build:

| Wire | Outside, PTFE |
|---|---|
| 22 AWG | about 1.3 |
| 28-32 AWG | about 0.9 or less |

Count the wires at each height, then compare with `wire_room.py`, leaving slack for bends and joints. For scale, the reference build ran five or six 22 AWG wires down each side at the tightest point, with room for fourteen beside the board. Where a wall is thick solid plastic, hollow it for slack. Round every edge a wire crosses. Route motor wires away from data lines where there's a choice.

The reference build had no kill switch: lifting the cell out behind its door cuts the power.

## 6. Holding the chassis in the hilt

Work out separately what stops it turning, sliding out and sliding deeper, using `hilt_fit.py --twist`. A round bore stops nothing by itself.

A clamp or retention screw can be the guide post: cut a straight track the whole way from the leading end to the seated position, 3.3 wide for a 3 mm screw, floor below the screw's tip, with a flared mouth. The chassis then slides out with the screw left in. The reference turned about 1 degree each way, and the pommel stopped it sliding back. Make the track look intended, for example as a keyway running through every part. Measure the real screw's length and diameter.

## 7. Motor noise

Only for builds with a motor. Small geared motors can whine. In order of confidence:

- Tell drive noise from mechanical noise: run the motor from a plain battery. If the whine goes, raise the PWM frequency to 16-20 kHz.
- Isolate it: silicone sleeves and washer, no hard contact with the frame, wires with slack.
- Use a plastic-safe grease on the gears.
- Pinching the metal can gently is a trick some makers use. It wasn't confirmed; don't squeeze the gearbox.

## 8. What to confirm every time

Ask the user to measure the real part whenever the model is a stand-in. The usual ones are a board modelled in an older version, generic switches, LED filament (diameter and bend limit), the hilt's own screws (length and diameter), and the printer's approval of thin metal.
