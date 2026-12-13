"""Worked polynomial calculus with exact real algebraic certificates."""
from dataclasses import dataclass
from fractions import Fraction as F

from .serialization import Serializable
from .conics import AlgebraicCoordinate
from .inequality import Interval
from .polynomial import Polynomial
from .real_roots import ZERO, _division, _gcd, _isolate
from .reasoning import Step


@dataclass(frozen=True)
class FunctionAnalysis(Serializable):
    derivative: Polynomial
    second_derivative: Polynomial
    increasing: tuple[Interval, ...]
    decreasing: tuple[Interval, ...]
    stationary: tuple[tuple[object, str], ...]
    inflections: tuple
    steps: tuple[Step, ...]


def _sign_chart(poly):
    roots = _isolate(poly, 8) if poly != ZERO else ()
    samples = [roots[0].lower-1] if roots else [F(0)]
    if roots:
        samples.extend((left.upper+right.lower)/2 for left, right in zip(roots, roots[1:]))
        samples.append(roots[-1].upper+1)
    values = [poly(x) for x in samples]
    signs = [(v > 0)-(v < 0) for v in values]
    return roots, signs


def _sign_intervals(roots, signs, desired):
    result = []
    start = None
    for i, sign in enumerate((*signs, 0)):
        if sign == desired and start is None:
            start = i
        elif sign != desired and start is not None:
            result.append(Interval(roots[start-1] if start else None,
                                   roots[i-1] if i <= len(roots) else None))
            start = None
    return tuple(result)


def analyze_function(expression):
    """Find strict monotonicity, stationary points and inflections on R."""
    from .api import poly

    f = poly(expression)
    first = f.differentiate()
    second = first.differentiate()
    critical, signs = _sign_chart(first)
    bends, curvature = _sign_chart(second)
    stationary = []
    for x, before, after in zip(critical, signs, signs[1:]):
        kind = "stationary"
        if before != after:
            kind = "maximum" if before > 0 else "minimum"
        stationary.append((x, kind))
    inflections = tuple(x for x, before, after in zip(bends, curvature, curvature[1:])
                        if before != after)
    show = {-1: "-", 0: "0", 1: "+"}
    steps = (Step("일차 도함수", "왼쪽부터 구간별 부호는 "+", ".join(show[s] for s in signs)),
             Step("극값 판정", "부호가 +에서 −로 바뀌면 극대, −에서 +로 바뀌면 극소이다."),
             Step("이차 도함수", "왼쪽부터 구간별 부호는 "+", ".join(show[s] for s in curvature)),
             Step("변곡점", "이차 도함수의 부호가 바뀌는 점만 변곡점으로 기록한다."))
    return FunctionAnalysis(first, second, _sign_intervals(critical, signs, 1),
                            _sign_intervals(critical, signs, -1), tuple(stationary), inflections, steps)


def _side(root, rational):
    """Sign of rational minus the single root in its isolating interval."""
    if rational <= root.lower:
        return -1
    if rational >= root.upper:
        return 1
    value = root.polynomial(rational)
    if not value:
        return 0
    return -1 if (value > 0) == (root.polynomial(root.lower) > 0) else 1


def _resultant(a, b):
    factor = F(1)
    while b != ZERO:
        m, n = len(a.coefficients)-1, len(b.coefficients)-1
        leading = b.coefficients[-1]
        if n == 0:
            return factor*leading**m
        remainder = _division(a, b)[1]
        if remainder == ZERO:
            return F(0)
        degree = len(remainder.coefficients)-1
        factor *= (-1 if (m*n)%2 else 1)*leading**(m-degree)
        a, b = b, remainder
    return F(0)


def _interpolate_integer_samples(samples):
    """Interpolate values sampled at consecutive nonnegative integers."""
    result, basis = ZERO, Polynomial([1])
    for i, value in enumerate(samples):
        correction = (value-result(i))/basis(i)
        result += Polynomial([correction])*basis
        basis *= Polynomial([-i, 1])
    return result


def _critical_values(f, derivative):
    # Res_x(f'(x), f(x)-t) has degree at most degree(f').
    return _interpolate_integer_samples(
        _resultant(derivative, f+Polynomial([-i]))
        for i in range(len(derivative.coefficients))
    )


def _value_index(value, candidates):
    if isinstance(value, F):
        return next(i for i, root in enumerate(candidates) if _side(root, value) == 0)
    for digits in (12, 24, 48, 80):
        low, high = value.bounds(digits)
        for i, root in enumerate(candidates):
            if root.lower < low and high < root.upper:
                return i
    raise ValueError("Critical values exceeded the interval refinement budget")


@dataclass(frozen=True)
class Extrema(Serializable):
    minimum: object
    maximum: object
    minimizers: tuple
    maximizers: tuple
    steps: tuple[Step, ...]
    all_points: bool = False


def extrema(expression, lower, upper):
    """Certify global extrema on a closed rational interval, including ties."""
    from .api import poly

    f = poly(expression)
    lower, upper = F(lower), F(upper)
    if lower > upper:
        raise ValueError("Expected lower <= upper")
    if len(f.coefficients) > 13:
        raise ValueError("Closed interval extrema supports degree at most 12")
    if f.differentiate() == ZERO or lower == upper:
        return Extrema(f(lower), f(lower), (lower,), (lower,),
                       (Step("값 확정", "구간이 한 점이거나 함수값이 일정하다."),), True)

    derivative = f.differentiate()
    points = [lower]
    points.extend(r for r in _isolate(derivative, 8)
                  if _side(r, lower) < 0 and _side(r, upper) > 0)
    points.append(upper)
    values = [f(p) if isinstance(p, F) else AlgebraicCoordinate(p, f) for p in points]
    steps = [Step("극값 후보", f"구간의 양 끝과 내부에서 도함수가 0인 점을 합쳐 {len(points)}개이다.")]
    if len(points) == 2:
        keys = values
        output = values
    else:
        endpoint_values = Polynomial([-values[0], 1])*Polynomial([-values[-1], 1])
        value_poly = _critical_values(f, derivative)*endpoint_values
        ordered = _isolate(value_poly, 8)
        keys = [_value_index(v, ordered) for v in values]
        # Return rational values when the exact endpoint or rational candidate is known.
        known = {k: v for k, v in zip(keys, values) if isinstance(v, F)}
        for key, value in zip(keys, values):
            if key in known or isinstance(value, F):
                continue
            candidate = ordered[key].rational_value()
            if candidate is not None:
                known[key] = candidate
        output = [known.get(key, ordered[key]) for key in keys]
        steps.append(Step("결과식", "도함수와 f(x)−t에서 x를 소거해 극값 후보 t의 순서와 같은 값을 인증한다."))
    min_key, max_key = min(keys), max(keys)
    steps.append(Step("최댓값과 최솟값", "후보값을 비교하고 같은 값을 만드는 후보를 모두 모은다."))
    return Extrema(output[keys.index(min_key)], output[keys.index(max_key)],
                   tuple(p for p, k in zip(points, keys) if k == min_key),
                   tuple(p for p, k in zip(points, keys) if k == max_key), tuple(steps))



@dataclass(frozen=True)
class Area(Serializable):
    constant: F
    terms: tuple[tuple[int, AlgebraicCoordinate], ...]
    crossings: tuple
    steps: tuple[Step, ...]

    def bounds(self, digits=12):
        low = high = self.constant
        for coefficient, term in self.terms:
            a, b = term.bounds(digits)
            low += min(a*coefficient, b*coefficient)
            high += max(a*coefficient, b*coefficient)
        return max(F(0), low), high

    def __float__(self):
        low, high = self.bounds(20)
        return float((low+high)/2)


def area_between(first, second, lower, upper):
    """Exact area between polynomial graphs on a rational interval."""
    from .api import poly

    lower, upper = F(lower), F(upper)
    if lower > upper:
        raise ValueError("Expected lower <= upper")
    difference = poly(first)+Polynomial(-c for c in poly(second).coefficients)
    if difference == ZERO or lower == upper:
        return Area(F(0), (), (), (Step("넓이", "두 그래프가 같거나 구간의 길이가 0이다."),))
    roots, signs = _sign_chart(difference)
    first_segment = sum(_side(r, lower) >= 0 for r in roots)
    inner = tuple(r for r in roots if _side(r, lower) < 0 and _side(r, upper) > 0)
    local_signs = signs[first_segment:first_segment+len(inner)+1]
    integral = difference.integrate()
    constant = local_signs[-1]*integral(upper)-local_signs[0]*integral(lower)
    terms = []
    for root, before, after in zip(inner, local_signs, local_signs[1:]):
        if before == after:
            continue
        coefficient = before-after
        candidate = root.rational_value()
        if candidate is not None:
            constant += coefficient*integral(candidate)
        else:
            terms.append((coefficient, AlgebraicCoordinate(root, integral)))
    steps = (Step("교점 분리", f"구간 내부에서 두 식의 차가 0인 점은 {len(inner)}개이다."),
             Step("위아래 판정", "각 구간에서 두 함수의 차의 부호를 확인한다."),
             Step("정적분", "위쪽 함수에서 아래쪽 함수를 뺀 뒤 구간별 적분을 더한다."))
    return Area(constant, tuple(terms), inner, steps)
