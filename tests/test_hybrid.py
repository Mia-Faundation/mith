import unittest
from fractions import Fraction as F
from mith import sqrt, geometric_arithmetic, circular_mod, prime
class HybridTests(unittest.TestCase):
    def test_arithmetic(self):
        for op,v in [('add',5),('subtract',-1),('multiply',6),('divide',F(2,3))]:
            self.assertEqual(geometric_arithmetic(2,3,op).value,v)
    def test_circle(self):
        for n in range(-100,101):
            for m in range(1,20):
                r=circular_mod(n,m); self.assertEqual(r.residue,n%m); self.assertEqual(r.turns*m+r.residue,n)
    def test_radical(self):
        for n in [0,1,2,7,F(4,9),10**100+1]:
            r=sqrt(n); a,b=r.bounds(30); self.assertLessEqual(a*a,n); self.assertGreaterEqual(b*b,n); self.assertLessEqual(b-a,F(1,10**30))
        self.assertEqual(sqrt(F(4,9)).exact,F(2,3))
        self.assertRaises(ValueError,sqrt,-1)
    def test_primes(self):
        for lo,hi in [(-5,2),(2,1000),(1000,1200),(20,10)]:
            self.assertEqual(list(prime.primes(lo,hi,17)),[n for n in range(lo,hi+1) if prime.verify(n)])
        self.assertEqual(prime.find_next(997),1009)
    def test_zeta(self):
        from math import pi
        v,e=prime.zeta(2,1000); self.assertLessEqual(abs(v-pi*pi/6),e)
        self.assertRaises(ValueError,prime.zeta,0.5)
