# Art for the character cards

The author chose the card inside the portrait renderer (technique "card" / "layers" in `build_probe.py`) on 27.12.2026.
The technique works in the game, see README.md. Only the pilot batch below is worth making until it shows that an
image model can keep a body still while its face or clothes change.

## Every picture

- PNG, 1024 x 1536 (2:3), background transparent. If that is impossible: one flat colour that is nowhere in the figure (magenta `#FF00FF`).
- Attach `pose_guide.png` and keep to it: centre of the face 21% from the top, head without hair and ears 27% of the height, shoulders inside the frame, figure cut by the lower edge at the waist.
- Facing the viewer, head straight, neutral look, mouth closed, arms down. No hands, weapons, text, frame, scenery or shadow on the background.
- Soft light from the upper left, the same in every picture.
- Hats, horns and high hair may use the free space above the head; nothing may touch the upper edge.

## Pilot: six pictures

Make number 1 first. When it is good, make 2 to 4 **as edits of number 1**, so that the body stays in place.

| File | What | What it tells us |
|---|---|---|
| `orc_m_base.png` | Bald, beardless orc man, bare neck, plain sleeveless linen undershirt | Colouring of skin by the genes |
| `orc_m_face2.png` | The same body, another face: older, broken tusk, scar | Whether faces can change while the body stays |
| `orc_m_common.png` | Number 1 in a commoner's coat, closed at the neck | Clothes as a layer |
| `orc_m_noble.png` | Number 1 in a ruler's coat with fur and a chain | Clothes by role |
| `human_m_base.png` | Human man, same pose, build and undershirt as number 1 | Whether two races can share clothes |
| `slime_m_whole.png` | A person of living slime, one finished picture | Races that share nothing |

Skin masks, cutting out the clothes, sizes, smaller copies and the game's format are made by script. No grey versions are needed.

## Prompts

Style line, the same in all prompts; the author may replace it, but only once for the whole set:

> Painterly fantasy portrait in oils, late medieval mood, muted natural colours, clear silhouette, realistic proportions.

1. **Base.** [style line] Half-length portrait of an adult male orc, green skin, short tusks, completely bald, no beard, bare neck, plain sleeveless undyed linen undershirt. Facing the viewer, head straight, arms down, neutral expression, mouth closed. Follow the attached template exactly for the position and size of head and shoulders. Soft light from the upper left. Transparent background, no shadow, no hands, no text, no frame. 1024x1536.
2. **Face.** Edit the attached picture. Change only the face: an older orc with deep wrinkles, one broken tusk and a scar across the cheek. Keep the outline of the head, ears, neck, body, shirt, light and position exactly as they are.
3. **Commoner.** Edit the attached picture. Change only the clothes: a worn brown woollen coat, closed at the neck, covering the undershirt and both shoulders completely. Keep head, ears, neck, light and position exactly as they are.
4. **Ruler.** As 3, but: a dark red velvet coat with a broad fur collar and a heavy gold chain.
5. **Human.** As 1, but: an adult human man, light skin, completely bald, no beard; shoulders and build exactly as in the second attached picture (number 1).
6. **Slime.** As 1, but: a person made of translucent blue-green living slime, humanlike head and shoulders, slowly dripping edges, no clothes, no hair.
