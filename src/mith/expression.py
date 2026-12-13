"""Immutable, exact syntax trees for real scalar expressions."""
import ast
import keyword
from dataclasses import dataclass
from fractions import Fraction

from .polynomial import Polynomial
from .serialization import Serializable


@dataclass(frozen=True, eq=False)
class Expression(Serializable):
    operator: str
    operands: tuple

    def __post_init__(self):
        op, args = self.operator, tuple(self.operands)
        object.__setattr__(self, "operands", args)
        if op == "pi" and not args:
            return
        if op == "rational" and len(args) == 1 and isinstance(args[0], Fraction):
            return
        if op == "algebraic" and len(args) == 1:
            from .algebraic_geometry import QuadraticNumber
            from .multiquadratic import MultiquadraticNumber

            if isinstance(args[0], (QuadraticNumber, MultiquadraticNumber)):
                return
        if op == "symbol" and len(args) == 1 and isinstance(args[0], str):
            name = args[0]
            if name.isidentifier() and not keyword.iskeyword(name) and name != "pi":
                return
        if len(args) == (1 if op in ("sin", "cos") else 2) and all(isinstance(a, Expression) for a in args):
            if op in ("sin", "cos", "add", "mul"):
                return
            if op == "pow" and args[1].operator == "rational":
                exponent, = args[1].operands
                if exponent.denominator == 1 and 0 <= exponent <= 64:
                    return
        raise ValueError("Invalid expression node")

    def __eq__(self, other):
        if not isinstance(other, Expression):
            return NotImplemented
        return (self.operator, self.operands) == (other.operator, other.operands)

    def __hash__(self):
        return hash((self.operator, self.operands))

    @staticmethod
    def parse(source):
        """Parse explicit arithmetic, identifiers, pi, sin, cos and exact square roots."""
        if len(source) > 2048 or "#" in source:
            raise ValueError("Expected a short expression without comments")
        try:
            tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
        except (SyntaxError, RecursionError) as exc:
            raise ValueError("Invalid expression") from exc
        if sum(1 for _ in ast.walk(tree)) > 256:
            raise ValueError("Expression complexity limit")
        return _read(tree.body)

    def __add__(self, other):
        return _node("add", self, as_expression(other))

    def __radd__(self, other):
        return as_expression(other) + self

    def __neg__(self):
        return _node("mul", as_expression(-1), self)

    def __sub__(self, other):
        return self + -as_expression(other)

    def __rsub__(self, other):
        return as_expression(other) - self

    def __mul__(self, other):
        return _node("mul", self, as_expression(other))

    def __rmul__(self, other):
        return as_expression(other) * self

    def __truediv__(self, other):
        denominator = as_expression(other)
        if denominator.operator not in ("rational", "algebraic"):
            raise NotImplementedError("Division requires an exact constant denominator")
        return self * (1 / denominator.exact_value)

    def __pow__(self, power):
        exponent = as_expression(power)
        if (exponent.operator != "rational" or exponent.operands[0].denominator != 1
                or not 0 <= exponent.operands[0] <= 64):
            raise NotImplementedError("Expected an integer exponent from 0 to 64")
        return _node("pow", self, exponent)

    @property
    def exact_value(self):
        """Return the exact scalar for a folded rational or radical constant."""
        if self.operator not in ("rational", "algebraic"):
            raise NotImplementedError("The expression is not an evaluated exact scalar")
        return self.operands[0]

    @property
    def free_symbols(self):
        if self.operator == "symbol":
            return frozenset(self.operands)
        return frozenset().union(*(child.free_symbols for child in self.operands
                                  if isinstance(child, Expression)))

    def subs(self, **values):
        """Simultaneously substitute exact values or expressions by name."""
        if self.operator == "symbol":
            return as_expression(values[self.operands[0]]) if self.operands[0] in values else self
        children = tuple(child.subs(**values) for child in self.operands
                         if isinstance(child, Expression))
        return _node(self.operator, *children) if children else self

    def differentiate(self, variable):
        name = _variable_name(variable)
        op = self.operator
        if op == "symbol":
            return as_expression(int(self.operands[0] == name))
        if op in ("rational", "algebraic", "pi"):
            return as_expression(0)
        a, *rest = self.operands
        da = a.differentiate(name)
        if op == "sin":
            return cos(a)*da
        if op == "cos":
            return -sin(a)*da
        b, = rest
        if op == "pow":
            n, = b.operands
            return n*a**(n-1)*da if n else as_expression(0)
        db = b.differentiate(name)
        return da+db if op == "add" else da*b+a*db

    def coefficients(self, variables, *, degree=32):
        """Return a sparse rational polynomial keyed by exponent tuples."""
        names = tuple(_variable_name(v) for v in variables)
        if len(set(names)) != len(names) or not 0 <= degree <= 128:
            raise ValueError("Expected distinct variables and a degree limit from 0 to 128")
        return _coefficients(self, names, degree)

    def expand(self, *variables, degree=32):
        """Return a deterministic sum of rational monomials."""
        names = tuple(_variable_name(v) for v in variables) or tuple(sorted(self.free_symbols))
        terms = self.coefficients(names, degree=degree)
        expanded = as_expression(0)
        for powers in sorted(terms, key=lambda key: (sum(key), key), reverse=True):
            term = as_expression(terms[powers])
            for name, power in zip(names, powers):
                if power:
                    term *= Symbol(name)**power
            expanded += term
        return expanded

    def polynomial(self, variable="x", *, degree=128):
        terms = self.coefficients((variable,), degree=degree)
        largest = max((key[0] for key in terms), default=0)
        return Polynomial(terms.get((i,), 0) for i in range(largest+1))

    def __str__(self):
        op, args = self.operator, self.operands
        if op == "pi":
            return "pi"
        if op in ("rational", "algebraic", "symbol"):
            return str(args[0])
        if op in ("sin", "cos"):
            return f"{op}({args[0]})"
        symbol = {"add": "+", "mul": "*", "pow": "^"}[op]
        return f"({args[0]} {symbol} {args[1]})"


@dataclass(frozen=True, init=False, eq=False)
class Symbol(Expression):
    """A real variable identified by its spelling."""
    def __init__(self, name):
        if not isinstance(name, str) or not name.isidentifier() or keyword.iskeyword(name) or name == "pi":
            raise ValueError("Expected a variable identifier other than pi")
        super().__init__("symbol", (name,))


PI = Expression("pi", ())


def symbols(names):
    """Create a tuple of symbols from whitespace-separated names."""
    return tuple(Symbol(name) for name in names.split())


def as_expression(value):
    if isinstance(value, Expression):
        return value
    if isinstance(value, str):
        return Expression.parse(value)
    if type(value) is int or isinstance(value, Fraction):
        rational = Fraction(value)
        if max(rational.numerator.bit_length(), rational.denominator.bit_length()) > 16384:
            raise ValueError("Coefficient size limit")
        return Expression("rational", (rational,))
    from .algebraic_geometry import QuadraticNumber
    from .hybrid import Radical
    from .multiquadratic import MultiquadraticNumber
    from .quadratic import QuadraticRoot

    if isinstance(value, (QuadraticNumber, MultiquadraticNumber, QuadraticRoot, Radical)):
        number = MultiquadraticNumber.from_exact(value)
        if any(max(term.numerator.bit_length(), term.denominator.bit_length()) > 16384
               for pair in number.terms for term in pair):
            raise ValueError("Coefficient size limit")
        folded = number.exact
        return as_expression(folded) if isinstance(folded, Fraction) else Expression("algebraic", (folded,))
    raise TypeError("Expected an expression, expression string or exact scalar")


def _variable_name(variable):
    if isinstance(variable, Symbol):
        return variable.operands[0]
    return Symbol(variable).operands[0]


def _node(op, *args):
    if op in ("sin", "cos"):
        if args[0] == as_expression(0):
            return as_expression(int(op == "cos"))
        return Expression(op, args)
    a, b = args
    zero, one = as_expression(0), as_expression(1)
    if op == "add" and zero in args:
        return b if a == zero else a
    if op == "mul" and (zero in args or one in args):
        return zero if zero in args else b if a == one else a
    if op == "pow" and b in (zero, one):
        return one if b == zero else a
    if a.operator == b.operator == "rational":
        left, right = a.operands[0], b.operands[0]
        if op == "pow":
            if max(left.numerator.bit_length(), left.denominator.bit_length())*int(right) > 16385:
                raise ValueError("Coefficient size limit")
            return as_expression(left**int(right))
        return as_expression(left+right if op == "add" else left*right)
    if a.operator in ("rational", "algebraic") and b.operator in ("rational", "algebraic"):
        left, right = a.exact_value, b.exact_value
        if op == "pow":
            return as_expression(left**int(right))
        return as_expression(left+right if op == "add" else left*right)
    return Expression(op, args)


def sin(value):
    return _node("sin", as_expression(value))


def cos(value):
    return _node("cos", as_expression(value))


def _read(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return as_expression(node.value)
    if isinstance(node, ast.Name):
        return PI if node.id == "pi" else Symbol(node.id)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        operand = _read(node.operand)
        return -operand if isinstance(node.op, ast.USub) else operand
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1 and not node.keywords:
        if node.func.id in ("sin", "cos"):
            return _node(node.func.id, _read(node.args[0]))
        if node.func.id == "sqrt":
            from .algebraic_geometry import QuadraticNumber

            value = _read(node.args[0]).exact_value
            if not isinstance(value, (Fraction, QuadraticNumber)):
                raise NotImplementedError("This exact square root is outside the supported forms")
            return as_expression(QuadraticNumber.from_exact(value).sqrt())
    if isinstance(node, ast.BinOp):
        operators = {ast.Add: Expression.__add__, ast.Sub: Expression.__sub__,
                     ast.Mult: Expression.__mul__, ast.Div: Expression.__truediv__,
                     ast.Pow: Expression.__pow__}
        operation = operators.get(type(node.op))
        if operation:
            return operation(_read(node.left), _read(node.right))
    raise ValueError("Unsupported symbolic syntax")


def _product(a, b, degree):
    if len(a)*len(b) > 32768:
        raise ValueError("Polynomial expansion budget exceeded")
    result = {}
    for left, u in a.items():
        for right, v in b.items():
            powers = tuple(x+y for x, y in zip(left, right))
            if sum(powers) > degree:
                raise ValueError("Polynomial degree limit")
            result[powers] = result.get(powers, 0)+u*v
    return _checked_terms(result)


def _checked_terms(terms):
    if any(max(c.numerator.bit_length(), c.denominator.bit_length()) > 16384
           for c in terms.values()):
        raise ValueError("Coefficient size limit")
    return {key: value for key, value in terms.items() if value}


def _coefficients(expr, names, degree):
    op, args = expr.operator, expr.operands
    zero = (0,)*len(names)
    if op == "rational":
        return {zero: args[0]} if args[0] else {}
    if op == "symbol" and args[0] in names:
        if not degree:
            raise ValueError("Polynomial degree limit")
        return {tuple(int(v == args[0]) for v in names): Fraction(1)}
    if op not in ("add", "mul", "pow"):
        raise NotImplementedError(f"Cannot represent {expr} as a rational polynomial in {names}")
    a, b = (_coefficients(child, names, degree) for child in args)
    if op == "mul":
        return _product(a, b, degree)
    if op == "add":
        for key, value in b.items():
            a[key] = a.get(key, 0)+value
        return _checked_terms(a)
    result = {zero: Fraction(1)}
    for _ in range(int(b.get(zero, 0))):
        result = _product(result, a, degree)
    return result
