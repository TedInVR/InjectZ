"""Verify color framing follows both output paths and preserves source pixels."""
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'Reframe'))
from SharedStereoFormats import finish_eye
img = Image.new('RGB', (100, 80), (30, 140, 230))
before = img.tobytes()
framed = finish_eye(img, 5, 5, '#e31842')
assert img.tobytes() == before
assert framed.getpixel((0, 0)) == (227, 24, 66)
assert framed.getpixel((50, 40)) == (30, 140, 230)
assert finish_eye(img, 5, 0).getpixel((0, 0)) == (0, 0, 0)
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    pair = Image.new('RGB', (200, 80), (30, 140, 230)); pair.save(d/'sbs.png')
    subprocess.run([sys.executable, str(root/'Reframe/SharedStereoFormats.py'), str(d/'sbs.png'), '--output-prefix', str(d/'out'), '--depth-token', 'x', '--border-percent', '5', '--border-color', '#e31842', '--formats', 'Parallel', 'Anaglyph_Dubois', 'LeftEye'], check=True)
    for name in ('Parallel', 'Anaglyph_Dubois', 'LeftEye'):
        with Image.open(d/('out_'+name+'_Depthx.png')) as output:
            assert output.getpixel((0, 0)) == (227, 24, 66), name
    work = d/'work'; (work/'Exports/RIGHT').mkdir(parents=True)
    img.save(d/'left.png'); img.save(work/'Exports/RIGHT/right.png')
    subprocess.run([sys.executable, str(root/'Reframe/FinishSingleRight.py'), str(work), str(d/'left.png'), '--pan', '.04', '--allow-window-violations', '--border-percent', '5', '--border-color', '#e31842', '--formats', 'Parallel'], check=True)
    with Image.open(d/'left_InjectZ_Reframe_Parallel_Depth0.0400.png') as output:
        assert output.getpixel((0, 0)) == (227, 24, 66)
print('Color borders, anaglyph, source preservation and Reframe forwarding passed.')
