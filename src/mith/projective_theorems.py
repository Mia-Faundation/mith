"""Exact homogeneous-coordinate certificates for classical projective theorems."""
from .classical_geometry import _result
from .projective import _cross, _dot


def _meet_pairs(pairs):
    if any(a == b for a, b in pairs):
        return None
    return tuple(a.meet(b) for a, b in pairs)


def _joins(pairs):
    if any(a == b for a, b in pairs):
        return None
    return tuple(a.join(b) for a, b in pairs)


def _axis(points):
    p = points[0]
    other = next((q for q in points[1:] if q != p), None)
    return p.join(other) if other is not None else None


def _collinear(points):
    a, b, c = (p.coordinates for p in points)
    return _dot(a, _cross(b, c)) == 0


def _pascal_points(vertices):
    a, b, c, d, e, f = vertices
    sides = _joins(((a, b), (b, c), (c, d), (d, e), (e, f), (f, a)))
    if sides is None:
        return None
    return _meet_pairs(tuple(zip(sides[:3], sides[3:])))


def prove_pascal(conic, a, b, c, d, e, f):
    """Certify collinearity of the three opposite-side intersections."""
    vertices = a, b, c, d, e, f

    def calculate():
        if len(set(vertices)) != 6 or not all(conic.contains(p) for p in vertices):
            return None, (), "비퇴화 이차곡선 위의 서로 다른 꼭짓점 여섯 개가 필요하다."
        points = _pascal_points(vertices)
        if points is None:
            return None, (), "겹치는 대변의 교점을 하나로 정할 수 없다."
        return _collinear(points), (*points, _axis(points)), (
            "세 쌍의 대변 교점을 동차좌표 외적으로 구하고 3×3 행렬식이 0인지 확인한다."
        )

    return _result("육각형의 세 대변 교점은 공선이다.", "파스칼 정리", calculate)


def prove_brianchon(conic, a, b, c, d, e, f):
    """Certify concurrence of the three diagonals of a tangent hexagon."""
    sides = a, b, c, d, e, f

    def calculate():
        dual_vertices = tuple(line.dual() for line in sides)
        dual = conic.dual()
        if len(set(sides)) != 6 or not all(dual.contains(p) for p in dual_vertices):
            return None, (), "한 비퇴화 이차곡선에 접하는 서로 다른 직선 여섯 개가 필요하다."
        points = _pascal_points(dual_vertices)
        if points is None:
            return None, (), "서로 다른 대각선을 구성할 수 없다."
        axis = _axis(points)
        center = axis.dual() if axis is not None else None
        return _collinear(points), (*(p.dual() for p in points), center), (
            "접선을 쌍대 이차곡선 위의 점으로 바꾼다. 쌍대의 공선성은 원래 대각선들의 공점성을 준다."
        )

    return _result("외접 육각형의 세 대각선은 공점이다.", "브리앙숑 정리", calculate)


def prove_pappus(a, b, c, d, e, f):
    """Certify Pappus collinearity for two triples on distinct base lines."""
    vertices = a, b, c, d, e, f

    def calculate():
        if len(set(vertices)) != 6:
            return None, (), "서로 다른 여섯 점이 필요하다."
        first, second = a.join(b), d.join(e)
        if (first == second or not first.contains(c) or not second.contains(f)
                or any(first.contains(p) for p in (d, e, f))
                or any(second.contains(p) for p in (a, b, c))):
            return None, (), "두 기준 직선은 달라야 하며, 각 세 점은 기준 직선의 교점을 피해야 한다."
        lines = _joins(((a, e), (b, d), (a, f), (c, d), (b, f), (c, e)))
        points = _meet_pairs(tuple(zip(lines[::2], lines[1::2])))
        if points is None:
            return None, (), "교차 연결선이 겹쳐 교점을 하나로 정할 수 없다."
        return _collinear(points), (*points, _axis(points)), (
            "서로 교차하는 연결선을 세 쌍 만들고 각 교점이 한 직선에 놓이는지 검사한다."
        )

    return _result("파푸스 배치의 세 교점은 공선이다.", "파푸스 정리", calculate)


def prove_desargues(first, second):
    """Certify axial perspectivity when corresponding vertices are concurrent."""
    first, second = tuple(first), tuple(second)
    if len(first) != 3 or len(second) != 3:
        raise ValueError("Expected two ordered triples of projective points")

    def calculate():
        if _collinear(first) or _collinear(second):
            return None, (), "두 삼각형은 각각 비퇴화해야 한다."
        links = _joins(tuple(zip(first, second)))
        if links is None:
            return None, (), "대응 꼭짓점이 같아서 연결선을 하나로 정할 수 없다."
        a, b = links[0], next((line for line in links[1:] if line != links[0]), links[0])
        if a == b:
            return None, (), "연결선이 모두 일치한다."
        center = a.meet(b)
        if not all(line.contains(center) for line in links):
            return None, (), "대응 꼭짓점의 연결선이 공점을 갖지 않는다."
        sides = [(vertices[0].join(vertices[1]), vertices[1].join(vertices[2]),
                  vertices[2].join(vertices[0])) for vertices in (first, second)]
        points = _meet_pairs(tuple(zip(*sides)))
        if points is None:
            return None, (center,), "대응변이 일치하여 교점을 하나로 정할 수 없다."
        return _collinear(points), (center, *points, _axis(points)), (
            "꼭짓점 연결선의 공점부터 확인하고, 대응변 교점의 결정식으로 공선성을 검사한다."
        )

    return _result("두 삼각형의 대응변 교점은 공선이다.", "데자르그 정리", calculate)

def prove_la_hire(conic, first, second):
    """Check reciprocal incidence of two poles and their polar lines."""
    def calculate():
        first_polar, second_polar = conic.polar(first), conic.polar(second)
        left, right = first_polar.contains(second), second_polar.contains(first)
        return left == right, (first_polar, second_polar, left, right), (
            "대칭인 이차형식으로 두 극선을 구성하고, 두 점의 교차 소속 관계가 같은지 확인한다."
        )

    return _result("두 점과 서로의 극선 사이의 소속 관계는 상호적이다.", "라 이르 정리", calculate)
