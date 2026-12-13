"""Certified homogeneous intersections over supported quadratic fields."""
from dataclasses import dataclass
from fractions import Fraction

from .algebraic_geometry import QuadraticNumber
from .analytic import _roots
from .geometry_results import WorkedResult
from .multiquadratic import MultiquadraticNumber
from .projective import ProjectiveConic, ProjectiveLine, ProjectivePoint, _apply_coordinates, _dot
from .reasoning import Step
from .verification import Check, Verification, verify_projective_conic_intersection


@dataclass(frozen=True)
class ProjectiveConicIntersection(WorkedResult):
    conic: ProjectiveConic
    line: ProjectiveLine
    status: str
    relation: str
    points: tuple[ProjectivePoint, ...]
    steps: tuple[Step, ...]

    @property
    def solutions(self):
        return self.points

    def certificate(self):
        try:
            return verify_projective_conic_intersection(self)
        except (TypeError, ValueError, NotImplementedError, ZeroDivisionError):
            return Verification((Check("projective_certificate", False),))

    def verify(self):
        return bool(self.certificate())


def _basis(line):
    coefficients = line.coordinates
    pivot = next(i for i, value in enumerate(coefficients) if value)
    vectors = []
    for free in (i for i in range(3) if i != pivot):
        vector = [Fraction(0)]*3
        vector[free] = Fraction(1)
        vector[pivot] = -coefficients[free]/coefficients[pivot]
        vectors.append(tuple(vector))
    return tuple(vectors)


def intersect_projective_conic(conic, line):
    """Intersect a rational conic with a compatible real projective line."""
    if not isinstance(conic, ProjectiveConic) or not isinstance(line, ProjectiveLine):
        raise TypeError("Expected a ProjectiveConic and a ProjectiveLine")
    u, v = _basis(line)
    qu = _apply_coordinates(conic.matrix, u)
    qv = _apply_coordinates(conic.matrix, v)
    a, b, c = _dot(v, qv), 2*_dot(u, qv), _dot(u, qu)
    steps = [Step("동차 매개화", f"직선 위의 점을 [u+t v]와 [v]로 나누고 {a}t²+({b})t+({c})를 얻는다.")]
    roots = _conic_roots(a, b, c, steps)
    points = []
    for t in roots:
        exact = MultiquadraticNumber.from_exact(t).exact
        points.append(ProjectivePoint(*(x+exact*y for x, y in zip(u, v))))
    if not a:
        points.append(ProjectivePoint(*v))
        steps.append(Step("매개변수의 무한점", "별도로 검사한 방향점 [v]도 이차곡선 위에 있다."))
    relation = ("disjoint", "tangent", "secant")[len(points)]
    return ProjectiveConicIntersection(conic, line, "solved" if points else "empty",
                                       relation, tuple(points), tuple(steps))


def _conic_roots(a, b, c, steps):
    if all(isinstance(value, Fraction) for value in (a, b, c)):
        return _roots((a, b, c), steps)
    if not a:
        return (-c/b,) if b else ()
    center = -b/(2*a)
    radius2 = center*center-c/a
    steps.append(Step("완전제곱", f"(t−({center}))² = {radius2}"))
    if radius2 < 0:
        return ()
    if not radius2:
        return (center,)
    if isinstance(radius2, MultiquadraticNumber):
        raise NotImplementedError("Square roots of general multiquadratic sums are unsupported")
    radius = QuadraticNumber.from_exact(radius2).sqrt()
    return center-radius, center+radius

@dataclass(frozen=True)
class ProjectiveTangents(WorkedResult):
    point: ProjectivePoint
    contacts: ProjectiveConicIntersection
    lines: tuple[ProjectiveLine, ...]
    steps: tuple[Step, ...]

    @property
    def status(self):
        return self.contacts.status

    @property
    def solutions(self):
        return self.lines

    def certificate(self):
        conic = self.contacts.conic
        try:
            polar = self.contacts.line == conic.polar(self.point)
            contacts = self.contacts.certificate()
            incidence = (len(self.lines) == len(self.contacts.points)
                         and all(isinstance(line, ProjectiveLine) and line.contains(self.point)
                                 and line == conic.polar(contact)
                                 for line, contact in zip(self.lines, self.contacts.points)))
            return Verification((Check("polar", polar), *contacts.checks,
                                 Check("tangent_incidence", incidence)))
        except (TypeError, ValueError, NotImplementedError, ZeroDivisionError):
            return Verification((Check("tangent_certificate", False),))

    def verify(self):
        return bool(self.certificate())


def projective_tangents(conic, point):
    """Construct the real tangents from a projective point using its polar."""
    if not isinstance(conic, ProjectiveConic) or not isinstance(point, ProjectivePoint):
        raise TypeError("Expected a ProjectiveConic and a ProjectivePoint")
    contacts = conic.intersect(conic.polar(point))
    lines = tuple(conic.tangent_at(contact) for contact in contacts.points)
    steps = (Step("극선 구성", "주어진 점의 극선과 이차곡선을 교차시켜 접점을 구한다."),
             *contacts.steps, Step("접선 구성", f"접점 {len(lines)}개에서 각각 접선을 구성한다."))
    return ProjectiveTangents(point, contacts, lines, steps)
