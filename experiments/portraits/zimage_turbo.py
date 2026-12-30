"""Generate a native Colab Turbo comparison for a Base-trained Run 06 LoRA."""
from pathlib import Path

MODEL = 'Tongyi-MAI/Z-Image-Turbo'
REV = 'f332072aa78be7aecdf3ee76d5c247082da564a6'

SETUP = '''import gc, json, time, torch
from pathlib import Path
from zipfile import ZipFile
from importlib import metadata, invalidate_caches
from google.colab import files
from IPython.display import display
from PIL import Image
assert torch.cuda.is_available(), 'Select a free GPU'
gpu = torch.cuda.get_device_name()
dtype = torch.bfloat16 if torch.cuda.is_bf16_supported(including_emulation=False) else torch.float16
print(gpu, dtype)
packages = ('diffusers', 'transformers', 'peft', 'accelerate', 'safetensors', 'huggingface_hub')
missing = []
for package in packages:
    try:
        metadata.version(package)
    except metadata.PackageNotFoundError:
        missing.append(package)
if missing:
    get_ipython().run_line_magic('pip', 'install -q ' + ' '.join(missing))
    invalidate_caches()
from transformers import AutoTokenizer, Qwen3Model
from diffusers import ZImagePipeline, AutoencoderKL, FlowMatchEulerDiscreteScheduler, ZImageTransformer2DModel
from peft import LoraConfig, get_peft_model_state_dict, set_peft_model_state_dict
from safetensors.torch import load_file'''

ENCODE = '''# Encode once, then free the text encoder before loading the 6B transformer.
common = dict(revision=revision, token=False)
@torch.no_grad()
def encode():
    tok = AutoTokenizer.from_pretrained(model_id, subfolder='tokenizer', **common)
    enc = Qwen3Model.from_pretrained(model_id, subfolder='text_encoder', dtype=dtype, device_map={'': 0}, **common).eval()
    result = []
    for prompt in prompts:
        text = tok.apply_chat_template([{'role':'user', 'content':prompt}], tokenize=False,
                                       add_generation_prompt=True, enable_thinking=True)
        tokens = tok(text, return_tensors='pt').to('cuda')
        emb = enc(input_ids=tokens.input_ids, attention_mask=tokens.attention_mask,
                  output_hidden_states=True, use_cache=False).hidden_states[-2][0]
        assert torch.isfinite(emb).all(), 'Nonfinite text embedding'
        result.append(emb.clone())
    return result

embeddings = encode()
gc.collect()
torch.cuda.empty_cache()
print('Prompts ready')'''

LOAD = '''# Full half-precision weights, no NF4. Keep the decoder in float32.
model = ZImageTransformer2DModel.from_pretrained(model_id, subfolder='transformer', torch_dtype=dtype,
                                                device_map={'': 0}, **common)
model.add_adapter(LoraConfig(r=16, lora_alpha=16, target_modules=['to_q','to_k','to_v','to_out.0']))
weights = load_file(str(adapter))
expected = get_peft_model_state_dict(model)
assert weights and weights.keys() == expected.keys(), 'Base and Turbo have different adapter keys'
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
              sha256=(folder / marker).read_text().strip(), prompts=prompts, guidance=0, scheduler_steps=9,
              versions={p:metadata.version(p) for p in packages}, images=[])
sheet = Image.new('RGB', (1536, 1280))
@torch.no_grad()
def portrait(embedding, seed):
    passes = []
    def progress(pipe, index, timestep, tensors):
        if not torch.isfinite(tensors['latents']).all():
            raise FloatingPointError(f'Nonfinite {dtype} latent at pass {index + 1}')
        passes.append(index)
        return tensors
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    x = pipe(prompt_embeds=[embedding], width=512, height=640, num_inference_steps=9, guidance_scale=0.0,
             generator=torch.Generator('cuda').manual_seed(seed), output_type='latent', callback_on_step_end=progress).images
    rgb = vae.decode(x.float() / vae.config.scaling_factor + vae.config.shift_factor).sample[0]
    if not torch.isfinite(rgb).all():
        raise FloatingPointError('Nonfinite decoded portrait')
    im = Image.fromarray(((rgb.permute(1,2,0)+1)*127.5).clamp(0,255).byte().cpu().numpy())
    return im, dict(seconds=round(time.perf_counter()-start, 2), passes=len(passes),
                    peak_reserved_gib=round(torch.cuda.max_memory_reserved()/2**30, 2))

for row, label in enumerate(['lora', 'turbo']):
    if row == 0:
        model.enable_adapters()
    else:
        model.disable_adapters()
    for i, embedding in enumerate(embeddings):
        image, stats = portrait(embedding, 1337 + i)
        filename = f'{label}-{i}.png'
        image.save(filename)
        sheet.paste(image, (512*i, 640*row))
        report['images'].append(dict(file=filename, seed=1337+i, **stats))
        print(filename, stats, flush=True)
        display(image)
sheet.save('comparison.png')
Path('turbo.json').write_text(json.dumps(report, indent=2))
bundle = 'turbo-' + adapter.stem + '.zip'
with ZipFile(bundle, 'w') as z:
    for filename in ['comparison.png', 'turbo.json'] + [item['file'] for item in report['images']]:
        z.write(filename)
files.download(bundle)'''


def notebook(path, step=800):
    import nbformat as nb
    from zimage import write_notebook
    from zimage_demo import portrait_prompts, upload_cell
    from zimage_run import TRIGGER
    intro = f'# Turbo · Run 06 step {step}\nFree GPU. Upload the LoRA and SHA-256 together. Top: LoRA on; bottom: Turbo alone. Same seeds and prompts. No Drive mount or training.'
    config = f'model_id = {MODEL!r}\nrevision = {REV!r}\nprompts = [\n' + ''.join(f'    {p!r},\n' for p in portrait_prompts(TRIGGER)) + ']'
    cells = [nb.v4.new_code_cell(src) for src in (SETUP, upload_cell(step), config, ENCODE, LOAD, RENDER)]
    write_notebook(path, [nb.v4.new_markdown_cell(intro), *cells])


if __name__ == '__main__':
    import sys
    notebook(Path(sys.argv[1]))
