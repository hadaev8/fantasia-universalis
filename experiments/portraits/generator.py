"""Private P2 style set and Colab runs. Only prepare needs to run locally."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

from PIL import Image, ImageOps

MODEL = 'stable-diffusion-v1-5/stable-diffusion-v1-5'
TRIGGER = 'fupaint'
SUBJECTS = {
    'orc': 'adult male orc, olive green skin, low brow, wide jaw, two short ivory tusks, linen shirt',
    'human': 'adult human man, warm umber skin, round ears, linen shirt',
    'slime': 'living translucent teal jelly creature, two dark eyes, small mouth, dripping cheek',
}


def prepare(folder, archive):
    """Accept only explicitly listed, privately cleared square crops. No original metadata in the zip."""
    with (folder / 'sources.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not 15 <= len(rows) <= 40:
        raise ValueError('Expected 15–40 individually captioned sources')
    images, metadata, seen = [], [], set()
    for i, row in enumerate(rows):
        name = row['file']
        path = folder / name
        caption = row['caption'].strip()
        if (not name or path.name != name or path.resolve().parent != folder.resolve()
                or not row['source'].strip() or row['cleared'] != 'yes'
                or not caption or TRIGGER in caption.lower()):
            raise ValueError(f'Check file, provenance, clearance and caption on row {i + 2}')
        with Image.open(path) as src:
            if src.width != src.height or src.width < 1024:
                raise ValueError(f'{name}: provide a square crop at least 1024 wide')
            image = ImageOps.exif_transpose(src).convert('RGB').resize((512, 512), Image.Resampling.LANCZOS)
        digest = hashlib.sha256(image.tobytes()).digest()
        if digest in seen:
            raise ValueError(f'{name}: duplicate training pixels')
        seen.add(digest)
        image.info.clear()
        images.append(image)
        metadata.append({'file_name': f'{i:02}.png', 'text': f'{TRIGGER}, {caption}'})
    with ZipFile(archive, 'x') as z:
        for image, item in zip(images, metadata):
            with z.open('style/' + item['file_name'], 'w') as out:
                image.save(out, format='PNG')
        z.writestr('style/metadata.jsonl', ''.join(json.dumps(item) + '\n' for item in metadata))


def train(trainer, source, out, steps):
    # Run the upstream example in this process to measure its allocator peak.
    sys.argv = [str(trainer), '--pretrained_model_name_or_path', MODEL, '--train_data_dir', str(source),
                '--output_dir', str(out), '--resolution=512', '--center_crop', '--train_batch_size=1',
                '--gradient_checkpointing', '--mixed_precision=fp16', '--rank=4', '--learning_rate=1e-4',
                '--lr_scheduler=constant', '--lr_warmup_steps=0', '--seed=1337', '--checkpointing_steps=100',
                '--checkpoints_total_limit=2', '--max_train_steps', str(steps)]
    runpy.run_path(str(trainer), run_name='__main__')


def pipeline(weights, masked=False):
    import torch
    from diffusers import StableDiffusionInpaintPipeline, StableDiffusionPipeline
    cls = StableDiffusionInpaintPipeline if masked else StableDiffusionPipeline
    pipe = cls.from_pretrained(MODEL, torch_dtype=torch.float16, use_safetensors=True)
    pipe.load_lora_weights(str(weights), weight_name='pytorch_lora_weights.safetensors')
    return pipe.to('cuda')


def render(pipe, prompt, seed, **kwargs):
    import torch
    result = pipe(prompt, generator=torch.Generator(device='cuda').manual_seed(seed),
                  num_inference_steps=35, guidance_scale=7.5, **kwargs)
    if result.nsfw_content_detected and any(result.nsfw_content_detected):
        raise ValueError('Filtered image; discard this run')
    return result.images[0]


def compare(pipe, out):
    sheet = Image.new('RGB', (1536, 1024))
    for col, (name, subject) in enumerate(SUBJECTS.items()):
        prompt = f'frontal waist-up portrait of {subject}, neutral expression, plain background, soft upper left light'
        for row, prefix in enumerate((TRIGGER + ', ', '')):
            image = render(pipe, prefix + prompt, 1337 + col, width=512, height=512)
            image.save(out / f'{name}-{row}.png')
            sheet.paste(image, (512 * col, 512 * row))
    sheet.save(out / 'comparison.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'train', 'compare'])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--trainer', type=Path, default=Path('train_text_to_image_lora.py'))
    parser.add_argument('--steps', type=int, default=500)
    args = parser.parse_args()
    if args.action == 'prepare':
        return prepare(args.source, args.output)
    import torch
    if not torch.cuda.is_available():
        parser.error('Select a GPU runtime')
    args.output.mkdir()
    print(torch.cuda.get_device_properties(0))
    if args.action == 'train':
        train(args.trainer, args.source, args.output, args.steps)
    else:
        compare(pipeline(args.source), args.output)
    print('Peak reserved GiB:', torch.cuda.max_memory_reserved() / 2**30)


if __name__ == '__main__':
    main()
