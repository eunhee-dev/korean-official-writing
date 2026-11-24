"""조건명을 숨긴 평가자 입력을 만들고 매핑을 별도 파일에 보관한다."""

import argparse
import json
import random
from pathlib import Path

from evaluate import load_jsonl, rule_alerts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--arm", action="append", nargs=2, metavar=("NAME", "OUTPUTS"), required=True)
    args = parser.parse_args()
    cases = {r["id"]: r for r in load_jsonl(args.dataset)}
    pool = []
    for name, path in args.arm:
        results = {r["id"]: r["output"] for r in load_jsonl(path)}
        if set(results) != set(cases):
            raise ValueError(f"{name}: 출력 ID 누락 또는 추가")
        for case_id, output in results.items():
            source = cases[case_id]
            pool.append((name, case_id, {"request": source["request"], "input": source["input"], "output": output,
                        "category": source["category"], "must_preserve": source["must_preserve"],
                        "allowed_changes": source["allowed_changes"], "forbidden": source["forbidden"],
                        "rule_alerts": rule_alerts(source["input"], output, source)}))
    random.Random("blind-v1.1.0").shuffle(pool)
    if args.out.exists() and any(args.out.iterdir()):
        raise ValueError("기존 블라인드 입력을 덮어쓰지 않습니다")
    args.out.mkdir(parents=True, exist_ok=True)
    mapping = {}
    for i, (name, case_id, item) in enumerate(pool, 1):
        blind_id = f"J{i:03d}"
        mapping[blind_id] = {"arm": name, "case_id": case_id}
        item["id"] = blind_id
        part = args.out / f"part-{(i - 1) % 3 + 1}.jsonl"
        with part.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")
    (args.out / "key.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"블라인드 평가 입력 {len(pool)}건, 각 3분할: {args.out}. key.json은 평가자에게 제공하지 마세요.")


if __name__ == "__main__":
    main()
