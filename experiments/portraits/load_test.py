"""P1.3: scale the pilot pool, not the number of simultaneously drawn layers."""
import csv
import shutil
import time
from collections import defaultdict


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
        writer.writerow(['load_seconds', 'elapsed_seconds', 'working_set_MiB', 'private_MiB', 'free_MiB', 'fps'])
        for i in range(5):
            time.sleep(5)
            if not game.alive(pid):
                raise RuntimeError('Game exited during benchmark')
            rss, private = game.memory_mb(pid), game.private_mb(pid)
            if not rss or not private:
                raise RuntimeError('Cannot read game memory')
            free, _ = game.free_memory_mb()
            elapsed = round(time.monotonic() - started, 2)
            fps = int(input(f'Sample {i+1}/5: FPS shown at top left? '))
            writer.writerow([seconds, elapsed, rss, private, free, fps])
            stream.flush()
    print('Saved', output, '— stop the probe before the next run.')
