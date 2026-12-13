import json
import unittest
from dataclasses import replace
from fractions import Fraction as F

import mith as m


class FoundationsTests(unittest.TestCase):
    def test_successor_trace(self):
        proof = m.prove_natural_addition(1, 1)
        self.assertEqual(proof.answer, 2)
        self.assertEqual(proof.steps, (m.AdditionState(1, 0), m.AdditionState(0, 1)))
        self.assertTrue(proof.verify())
        self.assertFalse(replace(proof, answer=3).verify())
        self.assertFalse(replace(proof, steps=(proof.steps[0], m.AdditionState(0, 2))).verify())
        self.assertTrue(m.prove_natural_addition(0, 0).verify())
        self.assertTrue(m.prove_natural_addition(12, 256).verify())
        for value in (-1, True, 257):
            with self.assertRaises(ValueError):
                m.prove_natural_addition(1, value)

    def test_polynomial_limit_and_derivative(self):
        x, = m.symbols("t")
        f = x**3 + 2*x
        limit = m.prove_polynomial_limit(f, F(1, 3), variable=x)
        self.assertEqual(limit.answer, F(19, 27))
        self.assertTrue(limit.verify())
        self.assertFalse(replace(limit, answer=F(0)).verify())
        proof = m.prove_polynomial_derivative(f, variable=x)
        self.assertEqual(proof.answer, m.Polynomial([2, 0, 3]))
        self.assertTrue(proof.verify())
        self.assertTrue(m.prove_polynomial_derivative("x^24+1").verify())
        self.assertTrue(m.prove_polynomial_derivative(7).verify())
        self.assertTrue(m.prove_polynomial_derivative("_h^2", variable="_h").verify())
        self.assertFalse(replace(proof, difference_quotient=m.as_expression(0)).verify())
        self.assertFalse(replace(proof, derivative_coefficients=(F(0),)).verify())
        with self.assertRaises(NotImplementedError):
            m.prove_polynomial_derivative(m.sin(x), variable=x)
        with self.assertRaises(TypeError):
            m.prove_polynomial_derivative(0.1)

    def test_integral_checks_antiderivative_and_bounds(self):
        proof = m.prove_polynomial_integral("x^2", 0, 1)
        self.assertEqual(proof.answer, F(1, 3))
        self.assertTrue(proof.verify())
        self.assertTrue(m.prove_polynomial_integral("x^23", 0, 1).verify())
        self.assertEqual(m.prove_polynomial_integral("x^2", 1, 0).answer, F(-1, 3))
        self.assertEqual(m.prove_polynomial_integral("x^2", 1, 1).answer, F(0))
        self.assertFalse(replace(proof, answer=F(1)).verify())
        other = m.prove_polynomial_derivative("x^2")
        self.assertFalse(replace(proof, antiderivative=other).verify())
        data = json.loads(proof.to_json())
        self.assertEqual(data["verification"]["status"], "VERIFIED")
        self.assertEqual(data["answer"]["denominator"], "3")
