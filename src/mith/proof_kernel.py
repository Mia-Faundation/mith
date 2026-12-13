"""A small independent checker for unconditional real polynomial identities."""
from dataclasses import dataclass

from .relations import Equation
from .serialization import Serializable
from .verification import Check, Verification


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
    if not 1 <= len(derivation) <= 64:
        return Verification((Check("derivation_budget", False, (len(derivation), 64)),))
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


def prove_identity(statement):
    """Choose reflexivity or exact polynomial normalization and check the result."""
    if not isinstance(statement, Equation):
        statement = Equation(statement)
    rule = "reflexivity" if statement.left == statement.right else "polynomial_normalization"
    return IdentityProof(statement, (ProofStep(statement, rule),))
