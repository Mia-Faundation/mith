from fractions import Fraction

from .serialization import Serializable

class Polynomial(Serializable):
    """Exact univariate polynomial; coefficients in ascending degree order."""
    def __init__(self, coefficients):
        c=list(map(Fraction,coefficients)) or [Fraction(0)]
        while len(c)>1 and c[-1]==0:c.pop()
        self.coefficients=tuple(c)
    def to_expression(self, variable="x"):
        from .transform import polynomial_expression

        return polynomial_expression(self, variable)

    def __repr__(self):return f'Polynomial({list(self.coefficients)!r})'
    def __eq__(self,other):return isinstance(other,Polynomial) and self.coefficients==other.coefficients
    def __call__(self,x):
        x=Fraction(x);r=Fraction(0)
        for c in reversed(self.coefficients):r=r*x+c
        return r
    def __add__(self,other):
        from itertools import zip_longest
        return Polynomial(a+b for a,b in zip_longest(self.coefficients,other.coefficients,fillvalue=0))
    def __mul__(self,other):
        c=[0]*(len(self.coefficients)+len(other.coefficients)-1)
        for i,a in enumerate(self.coefficients):
            for j,b in enumerate(other.coefficients):c[i+j]+=a*b
        return Polynomial(c)
    def remainder(self,root):return self(root)
    def is_factor(self,root):return self(root)==0
    def divide_linear(self,root):
        root=Fraction(root);c=self.coefficients
        if len(c)==1:return Polynomial([0]),c[0]
        q=[c[-1]]
        for a in reversed(c[1:-1]):q.append(a+root*q[-1])
        return Polynomial(reversed(q)),c[0]+root*q[-1]
    def differentiate(self):return Polynomial(i*c for i,c in enumerate(self.coefficients) if i)
    def integrate(self,constant=0):return Polynomial([constant]+[c/(i+1) for i,c in enumerate(self.coefficients)])
    def definite_integral(self,a,b):
        p=self.integrate();return p(b)-p(a)
