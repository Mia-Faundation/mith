"""Exact sign charts for real polynomial and rational inequalities."""
from dataclasses import dataclass
import operator
import re

from .serialization import Serializable
from .analytic import Solution
from .reasoning import Step
from .real_roots import ZERO, _isolate


@dataclass(frozen=True)
class Interval(Serializable):
    lower: object
    upper: object
    lower_closed: bool = False
    upper_closed: bool = False

    def __str__(self):
        if self.lower is not None and self.lower is self.upper and self.lower_closed and self.upper_closed:
            return "{"+str(self.lower)+"}"
        a = self.lower if self.lower is not None else "-∞"
        b = self.upper if self.upper is not None else "∞"
        return f"{'[' if self.lower_closed else '('}{a}, {b}{']' if self.upper_closed else ')'}"


_RELATIONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
              ">=": operator.ge, "!=": operator.ne}


def inequality(expression, *, denominator=None, relation=">=", digits=8):
    """Solve a comparison or numerator/denominator relation with zero."""
    from .api import poly
    from .polynomial import Polynomial

    if isinstance(expression, str):
        parts = re.split(r"(<=|>=|!=|<|>|≤|≥|≠)", expression)
        if len(parts) == 3:
            if denominator is not None:
                raise ValueError("Pass the numerator alone when using denominator")
            left, relation, right = parts
            relation = {"≤": "<=", "≥": ">=", "≠": "!="}.get(relation, relation)
            expression = poly(left)+Polynomial(-c for c in poly(right).coefficients)
        elif len(parts) != 1:
            raise ValueError("Expected a single comparison")
    if relation not in _RELATIONS:
        raise ValueError("Unsupported comparison")
    accept = _RELATIONS[relation]
    numerator = poly(expression)
    divisor = Polynomial([1]) if denominator is None else poly(denominator)
    if divisor == ZERO:
        raise ValueError("Denominator is identically zero")
    roots = _isolate(divisor if numerator == ZERO else numerator*divisor, digits)
    labels, included = [], []
    for i in range(len(roots)+1):
        if i == 0:
            sample = roots[0].lower-1 if roots else 0
        elif i == len(roots):
            sample = roots[-1].upper+1
        else:
            sample = (roots[i-1].upper+roots[i].lower)/2
        value = numerator(sample)/divisor(sample)
        sign = (value > 0)-(value < 0)
        included.append(accept(sign, 0))
        labels.append("+" if sign > 0 else "-" if sign < 0 else "0")
        if i < len(roots):
            allowed = not roots[i].is_root_of(divisor)
            included.append(allowed and accept(0, 0))
            labels.append("0" if allowed else "정의되지 않음")

    solution = []
    i = 0
    while i < len(included):
        if not included[i]:
            i += 1
            continue
        j = i
        while j+1 < len(included) and included[j+1]:
            j += 1
        left = roots[(i-1)//2] if i else None
        right = roots[j//2] if j < 2*len(roots) else None
        solution.append(Interval(left, right, bool(i%2), bool(j%2)))
        i = j+1
    steps = (Step("경계 분리", "분자와 분모가 0인 실수를 슈투름 정리로 구한다."),
             Step("부호표", "왼쪽부터 구간과 경계의 값은 " + ", ".join(labels)),
             Step("해 구간", "조건을 만족하는 구간을 합치고 분모가 0인 점을 제외한다."))
    return Solution("solved" if solution else "empty", tuple(solution), steps)
