"""Run Mith worked solutions from the terminal."""
import argparse

from . import analyze_function, area_between, explain, extrema, inequality, real_roots


def main():
    parser = argparse.ArgumentParser(prog="python -m mith")
    commands = parser.add_subparsers(dest="command", required=True)
    solve = commands.add_parser("solve", help="explain one equation, inequality or plane system")
    solve.add_argument("conditions", nargs="+")
    roots = commands.add_parser("roots", help="isolate all real roots of a polynomial")
    roots.add_argument("expression")
    roots.add_argument("--digits", type=int, default=8)
    signs = commands.add_parser("inequality", help="solve a comparison or rational sign problem")
    signs.add_argument("expression")
    signs.add_argument("--denominator")
    signs.add_argument("--relation", choices=("<", "<=", ">", ">=", "!="), default=">=")
    analysis = commands.add_parser("analyze", help="analyze polynomial monotonicity and inflections")
    analysis.add_argument("expression")
    closed = commands.add_parser("extrema", help="find extrema on a closed rational interval")
    closed.add_argument("expression")
    closed.add_argument("lower")
    closed.add_argument("upper")
    area = commands.add_parser("area", help="find the area between polynomial graphs")
    area.add_argument("first")
    area.add_argument("second")
    area.add_argument("lower")
    area.add_argument("upper")
    args = parser.parse_args()
    try:
        if args.command == "solve":
            result = explain(*args.conditions)
        elif args.command == "roots":
            result = real_roots(args.expression, digits=args.digits)
        elif args.command == "inequality":
            result = inequality(args.expression, denominator=args.denominator, relation=args.relation)
        elif args.command == "analyze":
            result = analyze_function(args.expression)
        elif args.command == "extrema":
            result = extrema(args.expression, args.lower, args.upper)
        else:
            result = area_between(args.first, args.second, args.lower, args.upper)
    except (ValueError, NotImplementedError, ZeroDivisionError) as exc:
        parser.exit(2, f"mith: {exc}\n")
    if args.command in {"analyze", "extrema", "area"}:
        for i, step in enumerate(result.steps, 1):
            print(f"{i}. {step.theorem} — {step.conclusion}")
        if args.command == "analyze":
            print("증가 구간", ", ".join(map(str, result.increasing)) or "없음")
            print("감소 구간", ", ".join(map(str, result.decreasing)) or "없음")
            labels = {"maximum": "극대", "minimum": "극소", "stationary": "부호 유지"}
            print("정지점", ", ".join(f"{x} ({labels[kind]})" for x, kind in result.stationary) or "없음")
            print("변곡점", ", ".join(map(str, result.inflections)) or "없음")
        elif args.command == "extrema":
            describe = lambda points: "구간 전체" if result.all_points else ", ".join(map(str, points))
            print("최솟값", result.minimum, "위치", describe(result.minimizers))
            print("최댓값", result.maximum, "위치", describe(result.maximizers))
        else:
            parts = [str(result.constant)] + [f"({k})·({v})" for k, v in result.terms]
            print("넓이", " + ".join(parts))
            if result.terms:
                print("근삿값", float(result))
    else:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

