# Art for the character cards

The author chose the card inside the portrait renderer (technique "card" / "layers" in `build_probe.py`) on 27.12.2026.
The technique works in the game, see README.md. The pilot batch below is made and passed: an image model can keep a body
still while its face or clothes change. The way to the full set is at the end of this file.

## Every picture

- PNG, 1024 x 1536 (2:3), background transparent. If that is impossible: one flat colour that is nowhere in the figure (magenta `#FF00FF`).
- Attach `pose_guide.png` and keep to it: centre of the face 21% from the top, head without hair and ears 27% of the height, shoulders inside the frame, figure cut by the lower edge at the waist.
- Facing the viewer, head straight, neutral look, mouth closed, arms down. No hands, weapons, text, frame, scenery or shadow on the background.
- Soft light from the upper left, the same in every picture.
- Hats, horns and high hair may use the free space above the head; nothing may touch the upper edge.

## Hair in finished portraits

Choose hair length by character, not sex. Give men across cultures and races a mix of cropped, shoulder-length
and long styles. Describe the cut and how it is worn in the prompt. The bald pilot heads are bases for layers,
not examples of how finished men should look.

For the male orc, try **long dark hair swept back behind the pointed ears, falling to the shoulders**.
The author's reference pairs it with a long beard divided into braids held by blue metal bands. Keep the beard
optional: the long hair should read even on a clean-shaven face. Borrow the hairstyle, not the armour or pose.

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

## After the pilot: a generator of our own, with masks and a trained style

The author's idea of 27.12.2026, and the better way to the full set. General chat models repaint the whole picture at every
edit. A model that we run ourselves changes only the masked part, and one small style add-on (LoRA) holds all races together.
For the 15 GB Colab trial use [Z-Image Base](GENERATOR.md). The earlier rented-GPU proposal follows for comparison.

**Alternative model.** FLUX.2 klein 4B Base: Apache 2.0. The `diffusers` library has a
mask pipeline for the klein family (`Flux2KleinInpaintPipeline`, which also takes a reference picture). Its example uses
the 9B model; 4B has to be tried. Klein 9B (non-commercial licence) and FLUX 3 Image Klein (its own "Kommunity" licence)
may paint better, but their licences have to be read first: both texts are behind a sign-in.

**Where it runs.** Not on the author's computer: it has 6 GB of video memory and 16 GB of memory, while training 4B needs at least
12 GB and 32 GB, comfortably 24 GB of video memory. A rented 24 GB card does it: about an hour for one training by the
model maker's guide. The pictures can be made on the same rented card.

**Style set.** 15 to 40 pictures that share one look, 1024 px or larger, each described in words. Sources, from the safest:
1. Paintings in the public domain (portraits in oils of the 15th to 17th century) and pictures made for us.
2. Paradox's own 2D art. The user agreement (read on 27.12.2026) allows mods for non-commercial purposes, forbids infringing
   material in them and says nothing about training models. That is no permission. Ask Paradox support before publishing
   anything made this way. Never put their pictures or the trained file into this repository.

**Masks.** The pose is fixed, so one set of masks serves every race with the same build: face, neck opening, coat, hair.
`cut_art.py` already finds the neck opening and the coat.

**Order of work for one build** (for example "broad man": orc, human):
1. One bare body per race, from the pose guide.
2. Faces: mask over the face only, many tries, keep the good ones.
3. Coats: mask below the neck opening, painted once, worn by every race with this build.
4. Hair and beards: mask around the head, painted grey, coloured by the hair gene.
5. After every step the script pastes the old pixels back outside the mask. The pipeline keeps them only roughly.
6. The background is one flat colour and is removed by script; the klein models are not known to paint transparency.

**First trial, before any large set:** train one style, then make 3 faces and 2 coats on the pilot's orc. It passes if the
layers fit without the repairs that `cut_art.py` has to do now, and if orc, human and slime look like one hand's work.
