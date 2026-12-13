import json
import random
import unittest
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction as F

import mith as m


class UnifiedTests(unittest.TestCase):
    def test_symbolic_differentiation_and_substitution(self):
        x, y = m.symbols("x y")
        function = m.sin(x) + x*y
        self.assertEqual(m.diff(function, x), m.cos(x)+y)
        self.assertEqual(function.subs(x=2, y=3), m.sin(2)+6)
        self.assertEqual(m.diff(m.sin(x*x), x).subs(x=0), m.as_expression(0))
        self.assertEqual(m.diff("x^2"), m.Polynomial([0, 2]))
        self.assertEqual(x.subs(x=y, y=2), y)
        self.assertEqual(hash(x), hash(m.Symbol("x")))
        with self.assertRaises(FrozenInstanceError):
            x.extra = "mutable"
        with self.assertRaises(NotImplementedError):
            m.as_expression("x/x")
        with self.assertRaises(TypeError):
            m.as_expression(0.1)

    def test_polynomial_bridge_and_parser_fuzz(self):
        rng = random.Random(2213)
        for _ in range(80):
            coefficients = [F(rng.randint(-10, 10), rng.randint(1, 7)) for _ in range(5)]
            value = F(rng.randint(-10, 10), rng.randint(1, 7))
            text = " + ".join(f"({c})*x^{i}" for i, c in enumerate(coefficients))
            with self.subTest(seed=2213, text=text, value=value):
                poly = m.Polynomial(coefficients)
                self.assertEqual(poly.to_expression("t").polynomial("t"), poly)
                self.assertEqual(m.as_expression(text).subs(x=value),
                                 m.as_expression(sum(c*value**i for i, c in enumerate(coefficients))))
        for invalid in ("lambda: 1", "f(x)", "x.__class__", "[x]", "1/0", "x^-1", "2^999", "x # text"):
            with self.subTest(invalid=invalid):
                with self.assertRaises((ValueError, NotImplementedError, ZeroDivisionError)):
                    m.as_expression(invalid)

    def test_circle_and_line_round_trip(self):
        eq = m.Equation("2*x^2+2*y^2-8*x+4*y=4")
        circle = eq.geometry()
        self.assertEqual(circle.center, m.Point(2, -1))
        self.assertEqual(circle.radius_squared, F(7))
        self.assertEqual(circle.area(), 7*m.PI)
        self.assertTrue(circle.to_equation().equivalent(eq))
        result = circle.intersect(m.Equation("y=-1"))
        self.assertEqual(len(result.solutions), 2)
        self.assertTrue(result.verify())
        self.assertTrue(all(isinstance(x, m.QuadraticRoot) for x, y in result.solutions))
        unit = m.Circle(m.Point(0, 0), 5)
        point = m.Point(3, 4)
        self.assertTrue(unit.contains(point))
        self.assertTrue(unit.tangent_at(point).contains(point))
        with self.assertRaises(ValueError):
            unit.tangent_at(m.Point(0, 0))
        with self.assertRaises(NotImplementedError):
            m.Equation("x^2+y^2=-1").geometry()
        line = m.Equation("3*x+5*y=2").geometry()
        x, y = m.symbols("x y")
        line_result = m.optimize(x*x+y*y, m.constraint_of(line), goal="min")
        self.assertEqual(line_result.value, F(2, 17))
        parameterization = line.parameterize()
        self.assertTrue(line.contains(parameterization(F(-3, 7))))
        self.assertTrue(parameterization.to_equation().equivalent(line.to_equation()))
        restricted = line.parameterize(domain=m.Interval(0, 1, True, True))
        with self.assertRaises(NotImplementedError):
            restricted.to_equation()
        with self.assertRaises(ValueError):
            restricted(2)

    def test_set_completeness_and_tampering(self):
        equation = m.Equation("(x-1)^2*(x+2)*(x^2-2)=0")
        result = equation.solve(digits=9)
        self.assertEqual(len(result.answer.elements), 4)
        self.assertIs(result.answer.to_relation(), equation)
        self.assertTrue(result.verify())
        self.assertTrue(result.answer.contains(result.answer.elements[0]))
        self.assertTrue(result.answer.contains(1))
        self.assertFalse(result.answer.contains(0))
        shortened = replace(result.answer, elements=result.answer.elements[1:])
        self.assertEqual(replace(result, solution_set=shortened).verify().status,
                         m.VerificationStatus.FAILED)
        doubled = replace(result.answer, elements=(result.answer.elements[0],)*4)
        self.assertFalse(replace(result, solution_set=doubled).verify())
        self.assertTrue(m.solve(m.Equation("x=x")).verify())
        self.assertTrue(m.Equation("x^2+1=0").solve().verify())
        with self.assertRaises(NotImplementedError):
            m.Equation("x=y").solve()
        region = m.Inequality("x^2+y^2<=1").feasible_region("x", "y")
        self.assertTrue(region.contains(0, 1))
        self.assertFalse(region.contains(1, 1))
        self.assertEqual(len(m.Inequality("x^2<=1").solve().solutions), 1)

    def test_function_graph_extrema_and_linear_map(self):
        x, y = m.symbols("x y")
        domain = m.Interval(-2, 2, True, True)
        f = m.Function(x*x, domain=domain)
        graph = f.graph()
        self.assertTrue(graph.contains(F(1, 2), F(1, 4)))
        self.assertEqual(graph.to_function(), f)
        self.assertEqual(m.Function.from_graph_equation(graph.equation, domain=graph.domain), f)
        self.assertEqual(f.differentiate()(2), m.as_expression(4))
        with self.assertRaises(ValueError):
            f(3)
        self.assertEqual(f.extrema().maximizers, (-2, 2))
        matrix = m.Matrix(((1, 2), (3, 4)))
        self.assertEqual((matrix @ matrix).rows, ((7, 10), (15, 22)))
        transform = matrix.linear_transform()
        vector = m.vector_from((2, 3))
        self.assertEqual(transform(m.coordinates(vector)), (8, 18))
        self.assertEqual(transform.to_matrix(), matrix)
        self.assertEqual(matrix.rref(), (m.Matrix(((1, 0), (0, 1))), (0, 1)))

    def test_inference_verification_and_json(self):
        x, y = m.symbols("x y")
        equation = m.Equation("2*x^2+2*y^2=50")
        p = m.Problem().define(equation).find("maximum of 3x+4y")
        result = p.solve()
        self.assertEqual(result.answer, 25)
        self.assertEqual(result.points, ((3, 4),))
        self.assertIs(result.constraint.relation, equation)
        self.assertEqual(result.verify().status, m.VerificationStatus.VERIFIED)
        self.assertEqual(len(result.strategies), 2)
        self.assertFalse(replace(result, answer=24).verify())
        self.assertFalse(replace(result, points=((3, -4),)).verify())
        self.assertFalse(replace(result, strategies=()).verify())
        irrational = m.solve_optimum(x+y, equation, max_strategies=1)
        self.assertTrue(irrational.verify())
        data = json.loads(irrational.to_json())
        self.assertEqual(data["answer"]["type"], "QuadraticRoot")
        self.assertEqual(data["verification"]["status"], "VERIFIED")
        self.assertEqual(len(data["strategies"]), 1)
        bounds = m.approximate(irrational.answer, digits=20)
        self.assertLessEqual(bounds.absolute_error, F(1, 2*10**20))
        self.assertLess(bounds.lower**2, 50)
        self.assertGreater(bounds.upper**2, 50)
        self.assertEqual(len(json.loads(m.to_json(10**4400))["value"]), 4401)
        self.assertEqual(m.Verification(()).status, m.VerificationStatus.UNKNOWN)
        partial = m.Verification((m.Check("soundness", True), m.Check("completeness", None)))
        self.assertEqual(partial.status, m.VerificationStatus.PARTIAL)
        with self.assertRaises(NotImplementedError):
            m.solve_optimum(x*y, equation)
        with self.assertRaises(ValueError):
            m.solve_optimum(x+y, equation, max_strategies=3)

    def test_metamorphic_translation_and_scaling(self):
        rng = random.Random(480)
        for _ in range(35):
            u, v, w, dx, dy = (rng.randint(-7, 7) for _ in range(5))
            with self.subTest(seed=480, coefficients=(u, v, w), shift=(dx, dy)):
                x, y = m.symbols("x y")
                c = m.Circle(m.Point(1, 2), 5)
                d = m.Circle(m.Point(1+dx, 2+dy), 5)
                # Use a rational optimal value to check translation without approximation.
                u, v = 3*u, 4*u
                objective = u*x+v*y+w
                first, second = c.optimize(objective), d.optimize(2*objective)
                self.assertEqual(second.answer, 2*(first.answer+u*dx+v*dy))
                self.assertTrue(first.verify() and second.verify())
