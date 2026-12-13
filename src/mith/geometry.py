"""Exact coordinate geometry and geometric equation solving."""
from dataclasses import dataclass
from fractions import Fraction as F
from .reasoning import Step
from .serialization import Serializable
from .geometry_results import ConstructionResult

@dataclass(frozen=True)
class Point(Serializable):
    x: F
    y: F
    def __post_init__(self):
        object.__setattr__(self,'x',F(self.x))
        object.__setattr__(self,'y',F(self.y))
    def distance_squared(self, other):
        return (self.x-other.x)**2+(self.y-other.y)**2
    def midpoint(self, other):
        return Point((self.x+other.x)/2,(self.y+other.y)/2)

@dataclass(frozen=True)
class Vector(Serializable):
    """A two-dimensional vector with rational components."""
    x: F
    y: F

    def __post_init__(self):
        object.__setattr__(self, "x", F(self.x))
        object.__setattr__(self, "y", F(self.y))

    @classmethod
    def between(cls, start, end):
        return cls(end.x-start.x, end.y-start.y)

    @property
    def coordinates(self):
        return self.x, self.y

    def dot(self, other):
        return self.x*other.x+self.y*other.y

    def cross(self, other):
        return self.x*other.y-self.y*other.x


@dataclass(frozen=True)
class Polygon(Serializable):
    """An ordered polygon boundary with exact signed shoelace area."""
    vertices: tuple[Point, ...]

    def __post_init__(self):
        vertices = tuple(self.vertices)
        if len(vertices) < 3 or any(not isinstance(point, Point) for point in vertices):
            raise ValueError("Expected at least three Point vertices")
        object.__setattr__(self, "vertices", vertices)

    @property
    def edges(self):
        from .segments import Segment

        return tuple(Segment(a, b) for a, b in zip(
            self.vertices, (*self.vertices[1:], self.vertices[0])))

    def locate(self, point):
        from .topology import locate_point

        return locate_point(self, point)

    def contains(self, point, *, include_boundary=True):
        location = self.locate(point).status
        return location == "interior" or (include_boundary and location == "boundary")

    def intersect(self, other):
        from .polygon_intersection import intersect_convex_polygons

        return intersect_convex_polygons(self, other)

    @property
    def area(self):
        if not self.is_simple():
            raise ValueError("Area requires a simple polygon")
        return abs(self.signed_area)

    def centroid(self):
        from .geometry_metrics import polygon_centroid

        return polygon_centroid(self)

    def distance_squared(self, point, *, boundary_only=False):
        from .geometry_metrics import polygon_distance_squared

        return polygon_distance_squared(self, point, boundary_only=boundary_only)

    def is_simple(self):
        from .topology import is_simple

        return is_simple(self)

    @property
    def signed_area(self):
        return sum(a.x*b.y-a.y*b.x
                   for a, b in zip(self.vertices, (*self.vertices[1:], self.vertices[0])))/2


@dataclass(frozen=True)
class Line(Serializable):
    a: F
    b: F
    c: F
    def __post_init__(self):
        for k in ('a','b','c'): object.__setattr__(self,k,F(getattr(self,k)))
        if not (self.a or self.b): raise ValueError('Invalid line')
    @classmethod
    def through(cls,p,q):
        a,b=q.y-p.y,p.x-q.x
        return cls(a,b,a*p.x+b*p.y)
    def to_equation(self):
        from .transform import equation_of

        return equation_of(self)

    def parameterize(self, *, domain=None):
        from .curves import ParametricLine

        if domain is None:
            return ParametricLine.from_line(self)
        return ParametricLine.from_line(self, domain=domain)

    def contains(self,p): return self.a*p.x+self.b*p.y==self.c
    def parallel(self,other): return self.a*other.b==self.b*other.a
    def perpendicular(self,other): return self.a*other.a+self.b*other.b==0
    def distance_squared(self,p): return (self.a*p.x+self.b*p.y-self.c)**2/(self.a**2+self.b**2)

@dataclass(frozen=True)
class GeometryResult(ConstructionResult):
    """A worked result from the original coordinate geometry API."""


def intersect_lines(l, m):
    def check(result):
        if l.parallel(m):
            same = l.a*m.c == m.a*l.c and l.b*m.c == m.b*l.c
            return result.status == ("coincident" if same else "disjoint") and not result.solutions
        return (result.status == "solved" and len(result.solutions) == 1
                and l.contains(result.solutions[0]) and m.contains(result.solutions[0]))

    d = l.a*m.b-m.a*l.b
    if not d:
        same = l.a*m.c == m.a*l.c and l.b*m.c == m.b*l.c
        return GeometryResult("coincident" if same else "disjoint", (),
                              (Step("Parallel lines", "Determinant is zero"),),
                              _check=check, _objects=(l, m))
    p = Point((l.c*m.b-m.c*l.b)/d, (l.a*m.c-m.a*l.c)/d)
    if not (l.contains(p) and m.contains(p)):
        raise ArithmeticError("Verification failed")
    return GeometryResult("solved", (p,), (
        Step("Line intersection", str(p)),
        Step("Verification", "Point lies on both lines"),
    ), _check=check, _objects=(l, m, p))


def solve_distance(center, radius):
    c, r = F(center), F(radius)

    def check(result):
        if r < 0:
            return result.status == "disjoint" and not result.solutions
        return (result.status == "solved" and len(set(result.solutions)) == len(result.solutions)
                and len(result.solutions) == (2 if r else 1)
                and all(abs(x-c) == r for x in result.solutions))

    if r < 0:
        return GeometryResult("disjoint", (),
                              (Step("Nonnegative distance", "Negative radius is impossible"),),
                              _check=check)
    xs = tuple(sorted({c-r, c+r}))
    return GeometryResult("solved", xs, (
        Step("Absolute value as distance", f"Center {c}, radius {r}"),
        Step("Reflection symmetry", str(xs)),
        Step("Verification", "All distances match"),
    ), _check=check)


def triangle_area(p,q,r):
    return abs((q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x))/2


def circumcenter(p,q,r):
    def bisector(u,v):
        a,b=v.x-u.x,v.y-u.y
        return Line(a,b,(v.x**2+v.y**2-u.x**2-u.y**2)/2)
    def check(result):
        if not triangle_area(p, q, r):
            return result.status == "degenerate" and not result.solutions
        if result.status != "solved" or len(result.solutions) != 1:
            return False
        center, = result.solutions
        return center.distance_squared(p) == center.distance_squared(q) == center.distance_squared(r)

    if not triangle_area(p, q, r):
        return GeometryResult("degenerate", (),
                              (Step("Noncollinearity", "Triangle area is zero"),),
                              _check=check, _objects=(p, q, r))
    result = intersect_lines(bisector(p, q), bisector(p, r))
    o, = result.solutions
    steps = (Step("Perpendicular bisectors", "Intersect two perpendicular bisectors"),
             *result.steps, Step("Equidistance", "All three squared radii match"))
    construction = GeometryResult("solved", (o,), steps, _check=check,
                                  _objects=(p, q, r, ("O", o)))
    if not construction.verify():
        raise ArithmeticError("Verification failed")
    return construction
