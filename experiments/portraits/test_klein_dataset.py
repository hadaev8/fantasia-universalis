import csv
import io
import json
from zipfile import ZipFile

from PIL import Image
import pytest

import klein_dataset


def test_native_training_set(tmp_path):
    source = tmp_path / 'art'
    units = source / 'base/units'
    (units / 'masks').mkdir(parents=True)
    image = Image.new('RGBA', (240, 140))
    image.paste('brown', (40, 20, 200, 120))
    mask = Image.new('RGB', image.size)
    mask.paste('blue', (40, 20, 120, 120))
    for name in ['a.png', 'b.png', 'c.png']:
        image.save(units / name)
        if name != 'a.png':
            mask.save(units / 'masks' / name)

    audit = tmp_path / 'clean.csv'
    with audit.open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['source', 'decision'])
        writer.writerow(['base/icons/government_reforms/excluded.dds', 'government reform'])
        writer.writerow(['base/event/backgrounds/used.dds', 'keep'])
        writer.writerow(['base/event/characters/unused.dds', 'keep'])
        for name in ['a.png', 'b.png', 'c.png']:
            writer.writerow(['base/units/' + name, 'keep'])

    scenes = tmp_path / 'scenes.zip'
    paintings = {}
    with ZipFile(scenes, 'x') as z:
        rows = []
        for file, width in [('cities/example.jpg', 2654), ('events/example.jpg', 1080)]:
            buf = io.BytesIO()
            Image.new('RGB', (width, 440), 'teal').save(buf, 'JPEG')
            paintings[file] = buf.getvalue()
            z.writestr(file, paintings[file])
            rows.append(dict(file=file, layers=[dict(source='base/event/backgrounds/used.dds')]))
        z.writestr('captions.json', json.dumps(rows))

    dest = tmp_path / 'new/klein.zip'
    klein_dataset.build(source, audit, scenes, dest)
    with ZipFile(dest) as z:
        rows = json.loads(z.read('captions.json'))
        assert len(rows) == 3 and len(z.namelist()) == 5
        assert all(r['caption'] and 'fupaint' not in r['caption'] for r in rows)
        for row in rows[:2]:
            assert z.read(row['file']) == paintings[row['source'].removeprefix('scenes/')]
        unit = rows[-1]
        assert len(unit['mask_sources']) == 2
        with Image.open(z.open(unit['mask'])) as weight, Image.open(z.open(unit['file'])) as photo:
            assert weight.size == photo.size == (160, 100)
            assert weight.mode == 'L' and weight.getpixel((79, 50)) == 255 and weight.getpixel((80, 50)) == 0
    with pytest.raises(FileExistsError):
        klein_dataset.build(source, audit, scenes, dest)


@pytest.mark.parametrize('size', [(2000, 200), (200, 2000), (2200, 1600)])
def test_limit_outliers(tmp_path, size):
    path = tmp_path / 'large.png'
    Image.new('RGB', size, 'red').save(path)
    data, mask = klein_dataset.prepare(path, tmp_path / 'absent.png')
    assert mask is None
    with Image.open(io.BytesIO(data)) as image:
        assert max(image.size) <= 7 * min(image.size)
        assert image.width * image.height <= 2_000_000
