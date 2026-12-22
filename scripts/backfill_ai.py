#!/usr/bin/env python3
"""为已收录但缺少中文内容的文献找回摘要，并调用 AI 补写。"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
import urllib.parse
from pathlib import Path
from typing import Any

from daily_update import (
    atomic_write_json,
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


def abstract_from_doi(doi: str) -> tuple[str, str]:
    """按 DOI 依次查询三个来源，返回最长摘要及其来源。"""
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

    if rows:
        return max(rows, key=lambda item: len(item[0]))
    raise ValueError("；".join(errors) if errors else "三个来源均未提供摘要")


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
