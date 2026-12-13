"""Exact topology for ordered rational plane polygons."""
from dataclasses import dataclass

from .geometry import Point, Polygon
from .geometry_results import WorkedResult
from .reasoning import Step
from .segments import intersect_segments
from .verification import verify_polygon_location


@dataclass(frozen=True)
class PolygonLocation(WorkedResult):
    status: str
    polygon: Polygon
    point: Point
    crossings: int | None
    steps: tuple[Step, ...]

    def certificate(self):
        return verify_polygon_location(self)

    def verify(self):
        return bool(self.certificate())


def locate_point(polygon, point):
    """Classify a point relative to the boundary and the even-odd interior."""
    if not isinstance(point, Point):
        raise TypeError("Expected a Point")
    count = 0
    for index, edge in enumerate(polygon.edges, 1):
        if edge.contains(point):
            return PolygonLocation("boundary", polygon, point, None, (
                Step("경계 판정", f"점이 {index}번째 변 위에 있다."),
            ))
        a, b = edge.start, edge.end
        if (a.y > point.y) != (b.y > point.y):
            x = a.x+(point.y-a.y)*(b.x-a.x)/(b.y-a.y)
            count += x > point.x
    status = "interior" if count % 2 else "exterior"
    return PolygonLocation(status, polygon, point, count, (
        Step("반직선 교차", f"점에서 오른쪽으로 뻗는 반직선이 변을 {count}번 지난다."),
        Step("홀짝 판정", f"교차 수의 홀짝으로 {status}를 얻는다."),
    ))


def is_simple(polygon):
    """Test that edges meet only at the shared endpoint of adjacent edges."""
    vertices = polygon.vertices
    if len(set(vertices)) != len(vertices):
        return False
    edges = polygon.edges
    for i, a in enumerate(edges):
        for j in range(i+1, len(edges)):
            b = edges[j]
            result = intersect_segments(a, b)
            shared = {a.start, a.end} & {b.start, b.end}
            if set(result.points) != shared:
                return False
    return True
