"""Rational matrices, coordinate maps and Gaussian elimination."""
from dataclasses import dataclass
from fractions import Fraction

from .core import Space
from .serialization import Serializable


def row_reduce(rows, columns, *, trace=None):
    """Reduce copies of the rows, selecting pivots from the given columns."""
    reduced = [list(row) for row in rows]
    pivots = []
    for column in range(columns):
        index = len(pivots)
        pivot = next((i for i in range(index, len(reduced)) if reduced[i][column]), None)
        if pivot is None:
            continue
        if index != pivot:
            reduced[index], reduced[pivot] = reduced[pivot], reduced[index]
            if trace is not None:
                trace.append(RowOperation("swap", index, pivot, Fraction(1)))
        row = reduced[index]
        divisor = row[column]
        if divisor != 1:
            reduced[index] = row = [value/divisor for value in row]
            if trace is not None:
                trace.append(RowOperation("scale", index, index, 1/divisor))
        for i, other in enumerate(reduced):
            if i != index and other[column]:
                scale = other[column]
                reduced[i] = [a-scale*b for a, b in zip(other, row)]
                if trace is not None:
                    trace.append(RowOperation("add", i, index, -scale))
        pivots.append(column)
    return reduced, tuple(pivots)


@dataclass(frozen=True)
class RowOperation(Serializable):
    rule: str
    target: int
    source: int
    factor: Fraction


@dataclass(frozen=True)
class Matrix(Serializable):
    rows: tuple

    def __post_init__(self):
        rows = tuple(tuple(Fraction(value) for value in row) for row in self.rows)
        if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("Expected a nonempty rectangular matrix")
        object.__setattr__(self, "rows", rows)

    @property
    def shape(self):
        return len(self.rows), len(self.rows[0])

    def apply(self, coordinates):
        coordinates = tuple(Fraction(value) for value in coordinates)
        if len(coordinates) != self.shape[1]:
            raise ValueError("Coordinate dimension mismatch")
        return tuple(sum(a*b for a, b in zip(row, coordinates)) for row in self.rows)

    def __matmul__(self, other):
        if not isinstance(other, Matrix):
            return NotImplemented
        columns = tuple(self.apply(column) for column in zip(*other.rows))
        return Matrix(tuple(zip(*columns)))

    def rref(self):
        rows, pivots = row_reduce(self.rows, self.shape[1])
        return Matrix(rows), pivots

    def linear_transform(self, source=None, target=None):
        m, n = self.shape
        return LinearTransform(self,
                               source or Space(tuple(f"x{i+1}" for i in range(n)), "rational"),
                               target or Space(tuple(f"y{i+1}" for i in range(m)), "rational"))


@dataclass(frozen=True)
class LinearTransform(Serializable):
    matrix: Matrix
    source: Space
    target: Space

    def __post_init__(self):
        if (len(self.target.variables), len(self.source.variables)) != self.matrix.shape:
            raise ValueError("Coordinate space dimensions must match matrix shape")
        if self.source.field != "rational" or self.target.field != "rational":
            raise NotImplementedError("The current linear map evaluates rational coordinates")

    def __call__(self, coordinates):
        return self.matrix.apply(coordinates)

    def to_matrix(self):
        """Return coefficients in the declared coordinate order."""
        return self.matrix
