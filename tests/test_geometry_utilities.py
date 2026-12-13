import random
import unittest
from fractions import Fraction as F

import mith as m


class GeometryUtilityTests(unittest.TestCase):
    def test_hull_degenerate_and_polygon_metrics(self):
        p = m.Point
        self.assertIsNone(m.convex_hull([]))
        self.assertEqual(m.convex_hull([p(1, 1)]*2), p(1, 1))
        self.assertEqual(m.convex_hull((p(1, 1), p(0, 0), p(3, 3))), m.Segment(p(0, 0), p(3, 3)))
        shape = m.convex_hull((p(3, 2), p(0, 0), p(1, 1), p(0, 2), p(3, 0), p(1, 0)))
        self.assertEqual(shape.area, 6)
        self.assertEqual(shape.centroid(), p(F(3, 2), 1))
        self.assertEqual(m.Polygon(shape.vertices[::-1]).centroid(), shape.centroid())
        self.assertEqual(shape.distance_squared(p(1, 1)), 0)
        self.assertEqual(shape.distance_squared(p(1, 1), boundary_only=True), 1)
        self.assertEqual(shape.distance_squared(p(4, 3)), 2)
        triangle = m.Polygon((p(0, 0), p(4, 0), p(0, 2)))
        self.assertEqual(triangle.centroid(), p(F(4, 3), F(2, 3)))
        bowtie = m.Polygon((p(0, 0), p(4, 4), p(0, 4), p(4, 0)))
        with self.assertRaises(ValueError):
            _ = bowtie.area
        with self.assertRaises(ValueError):
            bowtie.centroid()

    def test_projection_to_closed_segment(self):
        p = m.Point
        segment = m.Segment(p(0, 0), p(2, 2))
        self.assertEqual(segment.length_squared, 8)
        self.assertEqual(segment.closest_point(p(0, 2)), p(1, 1))
        self.assertEqual(segment.distance_squared(p(0, 2)), 2)
        self.assertEqual(segment.closest_point(p(4, 2)), p(2, 2))
        self.assertEqual(segment.closest_point(p(-4, -1)), p(0, 0))
        self.assertEqual(m.Segment(p(2, 2), p(2, 2)).distance_squared(p(0, 2)), 4)

    def test_affine_images_and_implicit_equation(self):
        p = m.Point
        transform = m.AffineMap2D.translation(3, 4) @ m.AffineMap2D.scale(1, 2)
        line = m.Line(1, 1, 2)
        sample = p(1, 1)
        image = transform(line)
        self.assertTrue(image.contains(transform(sample)))
        self.assertTrue(transform(line.to_equation()).equivalent(image.to_equation()))
        circle = m.Circle(p(0, 0), 2)
        ellipse = transform(circle)
        self.assertIsInstance(ellipse, m.Equation)
        self.assertTrue(ellipse.holds(x=5, y=4))
        self.assertTrue(ellipse.holds(x=3, y=8))
        self.assertFalse(ellipse.holds(x=3, y=4))
        self.assertTrue(transform.inverse()(ellipse).equivalent(circle.to_equation()))
        ellipse_object = ellipse.geometry()
        self.assertIsInstance(ellipse_object, m.Ellipse)
        self.assertEqual(ellipse_object.center, p(3, 4))
        self.assertTrue(ellipse_object.contains(p(3, 8)))
        self.assertEqual(ellipse_object.intersect(m.Line(0, 1, 4)).solutions,
                         ((1, 4), (5, 4)))
        self.assertEqual(ellipse_object.intersect(m.Line(0, 1, 8)).solutions, ((3, 8),))
        self.assertEqual(transform.inverse()(ellipse_object), circle)
        rotated = m.Equation("5*x^2+4*x*y+5*y^2-14*x-14*y=0")
        self.assertTrue(rotated.geometry().to_equation().equivalent(rotated))
        similar = m.AffineMap2D.translation(-2, 1) @ m.AffineMap2D.rotation(F(3, 5), F(4, 5))
        changed = similar(circle)
        self.assertEqual(changed, m.Circle(p(-2, 1), 2))
        self.assertEqual(similar.inverse()(changed), circle)
        segment = m.Segment(p(1, 1), p(2, 2))
        self.assertEqual(transform(segment), m.Segment(p(4, 6), p(5, 8)))
        triangle = m.Triangle(p(0, 0), p(1, 0), p(1, 1))
        self.assertEqual(transform(triangle).b, p(4, 4))
        with self.assertRaises(ValueError):
            m.AffineMap2D.scale(1, 0)
        with self.assertRaises(ValueError):
            m.AffineMap2D.rotation(1, 1)

    def test_seeded_affine_invariants(self):
        rng = random.Random(38143)
        for _ in range(32):
            x, y, u, v = (F(rng.randint(-12, 12), 3) for _ in range(4))
            sample = m.Point(x, y)
            first = m.AffineMap2D(m.Matrix(((1, u), (0, 1))), m.Vector(u, v))
            second = m.AffineMap2D.scale(F(-2, 3), F(3, 2))
            polygon = m.Polygon((m.Point(0, 0), m.Point(1, 0), m.Point(0, 2)))
            with self.subTest(seed=38143, input=(x, y, u, v)):
                transform = first @ second
                self.assertEqual(transform(sample), first(second(sample)))
                self.assertEqual(transform.inverse()(transform(sample)), sample)
                self.assertEqual(transform(polygon).area, abs(transform.determinant)*polygon.area)
                self.assertEqual(transform(polygon).centroid(), transform(polygon.centroid()))
