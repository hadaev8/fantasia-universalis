from pathlib import Path
from types import ModuleType, SimpleNamespace
from zipfile import ZipFile

import pytest
from PIL import Image

torch = pytest.importorskip('torch')
nb = pytest.importorskip('nbformat')


def notebook():
    book = nb.read(Path(__file__).with_name('train_klein.ipynb'), 4)
    nb.validate(book)
    return book


@pytest.fixture
def k():
    module = ModuleType('klein_cells')
    for cell in notebook().cells:
        if cell.cell_type == 'code' and cell.id not in ('install', 'mount', 'run'):
            exec(compile(cell.source, cell.id, 'exec'), vars(module))
    return module


def test_colab_standalone(tmp_path, k):
    book = notebook()
    transform = pytest.importorskip('IPython.core.inputtransformer2').TransformerManager()
    assert book.metadata.colab.private_outputs and book.metadata.colab.gpuType == 'T4'
    for cell in book.cells:
        if cell.cell_type == 'code':
            assert not cell.outputs and cell.execution_count is None
            assert not any(s in cell.source for s in ('train_klein.py', 'subprocess', '%run', 'import train_klein'))
            compile(transform.transform_cell(cell.source), cell.id, 'exec')
    calls = []
    k.root = tmp_path
    k.drive = SimpleNamespace(flush_and_unmount=lambda: calls.append('sync'))
    k.run_session = lambda *args: calls.append(args)
    run = book.cells[-1].source
    exec(run, vars(k))
    full = tmp_path / 'full'
    assert calls == [(full, 3000), 'sync'] and k.checkpoint_images == 500
    assert k.batch_size == 4 and k.recovery_images == 100
    k.smoke = True
    calls.clear()
    exec(run, vars(k))
    assert calls[0][1:] == (8, 8) and calls[0][0] != full
    assert calls[1:] == [(full, 3000), 'sync']
    full.mkdir()
    (full / 'resume-B.pt').touch()
    calls.clear()
    exec(run, vars(k))
    assert calls == [(full, 3000), 'sync']


def test_crop_resume_and_mask(k):
    z = torch.arange(48).repeat(128, 32, 1)
    data = [(z, z[0].byte(), torch.tensor(i)) for i in range(5)]
    all_samples = list(k.samples(data, 0, 10, 512))
    assert {int(x[2]) for x in all_samples[:5]} == set(range(5))
    assert len({int(x[0][0, 0, 0]) for x in all_samples}) > 1
    for (crop, mask, text), other in zip(k.samples(data, 3, 10, 512), all_samples[3:], strict=True):
        assert crop.shape == (128, 32, 32)
        w = 1 + crop[0].float() * (0.25 / 255)
        assert torch.allclose(mask, w / w.mean())
        assert torch.equal(crop, other[0]) and text == other[2]


def test_cache_and_pixels(tmp_path, k):
    with ZipFile(tmp_path / 'tiny.zip', 'w') as z:
        for key, mode in [('painting', 'RGB'), ('mask', 'L')]:
            with z.open(key, 'w') as f:
                Image.new(mode, (2654, 440), 'white').save(f, 'PNG')
    with ZipFile(tmp_path / 'tiny.zip') as z:
        x, mask = k.pixels(z, dict(file='painting', mask='mask'), 512)
        assert x.shape == (1, 3, 512, 3088) and mask.shape == (32, 193)
        assert x.min() == 1 and mask.min() == 255
    path = tmp_path / 'shard.pt'
    assert k.cache_file(tmp_path, path, lambda: 1) == 1
    assert k.cache_file(tmp_path, path, lambda: 2) == 1
    path.write_bytes(b'broken')
    assert k.cache_file(tmp_path, path, lambda: 3) == 3


@pytest.mark.parametrize('nf4', [False, True])
def test_real_flux_model(tmp_path, nf4, k):
    diffusers = pytest.importorskip('diffusers')
    peft = pytest.importorskip('peft')
    if nf4:
        if not torch.cuda.is_available():
            pytest.skip('NF4 GPU check')
        pytest.importorskip('bitsandbytes')
    torch.manual_seed(0)
    def tiny():
        return diffusers.Flux2Transformer2DModel(in_channels=128, num_layers=1, num_single_layers=1,
            num_attention_heads=2, attention_head_dim=64, axes_dims_rope=(16, 16, 16, 16),
            joint_attention_dim=128, guidance_embeds=False)
    base = tiny()
    base.save_pretrained(tmp_path / 'base')
    def model():
        if nf4:
            return k.make_model(4, tmp_path / 'base')
        return k.attach(type(base).from_pretrained(tmp_path / 'base'), 4)
    m = model()
    data = [(torch.randn(128, 16, 24), None, torch.randn(32, 128)) for _ in range(3)]
    batches = []
    def check_batch(module, inputs, kwargs):
        n = kwargs['hidden_states'].shape[0]
        assert kwargs['timestep'].shape == (n,)
        assert all(kwargs[key].shape[0] == n for key in ['encoder_hidden_states', 'img_ids', 'txt_ids'])
        batches.append(n)
    m.register_forward_pre_hook(check_batch, with_kwargs=True)
    args = SimpleNamespace(batch_size=4, target=7, interval=500, out=tmp_path)
    config = dict(side=256, lr=1e-4)
    assert k.recover(tmp_path, config) == (None, 'A')
    k.train(m, data, config, args, tmp_path, None, 'A')
    state, slot = k.recover(tmp_path, config)
    assert batches == [4, 3]
    assert (state['seen'], state['steps'], slot) == (7, 2, 'A')
    export = tmp_path / 'klein-000007.safetensors'
    assert k.valid(export)
    base.load_lora_adapter(str(export), prefix='transformer', adapter_name='default')
    saved = peft.get_peft_model_state_dict(base)
    assert len(saved) == 12 and any(v.count_nonzero() for name, v in saved.items() if 'lora_B' in name)
    assert all(torch.equal(saved[n], v.cpu()) for n, v in peft.get_peft_model_state_dict(m).items())
    args.target, args.batch_size = 9, 1
    k.train(model(), data, config, args, tmp_path, state, slot)
    assert k.recover(tmp_path, config)[0]['steps'] == 4
    with pytest.raises(ValueError):
        k.recover(tmp_path, dict(config, lr=0.1))
    (tmp_path / 'resume-B.pt').write_bytes(b'bad')
    assert k.recover(tmp_path, config)[0]['seen'] == 8
    assert not (tmp_path / 'klein-000008.safetensors').exists()
    (tmp_path / 'resume-A.pt').write_bytes(b'bad')
    with pytest.raises(RuntimeError):
        k.recover(tmp_path, config)


def test_tiled_panorama_cache(tmp_path, monkeypatch, k):
    d = pytest.importorskip('diffusers')
    if not torch.cuda.is_available():
        pytest.skip('CUDA VAE test')
    vae = d.AutoencoderKLFlux2(block_out_channels=(16,) * 4, norm_num_groups=4,
                               sample_size=512, layers_per_block=1, mid_block_add_attention=False)
    monkeypatch.setattr(d.AutoencoderKLFlux2, 'from_pretrained', lambda *a, **kw: vae)
    monkeypatch.setattr(k, 'encode_text', lambda rows: {'city': torch.zeros(512, 7680)})
    rows = [dict(file='image.jpg', caption='city')]
    with ZipFile(tmp_path / 'test.zip', 'w') as z:
        with z.open('image.jpg', 'w') as f:
            Image.new('RGB', (2654, 440), 'tan').save(f, 'JPEG')
    with ZipFile(tmp_path / 'test.zip') as z:
        [(latent, mask, text)] = k.features(z, rows, 512, tmp_path / 'cache', tmp_path)
        assert latent.shape == (128, 32, 193) and mask is None and text.shape == (512, 7680)
        x, _ = k.pixels(z, rows[0], 512)
        with torch.no_grad():
            ref = d.Flux2KleinPipeline._encode_vae_image(SimpleNamespace(vae=vae,
                _patchify_latents=d.Flux2KleinPipeline._patchify_latents), x.cuda(), None)
        torch.testing.assert_close(latent, ref[0].half().cpu())
    assert torch.equal(k.features(None, rows, 512, tmp_path / 'cache', tmp_path)[0][0], latent)
