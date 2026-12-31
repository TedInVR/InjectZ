"""Target estimates for IW3 and Reframe, without requiring Mac or a GPU."""
import importlib.util
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[2]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj

iw3=load('injectz_iw3',root/'IW3/photo_iw3.py')
measure=load('parallax',root/'Reframe/ParallaxMeasure.py')
class Tensor:
    def __init__(self,a): self.a=np.asarray(a,dtype=np.float32);self.shape=self.a.shape;self.ndim=self.a.ndim
    def detach(self):return self
    def float(self):return self
    def cpu(self):return self
    def numpy(self):return self.a
for w,h in [(1000,600),(600,1000)]:
    d=Tensor(np.linspace(0,.8,1000).reshape(1,1,20,50))
    for target in [0,2,3,5,7,9,50]:
        args=SimpleNamespace(method='forward_inpaint')
        result=iw3.target_divergence(d,SimpleNamespace(shape=(1,3,h,w)),args,target)
        spread=np.percentile(d.a,[99.5])[0]-np.percentile(d.a,[.5])[0]
        assert abs(result*max(w,h)/w*spread-target)<1e-5
try:iw3.target_divergence(Tensor(np.ones((1,1,10,10))),SimpleNamespace(shape=(1,3,100,100)),SimpleNamespace(method='forward_inpaint'),3)
except ValueError:pass
else:raise AssertionError('Flat depth should be rejected')
# Exercise the same source-injection seam used by the installed IW3 runtime.
with tempfile.TemporaryDirectory() as td:
    source=Path(td)/'fake_utils.py'
    source.write_text('def get_mapper(name):\n    return lambda x: x\n\ndef apply_divergence(depth, im, args):\n    depth = get_mapper(args.mapper)(depth)\n    if args.method == "NULL":\n        return None\n    return args.divergence\n')
    fake=load('fake_utils',source)
    iw3.install_guard(fake,protected=False,target=5.0)
    args=SimpleNamespace(method='forward_inpaint',mapper='none',divergence=1.0)
    value=fake.apply_divergence(Tensor(np.linspace(0,1,100).reshape(1,1,10,10)),SimpleNamespace(shape=(1,3,600,1000)),args)
    assert abs(value-5/.99)<.0001, value

rng=np.random.default_rng(12);a=rng.integers(0,256,(400,600),dtype=np.uint8);b=np.zeros_like(a)
for y in range(400):
    shift=4 if y<200 else 22
    b[y,shift:]=a[y,:-shift]
result=measure.estimate_disparity(Image.fromarray(a),Image.fromarray(b))
assert abs(result['percent']-3)<.2, result
try:measure.estimate_disparity(Image.new('L',(600,400)),Image.new('L',(600,400)))
except ValueError:pass
else:raise AssertionError('Blank stereo pair should be rejected')
print('IW3 target math and Reframe confidence-filtered disparity measurement passed.')
