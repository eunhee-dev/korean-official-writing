"""검증된 실행 리소스만 재현 가능한 Skill 플러그인 ZIP으로 묶는다."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
NAME = "korean-official-writing"
FILES = ("SKILL.md", "references/style-guide.md", "references/examples.md",
         "references/sources.md", "agents/openai.yaml")
SECRET = re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:sk-[A-Za-z0-9]{20,})|(?:gh[pousr]_[A-Za-z0-9]{20,})")
LINK = re.compile(r"\]\(([^)]+)\)")


def metadata(data: bytes) -> None:
    text = data.decode("utf-8").replace("\r\n", "\n")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.S)
    if not match:
        raise ValueError("SKILL.md YAML frontmatter가 없습니다")
    fields = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line[0].isspace():
            continue
        key, sep, value = line.partition(":")
        if not sep or key in fields:
            raise ValueError("SKILL.md 메타데이터 형식이 올바르지 않습니다")
        fields[key] = value.strip().strip("\"'")
    if fields.get("name") != NAME or not fields.get("description"):
        raise ValueError("Skill name 또는 description이 올바르지 않습니다")


def collect(root: Path) -> dict[str, bytes]:
    source = {}
    real_root = root.resolve(strict=True)
    for relative in FILES:
        path = root / relative
        cursor = root
        has_link = root.is_symlink()
        for part in PurePosixPath(relative).parts:
            cursor = cursor / part
            has_link = has_link or cursor.is_symlink()
        if has_link or not path.is_file() or not path.resolve(strict=True).is_relative_to(real_root):
            raise ValueError(f"필수 파일이 없거나 링크·저장소 외부 파일입니다: {relative}")
        data = path.read_bytes()
        if SECRET.search(data) or re.search(r"(^|/)(?:\.env|id_rsa|credentials|secret)(?:$|[./])", relative, re.I):
            raise ValueError(f"민감정보 가능성이 있는 파일입니다: {relative}")
        source[relative] = data
    metadata(source["SKILL.md"])
    for relative, data in source.items():
        if not relative.endswith(".md"):
            continue
        for destination in LINK.findall(data.decode("utf-8")):
            if destination.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path = (PurePosixPath(relative).parent / destination.split("#", 1)[0])
            if path.is_absolute() or ".." in path.parts or path.as_posix() not in source:
                raise ValueError(f"패키지 참조 파일 누락: {relative} -> {destination}")
    return source


def build(root: Path, out: Path) -> Path:
    source = collect(root)
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("VERSION은 MAJOR.MINOR.PATCH 형식이어야 합니다")
    manifest = {"name": NAME, "version": version,
                "description": "한국어 초안을 공공기관 보고서·공문 문체로 변환하는 Skill",
                "author": {"name": "korean-official-writing contributors"},
                "skills": "./skills/"}
    prefix = f"{NAME}/"
    entries = {prefix + ".codex-plugin/plugin.json":
               (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")}
    entries.update({prefix + "skills/" + NAME + "/" + path: data for path, data in source.items()})
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"{NAME}-v{version}.zip"
    temporary = archive.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for path, data in sorted(entries.items()):
                info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3
                info.external_attr = 0o644 << 16
                zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(temporary) as zf:
            if zf.testzip() or set(zf.namelist()) != set(entries):
                raise ValueError("ZIP 무결성 또는 구성 검증 실패")
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    try:
        print(f"패키지 생성: {build(args.source, args.output)}")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"패키징 실패: {exc}", file=sys.stderr)
        sys.exit(1)
