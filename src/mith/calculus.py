def differentiate(polynomial):return polynomial.differentiate()
def integrate(polynomial,constant=0):return polynomial.integrate(constant)
def numerical_integral(f,a,b,steps=1000):
    """Composite Simpson rule; approximate result."""
    if type(steps) is not int or steps<=0 or steps%2:raise ValueError('Steps must be a positive even integer')
    h=(b-a)/steps
    return h/3*(f(a)+f(b)+sum((4 if i%2 else 2)*f(a+i*h) for i in range(1,steps)))
