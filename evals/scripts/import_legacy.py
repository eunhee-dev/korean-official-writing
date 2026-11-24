"""2026-11-23 보고서의 실제 24개 출력을 변경 없이 별도 기록으로 추출한다."""

import json
import re
from pathlib import Path

from evaluate import sha

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "evals/evaluation-report.md"
DEST = ROOT / "evals/results/legacy-v0.1"


def main():
    text = SOURCE.read_text(encoding="utf-8")
    section = text.split("## 첫 실행의 실제 출력과 판정", 1)[1].split("## 발견한 문제와 수정", 1)[0]
    matches = re.findall(r"^### (T\d{2}) — [^\n]+\n\n```(?:markdown|text)\n(.*?)\n```", section, re.M | re.S)
    assert len(matches) == 24 and len({case_id for case_id, _ in matches}) == 24
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "outputs.jsonl").write_text("".join(json.dumps({"id": case_id, "output": output}, ensure_ascii=False) + "\n" for case_id, output in matches), encoding="utf-8", newline="\n")
    (DEST / "run.json").write_text(json.dumps({
        "condition": "과거 Skill 적용, 12개씩 2개 배치; 사례별 독립 호출 아님",
        "skill_version": "v0.1.0 최초 평가판", "skill_commit": None,
        "skill_file_sha256": "40ec7ea920b3ba65ccabb798172e041b7fece8f9e8e30fc8e9231da00c41f7e3",
        "dataset_version": "development-1.1.0 (원문은 evals/test-cases.md)",
        "dataset_sha256": sha(ROOT / "evals/datasets/development.jsonl"),
        "transform_model": "당시 호스트 기본 모델, 정확한 ID 미확인", "model_settings": "미확인",
        "judge_model": "작성 에이전트 수동 검토", "prompt_version": "당시 지시, 현재 프롬프트와 다름",
        "executed_at": "2026-11-23 Asia/Seoul", "imported_from": "evals/evaluation-report.md",
        "source_sha256": sha(SOURCE), "cases": 24,
        "note": "과거 0~2점 평가; 현재 0~5점과 직접 비교 불가",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("기존 실제 출력 24건 추출 완료")


if __name__ == "__main__":
    main()
