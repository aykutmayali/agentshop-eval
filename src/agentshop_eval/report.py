"""Write HTML, Markdown, and JSON reports from a finished evaluation.

The HTML report is the artifact a merchant can read. Markdown is for git
and pull requests. JSON is for later regression comparisons.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from agentshop_eval.models import Finding, Report

TEMPLATE_PATH = Path(__file__).parent / "templates" / "report.html"


def write_reports(report: Report, output_dir: Path) -> dict[str, Path]:
    """Write report.html, report.md, and report.json into `output_dir`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "html": output_dir / "report.html",
        "markdown": output_dir / "report.md",
        "json": output_dir / "report.json",
    }
    paths["html"].write_text(render_html(report), encoding="utf-8")
    paths["markdown"].write_text(render_markdown(report), encoding="utf-8")
    paths["json"].write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    return paths


def render_markdown(report: Report) -> str:
    """Render a Markdown report suitable for a pull request or email."""
    lines = [
        f"# AgentShop Eval report: {report.store_name}",
        "",
        f"- Mode: `{report.mode}`",
        f"- Overall score: **{report.scorecard.overall}**",
        f"- Ground truth: {report.ground_truth_source}",
        f"- Surfaces: {', '.join(report.surfaces) or '(none)'}",
        f"- Started: {report.started_at}",
        f"- Finished: {report.finished_at}",
        f"- LLM judge: {'on' if report.judge_enabled else 'off'}",
        "",
        "## Category scores",
        "",
        "| Category | Score | Pass | Fail | Warn | Skip |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for category in report.scorecard.categories:
        lines.append(
            f"| {category.category} | {category.score} | {category.passed} | "
            f"{category.failed} | {category.warned} | {category.skipped} |"
        )
    lines.extend(["", "## Findings", ""])
    actionable = [finding for finding in report.findings if finding.status in {"fail", "warn", "error"}]
    if not actionable:
        lines.append("No mismatches found.")
    for finding in actionable:
        lines.extend(_markdown_finding(finding))
    if report.notes:
        lines.extend(["", "## Notes", ""])
        lines.extend(f"- {note}" for note in report.notes)
    lines.extend(
        [
            "",
            "---",
            "",
            "Independent tool, not affiliated with Shopify or OpenAI.",
            "",
        ]
    )
    return "\n".join(lines)


def _markdown_finding(finding: Finding) -> list[str]:
    return [
        f"### {finding.status.upper()}: {finding.subject}",
        "",
        f"- Check: `{finding.check_id}` ({finding.category}, {finding.severity})",
        f"- Expected: {finding.expected}",
        f"- Observed: {finding.observed}",
        f"- Likely cause: {finding.likely_cause}",
        f"- Fix: {finding.fix}",
        "",
    ]


def render_html(report: Report) -> str:
    """Fill the HTML template with escaped report content."""
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    category_rows = []
    for category in report.scorecard.categories:
        category_rows.append(
            "<tr>"
            f"<td>{html.escape(category.category)}</td>"
            f"<td>{category.score}</td>"
            f"<td>{category.passed}</td>"
            f"<td>{category.failed}</td>"
            f"<td>{category.warned}</td>"
            f"<td>{category.skipped}</td>"
            "</tr>"
        )
    finding_blocks = []
    actionable = [finding for finding in report.findings if finding.status in {"fail", "warn", "error"}]
    if not actionable:
        finding_blocks.append("<p>No mismatches found.</p>")
    for finding in actionable:
        finding_blocks.append(
            f'<article class="finding {html.escape(finding.status)}">'
            f"<h3>{html.escape(finding.status.upper())}: {html.escape(finding.subject)}</h3>"
            f"<p class='meta'>{html.escape(finding.check_id)} · {html.escape(finding.category)} · "
            f"{html.escape(finding.severity)}</p>"
            f"<p><strong>Expected:</strong> {html.escape(finding.expected)}</p>"
            f"<p><strong>Observed:</strong> {html.escape(finding.observed)}</p>"
            f"<p><strong>Likely cause:</strong> {html.escape(finding.likely_cause)}</p>"
            f"<p><strong>Fix:</strong> {html.escape(finding.fix)}</p>"
            "</article>"
        )
    notes = "".join(f"<li>{html.escape(note)}</li>" for note in report.notes)
    replacements = {
        "{{store_name}}": html.escape(report.store_name),
        "{{overall}}": str(report.scorecard.overall),
        "{{mode}}": html.escape(report.mode),
        "{{ground_truth}}": html.escape(report.ground_truth_source),
        "{{surfaces}}": html.escape(", ".join(report.surfaces)),
        "{{started}}": html.escape(report.started_at),
        "{{finished}}": html.escape(report.finished_at),
        "{{judge}}": "on" if report.judge_enabled else "off",
        "{{category_rows}}": "\n".join(category_rows),
        "{{findings}}": "\n".join(finding_blocks),
        "{{notes}}": notes or "<li>None.</li>",
        "{{fail_count}}": str(report.scorecard.finding_counts.get("fail", 0)),
        "{{pass_count}}": str(report.scorecard.finding_counts.get("pass", 0)),
    }
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(key, value)
    return rendered
