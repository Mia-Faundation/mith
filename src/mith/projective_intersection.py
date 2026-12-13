"""Certified homogeneous intersections of rational conics and rational lines."""
from dataclasses import dataclass
from fractions import Fraction

from .algebraic_geometry import QuadraticNumber
from .analytic import _roots
from .geometry_results import WorkedResult
from .projective import ProjectiveConic, ProjectiveLine, ProjectivePoint, _dot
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
    """Intersect a nonsingular rational conic and a rational projective line."""
    if not isinstance(conic, ProjectiveConic) or not isinstance(line, ProjectiveLine):
        raise TypeError("Expected a ProjectiveConic and a ProjectiveLine")
    if not all(isinstance(value, Fraction) for value in line.coordinates):
        raise NotImplementedError("Conic intersection currently requires a rational line")
    u, v = _basis(line)
    qu, qv = conic.matrix.apply(u), conic.matrix.apply(v)
    a, b, c = _dot(v, qv), 2*_dot(u, qv), _dot(u, qu)
    steps = [Step("동차 매개화", f"직선 위의 점을 [u+t v]와 [v]로 나누고 {a}t²+({b})t+({c})를 얻는다.")]
    roots = _roots((a, b, c), steps)
    points = []
    for t in roots:
        exact = QuadraticNumber.from_exact(t)
        points.append(ProjectivePoint(*(x+exact*y for x, y in zip(u, v))))
    if not a:
        points.append(ProjectivePoint(*v))
        steps.append(Step("매개변수의 무한점", "별도로 검사한 방향점 [v]도 이차곡선 위에 있다."))
    relation = ("disjoint", "tangent", "secant")[len(points)]
    return ProjectiveConicIntersection(conic, line, "solved" if points else "empty",
                                       relation, tuple(points), tuple(steps))
