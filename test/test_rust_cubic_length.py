import math
import unittest
from unittest.mock import patch

from svgpathtools import CubicBezier, Path
from svgpathtools import path as path_module


class TestCubicIntegration(unittest.TestCase):
    @unittest.skipIf(path_module._rust_cubic_speed is None, "optional Rust wheel")
    def test_native_and_python_quadrature_agree(self):
        controls = [
            (2j, 2j, 2j, 2j),
            (0j, 2, -2, 0j),  # two stationary points on a line
            (1j, 3+7j, -5+0.5j, 1j),
            (1e12+1j, 1e12+3j, 1e12-4j, 1e12+0j),
        ]
        for points in controls:
            for t0, t1 in [(0, 1), (0.13, 0.47), (1, 0), (0.5, 0.5)]:
                with self.subTest(points=points, t0=t0, t1=t1):
                    curve = CubicBezier(*points)
                    with patch.object(path_module, "quad", wraps=path_module.quad) as quad:
                        actual = curve.length(t0, t1, error=1e-11)
                        self.assertIs(quad.call_args.args[0], path_module._rust_cubic_speed)
                    with patch.object(path_module, "_rust_cubic_speed", None):
                        expected = CubicBezier(*points).length(t0, t1, error=1e-11)
                    self.assertTrue(math.isclose(actual, expected, rel_tol=1e-12,
                                                 abs_tol=1e-12))

    def test_mutating_control_point_invalidates_segment_length(self):
        curve = CubicBezier(0j, 0j, 0j, 1+0j)
        self.assertAlmostEqual(curve.length(), 1)
        curve.end = 3+0j
        self.assertAlmostEqual(curve.length(), 3)

    @unittest.skipUnless(path_module._quad_available, "SciPy quadrature required")
    def test_custom_derivative_is_used(self):
        class CustomCubic(CubicBezier):
            def derivative(self, t, n=1):
                return 5j

        points = (0j, 1j, 1+1j, 1+0j)
        self.assertAlmostEqual(Path(CustomCubic(*points)).length(), 5)
        curve = CubicBezier(*points)
        curve.derivative = lambda t: 7j
        self.assertAlmostEqual(curve.length(), 7)
