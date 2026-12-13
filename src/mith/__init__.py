from .number import is_odd,is_even,congruent,crt,congruent_numbers,is_prime,factorize,prime_odd_products
from .polynomial import Polynomial
from .sequence import arithmetic,geometric,arithmetic_sum,geometric_sum
from .calculus import differentiate,integrate,numerical_integral
__version__='0.10.0'

from .reasoning import Problem, Result, Step
from .geometry import Point, Vector, Line, Polygon, GeometryResult, intersect_lines, solve_distance, triangle_area, circumcenter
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

from .geometry_results import ConstructionResult, Proof
from .intersections import IntersectionResult
from .triangle import AltitudeResult
from .constructions import circumcircle, parallel_through, perpendicular, projection
from .proofs import (prove_collinear, prove_parallel, prove_perpendicular, prove_equal_length,
                     prove_concyclic, prove_similar, prove_congruent)

midpoint = mid
solve_geometry = intersect
from .diagram import Diagram, draw, plot

from .core import Integer, Rational, Real, Complex, Space, Approximation, approximate
from .expression import Expression, Symbol, PI, symbols, sin, cos, as_expression
from .relations import Relation, Constraint, Equation, Inequality, Function, Graph, Set
from .linalg import Matrix, LinearTransform
from .transform import EquationResult, equation_of, constraint_of, coordinates, vector_from
from .inference import Strategy, StrategyRecord, OptimizationResult, solve_optimum
from .verification import Check, Verification, VerificationStatus
from .serialization import to_json
from .curves import ParametricLine
from .proof_kernel import ProofStep, IdentityProof, check_identity, prove_identity
from .array import Array
from .equations import AffineSolution, LinearEquationResult, solve_equations
from .segments import Segment, SegmentIntersection, orientation, intersect_segments
from .topology import PolygonLocation, locate_point
from .segment_circle import SegmentCircleIntersection, intersect_segment_circle
from .polygon_intersection import PolygonIntersection, intersect_convex_polygons
from .geometry_deduction import (LineRelation, GeometryProofStep, GeometryDeduction,
                                 check_geometry_deduction, prove_line_relation)
from .geometry_deduction import PointOnLine, CoincidentLines, CollinearPoints
from .incidence import prove_collinearity_from_facts
from .plane_axioms import AxiomInstance, EuclideanPlane, PlaneAxiom
from .foundations import (AdditionState, NaturalAddition, PolynomialLimit, PolynomialDerivative,
                          PolynomialIntegral, prove_natural_addition, prove_polynomial_limit,
                          prove_polynomial_derivative, prove_polynomial_integral)
from .affine_geometry import AffineMap2D
from .geometry_metrics import convex_hull
from .ellipse import Ellipse
from .classical_geometry import (prove_sine_law, prove_cosine_law, prove_ceva, prove_menelaus,
                                 prove_inscribed_angle, prove_tangent_chord,
                                 prove_power_of_point, prove_ptolemy)
from .classical_constructions import (AngleBisector, CircleInversion, InversionImage,
                                     angle_bisector, harmonic_conjugate,
                                     perpendicular_bisector, radical_axis)
from .classical_constructions import auxiliary_lines
from .constructibility import Constructibility, constructibility
from .projective import (ProjectivePoint, ProjectiveLine, ProjectiveConic, Homography2D,
                         cross_ratio, projective_harmonic_conjugate)
from .projective_theorems import prove_pascal, prove_brianchon, prove_pappus, prove_desargues, prove_la_hire
from .algebraic_geometry import QuadraticNumber
from .projective import AlgebraicPoint
from .projective_intersection import (ProjectiveConicIntersection, ProjectiveTangents,
                                      intersect_projective_conic, projective_tangents)
from .multiquadratic import MultiquadraticNumber
from .algebraic_real import AlgebraicReal, algebraic_root, nth_root
from .algebraic_complex import AlgebraicComplex, I
from .finite import GF, ModularRing, Residue
