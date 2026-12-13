"""Bounded rational-root factorization with exact remainders."""
from dataclasses import dataclass
from fractions import Fraction
from math import gcd, isqrt, lcm

from .serialization import Serializable
from .polynomial import Polynomial
from .reasoning import Step


@dataclass(frozen=True)
class Factorization(Serializable):
    roots: tuple[tuple[Fraction, int], ...]
    residual: Polynomial
    steps: tuple[Step, ...]
    search_complete: bool


def _divisors(n):
    small, large = [], []
    for k in range(1, isqrt(n) + 1):
        if n % k == 0:
            small.append(k)
            if k*k != n:
                large.append(n//k)
    return small + large[::-1]


def _candidates(poly):
    coeffs = poly.coefficients
    denominator = lcm(*(v.denominator for v in coeffs))
    integers = [int(v*denominator) for v in coeffs]
    content = gcd(*integers)
    constant, leading = abs(integers[0])//content, abs(integers[-1])//content
    if max(constant, leading) > 10**8:
        return None
    numerators, denominators = _divisors(constant), _divisors(leading)
    if 2*len(numerators)*len(denominators) > 20_000:
        return None
    return sorted({Fraction(sign*p, q) for p in numerators for q in denominators for sign in (-1, 1)})


def factor_polynomial(expression):
    """Extract rational linear factors and return the remaining polynomial."""
    from .api import poly

    original = poly(expression)
    remaining = original
    if original.coefficients == (0,):
        raise ValueError("The zero polynomial has no finite factorization")
    if len(original.coefficients) > 129:
        raise ValueError("Polynomial degree exceeds 128")
    roots, steps = {}, []
    complete = True
    while len(remaining.coefficients) > 1:
        coeffs = remaining.coefficients
        if not coeffs[0]:
            candidates = [Fraction(0)]
        elif len(coeffs) == 2:
            candidates = [-coeffs[0]/coeffs[1]]
        else:
            candidates = _candidates(remaining)
            if candidates is None:
                steps.append(Step("탐색 한도", "유리근 후보가 계산 한도를 넘어서 남은 인수를 보존한다."))
                complete = False
                break
            steps.append(Step("유리근 정리", f"상수항과 최고차항의 약수로 후보 {len(candidates)}개를 구한다."))
        found = next((r for r in candidates if remaining(r) == 0), None)
        if found is None:
            steps.append(Step("나머지 정리", "남은 인수에 유리근이 없다."))
            break
        multiplicity = 0
        while len(remaining.coefficients) > 1:
            quotient, remainder = remaining.divide_linear(found)
            if remainder:
                break
            remaining = quotient
            multiplicity += 1
        roots[found] = multiplicity
        steps.append(Step("조립제법", f"x={found}에서 나머지가 0이므로 (x−({found}))를 {multiplicity}번 분리한다."))
    factors = tuple(sorted(roots.items()))
    product = remaining
    for root, multiplicity in factors:
        for _ in range(multiplicity):
            product *= Polynomial([-root, 1])
    if product != original:
        raise ArithmeticError("Polynomial reconstruction failed")
    steps.append(Step("전개 검산", "분리한 인수와 남은 인수를 곱하면 원래 다항식이 된다."))
    return Factorization(factors, remaining, tuple(steps), complete)
