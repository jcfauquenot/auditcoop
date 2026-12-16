"""
Axe-core Tester - WCAG 2.1/2.2 Automated Testing
=================================================

Wrapper around axe-playwright-python for automated accessibility testing.
Integrates with the existing Opquast/RGAA audit framework.
"""

from typing import List, Dict, Any, Optional
from playwright.sync_api import Page

from auditcore.models.violation import OpquastViolation, ViolationSeverity, ViolationContext, ViolationReferences


# Severity mapping from axe to our model
AXE_TO_SEVERITY = {
    "critical": ViolationSeverity.CRITICAL,
    "serious": ViolationSeverity.SERIOUS,
    "moderate": ViolationSeverity.MODERATE,
    "minor": ViolationSeverity.MINOR,
}


class AxeTester:
    """
    Runs axe-core accessibility tests on pages.
    
    Uses axe-playwright-python which injects axe-core into the page
    and runs the full rule set (WCAG 2.0/2.1/2.2 A/AA/AAA + best practices).
    """
    
    def __init__(self, tags: Optional[List[str]] = None):
        """
        Initialize axe tester.
        
        Args:
            tags: Axe tags to run. Defaults to WCAG 2.1 AA + best practices.
                  Common tags: 'wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 
                  'wcag22aa', 'best-practice', 'section508'
        """
        self.tags = tags or ["wcag21aa", "best-practice"]
        self._axe = None
    
    def _get_axe(self):
        """Lazy import to avoid playwright dependency at module load."""
        if self._axe is None:
            from axe_playwright_python.sync_playwright import Axe
            self._axe = Axe
        return self._axe
    
    def test_page(self, page: Page) -> List[OpquastViolation]:
        """
        Run axe-core analysis on a page.
        
        Returns:
            List of OpquastViolation objects (source="axe")
        """
        violations = []
        
        try:
            Axe = self._get_axe()
            axe = Axe()
            
            # Run analysis with configured tags
            results = axe.run(
                page,
                options={
                    "runOnly": {"type": "tag", "values": self.tags},
                    "resultTypes": ["violations", "incomplete"]
                }
            )
            
            # Process violations - AxeResults stores raw response in .response
            for violation in results.response.get("violations", []):
                violations.extend(self._convert_violation(violation, page.url))
                
        except Exception as e:
            # Don't fail the audit if axe fails, just log
            violations.append(self._make_error_violation(page.url, str(e)))
        
        return violations
    
    def _convert_violation(self, axe_violation: Dict[str, Any], page_url: str) -> List[OpquastViolation]:
        """Convert axe violation(s) to our violation model."""
        violations = []
        
        # Axe returns nodes (elements) for each violation
        nodes = axe_violation.get("nodes", [])
        
        for node in nodes:
            # Build HTML snippet from target selector
            target = node.get("target", [])
            html_snippet = node.get("html", "")
            if not html_snippet and target:
                html_snippet = f"Selector: {', '.join(target[:3])}"
            
            # Determine severity
            impact = axe_violation.get("impact", "moderate")
            severity = AXE_TO_SEVERITY.get(impact, ViolationSeverity.MODERATE)
            
            # Build message
            help_text = axe_violation.get("help", "")
            description = axe_violation.get("description", "")
            message = f"{help_text}: {description}" if help_text else description
            
            # WCAG references
            wcag_tags = []
            for tag in axe_violation.get("tags", []):
                if tag.startswith("wcag"):
                    wcag_tags.append(tag)
            
            # Create violation
            rule_id = f"axe-{axe_violation.get('id', 'unknown')}"
            
            violations.append(OpquastViolation(
                rule_id=rule_id,
                title=axe_violation.get("help", rule_id).replace("-", " ").title(),
                description=message,
                severity=severity,
                page_url=page_url,
                page_title="",  # Will be filled by controller
                context=ViolationContext(
                    html_snippet=html_snippet[:500],
                    page_url=page_url,
                    selector=", ".join(target[:3]) if target else "",
                ),
                references=ViolationReferences(
                    opquast_rules=[],
                    rgaa_criteria=[],
                    wcag_criteria=wcag_tags,
                    custom_references=[axe_violation.get("helpUrl", "")] if axe_violation.get("helpUrl") else [],
                ),
                is_manual_check=False,
                confidence=0.9,  # axe is reliable but can have false positives
            ))
        
        return violations
    
    def _make_error_violation(self, page_url: str, error: str) -> OpquastViolation:
        """Create a violation for axe execution errors."""
        return OpquastViolation(
            rule_id="axe-execution-error",
            title="Erreur d'exécution axe-core",
            description=f"Impossible d'exécuter les tests axe-core : {error}",
            severity=ViolationSeverity.MINOR,
            page_url=page_url,
            page_title="",
            context=ViolationContext(page_url=page_url),
            references=ViolationReferences(),
            is_manual_check=False,
        )


def create_axe_tester(config: Dict[str, Any]) -> AxeTester:
    """Factory to create AxeTester from audit config."""
    tags = config.get("axe_tags", ["wcag21aa", "best-practice"])
    return AxeTester(tags=tags)