"""Shared presentation and verification for coordinate geometry results."""
from dataclasses import dataclass, field, fields
from typing import Callable, Literal

from .reasoning import Step
from .serialization import Serializable, to_json


class WorkedResult(Serializable):
    """Presentation shared by proof and construction results."""
    __slots__ = ()

    def text(self):
        lines = [f"{i}. {s.theorem} — {s.conclusion}" for i, s in enumerate(self.steps, 1)]
        if hasattr(self, "statement"):
            lines.insert(0, self.statement)
        if getattr(self, "value", None) is not None:
            lines.append(f"값 = {self.value}")
        if getattr(self, "solutions", ()):
            lines.append("해 = " + ", ".join(
                "(" + ", ".join(map(str, p)) + ")" if isinstance(p, tuple) else str(p)
                for p in self.solutions))
        return "\n".join([*lines, self.status])

    def __str__(self):
        return self.text()

    def to_dict(self):
        """Return public fields, preserving exact numerical values."""
        data = {f.name: getattr(self, f.name) for f in fields(self) if not f.name.startswith("_")}
        data["steps"] = [{"theorem": s.theorem, "conclusion": s.conclusion} for s in self.steps]
        return data

    def to_json(self):
        # Preserve the original raw Python to_dict() contract.
        return to_json(self)

    def to_markdown(self):
        def escape(value):
            return "".join("\\" + char if char in r"\*_{}[]<>#|" else char for char in value)

        return "\n".join(escape(line) for line in self.text().splitlines())

    def to_latex(self):
        """Render worked prose for a Unicode LaTeX engine."""
        escapes = dict(zip(r"\{}#$%&_^~", (
            r"\textbackslash{}", r"\{", r"\}", r"\#", r"\$", r"\%", r"\&",
            r"\_", r"\textasciicircum{}", r"\textasciitilde{}",
        )))
        return "\n".join(
            "".join(escapes.get(char, char) for char in line) + r"\par"
            for line in self.text().splitlines()
        )


@dataclass(frozen=True)
class ConstructionResult(WorkedResult):
    """A worked construction with a certificate checked against its inputs."""
    status: str
    solutions: tuple
    steps: tuple[Step, ...]
    value: object = None
    _check: Callable = field(default=lambda result: False, repr=False, compare=False, kw_only=True)
    _objects: tuple = field(default=(), repr=False, compare=False, kw_only=True)

    def verify(self):
        return self._check(self)

    def diagram(self):
        from .diagram import draw

        return draw(self._objects)


@dataclass(frozen=True)
class Proof(WorkedResult):
    """A decision about a geometric statement and its exact witness."""
    status: Literal["proved", "disproved", "unknown"]
    statement: str
    steps: tuple[Step, ...]
    witness: tuple
    assumptions: tuple[str, ...]
    _evaluate: Callable = field(repr=False, compare=False)

    def verify(self):
        """Recompute the decision and witness from the original inputs."""
        status, witness, _ = self._evaluate()
        return status != "unknown" and (self.status, self.witness) == (status, witness)
