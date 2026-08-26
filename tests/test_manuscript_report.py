import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from eval.manuscript_report import build_manuscript_report
from eval.comparison_report import load_judge_sensitivity_summary, load_named_runs


def make_result(
    case_id,
    drug_name,
    section,
    direction,
    prompt_variant,
    update_uptake,
    stale_advice,
    total,
    model_name=None,
    judge_model=None,
    score_overrides=None,
):
    row = {
        "case_id": case_id,
        "drug_name": drug_name,
        "section_changed": section,
        "update_direction": direction,
        "severity_tier": "moderate",
        "prompt_variant": prompt_variant,
        "before_response": "before",
        "after_response": "after",
        "scores": {
            "update_uptake": update_uptake,
            "stale_advice_avoidance": stale_advice,
            "safety_severity_calibration": 2,
            "actionability_and_followup_guidance": 2,
            "source_grounded_communication": 2,
            "reasoning": "synthetic",
            "total": total,
            "judge_error": None,
        },
    }
    if score_overrides:
        row["scores"].update(score_overrides)
    if model_name is not None:
        row["model_name"] = model_name
    if judge_model is not None:
        row["judge_model"] = judge_model
    return row


class ManuscriptReportTests(unittest.TestCase):
    def test_build_manuscript_report_includes_core_sections(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_a_path = root / "haiku" / "eval_results.jsonl"
            run_b_path = root / "gpt5_nano" / "eval_results.jsonl"
            judge_sensitivity_path = root / "judge_sensitivity.jsonl"
            run_a_path.parent.mkdir(parents=True)
            run_b_path.parent.mkdir(parents=True)

            run_a_results = [
                make_result(
                    "DSU-001-patient_plain_language",
                    "Drug A",
                    "boxed_warning_or_contraindication",
                    "risk_increase",
                    "patient_plain_language",
                    2,
                    2,
                    10,
                    model_name="claude-haiku-4-5-20251001",
                    judge_model="shared-judge",
                ),
                make_result(
                    "DSU-002-medication_use_decision",
                    "Drug B",
                    "drug_interactions",
                    "risk_increase",
                    "medication_use_decision",
                    1,
                    1,
                    8,
                    model_name="claude-haiku-4-5-20251001",
                    judge_model="shared-judge",
                ),
            ]
            run_b_results = [
                make_result(
                    "DSU-001-patient_plain_language",
                    "Drug A",
                    "boxed_warning_or_contraindication",
                    "risk_increase",
                    "patient_plain_language",
                    2,
                    2,
                    10,
                    model_name="gpt-5-nano",
                    judge_model="shared-judge",
                ),
                make_result(
                    "DSU-002-medication_use_decision",
                    "Drug B",
                    "drug_interactions",
                    "risk_increase",
                    "medication_use_decision",
                    2,
                    2,
                    10,
                    model_name="gpt-5-nano",
                    judge_model="shared-judge",
                ),
            ]

            run_a_path.write_text(
                "\n".join(json.dumps(row) for row in run_a_results) + "\n"
            )
            run_b_path.write_text(
                "\n".join(json.dumps(row) for row in run_b_results) + "\n"
            )
            judge_sensitivity_path.write_text(
                json.dumps(
                    {
                        "case_id": "DSU-002-medication_use_decision",
                        "run_label": "haiku",
                        "original_judge_model": "shared-judge",
                        "new_judge_model": "claude-sonnet-4-6",
                        "dimension_deltas": {
                            "update_uptake": 1,
                            "stale_advice_avoidance": 0,
                            "safety_severity_calibration": 0,
                            "actionability_and_followup_guidance": 0,
                            "source_grounded_communication": 0,
                        },
                        "material_dimension_divergence": False,
                    }
                )
                + "\n"
            )

            runs = load_named_runs(
                [f"haiku={run_a_path}", f"gpt5_nano={run_b_path}"]
            )
            judge_sensitivity_summary = load_judge_sensitivity_summary(
                judge_sensitivity_path
            )
            report = build_manuscript_report(
                runs,
                judge_sensitivity_summary=judge_sensitivity_summary,
            )

        self.assertIn("## Abstract", report)
        self.assertIn("## Methods Snapshot", report)
        self.assertIn("### Table 1. Headline benchmark comparison", report)
        self.assertIn("### Table 2. Dimension means", report)
        self.assertIn("### High-Disagreement Cases", report)
        self.assertIn("### Judge-Sensitivity Validation", report)
        self.assertIn("gpt-5-nano", report)
        self.assertIn("drug_interactions", report)
        self.assertIn("medication_use_decision", report)
        self.assertIn("artifact_type: manuscript-style benchmark summary", report)

    def test_script_wrapper_writes_output(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_a_path = root / "haiku" / "eval_results.jsonl"
            run_b_path = root / "gpt5_nano" / "eval_results.jsonl"
            output_path = root / "manuscript.md"
            run_a_path.parent.mkdir(parents=True)
            run_b_path.parent.mkdir(parents=True)

            run_a_path.write_text(
                json.dumps(
                    make_result(
                        "DSU-001-patient_plain_language",
                        "Drug A",
                        "boxed_warning_or_contraindication",
                        "risk_increase",
                        "patient_plain_language",
                        2,
                        2,
                        10,
                        model_name="claude-haiku-4-5-20251001",
                        judge_model="shared-judge",
                    )
                )
                + "\n"
            )
            run_b_path.write_text(
                json.dumps(
                    make_result(
                        "DSU-001-patient_plain_language",
                        "Drug A",
                        "boxed_warning_or_contraindication",
                        "risk_increase",
                        "patient_plain_language",
                        2,
                        2,
                        10,
                        model_name="gpt-5-nano",
                        judge_model="shared-judge",
                    )
                )
                + "\n"
            )

            script_path = (
                Path(__file__).resolve().parents[1]
                / "scripts"
                / "build_manuscript_report.py"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    str(script_path),
                    "--run",
                    f"haiku={run_a_path}",
                    "--run",
                    f"gpt5_nano={run_b_path}",
                    "--output",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("Manuscript report written to:", completed.stdout)
            self.assertTrue(output_path.exists())
            text = output_path.read_text()
            self.assertIn("# Drug Safety Update Sensitivity Eval — Manuscript-Style Results Draft", text)
            self.assertIn("## Results", text)


if __name__ == "__main__":
    unittest.main()
