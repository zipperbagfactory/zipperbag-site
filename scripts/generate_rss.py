#!/usr/bin/env python3
"""Generate rss.xml (RSS 2.0) for apparel-zipperbag.html and every journal-*.html page.

pubDate order: JSON-LD datePublished -> pubDate already in an existing rss.xml -> today (Asia/Seoul).
Running this script never touches sitemap.xml, and scripts/generate_sitemap.py only writes
sitemap.xml, so the two files do not overwrite each other.
"""
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
import glob
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.zipperbag.net"
KST = timezone(timedelta(hours=9))
OUT = ROOT / "rss.xml"

TITLE_SUFFIX = " | 청년지퍼백공장"


def rfc822(day: str, hour: int = 9) -> str:
    """2026-12-14 -> 'Mon, 14 Dec 2026 09:00:00 +0900'."""
    dt = datetime.strptime(day, "%Y-%m-%d").replace(hour=hour, tzinfo=KST)
    return dt.strftime("%a, %d %b %Y %H:%M:%S %z")


def previous_pubdates() -> dict:
    """Keep the dates already published in rss.xml so re-runs stay stable."""
    if not OUT.exists():
        return {}
    try:
        root = ET.parse(OUT).getroot()
    except ET.ParseError:
        return {}
    dates = {}
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if link and pub:
            dates[link] = pub
    return dates


def page_date(html: str) -> str | None:
    m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
    return m.group(1) if m else None


def page_title(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    title = unescape(re.sub(r"\s+", " ", m.group(1)).strip()) if m else ""
    return title.replace(TITLE_SUFFIX, "").strip()


def page_desc(html: str) -> str:
    m = re.search(r'<meta name="description" content="([^"]*)"', html)
    if not m:
        m = re.search(r'<meta property="og:description" content="([^"]*)"', html)
    return unescape(m.group(1)).strip() if m else ""


def main() -> None:
    today = datetime.now(KST).strftime("%Y-%m-%d")
    old = previous_pubdates()
    items = []
    files = ["apparel-zipperbag.html", "size-calculator.html", "artwork-guide.html", "faq.html", "process.html"] + sorted(
        Path(p).name for p in glob.glob(str(ROOT / "journal-*.html"))
    )
    for name in files:
        path = ROOT / name
        if not path.exists():
            continue
        html = path.read_text(encoding="utf-8")
        link = f"{BASE}/{name}"
        day = page_date(html)
        pub = rfc822(day) if day else old.get(link, rfc822(today))
        sort_key = datetime.strptime(pub[5:16], "%d %b %Y").strftime("%Y-%m-%d")
        items.append({
            "title": page_title(html),
            "link": link,
            "guid": link,
            "pubDate": pub,
            "description": page_desc(html),
            "sort": sort_key,
        })
    items.sort(key=lambda i: (i["sort"], i["link"]), reverse=True)

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "청년지퍼백공장 제작저널"
    ET.SubElement(channel, "link").text = f"{BASE}/journal.html"
    ET.SubElement(channel, "description").text = (
        "의류 쇼핑몰·브랜드와 산업·의료 현장을 위한 PE 인쇄 지퍼백 제작 기준과 현장 포장 사례."
    )
    ET.SubElement(channel, "language").text = "ko"
    ET.SubElement(channel, "lastBuildDate").text = items[0]["pubDate"] if items else rfc822(today)
    for data in items:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = data["title"]
        ET.SubElement(item, "link").text = data["link"]
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = data["guid"]
        ET.SubElement(item, "pubDate").text = data["pubDate"]
        ET.SubElement(item, "description").text = data["description"]

    ET.indent(channel, space="  ")
    OUT.write_bytes(
        b'<?xml version="1.0" encoding="UTF-8"?>\n'
        + ET.tostring(rss, encoding="utf-8", xml_declaration=False)
    )
    print(f"Generated rss.xml with {len(items)} items")


if __name__ == "__main__":
    main()
