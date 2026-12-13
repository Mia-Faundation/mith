"""Bounded strategy selection for exact constrained optimization."""
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Callable

from .analytic import Circle, Solution, _parse, _roots, _shift, optimize
from .expression import as_expression
from .reasoning import Step
from .serialization import Serializable
from .transform import constraint_of
from .verification import Check, Verification, quadratic_parts, verify_circle_optimum


@dataclass(frozen=True)
class Strategy(Serializable):
    name: str
    applicability: str
    assumptions: tuple
    cost: str
    exact: bool
    _solve: Callable = field(repr=False, compare=False)


@dataclass(frozen=True)
class StrategyRecord(Serializable):
    strategy: Strategy
    answer: object
    points: tuple
    steps: tuple
    verification: Verification


@dataclass(frozen=True)
class OptimizationResult(Serializable):
    goal: str
    constraint: object
    objective: object
    answer: object
    points: tuple
    strategies: tuple[StrategyRecord, ...]
    _circle: Circle = field(repr=False, compare=False)

    @property
    def steps(self):
        return tuple(step for record in self.strategies for step in record.steps)

    def to_dict(self):
        from .serialization import encode

        return {**super().to_dict(), "steps": encode(self.steps),
                "verification": self.verify().to_dict()}

    def verify(self):
        try:
            recovered = self.constraint.relation.geometry()
            constraint_ok = (isinstance(recovered, Circle) and recovered.center == self._circle.center
                             and recovered.radius_squared == self._circle.radius_squared
                             and self.constraint.space == constraint_of(self._circle).space)
            row = _parse(self.objective)
            if any(row[:3]):
                return Verification((Check("objective", False),))
            checks = verify_circle_optimum(self._circle, row[3:], self.goal, self.answer, self.points)
        except (ValueError, TypeError, NotImplementedError, ZeroDivisionError):
            return Verification((Check("witness", False),))
        names = tuple(record.strategy.name for record in self.strategies)
        budget_ok = 1 <= len(names) <= len(_STRATEGIES) and names == tuple(
            strategy.name for strategy in _STRATEGIES[:len(names)])
        return Verification((Check("transformation", constraint_ok),
                             Check("strategy_budget", budget_ok, (len(names),)), *checks.checks))


def _cauchy(circle, expression, goal):
    return optimize(expression, constraint_of(circle).relation, goal=goal)


def _lagrange(circle, expression, goal):
    a, b, c = _parse(expression)[3:]
    x, y = circle.center.x, circle.center.y
    if not (a or b):
        return Solution("constant", (), (Step("상수 목적식", "원의 모든 점에서 값이 같다."),), c)
    steps = [Step("라그랑주 승수", "목적식의 기울기는 원의 법선과 평행하다.")]
    # Parameterize the normal via its nonzero component, then impose the constraint.
    u, v = (1, b/a) if a else (Fraction(0), Fraction(1))
    parameters = _roots((u*u+v*v, Fraction(0), -circle.radius_squared), steps)
    derivative = a*u+b*v
    t = parameters[-1] if (goal == "max") == (derivative > 0) else parameters[0]
    steps.append(Step("후보 선택", "두 법선 방향에서 목표에 맞는 부호를 택한다."))
    return Solution("solved", ((_shift(t, x, u), _shift(t, y, v)),), tuple(steps),
                    _shift(t, a*x+b*y+c, derivative))


_STRATEGIES = (
    Strategy("cauchy_schwarz", "affine objective on a real circle", ("positive radius",),
             "constant count of rational operations and square roots", True, _cauchy),
    Strategy("lagrange", "affine objective on a real circle", ("nonvanishing constraint gradient",),
             "two stationary candidates, no iterative search", True, _lagrange),
)


def solve_optimum(objective, constraint, *, goal="max", max_strategies=2):
    """Solve affine circle optimization with a fixed, finite strategy budget."""
    if goal not in ("min", "max"):
        raise ValueError("Expected min or max")
    if type(max_strategies) is not int or not 1 <= max_strategies <= len(_STRATEGIES):
        raise ValueError("Expected a strategy budget of 1 or 2")
    from .core import Space
    from .relations import Constraint, Equation

    if isinstance(constraint, Circle):
        circle, declared = constraint, constraint_of(constraint)
    else:
        if isinstance(constraint, Constraint):
            declared = constraint
            if (declared.space != Space(("x", "y"))
                    or not isinstance(declared.relation, Equation)):
                raise NotImplementedError("Expected an equation over real x and y")
        else:
            equation = constraint if isinstance(constraint, Equation) else Equation(constraint)
            declared = Constraint(equation, Space(("x", "y")))
        circle = declared.relation.geometry()
    if not isinstance(circle, Circle):
        raise NotImplementedError("Strategy selection currently supports positive-radius circles")
    # Keep implicit multiplication accepted by the legacy plane parser.
    if isinstance(objective, str):
        from .expression import Symbol

        row = _parse(objective)
        if any(row[:3]):
            raise NotImplementedError("Circle inference supports affine objectives")
        x, y = Symbol("x"), Symbol("y")
        objective = row[3]*x+row[4]*y+row[5]
    else:
        objective = as_expression(objective)
        row = _parse(objective)
        if any(row[:3]):
            raise NotImplementedError("Circle inference supports affine objectives")
    records = []
    for strategy in _STRATEGIES[:max_strategies]:
        result = strategy._solve(circle, objective, goal)
        verification = verify_circle_optimum(circle, row[3:], goal, result.value, result.solutions)
        if not verification:
            raise ArithmeticError(f"{strategy.name} returned an invalid certificate")
        records.append(StrategyRecord(strategy, result.value, result.solutions, result.steps, verification))
    first = records[0]
    if any(quadratic_parts(record.answer) != quadratic_parts(first.answer) for record in records[1:]):
        raise ArithmeticError("Optimization strategies disagree")
    return OptimizationResult(goal, declared, objective, first.answer, first.points,
                              tuple(records), circle)
