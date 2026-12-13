"""Exact rational predicates and constructions for closed plane segments."""
from dataclasses import dataclass, field

from .geometry import Line, Point, Vector, intersect_lines
from .geometry_results import WorkedResult
from .reasoning import Step
from .serialization import Serializable
from .verification import Check, Verification


def orientation(a, b, c):
    """Return twice the signed area of ABC, with exact rational arithmetic."""
    return Vector.between(a, b).cross(Vector.between(a, c))


@dataclass(frozen=True)
class Segment(Serializable):
    start: Point
    end: Point

    def __post_init__(self):
        if not isinstance(self.start, Point) or not isinstance(self.end, Point):
            raise TypeError("Segment endpoints must be Points")

    def contains(self, point):
        a, b = self.start, self.end
        return (orientation(a, b, point) == 0
                and min(a.x, b.x) <= point.x <= max(a.x, b.x)
                and min(a.y, b.y) <= point.y <= max(a.y, b.y))

    @property
    def length_squared(self):
        return self.start.distance_squared(self.end)

    def closest_point(self, point):
        from .geometry_metrics import closest_on_segment

        return closest_on_segment(self, point)

    def distance_squared(self, point):
        return self.closest_point(point).distance_squared(point)

    def intersect(self, other):
        from .analytic import intersect

        return intersect(self, other)


@dataclass(frozen=True)
class SegmentIntersection(WorkedResult):
    status: str
    relation: str
    points: tuple
    steps: tuple[Step, ...]
    _segments: tuple[Segment, Segment] = field(repr=False, compare=False)

    @property
    def solutions(self):
        return self.points

    def certificate(self):
        from .verification import verify_segment_intersection

        return verify_segment_intersection(self, *self._segments)

    def verify(self):
        return bool(self.certificate())

    def diagram(self):
        from .diagram import draw

        a, b = self._segments
        return draw((a, b, *self.points))


def intersect_segments(first, second):
    """Classify closed segments as disjoint, crossing, touching or overlapping."""
    if not isinstance(first, Segment) or not isinstance(second, Segment):
        raise TypeError("Expected two Segment objects")
    a, b, c, d = first.start, first.end, second.start, second.end
    p, q = orientation(a, b, c), orientation(a, b, d)
    r, s = orientation(c, d, a), orientation(c, d, b)
    steps = [Step("방향 판정", f"AB에 대한 C, D의 행렬식은 {p}, {q}이고 CD에 대한 A, B는 {r}, {s}이다.")]
    if p*q < 0 and r*s < 0:
        intersection = intersect_lines(Line.through(a, b), Line.through(c, d))
        points, relation = intersection.solutions, "crossing"
        steps.extend(intersection.steps)
    else:
        points = tuple(sorted({point for point in (a, b, c, d)
                               if first.contains(point) and second.contains(point)},
                              key=lambda point: (point.x, point.y)))
        relation = {0: "disjoint", 1: "touching", 2: "overlapping"}[len(points)]
        steps.append(Step("끝점 포함 검사", f"두 닫힌 선분에 공통인 끝점은 {len(points)}개다."))
    return SegmentIntersection("solved" if points else "empty", relation, points,
                               tuple(steps), (first, second))
