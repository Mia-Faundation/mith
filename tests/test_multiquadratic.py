import json
import unittest
from fractions import Fraction as F

import mith as m


class MultiquadraticTests(unittest.TestCase):
    def test_requested_radical_sum_is_exact(self):
        value = m.sqrt(2)+m.sqrt(3)
        self.assertIsInstance(value, m.MultiquadraticNumber)
        self.assertEqual(value**2, 5+2*m.sqrt(6))
        self.assertEqual(1/value, m.sqrt(3)-m.sqrt(2))
        self.assertEqual(value*(1/value), 1)
        self.assertEqual(m.sqrt(8)/2, m.sqrt(2))
        self.assertEqual(hash(m.sqrt(8)/2), hash(m.sqrt(2)))
        self.assertEqual(m.sqrt(8)+m.sqrt(12), 2*value)
        self.assertEqual(hash(m.sqrt(8)+m.sqrt(12)), hash(2*value))
        self.assertTrue(3 < value < F(16, 5))
        self.assertTrue(m.sqrt(2) < m.sqrt(3))
        self.assertEqual(json.loads(value.to_json())["type"], "MultiquadraticNumber")
        self.assertTrue(m.constructibility(value).verify())

    def test_compositum_arithmetic_and_bounds(self):
        value = 1+m.sqrt(2)+m.sqrt(3)+m.sqrt(5)
        self.assertEqual(value/value, 1)
        self.assertEqual((value**-2)*(value**2), 1)
        self.assertEqual(m.sqrt(3+2*m.sqrt(2)), 1+m.sqrt(2))
        with self.assertRaises(ZeroDivisionError):
            _ = value / (m.sqrt(2)-m.sqrt(2))
        enclosure = m.approximate(value, digits=25)
        self.assertLessEqual(enclosure.absolute_error, F(1, 2*10**25))
        self.assertTrue(enclosure.lower < value < enclosure.upper)

    def test_radicals_in_symbolic_expression(self):
        parsed = m.as_expression("sqrt(2) + sqrt(3)")
        self.assertEqual(parsed.exact_value, m.sqrt(2)+m.sqrt(3))
        self.assertEqual(m.as_expression("(sqrt(2)+sqrt(3))^2").exact_value, 5+2*m.sqrt(6))
        self.assertEqual(m.as_expression("1/(sqrt(2)+sqrt(3))").exact_value, m.sqrt(3)-m.sqrt(2))
        t, = m.symbols("t")
        expression = parsed*t
        self.assertEqual(m.diff(expression, t), parsed)
        self.assertEqual(expression.subs(t=2).exact_value, 2*parsed.exact_value)

    def test_mixed_radical_geometry_reuses_points(self):
        p = m.ProjectivePoint
        x, y = m.sqrt(2), m.sqrt(3)
        conic = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=5"))
        first, second = p(x, y), p(x, -y)
        locus = first.join(second)
        result = conic.intersect(locus)
        self.assertTrue(result.verify())
        self.assertEqual(set(result.points), {first, second})
        self.assertEqual(first.to_affine().distance_squared(second.to_affine()), 12)
