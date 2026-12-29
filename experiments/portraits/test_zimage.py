import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image

import zimage
import zimage_drive as drive
import zimage_run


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
    assert Path(zimage_run.__file__).read_text(encoding='utf-8') in obj.cells[3].source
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
    assert len(obj.cells) == 7 and obj.metadata.colab.gpuType == 'T4'
    assert "drive.mount('/content/drive')" in obj.cells[1].source
    assert 'input(' not in obj.cells[1].source and 'CONFIRM' not in obj.cells[1].source
    assert drive.digest(archive) in obj.cells[3].source
    assert 'str(root)' in obj.cells[5].source and 'files.download' not in obj.cells[5].source
    assert 'drive.flush_and_unmount()' in obj.cells[6].source
    monkeypatch.chdir(tmp_path)
    exec(obj.cells[2].source, {'Path': Path})
    assert Path('zimage_run.py').read_bytes().replace(b'\r\n', b'\n') == Path(zimage_run.__file__).read_bytes().replace(b'\r\n', b'\n')
    compile(Path('zimage_drive.py').read_text(encoding='utf8'), 'embedded', 'exec')
    order = list(zimage_run.sample_order(1838, 3000))
    assert sorted(order[:1838]) == list(range(1838)) and len(order) == 3000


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
