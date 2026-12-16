"""
Audit Controller - Orchestration
================================

Coordinates the complete Opquast + RGAA audit process.
"""

import time
from collections import deque
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

from auditcore.models.audit import AuditConfig, AuditResult, AuditStatus, PageAuditResult, AuditStatistics
from auditcore.models.violation import OpquastViolation, ViolationSeverity
from auditcore.services.browser import BrowserService, BrowserConfig, normaliser, meme_site
from auditcore.services.opquast_tester import OpquastRgaaTester
from auditcore.services.axe_tester import AxeTester


class AuditController:
    """
    Main controller for running Opquast + RGAA audits.

    Orchestrates:
    - Browser management
    - Site crawling (sitemap, robots.txt, link discovery)
    - Page-level Opquast + RGAA tests
    - Site-level Opquast tests
    - Statistics calculation
    """

    def __init__(self, config: AuditConfig):
        self.config = config
        self.browser_service: Optional[BrowserService] = None
        self.tester = OpquastRgaaTester()
        self.axe_tester = AxeTester(tags=config.axe_tags) if config.test_axe else None
        self.result = AuditResult(config=config)

    def run(self) -> AuditResult:
        """Execute the complete audit."""
        self.result.status = AuditStatus.RUNNING
        self.result.started_at = __import__("datetime").datetime.now()

        start_time = time.time()
        crawl_start = time.time()

        try:
            with BrowserService(BrowserConfig(
                viewport_width=self.config.viewport_width,
                viewport_height=self.config.viewport_height,
                user_agent=self.config.user_agent,
                wait_for_load=self.config.wait_for_load,
                page_timeout=self.config.page_timeout,
                javascript_enabled=self.config.javascript_enabled,
            )) as browser:
                self.browser_service = browser
                self._crawl_and_audit()

            crawl_end = time.time()
            analysis_start = time.time()

            self._calculate_statistics()
            self.result.completed_at = __import__("datetime").datetime.now()
            self.result.status = AuditStatus.COMPLETED

            analysis_end = time.time()
            report_start = time.time()

            # Report generation will be handled by views

            report_end = time.time()

            # Timing
            self.result.statistics.crawl_duration_seconds = round(crawl_end - crawl_start, 1)
            self.result.statistics.analysis_duration_seconds = round(analysis_end - analysis_start, 1)
            self.result.statistics.report_generation_seconds = round(report_end - report_start, 1)
            self.result.statistics.audit_duration_seconds = round(time.time() - start_time, 1)

        except Exception as e:
            self.result.status = AuditStatus.FAILED
            self.result.errors.append({
                "type": type(e).__name__,
                "message": str(e),
            })
            self.result.completed_at = __import__("datetime").datetime.now()

        return self.result

    def _crawl_and_audit(self):
        """Crawl site and audit each page."""
        host = urlparse(self.config.start_url).netloc
        base = f"{urlparse(self.config.start_url).scheme}://{host}"

        # robots.txt
        robots, robots_ok = self.browser_service.fetch_robots_txt(base)

        # Sitemap URLs
        sitemap_urls = self.browser_service.fetch_sitemap_urls(base, robots)
        sitemap_ok = len(sitemap_urls) > 0

        # Initialize crawl queue
        queue = deque([normaliser(self.config.start_url)])
        origine = {}
        for u in sitemap_urls:
            origine.setdefault(u, "sitemap")
        queue.extend(sitemap_urls)

        known = set(queue)
        finalized = set()
        page_titles: Dict[str, List[str]] = {}
        first_page_headers = {}
        pages_audited = 0

        # Add additional URLs from config
        for url in self.config.additional_urls:
            norm = normaliser(url)
            if norm not in known and meme_site(norm, host):
                known.add(norm)
                queue.append(norm)

        while queue and pages_audited < self.config.max_pages:
            url = queue.popleft()

            if not meme_site(url, host):
                continue
            if self.config.respect_robots_txt and not robots.can_fetch("*", url):
                continue

            page = self.browser_service.new_page()
            page_start = time.time()

            try:
                response = self.browser_service.goto(page, url)
                final_url = normaliser(page.url)

                if not response or not response.ok:
                    status = response.status if response else "?"
                    self.result.errors.append({"url": url, "error": f"HTTP {status}"})
                    src = origine.get(url, "")
                    if src:
                        self._add_site_violation(_make_broken_link_violation(src if src != "sitemap" else url, url, status))
                    continue

                if "html" not in response.headers.get("content-type", "") or final_url in finalized \
                        or urlparse(final_url).netloc != host:
                    continue

                finalized.add(final_url)
                if not first_page_headers:
                    first_page_headers = dict(response.headers)

                self.browser_service.wait_for_timeout(page, 1000)

                # Discover links for crawling
                links = self.browser_service.extract_links(page, final_url)
                for link in links:
                    norm = normaliser(link)
                    if norm not in known and meme_site(norm, host):
                        known.add(norm)
                        origine[norm] = final_url
                        queue.append(norm)

                print(f"[{pages_audited + 1}/{self.config.max_pages}] {final_url}")

                # Get page title safely (can be None if page not loaded properly)
                page_title = (page.title() or "").strip()

                # Run page-level Opquast tests
                is_https = final_url.startswith("https")
                violations = self.tester.test_page(page, final_url, page_title, is_https)

                # Run axe-core WCAG tests (if enabled)
                if self.axe_tester:
                    axe_violations = self.axe_tester.test_page(page)
                    # Set page_title on axe violations
                    for v in axe_violations:
                        v.page_title = page_title
                    violations.extend(axe_violations)

                # Create page result
                page_result = PageAuditResult(
                    url=url,
                    final_url=final_url,
                    title=page_title,
                    status_code=response.status,
                    violations=violations,
                    tested_at=__import__("datetime").datetime.now(),
                    test_duration_ms=int((time.time() - page_start) * 1000),
                    load_time_ms=int((time.time() - page_start) * 1000),  # Approximate
                )
                page_result.calculate_score()

                # Track titles for duplicate detection
                page_titles.setdefault(page_title, []).append(final_url)

                self.result.page_results.append(page_result)
                pages_audited += 1

            except Exception as e:
                import traceback
                self.result.errors.append({"url": url, "error": traceback.format_exc()})
            finally:
                page.close()

        # Site-level checks (run once after all pages)
        if self.config.include_site_level_checks and pages_audited > 0:
            site_violations = self.tester.test_site(
                self.browser_service,
                self.config.start_url,
                host,
                first_page_headers,
                robots_ok,
                sitemap_ok,
            )
            self.result.site_level_violations.extend(site_violations)

        # Duplicate titles
        dup_violations = self.tester.check_duplicate_titles(page_titles, self.config.start_url)
        self.result.site_level_violations.extend(dup_violations)

        # Statistics
        self.result.statistics.total_pages_discovered = len(known)
        self.result.statistics.total_pages_audited = pages_audited
        self.result.statistics.total_pages_failed = len(self.result.errors)
        self.result.statistics.sitemap_coverage = (
            round(len([u for u in sitemap_urls if u in finalized]) * 100 / len(sitemap_urls), 1)
            if sitemap_urls else 0
        )
        self.result.statistics.crawl_coverage = (
            round(len(finalized) * 100 / len(known), 1) if known else 0
        )
        self.result.statistics.depth_reached = self.config.max_depth

    def _add_site_violation(self, violation: OpquastViolation):
        """Add a site-level violation."""
        self.result.site_level_violations.append(violation)

    def _calculate_statistics(self):
        """Calculate audit statistics from results."""
        stats = self.result.statistics
        all_violations = self.result.all_violations

        stats.total_violations = len(all_violations)

        # By severity
        for v in all_violations:
            stats.violations_by_severity[v.severity.value] = stats.violations_by_severity.get(v.severity.value, 0) + 1
            stats.violations_by_rule[v.rule_id] = stats.violations_by_rule.get(v.rule_id, 0) + 1
            stats.violations_by_page[v.page_url] = stats.violations_by_page.get(v.page_url, 0) + 1

        # Opquast score (average of page scores + site penalties)
        if self.result.page_results:
            page_scores = [p.opquast_score for p in self.result.page_results]
            stats.opquast_score = round(sum(page_scores) / len(page_scores), 1)
        else:
            stats.opquast_score = 100.0

        # Apply site-level penalties
        site_penalty = sum(10 for v in self.result.site_level_violations if v.severity in (ViolationSeverity.CRITICAL, ViolationSeverity.SERIOUS))
        site_penalty += sum(5 for v in self.result.site_level_violations if v.severity == ViolationSeverity.MODERATE)
        site_penalty += sum(1 for v in self.result.site_level_violations if v.severity == ViolationSeverity.MINOR)
        site_penalty += sum(2 for v in self.result.site_level_violations if v.severity == ViolationSeverity.TO_VERIFY)
        stats.opquast_score = max(0, stats.opquast_score - site_penalty)

        # Count rules tested
        stats.opquast_rules_tested = len(stats.violations_by_rule)
        stats.opquast_rules_passed = stats.opquast_rules_tested  # Approximation
        stats.opquast_manual_checks = len([v for v in all_violations if v.is_manual_check])
        
        # Axe-core statistics
        axe_violations = [v for v in all_violations if v.rule_id.startswith("axe-")]
        stats.axe_rules_tested = len(set(v.rule_id for v in axe_violations))
        stats.axe_violations_total = len(axe_violations)


def _make_broken_link_violation(source: str, target: str, status) -> OpquastViolation:
    from auditcore.models.violation import OpquastViolation, ViolationSeverity, ViolationContext, ViolationReferences
    return OpquastViolation(
        rule_id="opq-lien-casse",
        title="Lien Interne Cassé",
        description=f"Lien interne en erreur (HTTP {status}) : {target}",
        severity=ViolationSeverity.MODERATE,
        page_url=source,
        page_title="",
        context=ViolationContext(page_url=source),
        references=ViolationReferences(opquast_rules=["147"]),
    )