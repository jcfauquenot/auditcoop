"""
JSON Report Generator - Opquast
================================

Generates JSON reports for Opquast audit results.
"""

import json
from typing import Any, Dict

from auditcore.models.audit import AuditResult


class JsonReportGenerator:
    """Generates JSON reports from Opquast audit results."""

    def __init__(self, result: AuditResult):
        self.result = result

    def generate(self, output_path: str, include_violations: bool = True) -> str:
        """Generate JSON report and return path."""
        data = self.result.to_dict(include_violations=include_violations)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return output_path

    def to_json_string(self, include_violations: bool = True) -> str:
        """Return JSON as string."""
        return json.dumps(self.result.to_dict(include_violations), ensure_ascii=False, indent=2)