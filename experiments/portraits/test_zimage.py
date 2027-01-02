"""Exercise the checked-in notebook cells directly; no Colab session or model downloads."""
import csv
import hashlib
import json
import random
import shutil
import uuid
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
from PIL import Image, ImageDraw

import prepare_dataset


def test_pilot(tmp_path, monkeypatch):
    seen = set()
    real_open = Image.open

    def fake_image(path):
        assert path.parent == tmp_path / 'base' / 'units'
        assert path not in seen
        seen.add(path)
        return Image.new('RGB', (2000, 840), (len(seen), 30, 50))

    archive = tmp_path / 'style16.zip'
    with monkeypatch.context() as m:
        m.setattr(Image, 'open', fake_image)
        prepare_dataset.pack(tmp_path, archive)
    with ZipFile(archive) as z:
        assert not z.testzip()
        rows = json.loads(z.read('captions.json'))
        assert len(rows) == len(seen) == 16
        assert len(z.namelist()) == 17
        for row in rows:
            assert row['caption'] and real_open(z.open(row['file'])).size == (512, 512)


def test_full_dataset(tmp_path):
    source = tmp_path / 'art source'
    units = source / 'base/units'
    (units / 'masks').mkdir(parents=True)
    Image.new('RGBA', (200, 70), 'brown').save(units / 'coat.dds')
    Image.new('RGB', (1, 1), 'red').save(units / 'masks/coat.dds')
    Image.new('RGB', (50, 100), 'blue').save(units / 'figure.png')
    archive = tmp_path / 'style-all.zip'
    prepare_dataset.pack_all(source, archive)
    with ZipFile(archive) as z:
        rows = json.loads(z.read('captions.json'))
        assert len(rows) == 2 and rows[0]['caption'] == 'units, coat'
        w, h = Image.open(z.open(rows[0]['file'])).size
        assert w > h and w * h <= 512**2 and w % 16 == h % 16 == 0
        mask = Image.open(z.open(rows[0]['mask']))
        assert mask.size == (w//8, h//8) and mask.getextrema()[1] == 255
    with pytest.raises(FileExistsError):
        prepare_dataset.pack_all(source, archive)


def test_clean_dataset(tmp_path):
    source = tmp_path / 'art'
    def sample(name, size=(540, 220), *, tiny=False):
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        im = Image.new('RGBA', size, 'brown' if not tiny else (0, 0, 0, 0))
        ImageDraw.Draw(im).rectangle((0, 0, 10, 10), fill='red')
        im.save(path)

    sample('dlc/icons/government_reforms/large.png')
    sample('base/icons/trade_goods/amber.png')
    sample('base/bureaucracy/frame.png')
    sample('base/government/tutorial_diagram_ports.png')
    sample('base/units/figure.png')
    sample('base/units/masks/figure.png', (1, 1))
    sample('base/units/small.png', tiny=True)
    sample('base/units/masks/small.png')
    sample('base/expeditions/small.png', (284, 120))
    sample('base/event/characters/empty.png')
    Image.new('RGB', (512, 512), 'grey').save(source / 'base/units/blank.png')
    dest = tmp_path / 'style-all.zip'
    prepare_dataset.pack_all(source, dest, clean=True)
    with ZipFile(dest) as z:
        rows = json.loads(z.read('captions.json'))
        assert [r['source'] for r in rows] == ['base/icons/trade_goods/amber.png', 'base/units/figure.png']
        assert set(z.namelist()) == {'0000.jpg', '0001.jpg', '0001.png', 'captions.json'}
        assert rows[1]['mask'] == '0001.png'
    with dest.with_suffix('.csv').open(encoding='utf-8') as stream:
        audit = {r['source']: r for r in csv.DictReader(stream)}
    assert len(audit) == 9 and audit['base/units/small.png']['crop_width'] == '11'
    assert audit['base/units/blank.png']['decision'] == 'blank'
    assert audit['base/expeditions/small.png']['decision'] == 'low resolution'
    with pytest.raises(FileExistsError):
        prepare_dataset.pack_all(source, dest, clean=True)


def notebook(name):
    nb = pytest.importorskip('nbformat')
    book = nb.read(Path(__file__).with_name(name + '.ipynb'), 4)
    nb.validate(book)
    assert book.metadata.colab.private_outputs and book.metadata.colab.gpuType == 'T4'
    return {c.id: c for c in book.cells if c.cell_type == 'code'}


@pytest.mark.parametrize('name', ['train', 'inference'])
def test_standalone_notebooks(name):
    transform = pytest.importorskip('IPython.core.inputtransformer2').TransformerManager()
    cells = notebook(name)
    code = '\n'.join(c.source for c in cells.values())
    assert code.count('!pip install') == 1 and "userdata.get('HF_TOKEN')" in code
    assert 'drive.mount(' in code and 'drive.flush_and_unmount()' in code
    for old in ('subprocess', 'import zimage', 'files.upload', 'run_line_magic', '__file__', 'token=False'):
        assert old not in code
    for c in cells.values():
        assert not c.outputs and c.execution_count is None
        compile(transform.transform_cell(c.source), c.id, 'exec')


def execute(cells, scope, *names):
    for name in names:
        exec(cells[name].source, scope)


@pytest.fixture
def trainer():
    cells = notebook('train')
    scope = dict(torch=pytest.importorskip('torch'), hashlib=hashlib, json=json, random=random,
                 shutil=shutil, uuid=uuid)
    execute(cells, scope, 'settings', 'storage', 'run-identity', 'optimizer')
    return scope


def test_config_and_recovery_floor(trainer, tmp_path):
    t = trainer
    identity, accepted = t['run_ids'](t['run06_zip'])
    assert accepted == {identity, t['legacy_id']} and identity != t['legacy_id']
    with pytest.raises(RuntimeError, match='800'):
        t['latest_checkpoint'](tmp_path, accepted)
    with pytest.raises(ValueError, match='Run 06'):
        t['run_ids']('changed')
    t['target'] = 1800
    assert t['run_ids'](t['run06_zip'])[0] == identity
    t['lr'] *= 2
    with pytest.raises(ValueError, match='Run 06'):
        t['run_ids'](t['run06_zip'])
    t['run_name'] = 'new'
    assert t['legacy_id'] not in t['run_ids'](t['run06_zip'])[1]
    assert t['latest_checkpoint'](tmp_path, set()) == (0, 'A', None)
    (tmp_path / 'lora-0001.safetensors').touch()
    with pytest.raises(RuntimeError, match='backup'):
        t['latest_checkpoint'](tmp_path, set())
    order = list(t['sample_order'](1838, 3000))
    assert sorted(order[:1838]) == list(range(1838))
    assert order[:1200] == list(t['sample_order'](1838, 1200))


def test_recovery_across_migration_and_corrupt_slot(trainer, tmp_path):
    t = trainer
    torch = t['torch']
    root = tmp_path / 'drive'
    root.mkdir()
    adapter = tmp_path / 'adapter.safetensors'
    model = torch.nn.Linear(2, 1)
    opt = t['make_optimizer'](model, None)
    current, accepted = t['run_ids'](t['run06_zip'])
    slot = 'A'
    def update(opt):
        opt.zero_grad()
        model(torch.ones(2)).sum().backward()
        opt.step()

    for step, identity in [(1200, t['legacy_id']), (1300, current)]:
        update(opt)
        adapter.write_text(str(step))
        slot, exported = t['checkpoint'](root, tmp_path, identity, model, opt, [1.] * step, slot, adapter, step)
        assert exported == root / f'lora-{step}.safetensors' and t['verified'](exported)
    expected = model.weight.detach().clone()
    assert t['latest_checkpoint'](root, accepted)[:2] == (1300, 'A')
    with pytest.raises(ValueError, match='configuration'):
        t['latest_checkpoint'](root, {'other'})
    (root / 'resume-B.pt').write_bytes(b'torn')
    step, slot, state = t['latest_checkpoint'](root, accepted)
    assert (step, slot) == (1200, 'B')
    update(t['make_optimizer'](model, state))
    assert torch.equal(model.weight, expected)
    adapter.write_text('different')
    _, retry = t['checkpoint'](root, tmp_path, current, model, opt, [1.] * 1300, slot, adapter, 1300)
    assert retry != exported and t['verified'](retry) and exported.read_text() == '1300'
    state['params'] = dict(reversed(list(state['params'].items())))
    with pytest.raises(ValueError, match='order'):
        t['make_optimizer'](model, state)


@pytest.mark.parametrize('batch_size,updates', [(1, 100), (2, 50), (4, 25), (8, 13)])
def test_training_loop(trainer, tmp_path, monkeypatch, batch_size, updates):
    t = trainer
    torch = t['torch']
    from tqdm import tqdm
    import numpy as np
    monkeypatch.setattr(torch.Tensor, 'cuda', lambda self: self)
    randn = torch.randn
    monkeypatch.setattr(torch, 'randn', lambda n, device: randn(n))
    visited = []
    class TinyModel(torch.nn.Linear):
        def forward(self, inputs, times, captions, **kwargs):
            assert len(inputs) == len(captions) == len(times) == min(t['batch_size'], t['target'] - t['samples_seen'])
            assert [len(x) for x in inputs] == [len(c) for c in captions]
            visited.extend(len(c) - 1 for c in captions)
            return ([torch.nn.functional.linear(x, self.weight, self.bias) for x in inputs],)

    model = TinyModel(2, 2)
    root = tmp_path / 'drive'
    root.mkdir()
    synced = []
    images = [torch.ones(n, 2) for n in range(1, 5)]
    # A legacy checkpoint has no image cursor: each of its 1200 steps saw one image.
    torch.save(dict(identity=t['legacy_id'], losses=[1.] * 1200), tmp_path / 'legacy.pt')
    t['publish'](tmp_path / 'legacy.pt', root / 'resume-A.pt')
    t['publish'](tmp_path / 'legacy.pt', root / 'features-v1.pt')
    t.update(np=np, tqdm=tqdm, batch_size=batch_size,
             target=1300, latents=images, embeddings=images,
             weights=[None, torch.ones(2, 2), None, torch.ones(4, 2)], params=list(model.parameters()),
             opt=t['make_optimizer'](model, None), model=model, work=tmp_path, root=root,
             get_peft_model_state_dict=lambda m: m.state_dict(), save_file=torch.save,
             drive=SimpleNamespace(flush_and_unmount=lambda: synced.append(True)))
    cells = notebook('train')
    execute(cells, t, 'resume')
    assert t['remaining_steps'] == updates and t['final_step'] == 1200 + updates
    t['losses'] = t['state']['losses']
    execute(cells, t, 'train')
    assert synced == [True] and t['slot'] == 'A'
    assert len(t['losses']) == 1200 + updates and t['opt'].state[model.weight]['step'] == updates
    assert t['verified'](root / 'resume-B.pt') and t['verified'](root / f'lora-{1200 + updates}.safetensors')
    with pytest.raises(RuntimeError, match='Target already reached'):
        execute(cells, t, 'resume')
    saved = t['state']
    assert saved['samples_seen'] == 1300 and saved['batch_size'] == batch_size
    assert (saved['identity'] == t['identity']) == (batch_size == 1)
    t.update(batch_size=3, target=1310)
    execute(cells, t, 'resume')
    assert t['remaining_steps'] == 4 and t['final_step'] == 1200 + updates + 4
    t.update(losses=saved['losses'], opt=t['make_optimizer'](model, saved))
    execute(cells, t, 'train')
    assert visited == list(t['sample_order'](4, 1310))[1200:]

    if batch_size == 8:
        # Switching from single images to batches at step 2100 must not drift or double-save.
        t.update(batch_size=8, samples_seen=2100, losses=[1.] * 2100, target=3000, final_step=2213)
        saves = []
        checkpoint = t['checkpoint']
        def record(*args):
            saves.append((len(t['losses']), t['samples_seen']))
            return checkpoint(*args)
        t['checkpoint'] = record
        execute(cells, t, 'train')
        assert saves == [(2113, 2204), (2125, 2300), (2138, 2404), (2150, 2500),
                         (2163, 2604), (2175, 2700), (2188, 2804), (2200, 2900), (2213, 3000)]


def test_latest_exports(tmp_path):
    import os
    s = dict(hashlib=hashlib)
    execute(notebook('inference'), s, 'settings', 'checkpoints')
    assert (s['checkpoints'], s['latest_n'], s['rows']) == ('latest', 3, [2, 4])
    select = s['select_adapters']
    paths = []
    for i, name in enumerate(['1200', '2188', '2200', '2213', '2213-deadbeef', '2225', '2238']):
        path = tmp_path / f'lora-{name}.safetensors'
        path.write_text(name)
        os.utime(path, (1000 + i, 1000 + i))
        if name != '2238':
            path.with_suffix('.safetensors.sha256').write_text(s['digest'](path))
        paths.append(path)
    paths[5].write_text('torn')
    assert list(select(tmp_path, 'latest', 3)) == [paths[4], paths[2], paths[1]]
    paths[4].write_text('bad retry')
    assert list(select(tmp_path, 'latest', 1)) == [paths[3]]
    assert list(select(tmp_path, [1200], 3)) == [paths[0]]
    with pytest.raises(ValueError, match='Checksum'):
        select(tmp_path, [2225], 3)


@pytest.mark.parametrize('variant,steps,cfg', [('Turbo', 9, 0), ('Base', 28, 4)])
def test_inference_and_resume(tmp_path, variant, steps, cfg):
    cells = notebook('inference')
    calls, loads, previews = [], [], []
    def portrait(embedding, seed):
        calls.append((loads[-1], embedding, seed))
        return Image.new('RGB', (512, 640)), dict(seconds=1, passes=steps)

    s = dict(hashlib=hashlib, json=json, gpu='mock', dtype='bf16', version=lambda p: 'mock',
             root=tmp_path, portraits=tmp_path, model=SimpleNamespace(disable_adapters=lambda: loads.append(None)),
             load_adapter=loads.append, portrait=portrait, embeddings=range(6), Image=Image, ImageDraw=ImageDraw,
             ZipFile=ZipFile, display=previews.append, drive=SimpleNamespace(flush_and_unmount=lambda: None))
    execute(cells, s, 'settings', 'checkpoints')
    paths = [tmp_path / f'lora-{n:04}.safetensors' for n in (800, 1200)]
    for path in paths:
        path.write_text(path.name)
        path.with_suffix('.safetensors.sha256').write_text(s['digest'](path))
    execute(cells, s, 'prompts', 'plan')
    assert s['plan'] == [(2, None), (4, paths[1]), (4, paths[0])]
    s.update(variant=variant, checkpoints=[1200], rows=[1, 2, 3, 4])
    execute(cells, s, 'prompts', 'plan', 'render', 'export')
    assert (s['steps'], s['guidance']) == (steps, cfg)
    assert s['prompts'][3:] == ['fupaint, ' + p for p in s['prompts'][:3]]
    assert all('paint' not in p for p in s['prompts'][:3])
    assert calls == [(p, i, 1337 + i % 3) for p in [None, paths[1]] for i in range(6)]
    assert len(previews) == 1
    with ZipFile(s['bundle']) as z:
        assert not z.testzip() and len(z.namelist()) == 14
        assert len(json.loads(z.read('report.json'))['images']) == 12
    calls.clear()
    s['compare']()
    assert not calls
    (s['output'] / s['images'][0]['file']).write_bytes(b'torn')
    s['compare']()
    assert calls == [(None, 0, 1337)]
    calls.clear()
    s.update(checkpoints='all', rows=[3, 4], only={3: ['slime']})
    execute(cells, s, 'plan', 'export')
    assert calls == [(paths[0], i, 1337 + i % 3) for i in (2, 3, 4, 5)]
    paths[1].write_bytes(b'bad')
    with pytest.raises(ValueError, match='Checksum'):
        execute(cells, s, 'plan')
