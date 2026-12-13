import random
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class TopologyTests(unittest.TestCase):
    def test_point_location_concavity_vertices_and_orientation(self):
        p = m.Point
        ring = (p(0, 0), p(4, 0), p(4, 4), p(3, 4), p(3, 1), p(1, 1), p(1, 4), p(0, 4))
        polygon = m.Polygon(ring)
        reverse = m.Polygon(ring[::-1])
        self.assertTrue(polygon.is_simple())
        for point, expected in ((p(2, 3), "exterior"), (p(F(1, 2), 3), "interior"),
                                 (p(1, 4), "boundary"), (p(2, 1), "boundary"),
                                 (p(2, F(1, 2)), "interior"), (p(4, 0), "boundary"),
                                 (p(5, 1), "exterior")):
            with self.subTest(point=point):
                result = polygon.locate(point)
                self.assertEqual(result.status, expected)
                self.assertTrue(result.verify())
                self.assertEqual(reverse.locate(point).status, expected)
                self.assertTrue(reverse.locate(point).verify())
                self.assertFalse(replace(result, crossings=-1).verify())
        self.assertFalse(polygon.contains(p(2, 1), include_boundary=False))
        bow_tie = m.Polygon((p(0, 0), p(4, 4), p(0, 4), p(4, 0)))
        self.assertFalse(bow_tie.is_simple())
        self.assertTrue(bow_tie.locate(p(2, 2)).verify())
        self.assertFalse(m.Polygon((p(0, 0), p(4, 0), p(1, 0), p(1, 3))).is_simple())

    def test_segment_circle_root_counts_and_bounds(self):
        p = m.Point
        circle = m.Circle(p(0, 0), 2)
        for a, b, relation, count in (
            (p(-3, 1), p(3, 1), "secant", 2),
            (p(-3, 2), p(3, 2), "tangent", 1),
            (p(0, 0), p(2, 0), "one_point", 1),
            (p(2, 0), p(2, 0), "one_point", 1),
            (p(1, 0), p(1, 0), "disjoint", 0),
            (p(-2, 0), p(2, 0), "secant", 2),
            (p(0, 2), p(1, 2), "tangent", 1),
            (p(0, 0), p(1, 0), "disjoint", 0),
        ):
            with self.subTest(a=a, b=b):
                seg = m.Segment(a, b)
                result = seg.intersect(circle)
                self.assertEqual((result.relation, len(result.points)), (relation, count))
                self.assertTrue(result.verify())
                self.assertEqual(circle.intersect(seg).points, result.points)
                self.assertFalse(replace(result, relation="false").verify())
        exact = m.intersect(m.Segment(p(-3, 1), p(3, 1)), circle)
        self.assertIsInstance(exact.points[0][0], m.QuadraticRoot)
        self.assertFalse(replace(exact, parameters=(exact.parameters[0],)*2).verify())

    def test_seeded_predicate_certificates(self):
        rng = random.Random(4093)
        p = m.Point
        polygon = m.Polygon((p(-3, 0), p(-1, -2), p(2, -2), p(0, 0), p(2, 3), p(-3, 4)))
        circle = m.Circle(p(0, 0), F(7, 3))
        for _ in range(130):
            a, b = (p(F(rng.randint(-15, 15), 3), F(rng.randint(-15, 15), 3)) for _ in range(2))
            with self.subTest(seed=4093, a=a, b=b):
                self.assertTrue(polygon.locate(a).verify())
                result = circle.intersect(m.Segment(a, b))
                flipped = circle.intersect(m.Segment(b, a))
                self.assertTrue(result.verify() and flipped.verify())
                self.assertEqual((result.relation, len(result.points)),
                                 (flipped.relation, len(flipped.points)))
