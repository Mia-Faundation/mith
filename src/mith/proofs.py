"""Exact decisions for coordinate-geometry statements."""
from .geometry import Vector, triangle_area
from .geometry_results import Proof
from .reasoning import Step
from .triangle import compare_triangles


def _proof(statement, evaluate, assumptions=()):
    status, witness, steps = evaluate()
    conclusions = {
        "proved": "주어진 명제가 성립한다.",
        "disproved": "주어진 명제가 성립하지 않는다.",
        "unknown": "주어진 조건에서는 판정을 정의할 수 없다.",
    }
    return Proof(status, statement, (*steps, Step("판정", conclusions[status])),
                 witness, assumptions, evaluate)


def _zero_proof(statement, theorem, expression, calculate):
    def evaluate():
        value = calculate()
        return ("disproved" if value else "proved"), (value,), (
            Step(theorem, f"{expression} = {value}"),
        )

    return _proof(statement, evaluate)


def prove_collinear(a, b, c):
    """Prove collinearity by the exact cross product of AB and AC."""
    def evaluate():
        ab, ac = Vector.between(a, b), Vector.between(a, c)
        cross = ab.cross(ac)
        return ("disproved" if cross else "proved"), (ab, ac, cross), (
            Step("방향벡터", f"AB = ({ab.x}, {ab.y}), AC = ({ac.x}, {ac.y})"),
            Step("외적", f"AB × AC = {cross}"),
        )

    return _proof("A, B, C는 일직선 위에 있다.", evaluate)


def prove_parallel(first, second):
    """Test whether the lines have parallel directions, including coincidence."""
    return _zero_proof("두 직선의 방향이 평행하다.", "법선의 행렬식", "a₁b₂ − b₁a₂",
                       lambda: first.a*second.b-first.b*second.a)


def prove_perpendicular(first, second):
    """Test whether the lines meet at a right angle."""
    return _zero_proof("두 직선은 수직이다.", "법선의 내적", "a₁a₂ + b₁b₂",
                       lambda: first.a*second.a+first.b*second.b)


def prove_equal_length(a, b, c, d):
    """Compare the squared lengths of AB and CD."""
    def evaluate():
        left, right = a.distance_squared(b), c.distance_squared(d)
        return ("proved" if left == right else "disproved"), (left, right), (
            Step("거리 공식", f"AB² = {left}, CD² = {right}"),
        )

    return _proof("AB와 CD의 길이는 같다.", evaluate)


def prove_concyclic(a, b, c, d):
    """Test whether four distinct points lie on one circle."""
    from .geometry import circumcenter

    def evaluate():
        if len({a, b, c, d}) < 4:
            return "unknown", (), (Step("서로 다른 점", "입력에 같은 점이 있다."),)
        if not triangle_area(a, b, c):
            return "disproved", (), (Step("직선과 원", "일직선 위의 서로 다른 세 점을 지나는 원은 없다."),)
        center_result = circumcenter(a, b, c)
        center, = center_result.solutions
        radius2, distance2 = center.distance_squared(a), center.distance_squared(d)
        return ("proved" if radius2 == distance2 else "disproved"), (center, radius2, distance2), (
            *center_result.steps,
            Step("거리 제곱 비교", f"OA² = {radius2}, OD² = {distance2}"),
        )

    return _proof("A, B, C, D는 한 원 위에 있다.", evaluate, ("네 점이 서로 다르다.",))


def _triangle_proof(first, second, ordered, *, congruence):
    def evaluate():
        comparison = compare_triangles(first, second, ordered=ordered)
        accepted = ("congruent",) if congruence else ("congruent", "similar")
        status = "proved" if comparison.status in accepted else "disproved"
        return status, (comparison.correspondence, comparison.scale), comparison.steps

    relation = "합동" if congruence else "닮음"
    return _proof(f"두 삼각형은 {relation}이다.", evaluate)


def prove_similar(first, second, *, ordered=False):
    """Test similarity by exact SSS ratios."""
    return _triangle_proof(first, second, ordered, congruence=False)


def prove_congruent(first, second, *, ordered=False):
    """Test congruence by exact SSS lengths."""
    return _triangle_proof(first, second, ordered, congruence=True)
