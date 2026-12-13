"""Reversible exact parameterization of rational lines."""
from dataclasses import dataclass
from fractions import Fraction

from .geometry import Line, Point, Vector
from .inequality import Interval
from .serialization import Serializable


@dataclass(frozen=True)
class ParametricLine(Serializable):
    origin: Point
    direction: Vector
    domain: Interval = Interval(None, None)

    def __post_init__(self):
        if not (self.direction.x or self.direction.y):
            raise ValueError("A line requires a nonzero direction")
        for endpoint in (self.domain.lower, self.domain.upper):
            if endpoint is not None and not isinstance(endpoint, (int, Fraction)):
                raise NotImplementedError("Parameter bounds must be rational")
        lo, hi = self.domain.lower, self.domain.upper
        if lo is not None and hi is not None and (
                lo > hi or lo == hi and not (self.domain.lower_closed and self.domain.upper_closed)):
            raise ValueError("Expected a nonempty parameter interval")

    def __call__(self, parameter):
        t = Fraction(parameter)
        lo, hi = self.domain.lower, self.domain.upper
        if ((lo is not None and (t < lo or t == lo and not self.domain.lower_closed))
                or (hi is not None and (t > hi or t == hi and not self.domain.upper_closed))):
            raise ValueError("Parameter is outside the declared interval")
        return Point(self.origin.x+t*self.direction.x, self.origin.y+t*self.direction.y)

    def to_line(self):
        """Recover the exact locus only when all real parameters are allowed."""
        if self.domain.lower is not None or self.domain.upper is not None:
            raise NotImplementedError("A full implicit line would lose the parameter restriction")
        a, b = self.direction.y, -self.direction.x
        return Line(a, b, a*self.origin.x+b*self.origin.y)

    def to_equation(self):
        return self.to_line().to_equation()

    @classmethod
    def from_line(cls, line, *, domain=Interval(None, None)):
        """Parameterize a line, optionally restricting the resulting locus."""
        norm2 = line.a**2+line.b**2
        return cls(Point(line.c*line.a/norm2, line.c*line.b/norm2),
                   Vector(-line.b, line.a), domain)
