# 설치 관리와 개발 가이드

## 링크 설치 관리

설치 스크립트는 Windows PowerShell 7과 macOS·Linux Bash를 지원한다. 전역 설치는 사용자 홈의 `.agents/skills/`에, 프로젝트 설치는 지정한 프로젝트의 `.agents/skills/`에 원본 저장소를 연결한다. Windows에서는 심볼릭 링크 생성에 실패하면 Junction을 시도한다.

| 작업 | Windows PowerShell 7 | macOS·Linux Bash |
| --- | --- | --- |
| 전역 설치 상태 | `.\scripts\install.ps1 -Scope Global -Status` | `./scripts/install.sh --global --status` |
| 프로젝트 설치 | `.\scripts\install.ps1 -Scope Local -ProjectPath 'C:\path\to\project'` | `./scripts/install.sh --local --project-path '/path/to/project'` |
| 전역 링크 제거 | `.\scripts\uninstall.ps1 -Scope Global` | `./scripts/uninstall.sh --global` |
| 프로젝트 링크 제거 | `.\scripts\uninstall.ps1 -Scope Local -ProjectPath 'C:\path\to\project'` | `./scripts/uninstall.sh --local --project-path '/path/to/project'` |

- 프로젝트 경로를 생략하면 실행 시점의 작업 디렉터리를 사용한다. 같은 이름을 전역과 프로젝트에 설치했다면 새 대화의 `/skills`에서 사용하는 경로를 확인한다.
- `-WhatIf` 또는 `--dry-run`을 붙이면 설치·제거를 미리 볼 수 있다. 링크 옆의 `.korean-official-writing-install.txt`는 스크립트가 관리하는 링크와 원본을 확인하는 기록이다.
- 링크 설치는 원본의 현재 체크아웃을 읽는다. 버전을 고정하거나 되돌리려면 원본 저장소에서 `git fetch --tags` 후 `git switch --detach <태그>`를 실행하고 새 대화에서 확인한다. 개발 브랜치를 체크아웃하면 개발 중인 지침도 링크에 반영된다.
- 원본을 옮기기 전에 링크를 제거하고, 새 위치에서 다시 설치한다. 이미 옮겼다면 제거 시 Windows의 `-ExpectedSourcePath` 또는 macOS·Linux의 `--expected-source-path`에 이전 원본 경로를 지정한다.

## 저장소 구조

| 경로 | 역할 |
| --- | --- |
| `SKILL.md`, `references/` | 호출 범위, 변환 규칙, 예시와 출처 |
| `agents/openai.yaml` | 스킬 표시 이름과 기본 요청 |
| `scripts/`, `tests/` | 링크 설치·제거, 패키징 및 배포 테스트 |
| `evals/` | 변환 사례, 채점 도구와 회귀 기록 |
| `VERSION`, `CHANGELOG.md` | 패키지 버전과 변경 이력 |

## 검증

저장소 루트에서 Python 3.10 이상으로 실행한다.

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s evals/scripts -p 'test_*.py' -v
python evals/scripts/evaluate.py validate evals/datasets/report-only-v2.0.0.jsonl
git diff --check
```

규칙을 변경할 때는 같은 입력과 설정으로 변환 결과를 비교하고 실행 조건과 판정을 기록한다. [프로젝트 지침](../AGENTS.md) · [평가 실행 방법](../evals/README.md) · [v2.0.0 검증 결과](../evals/reports/v2.0.0-report-only.md)

## 패키지와 릴리스

```bash
python scripts/package.py
```

`dist/korean-official-writing-v<버전>.zip`에 플러그인 manifest, 아이콘, 스킬과 참고자료, 표시 메타데이터를 담는다. 생성 도구는 파일 구성·상대 링크와 ZIP 무결성을 검사한다. ZIP으로 설치한 환경은 새 ZIP으로 업데이트한다. 호스트별 설치 경로와 실제 확인 범위는 배포 출처 기록에 있다. [배포 형식과 검증 범위](distribution-sources.md)

1. `VERSION`과 `CHANGELOG.md`를 갱신한다.
2. PR의 Windows·macOS·Ubuntu CI를 확인하고 `main`에 머지한다.
3. 머지 커밋에서 ZIP을 빌드하고 그 커밋에 `v<버전>` 태그를 붙인다.
4. GitHub 릴리스에 ZIP을 첨부하고, 업로드한 ZIP의 SHA-256을 빌드본과 대조한다.
