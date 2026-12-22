#!/usr/bin/env python3
"""为已收录但缺少中文内容的文献找回摘要，并调用 AI 补写。"""
from __future__ import annotations

import argparse
import datetime as dt
from html.parser import HTMLParser
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from daily_update import (
    USER_AGENT,
    atomic_write_json,
    clean_markup,
    enrich_with_ai,
    normalize_crossref,
    normalize_doi,
    normalize_europepmc,
    normalize_openalex,
    request_json,
)
from literature_rules import FACETS

ROOT = Path(__file__).resolve().parents[1]


def needs_backfill(paper: dict[str, Any]) -> bool:
    return not str(paper.get("titleZh", "")).strip() and str(paper.get("summaryBasis", "")).startswith("自动")


class AbstractHTMLParser(HTMLParser):
    """只提取出版社页面公开摘要，不读取正文或付费内容。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metadata: list[str] = []
        self.sections: list[str] = []
        self._section_depth = 0
        self._section_parts: list[str] = []
        self._section_requires_heading = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() == "meta":
            field = (attributes.get("name") or attributes.get("property") or "").lower()
            if field in {"citation_abstract", "dc.description", "description", "og:description"}:
                self.metadata.append(attributes.get("content", ""))
        if self._section_depth:
            self._section_depth += 1
            return
        classes = set(attributes.get("class", "").split())
        is_abstract = attributes.get("id") == "Abs1-content"
        is_generic_section = "c-article-section__content" in classes
        if is_abstract or is_generic_section:
            self._section_depth = 1
            self._section_parts = []
            self._section_requires_heading = is_generic_section and not is_abstract

    def handle_endtag(self, _tag: str) -> None:
        if not self._section_depth:
            return
        self._section_depth -= 1
        if not self._section_depth:
            section = " ".join(self._section_parts)
            if not self._section_requires_heading or clean_markup(section).lower().startswith("abstract"):
                self.sections.append(section)
            self._section_parts = []

    def handle_data(self, data: str) -> None:
        if self._section_depth:
            self._section_parts.append(data)


def request_text(url: str, *, timeout: int = 50, retries: int = 2) -> str:
    request_headers = {"Accept": "text/html,application/xhtml+xml", "User-Agent": USER_AGENT}
    for attempt in range(retries):
        request = urllib.request.Request(url, headers=request_headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read(4_000_000).decode(charset, errors="replace")
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or exc.code >= 500
            if not retryable or attempt == retries - 1:
                raise RuntimeError(f"出版社页面 HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == retries - 1:
                raise RuntimeError(str(exc)) from exc
        time.sleep(2 ** attempt)
    raise RuntimeError("出版社页面请求失败")


def abstract_from_publisher(doi: str) -> str:
    html = request_text(f"https://doi.org/{urllib.parse.quote(doi, safe='/')}")
    parser = AbstractHTMLParser()
    parser.feed(html)
    candidates = [clean_markup(value) for value in [*parser.metadata, *parser.sections]]
    candidates = [value for value in candidates if len(value) >= 120]
    if not candidates:
        raise ValueError("出版社公开页面未提供摘要")
    return max(candidates, key=len)


def abstract_from_doi(doi: str) -> tuple[str, str]:
    """按 DOI 查询文献数据库，必要时回退到出版社公开摘要。"""
    normalized = normalize_doi(doi)
    if not normalized:
        raise ValueError("DOI 无效")
    encoded = urllib.parse.quote(normalized, safe="")
    rows: list[tuple[str, str]] = []
    errors: list[str] = []

    try:
        headers = {}
        if os.environ.get("OPENALEX_API_KEY"):
            headers["Authorization"] = f"Bearer {os.environ['OPENALEX_API_KEY']}"
        data = request_json(
            f"https://api.openalex.org/works/https://doi.org/{encoded}",
            headers=headers,
            retries=2,
        )
        row = normalize_openalex(data)
        if row and normalize_doi(row["doi"]) == normalized and row.get("abstract"):
            rows.append((row["abstract"], "OpenAlex"))
    except Exception as exc:
        errors.append(f"OpenAlex: {str(exc)[:160]}")

    try:
        data = request_json(f"https://api.crossref.org/works/{encoded}", retries=2)
        row = normalize_crossref(data.get("message", {}))
        if row and normalize_doi(row["doi"]) == normalized and row.get("abstract"):
            rows.append((row["abstract"], "Crossref"))
    except Exception as exc:
        errors.append(f"Crossref: {str(exc)[:160]}")

    if not rows:
        try:
            data = request_json(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                params={"query": f'DOI:"{normalized}"', "format": "json", "resultType": "core", "pageSize": 1},
                retries=2,
            )
            works = data.get("resultList", {}).get("result", [])
            row = normalize_europepmc(works[0]) if works else None
            if row and normalize_doi(row["doi"]) == normalized and row.get("abstract"):
                rows.append((row["abstract"], "Europe PMC"))
        except Exception as exc:
            errors.append(f"Europe PMC: {str(exc)[:160]}")

    if not rows:
        try:
            publisher_abstract = abstract_from_publisher(normalized)
            if publisher_abstract:
                rows.append((publisher_abstract, "出版社页面"))
        except Exception as exc:
            errors.append(f"出版社页面: {str(exc)[:160]}")

    if rows:
        return max(rows, key=lambda item: len(item[0]))
    raise ValueError("；".join(errors) if errors else "四个来源均未提供摘要")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="最多补写多少篇；0 表示全部")
    args = parser.parse_args()

    papers_path = ROOT / "public" / "data" / "papers.json"
    status_path = ROOT / "public" / "data" / "update-status.json"
    config = json.loads((ROOT / "scripts" / "topics.json").read_text(encoding="utf-8"))
    papers = json.loads(papers_path.read_text(encoding="utf-8"))
    selected = [paper for paper in papers if needs_backfill(paper)]
    if args.limit > 0:
        selected = selected[:args.limit]

    stats: dict[str, Any] = {
        "lastRun": dt.datetime.now(dt.timezone.utc).isoformat(),
        "selected": len(selected),
        "generated": 0,
        "missingAbstract": [],
        "failed": [],
    }
    for index, paper in enumerate(selected, 1):
        doi = normalize_doi(paper.get("doi", ""))
        print(f"[{index}/{len(selected)}] {doi} {paper.get('title', '')}", flush=True)
        try:
            abstract, source = abstract_from_doi(doi)
        except Exception as exc:
            stats["missingAbstract"].append({"doi": doi, "reason": str(exc)[:300]})
            print("  无可用摘要，保留原条目", flush=True)
            continue
        try:
            result = enrich_with_ai(paper, abstract, config["taxonomy"])
            paper["titleZh"] = result["titleZh"]
            paper["summary"] = result["summary"]
            paper["summaryBasis"] = f"Kimi 归纳自题名与{source}原摘要 · 非完整译文 · 待人工审校"
            for facet in FACETS:
                allowed = set(config["taxonomy"][facet])
                paper[facet] = sorted(set(paper.get(facet, [])) | {
                    value for value in result.get(facet, []) if value in allowed
                })
            if result.get("classificationReason"):
                paper["classificationReason"] = result["classificationReason"]
            stats["generated"] += 1
            atomic_write_json(papers_path, papers)
            print(f"  已补写：{result['titleZh']}", flush=True)
        except Exception as exc:
            stats["failed"].append({"doi": doi, "error": str(exc)[:300]})
            print(f"  生成失败：{str(exc)[:240]}", flush=True)
        time.sleep(0.25)

    status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.exists() else {}
    status["backfill"] = stats
    atomic_write_json(status_path, status)
    print(json.dumps(stats, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
