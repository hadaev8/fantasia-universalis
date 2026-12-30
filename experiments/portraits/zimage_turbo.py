"""Generate a native Colab Turbo or Base comparison for a Run 06 LoRA."""
from pathlib import Path

MODEL = 'Tongyi-MAI/Z-Image-Turbo'
REV = 'f332072aa78be7aecdf3ee76d5c247082da564a6'

SETUP = '''!pip install -q --upgrade diffusers transformers peft accelerate safetensors huggingface_hub

import gc, hashlib, json, tempfile, time, torch
from pathlib import Path
from zipfile import ZipFile
from importlib.metadata import version
from google.colab import drive
from IPython.display import display
from PIL import Image, ImageDraw
assert torch.cuda.is_available(), 'Select a free GPU'
gpu = torch.cuda.get_device_name()
dtype = torch.bfloat16
print(gpu, dtype)
from transformers import AutoTokenizer, Qwen3Model
from diffusers import ZImagePipeline, AutoencoderKL, FlowMatchEulerDiscreteScheduler, ZImageTransformer2DModel
from peft import LoraConfig, get_peft_model_state_dict, set_peft_model_state_dict
from safetensors.torch import load_file'''


def mount_cell(step):
    if step != 1 and not (100 <= step <= 3000 and step % 100 == 0):
        raise ValueError('Choose an exported Run 06 step')
    return f'''drive.mount('/content/drive')
portraits = Path('/content/drive/MyDrive/FU-Portraits')
adapter = portraits / 'FU-ZImage-06' / 'lora-{step:04}.safetensors'
checksum = adapter.with_suffix('.safetensors.sha256').read_text().strip()
with adapter.open('rb') as stream:
    if hashlib.file_digest(stream, 'sha256').hexdigest() != checksum:
        raise ValueError('LoRA checksum mismatch')
print('Verified', adapter)'''

ENCODE = '''# Encode once, then free the text encoder before loading the 6B transformer.
common = dict(revision=revision, token=False)
@torch.no_grad()
def encode():
    tok = AutoTokenizer.from_pretrained(model_id, subfolder='tokenizer', **common)
    enc = Qwen3Model.from_pretrained(model_id, subfolder='text_encoder', dtype=dtype, device_map={'': 0}, **common).eval()
    result = []
    # Base CFG needs an empty negative prompt encoded before releasing Qwen.
    for prompt in prompts + ([''] if guidance else []):
        text = tok.apply_chat_template([{'role':'user', 'content':prompt}], tokenize=False,
                                       add_generation_prompt=True, enable_thinking=True)
        tokens = tok(text, return_tensors='pt').to('cuda')
        emb = enc(input_ids=tokens.input_ids, attention_mask=tokens.attention_mask,
                  output_hidden_states=True, use_cache=False).hidden_states[-2][0]
        assert torch.isfinite(emb).all(), 'Nonfinite text embedding'
        result.append(emb.clone())
    return result

embeddings = encode()
negative = [embeddings.pop()] if guidance else None
gc.collect()
torch.cuda.empty_cache()
print('Prompts ready')'''

LOAD = '''# Full half-precision weights, no NF4. Keep the decoder in float32.
model = ZImageTransformer2DModel.from_pretrained(model_id, subfolder='transformer', torch_dtype=dtype,
                                                device_map={'': 0}, **common)
model.add_adapter(LoraConfig(r=16, lora_alpha=16, target_modules=['to_q','to_k','to_v','to_out.0']))
weights = load_file(str(adapter))
expected = get_peft_model_state_dict(model)
assert weights and weights.keys() == expected.keys(), 'Checkpoint and model have different adapter keys'
for key, value in weights.items():
    assert value.shape == expected[key].shape and torch.isfinite(value).all(), key
set_peft_model_state_dict(model, weights)
loaded = get_peft_model_state_dict(model)
for key, value in weights.items():
    assert torch.equal(loaded[key].cpu(), value.to(loaded[key].dtype)), key
del expected, loaded, weights
model.eval().requires_grad_(False)
vae = AutoencoderKL.from_pretrained(model_id, subfolder='vae', torch_dtype=torch.float32, **common).eval().to('cuda')
vae.enable_tiling()
scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(model_id, subfolder='scheduler', **common)
pipe = ZImagePipeline(transformer=model, scheduler=scheduler, vae=vae, tokenizer=None, text_encoder=None)
print('Verified adapter', adapter.name, gpu, model.dtype)'''

RENDER = '''# Paired benchmark: reset noise for each subject; time inference and decoding, not model loading.
report = dict(model=model_id, revision=revision, gpu=gpu, dtype=str(model.dtype), adapter=adapter.name,
              sha256=checksum, prompts=prompts, guidance=guidance, scheduler_steps=steps,
              versions={p:version(p) for p in ('torch', 'diffusers', 'transformers', 'peft', 'accelerate')}, images=[])
output = Path(tempfile.mkdtemp(prefix=f'FU-{variant}-{adapter.stem}-', dir=portraits))
manifest = variant.lower() + '.json'
print('Saving portraits to', output)
sheet = Image.new('RGB', (1536, 4 * 688), '#20242a')
draw = ImageDraw.Draw(sheet)
@torch.no_grad()
def portrait(embedding, seed):
    passes = []
    def progress(pipe, index, timestep, tensors):
        if not torch.isfinite(tensors['latents']).all():
            raise FloatingPointError(f'Nonfinite {dtype} latent at pass {index + 1}')
        passes.append(index)
        if len(passes) % 7 == 0:
            print(f'{len(passes)}/{steps} steps, {time.perf_counter()-start:.1f}s', flush=True)
        return tensors
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    x = pipe(prompt_embeds=[embedding], negative_prompt_embeds=negative, width=512, height=640,
             num_inference_steps=steps, guidance_scale=guidance, cfg_normalization=False,
             generator=torch.Generator('cuda').manual_seed(seed), output_type='latent', callback_on_step_end=progress).images
    rgb = vae.decode(x.float() / vae.config.scaling_factor + vae.config.shift_factor).sample[0]
    if not torch.isfinite(rgb).all():
        raise FloatingPointError('Nonfinite decoded portrait')
    im = Image.fromarray(((rgb.permute(1,2,0)+1)*127.5).clamp(0,255).byte().cpu().numpy())
    return im, dict(seconds=round(time.perf_counter()-start, 2), passes=len(passes),
                    peak_reserved_gib=round(torch.cuda.max_memory_reserved()/2**30, 2))

for row, (lora, trigger) in enumerate([(False, False), (False, True), (True, False), (True, True)]):
    if lora:
        model.enable_adapters()
    else:
        model.disable_adapters()
    label = ('LoRA on' if lora else 'LoRA off') + ('  |  fupaint' if trigger else '  |  no trigger')
    draw.text((16, row * 688 + 7), label, fill='white', font_size=28)
    print(label, flush=True)
    for i, subject in enumerate(['orc', 'human', 'slime']):
        index = i + 3 if trigger else i
        image, stats = portrait(embeddings[index], 1337 + i)
        filename = f'row-{row+1}-{subject}.png'
        image.save(output / filename)
        sheet.paste(image, (512*i, 688*row + 48))
        report['images'].append(dict(file=filename, seed=1337+i, prompt=prompts[index], lora=lora, trigger=trigger, **stats))
        print(filename, stats, flush=True)
sheet.save(output / 'comparison.png')
(output / manifest).write_text(json.dumps(report, indent=2))
bundle = output / (variant.lower() + '-' + adapter.stem + '.zip')
with ZipFile(bundle, 'x') as z:
    for filename in ['comparison.png', manifest] + [item['file'] for item in report['images']]:
        z.write(output / filename, filename)
with ZipFile(bundle) as z:
    assert z.testzip() is None and len(z.namelist()) == 14
drive.flush_and_unmount()
print('Drive synced:', bundle)
display(sheet.resize((768, 1376)))'''


def notebook(path, step=800, *, base=False):
    import nbformat as nb
    from zimage import write_notebook
    from zimage_demo import subjects
    import zimage_run
    from zimage_run import TRIGGER
    variant, model, rev, steps, guidance = ('Base', zimage_run.MODEL, zimage_run.REV, 28, 4.0) if base else ('Turbo', MODEL, REV, 9, 0.0)
    intro = f'''# Z-Image {variant} · BF16 · Run 06 step {step}
Use a fresh GPU runtime. Run all once and authorize the Drive containing FU-Portraits/FU-ZImage-06.
{steps} steps, guidance {guidance}. Six neutral prompts with LoRA off, then on. Compare rows 1 and 3 without fupaint, rows 2 and 4 with it.
Each portrait is saved immediately under FU-Portraits/FU-{variant}-lora-{step:04}-…/.'''
    config = f'''variant = {variant!r}
model_id = {model!r}
revision = {rev!r}
steps = {steps}
guidance = {guidance}
subjects = [
''' + ''.join(f'    {s!r},\n' for s in subjects()) + f''']
plain = ['Front view of one ' + s + '. Neutral expression, centred head and shoulders, plain grey background, soft light from upper left. No lettering.' for s in subjects]
prompts = plain + [{TRIGGER!r} + p for p in plain]'''
    cells = [nb.v4.new_code_cell(src) for src in (SETUP, mount_cell(step), config, ENCODE, LOAD, RENDER)]
    write_notebook(path, [nb.v4.new_markdown_cell(intro), *cells])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--base', action='store_true')
    args = parser.parse_args()
    notebook(args.output, base=args.base)
