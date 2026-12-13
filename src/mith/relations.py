"""Declarative real equations, comparisons, functions and solution sets."""
import re
from dataclasses import dataclass

from .core import Space
from .expression import Expression, Symbol, as_expression, _variable_name
from .inequality import Interval
from .serialization import Serializable


@dataclass(frozen=True, init=False)
class Relation(Serializable):
    left: Expression
    operator: str
    right: Expression

    def __init__(self, left, operator, right):
        if operator not in ("=", "<", ">", "<=", ">=", "!="):
            raise ValueError("Unsupported relation")
        object.__setattr__(self, "left", as_expression(left))
        object.__setattr__(self, "operator", operator)
        object.__setattr__(self, "right", as_expression(right))

    @property
    def residual(self):
        return self.left-self.right

    def __str__(self):
        return f"{self.left} {self.operator} {self.right}"

    def holds(self, **coordinates):
        """Decide the relation at exact rational inputs."""
        import operator

        residual = self.residual.subs(**coordinates)
        if residual.operator != "rational":
            raise NotImplementedError("An exact rational residual is required")
        compare = {"=": operator.eq, "<": operator.lt, ">": operator.gt,
                   "<=": operator.le, ">=": operator.ge, "!=": operator.ne}
        return compare[self.operator](residual.operands[0], 0)


@dataclass(frozen=True, init=False)
class Equation(Relation):
    def __init__(self, left, right=None):
        if right is None:
            if not isinstance(left, str) or left.count("=") != 1:
                raise ValueError("Expected a single equality or two expressions")
            left, right = left.split("=")
        super().__init__(left, "=", right)

    def constraint(self, *axes):
        names = axes or tuple(sorted(self.left.free_symbols | self.right.free_symbols)) or ("x",)
        return Constraint(self, Space(names))

    def geometry(self):
        from .transform import geometry

        return geometry(self)

    def equivalent(self, other, *variables):
        """Test equality of rational polynomial equations up to nonzero scaling."""
        if not isinstance(other, Equation):
            return False
        names = variables or tuple(sorted(self.residual.free_symbols | other.residual.free_symbols))
        first = self.residual.coefficients(names)
        second = other.residual.coefficients(names)
        if first.keys() != second.keys():
            return False
        if not first:
            return True
        pivot = min(first)
        return all(value*second[pivot] == second[key]*first[pivot] for key, value in first.items())

    def solve(self, variable=None, *, digits=8):
        from .transform import solve_equation

        return solve_equation(self, variable, digits=digits)


@dataclass(frozen=True, init=False)
class Inequality(Relation):
    def __init__(self, left, operator=None, right=None):
        if operator is None:
            if not isinstance(left, str):
                raise ValueError("Expected a comparison string or two expressions and an operator")
            parts = re.split(r"(<=|>=|!=|<|>|≤|≥|≠)", left)
            if len(parts) != 3:
                raise ValueError("Expected a single comparison")
            left, operator, right = parts
        operator = {"≤": "<=", "≥": ">=", "≠": "!="}.get(operator, operator)
        if operator == "=":
            raise ValueError("Expected an inequality")
        super().__init__(left, operator, right)

    def feasible_region(self, *axes):
        names = axes or tuple(sorted(self.left.free_symbols | self.right.free_symbols)) or ("x",)
        return Constraint(self, Space(names)).region()

    def solve(self, variable="x", *, digits=8):
        from .inequality import inequality

        return inequality(self.residual.polynomial(variable), relation=self.operator, digits=digits)


@dataclass(frozen=True)
class Constraint(Serializable):
    relation: Relation
    space: Space

    def __post_init__(self):
        used = self.relation.left.free_symbols | self.relation.right.free_symbols
        if not used <= set(self.space.variables):
            raise ValueError("The space must name all free variables")

    def contains(self, *coordinates):
        if len(coordinates) != len(self.space.variables):
            raise ValueError("Coordinate dimension mismatch")
        bindings = tuple(as_expression(value) for value in coordinates)
        if any(value.operator != "rational" for value in bindings):
            raise NotImplementedError("This membership test requires rational coordinates")
        return self.relation.holds(**dict(zip(self.space.variables, bindings)))

    def region(self):
        return Set(self.space, constraint=self)


@dataclass(frozen=True)
class Set(Serializable):
    """An exact finite or implicitly defined set in a named space."""
    space: Space
    elements: tuple | None = None
    constraint: Constraint | None = None

    def __post_init__(self):
        if self.elements is None and self.constraint is None:
            raise ValueError("Provide elements or a defining constraint")
        if self.elements is not None:
            object.__setattr__(self, "elements", tuple(self.elements))
        if self.constraint is not None and self.constraint.space != self.space:
            raise ValueError("Constraint and set spaces must match")

    def contains(self, *coordinates):
        if len(coordinates) != len(self.space.variables):
            raise ValueError("Coordinate dimension mismatch")
        if self.constraint is not None:
            from .real_roots import RealRoot, ZERO

            if (len(coordinates) == 1 and isinstance(coordinates[0], RealRoot)
                    and isinstance(self.constraint.relation, Equation) and self.space.field == "real"):
                root, = coordinates
                polynomial = self.constraint.relation.residual.polynomial(self.space.variables[0])
                return polynomial == ZERO or root.is_root_of(polynomial)
            return self.constraint.contains(*coordinates)
        key = coordinates[0] if len(coordinates) == 1 else coordinates
        return key in self.elements

    def to_relation(self):
        """Recover the supplied defining relation, if retained."""
        if self.constraint is None:
            raise NotImplementedError("An arbitrary finite set has no retained defining relation")
        return self.constraint.relation


@dataclass(frozen=True, init=False)
class Function(Serializable):
    expression: Expression
    variable: str
    domain: Interval | None

    def __init__(self, expression, variable="x", *, domain=None):
        expression = as_expression(expression)
        name = _variable_name(variable)
        if not expression.free_symbols <= {name}:
            raise ValueError("A univariate function can have only its declared variable")
        if domain is not None:
            from fractions import Fraction

            for endpoint in (domain.lower, domain.upper):
                if endpoint is not None and not isinstance(endpoint, (int, Fraction)):
                    raise NotImplementedError("Function domains support rational endpoints")
            if (domain.lower is not None and domain.upper is not None
                    and (domain.lower > domain.upper or
                         (domain.lower == domain.upper and not (domain.lower_closed and domain.upper_closed)))):
                raise ValueError("Expected a nonempty interval")
        object.__setattr__(self, "expression", expression)
        object.__setattr__(self, "variable", name)
        object.__setattr__(self, "domain", domain)

    def __call__(self, value):
        if self.domain is not None:
            exact = as_expression(value)
            if exact.operator != "rational":
                raise NotImplementedError("Domain membership requires a rational input")
            value = exact.operands[0]
            lo, hi = self.domain.lower, self.domain.upper
            if ((lo is not None and (value < lo or value == lo and not self.domain.lower_closed))
                    or (hi is not None and (value > hi or value == hi and not self.domain.upper_closed))):
                raise ValueError("Input is outside the function domain")
        return self.expression.subs(**{self.variable: value})

    def differentiate(self):
        return Function(self.expression.differentiate(self.variable), self.variable, domain=self.domain)

    def graph(self, output="y"):
        return Graph(self, output)

    @classmethod
    def from_graph_equation(cls, equation, *, variable="x", output="y", domain=None):
        """Recover an explicit graph equation y=f(x) with its declared domain."""
        if variable == output:
            raise ValueError("Use different input and output axes")
        symbol = Symbol(output)
        for left, right in ((equation.left, equation.right), (equation.right, equation.left)):
            if left == symbol and output not in right.free_symbols:
                return cls(right, variable, domain=domain)
        raise NotImplementedError("The graph must explicitly define the output variable")

    def extrema(self):
        from .analysis import extrema

        domain = self.domain
        if domain is None or not (domain.lower_closed and domain.upper_closed) or None in (domain.lower, domain.upper):
            raise NotImplementedError("Global extrema require a closed bounded interval")
        return extrema(self.expression.polynomial(self.variable), domain.lower, domain.upper)


@dataclass(frozen=True)
class Graph(Serializable):
    function: Function
    output: str

    def __post_init__(self):
        Symbol(self.output)
        if self.output == self.function.variable:
            raise ValueError("Use different input and output axes")

    def to_function(self):
        return self.function

    @property
    def equation(self):
        return Equation(Symbol(self.output), self.function.expression)

    @property
    def domain(self):
        return self.function.domain

    def contains(self, x, y):
        actual, expected = self.function(x), as_expression(y)
        if actual == expected:
            return True
        difference = actual-expected
        if difference.operator != "rational":
            raise NotImplementedError("Cannot certify equality of these symbolic graph values")
        return not difference.operands[0]
