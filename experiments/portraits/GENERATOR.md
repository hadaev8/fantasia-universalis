# P2 — Z-Image Base on a free Colab T4

The author's current choice is [Z-Image Base](https://huggingface.co/Tongyi-MAI/Z-Image), **not Turbo**.
Use the non-distilled model for the first style LoRA. The SD 1.5 experiment below is a fallback, not the
current generator. Its weights and inpaint script are not compatible with Z-Image.

## Colab setup

The four Z-Image notebooks run normal Python cells in the kernel. The setup cell reports installed versions,
asks `%pip` only for absent packages and tests the imports before loading weights. If a loaded version differs
from the installed one, restart the session and run the setup again. Do not run two copies on the same Drive.
Both demos report elapsed seconds every seven sampling steps. Demo output folders depend on the generated
sampler, dependency versions and LoRA hashes; a new sampler does not reuse the older script's renders.

For Run 06 recovery, use the original dataset ZIP and the unedited notebook generated for `FU-ZImage-06`.
It embeds the two original source fingerprints at generation time. For changes to the trainer, regenerate from
source under a new run name rather than editing the training cells against existing checkpoints.

## Preview a Run 06 checkpoint without training

```powershell
python experiments/portraits/zimage_demo.py .private/FU-ZImage-06/FU-Demo-0300.ipynb --step 300
```

Open the code-only notebook privately on a free T4. Upload `lora-0300.safetensors` and its `.sha256`
to `/content` in Colab's Files panel, or select both in the cell's uploader. The cell reuses existing files.
No mounted Drive, artwork, optimizer state or training session is needed.
The notebook checks the digest and loaded weights. It renders the trained row first, then disables the adapter
and repeats the same three prompts (including the trigger) and seeds. The ZIP contains six images, a sheet
and a manifest. This tests the adapter, not the trigger-only comparison required by 2.3.

For all checkpoints, build a separate notebook with `python experiments/portraits/zimage_demo.py .private/FU-ZImage-06/FU-Examples-06.ipynb --all`.
Each verified LoRA gets the same three
prompts and seeds, then one base row. Each PNG is saved immediately to `My Drive/FU-Portraits/FU-Examples-06-<id>/`.
An unchanged sampler and checkpoint set reuse verified PNGs. The final sheet, manifest and ZIP go there too.
This does not load optimizer state or write to the training folder.

## Turbo transfer test (not training)

`python experiments/portraits/zimage_turbo.py .private/FU-ZImage-06/FU-Turbo-0800-Trigger.ipynb` builds a paired
step-800 test. Turbo uses one `!pip install -q --upgrade` command before imports. It downloads public weights
from Hugging Face Hub without a token. Mount the Drive containing `FU-Portraits/FU-ZImage-06/`; the notebook
verifies the LoRA against its SHA-256 file and saves individual renders, sheet, timings and a ZIP under a new
`FU-Portraits/FU-Turbo-lora-0800-…/` folder. Keep BF16 even on T4: FP16 produced nonfinite latents,
while the author completed a BF16 run (~75 s per preview). Decode in FP32. The [official recipe](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) uses
nine scheduler steps and zero guidance. Record actual callback counts, times and peak reserved memory in the ZIP.
The original oil-painting prompt gave similar results with and without LoRA. Now each subject gets a neutral
prompt and the same text prefixed with `fupaint, `, using the same seed. Rows 1–2 disable LoRA; rows 3–4 enable it.
Compare 1 vs 3 and 2 vs 4 for adapter effects, 1 vs 2 and 3 vs 4 for trigger effects. All 12 renders use Turbo.

## Base BF16 trigger test

`python experiments/portraits/zimage_turbo.py .private/FU-ZImage-06/FU-Base-0800-BF16.ipynb --base`
uses the training revision of [Z-Image Base](https://huggingface.co/Tongyi-MAI/Z-Image), its scheduler,
28 steps, guidance 4 and an empty negative prompt. The six prompts, seeds, 512 × 640 size and four rows match
Turbo. Start with a fresh GPU runtime, not one with Turbo in VRAM. Outputs go under `FU-Portraits/FU-Base-lora-0800-…/`.
The completed Turbo control took 78.9 s per image on average (12 images); Base timing and memory are unverified.

## Full-source Drive run (06)

Use a new folder name when rebuilding. The local notebook is tied to the exact ZIP bytes.

```powershell
python experiments/portraits/zimage.py '.private/art source' .private/FU-ZImage-06 --drive
```

The first export is at step 1, then every 100 updates. Two alternating recovery slots store trainable
parameters, AdamW state and loss history. Exported LoRAs alone cannot resume training.

Settings adapted from the [Z-Image Base reply](https://www.reddit.com/r/drawthingsapp/comments/1twtxcv/successful_z_and_k9b_lora_training_parameters/opsinx0/)
([archived discussion](https://api.pullpush.io/reddit/search/comment/?subreddit=drawthingsapp&link_id=1twtxcv&after=1780593000&before=1780800000&size=10)).
Use rank 16, constant 0.0001 and 3000 updates: low rate and high step count from the suggested ranges for a
larger set. The reply describes character training, not a validated style transfer recipe. Keep the prior
attention targets, NF4 storage, float32 transformer and batch one. Do not import the separate Klein JSON.

The archive covers 2042 DDS and six PNGs: 1838 samples, including icons, backgrounds and three empty
placeholders, plus 210 masks paired by filename. Five non-image configuration files are not training examples.
Short captions come from filenames and categories, not a visual captioning model. Transparent margins are
cropped, images padded to multiples of 16 within 512² pixels and masks aligned to the same canvas. The strongest
RGB mask channel adds up to 25% relative weight before mean normalization. This is an experimental emphasis,
not a claim that unit masks are face masks. First pass visits every sample once; the second pass is partial.

## Earlier private Z-Image trial (16 images, no Drive)

From the repository root, with Python, NumPy, Pillow and nbformat. Choose a new run name each time:

```powershell
python experiments/portraits/zimage.py '.private/art source' .private/FU-ZImage-pilot
```

This reads only the 16 selected 2000 × 840 infantry paintings under `base/units`. One 840-square crop per
painting, downsampled to 512, is stored with an individual content caption in `style16.zip`. Do not treat
the shorter side as 1024 or count detail from an upscale. The provided set favours men, weapons and groups.
Reject repeated faces, weapon fragments and extra people in the controls. Keep inputs, results and adapters
out of git; the author's provision of sources for this experiment does not establish publication rights.

The generated notebook contains code and an archive digest, **not the paintings**.

`zimage_run.py` caches Qwen embeddings then releases Qwen, caches VAE latents and parks the VAE on CPU.
It trains rank-4 attention adapters with checkpointing, NF4 transformer weights, fp32 transformer compute
and batch one. Qwen alone uses fp16. Do not switch the transformer to fp16: the first loss was nonfinite.
The test budget is 96 updates, six shuffled passes. Checkpoints inside the VM are temporary. The final ZIP
contains PEFT adapter tensors, six 512 × 640 controls, a comparison sheet and the run report. Check its CRC
before releasing the VM. Top row: trigger; bottom: same adapter, same seed, no trigger. Require a shared
hand only on top and a recognizable orc, human and expressive slime. Do not proceed to masked edits without
passing this test. A Z-Image edit path still needs validation; don't load this adapter into SD 1.5.

**Run 05:** 96 steps and all six controls completed on a Tesla T4, peak PyTorch reservation 7.72 GiB.
[The three subjects did not pass the style check](DEVELOPMENT_NOTES.md). Keep 2.4 on hold.

## Earlier SD 1.5 proposal (inactive)

Use [Stable Diffusion 1.5](https://huggingface.co/sd-legacy/stable-diffusion-v1-5) (CreativeML OpenRAIL-M)
and [Diffusers LoRA](https://huggingface.co/docs/diffusers/v0.35.1/en/training/lora). Review the model licence
and source permissions separately. Neither a mod licence nor local ownership implies permission to train or upload.
Keep sources, captions, checkpoints, results and notebook outputs private. Do not push to the Hub.

The base was tuned at 512 square. Use fp16 on a T4, one example at a time, checkpoint activations and train
only rank-4 attention adapters, not the text encoder or VAE. This leaves more room on a 15 GB GPU than the
4B proposal in [ART](ART.md): 4B parameters alone cost about 7.5 GiB at half precision, before other models,
activations and training state. The tradeoff is detail and prompt fidelity. Test small regions at 512 square
instead of shrinking a face to a fraction of a full figure. Upsampling is not new detail.

Use the same four-channel base for masked latent blending, not a second nine-channel checkpoint. This keeps
the LoRA on the model it was trained against. Always restore unselected source pixels afterwards. A GPU smoke
run and a visual comparison are still required; this is a memory budget, not a measured fit.

## 2.1 — prepare locally

Put 15–40 distinct, coherent, **cleared for training and Colab upload** square crops (at least 1024 px)
in `.private/style` with UTF-8 `sources.csv`. Keep faces, lighting and brushwork; vary sitters, clothing and
backgrounds. Reject frames, signatures, lettering, repeated crops of the same painting and upscales. Record
the actual page or asset reference and permission evidence privately. `yes` is your attestation, not a licence check.
Describe content briefly, not the style. The script adds `fupaint` once.

```csv
file,source,caption,cleared
01.png,replace with source and rights record,"elderly merchant in a brown coat, facing left",no
```

```powershell
python experiments/portraits/generator.py prepare .private/style .private/style.zip
```

Only resized images and captions go into the archive. Inspect them before upload. Do not substitute the six
pilot edits for the style set. They are not independent examples.

## 2.3 — private Colab notebook, GPU runtime

Open [colab.ipynb](colab.ipynb) in Colab and follow its review stops, **or** use the equivalent cells below.

Upload `generator.py` and the new `style.zip` through Files. Run these lines in separate cells, stopping on
errors. Use the runtime's matching PyTorch and torchvision. The [upstream trainer](https://github.com/huggingface/diffusers/blob/v0.35.1/examples/text_to_image/train_text_to_image_lora.py)
is versioned with Diffusers. Use fresh output directories; no Drive mount or Hub write token needed.

```python
!nvidia-smi
%pip install -q diffusers==0.35.1 transformers==4.55.4 accelerate==1.10.1 peft==0.17.1 datasets==3.6.0 tensorboard
!curl -fLO https://raw.githubusercontent.com/huggingface/diffusers/v0.35.1/examples/text_to_image/train_text_to_image_lora.py
!unzip -n style.zip
!python generator.py train style smoke --steps 2
!python generator.py train style weights --steps 500
!python generator.py compare weights review
from IPython.display import display, Image
display(Image(filename='review/comparison.png'))
```

Record GPU, peak reserved GiB (PyTorch only), steps and library versions. Download the LoRA safetensors and
review directory before disconnect. Top row: trigger; bottom: same adapter, prompts and seeds minus the trigger.
Require a consistent hand across orc, human and slime **only on top**, no copied sitter, and a readable slime face.
If style leaks into both rows, try an earlier checkpoint (`weights/checkpoint-400`) or revise the set. Do not
advance on a failed comparison. No Colab run is recorded yet.

## 2.4 — only after accepting the style comparison

Prepare the pilot locally. This archive contains the original orc and four masks. Only upload if cleared.

```powershell
$p = 'experiments/portraits'
$art = '.private/portrait-pilot/art'
python $p/trial.py pack $art .private/orc-trial.zip
```

Upload `trial.py` and `orc-trial.zip` in the same session as `generator.py` and the selected `weights`.

```python
!unzip -n orc-trial.zip
!python trial.py paint pilot edits --weights weights
!zip -qr edits.zip edits
from google.colab import files
files.download('edits.zip')
```

Extract into `.private/p2` locally. Keep `*-raw.png` (model crop) and `*-edit.png` (restored exterior).
The seven other PNGs are the actual layers. Hair is a greyscale swatch, **not** segmented strands. Reject any
paint that fails to fill its silhouette or leaks skin into cloth. The masks define the cut; no repaired preview.

```powershell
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
