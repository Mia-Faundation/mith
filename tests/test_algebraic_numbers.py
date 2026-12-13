import json
import unittest
from fractions import Fraction as F

import mith as m


class AlgebraicNumberTests(unittest.TestCase):
    def test_real_root_arithmetic(self):
        a = m.nth_root(2, 3)
        self.assertIsInstance(a, m.AlgebraicReal)
        self.assertTrue(a.verify())
        self.assertTrue(1 < a < F(4, 3))
        self.assertEqual(a**3, 2)
        self.assertEqual(a*a*a, 2)
        self.assertEqual(a*(1/a), 1)
        self.assertEqual(a-a, 0)
        self.assertEqual((a+1)-1, a)
        self.assertEqual((2*a)/2, a)
        self.assertEqual(m.nth_root(-8, 3), -2)
        self.assertEqual(m.nth_root(F(9, 16), 2), F(3, 4))
        self.assertEqual(m.nth_root(a, 1), a)
        with self.assertRaises(ValueError):
            m.nth_root(-1, 2)
        with self.assertRaises(ZeroDivisionError):
            _ = a/0
        bounded = m.approximate(a, digits=33)
        self.assertGreaterEqual(bounded.upper**3, 2)
        self.assertLessEqual(bounded.lower**3, 2)
        data = json.loads(a.to_json())
        self.assertEqual(data["type"], "AlgebraicReal")
        self.assertEqual(data["coefficients"][-1]["numerator"], "1")

    def test_root_selection_and_polynomial_equivalence(self):
        root = m.algebraic_root("x^3-2")
        other = m.algebraic_root("(x-4)*(x^3-2)")
        self.assertEqual(root, other)
        self.assertNotEqual(root, m.algebraic_root("(x-4)*(x^3-2)", 1))
        self.assertEqual(m.algebraic_root("x^2-2", 0), -m.sqrt(2))
        self.assertEqual(m.algebraic_root("x^2-2", 1), m.sqrt(2))
        repeated = m.AlgebraicReal((4, 0, 0, -4, 0, 0, 1), 1, F(4, 3))
        self.assertTrue(repeated.verify())
        self.assertEqual(repeated, root)
        with self.assertRaises(ValueError):
            m.AlgebraicReal((-2, 0, 1), -2, 2)
        with self.assertRaises(ValueError):
            m.algebraic_root("x^2-2", 2)
        with self.assertRaises(ValueError):
            _ = m.nth_root(2, 5)+m.nth_root(3, 7)

    def test_radical_towers_and_mixed_fields(self):
        cube = m.nth_root(2, 3)
        fourth = m.nth_root(m.sqrt(2), 2)
        self.assertEqual(fourth**4, 2)
        self.assertEqual(m.sqrt(cube)**6, 2)
        nested = m.sqrt(1+m.sqrt(2))
        self.assertEqual(nested*nested, 1+m.sqrt(2))
        self.assertEqual(m.constructibility(cube).status, "not_constructible")
        self.assertTrue(1 < fourth < cube)
        mixed = cube+m.sqrt(3)
        self.assertEqual(mixed-m.sqrt(3), cube)
        reciprocal = 1/(m.AlgebraicReal.from_exact(m.sqrt(2))+1)
        self.assertEqual(reciprocal, m.sqrt(2)-1)
        self.assertEqual(m.nth_root(F(1, 10**18), 3), F(1, 10**6))

    def test_prime_fields_and_composite_residues(self):
        field = m.GF(7)
        self.assertEqual(field(-2), field(5))
        self.assertEqual(field(3)/field(2), field(5))
        self.assertEqual(field(F(3, 2)), field(5))
        self.assertEqual(field(2)**-1, field(4))
        for value in range(1, 7):
            self.assertEqual(field(value)**6, field(1))
        ring = m.ModularRing(12)
        self.assertEqual(ring(5).inverse(), ring(5))
        self.assertEqual(ring(3)*ring(4), ring(0))
        with self.assertRaises(ZeroDivisionError):
            ring(4).inverse()
        with self.assertRaises(ZeroDivisionError):
            ring(F(1, 2))
        with self.assertRaises(ValueError):
            _ = ring(3)+field(3)
        with self.assertRaises(ValueError):
            m.GF(21)
        data = json.loads(ring(-1).to_json())
        self.assertEqual(data["value"]["value"], "11")
        self.assertEqual(data["ring"]["modulus"]["value"], "12")

    def test_exact_algebraic_complex(self):
        i = m.I
        self.assertEqual(i*i, -1)
        self.assertEqual(i**-1, -i)
        z = m.sqrt(2)+i*m.sqrt(3)
        self.assertEqual(z.norm_squared, 5)
        self.assertEqual(z*z.conjugate(), 5)
        self.assertEqual(z*(1/z), 1)
        real = m.nth_root(2, 3)
        self.assertEqual(m.AlgebraicComplex(real, 1)*i, m.AlgebraicComplex(-1, real))
        self.assertEqual(m.AlgebraicComplex(2, 3), m.Complex(2, 3))
        with self.assertRaises(ZeroDivisionError):
            _ = z/0
