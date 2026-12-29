import importlib.util
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
root = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('lenticular', root/'SHARP/lenticular_export.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as td:
    folder = Path(td)
    paths = []
    for i, color in enumerate([(255,0,0), (0,255,0), (0,0,255)]):
        path = folder/f'view_{i:04}.png'; Image.new('RGB', (8,8), color).save(path); paths.append(path)
    opts = dict(width_in=.1, height_in=.1, ppi=600, lpi=60, count=2, angle=30, distance_in=20)
    output=folder/'out.png'; m.interlace(paths, output, **opts, jpeg_dir=folder/'jpegs')
    with Image.open(output) as image:
        a=np.asarray(image)
        assert image.size == (60,60)
        assert np.all(a[:,0:5] == [255,0,0]) and np.all(a[:,5:10] == [0,0,255])
        assert image.info['Inject Z Lens pitch LPI'] == '60'
        assert abs(image.info['dpi'][0]-600) < .1
    assert len(list((folder/'jpegs').glob('*.jpg'))) == 2
    reverse=folder/'reverse.png'; m.interlace(paths, reverse, **opts, reverse=True)
    assert np.all(np.asarray(Image.open(reverse))[:,0:5] == [0,0,255])
    try: m.interlace(paths, output, **opts)
    except FileExistsError: pass
    else: raise AssertionError('Existing output overwritten')
    try: m.interlace(paths, folder/'bad.png', **dict(opts, lpi=200, count=4))
    except ValueError: pass
    else: raise AssertionError('Invalid count accepted')
    print('Lenticular stripe order, metadata, reverse and overwrite checks passed.')
