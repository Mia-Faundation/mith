"""Analytic estimates and independent exact prime enumeration."""
from dataclasses import dataclass
from math import log, isqrt, fsum
from .number import is_prime as verify

@dataclass(frozen=True)
class Estimate:
    value: float
    method: str
    conditional: bool = False

def count_estimate(x):
    if x<2: return Estimate(0.0,'prime number theorem')
    return Estimate(x/log(x),'prime number theorem')

def zeta(s, terms=10000):
    """Truncated Dirichlet series; only Re(s)>1, not analytic continuation."""
    s=complex(s)
    if not s.real>1: raise ValueError('Requires Re(s)>1')
    if type(terms) is not int or terms<1: raise ValueError('Positive term count required')
    v=sum((n**(-s) for n in range(1,terms+1)),0j)
    return v, terms**(1-s.real)/(s.real-1)

def primes(start, stop, block=32768):
    """Inclusive segmented sieve; exact, independent of RH."""
    if any(type(x) is not int for x in (start,stop,block)): raise TypeError('Expected integers')
    if block<1: raise ValueError('Positive block required')
    start=max(2,start)
    if stop<start: return
    limit=isqrt(stop)
    base=bytearray(b'\x01')*(limit+1)
    base[:2]=b'\x00'*min(2,limit+1)
    for p in range(2,isqrt(limit)+1):
        if base[p]: base[p*p::p]=b'\x00'*((limit-p*p)//p+1)
    ps=[p for p in range(2,limit+1) if base[p]]
    for lo in range(start,stop+1,block):
        hi=min(stop,lo+block-1); flags=bytearray(b'\x01')*(hi-lo+1)
        for p in ps:
            k=max(p*p,((lo+p-1)//p)*p)
            if k<=hi: flags[k-lo::p]=b'\x00'*((hi-k)//p+1)
        yield from (lo+i for i,v in enumerate(flags) if v)

def find_next(n):
    if type(n) is not int: raise TypeError('Expected integer')
    if n<2:return 2
    k=n+1 if n%2==0 else n+2
    while not verify(k): k+=2
    return k

def distribution(start,stop):
    values=list(primes(start,stop))
    return {'primes':values,'count':len(values),'estimate':count_estimate(stop).value-count_estimate(start-1).value}
