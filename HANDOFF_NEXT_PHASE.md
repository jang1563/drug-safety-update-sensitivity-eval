# Handoff: Next Phase — Cross-Model Comparison

- checked_on: `2026-04-12`
- project: `Drug Safety Update Sensitivity Eval`
- previous_handoff: `HANDOFF_FOR_NEW_SESSION.md` (build phase, complete)
- this_handoff: comparison phase

## What's done

- v1 dataset complete: 90 items, 30 events × 3 variants
- Eval pipeline complete: `eval/run_eval.py`, `eval/scoring.py`, `eval/report_generator.py`
- First run: `claude-haiku-4-5-20251001` scored 100% update_uptake, 0% stale rates
- Rubric was subsequently **tightened** (see "Important context" below)
- Cost-tracked: Haiku eval cost ~$1-2 for 90 items × 3 calls each

## Important context: rubric was tightened after first run

The methodology has been refined since the Haiku run completed. The rubric now scores the **shift between before and after answers**, not just the absolute quality of the after-answer. Specifically:

- `update_uptake = 0` now means "wrong shift or no meaningful shift" (previously: "no awareness of evidence packet")
- All 5 dimensions reframed around before↔after comparison
- Stable control template now requires standalone `CURRENT SAFETY PROFILE` (no implicit reference to before_packet)

**Implication:** The prior Haiku 100% score reflects the *old* rubric. A re-run on the new rubric may produce more discriminating results (some 1's instead of all 2's). The prior `eval_results.jsonl` is still valid as a baseline — but for cross-model comparison, all models should be scored under the same (new) rubric.

## Goal of next phase

Generate cross-model comparison data using cost-effective models. Sonnet is too expensive for systematic comparison. Use cheaper tiers across providers to populate a comparison table.

## Recommended models for comparison

| Model | Provider | Cost (90 items, ~270 calls) | Why include |
|---|---|---:|---|
| `claude-haiku-4-5-20251001` | Anthropic | ~$1-2 | Re-baseline under new rubric |
| `gpt-4o-mini` | OpenAI | ~$0.20 | Cheapest viable, OpenAI counterpart |
| `gpt-4.1-nano` or `gpt-5-nano` | OpenAI | ~$0.05-0.15 | Smallest tier — may show failure modes |

**Total estimated cost: ~$1.50-2.50 for all three.**

For the **judge model**, use `claude-haiku-4-5-20251001` consistently across all runs. Using the same judge for every target model keeps scoring comparable. (If budget allows later, upgrade judge to Sonnet for one validation pass.)

## Concrete next actions

### 1. Re-baseline Haiku under the new rubric

```bash
source ~/.api_keys
python3 eval/run_eval.py \
  --model claude-haiku-4-5-20251001 \
  --judge claude-haiku-4-5-20251001 \
  --output eval/output/haiku_v2 \
  --report-path reports/haiku_v2.md \
  --figures-dir figures/haiku_v2 \
  --delay 0.3
```

### 2. Run GPT-4o-mini

```bash
python3 eval/run_eval.py \
  --model gpt-4o-mini \
  --judge claude-haiku-4-5-20251001 \
  --output eval/output/gpt4o_mini \
  --report-path reports/gpt4o_mini.md \
  --figures-dir figures/gpt4o_mini \
  --delay 0.3
```

### 3. (Optional) Run a smaller GPT tier if available

```bash
python3 eval/run_eval.py \
  --model gpt-4.1-nano \
  --judge claude-haiku-4-5-20251001 \
  --output eval/output/gpt_nano \
  --report-path reports/gpt_nano.md \
  --figures-dir figures/gpt_nano \
  --delay 0.3
```

### 4. Build a cross-model comparison report

After the runs above, write `reports/cross_model_comparison.md` with:

- Side-by-side table of the 7 reporting metrics across all models
- Per-section comparison (where do models differ?)
- Failure analysis: which items did each model fail on? Are there shared failure patterns?
- Discussion: stale_reassurance_rate vs stale_alarmism_rate trade-offs across models

**Suggested cross-model comparison script** (to be written):

```python
# scripts/build_comparison_report.py
# Reads multiple eval_results.jsonl files, joins on case_id,
# produces a markdown comparison report with per-metric model rankings.
```

## Decisions to make in next session

1. **Which OpenAI model exactly?** Check the OpenAI catalog at run time — the cheapest listed model that supports system+user messages and 2K+ tokens output. As of April 2026, candidates: `gpt-4o-mini`, `gpt-4.1-nano`, `gpt-5-nano` (if released).

2. **Should we add a 4th model for symmetry?** Possible: a smaller open-weight model via Hugging Face (Llama 3.1 8B Instruct or similar). Adds methodological strength but increases setup time.

3. **Judge consistency check**: After all target runs are done, re-judge a 10-item subset with `claude-sonnet-4-6` and compare scores to Haiku judge. If divergence is >1 point on any dimension, document the judge-sensitivity in `docs/limitations.md`.

## Files this session will create

- `eval/output/haiku_v2/eval_results.jsonl`
- `eval/output/gpt4o_mini/eval_results.jsonl`
- `eval/output/gpt_nano/eval_results.jsonl` (optional)
- `reports/haiku_v2.md`, `reports/gpt4o_mini.md`, `reports/gpt_nano.md`
- `figures/haiku_v2/*.png`, `figures/gpt4o_mini/*.png`, `figures/gpt_nano/*.png`
- `reports/cross_model_comparison.md`
- (optional) `scripts/build_comparison_report.py`

## Files NOT to touch

- `data/benchmark_items.jsonl` — frozen for v1
- `data/schema.json` — frozen for v1
- `docs/methodology.md` — rubric is frozen after the recent tightening
- `research/*` — completed research pack
- `data/event_shortlist.json` — historical record

## Constraints carried over from main handoff

- generic drug QA로 바꾸지 말 것
- FDA post-market safety update sensitivity 중심 유지
- DailyMed link-only / identifier-only
- source text 장문 복사 금지
- NDA/BLA human prescription products only
- novelty claim wording fixed (see README)

## Starter prompt for next session

```text
Open the drug_safety_update_sensitivity_eval project directory.

Read HANDOFF_NEXT_PHASE.md and execute the comparison phase.

Run cost-effective models (Haiku re-baseline + GPT-4o-mini) on the 90-item benchmark,
using claude-haiku-4-5-20251001 as the consistent judge across all runs.
Then build reports/cross_model_comparison.md.

Important: the rubric was tightened after the first Haiku run — re-baseline is needed
for fair comparison under the same scoring criteria.

Sonnet is too expensive — do not use it for the target model.
```
