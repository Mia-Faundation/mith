"""Exact elementary measurement and convex hull in the rational plane."""
from .convex import _hull
from .geometry import Point, Polygon, Vector
from .segments import Segment


def convex_hull(points):
    """Return the exact hull as None, Point, Segment, or Polygon."""
    points = set(points)
    if any(not isinstance(p, Point) for p in points):
        raise TypeError("Expected Point objects")
    if len(points) <= 1:
        return next(iter(points), None)
    vertices = tuple(Point(x, y) for x, y in _hull(points))
    return Segment(*vertices) if len(vertices) == 2 else Polygon(vertices)


def closest_on_segment(segment, point):
    """Project onto the supporting line and clamp to the closed segment."""
    if not isinstance(point, Point):
        raise TypeError("Expected a Point")
    direction = Vector.between(segment.start, segment.end)
    norm2 = direction.dot(direction)
    if not norm2:
        return segment.start
    offset = Vector.between(segment.start, point)
    t = min(1, max(0, offset.dot(direction)/norm2))
    return Point(segment.start.x+t*direction.x, segment.start.y+t*direction.y)


def polygon_centroid(polygon):
    """Return the area centroid of a simple polygon of nonzero area."""
    area = polygon.signed_area
    if not area or not polygon.is_simple():
        raise ValueError("Area centroid requires a simple polygon of nonzero area")
    total_x = total_y = 0
    for edge in polygon.edges:
        a, b = edge.start, edge.end
        cross = a.x*b.y-b.x*a.y
        total_x += (a.x+b.x)*cross
        total_y += (a.y+b.y)*cross
    denominator = 6*area
    return Point(total_x/denominator, total_y/denominator)


def polygon_distance_squared(polygon, point, *, boundary_only=False):
    """Return squared distance to the closed region or specifically its boundary."""
    if not boundary_only and polygon.contains(point):
        return point.distance_squared(point)
    return min(edge.distance_squared(point) for edge in polygon.edges)
