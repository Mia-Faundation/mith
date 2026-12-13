"""Geometry-first arithmetic with exact algebraic certificates."""
from dataclasses import dataclass
from functools import total_ordering
from fractions import Fraction
from math import isqrt
from .geometry import Point
from .reasoning import Step

@dataclass(frozen=True)
class ArithmeticResult:
    value: Fraction
    geometry: tuple
    steps: tuple

def geometric_arithmetic(a, b, operation):
    a,b=Fraction(a),Fraction(b)
    if operation == 'add':
        v=a+b; g=(Point(0,0),Point(a,0),Point(v,0)); rule='Vector translation'
    elif operation == 'subtract':
        v=a-b; g=(Point(0,0),Point(a,0),Point(v,0)); rule='Reverse translation'
    elif operation == 'multiply':
        v=a*b; g=(Point(0,0),Point(1,a),Point(b,v)); rule='Similar triangles'
    elif operation == 'divide':
        if not b: raise ZeroDivisionError('Zero scale')
        v=a/b; g=(Point(0,0),Point(b,a),Point(1,v)); rule='Similar triangles'
    else: raise ValueError('Unknown operation')
    return ArithmeticResult(v,g,(Step(rule,str(v)),))

@dataclass(frozen=True)
class CircularResult:
    residue: int
    turns: int
    circumference: int
    @property
    def verified(self): return 0 <= self.residue < self.circumference

def circular_mod(n, modulus):
    if type(n) is not int or type(modulus) is not int: raise TypeError('Expected integers')
    if modulus<=0: raise ValueError('Positive circumference required')
    q,r=divmod(n,modulus)
    return CircularResult(r,q,modulus)

@total_ordering
@dataclass(frozen=True, eq=False)
class Radical:
    radicand: Fraction
    def _number(self):
        from .multiquadratic import MultiquadraticNumber

        return MultiquadraticNumber.from_exact(self)

    def __eq__(self, other):
        if isinstance(other, Radical):
            other = other._number().exact
        return self._number().exact == other

    def __hash__(self):
        return hash(self._number().exact)

    def __lt__(self, other):
        if isinstance(other, Radical):
            other = other._number().exact
        return self._number() < other

    def __add__(self, other):
        return self._number()+other

    __radd__ = __add__

    def __neg__(self):
        return -self._number()

    def __sub__(self, other):
        return self._number()-other

    def __rsub__(self, other):
        return other-self._number()

    def __mul__(self, other):
        return self._number()*other

    __rmul__ = __mul__

    def __truediv__(self, other):
        return self._number()/other

    def __rtruediv__(self, other):
        return other/self._number()

    def __pow__(self, exponent):
        return self._number()**exponent

    @property
    def exact(self):
        n,d=self.radicand.numerator,self.radicand.denominator
        a,b=isqrt(n),isqrt(d)
        return Fraction(a,b) if a*a==n and b*b==d else self
    def __str__(self): return f'√({self.radicand})'
    @property
    def geometry(self):
        # Semicircle with diameter endpoints 0 and 1+r; altitude at x=1.
        return {'diameter':1+self.radicand,'center':(1+self.radicand)/2,'altitude_x':Fraction(1),'height_squared':self.radicand}
    def bounds(self, digits=20):
        if type(digits) is not int or not 0<=digits<=10000: raise ValueError('digits must be 0..10000')
        scale=10**digits
        n=self.radicand*scale**2
        k=isqrt(n.numerator//n.denominator)
        lo=Fraction(k,scale)
        return lo,lo if lo*lo==self.radicand else Fraction(k+1,scale)
    def approximate(self,digits=20):
        from decimal import Decimal, localcontext
        lo,_=self.bounds(digits)
        with localcontext() as ctx:
            ctx.prec=max(28, len(str(lo.numerator))+digits+5) if lo.numerator.bit_length()<12000 else max(28,lo.numerator.bit_length()+digits+5)
            return Decimal(lo.numerator)/Decimal(lo.denominator)

def sqrt(n):
    from .algebraic_geometry import QuadraticNumber

    from .algebraic_real import AlgebraicReal, nth_root

    if isinstance(n, QuadraticNumber):
        try:
            return n.sqrt()
        except NotImplementedError:
            return nth_root(n, 2)
    from .multiquadratic import MultiquadraticNumber

    if isinstance(n, (AlgebraicReal, MultiquadraticNumber)):
        return nth_root(n, 2)
    n=Fraction(n)
    if n<0: raise ValueError('Real square root requires nonnegative input')
    return Radical(n)
