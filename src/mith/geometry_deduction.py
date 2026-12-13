"""Bounded deduction and certificate replay for exact plane line directions."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

from .geometry import Line, Point
from .serialization import Serializable
from .verification import Check, Verification

_PARITY = {"parallel": 0, "perpendicular": 1}
_RELATION = ("parallel", "perpendicular")
_MAX_FACTS = 128
_MAX_DEPTH = 32
_MAX_STEPS = 3*_MAX_DEPTH


@dataclass(frozen=True)
class LineRelation(Serializable):
    first: Line
    relation: str
    second: Line

    def __post_init__(self):
        if not isinstance(self.first, Line) or not isinstance(self.second, Line):
            raise TypeError("Line direction claims require two valid Line objects")
        if self.relation not in _PARITY:
            raise ValueError("Expected parallel or perpendicular")

    @property
    def parity(self):
        return _PARITY[self.relation]

    def reversed(self):
        return LineRelation(self.second, self.relation, self.first)


@dataclass(frozen=True)
class PointOnLine(Serializable):
    point: Point
    line: Line

    def __post_init__(self):
        if not isinstance(self.point, Point) or not isinstance(self.line, Line):
            raise TypeError("Incidence requires a Point and a Line")


@dataclass(frozen=True)
class CoincidentLines(Serializable):
    first: Line
    second: Line

    def __post_init__(self):
        if not isinstance(self.first, Line) or not isinstance(self.second, Line):
            raise TypeError("Coincidence requires two Lines")


@dataclass(frozen=True)
class CollinearPoints(Serializable):
    first: Point
    second: Point
    third: Point

    @property
    def points(self):
        return self.first, self.second, self.third

    def __post_init__(self):
        if any(not isinstance(point, Point) for point in self.points):
            raise TypeError("Collinearity requires three Points")


GeometryClaim = LineRelation | PointOnLine | CoincidentLines | CollinearPoints


@dataclass(frozen=True)
class GeometryProofStep(Serializable):
    conclusion: GeometryClaim
    rule: str
    premises: tuple[int, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "premises", tuple(self.premises))


@dataclass(frozen=True)
class GeometryDeduction(Serializable):
    goal: GeometryClaim
    steps: tuple[GeometryProofStep, ...]

    def __post_init__(self):
        object.__setattr__(self, "steps", tuple(self.steps))

    def verify(self):
        return check_geometry_deduction(self.goal, self.steps)

    def to_dict(self):
        return {**super().to_dict(), "verification": self.verify().to_dict()}


def _coordinate_fact(claim):
    a, b = claim.first, claim.second
    if claim.relation == "parallel":
        return a.a*b.b == a.b*b.a
    return a.a*b.a+a.b*b.b == 0


def _compose(first, second):
    return LineRelation(first.first, _RELATION[first.parity ^ second.parity], second.second)


def _check_rule(step, premises):
    claim = step.conclusion
    if step.rule == "coordinates" and not premises:
        if isinstance(claim, PointOnLine):
            return claim.line.contains(claim.point)
        return isinstance(claim, LineRelation) and _coordinate_fact(claim)
    if step.rule == "two_points_determine_line" and len(premises) == 4:
        if not all(isinstance(p, PointOnLine) for p in premises):
            return False
        a, b, c, d = premises
        return (a.point == c.point and b.point == d.point and a.point != b.point
                and a.line == b.line and c.line == d.line
                and claim == CoincidentLines(a.line, c.line))
    if step.rule == "playfair_uniqueness" and len(premises) == 4:
        first, second, a, b = premises
        return (isinstance(first, LineRelation) and isinstance(second, LineRelation)
                and isinstance(a, PointOnLine) and isinstance(b, PointOnLine)
                and first.relation == second.relation == "parallel"
                and first.first == second.first and first.second == a.line
                and second.second == b.line and a.point == b.point
                and not first.first.contains(a.point)
                and claim == CoincidentLines(a.line, b.line))
    if step.rule == "parallel_shared_point" and len(premises) == 3:
        parallel, first, second = premises
        return (isinstance(parallel, LineRelation) and parallel.relation == "parallel"
                and isinstance(first, PointOnLine) and isinstance(second, PointOnLine)
                and first.point == second.point
                and (parallel.first, parallel.second) == (first.line, second.line)
                and claim == CoincidentLines(first.line, second.line))
    if step.rule == "transfer_incidence" and len(premises) == 2:
        incidence, coincidence = premises
        if not isinstance(incidence, PointOnLine) or not isinstance(coincidence, CoincidentLines):
            return False
        if incidence.line == coincidence.first:
            return claim == PointOnLine(incidence.point, coincidence.second)
        return (incidence.line == coincidence.second
                and claim == PointOnLine(incidence.point, coincidence.first))
    if step.rule == "common_line" and len(premises) == 3 and isinstance(claim, CollinearPoints):
        return (all(isinstance(p, PointOnLine) for p in premises)
                and len({p.line for p in premises}) == 1
                and tuple(p.point for p in premises) == claim.points)
    if step.rule == "reflexivity" and not premises:
        return isinstance(claim, LineRelation) and claim.first == claim.second and claim.relation == "parallel"
    if step.rule == "symmetry" and len(premises) == 1:
        return isinstance(premises[0], LineRelation) and claim == premises[0].reversed()
    if step.rule == "compose_directions" and len(premises) == 2:
        first, second = premises
        return (isinstance(first, LineRelation) and isinstance(second, LineRelation)
                and first.second == second.first and claim == _compose(first, second))
    return False


def check_geometry_deduction(goal, steps):
    """Replay a proof using only coordinate leaves and direction composition."""
    if not steps:
        return Verification((Check("deduction_available", None),))
    if len(steps) > _MAX_STEPS:
        return Verification((Check("deduction_budget", False, (_MAX_STEPS,)),))
    proven = []
    for index, step in enumerate(steps):
        if (not isinstance(step, GeometryProofStep) or not isinstance(step.conclusion, GeometryClaim)
                or len(step.premises) > 4
                or any(type(p) is not int or not 0 <= p < index for p in step.premises)):
            return Verification((Check("premises", False, (index,)),))
        if not _check_rule(step, tuple(proven[p] for p in step.premises)):
            return Verification((Check("direction_rule", False, (index, step.rule)),))
        proven.append(step.conclusion)
    return Verification((Check("direction_rules", True, (len(proven),)),
                         Check("conclusion", proven[-1] == goal)))


def prove_line_relation(goal, facts, *, max_depth=_MAX_DEPTH, strategy="forward"):
    """Search verified direction facts for a shortest proof of a plane line relation."""
    if not isinstance(goal, LineRelation):
        raise TypeError("Expected a LineRelation goal")
    if type(max_depth) is not int or not 1 <= max_depth <= _MAX_DEPTH:
        raise ValueError(f"Expected a depth budget from 1 to {_MAX_DEPTH}")
    if strategy not in ("forward", "backward", "shortest"):
        raise ValueError("Expected forward, backward or shortest")
    # Limit the read as well as the search, even for a generator of facts.
    from itertools import islice

    facts = tuple(islice(facts, _MAX_FACTS+1))
    if len(facts) > _MAX_FACTS:
        raise ValueError(f"At most {_MAX_FACTS} geometric facts are supported")
    graph = {}
    for claim in facts:
        if not isinstance(claim, LineRelation) or not _coordinate_fact(claim):
            raise ValueError("Each supplied line fact must hold at its exact coordinates")
        graph.setdefault(claim.first, []).append((claim, False))
        graph.setdefault(claim.second, []).append((claim, True))
    if goal.first == goal.second and not goal.parity:
        return GeometryDeduction(goal, (GeometryProofStep(goal, "reflexivity"),))
    if strategy == "backward":
        path = _find_path(goal.reversed(), graph, max_depth)
        path = tuple((claim, not reverse) for claim, reverse in reversed(path))
    elif strategy == "shortest":
        path = _find_shortest_proof(goal, graph, max_depth)
    else:
        path = _find_path(goal, graph, max_depth)
    return GeometryDeduction(goal, _replay_path(path))


def _find_path(goal, graph, max_depth):
    queue = deque([(goal.first, 0, ())])
    visited = {(goal.first, 0)}
    while queue:
        line, parity, path = queue.popleft()
        if (line, parity) == (goal.second, goal.parity):
            return path
        if len(path) >= max_depth:
            continue
        for fact, reverse in graph.get(line, ()):
            target = fact.first if reverse else fact.second
            state = target, parity ^ fact.parity
            if state not in visited:
                visited.add(state)
                queue.append((*state, (*path, (fact, reverse))))
    return ()


def _find_shortest_proof(goal, graph, max_depth):
    sequence = count()
    queue = [(-1, next(sequence), goal.first, 0, ())]
    best = {(goal.first, 0, 0): -1}
    while queue:
        cost, _, line, parity, path = heappop(queue)
        depth = len(path)
        if cost != best[line, parity, depth]:
            continue
        if (line, parity) == (goal.second, goal.parity):
            return path
        if depth >= max_depth:
            continue
        for fact, reverse in graph.get(line, ()):
            target = fact.first if reverse else fact.second
            direction, total = parity ^ fact.parity, cost+2+int(reverse)
            key = target, direction, depth+1
            if key not in best or total < best[key]:
                best[key] = total
                heappush(queue, (total, next(sequence), target, direction, (*path, (fact, reverse))))
    return ()


def _replay_path(path):
    steps = []
    previous = None
    for fact, reverse in path:
        steps.append(GeometryProofStep(fact, "coordinates"))
        edge = len(steps)-1
        if reverse:
            steps.append(GeometryProofStep(fact.reversed(), "symmetry", (edge,)))
            edge += 1
        if previous is not None:
            conclusion = _compose(steps[previous].conclusion, steps[edge].conclusion)
            steps.append(GeometryProofStep(conclusion, "compose_directions", (previous, edge)))
        previous = len(steps)-1
    return tuple(steps)
