"""Exact residue arithmetic in Z/nZ and certified prime fields."""
from dataclasses import dataclass
from fractions import Fraction

from .number import is_prime
from .serialization import Serializable


@dataclass(frozen=True)
class ModularRing(Serializable):
    modulus: int

    def __post_init__(self):
        if type(self.modulus) is not int or self.modulus < 2:
            raise ValueError("Expected an integer modulus of at least 2")

    def __call__(self, value):
        if isinstance(value, Residue):
            if value.ring != self:
                raise ValueError("Residues with different moduli cannot be mixed")
            return value
        if isinstance(value, Fraction):
            return self(value.numerator)/self(value.denominator)
        return Residue(self, value)


def GF(prime):
    """Return Z/pZ after exact primality verification for a 64-bit prime p."""
    if type(prime) is not int or not 2 <= prime < 2**64 or not is_prime(prime):
        raise ValueError("GF requires a certified prime less than 2**64")
    return ModularRing(prime)


@dataclass(frozen=True)
class Residue(Serializable):
    ring: ModularRing
    value: int

    def __post_init__(self):
        if not isinstance(self.ring, ModularRing) or type(self.value) is not int:
            raise TypeError("Expected a modular ring and an integer representative")
        object.__setattr__(self, "value", self.value % self.ring.modulus)

    def __int__(self):
        return self.value

    def __bool__(self):
        return bool(self.value)

    def _operand(self, other):
        if type(other) is int or isinstance(other, (Residue, Fraction)):
            return self.ring(other)
        return NotImplemented

    def __add__(self, other):
        rhs = self._operand(other)
        return NotImplemented if rhs is NotImplemented else self.ring(self.value+rhs.value)

    __radd__ = __add__

    def __neg__(self):
        return self.ring(-self.value)

    def __sub__(self, other):
        rhs = self._operand(other)
        return NotImplemented if rhs is NotImplemented else self.ring(self.value-rhs.value)

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        rhs = self._operand(other)
        return NotImplemented if rhs is NotImplemented else self.ring(self.value*rhs.value)

    __rmul__ = __mul__

    def inverse(self):
        try:
            return self.ring(pow(self.value, -1, self.ring.modulus))
        except ValueError as exc:
            raise ZeroDivisionError("This residue is not a unit") from exc

    def __truediv__(self, other):
        rhs = self._operand(other)
        return NotImplemented if rhs is NotImplemented else self*rhs.inverse()

    def __rtruediv__(self, other):
        return self.inverse()*other

    def __pow__(self, exponent):
        if type(exponent) is not int:
            return NotImplemented
        if exponent < 0:
            return self.inverse()**(-exponent)
        return self.ring(pow(self.value, exponent, self.ring.modulus))

    def __str__(self):
        return f"{self.value} (mod {self.ring.modulus})"
