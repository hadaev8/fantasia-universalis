"""Build a standalone, inference-only Run 06 comparison notebook."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile


def verify(adapter):
    with adapter.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    if actual != adapter.with_name(adapter.name + '.sha256').read_text().strip():
        raise ValueError('Checkpoint checksum mismatch')
    return actual


def subjects():
    return [
        'adult male orc, olive green skin, broad jaw, ivory tusks, long black hair swept back behind pointed ears to his shoulders, braided beard with blue metal bands, dark blue wool coat',
        'adult human man, warm brown skin, long wavy chestnut hair tied loosely at the nape, loose curls over his shoulders, clean shaven, russet linen tunic',
        'living teal slime creature, rounded translucent jelly head, two dark expressive eyes, small mouth, soft dripping cheeks and shoulders, no hair or clothes',
    ]


def checkpoints(folder):
    paths = sorted(folder.glob('lora-[0-9][0-9][0-9][0-9]*.safetensors'))
    if not paths:
        raise FileNotFoundError('No exported LoRAs: check the Run 06 folder')
    return {p.stem: p for p in paths}


def render(adapter, model_id, revision, trigger, output=None):
    import gc
    import torch
    from PIL import Image, ImageDraw, ImageFont
    from transformers import AutoTokenizer, Qwen3Model
    from diffusers import AutoencoderKL, BitsAndBytesConfig, FlowMatchEulerDiscreteScheduler, ZImageTransformer2DModel
    from peft import LoraConfig, get_peft_model_state_dict, set_peft_model_state_dict
    from safetensors.torch import load_file

    if output is not None:
        from storage import publish, verified
        adapters = checkpoints(adapter)
    else:
        adapters = {'trained': adapter}
    checksums = {label: verify(path) for label, path in adapters.items()}
    print('Verified', len(checksums), 'checkpoints', list(checksums), flush=True)
    adapters['base'] = None
    gpu = torch.cuda.get_device_name()
    assert 'T4' in gpu
    prompts = [trigger + 'Painted fantasy portrait in oils, visible brush strokes, muted natural colours. Front view of one ' + s +
               '. Neutral expression, centred head and shoulders, plain grey background, soft light from upper left. No lettering.' for s in subjects()]
    common = dict(revision=revision, token=False)
    print('Verified checkpoint. Encoding prompts.', flush=True)
    tokenizer = AutoTokenizer.from_pretrained(model_id, subfolder='tokenizer', **common)
    encoder = Qwen3Model.from_pretrained(model_id, subfolder='text_encoder', torch_dtype=torch.float16,
                                        device_map={'': 0}, **common).eval()
    embeddings = []
    with torch.no_grad():
        for prompt in prompts + ['']:
            text = tokenizer.apply_chat_template([{'role': 'user', 'content': prompt}], tokenize=False,
                                                 add_generation_prompt=True, enable_thinking=True)
            tokens = tokenizer(text, return_tensors='pt').to('cuda')
            emb = encoder(input_ids=tokens.input_ids, attention_mask=tokens.attention_mask,
                          output_hidden_states=True, use_cache=False).hidden_states[-2][0].float()
            assert torch.isfinite(emb).all()
            embeddings.append(emb)
    del encoder, tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float32,
                               llm_int8_skip_modules=['t_embedder', 'cap_embedder', 'all_x_embedder', 'all_final_layer'])
    model = ZImageTransformer2DModel.from_pretrained(model_id, subfolder='transformer', quantization_config=quant,
                                                    torch_dtype=torch.float32, device_map={'': 0}, **common)
    model.add_adapter(LoraConfig(r=16, lora_alpha=16, target_modules=['to_q', 'to_k', 'to_v', 'to_out.0']))
    def switch(path):
        state = load_file(str(path))
        expected = get_peft_model_state_dict(model)
        if state.keys() != expected.keys() or not state:
            raise ValueError('Not a matching Run 06 adapter')
        for key, value in state.items():
            if value.shape != expected[key].shape or not torch.isfinite(value).all():
                raise ValueError(key)
        set_peft_model_state_dict(model, state)
        loaded = get_peft_model_state_dict(model)
        assert all(torch.equal(loaded[k].cpu(), v) for k, v in state.items())

    model.eval().requires_grad_(False)
    vae = AutoencoderKL.from_pretrained(model_id, subfolder='vae', **common).to('cuda').eval()
    scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(model_id, subfolder='scheduler', **common)
    header = 48 if output else 0
    sheet = Image.new('RGB', (1536, len(adapters) * (640 + header)), '#18202a')
    if output:
        output.mkdir(parents=True, exist_ok=True)
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default(size=25)
    seeds = [1337, 1338, 1339]
    files = []
    with torch.no_grad():
        for row, (label, path) in enumerate(adapters.items()):
            y = row * (640 + header)
            if output:
                title = 'Base model' if path is None else 'Step ' + label.removeprefix('lora-')
                draw.text((16, y + 8), title, font=font, fill='white')
            if path is None:
                model.disable_adapters()
            else:
                switch(path)
            for i, seed in enumerate(seeds):
                name = f'{label}-{i}.png'
                files.append(name)
                if output and verified(output / name):
                    Path(name).write_bytes((output / name).read_bytes())
                    with Image.open(name) as im:
                        sheet.paste(im, (i * 512, y + header))
                    print('Reused', name, flush=True)
                    continue
                print('Rendering', label, i + 1, flush=True)
                x = torch.randn((1, 16, 80, 64), device='cuda', generator=torch.Generator(device='cuda').manual_seed(seed))
                scheduler.sigma_min = 0.0
                scheduler.set_timesteps(28, device='cuda', mu=0.5 + (1280-256)*0.65/(4096-256))
                for s in scheduler.timesteps:
                    inp = x[0].unsqueeze(1)
                    pair = model([inp, inp], (1 - s / 1000).expand(2), [embeddings[i], embeddings[-1]], return_dict=False)[0]
                    velocity = pair[0].float() + 3.0 * (pair[0].float() - pair[1].float())
                    x = scheduler.step(-velocity.squeeze(1)[None], s, x, return_dict=False)[0]
                rgb = vae.decode(x / vae.config.scaling_factor + vae.config.shift_factor).sample[0]
                assert torch.isfinite(rgb).all()
                im = Image.fromarray(((rgb.permute(1, 2, 0) + 1) * 127.5).clamp(0, 255).byte().cpu().numpy())
                im.save(name)
                sheet.paste(im, (i * 512, y + header))
                if output:
                    publish(Path(name), output / name)
                    print('Drive saved', name, flush=True)
    sheet.save('comparison.png')
    Path('demo.json').write_text(json.dumps(dict(model=model_id, revision=revision, gpu=gpu, adapter=adapter.name,
                                                sha256=checksums if output else checksums['trained'], prompts=prompts,
                                                seeds=seeds, rows=list(adapters)), indent=2))
    bundle = 'examples.zip' if output else 'demo-' + adapter.stem + '.zip'
    with ZipFile(bundle, 'w') as z:
        for name in files + ['comparison.png', 'demo.json']:
            z.write(name)
    if output:
        for name in ['comparison.png', 'demo.json', bundle]:
            publish(Path(name), output / name, rotate=True)
        print('Drive export verified', len(files), flush=True)


def notebook(path, step=300):
    import nbformat as nb
    import zimage
    from zimage_run import MODEL, REV, TRIGGER
    if step != 1 and not (100 <= step <= 3000 and step % 100 == 0):
        raise ValueError('Choose an exported Run 06 step')
    name = f'lora-{step:04}.safetensors'
    src = Path(__file__).read_text(encoding='utf8').split('\ndef notebook(')[0]
    src += f'\nimport sys\nrender(Path(sys.argv[1]), {MODEL!r}, {REV!r}, {TRIGGER!r})\n'
    compile(src, 'demo.py', 'exec')
    upload = f'''from pathlib import Path
import hashlib
name = {name!r}
marker = name + '.sha256'
folders = list(dict.fromkeys([Path('/content'), Path.cwd()]))
folder = next((d for d in folders if (d / name).is_file() and (d / marker).is_file()), None)
if folder is None:
    for d in folders:
        if (d / name).is_file() or (d / marker).is_file():
            missing = marker if (d / name).is_file() else name
            raise FileNotFoundError(f'Upload {{missing}} to {{d}} in Files, then rerun this cell.')
    print('Select both files:', name, marker)
    uploaded = files.upload()
    if set(uploaded) != {{name, marker}}:
        raise ValueError('Expected ' + name + ' and ' + marker)
    del uploaded
    folder = Path.cwd()
adapter = folder / name
with adapter.open('rb') as stream:
    if hashlib.file_digest(stream, 'sha256').hexdigest() != (folder / marker).read_text().strip():
        raise ValueError('Checkpoint checksum mismatch; check the pair in Files.')
print('Verified', adapter)'''
    launch = f'''from IPython.display import Image, display
Path('demo.py').write_text({src!r}, encoding='utf8')
with subprocess.Popen([sys.executable, '-u', 'demo.py', str(adapter)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
    for line in proc.stdout:
        print(line, end='', flush=True)
    if proc.wait(): raise RuntimeError('Inference failed; see output above')
display(Image(filename='comparison.png'))
files.download('demo-lora-{step:04}.zip')'''
    intro = f'# Run 06 · step {step} · inference only\nFree T4. Upload {name} and its .sha256 to /content in Files, or select both when prompted. No Drive mount. Top: LoRA. Bottom: same prompts and seeds without LoRA.'
    zimage.write_notebook(path, [nb.v4.new_markdown_cell(intro)] + [nb.v4.new_code_cell(c) for c in (zimage.T4_SETUP, upload, launch)])


def batch_notebook(path):
    import nbformat as nb
    import zimage, zimage_drive
    from zimage_run import MODEL, REV, TRIGGER
    storage = Path(zimage_drive.__file__).read_text(encoding='utf8').split('\ndef restore(')[0]
    source = Path(__file__).read_text(encoding='utf8').split('\ndef notebook(')[0]
    source += f'''\nimport sys
root = Path(sys.argv[1])
identity = hashlib.sha256(Path(__file__).read_bytes())
for label, checkpoint in checkpoints(root).items():
    identity.update((label + verify(checkpoint)).encode())
output = root.parent / ('FU-Examples-06-' + identity.hexdigest()[:12])
print('Output', output.name, flush=True)
render(root, {MODEL!r}, {REV!r}, {TRIGGER!r}, output)
Path('result-path.txt').write_text(str(output))'''
    compile(source, 'examples.py', 'exec')
    intro = '# Run 06 · all checkpoints\nInference only. Each portrait is saved separately. Last row: base model. Rerun to reuse verified images.'
    mount = '''from pathlib import Path
from google.colab import drive
import torch, os, tempfile
assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name()
drive.mount('/content/drive')
root = Path('/content/drive/MyDrive/FU-Portraits/FU-ZImage-06')
assert root.is_dir() and list(root.glob('lora-*.safetensors')), 'Check Run 06 Drive folder'
os.chdir(tempfile.mkdtemp(dir='/content'))'''
    launch = f'''Path('storage.py').write_text({storage!r}, encoding='utf8')
Path('examples.py').write_text({source!r}, encoding='utf8')
with subprocess.Popen([sys.executable, '-u', 'examples.py', str(root)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, env=dict(os.environ, HF_HUB_DISABLE_PROGRESS_BARS='1')) as proc:
    for line in proc.stdout:
        print(line, end='', flush=True)
    if proc.wait(): raise RuntimeError('See inference output above')
print('Saved to', Path('result-path.txt').read_text())
drive.flush_and_unmount()
print('Drive synced')
from IPython.display import Image, display
display(Image(filename='comparison.png', width=960))'''
    zimage.write_notebook(path, [nb.v4.new_markdown_cell(intro)] + [nb.v4.new_code_cell(c) for c in (mount, zimage.T4_SETUP, launch)])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--step', type=int, default=300)
    mode.add_argument('--all', action='store_true', help='Compare every Run 06 Drive checkpoint')
    args = parser.parse_args()
    if args.all:
        batch_notebook(args.output)
    else:
        notebook(args.output, args.step)
