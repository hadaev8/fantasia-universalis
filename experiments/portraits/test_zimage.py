import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image

import zimage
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
