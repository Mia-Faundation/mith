import unittest
from fractions import Fraction as F
from mith import *
class GeometryTests(unittest.TestCase):
    def test_distance(self):
        self.assertEqual(solve_distance(3,5).solutions,(-2,8))
        self.assertEqual(solve_distance(3,0).solutions,(3,))
        self.assertEqual(solve_distance(3,-1).status,'disjoint')
    def test_intersection(self):
        self.assertEqual(intersect_lines(Line(1,1,3),Line(1,-1,0)).solutions,(Point(F(3,2),F(3,2)),))
        self.assertEqual(intersect_lines(Line(1,1,3),Line(2,2,6)).status,'coincident')
        self.assertEqual(intersect_lines(Line(1,1,3),Line(2,2,7)).status,'disjoint')
    def test_vertical(self):
        l=Line.through(Point(2,0),Point(2,4))
        self.assertTrue(l.perpendicular(Line(0,1,2)))
        self.assertEqual(l.distance_squared(Point(5,9)),9)
    def test_triangle(self):
        p,q,r=Point(0,0),Point(3,0),Point(0,4)
        self.assertEqual(triangle_area(p,q,r),6)
        self.assertEqual(circumcenter(p,q,r).solutions,(Point(F(3,2),2),))
        self.assertEqual(circumcenter(p,q,Point(6,0)).status,'degenerate')
