"""Model status and staged installation, without network, GPU, or macOS."""
import importlib.util
import os
import sys
import tempfile
import types
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('model_manager',root/'IW3/model_manager.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Model:
    def __init__(self,name): self.name=name
    def is_image_supported(self): return self.name!='VDA_S'
    def get_model_path(self,name): return Path(os.environ['TEST_HUB'])/'checkpoints'/('depth_anything_v2_vitl.pth' if name=='Any_V2_L' else name+'.pth')
    def load(self,gpu):
        assert gpu==-1
        h=Path(os.environ['TEST_HUB']);(h/'checkpoints').mkdir(parents=True,exist_ok=True)
        c=self.get_model_path(self.name)
        if not c.exists(): c.write_bytes(b'verified model')
        p=h/'nagadomi_Depth-Anything_iw3_main';p.mkdir();(p/'hubconf.py').write_text('verified repository')
        return self
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);hub=root/'source'/'iw3'/'pretrained_models'/'hub';hub.mkdir(parents=True)
    package=types.ModuleType('iw3');package.__path__=[]
    factory=types.ModuleType('iw3.depth_model_factory')
    factory.create_depth_model=lambda n: Model(n) if n in m.MODEL_NAMES else (_ for _ in ()).throw(ValueError('unsupported'))
    hubmod=types.ModuleType('iw3.hub_dir');hubmod.HUB_MODEL_DIR=str(hub)
    with patch.dict(sys.modules, {'iw3':package,'iw3.depth_model_factory':factory,'iw3.hub_dir':hubmod}), patch.dict(os.environ, {'TEST_HUB':str(hub)}):
        assert m.model_info('Any_V2_L')['state']=='missing'
        assert m.model_info('VDA_S')['state']=='video_only'
        (hub/'checkpoints').mkdir();(hub/'checkpoints'/'depth_anything_v2_vitl.pth').write_bytes(b'checkpoint')
        assert m.model_info('Any_V2_L')['state']=='missing'  # repository missing
        repo=hub/'nagadomi_Depth-Anything_iw3_main';repo.mkdir();(repo/'hubconf.py').write_text('repo')
        assert m.model_info('Any_V2_L')['state']=='present'
    source=root/'stage';source.mkdir(); (source/'new').write_text('new');(source/'old').write_text('replace')
    target=root/'target';target.mkdir(); (target/'old').write_text('keep')
    (source/'link').symlink_to('new')
    (source/'outside').symlink_to('/etc/passwd')
    m.copy_new(source,target)
    assert (target/'old').read_text()=='keep' and (target/'new').read_text()=='new'
    assert (target/'link').read_text()=='new' and not (target/'outside').exists()
    assert 'Any_V2_L' in m.MANUAL and m.MANUAL['Any_V2_L'][1]=='depth_anything_v2_vitl.pth'
print('Missing/present/video-only status and non-overwriting staging passed.')

# Exercise an end-to-end manual-license model install with a fake loader and
# downloader; ensure a different existing checkpoint is never overwritten.
class StagedModel:
    def is_image_supported(self): return True
    def get_model_path(self, name):
        return Path(os.environ['NUNIF_HOME'])/'iw3/pretrained_models/hub/checkpoints/depth_anything_v2_vitl.pth'
    def load(self, gpu):
        assert gpu == -1
        assert self.get_model_path('Any_V2_L').read_bytes() == b'good weights'
        hub=self.get_model_path('Any_V2_L').parent.parent
        repo=hub/'nagadomi_Depth-Anything_iw3_main';repo.mkdir(parents=True)
        (repo/'hubconf.py').write_text('repository')
        return self
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); source=root/'source'; cache=root/'cache'; source.mkdir()
    pkg=types.ModuleType('iw3'); pkg.__path__=[]
    factory=types.ModuleType('iw3.depth_model_factory');factory.create_depth_model=lambda name: StagedModel()
    def fetch(url, dest):
        assert url.endswith('/depth_anything_v2_vitl.pth')
        Path(dest).write_bytes(b'good weights')
    with patch.dict(sys.modules, {'iw3':pkg, 'iw3.depth_model_factory':factory}), patch('urllib.request.urlretrieve', fetch), patch.dict(os.environ, {}, clear=False):
        os.environ.pop('NUNIF_HOME',None)
        m.install('Any_V2_L',source,cache)
        checkpoint=source/'iw3/pretrained_models/hub/checkpoints/depth_anything_v2_vitl.pth'
        assert checkpoint.read_bytes()==b'good weights'
        assert (source/'iw3/pretrained_models/hub/nagadomi_Depth-Anything_iw3_main/hubconf.py').is_file()
        checkpoint.write_bytes(b'different existing weights')
        os.environ.pop('NUNIF_HOME',None)
        try: m.install('Any_V2_L',source,cache)
        except RuntimeError as e: assert 'not replaced' in str(e)
        else: raise AssertionError('Different existing weights must not be replaced')
        assert checkpoint.read_bytes()==b'different existing weights'
print('Staged model installation and conflict protection passed.')
