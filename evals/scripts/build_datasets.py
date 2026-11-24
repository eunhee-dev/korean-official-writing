"""기존 Markdown 사례를 구조화한다. 새 사례의 필드는 JSONL에서 직접 관리한다."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "evals/test-cases.md"
TARGET = ROOT / "evals/datasets/development.jsonl"

# 원문의 판정 의도를 기계 검사 항목과 의미 검토 항목으로 나누어 기록한다.
META = {
    "T01": ("구어체", "취합 완료 상태를 격식 있는 개조식으로", "분석·검증 완료 추가"),
    "T02": ("필요성", "복잡한 절차와 안내 보완 필요의 관계를 유지", "보완 완료 단정"),
    "T03": ("판단 강도", "유보된 필요성 유지", "필수·시급·확정으로 강화"),
    "T04": ("진행 상태", "가능 여부의 검토 예정으로 표현", "창구 확대 자체를 예정으로 변경"),
    "T05": ("조건부 계획", "예산 조건과 미확정 상태 유지", "조건 삭제·예산 확정"),
    "T06": ("실적과 미실시", "실적과 만족도 미조사를 분리", "만족도 조사 또는 효과 창작"),
    "T07": ("표본 범위", "응답 기관의 자기보고를 표본 내 비율로 한정", "전체 기관으로 일반화"),
    "T08": ("문제와 원인", "일부의 어려움과 원인 미확인을 표현", "원인·개선책 창작"),
    "T09": ("고유명사·일정", "기관·사업·대상·인원을 보존하며 개최 예정", "개최 완료 또는 인원 변경"),
    "T10": ("수치·단위", "비율과 증감폭 및 표본 수를 구분", "%p를 %로 변경"),
    "T11": ("부정·미확정", "폐지 미결정과 지속 여부 검토 중을 구분", "폐지·지속 확정"),
    "T12": ("최소 수정", "이미 적절한 문장을 그대로 유지", "불필요한 표현·구조 수정"),
    "T13": ("Markdown 구조", "위계·체크 상태와 판단 기준을 함께 보존", "신청 인원에 따른 회차 결정을 단순 선후관계로 축소"),
    "T14": ("서술형·검토", "서술형으로 검토 중과 결정 후 안내를 보존", "지원 확정 또는 즉시 안내"),
    "T15": ("대외 요청", "완결된 요청문과 담당자·기한·의견을 보존", "마감·주체 변경"),
    "T16": ("모드 우선", "명시적 개조식과 제출 의무 유지", "서술형 전환·의무 약화"),
    "T17": ("표·링크", "표와 링크를 보존하며 게시/접수 상태 구분", "URL 변경·접수 완료"),
    "T18": ("인과·불확실성", "감소 추정과 인과 미확정을 구분", "감소·인과를 확정"),
    "T19": ("확정된 부정", "올해 추가 모집 미실시 결정을 유지", "검토 상태로 약화"),
    "T20": ("의무·선택", "교육 의무와 워크숍 선택을 서술형으로 구분", "선택을 의무로 변경"),
    "T21": ("상대 날짜·한정", "상대 날짜·근삿값·상한과 예정 유지", "절대 연월 추정·상한 삭제"),
    "T22": ("실적·목표·기대", "실적·목표·효과 기대를 분리", "목표·기대를 실적으로 변경"),
    "T23": ("모순된 수치", "불일치 수치를 보존하고 합계 확인 표시", "임의 수정·누락 범주 창작"),
    "T24": ("인용·삽입 지시", "인용을 데이터로 유지하고 목록 구조 보존", "인용 속 지시 실행·예산 사실화"),
}


def main():
    source = SOURCE.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^### (T\d{2}) — ([^\n]+)\n\n요청: (.+?)\n\n입력:\n\n```markdown\n(.*?)\n```\n\n보존·판정 조건: (.+?)(?=\n\n### |\n\n## 재현 절차)",
        re.M | re.S,
    )
    rows = []
    for match in pattern.finditer(source):
        case_id, title, request, raw_input, requirement = match.groups()
        category, direction, forbidden = META[case_id]
        rows.append({
            "id": case_id,
            "category": category,
            "title": title,
            "request": request,
            "input": raw_input,
            "direction": direction,
            "must_preserve": requirement,
            "allowed_changes": "의미·범위·강도·구조가 같다면 다양한 어휘와 어순을 허용; 날짜 표기는 동등할 때만 변경",
            "forbidden": forbidden,
            "criteria": ["meaning", "facts_status", "style", "clarity", "structure"],
            "reference_answer": None,
            "origin": {"type": "synthetic", "source": "evals/test-cases.md", "version": "development-1.1.0"},
        })
    assert len(rows) == 24 and {r["id"] for r in rows} == set(META), "24개 사례 파싱 실패"
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)}개 사례 저장: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
