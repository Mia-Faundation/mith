import unittest
from fractions import Fraction as F

import mith as m


class ClassicalGeometryTests(unittest.TestCase):
    def test_triangle_theorems_with_signed_ratios(self):
        a, b, c = m.Point(0, 0), m.Point(6, 0), m.Point(0, 6)
        triangle = m.Triangle(a, b, c)
        for result in (m.prove_sine_law(triangle), m.prove_cosine_law(triangle),
                       m.prove_ceva(triangle, b.midpoint(c), c.midpoint(a), a.midpoint(b)),
                       m.prove_menelaus(triangle, m.Point(8, -2), m.Point(0, 2), m.Point(4, 0))):
            self.assertEqual(result.status, "proved")
            self.assertTrue(result.verify())
        finite = m.prove_ceva(triangle, m.Point(3, 3), m.Point(0, -6), m.Point(-6, 0))
        self.assertEqual(finite.status, "disproved")
        self.assertTrue(finite.verify())
        self.assertEqual(m.prove_menelaus(triangle, b, c, a).status, "unknown")
        helpers = m.auxiliary_lines(triangle)
        self.assertTrue(all(line.contains(m.Point(2, 2)) for line in helpers["medians"]))

    def test_circular_theorems(self):
        p = m.Point
        a, b, c, d = p(1, 0), p(0, 1), p(-1, 0), p(0, -1)
        circle = m.Circle(p(0, 0), 1)
        for proof in (m.prove_inscribed_angle(circle, a, c, b, d),
                      m.prove_tangent_chord(circle, a, b, c),
                      m.prove_tangent_chord(circle, a, b, d),
                      m.prove_power_of_point(circle, p(2, 0), a, c),
                      m.prove_power_of_point(circle, p(0, 0), a, c),
                      m.prove_power_of_point(circle, p(1, 2), a, a),
                      m.prove_ptolemy(a, b, c, d)):
            self.assertEqual(proof.status, "proved")
            self.assertTrue(proof.verify())
        self.assertEqual(m.prove_ptolemy(a, c, b, d).status, "disproved")
        other = m.Circle(p(2, 0), 1)
        line = m.radical_axis(circle, other)
        sample = p(1, 9)
        self.assertTrue(line.contains(sample))
        self.assertEqual(circle.power(sample), other.power(sample))
        with self.assertRaises(ValueError):
            m.radical_axis(circle, circle)

    def test_construction_and_inversion(self):
        p = m.Point
        a, b = p(0, 0), p(4, 0)
        self.assertEqual(m.harmonic_conjugate(a, b, p(1, 0)), p(-2, 0))
        with self.assertRaises(ValueError):
            m.harmonic_conjugate(a, b, p(2, 0))
        self.assertTrue(m.perpendicular_bisector(a, b).contains(p(2, 5)))
        simple = m.angle_bisector(p(3, 0), a, p(0, 5))
        self.assertTrue(simple.rational_line().contains(p(2, 2)))
        algebraic = m.angle_bisector(p(1, 0), a, p(1, 1))
        self.assertTrue(any(isinstance(x, m.QuadraticRoot) for x in algebraic.direction))
        self.assertFalse(algebraic.contains(p(2, 1)))
        with self.assertRaises(NotImplementedError):
            algebraic.rational_line()
        inverse = m.CircleInversion(m.Circle(a, 1))
        self.assertEqual(inverse(inverse(p(2, 1))), p(2, 1))
        line_image = inverse(m.Line(1, 0, 2))
        self.assertFalse(line_image.contains(a))
        self.assertTrue(line_image.contains(p(F(1, 2), 0)))
        self.assertTrue(inverse(m.Circle(p(2, 0), 2)).contains(p(F(1, 4), 0)))
        with self.assertRaises(ValueError):
            inverse(a)
        mirror = m.AffineMap2D.reflection(m.Line(1, 0, 2))
        self.assertEqual(mirror(p(1, 3)), p(3, 3))
        self.assertEqual(m.AffineMap2D.similarity(2, cosine=0, sine=1)(p(1, 0)), p(0, 2))

    def test_constructibility_and_proof_strategies(self):
        cubic, = m.real_roots("x^3-2").solutions
        negative = m.constructibility(cubic)
        self.assertEqual(negative.status, "not_constructible")
        self.assertTrue(negative.verify())
        self.assertEqual(m.constructibility(m.sqrt(2)).status, "constructible")
        self.assertFalse(m.constructibility(object()).verify())
        a, b, c, d = (m.Line(0, 1, i) for i in range(4))
        claim = m.LineRelation
        facts = (claim(b, "parallel", a), claim(c, "parallel", b),
                 claim(a, "parallel", d), claim(d, "parallel", c))
        goal = claim(a, "parallel", c)
        forward = m.prove_line_relation(goal, facts)
        self.assertTrue(forward.verify())
        self.assertTrue(m.prove_line_relation(goal, facts, strategy="backward").verify())
        optimized = m.prove_line_relation(goal, facts, strategy="shortest")
        self.assertTrue(optimized.verify())
        self.assertLess(len(optimized.steps), len(forward.steps))
