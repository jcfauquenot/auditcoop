"""
URL Helpers
===========

Utilities for URL normalization and validation.
"""

import re
from urllib.parse import urldefrag, urljoin, urlparse
from typing import Set


# Extensions to ignore during crawling
IGNORE_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|docx?|xlsx?|pptx?|mp[34]|css|js|xml)$", re.I)


def normaliser(url: str) -> str:
    """Remove fragment from URL."""
    return urldefrag(url)[0]


def meme_site(url: str, host: str) -> bool:
    """Check if URL belongs to same site (same host, http/https, not a file)."""
    p = urlparse(url)
    return p.scheme in ("http", "https") and p.netloc == host and not IGNORE_EXT.search(p.path)


def extract_domain(url: str) -> str:
    """Extract domain from URL."""
    return urlparse(url).netloc


def is_valid_url(url: str) -> bool:
    """Check if URL is valid http/https."""
    p = urlparse(url)
    return p.scheme in ("http", "https") and bool(p.netloc)


def join_url(base: str, relative: str) -> str:
    """Join base URL with relative path."""
    return urljoin(base, relative)


def normalize_url_list(urls: list, base_host: str) -> Set[str]:
    """Normalize and filter URLs to same site."""
    normalized = set()
    for url in urls:
        norm = normaliser(url)
        if meme_site(norm, base_host):
            normalized.add(norm)
    return normalized