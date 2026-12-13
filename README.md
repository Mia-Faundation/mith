# Mith

Mith connects exact symbolic expressions, coordinate geometry, calculus and
linear algebra. Problems reuse the same mathematical objects and return worked
steps and verification evidence when supported. The runtime uses only the
Python standard library and supports Python 3.10+.

## One circle, several representations

```python
import mith as m

equation = m.Equation("x^2+y^2=25")
circle = equation.geometry()
assert circle.to_equation().equivalent(equation)
assert circle.contains(m.Point(3, 4))

x, y = m.symbols("x y")
result = circle.optimize(3*x + 4*y)
assert result.answer == 25
assert result.points == ((3, 4),)
assert result.verify().status == m.VerificationStatus.VERIFIED

f = m.sin(x) + x*y
assert m.diff(f, x) == m.cos(x) + y
assert f.subs(x=2, y=3) == m.sin(2) + 6
print(result.to_json())
```

Cauchy–Schwarz and Lagrange multipliers independently generate candidates.
An exact verifier checks the global bound and the point attaining it.
The JSON contains rational numerators and denominators as strings and
preserves exact algebraic roots.

For conversion boundaries, compatibility and tests, see the
[architecture notes](ARCHITECTURE.md).

## Exact sums of radicals

```python
import mith as m

value = m.sqrt(2) + m.sqrt(3)
assert value**2 == 5 + 2*m.sqrt(6)
assert 1/value == m.sqrt(3) - m.sqrt(2)
assert m.as_expression("sqrt(2) + sqrt(3)").exact_value == value
```

## Algebraic real, complex, and modular arithmetic

```python
import mith as m

a = m.nth_root(2, 3)
assert a**3 == 2 and a.verify()
assert m.sqrt(a)**6 == 2

z = m.sqrt(2) + m.I*m.sqrt(3)
assert z*z.conjugate() == 5

field = m.GF(7)
assert field(3)/field(2) == field(5)
```

## Check an identity, solve a system, and work with arrays

```python
identity = m.Equation((x + y)**2, x*x + 2*x*y + y*y)
assert m.prove_identity(identity).verify()
assert ((x + y)**2).expand() == identity.right.expand()

system = m.solve_equations("x+y=3", "x-y=1")
assert system.answer.at() == (2, 1)
assert system.verify()

flat = m.Array([1, 2, 3, 4])
matrix = flat.reshape(2, 2)
assert matrix.view.obj is flat.view.obj
assert tuple((matrix @ m.Array([1, 1])).view) == (3.0, 7.0)
```

`Matrix` uses exact rational arithmetic. `Array` stores approximate binary64
values in a contiguous buffer and shares that buffer when reshaped.

## Find the foot and length of an altitude

```python
import mith as m

A = m.Point(0, 0)
B = m.Point(6, 0)
C = m.Point(2, 4)
result = m.altitude(m.Triangle(A, B, C))

print(result.text())
assert result.foot == m.Point(3, 3)
assert result.verify()
result.diagram().save("altitude.svg")
```

Mith parameterizes the line through B and C, applies the perpendicularity
condition and gives the height as the exact value √18.

## Find and verify two circle intersections

```python
left = m.Circle(m.Point(0, 0), 5)
right = m.Circle(m.Point(6, 0), 5)
result = m.intersect(left, right)

assert result.relation == "secant"
assert result.points == ((3, -4), (3, 4))
assert result.verify()
print(result.text())
```

Subtracting the circle equations eliminates both quadratic terms and gives
the common chord line x = 3. Mith substitutes into the circle equation and
checks each resulting point against both circles.

## Geometry API

| Layer | Entry points |
| --- | --- |
| Objects | `Point`, `Vector`, `Line`, `Circle`, `Triangle`, `Polygon` |
| Constructions | `midpoint(A, B)`, `parallel_through(line, P)`, `perpendicular(line, P)`, `projection(P, line)`, `circumcircle(A, B, C)`, `altitude(triangle)` |
| Relations | `parallel(line1, line2)`, `perp(line1, line2)`, `compare_triangles(T1, T2)`, or the corresponding `prove_*` functions |
| Solving and proof | `intersect` / `solve_geometry`, `explain`, `prove_collinear`, `prove_parallel`, `prove_perpendicular`, `prove_equal_length`, `prove_concyclic`, `prove_similar`, `prove_congruent` |

A `Proof` exposes `status`, `statement`, `steps`, `witness` and
`assumptions`. Calling `verify()` recomputes a definite verdict, including
`disproved`. An `unknown` verdict gives `False` from `verify()`.
Use `text()`, `to_dict()`, `to_markdown()` or `to_latex()` to format a result.

Point and line coefficients use `Fraction`. Circle intersections may
contain `QuadraticRoot` coordinates. Supply integers, fractions or rational
strings to represent exact input. SVG rendering converts coordinates to
display numbers. Use `draw([...])` or `plot([...], output="figure.svg")`
to show points, lines, circles, triangles and supporting segments.

See the [Korean guide](GUIDE.ko.md) for worked examples across geometry, algebra,
inequalities and calculus.

## Release history

### 0.10.0 | Worked polynomial calculus

`analyze_function` builds derivative sign charts and classifies stationary points and inflections. `extrema` certifies global extrema on a rational closed interval and retains tied minimizers and maximizers. `area_between` splits an integral at graph intersections and preserves the exact algebraic terms. The CLI exposes `analyze`, `extrema` and `area`. See the [Korean guide](GUIDE.ko.md).


### 0.9.0 | Certified roots, inequalities and geometric constructions

Use `python -m mith solve "x+y=7" "xy=10"` for a worked solution, or `python -m mith roots "x^3-x-1"` for certified isolating intervals. The library also handles polynomial and rational sign charts, conics that admit polynomial substitution, quadratic optimization over convex polygons, and Euler line and nine-point circle constructions. See the [Korean guide](GUIDE.ko.md) for examples and scope.


### 0.8.0 | Factoring and triangle proofs

```python
import mith as m
print(m.explain("(x-1)(x^2-2)=0"))
factors = m.factor_polynomial("(2x-1)^2(x+3)")
print(factors.roots)
```

Mith uses the rational root theorem and synthetic division to extract linear factors. It solves the remaining factor when its degree is at most two. A partial solution includes the unsolved factor. The coordinate geometry API finds SSS triangle correspondences and constructs a perpendicular altitude from a specified vertex. See the [Korean guide](GUIDE.ko.md).


### 0.7.0 | Worked algebra and geometry

Read the [Korean guide](GUIDE.ko.md) for worked examples and limits.

```python
import mith as m
print(m.explain("x+y=7", "xy=10"))
print(m.solve("x^2+y^2=25", "(x-6)^2+y^2=25"))
print(m.optimize("3x+4y", "x^2+y^2=25", goal="max"))
print(m.Circle(m.Point(0,0), 5).contacts(m.Point(13,0)))
```

The plane solver eliminates common quadratic terms and substitutes a line into the remaining constraints. It retains exact rational and quadratic irrational coordinates and checks candidates against every input equation. Unsupported conic systems raise NotImplementedError. Use expressions in x and y. Results include Korean explanations.

From Curiosity to Legend.

Experimental mathematical toolkit by MIA Foundation. No runtime dependencies.

```python
from mith import *
print(is_odd(997))
print(crt([(1,2),(3,7),(5,11)]))
f = Polynomial([-6,11,-6,1])
print(f.is_factor(2))
print(f.differentiate())
print(f.definite_integral(0,1))
```

Polynomial coefficients are ascending by degree. `remainder(a)` and `is_factor(a)` refer to division by x-a. `factorize` factors integers, not polynomials. Prime testing uses deterministic Miller-Rabin below 2**64; larger inputs retain an exact trial-division fallback. Factoring still uses trial division for composites. Integration is exact for polynomials; Simpson integration is approximate and has no automatic error bound. Polynomial expression parsing is supported; general symbolic calculus is not.

Local install: `python -m pip install .`
Tests: `python -m unittest discover -s tests -v`
Build: `python -m pip install build twine` then `python -m build` and `python -m twine check dist/*`.

## Reasoning (0.2.0)

```python
from mith import Problem
p = Problem().define('f(x) = x^3 + a*x^2 + b*x + 6')
p.assume('x-1 is a factor of f(x)').assume('x-2 is a factor of f(x)')
p.find('a', 'b')
print(p.solve())
```

Supports exact rational linear inference in unknown coefficients, factor and remainder conditions, Gaussian elimination, and verification against original conditions. Explicit multiplication is required. This is a bounded rule-based solver, not a general theorem prover. No eval or external runtime dependencies.

## Geometry (0.3.0)

Exact rational coordinate geometry with explicit theorem traces.

```python
from mith import Point, Line, solve_distance, intersect_lines, circumcenter
print(solve_distance(3, 5)) # |x-3|=5
print(intersect_lines(Line(1,1,3), Line(1,-1,0)))
print(circumcenter(Point(0,0), Point(3,0), Point(0,4)))
```

Lines use ax + by = c. Geometry is currently a separate API, not automatic routing from Problem or natural language. Distances are squared to preserve exact rational values.

## v0.4.0: hybrid mathematics

```python
from mith import prime, sqrt, geometric_arithmetic, circular_mod
print(prime.find_next(997))
print(prime.distribution(1, 100))
print(prime.zeta(2)) # truncated series and analytic tail bound (excludes floating rounding)
print(sqrt(7).bounds(30)) # certified rational interval
print(sqrt(7).geometry) # semicircle construction
print(geometric_arithmetic(2, 3, 'multiply'))
print(circular_mod(-17, 5))
```

Prime enumeration uses an exact segmented sieve, not Riemann hypothesis or zeta zeros. The prime number theorem estimate is asymptotic, not a guaranteed interval. Zeta supports only Re(s)>1. Geometry is represented by exact coordinates; arithmetic uses rational algebra underneath. Real square roots use integer square root to certify decimal-grid bounds. No automatic strategy dispatcher yet.

## v0.5.0: compact API

```python
import mith as m
m.prime(997)
m.div(7, 3)
m.solve('|x-3|=5')
m.solve('x^2-5x+6=0')
m.diff('x^3+2x')
m.integ('x^2', 0, 3)
```

Legacy functions remain; `prime` is a callable facade exposing the former module functions. `solve` handles real rational linear/quadratic roots and affine absolute-value equations. Polynomial parsing supports bounded integer powers and rational coefficients, not arbitrary functions. Indefinite integration returns a polynomial with zero integration constant. General proofs, automatic strategy optimization, memory controls, irrational quadratic roots, polynomial factorization, and general limits are not implemented. Prime estimates are not exact counts; RH is not used as a primality test.

## 0.6.0

- Deterministic Miller–Rabin for integers below 2**64; exact but potentially slow fallback above that range.
- Fast doubling Fibonacci and exponentiation by squaring in the polynomial parser.
- Exact real irrational quadratic roots with rational bounds and symbolic verification.
- Parser AST and coefficient limits (not a sandbox or a hard resource quota).
- Absolute-value equation verification.

```python
import mith as m
roots = m.solve('x^2-2=0')
for x in roots:
    print(x, float(x), m.verify('x^2-2=0', x))
```

No RH-dependent prime certification, complex quadratic roots, or general symbolic solving is implemented.
