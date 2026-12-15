"""
HTML Report Generator - Opquast + RGAA
=======================================

Generates HTML reports for Opquast Quality Web v4 and RGAA 4.1 audit results.
"""

import html
from datetime import date
from typing import List
from collections import defaultdict

from auditcore.models.audit import AuditResult
from auditcore.models.violation import OpquastViolation, ViolationSeverity, OPQUAST_MANUAL_RULES, RGAA_MANUAL_CHECKS


GRAVITE_LABEL = {
    "critical": "Critique",
    "serious": "Grave",
    "moderate": "Modérée",
    "minor": "Mineure",
    "à vérifier": "À vérifier",
}

GRAVITE_ORDRE = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3, "à vérifier": 4}


class HtmlReportGenerator:
    """Generates HTML reports from Opquast + RGAA audit results."""

    def __init__(self, result: AuditResult):
        self.result = result

    def generate(self, output_path: str) -> str:
        """Generate HTML report and return path."""
        content = self._build_html()
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
        return output_path

    def _build_html(self) -> str:
        e = html.escape
        stats = self.result.statistics
        config = self.result.config

        # Count by severity
        severity_counts = defaultdict(int)
        for v in self.result.all_violations:
            severity_counts[v.severity.value] += 1

        out = [f"""<!doctype html>
<html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>auditcoop — Opquast Quality Web v4 + RGAA 4.1</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:70rem;margin:auto;padding:1rem;background:#fff;color:#1a1a1a}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f2f2;padding:.5rem;border-radius:4px}}
a{{overflow-wrap:anywhere;color:#1e40af}}
h1{{color:#1e3a5f;border-bottom:2px solid #1e3a5f;padding-bottom:.5rem}}
h2{{color:#1e3a5f;margin-top:2rem;border-bottom:1px solid #ddd;padding-bottom:.3rem}}
summary{{cursor:pointer;font-weight:600;padding:.5rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:4px}}
details[open] summary{{border-bottom:1px solid #e2e8f0;border-radius:4px 4px 0 0}}
details{{margin:.5rem 0}}
.badge{{display:inline-block;padding:.15rem .5rem;border-radius:9999px;font-size:.8rem;font-weight:600}}
.badge-critical{{background:#fef2f2;color:#dc2626}}
.badge-serious{{background:#fff7ed;color:#ea580c}}
.badge-moderate{{background:#fffbeb;color:#d97706}}
.badge-minor{{background:#f0fdf4;color:#65a30d}}
.badge-verify{{background:#f0f9ff;color:#0891b2}}
.score{{font-size:2rem;font-weight:700;color:#1e3a5f}}
.card{{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:1rem;margin:1rem 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem}}
.stat{{text-align:center;padding:1rem;background:white;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,.1)}}
.stat-value{{font-size:1.5rem;font-weight:700;color:#1e3a5f}}
.stat-label{{font-size:.85rem;color:#64748b}}
.ref-opquast{{color:#1e40af}}
.ref-rgaa{{color:#059669}}
</style>
<main>
<h1>auditcoop — Opquast Quality Web v4 + RGAA 4.1</h1>

<div class="card">
<p><strong>Date :</strong> {date.today():%d/%m/%Y} — <strong>Pages auditées :</strong> {stats.total_pages_audited} — <strong>Constats :</strong> {stats.total_violations}</p>
<p><em>Ce rapport présente les résultats des tests automatisés Opquast et RGAA. Il ne vaut pas déclaration de conformité.</em></p>
</div>

<div class="grid">
<div class="stat"><div class="stat-value">{stats.opquast_score:.1f}</div><div class="stat-label">Score Opquast global</div></div>
<div class="stat"><div class="stat-value">{stats.total_pages_audited}</div><div class="stat-label">Pages auditées</div></div>
<div class="stat"><div class="stat-value">{stats.total_violations}</div><div class="stat-label">Total constats</div></div>
<div class="stat"><div class="stat-value">{stats.audit_duration_seconds:.1f}s</div><div class="stat-label">Durée totale</div></div>
</div>

<h2>Répartition par gravité</h2>
<ul>"""]

        for sev in ViolationSeverity:
            count = severity_counts.get(sev.value, 0)
            if count > 0:
                badge_class = f"badge-{sev.value.replace('à vérifier', 'verify')}"
                out.append(f'<li><span class="badge {badge_class}">{GRAVITE_LABEL[sev.value]}</span> : {count}</li>')

        out.append("</ul>")

        # Violations grouped by severity
        violations_by_sev = defaultdict(list)
        for v in self.result.all_violations:
            violations_by_sev[v.severity.value].append(v)

        for sev in ViolationSeverity:
            group = violations_by_sev.get(sev.value, [])
            if not group:
                continue

            badge_class = f"badge-{sev.value.replace('à vérifier', 'verify')}"
            out.append(f'<h2><span class="badge {badge_class}">{GRAVITE_LABEL[sev.value]}</span> ({len(group)})</h2>')

            for v in group:
                opquast_refs = ", ".join(v.references.opquast_rules) if v.references.opquast_rules else ""
                rgaa_refs = ", ".join(v.references.rgaa_criteria) if v.references.rgaa_criteria else ""
                ref_parts = []
                if opquast_refs:
                    ref_parts.append(f'<span class="ref-opquast">Opquast {opquast_refs}</span>')
                if rgaa_refs:
                    ref_parts.append(f'<span class="ref-rgaa">RGAA {rgaa_refs}</span>')
                ref_html = f" ({' · '.join(ref_parts)})" if ref_parts else ""
                snippet = e(v.context.html_snippet) if v.context.html_snippet else ""
                out.append(f"""<details>
<summary>{e(v.description)} {ref_html}</summary>
<p><a href="{e(v.page_url)}">{e(v.page_url)}</a> — <code>{e(v.rule_id)}</code></p>
{f'<pre>{snippet}</pre>' if snippet else ''}
</details>""")

        # Manual checks - Opquast
        out.append("<h2>À vérifier manuellement (Opquast)</h2><ul>")
        for num, rule in OPQUAST_MANUAL_RULES:
            out.append(f"<li><strong>Opquast {num}</strong> : {e(rule)}</li>")
        out.append('</ul><p>Règles Opquast Qualité Web v4 © <a href="https://www.opquast.com">Opquast</a>, licence CC BY-SA 4.0.</p>')

        # Manual checks - RGAA
        out.append("<h2>À vérifier manuellement (RGAA 4.1)</h2><ul>")
        for critere, rule in RGAA_MANUAL_CHECKS:
            out.append(f"<li><strong>RGAA {critere}</strong> : {e(rule)}</li>")
        out.append('</ul><p>RGAA 4.1 © <a href="https://accessibilite.numerique.gouv.fr/">DINUM</a>, licence Etalab-2.0.</p>')

        # Errors
        if self.result.errors:
            out.append("<h2>Pages en erreur</h2><ul>")
            for err in self.result.errors:
                out.append(f"<li>{e(err.get('url', ''))} : {e(err.get('error', ''))}</li>")
            out.append("</ul>")

        # Page list
        out.append("<h2>Pages auditées</h2><table style='width:100%;border-collapse:collapse'>")
        out.append("<tr style='background:#1e3a5f;color:white'><th style='padding:.5rem;text-align:left'>URL</th><th style='padding:.5rem;text-align:left'>Titre</th><th style='padding:.5rem'>Code</th><th style='padding:.5rem'>Constats</th><th style='padding:.5rem'>Score</th></tr>")
        for page in self.result.page_results:
            out.append(f"<tr style='border-bottom:1px solid #e2e8f0'><td style='padding:.5rem'><a href='{e(page.final_url)}'>{e(page.final_url)}</a></td><td style='padding:.5rem'>{e(page.title)}</td><td style='padding:.5rem;text-align:center'>{page.status_code}</td><td style='padding:.5rem;text-align:center'>{page.violation_count}</td><td style='padding:.5rem;text-align:center'>{page.opquast_score:.1f}</td></tr>")
        out.append("</table>")

        out.append("</main></html>")
        return "\n".join(out)