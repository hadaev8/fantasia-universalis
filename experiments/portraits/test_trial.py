import os
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw
import pytest

import build_probe
import trial


def test_trial(tmp_path, monkeypatch):
    pilot = tmp_path / 'pilot'
    if 'PORTRAIT_ART' in os.environ:
        trial.pack(Path(os.environ['PORTRAIT_ART']), tmp_path / 'pilot.zip')
        with ZipFile(tmp_path / 'pilot.zip') as z:
            z.extractall(tmp_path)
    else:
        pilot.mkdir()
        base = Image.new('RGBA', trial.SIZE)
        ImageDraw.Draw(base).rectangle((350, 120, 670, 1535), (60, 90, 40, 254))
        base.save(pilot / 'base.png')
        for name, box in [('face', (400, 190, 620, 510)), ('hair', (360, 90, 670, 180)),
                          ('common', (250, 590, 800, 1535)), ('noble', (210, 560, 850, 1535))]:
            mask = Image.new('L', trial.SIZE)
            ImageDraw.Draw(mask).rectangle(box, 255)
            mask.save(pilot / f'{name}.png')

    def fake(pipe, prompt, seed, image, mask_image, **kwargs):
        assert mask_image.size == image.size and mask_image.getbbox()
        return Image.new('RGB', image.size, (seed - 2300, 50, 20))

    monkeypatch.setattr(trial.generator, 'render', fake)
    trial.paint(None, pilot, tmp_path)
    base = np.asarray(Image.open(pilot / 'base.png'))
    images = trial.layers(tmp_path)
    for name, layer in images.items():
        mask = np.asarray(trial.region(pilot, name)) > 0
        edit = np.asarray(Image.open(tmp_path / f'{name}-edit.png'))
        assert np.array_equal(edit[~mask], base[~mask])
        if name in trial.FACES:
            assert np.array_equal(edit[..., 3], base[..., 3])
        else:
            assert np.array_equal(np.asarray(layer)[..., 3] > 0, mask)
    for coat in trial.COATS:
        assert np.any(np.asarray(images[coat])[..., 3] & np.asarray(images['lock'])[..., 3])
        assert not np.any((base[790:, :, 3] > 127) & (np.asarray(images[coat])[790:, :, 3] == 0))
    trial.sheet(tmp_path, tmp_path)
    assert Image.open(tmp_path / 'combinations.png').size == (1280, 1440)
    assert Image.open(tmp_path / 'faces.png').size == (210, 84)
    monkeypatch.setattr(build_probe, 'OUT', tmp_path / 'build')
    monkeypatch.setattr(build_probe.cut_art, 'cut', lambda *a: pytest.fail('pilot repairs'))
    if 'PORTRAIT_ART' not in os.environ:
        monkeypatch.setattr(build_probe, 'BODIES', {})
        monkeypatch.setattr(build_probe, 'save_dds', lambda *a: None)
    build_probe.main(tmp_path, trial=True)
    assets = (build_probe.OUT / build_probe.FOLDER / 'fu_cards.asset').read_text(encoding='utf-8-sig')
    assert assets.count('shader = "fu_layer_3_hair"') == 2
    assert assets.count('shader = "fu_layer_1"') == 2
    assert assets.count('shader = "fu_card_skin"') == 3
    (tmp_path / 'crop.png').write_bytes((pilot / 'hair.png').read_bytes())
    with pytest.raises(ValueError, match='crop'):
        build_probe.main(tmp_path, trial=True)
    assert build_probe.OUT.exists()
