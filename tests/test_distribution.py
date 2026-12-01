"""임시 소스·프로젝트만 사용하는 설치 및 패키징 검증."""

import base64
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_skill", ROOT / "scripts/package.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)
SHELL = "pwsh" if os.name == "nt" else "bash"


class DistributionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="kow 배포 테스트 ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "원본 Skill"
        self.source.mkdir()
        for relative in (*package.FILES, package.ICON, "VERSION", "scripts/install.ps1", "scripts/uninstall.ps1",
                         "scripts/skill-link.ps1", "scripts/install.sh", "scripts/uninstall.sh", "scripts/link-lib.sh"):
            destination = self.source / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        self.version = (self.source / "VERSION").read_text(encoding="utf-8").strip()
        self.project = self.base / "한글 프로젝트 with space"
        self.project.mkdir()
        self.home = self.base / "fake home"
        self.home.mkdir()

    def run_script(self, name, *args, success=True, source=None, env=None):
        script = (source or self.source) / "scripts" / name
        if os.name == "nt":
            # 하위 PowerShell의 출력 인코딩을 프로세스 안에서만 지정한다.
            # -EncodedCommand는 인용부호·한글·공백 경로의 셸 인자 재해석도 방지한다.
            quote = lambda value: "'" + str(value).replace("'", "''") + "'"
            switches = {"-Scope", "-ProjectPath", "-HomePath", "-ExpectedSourcePath", "-Status", "-WhatIf"}
            invocation = "& " + quote(script) + " " + " ".join(
                arg if arg in switches else quote(arg) for arg in map(str, args))
            code = ("[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false); "
                    "$OutputEncoding = [Console]::OutputEncoding; " + invocation + "; if ($?) { exit 0 } else { exit 1 }")
            command = [SHELL, "-NoProfile", "-NonInteractive", "-EncodedCommand",
                       base64.b64encode(code.encode("utf-16le")).decode("ascii")]
        else:
            command = ["bash", str(script), *map(str, args)]
        result = subprocess.run(command, cwd=self.base, text=True, capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def flags(self, scope="Local"):
        if os.name == "nt":
            return ["-Scope", scope, "-ProjectPath", str(self.project), "-HomePath", str(self.home)]
        return ["--global" if scope == "Global" else "--local", "--project-path", str(self.project),
                "--home-path", str(self.home)]

    def target(self, scope="Local"):
        return (self.home if scope == "Global" else self.project) / ".agents/skills/korean-official-writing"

    def test_local_and_global_install_update_uninstall(self):
        original = (self.source / "SKILL.md").read_bytes()
        for scope in ("Local", "Global"):
            with self.subTest(scope=scope):
                flags = self.flags(scope)
                other_skill = self.target(scope).parent / "another-skill"
                other_skill.mkdir(parents=True, exist_ok=True)
                (other_skill / "keep.txt").write_text("keep", encoding="utf-8")
                self.run_script("install." + ("ps1" if os.name == "nt" else "sh"), *flags)
                target = self.target(scope)
                self.assertTrue(target.is_dir())
                self.run_script("install." + ("ps1" if os.name == "nt" else "sh"), *flags)
                self.assertEqual((target / "SKILL.md").read_bytes(), original)
                (self.source / "SKILL.md").write_bytes(original + b"\n<!-- update -->\n")
                self.assertIn(b"update", (target / "SKILL.md").read_bytes())
                self.run_script("uninstall." + ("ps1" if os.name == "nt" else "sh"), *flags)
                self.run_script("uninstall." + ("ps1" if os.name == "nt" else "sh"), *flags)
                self.assertFalse(target.exists())
                self.assertTrue((self.source / "SKILL.md").exists())
                self.assertTrue(target.parent.exists())
                self.assertEqual((other_skill / "keep.txt").read_text(encoding="utf-8"), "keep")
                (self.source / "SKILL.md").write_bytes(original)

    def test_collision_and_unmanaged_link_protected(self):
        target = self.target()
        target.mkdir(parents=True)
        (target / "keep.txt").write_text("keep")
        flags = self.flags()
        self.run_script("install." + ("ps1" if os.name == "nt" else "sh"), *flags, success=False)
        self.run_script("uninstall." + ("ps1" if os.name == "nt" else "sh"), *flags, success=False)
        self.assertEqual((target / "keep.txt").read_text(), "keep")

    def test_missing_source_and_package_reference(self):
        (self.source / "SKILL.md").unlink()
        self.run_script("install." + ("ps1" if os.name == "nt" else "sh"), *self.flags(), success=False)
        with self.assertRaises(ValueError):
            package.collect(self.source)

    def test_package_contents_integrity_reproducibility(self):
        output = self.base / "dist"
        archive = package.build(self.source, output)
        first_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.assertEqual(archive.name, f"korean-official-writing-v{self.version}.zip")
        with zipfile.ZipFile(archive) as zf:
            self.assertIsNone(zf.testzip())
            names = zf.namelist()
            self.assertEqual(len(names), len(package.FILES) + 2)
            self.assertTrue(all("/evals/" not in name and "/scripts/" not in name and ".env" not in name for name in names))
            manifest = package.validate_archive(archive, self.version)
            self.assertEqual(manifest["interface"]["developerName"], "Eunhee Kim")
            self.assertEqual(manifest["interface"]["logo"], "./assets/icon.svg")
            self.assertIn("korean-official-writing/skills/korean-official-writing/SKILL.md", names)
        package.build(self.source, output)
        self.assertEqual(first_hash, hashlib.sha256(archive.read_bytes()).hexdigest())

    def test_package_cli_with_legacy_stdout(self):
        output = self.base / "배포 결과"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/package.py"), "--source", str(self.source), "--output", str(output)],
            env=dict(os.environ, PYTHONIOENCODING="cp1252:strict"), capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        archive = output / f"korean-official-writing-v{self.version}.zip"
        self.assertIn(archive.name.encode("ascii"), result.stdout)
        package.validate_archive(archive, self.version)

    def test_manifest_rejects_missing_malformed_and_invalid_fields(self):
        archive = package.build(self.source, self.base / "dist")
        with zipfile.ZipFile(archive) as zf:
            original = {name: zf.read(name) for name in zf.namelist()}
        manifest = json.loads(original[package.MANIFEST])
        for name, mutate in (
            ("missing manifest", lambda e, m: e.pop(package.MANIFEST)),
            ("malformed json", lambda e, m: e.__setitem__(package.MANIFEST, b"{")),
            ("missing interface", lambda e, m: m.pop("interface")),
            ("wrong interface type", lambda e, m: m.__setitem__("interface", [])),
            ("wrong name type", lambda e, m: m.__setitem__("name", 123)),
            ("missing author", lambda e, m: m.pop("author")),
            ("wrong description type", lambda e, m: m.__setitem__("description", [])),
            ("missing display name", lambda e, m: m["interface"].pop("displayName")),
            ("wrong display name type", lambda e, m: m["interface"].__setitem__("displayName", [])),
            ("wrong short description type", lambda e, m: m["interface"].__setitem__("shortDescription", 1)),
            ("wrong long description type", lambda e, m: m["interface"].__setitem__("longDescription", {})),
            ("wrong developer type", lambda e, m: m["interface"].__setitem__("developerName", None)),
            ("wrong capability type", lambda e, m: m["interface"].__setitem__("capabilities", "write")),
            ("wrong capability entry type", lambda e, m: m["interface"].__setitem__("capabilities", [None])),
            ("wrong category type", lambda e, m: m["interface"].__setitem__("category", [])),
            ("invalid category", lambda e, m: m["interface"].__setitem__("category", "Unknown")),
            ("too long display name", lambda e, m: m["interface"].__setitem__("displayName", "x" * 31)),
            ("wrong version", lambda e, m: m.__setitem__("version", "1.2.1")),
            ("wrong skills path", lambda e, m: m.__setitem__("skills", "../skills")),
            ("missing skill", lambda e, m: e.pop(package.SKILL_PREFIX + "SKILL.md")),
            ("missing icon", lambda e, m: e.pop(package.ICON_PATH)),
            ("invalid icon", lambda e, m: e.__setitem__(package.ICON_PATH, b"<script/>")),
            ("extra development file", lambda e, m: e.__setitem__("korean-official-writing/evals/private.txt", b"secret")),
        ):
            with self.subTest(name=name):
                entries, data = dict(original), copy.deepcopy(manifest)
                mutate(entries, data)
                if name not in ("missing manifest", "malformed json"):
                    entries[package.MANIFEST] = json.dumps(data).encode("utf-8")
                with self.assertRaises(ValueError):
                    package.validate_entries(entries, self.version)

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell 출력 인코딩 전용")
    def test_powershell_stdout_stderr_utf8_without_system_codepage_change(self):
        result = self.run_script("install.ps1", *self.flags(), "-Status")
        self.assertIn("미설치", result.stdout)
        result = self.run_script("install.ps1", "-Scope", "Invalid", success=False)
        self.assertTrue(result.stderr)

    def test_package_rejects_missing_link_and_secret(self):
        skill = self.source / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\n[x](references/missing.md)\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "참조"):
            package.collect(self.source)
        shutil.copyfile(ROOT / "SKILL.md", skill)
        example = self.source / "references/examples.md"
        example.write_bytes(example.read_bytes() + b"\n-----BEGIN PRIVATE KEY-----\n")
        with self.assertRaisesRegex(ValueError, "민감정보"):
            package.collect(self.source)

    def test_dry_run_and_status(self):
        suffix = "ps1" if os.name == "nt" else "sh"
        flags = self.flags()
        self.run_script("install." + suffix, *flags, "-WhatIf" if os.name == "nt" else "--dry-run")
        self.assertFalse(self.target().exists())
        result = self.run_script("install." + suffix, *flags, "-Status" if os.name == "nt" else "--status")
        self.assertIn("미설치", result.stdout)
        marker = self.target().parent / ".korean-official-writing-install.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("orphan", encoding="utf-8")
        result = self.run_script("install." + suffix, *flags, "-Status" if os.name == "nt" else "--status")
        self.assertIn("링크 없이 설치 기록", result.stdout)
        self.run_script("install." + suffix, *flags, success=False)
        self.run_script("uninstall." + suffix, *flags, success=False)
        self.assertEqual(marker.read_text(encoding="utf-8"), "orphan")

    def test_duplicate_scopes_warn_without_overwrite(self):
        suffix = "ps1" if os.name == "nt" else "sh"
        self.run_script("install." + suffix, *self.flags("Local"))
        result = self.run_script("install." + suffix, *self.flags("Global"))
        self.assertIn("다른 범위", result.stdout + result.stderr)
        self.assertTrue(self.target("Local").is_dir())
        self.assertTrue(self.target("Global").is_dir())
        self.run_script("uninstall." + suffix, *self.flags("Global"))
        self.run_script("uninstall." + suffix, *self.flags("Local"))

    def test_moved_source_requires_explicit_old_path(self):
        suffix = "ps1" if os.name == "nt" else "sh"
        flags = self.flags()
        self.run_script("install." + suffix, *flags)
        old_source = self.source.resolve()
        moved = self.base / "이동한 원본"
        old_source.rename(moved)
        self.run_script("uninstall." + suffix, *flags, source=moved, success=False)
        option = "-ExpectedSourcePath" if os.name == "nt" else "--expected-source-path"
        self.run_script("uninstall." + suffix, *flags, option, str(old_source), source=moved)
        self.assertTrue((moved / "SKILL.md").exists())

    @unittest.skipIf(os.name == "nt", "POSIX Symbolic Link 전용")
    def test_package_rejects_linked_resource(self):
        references = self.source / "references"
        external = self.base / "external references"
        references.rename(external)
        os.symlink(external, references, target_is_directory=True)
        with self.assertRaises(ValueError):
            package.collect(self.source)


@unittest.skipUnless(os.name == "nt", "Windows Junction 전용")
class WindowsLinkTest(unittest.TestCase):
    setUp = DistributionTest.setUp
    run_script = DistributionTest.run_script
    flags = DistributionTest.flags
    target = DistributionTest.target

    def junction(self, target, source):
        env = dict(os.environ, KOW_TEST_TARGET=str(target), KOW_TEST_SOURCE=str(source))
        subprocess.run(["pwsh", "-NoProfile", "-Command",
                        "New-Item -ItemType Junction -Path $env:KOW_TEST_TARGET -Target $env:KOW_TEST_SOURCE | Out-Null"],
                       check=True, env=env)

    def delete_junction(self, target):
        env = dict(os.environ, KOW_TEST_TARGET=str(target))
        subprocess.run(["pwsh", "-NoProfile", "-Command", "[IO.Directory]::Delete($env:KOW_TEST_TARGET)"],
                       check=True, env=env)

    def test_other_source_and_broken_junction(self):
        target = self.target()
        target.parent.mkdir(parents=True)
        other = self.base / "다른 원본"
        other.mkdir()
        self.junction(target, other)
        self.run_script("install.ps1", *self.flags(), success=False)
        self.run_script("uninstall.ps1", *self.flags(), success=False)
        self.assertTrue(target.is_dir())
        self.delete_junction(target)
        missing = self.base / "missing source"
        missing.mkdir()
        self.junction(target, missing)
        missing.rmdir()
        self.run_script("install.ps1", *self.flags(), success=False)
        self.run_script("uninstall.ps1", *self.flags(), success=False)
        self.delete_junction(target)

    def test_forced_symlink_failure_uses_junction(self):
        flags = self.flags()
        env = dict(os.environ, KOW_TEST_SYMLINK_FAILURE="1")
        self.run_script("install.ps1", *flags, env=env)
        result = self.run_script("install.ps1", *flags, "-Status")
        self.assertIn("Junction", result.stdout)
        self.run_script("uninstall.ps1", *flags, "-ExpectedSourcePath", str(self.base / "wrong source"), success=False)
        self.assertTrue(self.target().is_dir())
        self.run_script("uninstall.ps1", *flags)
        self.assertTrue((self.source / "SKILL.md").exists())

    def test_unmanaged_same_source_link_protected(self):
        target = self.target()
        target.parent.mkdir(parents=True)
        self.junction(target, self.source)
        self.run_script("install.ps1", *self.flags(), success=False)
        self.run_script("uninstall.ps1", *self.flags(), success=False)
        self.assertTrue(target.is_dir())
        self.delete_junction(target)


if __name__ == "__main__":
    unittest.main()
