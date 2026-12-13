"""Exact certificates for classical coordinate-geometry theorems."""
from .geometry import Line, Vector, intersect_lines
from .proofs import _proof
from .reasoning import Step


def _result(statement, theorem, calculate):
    def evaluate():
        verdict, witness, explanation = calculate()
        status = "unknown" if verdict is None else "proved" if verdict else "disproved"
        return status, witness, (Step(theorem, explanation),)

    return _proof(statement, evaluate)


def prove_sine_law(triangle):
    """Compare squared side-to-sine ratios with four times the squared circumradius."""
    from .geometry import circumcenter

    def calculate():
        a, b, c = triangle.vertices
        product = a.distance_squared(b)*b.distance_squared(c)*c.distance_squared(a)
        ratios = []
        for p, q, r in ((a, b, c), (b, c, a), (c, a, b)):
            cross = Vector.between(p, q).cross(Vector.between(p, r))
            ratios.append(product/(cross*cross))
        center, = circumcenter(a, b, c).solutions
        expected = 4*center.distance_squared(a)
        return all(value == expected for value in ratios), (*ratios, expected), (
            f"세 변의 제곱을 대응각 사인의 제곱으로 나눈 값은 {ratios}이고 4R²={expected}이다."
        )

    return _result("삼각형에 사인법칙이 성립한다.", "사인법칙", calculate)


def prove_cosine_law(triangle):
    """Certify the cosine law at the three vertices by exact dot products."""
    def calculate():
        a, b, c = triangle.vertices
        pairs = []
        for p, q, r in ((a, b, c), (b, c, a), (c, a, b)):
            u, v = Vector.between(p, q), Vector.between(p, r)
            pairs.append((q.distance_squared(r), u.dot(u)+v.dot(v)-2*u.dot(v)))
        return all(left == right for left, right in pairs), tuple(pairs), (
            f"마주 보는 변의 제곱과 내적으로 계산한 우변의 대응값은 {pairs}이다."
        )

    return _result("삼각형에 코사인법칙이 성립한다.", "코사인법칙", calculate)


def _directed_ratio(start, end, point):
    direction, shift = Vector.between(start, end), Vector.between(start, point)
    if direction.cross(shift):
        return None
    t = shift.dot(direction)/direction.dot(direction)
    return t/(1-t) if t not in (0, 1) else None


def _ratios(triangle, d, e, f):
    a, b, c = triangle.vertices
    return (_directed_ratio(b, c, d), _directed_ratio(c, a, e), _directed_ratio(a, b, f))


def prove_ceva(triangle, d, e, f):
    """Decide whether AD, BE and CF concur at a finite point."""
    def calculate():
        ratios = _ratios(triangle, d, e, f)
        if None in ratios:
            return None, ratios, "D, E, F는 각 변의 연장선 위에 있어야 하며 꼭짓점을 제외한다."
        u, v, w = ratios
        if u*v*w != 1:
            return False, (*ratios, u*v*w), "유향 선분비의 곱이 1과 다르다."
        a, b, c = triangle.vertices
        intersection = intersect_lines(Line.through(a, d), Line.through(b, e))
        if not intersection.solutions:
            return False, (*ratios, u*v*w), "세 직선의 방향은 평행하고 유한한 공점은 없다."
        point, = intersection.solutions
        on_third = Line.through(c, f).contains(point)
        return on_third, (*ratios, point), f"유향 선분비의 곱은 1이고 공점 후보 {point}를 세 번째 직선에 대입한다."

    return _result("AD, BE, CF는 유한한 한 점에서 만난다.", "체바 정리", calculate)


def prove_menelaus(triangle, d, e, f):
    """Decide collinearity of the three side-line points using signed ratios."""
    def calculate():
        ratios = _ratios(triangle, d, e, f)
        if None in ratios:
            return None, ratios, "변의 연장선 위에서 꼭짓점이 아닌 점을 사용한다."
        u, v, w = ratios
        value = u*v*w
        return value == -1, (*ratios, value), f"유향 선분비의 곱은 {value}이다."

    return _result("D, E, F는 일직선 위에 있다.", "메넬라오스 정리", calculate)


def _angle_pair(u, v):
    return u.dot(v), u.cross(v)


def _angle_equality(a, b):
    return a[0]*b[1] == a[1]*b[0]


def prove_inscribed_angle(circle, a, b, c, d):
    """Compare angles ACB and ADB modulo π on a common circle."""
    def calculate():
        if len({a, b, c, d}) != 4 or not all(circle.contains(p) for p in (a, b, c, d)):
            return None, (), "서로 다른 네 점이 해당 원 위에 있어야 한다."
        first = _angle_pair(Vector.between(c, a), Vector.between(c, b))
        second = _angle_pair(Vector.between(d, a), Vector.between(d, b))
        return _angle_equality(first, second), (first, second), (
            f"내적과 외적 쌍 {first}, {second}의 비례를 확인해 두 유향각을 π를 법으로 비교한다."
        )

    return _result("∠ACB와 ∠ADB가 π를 법으로 같다.", "원주각 정리", calculate)


def prove_tangent_chord(circle, a, b, c):
    """Compare the tangent–chord angle at A with ACB modulo π."""
    def calculate():
        if len({a, b, c}) != 3 or not all(circle.contains(p) for p in (a, b, c)):
            return None, (), "서로 다른 세 점이 해당 원 위에 있어야 한다."
        radius = Vector.between(circle.center, a)
        tangent = Vector(-radius.y, radius.x)
        first = _angle_pair(tangent, Vector.between(a, b))
        second = _angle_pair(Vector.between(c, a), Vector.between(c, b))
        return _angle_equality(first, second), (first, second), (
            "접선은 반지름을 90도 회전해 얻는다. 내적과 외적 쌍의 비례로 유향각을 비교한다."
        )

    return _result("A의 접선과 AB가 이루는 각은 ∠ACB와 π를 법으로 같다.", "접현각 정리", calculate)


def prove_power_of_point(circle, point, a, b):
    """Certify signed power using two intersections of one secant, or a tangent point twice."""
    def calculate():
        u, v = Vector.between(point, a), Vector.between(point, b)
        if not circle.contains(a) or not circle.contains(b) or u.cross(v):
            return None, (), "A와 B는 P를 지나는 같은 직선과 원의 교점이어야 한다."
        if a == b:
            radius = Vector.between(circle.center, a)
            if point == a or radius.dot(u):
                return None, (), "접점 하나를 쓸 때 P는 접점과 다른 접선 위의 점이어야 한다."
        value, power = u.dot(v), circle.power(point)
        return value == power, (value, power), f"유향 곱은 {value}, 중심 거리 제곱에서 반지름 제곱을 뺀 값은 {power}이다."

    return _result("유향 곱 PA·PB는 P의 방멱과 같다.", "방멱정리", calculate)


def prove_ptolemy(a, b, c, d):
    """Decide AC·BD = AB·CD + AD·BC exactly for the supplied vertex order."""
    def calculate():
        if len({a, b, c, d}) != 4:
            return None, (), "서로 다른 네 꼭짓점이 필요하다."
        x = a.distance_squared(c)*b.distance_squared(d)
        y = a.distance_squared(b)*c.distance_squared(d)
        z = a.distance_squared(d)*b.distance_squared(c)
        delta = x-y-z
        return delta >= 0 and delta*delta == 4*y*z, (x, y, z, delta), (
            f"제곱근의 합을 두 번 제곱하고 부호를 검사한다. X−Y−Z={delta}, 4YZ={4*y*z}이다."
        )

    return _result("AC·BD = AB·CD + AD·BC이다.", "프톨레마이오스 등식", calculate)
