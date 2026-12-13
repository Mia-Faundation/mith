"""Homogeneous rational plane points, lines, conics and homographies."""
from dataclasses import dataclass
from fractions import Fraction

from .algebraic_geometry import QuadraticNumber
from .geometry import Line, Point
from .linalg import Matrix, row_reduce
from .multiquadratic import MultiquadraticNumber
from .serialization import Serializable


def _coordinate(value):
    if isinstance(value, str):
        return Fraction(value)
    return MultiquadraticNumber.from_exact(value).exact


def _apply_coordinates(matrix, coordinates):
    return tuple(_dot(row, coordinates) for row in matrix.rows)


def _normalize(values):
    values = tuple(_coordinate(value) for value in values)
    pivot = next((v for v in values if v), None)
    if pivot is None:
        raise ValueError("A homogeneous object cannot have all-zero coordinates")
    return tuple(v/pivot for v in values)


def _cross(u, v):
    x, y, z = u
    a, b, c = v
    return y*c-z*b, z*a-x*c, x*b-y*a


def _dot(u, v):
    return sum(a*b for a, b in zip(u, v))


def _transpose(matrix):
    return Matrix(tuple(zip(*matrix.rows)))


def _inverse(matrix):
    rows = tuple((*row, *(Fraction(i == j) for j in range(3)))
                 for i, row in enumerate(matrix.rows))
    reduced, pivots = row_reduce(rows, 3)
    if len(pivots) != 3:
        raise ValueError("Expected an invertible 3 by 3 matrix")
    return Matrix(tuple(tuple(row[3:]) for row in reduced))


def _matrix3(matrix):
    if not isinstance(matrix, Matrix) or matrix.shape != (3, 3):
        raise ValueError("Expected a 3 by 3 Matrix")
    if not _dot(matrix.rows[0], _cross(*matrix.rows[1:])):
        raise ValueError("Expected a nonsingular matrix")
    scale = next(v for row in matrix.rows for v in row if v)
    return Matrix(tuple(tuple(v/scale for v in row) for row in matrix.rows))


@dataclass(frozen=True)
class AlgebraicPoint(Serializable):
    """An affine point with exact rational or quadratic coordinates."""
    x: Fraction | QuadraticNumber | MultiquadraticNumber
    y: Fraction | QuadraticNumber | MultiquadraticNumber

    def __post_init__(self):
        object.__setattr__(self, "x", _coordinate(self.x))
        object.__setattr__(self, "y", _coordinate(self.y))


    def distance_squared(self, other):
        x, y = self.x-other.x, self.y-other.y
        return x*x+y*y

    def midpoint(self, other):
        return AlgebraicPoint((self.x+other.x)/2, (self.y+other.y)/2)


@dataclass(frozen=True)
class ProjectivePoint(Serializable):
    x: Fraction | QuadraticNumber | MultiquadraticNumber
    y: Fraction | QuadraticNumber | MultiquadraticNumber
    w: Fraction | QuadraticNumber | MultiquadraticNumber = Fraction(1)

    def __post_init__(self):
        for key, value in zip(("x", "y", "w"), _normalize(self.coordinates)):
            object.__setattr__(self, key, value)

    @property
    def coordinates(self):
        return self.x, self.y, self.w

    @property
    def at_infinity(self):
        return not self.w

    @classmethod
    def from_affine(cls, point):
        if isinstance(point, (Point, AlgebraicPoint)):
            return cls(point.x, point.y)
        if isinstance(point, tuple) and len(point) == 2:
            return cls(*point)
        raise TypeError("Expected an affine point or coordinate pair")

    def to_affine(self):
        if self.at_infinity:
            raise ValueError("A point at infinity has no affine coordinates")
        x, y = self.x/self.w, self.y/self.w
        return Point(x, y) if isinstance(x, Fraction) and isinstance(y, Fraction) else AlgebraicPoint(x, y)

    def join(self, other):
        return ProjectiveLine(*_cross(self.coordinates, other.coordinates))

    def dual(self):
        return ProjectiveLine(*self.coordinates)


@dataclass(frozen=True)
class ProjectiveLine(Serializable):
    a: Fraction | QuadraticNumber | MultiquadraticNumber
    b: Fraction | QuadraticNumber | MultiquadraticNumber
    c: Fraction | QuadraticNumber | MultiquadraticNumber

    def __post_init__(self):
        for key, value in zip(("a", "b", "c"), _normalize(self.coordinates)):
            object.__setattr__(self, key, value)

    @property
    def coordinates(self):
        return self.a, self.b, self.c

    @classmethod
    def from_affine(cls, line):
        return cls(line.a, line.b, -line.c)

    def to_affine(self):
        if not (self.a or self.b):
            raise ValueError("The line at infinity has no affine equation")
        if not all(isinstance(v, Fraction) for v in self.coordinates):
            raise NotImplementedError("Use the projective line to retain algebraic coefficients")
        return Line(self.a, self.b, -self.c)

    def contains(self, point):
        return _dot(self.coordinates, point.coordinates) == 0

    def meet(self, other):
        return ProjectivePoint(*_cross(self.coordinates, other.coordinates))

    def dual(self):
        return ProjectivePoint(*self.coordinates)


@dataclass(frozen=True)
class ProjectiveConic(Serializable):
    """A nonsingular homogeneous conic pᵀQp=0 with rational coefficients."""
    matrix: Matrix

    def __post_init__(self):
        matrix = _matrix3(self.matrix)
        if matrix != _transpose(matrix):
            raise ValueError("A conic form must be symmetric")
        object.__setattr__(self, "matrix", matrix)

    @classmethod
    def from_equation(cls, equation):
        from .transform import plane_coefficients

        a, b, c, d, e, f = plane_coefficients(equation.residual)
        return cls(Matrix(((2*a, b, d), (b, 2*c, e), (d, e, 2*f))))

    def to_equation(self):
        """Dehomogenize the conic in the affine chart w=1."""
        from .expression import Symbol
        from .relations import Equation

        x, y = Symbol("x"), Symbol("y")
        (a, b, d), (_, c, e), (_, _, f) = self.matrix.rows
        return Equation(a*x*x+2*b*x*y+c*y*y+2*d*x+2*e*y+f, 0)

    def contains(self, point):
        v = point.coordinates
        return _dot(v, _apply_coordinates(self.matrix, v)) == 0

    def polar(self, point):
        """Return the polar line of any projective point."""
        return ProjectiveLine(*_apply_coordinates(self.matrix, point.coordinates))

    def pole(self, line):
        """Return the pole of a projective line."""
        return ProjectivePoint(*_apply_coordinates(_inverse(self.matrix), line.coordinates))

    def tangent_at(self, point):
        if not self.contains(point):
            raise ValueError("The tangent point must lie on the conic")
        return self.polar(point)

    def intersect(self, line):
        from .projective_intersection import intersect_projective_conic

        return intersect_projective_conic(self, line)

    def tangents_from(self, point):
        from .projective_intersection import projective_tangents

        return projective_tangents(self, point)

    def dual(self):
        return ProjectiveConic(_inverse(self.matrix))


@dataclass(frozen=True)
class Homography2D(Serializable):
    """A nonsingular projective map represented by a rational 3×3 matrix."""
    matrix: Matrix

    def __post_init__(self):
        object.__setattr__(self, "matrix", _matrix3(self.matrix))

    def inverse(self):
        return Homography2D(_inverse(self.matrix))

    def __matmul__(self, other):
        if not isinstance(other, Homography2D):
            return NotImplemented
        return Homography2D(self.matrix @ other.matrix)

    def __call__(self, obj):
        if isinstance(obj, ProjectivePoint):
            return ProjectivePoint(*_apply_coordinates(self.matrix, obj.coordinates))
        inverse = _inverse(self.matrix)
        inverse_transpose = _transpose(inverse)
        if isinstance(obj, ProjectiveLine):
            return ProjectiveLine(*_apply_coordinates(inverse_transpose, obj.coordinates))
        if isinstance(obj, ProjectiveConic):
            return ProjectiveConic(inverse_transpose @ obj.matrix @ inverse)
        raise TypeError("Homography expects a projective point, line or conic")

def _basis_coordinates(a, b, point):
    u, v = a.coordinates, b.coordinates
    i, j = next((i, j) for i, j in ((0, 1), (0, 2), (1, 2)) if u[i]*v[j] != u[j]*v[i])
    p = point.coordinates
    return p[i]*v[j]-p[j]*v[i], u[i]*p[j]-u[j]*p[i]


def cross_ratio(a, b, c, d):
    """Return the exact cross ratio (A,B;C,D) of distinct collinear points."""
    if len({a, b, c, d}) != 4:
        raise ValueError("The cross ratio requires four distinct points")
    line = a.join(b)
    if not line.contains(c) or not line.contains(d):
        raise ValueError("The cross ratio requires a common projective line")
    alpha, beta = _basis_coordinates(a, b, c)
    gamma, delta = _basis_coordinates(a, b, d)
    return beta*gamma/(alpha*delta)


def projective_harmonic_conjugate(a, b, c):
    """Construct D such that (A,B;C,D) = −1, including points at infinity."""
    if len({a, b, c}) != 3 or not a.join(b).contains(c):
        raise ValueError("Harmonic conjugacy requires three distinct collinear points")
    alpha, beta = _basis_coordinates(a, b, c)
    return ProjectivePoint(*(alpha*u-beta*v for u, v in zip(a.coordinates, b.coordinates)))
