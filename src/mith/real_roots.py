"""Certified real roots using rational Sturm sequences."""
from dataclasses import dataclass
from fractions import Fraction as F

from .serialization import Serializable
from .polynomial import Polynomial
from .reasoning import Step

ZERO = Polynomial([0])


def _division(numerator, divisor):
    if divisor == ZERO:
        raise ZeroDivisionError("zero polynomial")
    remainder = list(numerator.coefficients)
    coeffs = divisor.coefficients
    quotient = [F(0)]*max(1, len(remainder)-len(coeffs)+1)
    while len(remainder) >= len(coeffs) and any(remainder):
        shift = len(remainder)-len(coeffs)
        scale = remainder[-1]/coeffs[-1]
        quotient[shift] = scale
        for i, value in enumerate(coeffs):
            remainder[shift+i] -= scale*value
        while remainder and not remainder[-1]:
            remainder.pop()
    return Polynomial(quotient), Polynomial(remainder)


def _normalize(poly, *, positive=False):
    if poly == ZERO:
        return poly
    leading = poly.coefficients[-1]
    scale = abs(leading) if positive else leading
    result = Polynomial(c/scale for c in poly.coefficients)
    if any(max(c.numerator.bit_length(), c.denominator.bit_length()) > 8192
           for c in result.coefficients):
        raise ValueError("Sturm coefficient budget exceeded")
    return result


def _gcd(a, b):
    while b != ZERO:
        a, b = b, _normalize(_division(a, b)[1])
    return _normalize(a)


def _chain(poly):
    derivative = poly.differentiate()
    chain = [poly]
    if derivative == ZERO:
        return chain
    chain.append(_normalize(derivative, positive=True))
    while True:
        remainder = _division(chain[-2], chain[-1])[1]
        if remainder == ZERO:
            return chain
        chain.append(_normalize(Polynomial(-c for c in remainder.coefficients), positive=True))


def _variations(chain, x):
    signs = [value > 0 for p in chain if (value := p(x))]
    return sum(a != b for a, b in zip(signs, signs[1:]))


def _split(poly, low, high):
    point = (low+high)/2
    while not poly(point):
        point = (low+point)/2
    return point


def _tolerance(digits):
    if type(digits) is not int or not 1 <= digits <= 80:
        raise ValueError("digits must be between 1 and 80")
    return F(1, 10**digits)


@dataclass(frozen=True)
class RealRoot(Serializable):
    polynomial: Polynomial
    lower: F
    upper: F

    def rational_value(self):
        """Recover an exact rational with denominator at most 10,000 when found."""
        candidate = ((self.lower+self.upper)/2).limit_denominator(10_000)
        if self.lower < candidate < self.upper and not self.polynomial(candidate):
            return candidate
        return None

    def bounds(self, digits=12):
        tolerance = _tolerance(digits)
        rational = self.rational_value()
        if rational is not None:
            return rational, rational
        low, high = self.lower, self.upper
        polynomial = self.polynomial
        left_positive = polynomial(low) > 0
        while high-low > tolerance:
            point = (low+high)/2
            value = polynomial(point)
            if not value:
                return point, point
            if (value > 0) == left_positive:
                low = point
            else:
                high = point
        return low, high

    def is_root_of(self, polynomial):
        common = _gcd(self.polynomial, polynomial)
        chain = _chain(common)
        return _variations(chain, self.lower)-_variations(chain, self.upper) == 1

    def __float__(self):
        low, high = self.bounds(20)
        return float((low+high)/2)

    def __str__(self):
        rational = self.rational_value()
        if rational is not None:
            return str(rational)
        return f"({self.lower}, {self.upper}) 안의 유일한 근"


def _isolate(poly, digits):
    tolerance = _tolerance(digits)
    if poly == ZERO:
        raise ValueError("The zero polynomial has infinitely many roots")
    if len(poly.coefficients) > 33:
        raise ValueError("Sturm isolation supports degree at most 32")
    if len(poly.coefficients) == 1:
        return ()
    poly = _normalize(poly)
    square_free = _normalize(_division(poly, _gcd(poly, poly.differentiate()))[0])
    chain = _chain(square_free)
    bound = 2+max(map(abs, square_free.coefficients[:-1]))
    stack = [(-bound, bound, _variations(chain, -bound), _variations(chain, bound))]
    roots = []
    for _ in range(40_000):
        if not stack:
            return tuple(roots)
        low, high, left, right = stack.pop()
        if left == right:
            continue
        if left-right == 1 and high-low <= tolerance:
            roots.append(RealRoot(square_free, low, high))
            continue
        mid = _split(square_free, low, high)
        sign_changes = _variations(chain, mid)
        stack.extend(((mid, high, sign_changes, right), (low, mid, left, sign_changes)))
    raise ValueError("Root isolation exceeded its subdivision budget")


def real_roots(expression, *, digits=8):
    """Return one certified rational interval for each distinct real root."""
    from .api import poly
    from .analytic import Solution

    polynomial = poly(expression)
    if polynomial == ZERO:
        return Solution("infinite", (), (Step("항등식", "모든 실수가 해이다."),))
    roots = _isolate(polynomial, digits)
    steps = (Step("중복근 정리", "다항식과 도함수의 최대공약수로 중복 인수를 제거한다."),
             Step("슈투름 정리", f"유리수 끝점에서 부호 변화 수를 비교해 서로 다른 실수 근 {len(roots)}개를 분리했다."),
             Step("구간 인증", f"각 구간에는 실수 근이 정확히 하나 있고 폭은 10^(-{digits}) 이하이다."))
    return Solution("solved" if roots else "empty", roots, steps)
