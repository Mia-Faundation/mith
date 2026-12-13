"""Constructibility certificates for supported exact numbers and objects."""
from dataclasses import dataclass
from fractions import Fraction
from math import gcd, lcm

from .algebraic_geometry import QuadraticNumber
from .algebraic_real import AlgebraicReal
from .analytic import Circle
from .geometry import Line, Point
from .hybrid import Radical
from .multiquadratic import MultiquadraticNumber
from .quadratic import QuadraticRoot
from .real_roots import RealRoot
from .reasoning import Step
from .serialization import Serializable
from .verification import Check, Verification


@dataclass(frozen=True)
class Constructibility(Serializable):
    status: str
    value: object
    steps: tuple[Step, ...]

    def verify(self):
        status, _ = _classify(self.value)
        return Verification((Check("constructibility", self.status == status if status != "unknown"
                                   else None, (status,)),))


def _eisenstein_prime(polynomial):
    coeffs = polynomial.coefficients
    denominator = lcm(*(c.denominator for c in coeffs))
    integers = tuple(int(c*denominator) for c in coeffs)
    content = gcd(*integers)
    if not content:
        return None
    integers = tuple(n//content for n in integers)
    for prime in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31):
        if (integers[-1] % prime and integers[0] % prime**2 != 0
                and all(n % prime == 0 for n in integers[:-1])):
            return prime
    return None


def _classify(value):
    if type(value) is int or isinstance(value, (Fraction, Point, Line)):
        return "constructible", Step("유리수 작도", "유리수 사칙연산으로 좌표나 직선의 계수를 구성한다.")
    if isinstance(value, MultiquadraticNumber):
        return "constructible", Step("제곱근의 합", "각 유리수 제곱근을 구성하고 정확한 사칙연산으로 합한다.")
    if isinstance(value, (QuadraticRoot, QuadraticNumber, Radical, Circle)):
        radicand = value.radius_squared if isinstance(value, Circle) else value.radicand
        exact_terms = (value.center, value.scale) if isinstance(value, (QuadraticRoot, QuadraticNumber)) else ()
        if (isinstance(radicand, (int, Fraction)) and radicand >= 0
                and all(isinstance(term, (int, Fraction)) for term in exact_terms)):
            return "constructible", Step("제곱근 작도", "유리수 사칙연산과 실수 제곱근으로 구성한다.")
        return "unknown", Step("지원 범위", "비음수 유리수 피제곱근이 필요하다.")
    if isinstance(value, AlgebraicReal):
        return _classify(value._root)
    if isinstance(value, RealRoot):
        if value.rational_value() is not None:
            return "constructible", Step("유리근", "인증 구간에서 정확한 유리근을 찾았다.")
        polynomial = value.polynomial
        degree = len(polynomial.coefficients)-1
        if degree > 1 and degree & (degree-1):
            prime = _eisenstein_prime(polynomial)
            if prime and value.is_root_of(polynomial):
                return "not_constructible", Step(
                    "이차 확장 차수", f"아이젠슈타인 판정 소수 {prime}으로 기약 차수 {degree}를 인증한다. "
                    "그 차수는 2의 거듭제곱이 아니다.")
    return "unknown", Step("지원 범위", "주어진 표현으로 작도 가능성이나 불가능성을 인증할 수 없다.")


def constructibility(value):
    """Certify supported constructions or a minimal-degree obstruction."""
    status, step = _classify(value)
    return Constructibility(status, value, (step,))
