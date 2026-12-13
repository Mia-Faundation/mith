import unittest
from dataclasses import replace

import mith as m


class IncidenceTests(unittest.TestCase):
    def test_coincidence_transfers_incidence(self):
        a, b, c = (m.Point(i, 0) for i in range(3))
        line, scaled = m.Line(0, 1, 0), m.Line(0, 2, 0)
        goal = m.CollinearPoints(a, b, c)
        incidence = (m.PointOnLine(a, line), m.PointOnLine(a, scaled),
                     m.PointOnLine(b, line), m.PointOnLine(c, scaled))
        parallel = m.LineRelation(line, "parallel", scaled)
        self.assertEqual(m.prove_collinearity_from_facts(goal, incidence).verify().status,
                         m.VerificationStatus.UNKNOWN)
        proof = m.prove_collinearity_from_facts(goal, (*incidence, parallel))
        self.assertTrue(proof.verify())
        self.assertIn("parallel_shared_point", [s.rule for s in proof.steps])
        self.assertIn("transfer_incidence", [s.rule for s in proof.steps])
        self.assertEqual(proof.steps[-1].rule, "common_line")
        bad = replace(proof.steps[-1], premises=proof.steps[-1].premises[::-1])
        self.assertFalse(replace(proof, steps=(*proof.steps[:-1], bad)).verify())

    def test_parallel_distinct_lines_do_not_transfer_point(self):
        a, b, c = m.Point(0, 0), m.Point(1, 0), m.Point(2, 1)
        line, other = m.Line(0, 1, 0), m.Line(0, 1, 1)
        goal = m.CollinearPoints(a, b, c)
        facts = (m.PointOnLine(a, line), m.PointOnLine(b, line),
                 m.PointOnLine(c, other), m.LineRelation(line, "parallel", other))
        self.assertEqual(m.prove_collinearity_from_facts(goal, facts).verify().status,
                         m.VerificationStatus.UNKNOWN)
        with self.assertRaises(ValueError):
            m.prove_collinearity_from_facts(goal, (*facts, m.PointOnLine(a, other)))
        forged = m.GeometryProofStep(m.CoincidentLines(line, other), "coordinates")
        self.assertFalse(m.check_geometry_deduction(forged.conclusion, (forged,)))

    def test_given_common_line_needs_no_transfer(self):
        line = m.Line(1, -1, 0)
        points = tuple(m.Point(i, i) for i in range(3))
        goal = m.CollinearPoints(*points)
        result = m.prove_collinearity_from_facts(goal, (m.PointOnLine(p, line) for p in points),
                                                max_transfers=0)
        self.assertTrue(result.verify())
        self.assertEqual([step.rule for step in result.steps], ["coordinates"]*3+["common_line"])
