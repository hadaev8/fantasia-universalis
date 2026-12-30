"""Package a private pilot or the full artwork collection and a separate T4 notebook."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageOps

# Filename suffix, centre x, content. One sitter per 2000 x 840 painting.
CROPS = [
    ('crossbow_tag_east_asian', 440, 'a helmeted soldier aiming a crossbow, brown leather armour'),
    ('crossbow_tag_middle_east', 430, 'a soldier wearing a pale turban aiming a crossbow'),
    ('east_asian', 1020, 'a bearded man wearing a conical helmet and black scale armour'),
    ('heavy_tag_north_american', 1060, 'a warrior in dark padded armour and an animal headdress'),
    ('heavy_tag_south_american', 1060, 'a warrior in a dark tunic with gold trim and a tall headdress'),
    ('indian', 870, 'a bearded swordsman in a pointed steel helmet and chain mail, archer behind'),
    ('light_tag', 1000, 'a bearded peasant in a hood carrying a pitchfork'),
    ('light_tag_african', 1050, 'a man with a dark cap and cloak carrying a spear'),
    ('light_tag_east_asian', 1050, 'a man with a topknot and moustache wearing a dark robe'),
    ('light_tag_indian', 1040, 'a moustached warrior wearing a head wrap and carrying a spear'),
    ('light_tag_middle_east', 1040, 'a warrior with a dark face covering and a polearm'),
    ('light_tag_south_american', 1060, 'a warrior in a striped dark woven tunic carrying an axe'),
    ('middle_east', 1040, 'a bearded man wearing a white turban and brown armour'),
    ('musket_tag', 1010, 'a helmeted musketeer carrying a long firearm on his shoulder'),
    ('north_american', 1040, 'a warrior with red face paint and a feather headdress'),
    ('south_american', 1050, 'a young man in a pale quilted tunic with a round wooden shield'),
]


def pack(source, dest):
    rows = []
    with ZipFile(dest, 'x') as z:
        for i, (suffix, cx, caption) in enumerate(CROPS):
            stem = 'army_infantry_' + suffix + ('' if suffix.endswith('tag') else '_gfx')
            with Image.open(source / 'base' / 'units' / (stem + '.dds')) as im:
                if im.size != (2000, 840):
                    raise ValueError(f'Unexpected source size for {stem}')
                crop = im.convert('RGB').crop((cx-420, 0, cx+420, 840)).resize((512, 512), Image.Resampling.LANCZOS)
            key = f'{i:02}.jpg'
            with z.open(key, 'w') as f:
                crop.save(f, 'JPEG', quality=96, subsampling=0)
            rows.append(dict(file=key, caption=caption))
        z.writestr('captions.json', json.dumps(rows))


def pack_all(source, dest):
    paths = sorted(p for p in source.rglob('*') if p.is_file() and p.suffix.lower() in {'.dds', '.png'})
    masks = {p.parent.parent / p.name: p for p in paths if p.parent.name == 'masks'}
    if not paths or masks.keys() - set(paths):
        raise ValueError('Empty source or unpaired unit mask')
    rows = []
    with ZipFile(dest, 'x') as z:
        for path in paths:
            if path.parent.name == 'masks':
                continue
            rel = path.relative_to(source)
            stem = re.split('_metadata_', path.stem)[0]
            tags = [*rel.parts[1:-1], stem]
            caption = ', '.join(dict.fromkeys(t.replace('_', ' ').strip() for t in tags))
            key = f'{len(rows):04}'
            row = dict(file=key + '.jpg', source=rel.as_posix(), caption=caption)
            with Image.open(path) as src:
                image = src.convert('RGBA')
            # Preserve panoramas, remove transparent margins, cap tokens at the pilot's 512².
            box = image.getbbox() or (0, 0, *image.size)
            art = image.crop(box)
            ratio = max(0.125, min(8, art.width / art.height))
            w = max(1, round(32 * math.sqrt(ratio)))
            size = 16 * w, 16 * (1024 // w)
            canvas = Image.new('RGB', art.size, (104, 99, 92))
            canvas.paste(art, mask=art.getchannel('A'))
            with z.open(row['file'], 'w') as f:
                ImageOps.pad(canvas, size, color=(104, 99, 92)).save(f, 'JPEG', quality=96, subsampling=0)
            if path in masks:
                with Image.open(masks[path]) as mask:
                    # Some masks are constant 1x1 swatches; others use slightly different exports.
                    r, g, b = mask.convert('RGB').resize(image.size).crop(box).split()
                emphasis = ImageChops.lighter(r, ImageChops.lighter(g, b))
                row.update(mask=key + '.png', mask_source=masks[path].relative_to(source).as_posix())
                with z.open(row['mask'], 'w') as f:
                    ImageOps.pad(emphasis, size, color=0).resize((size[0]//8, size[1]//8), Image.Resampling.BOX).save(f, 'PNG')
            rows.append(row)
        z.writestr('captions.json', json.dumps(rows))
    print(len(rows), 'images and', len(masks), 'paired masks')


T4_SETUP = '''# Check Colab first. Install only missing libraries, before any model imports.
import torch
from google.colab import files
assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(), 'Use a free T4'
print(torch.cuda.get_device_name(), torch.__version__)
'''

DEPENDENCIES = '''from importlib import invalidate_caches, metadata
import sys

packages = ('diffusers', 'transformers', 'accelerate', 'peft', 'bitsandbytes', 'huggingface_hub', 'safetensors')
missing = []
for package in packages:
    try:
        print(package, metadata.version(package))
    except metadata.PackageNotFoundError:
        missing.append(package)
if missing:
    print('Installing:', *missing)
    get_ipython().run_line_magic('pip', 'install -q ' + ' '.join(missing))
    invalidate_caches()
for package in packages:
    installed = metadata.version(package)
    loaded = getattr(sys.modules.get(package), '__version__', installed)
    if loaded != installed:
        raise RuntimeError(f'{package}: loaded {loaded}, installed {installed}. Restart the runtime before continuing.')

# Fail before downloading weights if Colab lacks a required API.
import bitsandbytes
from diffusers import AutoencoderKL, BitsAndBytesConfig, FlowMatchEulerDiscreteScheduler, ZImageTransformer2DModel
from transformers import AutoTokenizer, Qwen3Model
from peft import LoraConfig, get_peft_model_state_dict, set_peft_model_state_dict
from safetensors.torch import load_file, save_file
print('Z-Image imports OK; bitsandbytes', metadata.version('bitsandbytes'))'''

T4_SETUP += DEPENDENCIES


def trainer_cell(source, storage_source):
    # Run 06 identifies its trainer by the exact two original UTF-8 files.
    # Keep the CLI source unchanged and bind its helpers directly in the kernel.
    fingerprint = ''.join(hashlib.sha256(s.encode()).hexdigest() for s in (source, storage_source))
    body = source.split("\nif __name__ == '__main__':")[0]
    before, marker, tail = body.partition('        import zimage_drive as storage\n')
    if not marker or '    out = Path(name)' not in tail:
        raise ValueError('Review the trainer identity calculation before exporting')
    body = before + f'''        # Fingerprints of the trainer and recovery helpers used by Run 06.
        trainer_hashes = {fingerprint!r}
        identity = hashlib.sha256((dataset + trainer_hashes).encode()).hexdigest()
''' + tail[tail.index('    out = Path(name)'):]
    return body.replace('storage.restore(', 'restore(').replace('storage.checkpoint(', 'checkpoint(').rstrip()


def notebook(archive, path, *, drive=False):
    import nbformat as nb
    from zimage_drive import drive_cells, storage_source
    with archive.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    source = Path(__file__).with_name('zimage_run.py').read_text(encoding='utf-8')
    setup = T4_SETUP
    upload = f'''import hashlib
from pathlib import Path
uploaded = files.upload()
archive = Path({archive.name!r})
assert list(uploaded) == [archive.name] and hashlib.sha256(archive.read_bytes()).hexdigest() == {digest!r}
del uploaded'''
    trainer = trainer_cell(source, storage_source())
    launch = f'run(archive, {path.stem!r})\nfiles.download({path.with_suffix(".zip").name!r})'
    cells = [nb.v4.new_markdown_cell('# Fantasia Universalis · Z-Image Base · private T4 trial\nOne run. Upload the prepared ZIP to the VM. No Drive mount, tokens or publishing.'),
             nb.v4.new_code_cell(setup), nb.v4.new_code_cell(upload),
             nb.v4.new_code_cell(trainer),
             nb.v4.new_code_cell(launch)]
    if drive:
        cells = drive_cells(nb, setup, trainer, digest, path.stem)
    write_notebook(path, cells)


def write_notebook(path, cells):
    import nbformat as nb
    book = nb.v4.new_notebook(cells=cells, metadata={'accelerator': 'GPU', 'colab': {'name': path.name, 'gpuType': 'T4', 'private_outputs': True},
                                                  'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}})
    nb.validate(book)
    for cell in cells[1:]:
        # A leading Colab shell command is not Python syntax.
        source = cell.source.partition('\n')[2] if cell.source.startswith('!pip install ') else cell.source
        compile(source, cell.id, 'exec')
    with path.open('x', encoding='utf-8') as f:
        nb.write(book, f)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--drive', action='store_true', help='All artwork, Drive checkpoints')
    args = parser.parse_args()
    args.out.mkdir()
    archive = args.out / ('style-all.zip' if args.drive else 'style16.zip')
    (pack_all if args.drive else pack)(args.source, archive)
    notebook(archive, args.out / (args.out.name + '.ipynb'), drive=args.drive)
