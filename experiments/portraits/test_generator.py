import json
from zipfile import ZipFile

import pytest
from PIL import Image

import generator


def test_style_archive(tmp_path):
    archive = tmp_path / 'style.zip'
    manifest = tmp_path / 'sources.csv'
    rows = ['file,source,caption,cleared']
    for i in range(15):
        Image.new('RGB', (1024, 1024), (i, 0, 0)).save(tmp_path / f'{i}.png')
        rows.append(f'{i}.png,private reference,person {i},yes')
    for invalid in [rows[:-1], rows[:-1] + [rows[1]], rows[:-1] + [rows[-1].replace('yes', 'no')]]:
        manifest.write_text('\n'.join(invalid))
        with pytest.raises(ValueError):
            generator.prepare(tmp_path, archive)
        assert not archive.exists()
    manifest.write_text('\n'.join(rows))
    generator.prepare(tmp_path, archive)
    with ZipFile(archive) as z:
        assert len(z.namelist()) == 16
        meta = [json.loads(line) for line in z.read('style/metadata.jsonl').splitlines()]
        assert len(meta) == 15 and meta[0]['text'] == 'fupaint, person 0'
        for item in meta:
            with Image.open(z.open('style/' + item['file_name'])) as im:
                assert im.size == (512, 512) and not im.info


def test_control_changes_only_trigger(tmp_path, monkeypatch):
    calls = []
    def fake(pipe, prompt, seed, **kwargs):
        calls.append((pipe, prompt, seed, kwargs))
        return Image.new('RGB', (512, 512))
    monkeypatch.setattr(generator, 'render', fake)
    generator.compare(object(), tmp_path)
    assert len(calls) == 6
    for on, off in zip(calls[::2], calls[1::2]):
        assert on == (off[0], 'fupaint, ' + off[1], *off[2:])
