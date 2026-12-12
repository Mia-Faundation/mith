import unittest
from mith import Problem
from fractions import Fraction
class ReasoningTests(unittest.TestCase):
    def test_factor(self):
        p=Problem().define('f(x) = x^3 + a*x^2 + b*x + 6').assume('x-1 is a factor of f(x)').assume('x-2 is a factor of f(x)').find('a','b')
        self.assertEqual(p.solve().values,{'a':0,'b':-7})
    def test_fraction(self):
        self.assertEqual(Problem().define('f(x)=a*x').assume('f(2) = 1').find('a').solve().values,{'a':Fraction(1,2)})
    def test_inconsistent(self):
        self.assertEqual(Problem().define('f(x)=a').factor('f',1).remainder('f',2,1).find('a').solve().status,'inconsistent')
    def test_under(self):
        self.assertEqual(Problem().define('f(x)=a+b').factor('f',1).find('a','b').solve().status,'underdetermined')
    def test_reject(self):
        for expr in ['a*a','__import__(1)','x**100']:
            with self.assertRaises(ValueError): Problem().define('f(x)='+expr).factor('f',1).find('a').solve()
