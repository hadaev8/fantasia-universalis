"""Prepare a private training ZIP for train.ipynb. Never overwrite an existing archive."""
import argparse
import csv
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


def exclusion(rel, width, height):
    category = '/'.join(rel.parts[1:-1]) + '/'
    if category.startswith('icons/government_reforms/'):
        return 'government reform'
    if 'placeholder' in rel.parts or rel.stem.startswith(('empty', 'placeholder', 'battlefield_empty')):
        return 'placeholder'
    if category.startswith(('bureaucracy/', 'cabinet/', 'player_profiling/', 'government/character_panel/',
                            'government/throne_room_test/', 'assets/location_view/test/', 'event/vfx/',
                            'event/frontobjects/', 'geopolitics/')) or '_diagram_' in rel.stem:
        return 'interface or overlay'
    if category.startswith('location/') and not category.startswith('location/sea/'):
        return 'location layer'
    # Measured before scaling; allow modest upscaling of painted 540 x 220 scenes.
    if min(width, height) < 160 or width * height < 100_000:
        return 'low resolution'
    return ''


def pack_all(source, dest, *, clean=False):
    paths = sorted(p for p in source.rglob('*') if p.is_file() and p.suffix.lower() in {'.dds', '.png'})
    masks = {p.parent.parent / p.name: p for p in paths if p.parent.name == 'masks'}
    if not paths or masks.keys() - set(paths):
        raise ValueError('Empty source or unpaired unit mask')
    rows, audit = [], []
    report = dest.with_suffix('.csv')
    if clean and report.exists():
        raise FileExistsError(report)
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
            box = image.getbbox()
            if clean:
                w, h = (box[2] - box[0], box[3] - box[1]) if box else (0, 0)
                reason = exclusion(rel, w, h)
                if not reason and all(lo == hi for lo, hi in image.getextrema()):
                    reason = 'blank'
                audit.append((row['source'], *image.size, w, h, reason or 'keep'))
                if reason:
                    continue
            box = box or (0, 0, *image.size)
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
    if clean:
        with report.open('x', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(('source', 'width', 'height', 'crop_width', 'crop_height', 'decision'))
            writer.writerows(audit)
    print(len(rows), 'images and', sum('mask' in r for r in rows), 'paired masks')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path, help='Output folder for the private archive')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--pilot', action='store_true', help='Use the 16 selected infantry crops')
    mode.add_argument('--clean', action='store_true', help='Filter UI and small artwork; write a CSV audit')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    archive = args.out / ('style16.zip' if args.pilot else 'style-all.zip')
    if args.pilot:
        pack(args.source, archive)
    else:
        pack_all(args.source, archive, clean=args.clean)
    print('Created', archive)
