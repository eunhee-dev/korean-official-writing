# Korean Official Writing Skill

한국어 구어체·비격식 초안을 공공기관 정책·전략 보고서와 공문의 문체로 다듬는 **instruction-only Agent Skill**이다. 현재 작업판은 **v1.1.0 후보**다. 동일 조건의 A/B/C 비교와 독립 홀드아웃 검증은 아직 미실행이며, 확인된 결과와 한계는 평가 보고서에 기록한다.

문체를 바꾸면서 사실·수치·일정·기관명·추진 상태·불확실성·Markdown 구조를 유지한다. 별도 프로그램, API 키, 런타임 설치 없이 Skill을 읽을 수 있는 에이전트에서 사용한다.

## 목차

- [기능과 원칙](#기능과-원칙)
- [프로젝트 구성](#프로젝트-구성)
- [지금 사용하기](#지금-사용하기)
- [Codex 로컬 설치](#codex-로컬-설치)
- [출력 예](#출력-예)
- [근거 자료](#근거-자료)
- [검증과 개발](#검증과-개발)
- [버전 범위와 공개 준비](#버전-범위와-공개-준비)

## 기능과 원칙

| 모드 | 적용 | 출력 |
| --- | --- | --- |
| Report Mode | 기본값. 업무보고·정책·전략·경영계획·사업계획·실적·조치 결과·현안 분석 | 간결한 개조식, 문맥에 맞는 명사형 표현 |
| Official Prose Mode | 공문·공식 안내·요청·설명 또는 명시적 선택 | 주어·서술어 관계가 명확한 서술형 |

사용자가 지정한 모드가 문서 유형보다 우선한다. 문서 유형도 지정하지 않으면 Report Mode를 적용한다. 기본 응답은 변환문만 제공하며, 적절한 원문은 수정하지 않는다.

- 의미 보존을 간결성보다 우선한다.
- 검토·예정·추진·확정·완료, 목표·실적, 기대·확인된 효과를 구별한다.
- `약`, `일부`, `미확정`, `~일 가능성`을 불필요한 수식어로 제거하지 않는다.
- 명사형을 강제하거나 정책 방향·성과·근거를 추가하지 않는다.
- 사용자가 제공한 Markdown 제목·목록·표·링크·인용을 보존한다.
- 사실 조사나 법령 적합성 검토는 별도 작업이다. 원문 자체의 사실 정확성을 보증하지 않는다.

## 프로젝트 구성

| 경로 | 역할 |
| --- | --- |
| `SKILL.md` | 필수 메타데이터, 모드 선택, 변환·대조 절차 |
| `agents/openai.yaml` | OpenAI용 선택 UI 메타데이터 |
| `references/style-guide.md` | 8개 분석 항목, 상세 변환 규칙 |
| `references/examples.md` | 합성 입력·출력 예와 피해야 할 변환 |
| `references/sources.md` | 공식 자료의 출처·발행일·열람 범위·한계 |
| `evals/test-cases.md` | 기존 24개 사례와 당시 0~2점 평가 기준 |
| `evals/datasets/` | 개발 24개·독립 검증용 합성 16개 구조화 사례 |
| `evals/rubrics/`, `evals/prompts/` | 공통 0~5점 척도와 변환·블라인드 평가 지시 |
| `evals/scripts/` | 입력 격리, 잠재 오류 검사, 결과 집계·회귀 비교용 개발 도구 |
| `evals/README.md`, `evals/reports/` | 재현 절차와 새 평가 결과 |
| `evals/evaluation-report.md` | 실제 출력, 판정, 수정 사항, 미실행 항목 |
| `AGENTS.md` | 한국어 문서·커밋, 의미 보존, 평가·Git 규칙 |
| `README.md` | 사용·설치·개발 안내 |
| `.gitignore`, `.gitattributes` | 로컬 임시 파일 제외, 텍스트 줄바꿈 관리 |

Skill 실행용 `scripts/` 디렉터리는 없다. `evals/`의 Python 표준 라이브러리 도구는 개발용이며 일반 문체 변환 시 읽거나 설치할 필요가 없다.

## 지금 사용하기

이 폴더의 `SKILL.md`를 읽도록 명시하면 로컬 파일에 접근하는 에이전트에서 바로 활용할 수 있다. 루트에 파일이 있다는 사실만으로 제품의 Skill 선택기에 자동 등록되지는 않는다.

```text
현재 프로젝트의 SKILL.md를 읽고 korean-official-writing 규칙을 적용해 줘.
Report Mode로 다음 문장을 다듬어 줘.

내년부터 운영 방식을 바꿀 수 있는지 검토해 볼 예정이야.
```

다른 프로젝트나 LLM Wiki에서 사용할 때는 `SKILL.md`의 실제 경로를 지정하거나 아래처럼 필요한 파일을 설치한다. 사용자별 문체 기억이나 피드백 자동 축적은 이 버전에 포함하지 않는다.

## Codex 로컬 설치

Codex의 저장소별 검색 위치는 `.agents/skills`이며, 사용자 공통 위치는 `~/.agents/skills`다. 설치할 폴더 이름은 `korean-official-writing`으로 유지한다. 위치와 호출 방식은 [OpenAI 공식 안내](https://learn.chatgpt.com/docs/build-skills)를 기준으로 한다(확인일: 2026-11-23).

다음 명령은 **이 저장소의 루트에서** 실행하는 사용자 공통 설치 예다. 같은 이름의 폴더가 있으면 중단하여 기존 설치를 보호한다. 이번 개발 작업에서는 설치 명령을 실행하지 않았다.

Windows PowerShell:

```powershell
$skillTarget = Join-Path $HOME '.agents/skills/korean-official-writing'
if (Test-Path -LiteralPath $skillTarget) { throw '기존 설치가 있습니다. 내용을 먼저 비교하세요.' }
New-Item -ItemType Directory -Force -Path $skillTarget | Out-Null
Copy-Item -LiteralPath './SKILL.md', './references', './agents' -Destination $skillTarget -Recurse
```

macOS / Linux:

```bash
skill_target="$HOME/.agents/skills/korean-official-writing"
if [ -e "$skill_target" ]; then
  printf '%s\n' '기존 설치가 있습니다. 내용을 먼저 비교하세요.'
else
  mkdir -p "$skill_target" && cp -R SKILL.md references agents "$skill_target/"
fi
```

특정 프로젝트에서만 사용하려면 대상 경로를 `<프로젝트>/.agents/skills/korean-official-writing`으로 바꾼다. 한 환경에 같은 이름의 Skill을 중복 설치하지 않는다. 소스 수정 후 설치 복사본을 갱신할 때는 변경 내용을 먼저 비교한다.

설치 후 Codex에서 `/skills` 또는 `$`로 확인하고 다음과 같이 사용한다.

```text
$korean-official-writing
Official Prose Mode로 다듬어 줘.

지원 가능한지는 아직 검토하고 있고, 결과가 나오면 알려 드릴게요.
```

ChatGPT에서는 별도로 설치·등록되어 선택기에 나타난 Skill을 `@`로 선택한다. 이번 작업은 로컬 프로젝트 개발이며 ChatGPT 개인 Skill 등록이나 플러그인 배포를 수행하지 않았다. 선택기에 없는 경우 우선 로컬 파일 경로를 지정하는 방식을 사용한다.

## 출력 예

입력:

> 내년부터 운영 방식을 바꿀 수 있는지 검토해 볼 예정이야.

Report Mode:

> 내년부터 운영 방식 변경 가능 여부 검토 예정

Official Prose Mode:

> 내년부터 운영 방식을 변경할 수 있는지 검토할 예정입니다.

`운영 방식 변경 확정`으로 변환하지 않는다. 예시는 합성 문장이며 실제 정책을 설명하지 않는다. 다양한 경계 사례는 [사례집](references/examples.md)을 참고한다.

## 근거 자료

국가법령정보센터의 문서 작성 규정, 국립국어원의 공공언어 가이드, 교육부의 2025·2026년 업무계획 발표, 행정안전부의 2025년 추진계획·보도자료, 한국환경산업기술원의 경영전략 페이지를 검토했다.

일부 자료는 웹 본문만 확인했다. 발행일이 없는 페이지는 미확인으로 표시했으며, 게시 정보만 확인한 행정업무 운영 편람은 분석 근거와 구분했다. 정확한 문서명·날짜·URL·분석 범위는 [출처 기록](references/sources.md)에 있다.

## 검증과 개발

[기존 평가 사례](evals/test-cases.md)의 24개 입력을 과거 두 배치에서 실제 변환하여 23개 통과, 1개 실패로 판정했다. 이 기록의 조건과 당시 점수는 [초기 평가 보고서](evals/evaluation-report.md)에 있다. 별도 30개 비교 배치의 결과는 [v1.0 보고서](evals/evaluation-report-v1.md)를 참고한다. 새 평가의 입력, 척도, 중대 오류 판정, 실행 절차 및 실제 수행 범위는 [평가 안내](evals/README.md)와 [v1.1 보고서](evals/reports/v1.1-evaluation.md)에 기록한다. 두 점수 체계를 직접 비교하지 않는다.

Git 커밋은 한국어 Conventional Commits 형식을 사용한다. 변경 파일을 검토한 뒤 논리적인 단위로 명시하여 stage하고 커밋한다. 원격 저장소 생성·연결이나 push는 별도 지시가 있을 때만 한다. 자세한 개발 규칙은 [AGENTS.md](AGENTS.md)를 따른다.

## 버전 범위와 공개 준비

Skill에는 두 문체 모드와 공개 자료 기반 가이드가 포함된다. 평가 도구와 데이터는 개발 영역에만 둔다. HWP/HWPX 변환, 문서 구조 생성, 자동 사실검증, 개인별 기억 저장은 구현하지 않는다.

다음 버전 후보:

- 여러 모델·반복 실행으로 표현 강도 보존과 불필요한 확인 요청을 비교
- 긴 문서, 혼합 문체, 표·각주·기존 인용에 대한 회귀 평가 확대
- 사용자가 동의하여 제공한 수정 피드백을 기준으로 문체 선호 규칙 정교화
- 기관별 차이는 기본 규칙과 분리하여 선택적으로 적용

오픈소스 지향 프로젝트이며, **공개 라이선스는 아직 지정하지 않았다**. 공개 배포 전에 소유자가 라이선스를 선택해야 한다. 공식 자료의 이용 조건과 이 프로젝트 자체 문서의 배포 조건은 구분한다. 원격 저장소 생성과 공개 배포는 이번 작업에 포함하지 않는다.
