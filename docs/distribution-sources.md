# 설치·배포 형식 확인 기록

2026-11-24 기준 공개 문서의 **공식 안내**, 이 저장소에서의 **직접 관찰**, 이 프로젝트의 **설계 선택**을 구분한다. 발행일과 웹 게시일은 별도 표기하며, 페이지에 날짜가 없으면 미확인으로 둔다. 원문은 복제하지 않고 확인한 범위만 요약한다.

| 구분 | 발행기관·문서명 | 발행일 | 게시일 | URL | 열람일·범위 |
| --- | --- | --- | --- | --- | --- |
| 공식 안내 | OpenAI, Build skills | 미확인 | 미확인 | https://learn.chatgpt.com/docs/build-skills | 2026-11-24. `SKILL.md`의 name·description, `.agents/skills`의 REPO·USER 경로와 상위 폴더 검색, symbolic link 탐색, CLI `/skills`·`$` 호출, 변경 후 재시작 안내 확인 |
| 공식 안내 | OpenAI, Skills in ChatGPT | 미확인 | 미확인 | https://help.openai.com/en/articles/20001066-skills-in-chatgpt | 2026-11-24. Skills 탭의 Create → Upload from your computer, 업로드 후 검사, 워크스페이스 권한 확인 |
| 공식 안내 | OpenAI, Package your plugin | 미확인 | 미확인 | https://developers.openai.com/plugins/build/plugins | 2026-11-24. Skill 포함 플러그인 폴더·manifest·상대 경로 규칙, `.codex-plugin/plugin.json` 호환 구조 확인 |
| 공식 안내 | OpenAI, Upload and submit your plugin | 미확인 | 미확인 | https://developers.openai.com/plugins/deploy/submission | 2026-11-24. Skills only ZIP 업로드와 재업로드, manifest 필드 및 검토 단계 확인 |
| 공식 안내 | OpenAI, Skill controls | 미확인 | 미확인 | https://learn.chatgpt.com/docs/enterprise/skills | 2026-11-24. 로컬 파일시스템 Skill과 ChatGPT 워크스페이스 Skill/플러그인의 별도 배포·권한 경계 확인 |

## 직접 관찰과 확인되지 않은 동작

- Windows Codex CLI `0.172.0`, PowerShell 7, Python 3.14.7 환경에서 사용자 홈과 무관한 임시 프로젝트를 사용했다. Symbolic Link 생성이 권한 부족으로 실패하고 Junction 설치·상태 검사·제거가 성공했다. Junction 제거 후 원본 `SKILL.md`가 그대로 존재함을 확인했다.
- 같은 CLI 버전에서 이름이 겹치지 않는 임시 `kow-junction-probe` Skill을 프로젝트 `.agents/skills/`에 Junction으로 두고 `codex exec --ephemeral -s read-only`를 실행했다. CLI 세션이 해당 Skill의 정확한 임시 경로를 제시했고, 종료 후 Junction만 해제했다. **이 환경의 Codex CLI Junction 탐색은 PASS**다.
- OpenAI의 Build skills는 **Symbolic Link** 탐색을 명시한다. 해당 문서에서 Windows **Junction** 탐색 보장은 확인하지 못했다. 위 실측 결과를 다른 CLI 버전이나 모든 Windows 환경의 보장으로 일반화하지 않는다. 대상 환경에서 `/skills`의 Skill 경로와 실제 호출을 확인해야 한다.
- ZIP의 디렉터리 구조·필수 파일·참조·무결성·재현성은 로컬에서 확인한다. ChatGPT Work 계정의 ZIP 업로드·스캔·설치·호출은 이 작업에서 실행하지 않았으며 미검증이다.
- macOS/Linux 실기는 현재 Windows 실행 환경에서 직접 검증하지 못했다. Bash 스크립트의 실행·링크 동작은 CI 매트릭스 또는 실제 장치에서 확인해야 한다.

## 프로젝트 설계 선택

- 로컬 설치는 원본 저장소 루트를 링크한다. 이 저장소의 `SKILL.md`가 루트에 있으므로 구조를 변경하지 않고 즉시 갱신되는 링크를 제공할 수 있다.
- 설치 스크립트가 생성한 링크 옆에 설치 기록을 두어 제거 대상을 제한한다. 기록이 없는 기존 링크를 자동 인수하지 않는다.
- 플러그인 ZIP은 실행 리소스 허용 목록과 생성된 manifest로 만든다. 로컬 링크 설치와 업로드용 ZIP의 생명주기를 분리한다.

## 2026-11-25 추가 확인

- **공식 안내**: OpenAI, [Upload and submit your plugin](https://developers.openai.com/plugins/deploy/submission), 발행일·게시일 미확인, 2026-11-25 열람. Codex 형식의 `interface`, 목록 표시 필드와 최종 제출 글자 수, `logo`·`composerIcon` 필요 여부를 확인했다.
- **공식 안내**: OpenAI, [Plugin submission errors](https://developers.openai.com/plugins/deploy/submission-errors), 발행일·게시일 미확인, 2026-11-25 열람. ZIP의 단일 최상위 플러그인 폴더 허용, manifest JSON 타입·필수 필드, 허용 category, skills 경로, 아이콘 형식·크기를 확인했다.
- **공식 안내**: OpenAI, [Package your plugin](https://developers.openai.com/plugins/build/plugins), 발행일·게시일 미확인, 2026-11-25 열람. 기존 `.codex-plugin/plugin.json` 호환 형식과 독립적인 Agent Skill의 로컬 설치 구조를 구분했다.
- **프로젝트 자체 검사**: 위 문서의 관련 필수 조건을 `scripts/package.py`에서 검사한다. 실제 플랫폼 업로드·검사·게시 성공을 뜻하지 않는다. ZIP의 개발자 표시는 기존 Git 작성자 이름에 근거하며, 플랫폼 인증 개발자 신원과의 일치는 제출 전 확인 사항이다.
