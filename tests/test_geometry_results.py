import random
import tempfile
import unittest
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree

import mith as m


class GeometryResultTests(unittest.TestCase):
    def test_proof_decisions_and_formats(self):
        a, b, c, d = (m.Point(-1, -1), m.Point(1, -1),
                      m.Point(1, 1), m.Point(-1, 1))
        proof = m.prove_concyclic(a, b, c, d)
        self.assertEqual(proof.status, "proved")
        self.assertTrue(proof.verify())
        self.assertFalse(replace(proof, witness=()).verify())
        self.assertEqual(proof.to_dict()["witness"][1:], (F(2), F(2)))
        for output in (proof.text(), proof.to_markdown(), proof.to_latex()):
            self.assertIn("proved", output)
        self.assertEqual(m.prove_concyclic(a, b, c, a).status, "unknown")
        self.assertFalse(m.prove_concyclic(a, b, c, a).verify())
        collinear_case = m.prove_concyclic(a, b, m.Point(2, -1), d)
        self.assertEqual(collinear_case.status, "disproved")
        self.assertTrue(collinear_case.verify())
        self.assertEqual(m.prove_concyclic(a, b, c, m.Point(0, 0)).status, "disproved")
        self.assertTrue(m.prove_perpendicular(m.Line.through(a, b), m.Line.through(b, c)).verify())
        self.assertEqual(m.prove_parallel(m.Line.through(a, b), m.Line.through(c, d)).status, "proved")
        self.assertEqual(m.prove_equal_length(a, b, b, c).status, "proved")

    def test_triangle_proofs_and_degeneracy(self):
        a, b, c = m.Point(0, 0), m.Point(2, 0), m.Point(0, 2)
        first = m.Triangle(a, b, c)
        larger = m.Triangle(a, m.Point(4, 0), m.Point(0, 4))
        permuted = m.Triangle(b, c, a)
        self.assertEqual(m.prove_similar(first, larger).status, "proved")
        self.assertEqual(m.prove_congruent(first, larger).status, "disproved")
        self.assertEqual(m.prove_congruent(first, permuted).status, "proved")
        self.assertEqual(m.prove_congruent(first, permuted, ordered=True).status, "disproved")
        with self.assertRaises(ValueError):
            m.Triangle(a, b, a)
        self.assertTrue(m.circumcenter(a, b, a).verify())

    def test_line_and_circle_relations(self):
        origin = m.Point(0, 0)
        circle = m.Circle(origin, 5)
        for center, radius, relation, count in (
            (origin, 5, "coincident", 0), (origin, 3, "disjoint", 0),
            (m.Point(1, 0), 1, "disjoint", 0),
            (m.Point(10, 0), 5, "tangent", 1),
            (m.Point(2, 0), 3, "tangent", 1),
            (m.Point(1, 2), 5, "secant", 2),
            (m.Point(11, 0), 5, "disjoint", 0),
            (m.Point(6, 0), 5, "secant", 2),
        ):
            with self.subTest(center=center, radius=radius):
                result = m.intersect(circle, m.Circle(center, radius))
                self.assertEqual((result.relation, len(result.points)), (relation, count))
                self.assertTrue(result.verify())
                self.assertFalse(replace(result, status="invalid").verify())
        base = m.Line(1, 0, 1)
        for line, expected in ((m.Line(2, 0, 2), "coincident"),
                               (m.Line(1, 0, 2), "disjoint"),
                               (m.Line(0, 1, 1), "crossing")):
            self.assertEqual(m.intersect(base, line).relation, expected)
            self.assertTrue(m.intersect(base, line).verify())
            self.assertTrue(m.intersect_lines(base, line).verify())

    def test_irrational_coordinates_and_tampered_certificate(self):
        origin = m.Point(0, 0)
        result = m.intersect(m.Line(0, 1, F(1, 2)), m.Circle(origin, 1))
        self.assertTrue(result.verify())
        self.assertIsInstance(result.points[0][0], m.QuadraticRoot)
        self.assertFalse(replace(result, solutions=(result.points[0],)*2).verify())
        x, y = result.points[0]
        same = m.QuadraticRoot(x.center, x.scale/2, x.radicand*4)
        self.assertFalse(replace(result, solutions=((x, y), (same, y))).verify())
        self.assertTrue(replace(result, solutions=((same, y), result.points[1])).verify())

    def test_altitude_and_svg(self):
        a, b, c = m.Point(0, 0), m.Point(6, 0), m.Point(2, 4)
        result = m.altitude(m.Triangle(a, b, c))
        self.assertIsInstance(result, m.Solution)
        self.assertIsInstance(result, m.ConstructionResult)
        self.assertEqual(result.foot, m.Point(3, 3))
        self.assertTrue(result.verify())
        self.assertFalse(replace(result, solutions=((F(2), F(4)),)).verify())
        circle = m.circumcircle(a, b, c)
        self.assertEqual(circle.radius_squared, F(10))
        self.assertTrue(m.intersect(circle, m.Line.through(a, b)).verify())
        with tempfile.TemporaryDirectory() as folder:
            output = result.diagram().save(Path(folder) / "altitude.svg")
            root = ElementTree.parse(output).getroot()
            ns = {"svg": "http://www.w3.org/2000/svg"}
            self.assertEqual({node.text for node in root.findall("svg:text", ns)}, set("ABCH"))

    def test_seeded_exact_collinearity(self):
        rng = random.Random(106)
        for _ in range(80):
            x, y, u, v, t = [rng.randint(-20, 20) for _ in range(5)]
            a, b = m.Point(x, y), m.Point(x+u, y+v)
            c = m.Point(x+t*u, y+t*v)
            proof = m.prove_collinear(a, b, c)
            self.assertEqual(proof.status, "proved")
            self.assertTrue(proof.verify())
            if u or v:
                moved = m.Point(c.x-v, c.y+u)
                self.assertEqual(m.prove_collinear(a, b, moved).status, "disproved")
