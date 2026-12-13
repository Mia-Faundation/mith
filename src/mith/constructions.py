"""Common exact constructions on rational points and lines."""
from fractions import Fraction

from .geometry import Line, Point, circumcenter
from .quadratic import QuadraticRoot


def projection(point, line):
    """Return the orthogonal projection of a point onto a line."""
    scale = (line.a*point.x+line.b*point.y-line.c)/(line.a**2+line.b**2)
    return Point(point.x-scale*line.a, point.y-scale*line.b)


def perpendicular(line, point):
    """Construct the perpendicular line through a point."""
    a, b = -line.b, line.a
    return Line(a, b, a*point.x+b*point.y)


def parallel_through(line, point):
    """Construct the parallel line through a point."""
    return Line(line.a, line.b, line.a*point.x+line.b*point.y)


def circumcircle(a, b, c):
    """Construct the circle through three noncollinear points."""
    from .analytic import Circle
    from .hybrid import sqrt

    result = circumcenter(a, b, c)
    if result.status == "degenerate":
        raise ValueError("Three noncollinear points are required")
    center, = result.solutions
    radius2 = center.distance_squared(a)
    radius = sqrt(radius2).exact
    if not isinstance(radius, Fraction):
        radius = QuadraticRoot(0, 1, radius2)
    return Circle(center, radius)
