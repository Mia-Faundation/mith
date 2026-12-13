"""Exact finite sums of rational multiples of square roots."""
from dataclasses import dataclass
from fractions import Fraction
from functools import total_ordering

from .algebraic_geometry import QuadraticNumber, _rational_sqrt
from .hybrid import Radical
from .quadratic import QuadraticRoot
from .serialization import Serializable

_MAX_TERMS = 128
_MAX_INVERSE_DIMENSION = 32


def _class_index(squares, radicand):
    for index, square in enumerate(squares):
        ratio = _rational_sqrt(radicand/square)
        if ratio is not None:
            return index, ratio
    return None, None


def _normalize(terms):
    groups = {}
    for radicand, coefficient in terms:
        radicand, coefficient = Fraction(radicand), Fraction(coefficient)
        if radicand < 0:
            raise ValueError("Expected nonnegative rational radicands")
        if not coefficient or not radicand:
            continue
        square = _rational_sqrt(radicand)
        if square is not None:
            radicand, coefficient = Fraction(1), square*coefficient
        else:
            for base in groups:
                ratio = _rational_sqrt(radicand/base)
                if ratio is not None:
                    radicand, coefficient = base, ratio*coefficient
                    break
        groups[radicand] = groups.get(radicand, 0)+coefficient
        if not groups[radicand]:
            del groups[radicand]
        if len(groups) > _MAX_TERMS:
            raise ValueError("Multiquadratic term budget exceeded")
    return tuple(sorted(groups.items()))


@total_ordering
@dataclass(frozen=True, eq=False)
class MultiquadraticNumber(Serializable):
    """Represent a sum of pairs (radicand, rational coefficient) exactly."""
    terms: tuple

    def __post_init__(self):
        object.__setattr__(self, "terms", _normalize(self.terms))

    @classmethod
    def from_exact(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, Radical):
            return cls(((value.radicand, 1),))
        quadratic = QuadraticNumber.from_exact(value)
        return cls(((1, quadratic.center), (quadratic.radicand, quadratic.scale)))

    @property
    def exact(self):
        remaining = [(d, c) for d, c in self.terms if d != 1]
        if len(remaining) > 1:
            return self
        constant = next((c for d, c in self.terms if d == 1), Fraction(0))
        if not remaining:
            return constant
        d, c = remaining[0]
        return QuadraticNumber(constant, c, d)

    @property
    def _key(self):
        return frozenset((c > 0, c*c*d) for d, c in self.terms)

    def __eq__(self, other):
        if isinstance(other, (Radical, QuadraticRoot)):
            return NotImplemented
        try:
            return self._key == self.from_exact(other)._key
        except TypeError:
            return NotImplemented

    def __hash__(self):
        exact = self.exact
        return hash(self._key) if exact is self else hash(exact)

    def __bool__(self):
        return bool(self.terms)

    def __add__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        return MultiquadraticNumber((*self.terms, *rhs.terms)).exact

    __radd__ = __add__

    def __neg__(self):
        return MultiquadraticNumber(tuple((d, -c) for d, c in self.terms)).exact

    def __sub__(self, other):
        try:
            return self + -self.from_exact(other)
        except TypeError:
            return NotImplemented

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        return MultiquadraticNumber(tuple((d*e, a*b) for d, a in self.terms
                                         for e, b in rhs.terms)).exact

    __rmul__ = __mul__

    def reciprocal(self):
        """Solve the exact multiplication-by-self linear system."""
        if not self.terms:
            raise ZeroDivisionError("division by zero")
        from .linalg import row_reduce

        squares = [Fraction(1)]
        for d, _ in self.terms:
            for base in tuple(squares):
                candidate = base*d
                index, _ = _class_index(squares, candidate)
                if index is None:
                    squares.append(candidate)
                    if len(squares) > _MAX_INVERSE_DIMENSION:
                        raise ValueError("Exact inverse exceeds the square-class dimension budget")
        columns = []
        for square in squares:
            column = [Fraction(0)]*len(squares)
            for d, coefficient in self.terms:
                index, ratio = _class_index(squares, d*square)
                column[index] += coefficient*ratio
            columns.append(column)
        rows = [(*row, Fraction(i == 0)) for i, row in enumerate(zip(*columns))]
        reduced, pivots = row_reduce(rows, len(squares))
        if len(pivots) != len(squares):
            raise ArithmeticError("Unexpected singular radical multiplication")
        return MultiquadraticNumber(tuple((d, row[-1]) for d, row in zip(squares, reduced))).exact

    def __truediv__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        return self*rhs.reciprocal()

    def __rtruediv__(self, other):
        return self.reciprocal()*other

    def __pow__(self, exponent):
        if type(exponent) is not int:
            return NotImplemented
        if exponent < 0:
            return self.from_exact(self.reciprocal())**(-exponent)
        value, factor = Fraction(1), self
        while exponent:
            if exponent & 1:
                value *= factor
            exponent >>= 1
            if exponent:
                factor *= factor
        return value

    def bounds(self, digits=20):
        """Enclose the sum by adding certified bounds for each radical term."""
        lower = upper = Fraction(0)
        for d, c in self.terms:
            lo, hi = Radical(d).bounds(digits)
            a, b = sorted((c*lo, c*hi))
            lower += a
            upper += b
        return lower, upper

    def sign(self):
        if not self:
            return 0
        for digits in (10, 24, 48, 96, 192, 384):
            lower, upper = self.bounds(digits)
            if lower > 0:
                return 1
            if upper < 0:
                return -1
        raise ValueError("Unable to separate the sign within the refinement budget")

    def __lt__(self, other):
        try:
            difference = self-self.from_exact(other)
        except TypeError:
            return NotImplemented
        return self.from_exact(difference).sign() < 0

    def __float__(self):
        low, high = self.bounds(24)
        return float((low+high)/2)

    def __str__(self):
        if not self.terms:
            return "0"
        return " + ".join(str(c) if d == 1 else f"{c}*√({d})" for d, c in self.terms)
