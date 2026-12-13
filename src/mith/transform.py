"""Domain-aware bridges between geometry, relations and exact polynomials."""
from dataclasses import dataclass
from fractions import Fraction

from .analytic import Circle, Locus
from .core import Space
from .expression import Symbol, _variable_name
from .geometry import Line, Point, Vector
from .hybrid import sqrt
from .quadratic import QuadraticRoot
from .real_roots import real_roots
from .relations import Constraint, Equation, Set
from .serialization import Serializable
from .verification import Check, Verification, verify_real_set


def plane_coefficients(expression):
    """Lower a symbolic polynomial into the plane engine's monomial order."""
    terms = expression.coefficients(("x", "y"), degree=2)
    return tuple(terms.get(key, Fraction(0))
                 for key in ((2, 0), (1, 1), (0, 2), (1, 0), (0, 1), (0, 0)))


def geometry(equation):
    """Recognize real rational lines and positive-definite conics."""
    a, b, c, d, e, f = plane_coefficients(equation.residual)
    if not (a or b or c) and (d or e):
        scale = d or e
        return Line(d/scale, e/scale, -f/scale)
    if a and a == c and not b:
        x, y = -d/(2*a), -e/(2*a)
        radius2 = x*x+y*y-f/a
        if radius2 == 0:
            return Locus(Point(x, y), radius2)
        if radius2 > 0:
            radius = sqrt(radius2).exact
            if not isinstance(radius, Fraction):
                radius = QuadraticRoot(Fraction(0), Fraction(1), radius2)
            return Circle(Point(x, y), radius)
    determinant = 4*a*c-b*b
    if determinant > 0:
        x, y = (b*e-2*c*d)/determinant, (b*d-2*a*e)/determinant
        scale = -f-(d*x+e*y)/2
        if not scale:
            return Locus(Point(x, y), Fraction(0))
        if a/scale > 0:
            from .ellipse import Ellipse

            return Ellipse(Point(x, y), a/scale, b/scale, c/scale)
    raise NotImplementedError("This equation does not describe a recognized nonempty line or ellipse")


def equation_of(geometry_object):
    """Construct an exact implicit equation for a line, circle or ellipse."""
    from .ellipse import Ellipse

    if isinstance(geometry_object, Ellipse):
        return geometry_object.to_equation()
    x, y = Symbol("x"), Symbol("y")
    if isinstance(geometry_object, Line):
        return Equation(geometry_object.a*x+geometry_object.b*y, geometry_object.c)
    if isinstance(geometry_object, (Circle, Locus)):
        center = geometry_object.center
        return Equation((x-center.x)**2+(y-center.y)**2, geometry_object.radius_squared)
    raise NotImplementedError("Implicit geometry conversion supports lines, circles and ellipses")


def constraint_of(geometry_object):
    return Constraint(equation_of(geometry_object), Space(("x", "y")))


def polynomial_expression(polynomial, variable="x"):
    """Embed a univariate polynomial as an exact Horner expression."""
    x = Symbol(_variable_name(variable))
    result = 0
    for coefficient in reversed(polynomial.coefficients):
        result = result*x+coefficient
    return result


def coordinates(vector):
    if not isinstance(vector, Vector):
        raise TypeError("Expected a two-dimensional Vector")
    return vector.x, vector.y


def vector_from(coordinates):
    return Vector(*coordinates)


@dataclass(frozen=True)
class EquationResult(Serializable):
    solution_set: Set
    steps: tuple
    digits: int

    @property
    def answer(self):
        return self.solution_set

    def verify(self):
        try:
            relation = self.answer.to_relation()
            if not isinstance(relation, Equation):
                return Verification((Check("domain", False),))
            polynomial = relation.residual.polynomial(self.answer.space.variables[0])
            return verify_real_set(self.answer, polynomial, self.digits)
        except (ValueError, TypeError, NotImplementedError, ZeroDivisionError):
            return Verification((Check("certificate", False),))

    def to_dict(self):
        return {**super().to_dict(), "verification": self.verify().to_dict()}


def solve_equation(equation, variable=None, *, digits=8):
    names = equation.left.free_symbols | equation.right.free_symbols
    if variable is None:
        if len(names) > 1:
            raise NotImplementedError("Use a defining constraint or a plane system for multiple variables")
        variable = next(iter(names), "x")
    name = _variable_name(variable)
    space = Space((name,))
    constraint = Constraint(equation, space)
    polynomial = equation.residual.polynomial(name)
    result = real_roots(polynomial, digits=digits)
    elements = None if result.status == "infinite" else result.solutions
    return EquationResult(Set(space, elements, constraint), result.steps, digits)
