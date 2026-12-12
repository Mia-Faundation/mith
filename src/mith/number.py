from math import gcd

def _int(n):
    if type(n) is not int:
        raise TypeError('Expected an integer')
    return n

def is_odd(n): return bool(_int(n) & 1)
def is_even(n): return not is_odd(n)
def congruent(a,b,modulus):
    m=_int(modulus)
    if m<=0: raise ValueError('Modulus must be positive')
    return (_int(a)-_int(b))%m==0

def crt(conditions):
    """Return (residue, modulus), including compatible noncoprime moduli."""
    a,m=0,1
    for b,n in conditions:
        b,n=_int(b),_int(n)
        if n<=0: raise ValueError('Modulus must be positive')
        g=gcd(m,n)
        if (b-a)%g: raise ValueError('Incompatible congruences')
        q=n//g
        k=((b-a)//g*pow(m//g,-1,q))%q if q>1 else 0
        a,m=a+m*k,m*q
        a%=m
    return a,m

def congruent_numbers(a,modulus,start,stop,parity=None):
    a,m=crt([(a,modulus)]+([] if parity is None else [( {'odd':1,'even':0}[parity],2)]))
    start,stop=_int(start),_int(stop)
    return range(start+(a-start)%m,stop+1,m)

def is_prime(n):
    """Exact primality: deterministic Miller-Rabin below 2**64.

    Larger integers fall back to exact trial division after screening.
    """
    n = _int(n)
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for base in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if base % n == 0:
            continue
        x = pow(base, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    if n < 2**64:
        return True
    d = 41
    while d*d <= n:
        if n % d == 0:
            return False
        d += 2
    return True

def factorize(n):
    n=_int(n)
    if n==0:raise ValueError('Zero has no prime factorization')
    out={}
    if n<0:out[-1]=1;n=-n
    if n < 2**64 and is_prime(n):
        out[n] = 1
        return out
    d=2
    while d*d<=n:
        while n%d==0:out[d]=out.get(d,0)+1;n//=d
        d=3 if d==2 else d+2
    if n>1:out[n]=1
    return out

def prime_odd_products(n):
    n=_int(n)
    return [(p,n//p) for p in factorize(n) if p>1 and is_odd(n//p)]
