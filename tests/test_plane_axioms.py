import json
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class PlaneAxiomTests(unittest.TestCase):
    def setUp(self):
        self.plane = m.EuclideanPlane()

    def test_incidence_construction_and_uniqueness(self):
        a, b = m.Point(F(1, 3), F(1, 3)), m.Point(2, 2)
        instance = self.plane.line_through(a, b)
        self.assertTrue(instance.verify())
        self.assertTrue(instance.prove_unique(m.Line(2, -2, 0)).verify())
        self.assertFalse(instance.prove_unique(m.Line(1, 0, a.x)).verify())
        self.assertFalse(replace(instance, inputs=(a, a)).verify())
        with self.assertRaises(ValueError):
            self.plane.line_through(a, a)
        serialized = json.loads(instance.to_json())
        self.assertEqual(serialized["axiom"], "line_through_distinct_points")
        self.assertEqual(serialized["verification"]["status"], "VERIFIED")

    def test_playfair_hypothesis_and_uniqueness(self):
        line, p = m.Line(0, 1, 0), m.Point(F(1, 7), F(2, 3))
        instance = self.plane.parallel_through(line, p)
        self.assertTrue(instance.verify())
        self.assertTrue(instance.prove_unique(m.Line(0, 3, 2)).verify())
        self.assertFalse(instance.prove_unique(m.Line(0, 1, 0)).verify())
        self.assertFalse(instance.prove_unique(m.Line(1, 0, p.x)).verify())
        self.assertFalse(replace(instance, inputs=(line, m.Point(0, 0))).verify())
        with self.assertRaises(ValueError):
            self.plane.parallel_through(line, m.Point(0, 0))

    def test_order_and_existence(self):
        a, b = m.Point(0, 0), m.Point(F(2, 3), F(1, 2))
        extension = self.plane.extend_segment(a, b)
        self.assertEqual(extension.answer, m.Point(F(4, 3), 1))
        self.assertTrue(extension.verify())
        for wrong in (a, b, m.Point(F(1, 3), F(1, 4)), m.Point(1, 0)):
            self.assertFalse(replace(extension, answer=wrong).verify())
        for line in (m.Line(1, 0, F(2, 7)), m.Line(1, 2, 4)):
            instance = self.plane.points_on_line(line)
            self.assertTrue(instance.verify())
            self.assertFalse(replace(instance, answer=(a, a)).verify())
        frame = self.plane.noncollinear_frame()
        self.assertTrue(frame.verify())
        self.assertFalse(replace(frame, answer=(a, b, a)).verify())
        with self.assertRaises(NotImplementedError):
            frame.prove_unique(m.Line(0, 1, 0))
