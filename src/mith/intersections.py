"""Certificates for intersections of two exact geometric objects."""
from dataclasses import dataclass, field
from fractions import Fraction

from .analytic import Circle, Solution, _equation, _restrict, _shift, _zero
from .geometry import Line
from .hybrid import sqrt
from .quadratic import QuadraticRoot


@dataclass(frozen=True)
class IntersectionResult(Solution):
    """A plane solution with a geometric relation and a completeness check."""
    relation: str = "disjoint"
    _objects: tuple = field(default=(), repr=False, compare=False, kw_only=True)

    @property
    def points(self):
        """Exact coordinate pairs, including quadratic roots when needed."""
        return self.solutions

    def verify(self):
        if len(self._objects) != 2:
            return False
        first, second = self._objects
        relation, axis = _classify(first, second)
        expected = {
            "coincident": ("infinite", 0), "disjoint": ("empty", 0),
            "crossing": ("solved", 1), "tangent": ("solved", 1),
            "secant": ("solved", 2),
        }
        if self.relation != relation or (self.status, len(self.points)) != expected[relation]:
            return False
        if not self.points:
            return True
        if len({tuple(map(_exact_key, point)) for point in self.points}) != len(self.points):
            return False
        return all(_contains(obj, axis, point) for point in self.points for obj in self._objects)

    def diagram(self):
        from .diagram import draw

        return draw((*self._objects, *self.points))


def _classify(first, second):
    if isinstance(first, Line) and isinstance(second, Line):
        if not first.parallel(second):
            return "crossing", first
        same = first.a*second.c == second.a*first.c and first.b*second.c == second.b*first.c
        return ("coincident" if same else "disjoint"), None

    if isinstance(first, Line):
        first, second = second, first
    if isinstance(second, Line):
        axis = second
    else:
        a, b = first.center, second.center
        if a == b:
            return ("coincident" if first.radius_squared == second.radius_squared else "disjoint"), None
        axis = Line(2*(b.x-a.x), 2*(b.y-a.y),
                    first.radius_squared-second.radius_squared+b.x*b.x+b.y*b.y-a.x*a.x-a.y*a.y)
    difference = first.radius_squared-axis.distance_squared(first.center)
    return ("secant" if difference > 0 else "tangent" if difference == 0 else "disjoint"), axis


def _exact_key(value):
    if not isinstance(value, QuadraticRoot):
        return value
    root = sqrt(value.radicand).exact
    if not value.scale or not value.radicand:
        return value.center
    if isinstance(root, Fraction):
        return value.center+value.scale*root
    return value.center, value.scale > 0, value.scale**2*value.radicand


def _contains(obj, axis, point):
    if len(point) != 2:
        return False
    x, y = point
    if axis.b:
        t, other = x, y
        offset, scale = axis.c/axis.b, -axis.a/axis.b
        origin, direction = (0, offset), (1, scale)
    else:
        t, other = y, x
        offset, scale = axis.c/axis.a, 0
        origin, direction = (offset, 0), (0, 1)
    if _exact_key(_shift(t, offset, scale)) != _exact_key(other):
        return False
    equation = obj.equation() if isinstance(obj, Circle) else f"({obj.a})*x+({obj.b})*y={obj.c}"
    parameter = _exact_key(t)
    if isinstance(parameter, tuple):
        parameter = t
    return _zero(_restrict(_equation(equation), origin, direction), parameter)


def intersection_result(solution, first, second):
    relation, _ = _classify(first, second)
    return IntersectionResult(solution.status, solution.solutions, solution.steps,
                              solution.value, relation, _objects=(first, second))
