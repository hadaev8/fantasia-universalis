from copy import deepcopy

import pytest
from PIL import Image

import build_probe as probe
from portrait_table import TABLE, pilot, sources, validate
from special_cards import examples, overrides


def test_precedence_and_withdrawal():
    table = deepcopy(TABLE)
    table['special'] = {'orc': {'ruler': 'crown', 'child': 'young', 'elder': 'grey'}}
    validate(table)
    assert {'crown', 'young', 'grey'} <= set(sources(table))
    choices, excluded = overrides(table['special'])
    assert choices['orc_special_child'] == ('orc', ' age_in_years < 16', True)
    assert 'NOT = { AND = { age_in_years >= 60 } }' in choices['orc_special_ruler'][1]
    assert excluded['orc'].count('NOT =') == 3
    assert not pilot(table, ['orc'])['special']
    table['special']['orc']['typo'] = 'unused'
    with pytest.raises(ValueError, match='Invalid special'):
        validate(table)


def test_special_replaces_every_layer(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, 'OUT', tmp_path)
    monkeypatch.setattr(probe, 'BODIES', {})
    groups = {layer: f'orc-{layer}' for layer in probe.LAYERS}
    pictures = [(group, 'm', 0) for group in groups.values()]
    pictures.extend(('orc_special_child', sex, 0) for sex in 'mf')
    probe.cards(pictures, [], {'orc': groups}, {'orc': {'child': 'young'}})
    genes = (tmp_path / 'in_game/common/genes/fu_genes_card.txt').read_text(encoding='utf-8-sig')
    child = genes.split('fu_orc_special_child = {')[1]
    assert 'boy = male' in child and 'girl = female' in child and 'infant = male' in child
    mods = tmp_path / 'main_menu/gfx/portraits/portrait_modifiers'
    layers = (mods / 'zz_fu_layers.txt').read_text(encoding='utf-8-sig')
    assert layers.count('NOT = { AND = { age_in_years < 16 } }') == len(groups)
    whole = (mods / 'zz_fu_cards.txt').read_text(encoding='utf-8-sig')
    assert 'fu_orc_group } age_in_years < 16' in whole
    for text in (genes, layers, whole):
        assert text.count('{') == text.count('}')


def test_demo_keeps_crop():
    base = Image.new('RGBA', (512, 768), '#229966')
    variants = examples(base)
    assert len({im.tobytes() for im in [base, *variants.values()]}) == 4
    assert all(im.size == base.size and im.getbbox()[3] == 768 for im in variants.values())
