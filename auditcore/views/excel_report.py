"""
Excel Report Generator - Opquast + RGAA
========================================

Generates Excel reports for Opquast Quality Web v4 and RGAA 4.1 audit results.
"""

import re
from datetime import date
from typing import List, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from auditcore.models.audit import AuditResult
from auditcore.models.violation import OpquastViolation, OPQUAST_MANUAL_RULES, RGAA_MANUAL_CHECKS, ViolationSeverity


GRAVITE_LABEL = {
    "critical": "Critique",
    "serious": "Grave",
    "moderate": "Modérée",
    "minor": "Mineure",
    "à vérifier": "À vérifier",
}

GRAVITE_ORDRE = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3, "à vérifier": 4}


def _sur(v) -> str:
    """Escape value to prevent Excel formula injection."""
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))
    return "'" + v if v.startswith(("=", "+", "-", "@")) else v


def _create_sheet(wb: Workbook, title: str, headers: List[str], rows: List[List[Any]], widths: List[int]):
    """Create a styled worksheet."""
    ws = wb.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append([_sur(x) for x in row])

    # Header style
    for cell in ws[1]:
        cell.font = Font(name="Arial", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F3A5F")

    # Data style
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Arial")
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # Column widths
    for i, width in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = width

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


class ExcelReportGenerator:
    """Generates Excel reports from Opquast + RGAA audit results."""

    def __init__(self, result: AuditResult):
        self.result = result

    def generate(self, output_path: str) -> str:
        """Generate Excel report and return path."""
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Sheet 1: All Violations (page + site level)
        self._add_violations_sheet(wb)

        # Sheet 2: Manual Checks - Opquast
        self._add_opquast_manual_checks_sheet(wb)

        # Sheet 3: Manual Checks - RGAA
        self._add_rgaa_manual_checks_sheet(wb)

        # Sheet 4: Page Summary
        self._add_pages_sheet(wb)

        # Sheet 5: Statistics Summary
        self._add_statistics_sheet(wb)

        wb.save(output_path)
        return output_path

    def _add_violations_sheet(self, wb: Workbook):
        """Add violations sheet with all findings."""
        all_violations = self.result.all_violations

        # Sort by severity, then rule, then URL
        all_violations.sort(key=lambda v: (
            GRAVITE_ORDRE.get(v.severity.value, 9),
            v.rule_id,
            v.page_url
        ))

        rows = [
            [
                GRAVITE_LABEL.get(v.severity.value, v.severity.value),
                ", ".join(v.references.opquast_rules) if v.references.opquast_rules else "",
                ", ".join(v.references.rgaa_criteria) if v.references.rgaa_criteria else "",
                v.rule_id,
                v.description,
                v.page_url,
                v.context.html_snippet or "",
            ]
            for v in all_violations
        ]

        _create_sheet(wb, "Constats Opquast+RGAA", 
                     ["Gravité", "Opquast", "RGAA", "Règle", "Problème", "Page", "Détail"], 
                     rows, [12, 14, 14, 22, 50, 45, 70])

    def _add_opquast_manual_checks_sheet(self, wb: Workbook):
        """Add sheet for Opquast manual verification rules."""
        rows = [
            [str(num), rule, "", ""]
            for num, rule in OPQUAST_MANUAL_RULES
        ]
        # Add copyright notice
        rows.append(["", "Règles Opquast Qualité Web v4 © Opquast, licence CC BY-SA 4.0, www.opquast.com", "", ""])

        _create_sheet(wb, "Opquast à vérifier", ["Opquast", "Règle", "Résultat (C / NC / NA)", "Commentaire"], rows, [10, 80, 24, 50])

    def _add_rgaa_manual_checks_sheet(self, wb: Workbook):
        """Add sheet for RGAA manual verification criteria."""
        rows = [
            [critere, rule, "", ""]
            for critere, rule in RGAA_MANUAL_CHECKS
        ]
        # Add copyright notice
        rows.append(["", "RGAA 4.1 © DINUM, licence Etalab-2.0, https://accessibilite.numerique.gouv.fr/", "", ""])

        _create_sheet(wb, "RGAA à vérifier", ["RGAA", "Critère", "Résultat (C / NC / NA)", "Commentaire"], rows, [10, 80, 24, 50])

    def _add_pages_sheet(self, wb: Workbook):
        """Add page summary sheet."""
        rows = []

        for page in self.result.page_results:
            rows.append([
                page.final_url,
                page.title,
                page.status_code,
                "Auditée" if page.status_code == 200 else f"Erreur {page.status_code}",
                page.violation_count,
                f"{page.opquast_score:.1f}",
                page.tested_at.strftime("%Y-%m-%d %H:%M"),
            ])

        # Add errors
        for err in self.result.errors:
            rows.append([err.get("url", ""), "", "", f"Erreur: {err.get('error', '')}", 0, "", ""])

        _create_sheet(wb, "Pages", ["URL", "Titre", "Code HTTP", "État", "Nb Constats", "Score Opquast", "Testée le"], rows, [70, 30, 12, 20, 14, 16, 20])

    def _add_statistics_sheet(self, wb: Workbook):
        """Add statistics summary sheet."""
        stats = self.result.statistics
        config = self.result.config

        rows = [
            ["Métrique", "Valeur"],
            ["Date d'audit", date.today().strftime("%d/%m/%Y")],
            ["URL de départ", config.start_url],
            ["Pages découvertes", stats.total_pages_discovered],
            ["Pages auditées", stats.total_pages_audited],
            ["Pages en erreur", stats.total_pages_failed],
            ["Total constats", stats.total_violations],
            ["Score Opquast global", f"{stats.opquast_score:.1f} / 100"],
            ["Durée totale (s)", stats.audit_duration_seconds],
            ["Durée crawl (s)", stats.crawl_duration_seconds],
            ["Durée analyse (s)", stats.analysis_duration_seconds],
            ["Couverture sitemap (%)", stats.sitemap_coverage],
            ["Couverture crawl (%)", stats.crawl_coverage],
            ["Profondeur atteinte", stats.depth_reached],
            ["", ""],
            ["Répartition par gravité", ""],
        ]

        for sev in ViolationSeverity:
            count = stats.violations_by_severity.get(sev.value, 0)
            pct = stats.get_severity_distribution().get(sev.value, 0)
            rows.append([f"  {GRAVITE_LABEL[sev.value]}", f"{count} ({pct}%)"])

        rows.append(["", ""])
        rows.append(["Top 10 règles les plus violées", ""])

        for rule, count in stats.get_top_violations(10):
            rows.append([f"  {rule}", count])

        rows.append(["", ""])
        rows.append(["Top 10 pages les plus problématiques", ""])

        for page, count in stats.get_worst_pages(10):
            rows.append([f"  {page}", count])

        _create_sheet(wb, "Statistiques", ["Métrique", "Valeur"], rows, [40, 60])