import unittest
from math import isqrt
import mith as m

class UpgradeTests(unittest.TestCase):
    def test_prime(self):
        for n in range(10000):
            self.assertEqual(m.prime(n), n>=2 and all(n%d for d in range(2,isqrt(n)+1)))
        self.assertTrue(m.prime(2**61-1))
        self.assertFalse(m.prime(341550071728321))
    def test_fib(self):
        a,b=0,1
        for n in range(500):
            self.assertEqual(m.fib(n),a)
            a,b=b,a+b
    def test_roots(self):
        for eq in ('x^2-2=0','-2x^2+3x+1=0'):
            roots=m.solve(eq)
            self.assertTrue(all(m.verify(eq,x) for x in roots))
            self.assertLess(float(roots[0]),float(roots[1]))
        self.assertTrue(m.verify('|x-3|=5',8))
    def test_parser(self):
        self.assertEqual(m.poly('(x+1)^8')(2),6561)
        for s in ('x+','2**64**64','(x+1)^129'):
            with self.assertRaises(ValueError): m.poly(s)
