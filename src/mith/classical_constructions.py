"""Exact classical constructions and circle inversion."""
from dataclasses import dataclass
from fractions import Fraction

from .analytic import Circle, _shift
from .geometry import Line, Point, Vector
from .hybrid import sqrt
from .quadratic import QuadraticRoot
from .serialization import Serializable


def perpendicular_bisector(a, b):
    """Return the line of points equidistant from distinct A and B."""
    direction = Vector.between(a, b)
    middle = a.midpoint(b)
    return Line(direction.x, direction.y, direction.x*middle.x+direction.y*middle.y)


def radical_axis(first, second):
    """Return the equal-power line; concentric inputs have no unique line."""
    x, y = first.center, second.center
    if x == y:
        relation = "all points have equal power" if first.radius_squared == second.radius_squared else "no point has equal power"
        raise ValueError(f"Concentric circles: {relation}")
    a, b = 2*(y.x-x.x), 2*(y.y-x.y)
    c = first.radius_squared-second.radius_squared+y.x*y.x+y.y*y.y-x.x*x.x-x.y*x.y
    return Line(a, b, c)


def harmonic_conjugate(a, b, c):
    """Construct the finite D for which (A,B;C,D) equals −1."""
    u, v = Vector.between(a, b), Vector.between(a, c)
    norm2 = u.dot(u)
    if not norm2 or u.cross(v):
        raise ValueError("Expected distinct A and B and a collinear C")
    t = u.dot(v)/norm2
    if t in (0, 1):
        raise ValueError("C must differ from both endpoints")
    if t == Fraction(1, 2):
        raise ValueError("The harmonic conjugate of the midpoint is at infinity")
    s = t/(2*t-1)
    return Point(a.x+s*u.x, a.y+s*u.y)


@dataclass(frozen=True)
class AngleBisector(Serializable):
    """Exact line of the interior bisector of angle ABC."""
    vertex: Point
    first: Vector
    second: Vector

    def __post_init__(self):
        if not self.first.cross(self.second):
            raise ValueError("An interior bisector requires two noncollinear rays")

    @property
    def _ratio_squared(self):
        return self.first.dot(self.first)/self.second.dot(self.second)

    @property
    def direction(self):
        ratio = sqrt(self._ratio_squared).exact
        if not isinstance(ratio, Fraction):
            ratio = QuadraticRoot(0, 1, self._ratio_squared)
        return (_shift(ratio, self.first.x, self.second.x),
                _shift(ratio, self.first.y, self.second.y))

    def contains(self, point):
        v = Vector.between(self.vertex, point)
        a, b = self.first.cross(v), self.second.cross(v)
        return a*b <= 0 and a*a == self._ratio_squared*b*b

    def rational_line(self):
        x, y = self.direction
        if isinstance(x, QuadraticRoot) or isinstance(y, QuadraticRoot):
            raise NotImplementedError("This bisector requires algebraic line coefficients")
        return Line(-y, x, -y*self.vertex.x+x*self.vertex.y)


def angle_bisector(a, vertex, c):
    return AngleBisector(vertex, Vector.between(vertex, a), Vector.between(vertex, c))


@dataclass(frozen=True)
class InversionImage(Serializable):
    """Supporting circle or line plus any excluded inversion pole."""
    geometry: Line | Circle
    excluded: tuple[Point, ...] = ()

    def contains(self, point):
        return point not in self.excluded and self.geometry.contains(point)


@dataclass(frozen=True)
class CircleInversion(Serializable):
    circle: Circle

    def __post_init__(self):
        if not isinstance(self.circle, Circle):
            raise TypeError("Inversion requires a positive-radius Circle")

    def __call__(self, obj):
        o, k = self.circle.center, self.circle.radius_squared
        if isinstance(obj, Point):
            distance2 = o.distance_squared(obj)
            if not distance2:
                raise ValueError("The inversion center has no finite image")
            factor = k/distance2
            return Point(o.x+factor*(obj.x-o.x), o.y+factor*(obj.y-o.y))
        if isinstance(obj, Line):
            power = obj.c-obj.a*o.x-obj.b*o.y
            if not power:
                return InversionImage(obj, (o,))
            multiplier = k/(2*power)
            center = Point(o.x+multiplier*obj.a, o.y+multiplier*obj.b)
            return InversionImage(self._circle(center, center.distance_squared(o)), (o,))
        if isinstance(obj, Circle):
            power = obj.power(o)
            u = Vector.between(o, obj.center)
            if not power:
                return InversionImage(Line(2*u.x, 2*u.y, k+2*u.x*o.x+2*u.y*o.y))
            factor = k/power
            center = Point(o.x+factor*u.x, o.y+factor*u.y)
            return InversionImage(self._circle(center, factor**2*obj.radius_squared))
        raise TypeError("Inversion supports points, lines and circles")

    @staticmethod
    def _circle(center, radius2):
        exact = sqrt(radius2).exact
        return Circle(center, exact if isinstance(exact, Fraction) else QuadraticRoot(0, 1, radius2))

def auxiliary_lines(triangle):
    """Produce the three medians, altitudes and side bisectors in vertex order."""
    from .constructions import perpendicular

    a, b, c = triangle.vertices
    triples = ((a, b, c), (b, c, a), (c, a, b))
    return {
        "medians": tuple(Line.through(p, q.midpoint(r)) for p, q, r in triples),
        "altitudes": tuple(perpendicular(Line.through(q, r), p) for p, q, r in triples),
        "perpendicular_bisectors": tuple(perpendicular_bisector(q, r) for _, q, r in triples),
    }
