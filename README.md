# 한국어 공문서 문체 변환

`korean-official-writing`은 업무 메모나 한국어 초안을 공공기관 보고서와 공문에 맞게 다듬는 AI 스킬입니다. 보고서에는 요점별 글머리표를, 공문·안내·회신에는 독자에게 바로 전달할 수 있는 완결된 문장을 씁니다. 문체를 바꿀 때도 원문의 수치, 일정, 조건과 ‘검토 예정’, ‘확정’, ‘완료’ 같은 추진 상태를 그대로 살립니다.

## 변환 전후 예시

**Before · 음슴체 업무 메모**

> 교육 신청 20건 들어왔음. 추가 접수할지는 다음 주에 검토할 예정임.

**After · 업무보고에 넣을 때**

- 교육 신청 20건 접수
- 다음 주 추가 접수 여부 검토 예정

**After · 문의에 공문으로 회신할 때**

> 교육 신청 20건을 접수했습니다. 추가 접수 여부는 다음 주에 검토할 예정입니다.

두 결과 모두 이미 접수한 실적은 ‘20건’으로, 다음 주에 할 일은 ‘추가 접수 여부 검토’로 표현합니다. [더 많은 변환 예시](references/examples.md)

## 사용 방법

### 1. Codex에 스킬 설치하기

Git과 Codex CLI가 있는 환경에서 저장소를 내려받습니다. 이미 내려받았다면 저장소 폴더에서 설치 단계부터 시작하세요.

```sh
git clone https://github.com/eunhee-dev/korean-official-writing.git
cd korean-official-writing
```

모든 프로젝트에서 쓰려면 운영체제에 맞는 명령을 실행하세요.

**Windows · PowerShell 7**

```powershell
.\scripts\install.ps1 -Scope Global
```

**macOS 또는 Linux · Bash**

```bash
./scripts/install.sh --global
```

Codex CLI에서 `/skills`를 입력해 `korean-official-writing`이 보이는지 확인하세요. 설치 직후 목록에 보이지 않으면 Codex를 다시 시작하세요. 문체 변환에는 별도 Python 설치나 API 키가 필요하지 않습니다.

### 2. 문서 용도와 원문을 함께 입력하기

아래 요청을 Codex 대화창에 붙여 넣어 위의 보고서 예시를 시도해 보세요.

```text
$korean-official-writing
다음 메모를 업무보고에 넣을 개조식으로 다듬어 줘.

교육 신청 20건 들어왔음. 추가 접수할지는 다음 주에 검토할 예정임.
```

같은 메모로 공문을 쓰려면 요청을 “교육 신청 현황을 문의한 분에게 보낼 회신 공문으로 다듬어 줘”로 바꾸세요. 기본 응답에는 변환문만 담깁니다.

| 필요한 결과 | 요청 예시 |
| --- | --- |
| 추진과제명 한 줄 | “아래 계획을 추진과제명 한 줄로 줄여 줘.” |
| 기존 초안 교정 | “아래 실행계획의 표와 체크박스를 유지하고 문체만 다듬어 줘.” |
| 지정 자료에 근거한 보고서 | “첨부한 신청자 설문과 신청서 개편안을 근거로 개편 필요성을 써 줘. Markdown 각주로 출처를 표시해 줘.” |

자료를 바탕으로 작성할 때는 근거로 쓸 자료와 작성할 항목을 함께 지정하세요. Markdown 보고서에서는 근거가 있는 문장에 각주를 달고 해당 절 끝의 `출처`에 문서명과 쪽 또는 절을 모읍니다. [자료 기반 작성 예시](references/examples.md#자료에-근거한-보고서-항목-작성) · [추진과제명 예시](references/examples.md#경영목표와-세부-과제)

## 설치 관리

| 설치 범위 | 링크 위치 | 사용 범위 |
| --- | --- | --- |
| Global | `~/.agents/skills/korean-official-writing` | 사용자 계정의 모든 프로젝트 |
| Local | `<프로젝트>/.agents/skills/korean-official-writing` | 지정한 프로젝트 |

특정 프로젝트에서만 쓰려면 아래 예시 경로를 **스킬을 사용할 프로젝트 폴더**로 바꿔 실행하세요.

```powershell
.\scripts\install.ps1 -Scope Local -ProjectPath 'C:\path\to\project'
```

```bash
./scripts/install.sh --local --project-path '/path/to/project'
```

- **상태 확인과 미리 보기** — 설치 명령에 PowerShell은 `-Status`, Bash는 `--status`를 붙이면 링크 위치, 원본, 버전을 확인할 수 있습니다. 설치·제거 전 변경 사항을 보려면 `-WhatIf` 또는 `--dry-run`을 붙이세요. 두 범위에 같은 스킬이 있으면 Codex의 `/skills`에서 경로를 확인하세요.
- **업데이트와 버전 고정** — 로컬 설치는 원본 저장소를 링크하므로 `git pull --ff-only`로 받은 변경과 커밋 전 수정도 바로 반영됩니다. 특정 버전을 계속 쓰려면 별도 체크아웃에서 `git switch --detach <태그-또는-커밋>`으로 버전을 선택하고 그 폴더를 링크하세요.
- **제거와 이동** — 설치할 때 쓴 명령에서 `install.ps1`을 `uninstall.ps1`로, `install.sh`를 `uninstall.sh`로 바꾸고 같은 범위와 경로를 지정하세요. 제거 스크립트는 설치 기록과 일치하는 링크와 기록만 지우며 원본을 보존합니다. 원본 폴더를 옮길 때는 먼저 링크를 제거하고 새 위치에서 설치하세요. 이미 옮겼다면 제거 시 `-ExpectedSourcePath` 또는 `--expected-source-path`로 이전 원본 경로를 지정할 수 있습니다.

Windows 설치 스크립트는 심볼릭 링크 생성에 실패하면 디렉터리 링크인 Junction을 시도합니다. Junction을 통한 스킬 인식은 Windows Codex CLI `0.172.0`에서 확인했습니다. 운영체제별 링크 동작과 검증 환경은 [설치·배포 검증 기록](docs/v1.2-verification.md)에서 확인할 수 있습니다.

## 배포와 개발

ChatGPT Work용 플러그인 ZIP은 저장소 루트에서 Python 3.10 이상으로 생성합니다.

```sh
python scripts/package.py
```

생성 경로는 `dist/korean-official-writing-v<버전>.zip`입니다. ZIP은 패키징 시점의 스킬을 담으므로 변경 사항을 배포하려면 새 ZIP을 만들어야 합니다. 배포 권한이 있는 사용자는 플러그인 포털의 **Upload plugin**에서 ZIP을 제출할 수 있습니다. 이 저장소에서 검증한 범위는 로컬 패키지 구조와 무결성까지이며, 실제 업로드·게시·설치는 미검증입니다. 공개 라이선스는 미정입니다. [배포 형식과 공식 문서 확인 기록](docs/distribution-sources.md)

개발 검증에는 다음 명령을 사용합니다.

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s evals/scripts -p 'test_*.py' -v
python evals/scripts/evaluate.py validate evals/datasets/development.jsonl
python evals/scripts/evaluate.py validate evals/datasets/holdout.jsonl
python scripts/package.py
```

- 문체 선택과 의미 보존 기준은 [스킬 지침](SKILL.md)과 [상세 문체 가이드](references/style-guide.md)에 있습니다.
- 문체 평가에 사용한 사례, 실행 조건과 한계는 [평가 안내](evals/README.md)에 있습니다.
- 릴리스할 때는 [버전](VERSION)과 [변경 이력](CHANGELOG.md)을 갱신하고 테스트와 패키지 검증을 마친 뒤 해당 커밋에 버전 태그를 붙입니다.
