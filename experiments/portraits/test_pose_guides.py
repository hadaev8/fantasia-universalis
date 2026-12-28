from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageChops

import pose_guides


HERE = Path(__file__).resolve().parent


def test_all_layered_builds(tmp_path):
    table = yaml.safe_load((HERE.parents[1] / 'data/portraits.yaml').read_text(encoding='utf-8'))
    builds = set(table['builds']) - {'whole'}
    folder = tmp_path / 'guides'
    pose_guides.generate(folder)
    assert {p.name for p in folder.iterdir()} == {f'{b}_{s}.png' for b in builds for s in 'mf'}
    for path in folder.iterdir():
        with Image.open(path) as im:
            assert im.format == 'PNG' and im.mode == 'RGB' and im.size == (1024, 1536)
            assert im.tobytes() == pose_guides.guide(path.stem).tobytes()


def test_pilot_pixels():
    with Image.open(HERE / 'pose_guide.png') as pilot:
        assert ImageChops.difference(pilot, pose_guides.guide('standard_m')).getbbox() is None


@pytest.mark.parametrize('profile', pose_guides.PROFILES)
def test_framing(profile):
    image = pose_guides.guide(profile).convert('L')
    with Image.open(HERE / 'pose_guide.png') as pilot:
        for value in (140, 205):  # entire head and alignment strokes, not just the bounding box
            mask = [255 if i == value else 0 for i in range(256)]
            assert image.point(mask).tobytes() == pilot.convert('L').point(mask).tobytes()
    silhouette = ImageChops.difference(image, Image.new('L', image.size, 236))
    left, top, right, bottom = silhouette.getbbox()
    assert top == 115 and bottom == 1536
    assert left >= 48 and right <= 1024 - 48
    assert silhouette.crop((0, 1535, 1024, 1536)).getbbox() == (left, 0, right, 1)


@pytest.mark.parametrize('y', [550, 661, 831])
def test_widths(y):
    widths = {}
    for profile in pose_guides.PROFILES:
        row = pose_guides.guide(profile).crop((0, y, 1024, y + 1)).convert('L')
        widths[profile] = 1024 - row.histogram()[236]
    for sex in 'mf':
        assert widths[f'slight_{sex}'] < widths[f'standard_{sex}'] < widths[f'broad_{sex}']
    for build in ('standard', 'broad', 'slight'):
        assert widths[f'{build}_f'] < widths[f'{build}_m']
