# 문체 변환 평가 실행

평가 도구는 Skill과 분리된 Python 표준 라이브러리 스크립트다. 변환과 채점은 별도의 모델 대화에서 실행한다.

## v2.0.0 보고서 평가

- v1.3.3과 v2.0.0의 문체 비교에는 같은 보고서 15건을 쓴다. v1.3.3 비교 사례 중 보고서 요청인 R01–R14와 R16의 요청·원문·보존 조건을 그대로 가져왔다. 서술형 R15와 당시 채점 척도는 `v1.3.3` 태그에서 확인할 수 있다. [비교 데이터셋](datasets/report-only-v2.0.0.jsonl)
- 두 버전의 출력에 같은 개조식 문체 기준과 기존 가중치·중대 오류 기준을 적용한다. 버전명은 채점 전에 가린다. [개조식 보고서 채점 척도](rubrics/evaluation-rubric.md)
- 모드 선택 문구 없이 스킬을 호출했을 때의 개조식 출력과, 서술형 공문·공식 회신 요청에서의 자동 호출 여부는 CLI 실행으로 확인한다. 호출 판정은 문체 점수에 포함하지 않는다.

## 이전 평가 기록

개발용 24건은 [개발 사례](test-cases.md)와 [개발용 데이터셋](datasets/development.jsonl)에 대응하고, 독립 검증용 합성 16건은 [홀드아웃](datasets/holdout.jsonl)에 있다. 홀드아웃은 2026-11-24 Skill 수정 **전** 작성해 SHA-256 `dd706fa9d071155b5a3511d33a8da7dc0ae665d2ab87c4c610fbc1c75ed09280`으로 고정했다. Git 인덱스 쓰기 제한으로 당시 선행 커밋은 불가했다.

## 평가 순서

1. `python evals/scripts/evaluate.py validate evals/datasets/report-only-v2.0.0.jsonl`로 비교할 데이터를 확인한다.
2. 수정 **전** Skill의 커밋과 비교할 후보판의 SHA를 기록한다. 참조 문서가 포함된 동일 스냅샷을 사용한다.
3. `prepare`에서 동일한 데이터셋으로 두 버전의 사례별 프롬프트를 생성한다. v2.0.0 비교에서 B는 `--condition B --skill-rev v1.3.3 --skill-version v1.3.3`, C는 `--condition C --skill-dir . --skill-version v2.0.0`을 사용한다. 두 조건에 같은 `--model`과 `--settings`를 지정한다. `prepare`는 모델을 호출하지 않는다.
4. `prepare`의 `run.json`은 `execution_status=prepared`인 **미실행 명세**다. **각 TXT를 새 모델 대화에서 한 건씩** 실행한다. 동일 모델 ID·추론/온도/샘플링 설정을 고정하고, 변환자에게 보존 조건·채점표·예상 출력·이전 결과를 제공하지 않는다. 출력은 가공하지 말고 `{"id":"T01","output":"..."}` 형태의 `outputs.jsonl`에 기록한다. 배치 처리 시 사례별 독립 실행으로 표기하지 않는다.
5. 실제 모델 응답을 모두 받은 뒤 `python evals/scripts/evaluate.py finalize PREPARED/run.json PATH/outputs.jsonl PATH/run.json --executed-at 2026-12-03T13:00:00+09:00 --model MODEL_ID --settings SETTINGS --executor '수동 개별 호출' --independence independent`를 실행한다. 시각·모델·설정·독립성은 실행 사실대로 입력한다. 이 명령은 ID·입력 프롬프트 해시·출력 존재를 확인하지만 실제 호출의 진위까지 증명하지는 않는다. 미실행이면 실행 완료 메타데이터를 만들지 않는다.
6. `python evals/scripts/evaluate.py rules DATASET PATH/outputs.jsonl PATH/rule-alerts.jsonl`로 수치·단위·URL·인용·제목·목록·표·상태 표현의 **잠재 경고**를 생성한다. 수치 표현과 구조가 달라도 실제 오류가 아닐 수 있다. 확인된 오류는 독립 평가자가 별도로 기록한다.
7. 조건명을 가리고 원문, 요청, 출력, 사전 보존 조건, 경고, [`rubrics/evaluation-rubric.md`](rubrics/evaluation-rubric.md), [`prompts/judge.md`](prompts/judge.md)를 평가자에게 전달한다. LLM 평가는 초안일 뿐이다. 0~5 정수 다섯 항목, 근거, 오류 유형, 확인 여부, 사람 검토 필요 여부를 사례별 `reviews.jsonl`에 기록한다. `human_review_required=false`는 사람이 원문과 경고를 대조한 뒤에만 지정한다.
8. `python evals/scripts/evaluate.py summary DATASET PATH/run.json PATH/outputs.jsonl PATH/reviews.jsonl PATH/summary.json --judge JUDGE_ID`로 실제 출력과 검토 내용을 대조·집계하고 `python evals/scripts/evaluate.py compare BEFORE/summary.json AFTER/summary.json PATH/comparison.json`으로 비교한다. `summary`는 `prepared` 상태나 출력 해시 불일치를 거부한다. 비교 파일의 `comparable_same_settings=false`이면 점수 차이를 효과로 해석하지 않는다. 새로운 중대 오류는 평균 향상과 관계없이 보고한다. 동일 조건 반복 결과의 편차도 별도로 기록한다.
9. 개선 시 개발 사례의 실제 실패를 분석하고 일반화된 규칙만 고친다. 홀드아웃은 규칙과 평가 척도를 확정한 **뒤** 단 한 번 적용하며 출력이 개선 재료가 되는 순간 그 데이터셋을 독립 검증으로 부르지 않는다.

Windows PowerShell과 macOS의 Python 3.10+에서 같은 명령을 사용한다. 외부 모델 호출은 이 도구가 수행하지 않으므로 제공자별 CLI/API 어댑터를 사용할 수 있다. 실행이 막히면 `미실행`으로 기록하고 기존 자료를 새 실행으로 둔갑시키지 않는다. `results/legacy-v0.1`은 2026-11-23의 12건씩 두 배치 출력을 원문 그대로 가져온 역사적 기록이며 새 0~5점 평가는 아니다.

## 데이터·결과 형식

- JSONL 한 줄은 하나의 사례다. `id`, `category`, `request`, `input`, `direction`, `must_preserve`, `allowed_changes`, `forbidden`, `criteria`, `reference_answer`, `origin`을 유지한다. 여러 정답이 가능하므로 참고 답안과 문자열 일치를 채점하지 않는다.
- `origin.type=synthetic`은 실제 기관·정책 실적을 의미하지 않는다. 공개 자료를 사용하는 새 사례는 기관·문서명·발행일(미확인이면 미확인)·게시일·URL·열람일·열람 범위 및 짧은 변형 범위를 `origin`에 추가한다. 내부 문서·개인정보는 넣지 않는다.
- `run.json`은 준비 상태와 실행 완료 상태를 구분한다. 실행 완료 시 Skill 버전·커밋·SHA, 데이터셋 버전·SHA, 프롬프트·출력 SHA, 모델·설정·호출 독립성·시각을 기록한다. `outputs.jsonl`은 실제 입출력 중 출력을, dataset은 입력을 담는다. `reviews.jsonl`의 구조는 judge 프롬프트에 있다. 출처가 확인되지 않는 기존 출력은 `finalize`로 소급해 완료 처리하지 않는다.
- 결과 디렉터리의 파일을 덮어쓰지 않고 실행별 하위 폴더를 새로 만든다. 평가자·모델·설정이 다르면 직접 성능 차이로 해석하지 않는다.
