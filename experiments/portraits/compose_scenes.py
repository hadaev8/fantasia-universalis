"""Assemble native-size private paintings, before any training crop or VAE encoding."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image


META = re.compile(r'(.+)_metadata_os(\d+)x(\d+)_d(\d+)x(\d+)(?:_t)?')
CLIMATES = {
    'ashanti': 'tropical', 'asian': 'subtropical', 'aztec': 'subtropical',
    'deccan': 'tropical', 'iroquois': 'continental', 'north_german': 'continental',
    'syrian': 'arid', 'byzantium': 'mediterranean', 'castile': 'mediterranean',
    'morocco': 'arid', 'taureg': 'arid',
}


def index(source):
    layers = {}
    for path in sorted(source.rglob('*')):
        if path.suffix.lower() not in ('.dds', '.png'):
            continue
        rel = path.relative_to(source)
        if len(rel.parts) < 4 or rel.parts[1] not in ('event', 'location'):
            continue
        kind = rel.parts[2]
        match = META.fullmatch(path.stem)
        if not match:
            if kind == 'backgrounds':
                layers[path.stem.replace('byz_burgher_', 'byz_burghers_')] = (rel, (0, 0))
            continue
        name = match[1]
        if (match[2], match[3]) not in [('2654', '440'), ('1080', '440')] or name == 'placeholder':
            continue
        if rel.parts[1] == 'event' and kind != 'characters':
            continue
        # The uncompressed Taureg layers match the declared canvas better than the DDS copies.
        if name not in layers or path.suffix.lower() == '.png':
            layers[name] = (rel, (int(match[4]), int(match[5])))
    return layers


def events(layers):
    for name, (path, _) in sorted(layers.items()):
        if path.parts[1:3] != ('event', 'characters'):
            continue
        group = re.sub('_(regular|happy|angry|armed)$', '', name)
        # Related backdrops for groups with no dedicated background in the art set.
        group = {'byz_romans': 'byz_soldiers', 'sephardi': 'cas_burghers',
                 'north_german_sailors': 'north_german_soldiers',
                 'iroquois_clergy': 'iroquois_nobles'}.get(group, group)
        group = re.sub('_slaves$', '_peasants', group)
        rooms = ['exterior', 'interior']
        # The north German soldiers' interior is itself a transparent overlay.
        if name.endswith(('_happy', '_regular')) and group != 'north_german_soldiers':
            rooms.reverse()
        bg = next((group + '_' + room for room in rooms if group + '_' + room in layers), None)
        if not bg:
            raise ValueError(f'No matching background: {name}')
        yield 'events/' + name, [bg, name]


def cities(layers):
    for culture, climate in CLIMATES.items():
        for kind in ('city', 'town', 'rural'):
            stem = f'{culture}_{kind}'
            near = 'north_german_rural11' if stem == 'north_german_rural' else stem + '1'
            if near not in layers:
                continue
            houses = [key for key in (stem + '2', near) if key in layers]
            terrain = ['grassland', 'woods', 'sparse', 'desert' if climate == 'arid' else 'forest']
            for land, relief in zip(terrain, ['hills', 'flatlands', 'mountains', 'plateau']):
                ground = f'{climate}_{land}_ground'
                yield f'cities/{stem}_{climate}_{land}_{relief}', [
                    'sky_regular', relief, ground + '3', *houses, ground + '1']


def compose(source, layers, keys, event):
    size = (1080 if event else 2654, 440)
    canvas = Image.new('RGBA', size)
    recipe = []
    for i, key in enumerate(keys):
        path, (x, y) = layers[key]
        with Image.open(source / path) as src:
            layer = src.convert('RGBA')
        box = layer.getchannel('A').point(lambda a: 255 if a > 32 else 0).getbbox()
        if not box or (i == 0 and layer.size != size):
            raise ValueError(f'Empty layer or wrong background size: {path}')
        if event and i == 1:
            # These are cut-off groups, not full figures. Hide the hard lower seam.
            y = size[1] - box[3] + 3
        if not event and '_ground' in key:
            # Some terrain exports end a few pixels short, exposing sky below the grass.
            y = max(y, size[1] - layer.height + 1)
            if key.endswith('_ground1') and y < 120:
                # The detached tree strip above the foreground has a clipped skyline.
                layer.paste((0, 0, 0, 0), (0, 0, layer.width, 145 - y))
        canvas.alpha_composite(layer, (x, y))
        recipe.append(dict(source=path.as_posix(), x=x, y=y))
    if canvas.getchannel('A').getextrema() != (255, 255):
        raise ValueError(f'Uncovered pixels: {keys}')
    return canvas.convert('RGB'), recipe


def build(source, dest):
    layers = index(source)
    plans = [*events(layers), *cities(layers)]
    if not plans:
        raise ValueError('No scenes found')
    rows, seen = [], set()
    with ZipFile(dest, 'x') as archive:
        for name, keys in plans:
            image, recipe = compose(source, layers, keys, name.startswith('events/'))
            digest = hashlib.sha256(image.tobytes()).digest()
            if digest in seen:
                continue
            seen.add(digest)
            file = name + '.jpg'
            with archive.open(file, 'w') as stream:
                image.save(stream, 'JPEG', quality=97, subsampling=0)
            rows.append(dict(file=file, caption=name.replace('/', ', ').replace('_', ' '),
                             width=image.width, height=image.height, layers=recipe))
        archive.writestr('captions.json', json.dumps(rows, indent=2))
    print(len(rows), 'scenes;', len(plans) - len(rows), 'duplicates skipped')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    args.dest.parent.mkdir(parents=True, exist_ok=True)
    build(args.source, args.dest)
