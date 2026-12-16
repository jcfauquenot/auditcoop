#!/usr/bin/env python3
"""
auditcoop — Opquast Quality Web v4 + RGAA 4.1 + WCAG (axe-core)
==============================================================

Version MVC allégée — Tests Opquast + RGAA + axe-core WCAG.

Les règles Opquast (Qualité Web v4, 2020) sont © Opquast, licence CC BY-SA 4.0 : https://www.opquast.com
RGAA 4.1 (2023) — © DINUM, licence Etalab-2.0 : https://accessibilite.numerique.gouv.fr/
axe-core (WCAG) — © Deque Systems, licence MPL-2.0 : https://github.com/dequelabs/axe-core

Installation :
    pip install playwright openpyxl axe-playwright-python
    playwright install chromium

Usage :
    python main.py https://exemple.fr --max-pages 20 --sortie rapport
    python main.py https://exemple.fr --format html,json,excel
    python main.py https://exemple.fr --no-rgaa  # Opquast seulement
    python main.py https://exemple.fr --axe  # Avec tests WCAG axe-core
"""

import argparse
import sys
from pathlib import Path

from auditcore.models.audit import AuditConfig, AuditScope
from auditcore.controllers.audit_controller import AuditController
from auditcore.views.excel_report import ExcelReportGenerator
from auditcore.views.html_report import HtmlReportGenerator
from auditcore.views.json_report import JsonReportGenerator


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="auditcoop — Opquast Quality Web v4 + RGAA 4.1",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples :
  python main.py https://exemple.fr
  python main.py https://exemple.fr --max-pages 50 --sortie mon_audit
  python main.py https://exemple.fr --format excel,html --output-dir ./rapports
  python main.py https://exemple.fr --scope single_page --ignorer-robots
  python main.py https://exemple.fr --no-rgaa  # Opquast seulement
        """
    )
    parser.add_argument("url", help="URL de départ (ex: https://exemple.fr)")
    parser.add_argument("--max-pages", type=int, default=20, help="Nombre max de pages à auditer (défaut: 20)")
    parser.add_argument("--max-depth", type=int, default=3, help="Profondeur max de crawl (défaut: 3)")
    parser.add_argument("--sortie", default="rapport_opquast_rgaa", help="Nom de base du fichier de sortie (sans extension)")
    parser.add_argument("--output-dir", default="./reports", help="Dossier de sortie (défaut: ./reports)")
    parser.add_argument("--format", default="excel", help="Formats de sortie: excel,html,json (séparés par des virgules)")
    parser.add_argument("--scope", choices=["single_page", "multi_page", "full_site", "sitemap", "url_list"],
                        default="multi_page", help="Portée de l'audit (défaut: multi_page)")
    parser.add_argument("--ignorer-robots", action="store_true", help="Ignorer robots.txt (uniquement pour votre propre site)")
    parser.add_argument("--no-site-checks", action="store_true", help="Désactiver les vérifications niveau site (en-têtes, HTTPS, etc.)")
    parser.add_argument("--no-manual-rules", action="store_true", help="Ne pas inclure les règles manuelles dans le rapport")
    parser.add_argument("--no-rgaa", action="store_true", help="Désactiver les tests RGAA (Opquast seulement)")
    parser.add_argument("--axe", action="store_true", help="Activer les tests WCAG axe-core (WCAG 2.1 AA + best practices)")
    parser.add_argument("--axe-tags", default="wcag21aa,best-practice", help="Tags axe-core à tester (défaut: wcag21aa,best-practice)")
    parser.add_argument("--viewport", default="1280x800", help="Taille viewport WxH (défaut: 1280x800)")
    parser.add_argument("--timeout", type=int, default=30000, help="Timeout page en ms (défaut: 30000)")
    parser.add_argument("--user-agent", default="auditcoop/1.0 (+https://github.com/jcfauquenot/auditcoop)", help="User-Agent personnalisé")
    parser.add_argument("--headless", action="store_true", help="Mode headless (défaut: True)")
    parser.add_argument("--headed", action="store_true", help="Mode headed (visible browser)")

    return parser.parse_args()


def build_config(args: argparse.Namespace) -> AuditConfig:
    """Build AuditConfig from CLI arguments."""
    # Parse viewport
    try:
        w, h = map(int, args.viewport.lower().split("x"))
    except ValueError:
        w, h = 1280, 800

    # Parse formats
    formats = [f.strip().lower() for f in args.format.split(",")]
    valid_formats = {"excel", "html", "json"}
    formats = [f for f in formats if f in valid_formats]
    if not formats:
        formats = ["excel"]

    config = AuditConfig(
        start_url=args.url,
        scope=AuditScope(args.scope),
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        respect_robots_txt=not args.ignorer_robots,
        viewport_width=w,
        viewport_height=h,
        page_timeout=args.timeout,
        user_agent=args.user_agent,
        output_formats=formats,
        output_directory=args.output_dir,
        report_name=args.sortie,
        include_site_level_checks=not args.no_site_checks,
        test_manual_rules=not args.no_manual_rules,
        test_rgaa=not args.no_rgaa,
        test_axe=args.axe,
        axe_tags=[t.strip() for t in args.axe_tags.split(",")],
    )

    return config


def main():
    args = parse_args()

    # Build configuration
    config = build_config(args)

    # Create output directory
    output_dir = Path(config.output_directory)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"🔍 auditcoop : {config.start_url}")
    print(f"   Pages max : {config.max_pages} | Profondeur : {config.max_depth} | Formats : {', '.join(config.output_formats)}")
    print(f"   Sortie : {output_dir / config.report_name}")
    print()

    # Run audit
    controller = AuditController(config)
    result = controller.run()

    # Generate reports
    report_files = {}

    if "excel" in config.output_formats:
        excel_path = output_dir / f"{config.report_name}.xlsx"
        ExcelReportGenerator(result).generate(str(excel_path))
        report_files["excel"] = str(excel_path)
        print(f"✅ Excel : {excel_path}")

    if "html" in config.output_formats:
        html_path = output_dir / f"{config.report_name}.html"
        HtmlReportGenerator(result).generate(str(html_path))
        report_files["html"] = str(html_path)
        print(f"✅ HTML  : {html_path}")

    if "json" in config.output_formats:
        json_path = output_dir / f"{config.report_name}.json"
        JsonReportGenerator(result).generate(str(json_path))
        report_files["json"] = str(json_path)
        print(f"✅ JSON  : {json_path}")

    # Save result object for potential further processing
    result_path = output_dir / f"{config.report_name}_result.json"
    result.save(str(result_path))
    report_files["result"] = str(result_path)

    # Summary
    stats = result.statistics
    print()
    print(f"📊 Résumé :")
    print(f"   Pages auditées     : {stats.total_pages_audited}")
    print(f"   Pages en erreur    : {stats.total_pages_failed}")
    print(f"   Total constats     : {stats.total_violations}")
    print(f"   Score Opquast      : {stats.opquast_score:.1f} / 100")
    if stats.axe_rules_tested > 0:
        print(f"   Règles axe-core    : {stats.axe_rules_tested} testées, {stats.axe_violations_total} violations")
    print(f"   Durée              : {stats.audit_duration_seconds:.1f}s")

    if not stats.total_pages_audited:
        print("\n⚠️  Aucune page auditée. Vérifiez l'URL et l'accès réseau.")
        sys.exit(1)

    # Exit code based on violations
    critical = sum(1 for v in result.all_violations if v.severity.value == "critical")
    serious = sum(1 for v in result.all_violations if v.severity.value == "serious")

    if critical > 0:
        print(f"\n❌ {critical} constat(s) CRITIQUE(s) détecté(s)")
        sys.exit(2)
    elif serious > 0:
        print(f"\n⚠️  {serious} constat(s) GRAVE(s) détecté(s)")
        sys.exit(1)
    else:
        print("\n✅ Audit terminé sans constats critiques ou graves")
        sys.exit(0)


if __name__ == "__main__":
    main()