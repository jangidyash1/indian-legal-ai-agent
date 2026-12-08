"""
Indian Regulatory & Gazette Change Monitor.
Scans public RSS/Atom feeds or cached regulatory bulletins (RBI, SEBI, IBBI, eGazette)
and alerts practitioners only when notifications match their practice keywords.
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import List
import urllib.request


DEFAULT_FEEDS = {
    "RBI_PRESS": "https://www.rbi.org.in/pressreleases_rss.xml",
    "SEBI_UPDATES": "https://www.sebi.gov.in/sebirss.xml",
}


@dataclass
class RegulatoryAlert:
    source: str
    title: str
    link: str
    published: str
    matched_keywords: List[str]


def scan_feed_for_keywords(
    feed_name: str,
    feed_url: str,
    keywords: List[str],
) -> List[RegulatoryAlert]:
    """Fetches a public regulatory RSS feed and filters items matching lawyer keywords."""
    req = urllib.request.Request(
        feed_url,
        headers={"User-Agent": "IndianLegalAIAgent/0.1 (RegulatoryMonitor)"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    alerts: List[RegulatoryAlert] = []
    lowered_kw = [k.lower() for k in keywords]

    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        desc = (item.findtext("description") or "").strip()

        haystack = f"{title} {desc}".lower()
        hits = [kw for kw in lowered_kw if kw in haystack]
        if hits:
            alerts.append(
                RegulatoryAlert(
                    source=feed_name,
                    title=title,
                    link=link,
                    published=pub_date,
                    matched_keywords=hits,
                )
            )
    return alerts
