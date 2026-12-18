"""Verify the separate video preset mapping without requiring macOS or a GPU."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('video_gui',root/'IW3/video_gui.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Control:
    def __init__(self): self.value = ''
    def FindString(self,value): return -1
    def SetStringSelection(self,value): self.value=value
    def SetValue(self,value): self.value=value
    def GetValue(self): return self.value
frame=SimpleNamespace()
for name in list(mod.FRAME_CHOICES)+list(mod.CHECKS)+['sld_ipd_offset']: setattr(frame,name,Control())
frame.grp_video=SimpleNamespace(**{name:Control() for name in mod.VIDEO_CHOICES})
frame.update_controls=lambda:None
mod.set_best_depth(frame)
for name,value in mod.FRAME_CHOICES.items(): assert getattr(frame,name).GetValue()==value
for name,value in mod.VIDEO_CHOICES.items(): assert getattr(frame.grp_video,name).GetValue()==value
for name,value in mod.CHECKS.items(): assert getattr(frame,name).GetValue() is value
assert frame.sld_ipd_offset.GetValue()==1
class Reject(Control):
    def SetValue(self,value): pass
frame.cbo_depth_model=Reject()
try: mod.set_best_depth(frame)
except RuntimeError as e: assert 'cbo_depth_model' in str(e)
else: raise AssertionError('Unsupported model must not be silently substituted')
print('Best Depth mapping and unsupported model rejection passed.')

# Existing named presets must never be overwritten during migration.
import tempfile
with tempfile.TemporaryDirectory() as directory:
    folder=Path(directory)
    existing=folder/'Best Depth.cfg'
    existing.write_text('user settings')
    mod.ensure_best_depth_preset(SimpleNamespace(), folder)
    assert existing.read_text() == 'user settings'
assert mod.FRAME_CHOICES['cbo_divergence']=='1.7'
assert mod.FRAME_CHOICES['cbo_inpaint_max_width']==''
print('Best Depth values and existing preset preservation passed.')
