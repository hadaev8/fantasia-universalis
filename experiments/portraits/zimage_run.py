"""P2 Z-Image Base T4 experiment. Embedded as source in the generated Colab notebook."""
import gc
import hashlib
import json
import random
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image

MODEL = 'Tongyi-MAI/Z-Image'
REV = '04cc4abb7c5069926f75c9bfde9ef43d49423021'
TRIGGER = 'fupaint, '
STEPS = 96
SUBJECTS = [
    'adult male orc with olive green skin, wide jaw, two short ivory tusks and a linen shirt',
    'adult human man with warm brown skin, round ears and a linen shirt',
    'translucent teal living jelly creature with a rounded head, two dark eyes, a mouth and dripping cheeks',
]


def controls():
    for i, subject in enumerate(SUBJECTS):
        prompt = f'Front view, portrait of one {subject}. Neutral expression, centred head and shoulders, plain grey background, soft light from upper left. No weapons, no lettering.'
        for prefix in (TRIGGER, ''):
            yield prefix + prompt, 1337 + i


def sample_order(count, steps):
    rng = random.Random(1337)
    order = []
    for _ in range(steps):
        if not order:
            order = rng.sample(range(count), count)
        yield order.pop()


def run(archive, name, drive=None):
    import torch
    from diffusers import AutoencoderKL, BitsAndBytesConfig, FlowMatchEulerDiscreteScheduler, ZImageTransformer2DModel
    from peft import LoraConfig, get_peft_model_state_dict
    from safetensors.torch import save_file
    from transformers import AutoTokenizer, Qwen3Model

    gpu = torch.cuda.get_device_name()
    if 'T4' not in gpu:
        raise RuntimeError(f'Expected Tesla T4, got {gpu}')
    torch.manual_seed(1337)
    steps, rank, lr, interval = (3000, 16, 0.0001, 100) if drive else (STEPS, 4, 8e-5, 32)
    with archive.open('rb') as f:
        dataset = hashlib.file_digest(f, 'sha256').hexdigest()
    if drive:
        import zimage_drive as storage
        identity = hashlib.sha256((dataset + storage.digest(Path(__file__)) +
                                   storage.digest(Path(storage.__file__))).encode()).hexdigest()
    out = Path(name)
    out.mkdir()
    with ZipFile(archive) as z:
        rows = json.loads(z.read('captions.json'))
        if not rows or (not drive and len(rows) != 16) or len(rows) > steps or z.testzip() is not None:
            raise ValueError('Check training archive')
    common = dict(revision=REV, token=False)
    print('Encoding captions', flush=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, subfolder='tokenizer', **common)
    encoder = Qwen3Model.from_pretrained(MODEL, subfolder='text_encoder', torch_dtype=torch.float16,
                                        device_map={'': 0}, **common).eval()
    prompts = [TRIGGER + r['caption'] for r in rows] + [p for p, _ in controls()] + ['']
    embeddings = []
    with torch.no_grad():
        for index, prompt in enumerate(prompts):
            if index % 100 == 0:
                print('Caption', index, '/', len(prompts), flush=True)
            text = tokenizer.apply_chat_template([{'role': 'user', 'content': prompt}], tokenize=False,
                                                 add_generation_prompt=True, enable_thinking=True)
            tokens = tokenizer(text, return_tensors='pt').to('cuda')
            emb = encoder(input_ids=tokens.input_ids, attention_mask=tokens.attention_mask,
                          output_hidden_states=True, use_cache=False).hidden_states[-2][0]
            if not torch.isfinite(emb).all():
                raise ValueError('Nonfinite text embedding')
            embeddings.append(emb.cpu())
    del encoder, tokenizer
    gc.collect()
    torch.cuda.empty_cache()
    print('Encoding paintings', flush=True)
    vae = AutoencoderKL.from_pretrained(MODEL, subfolder='vae', **common).to('cuda').eval()
    latents = []
    weights = []
    with torch.no_grad(), ZipFile(archive) as data:
        for index, row in enumerate(rows):
            if index % 100 == 0:
                print('Painting', index, '/', len(rows), flush=True)
            with Image.open(data.open(row['file'])) as src:
                image = src.convert('RGB')
            x = torch.tensor(np.array(image), device='cuda').permute(2, 0, 1)[None] / 127.5 - 1
            z = vae.encode(x).latent_dist.mode()
            latents.append(((z - vae.config.shift_factor) * vae.config.scaling_factor)[0].unsqueeze(1).cpu())
            weight = None
            if 'mask' in row:
                with Image.open(data.open(row['mask'])) as mask:
                    weight = 1 + 0.25 * torch.tensor(np.array(mask)) / 255
                    weight /= weight.mean()
            weights.append(weight)
    vae.cpu()
    torch.cuda.empty_cache()
    print('Loading 4-bit transformer', flush=True)
    # A T4 has no native bf16. fp16 overflowed on the first step; keep NF4 storage but use fp32 arithmetic.
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float32,
                               llm_int8_skip_modules=['t_embedder', 'cap_embedder', 'all_x_embedder', 'all_final_layer'])
    model = ZImageTransformer2DModel.from_pretrained(MODEL, subfolder='transformer', quantization_config=quant,
                                                    torch_dtype=torch.float32, device_map={'': 0}, **common)
    model.requires_grad_(False)
    model.add_adapter(LoraConfig(r=rank, lora_alpha=rank, target_modules=['to_q', 'to_k', 'to_v', 'to_out.0']))
    model.enable_gradient_checkpointing()
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    for p in params:
        p.data = p.data.float()
    opt = torch.optim.AdamW(params, lr=lr)
    losses, slot = storage.restore(drive, identity, model, opt) if drive else ([], None)

    def save_adapter():
        state = get_peft_model_state_dict(model)
        save_file({k: v.detach().cpu().contiguous() for k, v in state.items()}, str(out / 'adapter.safetensors'))

    if len(losses) == steps:
        save_adapter()  # Resume a run interrupted during the six controls.
    for step, i in enumerate(sample_order(len(rows), steps), 1):
        if step <= len(losses):
            continue
        if drive:
            torch.manual_seed(1337 + step)  # Reproducible noise after a runtime change.
        clean = latents[i].cuda()
        noise = torch.randn_like(clean)
        t = torch.randn(1, device='cuda').sigmoid()
        # Diffusers Z-Image uses clean fraction as time and negates its prediction for the scheduler.
        mixed = torch.lerp(noise, clean, t)
        opt.zero_grad(set_to_none=True)
        pred = model([mixed], t, [embeddings[i].cuda().float()], return_dict=False)[0][0]
        error = (pred.float() - (clean - noise)).square()
        loss = error.mean() if weights[i] is None else (error * weights[i].cuda()).mean()
        if not torch.isfinite(loss):
            raise ValueError(f'Nonfinite loss at step {step}')
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
        opt.step()
        losses.append(loss.item())
        if step == 1 or step % 8 == 0:
            print('Training', step, round(losses[-1], 4), 'peak GiB', round(torch.cuda.max_memory_reserved()/2**30, 2), flush=True)
        if step % interval == 0 or step == steps or (drive and step == 1):
            save_adapter()
            if drive:
                slot = storage.checkpoint(drive, out.parent, identity, model, opt, losses, slot, out / 'adapter.safetensors')
    model.eval()
    model.disable_gradient_checkpointing()
    opt.zero_grad(set_to_none=True)
    del opt
    torch.cuda.empty_cache()
    vae.cuda()
    scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(MODEL, subfolder='scheduler', **common)
    sheet = Image.new('RGB', (3 * 512, 2 * 640))
    with torch.no_grad():
        for j, (prompt, seed) in enumerate(controls()):
            print('Control', j + 1, 'of 6', flush=True)
            conditions = [embeddings[len(rows)+j].cuda().float(), embeddings[-1].cuda().float()]
            x = torch.randn((1, 16, 80, 64), device='cuda', generator=torch.Generator(device='cuda').manual_seed(seed))
            scheduler.sigma_min = 0.0
            scheduler.set_timesteps(28, device='cuda', mu=0.5 + (1280-256)*0.65/(4096-256))
            for s in scheduler.timesteps:
                inp = x[0].unsqueeze(1)
                pair = model([inp, inp], (1 - s / 1000).expand(2), conditions, return_dict=False)[0]
                velocity = pair[0].float() + 3.0 * (pair[0].float() - pair[1].float())
                x = scheduler.step(-velocity.squeeze(1)[None], s, x, return_dict=False)[0]
            rgb = vae.decode(x / vae.config.scaling_factor + vae.config.shift_factor).sample[0]
            if not torch.isfinite(rgb).all():
                raise ValueError('Nonfinite output')
            im = Image.fromarray(((rgb.permute(1, 2, 0) + 1) * 127.5).clamp(0, 255).byte().cpu().numpy())
            im.save(out / f'control-{j}.png')
            sheet.paste(im, (j // 2 * 512, j % 2 * 640))
    sheet.save(out / 'comparison.png')
    report = dict(model=MODEL, revision=REV, gpu=gpu, steps=steps, losses=losses, controls=list(controls()),
                  rank=rank, lr=lr, images=len(rows), dataset_sha256=dataset,
                  peak_gib=torch.cuda.max_memory_reserved()/2**30)
    (out / 'run.json').write_text(json.dumps(report, indent=2))
    with ZipFile(name + '.zip', 'x') as z:
        for f in out.iterdir():
            z.write(f, f.name)
    print('Complete', name, flush=True)


if __name__ == '__main__':
    import sys
    run(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]) if len(sys.argv) == 4 else None)
