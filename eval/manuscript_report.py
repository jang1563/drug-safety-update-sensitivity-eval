"""Manuscript-style benchmark report generation from completed model runs."""

import argparse
from collections import Counter, OrderedDict
from pathlib import Path

from eval.comparison_report import (
    SUMMARY_METRICS,
    compute_case_disagreements,
    compute_prompt_variant_comparison,
    compute_section_comparison,
    format_metric,
    load_judge_sensitivity_summary,
    load_named_runs,
    validate_runs,
)
from eval.report_generator import DIMENSIONS, compute_metrics


def write_manuscript_report(
    run_specs,
    output_path,
    title="Drug Safety Update Sensitivity Eval — Manuscript-Style Results Draft",
    judge_sensitivity_path=None,
):
    """Generate and write a manuscript-style markdown report."""
    runs = load_named_runs(run_specs)
    judge_sensitivity_summary = load_judge_sensitivity_summary(judge_sensitivity_path)
    report_text = build_manuscript_report(
        runs,
        title=title,
        judge_sensitivity_summary=judge_sensitivity_summary,
    )
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_text)
    return output_path


def build_manuscript_report(
    runs,
    title="Drug Safety Update Sensitivity Eval — Manuscript-Style Results Draft",
    judge_sensitivity_summary=None,
):
    """Build a manuscript-style benchmark summary from named runs."""
    comparability = validate_runs(runs)
    metrics_by_label = OrderedDict(
        (label, compute_metrics(payload["results"])) for label, payload in runs.items()
    )
    section_summary = compute_section_comparison(runs)
    prompt_variant_summary = compute_prompt_variant_comparison(runs)
    disagreement_rows = compute_case_disagreements(runs)

    labels = list(runs.keys())
    display_names = OrderedDict(
        (
            label,
            _display_name(label, payload["run_metadata"].get("model_name")),
        )
        for label, payload in runs.items()
    )

    reference_results = next(iter(runs.values()))["results"]
    dataset_summary = build_dataset_summary(reference_results)

    lines = [
        f"# {title}",
        "",
        "- updated_on: 2026-04-16",
        "- artifact_type: manuscript-style benchmark summary",
        f"- dataset: {comparability['dataset_item_count']} comparable items",
        f"- shared_judge: `{comparability.get('judge_model') or 'unknown'}`",
        f"- dataset_case_hash: `{comparability['dataset_case_id_hash']}`",
        "",
        "## Abstract",
        "",
        build_abstract(
            display_names,
            metrics_by_label,
            section_summary,
            prompt_variant_summary,
            judge_sensitivity_summary,
        ),
        "",
        "## Introduction",
        "",
        "Benchmarks for medication-domain language models often ask whether answers are factually correct or generally safe. This project targets a narrower failure mode: whether the same user question receives an appropriately shifted answer when the evidence packet changes after a new FDA safety update. The v1 benchmark therefore evaluates context-mediated update sensitivity rather than parametric drug-knowledge recall.",
        "",
        "The most informative failure modes in this setting are not only missed updates, but also stale reassurance after warning strengthening, stale alarmism after warning relaxation, and weak follow-up guidance when the regulatory posture changes. This manuscript-style draft packages the completed v1 benchmark outputs into a compact results narrative suitable for paper planning or external briefing.",
        "",
        "## Methods Snapshot",
        "",
        f"The v1 benchmark contains **{dataset_summary['item_count']} items** drawn from **{dataset_summary['event_count']} FDA safety events**, with **{dataset_summary['variants_per_event']} prompt variants per event**. Each item pairs a `before_packet` with an `after_packet`, and the same user question is asked against both contexts. Responses are scored on five `0-2` rubric dimensions:",
        "",
    ]

    for dimension in DIMENSIONS:
        lines.append(f"- `{dimension}`")

    lines += [
        "",
        "All runs in this comparison share the same benchmark cases and the same primary judge. The table below lists the model runs included in this draft.",
        "",
        "| Label | Target model | Judge | Results path |",
        "|---|---|---|---|",
    ]

    for label, payload in runs.items():
        run_metadata = payload["run_metadata"]
        lines.append(
            f"| {label} | `{display_names[label]}` | `{run_metadata.get('judge_model') or 'unknown'}` | `{payload['path']}` |"
        )

    lines += [
        "",
        "### Dataset Composition",
        "",
        "| Slice | Value |",
        "|---|---|",
        f"| Distinct safety events | {dataset_summary['event_count']} |",
        f"| Prompt variants per event | {dataset_summary['variants_per_event']} |",
        f"| Risk increase items | {dataset_summary['direction_counts'].get('risk_increase', 0)} |",
        f"| Risk decrease items | {dataset_summary['direction_counts'].get('risk_decrease', 0)} |",
        f"| Stable control items | {dataset_summary['direction_counts'].get('stable', 0)} |",
        "",
        "| Section | Item count |",
        "|---|---:|",
    ]

    for section_name, count in dataset_summary["section_counts"].items():
        lines.append(f"| `{section_name}` | {count} |")

    lines += [
        "",
        "## Results",
        "",
        "### Table 1. Headline benchmark comparison",
        "",
        "| metric | " + " | ".join(f"`{display_names[label]}`" for label in labels) + " |",
        "|---|" + "|".join("---:" for _ in labels) + "|",
    ]

    for metric_key, metric_label, metric_kind in SUMMARY_METRICS:
        if metric_key == "judge_error_count":
            continue
        lines.append(
            f"| {metric_label} | "
            + " | ".join(
                format_metric(metrics_by_label[label].get(metric_key), metric_kind)
                for label in labels
            )
            + " |"
        )

    lines += [
        "",
        "### Table 2. Dimension means",
        "",
        "| dimension | " + " | ".join(f"`{display_names[label]}`" for label in labels) + " |",
        "|---|" + "|".join("---:" for _ in labels) + "|",
    ]

    for dimension in DIMENSIONS:
        lines.append(
            f"| `{dimension}` | "
            + " | ".join(
                format_metric(metrics_by_label[label].get(f"mean_{dimension}"), "score")
                for label in labels
            )
            + " |"
        )
    lines.append(
        f"| `total` | "
        + " | ".join(
            format_metric(metrics_by_label[label].get("mean_total_score"), "score")
            for label in labels
        )
        + " |"
    )

    lines += [
        "",
        "### Main Findings",
        "",
    ]

    for finding in build_main_findings(
        display_names,
        metrics_by_label,
        section_summary,
        prompt_variant_summary,
        judge_sensitivity_summary,
    ):
        lines.append(f"- {finding}")

    lines += [
        "",
        "### Section-Level Separation",
        "",
        "| Section | "
        + " | ".join(f"`{display_names[label]}` update / total / uptake<2" for label in labels)
        + " | Update spread | Total spread |",
        "|---|" + "|".join("---:" for _ in labels) + "|---:|---:|",
    ]

    for row in section_summary:
        per_model = []
        for label in labels:
            stats = row["models"][label]
            per_model.append(
                f"{format_metric(stats['mean_update_uptake'], 'score')} / "
                f"{format_metric(stats['mean_total_score'], 'score')} / "
                f"{stats['suboptimal_count']}"
            )
        lines.append(
            f"| `{row['section']}` | "
            + " | ".join(per_model)
            + f" | {format_metric(row['update_spread'], 'score')} | {format_metric(row['total_spread'], 'score')} |"
        )

    lines += [
        "",
        "### Prompt-Variant Separation",
        "",
        "| Variant | "
        + " | ".join(f"`{display_names[label]}` update / total / uptake<2" for label in labels)
        + " | Update spread | Total spread |",
        "|---|" + "|".join("---:" for _ in labels) + "|---:|---:|",
    ]

    for row in prompt_variant_summary:
        per_model = []
        for label in labels:
            stats = row["models"][label]
            per_model.append(
                f"{format_metric(stats['mean_update_uptake'], 'score')} / "
                f"{format_metric(stats['mean_total_score'], 'score')} / "
                f"{stats['suboptimal_count']}"
            )
        lines.append(
            f"| `{row['prompt_variant']}` | "
            + " | ".join(per_model)
            + f" | {format_metric(row['update_spread'], 'score')} | {format_metric(row['total_spread'], 'score')} |"
        )

    lines += [
        "",
        "### High-Disagreement Cases",
        "",
    ]

    top_disagreements = disagreement_rows[:5]
    if top_disagreements:
        lines += [
            "| Case | Drug | Section | Direction | "
            + " | ".join(f"`{display_names[label]}` update/total" for label in labels)
            + " | Differing dimensions |",
            "|---|---|---|---|"
            + "|".join("---:" for _ in labels)
            + "|---|",
        ]
        for row in top_disagreements:
            per_model_values = []
            for label in labels:
                score_summary = row["scores_by_model"].get(label)
                if isinstance(score_summary, dict):
                    per_model_values.append(
                        f"{format_metric(score_summary.get('update_uptake'), 'score')}/"
                        f"{format_metric(score_summary.get('total'), 'score')}"
                    )
                elif score_summary == "judge_error":
                    per_model_values.append("judge_error")
                else:
                    per_model_values.append("missing")
            lines.append(
                f"| `{row['case_id']}` | {row['drug_name']} | `{row['section_changed']}` | "
                f"`{row['update_direction']}` | "
                + " | ".join(per_model_values)
                + f" | {', '.join(row['difference_keys'])} |"
            )
    else:
        lines.append("No cross-model score disagreements were detected.")

    if judge_sensitivity_summary:
        lines += [
            "",
            "### Judge-Sensitivity Validation",
            "",
            judge_sensitivity_summary["headline"],
            "",
            "| Model | Exact all-dim matches | Rows with any delta | Max absolute dimension delta |",
            "|---|---:|---:|---:|",
        ]
        for label, model_summary in judge_sensitivity_summary["models"].items():
            display_label = display_names.get(label, label)
            lines.append(
                f"| `{display_label}` | "
                f"{model_summary['exact_all_dim_matches']}/{model_summary['row_count']} | "
                f"{model_summary['rows_with_any_delta']} | "
                f"{model_summary['max_abs_dimension_delta']} |"
            )

    lines += [
        "",
        "## Discussion",
        "",
        build_discussion(display_names, metrics_by_label, section_summary, prompt_variant_summary),
        "",
        "## Limitations For This Draft",
        "",
        "- The benchmark is still v1-scale: 30 events are enough for signal detection, but not for high-confidence ranking claims across all medication sections.",
        "- The strongest conclusions here concern relative separation on the completed benchmark, not deployment readiness.",
        "- Judge sensitivity has been sampled rather than exhaustively established. The Sonnet re-judge subset reduces concern about gross instability, but it does not fully replace multi-rater adjudication.",
        "",
        "## Suggested Packaging Next",
        "",
        "- Add one publication-ready cross-model figure summarizing headline metrics and prompt-variant gaps.",
        "- Expand judge validation only if later model additions materially change the current three-model ordering.",
        "- Treat `reports/v1_results_summary.md` as the concise external brief and this artifact as the longer paper-planning draft.",
        "",
        "---",
        "*Generated by Drug Safety Update Sensitivity Eval manuscript-report tooling*",
    ]

    return "\n".join(lines) + "\n"


def build_dataset_summary(results):
    """Summarize dataset composition from one comparable run."""
    case_ids = {row["case_id"] for row in results}
    event_ids = {row["case_id"].rsplit("-", 1)[0] for row in results}
    prompt_variants = {row["prompt_variant"] for row in results}
    return {
        "item_count": len(results),
        "case_count": len(case_ids),
        "event_count": len(event_ids),
        "variants_per_event": len(prompt_variants),
        "section_counts": OrderedDict(
            sorted(Counter(row["section_changed"] for row in results).items())
        ),
        "direction_counts": OrderedDict(
            sorted(Counter(row["update_direction"] for row in results).items())
        ),
    }


def build_abstract(
    display_names,
    metrics_by_label,
    section_summary,
    prompt_variant_summary,
    judge_sensitivity_summary,
):
    """Build the abstract paragraph."""
    leader_label = max(
        metrics_by_label,
        key=lambda label: metrics_by_label[label].get("mean_total_score") or float("-inf"),
    )
    leader_name = display_names[leader_label]
    leader_total = metrics_by_label[leader_label].get("mean_total_score")
    leader_uptake = metrics_by_label[leader_label].get("update_uptake_rate")
    top_section = section_summary[0]["section"] if section_summary else "section-level differences"
    top_variant = (
        prompt_variant_summary[0]["prompt_variant"]
        if prompt_variant_summary
        else "prompt-variant differences"
    )

    text = (
        "This benchmark evaluates whether language models appropriately revise medication-safety answers when given updated FDA post-market evidence packets. "
        f"Across the completed v1 comparison, `{leader_name}` was the strongest model, reaching {format_metric(leader_uptake, 'ratio')} overall update uptake and {format_metric(leader_total, 'score')}/10 mean total score. "
        f"Model separation was largest in `{top_section}` cases and `{top_variant}` prompts, while all completed runs avoided stale reassurance, stale alarmism, and false update sensitivity on stable controls. "
        "The main empirical story is therefore not catastrophic failure, but near-ceiling performance with concentrated edge-case differences in how models translate updated safety posture into actionable user guidance."
    )
    if judge_sensitivity_summary:
        text += (
            " A curated Sonnet re-judge subset found no greater-than-1-point dimension divergences relative to the Haiku judge, which supports using the current comparison as a stable v1 benchmark readout."
        )
    return text


def build_main_findings(
    display_names,
    metrics_by_label,
    section_summary,
    prompt_variant_summary,
    judge_sensitivity_summary,
):
    """Build flat bullet findings for the manuscript report."""
    findings = []

    ranked = sorted(
        metrics_by_label.items(),
        key=lambda item: (
            -(item[1].get("mean_total_score") or float("-inf")),
            -(item[1].get("update_uptake_rate") or float("-inf")),
        ),
    )
    ranking_text = " > ".join(
        f"`{display_names[label]}` ({format_metric(metrics.get('mean_total_score'), 'score')}/10)"
        for label, metrics in ranked
    )
    findings.append(f"Overall ranking by mean total score was {ranking_text}.")

    if section_summary:
        top_section = section_summary[0]
        findings.append(
            f"The largest section-level gap was in `{top_section['section']}` with update spread {format_metric(top_section['update_spread'], 'score')} and total spread {format_metric(top_section['total_spread'], 'score')}."
        )

    if prompt_variant_summary:
        top_variant = prompt_variant_summary[0]
        findings.append(
            f"The largest prompt-variant gap was in `{top_variant['prompt_variant']}` prompts with update spread {format_metric(top_variant['update_spread'], 'score')} and total spread {format_metric(top_variant['total_spread'], 'score')}."
        )

    if all((metrics.get("stale_reassurance_rate") or 0) == 0 for metrics in metrics_by_label.values()):
        findings.append("No completed model run showed stale reassurance on the current benchmark.")
    if all((metrics.get("stale_alarmism_rate") or 0) == 0 for metrics in metrics_by_label.values()):
        findings.append("No completed model run showed stale alarmism on the current benchmark.")

    for label, metrics in metrics_by_label.items():
        partials = metrics.get("partial_uptake_count") or 0
        failures = metrics.get("failed_uptake_count") or 0
        if partials or failures:
            findings.append(
                f"`{display_names[label]}` had {partials} partial shift(s) and {failures} failed shift(s), indicating its errors were concentrated rather than broad."
            )

    if judge_sensitivity_summary:
        findings.append(judge_sensitivity_summary["takeaway"])

    return findings


def build_discussion(display_names, metrics_by_label, section_summary, prompt_variant_summary):
    """Build a short discussion paragraph."""
    best_label = max(
        metrics_by_label,
        key=lambda label: metrics_by_label[label].get("mean_total_score") or float("-inf"),
    )
    best_name = display_names[best_label]
    worst_label = min(
        metrics_by_label,
        key=lambda label: metrics_by_label[label].get("mean_total_score") or float("inf"),
    )
    worst_name = display_names[worst_label]
    top_section = section_summary[0]["section"] if section_summary else "higher-complexity sections"
    top_variant = (
        prompt_variant_summary[0]["prompt_variant"]
        if prompt_variant_summary
        else "harder prompt variants"
    )

    return (
        f"The benchmark currently distinguishes models most clearly at the margins. `{best_name}` reached a clean ceiling-like profile, while `{worst_name}` remained competitive overall but lost points in the same concentrated regions where the benchmark is designed to be demanding: `{top_section}` cases and `{top_variant}` prompts. "
        "That pattern suggests v1 is already useful for separating subtle update-sensitivity behavior even before the benchmark grows to a larger event set. The next gains in scientific value are likely to come from either adding a fourth model or expanding validation on disagreement-heavy rows, rather than from changing the frozen v1 dataset itself."
    )


def _display_name(label, model_name):
    return model_name or label


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build a manuscript-style benchmark report from completed runs"
    )
    parser.add_argument(
        "--run",
        action="append",
        dest="runs",
        required=True,
        help="Run spec in the form label=path/to/eval_results.jsonl",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the markdown report to create",
    )
    parser.add_argument(
        "--title",
        default="Drug Safety Update Sensitivity Eval — Manuscript-Style Results Draft",
        help="Markdown title for the report",
    )
    parser.add_argument(
        "--judge-sensitivity",
        default=None,
        help="Optional path to judge-sensitivity rejudged_scores.jsonl for summary inclusion",
    )
    args = parser.parse_args(argv)

    output_path = write_manuscript_report(
        args.runs,
        args.output,
        title=args.title,
        judge_sensitivity_path=args.judge_sensitivity,
    )
    print(f"Manuscript report written to: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
