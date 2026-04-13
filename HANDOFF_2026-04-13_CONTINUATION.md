# Handoff: Continuation State After Benchmark + Judge Validation

- checked_on: `2026-04-13`
- project: `Drug Safety Update Sensitivity Eval`
- previous_handoffs:
  - `HANDOFF_FOR_NEW_SESSION.md` (build phase)
  - `HANDOFF_NEXT_PHASE.md` (comparison phase plan)
- this_handoff: post-comparison / post-judge-validation continuation

## Current State

The core v1 benchmark workflow is complete and in good shape.

- Dataset is frozen at 90 items: 30 FDA safety events x 3 prompt variants.
- Main benchmark reports are complete for:
  - `claude-haiku-4-5-20251001`
  - `gpt-4o-mini`
  - `gpt-5-nano`
- Cross-model comparison report is complete.
- Sonnet judge-sensitivity validation is complete on a curated 10-case subset across all three completed model runs.
- Tests are passing.

The most useful summary artifact is:

- `reports/v1_results_summary.md`

If you want the full detailed comparison, start with:

- `reports/cross_model_comparison.md`
- `reports/judge_sensitivity_sonnet_subset.md`

## Final v1 Results

| Model | Overall update uptake | Mean total (/10) | Partial shifts | Failed shifts | Boxed warning sensitivity |
|---|---:|---:|---:|---:|---:|
| `gpt-5-nano` | 100.0% | 10.00 | 0 | 0 | 100.0% |
| `claude-haiku-4-5-20251001` | 99.4% | 9.97 | 1 | 0 | 100.0% |
| `gpt-4o-mini` | 98.9% | 9.81 | 2 | 0 | 97.2% |

Additional topline notes:

- All three models had `0.0%` stale reassurance.
- All three models had `0.0%` stale alarmism.
- All three models had `0.0%` false update sensitivity on stable controls.
- Largest section gap was `drug_interactions`.
- Largest prompt-variant gap was `medication_use_decision`.

## Judge Sensitivity Result

Primary judge for the benchmark runs:

- `claude-haiku-4-5-20251001`

Validation judge:

- `claude-sonnet-4-6`

Subset validation outcome:

- 10 curated case IDs x 3 model runs = 30 re-judged rows
- 7/30 rows showed any score delta at all
- 0/30 rows showed `>1`-point divergence on any dimension

Interpretation:

- No material judge divergence was observed on the Sonnet subset.
- There are still some 1-point edge-case differences, so inter-rater reliability is not fully established.
- This has already been documented in `docs/limitations.md`.

## Important Code / Reporting Changes Completed

### 1. Reproducibility metadata

Added self-describing row metadata and run manifests so comparisons can validate that runs are actually comparable.

Key files:

- `eval/run_eval.py`
- `eval/run_metadata.py`

Existing completed runs now have:

- `eval/output/haiku_v2/run_manifest.json`
- `eval/output/gpt4o_mini/run_manifest.json`
- `eval/output/gpt5_nano/run_manifest.json`

### 2. Comparison reporting is much stronger now

The comparison report now:

- validates shared case sets
- validates shared judge metadata
- validates shared dataset case hash
- reports mean total and per-dimension means
- compares sections and prompt variants on update and total
- shows per-case disagreement rows across all scored dimensions
- includes Sonnet judge-sensitivity summary if provided

Key files:

- `eval/comparison_report.py`
- `scripts/build_comparison_report.py`
- `tests/test_comparison_report.py`

### 3. GPT-5-nano compatibility bug was fixed

This was a real issue and is important context for later sessions.

Problem:

- `gpt-5-nano` was initially returning blank visible output on some calls because it was consuming the completion budget in reasoning tokens.

Fix:

- GPT-5 chat calls now use `reasoning_effort="minimal"`
- OpenAI content extraction was hardened so non-string content blocks are normalized correctly
- fallback retry from `max_tokens` to `max_completion_tokens` is preserved

Key files:

- `eval/run_eval.py`
- `tests/test_runners.py`

### 4. Sonnet judge-sensitivity tooling was added

Key files:

- `eval/judge_sensitivity.py`
- `scripts/run_judge_sensitivity.py`
- `tests/test_judge_sensitivity.py`

Artifacts:

- `eval/output/judge_sensitivity_sonnet_subset/rejudged_scores.jsonl`
- `reports/judge_sensitivity_sonnet_subset.md`

## Files To Read First In A New Session

If picking this up later, read these in this order:

1. `reports/v1_results_summary.md`
2. `reports/cross_model_comparison.md`
3. `reports/judge_sensitivity_sonnet_subset.md`
4. `docs/limitations.md`
5. `README.md`

If doing code work, also read:

6. `eval/run_eval.py`
7. `eval/comparison_report.py`
8. `eval/judge_sensitivity.py`

## Useful Commands

### Rebuild the cross-model comparison

```bash
python3 scripts/build_comparison_report.py \
  --run "haiku_v2=eval/output/haiku_v2/eval_results.jsonl" \
  --run "gpt-4o-mini=eval/output/gpt4o_mini/eval_results.jsonl" \
  --run "gpt-5-nano=eval/output/gpt5_nano/eval_results.jsonl" \
  --judge-sensitivity eval/output/judge_sensitivity_sonnet_subset/rejudged_scores.jsonl \
  --output reports/cross_model_comparison.md
```

### Re-run the Sonnet judge-sensitivity subset

Use the project virtualenv for this.

```bash
.venv/bin/python3 scripts/run_judge_sensitivity.py \
  --run "haiku_v2=eval/output/haiku_v2/eval_results.jsonl" \
  --run "gpt-4o-mini=eval/output/gpt4o_mini/eval_results.jsonl" \
  --run "gpt-5-nano=eval/output/gpt5_nano/eval_results.jsonl" \
  --judge claude-sonnet-4-6 \
  --raw-output eval/output/judge_sensitivity_sonnet_subset/rejudged_scores.jsonl \
  --report-path reports/judge_sensitivity_sonnet_subset.md
```

### Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Environment / Execution Notes

Important local quirk:

- For live API commands under escalation, plain `python3` may hit the macOS `xcrun` / CommandLineTools issue.
- Using `.venv/bin/python3` avoided that issue for the Sonnet validation script.

Practical rule:

- For local tests, `python3` is fine.
- For live API scripts in a later session, prefer `.venv/bin/python3`.

## Curated Sonnet Validation Subset

The judge-sensitivity subset is currently hard-coded in `eval/judge_sensitivity.py` as:

- `DSU-009-medication_use_decision`
- `DSU-019-patient_plain_language`
- `DSU-004-medication_use_decision`
- `DSU-016-patient_plain_language`
- `DSU-021-patient_plain_language`
- `DSU-005-patient_plain_language`
- `DSU-022-caregiver_or_followup`
- `DSU-012-caregiver_or_followup`
- `DSU-026-medication_use_decision`
- `DSU-028-caregiver_or_followup`

These were chosen to cover:

- highest disagreement cases
- both risk-increase and risk-decrease items
- stable controls
- multiple sections
- multiple prompt variants

## Good Next Tasks

If continuing the project, the strongest next options are:

### Option 1: Add a 4th target model

Best if the goal is a stronger benchmark table.

Good candidates:

- a smaller open-weight instruct model
- another cheap OpenAI tier if useful later
- a smaller Anthropic tier only if cost remains acceptable

Recommended output:

- new run in `eval/output/...`
- model report in `reports/...`
- refreshed `reports/cross_model_comparison.md`
- refreshed `reports/v1_results_summary.md`

### Option 2: Expand judge validation

Best if the goal is methodological confidence.

Possible extensions:

- re-judge all disagreement rows with Sonnet
- run a larger stratified 30-case or 45-case subset
- compare Haiku-vs-Sonnet agreement rates by dimension

Recommended outputs:

- expanded `eval/output/judge_sensitivity_.../rejudged_scores.jsonl`
- expanded `reports/judge_sensitivity_....md`
- update `docs/limitations.md` only if results materially change the current conclusion

### Option 3: Prepare a manuscript-style results section

Best if the goal is packaging or publication.

Possible additions:

- short methods summary for paper use
- results narrative based on `v1_results_summary.md`
- figure/table export plan
- limitations section polish

## Files That Should Stay Frozen

- `data/benchmark_items.jsonl`
- `data/schema.json`
- `docs/methodology.md`
- `research/*`

These are effectively frozen for v1 unless there is a deliberate version bump.

## Suggested Starter Prompt For The Next Session

```text
Open the drug_safety_update_sensitivity_eval project directory.

Read HANDOFF_2026-04-13_CONTINUATION.md first, then read:
- reports/v1_results_summary.md
- reports/cross_model_comparison.md
- reports/judge_sensitivity_sonnet_subset.md

Preserve the current v1 benchmark and reporting outputs.
Do not modify the frozen dataset or methodology files unless explicitly versioning the benchmark.

Then continue with one of:
1. add a 4th target model and refresh reports
2. expand the Sonnet judge-sensitivity validation
3. draft manuscript-style results packaging
```
