# 한국어 보고서 개조식 변환

**v2.0.0**은 한국어 초안을 공공기관 보고서의 개조식 문체로 다듬는 스킬입니다. 업무보고, 경영목표·추진과제, 추진 실적에 쓸 수 있으며 원문의 수치·일정·조건·판단 강도와 Markdown 구조를 보존합니다.

## 사용하기

Codex의 새 대화에 `$korean-official-writing`과 초안을 함께 입력하면 개조식으로 바로 다듬습니다.

```text
$korean-official-writing
예산이 확보되면 내년 상반기에 두 기관에서 시범 운영할 예정이야.
```

변환 예

> 예산 확보 시 내년 상반기 두 기관에서 시범 운영 예정

## 설치하기

저장소에 접근할 수 있는 계정으로 v2.0.0을 체크아웃합니다.

```bash
git clone --branch v2.0.0 https://github.com/eunhee-dev/korean-official-writing.git
cd korean-official-writing
```

**Windows PowerShell 7**

```powershell
.\scripts\install.ps1 -Scope Global
```

**macOS·Linux**

```bash
./scripts/install.sh --global
```

새 Codex 대화에서 `/skills`로 설치를 확인할 수 있습니다. 이미 링크로 설치했다면 원본 폴더에서 `git fetch --tags` 후 `git switch --detach v2.0.0`을 실행합니다.

플러그인 ZIP은 GitHub 릴리스에서 받을 수 있습니다. [v2.0.0 릴리스](https://github.com/eunhee-dev/korean-official-writing/releases/tag/v2.0.0)

[설치 관리·개발 가이드](docs/development.md) · [변경 이력](CHANGELOG.md)
