# Mith 0.10.0 · 통합 수학 표현과 정확한 풀이

## 목차

- [기호식과 제약조건으로 풀이하기](#기호식과-제약조건으로-풀이하기)
- [대표 예제](#대표-예제)
- [기하 API](#기하-api)
- [교점과 접점](#교점과-접점)
- [삼각형의 닮음·합동과 보조선](#삼각형의-닮음합동과-보조선)
- [합과 곱에서 두 수 구하기](#합과-곱에서-두-수-구하기)
- [0.9.0에서 추가한 풀이](#090에서-추가한-풀이)
- [0.10.0의 미적분 풀이](#0100의-미적분-풀이)

## 기호식과 제약조건으로 풀이하기

```python
import mith as m

x, y = m.symbols("x y")
equation = m.Equation("x^2+y^2=25")
circle = equation.geometry()
result = m.Problem().define(equation).find("maximum of 3x+4y").solve()

assert circle.to_equation().equivalent(equation)
assert m.diff(m.sin(x) + x*y, x) == m.cos(x) + y
assert result.answer == 25
assert result.verify().status == m.VerificationStatus.VERIFIED
print(result.to_json())
```

`center`와 `radius`는 기존 속성으로 조회한다. `circle.equation()`은
기존 문자열을 반환하고 `circle.to_equation()`은 새 `Equation`을 반환한다.
함수 그래프를 복원할 때는 그래프 객체에 저장된 정의역을 함께 사용한다.
지원 변환과 검증 수준은 [아키텍처 문서](ARCHITECTURE.md)에 정리했다.

## 대표 예제

```python
import mith as m

A, B, C = m.Point(0, 0), m.Point(6, 0), m.Point(2, 4)
result = m.altitude(m.Triangle(A, B, C))
print(result.text())
assert result.foot == m.Point(3, 3)
assert result.verify()
result.diagram().save("altitude.svg")
```

첫 꼭짓점 A에서 직선 BC에 내린 수선의 발은 H=(3, 3)이고 높이는 √18이다.
`verify()`는 H가 BC 위에 있고 AH가 BC와 수직이며 높이가 거리 공식과 일치하는지 다시 검사한다.

## 기하 API

| 층 | 주요 호출 |
| --- | --- |
| 기본 객체 | `Point`, `Vector`, `Line`, `Circle`, `Triangle`, `Polygon` |
| 구성 | `midpoint(A, B)`, `parallel_through(line, P)`, `perpendicular(line, P)`, `projection(P, line)`, `circumcircle(A, B, C)`, `altitude(triangle)` |
| 관계 판정 | `parallel(l1, l2)`, `perp(l1, l2)`, `compare_triangles(T1, T2)` |
| 풀이와 증명 | `intersect` / `solve_geometry`, `explain`, `prove_collinear`, `prove_parallel`, `prove_perpendicular`, `prove_equal_length`, `prove_concyclic`, `prove_similar`, `prove_congruent` |

```python
D = m.Point(8, 4)
proof = m.prove_equal_length(A, C, B, D)
assert proof.status == "proved"
assert proof.verify()
print(proof.to_markdown())
```

`Proof`의 `statement`, `steps`, `witness`, `assumptions`에서 명제와
계산 근거를 확인할 수 있다. `verify()`는 `proved`와 `disproved` 판정을
재계산한다. 같은 점이 포함된 네 점의 공원성처럼 전제가 충족되지 않은 경우
`unknown`이며 검산은 `False`를 반환한다. `prove_parallel`은 두 직선의
방향을 비교하므로 일치하는 직선도 평행 방향으로 판정한다.
`to_dict()`는 정확값 객체를 보존하고, `to_latex()`는 유니코드 LaTeX용
문단을 반환한다.

두 `Line` 또는 `Circle` 객체를 `intersect`에 주면 `points`, `relation`,
`verify()`를 사용할 수 있다. 두 원의 관계는 `secant`, `tangent`, `disjoint`,
`coincident`이고 교차하는 두 직선은 `crossing`이다. 무리수 교점은
`QuadraticRoot`로 표현한다. `diagram()` 또는 `plot`으로 SVG를 그릴 수 있다.

설치한 뒤 Python에서 `import mith as m`으로 시작한다. 정수와 분수 입력을 권장한다. 식에서 곱셈은 `*`로 명시할 수 있으며 `2x`, `xy`, `(x+1)(y-1)`도 허용한다. 분수는 `1/3`처럼 쓴다.

## 합과 곱에서 두 수 구하기

```python
import mith as m
answer = m.explain("x+y=7", "xy=10")
print(answer)
print(answer.solutions)
for step in answer.steps:
    print(step.theorem, step.conclusion)
```

첫 식을 만족하는 모든 점을 (t, 7−t)로 표현한다. 이를 둘째 식에 대입하면 −t²+7t−10=0이다. 완전제곱을 만들면 (t−7/2)²=9/4이므로 t는 2 또는 5이다. 원래 두 식을 모두 만족하는 순서쌍은 (2, 5)와 (5, 2)이다.

## 교점과 접점

```python
O = m.Point(0, 0)
c = m.Circle(O, 5)
print(m.intersect(c, m.Circle(m.Point(6, 0), 5)))
print(c.contacts(m.Point(13, 0)))
print(m.intersect(c, "x+y=1"))
```

두 원의 방정식을 빼면 x²와 y²가 사라져 x=3이 남는다. 첫 원에 대입하면 y=±4를 얻는다. 접점 T를 구할 때는 반지름 OT와 접선 TP가 수직이라는 조건을 이용한다. 외부 점 P가 (13, 0)이면 13x=25이다. 접점 두 개는 (25/13, ±60/13)이다.

## 거리 비율에서 자취 구하기

```python
A, B = m.Point(0, 0), m.Point(3, 0)
print(m.intersect(m.distance_ratio(A, B, 2), m.Line(0, 1, 0)))
print(m.intersect(m.distance_ratio(A, B), "x+y=4"))
```

PA=2PB를 제곱해 정리하면 중심 (4, 0), 반지름 2인 원이다. x축과 만나는 점은 (2, 0), (6, 0)이다. 비가 1이면 수직이등분선을 사용한다. `Line(a,b,c)`는 ax+by=c를 뜻한다.

## 극값과 최단 경로

```python
print(m.optimize("x^2+y^2", "x+y=10"))
print(m.optimize("3x+4y", "x^2+y^2=25", goal="max"))
route = m.shortest_path(m.Point(0, 2), m.Point(6, 2), m.Line(0, 1, 0))
print(route.value, route.solutions)
```

첫 문제의 최솟값은 50이고 등호는 (5, 5)에서 성립한다. 둘째 문제의 최댓값은 25이고 등호는 (3, 4)에서 성립한다. 마지막 문제는 x축 위의 경유점을 찾는다. 한 점을 반사하면 꺾인 경로의 최소 길이는 √52이고 경유점은 (3, 0)이다.

## 답을 읽는 법

- `m.solve(...)`는 해의 튜플을 반환한다. `m.explain(...)`과 `m.solve(..., explain=True)`는 풀이를 반환한다.
- `solutions`는 해 또는 극값을 만드는 점들이다. `value`는 최적화한 값이다. `segment`이면 나열된 양 끝점 사이의 모든 점이 최적이다.
- `solved`는 유한한 해, `empty`는 실수 해 없음, `infinite`는 무한히 많은 해다. `constant`는 조건 전체에서 같은 값, `unbounded`는 요청 방향의 유한한 극값 없음을 뜻한다.
- 평면 연립식은 x, y에 대해 이차 이하인 등식 1~24개를 받는다. 소거로 직선을 얻거나 원 하나로 환원되는 경우를 지원한다. 직선 위 이차식과 원 위 일차식의 극값을 구할 수 있다.
- 일반 이차곡선 두 개의 교점, 자유 형식의 문장, 그림 인식은 지원하지 않는다. 지원 범위 밖의 식에는 예외를 낸다. 무리수 좌표는 `QuadraticRoot`로 반환하며 기존 유리수 전용 `Point`로 바로 변환할 수 없다.

## 고차방정식과 다항식 인수분해

```python
print(m.explain("(x-1)(x^2-2)=0"))
factors = m.factor_polynomial("(2x-1)^2(x+3)")
print(factors.roots)  # ((-3, 1), (1/2, 2))
print(factors.residual.coefficients)  # (4,)
```

유리근 후보를 만든 뒤 조립제법으로 선형 인수를 분리한다. 남은 인수가 이차 이하이면 완전제곱으로 실수 해를 모두 구한다. 인수분해 결과의 `roots`는 (근, 중복도) 쌍이고 `residual`에는 상수 배율도 보존된다. 남은 삼차 이상 인수가 있으면 `explain`은 `partial`과 확인한 해, 남은 다항식을 반환한다. `solve`는 부분 해만 답으로 반환하는 대신 예외를 낸다. 후보 탐색 한도를 넘기면 `search_complete`가 거짓이다.

## 삼각형의 닮음·합동과 보조선

```python
P = m.Point
first = m.Triangle(P(0, 0), P(3, 0), P(0, 4))
second = m.Triangle(P(0, 8), P(0, 0), P(6, 0))
proof = m.compare_triangles(first, second)
print(proof.status, proof.correspondence, proof.scale)
for step in proof.steps:
    print(step.theorem, step.conclusion)
print(m.altitude(first))
```

A, B, C는 각각 B′, C′, A′에 대응한다. 세 대응변의 길이 제곱의 비가 4이므로 SSS 닮음이고 닮음비는 2이다. `ordered=True`는 주어진 순서의 대응만 검사한다. `altitude`는 A에서 직선 BC에 수선을 내려 수선의 발과 높이를 구한다. 점의 좌표가 주어진 삼각형을 지원한다.


## 0.9.0에서 추가한 풀이

```python
import mith as m
print(m.explain("x^3-x-1=0"))
root, = m.real_roots("x^3-x-1").solutions
print(root.bounds(20))
print(m.solve("(x-2)^2 <= 0"))
print(m.inequality("x-1", denominator="x-1", relation=">"))
print(m.system("y=x^2", "x^2+y^2=2"))
```

`RealRoot`는 정의 다항식과 근이 정확히 하나 들어 있는 유리수 구간을 저장한다. `bounds(digits)`는 더 좁은 구간을 반환하고 `float(root)`는 표시용 근삿값을 반환한다. `verify`는 정의 다항식과 검산식의 공통근인지 판정한다. `real_roots`는 32차까지의 다항식에서 서로 다른 실수 근을 찾으며 계수와 구간 분할 계산에 한도가 있다. `explain`은 유리근 분리로 풀리지 않은 고차식에 이 방법을 적용한다.

`Interval`의 끝점은 실수 근이거나 무한대를 뜻하는 `None`이다. `lower_closed`와 `upper_closed`로 포함 관계를 읽는다. 유리식은 분자, 분모를 각각 넘겨 약분 가능한 곳에서도 원래 식의 정의역을 유지한다. 이차곡선은 한 좌표를 다른 좌표의 다항식으로 나타낼 수 있을 때 대입해 푼다. 이때 두 좌표는 같은 매개변수를 공유한다. 일반적인 두 이차곡선의 교점은 지원 범위 밖이다.

```python
P = m.Point
hull = [P(0,0), P(2,0), P(2,2), P(0,2)]
print(m.optimize_convex("(x-1)^2+(y-3)^2", hull))
centers = m.triangle_centers(m.Triangle(P(0,0), P(4,0), P(1,1)))
print(centers.orthocenter, centers.nine_point_center)
for step in centers.steps:
    print(step.theorem, step.conclusion)
```

`optimize_convex`는 입력점의 볼록껍질에서 이차식의 극값을 구하고 극값을 만드는 후보점을 반환한다. 한 변 전체가 최적이면 그 변의 끝점이 후보에 포함될 수 있다. `triangle_centers`는 외심, 무게중심, 수심과 구점원을 구하고 아홉 점을 정확한 좌표로 검산한다.

```sh
python -m mith solve "x+y=7" "xy=10"
python -m mith solve "(x-2)^2 <= 0"
python -m mith roots "x^3-x-1" --digits 18
python -m mith inequality "x^2-1" --denominator "x-1"
```



## 0.10.0의 미적분 풀이

```python
import mith as m

analysis = m.analyze_function("x^4-2x^2")
print(analysis.stationary, analysis.inflections)

extrema = m.extrema("(x^2-2)^2", -2, 2)
print(extrema.minimum, extrema.minimizers)

area = m.area_between("x^2", 2, 0, 2)
print(area.bounds(20))
```

`analyze_function`은 일차와 이차 도함수의 근과 구간별 부호를 구한다. 도함수의 부호가 유지되는 정지점은 극값에서 제외하고, 이차 도함수의 부호가 실제로 바뀌는 점만 변곡점으로 반환한다.

`extrema`는 닫힌 유리수 구간에서 차수가 최대 12인 다항식의 전역 극값을 구한다. 한 값이 여러 후보에서 나오면 모든 위치를 모은다. 함수가 일정하거나 구간이 한 점이면 `all_points`가 참이고 `minimizers`와 `maximizers`에는 대표점이 담긴다. 무리수 극값은 인증 구간을 가진 `RealRoot`로 표현할 수 있다. 서로 가까운 대수적 값을 계산 한도 내에 구분하기 어려우면 예외를 반환한다.

`area_between`은 차의 부호가 바뀌는 구간을 나눠 정적분한다. 넓이는 `constant`와 `terms`에 정확한 식으로 저장된다. `terms`가 비어 있으면 `constant`가 정확한 넓이다. 각 항에 유리수 구간 산술을 적용한 전체 구간은 `bounds(digits)`로 읽는다. 이 옵션은 매개변수의 분리 정밀도를 지정하므로 최종 합의 폭이 항상 10의 음의 거듭제곱 한 단위 이내로 보장되지는 않는다.

```sh
python -m mith analyze "x^4-2x^2"
python -m mith extrema "(x^2-2)^2" -2 2
python -m mith area "x^2" "2" 0 2
```

