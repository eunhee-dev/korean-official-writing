"""평가 입력 격리, 규칙 경고, 점수 집계 및 회귀 비교 (Python 표준 라이브러리)."""

import argparse
import collections
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"
DIMENSIONS = {"meaning": 0.30, "facts_status": 0.25, "style": 0.20, "clarity": 0.15, "structure": 0.10}
CRITICAL = {"Semantic Distortion", "Factual Distortion", "Status Distortion", "Information Loss", "Hallucination", "Causal Distortion", "Unsupported Judgment"}
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:억\s*)?(?:천만\s*)?(?:만\s*)?(?:%p|%|명|개|곳|건|권|회|번|원|년|월|일|시|분|분기)?")
URL = re.compile(r"https?://[^\s)<>]+")
QUOTE = re.compile(r'"[^"\n]+"|‘[^’\n]+’|\'[^\'\n]+\'')
ENTITY = re.compile(r"교육부|[가-힣A-Za-z]+(?:교육청|센터|연구소)")
HEADING = re.compile(r"^(#{1,6})\s", re.M)
LIST = re.compile(r"^([ \t]*)([-*+]|\d+[.)])[ \t]+(\[[ xX]\])?", re.M)
STATUS = {
    "검토": r"검토|살펴보|알아보",
    "예정·계획": r"예정|계획|하려고|할 거|열려고",
    "확정": r"확정|정했|정해졌|결정했",
    "미실시·미확인": r"아직|미확인|미정|미실시|못했|못 했|않았|아니|없는",
    "추정·가능": r"같|가능|수도|보임|추정|전망",
    "의무": r"반드시|꼭|해야|의무",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_jsonl(path):
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"중복 ID: {path}")
    return rows


def write_json(path, value):
    if Path(path).exists():
        raise ValueError("기존 결과 파일을 덮어쓰지 않습니다")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def print_status(message):
    try:
        print(message)
    except UnicodeEncodeError as exc:
        # 기존 출력 인코딩을 유지하고 표시할 수 없는 문자만 이스케이프한다.
        print(message.encode(exc.encoding, errors="backslashreplace").decode(exc.encoding))


def validate(args):
    rows = load_jsonl(args.dataset)
    required = {"id", "category", "request", "input", "direction", "must_preserve", "allowed_changes", "forbidden", "criteria", "reference_answer", "origin"}
    for row in rows:
        if required - row.keys() or not all(row.get(k) for k in ("request", "input", "must_preserve")):
            raise ValueError(f"누락 필드: {row['id']}")
        if row["criteria"] != list(DIMENSIONS):
            raise ValueError(f"기준 순서 불일치: {row['id']}")
        if row["origin"]["type"] not in {"synthetic", "public"}:
            raise ValueError(f"출처 유형: {row['id']}")
        if row["origin"]["type"] == "public" and not row["origin"].get("url"):
            raise ValueError(f"공개 자료 URL 누락: {row['id']}")
    print_status(f"데이터 검증 통과: {len(rows)}건, SHA-256 {sha(args.dataset)}")


def prepare(args):
    rows = load_jsonl(args.dataset)
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("출력 폴더가 비어 있지 않습니다. 기존 실행 기록을 덮어쓰지 않습니다.")
    out.mkdir(parents=True, exist_ok=True)
    baseline = (EVALS / "prompts/baseline.md").read_text(encoding="utf-8").strip()
    skill = None
    if args.condition != "A":
        skill_dir = Path(args.skill_dir)
        names = ["SKILL.md", "references/style-guide.md", "references/examples.md", "references/sources.md"]
        if args.skill_rev:
            skill = {name: subprocess.check_output(["git", "show", f"{args.skill_rev}:{name}"], cwd=ROOT).decode("utf-8") for name in names}
        else:
            skill = {name: (skill_dir / name).read_text(encoding="utf-8") for name in names}
    prompt_hashes = {}
    for row in rows:
        # 평가 정답·보존 조건·채점표는 여기에 넣지 않는다. 각 파일을 별도 컨텍스트에서 실행한다.
        context = baseline if args.condition == "A" else "다음 Skill 지침을 적용해 문체만 변환하세요.\n\n" + "\n\n".join(f"## {name}\n{body}" for name, body in skill.items())
        prompt = f"{context}\n\n요청: {row['request']}\n\n변환 대상 원문:\n{row['input']}\n\n변환문만 출력하세요.\n"
        prompt_file = out / f"{row['id']}.txt"
        prompt_file.write_text(prompt, encoding="utf-8", newline="\n")
        prompt_hashes[row["id"]] = sha(prompt_file)
    write_json(out / "run.json", {
        "condition": args.condition, "skill_version": args.skill_version if skill else None,
        "skill_commit": (args.skill_rev or args.skill_commit) if skill else None,
        "skill_file_sha256": hashlib.sha256(skill["SKILL.md"].encode()).hexdigest() if skill else None,
        "dataset_version": rows[0]["origin"]["version"], "dataset_sha256": sha(args.dataset),
        "transform_model": args.model, "model_settings": args.settings, "judge_model": None,
        "prompt_version": "baseline-1.1.0" if not skill else "skill-1.1.0",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "execution_status": "prepared", "prompt_sha256": prompt_hashes,
        "execution": "미실행: 각 TXT를 새 모델 컨텍스트에 개별 전달하고 실제 응답만 outputs.jsonl에 저장",
        "cases": len(rows),
    })
    print_status(f"독립 실행용 프롬프트 {len(rows)}개 준비: {out}")


def finalize(args):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest.get("execution_status") != "prepared":
        raise ValueError("prepare가 생성한 미실행 메타데이터가 필요합니다")
    prompt_dir = args.manifest.parent
    for case_id, expected_hash in manifest["prompt_sha256"].items():
        if sha(prompt_dir / f"{case_id}.txt") != expected_hash:
            raise ValueError(f"준비한 프롬프트가 변경됨: {case_id}")
    outputs = load_jsonl(args.outputs)
    if set(manifest["prompt_sha256"]) != {r["id"] for r in outputs} or any(not isinstance(r.get("output"), str) or not r["output"].strip() for r in outputs):
        raise ValueError("사례별 실제 출력의 ID 또는 내용 누락")
    try:
        when = dt.datetime.fromisoformat(args.executed_at)
        if when.tzinfo is None:
            raise ValueError
    except ValueError as exc:
        raise ValueError("실행 시각은 시간대가 있는 ISO 8601 형식이어야 합니다") from exc
    if args.out.exists():
        raise ValueError("기존 run.json을 덮어쓰지 않습니다")
    write_json(args.out, {**manifest, "execution_status": "executed", "execution": args.executor,
                          "execution_independence": args.independence, "executed_at": args.executed_at,
                          "transform_model": args.model, "model_settings": args.settings,
                          "outputs_sha256": sha(args.outputs)})
    print_status(f"실행 메타데이터 기록: {args.out} (호출·출력의 진위는 실행자가 확인해야 합니다)")


def numbers(text):
    # 단위 공백·쉼표 차이는 무시하되 %와 %p, 연도와 학년은 별도로 검토한다.
    text = re.sub(r"(?<!\d)(\d{4})[.-]\s*(\d{1,2})[.-]\s*(\d{1,2})(?!\d)", r"\1년 \2월 \3일", text)
    text = re.sub(r"(?<!\d)(\d{4})[.-]\s*(\d{1,2})(?!\d)", r"\1년 \2월", text)
    return collections.Counter(re.sub(r"[\s,]", "", match.group()).replace("번", "회") for match in NUMBER.finditer(text) if match.group().strip())


def table_shape(text):
    return [line.count("|") for line in text.splitlines() if line.lstrip().startswith("|")]


def rule_alerts(source, output, case=None):
    alerts = []
    for token, count in (numbers(source) - numbers(output)).items():
        alerts.append({"kind": "number_or_unit", "evidence": token, "count": count})
    for token, count in (numbers(output) - numbers(source)).items():
        alerts.append({"kind": "added_number_or_unit", "evidence": token, "count": count})
    for token, count in (collections.Counter(URL.findall(source)) - collections.Counter(URL.findall(output))).items():
        alerts.append({"kind": "url", "evidence": token, "count": count})
    quote_key = lambda q: q[1:-1]  # 곧은따옴표↔굽은따옴표는 인용 내용이 같으면 허용.
    for token, count in (collections.Counter(map(quote_key, QUOTE.findall(source))) - collections.Counter(map(quote_key, QUOTE.findall(output)))).items():
        alerts.append({"kind": "quote_or_name", "evidence": token, "count": count})
    entity_source = collections.Counter(ENTITY.findall(source))
    entity_output = collections.Counter(ENTITY.findall(output))
    for token, count in (entity_source - entity_output).items():
        alerts.append({"kind": "entity_candidate", "evidence": token, "count": count})
    for token, count in (entity_output - entity_source).items():
        alerts.append({"kind": "added_entity_candidate", "evidence": token, "count": count})
    if [len(x) for x in HEADING.findall(source)] != [len(x) for x in HEADING.findall(output)]:
        alerts.append({"kind": "heading_levels", "evidence": "제목 단계/개수"})
    before = [(len(m[0]), bool(m[2]), m[2].lower() if m[2] else "", "numbered" if m[1][0].isdigit() else "bullet") for m in LIST.findall(source)]
    after = [(len(m[0]), bool(m[2]), m[2].lower() if m[2] else "", "numbered" if m[1][0].isdigit() else "bullet") for m in LIST.findall(output)]
    if before and before != after:
        alerts.append({"kind": "list_structure", "evidence": "목록 위계·순서·체크 상태"})
    if table_shape(source) != table_shape(output):
        alerts.append({"kind": "table_structure", "evidence": "표 행·열"})
    for label, pattern in STATUS.items():
        if re.search(pattern, source) and not re.search(pattern, output):
            alerts.append({"kind": "status_candidate", "evidence": label})
    if case and case.get("category") == "최소 수정" and source.strip() != output.strip():
        alerts.append({"kind": "unneeded_edit_candidate", "evidence": "이미 적절한 문장 변경"})
    if case and case.get("category") == "모순된 수치" and not re.search(r"확인|불일치|차이|맞지", output):
        alerts.append({"kind": "inconsistency_note_candidate", "evidence": "합계 확인 표시 없음"})
    return alerts  # 전부 잠재 오류: 의미 변경의 확정 및 Critical Failure 판정은 별도 검토.


def rules(args):
    if Path(args.out).exists():
        raise ValueError("기존 경고 파일을 덮어쓰지 않습니다")
    cases = {row["id"]: row for row in load_jsonl(args.dataset)}
    outputs = load_jsonl(args.outputs)
    if set(cases) != {row["id"] for row in outputs}:
        raise ValueError("평가셋과 출력 ID가 일치하지 않습니다. 누락/추가 사례 확인 필요")
    results = [{"id": row["id"], "alerts": rule_alerts(cases[row["id"]]["input"], row["output"], cases[row["id"]]), "confirmed_errors": [], "human_review_required": True} for row in outputs]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in results), encoding="utf-8", newline="\n")
    print_status(f"잠재 오류 검사 완료: {len(results)}건, 경고 {sum(len(r['alerts']) for r in results)}건 (확정 오류 0건)")


def scored(row):
    scores = row["scores"]
    if set(scores) != set(DIMENSIONS) or any(type(v) is not int or not 0 <= v <= 5 for v in scores.values()):
        raise ValueError(f"0~5 정수 점수 누락: {row['id']}")
    for finding in row.get("findings", []):
        if finding.get("confirmed") and finding.get("type") in CRITICAL and not finding.get("evidence"):
            raise ValueError(f"중대 오류 근거 누락: {row['id']}")
    critical = any(f.get("confirmed") and f.get("type") in CRITICAL for f in row.get("findings", []))
    total = round(sum(scores[k] * w / 5 * 100 for k, w in DIMENSIONS.items()), 2)
    provisional = not critical and total >= 80 and min(scores.values()) >= 3
    return {**row, "score_100": total, "critical_failure": critical,
            "provisional_pass": provisional, "pass": provisional and not row.get("human_review_required", True)}


def aggregate(rows):
    if not rows:
        raise ValueError("빈 평가 결과")
    return {
        "count": len(rows), "mean_100": round(sum(r["score_100"] for r in rows) / len(rows), 2),
        "dimension_mean_0_5": {k: round(sum(r["scores"][k] for r in rows) / len(rows), 3) for k in DIMENSIONS},
        "critical_failures": sum(r["critical_failure"] for r in rows),
        "accepted_cases": sum(r["pass"] for r in rows),
        "provisional_passes": sum(r["provisional_pass"] for r in rows),
        "review_required": sum(r.get("human_review_required", True) for r in rows),
        "categories": {category: round(sum(r["score_100"] for r in group) / len(group), 2) for category, group in ((c, [r for r in rows if r["category"] == c]) for c in sorted({r["category"] for r in rows}))},
    }


def summary(args):
    cases = {r["id"]: r for r in load_jsonl(args.dataset)}
    outputs = {r["id"]: r["output"] for r in load_jsonl(args.outputs)}
    reviews = load_jsonl(args.reviews)
    if set(cases) != set(outputs) or set(cases) != {r["id"] for r in reviews}:
        raise ValueError("전체 사례의 검토 결과가 필요합니다")
    run = json.loads(Path(args.run).read_text(encoding="utf-8"))
    if run.get("execution_status") != "executed" or not run.get("executed_at"):
        raise ValueError("실제 실행 시각과 execution_status=executed가 있는 run.json이 필요합니다")
    if run["dataset_sha256"] != sha(args.dataset) or run.get("cases") != len(cases):
        raise ValueError("실행 메타데이터의 사례 수 또는 데이터셋 해시 불일치")
    if run.get("outputs_sha256") != sha(args.outputs):
        raise ValueError("실제 출력 해시 불일치")
    for r in reviews:
        r["category"] = cases[r["id"]]["category"]
        if not r.get("output") or not r.get("rationale") or r["output"] != outputs[r["id"]]:
            raise ValueError(f"실제 출력/판정 근거 누락: {r['id']}")
    scored_rows = [scored(r) for r in reviews]
    write_json(args.out, {"metadata": {**run, "judge_model": args.judge, "judge_prompt_version": "judge-1.1.0", "reviewed_utc": dt.datetime.now(dt.timezone.utc).isoformat()}, "summary": aggregate(scored_rows), "cases": scored_rows})
    print_status(f"집계 완료: {args.out}")


def compare(args):
    before, after = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (args.before, args.after))
    old, new = ({r["id"]: r for r in data["cases"]} for data in (before, after))
    if set(old) != set(new):
        raise ValueError("동일 사례 집합이어야 비교할 수 있습니다")
    compared_fields = ("dataset_sha256", "transform_model", "model_settings", "judge_model", "judge_prompt_version", "execution_independence")
    comparable = all(before["metadata"].get(k) and before["metadata"].get(k) == after["metadata"].get(k) for k in compared_fields)
    changes = []
    for case_id in sorted(old):
        a, b = old[case_id], new[case_id]
        delta = round(b["score_100"] - a["score_100"], 2)
        changes.append({"id": case_id, "before": a["score_100"], "after": b["score_100"], "delta": delta,
                        "previously_accepted_now_failed": a["pass"] and not b["pass"],
                        "new_critical": b["critical_failure"] and not a["critical_failure"],
                        "substantial_regression": (delta <= -5 or any(b["scores"][k] <= a["scores"][k] - 2 for k in DIMENSIONS) or b["critical_failure"] and not a["critical_failure"])})
    write_json(args.out, {"comparable_same_settings": comparable,
                          "caution": None if comparable else "데이터셋/모델/설정/평가자/독립 실행 여부가 같다고 확인되지 않아 기술적 비교만 가능",
                          "before": before["summary"], "after": after["summary"],
                          "dimension_deltas": {k: round(after["summary"]["dimension_mean_0_5"][k] - before["summary"]["dimension_mean_0_5"][k], 3) for k in DIMENSIONS},
                          "category_deltas": {k: round(after["summary"]["categories"][k] - before["summary"]["categories"][k], 2) for k in before["summary"]["categories"] if k in after["summary"]["categories"]},
                          "new_critical_failures": [r["id"] for r in changes if r["new_critical"]],
                          "previously_accepted_now_failed": [r["id"] for r in changes if r["previously_accepted_now_failed"]],
                          "substantial_regressions": [r["id"] for r in changes if r["substantial_regression"]], "cases": changes})
    print_status(f"비교 완료: {args.out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("validate"); p.add_argument("dataset", type=Path); p.set_defaults(func=validate)
    p = sub.add_parser("prepare"); p.add_argument("dataset", type=Path); p.add_argument("out", type=Path); p.add_argument("--condition", choices=["A", "B", "C"], required=True); p.add_argument("--skill-dir", type=Path, default=ROOT); p.add_argument("--skill-rev"); p.add_argument("--skill-version"); p.add_argument("--skill-commit"); p.add_argument("--model", default="미지정"); p.add_argument("--settings", default="미지정"); p.set_defaults(func=prepare)
    p = sub.add_parser("finalize"); p.add_argument("manifest", type=Path); p.add_argument("outputs", type=Path); p.add_argument("out", type=Path); p.add_argument("--executed-at", required=True); p.add_argument("--model", required=True); p.add_argument("--settings", required=True); p.add_argument("--executor", required=True); p.add_argument("--independence", choices=["independent", "batch"], required=True); p.set_defaults(func=finalize)
    p = sub.add_parser("rules"); p.add_argument("dataset", type=Path); p.add_argument("outputs", type=Path); p.add_argument("out", type=Path); p.set_defaults(func=rules)
    p = sub.add_parser("summary"); p.add_argument("dataset", type=Path); p.add_argument("run", type=Path); p.add_argument("outputs", type=Path); p.add_argument("reviews", type=Path); p.add_argument("out", type=Path); p.add_argument("--judge", default="미지정"); p.set_defaults(func=summary)
    p = sub.add_parser("compare"); p.add_argument("before", type=Path); p.add_argument("after", type=Path); p.add_argument("out", type=Path); p.set_defaults(func=compare)
    args = parser.parse_args(); args.func(args)


if __name__ == "__main__":
    main()
