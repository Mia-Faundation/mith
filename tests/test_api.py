import unittest
import mith as m
from fractions import Fraction as F
class ApiTests(unittest.TestCase):
    def test_short(self):
        self.assertTrue(m.prime(997)); self.assertEqual(m.prime.find_next(997),1009)
        self.assertEqual(m.div(7,3),F(7,3)); self.assertEqual(m.mod(-17,5),3)
        self.assertEqual(m.pi(10),4); self.assertTrue(m.happy(19)); self.assertEqual(m.fib(10),55)
    def test_poly(self):
        self.assertEqual(m.diff('x^3+2x'),m.Polynomial([2,0,3]))
        self.assertEqual(m.integ('x^2',0,3),9); self.assertEqual(m.rem('x^3+2x+1','x-2'),13)
        self.assertEqual(m.solve('x^2-5x+6=0'),(2,3)); self.assertEqual(m.solve('|x-3|=5'),(-2,8))
        self.assertTrue(m.verify('x^2-5x+6=0',2))
        with self.assertRaises(ValueError): m.poly('f(x)')
