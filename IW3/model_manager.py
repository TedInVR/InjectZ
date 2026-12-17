"""Check IW3 photo-model files and install missing ones in an isolated staging area.

Never overwrite an existing checkpoint or another conversion's files. The model
is loaded on CPU in staging so partial downloads and incompatible weights never
become installed checkpoints.
"""
import argparse
import contextlib
import hashlib
import inspect
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

MODEL_NAMES = ["DepthPro", "ZoeD_N", "ZoeD_K", "ZoeD_NK", "Any_S", "Any_B", "Any_L", "ZoeD_Any_N", "ZoeD_Any_K", "Any_V2_S", "Any_V2_B", "Any_V2_L", "Any_V2_N", "Any_V2_K", "Any_V2_N_S", "Any_V2_N_B", "Any_V2_N_L", "Any_V2_K_S", "Any_V2_K_B", "Any_V2_K_L", "Distill_Any_S", "Distill_Any_B", "Distill_Any_L", "Any_V3_Mono", "Any_V3_Mono_01", "DepthPro_S", "VDA_S", "VDA_B", "VDA_L", "VDA_Metric", "VDA_Metric_S", "VDA_Metric_B", "VDA_Metric_L", "VDA_Stream_S", "VDA_Stream_B", "VDA_Stream_L", "VDA_Stream_Metric_S", "VDA_Stream_Metric_B", "VDA_Stream_Metric_L"]
BASE = 'https://huggingface.co/'
MANUAL = {
 'Any_V2_B': ('depth-anything/Depth-Anything-V2-Base', 'depth_anything_v2_vitb.pth'),
 'Any_V2_L': ('depth-anything/Depth-Anything-V2-Large', 'depth_anything_v2_vitl.pth'),
 'Any_V2_N': ('depth-anything/Depth-Anything-V2-Metric-Hypersim-Large', 'depth_anything_v2_metric_hypersim_vitl.pth'),
 'Any_V2_N_L': ('depth-anything/Depth-Anything-V2-Metric-Hypersim-Large', 'depth_anything_v2_metric_hypersim_vitl.pth'),
 'Any_V2_K': ('depth-anything/Depth-Anything-V2-Metric-VKITTI-Large', 'depth_anything_v2_metric_vkitti_vitl.pth'),
 'Any_V2_K_L': ('depth-anything/Depth-Anything-V2-Metric-VKITTI-Large', 'depth_anything_v2_metric_vkitti_vitl.pth'),
 'Distill_Any_B': ('xingyang1/Distill-Any-Depth', 'base/model.safetensors'),
 'Distill_Any_L': ('xingyang1/Distill-Any-Depth', 'large/model.safetensors'),
}


def repository_for(name):
    if name.startswith(('Any_V3',)): return 'nagadomi_Depth-Anything-3_iw3_'
    if name.startswith(('Any_', 'Distill_', 'ZoeD_Any_')): return 'nagadomi_Depth-Anything_iw3_'
    if name.startswith('ZoeD_'): return 'nagadomi_ZoeDepth_iw3_'
    if name.startswith('DepthPro'): return 'nagadomi_ml-depth-pro_iw3_'
    return None


def model_info(name):
    from iw3.depth_model_factory import create_depth_model
    from iw3.hub_dir import HUB_MODEL_DIR
    try:
        model = create_depth_model(name)
        if not model.is_image_supported(): return {'state': 'video_only'}
        checkpoint = Path(model.get_model_path(name))
        if not checkpoint.is_file() or checkpoint.stat().st_size == 0:
            return {'state': 'missing'}
        prefix = repository_for(name)
        if not prefix:
            return {'state': 'unknown', 'reason': 'Supporting files cannot be checked for this model.'}
        hub = Path(HUB_MODEL_DIR)
        if not any((p / 'hubconf.py').is_file() for p in hub.glob(prefix + '*') if p.is_dir()):
            return {'state': 'missing'}
        # Some IW3 versions always load a depth anti-aliasing model as part of
        # these depth models, even when its UI checkbox is off. Discover the
        # installed version's filename instead of assuming every version is alike.
        module = inspect.getmodule(type(model))
        aa_models = getattr(module, 'AA_SUPPORTED_MODELS', ())
        aa_class = getattr(module, 'DepthAA', None)
        if name in aa_models and aa_class:
            try:
                aa_source = inspect.getsource(aa_class.load)
                names = re.findall(r'/(iw3_depth_aa_[A-Za-z0-9_.-]+\.pth)', aa_source)
                if names and not all((hub / 'checkpoints' / n).is_file() for n in names):
                    return {'state': 'missing'}
            except (OSError, TypeError):
                pass
        # Other optional dependencies may still be absent or damaged; opening the
        # model for conversion remains the definitive test.
        return {'state': 'present'}
    except (ValueError, KeyError, NotImplementedError, AttributeError, TypeError, OSError) as e:
        return {'state': 'unsupported', 'reason': str(e)}


def scan():
    return {name: model_info(name) for name in MODEL_NAMES}


def copy_new(source, destination):
    """Copy without modifying pre-existing files, even when another job runs."""
    if not source.exists(): return
    for src in source.rglob('*'):
        if src.is_symlink():
            # Hugging Face uses snapshot symlinks into its own blob cache.
            # Materialize only links that resolve to a regular staged file.
            resolved = src.resolve()
            if not resolved.is_relative_to(source.resolve()) or not resolved.is_file():
                continue
        rel = src.relative_to(source)
        if any(part in {'.locks', '__pycache__'} or part.endswith(('.lock', '.incomplete', '.partial')) for part in rel.parts):
            continue
        dst = destination / rel
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Link to a unique staging file in the target directory, then publish
            # atomically. No writer can replace an existing model or source file.
            fd, tmp = tempfile.mkstemp(prefix='.injectz-model-', dir=dst.parent)
            try:
                with os.fdopen(fd, 'wb') as output, src.open('rb') as stream:
                    shutil.copyfileobj(stream, output, 4 * 1024 * 1024)
                try:
                    os.link(tmp, dst)
                except FileExistsError:
                    pass
            finally:
                os.unlink(tmp)


def install(name, source_root, cache_root):
    if name not in MODEL_NAMES: raise ValueError('Unknown model.')
    source_root, cache_root = Path(source_root), Path(cache_root)
    configured_home = os.environ.get('NUNIF_HOME')
    final_models = (Path(configured_home).expanduser() / 'iw3' / 'pretrained_models'
                    if configured_home else source_root / 'iw3' / 'pretrained_models')
    cache_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='InjectZ-model-', dir=cache_root) as tmp:
        tmp = Path(tmp)
        os.environ['NUNIF_HOME'] = str(tmp / 'nunif')
        os.environ['TORCH_HOME'] = str(tmp / 'torch')
        os.environ['HF_HOME'] = str(tmp / 'huggingface')
        os.environ['HF_HUB_OFFLINE'] = '0'
        os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
        from iw3.depth_model_factory import create_depth_model
        model = create_depth_model(name)
        if not model.is_image_supported():
            raise ValueError('This model is for video and cannot generate a photo depth map.')
        if name in MANUAL:
            repo, filename = MANUAL[name]
            destination = Path(model.get_model_path(name))
            destination.parent.mkdir(parents=True, exist_ok=True)
            url = BASE + repo + '/resolve/main/' + filename
            print('Downloading official weights for ' + name, flush=True)
            urllib.request.urlretrieve(url, destination)
        print('Preparing and checking ' + name + ' on CPU. This may take several minutes.', flush=True)
        # The normal IW3 loading code downloads necessary repository and model
        # dependencies into staging. It may reject unsupported runtime versions.
        model.load(gpu=-1)
        checkpoint = Path(model.get_model_path(name))
        if not checkpoint.is_file() or checkpoint.stat().st_size == 0:
            raise RuntimeError('IW3 did not create the expected model file; nothing was installed.')
        del model
        existing = final_models / 'hub' / 'checkpoints' / checkpoint.name
        if existing.exists():
            def digest(file):
                h = hashlib.sha256()
                with file.open('rb') as stream:
                    for block in iter(lambda: stream.read(4 * 1024 * 1024), b''): h.update(block)
                return h.digest()
            if existing.stat().st_size != checkpoint.stat().st_size or digest(existing) != digest(checkpoint):
                raise RuntimeError('An existing model file differs from the verified download. It was not replaced: ' + str(existing))
        print('Installing verified model files without replacing existing files.', flush=True)
        copy_new(tmp / 'nunif' / 'iw3' / 'pretrained_models', final_models)
        copy_new(tmp / 'torch', cache_root / 'torch')
        copy_new(tmp / 'huggingface', cache_root / 'huggingface')
    print('Model preparation finished. Inject Z will recheck the installation.', flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action', choices=('scan', 'install'))
    p.add_argument('--model')
    p.add_argument('--source-root')
    p.add_argument('--cache-root')
    a=p.parse_args()
    if a.action == 'scan':
        with contextlib.redirect_stdout(sys.stderr): result=scan()
        print(json.dumps(result))
    else:
        if not a.model or not a.source_root or not a.cache_root: p.error('Missing install arguments')
        install(a.model, a.source_root, a.cache_root)

if __name__ == '__main__': main()
