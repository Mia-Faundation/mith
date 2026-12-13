"""Intersections when a conic gives one coordinate as a polynomial."""
from dataclasses import dataclass
from fractions import Fraction as F

from .serialization import Serializable
from .polynomial import Polynomial
from .reasoning import Step
from .real_roots import ZERO, RealRoot, _isolate, _division, _gcd


@dataclass(frozen=True)
class AlgebraicCoordinate(Serializable):
    parameter: RealRoot
    polynomial: Polynomial

    def bounds(self, digits=12):
        low, high = self.parameter.bounds(digits)
        left = right = F(0)
        for coefficient in reversed(self.polynomial.coefficients):
            products = (left*low, left*high, right*low, right*high)
            left, right = min(products)+coefficient, max(products)+coefficient
        return left, right

    def __float__(self):
        low, high = self.bounds(20)
        return float((low+high)/2)

    def __str__(self):
        from .analytic import _show
        names = ("", "t", *(f"t^{i}" for i in range(2, len(self.polynomial.coefficients))))
        return _show(self.polynomial.coefficients[::-1], names[:len(self.polynomial.coefficients)][::-1]) + " (t="+str(self.parameter)+")"


def _substitute(row, x, y):
    xx, xy, yy, dx, dy, constant = row
    return sum((Polynomial([coefficient])*term for coefficient, term in
                zip((xx, xy, yy, dx, dy), (x*x, x*y, y*y, x, y))), Polynomial([constant]))


def intersect_graphs(rows, steps, reduced=()):
    from .analytic import Solution

    t = Polynomial([0, 1])
    for xx, xy, yy, dx, dy, constant in (*rows, *reduced):
        if not (xy or yy) and dy:
            x, y = t, Polynomial([-constant/dy, -dx/dy, -xx/dy])
            break
        if not (xx or xy) and dx:
            x, y = Polynomial([-constant/dx, -dy/dx, -yy/dx]), t
            break
    else:
        raise NotImplementedError("A conic must yield x or y as a polynomial")
    name, graph = ("y", y) if x is t else ("x", x)
    from .analytic import _show
    names = ("", "t", "t²")
    steps.append(Step("포물선 매개화", f"{name} = "+_show(
        graph.coefficients[::-1], names[:len(graph.coefficients)][::-1])))
    common = ZERO
    equations = [_substitute(row, x, y) for row in rows]
    for equation in equations:
        common = _gcd(common, equation)
    if common == ZERO:
        return Solution("infinite", (), tuple(steps))
    if any(_division(eq, common)[1] != ZERO for eq in equations):
        raise ArithmeticError("Substitution verification failed")
    roots = _isolate(common, 8)
    points = tuple((r if x is t else AlgebraicCoordinate(r, x),
                    r if y is t else AlgebraicCoordinate(r, y)) for r in roots)
    steps.extend((Step("대입 및 최대공약수", f"모든 조건의 공통근을 최고 {len(common.coefficients)-1}차 식으로 구한다."),
                  Step("슈투름 정리와 검산", f"원래 식을 모두 만족하는 실수 매개변수 {len(roots)}개를 인증했다.")))
    return Solution("solved" if points else "empty", points, tuple(steps))
