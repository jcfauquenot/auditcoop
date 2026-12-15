"""
Browser Service - Playwright Wrapper
====================================

Manages Playwright browser lifecycle and page operations.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List, Set
from urllib.parse import urlparse, urljoin, urldefrag
from xml.etree import ElementTree
from urllib.robotparser import RobotFileParser

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright, Error, Response


@dataclass
class BrowserConfig:
    """Configuration for browser service."""
    viewport_width: int = 1280
    viewport_height: int = 800
    user_agent: str = "auditcoop/1.0 (+https://github.com/jcfauquenot/auditcoop)"
    wait_for_load: str = "networkidle"
    page_timeout: int = 30000
    javascript_enabled: bool = True
    headless: bool = True


class BrowserService:
    """
    Service for managing Playwright browser operations.

    Handles browser launch, context creation, page navigation,
    and resource tracking.
    """

    def __init__(self, config: Optional[BrowserConfig] = None):
        self.config = config or BrowserConfig()
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    def __enter__(self) -> "BrowserService":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()

    def start(self):
        """Launch browser and create context."""
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.config.headless)
        self._context = self._browser.new_context(
            viewport={"width": self.config.viewport_width, "height": self.config.viewport_height},
            user_agent=self.config.user_agent,
            java_script_enabled=self.config.javascript_enabled,
        )
        return self

    def stop(self):
        """Close browser and stop playwright."""
        if self._context:
            self._context.close()
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()

    @property
    def context(self) -> BrowserContext:
        if not self._context:
            raise RuntimeError("Browser not started. Call start() or use as context manager.")
        return self._context

    def new_page(self) -> Page:
        """Create a new page with request tracking."""
        page = self.context.new_page()
        page.set_default_timeout(self.config.page_timeout)
        return page

    def goto(self, page: Page, url: str, wait_until: Optional[str] = None) -> Optional[Response]:
        """Navigate to URL with configured wait strategy."""
        return page.goto(url, wait_until=wait_until or self.config.wait_for_load, timeout=self.config.page_timeout)

    def evaluate(self, page: Page, script: str) -> Any:
        """Evaluate JavaScript in page context."""
        return page.evaluate(script)

    def eval_on_selector_all(self, page: Page, selector: str, script: str) -> Any:
        """Evaluate script on all matching elements."""
        return page.eval_on_selector_all(selector, script)

    def wait_for_timeout(self, page: Page, ms: int):
        """Wait for specified milliseconds."""
        page.wait_for_timeout(ms)

    def get_response_headers(self, response: Optional[Response]) -> Dict[str, str]:
        """Extract headers from response."""
        if not response:
            return {}
        return dict(response.headers)

    # ──────────────────────────────────────────────────────────────────────────
    # CRAWL UTILITIES
    # ──────────────────────────────────────────────────────────────────────────

    def fetch_robots_txt(self, base_url: str) -> tuple[RobotFileParser, bool]:
        """Fetch and parse robots.txt."""
        robots = RobotFileParser()
        robots_ok = False
        try:
            r = self.context.request.get(base_url + "/robots.txt", timeout=15000)
            robots_ok = r.ok
            robots.parse(r.text().splitlines() if r.ok else [])
        except Error:
            robots.parse([])
        return robots, robots_ok

    def fetch_sitemap_urls(self, base_url: str, robots: RobotFileParser) -> List[str]:
        """Discover URLs from sitemap(s)."""
        sitemaps = robots.site_maps() or [base_url + "/sitemap.xml"]
        urls = []
        for s in sitemaps:
            urls.extend(self._parse_sitemap(s))
        return urls

    def _parse_sitemap(self, url: str, visited: Optional[Set[str]] = None, limit: int = 500) -> List[str]:
        """Recursively parse sitemap or sitemap index."""
        visited = visited or set()
        if url in visited or len(visited) >= 20:
            return []
        visited.add(url)
        try:
            r = self.context.request.get(url, timeout=15000)
            if not r.ok:
                return []
            root = ElementTree.fromstring(r.body())
        except (Error, ElementTree.ParseError):
            return []

        locs = [e.text.strip() for e in root.iter() if e.tag.endswith("loc") and e.text]

        if root.tag.endswith("sitemapindex"):
            pages = []
            for u in locs:
                pages.extend(self._parse_sitemap(u, visited, limit))
                if len(pages) >= limit:
                    break
            return pages[:limit]

        return locs[:limit]

    def extract_links(self, page: Page, base_url: str) -> List[str]:
        """Extract all links from page."""
        try:
            hrefs = page.eval_on_selector_all("a[href]", "els => els.map(a => a.getAttribute('href'))")
            return [urljoin(base_url, urldefrag(h)[0]) for h in hrefs if h]
        except Error:
            return []

    def check_url_accessible(self, url: str) -> tuple[bool, int]:
        """Check if URL returns success status."""
        try:
            r = self.context.request.get(url, timeout=15000)
            return r.ok, r.status
        except Error:
            return False, 0


def normaliser(url: str) -> str:
    """Remove fragment from URL."""
    return urldefrag(url)[0]


def meme_site(url: str, host: str) -> bool:
    """Check if URL belongs to same site."""
    IGNORE_EXT = __import__("re").compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|docx?|xlsx?|pptx?|mp[34]|css|js|xml)$", __import__("re").I)
    p = urlparse(url)
    return p.scheme in ("http", "https") and p.netloc == host and not IGNORE_EXT.search(p.path)