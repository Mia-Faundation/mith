"""Exact real quadratic roots, with certified rational bounds."""
from dataclasses import dataclass
from fractions import Fraction
from .serialization import Serializable
from .hybrid import sqrt

@dataclass(frozen=True)
class QuadraticRoot(Serializable):
    center: Fraction
    scale: Fraction
    radicand: Fraction

    def __str__(self):
        return f'{self.center} {"+" if self.scale >= 0 else "-"} {abs(self.scale)}*√({self.radicand})'

    def bounds(self, digits=20):
        lo, hi = sqrt(self.radicand).bounds(digits)
        return tuple(sorted((self.center+self.scale*lo, self.center+self.scale*hi)))

    def __float__(self):
        lo, hi = self.bounds(30)
        return float((lo+hi)/2)
