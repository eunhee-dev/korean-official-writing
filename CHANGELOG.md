# 변경 이력

## v1.2.0 — 2026-11-24

- Windows PowerShell과 macOS/Linux Bash의 Global·Local 링크 설치, 상태 조회, 안전한 제거 기능을 추가했다. Windows는 Symbolic Link 실패 시 Junction을 시도한다.
- `VERSION`을 패키지 버전의 단일 원본으로 정하고, 실행 리소스만 담은 재현 가능한 플러그인 ZIP 생성 도구를 추가했다.
- 설치·제거·패키징 테스트, 운영체제별 CI, 한국어 설치·업데이트·롤백 문서를 추가했다. 기존 문체 변환 규칙과 평가 데이터는 변경하지 않았다.
- Windows Codex CLI `0.172.0`에서 Junction Skill 탐색을 실측했다. ChatGPT Work 업로드는 별도 확인이 필요한 항목으로 명시했다.

### 검토 보완 — 2026-11-25

- Codex 호환 manifest의 필수 표시 항목과 SVG 아이콘을 추가하고, ZIP 내부 형식·필수 파일·타입·길이·허용값의 회귀 검사를 보강했다.
- Windows 테스트에서 PowerShell 하위 프로세스의 UTF-8 출력 인코딩을 지정하여 한국어 기본 코드 페이지의 디코딩 오류를 방지했다.
- 이전 로컬 검증과 이번 샌드박스의 링크 생성 제한을 구분하여 기록했다.

## v1.1.0 후보 — 2026-11-24

- 개발 24건을 구조화하고 합성 홀드아웃 16건을 Skill 수정 전 고정했다.
- 공통 0~5점 가중 척도, 중대 오류, 사람 검토, 규칙 경고 및 비교 절차를 마련했다.
- 준비 프롬프트와 실제 실행을 분리하고 출력 해시·실행 조건 검증 후에만 집계하도록 했다. 추가 수치·기관명 후보와 날짜 표기 정규화도 검사한다.
- 약속·결정에 대한 부정의 범위를 보존하고 관계 표현의 중복을 줄이는 규칙을 보강했다. B1·B09의 미확약 해석 위험과 B2·B09의 중복 표현 관찰에 근거한다.
- 남은 C 출력 24건의 자기 진단과 A/C의 출처 한계, 미실행된 동조건 비교·홀드아웃은 [`evals/reports/v1.1-evaluation.md`](evals/reports/v1.1-evaluation.md)에 기록했다. 검증 전 성능 향상을 선언하지 않는다.
- 로컬 커밋 전 결과 파일 덮어쓰기 차단, 과거 경고 재생성, 17건 실제 변환의 자기 검토와 도구 검증을 수행했다. 조건과 한계는 [커밋 전 검토 기록](evals/reports/v1.1-commit-review.md)에 남겼다.

## 이전 기록

- v1.0 비교 배치와 수정 이력: [`evals/evaluation-report-v1.md`](evals/evaluation-report-v1.md).
- v0.1.0 24건 초기 평가: [`evals/evaluation-report.md`](evals/evaluation-report.md).
