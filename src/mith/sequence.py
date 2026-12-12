from fractions import Fraction

def _count(n):
    if type(n) is not int or n<0:raise ValueError('Expected a nonnegative integer count')
    return n

def arithmetic(first,step,count):return [first+i*step for i in range(_count(count))]
def geometric(first,ratio,count):return [first*ratio**i for i in range(_count(count))]
def arithmetic_sum(first,step,count):
    n=_count(count);return Fraction(n,2)*(2*Fraction(first)+(n-1)*Fraction(step))
def geometric_sum(first,ratio,count):
    n=_count(count);a,r=Fraction(first),Fraction(ratio)
    return a*n if r==1 else a*(1-r**n)/(1-r)
