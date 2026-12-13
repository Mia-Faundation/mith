"""Search checked line and point facts for a common-line proof."""
from collections import deque
from itertools import islice

from .geometry_deduction import (CoincidentLines, CollinearPoints, GeometryDeduction,
                                 GeometryProofStep, LineRelation, PointOnLine,
                                 _coordinate_fact, _MAX_FACTS, _MAX_STEPS)

_MAX_TRANSFERS = 6


def prove_collinearity_from_facts(goal, facts, *, max_transfers=_MAX_TRANSFERS):
    """Find a shared line using declared incidences and parallel-line facts."""
    if not isinstance(goal, CollinearPoints):
        raise TypeError("Expected a CollinearPoints goal")
    if type(max_transfers) is not int or not 0 <= max_transfers <= _MAX_TRANSFERS:
        raise ValueError(f"Expected a transfer budget from 0 to {_MAX_TRANSFERS}")
    facts = tuple(islice(facts, _MAX_FACTS+1))
    if len(facts) > _MAX_FACTS:
        raise ValueError(f"At most {_MAX_FACTS} geometric facts are supported")
    incidence, graph = _fact_graph(facts)
    reachable = [_reachable(incidence.get(point, ()), graph, max_transfers)
                 for point in goal.points]
    common = [line for line in reachable[0] if all(line in paths for paths in reachable[1:])]
    if not common:
        return GeometryDeduction(goal, ())
    line = min(common, key=lambda candidate: sum(len(paths[candidate][1]) for paths in reachable))
    paths = tuple(paths[line] for paths in reachable)
    return GeometryDeduction(goal, _record(goal, paths))


def _fact_graph(facts):
    incidence, by_line, parallel = {}, {}, []
    for fact in facts:
        if isinstance(fact, PointOnLine) and fact.line.contains(fact.point):
            incidence.setdefault(fact.point, []).append(fact.line)
            by_line.setdefault(fact.line, {})[fact.point] = fact
        elif isinstance(fact, LineRelation) and _coordinate_fact(fact):
            if fact.relation == "parallel":
                parallel.append(fact)
        else:
            raise ValueError("Supplied facts must hold at their exact coordinates")
    graph = {}
    for fact in parallel:
        a, b = by_line.get(fact.first, {}), by_line.get(fact.second, {})
        shared = next((point for point in a if point in b), None)
        if shared is not None:
            certificate = fact, a[shared], b[shared]
            graph.setdefault(fact.first, []).append((fact.second, certificate))
            graph.setdefault(fact.second, []).append((fact.first, certificate))
    return incidence, graph


def _reachable(initial, graph, budget):
    paths = {line: (line, ()) for line in initial}
    queue = deque(paths)
    while queue:
        line = queue.popleft()
        start, path = paths[line]
        if len(path) >= budget:
            continue
        for other, certificate in graph.get(line, ()):
            if other not in paths:
                paths[other] = start, (*path, (other, certificate))
                queue.append(other)
    return paths


def _record(goal, paths):
    steps, recorded = [], {}

    def add(claim, rule, premises=()):
        if claim not in recorded:
            recorded[claim] = len(steps)
            steps.append(GeometryProofStep(claim, rule, premises))
        return recorded[claim]

    witnesses = []
    for point, (start, path) in zip(goal.points, paths):
        incidence = add(PointOnLine(point, start), "coordinates")
        for line, facts in path:
            prerequisites = tuple(add(fact, "coordinates") for fact in facts)
            parallel, _, _ = facts
            same = add(CoincidentLines(parallel.first, parallel.second),
                       "parallel_shared_point", prerequisites)
            incidence = add(PointOnLine(point, line), "transfer_incidence", (incidence, same))
        witnesses.append(incidence)
    add(goal, "common_line", tuple(witnesses))
    return tuple(steps) if len(steps) <= _MAX_STEPS else ()
