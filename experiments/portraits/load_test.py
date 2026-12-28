"""P1.3: scale the pilot pool, not the number of simultaneously drawn layers."""
import argparse
import csv
import math
import shutil
import time
from collections import defaultdict
from pathlib import Path
from statistics import median


COLUMNS = ['load_seconds', 'elapsed_seconds', 'working_set_MiB', 'private_MiB', 'free_MiB', 'fps']
SAMPLES = 5


def expand(directory, pictures):
    # Hair has no source art yet. Budget its 42 RGBA textures as extra coats.
    targets = {'skin': 272, 'clothes': 60 + 42, 'whole': 64}
    pools = defaultdict(list)
    for group, sex, n in pictures:
        kind = 'skin' if group.endswith('-skin') else 'clothes' if '-' in group else 'whole'
        pools[kind].append((group, sex, n))
    for kind, count in targets.items():
        originals = pools[kind]
        if not originals or len(originals) > count:
            raise ValueError(f'Expected 1 to {count} pilot pictures for {kind}')
        next_id = defaultdict(int)
        for group, sex, n in originals:
            next_id[group, sex] = max(next_id[group, sex], n + 1)
        for i in range(count - len(originals)):
            group, sex, src = originals[i % len(originals)]
            dst = next_id[group, sex]
            next_id[group, sex] += 1
            for suffix in ('.dds', '_mask.dds') if kind == 'skin' else ('.dds',):
                shutil.copyfile(directory / f'{group}_{sex}_{src}{suffix}', directory / f'{group}_{sex}_{dst}{suffix}')
            pictures.append((group, sex, dst))


def measure(game, pid, started, output):
    """Use the same visible-map milestone for both runs; the game logs it too early."""
    input('Press Enter when the map is visible and the loading screen has gone. ')
    seconds = round(time.monotonic() - started, 2)
    with output.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for i in range(SAMPLES):
            time.sleep(5)
            if not game.alive(pid):
                raise RuntimeError('Game exited during benchmark')
            rss, private = game.memory_mb(pid), game.private_mb(pid)
            if not rss or not private:
                raise RuntimeError('Cannot read game memory')
            free, _ = game.free_memory_mb()
            elapsed = round(time.monotonic() - started, 2)
            while True:
                fps = input(f'Sample {i+1}/{SAMPLES}: FPS shown at top left? ').strip()
                if fps.isdecimal():
                    break
                print('Enter the number only, e.g. 24.')
            writer.writerow([seconds, elapsed, rss, private, free, fps])
            stream.flush()
    print('Saved', output, '— stop the probe before the next run.')


def summary(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f'{path}: expected the --measure CSV header')
        rows = list(reader)
    if len(rows) != SAMPLES:
        raise ValueError(f'{path}: expected {SAMPLES} samples, got {len(rows)}')
    data = {}
    for key in COLUMNS:
        try:
            values = [float(row[key]) for row in rows]
        except (TypeError, ValueError) as exc:
            raise ValueError(f'{path}: missing or invalid {key}') from exc
        if not all(math.isfinite(v) and v >= 0 for v in values):
            raise ValueError(f'{path}: invalid {key}')
        data[key] = values
    times = data['elapsed_seconds']
    if len(set(data['load_seconds'])) != 1 or times[0] < data['load_seconds'][0] or times != sorted(times):
        raise ValueError(f'{path}: inconsistent sample times')
    if not all(data['working_set_MiB']) or not all(data['private_MiB']):
        raise ValueError(f'{path}: missing process memory readings')
    result = {k: median(v) for k, v in data.items() if k != 'elapsed_seconds'}
    result['max_private_MiB'] = max(data['private_MiB'])
    result['min_free_MiB'] = min(data['free_MiB'])
    return result


def comparison(base, stress):
    if base.samefile(stress):
        raise ValueError('Supply two different runs')
    before, after = summary(base), summary(stress)
    lines = ['Metric | fu_play | Stress | Difference | Change', '---|---:|---:|---:|---:']
    for key, old in before.items():
        new = after[key]
        delta = new - old
        change = f'{delta / old:+.1%}' if old else 'n/a'
        lines.append(f'{key} | {old:.2f} | {new:.2f} | {delta:+.2f} | {change}')
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Compare two complete --measure runs (stress minus baseline).')
    parser.add_argument('baseline', type=Path)
    parser.add_argument('stress', type=Path)
    args = parser.parse_args()
    try:
        print(comparison(args.baseline, args.stress))
    except (ValueError, OSError) as error:
        parser.error(str(error))
