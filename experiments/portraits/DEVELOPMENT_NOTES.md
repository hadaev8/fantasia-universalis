# 2D portraits overhaul: development notes

What is easy to forget and costs time to find again. Everything about the game was seen in version 1.4.10 on 27.12.2026 unless a line
says otherwise. Plan: [PLAN.md](PLAN.md). Open problems: [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Art rules: [ART.md](ART.md).
Results of the trial: [README.md](README.md).

## The files

| File | What it does |
|---|---|
| `build_probe.py` | Builds `mod/fu_portraits`: meshes, textures, shader, genes, portrait modifiers, and a gallery over the map. Loaded after `fu_play` |
| `cut_art.py` | Cuts whole pictures into heads, coats and skin masks; holds the colour ramps `SKINS`; makes a sheet of all combinations |
| `run_probe.py` | Starts the game with both mods in a window, takes photos, stops only its own process |
| `placeholder_art.py` | Drawn stand-ins and a colour chart, for tests without art |

```
python experiments/portraits/cut_art.py ART SHEET.png             seconds, without the game: look here first
python experiments/portraits/build_probe.py --art ART             without --art: placeholders
python experiments/portraits/run_probe.py start
python experiments/portraits/run_probe.py shot FILE.png
python experiments/portraits/run_probe.py stop
```

- `start` refuses while any `eu5.exe` runs. Loading took 3 to 5 minutes. Settings and logs are in `.run/userdir_portraits`.
- Do not build while the game is loading the mod.
- Names of sample characters are in `debug.log` as `FU_PORTRAIT|`. The log counts as binary for `grep`: use `grep -a`.
- The photo works with other windows on top. It came out at 1920 x 1080 although the settings ask for 1600 x 900.

## How a card gets on the screen

1. A **portrait modifier** (`main_menu/gfx/portraits/portrait_modifiers/zz_fu_*.txt`) looks at race and role and picks a template of a gene.
2. The **gene** (`in_game/common/genes/fu_genes_*.txt`) lists the pictures of this template. `range = { 0 1 }` gives each character one of them.
3. The picture is an **accessory**, an entity with a flat mesh and our own shader.
4. The **shader** (`loading_screen/gfx/FX/fu_card.shader`) turns the card to the camera and stands it in front of the body.

- One gene and one group of modifiers per layer, so every layer is drawn by lot on its own. **Parts that must match have to be in one
  picture.** This is why a face is a whole head, not a layer over a neutral head.
- The first card is not blended: its empty pixels erase the 3D figure. All later cards are blended over it.
- Layers from back to front: `skin` (whole figure), `common` or `noble`, `face`, `hair`. The pilot uses only the first two steps.
- Four distances are ready in the shader (`FU_LAYER_1` to `3` and the first card). A new layer needs its own distance and an `Effect`.
- Texture slots: 0 the picture, 1 the colour ramp of the race, 2 the skin mask. In the `.asset` file: `texture_diffuse`, `texture_specular`, `texture_normal`.
- The mesh needs real corners although the shader ignores them. With all corners in one point the game warned "has no valid triangle".
- `random_character` works only inside a country. The gallery goes through `random_country`.
- Changing the interface files is not needed: every window that draws a character draws the card.

## Sizes

- Pictures 1024 x 1536, textures 512 x 768, DXT5 with all smaller copies: 0.5 MB each.
- Centre of the face 21% from the top, head 27% of the height, figure cut by the lower edge.
- In the game's units the art starts 34 above the neck and is 60 x 90, so it ends 56 below. The torso cameras see down to 52.8.

## Colours

- The renderer brightens everything about 2.5 times after the shader. One line in the shader undoes it. Measured with a chart: within 11 of 255;
  real pictures: slime within 3, coats within 6 on average.
- `Light` = square root of the brightness of the skin gene, 0 to 1. The ramp turns it into factors for red, green and blue, and the painted
  colours are multiplied by them. The ramp is stored halved, so factors up to 2 are possible.
- The point of a ramp where all factors are 1 shows the skin as painted: 0.50 for orcs, 0.72 for humans.
- Raising blue at the light end made orcs pinkish. For green skin raise green most.
- Colours under empty pixels show as specks along the edge after compression. `bleed()` carries the colours of the figure outwards.

## Cutting pictures

- Image models leave a haze of nearly empty pixels (28% of the slime picture) and stray dots. `load()` removes both.
- Every edit by a chat model repaints the whole picture a little, so take from each picture only the part it was made for.
- Below the collar a dressed picture is all coat. Only the neck opening needs a mask.
- Finding skin by the difference to the bare picture fails in shadows, where brown cloth and green skin are equally dark. Hue works:
  `(2 green - red - blue) / largest` is 0.2 and more on the orc's skin, 0.11 and less on cloth. Measure before choosing a limit.
- The rim of the coat takes its colours from 3 pixels further inside. Otherwise the coat carries green to a human's neck.
- A body is cut to the area that **all** coats cover. Otherwise bare shoulders stick out beside the narrower coat.
- Tusks and eyes keep their colours through the mask. Their places are fixed numbers, because the pose is the same everywhere.
- Shift search over whole pictures: turn them to grey once, outside the loop. The slow version ran over two minutes, the fast one two seconds.

## Facts about generators

Looked up on 27.12.2026 and copied here because the pages cannot be opened without the internet. Nothing of it has been tried.

**FLUX.2 klein 4B Base** (`black-forest-labs/FLUX.2-klein-base-4B` on Hugging Face): Apache 2.0, no sign-in needed. The 9B model has a
non-commercial licence, FLUX 3 Image Klein (5.6B) its own "FLUX Kommunity License"; both texts are behind a sign-in and were not read.

| | klein 4B | klein 9B |
|---|---|---|
| Least video memory for training | 12 GB | 22 GB |
| Memory of the computer | 32 GB | 64 GB |

The author's computer: RTX 3060 Laptop with 6 GB, 16 GB of memory, 42 GB of free disk.

**Training a style** (a small add-on file, "LoRA"), by the model maker's guides:
- Tool: AI-Toolkit (`github.com/ostris/ai-toolkit`). Train on the **Base** model, not on the distilled one.
- 15 to 40 pictures that share one look, 1024 pixels or more, varied in pose, light and framing.
- Describe in words everything visible **except** the style; put the same made-up trigger word into every description.
- 1500 to 2500 steps, learning rate 0.00008 to 0.0001, first at 512 pixels, the final one at 1024.
- Save every 250 steps and choose by eye. The best one is often between 750 and 1500, not the last.
- Needs under 24 GB of video memory; 1800 steps take under an hour on an RTX 4090.

**Repainting inside a mask:** `Flux2KleinInpaintPipeline` in the `diffusers` library. Takes `prompt`, `image`, `mask_image`, optionally
`image_reference`, `strength` (0.8) and `num_inference_steps` (50). Its examples use 9B.
- White in the mask is repainted, black is kept.
- It keeps the outside only in the model's compressed form, so pixels there still change slightly. **Paste the old pixels back afterwards.**
- Transparency: not known to be supported. Use one flat background colour and remove it by script.

**Rights.** Paradox user agreement, section 5: mods may be made and published for non-commercial purposes, free for everybody, and must not contain
infringing material; the maker is responsible. It does not mention training models on the game's art.
Address: `legal.paradoxplaza.com/eula`.
