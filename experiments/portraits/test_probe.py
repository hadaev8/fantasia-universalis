"""Run explicitly with pytest experiments/portraits; never write to the installed mod."""
import math
import os
import re
from copy import deepcopy
from pathlib import Path

import pytest

import build_probe as probe
from portrait_table import TABLE, validate


def test_catalogue():
    validate(TABLE)


@pytest.mark.parametrize('bearded', [False, True])
def test_fallback(tmp_path, monkeypatch, bearded):
    assert probe.pilot(TABLE) == TABLE
    table = probe.pilot(TABLE, ['human', 'slime'])
    validate(table)
    assert all(row[3] == '3D' for row in table['gallery'] if row[0] in ('human', 'slime'))
    assert not probe.pilot(TABLE, ['human', 'orc'])['kits']
    with pytest.raises(ValueError, match='Unknown races'):
        probe.pilot(TABLE, ['typo'])
    # Build real modifiers, without private images or a local game.
    monkeypatch.setattr(probe, 'OUT', tmp_path / 'probe')
    monkeypatch.setattr(probe, 'BODIES', {})
    monkeypatch.setattr(probe, 'save_dds', lambda *args: None)
    monkeypatch.setattr(probe.cut_art, 'cut', lambda folder, kit: (
        {r: [(None, None)] for r in kit['heads']}, {k: [None] for k in kit['coats']}))
    from portrait_table import sources
    for name in sources(table):
        (tmp_path / f'{name}.png').touch()
    probe.main(tmp_path, show_gallery=False, without_art=['human', 'slime'], test_beard=bearded)
    modifiers = ''.join(p.read_text(encoding='utf-8-sig') for p in probe.OUT.rglob('zz_fu_*.txt'))
    assert 'fu_orc_group' in modifiers and 'fallback = fu_none' in modifiers
    assert 'fu_human_group' not in modifiers and 'fu_slime_group' not in modifiers
    assets = (probe.OUT / probe.FOLDER / 'fu_cards.asset').read_text(encoding='utf-8-sig')
    assert ('fu_card_orc-face_m_0' in assets) == bearded
    assert ('shader = "fu_layer_2"' in assets) == bearded
    shader = (probe.OUT / 'loading_screen/gfx/FX/fu_card.shader').read_text(encoding='utf-8')
    assert shader == (probe.FOREGROUND_SHADER if bearded else probe.SHADER)
    if bearded:
        from beard import beard
        assert beard().getpixel((256, 360))[3] == 255
        assert beard().getpixel((256, 155))[3] == 0


def test_foreground_depth():
    shader = probe.FOREGROUND_SHADER
    face = re.search(r'Effect fu_layer_2\s*\{([^}]+)', shader)[1]
    assert 'BlendState = "fu_card_blend"' in face and 'DepthStencilState' not in face
    assert 'Defines = { "FU_LAYER_2"' in face
    assert re.search(r'#if defined\( FU_LAYER_2 \)\s+clip\( Art.a - 0.5f \);\s+Art.a = 1.0f;\s+#endif', shader)
    assert shader.index('Art.a *= Inside') < shader.index('clip(')
    assert 'clip(' not in probe.SHADER
    assert shader.count('{') == shader.count('}')
    for effect in ('fu_card_skin', 'fu_layer_1', 'fu_layer_3_hair'):
        block = rf'Effect {effect}\s*\{{.*?^\}}'
        assert re.search(block, shader, re.M | re.S)[0] == re.search(block, probe.SHADER, re.M | re.S)[0]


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


def test_unmodified_hud(tmp_path, monkeypatch):
    if not probe.GAME_DIR.is_dir():
        pytest.skip('Requires local game meshes')
    out = tmp_path / 'probe'
    monkeypatch.setattr(probe, 'OUT', out)
    monkeypatch.setattr(probe, 'save_dds', lambda *args: None)
    probe.main(None, show_gallery=False)
    assert not list(out.rglob('*.gui'))
    assert not (out / 'in_game/common/on_action/fu_portraits.txt').exists()
    assert (out / probe.FOLDER / 'fu_cards.asset').is_file()


def test_window_check(tmp_path, monkeypatch):
    from window_check import BOOKMARK, files
    bookmark = tmp_path / 'fu_play' / BOOKMARK
    bookmark.parent.mkdir(parents=True)
    original = 'example = {\n start_date = 1337.12.29\n end_date = 1836.12.31\n setup_folder = "setup/a"\n}\n'
    bookmark.write_text(original, encoding='utf-8-sig')
    monkeypatch.setattr(probe, 'MOD_DIR', tmp_path)
    monkeypatch.setattr(probe, 'OUT', tmp_path / 'probe')
    with pytest.raises(ValueError, match='unmodified'):
        probe.main(None, window_check=True)
    extra = files(tmp_path / 'fu_play', [probe.race_test('sample')])
    events = extra['in_game/events/expeditions/fu_window.txt']
    hook = extra['in_game/common/on_action/fu_window.txt']
    assert 'on_game_started_after_lobby' in hook and 'is_ai = no' in hook
    assert 'id = fu_window.1 days = 1' in hook and 'fu_window.1 = {' in events
    labels = extra['main_menu/localization/english/fu_window_l_english.yml']
    for event in ('fu_window.1', 'fu_window.2'):
        assert f'title = {event}.title' in events and f'{event}.title:' in labels
    assert 'OR = { ' + probe.race_test('sample') + ' }' in events and '@covered@' not in events
    with pytest.raises(ValueError, match='painted adult men'):
        files(tmp_path / 'fu_play', [])
    assert extra[BOOKMARK] == original.replace('1836.12.31', '1338.1.5')
    assert 'END_DATE = "1338.1.5"' in extra['loading_screen/common/defines/zz_fu_window_check.txt']
    assert bookmark.read_text(encoding='utf-8-sig') == original
    assert all(text.count('{') == text.count('}') for text in extra.values())
    assert not any(name.endswith('.gui') for name in extra)
    bookmark.write_text(original * 2, encoding='utf-8-sig')
    with pytest.raises(ValueError, match='one fu_play bookmark'):
        probe.main(tmp_path, window_check=True)
    assert not probe.OUT.exists()


def test_torso_crop():
    """Static neck-centred projection only; body cameras and moving anchors need live checks."""
    if not probe.GAME_DIR.is_dir():
        pytest.skip('Requires local game cameras')
    cameras = probe.GAME_DIR / 'main_menu/gfx/portraits/cameras/portrait_cameras.txt'
    text = re.sub(r'#.*', '', cameras.read_text(encoding='utf-8-sig'))
    names = {'camera_torso', 'camera_torso_right', 'camera_torso_left'}
    for gui in ['eventwindow.gui', 'end_game_view.gui', 'character_lateralview.gui']:
        source = (probe.GAME_DIR / 'in_game/gui' / gui).read_text(encoding='utf-8-sig')
        names.update(re.findall(r"'(camera_torso\w*)'", source))
    assert {'camera_torso_left_further_out', 'camera_torso_right_further_out'} <= names
    top = float(re.search(r'ART_TOP = ([\d.]+)f', probe.SHADER)[1])
    height = float(re.search(r'ART_SIZE = float2\( [\d.]+f, ([\d.]+)f', probe.SHADER)[1])
    for name in sorted(names):
        camera = re.search(rf'^{name}\s*=\s*\{{(.*?)^\}}', text, re.M | re.S)[1]
        assert re.search(r'look_at_node\s*=\s*Neck_B\b', camera), name
        position = re.search(r'position\s*=\s*cylindrical\s*\{([^}]+)', camera)[1]
        radius, y, _ = map(float, position.split())
        x, target, z = map(float, re.search(r'look_at\s*=\s*\{([^}]+)', camera)[1].split())
        assert x == z == 0, name
        fov = float(re.search(r'fov\s*=\s*([\d.]+)', camera)[1])
        # Project the camera-to-neck vector onto the view and up axes. The shader's
        # towards-camera shift scales the card by exactly the same depth ratio.
        distance = math.hypot(radius, y - target)
        depth = (radius**2 + y * (y - target)) / distance
        below = depth * math.tan(math.radians(fov / 2)) - target * radius / distance
        assert height - top - below >= 3, (name, below)


def test_pilot(tmp_path, monkeypatch):
    if not os.getenv('PORTRAIT_ART'):
        pytest.skip('Set PORTRAIT_ART to the private pilot folder')
    folder = Path(os.environ['PORTRAIT_ART'])
    validate(TABLE, folder)
    check_build(tmp_path / 'probe', folder, monkeypatch)
    assets = tmp_path / 'probe' / probe.FOLDER
    for path in assets.glob('*.dds'):
        if path.stem.endswith(('_mask', '_ramp')) or '-face_' in path.stem:
            continue
        with probe.Image.open(path) as im:
            # Require the figure itself, not a stray speck, at the bottom edge.
            w, h = im.size
            strip = im.convert('RGBA').getchannel('A').crop((w // 4, h - 1, 3 * w // 4, h))
            assert sum(strip.histogram()[128:]) >= w // 4, path.name
