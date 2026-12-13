"""Checked instances of incidence, order and parallel axioms in the rational plane."""
from dataclasses import dataclass
from enum import Enum

from .constructions import parallel_through
from .geometry import Line, Point
from .geometry_deduction import (CoincidentLines, GeometryDeduction, GeometryProofStep,
                                 LineRelation, PointOnLine)
from .reasoning import Step
from .serialization import Serializable, encode
from .verification import verify_plane_axiom


class PlaneAxiom(str, Enum):
    LINE_THROUGH_POINTS = "line_through_distinct_points"
    POINTS_ON_LINE = "distinct_points_on_line"
    NONCOLLINEAR_FRAME = "noncollinear_points_exist"
    SEGMENT_EXTENSION = "segment_can_be_extended"
    PLAYFAIR = "playfair_parallel"


@dataclass(frozen=True)
class AxiomInstance(Serializable):
    axiom: PlaneAxiom
    inputs: tuple
    answer: object
    steps: tuple[Step, ...]

    def verify(self):
        """Check the instance's hypotheses and exact coordinate witness."""
        return verify_plane_axiom(self)

    def to_dict(self):
        return {**encode(self), "verification": self.verify().to_dict()}

    def prove_unique(self, candidate):
        """Check that another witness describes the same geometric line."""
        if not isinstance(candidate, Line):
            raise TypeError("Uniqueness applies to candidate Line objects")
        if self.axiom not in (PlaneAxiom.LINE_THROUGH_POINTS, PlaneAxiom.PLAYFAIR):
            raise NotImplementedError("This existence instance does not assert a unique witness")
        witness = self.answer
        if not self.verify():
            raise ValueError("The initial axiom instance must have a verified witness")
        goal = CoincidentLines(witness, candidate)
        if self.axiom == PlaneAxiom.LINE_THROUGH_POINTS:
            a, b = self.inputs
            facts = (PointOnLine(a, witness), PointOnLine(b, witness),
                     PointOnLine(a, candidate), PointOnLine(b, candidate))
            rule = "two_points_determine_line"
        else:
            reference, point = self.inputs
            facts = (LineRelation(reference, "parallel", witness),
                     LineRelation(reference, "parallel", candidate),
                     PointOnLine(point, witness), PointOnLine(point, candidate))
            rule = "playfair_uniqueness"
        steps = tuple(GeometryProofStep(fact, "coordinates") for fact in facts)
        return GeometryDeduction(goal, (*steps, GeometryProofStep(goal, rule, (0, 1, 2, 3))))


class EuclideanPlane:
    """Instantiate selected Euclidean axioms with exact rational coordinates."""

    def line_through(self, a, b):
        if not isinstance(a, Point) or not isinstance(b, Point) or a == b:
            raise ValueError("Expected two distinct points")
        return AxiomInstance(PlaneAxiom.LINE_THROUGH_POINTS, (a, b), Line.through(a, b), (
            Step("결합 공리", "서로 다른 두 점을 지나는 직선을 구성한다."),
        ))

    def points_on_line(self, line):
        if not isinstance(line, Line):
            raise TypeError("Expected a Line")
        if line.b:
            first, second = Point(0, line.c/line.b), Point(1, (line.c-line.a)/line.b)
        else:
            first, second = Point(line.c/line.a, 0), Point(line.c/line.a, 1)
        return AxiomInstance(PlaneAxiom.POINTS_ON_LINE, (line,), (first, second), (
            Step("결합 공리", "한 좌표에 서로 다른 두 유리수를 대입해 직선 위의 두 점을 구한다."),
        ))

    def noncollinear_frame(self):
        return AxiomInstance(PlaneAxiom.NONCOLLINEAR_FRAME, (),
                             (Point(0, 0), Point(1, 0), Point(0, 1)), (
            Step("평면의 결합 공리", "원점과 두 좌표축의 단위점을 고른다."),
        ))

    def extend_segment(self, a, b):
        if not isinstance(a, Point) or not isinstance(b, Point) or a == b:
            raise ValueError("Expected a nonzero segment AB")
        c = Point(2*b.x-a.x, 2*b.y-a.y)
        return AxiomInstance(PlaneAxiom.SEGMENT_EXTENSION, (a, b), c, (
            Step("순서 공리", "AB 방향을 따라 B에서 같은 변위를 한 번 더 적용한다."),
        ))

    def parallel_through(self, line, point):
        if not isinstance(line, Line) or not isinstance(point, Point):
            raise TypeError("Expected a Line and a Point")
        if line.contains(point):
            raise ValueError("Playfair's axiom requires a point outside the reference line")
        return AxiomInstance(PlaneAxiom.PLAYFAIR, (line, point), parallel_through(line, point), (
            Step("플레이페어 공리", "직선 밖의 점을 지나고 주어진 직선과 같은 방향인 직선을 구성한다."),
        ))
