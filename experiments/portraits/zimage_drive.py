"""Drive publishing and recovery for the full Z-Image run. No cloud credentials in this module."""
import hashlib
from pathlib import Path
import uuid


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verified(path):
    marker = path.with_name(path.name + '.sha256')
    return path.is_file() and marker.is_file() and digest(path) == marker.read_text().strip()


def publish(src, dst, *, rotate=False):
    import shutil
    checksum = digest(src)
    if dst.exists() and not rotate and verified(dst):
        if digest(dst) == checksum:
            return
        raise FileExistsError(dst)
    tmp = dst.with_name(dst.name + '.' + uuid.uuid4().hex + '.partial')
    shutil.copyfile(src, tmp)
    if digest(tmp) != checksum:
        raise IOError('Drive staging copy mismatch')
    tmp.replace(dst)
    dst.with_name(dst.name + '.sha256').write_text(checksum)
    if not verified(dst):
        raise IOError('Drive verification failed')


def restore(root, identity, model, optimizer):
    import torch
    candidates = []
    for slot in ('A', 'B'):
        path = root / f'resume-{slot}.pt'
        if not verified(path):
            continue
        state = torch.load(path, weights_only=True, map_location='cpu')
        if state['identity'] != identity:
            raise ValueError('Drive checkpoint belongs to another dataset or trainer')
        candidates.append((len(state['losses']), slot, state))
    if not candidates:
        return [], 'A'
    step, slot, state = max(candidates, key=lambda item: item[0])
    params = {k: p for k, p in model.named_parameters() if p.requires_grad}
    if state['params'].keys() != params.keys():
        raise ValueError('Adapter parameter mismatch')
    with torch.no_grad():
        for k, p in params.items():
            p.copy_(state['params'][k])
    optimizer.load_state_dict(state['optimizer'])
    print('Drive resumed at', step, flush=True)
    return state['losses'], 'B' if slot == 'A' else 'A'


def checkpoint(root, work, identity, model, optimizer, losses, slot, adapter):
    import torch
    path = work / 'resume.pt'
    params = {k: p.detach().cpu() for k, p in model.named_parameters() if p.requires_grad}
    torch.save(dict(identity=identity, params=params, optimizer=optimizer.state_dict(), losses=losses), path)
    step = len(losses)
    target = root / f'lora-{step:04}.safetensors'
    if verified(target) and digest(target) != digest(adapter):
        target = root / f'lora-{step:04}-{uuid.uuid4().hex[:8]}.safetensors'
    publish(adapter, target)
    publish(path, root / f'resume-{slot}.pt', rotate=True)
    print('Drive checkpoint', step, target.name, flush=True)
    return 'B' if slot == 'A' else 'A'


def drive_cells(nb, setup, source, launch, archive_hash, name):
    """Training notebook: mount, local work, alternating resume slots, verified export."""
    module = Path(__file__).read_text(encoding='utf-8').split('\ndef drive_cells(')[0]
    compile(module, 'zimage_drive.py', 'exec')
    intro = f'''# Fantasia Universalis · Z-Image Base · {name}
Training folder: {name}. Dataset: style-all.zip.
Rank 16, constant 0.0001, 3000 updates. Drive stores the LoRA at step 1 and every 100 steps, plus two rotating resume states.
Rerun this same notebook to continue. The VM will rebuild frozen embeddings and latents.'''
    mount = f'''from google.colab import drive
from pathlib import Path
import shutil, os, sys, subprocess, torch
assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(), 'Select a free T4'
if input('Confirm the training folder before mounting. Type CONFIRM: ') != 'CONFIRM':
    raise RuntimeError('Folder not confirmed')
drive.mount('/content/drive')
root = Path('/content/drive/MyDrive/FU-Portraits') / {name!r}
if not (root / 'style-all.zip').is_file():
    raise FileNotFoundError('Missing style-all.zip in ' + str(root))
work = Path('/content') / {name!r}
work.mkdir(exist_ok=True)
os.chdir(work)'''
    scripts = ("Path('zimage_drive.py').write_text(r'''" + module + "''', encoding='utf8')\n" +
               "Path('zimage_run.py').write_text(r'''" + source + "''', encoding='utf8')")
    stage = f'''from zimage_drive import digest, publish, verified
archive = work / 'style-all.zip'
result = root / {name + '.zip'!r}
if verified(result):
    raise RuntimeError('Verified result already exists. Do not start another run.')
shutil.copyfile(root / archive.name, archive)
if digest(archive) != {archive_hash!r}:
    raise ValueError('Wrong source archive. Use the ZIP generated with this notebook.')
print('Dataset verified', archive.stat().st_size)'''
    finish = f'''from zipfile import ZipFile
import json
bundle = work / result.name
with ZipFile(bundle) as z:
    assert z.testzip() is None and 'adapter.safetensors' in z.namelist()
    assert all(f'control-{{i}}.png' in z.namelist() for i in range(6))
    report = json.loads(z.read('run.json'))
    assert report['steps'] == len(report['losses']) == 3000
    assert report['dataset_sha256'] == {archive_hash!r}
publish(bundle, result)
print('Verified Drive result', result.name)
drive.flush_and_unmount()
print('Drive synced')
from IPython.display import Image, display
display(Image(filename=str(work / {name!r} / 'comparison.png')))'''
    return [nb.v4.new_markdown_cell(intro)] + [nb.v4.new_code_cell(c) for c in
        (mount, scripts, stage, setup.replace('from google.colab import files\n', ''), launch, finish)]
