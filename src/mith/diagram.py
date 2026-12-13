"""Dependency-free SVG diagrams for coordinate geometry."""
from dataclasses import dataclass
from html import escape
from math import sqrt
from pathlib import Path

from .analytic import Circle, Locus
from .geometry import Line, Point, Polygon
from .triangle import Triangle
from .segments import Segment


@dataclass(frozen=True)
class Diagram:
    svg: str

    def save(self, path):
        """Write UTF-8 SVG to a path and return that path."""
        path = Path(path)
        path.write_text(self.svg, encoding="utf8")
        return path

    def _repr_svg_(self):
        return self.svg


def _xy(point):
    if isinstance(point, Point):
        return float(point.x), float(point.y)
    return tuple(map(float, point))


def _line_edges(line, bounds):
    xmin, ymin, xmax, ymax = bounds
    if abs(line.a) >= abs(line.b):
        offset, slope = float(line.c/line.a), float(-line.b/line.a)
        return (offset+slope*ymin, ymin), (offset+slope*ymax, ymax)
    offset, slope = float(line.c/line.b), float(-line.a/line.b)
    return (xmin, offset+slope*xmin), (xmax, offset+slope*xmax)


def draw(objects, *, annotations=True):
    """Draw geometry objects, coordinate pairs, labeled points and point segments."""
    points, circles, lines, segments = [], [], [], []
    for obj in objects:
        if isinstance(obj, Point):
            points.append((_xy(obj), ""))
        elif isinstance(obj, (Triangle, Polygon)):
            vertices = tuple(map(_xy, obj.vertices))
            if isinstance(obj, Triangle):
                points.extend(zip(vertices, "ABC"))
            segments.extend(zip(vertices, (*vertices[1:], vertices[0])))
        elif isinstance(obj, (Circle, Locus)):
            circles.append((_xy(obj.center), sqrt(float(obj.radius_squared))))
        elif isinstance(obj, Segment):
            segments.append((_xy(obj.start), _xy(obj.end)))
        elif isinstance(obj, Line):
            lines.append(obj)
        elif isinstance(obj, tuple) and len(obj) == 2:
            first, second = obj
            if isinstance(first, str):
                points.append((_xy(second), first))
            elif isinstance(first, Point) and isinstance(second, Point):
                segments.append((_xy(first), _xy(second)))
            else:
                points.append((_xy(obj), ""))
        else:
            raise TypeError(f"Cannot draw {type(obj).__name__}")

    anchors = [xy for xy, _ in points]
    anchors.extend(point for segment in segments for point in segment)
    anchors.extend(point for (x, y), r in circles for point in ((x-r, y-r), (x+r, y+r)))
    if not anchors:
        anchors.extend(_xy(Point(line.c*line.a/(line.a**2+line.b**2),
                                 line.c*line.b/(line.a**2+line.b**2))) for line in lines)
    xs, ys = zip(*(anchors or [(0, 0)]))
    span = max(max(xs)-min(xs), max(ys)-min(ys), 1) * 1.26
    xmid, ymid = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    bounds = xmid-span/2, ymid-span/2, xmid+span/2, ymid+span/2
    xmin, _, _, ymax = bounds
    size = 400

    def screen(point):
        x, y = point
        return (x-xmin)/span*size, (ymax-y)/span*size

    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" overflow="hidden">',
                '<rect width="100%" height="100%" fill="white"/>']
    for (x, y), radius in circles:
        cx, cy = screen((x, y))
        elements.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{radius/span*size:g}" '
                        'fill="none" stroke="#2463a0" stroke-width="2"/>')
    for start, end in (*segments, *(_line_edges(line, bounds) for line in lines)):
        x1, y1 = screen(start)
        x2, y2 = screen(end)
        elements.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
                        'stroke="#2463a0" stroke-width="2"/>')
    for point, label in points:
        x, y = screen(point)
        elements.append(f'<circle cx="{x:g}" cy="{y:g}" r="3.5" fill="#172b40"/>')
        if label and annotations:
            elements.append(f'<text x="{x+7:g}" y="{y-7:g}" fill="#172b40" '
                            f'font-family="sans-serif" font-size="14">{escape(label)}</text>')
    return Diagram("\n".join([*elements, "</svg>"]))


def plot(objects, *, annotations=True, output=None):
    """Draw objects and optionally save the SVG."""
    diagram = draw(objects, annotations=annotations)
    if output is not None:
        diagram.save(output)
    return diagram
