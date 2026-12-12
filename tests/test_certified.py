import unittest
from fractions import Fraction as F

import mith as m


class CertifiedMathTests(unittest.TestCase):
    def test_irreducible_cubic_and_repeated_root(self):
        root, = m.explain("(x^3-x-1)^2=0").solutions
        self.assertTrue(m.verify("x^3-x-1=0", root))
        self.assertFalse(m.verify("x^3-x+1=0", root))
        low, high = root.bounds(20)
        self.assertLess(high-low, F(1, 10**19))
        self.assertAlmostEqual(float(root), 1.324717957244746)
        self.assertEqual(m.real_roots("x^4+1").status, "empty")
        self.assertEqual(m.real_roots("0").status, "infinite")

    def test_inequality_sign_chart_includes_isolated_zero_and_excludes_hole(self):
        singleton, = m.solve("(x-2)^2 <= 0")
        self.assertIs(singleton.lower, singleton.upper)
        self.assertTrue(singleton.lower_closed and singleton.upper_closed)
        left, right = m.inequality("x-1", denominator="x-1").solutions
        self.assertIsNone(left.lower)
        self.assertIsNone(right.upper)
        self.assertFalse(left.upper_closed or right.lower_closed)
        self.assertTrue(left.upper.is_root_of(m.poly("x-1")))

    def test_quartic_intersections_and_additional_constraint(self):
        result = m.system("y=x^2", "x^2+y^2=2")
        self.assertEqual(len(result.solutions), 2)
        for (x, y), expected in zip(result.solutions, (-1, 1)):
            self.assertAlmostEqual(float(x), expected)
            self.assertAlmostEqual(float(y), 1)
        self.assertEqual(m.system("y=x^2", "x^2+y^2=2", "y=0").status, "empty")
        self.assertEqual(m.system("y=x^2", "2y=2x^2").status, "infinite")
        self.assertEqual(len(m.system("x=y^2", "x^2+y^2=2").solutions), 2)

    def test_convex_optimization_boundary_and_interior(self):
        p = m.Point
        square = (p(2, 2), p(0, 0), p(0, 2), p(2, 0), p(1, 1))
        self.assertEqual(m.optimize_convex("(x-1)^2+(y-1)^2", square).solutions, ((1, 1),))
        edge = m.optimize_convex("(x-1)^2+(y-3)^2", square)
        self.assertEqual((edge.value, edge.solutions), (1, ((1, 2),)))
        self.assertEqual(m.optimize_convex("(x-y)^2", square, goal="max").value, 4)

    def test_nine_point_circle_on_obtuse_triangle(self):
        p = m.Point
        result = m.triangle_centers(m.Triangle(p(0, 0), p(4, 0), p(1, 1)))
        self.assertEqual(result.orthocenter, p(1, 3))
        self.assertEqual(result.nine_point_center, p(F(3, 2), 1))
        self.assertEqual(result.nine_point_radius_squared, F(5, 4))

