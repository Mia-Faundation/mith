from .number import is_odd,is_even,congruent,crt,congruent_numbers,is_prime,factorize,prime_odd_products
from .polynomial import Polynomial
from .sequence import arithmetic,geometric,arithmetic_sum,geometric_sum
from .calculus import differentiate,integrate,numerical_integral
__version__='0.10.0'

from .reasoning import Problem, Result, Step
from .geometry import Point, Line, GeometryResult, intersect_lines, solve_distance, triangle_area, circumcenter
from . import prime
from .hybrid import sqrt, Radical, geometric_arithmetic, circular_mod, ArithmeticResult, CircularResult
from .api import (odd,even,cong,prime,primes,nextprime,prevprime,zeta,primecount,pi,geo,add,sub,mul,div,mod,pow,abs,mid,dist,parallel,perp,happy,fib,poly,expand,simp,diff,integ,rem,disc,solve,verify,factor,point,line,cross,aseq,gseq,gcd,lcm)

from .quadratic import QuadraticRoot

from .analytic import (Solution, Circle, Locus, explain, system, intersect, optimize,
                       distance_ratio, shortest_path)

from .factoring import Factorization, factor_polynomial
from .triangle import Triangle, TriangleProof, compare_triangles, altitude

from .real_roots import RealRoot, real_roots
from .inequality import Interval, inequality
from .conics import AlgebraicCoordinate

from .convex import optimize_convex
from .triangle import TriangleCenters, triangle_centers


from .analysis import (FunctionAnalysis, Extrema, Area, analyze_function, extrema, area_between)
