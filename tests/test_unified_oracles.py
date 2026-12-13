"""Optional independent oracles. Install the project's test extra to run all."""
import math
import platform
import random
import unittest
from fractions import Fraction
from importlib.util import find_spec

import mith as m


ENV = (platform.python_version(), platform.system(), platform.machine())


class OracleTests(unittest.TestCase):
    @unittest.skipUnless(find_spec("sympy"), "SymPy is an optional test oracle")
    def test_sympy_polynomial_roots_and_circle_values(self):
        import sympy as sp

        seed = 74819
        rng = random.Random(seed)
        t = sp.Symbol("x")
        x, y = m.symbols("x y")

        def rational(value):
            q = Fraction(value)
            return sp.Rational(q.numerator, q.denominator)

        for _ in range(24):
            coefficients = [rng.randint(-8, 8) for _ in range(3)]+[rng.randint(1, 8)]
            center = (rng.randint(-5, 5), rng.randint(-5, 5))
            radius, u, v = rng.randint(1, 8), rng.randint(-8, 8), rng.randint(-8, 8)
            with self.subTest(seed=seed, env=ENV, coefficients=coefficients,
                              center=center, r=radius, u=u, v=v):
                polynomial = m.Polynomial(coefficients)
                reference = sp.Poly(sum(c*t**i for i, c in enumerate(coefficients)), t)
                roots = m.Equation(polynomial.to_expression(), 0).solve().answer.elements
                self.assertEqual(len(roots), reference.count_roots(-sp.oo, sp.oo))
                for root in roots:
                    self.assertEqual(reference.count_roots(rational(root.lower), rational(root.upper)), 1)
                answer = m.Circle(m.Point(*center), radius).optimize(u*x+v*y).answer
                if isinstance(answer, m.QuadraticRoot):
                    answer = rational(answer.center)+rational(answer.scale)*sp.sqrt(rational(answer.radicand))
                expected = u*center[0]+v*center[1]+radius*sp.sqrt(u*u+v*v)
                self.assertEqual(sp.simplify(answer-expected), 0)

    @unittest.skipUnless(find_spec("sympy"), "SymPy is an optional test oracle")
    def test_sympy_general_algebraic_arithmetic(self):
        import sympy as sp

        alpha = m.nth_root(2, 3)
        beta = m.algebraic_root("x^2-3", 1)
        exact_alpha, exact_beta = sp.real_root(2, 3), sp.sqrt(3)
        symbol = sp.Symbol("t")
        for value, expected in ((alpha+beta, exact_alpha+exact_beta),
                                (alpha*beta, exact_alpha*exact_beta),
                                (alpha/beta, exact_alpha/exact_beta)):
            with self.subTest(env=ENV, expected=expected):
                self.assertTrue(value.verify())
                polynomial = sp.Poly(sum(sp.Rational(c.numerator, c.denominator)*symbol**i
                                         for i, c in enumerate(value.coefficients)), symbol)
                minimal = sp.Poly(sp.minimal_polynomial(expected, symbol), symbol)
                self.assertTrue(polynomial.rem(minimal).is_zero)
                lower, upper = value.bounds(30)
                lo = sp.Rational(lower.numerator, lower.denominator)
                hi = sp.Rational(upper.numerator, upper.denominator)
                self.assertLess(lo, expected.evalf(50))
                self.assertGreater(hi, expected.evalf(50))

    @unittest.skipUnless(find_spec("numpy") and find_spec("scipy"), "NumPy and SciPy are optional")
    def test_numpy_matrix_and_scipy_optimization(self):
        import numpy as np
        from scipy.optimize import minimize_scalar

        seed = 7360
        rng = random.Random(seed)
        for _ in range(20):
            raw = [[rng.randint(-30, 30) for _ in range(3)] for _ in range(3)]
            vector = [rng.randint(-30, 30) for _ in range(3)]
            u, v = vector[:2]
            if not (u or v):
                continue
            with self.subTest(seed=seed, env=ENV, matrix=raw, vector=vector):
                matrix = m.Matrix(raw)
                expected = (np.array(raw) @ vector).tolist()
                self.assertEqual(list(matrix.apply(vector)), expected)
                compact = m.Array((x for row in raw for x in row), shape=(3, 3))
                self.assertEqual(list((compact @ m.Array(vector)).view), expected)
                objective = f"({u})*x+({v})*y"
                circle = m.Circle(m.Point(1, -2), 7)
                result = circle.optimize(objective)
                phase = math.atan2(v, u)
                ref = minimize_scalar(lambda t: -(u*(1+7*math.cos(t))+v*(-2+7*math.sin(t))),
                                      bounds=(phase-1, phase+1), method="bounded")
                self.assertTrue(ref.success, ref)
                self.assertAlmostEqual(float(result.answer), -ref.fun, places=8)

    @unittest.skipUnless(find_spec("mpmath"), "mpmath is an optional test oracle")
    def test_mpmath_certified_intervals(self):
        import mpmath as mp

        with mp.workdps(85):
            for n in (2, 3, 7, 10, 41, 257):
                with self.subTest(env=ENV, radicand=n):
                    enclosure = m.approximate(m.sqrt(n), digits=55)
                    expected = mp.sqrt(n)
                    low = mp.mpf(enclosure.lower.numerator)/enclosure.lower.denominator
                    high = mp.mpf(enclosure.upper.numerator)/enclosure.upper.denominator
                    self.assertLessEqual(low, expected)
                    self.assertLessEqual(expected, high)


if find_spec("hypothesis"):
    from hypothesis import given, seed, settings, strategies as st

    class PropertyTests(unittest.TestCase):
        @seed(38347)
        @settings(max_examples=90, deadline=None, database=None)
        @given(st.lists(st.integers(-50, 50), min_size=1, max_size=7),
               st.integers(-20, 20), st.integers(1, 30))
        def test_polynomial_evaluation(self, coefficients, numerator, denominator):
            value = Fraction(numerator, denominator)
            polynomial = m.Polynomial(coefficients)
            expected = sum(Fraction(c)*value**i for i, c in enumerate(coefficients))
            actual = polynomial.to_expression("z").subs(z=value)
            self.assertEqual(actual, m.as_expression(expected),
                             (38347, ENV, coefficients, value, actual, expected))
else:
    class PropertyTests(unittest.TestCase):
        @unittest.skip("Hypothesis is an optional test dependency")
        def test_polynomial_evaluation(self):
            pass
