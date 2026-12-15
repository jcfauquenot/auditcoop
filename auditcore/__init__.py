"""
AuditCore - Opquast Quality Web Audit Framework
================================================

A lightweight MVC-based framework for auditing web quality (Opquast Quality Web v4).

Architecture:
- Models: Data structures for audit results, violations, statistics
- Views: Report generators (Excel, HTML, JSON)
- Controllers: Orchestration of audit processes
- Services: External integrations (Playwright browser automation)
- Utils: Helpers, URL handling, formatters

Author: AuditOpquast Team
License: MIT
Version: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "AuditOpquast Team"
__license__ = "MIT"

from auditcore.models.audit import AuditConfig, AuditResult, PageAuditResult, AuditStatistics, AuditStatus, AuditScope
from auditcore.models.violation import OpquastViolation, ViolationSeverity, OPQUAST_MANUAL_RULES
from auditcore.controllers.audit_controller import AuditController
from auditcore.views.excel_report import ExcelReportGenerator
from auditcore.views.html_report import HtmlReportGenerator
from auditcore.views.json_report import JsonReportGenerator

__all__ = [
    # Models
    "AuditConfig",
    "AuditResult",
    "PageAuditResult",
    "AuditStatistics",
    "AuditStatus",
    "AuditScope",
    "OpquastViolation",
    "ViolationSeverity",
    "OPQUAST_MANUAL_RULES",
    # Controller
    "AuditController",
    # Views
    "ExcelReportGenerator",
    "HtmlReportGenerator",
    "JsonReportGenerator",
]