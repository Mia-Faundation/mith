"""Exact complex numbers with real algebraic components."""
from dataclasses import dataclass
from fractions import Fraction

from .algebraic_real import AlgebraicReal
from .core import Complex
from .multiquadratic import MultiquadraticNumber
from .serialization import Serializable


def _real(value):
    if isinstance(value, AlgebraicReal):
        return value.exact
    return MultiquadraticNumber.from_exact(value).exact


@dataclass(frozen=True, eq=False)
class AlgebraicComplex(Serializable):
    real: object
    imaginary: object = Fraction(0)

    __hash__ = None

    def __post_init__(self):
        object.__setattr__(self, "real", _real(self.real))
        object.__setattr__(self, "imaginary", _real(self.imaginary))

    @classmethod
    def from_exact(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, Complex):
            return cls(value.real, value.imaginary)
        return cls(value)

    def __add__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        return AlgebraicComplex(self.real+rhs.real, self.imaginary+rhs.imaginary)

    __radd__ = __add__

    def __neg__(self):
        return AlgebraicComplex(-self.real, -self.imaginary)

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
        a, b, c, d = self.real, self.imaginary, rhs.real, rhs.imaginary
        return AlgebraicComplex(a*c-b*d, a*d+b*c)

    __rmul__ = __mul__

    def conjugate(self):
        return AlgebraicComplex(self.real, -self.imaginary)

    @property
    def norm_squared(self):
        return self.real*self.real+self.imaginary*self.imaginary

    def reciprocal(self):
        norm = self.norm_squared
        if norm == 0:
            raise ZeroDivisionError("complex division by zero")
        return AlgebraicComplex(self.real/norm, -self.imaginary/norm)

    def __truediv__(self, other):
        try:
            return self*self.from_exact(other).reciprocal()
        except TypeError:
            return NotImplemented

    def __rtruediv__(self, other):
        return self.reciprocal()*other

    def __pow__(self, exponent):
        if type(exponent) is not int:
            return NotImplemented
        if exponent < 0:
            return self.reciprocal()**(-exponent)
        result, value = AlgebraicComplex(1), self
        while exponent:
            if exponent & 1:
                result *= value
            exponent >>= 1
            if exponent:
                value *= value
        return result

    def __eq__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        return self.real == rhs.real and self.imaginary == rhs.imaginary


I = AlgebraicComplex(0, 1)
