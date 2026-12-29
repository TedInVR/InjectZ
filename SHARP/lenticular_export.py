"""Create a calibrated raster from a one-way sequence of SHARP views."""
import argparse
import math
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageOps, PngImagePlugin

# Print images can be big; this remains a limit on accidental allocations.
MAX_PIXELS = 300_000_000


def interlace(files, destination, *, width_in, height_in, ppi, lpi, count,
              angle, distance_in, reverse=False, phase=0.0, jpeg_dir=None):
    files = [Path(p) for p in files]
    vals = (width_in, height_in, lpi, angle, distance_in, phase)
    if not all(math.isfinite(x) for x in vals):
        raise ValueError('All print settings must be finite numbers.')
    if not (0 < width_in <= 40 and 0 < height_in <= 40 and 0 < lpi <= 200 and
            0 < angle <= 180 and 0 < distance_in <= 1000 and 0 <= phase < 1):
        raise ValueError('Enter valid print size, viewing angle, distance, LPI and phase.')
    if ppi not in (600, 720, 1200, 1440):
        raise ValueError('Output resolution must be 600, 720, 1200, or 1440 PPI.')
    if not 2 <= count <= len(files):
        raise ValueError('The view count must be between 2 and the number of rendered views.')
    # Guarantee each view has at least one whole image pixel beneath every lens.
    if count > math.floor(ppi / lpi):
        raise ValueError('Too many views for this PPI and LPI. Increase PPI or reduce the view count.')
    w, h = round(width_in * ppi), round(height_in * ppi)
    if not w or not h or w * h > MAX_PIXELS:
        raise ValueError('Print dimensions exceed the 300-megapixel output limit.')
    if Path(destination).exists() or (jpeg_dir and Path(jpeg_dir).exists()):
        raise FileExistsError('Output already exists; choose a new destination.')
    sizes = []
    for f in files:
        with Image.open(f) as im:
            sizes.append(im.size)
    if len(set(sizes)) != 1:
        raise ValueError('All views must have the same dimensions.')
    # Use evenly spaced views across the full travel, including both endpoints.
    indexes = np.rint(np.linspace(0, len(files)-1, count)).astype(int)
    if reverse:
        indexes = indexes[::-1]
    # Each column samples one view at its pixel centre. Fractional LPI uses a
    # continuous phase, avoiding cumulative pitch drift from rounding lens width.
    positions = (np.arange(w, dtype=np.float64) + 0.5) * lpi / ppi + phase
    slots = np.floor(np.mod(positions, 1.0) * count).astype(int)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_output = destination.with_name('.' + destination.name + '.partial')
    if temp_output.exists():
        raise FileExistsError('A previous partial output already exists.')
    if jpeg_dir:
        Path(jpeg_dir).mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='injectz-lenticular-', dir=destination.parent) as tmp:
        out = np.memmap(Path(tmp) / 'image.rgb', mode='w+', dtype=np.uint8, shape=(h, w, 3))
        for slot, index in enumerate(indexes):
            with Image.open(files[int(index)]) as im:
                # Preserve proportions and the complete image; pad rather than crop.
                view = ImageOps.pad(im.convert('RGB'), (w, h), method=Image.Resampling.LANCZOS, color='black')
                array = np.asarray(view)
                for start in range(0, h, 256):
                    end = min(h, start + 256)
                    out[start:end, slots == slot, :] = array[start:end, slots == slot, :]
                if jpeg_dir:
                    view.save(Path(jpeg_dir) / f'view_{slot+1:04d}.jpg', quality=95, subsampling=0, dpi=(ppi, ppi))
                view.close()
            print(f'Interlacing view {slot+1}/{count}', flush=True)
        out.flush()
        try:
            metadata = PngImagePlugin.PngInfo()
            for key, value in {'Lens pitch LPI': lpi, 'Viewing angle degrees': angle,
                               'Viewing distance inches': distance_in, 'Views': count,
                               'Phase': phase, 'Reversed': reverse}.items():
                metadata.add_text('Inject Z ' + key, str(value))
            Image.fromarray(out, 'RGB').save(temp_output, format='PNG', dpi=(ppi, ppi), pnginfo=metadata)
            os.link(temp_output, destination)  # Refuse to overwrite a concurrent output.
            temp_output.unlink()
        finally:
            if temp_output.exists(): temp_output.unlink()
            del out
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--views', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    for field in ('width-in', 'height-in', 'lpi', 'angle', 'distance-in'):
        parser.add_argument('--' + field, type=float, required=True)
    parser.add_argument('--ppi', type=int, required=True)
    parser.add_argument('--count', type=int, required=True)
    parser.add_argument('--phase', type=float, default=0.0)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--jpeg-dir', type=Path)
    a = parser.parse_args()
    files = sorted(a.views.glob('view_*.png'))
    print('Lenticular PNG:', interlace(files, a.output, width_in=a.width_in, height_in=a.height_in,
          ppi=a.ppi, lpi=a.lpi, count=a.count, angle=a.angle, distance_in=a.distance_in,
          phase=a.phase, reverse=a.reverse, jpeg_dir=a.jpeg_dir), flush=True)

if __name__ == '__main__':
    main()
