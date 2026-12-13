"""Exact scalar aliases, explicit domains and certified approximations."""
from dataclasses import dataclass
from fractions import Fraction

from .algebraic_geometry import QuadraticNumber
from .algebraic_real import AlgebraicReal
from .conics import AlgebraicCoordinate
from .hybrid import Radical
from .multiquadratic import MultiquadraticNumber
from .quadratic import QuadraticRoot
from .real_roots import RealRoot
from .serialization import Serializable

Integer = int
Rational = Fraction
Real = Integer | Rational | RealRoot | AlgebraicReal | QuadraticRoot | QuadraticNumber | MultiquadraticNumber | AlgebraicCoordinate | Radical


@dataclass(frozen=True)
class Complex(Serializable):
    """A Gaussian rational with exact real and imaginary parts."""
    real: Fraction
    imaginary: Fraction = Fraction(0)

    def __post_init__(self):
        object.__setattr__(self, "real", Fraction(self.real))
        object.__setattr__(self, "imaginary", Fraction(self.imaginary))

    def __add__(self, other):
        if not isinstance(other, Complex):
            return NotImplemented
        return Complex(self.real+other.real, self.imaginary+other.imaginary)

    def __mul__(self, other):
        if not isinstance(other, Complex):
            return NotImplemented
        return Complex(self.real*other.real-self.imaginary*other.imaginary,
                       self.real*other.imaginary+self.imaginary*other.real)


@dataclass(frozen=True)
class Space(Serializable):
    """A real or rational coordinate space with named axes."""
    variables: tuple[str, ...]
    field: str = "real"

    def __post_init__(self):
        from .expression import Symbol

        variables = tuple(self.variables)
        for name in variables:
            Symbol(name)
        if not variables or len(set(variables)) != len(variables) or self.field not in ("real", "rational"):
            raise ValueError("Expected distinct axes over real or rational scalars")
        object.__setattr__(self, "variables", variables)


@dataclass(frozen=True)
class Approximation(Serializable):
    """An exact enclosure and its requested decimal precision."""
    lower: Fraction
    upper: Fraction
    digits: int

    @property
    def value(self):
        return (self.lower+self.upper)/2

    @property
    def absolute_error(self):
        return (self.upper-self.lower)/2

    def to_dict(self):
        from .serialization import encode

        return {**super().to_dict(), "value": encode(self.value),
                "absolute_error": encode(self.absolute_error)}


def approximate(value, *, digits=12):
    """Enclose an exact scalar within a rational interval of width ≤ 10**-digits."""
    if type(digits) is not int or not 1 <= digits <= 80:
        raise ValueError("Expected 1 to 80 decimal digits")
    if isinstance(value, (int, Fraction)):
        exact = Fraction(value)
        return Approximation(exact, exact, digits)
    if not isinstance(value, (RealRoot, AlgebraicReal, QuadraticRoot, QuadraticNumber, MultiquadraticNumber, AlgebraicCoordinate, Radical)):
        raise NotImplementedError("Certified bounds are unavailable for this scalar")
    for precision in range(digits, 81):
        lo, hi = value.bounds(precision)
        if hi-lo <= Fraction(1, 10**digits):
            return Approximation(lo, hi, digits)
    raise ValueError("Requested enclosure exceeds the supported refinement budget")
