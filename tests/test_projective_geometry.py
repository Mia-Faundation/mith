import random
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class ProjectiveGeometryTests(unittest.TestCase):
    def test_incidence_and_infinite_intersections(self):
        p = m.ProjectivePoint
        a, b, c, d = p(0, 0), p(1, 0), p(0, 1), p(2, 1)
        first, second = a.join(b), c.join(d)
        infinity = first.meet(second)
        self.assertEqual(infinity, p(-3, 0, 0))
        self.assertTrue(infinity.at_infinity)
        self.assertTrue(first.contains(infinity) and second.contains(infinity))
        self.assertEqual(m.ProjectiveLine.from_affine(first.to_affine()), first)
        with self.assertRaises(ValueError):
            infinity.to_affine()
        with self.assertRaises(ValueError):
            a.join(a)
        with self.assertRaises(ValueError):
            first.meet(first)

    def test_pascal_axis_at_infinity_and_brianchon_center(self):
        p = m.ProjectivePoint
        vertices = (p(1, 0), p(3, 4, 5), p(0, 1),
                    p(-1, 0), p(-3, -4, 5), p(0, -1))
        conic = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        proof = m.prove_pascal(conic, *vertices)
        self.assertEqual(proof.status, "proved")
        self.assertTrue(proof.verify())
        *points, axis = proof.witness
        self.assertEqual(axis, m.ProjectiveLine(0, 0, 1))
        self.assertTrue(all(point.at_infinity and axis.contains(point) for point in points))
        self.assertFalse(replace(proof, witness=()).verify())
        tangent_proof = m.prove_brianchon(conic, *(conic.tangent_at(point) for point in vertices))
        self.assertEqual(tangent_proof.witness[-1].to_affine(), m.Point(0, 0))
        self.assertTrue(tangent_proof.verify())
        self.assertEqual(m.prove_pascal(conic, *vertices[:-1], p(0, 0)).status, "unknown")
        with self.assertRaises(ValueError):
            m.ProjectiveConic.from_equation(m.Equation("x*y=0"))

    def test_pappus_and_desargues(self):
        p = m.ProjectivePoint
        vertices = (p(0, 0), p(2, 0), p(4, 0), p(0, 2), p(2, 2), p(4, 2))
        pappus = m.prove_pappus(*vertices)
        self.assertTrue(pappus.verify())
        self.assertEqual(pappus.witness, (p(1, 1), p(2, 1), p(3, 1), m.ProjectiveLine(0, 1, -1)))
        first = (p(1, 1), p(3, 1), p(1, 4))
        second = (p(2, 2), p(6, 2), p(2, 8))
        desargues = m.prove_desargues(first, second)
        self.assertTrue(desargues.verify())
        self.assertEqual(desargues.witness[0], p(0, 0))
        self.assertEqual(desargues.witness[-1], m.ProjectiveLine(0, 0, 1))
        self.assertEqual(m.prove_desargues(first, (p(2, 2), p(7, 2), p(2, 8))).status, "unknown")

    def test_polar_reciprocity_and_harmonic_completion(self):
        p = m.ProjectivePoint
        conic = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        first, second = p(2, 0), p(F(1, 2), 3)
        polar = conic.polar(first)
        self.assertEqual(conic.pole(polar), first)
        proof = m.prove_la_hire(conic, first, second)
        self.assertTrue(proof.verify())
        self.assertEqual(proof.witness[-2:], (True, True))
        self.assertTrue(m.prove_la_hire(conic, first, p(3, 3)).verify())
        a, b, c = p(0, 0), p(4, 0), p(2, 0)
        d = m.projective_harmonic_conjugate(a, b, c)
        self.assertTrue(d.at_infinity)
        self.assertEqual(m.cross_ratio(a, b, c, d), -1)
        self.assertEqual(m.projective_harmonic_conjugate(a, b, d), c)

    def test_cross_ratio_homography_and_conic_invariance(self):
        rng = random.Random(38017)
        p = m.ProjectivePoint
        conic = m.ProjectiveConic.from_equation(m.Equation("x^2+y^2=1"))
        line = m.ProjectiveLine(0, 1, 0)
        affine = m.AffineMap2D.translation(3, -1) @ m.AffineMap2D.scale(2)
        sample = m.Point(F(1, 3), F(2, 3))
        self.assertEqual(affine.to_homography()(p.from_affine(sample)).to_affine(), affine(sample))
        a, b, c, d = p(0, 0), p(4, 0), p(1, 0), p(-2, 0)
        self.assertEqual(m.cross_ratio(a, b, c, d), -1)
        self.assertEqual(m.cross_ratio(a, b, p(2, 0), p(1, 0, 0)), -1)
        for _ in range(25):
            u, v = (F(rng.randint(-6, 6), 3) for _ in range(2))
            homography = m.Homography2D(m.Matrix(((1, u, 0), (0, 1, 0), (v, 0, 1))))
            with self.subTest(seed=38017, shear=u, perspective=v):
                self.assertEqual(m.cross_ratio(*(homography(x) for x in (a, b, c, d))), -1)
                self.assertTrue(homography(line).contains(homography(b)))
                self.assertEqual(homography.inverse()(homography(line)), line)
                sample = p(1, 0)
                image = homography(conic)
                self.assertTrue(image.contains(homography(sample)))
                self.assertEqual(image.tangent_at(homography(sample)),
                                 homography(conic.tangent_at(sample)))
                vertices = (p(1, 0), p(3, 4, 5), p(0, 1),
                            p(-1, 0), p(-3, -4, 5), p(0, -1))
                transformed = m.prove_pascal(image, *(homography(x) for x in vertices))
                self.assertTrue(transformed.verify())
                self.assertEqual(transformed.witness[-1], homography(m.ProjectiveLine(0, 0, 1)))
