"""Closed-set intersection of convex rational polygons."""
from dataclasses import dataclass, field
from fractions import Fraction

from .convex import _hull
from .geometry import Point, Polygon
from .geometry_results import WorkedResult
from .reasoning import Step
from .segments import Segment, orientation
from .verification import verify_convex_intersection


def _convex_boundary(polygon):
    vertices = polygon.vertices
    area = polygon.signed_area
    if area < 0:
        vertices = vertices[::-1]
    if (not area or not polygon.is_simple()
            or any(orientation(vertices[i-2], vertices[i-1], p) < 0
                   for i, p in enumerate(vertices))):
        raise ValueError("Expected a simple convex polygon with positive area")
    return vertices


def _clip(vertices, a, b):
    if not vertices:
        return ()
    output = []
    before = vertices[-1]
    prev = orientation(a, b, before)
    for point in vertices:
        current = orientation(a, b, point)
        if (prev < 0) != (current < 0):
            t = prev/(prev-current)
            crossing = Point(before.x+t*(point.x-before.x), before.y+t*(point.y-before.y))
            output.append(crossing)
        if current >= 0:
            output.append(point)
        before, prev = point, current
    return tuple(dict.fromkeys(output))


def _canonical_vertices(points):
    points = tuple(set(points))
    return points if len(points) <= 1 else tuple(Point(x, y) for x, y in _hull(points))


@dataclass(frozen=True)
class PolygonIntersection(WorkedResult):
    status: str
    relation: str
    vertices: tuple[Point, ...]
    steps: tuple[Step, ...]
    _polygons: tuple[Polygon, Polygon] = field(repr=False, compare=False)

    @property
    def geometry(self):
        if len(self.vertices) == 1:
            return self.vertices[0]
        if len(self.vertices) == 2:
            return Segment(*self.vertices)
        return Polygon(self.vertices) if self.vertices else None

    @property
    def area(self):
        return self.geometry.signed_area if len(self.vertices) >= 3 else Fraction(0)

    def certificate(self):
        return verify_convex_intersection(self, *self._polygons)

    def verify(self):
        return bool(self.certificate())

    def diagram(self):
        from .diagram import draw

        return draw((*self._polygons, *((self.geometry,) if self.vertices else ())))


def intersect_convex_polygons(first, second):
    """Clip convex polygons against closed halfplanes, retaining boundary contacts."""
    vertices, boundary = _convex_boundary(first), _convex_boundary(second)
    counts = []
    for i, b in enumerate(boundary):
        vertices = _clip(vertices, boundary[i-1], b)
        counts.append(len(vertices))
        if not vertices:
            break
    vertices = _canonical_vertices(vertices)
    relation = ("polygon" if len(vertices) >= 3 else ("disjoint", "point", "segment")[len(vertices)])
    steps = (Step("닫힌 반평면 절단", "각 변의 내부 쪽과 경계를 남긴다. "
                  + f"단계별 꼭짓점 수는 {counts}이다."),
             Step("교집합 분류", f"중복 및 중간 꼭짓점을 제거한 교집합은 {relation}이다."))
    return PolygonIntersection("solved" if vertices else "empty", relation, vertices,
                               steps, (first, second))
