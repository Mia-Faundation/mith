import random
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


def rectangle(x, y, w, h):
    p = m.Point
    return m.Polygon((p(x, y), p(x+w, y), p(x+w, y+h), p(x, y+h)))


class ConvexIntersectionTests(unittest.TestCase):
    def test_exact_area_and_boundary_contacts(self):
        a = rectangle(0, 0, 3, 3)
        for b, relation, area in (
            (rectangle(1, 1, 4, 4), "polygon", 4),
            (rectangle(1, 1, 1, 1), "polygon", 1),
            (rectangle(3, 0, 1, 2), "segment", 0),
            (rectangle(3, 3, 1, 1), "point", 0),
            (rectangle(4, 0, 1, 2), "disjoint", 0),
        ):
            with self.subTest(b=b):
                result = m.intersect(a, b)
                self.assertEqual((result.relation, result.area), (relation, area))
                self.assertTrue(result.verify())
                self.assertEqual(b.intersect(a).vertices, result.vertices)
                self.assertFalse(replace(result, relation="unknown").verify())
                self.assertIn("<svg", result.diagram().svg)

    def test_canonical_boundary_and_composition(self):
        p = m.Point
        a = m.Polygon((p(0, 4), p(4, 0), p(1, 0), p(0, 0)))
        result = a.intersect(rectangle(1, 1, 4, 4))
        self.assertEqual(result.vertices, (p(1, 1), p(3, 1), p(1, 3)))
        self.assertEqual(result.area, F(2))
        self.assertTrue(result.verify())
        self.assertEqual(m.optimize_convex("x+y", result.vertices, goal="max").value, 4)
        self.assertFalse(replace(result, vertices=result.vertices[:-1]).verify())
        concave = m.Polygon((p(0, 0), p(4, 0), p(1, 1), p(0, 4)))
        with self.assertRaises(ValueError):
            concave.intersect(a)

    def test_seeded_rectangles_against_interval_oracle(self):
        rng = random.Random(2584)
        for _ in range(50):
            x, y, u, v = (F(rng.randint(-12, 12), 3) for _ in range(4))
            a, b, c, d = (F(rng.randint(1, 14), 3) for _ in range(4))
            with self.subTest(seed=2584, boxes=((x, y, a, b), (u, v, c, d))):
                first, second = rectangle(x, y, a, b), rectangle(u, v, c, d)
                width = min(x+a, u+c)-max(x, u)
                height = min(y+b, v+d)-max(y, v)
                expected = ("disjoint" if min(width, height) < 0 else "point" if width == height == 0
                            else "segment" if min(width, height) == 0 else "polygon")
                result = first.intersect(second)
                self.assertEqual(result.relation, expected)
                self.assertEqual(result.area, max(0, width)*max(0, height))
                self.assertTrue(result.verify())
