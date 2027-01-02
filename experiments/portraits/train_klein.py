"""Single-GPU FLUX.2 Klein Base 4B style LoRA. See GENERATOR.md for Colab settings."""
import argparse
import gc
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import tempfile
from zipfile import ZipFile

import numpy as np
from PIL import Image
from safetensors.torch import save_file
import torch
from tqdm.auto import tqdm

MODEL = 'black-forest-labs/FLUX.2-klein-base-4B'
REV = 'a3b4f4849157f664bdbc776fd7453c2783562f4d'
# Dual blocks wrap to_out in a ModuleList; single blocks use a fused projection.
TARGETS = (r'transformer_blocks\.\d+\.attn\.(to_q|to_k|to_v|to_out\.0)|'
           r'single_transformer_blocks\.\d+\.attn\.(to_qkv_mlp_proj|to_out)')
SEED = 1337
TRIGGER = 'fupaint, '


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def valid(path):
    check = path.with_suffix(path.suffix + '.sha256')
    return path.is_file() and check.is_file() and check.read_text().strip() == digest(path)


def publish(local, dest):
    # Never touch the other recovery slot. An interrupted write fails checksum validation.
    checksum = digest(local)
    shutil.copyfile(local, dest)
    if digest(dest) != checksum:
        raise IOError(f'Copy failed: {dest.name}')
    dest.with_suffix(dest.suffix + '.sha256').write_text(checksum)


def load(path):
    return torch.load(path, map_location='cpu', weights_only=True)


def cache_file(work, path, make):
    if valid(path):
        return load(path)
    value = make()
    tmp = work / 'cache.pt'
    torch.save(value, tmp)
    publish(tmp, path)
    return value


def release():
    gc.collect()
    torch.cuda.empty_cache()


@torch.no_grad()
def encode_text(rows):
    from diffusers import Flux2KleinPipeline as Pipe
    from transformers import AutoTokenizer, Qwen3Model
    tok = AutoTokenizer.from_pretrained(MODEL, subfolder='tokenizer', revision=REV)
    encoder = Qwen3Model.from_pretrained(MODEL, subfolder='text_encoder', revision=REV,
                                         dtype=torch.bfloat16, device_map={'': 0}).eval()
    result = {}
    for caption in tqdm(sorted({r['caption'] for r in rows}), desc='Qwen'):
        # Qwen3Model returns the same intermediate states without building LM logits.
        emb = Pipe._get_qwen3_prompt_embeds(encoder, tok, TRIGGER + caption)[0]
        if emb.shape != (512, 7680) or not torch.isfinite(emb).all():
            raise ValueError('Invalid Klein text embedding')
        result[caption] = emb.cpu()
    return result


def pixels(archive, row, side):
    with Image.open(archive.open(row['file'])) as image:
        # Retain the long axis for a different crop on each visit. No grey padding.
        size = tuple(16 * round(d * side / (16 * min(image.size))) for d in image.size)
        if max(size) > 7 * side:
            raise ValueError('Use the Klein dataset builder to trim extreme strips')
        rgb = image.convert('RGB').resize(size, Image.Resampling.LANCZOS)
        x = torch.from_numpy(np.array(rgb)).permute(2, 0, 1).unsqueeze(0).float() / 127.5 - 1
        mask = None
        if 'mask' in row:
            with Image.open(archive.open(row['mask'])) as m:
                if m.size != image.size:
                    raise ValueError('Mask/image size mismatch')
                mask = torch.from_numpy(np.array(m.convert('L').resize(tuple(d // 16 for d in size), Image.Resampling.BOX)))
    return x, mask


@torch.no_grad()
def features(archive, rows, side, folder, work):
    from diffusers import AutoencoderKLFlux2, Flux2KleinPipeline as Pipe
    folder.mkdir(exist_ok=True)
    text = cache_file(work, folder / 'text.pt', lambda: encode_text(rows))
    release()
    vae = None
    latents = []

    def encode(part):
        nonlocal vae
        if vae is None:
            vae = AutoencoderKLFlux2.from_pretrained(MODEL, subfolder='vae', revision=REV).eval().cuda()
            vae.tile_sample_min_size, vae.tile_latent_min_size = 512, 64
            vae.enable_tiling()
        batch = []
        for row in part:
            x, mask = pixels(archive, row, side)
            z = Pipe._patchify_latents(vae.encode(x.cuda()).latent_dist.mode())
            std = (vae.bn.running_var + vae.config.batch_norm_eps).sqrt()
            z = ((z[0] - vae.bn.running_mean[:, None, None]) / std[:, None, None]).half()
            if z.shape != (128, x.shape[-2] // 16, x.shape[-1] // 16) or not torch.isfinite(z).all():
                raise ValueError(f"Invalid latent: {row['file']}")
            batch.append((z.cpu(), mask))
        return batch

    for i in tqdm(range(0, len(rows), 32), desc='VAE shards'):
        part = rows[i:i + 32]
        latents.extend(cache_file(work, folder / f'images-{i:05}.pt', lambda: encode(part)))
    if len(latents) != len(rows):
        raise ValueError('Wrong feature count')
    return [(z, mask, text[row['caption']]) for (z, mask), row in zip(latents, rows)]


def make_model(rank, source=MODEL):
    from diffusers import BitsAndBytesConfig, Flux2Transformer2DModel
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float32)
    args = dict(subfolder='transformer', revision=REV) if source == MODEL else {}
    model = Flux2Transformer2DModel.from_pretrained(source, **args, device_map={'': 0},
                                                   quantization_config=quant, torch_dtype=torch.float32)
    return attach(model, rank)


def attach(model, rank):
    from peft import LoraConfig
    model.requires_grad_(False)
    model.add_adapter(LoraConfig(r=rank, lora_alpha=rank, target_modules=TARGETS))
    model.enable_gradient_checkpointing()
    model.train()
    params = {k: v for k, v in model.named_parameters() if v.requires_grad}
    if not params or any('lora_' not in k or v.dtype != torch.float32 for k, v in params.items()):
        raise ValueError('Expected trainable FP32 LoRA parameters only')
    if not any('single_transformer_blocks.' in k for k in params):
        raise ValueError('Missing fused single-stream adapters')
    return model


def samples(data, start, end, side):
    rng = random.Random(SEED)
    order = []
    for pos in range(end):
        if not order:
            order = rng.sample(range(len(data)), len(data))
        index = order.pop()
        if pos < start:
            continue
        z, mask, text = data[index]
        n = side // 16
        crop = random.Random(SEED + pos)
        y = crop.randrange(z.shape[-2] - n + 1)
        x = crop.randrange(z.shape[-1] - n + 1)
        box = (slice(y, y + n), slice(x, x + n))
        weight = torch.ones(n, n) if mask is None else 1 + mask[box].float() * (0.25 / 255)
        yield z[:, *box], weight / weight.mean(), text


def flow_loss(model, sample, device):
    from diffusers import Flux2KleinPipeline as Pipe
    z, weight, text = (v.unsqueeze(0).to(device, torch.float32) for v in sample)
    noise = torch.randn_like(z)
    t = torch.randn(1, device=device).sigmoid()
    # Flux scheduler: t=0 is clean, t=1 is noise. This is opposite to Z-Image.
    mixed = torch.lerp(z, noise, t)
    pred = model(hidden_states=Pipe._pack_latents(mixed), timestep=t, encoder_hidden_states=text,
                 img_ids=Pipe._prepare_latent_ids(z).to(device), txt_ids=Pipe._prepare_text_ids(text).to(device),
                 guidance=None, return_dict=False)[0]
    error = (pred.float() - Pipe._pack_latents(noise - z)).square().mean(-1)
    return (error * weight.flatten(1)).mean()


def recover(root, config):
    choices = []
    for slot in 'AB':
        path = root / f'resume-{slot}.pt'
        if not valid(path):
            continue
        state = load(path)
        if state['config'] != config:
            raise ValueError('Dataset or training recipe changed. Use a new output directory.')
        choices.append((state['seen'], slot, state))
    if not choices:
        if any(root.glob('resume-*')) or any(root.glob('klein-*.safetensors')):
            raise RuntimeError('No valid recovery slot. Restore a backup; refusing to start over.')
        return None, 'A'
    _, slot, state = max(choices)
    return state, 'B' if slot == 'A' else 'A'


def checkpoint(model, opt, config, seen, steps, root, work, slot):
    from peft import get_peft_model_state_dict
    weights = {'transformer.' + k: v.detach().cpu().contiguous() for k, v in get_peft_model_state_dict(model).items()}
    export = root / f'klein-{seen:06}.safetensors'
    tmp = work / 'adapter.safetensors'
    save_file(weights, str(tmp))
    if valid(export) and digest(export) != digest(tmp):
        export = root / f'klein-{seen:06}-{digest(tmp)[:12]}.safetensors'
    publish(tmp, export)
    state = dict(config=config, seen=seen, steps=steps, optimizer=opt.state_dict(),
                 params={k: v.detach().cpu() for k, v in model.named_parameters() if v.requires_grad})
    torch.save(state, work / 'state.pt')
    publish(work / 'state.pt', root / f'resume-{slot}.pt')
    print(f'Saved {export.name}, update {steps}, slot {slot}', flush=True)


def train(model, data, config, args, work, state, slot):
    params = {k: v for k, v in model.named_parameters() if v.requires_grad}
    device = next(iter(params.values())).device
    opt = torch.optim.AdamW(params.values(), lr=config['lr'], foreach=False)
    seen = steps = 0
    if state:
        if list(params) != list(state['params']):
            raise ValueError('Adapter parameter order changed')
        with torch.no_grad():
            for key, value in params.items():
                value.copy_(state['params'][key])
        opt.load_state_dict(state['optimizer'])
        seen, steps = state['seen'], state['steps']
    stream = samples(data, seen, args.target, config['side'])
    with tqdm(total=args.target, initial=seen, unit='img') as progress:
        while seen < args.target:
            count = min(args.batch_size, args.target - seen)
            opt.zero_grad(set_to_none=True)
            total = 0.
            for j in range(count):
                torch.manual_seed(SEED + seen + j)
                loss = flow_loss(model, next(stream), device) / count
                if not torch.isfinite(loss):
                    raise FloatingPointError(f'Nonfinite loss at image {seen+j}')
                loss.backward()
                total += loss.item()
            torch.nn.utils.clip_grad_norm_(params.values(), 1., error_if_nonfinite=True)
            opt.step()
            steps += 1
            previous, seen = seen, seen + count
            progress.update(count)
            progress.set_postfix(loss=round(total, 4), step=steps)
            if steps == 1 or seen == args.target or previous // args.interval < seen // args.interval:
                checkpoint(model, opt, config, seen, steps, args.out, work, slot)
                slot = 'B' if slot == 'A' else 'A'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--target', type=int, default=3000, help='Total images including previous sessions')
    parser.add_argument('--batch-size', type=int, default=1, help='Effective batch via gradient accumulation')
    parser.add_argument('--interval', type=int, default=100, help='Checkpoint interval in images')
    parser.add_argument('--rank', type=int, default=8)
    parser.add_argument('--lr', type=float, default=1e-4)
    parser.add_argument('--side', type=int, choices=[256, 384, 512], default=512)
    parser.add_argument('--limit', type=int, default=0, help='Random subset for a smoke test only')
    args = parser.parse_args()
    if min(args.batch_size, args.target, args.interval, args.rank) < 1 or args.limit < 0 or not 0 < args.lr < 1:
        parser.error('Invalid training settings')
    if not torch.cuda.is_available():
        parser.error('CUDA GPU required')
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        local = work / 'data.zip'
        shutil.copyfile(args.archive, local)
        recipe = dict(version=1, model=MODEL, revision=REV, dataset=digest(local), seed=SEED,
                      limit=args.limit, side=args.side, trigger=TRIGGER)
        cache_id = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()[:20]
        config = dict(**recipe, rank=args.rank, lr=args.lr, modules=TARGETS)
        state, slot = recover(args.out, config)
        seen = state['seen'] if state else 0
        print(torch.cuda.get_device_name(), f'{seen}/{args.target} images, next slot {slot}', flush=True)
        if seen >= args.target:
            print('Target already reached.')
            return
        print(math.ceil((args.target - seen) / args.batch_size), 'updates remaining')
        with ZipFile(local) as archive:
            rows = json.loads(archive.read('captions.json'))
            if not rows or not all(r.get('caption') and r.get('file') for r in rows):
                raise ValueError('Invalid dataset')
            if args.limit:
                rows = random.Random(SEED).sample(rows, args.limit)
            data = features(archive, rows, args.side, args.out / ('cache-' + cache_id), work)
        release()
        torch.manual_seed(SEED)
        model = make_model(args.rank)
        train(model, data, config, args, work, state, slot)
        print('Peak reserved GiB:', round(torch.cuda.max_memory_reserved() / 2**30, 2))


if __name__ == '__main__':
    main()
