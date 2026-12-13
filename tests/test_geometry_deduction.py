import json
import unittest
from dataclasses import replace

import mith as m


class GeometryDeductionTests(unittest.TestCase):
    def setUp(self):
        self.a = m.Line(1, 2, 0)
        self.b = m.Line(-2, 1, 4)
        self.c = m.Line(2, 4, 14)
        self.d = m.Line(-2, 1, 8)
        claim = m.LineRelation
        self.facts = (claim(self.b, "perpendicular", self.a),
                      claim(self.b, "perpendicular", self.c),
                      claim(self.c, "perpendicular", self.d))

    def test_two_perpendicular_facts_prove_parallel(self):
        goal = m.LineRelation(self.a, "parallel", self.c)
        proof = m.prove_line_relation(goal, self.facts)
        self.assertTrue(proof.verify())
        self.assertEqual([step.rule for step in proof.steps],
                         ["coordinates", "symmetry", "coordinates", "compose_directions"])
        self.assertEqual(json.loads(proof.to_json())["verification"]["status"], "VERIFIED")
        incorrect = replace(proof.steps[-1], premises=(0, 2))
        self.assertFalse(replace(proof, steps=(*proof.steps[:-1], incorrect)).verify())

    def test_depth_limit_and_exact_fact_validation(self):
        goal = m.LineRelation(self.a, "perpendicular", self.d)
        self.assertTrue(m.prove_line_relation(goal, iter(self.facts), max_depth=3).verify())
        limited = m.prove_line_relation(goal, self.facts, max_depth=2)
        self.assertEqual(limited.verify().status, m.VerificationStatus.UNKNOWN)
        wrong = m.LineRelation(self.a, "parallel", self.b)
        with self.assertRaises(ValueError):
            m.prove_line_relation(goal, (*self.facts, wrong))
        circular = m.GeometryProofStep(goal, "symmetry", (0,))
        self.assertFalse(m.check_geometry_deduction(goal, (circular,)))
        unrelated = m.LineRelation(self.a, "parallel", m.Line(3, 6, 123))
        self.assertEqual(m.prove_line_relation(unrelated, self.facts).verify().status,
                         m.VerificationStatus.UNKNOWN)

    def test_reflexive_and_parallel_perpendicular_composition(self):
        claim = m.LineRelation
        self.assertTrue(m.prove_line_relation(claim(self.a, "parallel", self.a), ()).verify())
        facts = (claim(self.a, "parallel", self.c), claim(self.c, "perpendicular", self.d))
        proof = m.prove_line_relation(claim(self.a, "perpendicular", self.d), facts)
        self.assertTrue(proof.verify())
        self.assertFalse(replace(proof, goal=claim(self.a, "parallel", self.d)).verify())
