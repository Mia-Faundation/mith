"""Exact plane constraints, elimination and worked solutions."""
import ast
import re
from dataclasses import dataclass
from fractions import Fraction as F
from math import isqrt

from .geometry import Line, Point, Polygon
from .geometry_results import WorkedResult
from .quadratic import QuadraticRoot
from .reasoning import Step
from .serialization import Serializable


@dataclass(frozen=True)
class Solution(WorkedResult):
    status: str
    solutions: tuple
    steps: tuple
    value: object = None


# Ordered by degree so row reduction eliminates the nonlinear terms first.
_TERMS = ("xx", "xy", "yy", "x", "y", "")


def _parse(text):
    from .expression import Expression

    if isinstance(text, Expression):
        from .transform import plane_coefficients

        return plane_coefficients(text)
    if not isinstance(text, str) or len(text) > 512 or "#" in text:
        raise ValueError("Expected a short polynomial in x and y")
    source = re.sub(r"(?<=[0-9xy)])(?=[xy(])", "*", text.strip().replace("^", "**"))
    try:
        tree = ast.parse(source, mode="eval")
    except (SyntaxError, RecursionError) as exc:
        raise ValueError("Invalid expression") from exc
    if sum(1 for _ in ast.walk(tree)) > 192:
        raise ValueError("Expression too complex")

    def combine(a, b, product=False):
        result = {} if product else a.copy()
        for k, v in b.items():
            for j, u in (a.items() if product else (("", F(1)),)):
                key = "".join(sorted(k+j))
                if len(key) > 2:
                    raise ValueError("Degree above two")
                result[key] = result.get(key, 0) + u*v
        return {k: v for k, v in result.items() if v}

    def read(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return {"": F(node.value)}
        if isinstance(node, ast.Name) and node.id in ("x", "y"):
            return {node.id: F(1)}
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            sign = -1 if isinstance(node.op, ast.USub) else 1
            return {k: sign*v for k, v in walk(node.operand).items()}
        if isinstance(node, ast.BinOp):
            a, b = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Add):
                return combine(a, b)
            if isinstance(node.op, ast.Sub):
                return combine(a, {k: -v for k, v in b.items()})
            if isinstance(node.op, ast.Mult):
                return combine(a, b, True)
            if isinstance(node.op, ast.Div) and set(b) == {""} and b[""]:
                return {k: v/b[""] for k, v in a.items()}
            if isinstance(node.op, ast.Pow) and not (set(b)-{""}):
                power = b.get("", 0)
                if power in (0, 1, 2):
                    return {"": F(1)} if not power else a if power == 1 else combine(a, a, True)
        raise ValueError("Use x, y, integers, rational constants and powers up to two")

    def walk(node):
        result = read(node)
        if any(max(v.numerator.bit_length(), v.denominator.bit_length()) > 1024
               for v in result.values()):
            raise ValueError("Coefficient limit exceeded")
        return result

    terms = walk(tree.body)
    return tuple(terms.get(k, F(0)) for k in _TERMS)


def _equation(text):
    from .core import Space
    from .relations import Constraint, Equation

    if isinstance(text, Constraint):
        if text.space != Space(("x", "y")) or not isinstance(text.relation, Equation):
            raise NotImplementedError("The plane engine requires an equality over real x and y")
        text = text.relation
    if isinstance(text, Equation):
        return _parse(text.residual)
    if not isinstance(text, str) or text.count("=") != 1:
        raise ValueError("Expected one equality")
    left, right = text.split("=")
    return tuple(a-b for a, b in zip(_parse(left), _parse(right)))


def _show(row, names=("x²", "xy", "y²", "x", "y", "")):
    pieces = []
    for v, name in zip(row, names):
        if v:
            prefix = (" - " if v < 0 else " + ") if pieces else ("-" if v < 0 else "")
            pieces.append(prefix + ("" if name and abs(v) == 1 else str(abs(v))) + name)
    return "".join(pieces) or "0"


def _reduce(rows, steps):
    basis = {}
    for number, row in enumerate(rows, 1):
        for i in sorted(basis):
            if row[i] and i < 5:
                reduced = tuple(a-row[i]*b for a, b in zip(row, basis[i]))
                removed = ", ".join(name for name, before, after in zip(("x²", "xy", "y²", "x", "y"), row, reduced)
                                    if before and not after)
                steps.append(Step("소거", f"식 {number}에서 {removed} 항을 없애면 {_show(reduced)} = 0"))
                row = reduced
        pivot = next((i for i, v in enumerate(row) if v), None)
        if pivot is not None:
            basis[pivot] = tuple(v/row[pivot] for v in row)
    return [basis[i] for i in sorted(basis)]


def _line(row):
    a, b, c = row[3:]
    return ((F(0), -c/b), (F(1), -a/b)) if b else ((-c/a, F(0)), (F(0), F(1)))


def _restrict(row, origin, direction):
    a, b, c, d, e, f = row
    x, y = origin
    u, v = direction
    return (a*u*u+b*u*v+c*v*v,
            (2*a*x+b*y+d)*u+(2*c*y+b*x+e)*v,
            a*x*x+b*x*y+c*y*y+d*x+e*y+f)


def _shift(t, offset, scale):
    if isinstance(t, QuadraticRoot):
        if not scale:
            return offset
        return QuadraticRoot(offset+scale*t.center, scale*t.scale, t.radicand)
    return offset+scale*t


def _zero(coeffs, t):
    a, b, c = coeffs
    if isinstance(t, QuadraticRoot):
        h, k, r = t.center, t.scale, t.radicand
        return a*(h*h+k*k*r)+b*h+c == 0 and (2*a*h+b)*k == 0
    return (a*t+b)*t+c == 0


def _roots(coeffs, steps):
    a, b, c = coeffs
    if not a:
        if not b:
            return () if c else None
        steps.append(Step("일차방정식", f"t = {-c/b}"))
        return (-c/b,)
    h = -b/(2*a)
    r = h*h-c/a
    steps.append(Step("완전제곱", f"({_show((1, -h), ('t', ''))})² = {r}"))
    if r < 0:
        steps.append(Step("실수 조건", "제곱은 음수가 될 수 없다."))
        return ()
    n, d = isqrt(r.numerator), isqrt(r.denominator)
    if n*n == r.numerator and d*d == r.denominator:
        return tuple(sorted({h-F(n, d), h+F(n, d)}))
    return tuple(QuadraticRoot(h, F(sign), r) for sign in (-1, 1))


def _points(rows, line, steps):
    origin, direction = _line(line)
    steps.append(Step("직선 매개화", ", ".join(
        f"{name} = {_show((v, p), ('t', ''))}" for name, p, v in zip("xy", origin, direction))))
    polys = [_restrict(row, origin, direction) for row in rows]
    active = [p for p in polys if any(p)]
    if not active:
        return Solution("infinite", (), tuple(steps))
    chosen = min(active, key=lambda p: bool(p[0]))
    steps.append(Step("대입", _show(chosen, ("t²", "t", ""))+" = 0"))
    candidates = _roots(chosen, steps)
    points = tuple(tuple(_shift(t, p, v) for p, v in zip(origin, direction))
                   for t in candidates if all(_zero(poly, t) for poly in polys))
    steps.append(Step("원식 검산", f"후보 {len(candidates)}개 중 모든 조건을 만족하는 점은 {len(points)}개"))
    return Solution("solved" if points else "empty", points, tuple(steps))


def system(*equations):
    """Intersect real plane constraints when elimination yields a line."""
    if not 1 <= len(equations) <= 24:
        raise ValueError("Expected 1 to 24 equations")
    rows = [_equation(s) for s in equations]
    steps = [Step("정리", _show(row)+" = 0") for row in rows]
    reduced = _reduce(rows, steps)
    if any(not any(r[:5]) for r in reduced):
        steps.append(Step("모순", "0이 아닌 상수가 0과 같아야 하므로 해가 없다."))
        return Solution("empty", (), tuple(steps))
    for row in reduced:
        if not any(row[:3]):
            return _points(rows, row, steps)
    if not reduced:
        return Solution("infinite", (), tuple(steps))
    if len(reduced) == 1 and reduced[0][:3] == (1, 0, 1):
        x, y, r = _circle(reduced[0])
        steps.append(Step("원", f"중심 ({x}, {y}), 반지름의 제곱 {r}"))
        if not r:
            return Solution("solved", ((x, y),), tuple(steps))
        return Solution("infinite" if r > 0 else "empty", (), tuple(steps))
    from .conics import intersect_graphs
    return intersect_graphs(rows, steps, reduced)


def _circle(row):
    a, b, c, d, e, f = row
    if not a or b or a != c:
        raise ValueError("Expected a circle")
    x, y = -d/(2*a), -e/(2*a)
    return x, y, x*x+y*y-f/a


def optimize(expression, condition, *, goal="min"):
    """Optimize a quadratic on a line, or an affine expression on a circle."""
    if goal not in ("min", "max"):
        raise ValueError("goal must be min or max")
    obj, row = _parse(expression), _equation(condition)
    steps = [Step("조건", _show(row)+" = 0")]
    if not any(row[:3]):
        if not any(row[3:5]):
            raise ValueError("A line must have a nonzero normal")
        origin, direction = _line(row)
        steps.append(Step("직선 매개화", ", ".join(
            f"{name} = {_show((v, p), ('t', ''))}" for name, p, v in zip("xy", origin, direction))))
        a, b, c = _restrict(obj, origin, direction)
        steps.append(Step("대입", "f(t) = "+_show((a, b, c), ("t²", "t", ""))))
        if not a and not b:
            return Solution("constant", (), tuple(steps), c)
        if not a or (a > 0) != (goal == "min"):
            steps.append(Step("증감", "요청한 방향으로 값이 한없이 커지거나 작아진다."))
            return Solution("unbounded", (), tuple(steps))
        t = -b/(2*a)
        value = c-b*b/(4*a)
        steps.append(Step("완전제곱", f"f(t) = {a}({_show((1, -t), ('t', ''))})² + ({value})"))
    else:
        x, y, radius2 = _circle(row)
        if radius2 < 0:
            return Solution("empty", (), tuple(steps))
        if any(obj[:3]):
            raise NotImplementedError("Use a linear objective on circles")
        u, v, w = obj[3:]
        norm2 = u*u+v*v
        if not norm2:
            return Solution("constant", (), tuple(steps), w)
        origin, direction = (x, y), (u, v)
        steps.append(Step("코시–슈바르츠 부등식",
                          f"중심 ({x}, {y})에서 ({u}, {v}) 방향 또는 반대 방향일 때 등호가 성립한다."))
        t = _roots((F(1), F(0), -radius2/norm2), steps)[0 if goal == "min" else -1]
        value = _shift(t, u*x+v*y+w, norm2)
    if not _zero(_restrict(row, origin, direction), t):
        raise ArithmeticError("Extremizer is outside the constraint")
    point = tuple(_shift(t, p, v) for p, v in zip(origin, direction))
    steps.append(Step("등호 조건", f"t = {t}에서 {'최솟값' if goal == 'min' else '최댓값'}을 얻는다."))
    return Solution("solved", (point,), tuple(steps), value)


@dataclass(frozen=True)
class Circle(Serializable):
    center: Point
    radius: F | QuadraticRoot

    def __post_init__(self):
        if isinstance(self.radius, QuadraticRoot):
            if self.radius.center or self.radius.scale <= 0 or self.radius.radicand <= 0:
                raise ValueError("Expected a positive square-root radius")
        else:
            object.__setattr__(self, "radius", F(self.radius))
        if self.radius_squared <= 0:
            raise ValueError("Expected positive radius")

    @property
    def radius_squared(self):
        if isinstance(self.radius, QuadraticRoot):
            return self.radius.scale**2*self.radius.radicand
        return self.radius**2

    def equation(self):
        rhs = str(self.radius_squared) if isinstance(self.radius, QuadraticRoot) else f"({self.radius})^2"
        return f"(x-({self.center.x}))^2+(y-({self.center.y}))^2={rhs}"

    def to_equation(self):
        from .transform import equation_of

        return equation_of(self)

    def area(self):
        from .expression import PI

        return self.radius_squared*PI

    def power(self, point):
        return self.center.distance_squared(point)-self.radius_squared

    def contains(self, point):
        return self.center.distance_squared(point) == self.radius_squared

    def tangent_at(self, point):
        if not self.contains(point):
            raise ValueError("The point must lie on the circle")
        a, b = point.x-self.center.x, point.y-self.center.y
        return Line(a, b, a*point.x+b*point.y)

    def to_projective(self):
        """Embed this conic in the projective plane."""
        from .projective import ProjectiveConic

        return ProjectiveConic.from_equation(self.to_equation())

    def intersect(self, other):
        return intersect(self, other)

    def optimize(self, expression, *, goal="max", max_strategies=2):
        from .inference import solve_optimum

        return solve_optimum(expression, self, goal=goal, max_strategies=max_strategies)

    def contacts(self, point):
        """Points where tangents from point touch the circle."""
        x, y = self.center.x, self.center.y
        u, v = point.x-x, point.y-y
        step = Step("접선과 반지름의 수직 관계", "접점 T와 중심 O에 대해 OT·OP = OT·OT = r²")
        if not (u or v):
            return Solution("empty", (), (step, Step("중심", "중심에서 그을 수 있는 접선은 없다.")))
        result = intersect(self, Line(u, v, self.radius_squared+u*x+v*y))
        return Solution(result.status, result.solutions, (step, *result.steps))


def intersect(*objects):
    from .ellipse import Ellipse
    from .relations import Equation

    from .segments import Segment, intersect_segments

    if len(objects) == 2 and all(isinstance(obj, Polygon) for obj in objects):
        from .polygon_intersection import intersect_convex_polygons

        return intersect_convex_polygons(*objects)

    if any(isinstance(obj, Segment) for obj in objects):
        if len(objects) == 2 and all(isinstance(obj, Segment) for obj in objects):
            return intersect_segments(*objects)
        if len(objects) == 2:
            from .segment_circle import intersect_segment_circle

            a, b = objects
            if isinstance(a, Segment) and isinstance(b, Circle):
                return intersect_segment_circle(a, b)
            if isinstance(a, Circle) and isinstance(b, Segment):
                return intersect_segment_circle(b, a)
        raise NotImplementedError("Segment intersections support another Segment or a Circle")

    def equation(obj):
        if isinstance(obj, (Circle, Locus)):
            return obj.equation()
        if isinstance(obj, Ellipse):
            return obj.to_equation()
        if isinstance(obj, (str, Equation)):
            return obj
        if isinstance(obj, Line):
            return f"({obj.a})*x+({obj.b})*y={obj.c}"
        raise TypeError("Expected Line or Circle")
    result = system(*(equation(obj) for obj in objects))
    if len(objects) != 2:
        return result
    try:
        geometry_objects = tuple(obj.geometry() if isinstance(obj, Equation) else obj for obj in objects)
    except (ValueError, NotImplementedError):
        return result
    if all(isinstance(obj, (Line, Circle)) for obj in geometry_objects):
        from .intersections import intersection_result

        return intersection_result(result, *geometry_objects)
    return result


def explain(*equations):
    """Solve one equation in x or a plane system with a step trace."""
    if len(equations) != 1 or not isinstance(equations[0], str) or "y" in equations[0]:
        return system(*equations)
    from .api import solve, verify
    text = equations[0]
    if any(sign in text for sign in "<>≤≥≠") or "!=" in text:
        from .inequality import inequality
        return inequality(text)
    if "|" in text:
        answers = solve(text)
        steps = [Step("절댓값", "절댓값 안의 식이 우변 또는 그 반대 부호인 경우를 나눈다.")]
    else:
        from .api import poly
        from .polynomial import Polynomial

        if text.count("=") != 1:
            raise ValueError("Expected one equality")
        left, right = text.split("=")
        polynomial = poly(left) + Polynomial([-1])*poly(right)
        coeffs = polynomial.coefficients
        names = tuple("x^"+str(i) if i > 1 else "x" if i else ""
                      for i in reversed(range(len(coeffs))))
        steps = [Step("이항", _show(tuple(reversed(coeffs)), names)+" = 0")]
        partial = False
        if len(coeffs) > 3:
            from .factoring import factor_polynomial
            factorization = factor_polynomial(polynomial)
            steps.extend(factorization.steps)
            answers = [root for root, _ in factorization.roots]
            reduced = factorization.residual.coefficients
            if len(reduced) <= 3:
                steps.append(Step("영인수 법칙", "분리한 인수 또는 남은 인수가 0이어야 한다."))
                residual_roots = _roots(tuple(reversed(reduced+(F(0),)*(3-len(reduced)))), steps)
                for root in residual_roots:
                    if root in answers:
                        continue
                    idx = sum(_less_than(value, root) for value in answers)
                    answers.insert(idx, root)
            else:
                partial = True
                steps.append(Step("남은 인수", f"{len(reduced)-1}차 인수는 유리근 분리 후에도 남는다."))
            answers = tuple(answers)
        else:
            answers = _roots(tuple(reversed(coeffs+(F(0),)*(3-len(coeffs)))), steps)
            if answers is None:
                return Solution("infinite", (), tuple(steps))
        if partial:
            from .real_roots import real_roots
            if len(coeffs) <= 33:
                certified = real_roots(polynomial)
                return Solution(certified.status, certified.solutions, tuple(steps)+certified.steps)
            if not all(verify(text, x) for x in answers):
                raise ArithmeticError("Root verification failed")
            steps.append(Step("원식 검산", f"확인한 실수 해 {len(answers)}개"))
            return Solution("partial", answers, tuple(steps), factorization.residual)
    if not all(verify(text, x) for x in answers):
        raise ArithmeticError("Root verification failed")
    steps.append(Step("원식 검산", f"실수 해 {len(answers)}개"))
    return Solution("solved" if answers else "empty", answers, tuple(steps))


def _less_than(value, root):
    # At most one residual quadratic contributes irrational roots.
    if isinstance(value, QuadraticRoot):
        return True
    if not isinstance(root, QuadraticRoot):
        return value < root
    delta = value-root.center
    square = root.scale**2*root.radicand
    if root.scale > 0:
        return delta <= 0 or delta**2 < square
    return delta < 0 and delta**2 > square


def distance_ratio(a, b, ratio=1):
    """The locus PA = ratio * PB as a perpendicular bisector or Apollonius circle."""
    k = F(ratio)
    if k <= 0 or a == b:
        raise ValueError("Need distinct points and a positive distance ratio")
    if k == 1:
        return Line(b.x-a.x, b.y-a.y, (b.x**2+b.y**2-a.x**2-a.y**2)/2)
    d = 1-k*k
    center = Point((a.x-k*k*b.x)/d, (a.y-k*k*b.y)/d)
    return Locus(center, k*k*a.distance_squared(b)/(d*d))


@dataclass(frozen=True)
class Locus(Serializable):
    """Circle represented by its squared radius, even when the radius is irrational."""
    center: Point
    radius_squared: F

    def __post_init__(self):
        object.__setattr__(self, "radius_squared", F(self.radius_squared))
        if self.radius_squared < 0:
            raise ValueError("Negative squared radius")

    def equation(self):
        return f"(x-({self.center.x}))^2+(y-({self.center.y}))^2={self.radius_squared}"


def shortest_path(a, b, line):
    """Minimize AP + PB for P on a full line, with exact length."""
    from .geometry import intersect_lines
    from .hybrid import sqrt

    def side(p):
        return line.a*p.x + line.b*p.y - line.c

    u, v = side(a), side(b)
    if not u and not v:
        if a == b:
            return Solution("solved", ((a.x, a.y),), (Step("일치", "두 점이 같은 위치이다."),), F(0))
        return Solution("segment", ((a.x, a.y), (b.x, b.y)),
                        (Step("삼각부등식", "선분 AB 위의 모든 점에서 등호가 성립한다."),),
                        sqrt(a.distance_squared(b)).exact)
    steps = []
    start = a
    if u*v > 0:
        scale = 2*u/(line.a**2+line.b**2)
        start = Point(a.x-scale*line.a, a.y-scale*line.b)
        steps.append(Step("대칭이동", f"A를 직선에 대칭시킨 A′=({start.x}, {start.y})에 대해 AP=A′P"))
    steps.append(Step("삼각부등식", "두 끝점을 잇는 선분이 주어진 직선과 만나는 곳에서 길이의 합이 최소이다."))
    crossing = intersect_lines(Line.through(start, b), line)
    p, = crossing.solutions
    if p.distance_squared(start) != p.distance_squared(a):
        raise ArithmeticError("Reflection verification failed")
    steps.append(Step("교점", f"P = ({p.x}, {p.y})"))
    return Solution("solved", ((p.x, p.y),), tuple(steps), sqrt(start.distance_squared(b)).exact)
