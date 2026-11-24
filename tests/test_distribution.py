"""임시 소스·프로젝트만 사용하는 설치 및 패키징 검증."""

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
        for relative in (*package.FILES, "VERSION", "scripts/install.ps1", "scripts/uninstall.ps1",
                         "scripts/skill-link.ps1", "scripts/install.sh", "scripts/uninstall.sh", "scripts/link-lib.sh"):
            destination = self.source / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        self.project = self.base / "한글 프로젝트 with space"
        self.project.mkdir()
        self.home = self.base / "fake home"
        self.home.mkdir()

    def run_script(self, name, *args, success=True, source=None, env=None):
        script = (source or self.source) / "scripts" / name
        command = (["pwsh", "-NoProfile", "-File", str(script)] if os.name == "nt"
                   else ["bash", str(script)]) + list(map(str, args))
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
        self.assertIn("v1.2.0", archive.name)
        with zipfile.ZipFile(archive) as zf:
            self.assertIsNone(zf.testzip())
            names = zf.namelist()
            self.assertEqual(len(names), len(package.FILES) + 1)
            self.assertTrue(all("/evals/" not in name and "/scripts/" not in name and ".env" not in name for name in names))
            manifest = json.loads(zf.read("korean-official-writing/.codex-plugin/plugin.json"))
            self.assertEqual(manifest["version"], "1.2.0")
            self.assertIn("korean-official-writing/skills/korean-official-writing/SKILL.md", names)
        package.build(self.source, output)
        self.assertEqual(first_hash, hashlib.sha256(archive.read_bytes()).hexdigest())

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
