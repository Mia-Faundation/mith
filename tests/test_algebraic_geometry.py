import json
import random
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class AlgebraicGeometryTests(unittest.TestCase):
    def test_quadratic_field_operations_and_exact_equality(self):
        root = m.QuadraticNumber(0, 1, 2)
        same = m.QuadraticNumber(0, F(1, 2), 8)
        self.assertEqual(root, same)
        self.assertEqual(hash(root), hash(same))
        self.assertEqual(root+same, 2*root)
        self.assertEqual(root*same, 2)
        self.assertEqual((1+root)*(1-root), -1)
        self.assertEqual((1+root)**-1, root-1)
        self.assertEqual(root.norm, -2)
        self.assertEqual(root.conjugate(), -root)
        self.assertTrue(1 < root < F(3, 2))
        self.assertTrue(-F(3, 2) < -root < -1)
        self.assertEqual(m.QuadraticNumber(0, 1, F(4, 9)).exact, F(2, 3))
        self.assertEqual(m.constructibility(root).status, "constructible")
        self.assertLessEqual(m.approximate(root, digits=20).absolute_error, F(1, 2*10**20))
        mixed = root+m.QuadraticNumber(0, 1, 3)
        self.assertEqual(mixed*mixed, 5+2*m.sqrt(6))

    def test_algebraic_intersections_feed_geometric_constructions(self):
        circle = m.Circle(m.Point(0, 0), m.QuadraticRoot(0, 1, F(2)))
        conic = circle.to_projective()
        self.assertTrue(conic.to_equation().equivalent(circle.to_equation()))
        self.assertEqual(conic.to_equation().geometry(), circle)
        y_axis = m.ProjectiveLine(1, 0, 0)
        result = conic.intersect(y_axis)
        self.assertEqual(result.relation, "secant")
        self.assertTrue(result.verify())
        self.assertEqual(len(result.points), 2)
        a, b = result.points
        first, second = a.to_affine(), b.to_affine()
        self.assertIsInstance(first, m.AlgebraicPoint)
        self.assertEqual(first.distance_squared(second), 8)
        self.assertEqual(first.midpoint(second), m.AlgebraicPoint(0, 0))
        self.assertTrue(conic.tangent_at(a).contains(a))
        self.assertTrue(conic.tangent_at(b).meet(conic.tangent_at(a)).at_infinity)
        self.assertEqual(a.join(b), y_axis)
        self.assertEqual(conic.pole(conic.polar(a)), a)
        translate = m.AffineMap2D.translation(2, 3)
        self.assertEqual(translate(first), translate.to_homography()(a).to_affine())
        self.assertEqual(json.loads(first.to_json())["y"]["type"], "QuadraticNumber")
        self.assertFalse(replace(result, points=(a, a)).verify())
        other = m.ProjectivePoint(0, m.QuadraticNumber(0, 1, 3))
        self.assertFalse(replace(result, points=(a, other)).verify())

    def test_tangent_disjoint_and_points_at_infinity(self):
        unit = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        for line, relation in ((m.ProjectiveLine(1, 0, -1), "tangent"),
                               (m.ProjectiveLine(1, 0, -2), "disjoint"),
                               (m.ProjectiveLine(0, 0, 1), "disjoint")):
            result = unit.intersect(line)
            self.assertEqual(result.relation, relation)
            self.assertTrue(result.verify())
        hyperbola = m.ProjectiveConic.from_equation(m.Equation("x*y=1"))
        result = hyperbola.intersect(m.ProjectiveLine(0, 0, 1))
        self.assertEqual(set(result.points), {m.ProjectivePoint(1, 0, 0), m.ProjectivePoint(0, 1, 0)})
        self.assertTrue(result.verify())
        parabola = m.ProjectiveConic.from_equation(m.Equation("x^2=y"))
        tangent_at_infinity = parabola.intersect(m.ProjectiveLine(0, 0, 1))
        self.assertEqual(tangent_at_infinity.relation, "tangent")
        self.assertEqual(tangent_at_infinity.points, (m.ProjectivePoint(0, 1, 0),))
        self.assertTrue(tangent_at_infinity.verify())

    def test_seeded_rational_chords_and_legacy_conversion(self):
        rng = random.Random(6169)
        unit = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        circle = m.Circle(m.Point(0, 0), 1)
        for _ in range(40):
            a, b, c = (F(rng.randint(-12, 12), 3) for _ in range(3))
            if not (a or b):
                continue
            with self.subTest(seed=6169, line=(a, b, c)):
                line = m.Line(a, b, c)
                previous = circle.intersect(line)
                projective = unit.intersect(m.ProjectiveLine.from_affine(line))
                self.assertTrue(projective.verify())
                self.assertEqual(set(projective.points),
                                 {m.ProjectivePoint.from_affine(pair) for pair in previous.points})
