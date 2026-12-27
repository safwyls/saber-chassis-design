# Working efficiently

A chassis takes many rounds. In the reference build everything ran in one conversation, and most of the usage went on storing and re-reading its history, not on modelling. Every tool call re-reads the whole conversation, so a small job late in a long session costs far more than the same job in a fresh one.

None of this is a reason to skip a check, a picture or a question. Save on repetition and on output nobody reads.

## One phase per session

| Session | Starts from | Ends with |
|---|---|---|
| Layout and story | the hilt, the components, the user's references | agreed layout, `STATUS.md`, a first `chassis.json` |
| Modelling and review rounds | `STATUS.md`, part sources | parts that pass every check, notes closed |
| Print analysis | exported parts | the printer's findings fixed, final print files |
| Guide | frozen parts | the PDF |
| Renders and video | frozen parts | pictures, video |

Suggest a new session when a phase ends, or when an unrelated job comes up (publishing, a repo, a question about something else). Say why in one line, and leave the choice to the user. If they'd rather stay, carry on.

## Keep the project able to restart

- Put part sources, `chassis.json` and the scripts that make the guide and renders in the **project folder**, for example `<project>/build/`. A temporary folder can be cleared, and then the only copy of how a part was made is an old conversation. Ask before adding the folder.
- Fold each fix back into the part's own source. A pile of numbered patch scripts has to be read again to know what the part is.
- Keep `STATUS.md` beside them, from `assets/STATUS-template.md`. Update it at the end of every round, and keep it under a page. A new session reads it first and opens only the files it names.

## Spend effort in the right order

- Take review notes as one batch, then make one round of changes and run one full round of checks.
- During review, quick screenshots are enough. Leave the guide, print files, renders and video until the user has signed off the shape and the printer's analysis is dealt with. In the reference build, the guide was revised many times and the stills were rendered twice because parts kept changing underneath them.
- Settle layout and build order before detail. That's the most expensive thing to change late.

## Read less

- Search for the lines you need, or read a range. Don't print whole scripts, logs or part sources to find one value.
- Have scripts print a verdict and the failures, not every measurement. Write the full table to a file.
- Filter noisy programs. A Blender import can print hundreds of lines before the one that matters.
- Look up a CAD command once and note its working form in the part source or `STATUS.md`. `references/solidcraft.md` already has the common ones.
- Put several views on one contact sheet instead of opening pictures one by one. Open a full-size picture only for a spot in question.
- Run independent checks together in one call.
- Load a large reference only when the job needs it. It stays in the conversation from then on.

## Match the model to the job

Shaping parts, solving fits and judging looks deserve the strongest model available. Guide wording, exports, file housekeeping and repo work do well on a cheaper one. This is the user's choice, so mention it when a session is about to be all routine work.

Connectors the job doesn't use also add their tool lists to every reply. If many are on, tell the user once that turning them off for chassis work helps a little.
