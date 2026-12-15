"""
Models Package - Opquast + RGAA Audit
======================================

Data structures for Opquast Quality Web v4 and RGAA 4.1 audit framework.
"""

from auditcore.models.violation import OpquastViolation, ViolationSeverity, OPQUAST_MANUAL_RULES, RGAA_MANUAL_CHECKS
from auditcore.models.audit import AuditConfig, AuditResult, PageAuditResult, AuditStatistics
from auditcore.models.reference import (
    OPQUAST_PAGE_RULES, OPQUAST_SITE_RULES, OPQUAST_ALL_RULES,
    RGAA_AUTOMATED_CRITERIA, RGAA_MANUAL_CHECKS as RGAA_MANUAL_CHECKS_REF,
    OPQUAST_TO_RGAA, RGAA_TO_OPQUAST, RGAA_THEMES, RGAA_THEME_LABELS
)

__all__ = [
    "OpquastViolation",
    "ViolationSeverity",
    "AuditConfig",
    "AuditResult",
    "PageAuditResult",
    "AuditStatistics",
    "OPQUAST_MANUAL_RULES",
    "RGAA_MANUAL_CHECKS",
    # Reference data
    "OPQUAST_PAGE_RULES",
    "OPQUAST_SITE_RULES",
    "OPQUAST_ALL_RULES",
    "RGAA_AUTOMATED_CRITERIA",
    "RGAA_MANUAL_CHECKS_REF",
    "OPQUAST_TO_RGAA",
    "RGAA_TO_OPQUAST",
    "RGAA_THEMES",
    "RGAA_THEME_LABELS",
]