"""Independent certificates for supported equation and optimization results."""
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction

from .serialization import Serializable


class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Check(Serializable):
    kind: str
    passed: bool | None
    evidence: tuple = ()


@dataclass(frozen=True)
class Verification(Serializable):
    checks: tuple[Check, ...]

    status: VerificationStatus = field(init=False)

    def __post_init__(self):
        results = tuple(check.passed for check in self.checks)
        if False in results:
            status = VerificationStatus.FAILED
        elif not results or all(result is None for result in results):
            status = VerificationStatus.UNKNOWN
        else:
            status = VerificationStatus.PARTIAL if None in results else VerificationStatus.VERIFIED
        object.__setattr__(self, "status", status)

    def __bool__(self):
        return self.status == VerificationStatus.VERIFIED


def verify_real_set(solution, polynomial, digits):
    """Count roots independently of solver subdivision and check witnesses."""
    from .real_roots import RealRoot, ZERO, _chain, _tolerance, _variations

    domain = solution.space.field == "real" and len(solution.space.variables) == 1
    if polynomial == ZERO:
        return Verification((Check("domain", domain), Check("completeness", solution.elements is None)))
    chain = _chain(polynomial)
    bound = 2+max((abs(c/polynomial.coefficients[-1]) for c in polynomial.coefficients[:-1]), default=0)
    expected = _variations(chain, -bound)-_variations(chain, bound)
    if solution.elements is None:
        return Verification((Check("domain", domain), Check("completeness", False, (expected,))))
    previous = None
    valid = True
    precision = True
    for root in solution.elements:
        if not isinstance(root, RealRoot) or not root.lower < root.upper:
            valid = False
            break
        valid = (valid and (previous is None or previous <= root.lower)
                 and polynomial(root.lower) != 0 and polynomial(root.upper) != 0
                 and _variations(chain, root.lower)-_variations(chain, root.upper) == 1
                 and root.is_root_of(root.polynomial) and root.is_root_of(polynomial))
        precision = precision and root.upper-root.lower <= _tolerance(digits)
        previous = root.upper
    return Verification((Check("domain", domain), Check("soundness", valid),
                         Check("completeness", valid and len(solution.elements) == expected, (expected,)),
                         Check("enclosure_width", precision, (digits,))))


def quadratic_parts(value):
    """Return rational center, sign of the radical term, and its square."""
    from .hybrid import sqrt
    from .quadratic import QuadraticRoot

    if isinstance(value, QuadraticRoot):
        q = value.scale**2*value.radicand
        sign = (value.scale > 0)-(value.scale < 0)
        if isinstance(root := sqrt(q).exact, Fraction):
            return value.center+sign*root, 0, Fraction(0)
        return value.center, sign, q
    return Fraction(value), 0, Fraction(0)


def _affine(parts, offset, scale):
    center, sign, square = parts
    direction = (scale > 0)-(scale < 0)
    return offset+scale*center, direction*sign, scale**2*square


def verify_circle_optimum(circle, objective, goal, answer, points):
    """Check the sharp global bound and exact equality conditions."""
    u, v, w = objective
    x, y, radius2 = circle.center.x, circle.center.y, circle.radius_squared
    baseline = u*x+v*y+w
    norm2 = u*u+v*v
    direction = {"max": 1, "min": -1}.get(goal)
    if direction is None:
        return Verification((Check("goal", False),))
    if not norm2:
        return Verification((Check("completeness", not points),
                             Check("global_bound", quadratic_parts(answer) == (baseline, 0, 0))))
    deviation = _affine(quadratic_parts(answer), -baseline, 1)
    center, sign, square = deviation
    limit2 = radius2*norm2
    bound = (center*center == limit2 and direction*center > 0 if not sign
             else center == 0 and sign == direction and square == limit2)
    expected = (_affine(deviation, x, u/norm2), _affine(deviation, y, v/norm2))
    feasible = (len(points) == 1 and len(points[0]) == 2
                and tuple(map(quadratic_parts, points[0])) == expected and bound)
    return Verification((Check("domain", feasible),
                         Check("soundness", feasible and bound),
                         Check("completeness", feasible, ("unique equality point",)),
                         Check("global_bound", bound, (baseline, limit2, direction))))


def verify_affine_system(result, original):
    """Replay reversible row operations, then check RREF and the affine basis."""
    n = len(result.variables)
    rows = list(original)
    if len(result.steps) > 2*len(rows)+len(rows)**2:
        return Verification((Check("row_operation_budget", False),))
    for step in result.steps:
        i, j, factor = step.target, step.source, step.factor
        if not (0 <= i < len(rows) and 0 <= j < len(rows) and isinstance(factor, Fraction)):
            return Verification((Check("row_operation", False),))
        if step.rule == "swap" and i != j:
            rows[i], rows[j] = rows[j], rows[i]
        elif step.rule == "scale" and i == j and factor:
            rows[i] = tuple(factor*x for x in rows[i])
        elif step.rule == "add" and i != j:
            rows[i] = tuple(x+factor*y for x, y in zip(rows[i], rows[j]))
        else:
            return Verification((Check("row_operation", False),))
    if tuple(rows) != result.reduced_rows:
        return Verification((Check("row_equivalence", False),))
    rank = _rref_pivots(rows, n+1)
    if rank is None:
        return Verification((Check("rref", False),))
    answer = result.answer
    if n in rank:
        complete = (result.status == "empty" and answer.particular is None
                    and not answer.directions and not answer.free_variables)
        sound = complete
    else:
        free = tuple(i for i in range(n) if i not in rank)
        solution = answer.particular
        sound = (solution is not None and len(solution) == n
                 and _matches(original, solution, homogeneous=False)
                 and all(len(d) == n and _matches(original, d, homogeneous=True)
                         for d in answer.directions))
        complete = (sound and result.status == ("infinite" if free else "solved")
                    and answer.free_variables == tuple(result.variables[i] for i in free)
                    and len(answer.directions) == len(free)
                    and all(tuple(direction[j] for j in free) == tuple(int(i == j) for j in free)
                            for i, direction in zip(free, answer.directions)))
    return Verification((Check("row_equivalence", True), Check("soundness", sound),
                         Check("completeness", complete, (rank,))))


def _rref_pivots(rows, width):
    pivots = []
    previous = -1
    for index, row in enumerate(rows):
        pivot = next((i for i, value in enumerate(row) if value), width)
        if pivot == width:
            previous = width
            continue
        if (pivot <= previous or row[pivot] != 1
                or any(other[pivot] for i, other in enumerate(rows) if i != index)):
            return None
        previous = pivot
        pivots.append(pivot)
    return tuple(pivots)


def _matches(rows, values, *, homogeneous):
    return (all(type(value) is int or isinstance(value, Fraction) for value in values)
            and all(sum(a*b for a, b in zip(row[:-1], values)) == (0 if homogeneous else row[-1])
                    for row in rows))

def verify_segment_intersection(result, first, second):
    """Independently use interval parameters to certify the full intersection."""
    from .geometry import Point, Vector

    a, b, c, d = first.start, first.end, second.start, second.end
    u, v = Vector.between(a, b), Vector.between(c, d)
    offset = Vector.between(a, c)
    cross = u.cross(v)
    u2, v2 = u.dot(u), v.dot(v)

    def at(t):
        return Point(a.x+t*u.x, a.y+t*u.y)

    def within(origin, direction, norm2, point):
        if not norm2:
            return origin == point
        w = Vector.between(origin, point)
        return not w.cross(direction) and 0 <= w.dot(direction) <= norm2

    points, relation = (), "disjoint"
    if not u2:
        if within(c, v, v2, a):
            points, relation = (a,), "touching"
    elif cross:
        t, s = offset.cross(v)/cross, offset.cross(u)/cross
        if 0 <= t <= 1 and 0 <= s <= 1:
            points = (at(t),)
            relation = "crossing" if 0 < t < 1 and 0 < s < 1 else "touching"
    elif not offset.cross(u):
        start, end = sorted((offset.dot(u)/u2, Vector.between(a, d).dot(u)/u2))
        lo, hi = max(0, start), min(1, end)
        if lo == hi:
            points, relation = (at(lo),), "touching"
        elif lo < hi:
            points = tuple(sorted((at(lo), at(hi)), key=lambda point: (point.x, point.y)))
            relation = "overlapping"
    return Verification((Check("relation", result.relation == relation, (relation,)),
                         Check("completeness", result.points == points, points),
                         Check("status", result.status == ("solved" if points else "empty"))))

def verify_polygon_location(result):
    """Check a ray-crossing result independently using signed orientations."""
    from .geometry import Vector

    point = result.point
    winding = crossings = 0
    for edge in result.polygon.edges:
        a, b = edge.start, edge.end
        p, q = Vector.between(a, point), Vector.between(b, point)
        signed = p.cross(q)
        if not signed and p.dot(q) <= 0:
            return Verification((Check("boundary", result.status == "boundary"),
                                 Check("crossings", result.crossings is None)))
        if a.y <= point.y < b.y and signed > 0:
            winding += 1
            crossings += 1
        elif b.y <= point.y < a.y and signed < 0:
            winding -= 1
            crossings += 1
    location = "interior" if winding % 2 else "exterior"
    return Verification((Check("location", result.status == location, (winding,)),
                         Check("crossings", result.crossings == crossings, (crossings,))))

def _quadratic_sign(parts):
    center, sign, square = parts
    center_sign = (center > 0)-(center < 0)
    if not sign:
        return center_sign
    if not center or sign == center_sign:
        return sign
    return sign*((square > center*center)-(square < center*center))


def parameter_in_unit_interval(value):
    parts = quadratic_parts(value)
    return _quadratic_sign(parts) >= 0 and _quadratic_sign(_affine(parts, -1, 1)) <= 0


def verify_segment_circle(result, segment, circle):
    """Count roots on monotone pieces and verify exact coordinate witnesses."""
    from .analytic import _zero
    from .geometry import Vector

    if segment is None or circle is None:
        return Verification((Check("inputs", False),))
    start = segment.start
    v = Vector.between(start, segment.end)
    r = Vector.between(circle.center, start)
    a, b, c = v.dot(v), 2*r.dot(v), r.dot(r)-circle.radius_squared
    expected = 0
    if a:
        vertex = -b/(2*a)
        breaks = (0, vertex, 1) if 0 < vertex < 1 else (0, 1)
        values = tuple((a*t+b)*t+c for t in breaks)
        expected = values.count(0)+sum(u*w < 0 for u, w in zip(values, values[1:]))
    elif not c:
        expected = 1

    parameters = result.parameters
    sound = len(parameters) == len(result.points)
    for t, point in zip(parameters, result.points):
        param = quadratic_parts(t)
        sound = (sound and len(point) == 2 and parameter_in_unit_interval(t)
                 and (_zero((a, b, c), t) if a else param == (0, 0, 0) and not c)
                 and tuple(map(quadratic_parts, point)) ==
                 (_affine(param, start.x, v.x), _affine(param, start.y, v.y)))
    count = len({quadratic_parts(t) for t in parameters})
    relation = ("secant" if expected == 2 else "disjoint" if not expected
                else "tangent" if a and b*b == 4*a*c else "one_point")
    return Verification((Check("soundness", sound),
                         Check("completeness", sound and count == len(parameters) == expected, (expected,)),
                         Check("relation", result.relation == relation),
                         Check("status", result.status == ("solved" if expected else "empty"))))

def verify_convex_intersection(result, first, second):
    """Enumerate contained vertices and exact boundary intersections."""
    from .polygon_intersection import _canonical_vertices
    from .segments import intersect_segments

    candidates = {p for p in first.vertices if second.contains(p)}
    candidates.update(p for p in second.vertices if first.contains(p))
    for a in first.edges:
        for b in second.edges:
            candidates.update(intersect_segments(a, b).points)
    expected = _canonical_vertices(candidates)
    count = len(expected)
    relation = "polygon" if count >= 3 else ("disjoint", "point", "segment")[count]
    return Verification((Check("domain", all(first.contains(p) and second.contains(p)
                                             for p in result.vertices)),
                         Check("completeness", result.vertices == expected, (count,)),
                         Check("relation", result.relation == relation),
                         Check("status", result.status == ("solved" if count else "empty"))))

def verify_plane_axiom(instance):
    """Check an axiom instance in the rational Cartesian model."""
    from .geometry import Line, Point, Vector
    from .plane_axioms import PlaneAxiom

    axiom, inputs, witness = instance.axiom, instance.inputs, instance.answer

    def checks(hypotheses, answer):
        return Verification((Check("hypotheses", hypotheses),
                             Check("witness", hypotheses and answer)))

    if axiom in (PlaneAxiom.LINE_THROUGH_POINTS, PlaneAxiom.SEGMENT_EXTENSION):
        if len(inputs) != 2 or any(not isinstance(p, Point) for p in inputs):
            return checks(False, False)
        a, b = inputs
        if axiom == PlaneAxiom.LINE_THROUGH_POINTS:
            return checks(a != b, isinstance(witness, Line)
                          and witness.contains(a) and witness.contains(b))
        if not isinstance(witness, Point):
            return checks(a != b, False)
        u, v = Vector.between(b, a), Vector.between(b, witness)
        return checks(a != b, u.cross(v) == 0 and u.dot(v) < 0)

    if axiom == PlaneAxiom.POINTS_ON_LINE:
        if len(inputs) != 1 or not isinstance(inputs[0], Line):
            return checks(False, False)
        valid = (isinstance(witness, tuple) and len(witness) == 2
                 and all(isinstance(p, Point) and inputs[0].contains(p) for p in witness)
                 and witness[0] != witness[1])
        return checks(True, valid)

    if axiom == PlaneAxiom.NONCOLLINEAR_FRAME:
        valid = (isinstance(witness, tuple) and len(witness) == 3
                 and all(isinstance(p, Point) for p in witness)
                 and Vector.between(witness[0], witness[1]).cross(
                     Vector.between(witness[0], witness[2])) != 0)
        return checks(not inputs, valid)

    if axiom == PlaneAxiom.PLAYFAIR:
        if (len(inputs) != 2 or not isinstance(inputs[0], Line)
                or not isinstance(inputs[1], Point)):
            return checks(False, False)
        line, point = inputs
        valid = (isinstance(witness, Line) and witness.contains(point)
                 and witness.a*line.b == witness.b*line.a)
        return checks(not line.contains(point), valid)

    return Verification((Check("supported_axiom", False),))

def verify_projective_conic_intersection(result):
    """Verify point incidence and count intersections using the dual form."""
    from .projective import ProjectivePoint, _apply_coordinates, _cross, _dot, _inverse

    matrix = result.conic.matrix
    line = result.line.coordinates
    determinant = _dot(matrix.rows[0], _cross(*matrix.rows[1:]))
    dual_value = _dot(line, _apply_coordinates(_inverse(matrix), line))
    discriminant_sign = -determinant*dual_value
    expected = 0 if discriminant_sign < 0 else 1 if not discriminant_sign else 2
    sound = all(isinstance(point, ProjectivePoint) and result.line.contains(point)
                and result.conic.contains(point) for point in result.points)
    complete = sound and len(result.points) == len(set(result.points)) == expected
    relation = ("disjoint", "tangent", "secant")[expected]
    return Verification((Check("incidence", sound),
                         Check("completeness", complete, (expected,)),
                         Check("dual_classification", result.relation == relation
                               and result.status == ("solved" if expected else "empty"))))
