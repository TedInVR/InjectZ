"""Check composite borders, captions, eye order and the public export path."""
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'Reframe'))
from SharedStereoFormats import output_image

left = Image.new('RGB', (1000, 800), (110, 20, 20))
right = Image.new('RGB', (1000, 800), (20, 20, 110))
border, guide, width, height = 16, 40, 1000, 800
pitch = width + border
recorded_labels = []
original_text = ImageDraw.ImageDraw.text
def record_text(draw, xy, text, *args, **kwargs):
    recorded_labels.append(text)
    return original_text(draw, xy, text, *args, **kwargs)
with patch.object(ImageDraw.ImageDraw, 'text', record_text):
    lrl = output_image(left, right, 'Left_Right_Left')
assert recorded_labels == ['L/R PARALLEL VIEW', 'R/L CROSSVIEW'], recorded_labels
assert lrl.size == (3 * width + 4 * border, height + 2 * border + 2 * guide)
for i, color in enumerate(((110,20,20), (20,20,110), (110,20,20))):
    x = border + i * pitch
    assert lrl.getpixel((x, guide + border)) == color
    assert lrl.getpixel((x + width//2, guide//2)) == (0,0,0)
    if i < 2:
        assert all(lrl.getpixel((x + width + k, guide + border)) == (0,0,0) for k in range(border))
        assert lrl.getpixel((x + width + border, guide + border)) != (0,0,0)
for i in range(3):
    x = border + i * pitch
    band = np.asarray(lrl.crop((x, guide + height + 2*border, x + width, lrl.height)))
    xs = np.nonzero(np.any(band < 128, axis=2))[1]
    assert (len(xs) == 0) if i == 1 else (len(xs) > 0 and abs((xs.min() + xs.max())/2 - width/2) <= 2)

recorded_labels.clear()
with patch.object(ImageDraw.ImageDraw, 'text', record_text):
    stacked = output_image(left, right, 'Parallel_Over_Crossview')
assert recorded_labels == ['L/R PARALLEL VIEW'] * 2 + ['R/L CROSSVIEW'] * 2
row_height = height + 2 * border + guide
assert stacked.size == (2 * width + 3 * border, 2 * row_height)
for row, colors in enumerate((((110,20,20), (20,20,110)), ((20,20,110), (110,20,20)))):
    y = row * row_height
    for i, color in enumerate(colors):
        x = border + i * pitch
        assert stacked.getpixel((x, y + border)) == color
    assert all(stacked.getpixel((border + width + k, y + border)) == (0,0,0) for k in range(border))
    # Matching text pixels in both eyes at identical positions.
    a = stacked.crop((border, y + height + 2*border, border + width, y + row_height))
    b = stacked.crop((border + pitch, y + height + 2*border, border + pitch + width, y + row_height))
    assert np.array_equal(np.asarray(a), np.asarray(b))
assert output_image(left, right, 'Parallel').size == (2000,800)
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    output_image(left, right, 'Parallel').save(temp/'source.png')
    subprocess.run([sys.executable, str(root/'Reframe/SharedStereoFormats.py'), str(temp/'source.png'),
        '--output-prefix', str(temp/'out'), '--depth-token', 'test',
        '--formats', 'Left_Right_Left', 'Parallel_Over_Crossview'], check=True)
    for label, expected in [('Left_Right_Left', lrl), ('Parallel_Over_Crossview', stacked)]:
        with Image.open(temp/f'out_{label}_Depthtest.png') as actual:
            assert np.array_equal(np.asarray(actual), np.asarray(expected))
print('Shared-width borders, identical stereo captions, eye order and exports passed.')
