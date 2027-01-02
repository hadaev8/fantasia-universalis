# P2 — Portrait training

## FLUX.2 Klein Base 4B

Use [train_klein.ipynb](train_klein.ipynb) on a fresh GPU runtime. Put [train_klein.py](train_klein.py)
and `klein.zip` together in the Drive folder in the settings cell. The first run trains on eight
images in `smoke/`; check loss, memory and exports, then set `smoke = False` and run all again
for `full/`. These are separate runs. Do not start concurrent copies. Full T4 validation pending.

To rebuild from the private clean audit and native scenes, or run directly (Python 3.11+,
CUDA PyTorch, Pillow, NumPy, tqdm and the library versions in the notebook):

```powershell
$p = 'experiments/portraits'
python "$p/klein_dataset.py" '.private/art source' .private/FU-ZImage-07/style-all.csv .private/FU-scenes/scenes-native.zip .private/FU-Klein-01/klein.zip
python "$p/train_klein.py" .private/FU-Klein-01/klein.zip .private/FU-Klein-01/full --target 3000 --batch-size 1
```

This trains [Klein Base, not the four-step distilled model](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B).
The new dataset replaces isolated event figures and their used backgrounds with composed scenes.
`fupaint, ` prefixes broad descriptions. Qwen outputs are shared by caption. The VAE encodes the
whole image with the short side scaled to 512, rounding the long side to 16 px. Features are
cached in 32-image shards. Each visit samples a 32 × 32 patch grid (512 px equivalent) and
the same mask region; masks increase relative weight by up to 25%, not a segmentation loss.
There is no horizontal flipping of packed channels. NF4 freezes the backbone; FP32 AdamW trains
rank-8 adapters in both block types. These are starting settings, not a tuned recipe.

The target and export suffix count images, not updates. `--batch-size` accumulates gradients
one sample at a time; changing it changes the remaining updates, not the sample sequence.
Save after the first update, every 100 images crossed and at completion. Rerun to resume from
the latest valid A/B slot with AdamW. Keep the ZIP, cache and recovery files private. Use a
new output directory when changing the dataset, rank, resolution or learning rate. Load exports
with `Flux2KleinPipeline.load_lora_weights` on the base checkpoint; distilled transfer is untested.

## Z-Image

Edit [train.ipynb](train.ipynb) and [inference.ipynb](inference.ipynb) directly. Keep the checked-in copies free of outputs and credentials.
Do not commit training data, feature caches, checkpoints or images. Keep the original ZIP and the recovery backup.

## Resume Run 06

Check the printed step against the [verified backup](DEVELOPMENT_NOTES.md#run-06-recovery).
`target` counts images across all sessions, including repeats. Remaining updates are the remaining images
divided by `batch_size`, rounded up. The final batch shrinks to fit. From 1200 images, a target of 3000
at batch size 4 takes 450 more updates, ending at step 1650. Checkpoint names count optimizer updates.

`batch_size` sets images per optimizer update (default 1). The model takes mixed sizes in one forward pass
and averages the per-image losses. Larger batches need more VRAM and change training even at the same target.
Recovery saves the image count separately, so changing batch size continues the shuffled order without skipping
images. Old checkpoints count one image per update. Use the updated trainer after a multi-image save.

- `resume-A.pt` and `resume-B.pt` alternate. The newest valid pair restores trainable weights, AdamW and losses.
  The `lora-*.safetensors` files are exports for inference, not recovery states. A `.sha256` accompanies each.
- Run 06 never starts over and requires step 800 or later. Verified `features-v1.pt`
  skips re-encoding. The original dataset ZIP is required to rebuild it.
- The notebook accepts the original Run 06 identifier **only** with its original dataset and configuration.
  New saves identify the dataset and training settings, not Python file contents. Continue with this notebook
  after migrating; old notebooks cannot read the new identifier. Changing the target does not change the recipe.
  For changes to the loss, preprocessing, precision or sampling, bump the recipe version and use a new folder.

## New training runs

Record source and permission evidence privately. Check training, upload and publication rights separately.
The Paradox agreement reviewed on 27.12.2026 did not grant explicit training permission. Ask Paradox support
before publishing derived work. Never distribute the source art or weights without permission.

For **new** data only, from the repository root with Python and Pillow:

```powershell
python experiments/portraits/prepare_dataset.py '.private/art source' .private/FU-ZImage-07 --clean
python experiments/portraits/prepare_dataset.py '.private/art source' .private/FU-ZImage-pilot --pilot
```

`--clean` excludes reform icons, UI panels, diagrams, overlays, location layers (except sea),
placeholders and flat canvases. After trimming transparency, require at least 160 pixels on the
short side and 100,000 pixels in total. This keeps painted trade goods and 540 × 220 scenes.
Masks follow the retained artwork regardless of mask size. `style-all.csv` records dimensions
and decisions for each source. Omit `--clean` for the original unfiltered recipe. Use a fresh
run name and rebuild features; never reuse the Run 06 cache or recovery slots for changed data.

Full training uses `style-all.zip`. The `--pilot` archive `style16.zip` needs `pilot = True`:
16 selected 840-square infantry crops resized to 512, rank 4, 96 image presentations, LR 0.00008. The pilot favors men,
weapons and groups. Do not treat an upscale as additional source detail. See [Run 05](DEVELOPMENT_NOTES.md).

The trainer saves at step 1, after each batch that reaches or crosses a multiple of `checkpoint_images`
(100 images, 32 for the pilot), and at the final step. A conflicting verified LoRA is preserved;
the new file gets a suffix. Use `'all'` to compare both. Frozen Qwen uses FP16; the transformer
uses NF4 storage and FP32 compute. FP16 transformer training overflowed. BF16 inference is a separate result.

## Native scene sources

```powershell
python experiments/portraits/compose_scenes.py '.private/art source' .private/FU-scenes/scenes-native.zip
```

This separate source archive preserves 2654 × 440 settlement panoramas and 1080 × 440 events
for later cropping. It is **not** a replacement for the trainer's preprocessed ZIP. Use composed
events instead of the corresponding isolated character layers, not alongside them. The manifest
records relative paths and placement in back-to-front order. Scenes are editorial combinations,
not engine renders: one backdrop per group, bottom-aligned figures without floating props, and
four terrain variants per settlement. Avoid splitting variants of the same settlement across
training and validation. Keep the archive and previews private.

## Inference and comparisons

The default Turbo preview uses `checkpoints = 'latest'`, `latest_n = 3` and `rows = [2, 4]`. Each run selects
the highest verified step numbers, newest first, skipping incomplete or corrupt pairs. For retries of a step,
only the newest valid export is used. Use `rows = [1, 2, 3, 4]` for the full style check.
Choose `variant = 'Base'` or `'Turbo'`. Explicit steps such as `[800, 1200]` and `'all'` require valid pairs.
Use exports of one rank per run. Inference checks the LoRA and its checksum,
not the training ZIP or optimizer. Both models use BF16, FP32 decoding, 512 × 640, one image at a time.
[Base](https://huggingface.co/Tongyi-MAI/Z-Image) uses 28 steps and guidance 4 with an empty negative prompt.
[Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) uses 9 scheduler steps and guidance 0.

| Row | LoRA | Prompt |
|---|---|---|
| 1 | Off | Plain |
| 2 | Off | `fupaint` |
| 3 | On | Plain |
| 4 | On | `fupaint` |

The same three subjects use seeds 1337–1339. Compare 1 vs 3 and 2 vs 4. Controls run once across checkpoints.
For a quick trained-only comparison use `rows = [4]`. To finish just the four missing **old Base** previews:

```python
variant = 'Base'
checkpoints = [800]
rows = [3, 4]
only = {3: ['slime']}
```

Each PNG gets its own settings, checksum and timings. Rerun to reuse
verified results. Different settings, prompts, GPU or package versions separate the cache. Bump the inference
recipe version if changing sampler logic. Old PNGs without records are not automatically imported. Each selection
gets a sheet, report and ZIP. See the [style acceptance criteria](PLAN.md#p2-the-generator).

## Run 06 source and settings

Settings adapted from the [Z-Image Base reply](https://www.reddit.com/r/drawthingsapp/comments/1twtxcv/successful_z_and_k9b_lora_training_parameters/opsinx0/)
([archived discussion](https://api.pullpush.io/reddit/search/comment/?subreddit=drawthingsapp&link_id=1twtxcv&after=1780593000&before=1780800000&size=10)).
The original batch-one recipe used rank 16, constant 0.0001 and a target of 3000 images: a low rate and high step count for a
larger set. The reply describes character training, not a validated style transfer recipe. Run 06 used batch size one through step 1200.

The archive covers 2042 DDS and six PNGs: 1838 samples, including icons, backgrounds and three empty
placeholders, plus 210 masks paired by filename. Five non-image configuration files are not training examples.
Short captions come from filenames and categories, not a visual captioning model. Transparent margins are
cropped, images padded to multiples of 16 within 512² pixels and masks aligned to the same canvas. The strongest
RGB mask channel adds up to 25% relative weight before mean normalization. This is an experimental emphasis,
not a claim that unit masks are face masks. The Run 06 cache contains 67 canvas sizes. Only the pilot is uniformly 512 × 512.

## Masked trial and import

Only after stage 2.3 passes. The local packer and importer work with simulated edits. **No Z-Image masked
editor has been validated.** The local tools process supplied crops; they do not generate them.

Prepare the pilot locally. This archive contains the original orc and four masks. Only upload if cleared.

```powershell
$p = 'experiments/portraits'
$art = '.private/portrait-pilot/art'
python $p/trial.py pack $art .private/orc-trial.zip
```

Extract the ZIP under `.private/p2/input` so it contains `pilot/base.png` and the [masks](MASKS.md).
Place seven `<name>-raw.png` crops beside the `pilot` directory. Use these source rectangles (left, top, right, bottom):

- `young`, `scar`, `elder`: (256, 64, 768, 576).
- `common`, `noble`: full canvas (0, 0, 1024, 1536).
- `crop`, `lock`: (128, 0, 896, 768). The `lock` mask extends across the collar.

Composition restores the exterior in `*-edit.png` and writes seven [layers](ART.md#layered-production).
Hair is a greyscale swatch, **not** segmented strands. Reject any
paint that fails to fill its silhouette or leaks skin into cloth. The masks define the cut; no repaired preview.

```powershell
python $p/trial.py compose .private/p2/input .private/p2/edits
python $p/trial.py sheet .private/p2/edits .private/p2/review
```

`faces.png`: distinguish all three without coat or hair at 70 pixels. `combinations.png`: young, scar, elder
down the rows; common crop, common lock, noble crop, noble lock across. Inspect the original pixels too.
Reject shoulder gaps, floating collars, clipped ears, mismatched jaws or eyes/tusks outside the pilot tint boxes.
If clean, **close EU5 first**, then use the [gallery capture procedure](CHECKS.md):

```powershell
python $p/build_probe.py --art .private/p2/edits --trial
python $p/run_probe.py start
# Once loaded, with the pointer off the map:
python $p/run_probe.py shot .private/p2/gallery.png
python $p/run_probe.py stop
# Wait for EU5 to exit, then restore:
python $p/build_probe.py --art $art
```

Only male orcs have trial art. The gallery samples random genes, not all combinations. Check the lock over
both collars at icon and torso sizes, compare to the [solid foreground](DEVELOPMENT_NOTES.md), inspect logs
and record unseen variants as missing. Stop for the author's verdict. Do not start P3 on a failed or partial check.
