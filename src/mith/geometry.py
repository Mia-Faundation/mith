"""Exact coordinate geometry and geometric equation solving."""
from dataclasses import dataclass
from fractions import Fraction as F
from .reasoning import Step

@dataclass(frozen=True)
class Point:
    x: F
    y: F
    def __post_init__(self):
        object.__setattr__(self,'x',F(self.x))
        object.__setattr__(self,'y',F(self.y))
    def distance_squared(self, other):
        return (self.x-other.x)**2+(self.y-other.y)**2
    def midpoint(self, other):
        return Point((self.x+other.x)/2,(self.y+other.y)/2)

@dataclass(frozen=True)
class Line:
    a: F
    b: F
    c: F
    def __post_init__(self):
        for k in ('a','b','c'): object.__setattr__(self,k,F(getattr(self,k)))
        if not (self.a or self.b): raise ValueError('Invalid line')
    @classmethod
    def through(cls,p,q):
        a,b=q.y-p.y,p.x-q.x
        return cls(a,b,a*p.x+b*p.y)
    def contains(self,p): return self.a*p.x+self.b*p.y==self.c
    def parallel(self,other): return self.a*other.b==self.b*other.a
    def perpendicular(self,other): return self.a*other.a+self.b*other.b==0
    def distance_squared(self,p): return (self.a*p.x+self.b*p.y-self.c)**2/(self.a**2+self.b**2)

@dataclass(frozen=True)
class GeometryResult:
    status: str
    solutions: tuple
    steps: tuple


def intersect_lines(l,m):
    d=l.a*m.b-m.a*l.b
    if not d:
        same=l.a*m.c==m.a*l.c and l.b*m.c==m.b*l.c
        return GeometryResult('coincident' if same else 'disjoint',(),(Step('Parallel lines','Determinant is zero'),))
    p=Point((l.c*m.b-m.c*l.b)/d,(l.a*m.c-m.a*l.c)/d)
    if not (l.contains(p) and m.contains(p)): raise ArithmeticError('Verification failed')
    return GeometryResult('solved',(p,),(Step('Line intersection',str(p)),Step('Verification','Point lies on both lines')))


def solve_distance(center,radius):
    c,r=F(center),F(radius)
    if r<0: return GeometryResult('disjoint',(),(Step('Nonnegative distance','Negative radius is impossible'),))
    xs=tuple(sorted({c-r,c+r}))
    if not all(abs(x-c)==r for x in xs): raise ArithmeticError('Verification failed')
    return GeometryResult('solved',xs,(Step('Absolute value as distance',f'Center {c}, radius {r}'),Step('Reflection symmetry',str(xs)),Step('Verification','All distances match')))


def triangle_area(p,q,r):
    return abs((q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x))/2


def circumcenter(p,q,r):
    def bisector(u,v):
        a,b=v.x-u.x,v.y-u.y
        return Line(a,b,(v.x**2+v.y**2-u.x**2-u.y**2)/2)
    if triangle_area(p,q,r)==0:
        return GeometryResult('degenerate',(),(Step('Noncollinearity','Triangle area is zero'),))
    result=intersect_lines(bisector(p,q),bisector(p,r))
    o=result.solutions[0]
    if not o.distance_squared(p)==o.distance_squared(q)==o.distance_squared(r): raise ArithmeticError('Verification failed')
    return GeometryResult('solved',(o,),(Step('Perpendicular bisectors','Intersect two perpendicular bisectors'),*result.steps,Step('Equidistance','All three squared radii match')))
