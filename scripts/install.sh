#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/link-lib.sh"
for_arg "$@"
warn_duplicate
if ((status)); then show_status; exit 0; fi
check_source "$repo"
if [[ -e "$target" || -L "$target" ]]; then
  [[ -L "$target" ]] || { echo "기존 일반 파일·디렉터리를 보호합니다: $target" >&2; exit 1; }
  source_path=$(link_source)
  [[ $source_path = "$repo" ]] || { echo "다른 원본을 가리키는 링크가 있습니다: $source_path" >&2; exit 1; }
  read_marker && [[ $marker_source = "$repo" ]] || { echo '설치 기록이 없는 링크는 인수하지 않습니다' >&2; exit 1; }
  echo '이미 설치되어 있습니다. 변경하지 않았습니다.'
  show_status
  exit 0
fi
if [[ -e "$marker" ]]; then echo "링크 없이 설치 기록만 남아 있습니다: $marker" >&2; exit 1; fi
if ((dry_run)); then printf '예정: %s -> %s (SymbolicLink)\n' "$target" "$repo"; exit 0; fi
mkdir -p "$parent"
ln -s "$repo" "$target"
if ! printf 'korean-official-writing-link-v1\n%s\nSymbolicLink\n%s\n' "$repo" "$target" > "$marker"; then
  rm "$target"
  rm -f "$marker"
  echo '설치 기록 생성 실패; 생성한 링크를 되돌렸습니다' >&2
  exit 1
fi
show_status
