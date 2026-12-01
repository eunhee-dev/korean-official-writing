"""검증된 실행 리소스만 재현 가능한 Skill 플러그인 ZIP으로 묶는다."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
NAME = "korean-official-writing"
FILES = ("SKILL.md", "references/style-guide.md", "references/examples.md",
         "references/sources.md", "agents/openai.yaml")
ICON = "assets/icon.svg"
MANIFEST = f"{NAME}/.codex-plugin/plugin.json"
SKILL_PREFIX = f"{NAME}/skills/{NAME}/"
ICON_PATH = f"{NAME}/{ICON}"
CATEGORIES = ("Productivity", "Creativity", "Developer Tools", "Business & Operations",
              "Data & Analytics", "Communication", "Education & Research", "Security",
              "Finance", "Healthcare", "Travel", "Entertainment", "Other")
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


def validate_entries(entries: dict[str, bytes], version: str) -> dict:
    """생성된 Codex 호환 ZIP의 파일 구성과 필수 manifest 필드를 검사한다."""
    expected = {MANIFEST, ICON_PATH, *(SKILL_PREFIX + path for path in FILES)}
    if set(entries) != expected:
        raise ValueError("패키지 필수 리소스가 없거나 허용되지 않은 파일이 포함되었습니다")
    try:
        manifest = json.loads(entries[MANIFEST].decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("플러그인 manifest JSON이 올바르지 않습니다") from exc
    if not isinstance(manifest, dict):
        raise ValueError("플러그인 manifest는 JSON 객체여야 합니다")

    def required_text(value, label, limit):
        if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
            raise ValueError(f"플러그인 manifest의 {label} 값이 올바르지 않습니다")

    required_text(manifest.get("name"), "name", 64)
    if manifest["name"] != NAME or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", manifest["name"]):
        raise ValueError("플러그인 manifest의 name이 올바르지 않습니다")
    required_text(manifest.get("version"), "version", 64)
    if manifest["version"] != version or not re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"]):
        raise ValueError("패키지 버전과 manifest 버전이 일치하지 않습니다")
    required_text(manifest.get("description"), "description", 1024)
    author = manifest.get("author")
    if not isinstance(author, dict):
        raise ValueError("플러그인 manifest의 author는 객체여야 합니다")
    required_text(author.get("name"), "author.name", 120)
    if manifest.get("skills") != "./skills/":
        raise ValueError("플러그인 manifest의 skills 경로가 올바르지 않습니다")
    interface = manifest.get("interface")
    if not isinstance(interface, dict):
        raise ValueError("플러그인 manifest의 interface는 객체여야 합니다")
    for field, limit in (("displayName", 30), ("shortDescription", 30),
                         ("longDescription", 4000), ("developerName", 80)):
        required_text(interface.get(field), f"interface.{field}", limit)
    if "\n" in interface["shortDescription"] or "\r" in interface["shortDescription"]:
        raise ValueError("interface.shortDescription은 한 줄이어야 합니다")
    if interface.get("category") not in CATEGORIES or not isinstance(interface.get("category"), str):
        raise ValueError("interface.category가 허용값이 아닙니다")
    capabilities = interface.get("capabilities")
    if not isinstance(capabilities, list) or len(capabilities) > 20:
        raise ValueError("interface.capabilities는 최대 20개의 문자열 목록이어야 합니다")
    for capability in capabilities:
        required_text(capability, "interface.capabilities 항목", 120)
    for field in ("logo", "composerIcon"):
        if interface.get(field) != "./" + ICON or ICON_PATH not in entries:
            raise ValueError(f"interface.{field} 경로 또는 파일이 올바르지 않습니다")
    icon = entries[ICON_PATH]
    if len(icon) > 5 * 1024 * 1024 or SECRET.search(icon):
        raise ValueError("플러그인 아이콘 크기 또는 민감정보 검사 실패")
    try:
        svg = ET.fromstring(icon)
    except ET.ParseError as exc:
        raise ValueError("플러그인 SVG 아이콘을 읽을 수 없습니다") from exc
    if (svg.tag != "{http://www.w3.org/2000/svg}svg" or
            svg.get("width") != "64" or svg.get("height") != "64" or
            any(element.tag.endswith("script") for element in svg.iter())):
        raise ValueError("플러그인 아이콘은 스크립트가 없는 64×64 SVG여야 합니다")
    metadata(entries[SKILL_PREFIX + "SKILL.md"])
    return manifest


def validate_archive(archive: Path, version: str) -> dict:
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        if len(names) != len(set(names)) or zf.testzip():
            raise ValueError("ZIP 무결성 또는 항목 중복 검사 실패")
        return validate_entries({name: zf.read(name) for name in names}, version)


def build(root: Path, out: Path) -> Path:
    source = collect(root)
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("VERSION은 MAJOR.MINOR.PATCH 형식이어야 합니다")
    manifest = {"name": NAME, "version": version,
                "description": "한국어 초안을 공공기관 보고서·공문 문체로 변환하는 Skill",
                "author": {"name": "Eunhee Kim"},
                "skills": "./skills/",
                "interface": {
                    "displayName": "Korean Official Writing",
                    "shortDescription": "한국어 공문서 문체로 초안 다듬기",
                    "longDescription": "한국어 초안을 공공기관 보고서·공문의 문체로 다듬습니다. 원문의 사실, 수치, 조건, 추진 상태와 판단 강도를 보존합니다. 사실 확인이나 법령 검토는 수행하지 않습니다.",
                    "developerName": "Eunhee Kim",
                    "category": "Productivity",
                    "capabilities": ["한국어 공문서 문체 변환", "원문 의미와 판단 강도 보존"],
                    "composerIcon": "./" + ICON,
                    "logo": "./" + ICON}}
    prefix = f"{NAME}/"
    entries = {MANIFEST:
               (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")}
    entries.update({prefix + "skills/" + NAME + "/" + path: data for path, data in source.items()})
    icon_file = root / ICON
    if icon_file.is_symlink() or not icon_file.is_file() or not icon_file.resolve(strict=True).is_relative_to(root.resolve(strict=True)):
        raise ValueError("플러그인 아이콘이 없거나 외부 파일을 가리킵니다")
    entries[ICON_PATH] = icon_file.read_bytes()
    validate_entries(entries, version)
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
        validate_archive(temporary, version)
        temporary.replace(archive)
    finally:
        temporary.unlink(missing_ok=True)
    return archive


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    try:
        print(f"패키지 생성: {build(args.source, args.output)}")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"패키징 실패: {exc}", file=sys.stderr)
        sys.exit(1)
