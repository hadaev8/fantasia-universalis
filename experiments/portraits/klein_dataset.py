"""Build a private, uncropped Klein source archive from a clean audit and composed scenes."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops


def caption(source):
    """Broad content only: a random square may not contain the named subject."""
    category = source.split('/')[1]
    if category == 'events':
        return 'people in historical clothing'
    if category == 'cities':
        return 'a rural landscape' if '_rural_' in source else 'a historic settlement'
    if category == 'units':
        return 'a naval scene' if 'navy' in source else 'a military scene'
    return {'army': 'a military scene', 'battlefield': 'a battlefield',
            'expeditions': 'a journey', 'location': 'a waterscape',
            'icons': 'trade goods', 'trade_market': 'trade goods',
            'work_of_art_and_holy_sites': 'a historic site',
            'disaster': 'a historical crisis'}.get(category, 'a historical scene')


def prepare(path, mask):
    with Image.open(path) as src:
        image = src.convert('RGBA')
    box = image.getbbox()
    if not box:
        raise ValueError(f'Empty artwork: {path}')
    # Trim only extreme strips. A full-width 2654 x 440 city stays untouched.
    left, top, right, bottom = box
    w, h = right - left, bottom - top
    dw, dh = max(0, w - 7 * h), max(0, h - 7 * w)
    box = left + dw // 2, top + dh // 2, right - (dw + 1) // 2, bottom - (dh + 1) // 2
    art = image.crop(box)
    canvas = Image.new('RGB', art.size, (104, 99, 92))
    canvas.paste(art, mask=art.getchannel('A'))
    scale = min(1, math.sqrt(2_000_000 / (art.width * art.height)))
    size = tuple(int(d * scale) for d in art.size)
    data = io.BytesIO()
    canvas.resize(size, Image.Resampling.LANCZOS).save(data, 'JPEG', quality=97, subsampling=0)
    emphasis = None
    if mask.is_file():
        with Image.open(mask) as src:
            r, g, b = src.convert('RGB').resize(image.size).crop(box).split()
        weight = ImageChops.lighter(ImageChops.lighter(r, g), b).resize(size, Image.Resampling.BOX)
        buf = io.BytesIO()
        weight.save(buf, 'PNG')
        emphasis = buf.getvalue()
    return data.getvalue(), emphasis


def build(source, audit, scenes, dest):
    with audit.open(encoding='utf-8', newline='') as stream:
        accepted = [row['source'] for row in csv.DictReader(stream) if row['decision'] == 'keep']
    dest.parent.mkdir(parents=True, exist_ok=True)
    rows = {}
    with ZipFile(scenes) as native, ZipFile(dest, 'x') as output:
        def add(name, jpg, mask=None):
            digest = hashlib.sha256(jpg).digest()
            if digest not in rows:
                file = f'{len(rows):04}.jpg'
                rows[digest] = dict(file=file, source=name, caption=caption(name))
                with output.open(file, 'w') as stream:
                    stream.write(jpg)
            row = rows[digest]
            if mask is not None:
                # Some named units share both the painting and its mask. Do not oversample them.
                if 'mask' not in row:
                    row.update(mask=row['file'][:-4] + '.png', mask_sources=[])
                    with output.open(row['mask'], 'w') as stream:
                        stream.write(mask)
                elif masks[digest] != hashlib.sha256(mask).digest():
                    raise ValueError(f'Conflicting duplicate masks: {name}')
                masks[digest] = hashlib.sha256(mask).digest()
                row['mask_sources'].append((Path(name).parent / 'masks' / Path(name).name).as_posix())

        masks = {}
        used = set()
        for scene in json.loads(native.read('captions.json')):
            used.update(layer['source'] for layer in scene['layers'])
            add('scenes/' + scene['file'], native.read(scene['file']))
        for rel in accepted:
            if rel in used or '/event/characters/' in rel or rel.endswith('/north_german_soldiers_interior.dds'):
                continue
            path = (source / rel).resolve()
            if not path.is_relative_to(source.resolve()):
                raise ValueError(f'Invalid source: {rel}')
            add(rel, *prepare(path, path.parent / 'masks' / path.name))
        if not rows:
            raise ValueError('No training images')
        with output.open('captions.json', 'w') as stream:
            stream.write(json.dumps(list(rows.values()), indent=2).encode())
    print(len(rows), 'images,', len(masks), 'unique masks from',
          sum(len(row.get('mask_sources', [])) for row in rows.values()), 'mask sources')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('source', 'audit', 'scenes', 'dest'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.source, args.audit, args.scenes, args.dest)
