"""Checkable natural arithmetic and exact certificates for polynomial calculus."""
from dataclasses import dataclass
from fractions import Fraction
from math import comb

from .expression import Expression, Symbol, _variable_name, as_expression
from .polynomial import Polynomial
from .reasoning import Step
from .serialization import Serializable, encode
from .verification import Check, Verification

_MAX_SUCCESSOR_STEPS = 256
_MAX_DEGREE = 24


class FoundationsResult(Serializable):
    __slots__ = ()

    def to_dict(self):
        return {**encode(self), "verification": self.verify().to_dict()}


@dataclass(frozen=True)
class AdditionState(Serializable):
    remaining: int
    outer_successors: int


@dataclass(frozen=True)
class NaturalAddition(FoundationsResult):
    left: int
    right: int
    answer: int
    steps: tuple[AdditionState, ...]

    def verify(self):
        if (type(self.left) is not int or type(self.right) is not int
                or self.left < 0 or not 0 <= self.right <= _MAX_SUCCESSOR_STEPS):
            return Verification((Check("natural_inputs", False),))
        if (len(self.steps) != self.right+1
                or self.steps[0] != AdditionState(self.right, 0)
                or any(not isinstance(step, AdditionState)
                       or type(step.remaining) is not int or type(step.outer_successors) is not int
                       for step in self.steps)):
            return Verification((Check("recursive_addition", False),))
        valid = all(a.remaining > 0 and b.remaining == a.remaining-1
                    and b.outer_successors == a.outer_successors+1
                    for a, b in zip(self.steps, self.steps[1:]))
        last = self.steps[-1]
        answer_ok = (type(self.answer) is int and last.remaining == 0
                     and self.answer == self.left+last.outer_successors)
        return Verification((Check("successor_recursion", valid),
                             Check("zero_rule_and_answer", answer_ok)))


def prove_natural_addition(left, right):
    """Replay a+0=a and a+S(b)=S(a+b) on explicit natural numerals."""
    if type(left) is not int or type(right) is not int or left < 0 or right < 0:
        raise ValueError("Expected two natural numbers")
    if right > _MAX_SUCCESSOR_STEPS:
        raise ValueError("The successor trace is limited to 256 expansions")
    steps = tuple(AdditionState(right-i, i) for i in range(right+1))
    return NaturalAddition(left, right, left+steps[-1].outer_successors, steps)


def _polynomial(value, variable):
    if isinstance(value, Polynomial):
        poly = value
    elif isinstance(value, Expression) or variable != "x":
        poly = as_expression(value).polynomial(variable, degree=_MAX_DEGREE)
    else:
        if not (isinstance(value, (str, Fraction)) or type(value) is int):
            raise TypeError("Expected a polynomial, symbolic expression or exact scalar")
        from .api import poly as parse

        poly = parse(value)
    if len(poly.coefficients)-1 > _MAX_DEGREE:
        raise ValueError("Polynomial certificates support degree at most 24")
    return poly


def _rational(value):
    exact = as_expression(value)
    if exact.operator != "rational":
        raise ValueError("Expected an exact rational scalar")
    return exact.operands[0]


@dataclass(frozen=True)
class PolynomialLimit(FoundationsResult):
    coefficients: tuple
    variable: str
    point: Fraction
    answer: Fraction
    steps: tuple[Step, ...]

    def verify(self):
        if not isinstance(self.point, Fraction) or not isinstance(self.answer, Fraction):
            return Verification((Check("rational_limit_certificate", False),))
        polynomial = Polynomial(self.coefficients)
        bounded = len(polynomial.coefficients)-1 <= _MAX_DEGREE
        return Verification((Check("polynomial_domain", bounded),
                             Check("continuous_polynomial_value", self.answer == polynomial(self.point))))


def prove_polynomial_limit(expression, point, *, variable="x"):
    name = _variable_name(variable)
    poly, point = _polynomial(expression, name), _rational(point)
    return PolynomialLimit(poly.coefficients, name, point, poly(point), (
        Step("다항식 연속성", "다항식은 실수에서 연속이므로 극한은 대입값과 같다."),
        Step("정확한 대입", f"x = {point}에서 {poly(point)}를 얻는다."),
    ))


@dataclass(frozen=True)
class PolynomialDerivative(FoundationsResult):
    coefficients: tuple
    variable: str
    increment: str
    difference_quotient: Expression
    derivative_coefficients: tuple
    steps: tuple[Step, ...]

    @property
    def answer(self):
        return Polynomial(self.derivative_coefficients)

    def verify(self):
        try:
            f = Polynomial(self.coefficients)
            if len(f.coefficients)-1 > _MAX_DEGREE or self.variable == self.increment:
                return Verification((Check("polynomial_domain", False),))
            x, h = Symbol(self.variable), Symbol(self.increment)
            expression = f.to_expression(x)
            q = self.difference_quotient
            if not isinstance(q, Expression):
                return Verification((Check("difference_quotient_certificate", False),))
            symbols = self.variable, self.increment
            residual = expression.subs(**{self.variable: x+h})-expression-h*q
            identity = not residual.coefficients(symbols, degree=_MAX_DEGREE)
            extension = q.subs(**{self.increment: 0}).polynomial(x, degree=_MAX_DEGREE)
            return Verification((Check("difference_quotient_identity", identity),
                                 Check("continuous_extension_at_zero", extension == self.answer)))
        except (TypeError, ValueError, NotImplementedError, RecursionError):
            return Verification((Check("polynomial_certificate", False),))


def prove_polynomial_derivative(expression, *, variable="x"):
    name = _variable_name(variable)
    f = _polynomial(expression, name)
    x, h = Symbol(name), Symbol("_h" if name != "_h" else "_increment")
    q = as_expression(0)
    # Group by h exponent and build each polynomial multiplier in Horner form.
    for exponent in reversed(range(1, len(f.coefficients))):
        coefficients = [c*comb(degree, exponent) for degree, c in enumerate(f.coefficients)
                        if degree >= exponent]
        q = q*h+Polynomial(coefficients).to_expression(x)
    return PolynomialDerivative(f.coefficients, name, h.operands[0], q,
                                f.differentiate().coefficients, (
        Step("차분 몫", "이항 전개로 f(x+h)−f(x)=hQ(x,h)를 얻는다."),
        Step("극한", "h≠0에서는 차분 몫이 Q이고, 다항식 Q의 연속성으로 h=0을 대입한다."),
    ))


@dataclass(frozen=True)
class PolynomialIntegral(FoundationsResult):
    coefficients: tuple
    lower: Fraction
    upper: Fraction
    antiderivative: PolynomialDerivative
    answer: Fraction
    steps: tuple[Step, ...]

    def verify(self):
        if not isinstance(self.lower, Fraction) or not isinstance(self.upper, Fraction):
            return Verification((Check("rational_bounds", False),))
        derivative = self.antiderivative.verify()
        integrand_ok = self.antiderivative.answer == Polynomial(self.coefficients)
        antiderivative = Polynomial(self.antiderivative.coefficients)
        endpoints = antiderivative(self.upper)-antiderivative(self.lower)
        return Verification((*derivative.checks, Check("derivative_matches_integrand", integrand_ok),
                             Check("fundamental_theorem_endpoints", self.answer == endpoints)))


def prove_polynomial_integral(expression, lower, upper, *, variable="x"):
    name = _variable_name(variable)
    f = _polynomial(expression, name)
    if len(f.coefficients)-1 >= _MAX_DEGREE:
        raise ValueError("Integral certificates support integrands of degree at most 23")
    lower, upper = _rational(lower), _rational(upper)
    antiderivative = f.integrate()
    proof = prove_polynomial_derivative(antiderivative, variable=name)
    return PolynomialIntegral(f.coefficients, lower, upper, proof,
                              antiderivative(upper)-antiderivative(lower), (
        Step("원시함수 확인", "도함수 증명으로 원시함수의 도함수가 피적분함수인지 검사한다."),
        Step("미적분학의 기본정리", f"닫힌 구간 양 끝에서 계산한 F({upper})−F({lower})를 취한다."),
    ))
