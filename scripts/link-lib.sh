#!/usr/bin/env bash
set -euo pipefail

skill_name=korean-official-writing
script_path=${BASH_SOURCE[0]}
while [[ -L "$script_path" ]]; do
  script_dir=$(cd -P -- "$(dirname "$script_path")" && pwd)
  next=$(readlink "$script_path")
  [[ "$next" = /* ]] && script_path=$next || script_path=$script_dir/$next
done
repo=$(cd -P -- "$(dirname "$script_path")/.." && pwd)

scope=local
project_path=$PWD
home_path=$HOME
status=0
dry_run=0
expected_source=$repo
for_arg() {
  while (($#)); do
    case "$1" in
      --global) scope=global ;;
      --local) scope=local ;;
      --project-path) (($# >= 2)) || { echo '프로젝트 경로가 필요합니다' >&2; return 2; }; project_path=$2; shift ;;
      --home-path) (($# >= 2)) || { echo '홈 경로가 필요합니다' >&2; return 2; }; home_path=$2; shift ;;
      --expected-source-path) (($# >= 2)) || { echo '예상 원본 경로가 필요합니다' >&2; return 2; }; expected_source=$2; shift ;;
      --status) status=1 ;;
      --dry-run) dry_run=1 ;;
      *) echo "알 수 없는 옵션: $1" >&2; return 2 ;;
    esac
    shift
  done
  local base
  if [[ $scope = global ]]; then base=$home_path; else base=$project_path; fi
  [[ -d "$base" ]] || { echo "기준 디렉터리가 없습니다: $base" >&2; return 1; }
  base=$(cd -P -- "$base" && pwd)
  parent=$base/.agents/skills
  target=$parent/$skill_name
  marker=$parent/.$skill_name-install.txt
}

warn_duplicate() {
  local other_base other_target
  if [[ $scope = global ]]; then other_base=$project_path; else other_base=$home_path; fi
  [[ -d "$other_base" ]] || return 0
  other_base=$(cd -P -- "$other_base" && pwd)
  other_target=$other_base/.agents/skills/$skill_name
  if [[ $other_target != "$target" && ( -e "$other_target" || -L "$other_target" ) ]]; then
    printf '주의: 다른 범위에도 같은 Skill 이름이 있습니다: %s\n' "$other_target" >&2
  fi
}

link_source() {
  local raw
  raw=$(readlink "$target")
  if [[ "$raw" = /* ]]; then printf '%s' "$raw"; else printf '%s' "$parent/$raw"; fi
}

read_marker() {
  [[ -f "$marker" ]] || return 1
  marker_magic=$(sed -n '1p' "$marker")
  marker_source=$(sed -n '2p' "$marker")
  marker_kind=$(sed -n '3p' "$marker")
  marker_target=$(sed -n '4p' "$marker")
  [[ $marker_magic = korean-official-writing-link-v1 && $marker_kind = SymbolicLink && -n $marker_source && $marker_target = "$target" ]] || {
    echo "설치 기록 형식이 올바르지 않습니다: $marker" >&2; return 2;
  }
}

check_source() {
  local base=$1 file header
  for file in SKILL.md references/style-guide.md references/examples.md references/sources.md; do
    [[ -f "$base/$file" && -r "$base/$file" ]] || { echo "필수 Skill 파일에 접근할 수 없습니다: $file" >&2; return 1; }
  done
  header=$(awk 'NR==1 {if($0 != "---") exit 1; next} /^---$/ {found=1; exit} {print} END {if(!found) exit 1}' "$base/SKILL.md") || {
    echo 'SKILL.md YAML frontmatter가 없습니다' >&2; return 1;
  }
  grep -Eq '^name: *korean-official-writing *$' <<< "$header" || { echo 'Skill name 오류' >&2; return 1; }
  grep -Eq '^description: *[^[:space:]]' <<< "$header" || { echo 'Skill description 오류' >&2; return 1; }
}

show_status() {
  printf '범위: %s\n설치 경로: %s\n' "$scope" "$target"
  if [[ ! -e "$target" && ! -L "$target" ]]; then
    if [[ -e "$marker" ]]; then echo '상태: 링크 없이 설치 기록만 남음 (수동 확인 필요)'; else echo '상태: 미설치'; fi
    return
  fi
  if [[ ! -L "$target" ]]; then echo '상태: 일반 파일 또는 디렉터리 (보호됨)'; return; fi
  local source managed=false
  source=$(link_source)
  printf '방식: SymbolicLink\n원본 경로: %s\n' "$source"
  if read_marker && [[ $marker_source = "$source" ]]; then managed=true; fi
  printf '설치 기록 일치: %s\n' "$managed"
  if [[ ! -d "$target" ]]; then echo '상태: 링크 대상 없음 (원본 저장소 이동 여부 확인)'; return; fi
  if check_source "$target"; then echo '상태: 파일·메타데이터 검사 통과'; else echo '상태: 검사 실패'; return; fi
  if [[ -f "$target/VERSION" ]]; then printf '원본 버전: %s\n' "$(cat "$target/VERSION")"; else echo '원본 버전: 확인 불가'; fi
  echo 'Codex CLI 인식: 별도 확인 필요 (/skills 또는 $korean-official-writing)'
}
