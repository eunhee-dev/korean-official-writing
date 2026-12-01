"""오류 후보와 확정 오류의 분리 및 회귀 경계 검증."""

import unittest
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

from evaluate import compare, finalize, rule_alerts, rules, scored, sha, summary, write_json


class EvaluationTest(unittest.TestCase):
    def test_result_writers_preserve_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "result.json"
            original = b"original result\n"
            target.write_bytes(original)
            with self.assertRaisesRegex(ValueError, "덮어쓰지"):
                write_json(target, {"replacement": True})
            with self.assertRaisesRegex(ValueError, "덮어쓰지"):
                rules(SimpleNamespace(out=target))
            self.assertEqual(target.read_bytes(), original)

    def test_units_and_date_values(self):
        self.assertFalse([a for a in rule_alerts("3번, 2026년 10월", "3회, 2026년 10월") if a["kind"] == "number_or_unit"])
        self.assertFalse([a for a in rule_alerts("2026년 10월 3일", "2026. 10. 3.") if a["kind"] == "number_or_unit"])
        self.assertTrue(any(a["kind"] == "number_or_unit" for a in rule_alerts("2.5%p", "2.5%")))
        self.assertTrue(any(a["kind"] == "added_number_or_unit" for a in rule_alerts("10명", "10명과 20명")))

    def test_markdown_and_links(self):
        alerts = rule_alerts("## 제목\n- [x] [원문](https://example.org/a)", "### 제목\n- [ ] [원문](https://example.org/b)")
        self.assertTrue({"url", "heading_levels", "list_structure"} <= {a["kind"] for a in alerts})

    def test_entity_candidate(self):
        self.assertTrue(any(a["kind"] == "entity_candidate" for a in rule_alerts("교육부는 가상센터에 보냈다", "가상센터에 보냈다")))

    def test_case_specific_preservation_flags_are_only_candidates(self):
        self.assertTrue(any(a["kind"] == "unneeded_edit_candidate" for a in rule_alerts("협의 후 계획 수립 예정", "협의를 거쳐 계획을 수립할 예정", {"category": "최소 수정"})))
        self.assertTrue(any(a["kind"] == "inconsistency_note_candidate" for a in rule_alerts("총 30명, 12명, 15명", "총 30명, 12명, 15명", {"category": "모순된 수치"})))

    def test_warning_is_not_confirmed_critical(self):
        row = {"id": "T01", "scores": {k: 5 for k in ("meaning", "facts_status", "style", "clarity", "structure")},
               "findings": [{"type": "Information Loss", "confirmed": False, "evidence": "의심"}], "human_review_required": True}
        self.assertFalse(scored(row)["critical_failure"])
        self.assertFalse(scored(row)["pass"])
        row["findings"][0].update(confirmed=True, evidence="원문의 핵심 문장 누락")
        self.assertTrue(scored(row)["critical_failure"])
        self.assertEqual(scored(row)["score_100"], 100)

    def test_prepared_manifest_cannot_be_scored_as_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            dataset = folder / "data.jsonl"
            outputs = folder / "outputs.jsonl"
            reviews = folder / "reviews.jsonl"
            manifest = folder / "run.json"
            dataset.write_text(json.dumps({"id": "T01"}) + "\n", encoding="utf-8")
            outputs.write_text(json.dumps({"id": "T01", "output": "문장"}) + "\n", encoding="utf-8")
            reviews.write_text(json.dumps({"id": "T01", "output": "문장"}) + "\n", encoding="utf-8")
            manifest.write_text(json.dumps({"execution_status": "prepared", "dataset_sha256": "unknown", "cases": 1}), encoding="utf-8")
            args = SimpleNamespace(dataset=dataset, outputs=outputs, reviews=reviews, run=manifest, out=folder / "summary.json", judge="검토자")
            with self.assertRaisesRegex(ValueError, "실제 실행"):
                summary(args)

    def test_finalize_rejects_changed_prompt_and_missing_case(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps({"execution_status": "prepared", "prompt_sha256": {"T01": "x"}}), encoding="utf-8")
            (folder / "T01.txt").write_text("입력", encoding="utf-8")
            args = SimpleNamespace(manifest=manifest, outputs=folder / "outputs.jsonl", out=folder / "run.json", executed_at="2026-11-24T12:00:00+09:00", model="model", settings="setting", executor="manual", independence="independent")
            with self.assertRaisesRegex(ValueError, "프롬프트가 변경"):
                finalize(args)
            manifest.write_text(json.dumps({"execution_status": "prepared", "prompt_sha256": {"T01": sha(folder / "T01.txt")}}), encoding="utf-8")
            args.outputs.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "출력의 ID 또는 내용 누락"):
                finalize(args)

    def test_finalize_records_complete_fixture_and_blocks_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            prompt = folder / "T01.txt"
            prompt.write_text("시험용 입력", encoding="utf-8")
            manifest = folder / "manifest.json"
            manifest.write_text(json.dumps({"execution_status": "prepared", "prompt_sha256": {"T01": sha(prompt)}, "cases": 1}), encoding="utf-8")
            outputs = folder / "outputs.jsonl"
            outputs.write_text(json.dumps({"id": "T01", "output": "시험용 출력"}) + "\n", encoding="utf-8")
            args = SimpleNamespace(manifest=manifest, outputs=outputs, out=folder / "run.json", executed_at="2026-11-24T12:00:00+09:00", model="fixture-model", settings="fixture-settings", executor="test fixture", independence="independent")
            with (folder / "stdout.log").open("w", encoding="cp1252") as log, redirect_stdout(log):
                finalize(args)
            run = json.loads(args.out.read_text(encoding="utf-8"))
            self.assertEqual(run["execution_status"], "executed")
            self.assertEqual(run["outputs_sha256"], sha(outputs))
            with self.assertRaisesRegex(ValueError, "덮어쓰지"):
                finalize(args)

    def test_compare_reports_new_critical_even_if_score_rises(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            old = scored({"id": "T01", "category": "분류", "scores": {k: 4 for k in ("meaning", "facts_status", "style", "clarity", "structure")}, "findings": [], "human_review_required": False})
            new = scored({"id": "T01", "category": "분류", "scores": {k: 5 for k in ("meaning", "facts_status", "style", "clarity", "structure")}, "findings": [{"type": "Hallucination", "confirmed": True, "evidence": "새로운 사실"}], "human_review_required": False})
            metadata = {k: "same" for k in ("dataset_sha256", "transform_model", "model_settings", "judge_model", "judge_prompt_version", "execution_independence")}
            from evaluate import aggregate
            before, after = folder / "before.json", folder / "after.json"
            before.write_text(json.dumps({"metadata": metadata, "summary": aggregate([old]), "cases": [old]}), encoding="utf-8")
            after.write_text(json.dumps({"metadata": metadata, "summary": aggregate([new]), "cases": [new]}), encoding="utf-8")
            result = folder / "comparison.json"
            with (folder / "stdout.log").open("w", encoding="cp1252") as log, redirect_stdout(log):
                compare(SimpleNamespace(before=before, after=after, out=result))
            comparison = json.loads(result.read_text(encoding="utf-8"))
            self.assertTrue(comparison["comparable_same_settings"])
            self.assertEqual(comparison["new_critical_failures"], ["T01"])
            self.assertEqual(comparison["previously_accepted_now_failed"], ["T01"])
            self.assertEqual(comparison["substantial_regressions"], ["T01"])


if __name__ == "__main__":
    unittest.main()
