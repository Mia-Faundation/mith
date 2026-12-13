"""Exact intersection of a closed segment and a circle boundary."""
from dataclasses import dataclass

from .analytic import Circle, Solution, _roots, _shift
from .geometry import Vector
from .reasoning import Step
from .segments import Segment
from .verification import verify_segment_circle, parameter_in_unit_interval


@dataclass(frozen=True)
class SegmentCircleIntersection(Solution):
    relation: str = "disjoint"
    parameters: tuple = ()
    _segment: Segment | None = None
    _circle: Circle | None = None

    @property
    def points(self):
        return self.solutions

    def certificate(self):
        return verify_segment_circle(self, self._segment, self._circle)

    def verify(self):
        return bool(self.certificate())

    def diagram(self):
        from .diagram import draw

        return draw((self._segment, self._circle, *self.points))


def intersect_segment_circle(segment, circle):
    """Filter the exact circle equation roots by the segment parameter bounds."""
    if not isinstance(segment, Segment) or not isinstance(circle, Circle):
        raise TypeError("Expected a Segment and a Circle")
    start = segment.start
    u = Vector.between(start, segment.end)
    w = Vector.between(circle.center, start)
    a, b, c = u.dot(u), 2*u.dot(w), w.dot(w)-circle.radius_squared
    steps = [Step("변수 제한", "선분 위의 점은 시작점에 방향벡터의 t배를 더한 점이고 0 ≤ t ≤ 1이다.")]
    if a:
        steps.append(Step("원 방정식에 대입", f"({a})t² + ({b})t + ({c}) = 0"))
        parameters = tuple(t for t in _roots((a, b, c), steps) if parameter_in_unit_interval(t))
    else:
        parameters = () if c else (a,)
    points = tuple((_shift(t, start.x, u.x), _shift(t, start.y, u.y)) for t in parameters)
    relation = ("secant" if len(points) == 2 else "disjoint" if not points
                else "tangent" if a and b*b == 4*a*c else "one_point")
    steps.append(Step("선분 범위 검산", f"범위에 속하는 교점은 {len(points)}개다."))
    return SegmentCircleIntersection("solved" if points else "empty", points, tuple(steps),
                                     relation=relation, parameters=parameters,
                                     _segment=segment, _circle=circle)
