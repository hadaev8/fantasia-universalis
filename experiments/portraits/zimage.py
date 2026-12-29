"""Package the private infantry set and a separate code-only T4 notebook."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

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


def notebook(archive, path):
    import nbformat as nb
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    source = Path(__file__).with_name('zimage_run.py').read_text(encoding='utf-8')
    setup = '''import subprocess, sys, torch
from google.colab import files
assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(), 'Use a free T4'
print(torch.cuda.get_device_name(), torch.__version__)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'diffusers==0.37.1', 'transformers==4.57.6', 'accelerate==1.12.0', 'peft==0.18.1', 'bitsandbytes==0.49.2', 'huggingface_hub>=0.34,<1'], check=True)'''
    upload = f'''import hashlib
from pathlib import Path
uploaded = files.upload()
archive = Path({archive.name!r})
assert list(uploaded) == [archive.name] and hashlib.sha256(archive.read_bytes()).hexdigest() == {digest!r}
del uploaded'''
    # Run with the freshly installed libraries, not older modules cached by the notebook kernel.
    compile(source, 'zimage_run.py', 'exec')
    launch = f'''import os
with subprocess.Popen([sys.executable, '-u', 'zimage_run.py', str(archive), {path.stem!r}],
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                      env=dict(os.environ, HF_HUB_DISABLE_PROGRESS_BARS='1')) as proc:
    for line in proc.stdout:
        print(line, end='', flush=True)
    if proc.wait():
        raise RuntimeError('Z-Image failed; see training output above')
files.download({path.with_suffix('.zip').name!r})'''
    cells = [nb.v4.new_markdown_cell('# Fantasia Universalis · Z-Image Base · private T4 trial\nOne run. Upload the prepared ZIP to the VM. No Drive mount, tokens or publishing.'),
             nb.v4.new_code_cell(setup), nb.v4.new_code_cell(upload),
             nb.v4.new_code_cell("Path('zimage_run.py').write_text(r'''" + source + "''', encoding='utf-8')"),
             nb.v4.new_code_cell(launch)]
    book = nb.v4.new_notebook(cells=cells, metadata={'accelerator': 'GPU', 'colab': {'gpuType': 'T4', 'private_outputs': True},
                                                  'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}})
    nb.validate(book)
    for cell in cells[1:]:
        compile(cell.source, cell.id, 'exec')
    with path.open('x', encoding='utf-8') as f:
        nb.write(book, f)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    archive = args.out / 'style16.zip'
    pack(args.source, archive)
    notebook(archive, args.out / (args.out.name + '.ipynb'))
