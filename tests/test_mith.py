import unittest
from fractions import Fraction
from mith import *
class Tests(unittest.TestCase):
    def test_parity(self):
        for n in range(-100000,100001):
            self.assertEqual(is_odd(n),n%2==1)
            self.assertEqual(is_even(n),n%2==0)
        self.assertTrue(is_odd(10**1000+1))
    def test_crt(self):
        self.assertEqual(crt([(1,2),(3,7),(5,11)]),(115,154))
        self.assertEqual(crt([(2,4),(6,8)]),(6,8))
        with self.assertRaises(ValueError):crt([(1,2),(0,4)])
    def test_congruence(self):
        self.assertTrue(congruent(7,12,5))
        self.assertEqual(list(congruent_numbers(7,5,1,30,'odd')),[7,17,27])
    def test_prime(self):
        self.assertTrue(is_prime(997));self.assertFalse(is_prime(1));self.assertFalse(is_prime(999))
        self.assertEqual(factorize(45),{3:2,5:1})
        self.assertEqual(prime_odd_products(45),[(3,15),(5,9)])
    def test_polynomial(self):
        p=Polynomial([-6,11,-6,1]);self.assertTrue(p.is_factor(2))
        q,r=p.divide_linear(2);self.assertEqual(r,0);self.assertEqual(q*Polynomial([-2,1]),p)
        self.assertEqual(p.differentiate(),Polynomial([11,-12,3]))
        self.assertEqual(p.integrate().differentiate(),p)
        self.assertEqual(Polynomial([0,0,1]).definite_integral(0,1),Fraction(1,3))
    def test_sequences(self):
        self.assertEqual(arithmetic(1,2,4),[1,3,5,7]);self.assertEqual(arithmetic_sum(1,2,4),16)
        self.assertEqual(geometric(2,3,3),[2,6,18]);self.assertEqual(geometric_sum(2,3,3),26)
    def test_numerical(self):self.assertAlmostEqual(numerical_integral(lambda x:x*x,0,1),1/3)
if __name__=='__main__':unittest.main()
