import importlib.util
import math
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[2] / 'SHARP' / 'wiggle_motion.py'
spec = importlib.util.spec_from_file_location('wiggle_motion', path)
motion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(motion)


class MotionTests(unittest.TestCase):
    def test_circle_is_closed_and_moves_both_axes(self):
        start = motion.camera_center('circle', 0, 2, 4)
        end = motion.camera_center('circle', 1, 2, 4)
        for a, b in zip(start, end): self.assertAlmostEqual(a, b)
        for actual, expected in zip(motion.camera_center('circle', .25, 2, 4), (1, 0, 2)):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(motion.camera_center('circle', .5, 2, 4)[2], 4)

    def test_stereo_views_remain_synchronized(self):
        left, right = motion.stereo_centers((2, 3, 4), .2)
        self.assertAlmostEqual(right[0] - left[0], .2)
        self.assertEqual(left[1:], right[1:])

    def test_square_and_rise_corners(self):
        expected = {
            'square': [(0,0,0), (0,0,2), (3,0,2), (3,0,0), (0,0,0)],
            'rise': [(0,0,0), (0,-3,0), (0,-3,2), (0,0,2), (0,0,0)],
        }
        for mode, points in expected.items():
            for i, point in enumerate(points):
                self.assertEqual(motion.camera_center(mode, i / 4, 3, 2), point)
            self.assertEqual(motion.camera_center(mode, .125, 3, 2),
                             (0, 0, 1) if mode == 'square' else (0, -1.5, 0))

    def test_invalid_values_fail(self):
        with self.assertRaises(ValueError): motion.camera_center('circle', math.nan, 1, 1)
        with self.assertRaises(ValueError): motion.stereo_centers((0, 0, 0), -.1)


if __name__ == '__main__':
    unittest.main()
