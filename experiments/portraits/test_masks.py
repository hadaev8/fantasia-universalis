"""Generator-mask checks. Set PORTRAIT_ART for the private pilot regression."""
import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy import ndimage as nd

from generator_masks import SIZE, clothing_masks, export_masks, head_masks
from portrait_table import TABLE


def test_pilot_landmarks():
    y, x = np.ogrid[:SIZE[1], :SIZE[0]]
    head = ((x - 512) / 160) ** 2 + ((y - 330) / 220) ** 2 < 1
    masks = head_masks(head)
    face, hair = masks['face'], masks['hair']
    for px, py in ((448, 309), (579, 309), (456, 432), (570, 432), (512, 515)):
        assert face[py, px]
    assert not (face & (~head | hair)).any()
    assert hair[90, 512] and hair[155, 512]  # room above skull and scalp
    for px, py in ((512, 0), (330, 330), (689, 330), (512, 550)):
        assert not (hair | face)[py, px]


def test_coat_does_not_include_shadow_or_chin():
    y, x = np.ogrid[:SIZE[1], :SIZE[0]]
    alpha = ((x > 200) & (x < 824) & (y >= 540)) | ((abs(x - 512) < 125) & (y > 100))
    skin = np.empty((*alpha.shape, 3), np.float32)
    skin[:] = (0.4, 0.5, 0.2)
    painted = skin.copy()
    painted[(y >= 540) & (abs(x - 512) >= 660 - y)] = (0.4, 0.2, 0.1)
    masks = clothing_masks((painted, alpha), (skin, alpha))
    coat, neck = masks['coat'], masks['neck']
    assert not (neck & coat).any()
    assert not ((neck | coat) & ~alpha).any()
    assert not (neck | coat)[510, 512]
    assert neck[600, 512] and neck[600, 568]
    assert coat[600, 577] and coat[700, 512] and coat[-1, 512]


def test_private_pilot(tmp_path):
    if not os.getenv('PORTRAIT_ART'):
        pytest.skip('Set PORTRAIT_ART to the six pilot PNGs')
    folder = Path(os.environ['PORTRAIT_ART'])
    export_masks(folder, tmp_path, TABLE['kits'])
    out = tmp_path / 'standard_m'

    def read(stem, part):
        with Image.open(out / f'{stem}-{part}.png') as im:
            assert im.mode == 'L' and im.size == SIZE
            pixels = np.array(im)
        assert set(np.unique(pixels)) == {0, 255}
        assert nd.label(pixels)[1] == 1
        return pixels > 0

    for stem in ('orc_m_base', 'orc_m_face2', 'human_m_base', 'orc_m_common', 'orc_m_noble'):
        with Image.open(out / 'overlays' / f'{stem}.png') as im:
            assert im.mode == 'RGB' and im.size == SIZE
        with Image.open(folder / f'{stem}.png') as im:
            solid = np.array(im.getchannel('A')) >= 134
        if stem in ('orc_m_common', 'orc_m_noble'):
            neck, coat = read(stem, 'neck'), read(stem, 'coat')
            assert not (neck & coat).any() and not ((neck | coat) & ~solid).any()
            assert neck[575, 512] and not neck[525, 512]
            assert coat[-1, 512] and coat[600, 655]  # no skin spur into the right rim
            assert neck[730, 510] == (stem == 'orc_m_noble')
        else:
            face, hair = read(stem, 'face'), read(stem, 'hair')
            assert not (face & (hair | ~solid)).any()
            assert np.array_equal(face, read('orc_m_base', 'face'))
            assert np.array_equal(hair, read('orc_m_base', 'hair'))
