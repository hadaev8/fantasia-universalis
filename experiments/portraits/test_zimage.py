import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image

import zimage
import zimage_demo as demo
import zimage_drive as drive
import zimage_run


def check_native(obj):
    code = '\n'.join(c.source for c in obj.cells[1:])
    for forbidden in ('subprocess', '__file__', '.py\').write_text', 'sys.argv', 'from storage import',
                      'import zimage_drive', 'diffusers==', 'transformers=='):
        assert forbidden not in code
    assert 'if missing:' in code and 'Z-Image imports OK' in code
    return code


def test_dependency_check(monkeypatch):
    from importlib import metadata
    from types import SimpleNamespace
    import sys
    packages = {'bitsandbytes': None}
    def version(name):
        if packages.get(name, 'installed') is None:
            raise metadata.PackageNotFoundError(name)
        return packages.get(name, 'installed')

    calls = []
    def install(magic, command):
        calls.append((magic, command))
        packages['bitsandbytes'] = 'installed'

    monkeypatch.setattr(metadata, 'version', version)
    for name in ('diffusers', 'transformers', 'accelerate', 'peft', 'bitsandbytes', 'huggingface_hub', 'safetensors'):
        monkeypatch.delitem(sys.modules, name, raising=False)
    scope = {'get_ipython': lambda: SimpleNamespace(run_line_magic=install)}
    setup = zimage.DEPENDENCIES.split('# Fail before')[0]
    exec(setup, scope)
    exec(setup, scope)
    assert calls == [('pip', 'install -q bitsandbytes')]
    monkeypatch.setitem(sys.modules, 'peft', SimpleNamespace(__version__='old'))
    with pytest.raises(RuntimeError, match='Restart'):
        exec(setup, scope)


def test_control_pairs():
    controls = list(zimage_run.controls())
    assert len(controls) == 6
    for on, off in zip(controls[::2], controls[1::2]):
        assert on == (zimage_run.TRIGGER + off[0], off[1])


def test_style_inputs_and_code_only_notebook(tmp_path, monkeypatch):
    nb = pytest.importorskip('nbformat')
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
        zimage.pack(tmp_path, archive)
    with ZipFile(archive) as z:
        assert not z.testzip()
        rows = json.loads(z.read('captions.json'))
        assert len(rows) == len(seen) == 16
        assert len(z.namelist()) == 17
        for row in rows:
            assert row['caption'] and real_open(z.open(row['file'])).size == (512, 512)
    book = tmp_path / 'FU-ZImage-test.ipynb'
    zimage.notebook(archive, book)
    obj = nb.read(book, 4)
    nb.validate(obj)
    assert obj.metadata.colab.gpuType == 'T4' and obj.metadata.colab.private_outputs
    assert hashlib.sha256(archive.read_bytes()).hexdigest() in obj.cells[2].source
    check_native(obj)
    scope = {}
    exec(obj.cells[3].source, scope)
    assert list(scope['controls']()) == list(zimage_run.controls())
    assert obj.cells[4].source.startswith('run(archive, ')
    assert not any(c.get('outputs') for c in obj.cells)
    assert not any(path.name in book.read_text(encoding='utf-8') for path in seen)
    with pytest.raises(FileExistsError):
        zimage.notebook(archive, book)


def test_drive_notebook(tmp_path, monkeypatch):
    nb = pytest.importorskip('nbformat')
    source = tmp_path / 'art source'
    units = source / 'base/units'
    (units / 'masks').mkdir(parents=True)
    Image.new('RGBA', (200, 70), 'brown').save(units / 'coat.dds')
    Image.new('RGB', (1, 1), 'red').save(units / 'masks/coat.dds')
    Image.new('RGB', (50, 100), 'blue').save(units / 'figure.png')
    archive = tmp_path / 'style-all.zip'
    zimage.pack_all(source, archive)
    with ZipFile(archive) as z:
        rows = json.loads(z.read('captions.json'))
        assert len(rows) == 2 and rows[0]['caption'] == 'units, coat'
        w, h = Image.open(z.open(rows[0]['file'])).size
        assert w > h and w * h <= 512**2 and w % 16 == h % 16 == 0
        mask = Image.open(z.open(rows[0]['mask']))
        assert mask.size == (w//8, h//8) and mask.getextrema()[1] == 255
    book = tmp_path / 'FU-test.ipynb'
    zimage.notebook(archive, book, drive=True)
    obj = nb.read(book, 4)
    nb.validate(obj)
    assert len(obj.cells) == 8 and obj.metadata.colab.gpuType == 'T4'
    assert "drive.mount('/content/drive')" in obj.cells[1].source
    assert 'input(' not in obj.cells[1].source and 'CONFIRM' not in obj.cells[1].source
    assert drive.digest(archive) in obj.cells[3].source
    assert 'drive=root' in obj.cells[6].source and 'files.download' not in check_native(obj)
    assert 'drive.flush_and_unmount()' in obj.cells[7].source
    monkeypatch.chdir(tmp_path)
    scope = {}
    exec(obj.cells[2].source, scope)
    exec(obj.cells[5].source, scope)
    assert all(callable(scope[name]) for name in ('run', 'restore', 'checkpoint', 'publish'))
    assert not list(tmp_path.glob('*.py'))
    hashes = ''.join(hashlib.sha256(s.encode()).hexdigest() for s in
                     (Path(zimage_run.__file__).read_text(encoding='utf8'), obj.cells[2].source))
    assert hashes in scope['run'].__code__.co_consts
    order = list(zimage_run.sample_order(1838, 3000))
    assert sorted(order[:1838]) == list(range(1838)) and len(order) == 3000


def test_demo_notebook(tmp_path, monkeypatch):
    nb = pytest.importorskip('nbformat')
    path = tmp_path / 'demo.ipynb'
    demo.notebook(path)
    obj = nb.read(path, 4)
    nb.validate(obj)
    assert len(obj.cells) == 5 and obj.metadata.colab.gpuType == 'T4'
    code = check_native(obj)
    assert 'drive.mount' not in code and 'optimizer' not in code and 'torch.load' not in code
    assert 'model.disable_adapters()' in code and zimage_run.REV in code
    assert 'long black hair' in demo.subjects()[0] and len(demo.subjects()) == 3
    monkeypatch.chdir(tmp_path)
    name = 'lora-0300.safetensors'
    checksum = hashlib.sha256(b'weights').hexdigest()
    pair = {name: b'weights', name + '.sha256': checksum.encode()}
    from types import SimpleNamespace
    def upload():
        for filename, blob in pair.items():
            Path(filename).write_bytes(blob)
        return pair.copy()

    scope = {'files': SimpleNamespace(upload=upload)}
    exec(obj.cells[2].source, scope)
    assert demo.verify(Path(name)) == checksum
    # Files panel and repeated runs: no call to files.upload, no overwrite.
    scope = {}
    exec(obj.cells[2].source, scope)
    exec(obj.cells[3].source, scope)
    assert scope['adapter'] == tmp_path / name and 'render(adapter,' in obj.cells[4].source
    Path(name).write_bytes(b'bad')
    with pytest.raises(ValueError, match='checksum'):
        demo.verify(Path(name))
    with pytest.raises(ValueError, match='checksum'):
        exec(obj.cells[2].source, scope)
    Path(name).unlink()
    with pytest.raises(FileNotFoundError, match=name):
        exec(obj.cells[2].source, scope)
    with pytest.raises(ValueError, match='step'):
        demo.notebook(path, 301)


def test_turbo_notebook(tmp_path):
    import zimage_turbo as turbo
    nb = pytest.importorskip('nbformat')
    book = tmp_path / 'turbo.ipynb'
    turbo.notebook(book)
    obj = nb.read(book, 4)
    nb.validate(obj)
    config = {}
    exec(obj.cells[3].source, config)
    assert config['model_id'] == 'Tongyi-MAI/Z-Image-Turbo'
    prompts = config['prompts']
    assert len(set(prompts)) == 6
    assert prompts[3:] == [zimage_run.TRIGGER + p for p in prompts[:3]]
    for subject, prompt in zip(demo.subjects(), prompts[:3]):
        assert subject in prompt and not any(s in prompt.lower() for s in ('paint', 'brush', 'oil', 'muted'))
    assert 'lora-0800.safetensors' in obj.cells[2].source
    code = '\n'.join(c.source for c in obj.cells[1:])
    assert 'dtype = torch.bfloat16' in code and 'torch.float16' not in code
    assert (config['steps'], config['guidance']) == (9, 0.0)
    assert 'model.disable_adapters()' in code and 'model.enable_adapters()' in code
    assert 'subprocess' not in code and 'files.upload' not in code and 'bitsandbytes' not in code
    assert code.startswith('!pip install -q --upgrade ') and 'run_line_magic' not in code
    assert 'token=False' in code and 'HF_TOKEN' not in code
    assert 'drive.flush_and_unmount()' in code and 'files.download' not in code
    from types import SimpleNamespace
    mounts = []
    folder = tmp_path / 'FU-Portraits' / 'FU-ZImage-06'
    folder.mkdir(parents=True)
    adapter = folder / 'lora-0800.safetensors'
    adapter.write_bytes(b'weights')
    adapter.with_suffix('.safetensors.sha256').write_text(drive.digest(adapter))
    scope = dict(Path=lambda path: tmp_path / Path(path).name, hashlib=hashlib,
                 drive=SimpleNamespace(mount=mounts.append))
    exec(obj.cells[2].source, scope)
    assert mounts == ['/content/drive'] and scope['adapter'] == adapter
    adapter.write_bytes(b'bad')
    with pytest.raises(ValueError, match='checksum'):
        exec(obj.cells[2].source, scope)


@pytest.mark.parametrize('base', [False, True])
def test_trigger_rows(tmp_path, base):
    import tempfile
    from types import SimpleNamespace
    from PIL import ImageDraw
    import zimage_turbo as turbo
    nb = pytest.importorskip('nbformat')
    book = tmp_path / 'rows.ipynb'
    turbo.notebook(book, base=base)
    cells = nb.read(book, 4).cells
    states, calls, previews = [], [], []
    model = SimpleNamespace(dtype='mock', enable_adapters=lambda: states.append(True),
                            disable_adapters=lambda: states.append(False))
    def portrait(embedding, seed):
        calls.append((states[-1], embedding, seed))
        return Image.new('RGB', (512, 640)), {}

    scope = dict(model=model, gpu='mock', checksum='mock', adapter=tmp_path / 'test.safetensors',
                 portraits=tmp_path, version=lambda p: 'mock', display=previews.append,
                 drive=SimpleNamespace(flush_and_unmount=lambda: None), Image=Image, ImageDraw=ImageDraw,
                 embeddings=range(6), portrait=portrait, tempfile=tempfile, Path=Path, ZipFile=ZipFile, json=json)
    exec(cells[3].source, scope)
    variant = 'Base' if base else 'Turbo'
    assert scope['variant'] == variant
    if base:
        assert (scope['model_id'], scope['revision']) == (zimage_run.MODEL, zimage_run.REV)
        assert (scope['steps'], scope['guidance']) == (28, 4.0)
    assert "prompts + ([''] if guidance else [])" in cells[4].source
    scope['embeddings'] = list(range(7 if base else 6))
    exec(next(line for line in cells[4].source.splitlines() if line.startswith('negative =')), scope)
    assert scope['negative'] == ([6] if base else None)
    render = cells[6].source
    assert 'negative_prompt_embeds=negative' in render and 'guidance_scale=guidance' in render
    exec(render[:render.index('@torch')] + render[render.index('for row,'):], scope)
    assert calls == [(on, i, 1337 + i % 3) for on in (False, True) for i in range(6)]
    assert [p.size for p in previews] == [(768, 1376)]
    with ZipFile(scope['bundle']) as z:
        assert len(set(z.namelist())) == 14
        images = json.loads(z.read(variant.lower() + '.json'))['images']
        assert [im['prompt'] for im in images] == scope['prompts'] * 2


def test_all_checkpoint_demo(tmp_path):
    nb = pytest.importorskip('nbformat')
    with pytest.raises(FileNotFoundError):
        demo.checkpoints(tmp_path)
    for name in ['resume-A.pt', 'lora-0800.safetensors.sha256', 'lora-0100.safetensors',
                 'lora-0001.safetensors', 'lora-0800.safetensors', 'lora-0800-deadbeef.safetensors']:
        (tmp_path / name).touch()
    assert list(demo.checkpoints(tmp_path)) == ['lora-0001', 'lora-0100', 'lora-0800-deadbeef', 'lora-0800']
    book = tmp_path / 'examples.ipynb'
    demo.batch_notebook(book)
    obj = nb.read(book, 4)
    nb.validate(obj)
    assert 'drive.mount' in obj.cells[1].source and 'input(' not in obj.cells[1].source
    code = check_native(obj)
    assert 'drive.flush_and_unmount()' in code and 'files.upload' not in code
    assert 'torch.load' not in code and 'optimizer' not in code
    scope = {}
    for cell in obj.cells[3:5]:
        exec(cell.source, scope)
    assert callable(scope['render']) and callable(scope['publish'])
    assert 'render(root,' in obj.cells[5].source


def test_drive_resume_with_corrupt_newest_slot(tmp_path):
    torch = pytest.importorskip('torch')
    root = tmp_path / 'drive'
    root.mkdir()
    adapter = tmp_path / 'adapter.safetensors'
    model = torch.nn.Linear(2, 1)
    opt = torch.optim.AdamW(model.parameters(), lr=0.0001)
    losses, slot = drive.restore(root, 'run', model, opt)
    assert losses == [] and slot == 'A'
    snapshots = []
    for i in range(2):
        opt.zero_grad()
        model(torch.ones(2)).sum().backward()
        opt.step()
        snapshots.append(model.weight.detach().clone())
        adapter.write_bytes(bytes([i]))
        slot = drive.checkpoint(root, tmp_path, 'run', model, opt, [1.]*(i+1), slot, adapter)
    assert drive.verified(root / 'lora-0001.safetensors') and drive.verified(root / 'lora-0002.safetensors')
    with pytest.raises(ValueError, match='another dataset'):
        drive.restore(root, 'other', model, opt)
    assert drive.restore(root, 'run', model, opt) == ([1., 1.], 'A')
    (root / 'resume-B.pt').write_bytes(b'torn')
    assert drive.restore(root, 'run', model, opt) == ([1.], 'B')
    assert torch.equal(model.weight, snapshots[0]) and opt.state[model.weight]['step'].item() == 1
    opt.zero_grad()
    model(torch.ones(2)).sum().backward()
    opt.step()
    assert torch.equal(model.weight, snapshots[1])
