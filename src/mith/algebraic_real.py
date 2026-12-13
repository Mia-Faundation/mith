"""Exact real algebraic numbers represented by an isolated polynomial root."""
from dataclasses import dataclass
from fractions import Fraction
from functools import total_ordering

from .analysis import _critical_values, _interpolate_integer_samples, _resultant, _side
from .algebraic_geometry import QuadraticNumber
from .hybrid import Radical
from .multiquadratic import MultiquadraticNumber
from .polynomial import Polynomial
from .quadratic import QuadraticRoot
from .real_roots import RealRoot, _chain, _division, _gcd, _isolate, _normalize, _variations
from .serialization import Serializable
from .verification import Check, Verification

_MAX_DEGREE = 32
_REFINEMENTS = (12, 24, 48, 80)


@total_ordering
@dataclass(frozen=True, eq=False)
class AlgebraicReal(Serializable):
    """A unique root in an open rational interval, with exact arithmetic."""
    coefficients: tuple
    lower: Fraction
    upper: Fraction

    __hash__ = None

    def __post_init__(self):
        polynomial = Polynomial(self.coefficients)
        object.__setattr__(self, "coefficients", polynomial.coefficients)
        object.__setattr__(self, "lower", Fraction(self.lower))
        object.__setattr__(self, "upper", Fraction(self.upper))
        if not self.verify():
            raise ValueError("Expected a unique real root in an open rational interval")
        # Bounds use sign changes, so remove repeated polynomial factors.
        square_free, _ = _division(polynomial, _gcd(polynomial, polynomial.differentiate()))
        object.__setattr__(self, "coefficients", _normalize(square_free).coefficients)

    @property
    def polynomial(self):
        """Return a freshly built defining polynomial."""
        return Polynomial(self.coefficients)

    @property
    def _root(self):
        return RealRoot(self.polynomial, self.lower, self.upper)

    @property
    def exact(self):
        if len(self.coefficients) == 2:
            return -self.coefficients[0]/self.coefficients[1]
        rational = self._root.rational_value()
        return rational if rational is not None else self

    def verify(self):
        polynomial = self.polynomial
        endpoints = (1 <= len(self.coefficients)-1 <= _MAX_DEGREE
                     and self.lower < self.upper
                     and bool(polynomial(self.lower)) and bool(polynomial(self.upper)))
        count = 0
        if endpoints:
            chain = _chain(polynomial)
            count = _variations(chain, self.lower)-_variations(chain, self.upper)
        return Verification((Check("open_isolating_interval", endpoints),
                             Check("unique_real_root", count == 1, (count,))))

    @classmethod
    def from_exact(cls, value):
        if isinstance(value, cls):
            return value
        if isinstance(value, RealRoot):
            return cls(value.polynomial.coefficients, value.lower, value.upper)
        if type(value) is int or isinstance(value, Fraction):
            value = Fraction(value)
            return cls((-value, 1), value-1, value+1)
        if isinstance(value, (QuadraticNumber, QuadraticRoot, Radical)):
            exact = MultiquadraticNumber.from_exact(value).exact
            if isinstance(exact, Fraction):
                return cls.from_exact(exact)
            a, b, d = exact.center, exact.scale, exact.radicand
            polynomial = Polynomial((a*a-b*b*d, -2*a, 1))
            return cls.from_exact(_select(polynomial, exact.bounds))
        if isinstance(value, MultiquadraticNumber):
            result = Fraction(0)
            for radicand, coefficient in value.terms:
                result += cls.from_exact(QuadraticNumber(0, coefficient, radicand))
            return cls.from_exact(result)
        raise TypeError("Expected an exact rational, radical or real algebraic root")

    def bounds(self, digits=20):
        exact = self.exact
        return (exact, exact) if isinstance(exact, Fraction) else self._root.bounds(digits)

    def __neg__(self):
        return AlgebraicReal(tuple((-1)**i*c for i, c in enumerate(self.coefficients)),
                             -self.upper, -self.lower).exact

    def __add__(self, other):
        try:
            return _binary(self, self.from_exact(other), "add")
        except TypeError:
            return NotImplemented

    __radd__ = __add__

    def __sub__(self, other):
        try:
            return self + -self.from_exact(other)
        except TypeError:
            return NotImplemented

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        try:
            return _binary(self, self.from_exact(other), "multiply")
        except TypeError:
            return NotImplemented

    __rmul__ = __mul__

    def reciprocal(self):
        exact = self.exact
        if isinstance(exact, Fraction):
            return 1/exact
        coefficients = self.coefficients
        while not coefficients[0]:
            coefficients = coefficients[1:]
        polynomial = Polynomial(reversed(coefficients))

        def bounds(digits):
            low, high = self.bounds(digits)
            if low <= 0 <= high:
                return None
            return 1/high, 1/low

        return _select(polynomial, bounds)

    def __truediv__(self, other):
        try:
            return self*self.from_exact(other).reciprocal()
        except TypeError:
            return NotImplemented

    def __rtruediv__(self, other):
        reciprocal = self.reciprocal()
        return reciprocal*other

    def __pow__(self, exponent):
        if type(exponent) is not int:
            return NotImplemented
        if exponent < 0:
            return self.from_exact(self.reciprocal())**(-exponent)
        exact = self.exact
        if isinstance(exact, Fraction) or exponent <= 1:
            return Fraction(1) if exponent == 0 else exact if exponent == 1 else exact**exponent
        modulus = self.polynomial
        reduced, power, bits = Polynomial([1]), Polynomial([0, 1]), exponent
        while bits:
            if bits & 1:
                reduced = _division(reduced*power, modulus)[1]
            bits >>= 1
            if bits:
                power = _division(power*power, modulus)[1]
        if len(reduced.coefficients) == 1:
            return reduced.coefficients[0]
        polynomial = _critical_values(reduced, modulus)

        def bounds(digits):
            low, high = self.bounds(digits)
            endpoints = (low**exponent, high**exponent)
            return (0 if exponent % 2 == 0 and low <= 0 <= high else min(endpoints),
                    max(endpoints))

        return _select(polynomial, bounds)

    def __eq__(self, other):
        try:
            other = self.from_exact(other)
        except TypeError:
            return NotImplemented
        lower, upper = max(self.lower, other.lower), min(self.upper, other.upper)
        if lower >= upper:
            return False
        common = _gcd(self.polynomial, other.polynomial)
        chain = _chain(common)
        return _variations(chain, lower)-_variations(chain, upper) == 1

    def __lt__(self, other):
        try:
            rhs = self.from_exact(other)
        except TypeError:
            return NotImplemented
        if self == rhs:
            return False
        for digits in _REFINEMENTS:
            a, b = self.bounds(digits)
            c, d = rhs.bounds(digits)
            if b <= c:
                return True
            if d <= a:
                return False
        raise ValueError("Comparison exceeded the exact interval refinement budget")

    def __float__(self):
        low, high = self.bounds(20)
        return float((low+high)/2)

    def __str__(self):
        return str(self._root)


def _select(polynomial, bounds):
    roots = _isolate(polynomial, 8)
    for digits in _REFINEMENTS:
        enclosure = bounds(digits)
        if enclosure is None:
            continue
        low, high = enclosure
        for root in roots:
            if root.lower < low <= high < root.upper:
                return AlgebraicReal.from_exact(root).exact
    raise ValueError("Could not identify the result root within the refinement budget")


def _shifted(poly, sample):
    """Compute Q(sample−x) by exact Horner composition."""
    result = Polynomial([0])
    linear = Polynomial([sample, -1])
    for coefficient in reversed(poly.coefficients):
        result = result*linear+Polynomial([coefficient])
    return result


def _binary(left, right, operation):
    a, b = left.exact, right.exact
    if isinstance(a, Fraction) and isinstance(b, Fraction):
        return a+b if operation == "add" else a*b
    if operation == "multiply" and (a == 0 or b == 0):
        return Fraction(0)
    if operation == "multiply" and left == right:
        return left**2
    p, q = left.polynomial, right.polynomial
    degree = (len(p.coefficients)-1)*(len(q.coefficients)-1)
    if degree > _MAX_DEGREE:
        raise ValueError("Algebraic operation exceeds the resultant degree budget of 32")

    if operation == "add":
        polynomial = _interpolate_integer_samples(_resultant(p, _shifted(q, i))
                                                   for i in range(degree+1))

        def bounds(digits):
            lo, hi = left.bounds(digits)
            low, high = right.bounds(digits)
            return lo+low, hi+high
    else:
        polynomial = _interpolate_integer_samples(
            _resultant(p, Polynomial(reversed([c*Fraction(i)**j for j, c in enumerate(q.coefficients)])))
            for i in range(degree+1)
        )

        def bounds(digits):
            products = tuple(x*y for x in left.bounds(digits) for y in right.bounds(digits))
            return min(products), max(products)

    return _select(polynomial, bounds)


def algebraic_root(expression, index=0, *, digits=8):
    """Select a distinct real root by its zero-based ascending index."""
    from .real_roots import real_roots

    roots = real_roots(expression, digits=digits).solutions
    if type(index) is not int or not 0 <= index < len(roots):
        raise ValueError("Real-root index outside the solution set")
    return AlgebraicReal.from_exact(roots[index])


def nth_root(value, degree):
    """Return the principal real nth root of a supported exact real."""
    if type(degree) is not int or not 1 <= degree <= _MAX_DEGREE:
        raise ValueError("Expected an integer degree from 1 to 32")
    value = AlgebraicReal.from_exact(value)
    exact = value.exact
    if degree == 1 or exact == 0:
        return exact
    negative = value < 0
    if negative and degree % 2 == 0:
        raise ValueError("An even real root requires a nonnegative radicand")
    expanded_degree = (len(value.coefficients)-1)*degree
    if expanded_degree > _MAX_DEGREE:
        raise ValueError("Root extraction exceeds the defining degree budget of 32")
    coefficients = [Fraction(0)]*(expanded_degree+1)
    coefficients[::degree] = value.coefficients
    roots = _isolate(Polynomial(coefficients), 8)
    for digits in _REFINEMENTS:
        low, high = value.bounds(digits)
        for root in roots:
            root_side = _side(root, Fraction(0))
            if (negative and root_side <= 0) or (not negative and root_side >= 0):
                continue
            left = root.lower if negative else max(0, root.lower)
            right = min(0, root.upper) if negative else root.upper
            if left**degree < low <= high < right**degree:
                return AlgebraicReal.from_exact(root).exact
    raise ValueError("Could not isolate the principal radical within the refinement budget")
