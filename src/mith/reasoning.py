"""Exact, bounded theorem-driven inference for affine unknown coefficients."""
import ast
import re
from dataclasses import dataclass
from fractions import Fraction as F

from .serialization import Serializable

@dataclass(frozen=True)
class Step(Serializable):
    theorem: str
    conclusion: str

@dataclass(frozen=True)
class Result(Serializable):
    status: str
    values: dict
    steps: tuple
    def __str__(self):
        return '\n'.join([*(f'{s.theorem}: {s.conclusion}' for s in self.steps), f'{self.status}: {self.values}'])

class Affine:
    def __init__(self, c=0, terms=None):
        self.c=F(c); self.terms={k:F(v) for k,v in (terms or {}).items() if v}
    def __add__(self,b):
        return Affine(self.c+b.c,{k:self.terms.get(k,0)+b.terms.get(k,0) for k in self.terms.keys()|b.terms.keys()})
    def scale(self,k): return Affine(self.c*k,{n:v*k for n,v in self.terms.items()})
    def __mul__(self,b):
        if self.terms and b.terms: raise ValueError('Nonlinear unknowns are unsupported')
        return b.scale(self.c) if not self.terms else self.scale(b.c)

def parse(s):
    if len(s)>2048: raise ValueError('Expression too long')
    return ast.parse(s.replace('^','**').strip(),mode='eval').body

def evaluate(node, env):
    if isinstance(node,ast.Constant) and type(node.value) is int: return Affine(node.value)
    if isinstance(node,ast.Name):
        if node.id not in env: raise ValueError(f'Unknown symbol: {node.id}')
        return env[node.id]
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        return evaluate(node.operand,env).scale(-1 if isinstance(node.op,ast.USub) else 1)
    if isinstance(node,ast.BinOp):
        a,b=evaluate(node.left,env),evaluate(node.right,env)
        if isinstance(node.op,ast.Add): return a+b
        if isinstance(node.op,ast.Sub): return a+b.scale(-1)
        if isinstance(node.op,ast.Mult): return a*b
        if isinstance(node.op,ast.Div) and not b.terms: return a.scale(1/b.c)
        if isinstance(node.op,ast.Pow) and not b.terms and b.c.denominator==1 and 0<=b.c<=64:
            r=Affine(1)
            for _ in range(int(b.c)): r=r*a
            return r
    raise ValueError('Unsupported expression')

class Problem:
    def __init__(self):
        self.functions = {}
        self.conditions = []
        self.targets = ()
        self._constraint = None
        self._objective = None
    def define(self, text):
        m=re.fullmatch(r'\s*(\w+)\(x\)\s*=\s*(.+)',text) if isinstance(text, str) else None
        if m:
            self.functions[m[1]] = parse(m[2])
            return self
        from .relations import Equation

        if self._constraint is not None:
            raise ValueError("Only one optimization constraint is supported")
        self._constraint = text if isinstance(text, Equation) else Equation(text)
        return self
    def assume(self,text):
        m=re.fullmatch(r'\s*x\s*([+-])\s*(\d+(?:/\d+)?)\s+is a factor of\s+(\w+)\(x\)\s*',text)
        if m: return self.factor(m[3], F(m[2])*(-1 if m[1]=='+' else 1))
        m=re.fullmatch(r'\s*(\w+)\(([-+]?\d+(?:/\d+)?)\)\s*=\s*([-+]?\d+(?:/\d+)?)\s*',text)
        if m: return self.remainder(m[1],F(m[2]),F(m[3]))
        raise ValueError('Expected x-2 is a factor of f(x), or f(2) = 3')
    def factor(self,name,root): self.conditions.append((name,F(root),F(0),'Factor theorem')); return self
    def remainder(self,name,root,value): self.conditions.append((name,F(root),F(value),'Remainder theorem')); return self
    def find(self,*names):
        if len(names) == 1 and isinstance(names[0], str):
            match = re.fullmatch(r"\s*(minimum|maximum) of (.+)", names[0])
            if match:
                self._objective = ("min" if match[1] == "minimum" else "max", match[2])
                return self
        if not names or len(set(names))!=len(names) or any(not n.isidentifier() or n=='x' for n in names): raise ValueError('Invalid targets')
        self.targets=names; return self
    def solve(self,explain=True):
        if self._constraint is not None or self._objective is not None:
            if self.functions or self.conditions or self.targets:
                raise ValueError("Mixed coefficient and optimization goals are unsupported")
            if self._constraint is None or self._objective is None:
                raise ValueError("Specify a constraint and an optimization goal")
            from .inference import solve_optimum

            goal, objective = self._objective
            return solve_optimum(objective, self._constraint, goal=goal)
        from .linalg import row_reduce

        if not self.targets: raise ValueError('Specify targets using find()')
        env={n:Affine(0,{n:1}) for n in self.targets}; rows=[]; steps=[]
        for name,root,value,theorem in self.conditions:
            if name not in self.functions: raise ValueError(f'Undefined function {name}')
            expr=evaluate(self.functions[name],dict(env,x=Affine(root)))
            rows.append([expr.terms.get(n,F(0)) for n in self.targets]+[value-expr.c])
            steps.append(Step(theorem,f'{name}({root}) = {value}; row {rows[-1]}'))
        original = rows
        n = len(self.targets)
        rows, pivots = row_reduce(rows, n)
        steps.append(Step('Gaussian elimination',str(rows)))
        if any(not any(r[:-1]) and r[-1] for r in rows): status='inconsistent'; values={}
        elif len(pivots)<n: status='underdetermined'; values={}
        else:
            values={self.targets[j]:rows[k][-1] for k,j in enumerate(pivots)}
            if not all(sum(r[j]*values[t] for j,t in enumerate(self.targets))==r[-1] for r in original): raise ArithmeticError('Verification failed')
            for name,root,value,_ in self.conditions:
                actual=evaluate(self.functions[name],dict({k:Affine(v) for k,v in values.items()},x=Affine(root)))
                if actual.terms or actual.c!=value: raise ArithmeticError('Original condition failed')
            steps.append(Step('Verification','All original conditions satisfied')); status='solved'
        return Result(status,values,tuple(steps) if explain else ())
