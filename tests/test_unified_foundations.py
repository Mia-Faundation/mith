import json
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class FoundationsTests(unittest.TestCase):
    def test_symbolic_normal_form_and_independent_kernel(self):
        x, y = m.symbols("x y")
        factored = (x+y)**2
        expanded = x*x+2*x*y+y*y
        self.assertEqual(factored.expand(), expanded.expand())
        theorem = m.Equation(factored, expanded)
        proof = m.prove_identity(theorem)
        self.assertTrue(proof.verify())
        self.assertEqual(json.loads(proof.to_json())["verification"]["status"], "VERIFIED")
        reverse = m.Equation(expanded, factored)
        identity = m.Equation(factored, factored)
        steps = (*proof.derivation, m.ProofStep(reverse, "symmetry", (0,)),
                 m.ProofStep(identity, "transitivity", (0, 1)))
        self.assertTrue(m.check_identity(identity, steps))
        self.assertFalse(m.check_identity(reverse, steps))
        self.assertFalse(m.check_identity(reverse, (m.ProofStep(reverse, "symmetry", (0,)),)))
        self.assertEqual(m.prove_identity(m.Equation(x*x, x)).verify().status,
                         m.VerificationStatus.FAILED)
        self.assertEqual(m.prove_identity(m.Equation(m.sin(x), x)).verify().status,
                         m.VerificationStatus.UNKNOWN)

    def test_checked_lemma_chaining(self):
        x, = m.symbols("x")
        first, mid, last = x*(x+1), x*x+x, x+x*x

        def lift(a, b):
            proof = m.prove_identity(m.Equation(a, b))
            statement = m.Equation(m.sin(a), m.sin(b))
            return m.IdentityProof(statement, (*proof.steps,
                                  m.ProofStep(statement, "trig_congruence", (0,))))

        goal = m.Equation(m.sin(first), m.sin(last))
        one, two = lift(first, mid), lift(last, mid)
        self.assertEqual(m.prove_identity(goal).verify().status, m.VerificationStatus.UNKNOWN)
        result = m.prove_identity(goal, lemmas=(one, two))
        self.assertTrue(result.verify())
        self.assertEqual(result.steps[-1].rule, "transitivity")
        with self.assertRaises(ValueError):
            m.prove_identity(goal, lemmas=(replace(one, derivation=()),))

    def test_array_storage_shape_and_numerical_operations(self):
        vector = m.Array([F(1, 2), 2, 3, 4])
        matrix = vector.reshape(2, 2)
        self.assertEqual(matrix.nbytes, 32)
        self.assertTrue(matrix.view.readonly)
        self.assertIs(matrix.view.obj, vector.view.obj)
        self.assertEqual(matrix[-1, -1], 4)
        self.assertEqual(tuple((matrix @ m.Array([4, 3])).view), (8, 24))
        self.assertEqual(tuple((matrix @ m.Array([1, 0, 0, 1], shape=(2, 2))).view),
                         tuple(matrix.view))
        self.assertEqual(m.Array([1e16, 1, -1e16]).dot(m.Array([1, 1, 1])), 1)
        empty = m.Array([], shape=(2, 0))
        self.assertEqual(tuple((empty @ m.Array([])).view), (0.0, 0.0))
        self.assertEqual(json.loads(vector.to_json())["accuracy"], "uncertified_binary64")
        for shape in ((1,), (-2, -2), (True, 4)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                vector.reshape(*shape)
        with self.assertRaises(ValueError):
            matrix @ m.Array([1])
        with self.assertRaises(ValueError):
            m.Array([float("nan")])
        with self.assertRaises(IndexError):
            _ = matrix[2, 0]

    def test_linear_system_dispatch_and_certificate(self):
        x, y, z = m.symbols("x y z")
        linear = m.solve_equations(m.Equation(x+y, 3), m.Equation(x-y, 1))
        self.assertEqual(linear.status, "solved")
        self.assertEqual(linear.answer.at(), (2, 1))
        self.assertTrue(linear.verify())
        self.assertFalse(replace(linear, steps=()).verify())
        self.assertFalse(replace(linear, answer=replace(linear.answer, particular=(1, 2))).verify())
        infinite = m.solve_equations(m.Equation(x+2*y+z, 6), m.Equation(2*x+4*y+2*z, 12))
        self.assertEqual(infinite.status, "infinite")
        self.assertEqual(infinite.answer.free_variables, ("y", "z"))
        self.assertEqual(infinite.answer.at(1, 3), (1, 1, 3))
        self.assertTrue(infinite.verify())
        self.assertFalse(replace(infinite, answer=replace(infinite.answer, directions=())).verify())
        incompatible = m.solve_equations("x+y=2", "x+y=3")
        self.assertEqual(incompatible.status, "empty")
        self.assertTrue(incompatible.verify())
        switched = m.solve_equations("y=2", "x=1", variables=("x", "y"))
        self.assertEqual(switched.answer.at(), (1, 2))
        self.assertTrue(switched.verify())
        self.assertTrue(m.solve_equations("x^3-2=0").verify())
        self.assertEqual(m.solve_equations("x^2+y^2=25", "x=3").solutions, ((3, -4), (3, 4)))
        with self.assertRaises(NotImplementedError):
            m.solve_equations(m.Equation(x*y+z, 1), m.Equation(y+z, 3))
