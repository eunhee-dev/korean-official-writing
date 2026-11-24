#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/link-lib.sh"
for_arg "$@"
if ((status)); then show_status; exit 0; fi
if [[ ! -e "$target" && ! -L "$target" && ! -e "$marker" ]]; then
  echo '미설치 상태입니다. 변경하지 않았습니다.'
  exit 0
fi
[[ -L "$target" ]] || { echo '링크가 아닌 대상 또는 고아 설치 기록을 보호합니다' >&2; exit 1; }
source_path=$(link_source)
read_marker || { echo '설치 기록이 없어 제거하지 않습니다' >&2; exit 1; }
[[ $marker_source = "$source_path" && $expected_source = "$source_path" ]] || {
  echo '설치 기록, 링크 원본 또는 예상 원본이 일치하지 않아 제거하지 않습니다' >&2; exit 1;
}
if ((dry_run)); then printf '예정: 링크와 설치 기록만 제거 — %s\n' "$target"; exit 0; fi
rm "$target"
rm "$marker"
printf '링크 제거 완료: %s (원본 보존: %s)\n' "$target" "$source_path"
