# Mith unified mathematics

## Repository survey

| Existing modules | Role and verification boundary |
| --- | --- |
| `polynomial`, `api`, `factoring`, `real_roots` | Rational univariate coefficients, compact parser, rational factorization and Sturm root isolation. Polynomial coefficient tuples are normalized, but the legacy object remains mutable and unhashable. |
| `analytic`, `conics`, `quadratic`, `inequality`, `convex` | Rational plane quadratics, polynomial substitution where elimination permits it, exact quadratic radicals, rational sign charts and optimization on convex polygons. Plane intersections substitute resulting points back into the supplied equations. |
| `geometry`, `constructions`, `triangle`, `proofs`, `intersections`, `diagram` | Rational plane primitives, exact geometric constructions and certificates, and approximate SVG rendering. Typed line and circle intersections distinguish relation and check cardinality. |
| `calculus`, `analysis` | Polynomial operations, numerical integration and exact polynomial extrema and area on rational intervals. Numerical integration has no certified error estimate. |
| `reasoning`, `geometry_results` | The original `Problem` uses affine unknown coefficients, factor and remainder theorems, Gaussian elimination and substitution. Legacy `Step` is explanatory text. Construction and proof results expose targeted verification contracts. |
| `hybrid`, `number`, `prime`, `sequence`, `__main__` | Radicals with rational enclosures, arithmetic and number-theory tools, sequences and CLI entry points. The compact command and string interfaces remain available. |

Three legacy parsers accept different syntax and impose different complexity
limits. Keeping their entry points avoids changing implicit multiplication or
coefficient semantics. The new expression parser accepts explicit multiplication
and provides one coefficient extraction path for typed algebra and geometry.
The coefficient reasoner and linear algebra now share a rational row reducer.

The baseline was 42 tests, including the earlier geometry work. The new suites
cover typed conversion round trips, interval domain preservation, missing and
duplicate roots, changed optimization witnesses, unresolved symbolic operations,
large exact JSON numbers, and differential testing against independent libraries.
Legacy result types still vary in whether they can certify completeness.

## Representation and execution

- `expression` represents real rational constants, named symbols, exact symbolic
  π, addition, multiplication, bounded nonnegative integer powers, sine and
  cosine. Subtraction is addition of a multiple of −1, and division is supported
  by nonzero rational constants. Constant folding is exact.
- `core` aliases `Integer` and `Rational` to Python's exact types and groups the
  existing algebraic real representations in `Real`. `Complex` supports exact
  rational real and imaginary parts. `Space` names axes and carries the field.
- `relations` keeps relation sides, comparison, coordinate space and function
  domain. A finite univariate solution set can retain the equation that defined
  it. `linalg` provides rational matrices, row reduction and coordinate maps.
- `transform` lowers typed expressions to legacy exact engines and recognizes
  lines and circles. It retains the relation as provenance where solving would
  otherwise discard it. `curves` parameterizes rational lines.
- `inference` selects from a finite, ordered strategy list. For affine circle
  optimization, Cauchy–Schwarz is first and Lagrange multipliers are second.
  At most two strategies run once each. Every returned witness is checked
  independently and answers are compared using exact quadratic values.
- `verification` checks domain, witness, sharp global bound and completeness
  for the supported optimization case. For univariate rational polynomial
  equations, it checks disjoint root enclosures and Sturm counts independently
  of the solver's subdivisions. `VERIFIED`, `FAILED`, `PARTIAL` and `UNKNOWN`
  summarize explicit checks. Boolean conversion succeeds only for `VERIFIED`.
- `proof_kernel` replays typed identity rules. Reflexivity, polynomial
  normalization, symmetry and transitivity are allowed. Premises must name
  earlier records, with a maximum of 64 records. The automatic tactic emits
  reflexivity or a normalization certificate. The checker computes the
  coefficients itself and requires the last conclusion to match the claim.
- `equations` dispatches univariate polynomial equations, affine systems,
  and the existing supported plane conics. The affine solver produces a
  particular point and an ordered nullspace basis, or an inconsistency.
  An independent verifier replays elementary row operations, checks reduced
  echelon form and substitutes the point and basis into the original rows.
- `array` stores finite native binary64 values in immutable contiguous bytes.
  Each value uses eight payload bytes and a reshape shares the allocation.
  Vector dot products and matrix products use CPython's `math.sumprod` when
  it is available, with a `math.fsum` fallback for older supported versions.
  These operations remain approximate and do not produce a numerical
  error certificate.
- `serialization` produces tagged JSON-compatible data. Integers and rational
  numerators and denominators are decimal strings. Quadratic roots retain
  center, multiplier and radicand. General real roots retain the defining
  polynomial and rational enclosure. Python callbacks are excluded. Legacy
  worked-result `to_dict()` preserves raw Python objects, while `to_json()`
  applies the exact wire encoding.

New expression equality and hashing are structural after local simplifications.
For instance, use `Equation.equivalent()` to compare equations up to nonzero
scaling in the rational polynomial subset. The method does not decide equality
of arbitrary solution sets. Existing geometry and root objects retain their
existing equality rules. New syntax and relation nodes are frozen. Legacy
polynomials remain mutable for compatibility, so a polynomial nested in a
legacy root can still be mutated by code holding that reference.

## Supported conversions

| Conversion | Exact scope and reversibility |
| --- | --- |
| Geometry ↔ equation | Rational-coordinate lines and circles over the real plane, including exact square-root radii. A zero-radius equation yields a singleton `Locus`. Geometry → equation → geometry can normalize line scale or radical spelling while preserving the locus. |
| Equation ↔ solution set | Certified real roots of a univariate rational polynomial up to degree 32, or an implicit set for a declared constraint. Recovery uses retained provenance. The defining polynomial is generally not recoverable from roots alone. |
| Function ↔ graph | Explicit univariate graphs with retained input `Interval`. A bare equation lacks interval metadata, so re-supply the domain when reconstructing from an explicit equation. |
| Curve ↔ equation / parameters | Rational lines. A restricted parameter interval cannot be converted to an equation for a full line without losing its restrictions and the conversion raises. General conics continue to enter the plane engine as equations. |
| Vector ↔ coordinates | Ordered rational coordinate pairs for the plane `Vector`. |
| Matrix ↔ linear map | Rational coordinate maps in the declared source and target axis orders. Extracting the matrix preserves coefficients; retain the map to keep axis labels. |
| Inequality ↔ feasible region | Implicit real region with rational point membership. For one rational polynomial in one variable `Inequality.solve()` also returns exact intervals. The legacy rational inequality API handles additional denominator restrictions. |
| Geometry ↔ optimization constraint | Lines and circles can be represented as real-plane constraints. Automatic strategy selection is implemented for positive-radius circles with affine objectives. Polynomial function extrema on closed rational intervals use the existing calculus engine. |
| Polynomial ↔ expression | Exact rational univariate coefficients in a declared variable. Lowering a symbolic expression rejects non-polynomial or out-of-budget inputs. |

## Exact segment geometry

`Segment` represents a closed rational segment. Coincident endpoints represent
a singleton. Its intersection result distinguishes proper crossing, touching,
overlap, and disjointness. An overlap is represented by its two extreme
endpoints in lexicographic order. The solver classifies using oriented areas
and delegates a proper crossing to the existing line solver. Its certificate
uses an independent parameter-interval calculation. The design takes the
predicate/construction distinction from [CGAL's segment implementation](https://github.com/CGAL/cgal/blob/main/Intersections_2/include/CGAL/Intersections_2/Segment_2_Segment_2.h)
and the explicit linear-entity model from [SymPy's geometry source](https://github.com/sympy/sympy/blob/master/sympy/geometry/line.py).
[AlphaGeometry's deduction source](https://github.com/google-deepmind/alphageometry/blob/main/dd.py)
is a reference for matching geometric facts. The direction proof engine
now searches checked line facts independently of its certificate checker.

## Polygon topology and bounded round intersections

`Polygon.locate(P)` reports boundary, interior, or exterior with a certificate.
Point location uses even–odd semantics, including for self-crossing vertex
sequences. The solver counts exact horizontal-ray crossings; a separate check
uses signed orientations and a winding count. Horizontal edges and vertex hits
follow a half-open crossing convention. `Polygon.is_simple()` uses exact edge
intersections in quadratic time. A repeated vertex or overlap is rejected.
Shoelace signed area retains its algebraic meaning for nonsimple boundaries.
The polygon API was informed by [CGAL polygon predicates](https://doc.cgal.org/latest/Polygon/group__PkgPolygon2Functions.html)
and [JTS's ray crossing source](https://github.com/locationtech/jts/blob/master/modules/core/src/main/java/org/locationtech/jts/algorithm/RayCrossingCounter.java).

`intersect(segment, circle)` substitutes a segment parameter into the circle
equation and keeps its exact roots on the closed unit interval. The verifier
counts roots independently by splitting the quadratic into monotone pieces.
A single retained point can be a tangent or an ordinary circle crossing
whose other root is outside the segment. A degenerate segment is treated
as a single point. GeoGebra's [line–conic source](https://sources.debian.org/src/geogebra/3.2.44.0%2Bdfsg1-2/geogebra/kernel/AlgoIntersectLineConic.java) provides a reference for treating path limits explicitly.

## Convex polygon intersection

`intersect(P, Q)` clips a positive-area simple convex polygon against the
closed halfplanes of another. The result distinguishes a point, a segment,
a positive-area polygon and an empty intersection. It provides canonical
vertices, exact area and SVG output. A separate verifier builds the convex
hull of contained input vertices and pairwise edge intersections. Closed
intersection here retains lower-dimensional boundary contacts, which are
separate from regularized area intersections in the
[CGAL Boolean operations manual](https://doc.cgal.org/latest/Boolean_set_operations_2/index.html).

## Bounded geometric deduction

`prove_line_relation` searches supplied exact plane line facts. It composes
parallel and perpendicular directions, including the theorem that two lines
perpendicular to the same line are parallel. Search operates on line and
direction parity states and reports UNKNOWN if the supplied facts do not
yield a proof within the depth budget. The separate checker validates
coordinate leaves by determinants or dot products and replays reflexivity,
symmetry and direction composition. Forward or cyclic proof references fail.
The proof records are machine-readable and serializable.

`prove_collinearity_from_facts` uses point-on-line facts and supplied parallel
relations. If two parallel lines share a witnessed point, a checked rule
establishes coincidence. Incidence can then transfer along a bounded path of
coincident lines. A final rule checks the three ordered points are incident to
the same line. Exact coordinate tests validate the supplied leaves. Search
returns UNKNOWN if the facts do not provide a shared line within the transfer
budget. Directed angles and auxiliary constructions are outside this fragment.

## Plane axiom instances

`EuclideanPlane` constructs checked instances of selected incidence, order
and parallel axioms in the rational Cartesian model. There are witnesses for
the line through distinct points, distinct points on any line, three
noncollinear points, extending a nonzero segment past its endpoint, and the
parallel through a point outside a line. Existence instances carry explicitly
named hypotheses and witness checks. The line-through-points and Playfair
instances can also produce a proof that an arbitrary proposed line is
coincident with the constructed line. This uses the point and line rules in
the independent geometry checker and accepts proportional line coefficients.
These are verified instances and proof rules for this model. The interface
does not claim completeness for Hilbert's full system, including continuity.
[Hilbert incidence and order reference](https://www.math.uci.edu/~ndonalds/math161/euclid.pdf)
· [Incidence and the parallel property](https://www.ms.uky.edu/~droyster/courses/fall96/math3181/notes/hyprgeom/node28.html)

## Foundations through polynomial calculus

`prove_natural_addition` records instances of natural number addition by
successor recursion. For `1+1` it checks the transition to one outer successor
and then the zero rule. The trace is bounded to 256 successor expansions.

`prove_polynomial_limit` checks exact rational evaluation using polynomial
continuity. `prove_polynomial_derivative` independently verifies the identity
f(x+h)−f(x)=hQ(x,h) by coefficient comparison and checks the polynomial
extension Q(x,0). `prove_polynomial_integral` checks an antiderivative using
that derivative certificate and verifies exact endpoint subtraction. The
calculus verifier takes polynomial continuity and the fundamental theorem of
calculus as mathematical theorems. It does not derive real analysis from the
natural number recursion rules. Certificates cover limits and derivatives
through degree 24 and definite integrals through degree 23.

## Rational geometry utilities and affine maps

`convex_hull` returns a polygon, segment, point or None as appropriate.
`Segment.closest_point` clamps exact orthogonal projection to the closed
segment. Polygon area and area centroid require a simple boundary. Polygon
squared distance distinguishes a closed region from just its boundary.

`AffineMap2D` composes and inverts rational invertible plane maps. It acts
directly on points, vectors, segments, lines, triangles, and polygons. For a
circle, a similarity returns a circle with its exact new radius. Other
invertible affine maps return the exact implicit image equation, obtained
by substituting inverse coordinates. `Equation.geometry()` recognizes
nonempty positive-definite forms as ellipses, with exact rational center
and normalized form. Ellipse–line intersections reuse the exact plane
solver. General conic intersection remains subject to the plane solver's
existing elimination and substitution limits.

## Classical theorem and construction API

- Triangles use existing exact SSS similarity and congruence. The sine law
  certificate squares lengths and sines, the cosine law uses dot products,
  and Ceva and Menelaus use signed side ratios. Ceva additionally checks for
  a finite point of concurrence. [Directed-ratio reference](https://math.libretexts.org/Bookshelves/Geometry/Modern_Geometry_%28Bishop%29/04%3A_Elementary_Euclidean_Geometry/4.03%3A_Theorems_of_Ceva_and_Menelaus)
- Circle proofs check directed inscribed and tangent–chord angles modulo π,
  signed power, and the Ptolemy equality for the input order. The Ptolemy
  check tests the equality itself, including collinear equality cases. The
  radical axis returns a line for nonconcentric circles.
- Classical constructions return perpendicular bisectors, interior angle
  bisectors, finite harmonic conjugates and triangle auxiliary lines. An
  interior bisector exposes exact quadratic direction coordinates when a
  rational Line cannot represent it. A harmonic point at infinity is
  reported explicitly rather than converted into a finite Point.
- `constructibility` certifies rational and quadratic constructions and
  rejects supported Eisenstein irreducible degrees that are not powers of
  two. Other inputs yield unknown. [Field-degree reference](https://math.colorado.edu/~kearnes/Teaching/Courses/S26/constructible.pdf)
- Line direction proofs support forward search, backward goal-driven search
  and shortest emitted certificates within the depth budget. All paths
  replay the same checked rules. This optimization does not cover
  arbitrary theorem networks or new auxiliary point discovery.
- Affine maps now include reflection and rational similarities. Circle
  inversion maps points, lines and circles exactly. Inverting an infinite
  line records the missing pole when its supporting image contains it.

## Exact projective geometry

The projective plane normalizes nonzero rational homogeneous triples and
keeps points at infinity as first-class objects. Point joins and line meets
use cross products, and point-line incidence uses an exact dot product.
`Homography2D` applies nonsingular rational maps to points, lines and
nonsingular quadratic conics. `AffineMap2D.to_homography()` embeds the affine
transform in that same representation.

`ProjectiveConic` represents a symmetric homogeneous quadratic form and
supports dual conics, poles, polars and tangents. Exact cross ratios and
harmonic conjugates handle points at infinity. Pascal, Brianchon, Pappus,
Desargues and La Hire certificates keep their constructed witnesses and
replay homogeneous incidence and determinant checks. They return unknown
for unsupported degenerate arrangements.

### Reusable quadratic intersections

`QuadraticNumber` implements exact arithmetic, equality, hashing, norm,
conjugation, and ordering within a real quadratic field. Equivalent radical
scales compare exactly without factoring the radicand. Arithmetic between
different quadratic fields promotes values to `MultiquadraticNumber`,
which stores finite sums of rational multiples of square roots.

A rational or compatible algebraic projective line intersects a nonsingular
rational conic in zero, one, or two real points. The solver restricts the homogeneous form to a
line basis and retains the exact quadratic roots, including a point charted
at parameter infinity. The independent checker uses the dual form and
determinant to count the points, then checks their incidence and uniqueness.
Quadratic points can be reused in line joins, line meets, incidence, poles,
polars and rational homographies. Affine conversion returns an
`AlgebraicPoint` when a rational `Point` cannot represent the result.
Affine circles and ellipses have a `to_projective()` bridge. A quadratic
intersection is supported when its roots and witnesses stay within the
available rational or quadratic coordinate field.

`ProjectiveConic.tangents_from(P)` computes the polar of P, intersects it
with the conic, and takes the tangents at those contacts. It independently
checks the polar, the completeness of the contact set, and the tangent
incidence. It supports external points, points on the conic, interiors with
no real tangent, and appropriate points at infinity. Conic–conic intersections and square roots outside the supported
radical forms remain outside this solver.

### Mixed radical arithmetic

`sqrt(2)+sqrt(3)` and `as_expression("sqrt(2)+sqrt(3)").exact_value`
produce the same exact value. The representation merges equivalent square
classes by rational-square tests. Addition, multiplication, powers and
inversion preserve exact coefficients. Inversion solves a rational
multiplication matrix within a 32-dimensional square-class budget.
Ordering uses certified rational intervals with bounded refinement,
and exact JSON retains the terms. This representation does not solve
general nested radical equations.

[Desargues and Pappus in coordinates](https://math.ucr.edu/~res/math133/geometrynotes04b.f13.pdf)
· [Projective geometry and perspective](https://webhomes.maths.ed.ac.uk/cheltsov/pdf/drakakis.pdf)

## Exact algebraic reals, complex numbers and residue domains

An `AlgebraicReal` stores a defining rational polynomial and an open
rational interval whose unique root is checked by Sturm counting.
`algebraic_root` selects that root by sorted index, and `nth_root` selects
the principal real radical. For sums and products the solver interpolates
an exact resultant and isolates the answer using bounds on its operands.
Powers reduce the polynomial calculation modulo the defining polynomial
before isolating the image. Equivalent representations compare with a
polynomial GCD and intersected root intervals. A defining polynomial is
not required to be minimal, so these values are intentionally unhashable.
Degree and refinement budgets bound unsupported operations explicitly.

`AlgebraicComplex` pairs supported exact real values and provides
conjugation, norm squared, arithmetic and integer powers. The exported
`I` is the exact imaginary unit. `ModularRing(n)` embeds integers and
fractions with invertible denominators in Z/nZ. `GF(p)` verifies primality
before constructing the prime field for p below 2**64. Residue operations
reject different moduli and division by a nonunit. Nonprime finite field
extensions are outside this API.

## Current limits

There is no general CAS simplifier, complex root solver, quantified theorem
prover, general nonlinear optimizer, or certified numerical integration.
Elementary functions are symbolic and arbitrary transcendental evaluation
does not get an error certificate. Rational line parameterization is supported,
while a general conic parameterization is outside the conversion layer.
Structured certificates cover real roots, affine systems, polynomial identities
and affine circle optimization. Legacy result families are not all independently certified, and their
string explanations are not executable proof objects. JSON encoding is public;
a general-purpose decoder and versioned schema are not yet available.
The proof kernel has no Lean or mathlib dependency, and supports a small
fragment of real arithmetic. The compact array implements a limited subset
of numerical operations, with no BLAS, SIMD engine, broadcasting or general
strided indexing.

## Local verification

```console
python -m pip install ".[test]"
python -m unittest discover -s tests -v
python -m build
python -m twine check --strict dist/*
```

The normal runtime has no third-party dependencies. The optional test extra
contains Hypothesis and the SymPy, NumPy, SciPy and mpmath oracles. Cross-checks
record seeded inputs in unittest subtests and identify the executing platform.
The workflow tests the plain install across Python versions and runs all
oracles separately on Python 3.12.


## Design references

- SymPy's expression trees and set-valued solver interface guided explicit
  symbolic nodes and domain-preserving solution objects. [SymPy expression manipulation](https://docs.sympy.org/latest/tutorials/intro-tutorial/manipulation.html) · [SymPy solveset](https://docs.sympy.org/latest/modules/solvers/solveset.html)
- Lean's distinction between elaboration and kernel checking guided the split
  between strategy selection and replay of proof records. Mathlib provides a
  reference for the boundary between a core checker and a theorem library. [Lean language reference](https://lean-lang.org/doc/reference/latest/Elaboration-and-Compilation/) · [mathlib](https://github.com/leanprover-community/mathlib4)
- NumPy's shape and storage model guided the array interface. CPython supplies
  the rational scalar behavior and floating-point reduction operations used by
  the default backend. [NumPy ndarray](https://numpy.org/doc/stable/reference/arrays.ndarray.html) · [CPython fractions](https://docs.python.org/3/library/fractions.html) · [CPython math](https://docs.python.org/3/library/math.html)
- SciPy and mpmath serve as independent test oracles. Sage's coercion model,
  FLINT's exact algebra and GMP's multiple-precision arithmetic are references
  for future domains and optional backends. [SciPy optimization](https://docs.scipy.org/doc/scipy/reference/optimize.html) · [mpmath](https://mpmath.org/doc/current/) · [Sage coercion](https://doc.sagemath.org/html/en/tutorial/tour_coercion.html) · [FLINT](https://flintlib.org/doc/) · [GMP](https://gmplib.org/)

## Additional reference map

These sources are grouped by design question. The table records research
directions and does not imply that the listed systems are runtime backends.

| Design question | References and Mith boundary |
| --- | --- |
| Exact geometry and spatial topology | For predicate/construction boundaries and robust geometry, consult [CGAL](https://doc.cgal.org/), [SymPy Geometry](https://github.com/sympy/sympy/tree/master/sympy/geometry), [Boost.Geometry](https://github.com/boostorg/geometry), [Shapely](https://github.com/shapely/shapely), [GEOS](https://github.com/libgeos/geos), and [JTS](https://github.com/locationtech/jts). Mith currently works primarily with exact plane coordinates. |
| Interactive geometry and meshes | [GeoGebra](https://geogebra.github.io/docs/manual/), [libigl](https://github.com/libigl/libigl), [GeometryBasics.jl](https://github.com/JuliaGeometry/GeometryBasics.jl), [Meshes.jl](https://github.com/JuliaGeometry/Meshes.jl), and [Graphics Gems](https://github.com/erich666/GraphicsGems) are references for interactive presentation and computational geometry. Mith provides SVG output and exact line parameterization. |
| Proof search, search graphs and independent checkers | [AlphaGeometry](https://github.com/google-deepmind/alphageometry), [mathlib geometry](https://github.com/leanprover-community/mathlib4/tree/master/Mathlib/Geometry), [Z3](https://microsoft.github.io/z3guide/), [NetworkX](https://networkx.org/documentation/stable/), [Rocq](https://github.com/rocq-prover/rocq), and [HOL Light](https://github.com/hol-light/hol-light) inform possible extensions. Mith uses bounded local strategies and checks explicit records. |
| Symbolic engines, special algebra and parsers | [Symbolics.jl](https://github.com/JuliaSymbolics/Symbolics.jl), [SymEngine](https://github.com/symengine/symengine), [Mathics Core](https://github.com/Mathics3/mathics-core), [Mathics Scanner](https://github.com/Mathics3/mathics-scanner), [GAP](https://docs.gap-system.org/), [Singular](https://www.singular.uni-kl.de/), and [PARI/GP](https://pari.math.u-bordeaux.fr/doc.html) are references for normal forms, specialized domains and symbolic syntax. |
| Dense numerical linear algebra and optimization | [Eigen](https://eigen.tuxfamily.org/dox/), [LAPACK](https://www.netlib.org/lapack/), [Ceres](https://github.com/ceres-solver/ceres-solver), and [Ipopt](https://github.com/coin-or/Ipopt) are references for numerical kernels and nonlinear optimization. Mith currently has a standard-library array backend and exact specialized optimizers. |
| Exact encodings and precision | [OpenMath](https://www.openmath.org/), [MPFR](https://www.mpfr.org/mpfr-current/mpfr.html), [CPython math source](https://github.com/python/cpython/blob/main/Modules/mathmodule.c), [CPython fractions source](https://github.com/python/cpython/blob/main/Lib/fractions.py), and [CPython decimal source](https://github.com/python/cpython/tree/main/Modules/_decimal) inform future interchange and precision choices. The Mith JSON encoding is its own tagged format. |

## Local measurements

Windows 11 x64, CPython 3.12.10. Each value is the median of five
`timeit` runs. Timing excludes constructing the input expressions and arrays.

| Workload | Calls per run | Median time per call |
| --- | ---: | ---: |
| Differentiate `sin(x) + x*y` by x | 1,000 | 81.87 µs |
| Optimize `3*x + 4*y` on the radius-five circle, run both strategies and verify the result | 1,000 | 1.28 ms |
| Dot product of two 100,000-element binary64 arrays | 100 | 4.58 ms |

Each 100,000-element array had an 800,000-byte backing buffer. These values
measure the local implementation and make no throughput claim for other
machines or numerical libraries.

## CPython implementation references

Mith calls public standard-library APIs so it can run across supported Python
versions. The C and Python sources are useful when investigating behavior or
measuring the cost of a path.

| Mith concern | CPython references |
| --- | --- |
| Exact integers, rationals and domain boundaries | [Integer implementation](https://github.com/python/cpython/blob/main/Objects/longobject.c), [Fraction source](https://github.com/python/cpython/blob/main/Lib/fractions.py), [decimal context and traps](https://docs.python.org/3/library/decimal.html). Exact scalar arithmetic uses Python integers and fractions. |
| Binary64 values and compact storage | [Float implementation](https://github.com/python/cpython/blob/main/Objects/floatobject.c), [array implementation](https://github.com/python/cpython/blob/main/Modules/arraymodule.c), [array API](https://docs.python.org/3/library/array.html), [buffer protocol](https://docs.python.org/3/c-api/buffer.html). Mith exposes a read-only memoryview over immutable backing bytes. |
| Numeric reductions and complex arithmetic | [math implementation](https://github.com/python/cpython/blob/main/Modules/mathmodule.c), [math.sumprod](https://docs.python.org/3/library/math.html#math.sumprod), [cmath](https://docs.python.org/3/library/cmath.html), [complex implementation](https://github.com/python/cpython/blob/main/Objects/complexobject.c), [statistics](https://docs.python.org/3/library/statistics.html). Approximate array reductions use the public math API. Exact complex pairs use rational components. |
| Bounded iteration and search | [itertools](https://docs.python.org/3/library/itertools.html), [functools](https://docs.python.org/3/library/functools.html), [heapq](https://docs.python.org/3/library/heapq.html), [bisect](https://docs.python.org/3/library/bisect.html), [graphlib](https://docs.python.org/3/library/graphlib.html). The current proof checker validates forward references directly and the strategy dispatcher has a fixed budget. |
| Portability and extension boundaries | [Lib](https://github.com/python/cpython/tree/main/Lib), [Modules](https://github.com/python/cpython/tree/main/Modules), [Objects](https://github.com/python/cpython/tree/main/Objects), [standard library](https://docs.python.org/3/library/), [Python C API](https://docs.python.org/3/c-api/). Mith currently ships a pure Python wheel. |
