"""Masked P2 orc trial. Only paint needs Colab; pack and sheet run locally."""
import argparse
from itertools import product
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageOps

import generator

SIZE = (1024, 1536)
BASE = 'orc_m_base'
FACES = ('young', 'scar', 'elder')
COATS = ('common', 'noble')
HAIR = ('crop', 'lock')
PROMPTS = {
    'young': 'young adult, round cheeks, straight nose, thick dark brows',
    'scar': 'middle aged, weathered square face, broken nose, pale scar across one cheek, chipped tusk',
    'elder': 'elderly, deep wrinkles, hollow cheeks, white eyebrows, hooked nose',
    'common': 'closed brown wool coat, worn seams, wooden buttons, broad shoulders',
    'noble': 'wine red velvet coat, broad fur collar and heavy gold chain, broad shoulders',
    'crop': 'dense short silver curls covering the crown, fine hair strands',
    'lock': 'swept back silver hair, long silver braid down the right side over the collar',
}


def pack(art, archive):
    import numpy as np
    from cut_art import NECK, load
    from generator_masks import clothing_masks, head_masks
    bare = load(art / f'{BASE}.png')
    masks = head_masks(bare[1])
    # Paint the exposed undershirt too. Reserve the full collar search box and
    # never erode the body or move an edge after the model has painted it.
    _, bottom, left, right = NECK
    with Image.open(art / f'{BASE}.png') as src:
        shirt = np.asarray(src.getchannel('A')) > 127
    shirt[:550] = False
    shirt[:bottom, left:right] = False
    for kind in COATS:
        dressed = load(art / f'orc_m_{kind}.png')
        masks[kind] = clothing_masks(dressed, bare)['coat'] | shirt
    with ZipFile(archive, 'x') as z:
        z.write(art / f'{BASE}.png', 'pilot/base.png')
        for key, mask in masks.items():
            with z.open(f'pilot/{key}.png', 'w') as f:
                Image.fromarray(mask).convert('L').save(f, format='PNG')


def region(folder, key):
    name = 'face' if key in FACES else 'hair' if key in HAIR else key
    with Image.open(folder / f'{name}.png') as src:
        mask = src.convert('L')
    if mask.size != SIZE or mask.getextrema() != (0, 255) or any(mask.histogram()[1:255]):
        raise ValueError(f'Bad pilot mask: {name}')
    if key == 'lock':
        # Trace an extra swatch beside the ear and across both collars, not on the face.
        draw = ImageDraw.Draw(mask)
        draw.line([(661, 227), (749, 287), (762, 408), (717, 538), (710, 627), (735, 705)],
                  fill=255, width=40, joint='curve')
        draw.polygon([(715, 710), (754, 698), (747, 761)], fill=255)
        draw.line([(722, 557), (741, 616), (757, 688)], fill=255, width=3)
    return mask


def paint(pipe, folder, out):
    base = Image.open(folder / 'base.png').convert('RGBA')
    if base.size != SIZE:
        raise ValueError('Wrong pilot size')
    context = Image.new('RGB', SIZE, (55, 60, 65))
    context.paste(base, mask=base.getchannel('A'))
    for seed, (key, detail) in enumerate(PROMPTS.items(), 2400):
        mask = region(folder, key)
        box = (256, 64, 768, 576) if key in FACES else (0, 0, 1024, 1536) if key in COATS else (128, 0, 896, 768)
        size = (512, 768) if key in COATS else (512, 512)
        prompt = f'{generator.TRIGGER}, {detail}, frontal portrait, adult olive green orc, soft upper left light'
        if key in FACES:
            prompt += ', low brow, two small ivory tusks, closed mouth, no beard'
        result = generator.render(pipe, prompt, seed, width=size[0], height=size[1], strength=0.75,
                                  image=context.crop(box).resize(size, Image.Resampling.LANCZOS),
                                  mask_image=mask.crop(box).resize(size, Image.Resampling.NEAREST))
        result.save(out / f'{key}-raw.png')
        layer = Image.new('RGBA', SIZE)
        pixels = result.resize(mask.crop(box).size, Image.Resampling.LANCZOS)
        if key in HAIR:
            pixels = ImageOps.grayscale(pixels).convert('RGB')
        layer.paste(pixels, box)
        layer.putalpha(mask)
        edit = Image.composite(layer, base, mask)
        if key in FACES:
            edit.putalpha(base.getchannel('A'))
        edit.save(out / f'{key}-edit.png')
        (edit if key in FACES else layer).save(out / f'{key}.png')


def layers(folder):
    images = {}
    for key in PROMPTS:
        with Image.open(folder / f'{key}.png') as src:
            if src.mode != 'RGBA' or src.size != SIZE or src.getextrema()[3][0] or src.getextrema()[3][1] < 128:
                raise ValueError(f'{key}: expected transparent RGBA at {SIZE}')
            images[key] = src.copy()
    return images


def sheet(folder, out):
    images = layers(folder)
    grid = Image.new('RGB', (4 * 320, 3 * 480), (66, 60, 49))
    icons = Image.new('RGB', (3 * 70, 84), (66, 60, 49))
    for i, face in enumerate(FACES):
        head = images[face].crop((262, 0, 762, 600)).resize((70, 84), Image.Resampling.LANCZOS)
        icons.paste(head, (70 * i, 0), head)
    for i, (face, coat, hair) in enumerate(product(FACES, COATS, HAIR)):
        card = Image.alpha_composite(Image.alpha_composite(images[face], images[coat]), images[hair])
        card = card.resize((320, 480), Image.Resampling.LANCZOS)
        grid.paste(card, (320 * (i % 4), 480 * (i // 4)), card)
    grid.save(out / 'combinations.png')
    icons.save(out / 'faces.png')


def probe(folder, table):
    """Preflight before replacing the installed probe. Never call the pilot cutter."""
    import numpy as np
    from cut_art import skin_mask
    from portrait_table import pilot
    race = 'orc'
    table = pilot(table, {r for kit in table['kits'].values() for r in kit['heads'] if r != race}
                  | set(table['whole']))
    kit = table['kits']['standard']
    head = kit['heads'][race]
    kit['bare'] = FACES[0]
    head['faces'] = list(FACES)
    kit['coats'] = {kind: [kind] for kind in COATS}
    images = layers(folder)
    small = {key: im.resize((512, 768), Image.Resampling.LANCZOS) for key, im in images.items()}
    faces = []
    for key in FACES:
        pixels = np.asarray(images[key], dtype=np.float32) / 255
        faces.append((small[key], skin_mask(pixels[..., :3], pixels[..., 3], head)))
    return table, ({race: faces}, {kind: [small[kind]] for kind in COATS}), [small[k] for k in HAIR]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['pack', 'paint', 'sheet'])
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--weights', type=Path, default=Path('weights'))
    args = parser.parse_args()
    if args.action == 'pack':
        pack(args.source, args.output)
    else:
        args.output.mkdir()
        if args.action == 'paint':
            paint(generator.pipeline(args.weights, masked=True), args.source, args.output)
        else:
            sheet(args.source, args.output)
