"""Invertible rational affine maps of the Cartesian plane."""
from dataclasses import dataclass
from fractions import Fraction

from .analytic import Circle, Locus
from .ellipse import Ellipse
from .expression import Symbol
from .geometry import Line, Point, Polygon, Vector
from .hybrid import sqrt
from .linalg import Matrix
from .quadratic import QuadraticRoot
from .relations import Equation
from .segments import Segment
from .serialization import Serializable
from .triangle import Triangle


@dataclass(frozen=True)
class AffineMap2D(Serializable):
    """An invertible rational 2×2 linear map followed by a translation."""
    matrix: Matrix
    offset: Vector = Vector(0, 0)

    def __post_init__(self):
        if not isinstance(self.matrix, Matrix) or self.matrix.shape != (2, 2):
            raise ValueError("Expected a rational 2 by 2 Matrix")
        if not isinstance(self.offset, Vector):
            raise TypeError("Expected a Vector offset")
        if not self.determinant:
            raise ValueError("Expected an invertible affine map")

    @property
    def determinant(self):
        (a, b), (c, d) = self.matrix.rows
        return a*d-b*c

    @classmethod
    def translation(cls, x, y):
        return cls(Matrix(((1, 0), (0, 1))), Vector(x, y))

    @classmethod
    def scale(cls, x, y=None):
        return cls(Matrix(((x, 0), (0, x if y is None else y))))

    @classmethod
    def rotation(cls, cosine, sine):
        """Rotate around the origin using an exact rational unit pair."""
        cosine, sine = Fraction(cosine), Fraction(sine)
        if cosine*cosine+sine*sine != 1:
            raise ValueError("Expected an exact rational point on the unit circle")
        return cls(Matrix(((cosine, -sine), (sine, cosine))))

    @classmethod
    def reflection(cls, line):
        """Reflect across an arbitrary rational line."""
        a, b, c = line.a, line.b, line.c
        norm = a*a+b*b
        return cls(Matrix(((1-2*a*a/norm, -2*a*b/norm),
                           (-2*a*b/norm, 1-2*b*b/norm))),
                   Vector(2*c*a/norm, 2*c*b/norm))

    @classmethod
    def similarity(cls, factor=1, *, cosine=1, sine=0, offset=Vector(0, 0)):
        """Compose uniform scaling, rotation and translation."""
        rotation = cls.rotation(cosine, sine)
        scaled = rotation @ cls.scale(factor)
        return cls(scaled.matrix, offset)

    def inverse(self):
        (a, b), (c, d) = self.matrix.rows
        det = self.determinant
        inverse = Matrix(((d/det, -b/det), (-c/det, a/det)))
        return AffineMap2D(inverse, Vector(*inverse.apply((-self.offset.x, -self.offset.y))))

    def __matmul__(self, other):
        """Compose maps so that (A @ B)(p) equals A(B(p))."""
        if not isinstance(other, AffineMap2D):
            return NotImplemented
        x, y = self.matrix.apply(other.offset.coordinates)
        return AffineMap2D(self.matrix @ other.matrix, Vector(x+self.offset.x, y+self.offset.y))

    def __call__(self, obj):
        from .projective import AlgebraicPoint

        if isinstance(obj, AlgebraicPoint):
            (a, b), (c, d) = self.matrix.rows
            return AlgebraicPoint(a*obj.x+b*obj.y+self.offset.x,
                                  c*obj.x+d*obj.y+self.offset.y)
        if isinstance(obj, Point):
            x, y = self.matrix.apply((obj.x, obj.y))
            return Point(x+self.offset.x, y+self.offset.y)
        if isinstance(obj, Vector):
            return Vector(*self.matrix.apply(obj.coordinates))
        if isinstance(obj, Segment):
            return Segment(self(obj.start), self(obj.end))
        if isinstance(obj, Triangle):
            return Triangle(*(self(point) for point in obj.vertices))
        if isinstance(obj, Polygon):
            return Polygon(tuple(self(point) for point in obj.vertices))
        if isinstance(obj, Line):
            inv = self.inverse().matrix.rows
            a, b = (obj.a*u+obj.b*v for u, v in zip(*inv))
            return Line(a, b, obj.c+a*self.offset.x+b*self.offset.y)
        if isinstance(obj, (Circle, Locus)):
            return self._circle_image(obj)
        if isinstance(obj, Ellipse):
            return self.image_equation(obj.to_equation()).geometry()
        if isinstance(obj, Equation):
            return self.image_equation(obj)
        raise TypeError(f"Unsupported affine image of {type(obj).__name__}")

    def to_homography(self):
        """Extend this affine map to the projective plane."""
        from .projective import Homography2D

        first, second = self.matrix.rows
        return Homography2D(Matrix(((*first, self.offset.x),
                                    (*second, self.offset.y), (0, 0, 1))))

    def image_equation(self, equation):
        """Substitute inverse coordinates simultaneously into an implicit equation."""
        if not isinstance(equation, Equation):
            raise TypeError("Expected an Equation")
        if not (equation.left.free_symbols | equation.right.free_symbols) <= {"x", "y"}:
            raise ValueError("An implicit plane equation may use x and y")
        inv = self.inverse()
        x, y = Symbol("x"), Symbol("y")
        (a, b), (c, d) = inv.matrix.rows
        change = {"x": a*x+b*y+inv.offset.x, "y": c*x+d*y+inv.offset.y}
        return Equation(equation.left.subs(**change), equation.right.subs(**change))

    def _circle_image(self, circle):
        (a, b), (c, d) = self.matrix.rows
        scale2 = a*a+c*c
        if isinstance(circle, Locus) and not circle.radius_squared:
            return Locus(self(circle.center), Fraction(0))
        if a*b+c*d or scale2 != b*b+d*d:
            from .transform import equation_of

            return self.image_equation(equation_of(circle))
        center = self(circle.center)
        radius2 = scale2*circle.radius_squared
        if isinstance(circle, Locus):
            return Locus(center, radius2)
        exact = sqrt(radius2).exact
        radius = exact if isinstance(exact, Fraction) else QuadraticRoot(0, 1, radius2)
        return Circle(center, radius)
