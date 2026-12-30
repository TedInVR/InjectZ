"""Exercise the production wiggle export block with synthetic camera renders."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'Reframe'))
sys.path.insert(0, str(root / 'SHARP'))
import SharedStereoFormats  # noqa: F401

module = ast.parse((root / 'SHARP/injectz_sharp_render.py').read_text())
block = next(n for n in module.body if isinstance(n, ast.If)
             and isinstance(n.test, ast.Attribute) and n.test.attr == 'wiggle_frames')
compiled = compile(ast.Module(body=[block], type_ignores=[]), 'wiggle-test', 'exec')

class Torch:
    float32 = 'float32'
    @staticmethod
    def tensor(value, dtype=None): return value
    @staticmethod
    def quantile(value, percentile): return np.quantile(value, percentile)

class Arguments:
    wiggle_stereo = False
    wiggle_stereo_separation = .04
    wiggle_pivot_request = None
    wiggle_motion = 'side'
    wiggle_zoom_strength = .05
    wiggle_frames = 60
    wiggle_fps = 24
    wiggle_border = 0
    wiggle_border_color = "#000000"
    wiggle_corners = 0
    wiggle_card_color = None
    wiggle_card_title = ''
    soften_depth_edges = False
    edge_soften_strength = 0
    export_wiggle_views = True
    no_wiggle_video = True

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    class Matrix:
        def __init__(self, values): self.value = np.array(values, dtype=float)
        def clone(self): return Matrix(self.value.copy())
        def __getitem__(self, index): return self.value[index]
        def __setitem__(self, index, value): self.value[index] = value
        def detach(self): return self
        def cpu(self): return self
        def numpy(self): return self.value
    env = dict(a=Arguments(), sys=sys, Path=Path, shutil=shutil, tempfile=tempfile, os=os,
               subprocess=subprocess, Image=Image, OUTDIR=folder, PHOTO=Path('test.jpg'),
               BASELINE=.06, left_img=Image.new('RGB', (40, 30), 'red'),
               right_img=Image.new('RGB', (40, 30), 'blue'), torch=Torch, R=None,
               world_to_camera=lambda rotation, center: center,
               render_frames_with_scene_distance=lambda *args, **kwargs: iter([0]),
               sp=None, K=Matrix([[100,0,20],[0,100,15],[0,0,1]]), original_w=40, W=40, H=30, injectz_far_clip=100,
               crop_shift=0, write_png=lambda rgb, path, w, h: Image.new('RGB', (w, h), 'green').save(path))
    exec(compiled, env)
    views = folder/'test_InjectZ_SHARP_Views_Baseline0.060'
    files = sorted(views.glob('*.png'))
    assert len(files) == 62
    assert files[0].name == 'view_0001.png' and files[-1].name == 'view_0062.png'
    with Image.open(files[0]) as first, Image.open(files[-1]) as last:
        assert first.size == last.size == (40, 30)
        assert first.getpixel((20, 15)) == (0, 128, 0)
        assert last.getpixel((20, 15)) == (0, 128, 0)
    # A chosen pivot uses a separately rendered common-overlap sequence,
    # leaving the ordinary still-eye images untouched.
    class Tensor:
        def __init__(self, value): self.value = np.asarray(value)
        def detach(self): return self
        def cpu(self): return self
        def numpy(self): return self.value
        def __getitem__(self, index): return self.value[index]
    class Splats:
        means = Tensor([[0, 0, 2]])
        opacities = Tensor([1])
    args = Arguments(); args.wiggle_frames = 4
    args.wiggle_pivot_request = folder/'pivot.request'
    args.wiggle_pivot_request.with_suffix('.response').write_text(json.dumps({'mode':'point','x':.5,'y':.5}))
    env.update(a=args, sp=Splats(), K=Matrix([[100,0,20],[0,100,15],[0,0,1]]),
               PHOTO=Path('pivot.jpg'), json=json, time=time)
    exec(compiled, env)
    pivot_views = sorted((folder/'pivot_InjectZ_SHARP_Views_Baseline0.060').glob('*.png'))
    assert len(pivot_views) == 6
    with Image.open(pivot_views[0]) as first, Image.open(pivot_views[-1]) as last:
        assert first.size == last.size == (40, 30)
    assert env['left_img'].size == env['right_img'].size == (40, 30)
    class PositiveDepths:
        def float(self): return np.array([2., 2., 2.])
    cameras = []
    def record_camera(rotation, center):
        cameras.append(center)
        return center
    args = Arguments(); args.wiggle_frames = 4; args.wiggle_motion = 'zoom'
    args.wiggle_zoom_strength = .1
    env.update(a=args, PHOTO=Path('zoom.jpg'), positive_z=PositiveDepths(), world_to_camera=record_camera)
    exec(compiled, env)
    assert len(cameras) == 6
    assert list(cameras[0]) == [0., 0., 0.]
    assert np.isclose(cameras[-1][2], .2)
    assert all(c[0] == c[1] == 0 for c in cameras)
    zoom_views = sorted((folder/'zoom_InjectZ_SHARP_Views_Baseline0.060').glob('*.png'))
    assert len(zoom_views) == 6
    with Image.open(zoom_views[0]) as first, Image.open(zoom_views[-1]) as last:
        assert first.size == last.size == (40, 30)
    # With a strong forward move, the circular path must travel as far
    # sideways as it moves forward, even when stereo baseline is small.
    cameras.clear()
    args = Arguments(); args.wiggle_frames = 6; args.wiggle_motion = 'circle'
    args.wiggle_zoom_strength = .2
    env.update(a=args, PHOTO=Path('circle.jpg'))
    exec(compiled, env)
    x_span = max(c[0] for c in cameras) - min(c[0] for c in cameras)
    z_span = max(c[2] for c in cameras) - min(c[2] for c in cameras)
    assert np.isclose(x_span, .4) and np.isclose(z_span, .4)
    # Rise moves the camera with no automatic principal-point shift.
    matrices = []
    def record_render(sp, views, matrix, width, height, **kwargs):
        matrices.append(matrix.value.copy())
        return iter([0])
    args = Arguments(); args.wiggle_frames = 6; args.wiggle_motion = 'rise'
    env.update(a=args, PHOTO=Path('rise.jpg'), render_frames_with_scene_distance=record_render)
    exec(compiled, env)
    assert len(matrices) == 8 and all(np.array_equal(m, env['K'].value) for m in matrices)
    # A selected rise pivot must request a point and actually reframe it.
    matrices.clear()
    args = Arguments(); args.wiggle_frames = 6; args.wiggle_motion = 'rise'
    args.wiggle_pivot_request = folder/'rise-pivot.request'
    args.wiggle_pivot_request.with_suffix('.response').write_text(json.dumps({'mode':'point','x':.5,'y':.5}))
    env.update(a=args, PHOTO=Path('rise-pivot.jpg'))
    exec(compiled, env)
    assert args.wiggle_pivot_request.exists()
    assert len(matrices) == 8 and any(not np.array_equal(m, env['K'].value) for m in matrices)
    assert all(m[1, 2] == env['K'].value[1, 2] for m in matrices), 'Rise must not shift the vertical view'

    assert not list(folder.glob('*.mp4'))
    if shutil.which('ffmpeg'):
        args = Arguments(); args.wiggle_frames = 4; args.no_wiggle_video = False; args.wiggle_stereo = True; args.wiggle_fps = 6
        args.export_wiggle_views = False; env['a'] = args; env['PHOTO'] = Path('test.jpg')
        exec(compiled, env)
        assert (folder/'test_InjectZ_SHARP_Wiggle_Baseline0.060.mp4').stat().st_size > 0
        assert (folder/'test_InjectZ_SHARP_StereoWiggle_Baseline0.060.mp4').stat().st_size > 0
        args.export_wiggle_views = True
        args.wiggle_stereo = False
        args.wiggle_motion = 'circle'
        args.wiggle_card_color = '#c68833'; args.wiggle_card_title = ''
        env['PHOTO'] = Path('combined.jpg')
        exec(compiled, env)
        combined = folder/'combined_InjectZ_SHARP_Views_Baseline0.060'
        assert len(list(combined.glob('view_*.png'))) == 6
        assert (folder/'combined_InjectZ_SHARP_Wiggle_Baseline0.060.mp4').stat().st_size > 0
        with Image.open(combined/'view_0001.png') as first:
            assert first.getpixel((0, 0)) == (198, 136, 51)
print('Views-only and video-only wiggle export paths passed.')
