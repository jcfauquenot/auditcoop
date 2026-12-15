"""
Services Package - Opquast + RGAA Audit
========================================

External integrations and core services.
"""

from auditcore.services.browser import BrowserService
from auditcore.services.opquast_tester import OpquastRgaaTester

__all__ = [
    "BrowserService",
    "OpquastRgaaTester",
]