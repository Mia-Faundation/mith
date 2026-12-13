"""A small independent checker for unconditional real polynomial identities."""
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count

from .relations import Equation
from .serialization import Serializable
from .verification import Check, Verification, VerificationStatus

_MAX_STEPS = 64
_MAX_LEMMAS = 16


@dataclass(frozen=True)
class ProofStep(Serializable):
    conclusion: Equation
    rule: str
    premises: tuple[int, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "premises", tuple(self.premises))


@dataclass(frozen=True)
class IdentityProof(Serializable):
    statement: Equation
    derivation: tuple[ProofStep, ...]

    def __post_init__(self):
        object.__setattr__(self, "derivation", tuple(self.derivation))

    @property
    def steps(self):
        return self.derivation

    def verify(self):
        return check_identity(self.statement, self.derivation)

    def to_dict(self):
        return {**super().to_dict(), "verification": self.verify().to_dict()}


def _rule_holds(step, previous):
    claim = step.conclusion
    if not isinstance(claim, Equation):
        return False
    if step.rule == "reflexivity":
        return not previous and claim.left == claim.right
    if step.rule == "polynomial_normalization":
        if previous:
            return False
        variables = sorted(claim.left.free_symbols | claim.right.free_symbols)
        return claim.left.coefficients(variables, degree=128) == claim.right.coefficients(
            variables, degree=128)
    if step.rule == "trig_congruence" and len(previous) == 1:
        premise, = previous
        operator = claim.left.operator
        return (operator in ("sin", "cos") and claim.right.operator == operator
                and claim.left.operands == (premise.left,)
                and claim.right.operands == (premise.right,))
    if step.rule == "symmetry" and len(previous) == 1:
        premise, = previous
        return (claim.left, claim.right) == (premise.right, premise.left)
    if step.rule == "transitivity" and len(previous) == 2:
        first, second = previous
        return (first.right == second.left
                and (claim.left, claim.right) == (first.left, second.right))
    return False


def check_identity(statement, derivation):
    """Accept only forward, typed proof records and a matching final conclusion."""
    if not 1 <= len(derivation) <= _MAX_STEPS:
        return Verification((Check("derivation_budget", False, (len(derivation), _MAX_STEPS)),))
    accepted = []
    for index, step in enumerate(derivation):
        if (not isinstance(step, ProofStep) or len(step.premises) > 2
                or any(type(p) is not int or not 0 <= p < index for p in step.premises)):
            return Verification((Check("premises", False, (index,)),))
        try:
            correct = _rule_holds(step, tuple(accepted[p] for p in step.premises))
        except NotImplementedError:
            return Verification((Check("supported_rule_domain", None, (index, step.rule)),))
        except (ValueError, RecursionError):
            return Verification((Check("normalization_budget", None, (index,)),))
        if not correct:
            return Verification((Check("rule", False, (index, step.rule)),))
        accepted.append(step.conclusion)
    return Verification((Check("derivation", True, (len(accepted),)),
                         Check("conclusion", accepted[-1] == statement)))


def prove_identity(statement, *, lemmas=()):
    """Try a direct rule, then compose a bounded chain of checked identities."""
    if not isinstance(statement, Equation):
        statement = Equation(statement)
    lemmas = tuple(lemmas)
    if len(lemmas) > _MAX_LEMMAS:
        raise ValueError(f"Pass at most {_MAX_LEMMAS} identity proofs")
    if any(not isinstance(lemma, IdentityProof) for lemma in lemmas):
        raise TypeError("Lemmas must be IdentityProof certificates")

    rule = "reflexivity" if statement.left == statement.right else "polynomial_normalization"
    direct = IdentityProof(statement, (ProofStep(statement, rule),))
    if not lemmas or direct.verify().status != VerificationStatus.UNKNOWN:
        return direct

    graph = {}
    for lemma in lemmas:
        if not lemma.verify():
            raise ValueError("Lemma failed independent verification")
        left, right = lemma.statement.left, lemma.statement.right
        graph.setdefault(left, []).append((right, lemma, False))
        graph.setdefault(right, []).append((left, lemma, True))
    path = _shortest_chain(statement, graph)
    if path is None:
        return direct
    return IdentityProof(statement, _compose_chain(statement.left, path))


def _shortest_chain(statement, graph):
    # Each edge costs its recorded derivation, optional symmetry and one
    # transitivity step. The first edge needs no transitivity step.
    sequence = count()
    start, target = statement.left, statement.right
    queue = [(-1, next(sequence), start, ())]
    best = {start: -1}
    while queue:
        cost, _, left, path = heappop(queue)
        if cost != best[left]:
            continue
        if left == target:
            return path
        for right, lemma, reverse in graph.get(left, ()):
            total = cost + len(lemma.derivation) + int(reverse) + 1
            if total <= _MAX_STEPS and (right not in best or total < best[right]):
                best[right] = total
                heappush(queue, (total, next(sequence), right, (*path, (right, lemma, reverse))))
    return None


def _compose_chain(start, path):
    result = []
    left, previous = start, None
    for right, lemma, reverse in path:
        offset = len(result)
        result.extend(ProofStep(step.conclusion, step.rule, tuple(offset+i for i in step.premises))
                      for step in lemma.derivation)
        edge = len(result)-1
        if reverse:
            result.append(ProofStep(Equation(left, right), "symmetry", (edge,)))
            edge += 1
        if previous is not None:
            result.append(ProofStep(Equation(start, right), "transitivity", (previous, edge)))
        left, previous = right, len(result)-1
    return tuple(result)
