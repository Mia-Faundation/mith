"""Exact ellipses in normalized positive-definite quadratic form."""
from dataclasses import dataclass
from fractions import Fraction

from .expression import Symbol
from .geometry import Point
from .relations import Equation
from .serialization import Serializable


@dataclass(frozen=True)
class Ellipse(Serializable):
    """The level set a(x−h)² + b(x−h)(y−k) + c(y−k)² = 1."""
    center: Point
    a: Fraction
    b: Fraction
    c: Fraction

    def __post_init__(self):
        if not isinstance(self.center, Point):
            raise TypeError("Expected a Point center")
        for name in ("a", "b", "c"):
            object.__setattr__(self, name, Fraction(getattr(self, name)))
        if self.a <= 0 or 4*self.a*self.c-self.b**2 <= 0:
            raise ValueError("Expected a positive-definite quadratic form")

    def contains(self, point):
        x, y = point.x-self.center.x, point.y-self.center.y
        return self.a*x*x+self.b*x*y+self.c*y*y == 1

    def to_equation(self):
        x, y = Symbol("x")-self.center.x, Symbol("y")-self.center.y
        return Equation(self.a*x*x+self.b*x*y+self.c*y*y, 1)

    def to_projective(self):
        """Embed this conic in the projective plane."""
        from .projective import ProjectiveConic

        return ProjectiveConic.from_equation(self.to_equation())

    def intersect(self, other):
        from .analytic import intersect

        return intersect(self, other)
