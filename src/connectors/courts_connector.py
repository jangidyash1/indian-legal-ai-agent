"""
Legal Public Court Connector for Supreme Court of India & High Courts.
Uses official public endpoints and open-data mirrors, with robots.txt checks and
rate-limited caching. Users are responsible for complying with each portal's terms of
use. Judgment text is reproduced in reliance on Section 52(1)(q)(iv) of the Copyright
Act, 1957; editorial content of law reports is not used.
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Dict, Optional
import urllib.request
import urllib.robotparser
from urllib.parse import urlparse


# Registry of official Indian Court & Open Data endpoints
COURT_REGISTRY: Dict[str, Dict[str, str]] = {
    "SCI": {
        "name": "Supreme Court of India",
        "portal": "https://www.sci.gov.in",
        "open_data_bucket": "https://indian-supreme-court-judgments.s3.amazonaws.com",
        "access_mode": "AWS_OPEN_DATA_AND_PUBLIC_PORTAL",
    },
    "ECOURTS_HC": {
        "name": "High Courts of India (eCourts National Grid - 25 High Courts)",
        "portal": "https://hcservices.ecourts.gov.in/hcservices/",
        "api_gateway": "https://apisetu.gov.in",
        "access_mode": "OFFICIAL_API_OR_USER_QUERY",
    },
    "INDIA_CODE": {
        "name": "India Code (Central & State Statutes)",
        "portal": "https://www.indiacode.nic.in",
        "access_mode": "PUBLIC_STATUTE_REPOSITORY",
    },
}


class PoliteCourtClient:
    """
    Cache-first, rate-limited HTTP client that respects robots.txt and avoids
    redundant load on Indian court servers.
    """

    def __init__(self, cache_dir: str = ".legal_agent/court_cache", min_delay_sec: float = 2.5):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_delay_sec = min_delay_sec
        self._last_request_ts = 0.0
        self._robots: Dict[str, Optional[urllib.robotparser.RobotFileParser]] = {}
        self.user_agent = (
            "IndianLegalAIAgent/0.1 (Open-Source Legal Research; "
            "+https://github.com/jangidyash1/indian-legal-ai-agent)"
        )

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        return self.cache_dir / f"{digest}.json"

    def is_allowed_by_robots(self, url: str) -> bool:
        """Checks the site's robots.txt; if it cannot be read, errs on the side of not fetching."""
        parts = urlparse(url)
        root = f"{parts.scheme}://{parts.netloc}"
        if root not in self._robots:
            parser = urllib.robotparser.RobotFileParser()
            parser.set_url(root + "/robots.txt")
            try:
                parser.read()
            except Exception:
                parser = None
            self._robots[root] = parser
        parser = self._robots[root]
        return bool(parser) and parser.can_fetch(self.user_agent, url)

    def fetch_public_url(self, url: str) -> Dict[str, str]:
        """Fetches a public non-CAPTCHA URL with robots.txt check, local caching and polite throttling."""
        cached = self._cache_path(url)
        if cached.exists():
            return json.loads(cached.read_text(encoding="utf-8"))

        if not self.is_allowed_by_robots(url):
            return {"url": url, "status": "BLOCKED_BY_ROBOTS_TXT", "content": ""}

        elapsed = time.time() - self._last_request_ts
        if elapsed < self.min_delay_sec:
            time.sleep(self.min_delay_sec - elapsed)

        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="replace")

        self._last_request_ts = time.time()
        payload = {"url": url, "status": "FETCHED", "content": body}
        cached.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return payload

    @staticmethod
    def list_supported_forums() -> Dict[str, Dict[str, str]]:
        return COURT_REGISTRY
