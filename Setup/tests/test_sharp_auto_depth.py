"""Check scene-based baseline selection without requiring a Mac GPU."""
import ast
import math
import unittest
from pathlib import Path
import numpy as np

source = Path(__file__).resolve().parents[2] / 'SHARP/injectz_sharp_render.py'
tree = ast.parse(source.read_text())
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
             and node.name in ('projected_depths', 'solve_baseline')]
namespace = {'math': math, 'np': np}
exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), 'exec'), namespace)
solve = namespace['solve_baseline']

class TargetDepthTests(unittest.TestCase):
    def test_requested_values_and_window_crop(self):
        for target in (2, 3, 5, 7, 9):
            for protect in (False, True):
                with self.subTest(target=target, protect=protect):
                    result = solve(2000, 1300, 2, 15, 1.5, target, protect=protect)
                    self.assertAlmostEqual(result['estimated_percent'], target, delta=0.02)
                    self.assertEqual(result['final_eye_width'], 2000 - 2 * result['crop_per_eye'])
                    self.assertEqual(result['crop_per_eye'] == 0, not protect)

    def test_flat_or_unsafe_scenes_fail_instead_of_silent_fallback(self):
        with self.assertRaises(ValueError):
            solve(2000, 1300, 2, 2, 2, 3)
        with self.assertRaises(ValueError):
            solve(2000, 1300, 2, 2.0001, 2, 9)

if __name__ == '__main__':
    unittest.main()
