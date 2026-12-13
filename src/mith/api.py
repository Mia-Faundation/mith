"""Compact public API. Exact arithmetic and bounded polynomial parsing."""
import ast
import re
from fractions import Fraction as F
from math import gcd,lcm
from .number import is_odd as odd,is_even as even,congruent as cong,factorize,is_prime
from .sequence import arithmetic as aseq,geometric as gseq
from .geometry import Point as point,Line as line,intersect_lines as cross,solve_distance,triangle_area,circumcenter
from .hybrid import sqrt,circular_mod,geometric_arithmetic
from .polynomial import Polynomial
from . import prime as prime_module

# Keep the original prime module API accessible through a callable facade.
class Prime:
    def __call__(self,n): return is_prime(n)
    def __getattr__(self,name): return getattr(prime_module,name)
prime=Prime()
primes=prime_module.primes
nextprime=prime_module.find_next
zeta=prime_module.zeta
primecount=prime_module.count_estimate

def pi(n): return sum(1 for _ in primes(2,n))
def prevprime(n):
    if type(n) is not int: raise TypeError('Expected integer')
    for k in range(n-1,1,-1):
        if prime(k): return k
    raise ValueError('No previous prime')
def geo(a,b,op): return geometric_arithmetic(a,b,{'+' :'add','-':'subtract','*':'multiply','/':'divide'}.get(op,op))
def add(a,b): return geo(a,b,'+').value
def sub(a,b): return geo(a,b,'-').value
def mul(a,b): return geo(a,b,'*').value
def div(a,b): return geo(a,b,'/').value
def mod(a,b): return circular_mod(a,b).residue
def pow(a,b):
    if type(b) is not int: raise TypeError('Integer exponent required')
    return F(a)**b
def abs(a): return F(a).__abs__()
def mid(a,b): return a.midpoint(b)
def dist(a,b): return sqrt(a.distance_squared(b)).exact
def parallel(a,b): return a.parallel(b)
def perp(a,b): return a.perpendicular(b)
def happy(n):
    if type(n) is not int or n<1: return False
    seen=set()
    while n!=1 and n not in seen:
        seen.add(n); n=sum(int(c)**2 for c in str(n))
    return n==1
def fib(n):
    if type(n) is not int or n<0: raise ValueError('Nonnegative integer required')
    a, b = 0, 1
    for bit in bin(n)[2:]:
        c, d = a * (2*b-a), a*a+b*b
        a, b = (c,d) if bit == "0" else (d,c+d)
    return a

def poly(s):
    from .expression import Expression

    if isinstance(s, Expression):
        return s.polynomial()
    if isinstance(s,Polynomial): return s
    if not isinstance(s,str): return Polynomial([s])
    if len(s)>2048: raise ValueError('Expression too long')
    s=re.sub(r'(?<=[0-9x])(?=x|\()', '*',s.replace('^','**'))
    s=re.sub(r'(?<=\))(?=x|\()', '*',s)
    def walk(n):
        result = evaluate(n)
        if any(max(c.numerator.bit_length(), c.denominator.bit_length()) > 16384 for c in result.coefficients):
            raise ValueError("Coefficient size limit")
        return result
    def evaluate(n):
        if isinstance(n,ast.Constant) and type(n.value) is int: return Polynomial([n.value])
        if isinstance(n,ast.Name) and n.id=='x': return Polynomial([0,1])
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            return Polynomial([(-1 if isinstance(n.op,ast.USub) else 1)])*walk(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=walk(n.left),walk(n.right)
            if isinstance(n.op,ast.Add): return a+b
            if isinstance(n.op,ast.Sub): return a+Polynomial([-1])*b
            if isinstance(n.op,ast.Mult):
                if len(a.coefficients)+len(b.coefficients)>130: raise ValueError('Degree limit')
                return a*b
            if isinstance(n.op,ast.Div) and len(b.coefficients)==1: return a*Polynomial([1/b.coefficients[0]])
            if isinstance(n.op,ast.Pow) and len(b.coefficients)==1:
                k=b.coefficients[0]
                if k.denominator==1 and 0<=k<=64 and (len(a.coefficients)-1)*k<=128:
                    r=Polynomial([1])
                    k = int(k)
                    while k:
                        if k & 1: r = r*a
                        k >>= 1
                        if k: a = a*a
                    return r
        raise ValueError('Unsupported polynomial expression')
    try:
        tree = ast.parse(s.strip(), mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 512:
            raise ValueError("Expression complexity limit")
        return walk(tree.body)
    except (SyntaxError, RecursionError) as exc:
        raise ValueError("Invalid or deeply nested expression") from exc
expand=simp=poly

def diff(s, variable=None):
    from .expression import Expression

    if isinstance(s, Expression):
        return s.differentiate("x" if variable is None else variable)
    if variable is not None and variable != "x":
        raise ValueError("Use an Expression to differentiate by a named variable")
    return poly(s).differentiate()
def integ(s,a=None,b=None):
    p=poly(s)
    if a is None and b is None: return p.integrate()
    if a is None or b is None: raise ValueError('Both bounds required')
    return p.definite_integral(a,b)
def rem(s,d):
    q=poly(d)
    if len(q.coefficients)!=2: raise ValueError('Linear divisor required')
    return poly(s)(-q.coefficients[0]/q.coefficients[1])
def disc(s):
    c,b,a=poly(s).coefficients
    return b*b-4*a*c

def solve(s, *conditions, explain=False):
    from .relations import Equation

    if isinstance(s, Equation):
        if conditions:
            from .equations import solve_equations

            return solve_equations(s, *conditions)
        return s.solve()
    if conditions or explain or (isinstance(s, str) and (any(c in s for c in "y<>≤≥≠") or "!=" in s)):
        from .analytic import explain as worked
        result = worked(s, *conditions)
        if explain:
            return result
        if result.status == "infinite":
            raise ValueError("Infinitely many solutions")
        return result.solutions
    left,right=s.split('=')
    if left.strip().startswith('|') and left.strip().endswith('|'):
        p=poly(left.strip()[1:-1]); q=poly(right)
        if len(p.coefficients)!=2 or len(q.coefficients)!=1: raise ValueError('Expected affine distance equation')
        c,a=p.coefficients; return solve_distance(-c/a,q.coefficients[0]/abs(a)).solutions
    p=poly(left)+Polynomial([-1])*poly(right); c=p.coefficients
    if len(c)==1:
        if c[0]==0: raise ValueError('Infinitely many solutions')
        return ()
    if len(c)==2: return (-c[0]/c[1],)
    if len(c)==3:
        d=disc(p)
        if d<0: return ()
        r=sqrt(d).exact
        if not isinstance(r,F):
            from .quadratic import QuadraticRoot
            center = -c[1]/(2*c[2])
            scale = 1/(2*abs(c[2]))
            return (QuadraticRoot(center,-scale,d), QuadraticRoot(center,scale,d))
        return tuple(sorted({(-c[1]+r)/(2*c[2]),(-c[1]-r)/(2*c[2])}))
    from .analytic import explain as worked
    result = worked(s)
    if result.status == "partial":
        raise NotImplementedError("Remaining factor needs another method. Use explain=True for partial results.")
    return result.solutions
def verify(s,x):
    left,right=s.split('=')
    from .quadratic import QuadraticRoot
    from .real_roots import RealRoot
    if isinstance(x, RealRoot):
        return x.is_root_of(poly(left)+Polynomial(-c for c in poly(right).coefficients))
    if isinstance(x, QuadraticRoot):
        p = poly(left)+Polynomial([-1])*poly(right)
        a,b = F(0),F(0)
        for c in reversed(p.coefficients):
            a,b = a*x.center+b*x.scale*x.radicand+c, a*x.scale+b*x.center
        return a == b == 0
    if left.strip().startswith('|') and left.strip().endswith('|'):
        return abs(poly(left.strip()[1:-1])(x)) == poly(right)(x)
    return poly(left)(x)==poly(right)(x)
def factor(n):
    if type(n) is int: return factorize(n)
    raise NotImplementedError('Polynomial factorization not yet supported')
