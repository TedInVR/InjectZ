"""Check L/R/L guide geometry and the public export path."""
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from unittest.mock import patch

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'Reframe'))
from SharedStereoFormats import output_image

left = Image.new('RGB', (1000, 800), (110, 20, 20))
right = Image.new('RGB', (1000, 800), (20, 20, 110))
recorded_labels = []
original_text = ImageDraw.ImageDraw.text
def record_text(draw, xy, text, *args, **kwargs):
    recorded_labels.append(text)
    return original_text(draw, xy, text, *args, **kwargs)
with patch.object(ImageDraw.ImageDraw, 'text', record_text):
    out = output_image(left, right, 'Left_Right_Left')
assert recorded_labels == ['L/R PARALLEL VIEW', 'R/L CROSSVIEW'], recorded_labels
border, guide, chip = 16, 40, 1032
assert out.size == (chip * 3, 912)
for i, expected in enumerate(((110, 20, 20), (20, 20, 110), (110, 20, 20))):
    assert out.getpixel((i * chip + border, guide + border)) == expected
    assert out.getpixel((i * chip + chip // 2, guide // 2)) == (0, 0, 0)
    assert out.getpixel((i * chip, guide // 2)) == (255, 255, 255)
    assert out.getpixel((i * chip, guide + border)) == (0, 0, 0)
for i in range(3):
    band = np.asarray(out.crop((i * chip, 872, (i + 1) * chip, 912)))
    xs = np.nonzero(np.any(band < 128, axis=2))[1]
    if i == 1:
        assert len(xs) == 0, 'Center view must have no label'
    else:
        assert len(xs) > 0
        assert abs((xs.min() + xs.max()) / 2 - chip // 2) <= 2
        assert xs.min() > 0 and xs.max() < chip - 1
assert out.getpixel((chip // 2 + 6, guide // 2)) == (0, 0, 0)
assert out.getpixel((chip // 2 + 7, guide // 2)) == (255, 255, 255)
# Existing formats are untouched.
assert output_image(left, right, 'Parallel').size == (2000, 800)
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    pair = output_image(left, right, 'Parallel')
    pair.save(tmp/'source.png')
    subprocess.run([sys.executable, str(root/'Reframe/SharedStereoFormats.py'), str(tmp/'source.png'),
        '--output-prefix', str(tmp/'out'), '--depth-token', 'test',
        '--formats', 'Left_Right_Left', 'Parallel'], check=True)
    with Image.open(tmp/'out_Left_Right_Left_Depthtest.png') as rendered:
        assert rendered.size == out.size
        assert np.array_equal(np.asarray(rendered), np.asarray(out))
    with Image.open(tmp/'out_Parallel_Depthtest.png') as rendered:
        assert rendered.size == pair.size
print('LRL dots, exact captions, blank center, borders, and export path passed.')
