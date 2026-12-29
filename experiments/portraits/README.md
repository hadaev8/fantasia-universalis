# 2D cards in place of the 3D characters

A trial, separate from the mod. It works in the game (1.4.10, seen on 27.12.2026), with crude placeholders and with the
six real pictures of the pilot batch. The photo below shows the placeholders; the real pictures are not in this repository.

Going on from here: [PLAN.md](PLAN.md), [DEVELOPMENT_NOTES.md](DEVELOPMENT_NOTES.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md), [ART.md](ART.md).

![Gallery in the game](gallery.png)

## How it works

A flat card is an accessory of the portrait, like a hat. Our own shader (`fu_card.shader`) turns it to the camera, spreads
it over the whole picture and stands it in front of the body. Its empty pixels erase the 3D figure behind it. Further cards
with blending lie on top: clothes, face, hair. Ordinary portrait modifiers choose the card by race, sex and role, and
each character gets one of the variants. The same characters had the same faces after a new start of the game. The interface files stay as they are.

## Seen in the game

- The 3D figure disappears completely, in the two head icons, `camera_torso`, `camera_torso_right` and `camera_body`.
- Layers lie in the right order. The ruler got the noble coat, the others the common one. Nothing is mirrored.
- Grey skin takes the colour of the race through a ramp. The skin gene moves it: three orcs differed slightly, from
  (85, 113, 58) to (99, 122, 65). Larger differences need a wider ramp.
- Colours: the renderer brightens everything about 2.5 times. The shader undoes it; a chart of 9 greys and 6 colours
  comes back within 11 of 255 of what was drawn.
- The art, 56 units down from the neck, reaches below the lower edge in every torso camera (52.86 at most). That is only
  about 3 units to spare: the figure has to be cut by the lower edge of the picture, not end above it.
- The character view, People list, framed event, two expedition torsos and end popup passed on 28–29.12.2026.
  See [test results and capture limitations](DEVELOPMENT_NOTES.md) and the [game checklist](CHECKS.md).
- No errors about the cards in the logs.

## Not tested

- A character ageing through the special-card thresholds. The slime demo showed different people at different ages.
- Hundreds of distinct pictures visible in a busy court. The [observer benchmark](DEVELOPMENT_NOTES.md) with 438 registered
  picture paths added 162 MiB of median private memory, with no clear FPS change in one pair of runs.

## The pilot batch (27.12.2026)

Six pictures by a general image model: an orc, the same orc with another face and in two coats, a human, a slime.
`cut_art.py` cuts them into layers. Seen in the game: both orc faces, the common and the ruler's coat, the same two coats
on humans, the slime as one whole card.

- An edited picture keeps its place: the head moves by 1 pixel at most. The outline of the human differs from the orc's by
  up to 13 pixels of 1024 on the rows measured, and the orc's coats fit him.
- The model repaints the whole picture a little at every edit. So the script takes the head only from the bare picture and
  only the coat from the dressed one, cuts out the neck opening by the hue of the skin, and hides bare shoulders that
  stick out beside a coat.
- Painted skin needs no grey version. The skin gene multiplies the painted colours by a ramp of the race; a mask leaves out
  eyes and tusks. The first ramp made light orcs pinkish; the corrected one gave olive-green skin in the game at 0.62 (28.12.2026).
- Colours: the slime comes back within 3 of 255 on average, the coats within 6.
- Weak points: everybody is bald, the slime has no face, two faces are far too few. See the plan in [ART.md](ART.md).
- The rule for the neck opening needs green skin under the coat. With masks from the start it would not be needed.

## Tried and dropped

Pictures in the interface files. A fixed file name showed, but a name put together for each character did not, and every
window with a portrait would have to be changed.

## Running it

[Generator](GENERATOR.md) · [Generator masks](MASKS.md) · [Pose guides](POSES.md) · [Painter briefs](PAINTER.md) · [Game checks](CHECKS.md)

    python experiments/portraits/build_probe.py      builds mod/fu_portraits with placeholders
    python experiments/portraits/build_probe.py --art FOLDER      with the pilot pictures
    python experiments/portraits/cut_art.py FOLDER SHEET.png      all combinations on one sheet, without the game
    python experiments/portraits/run_probe.py start  starts the game with it in a window, about 3 minutes
    python experiments/portraits/run_probe.py shot FILE.png
    python experiments/portraits/run_probe.py stop
