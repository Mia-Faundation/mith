"""Exact triangle correspondence and geometric proof steps."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import permutations

from .geometry import Point, triangle_area
from .hybrid import sqrt
from .reasoning import Step


@dataclass(frozen=True)
class Triangle:
    a: Point
    b: Point
    c: Point

    def __post_init__(self):
        if not triangle_area(self.a, self.b, self.c):
            raise ValueError("Three noncollinear points are required")

    @property
    def vertices(self):
        return self.a, self.b, self.c


@dataclass(frozen=True)
class TriangleProof:
    status: str
    correspondence: tuple[str, ...]
    scale: object
    steps: tuple[Step, ...]


def _sides(vertices):
    a, b, c = vertices
    return b.distance_squared(c), c.distance_squared(a), a.distance_squared(b)


def compare_triangles(first, second, *, ordered=False):
    """Find a vertex correspondence and certify SSS similarity or congruence."""
    left = _sides(first.vertices)
    orderings = ((0, 1, 2),) if ordered else permutations(range(3))
    for order in orderings:
        right = _sides(tuple(second.vertices[i] for i in order))
        scale2 = right[0]/left[0]
        if any(b != a*scale2 for a, b in zip(left, right)):
            continue
        labels = tuple("ABC"[i]+"′" for i in order)
        steps = [Step("거리 공식", "대응하는 세 변의 길이 제곱은 "
                      + ", ".join(f"({a}, {b})" for a, b in zip(left, right)))]
        if scale2 == 1:
            steps.append(Step("SSS 합동", "대응하는 세 변의 길이가 모두 같다."))
            return TriangleProof("congruent", labels, Fraction(1), tuple(steps))
        steps.append(Step("SSS 닮음", f"대응하는 세 변의 길이 제곱의 비가 모두 {scale2}이다."))
        return TriangleProof("similar", labels, sqrt(scale2).exact, tuple(steps))
    return TriangleProof("not_similar", (), None, (
        Step("SSS 닮음의 필요조건", "검사한 꼭짓점 대응에서 세 변의 길이 비가 모두 같은 경우가 없다."),
    ))


def altitude(triangle):
    """Construct the perpendicular from A to the line BC and give its length."""
    from .analytic import Solution

    a, b, c = triangle.vertices
    dx, dy = c.x-b.x, c.y-b.y
    scale = ((a.x-b.x)*dx+(a.y-b.y)*dy)/(dx*dx+dy*dy)
    foot = Point(b.x+scale*dx, b.y+scale*dy)
    length = sqrt(a.distance_squared(foot)).exact
    if (a.x-foot.x)*dx + (a.y-foot.y)*dy:
        raise ArithmeticError("Altitude verification failed")
    steps = (
        Step("보조선", f"BC 위의 점을 B+t(C−B)로 놓고 A에서 수선을 내린다."),
        Step("수직 조건", f"(A−H)·(C−B)=0을 풀면 t={scale}, 수선의 발 H=({foot.x}, {foot.y})이다."),
        Step("거리 공식", f"높이 AH={length}"),
    )
    return Solution("solved", ((foot.x, foot.y),), steps, length)



@dataclass(frozen=True)
class TriangleCenters:
    circumcenter: Point
    centroid: Point
    orthocenter: Point
    nine_point_center: Point
    nine_point_radius_squared: Fraction
    steps: tuple[Step, ...]


def triangle_centers(triangle):
    """Construct and certify the Euler line and nine-point circle."""
    from .geometry import circumcenter

    a, b, c = triangle.vertices
    center, = circumcenter(a, b, c).solutions
    centroid = Point((a.x+b.x+c.x)/3, (a.y+b.y+c.y)/3)
    orthocenter = Point(a.x+b.x+c.x-2*center.x, a.y+b.y+c.y-2*center.y)
    circle_center = center.midpoint(orthocenter)
    radius_squared = center.distance_squared(a)/4

    points = []
    for v, start, end in ((a, b, c), (b, c, a), (c, a, b)):
        vx, vy = end.x-start.x, end.y-start.y
        if (orthocenter.x-v.x)*vx+(orthocenter.y-v.y)*vy:
            raise ArithmeticError("Orthocenter verification failed")
        coords, = altitude(Triangle(v, start, end)).solutions
        points.extend((Point(*coords), start.midpoint(end), v.midpoint(orthocenter)))
    if any(circle_center.distance_squared(p) != radius_squared for p in points):
        raise ArithmeticError("Nine-point circle verification failed")

    steps = (Step("수직이등분선", f"외심 O=({center.x}, {center.y})"),
             Step("세 중선", f"꼭짓점 좌표를 평균하면 무게중심 G=({centroid.x}, {centroid.y})"),
             Step("오일러 직선", f"H=3G−2O=({orthocenter.x}, {orthocenter.y})를 구하고 세 높이에 놓이는지 확인한다."),
             Step("구점원", f"OH의 중점에서 세 변의 중점, 세 수선의 발, 각 꼭짓점과 수심의 중점까지 거리의 제곱이 모두 {radius_squared}이다."))
    return TriangleCenters(center, centroid, orthocenter, circle_center, radius_squared, steps)

