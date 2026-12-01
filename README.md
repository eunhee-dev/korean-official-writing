# Korean Official Writing Skill

한국어 초안을 공공기관 보고서·공문의 문체로 다듬고, 지정 자료를 근거로 보고서 항목을 작성하는 instruction-only Agent Skill이다. 사실·수치·명칭·일정·부정·조건·추진 상태·판단 강도와 Markdown 구조를 보존한다.

## 지원 환경과 요구사항

| 용도 | 환경 | 요구사항 |
| --- | --- | --- |
| 로컬 설치 | Windows PowerShell 7, macOS/Linux Bash | Git 저장소 체크아웃, 링크 생성 가능한 파일시스템, Codex CLI 또는 호환 Agent Skills 호스트 |
| 패키지 생성 | Windows/macOS/Linux | Python 3.10+ 표준 라이브러리 |
| 문체 변환 | Agent Skills 호스트 | 별도 Python/API 키 불필요 |

Windows에서 Symbolic Link 권한이 없으면 스크립트가 Junction을 시도한다. 둘 다 보안 정책으로 금지된 환경에서는 설치가 실패하고 원인을 표시한다. 관리자 권한 요청이나 보안 설정 변경은 하지 않는다. macOS/Linux는 Symbolic Link만 사용한다. 공식 문서는 Codex의 Symbolic Link 탐색을 명시하지만 Windows Junction은 보장하지 않는다. [공식 문서 확인 기록](docs/distribution-sources.md)을 참고한다.

## Quick Start

접근 권한이 있는 저장소를 Git으로 체크아웃한 후 해당 폴더에서 실행한다. 설치 스크립트는 자신의 위치에서 원본 저장소를 찾으므로 다른 작업 디렉터리에서도 실행할 수 있다.

```bash
git clone <저장소-URL> korean-official-writing
cd korean-official-writing
```

Windows PowerShell:

```powershell
.\scripts\install.ps1 -Scope Global
.\scripts\install.ps1 -Scope Global -Status
```

macOS/Linux:

```bash
./scripts/install.sh --global
./scripts/install.sh --global --status
```

Codex CLI에서 `/skills` 또는 `$korean-official-writing`으로 확인하고 다음처럼 요청한다.

```text
$korean-official-writing
Official Prose Mode로 다듬어 줘.
지원 가능한지는 아직 검토하고 있고, 결과가 나오면 알려 드릴게요.
```

보고서를 쓸 때는 “환경분석 자료를 근거로 계획 초안의 과제별 필요성을 정리해 줘”처럼 자료와 작성 대상을 지정한다. 보고서 본문은 요점별 글머리표로 작성하고, Markdown에서는 근거가 있는 진술에 각주를 달아 절 끝의 `출처`에 모은다. [작성 예시](references/examples.md#자료에-근거한-보고서-항목-작성)

경영목표를 다듬을 때는 필요한 결과를 “추진과제명 한 줄로 요약해 줘” 또는 “세부 실행계획의 문체만 다듬어 줘”처럼 지정한다. 예를 들어, 공동 창고 대여 물품을 통합 관리할 계획에서 사다리와 손수레가 예시라면 과제명은 **공동 창고 대여 물품 통합 관리 계획**으로 줄일 수 있다. 관리 대상이 두 품목으로 한정된다면 **공동 창고의 사다리와 손수레만 통합 관리할 계획**처럼 범위를 밝힌다.

과제명에서 관계가 분명한 ‘의’는 줄이고, 수단과 목적은 원래 방향을 유지한다. 시스템의 설계 범위와 당장 검증할 구간이 다르면 각각 밝혀 개념검증(PoC)의 범위와 추진 단계를 보존한다. 선정 근거는 사실이나 판단으로 시작해 `정비 포함`, `확대 여부 검토 중`처럼 핵심 행위나 상태로 끝낸다. [과제명과 실행 범위 예시](references/examples.md#경영목표와-세부-과제)

Codex가 변경된 Skill을 즉시 표시하지 않으면 새 세션에서 다시 확인하거나 Codex를 재시작한다. 파일시스템 검사가 성공해도 Codex의 실제 인식까지 보장하지는 않는다.

## Global과 Local 설치

- **Global**: 사용자 홈의 `~/.agents/skills/korean-official-writing`. 모든 프로젝트에서 탐색된다.
- **Local**: 지정한 프로젝트의 `.agents/skills/korean-official-writing`. 해당 프로젝트에서만 탐색된다. 경로를 생략하면 호출 시점의 작업 디렉터리를 프로젝트로 사용한다.
- 동일한 이름을 양쪽에 설치하면 둘 다 선택기에 나타날 수 있다. 중복 설치 시 어느 원본을 사용할지 혼동하지 않도록 한 범위만 사용하거나 `/skills`에서 경로를 확인한다.

Windows:

```powershell
.\scripts\install.ps1 -Scope Local -ProjectPath 'C:\path\to\project'
.\scripts\install.ps1 -Scope Local -ProjectPath 'C:\path\to\project' -Status
.\scripts\install.ps1 -Scope Local -ProjectPath 'C:\path\to\project' -WhatIf
```

macOS/Linux:

```bash
./scripts/install.sh --local --project-path '/path/to/project'
./scripts/install.sh --local --project-path '/path/to/project' --status
./scripts/install.sh --local --project-path '/path/to/project' --dry-run
```

PowerShell `-WhatIf`와 Bash `--dry-run`은 변경 내용을 미리 표시한다. `-Status`/`--status`는 링크 방식·원본 경로·연결 상태·필수 파일·메타데이터·현재 버전을 확인한다. 설치 스크립트는 동일한 관리 링크가 있으면 변경하지 않는다. 일반 디렉터리, 다른 원본 링크, 설치 기록이 없는 링크, 고아 기록은 보호하고 중단한다. 링크 옆의 `.korean-official-writing-install.txt`는 이 스크립트가 만든 링크를 식별하는 기록이므로 임의 수정하지 않는다.

Windows의 Symbolic Link는 상대·절대 경로를 가리키는 일반 링크이고, Junction은 디렉터리용 Windows reparse point다. 관리자 권한이나 개발자 모드가 제한된 PC에서 Symbolic Link가 실패하면 Junction으로 대체한다. Windows Codex CLI `0.172.0`의 임시 프로젝트에서 Junction Skill 탐색을 실제 확인했지만 다른 버전까지 보장되지는 않는다. 링크 생성 자체가 막혀 있으면 대상 폴더의 쓰기 권한과 조직 보안 정책을 확인하고 관리자에게 문의한다. 복사 방식으로 자동 전환하지 않는다.

## 업데이트, 이전 버전, 제거

링크는 원본 저장소를 직접 참조한다. 원본 `SKILL.md`와 `references/`의 수정, `git pull`, Git tag 또는 커밋 체크아웃 결과가 재설치 없이 보인다. **개발 중인 미검증 변경도 즉시 보인다.** 운영 환경에서는 검증한 tag/커밋을 별도 체크아웃에 고정하고 그 체크아웃을 링크하는 방식을 권장한다. 설치 스크립트는 Git 명령을 실행하지 않는다.

```bash
git pull --ff-only
git switch --detach <검증한-tag-또는-커밋>
```

이전 버전으로 되돌릴 때도 원본 체크아웃에서 `git switch --detach <이전-tag-또는-커밋>`을 실행한다. 원본 저장소를 이동하면 기존 절대 경로 링크가 깨질 수 있으므로 이전 경로를 확인한 뒤 제거하고 새 위치에서 재설치한다. 이동 전 원본 경로를 명시해야 할 때는 Windows `-ExpectedSourcePath`, macOS/Linux `--expected-source-path`를 사용한다. 설치 기록과 실제 링크 원본이 일치하지 않으면 제거하지 않는다.

Windows:

```powershell
.\scripts\uninstall.ps1 -Scope Global
.\scripts\uninstall.ps1 -Scope Local -ProjectPath 'C:\path\to\project' -WhatIf
```

macOS/Linux:

```bash
./scripts/uninstall.sh --global
./scripts/uninstall.sh --local --project-path '/path/to/project' --dry-run
```

제거는 설치 기록이 일치하는 링크만 해제한다. 원본 저장소, 다른 Skill, 상위 폴더는 지우지 않는다. 일반 디렉터리로 설치했던 이전 복사본은 직접 비교·백업한 후 수동으로 관리한다.

Windows와 macOS 사이에서 사용하려면 각 OS에 Git으로 저장소를 체크아웃하고 각 OS에서 링크를 설치한다. Git으로 추적되는 `SKILL.md`·`references/`를 동기화하며, OS별 링크 경로와 설치 기록은 공유하지 않는다. 여러 PC에서 같은 tag/커밋을 사용하면 같은 Skill 내용으로 운용할 수 있다.

## ChatGPT Work용 ZIP과 릴리스

```bash
python scripts/package.py
```

`dist/korean-official-writing-v<버전>.zip`이 생성된다. ZIP은 플러그인 호환 구조의 `.codex-plugin/plugin.json`과 `skills/korean-official-writing/` 아래 `SKILL.md`, 세 참고자료, `agents/openai.yaml`과 플러그인 로고 자산 `assets/icon.svg`를 포함한다. `evals/`, 설치 스크립트, Git 정보, 환경 파일은 포함하지 않는다. 버전의 단일 원본은 [`VERSION`](VERSION)이다. ZIP 내용·참조·민감정보 패턴·무결성을 검사하고 같은 입력에서 같은 ZIP 바이트를 생성한다.

이 ZIP은 공식 **Skills only 플러그인** 형식에 맞춘 것이다. 배포 권한이 있는 사용자가 플러그인 포털의 **Upload plugin**에서 ZIP을 올리고 검사·검토·게시한 뒤, ChatGPT Work의 Plugins Directory에서 설치하여 새 대화의 Skill 선택기를 확인한다. 이번 작업에서는 실제 업로드·스캔·설치·게시를 수행하지 않았다. 별도의 ChatGPT Skills **Create → Upload from your computer** 기능도 공식 안내에 있지만, 이 플러그인 ZIP을 해당 화면에서 직접 받는지는 확인되지 않았다. 공개 배포는 소유자의 라이선스 선택과 별도 검토가 필요하다. [공식 문서 확인 기록](docs/distribution-sources.md)에 형식과 한계를 적었다.

**ZIP 설치는 링크와 달리 원본 변경을 자동 반영하지 않는다.** 수정한 Skill을 사용하려면 새 버전으로 ZIP을 다시 만들고 대상 환경에서 업데이트한다.

릴리스 절차: `VERSION`을 SemVer로 올리고 [`CHANGELOG.md`](CHANGELOG.md)를 갱신한 뒤 테스트·패키지 검증을 완료한다. 로컬 커밋 후 소유자가 Git tag(`vMAJOR.MINOR.PATCH`)를 만들고 원격 배포·릴리스를 진행한다. 이 저장소는 라이선스가 정해지기 전 오픈소스 배포 완료로 표시하지 않는다.

## 구조와 개발 검증

| 경로 | 역할 |
| --- | --- |
| `SKILL.md`, `references/`, `agents/openai.yaml` | 실행 시 사용하는 Skill 리소스 |
| `scripts/` | 링크 설치·상태 조회·제거, ZIP 생성 |
| `tests/` | 배포 기능 테스트 |
| `evals/` | v1.1 데이터셋, 평가·회귀 도구와 기존 결과 |
| `VERSION`, `CHANGELOG.md` | 버전·변경 이력 |
| `docs/distribution-sources.md` | 공식 문서와 직접 관찰 기록 |
| `docs/v1.2-verification.md` | 설치·배포 테스트 결과와 미검증 범위 |

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s evals/scripts -p 'test_*.py' -v
python evals/scripts/evaluate.py validate evals/datasets/development.jsonl
python evals/scripts/evaluate.py validate evals/datasets/holdout.jsonl
```

`evals/`의 LLM 변환·사람 평가는 외부 호출과 독립 검토가 필요하다. 도구 테스트만 통과한 결과를 문체 성능 검증으로 해석하지 않는다. 상세한 기존 평가 조건과 한계는 [`evals/README.md`](evals/README.md)에 있다.

## 알려진 제한사항

- Windows Junction 탐색은 Codex CLI `0.172.0`에서 실측했으나 공식적인 버전별 보장은 확인되지 않았다. 실제 대상 PC에서 `/skills`로 확인한다.
- 현재 작업 환경에서 macOS/Linux 설치 실행은 검증할 수 없으며 CI 매트릭스로 보완한다.
- 설치 스크립트는 실행 리소스 확인을 수행하지만 Codex CLI의 인식 자체를 자동으로 확인하지 않는다.
- 원본 저장소 전체를 링크하므로 `evals/`와 개발 파일도 파일시스템상 링크 아래 보인다. 배포 ZIP은 실행 리소스만 담는다.
- v1.1의 동조건 A/B/C 독립 평가와 홀드아웃 LLM 실행은 아직 완료되지 않았다. 이번 버전은 문체 변환 성능 향상을 주장하지 않는다.

## v1.2 패키지 검증 보완

Codex 호환 manifest의 필수 표시 항목과 두 아이콘 경로는 Skill의 `agents/openai.yaml`과 별도로 생성·검증한다. 패키지에는 동일한 정사각형 SVG 자산을 `logo`와 `composerIcon`에 사용한다. 저장소의 Git 작성자 이름을 개발자 표시명으로 사용하지만 실제 공개 제출 시 선택한 인증 개발자 신원과 일치하는지는 제출자가 확인해야 한다. Skills only 플러그인에는 확인되지 않은 웹사이트·지원·개인정보 처리방침 URL을 넣지 않았다.

`python -m unittest discover -s tests -v`와 `python scripts/package.py`로 자체 검증을 수행한다. 로컬 검사 통과는 OpenAI 업로드 검사 통과를 뜻하지 않는다. 일반 PowerShell 7에서 링크 설치·제거 전체 테스트를 실행할 때도 임시 홈과 임시 프로젝트만 사용한다. Windows PowerShell 5.1은 이 저장소의 UTF-8 스크립트 실행 지원 대상으로 검증되지 않았으므로 PowerShell 7을 사용한다.
