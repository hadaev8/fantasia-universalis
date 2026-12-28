import csv
from types import SimpleNamespace

import load_test


def test_pool(tmp_path):
    pictures = [('a-skin', 'm', 0), ('a-skin', 'm', 1), ('b-skin', 'm', 0),
                ('coat-common', 'm', 0), ('coat-noble', 'm', 0), ('c', 'm', 0), ('c', 'f', 0)]
    for g, s, n in pictures:
        (tmp_path / f'{g}_{s}_{n}.dds').write_bytes(b'art')
        if g.endswith('-skin'):
            (tmp_path / f'{g}_{s}_{n}_mask.dds').write_bytes(b'mask')
    load_test.expand(tmp_path, pictures)
    assert len(pictures) == len(set(pictures)) == 438
    assert len(list(tmp_path.glob('*_mask.dds'))) == 272
    for g, s, n in pictures:
        assert (tmp_path / f'{g}_{s}_{n}.dds').read_bytes() == b'art'
        if g.endswith('-skin'):
            assert (tmp_path / f'{g}_{s}_{n}_mask.dds').read_bytes() == b'mask'


def test_measure(tmp_path, monkeypatch):
    game = SimpleNamespace(alive=lambda pid: True, memory_mb=lambda pid: 9000, private_mb=lambda pid: 12000,
                           free_memory_mb=lambda: (1000, 3000))
    monkeypatch.setattr(load_test.time, 'sleep', lambda _: None)
    monkeypatch.setattr('builtins.input', lambda prompt: '24')
    out = tmp_path / 'samples.csv'
    load_test.measure(game, 123, load_test.time.monotonic(), out)
    with out.open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5 and rows[-1]['fps'] == '24' and rows[0]['private_MiB'] == '12000'
