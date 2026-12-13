"""Exact arithmetic in real quadratic fields, without factoring radicands."""
from dataclasses import dataclass
from fractions import Fraction
from functools import total_ordering
from math import isqrt

from .quadratic import QuadraticRoot
from .serialization import Serializable


def _rational_sqrt(value):
    numerator, denominator = isqrt(value.numerator), isqrt(value.denominator)
    if numerator*numerator == value.numerator and denominator*denominator == value.denominator:
        return Fraction(numerator, denominator)
    return None


@total_ordering
@dataclass(frozen=True, eq=False)
class QuadraticNumber(Serializable):
    """Represent center + scale × sqrt(radicand) with rational components."""
    center: Fraction
    scale: Fraction = Fraction(0)
    radicand: Fraction = Fraction(0)

    def __post_init__(self):
        center, scale, radicand = map(Fraction, (self.center, self.scale, self.radicand))
        if radicand < 0:
            raise ValueError("Expected a nonnegative rational radicand")
        square_root = _rational_sqrt(radicand)
        if square_root is not None:
            center, scale = center+scale*square_root, Fraction(0)
        object.__setattr__(self, "center", center)
        object.__setattr__(self, "scale", scale)
        object.__setattr__(self, "radicand", radicand if scale else Fraction(0))

    @property
    def exact(self):
        return self if self.scale else self.center

    @property
    def _key(self):
        if not self.scale:
            return self.center
        return self.center, self.scale > 0, self.scale**2*self.radicand

    @classmethod
    def from_exact(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, QuadraticRoot):
            return cls(value.center, value.scale, value.radicand)
        if type(value) is int or isinstance(value, Fraction):
            return cls(value)
        raise TypeError("Expected an integer, Fraction or exact quadratic number")

    def __eq__(self, other):
        try:
            return self._key == self.from_exact(other)._key
        except TypeError:
            return NotImplemented

    def __hash__(self):
        return hash(self._key)

    def __bool__(self):
        return bool(self.center or self.scale)

    def _field(self, value):
        other = self.from_exact(value)
        d = self.radicand or other.radicand
        a, b, c, e = self.center, self.scale, other.center, other.scale
        if b and e and d != other.radicand:
            ratio = _rational_sqrt(other.radicand/d)
            if ratio is None:
                raise NotImplementedError("The operands belong to different quadratic fields")
            e *= ratio
        return a, b, c, e, d

    def __add__(self, other):
        try:
            a, b, c, e, d = self._field(other)
        except NotImplementedError:
            from .multiquadratic import MultiquadraticNumber

            return MultiquadraticNumber.from_exact(self) + other
        except TypeError:
            return NotImplemented
        return QuadraticNumber(a+c, b+e, d).exact

    __radd__ = __add__

    def __neg__(self):
        return QuadraticNumber(-self.center, -self.scale, self.radicand).exact

    def __sub__(self, other):
        try:
            return self + -self.from_exact(other)
        except TypeError:
            return NotImplemented

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        try:
            a, b, c, e, d = self._field(other)
        except NotImplementedError:
            from .multiquadratic import MultiquadraticNumber

            return MultiquadraticNumber.from_exact(self) * other
        except TypeError:
            return NotImplemented
        return QuadraticNumber(a*c+b*e*d, a*e+b*c, d).exact

    __rmul__ = __mul__

    def __truediv__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        denominator = rhs.norm
        if not denominator:
            raise ZeroDivisionError("division by zero")
        return self * QuadraticNumber(rhs.center/denominator, -rhs.scale/denominator, rhs.radicand)

    def __rtruediv__(self, other):
        try:
            return self.from_exact(other)/self
        except TypeError:
            return NotImplemented

    def conjugate(self):
        return QuadraticNumber(self.center, -self.scale, self.radicand).exact

    @property
    def norm(self):
        return self.center**2-self.scale**2*self.radicand

    def __pow__(self, exponent):
        if type(exponent) is not int:
            return NotImplemented
        if exponent < 0:
            return 1/QuadraticNumber.from_exact(self**(-exponent))
        result, factor = Fraction(1), self.exact
        while exponent:
            if exponent & 1:
                result *= factor
            exponent >>= 1
            if exponent:
                factor *= factor
        return result

    def __lt__(self, other):
        try:
            difference = self-self.from_exact(other)
        except TypeError:
            return NotImplemented
        from .multiquadratic import MultiquadraticNumber

        if isinstance(difference, MultiquadraticNumber):
            return difference.sign() < 0
        value = self.from_exact(difference)
        a, b, d = value.center, value.scale, value.radicand
        if not b:
            return a < 0
        if not a or (a < 0) == (b < 0):
            return b < 0
        return a*a < b*b*d if b < 0 else a*a > b*b*d

    def sqrt(self):
        """Return the positive square root when supported by a quadratic field."""
        if self < 0:
            raise ValueError("Real square root requires a nonnegative value")
        if not self.scale:
            return QuadraticNumber(0, 1, self.center).exact

        # If (u+v√d)²=a+b√d, then u²=(a±√(a²−b²d))/2.
        norm = self.norm
        norm_root = _rational_sqrt(norm) if norm >= 0 else None
        if norm_root is not None:
            for square in ((self.center+norm_root)/2, (self.center-norm_root)/2):
                u = _rational_sqrt(square) if square > 0 else None
                if u:
                    candidate = QuadraticNumber(u, self.scale/(2*u), self.radicand)
                    return -candidate if candidate < 0 else candidate
        raise NotImplementedError("This square root requires a higher-degree extension")

    def bounds(self, digits=20):
        return QuadraticRoot(self.center, self.scale, self.radicand).bounds(digits)

    def __float__(self):
        return float(QuadraticRoot(self.center, self.scale, self.radicand))

    def __str__(self):
        return str(QuadraticRoot(self.center, self.scale, self.radicand))
