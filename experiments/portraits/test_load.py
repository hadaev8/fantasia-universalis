import csv
from types import SimpleNamespace

import pytest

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
    answers = iter(['', '24 FPS', '', '-1', '24', '24', '24', '24', '24'])
    monkeypatch.setattr('builtins.input', lambda prompt: next(answers))
    out = tmp_path / 'samples.csv'
    load_test.measure(game, 123, load_test.time.monotonic(), out)
    with out.open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5 and rows[-1]['fps'] == '24' and rows[0]['private_MiB'] == '12000'
    assert load_test.summary(out)['fps'] == 24


def test_comparison(tmp_path):
    base, stress = tmp_path / 'base.csv', tmp_path / 'stress.csv'
    for path, extra in [(base, 0), (stress, 100)]:
        with path.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(load_test.COLUMNS)
            for i, fps in enumerate([20, 21, 1, 20, 75]):
                writer.writerow([180, 185+i*5, 8000, 10000+extra+i, 1000-extra-i, max(0, fps-extra/20)])
    report = load_test.comparison(base, stress)
    assert 'fps | 20.00 | 15.00 | -5.00 | -25.0%' in report
    assert 'private_MiB | 10002.00 | 10102.00 | +100.00' in report
    assert 'max_private_MiB | 10004.00 | 10104.00' in report
    assert 'min_free_MiB | 996.00 | 896.00' in report
    with pytest.raises(ValueError, match='different runs'):
        load_test.comparison(base, base)
    stress.write_text(','.join(load_test.COLUMNS) + '\n')
    with pytest.raises(ValueError, match='expected 5 samples'):
        load_test.comparison(base, stress)
