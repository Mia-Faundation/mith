import unittest
from dataclasses import replace

import mith as m


class AlgebraicConicConstructionTests(unittest.TestCase):
    def test_square_root_in_one_quadratic_field(self):
        root = m.QuadraticNumber(0, 1, 2)
        for expected in (1+root, 2-root, root-1, 1+2*root):
            with self.subTest(expected=expected):
                square = m.QuadraticNumber.from_exact(expected*expected)
                self.assertEqual(square.sqrt(), expected)
        with self.assertRaises(NotImplementedError):
            (1+root).sqrt()
        with self.assertRaises(ValueError):
            m.QuadraticNumber(-1).sqrt()

    def test_quadratic_chords_tangents_and_unsupported_extensions(self):
        p, line = m.ProjectivePoint, m.ProjectiveLine
        root = m.QuadraticNumber(0, 1, 2)
        conic = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=4"))
        chord = conic.intersect(line(1, 0, -root))
        self.assertEqual(chord.relation, "secant")
        self.assertEqual(set(chord.points), {p(root, root), p(root, -root)})
        self.assertTrue(chord.verify())
        for point in chord.points:
            tangent = conic.tangent_at(point)
            result = conic.intersect(tangent)
            self.assertEqual((result.relation, result.points), ("tangent", (point,)))
            self.assertTrue(result.verify())
        larger = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=5"))
        mixed = larger.intersect(line(1, 0, -root))
        self.assertTrue(mixed.verify())
        other = m.QuadraticNumber(0, 1, 3)
        self.assertEqual(set(mixed.points), {p(root, other), p(root, -other)})

    def test_tangents_from_points_via_polar(self):
        p = m.ProjectivePoint
        circle = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        for point, count in ((p(2, 0), 2), (p(1, 0), 1), (p(0, 0), 0), (p(1, 0, 0), 2)):
            with self.subTest(point=point):
                result = circle.tangents_from(point)
                self.assertEqual(len(result.lines), count)
                self.assertTrue(result.verify())
                self.assertTrue(all(line.contains(point) for line in result.lines))
        outside = circle.tangents_from(p(2, 0))
        self.assertFalse(replace(outside, lines=outside.lines[:1]).verify())
        self.assertFalse(replace(outside, point=p(0, 0)).verify())
        source = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=2"))
        irrational_point = p(m.QuadraticNumber(0, 1, 2), 0)
        tangent = source.tangents_from(irrational_point)
        self.assertEqual(tangent.lines, (source.tangent_at(irrational_point),))
        self.assertTrue(tangent.verify())
