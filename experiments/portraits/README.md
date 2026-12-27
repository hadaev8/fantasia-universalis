# 2D cards in place of the 3D characters

A trial, separate from the mod. It works in the game (1.4.10, seen on 27.12.2026); the drawings are crude placeholders.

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
- The art, 56 units down from the neck, reaches below the lower edge in every torso camera (52.8 at most). That is only
  about 3 units to spare: the figure has to be cut by the lower edge of the picture, not end above it.
- No errors about the cards in the logs.

## Not tested

- The real windows: character, event with moving figures, end of the game. They use the same cameras.
- Children keep the 3D models. Old age has no art.
- Speed and memory with hundreds of pictures. One picture of 512 x 768 takes about 0.5 MB.
- Real art: waiting for the pilot batch of [ART.md](ART.md).

## Tried and dropped

Pictures in the interface files. A fixed file name showed, but a name put together for each character did not, and every
window with a portrait would have to be changed.

## Running it

    python experiments/portraits/build_probe.py      builds mod/fu_portraits
    python experiments/portraits/run_probe.py start  starts the game with it in a window, about 3 minutes
    python experiments/portraits/run_probe.py shot FILE.png
    python experiments/portraits/run_probe.py stop
