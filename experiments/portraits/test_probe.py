"""Run explicitly with pytest experiments/portraits; never write to the installed mod."""
import os
import re
from copy import deepcopy
from pathlib import Path

import pytest

import build_probe as probe
from portrait_table import TABLE, validate


def test_catalogue():
    validate(TABLE)


@pytest.mark.parametrize('change', ['duplicate', 'missing', 'wrong_build'])
def test_bad_groups(change):
    table = deepcopy(TABLE)
    builds = table['builds']
    if change == 'duplicate':
        builds['broad'].append(builds['standard'][0])
    elif change == 'missing':
        builds['slight'].pop()
    else:
        builds['standard'], builds['broad'] = builds['broad'], builds['standard']
    with pytest.raises(ValueError):
        validate(table)


def test_missing_picture_preserves_previous_probe(tmp_path, monkeypatch):
    out = tmp_path / 'previous'
    monkeypatch.setattr(probe, 'OUT', out)
    probe.write('.metadata/metadata.json', '{}')
    probe.write('keep.txt', 'previous')
    with pytest.raises(FileNotFoundError, match='missing .*png'):
        probe.main(tmp_path)
    assert (out / 'keep.txt').is_file()


def check_build(out, folder, monkeypatch):
    if not probe.GAME_DIR.is_dir():
        pytest.skip('Requires local game meshes and HUD')
    monkeypatch.setattr(probe, 'OUT', out)
    probe.main(folder)
    for path in out.rglob('*'):
        if path.suffix not in {'.asset', '.txt', '.gui', '.shader'}:
            continue
        text = path.read_text(encoding='utf-8-sig')
        depth = 0
        for token in re.findall(r'"(?:\\.|[^"\\])*"|#[^\n]*|//[^\n]*|[{}]', text):
            depth += (token == '{') - (token == '}')
            assert depth >= 0, path
        assert depth == 0, path
    assets = out / probe.FOLDER
    text = (assets / 'fu_cards.asset').read_text(encoding='utf-8-sig')
    textures = set(re.findall(r'"([^"\n]+\.dds)"', text))
    assert textures and textures == {p.name for p in assets.glob('*.dds')}


def test_placeholders(tmp_path, monkeypatch):
    check_build(tmp_path / 'probe', None, monkeypatch)


def test_real_windows(tmp_path, monkeypatch):
    if not probe.GAME_DIR.is_dir():
        pytest.skip('Requires local game meshes')
    out = tmp_path / 'probe'
    monkeypatch.setattr(probe, 'OUT', out)
    monkeypatch.setattr(probe, 'save_dds', lambda *args: None)
    probe.main(None, show_gallery=False)
    assert not list(out.rglob('*.gui'))
    assert not (out / 'in_game/common/on_action/fu_portraits.txt').exists()
    assert (out / probe.FOLDER / 'fu_cards.asset').is_file()


def test_pilot(tmp_path, monkeypatch):
    if not os.getenv('PORTRAIT_ART'):
        pytest.skip('Set PORTRAIT_ART to the private pilot folder')
    folder = Path(os.environ['PORTRAIT_ART'])
    validate(TABLE, folder)
    check_build(tmp_path / 'probe', folder, monkeypatch)
