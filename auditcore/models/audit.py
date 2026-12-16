"""
Audit Models - Opquast
======================

Core data structures for audit configuration, results, and statistics.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any, Set
from urllib.parse import urlparse
import json


class AuditStatus(Enum):
    """Status of an audit run."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"  # Some pages failed


class AuditScope(Enum):
    """Scope of the audit."""
    SINGLE_PAGE = "single_page"
    MULTI_PAGE = "multi_page"
    FULL_SITE = "full_site"
    SITEMAP = "sitemap"
    URL_LIST = "url_list"


@dataclass
class AuditConfig:
    """
    Configuration for an Opquast audit run.

    Defines all parameters controlling the audit behavior.
    """
    # Target
    start_url: str = ""
    additional_urls: List[str] = field(default_factory=list)

    # Scope & Limits
    scope: AuditScope = AuditScope.MULTI_PAGE
    max_pages: int = 50
    max_depth: int = 3
    follow_external_links: bool = False
    respect_robots_txt: bool = True
    respect_sitemap: bool = True

    # Browser configuration
    viewport_width: int = 1280
    viewport_height: int = 800
    user_agent: str = "auditcoop/1.0 (+https://github.com/jcfauquenot/auditcoop)"
    wait_for_load: str = "networkidle"  # load, domcontentloaded, networkidle
    page_timeout: int = 30000
    javascript_enabled: bool = True

    # Opquast + RGAA specific
    test_manual_rules: bool = True  # Include manual check rules in report
    include_site_level_checks: bool = True  # Server-level checks (headers, HTTPS, etc.)
    test_rgaa: bool = True  # Enable RGAA 4.1 tests
    
    # Axe-core (WCAG) specific
    test_axe: bool = False  # Enable axe-core WCAG tests
    axe_tags: List[str] = field(default_factory=lambda: ["wcag21aa", "best-practice"])

    # Output
    output_formats: List[str] = field(default_factory=lambda: ["excel"])
    output_directory: str = "./reports"
    report_name: str = "audit_opquast"
    include_screenshots: bool = False

    # Advanced
    parallel_pages: int = 1
    retry_failed_pages: int = 1
    exclude_patterns: List[str] = field(default_factory=list)
    include_patterns: List[str] = field(default_factory=list)

    # Authentication (optional)
    auth_cookies: List[Dict[str, str]] = field(default_factory=list)
    auth_headers: Dict[str, str] = field(default_factory=dict)
    basic_auth: Optional[Dict[str, str]] = None

    def __post_init__(self):
        # Normalize URL
        if self.start_url and not self.start_url.startswith(("http://", "https://")):
            self.start_url = "https://" + self.start_url

        # Extract base domain for same-site checking
        parsed = urlparse(self.start_url)
        self.base_domain = parsed.netloc
        self.base_scheme = parsed.scheme

    @property
    def base_url(self) -> str:
        return f"{self.base_scheme}://{self.base_domain}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start_url": self.start_url,
            "additional_urls": self.additional_urls,
            "scope": self.scope.value,
            "max_pages": self.max_pages,
            "max_depth": self.max_depth,
            "follow_external_links": self.follow_external_links,
            "respect_robots_txt": self.respect_robots_txt,
            "respect_sitemap": self.respect_sitemap,
            "viewport_width": self.viewport_width,
            "viewport_height": self.viewport_height,
            "user_agent": self.user_agent,
            "wait_for_load": self.wait_for_load,
            "page_timeout": self.page_timeout,
            "javascript_enabled": self.javascript_enabled,
            "test_manual_rules": self.test_manual_rules,
            "include_site_level_checks": self.include_site_level_checks,
            "test_rgaa": self.test_rgaa,
            "test_axe": self.test_axe,
            "axe_tags": self.axe_tags,
            "output_formats": self.output_formats,
            "output_directory": self.output_directory,
            "report_name": self.report_name,
            "include_screenshots": self.include_screenshots,
            "parallel_pages": self.parallel_pages,
            "retry_failed_pages": self.retry_failed_pages,
            "exclude_patterns": self.exclude_patterns,
            "include_patterns": self.include_patterns,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditConfig":
        config = cls()
        for key, value in data.items():
            if hasattr(config, key):
                if key == "scope":
                    setattr(config, key, AuditScope(value))
                else:
                    setattr(config, key, value)
        return config

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> "AuditConfig":
        return cls.from_dict(json.loads(json_str))

    def save(self, path: str):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json())

    @classmethod
    def load(cls, path: str) -> "AuditConfig":
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_json(f.read())


@dataclass
class PageAuditResult:
    """Complete audit result for a single page."""
    # Identification
    url: str = ""
    final_url: str = ""
    title: str = ""
    status_code: int = 200
    error: str = ""

    # Violations found on this page
    violations: List["OpquastViolation"] = field(default_factory=list)  # Forward ref

    # Evidence
    screenshot_path: str = ""
    dom_snapshot_path: str = ""
    har_path: str = ""
    trace_path: str = ""

    # Timing
    tested_at: datetime = field(default_factory=datetime.now)
    test_duration_ms: int = 0
    load_time_ms: int = 0
    dom_size: int = 0

    # Scores (0-100)
    opquast_score: float = 100.0

    def __post_init__(self):
        # Import here to avoid circular dependency
        from auditcore.models.violation import OpquastViolation
        self.violations = [
            v if isinstance(v, OpquastViolation) else OpquastViolation.from_dict(v)
            for v in self.violations
        ]

    @property
    def violation_count(self) -> int:
        return len(self.violations)

    @property
    def violations_by_severity(self) -> Dict[str, int]:
        from auditcore.models.violation import ViolationSeverity
        counts = {s.value: 0 for s in ViolationSeverity}
        for v in self.violations:
            counts[v.severity.value] = counts.get(v.severity.value, 0) + 1
        return counts

    @property
    def has_critical_violations(self) -> bool:
        from auditcore.models.violation import ViolationSeverity
        return any(v.severity == ViolationSeverity.CRITICAL for v in self.violations)

    @property
    def has_serious_violations(self) -> bool:
        from auditcore.models.violation import ViolationSeverity
        return any(v.severity == ViolationSeverity.SERIOUS for v in self.violations)

    def calculate_score(self):
        """Recalculate Opquast score based on violations."""
        from auditcore.models.violation import ViolationSeverity

        if not self.violations:
            self.opquast_score = 100.0
            return

        # Severity weights (Opquast-style)
        severity_weights = {
            ViolationSeverity.CRITICAL: 25,
            ViolationSeverity.SERIOUS: 10,
            ViolationSeverity.MODERATE: 5,
            ViolationSeverity.MINOR: 1,
            ViolationSeverity.TO_VERIFY: 2,
        }

        total_penalty = sum(severity_weights.get(v.severity, 5) for v in self.violations)
        self.opquast_score = max(0, 100 - total_penalty)

    def to_dict(self, include_violations: bool = True) -> Dict[str, Any]:
        result = {
            "url": self.url,
            "final_url": self.final_url,
            "title": self.title,
            "status_code": self.status_code,
            "error": self.error,
            "tested_at": self.tested_at.isoformat(),
            "test_duration_ms": self.test_duration_ms,
            "load_time_ms": self.load_time_ms,
            "dom_size": self.dom_size,
            "violation_count": self.violation_count,
            "violations_by_severity": self.violations_by_severity,
            "has_critical_violations": self.has_critical_violations,
            "has_serious_violations": self.has_serious_violations,
            "opquast_score": round(self.opquast_score, 1),
            "evidence": {
                "screenshot": self.screenshot_path,
                "dom_snapshot": self.dom_snapshot_path,
                "har": self.har_path,
                "trace": self.trace_path,
            },
        }
        if include_violations:
            result["violations"] = [v.to_dict() for v in self.violations]
        return result

    def to_json(self, include_violations: bool = True) -> str:
        return json.dumps(self.to_dict(include_violations), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PageAuditResult":
        from auditcore.models.violation import OpquastViolation

        violations = [
            OpquastViolation.from_dict(v) if isinstance(v, dict) else v
            for v in data.get("violations", [])
        ]

        return cls(
            url=data.get("url", ""),
            final_url=data.get("final_url", ""),
            title=data.get("title", ""),
            status_code=data.get("status_code", 200),
            error=data.get("error", ""),
            violations=violations,
            screenshot_path=data.get("evidence", {}).get("screenshot", ""),
            dom_snapshot_path=data.get("evidence", {}).get("dom_snapshot", ""),
            har_path=data.get("evidence", {}).get("har", ""),
            trace_path=data.get("evidence", {}).get("trace", ""),
            tested_at=datetime.fromisoformat(data["tested_at"]) if data.get("tested_at") else datetime.now(),
            test_duration_ms=data.get("test_duration_ms", 0),
            load_time_ms=data.get("load_time_ms", 0),
            dom_size=data.get("dom_size", 0),
            opquast_score=data.get("opquast_score", 100.0),
        )


@dataclass
class AuditStatistics:
    """
    Comprehensive statistics for an Opquast audit run.
    """
    # Page statistics
    total_pages_discovered: int = 0
    total_pages_audited: int = 0
    total_pages_failed: int = 0
    total_pages_excluded: int = 0

    # Violation statistics
    total_violations: int = 0
    violations_by_severity: Dict[str, int] = field(default_factory=dict)
    violations_by_rule: Dict[str, int] = field(default_factory=dict)
    violations_by_page: Dict[str, int] = field(default_factory=dict)

    # Opquast statistics
    opquast_score: float = 0.0
    opquast_rules_tested: int = 0
    opquast_rules_passed: int = 0
    opquast_manual_checks: int = 0
    
    # Axe-core (WCAG) statistics
    axe_rules_tested: int = 0
    axe_violations_total: int = 0

    # Time statistics
    audit_duration_seconds: float = 0.0
    crawl_duration_seconds: float = 0.0
    analysis_duration_seconds: float = 0.0
    report_generation_seconds: float = 0.0

    # Coverage
    sitemap_coverage: float = 0.0
    crawl_coverage: float = 0.0
    depth_reached: int = 0

    def calculate_overall_score(self) -> float:
        return self.opquast_score

    def get_severity_distribution(self) -> Dict[str, float]:
        total = sum(self.violations_by_severity.values())
        if total == 0:
            return {}
        return {k: round(v * 100 / total, 1) for k, v in self.violations_by_severity.items()}

    def get_top_violations(self, limit: int = 10) -> List[tuple]:
        return sorted(
            self.violations_by_rule.items(),
            key=lambda x: x[1],
            reverse=True
        )[:limit]

    def get_worst_pages(self, limit: int = 10) -> List[tuple]:
        return sorted(
            self.violations_by_page.items(),
            key=lambda x: x[1],
            reverse=True
        )[:limit]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pages": {
                "discovered": self.total_pages_discovered,
                "audited": self.total_pages_audited,
                "failed": self.total_pages_failed,
                "excluded": self.total_pages_excluded,
            },
            "violations": {
                "total": self.total_violations,
                "by_severity": self.violations_by_severity,
                "by_rule": self.violations_by_rule,
                "by_page": self.violations_by_page,
                "severity_distribution_pct": self.get_severity_distribution(),
                "top_rules": self.get_top_violations(20),
                "worst_pages": self.get_worst_pages(20),
            },
            "opquast": {
                "score": round(self.opquast_score, 1),
                "rules_tested": self.opquast_rules_tested,
                "rules_passed": self.opquast_rules_passed,
                "manual_checks": self.opquast_manual_checks,
            },
            "axe": {
                "rules_tested": self.axe_rules_tested,
                "violations_total": self.axe_violations_total,
            } if self.axe_rules_tested > 0 else {},
            "timing": {
                "total_seconds": round(self.audit_duration_seconds, 1),
                "crawl_seconds": round(self.crawl_duration_seconds, 1),
                "analysis_seconds": round(self.analysis_duration_seconds, 1),
                "report_seconds": round(self.report_generation_seconds, 1),
            },
            "coverage": {
                "sitemap_coverage_pct": round(self.sitemap_coverage, 1),
                "crawl_coverage_pct": round(self.crawl_coverage, 1),
                "depth_reached": self.depth_reached,
            },
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


@dataclass
class AuditResult:
    """
    Complete result of an Opquast audit run.
    """
    # Configuration used
    config: AuditConfig = field(default_factory=AuditConfig)

    # Status
    status: AuditStatus = AuditStatus.PENDING
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    # Results
    page_results: List[PageAuditResult] = field(default_factory=list)
    site_level_violations: List["OpquastViolation"] = field(default_factory=list)
    statistics: AuditStatistics = field(default_factory=AuditStatistics)

    # Errors & Warnings
    errors: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    # Output files generated
    report_files: Dict[str, str] = field(default_factory=dict)  # format -> path

    def __post_init__(self):
        from auditcore.models.violation import OpquastViolation
        self.site_level_violations = [
            v if isinstance(v, OpquastViolation) else OpquastViolation.from_dict(v)
            for v in self.site_level_violations
        ]
        self.page_results = [
            p if isinstance(p, PageAuditResult) else PageAuditResult.from_dict(p)
            for p in self.page_results
        ]

    @property
    def duration_seconds(self) -> float:
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return (datetime.now() - self.started_at).total_seconds()

    @property
    def all_violations(self) -> List["OpquastViolation"]:
        """All violations (page + site-level)."""
        all_v = list(self.site_level_violations)
        for page in self.page_results:
            all_v.extend(page.violations)
        return all_v

    def get_violations_by_severity(self, severity: "ViolationSeverity") -> List["OpquastViolation"]:
        from auditcore.models.violation import ViolationSeverity
        return [v for v in self.all_violations if v.severity == severity]

    def get_unique_rules(self) -> Set[str]:
        return {v.rule_id for v in self.all_violations}

    def get_affected_pages(self) -> Set[str]:
        return {v.page_url for v in self.all_violations}

    def to_dict(self, include_violations: bool = True) -> Dict[str, Any]:
        result = {
            "config": self.config.to_dict(),
            "status": self.status.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": round(self.duration_seconds, 1),
            "statistics": self.statistics.to_dict(),
            "page_results": [p.to_dict(include_violations=False) for p in self.page_results],
            "errors": self.errors,
            "warnings": self.warnings,
            "report_files": self.report_files,
        }
        if include_violations:
            result["site_level_violations"] = [v.to_dict() for v in self.site_level_violations]
            result["page_results"] = [p.to_dict(include_violations=True) for p in self.page_results]
        return result

    def to_json(self, include_violations: bool = True) -> str:
        return json.dumps(self.to_dict(include_violations), ensure_ascii=False, indent=2)

    def save(self, path: str, include_violations: bool = True):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json(include_violations))

    @classmethod
    def load(cls, path: str) -> "AuditResult":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditResult":
        from auditcore.models.violation import OpquastViolation

        config = AuditConfig.from_dict(data.get("config", {}))
        stats = AuditStatistics()

        if "statistics" in data:
            stats_data = data["statistics"]
            stats = AuditStatistics(
                total_pages_discovered=stats_data.get("pages", {}).get("discovered", 0),
                total_pages_audited=stats_data.get("pages", {}).get("audited", 0),
                total_pages_failed=stats_data.get("pages", {}).get("failed", 0),
                total_pages_excluded=stats_data.get("pages", {}).get("excluded", 0),
                total_violations=stats_data.get("violations", {}).get("total", 0),
                violations_by_severity=stats_data.get("violations", {}).get("by_severity", {}),
                violations_by_rule=stats_data.get("violations", {}).get("by_rule", {}),
                violations_by_page=stats_data.get("violations", {}).get("by_page", {}),
                opquast_score=stats_data.get("opquast", {}).get("score", 0.0),
                opquast_rules_tested=stats_data.get("opquast", {}).get("rules_tested", 0),
                opquast_rules_passed=stats_data.get("opquast", {}).get("rules_passed", 0),
                opquast_manual_checks=stats_data.get("opquast", {}).get("manual_checks", 0),
                audit_duration_seconds=stats_data.get("timing", {}).get("total_seconds", 0.0),
                crawl_duration_seconds=stats_data.get("timing", {}).get("crawl_seconds", 0.0),
                analysis_duration_seconds=stats_data.get("timing", {}).get("analysis_seconds", 0.0),
                report_generation_seconds=stats_data.get("timing", {}).get("report_seconds", 0.0),
                sitemap_coverage=stats_data.get("coverage", {}).get("sitemap_coverage_pct", 0.0),
                crawl_coverage=stats_data.get("coverage", {}).get("crawl_coverage_pct", 0.0),
                depth_reached=stats_data.get("coverage", {}).get("depth_reached", 0),
            )

        site_violations = [
            OpquastViolation.from_dict(v) if isinstance(v, dict) else v
            for v in data.get("site_level_violations", [])
        ]

        page_results = [
            PageAuditResult.from_dict(p) for p in data.get("page_results", [])
        ]

        return cls(
            config=config,
            status=AuditStatus(data.get("status", "pending")),
            started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else datetime.now(),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            page_results=page_results,
            site_level_violations=site_violations,
            statistics=stats,
            errors=data.get("errors", []),
            warnings=data.get("warnings", []),
            report_files=data.get("report_files", {}),
        )