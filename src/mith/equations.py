"""Dispatch exact equation systems and certify rational affine solutions."""
from dataclasses import dataclass
from fractions import Fraction

from .expression import _variable_name
from .linalg import RowOperation, row_reduce
from .relations import Equation
from .serialization import Serializable
from .verification import Check, Verification


def _rows(equations, variables):
    n = len(variables)
    units = [tuple(int(i == j) for i in range(n)) for j in range(n)]
    zero = Fraction(0)
    rows = []
    for equation in equations:
        terms = equation.residual.coefficients(variables, degree=1)
        rows.append(tuple(terms.get(key, zero) for key in units)+(-terms.get((0,)*n, zero),))
    return tuple(rows)


@dataclass(frozen=True)
class AffineSolution(Serializable):
    particular: tuple[Fraction, ...] | None
    directions: tuple[tuple[Fraction, ...], ...]
    free_variables: tuple[str, ...]

    def at(self, *parameters):
        """Return one exact solution for the supplied free coordinates."""
        if self.particular is None or len(parameters) != len(self.directions):
            raise ValueError("No solution with that parameter count")
        values = tuple(map(Fraction, parameters))
        return tuple(p+sum(t*d[i] for t, d in zip(values, self.directions))
                     for i, p in enumerate(self.particular))


@dataclass(frozen=True)
class LinearEquationResult(Serializable):
    status: str
    variables: tuple[str, ...]
    equations: tuple[Equation, ...]
    answer: AffineSolution
    reduced_rows: tuple
    steps: tuple[RowOperation, ...]

    def verify(self):
        from .verification import verify_affine_system

        try:
            original = _rows(self.equations, self.variables)
            return verify_affine_system(self, original)
        except (TypeError, ValueError, NotImplementedError, IndexError, ZeroDivisionError):
            return Verification((Check("certificate", False),))

    def to_dict(self):
        return {**super().to_dict(), "verification": self.verify().to_dict()}


def _solve_affine(equations, variables, rows):
    n = len(variables)
    trace = []
    reduced, pivots = row_reduce(rows, n+1, trace=trace)
    if n in pivots:
        answer = AffineSolution(None, (), ())
        status = "empty"
    else:
        free = tuple(i for i in range(n) if i not in pivots)
        zero = Fraction(0)
        particular = [zero]*n
        for row, pivot in zip(reduced, pivots):
            particular[pivot] = row[-1]
        directions = []
        for index in free:
            direction = [zero]*n
            direction[index] = Fraction(1)
            for row, pivot in zip(reduced, pivots):
                direction[pivot] = -row[index]
            directions.append(tuple(direction))
        answer = AffineSolution(tuple(particular), tuple(directions),
                                tuple(variables[i] for i in free))
        status = "infinite" if free else "solved"
    return LinearEquationResult(status, variables, equations, answer,
                                tuple(map(tuple, reduced)), tuple(trace))


def solve_equations(*equations, variables=None):
    """Dispatch rational affine systems, univariate polynomials or plane conics."""
    if not 1 <= len(equations) <= 24:
        raise ValueError("Expected 1 to 24 equations")
    equations = tuple(eq if isinstance(eq, Equation) else Equation(eq) for eq in equations)
    symbols = frozenset().union(*(eq.left.free_symbols | eq.right.free_symbols for eq in equations))
    names = tuple(map(_variable_name, variables)) if variables is not None else tuple(sorted(symbols)) or ("x",)
    if not 1 <= len(names) <= 24 or len(set(names)) != len(names) or not symbols <= set(names):
        raise ValueError("Expected distinct variables covering all symbols")
    try:
        rows = _rows(equations, names)
    except (ValueError, NotImplementedError) as exc:
        if len(equations) == len(names) == 1:
            return equations[0].solve(names[0])
        if set(names) == {"x", "y"}:
            from .analytic import system

            return system(*equations)
        raise NotImplementedError("No strategy for this nonlinear equation system") from exc
    return _solve_affine(equations, names, rows)
