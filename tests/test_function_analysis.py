import unittest
from fractions import Fraction as F
from math import sqrt

import mith as m


class WorkedCalculusTests(unittest.TestCase):
    def test_stationary_inflection_is_not_an_extremum(self):
        report = m.analyze_function("x^3")
        self.assertEqual([kind for _, kind in report.stationary], ["stationary"])
        self.assertEqual(len(report.inflections), 1)
        self.assertEqual(report.increasing, (m.Interval(None, None),))
        self.assertEqual(m.analyze_function("x^4").inflections, ())

    def test_equal_irrational_minimizers_and_rational_endpoints(self):
        result = m.extrema("(x^2-2)^2", -2, 2)
        self.assertEqual((result.minimum, result.maximum), (0, 4))
        self.assertEqual(tuple(round(float(v), 9) for v in result.minimizers),
                         tuple(round(v, 9) for v in (-sqrt(2), sqrt(2))))
        self.assertEqual(tuple(float(v) for v in result.maximizers), (-2., 0., 2.))

    def test_algebraic_values_beat_rational_endpoint_values(self):
        result = m.extrema("x^3-2x", -1, 1)
        self.assertAlmostEqual(float(result.maximum), 4*sqrt(F(2, 3))/3)
        self.assertAlmostEqual(float(result.minimum), -float(result.maximum))
        self.assertAlmostEqual(float(result.maximizers[0]), -sqrt(F(2, 3)))
        self.assertTrue(m.extrema("7", -1, 1).all_points)
        self.assertEqual(m.extrema("x^4", 0, 1).maximizers, (1,))

    def test_area_handles_crossings_and_endpoint_roots(self):
        rational = m.area_between("x(x-1)", "0", 0, 2)
        self.assertEqual((rational.constant, rational.terms), (F(1), ()))
        area = m.area_between("x^2", "2", 0, 2)
        self.assertEqual(len(area.terms), 1)
        self.assertAlmostEqual(float(area), (8*sqrt(2)-4)/3)
        tangency = m.area_between("x^2", 0, -1, 1)
        self.assertEqual((tangency.constant, tangency.terms), (F(2, 3), ()))

