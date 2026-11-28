"""Camera-path calculations for experimental stereo animation rendering.

The coordinate convention is x right, y down, z forward. The paths return
positions only; rendering and selecting a pivot are separate operations.
"""
import math


def camera_center(mode, phase, horizontal_span, forward_span):
    """Return a camera center; phase is normalized to the interval [0, 1]."""
    values = (phase, horizontal_span, forward_span)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Camera motion parameters must be finite')
    if not 0 <= phase <= 1 or horizontal_span < 0 or forward_span < 0:
        raise ValueError('Camera motion parameters out of range')
    if mode == 'circle':
        angle = 2 * math.pi * phase
        return (horizontal_span * math.sin(angle) / 2, 0.0,
                forward_span * (1 - math.cos(angle)) / 2)
    if mode == 'side':
        return (horizontal_span * (phase - .5), 0.0, 0.0)
    if mode == 'zoom':
        return (0.0, 0.0, forward_span * phase)
    raise ValueError('Unknown camera motion')


def stereo_centers(center, separation):
    """Use a fixed, parallel eye offset at the same animation time."""
    if len(center) != 3 or not all(math.isfinite(x) for x in center):
        raise ValueError('Invalid camera center')
    if not math.isfinite(separation) or separation < 0:
        raise ValueError('Invalid stereo separation')
    x, y, z = center
    return ((x - separation / 2, y, z), (x + separation / 2, y, z))
