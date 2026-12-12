"""Exact quadratic extrema on the convex hull of rational points."""
from .analytic import Solution, _parse, _restrict
from .reasoning import Step


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _hull(points):
    def half(sequence):
        edge = []
        for p in sequence:
            while len(edge) >= 2 and _cross(edge[-2], edge[-1], p) <= 0:
                edge.pop()
            edge.append(p)
        return edge[:-1]

    points = sorted({(p.x, p.y) for p in points})
    return half(points)+half(reversed(points))


def optimize_convex(expression, vertices, *, goal="min"):
    """Optimize a quadratic over a convex hull with nonzero area."""
    if goal not in ("min", "max"):
        raise ValueError("goal must be min or max")
    vertices = tuple(vertices)
    if not 3 <= len(vertices) <= 512:
        raise ValueError("Expected 3 to 512 points")
    hull = _hull(vertices)
    if len(hull) < 3:
        raise ValueError("Hull has zero area")
    objective = _parse(expression)
    a, b, c, d, e, f = objective
    steps = [Step("볼록껍질", f"입력점의 볼록껍질은 꼭짓점 {len(hull)}개로 이루어진다.")]
    if not any(objective[:5]):
        return Solution("constant", (), tuple(steps), f)

    edges = list(zip(hull, hull[1:]+hull[:1]))
    candidates = set(hull)
    for start, end in edges:
        direction = (end[0]-start[0], end[1]-start[1])
        aa, bb, _ = _restrict(objective, start, direction)
        if aa:
            t = -bb/(2*aa)
            if 0 < t < 1:
                candidates.add(tuple(o+t*v for o, v in zip(start, direction)))
    steps.append(Step("경계", "각 변에 대입해 꼭짓점과 변 내부의 정지점을 비교한다."))
    determinant = 4*a*c-b*b
    if determinant:
        stationary = ((b*e-2*c*d)/determinant, (b*d-2*a*e)/determinant)
        if all(_cross(start, end, stationary) >= 0 for start, end in edges):
            candidates.add(stationary)
    steps.append(Step("내부", "두 편미분이 0인 점을 검사한다. 정지점이 직선을 이루면 그 직선이 경계와 만나는 곳에서도 같은 값을 얻는다."))
    values = {p: _restrict(objective, p, (0, 0))[-1] for p in candidates}
    value = (min if goal == "min" else max)(values.values())
    witnesses = tuple(sorted(p for p in values if values[p] == value))
    steps.append(Step("후보 비교", f"{len(values)}개 후보 중 요청한 극값은 {value}이다."))
    return Solution("solved", witnesses, tuple(steps), value)

