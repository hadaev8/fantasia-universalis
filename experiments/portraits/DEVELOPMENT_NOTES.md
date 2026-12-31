# 2D portraits overhaul: development notes

What is easy to forget and costs time to find again. Everything about the game was seen in version 1.4.10 on 27.12.2026 unless a line
says otherwise. Plan: [PLAN.md](PLAN.md). Open problems: [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Art rules: [ART.md](ART.md).
Overview: [README.md](README.md).

## Pilot results (27.12.2026)

The cards hid the 3D model in both head icons and all three torso/body cameras. Layers were not mirrored.
Rulers wore noble coats and others wore common coats. Faces persisted across a fresh start. Save reloads were not tested.
Three grey-skinned orcs ranged from RGB (85, 113, 58) to (99, 122, 65).

With the [six paintings](ART.md#pilot-six-pictures), the edited head moved at most one pixel. The human outline
differed by up to 13 pixels at 1024 wide on the measured rows, yet both orc coats fit. The slime used one card.
A fixed UI filename worked but a per-character filename did not. Cards avoided editing every portrait window.

## The files

| File | What it does |
|---|---|
| `build_probe.py` | Builds `mod/fu_portraits`: meshes, textures, shader, genes, portrait modifiers, and a gallery over the map. Loaded after `fu_play` |
| `cut_art.py` | Cuts heads, coats and skin masks per build; makes a sheet of layered combinations |
| `portrait_table.py` | Reads [data/portraits.yaml](../../data/portraits.yaml) and checks groups, kits and input files before replacing the probe |
| `run_probe.py` | Starts the game with both mods in a window; `shot` and `stop` use the last recorded PID, not the current window |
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
- `FU_PORTRAIT|` appears **before** the loading screen goes away. On 28.12.2026 the gallery was visible when more than
  2,000 of the pixels sampled every 10 pixels in `(10,130)–(1590,750)` were RGB (66,60,49), the rendered backdrop,
  not the texture's (70,62,52). This is for 1920 × 1080. Check the photo for tooltips before taking measurements.

## Interactive tests through the Windows shortcut (29.12.2026)

- **EU5 Portrait Test** is a local Start menu shortcut, not part of the repository. It targets Steam with
  `-applaunch 3450310 -debug_mode -nosounds -userdir "<absolute path to .run/userdir_portraits>"`.
  Unlike `run_probe.py start`, it reuses the existing settings and playset. After a baseline run check that
  `playsets.json` enables `fu_play` followed by `fu_portraits`. Check the new `debug.log` for the actual command line
  and both mod mounts. The shortcut does not build the probe or check for a second running game.
- **Do not use `run_probe.py shot` or `stop` after a shortcut launch.** It does not refresh `pid.txt`. A stale PID
  may refer to another process. Capture the EU5 window directly and exit through the game. Rebuild only after exit.
- In DSH on Windows the shortcut and the EU5 window required separate approvals. Background menu clicks and text
  worked, but clicking Raleravia on the map selected Cold Grass under the real pointer. Use the flag tab, search
  by name and verify **Play as Raleravia**. Keep the pointer off the map; tooltips can return after a simulated move.
- Window captures included the title bar (1922 × 1119 here); the client captures were 1920 × 1080. Locate the frame
  before reusing crop coordinates. For the survey compare faces and collars separately, excluding tooltips.

## Real windows (1.2, EU5 1.4.10, 28–29.12.2026)

In `p1-20261228-175802`, Count Ralerus's fur coat reached the lower frame in the character panel. Society → People →
Characters mixed human male cards with 3D children without visible bleed. `event dynastic.11` opened **Family Secret?**
with the same painted ruler and a 3D child heir. Both inner head crops were pixel-identical seven seconds apart while
paused. This verifies framed portraits, not moving torsos. The interactive log contained four invalid religion-group
comparisons in vanilla `01_headwear.txt:262` (`religion_group:christian`), not the probe's card modifiers.

Build with `build_probe.py --art ART --no-gallery`, then `run_probe.py start --interactive`. This omits the HUD override
and sample picker and starts at the menu instead of forcing timed observer mode. Use a disposable game with a pilot ruler.
Capture the character view, a court list, a two-person event (twice during movement) and end screen. Keep pictures private.
Check both lower edges, faces, collars and any 3D fragments. The gallery alone cannot pass this test: in 1.4.10 an expedition event
also uses `camera_torso_left_further_out` and `EventWindow.GetPortraitAnimation`, not just the gallery's idle pose.

`test_torso_crop` reads the installed views and cameras. With the neck at the shader anchor, `camera_torso` reaches
52.32 units down and the side cameras (including both further-out event views) 52.86. The 56-unit crop leaves at least
3.13 units. `test_pilot` also checks substantial opacity in the middle of the last row of the compressed figures and coats.
Neither test measures animated anchor drift, widget masks or `camera_body`, which uses a different node.

`--window-check` is an opt-in disposable campaign for the [expedition and end checks](CHECKS.md). It copies the single
`fu_play` bookmark into the probe with a seven-day duration, sets `NGame.END_DATE` to match and schedules a survey
one day after the lobby for non-AI countries with a ruler. The survey uses the expedition `on_start` scope and
two saved characters, not a GUI replacement.
The guide is restricted to races with male pilot art. In Raleravia the event opened automatically on 2 April 1337,
without a console command. No `FU_SURVEY|` markers were found in the logs despite the visible event.

In the same private set, `survey-first.png` shows Count Ralerus in fur and Garor Perorastad in a plain coat on
opposite sides of **The Survey Party**. Both fade into the nameplates without a horizontal cutoff or 3D bleed.
Compared with `survey-final.png`, the best integer translation was (0, 0) for each face and coat. Minimized mean
absolute RGB difference over ±5 pixels in both directions, using 44-pixel strips centred on x=691 and 1250,
y=[393,453) and [480,550) in the 1922 × 1119 frames. This checks alignment at two instants, not every animation.

After **Set out**, `end.png` shows the 9 April 1337 end popup, one day after the configured limit. The ruler's face,
chain and coat are visible to the nameplate. A debug location tooltip covers the right shoulder and popup text;
do not use this frame to judge that shoulder. After EU5 closed, restored the regular pilot and compared all 25 files
byte for byte with the pre-refactor baseline. No test bookmark, end date, trip, event, hook or labels remain installed.

The first launch on 29.12.2026 reported a missing title for `fu_window.1` even though it is hidden. Added a
localized title in the generator for the next build; this does not change an already running game.

## Load comparison (1.3, 28.12.2026)

EU5 1.4.10, one successful observer run per configuration, five samples per run. Source: private result set
`p1-20261228-175802` (`base.csv`, `stress.csv`). The installed stress build had 438 mesh entries, 272 masks and no HUD override.

| Metric | fu_play | With stress build | Difference |
|---|---:|---:|---:|
| Seconds to visible map | 251.21 | 245.75 | −5.46 |
| Median working set, MiB | 4208 | 4298 | +90 |
| Median private memory, MiB | 13460 | 13622 | +162 |
| Maximum sampled private memory, MiB | 13472 | 13643 | +171 |
| Minimum sampled free RAM, MiB | 1064 | 1092 | +28 |
| Median FPS (range) | 52 (46–59) | 53 (41–71) | +1 |

No clear slowdown in this pair. Do not interpret the faster second load or +1 FPS as a speedup. Keep the current
512 × 768 pilot size and 438-picture estimate provisionally. Only about 1 GiB of physical memory remained free at the
lowest samples. Before commissioning the full set, repeat with distinct artwork visible in a busy court and check GPU use.

The first baseline attempt crashed at 18:00:32 before reaching the map, with only `fu_play` loaded. It is excluded from
the measurements. The successful stress run also logged the `bookmark_1337` fallback twice, so that message alone does
not diagnose the crash.

From `experiments/portraits`, with `ART` replaced by the pilot folder, use an empty results directory outside git.
Keep resolution, observer speed, zoom and map position unchanged. Press Enter at the first visible map, then report the
debug FPS counter at each of five prompts. Stop each test before starting the next. Repeat in reverse order for cache effects.

```
python run_probe.py start --mods fu_play --measure RESULTS/base.csv
python run_probe.py stop
python build_probe.py --art ART --stress
python run_probe.py start --measure RESULTS/stress.csv
python run_probe.py stop
python build_probe.py --art ART
```

Compare time to map and median working set, private memory and FPS, not just the first frame. Time includes launch and
human reaction. The stress build has no gallery. It produced 438 distinct picture paths, 272 masks and two ramps (355.12 MiB
of DDS on disk), all referenced. The 42 planned hair textures count as extra coat variants, not extra draw calls.
This tests registered assets, **not** guaranteed GPU residency: the engine may load only what it draws. Do not mistake the
on-disk size for a memory result.

## Table and tests (1.4, 28.12.2026)

- `builds` partitions all races, including those with no pictures. To add art, edit `kits` or `whole`, not the grouping alone.
  Each kit currently serves one sex of one build. Give it a distinct `coat_group`; all its heads share those coats.
  Keep the order of variants stable. Quote `yes` and `no` in gallery rows or YAML reads them as booleans.
- In PowerShell set `$env:PORTRAIT_ART = 'ART'` to the pilot folder, then `python -m pytest -q experiments/portraits`.
  Without it the pilot test skips. Builds use temporary directories and require local game files, not a running game.
- Compared isolated builds before and after 1.4 by relative path and SHA-256: all 25 pilot files, 46 placeholder files
  and the combination sheet matched. No in-game check of the new ramp was made during this comparison.

## Missing art (1.5)

Verified in `p1-20261228-175802/fallback-beard.png`: both human men, including the ruler, and the slime reverted to
vanilla figures with clothing. All three male orcs retained cards. No card errors found in the supplied log.

Keep the race in `builds` and omit its `heads` entry or whole picture. For a temporary test use
`build_probe.py --art ART --without-art human slime`. The picker still selects the subjects but labels them 3D.
Neither the base nor shared coat modifiers target them. A kit's `bare` reference can still be needed to cut coats for
other races. A listed but missing PNG is a build error, not an instruction to silently remove a race.

## Foreground (1.6)

**First attempt failed in EU5 on 28.12.2026.** `p1-20261228-175802/fallback-beard.png` shows the beard inside the neck opening,
not across the collar. Only part of the gold clasp shows on the ruler; neither commoner shows it. The face shader
positions the beard closer, but `fu_layer_depth` disables depth writes. The current depth offsets alone do not enforce
the intended blend order. Check the full clasp and taper below it, not just the orange strands above the coat.

Retest build: when a pilot has a `face` foreground, it now uses the base card's opaque depth state, discards alpha
below 0.5 and treats surviving pixels as solid. Empty pixels must not write depth or the entire coat disappears.
This deliberately trades soft edges for order-independent coverage. In an offline depth simulation with the compressed
textures, both draw orders gave identical images: 6,826 beard pixels overlapped the common coat and 5,945 the noble
coat at half alpha or above. The ordinary pilot and placeholders still match all 71 baseline files.

**Retest passed in EU5 1.4.10.** In `p1-20261228-175802/beard-cutout.png` the entire clasp and pointed end are
visible on the ruler and both commoners. The coat remains visible on both sides. No probe errors found in the retest
logs. This verifies a solid foreground, not translucent hair. The installed shader matched `FOREGROUND_SHADER`.

`build_probe.py --art ART --test-beard --without-art human slime` combines the two gallery checks. Look for a copper
beard and gold clasp **over** both coats, and unmodified 3D humans and slime. The offline equivalent for all heads is
`cut_art.py ART SHEET.png --test-beard`. Compositing the exported DDS files offline showed both collars behind the beard.
For real layers add `foreground: [png_stem, ...]` to the head entry. These transparent 1024 × 1536 images use `face`
at depth 37, in front of coats (36) but behind hair (38). They must fit every face in that entry: the draws are independent.

## Special cards (1.8)

`special` in the table takes a race and any subset of `child`, `elder`, `ruler`, each a PNG stem. These are whole cards
for both sexes. Priority: under 16 (including infant slots), then 60 or older, then rulers aged 16 or older, then normal art.
Only supplied categories count. A match excludes **all** regular layers and the default whole card. Age cutoffs are test
choices, not a rule about adulthood. Remove a race with `--without-art` to suppress its specials too.

`build_probe.py --art ART --special-demo` generates a narrow child, silvery elder and crowned ruler from the pilot slime,
plus the regular image. The gallery asks for one of each; a slot may be empty if the world lacks a matching subject.
`p1-20261228-175802/special.png` showed all four in the intended order, including the child in the side cameras.
No card errors found in the supplied log. These are diagnostic stand-ins. A single character ageing through the thresholds
or becoming ruler was not tested.

## Generator selection (2.0, 29.12.2026)

The 15 GB trial switched from SD 1.5 to [Z-Image Base](GENERATOR.md).

Of 2042 supplied DDS files, many apparent high-resolution 3840 × 2160 country pictures are map fragments.
The sixteen 2000 × 840 unit paintings share a clearer figurative style. Reviewed crops locally, excluding masks,
and captioned one foreground sitter per painting. Two crossbows crossed faces. The training target is clean latent
minus noise: [Diffusers 0.37.1](https://github.com/huggingface/diffusers/blob/v0.37.1/src/diffusers/pipelines/z_image/pipeline_z_image.py)
uses time 1 − sigma, then negates the model output before the scheduler step.

Run 04 reproduced the failure on cached weights: caption and VAE
encoding passed, both transformer shards loaded, and the fp16 loss was nonfinite on step one. Run 05 keeps
NF4 storage but uses float32 arithmetic and checks both loss and gradient norm.

### Run 05 — completed, style check failed (2.3, 29.12.2026)

Verified the ZIP CRC, model revision, all three paired prompts and seeds, and pixel equality between the six
512 × 640 controls and the corresponding sheet tiles.
The adapter has 272 float32 tensors (4,177,920 finite values). All 96 losses were finite, range 0.352–0.708.
Tesla T4 peak reserved by PyTorch: **7.71875 GiB**, not total GPU usage. This verifies the training and sampling
configuration, not the VRAM cost of full-size inpainting.

The top orc has a painted brow, tusks and broad planes of light, unlike the smoother, open-mouthed control.
The triggered human still resembles a studio photograph. Both slimes have a readable face but look like glossy
cast glass. The three triggered images do not share the painted finish. Each pair has the adapter loaded on both
sides, so this checks the trigger, not the contribution of the adapter alone. See the neutral controls below.
Do not advance to the game trial on the strength of the orc alone.

### Run 06 recovery

29.12.2026: the original notebook verified writes and alternated recovery slots.
All 2048 images accounted for, CRC checked and all 1838 training canvases decoded. Eighteen unit masks have
different dimensions from their source, including 1 × 1 swatches. Resize before applying the source crop.
The CPU test corrupts the newest slot, restores the previous model and optimizer, and reproduces the next update.

30.12.2026: the downloaded Run 06 archive contains nine LoRA pairs through step 800. The SHA-256 checks
and dataset/trainer identity matched recovery slots A (800) and B (700). The original notebook used
source fingerprints; library versions were not part of that identity. This does not guarantee identical
numerics with newer libraries. Keep the original backup separate from the rotating slots.

A CPU probe imported Diffusers 0.43.0, Transformers 5.24.1 and PEFT 0.22.0 without downgrading.
Only bitsandbytes was missing (installed 0.51.0). NF4 configuration and a small CPU LoRA load passed.
This does not test CUDA kernels or full-model generation. The original pinned notebooks remain historical copies.

31.12.2026: verified **step 1200**: 1200 losses, all 272 AdamW parameter states at step 1200, and all 272
adapter tensors equal to the exported LoRA. Checksums matched for the recovery state, LoRA and 1838 cached examples.

The [standalone trainer](GENERATOR.md#resume-run-06) restored the private step-1200 state and cache locally
and reproduced the original 3000-step sample order. This did not test GPU continuation.

### Step 800 — isolating the adapter from the prompt (2.3)

The explicit oil-painting prompt made even unadapted Turbo look painted. `fupaint` is caption text, not an
adapter switch: even with LoRA disabled it changed the slime's shape and the orc's finish. The [four-row comparison](GENERATOR.md#inference-and-comparisons) therefore holds the prompt and seed fixed when testing the adapter.

- **Turbo:** FP16 produced nonfinite latents on T4. Explicit BF16 worked despite no native T4 BF16 acceleration.
  The verified 12-image run used FP32 decoding, batch 1, 512 × 640, guidance 0 and 9 measured passes. Mean
  **78.9 s/image** including decode, excluding model loading; peak PyTorch reservation 13.97 GiB. This meets
  the 90-second preview target, not a full-resolution or masked-edit benchmark. The human still looked photographic;
  the LoRA changed details but did not establish one painted style across subjects.
- **Base:** BF16, 28 steps, guidance 4. Eight PNGs survived disconnection, but no final timings or sheet.
  With no trigger the LoRA changed the orc's beard and tusks; the human still looked photographic. The entire
  triggered LoRA row is missing. Do not infer Base transfer quality from Turbo or the untriggered pair alone.

## Before judging the generator (2.4)

29.12.2026: `trial.py pack` uses the pilot's collar masks **before** painting. Below row 789 the old common
and noble masks left 247 and 198 base pixels respectively with alpha above 127 exposed. Include the untrimmed
body in the edit region outside the collar box from row 550, and across the whole width from row 790. Use
the PNG alpha itself: `load()` rescales it. Do not move the painted rim afterwards. The bare pilot peaks at
alpha 254, not 255. Missing ivory in a tusk box now leaves the skin tint alone rather than failing `argmin`.

`build_probe.py --trial --art FOLDER` preflights seven RGBA inputs, sends hair separately to the hair gene and
does not call `cut()`. The private pilot test uses flat colours in place of a GPU and an isolated build. It
checks wiring, not style, realistic strands or in-game blend order. The default pilot is unchanged.

Keep the original edits. Compare **all 12** orc combinations (3 heads × 2 coats × 2 hairstyles) before the cutter
shifts edges or trims shoulders. A good repaired sheet does not prove the generator held the pose. Then inspect the
compressed result in EU5 at head-icon and torso sizes. Look at the hairline, ears, tusks and collar; include a lock
crossing the collar to catch draw-order errors. Two matching heads in the survey were easy to confuse even with
different coats. Check that the three faces are distinguishable at 70 pixels with the coat and hair hidden.

## How a card gets on the screen

1. A **portrait modifier** (`main_menu/gfx/portraits/portrait_modifiers/zz_fu_*.txt`) looks at race and role and picks a template of a gene.
2. The **gene** (`in_game/common/genes/fu_genes_*.txt`) lists the pictures of this template. `range = { 0 1 }` gives each character one of them.
3. The picture is an **accessory**, an entity with a flat mesh and our own shader.
4. The **shader** (`loading_screen/gfx/FX/fu_card.shader`) turns the card to the camera and stands it in front of the body.

- One gene and one group of modifiers per layer, so every layer is drawn by lot on its own. **Parts that must match have to be in one
  picture.** This is why a face is a whole head, not a layer over a neutral head.
- The first card is not blended: its empty pixels erase the 3D figure. Coats and hair blend. The pilot `face`
  foreground is a depth-writing cutout, not a soft blend (see 1.6). Its empty pixels must leave the coat intact.
- Layers from back to front: `skin` (whole figure), `common` or `noble`, `face`, `hair`. The pilot uses only the first two steps.
- Four distances are ready in the shader (`FU_LAYER_1` to `3` and the first card). A new layer needs its own distance and an `Effect`.
- Texture slots: 0 the picture, 1 the colour ramp of the race, 2 the skin mask. In the `.asset` file: `texture_diffuse`, `texture_specular`, `texture_normal`.
- The mesh needs real corners although the shader ignores them. With all corners in one point the game warned "has no valid triangle".
- `random_character` works only inside a country. The gallery goes through `random_country`.
- Changing the interface files is not needed: every window that draws a character draws the card.

## Sizes

- Pictures 1024 x 1536, textures 512 x 768, DXT5 with all smaller copies: 0.5 MB each.
- Centre of the face 21% from the top, head 27% of the height, figure cut by the lower edge.
- In the game's units the art starts 34 above the neck and is 60 x 90, so it ends 56 below. The torso cameras see down to 52.86.

## Colours

- The renderer brightens everything about 2.5 times after the shader. One line in the shader undoes it. Measured with a chart: within 11 of 255;
  real pictures: slime within 3, coats within 6 on average.
- `Light` = square root of the brightness of the skin gene, 0 to 1. The ramp turns it into factors for red, green and blue, and the painted
  colours are multiplied by them. The ramp is stored halved, so factors up to 2 are possible.
- The point of a ramp where all factors are 1 shows the skin as painted: 0.50 for orcs, 0.72 for humans.
- Raising blue at the light end made orcs pinkish. For green skin raise green most.
- 1.1 (28.12.2026): the normal pilot drew three darker orcs. For a second run only, changed `float2( Light, 0.5f )` to
  `float2( 0.62f, 0.5f )` in the generated shader to check the light preview stop without relying on a random draw.
  Both faces looked olive-green in the game, with both coat types represented. No card errors in either run.
  This tests the colour, not the distribution of genes. Restored and compared all 25 files to the normal build.
- Colours under empty pixels show as specks along the edge after compression. `bleed()` carries the colours of the figure outwards.

## Cutting pictures

- Image models leave a haze of nearly empty pixels (28% of the slime picture) and stray dots. `load()` removes both.
- Every edit by a chat model repaints the whole picture a little, so take from each picture only the part it was made for.
- Below the collar a dressed picture is all coat. Only the neck opening needs a mask.
- Finding skin by the difference to the bare picture fails in shadows, where brown cloth and green skin are equally dark. Hue works:
  `(2 green - red - blue) / largest` is 0.2 and more on the orc's skin, 0.11 and less on cloth. Measure before choosing a limit.
- The rim of the coat takes its colours from 3 pixels further inside. Otherwise the coat carries green to a human's neck.
- A body is cut to the area that **all** coats cover. Otherwise bare shoulders stick out beside the narrower coat.
- Tusks and eyes keep their colours through the mask. Set eye centres and optional tusk boxes per race in the kit, in source pixels.
- Shift search over whole pictures: turn them to grey once, outside the loop. The slow version ran over two minutes, the fast one two seconds.
