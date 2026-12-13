import random
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class SegmentTests(unittest.TestCase):
    def test_relations_and_certificate(self):
        p = m.Point
        main = m.Segment(p(0, 0), p(4, 0))
        for segment, relation, expected in (
            (m.Segment(p(1, -1), p(2, 1)), "crossing", (p(F(3, 2), 0),)),
            (m.Segment(p(4, 0), p(4, 1)), "touching", (p(4, 0),)),
            (m.Segment(p(5, 0), p(1, 0)), "overlapping", (p(1, 0), p(4, 0))),
            (m.Segment(p(5, 0), p(8, 0)), "disjoint", ()),
            (m.Segment(p(2, 0), p(2, 0)), "touching", (p(2, 0),)),
            (m.Segment(p(2, 1), p(2, 1)), "disjoint", ()),
            (m.Segment(p(4, 0), p(0, 0)), "overlapping", (p(0, 0), p(4, 0))),
        ):
            with self.subTest(segment=segment):
                result = m.intersect(main, segment)
                self.assertEqual((result.relation, result.points), (relation, expected))
                self.assertTrue(result.verify())
                self.assertEqual(segment.intersect(main).points, expected)
                self.assertFalse(replace(result, relation="invalid").verify())
                self.assertIn("<svg", result.diagram().svg)

    def test_seeded_reversal_and_near_collinearity(self):
        rng = random.Random(317)
        for _ in range(120):
            a, b, c, d = (m.Point(F(rng.randint(-10, 10), 7), F(rng.randint(-10, 10), 11))
                          for _ in range(4))
            with self.subTest(seed=317, endpoints=(a, b, c, d)):
                result = m.intersect(m.Segment(a, b), m.Segment(c, d))
                reversed_result = m.intersect(m.Segment(d, c), m.Segment(b, a))
                self.assertTrue(result.verify() and reversed_result.verify())
                self.assertEqual((result.relation, result.points),
                                 (reversed_result.relation, reversed_result.points))
        a, b = m.Point(0, 0), m.Point(1, 1)
        c = m.Point(1, 1 + F(1, 10**50))
        self.assertEqual(m.orientation(a, b, c), F(1, 10**50))
        self.assertEqual(m.intersect(m.Segment(a, b), m.Segment(c, c)).relation, "disjoint")
