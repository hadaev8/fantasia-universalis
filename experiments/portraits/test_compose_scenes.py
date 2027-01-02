import json
from zipfile import ZipFile

import pytest
from PIL import Image

import compose_scenes as scenes


def test_event_alignment_and_archive(tmp_path):
    root = tmp_path / 'art'
    event = root / 'base/event'
    (event / 'backgrounds').mkdir(parents=True)
    (event / 'characters').mkdir()
    Image.new('RGB', (1080, 440), 'blue').save(event / 'backgrounds/byz_burgher_interior.png')
    group = Image.new('RGBA', (50, 60))
    group.paste('red', (0, 5, 50, 40))
    group.save(event / 'characters/byz_burghers_regular_metadata_os1080x440_d125x300.png')
    group.save(event / 'characters/placeholder_metadata_os1080x440_d125x300.png')
    layers = scenes.index(root)
    [(name, keys)] = scenes.events(layers)
    assert name == 'events/byz_burghers_regular'
    im, recipe = scenes.compose(root, layers, keys, True)
    assert im.getpixel((125, 439)) == (255, 0, 0)
    assert im.getpixel((124, 439)) == (0, 0, 255)
    assert recipe[1]['y'] == 403
    archive = tmp_path / 'native.zip'
    scenes.build(root, archive)
    with ZipFile(archive) as z:
        [row] = json.loads(z.read('captions.json'))
        assert row['layers'] == recipe and row['file'] == name + '.jpg'
        assert Image.open(z.open(row['file'])).size == (1080, 440)
    with pytest.raises(FileExistsError):
        scenes.build(root, archive)
    del layers[keys[0]]
    with pytest.raises(ValueError, match='background'):
        list(scenes.events(layers))


def test_city_variants_and_order(tmp_path):
    root = tmp_path / 'base/location/settlement1'
    root.mkdir(parents=True)
    for height in [134, 440]:
        (root / f'asian_city1_metadata_os2654x{height}_d0x132.dds').touch()
    (root / 'asian_city2_metadata_os2654x440_d0x44.dds').touch()
    layers = scenes.index(tmp_path)
    assert layers['asian_city1'][1] == (0, 132)
    assert 'x440_' in layers['asian_city1'][0].name
    plans = dict(scenes.cities(layers))
    assert len(plans) == 4
    assert plans['cities/asian_city_subtropical_woods_flatlands'] == [
        'sky_regular', 'flatlands', 'subtropical_woods_ground3', 'asian_city2',
        'asian_city1', 'subtropical_woods_ground1']
