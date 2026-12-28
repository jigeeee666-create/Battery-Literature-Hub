#!/usr/bin/env python3
"""每日检索 Europe PMC、OpenAlex、Crossref，并原子写回网站 JSON。"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from literature_rules import FACETS, classify_metadata, has_target_scope, relevance_score, topic_title_match

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "BATT-Literature-Atlas/1.0 (daily research metadata update)"
SOURCE_NAMES = ("OpenAlex", "Europe PMC", "Crossref")


def clean_markup(value: str = "") -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def normalize_doi(value: str = "") -> str:
    doi = urllib.parse.unquote(value or "").strip()
    doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.I)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.I).lower().rstrip(" .;,")
    return doi if re.match(r"^10\.\d{4,9}/\S+$", doi, flags=re.I) else ""


def title_key(value: str = "") -> str:
    normalized = re.sub(r"[‐‑‒–—−]", "-", value.lower())
    return "".join(character for character in normalized if character.isalnum())


def abstract_from_index(index: dict[str, list[int]] | None) -> str:
    if not index:
        return ""
    positions = [(place, word) for word, places in index.items() for place in places]
    return " ".join(word for _, word in sorted(positions))


def date_from_parts(parts: list[list[int]] | None) -> str:
    if not parts or not parts[0] or not parts[0][0]:
        return ""
    values = parts[0]
    return f"{values[0]:04d}-{values[1] if len(values) > 1 else 1:02d}-{values[2] if len(values) > 2 else 1:02d}"


def base_candidate(doi: str, title: str, source: str) -> dict[str, Any]:
    return {
        "id": f"{source.lower().replace(' ', '-')}-{doi}",
        "doi": doi,
        "title": clean_markup(title),
        "authors": [],
        "journal": "",
        "date": "",
        "cites": 0,
        "url": f"https://doi.org/{doi}",
        "pdf": "",
        "source": source,
        "sourceId": "",
        "type": "article",
        "abstract": "",
        "hintSystems": [],
        "hintComponents": [],
        "topics": [],
    }


def normalize_openalex(work: dict[str, Any]) -> dict[str, Any] | None:
    doi = normalize_doi(work.get("doi", ""))
    title = work.get("title") or work.get("display_name") or ""
    if not doi or not title:
        return None
    row = base_candidate(doi, title, "OpenAlex")
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    row.update({
        "id": (work.get("id") or row["id"]).rsplit("/", 1)[-1],
        "authors": [(item.get("author") or {}).get("display_name", "") for item in work.get("authorships", [])],
        "journal": source.get("display_name") or "",
        "date": work.get("publication_date") or "",
        "cites": work.get("cited_by_count") or 0,
        "url": location.get("landing_page_url") or row["url"],
        "pdf": (work.get("best_oa_location") or {}).get("pdf_url") or "",
        "sourceId": work.get("id") or "",
        "type": work.get("type") or "article",
        "abstract": abstract_from_index(work.get("abstract_inverted_index")),
    })
    row["authors"] = [name for name in row["authors"] if name]
    return row


def normalize_crossref(work: dict[str, Any]) -> dict[str, Any] | None:
    doi = normalize_doi(work.get("DOI", ""))
    title = (work.get("title") or [""])[0]
    if not doi or not title:
        return None
    row = base_candidate(doi, title, "Crossref")
    authors = []
    for author in work.get("author", []):
        name = author.get("name") or f"{author.get('given', '')} {author.get('family', '')}".strip()
        if name:
            authors.append(name)
    pdf = next((link.get("URL", "") for link in work.get("link", []) if link.get("content-type") == "application/pdf"), "")
    row.update({
        "authors": authors,
        "journal": (work.get("container-title") or [""])[0],
        "date": date_from_parts((work.get("published") or work.get("issued") or {}).get("date-parts")),
        "cites": work.get("is-referenced-by-count") or 0,
        "url": work.get("URL") or row["url"],
        "pdf": pdf,
        "sourceId": work.get("URL") or "",
        "type": "review" if "review" in (work.get("type") or "").lower() else "article",
        "abstract": clean_markup(work.get("abstract", "")),
    })
    return row


def normalize_europepmc(work: dict[str, Any]) -> dict[str, Any] | None:
    doi = normalize_doi(work.get("doi", ""))
    title = work.get("title") or ""
    if not doi or not title:
        return None
    row = base_candidate(doi, title, "Europe PMC")
    author_list = (work.get("authorList") or {}).get("author") or []
    authors = [author.get("fullName") or author.get("lastName") or "" for author in author_list]
    if not authors and work.get("authorString"):
        authors = [name.strip() for name in work["authorString"].split(",") if name.strip()]
    journal_info = work.get("journalInfo") or {}
    journal = (journal_info.get("journal") or {}).get("title") or ""
    pub_types = (work.get("pubTypeList") or {}).get("pubType") or []
    full_text_urls = (work.get("fullTextUrlList") or {}).get("fullTextUrl") or []
    pdf = next((item.get("url", "") for item in full_text_urls if item.get("documentStyle") == "pdf"), "")
    row.update({
        "id": f"europepmc-{work.get('source', '')}-{work.get('id', doi)}",
        "authors": [name for name in authors if name],
        "journal": journal,
        "date": work.get("firstPublicationDate") or journal_info.get("printPublicationDate") or (f"{work['pubYear']}-01-01" if work.get("pubYear") else ""),
        "cites": int(work.get("citedByCount") or 0),
        "pdf": pdf,
        "sourceId": f"https://europepmc.org/article/{work.get('source', '')}/{work.get('id', '')}",
        "type": "review" if any("review" in str(item).lower() for item in pub_types) else "article",
        "abstract": clean_markup(work.get("abstractText", "")),
    })
    return row


def request_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
    timeout: int = 50,
    retries: int = 3,
) -> dict[str, Any]:
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    request_headers = {"Accept": "application/json", "User-Agent": USER_AGENT, **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    for attempt in range(retries):
        request = urllib.request.Request(url, data=data, headers=request_headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            body = exc.read(500).decode("utf-8", errors="replace")
            retryable = exc.code == 429 or exc.code >= 500
            if not retryable or attempt == retries - 1:
                raise RuntimeError(f"HTTP {exc.code}: {body[:240]}") from exc
            retry_after = exc.headers.get("Retry-After")
            delay = min(float(retry_after), 30) if retry_after and retry_after.isdigit() else 2 ** attempt
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt == retries - 1:
                raise RuntimeError(str(exc)) from exc
            time.sleep(2 ** attempt)
    raise RuntimeError("请求失败")


def search_openalex(topic: dict[str, Any], start: str, end: str, limit: int) -> list[dict[str, Any]]:
    headers = {}
    if os.environ.get("OPENALEX_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['OPENALEX_API_KEY']}"
    rows: list[dict[str, Any]] = []
    fetched = 0
    page = 1
    page_size = min(100, limit)
    while fetched < limit:
        data = request_json("https://api.openalex.org/works", headers=headers, params={
            "search": topic["query"],
            "filter": f"from_publication_date:{start},to_publication_date:{end},type:article|review",
            "sort": "publication_date:desc",
            "per_page": page_size,
            "page": page,
            "select": "id,doi,title,display_name,publication_date,authorships,primary_location,best_oa_location,cited_by_count,abstract_inverted_index,type",
        })
        works = data.get("results", [])
        rows.extend(row for work in works if (row := normalize_openalex(work)))
        fetched += len(works)
        if len(works) < page_size:
            break
        page += 1
        time.sleep(0.12)
    return rows[:limit]


def search_crossref(topic: dict[str, Any], start: str, end: str, limit: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    fetched = 0
    while fetched < limit:
        page_size = min(100, limit - fetched)
        params: dict[str, Any] = {
            "query.bibliographic": topic["query"],
            "filter": f"from-pub-date:{start},until-pub-date:{end},type:journal-article",
            "sort": "published",
            "order": "desc",
            "rows": page_size,
            "offset": fetched,
            "select": "DOI,title,abstract,author,container-title,published,issued,is-referenced-by-count,URL,link,type",
        }
        if os.environ.get("CROSSREF_MAILTO"):
            params["mailto"] = os.environ["CROSSREF_MAILTO"]
        data = request_json("https://api.crossref.org/works", params=params)
        works = data.get("message", {}).get("items", [])
        rows.extend(row for work in works if (row := normalize_crossref(work)))
        fetched += len(works)
        if len(works) < page_size:
            break
        time.sleep(0.12)
    return rows[:limit]


def search_europepmc(topic: dict[str, Any], start: str, end: str, limit: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    cursor = "*"
    fetched = 0
    while fetched < limit:
        page_size = min(1000, limit - fetched)
        data = request_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params={
            "query": f"({topic['epmc']}) AND FIRST_PDATE:[{start} TO {end}]",
            "format": "json",
            "resultType": "core",
            "pageSize": page_size,
            "cursorMark": cursor,
            "sort": "P_PDATE_D desc",
        })
        if data.get("errCode") or "resultList" not in data:
            raise RuntimeError(str(data.get("errMsg") or "Europe PMC 返回了无效结果"))
        works = data.get("resultList", {}).get("result", [])
        rows.extend(row for work in works if (row := normalize_europepmc(work)))
        fetched += len(works)
        next_cursor = data.get("nextCursorMark")
        if len(works) < page_size or not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
        time.sleep(0.12)
    return rows[:limit]


FETCHERS: dict[str, Callable[[dict[str, Any], str, str, int], list[dict[str, Any]]]] = {
    "OpenAlex": search_openalex,
    "Europe PMC": search_europepmc,
    "Crossref": search_crossref,
}


def merge_candidate(target: dict[str, Any], incoming: dict[str, Any]) -> None:
    for field in ("title", "journal", "date", "url", "pdf", "sourceId"):
        if len(str(incoming.get(field) or "")) > len(str(target.get(field) or "")):
            target[field] = incoming[field]
    if len(incoming.get("abstract", "")) > len(target.get("abstract", "")):
        target["abstract"] = incoming["abstract"]
    if len(incoming.get("authors", [])) > len(target.get("authors", [])):
        target["authors"] = incoming["authors"]
    target["cites"] = max(target.get("cites", 0), incoming.get("cites", 0))
    if incoming.get("type") == "review":
        target["type"] = "review"
    target["source"] = " + ".join(name for name in SOURCE_NAMES if name in set(target["source"].split(" + ")) | {incoming["source"]})
    for field in ("hintSystems", "hintComponents", "topics"):
        target[field] = sorted(set(target.get(field, [])) | set(incoming.get(field, [])))


def parse_ai_json(content: str) -> dict[str, Any]:
    text = content.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("AI 未返回 JSON 对象")
    return json.loads(text[start:end + 1])


def enrich_with_ai(paper: dict[str, Any], abstract: str, taxonomy: dict[str, list[str]]) -> dict[str, Any]:
    api_key = os.environ.get("AI_API_KEY", "").strip()
    base_url = os.environ.get("AI_BASE_URL", "").strip() or "https://api.moonshot.cn/v1"
    model = os.environ.get("AI_MODEL", "").strip() or "kimi-k3.1-pro"
    if not api_key:
        raise RuntimeError("AI_API_KEY 未配置")
    endpoint = base_url.rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint += "/chat/completions"
    prompt = {
        "task": "依据题名和摘要生成中文题名、100至180字中文简读，并完成多标签分类。不得补充题录之外的实验数值或结论。",
        "paper": {"title": paper["title"], "abstract": abstract[:12000], "ruleTags": {facet: paper[facet] for facet in FACETS}},
        "allowedLabels": taxonomy,
        "output": "只输出 JSON：titleZh, summary, systems, components, objects, strategies, performance, classificationReason。五个标签字段为数组，只能从 allowedLabels 选择；不确定则不选。",
    }
    payload: dict[str, Any] = {
        "model": model,
        "max_completion_tokens": 4000,
        "messages": [
            {"role": "system", "content": "你是严谨的电池研究文献编辑。只根据给定题名和摘要工作，不编造信息。"},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    }
    if model.startswith("kimi-k3"):
        payload["temperature"] = 1
        payload["reasoning_effort"] = "low"
    else:
        payload["temperature"] = 0.2
    if os.environ.get("AI_RESPONSE_JSON", "1") != "0":
        payload["response_format"] = {"type": "json_object"}
    data = request_json(endpoint, headers={"Authorization": f"Bearer {api_key}"}, payload=payload, timeout=100, retries=2)
    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    if not isinstance(content, str):
        raise RuntimeError("AI 返回内容格式不受支持")
    result = parse_ai_json(content)
    if not str(result.get("titleZh", "")).strip() or not str(result.get("summary", "")).strip():
        raise RuntimeError("AI 返回缺少中文题名或简读")
    for facet in FACETS:
        allowed = set(taxonomy[facet])
        values = result.get(facet, [])
        if not isinstance(values, list):
            raise RuntimeError(f"AI 标签字段 {facet} 不是数组")
        result[facet] = [value for value in values if isinstance(value, str) and value in allowed]
    result["titleZh"] = str(result["titleZh"]).strip()[:300]
    result["summary"] = str(result["summary"]).strip()[:800]
    result["classificationReason"] = str(result.get("classificationReason", "")).strip()[:500]
    return result


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_update(
    data_dir: Path,
    config: dict[str, Any],
    *,
    sources: list[str] | None = None,
    days: int | None = None,
    max_per_query: int | None = None,
    max_new: int | None = None,
    now: dt.datetime | None = None,
    fetchers: dict[str, Callable[[dict[str, Any], str, str, int], list[dict[str, Any]]]] | None = None,
    ai_enricher: Callable[[dict[str, Any], str, dict[str, list[str]]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    now = now or dt.datetime.now(dt.timezone.utc)
    days = days or int(config.get("lookbackDays", 3))
    max_per_query = max_per_query or int(config.get("maxPerQuery", 20))
    max_new = max_new or int(config.get("maxNewPerRun", 30))
    sources = sources or list(SOURCE_NAMES)
    fetchers = fetchers or FETCHERS
    lookback_start = (now.date() - dt.timedelta(days=days)).isoformat()
    earliest_date = str(config.get("earliestDate", "")).strip()
    start = max(lookback_start, earliest_date) if earliest_date else lookback_start
    end = now.date().isoformat()
    papers_path = data_dir / "papers.json"
    all_existing = json.loads(papers_path.read_text(encoding="utf-8")) if papers_path.exists() else []
    existing = [
        row for row in all_existing
        if not earliest_date or bool(row.get("date")) and row["date"] >= earliest_date
    ]
    removed_by_date_cutoff = len(all_existing) - len(existing)
    existing_by_doi = {normalize_doi(row.get("doi", "")): row for row in existing if normalize_doi(row.get("doi", ""))}
    candidates: dict[str, dict[str, Any]] = {}
    source_status = {
        source: {"queries": 0, "successfulQueries": 0, "cappedQueries": 0, "retrieved": 0, "errors": []}
        for source in sources
    }

    for topic in config["topics"]:
        for source in sources:
            status = source_status[source]
            status["queries"] += 1
            try:
                rows = fetchers[source](topic, start, end, max_per_query)
                status["successfulQueries"] += 1
                status["retrieved"] += len(rows)
                if len(rows) >= max_per_query:
                    status["cappedQueries"] += 1
                for row in rows:
                    row["hintSystems"] = topic.get("systems", [])
                    row["hintComponents"] = topic.get("components", [])
                    row["topics"] = [topic["id"]]
                    if row["doi"] in candidates:
                        merge_candidate(candidates[row["doi"]], row)
                    else:
                        candidates[row["doi"]] = row
            except Exception as exc:
                if len(status["errors"]) < 4:
                    status["errors"].append({"topic": topic["id"], "error": str(exc)[:400]})
            time.sleep(0.12)

    if not any(status["successfulQueries"] for status in source_status.values()):
        raise RuntimeError("所有检索来源均失败；本次未改写网站数据")

    raw_candidate_count = len(candidates)
    existing_title_keys = {title_key(row.get("title", "")) for row in existing if len(title_key(row.get("title", ""))) >= 30}
    title_to_doi: dict[str, str] = {}
    deduplicated: dict[str, dict[str, Any]] = {}
    duplicate_titles = 0
    for candidate in candidates.values():
        key = title_key(candidate["title"])
        if len(key) < 30:
            deduplicated[candidate["doi"]] = candidate
            continue
        if key in existing_title_keys:
            duplicate_titles += 1
            continue
        if key in title_to_doi:
            merge_candidate(deduplicated[title_to_doi[key]], candidate)
            duplicate_titles += 1
            continue
        title_to_doi[key] = candidate["doi"]
        deduplicated[candidate["doi"]] = candidate
    candidates = deduplicated

    prepared: list[tuple[dict[str, Any], int]] = []
    skipped = 0
    skipped_reasons = {"outsideTargetScope": 0, "topicTitleMismatch": 0, "missingSystemOrComponent": 0}
    skipped_samples: dict[str, list[dict[str, Any]]] = {key: [] for key in skipped_reasons}
    topic_by_id = {topic["id"]: topic for topic in config["topics"]}

    def record_skip(reason: str, candidate: dict[str, Any]) -> None:
        nonlocal skipped
        skipped += 1
        skipped_reasons[reason] += 1
        if len(skipped_samples[reason]) < 5:
            skipped_samples[reason].append({
                "doi": candidate["doi"], "title": candidate["title"], "topics": candidate.get("topics", []),
            })
    for candidate in candidates.values():
        if candidate["doi"] in existing_by_doi:
            continue
        matched_topics = [
            topic_by_id[topic_id]
            for topic_id in candidate.get("topics", []) if topic_id in topic_by_id
            and topic_title_match(candidate["title"], topic_by_id[topic_id])
        ]
        if not has_target_scope(candidate["title"]):
            record_skip("outsideTargetScope", candidate)
            continue
        if not matched_topics:
            record_skip("topicTitleMismatch", candidate)
            continue
        hint_systems = sorted({value for topic in matched_topics for value in topic.get("systems", [])})
        hint_components = sorted({value for topic in matched_topics for value in topic.get("components", [])})
        candidate["topics"] = [topic["id"] for topic in matched_topics]
        tags = classify_metadata(candidate["title"], candidate["abstract"], hint_systems, hint_components)
        if not tags["systems"] or not tags["components"]:
            record_skip("missingSystemOrComponent", candidate)
            continue
        candidate.update(tags)
        prepared.append((candidate, relevance_score(tags)))
    prepared.sort(key=lambda item: (item[0].get("date", ""), item[1], item[0]["title"]), reverse=True)
    selected = [row for row, _ in prepared[:max_new]]

    ai_enabled = ai_enricher is not None or bool(os.environ.get("AI_API_KEY", "").strip())
    ai_status: dict[str, Any] = {"configured": ai_enabled, "generated": 0, "failed": []}
    new_papers = []
    for candidate in selected:
        abstract = candidate.pop("abstract", "")
        for internal in ("hintSystems", "hintComponents"):
            candidate.pop(internal, None)
        candidate.update({
            "titleZh": "",
            "summary": "来源仅提供题录，未提供摘要。请阅读原文后补充中文简读，并核对自动标签。" if not abstract else "已完成自动规则初筛；配置 AI 接口后可生成中文题名与简读。当前请依据原文补充中文内容并核对标签。",
            "summaryBasis": "自动题录初筛 · 缺摘要" if not abstract else "自动规则初筛 · 待中文审校",
            "reviewStatus": "待审核",
            "classificationReason": ("仅根据题名关键词及检索主题初筛，来源未提供摘要。" if not abstract else "根据题名、摘要关键词及检索主题初筛，尚未完成全文语义复核。"),
            "classic": False,
        })
        if abstract and ai_enabled:
            try:
                enricher = ai_enricher or enrich_with_ai
                result = enricher(candidate, abstract, config["taxonomy"])
                candidate["titleZh"] = result["titleZh"]
                candidate["summary"] = result["summary"]
                candidate["summaryBasis"] = "AI 归纳自题名与原摘要 · 非完整译文 · 待人工审校"
                for facet in FACETS:
                    allowed = set(config["taxonomy"][facet])
                    candidate[facet] = sorted(set(candidate[facet]) | {value for value in result.get(facet, []) if value in allowed})
                if result.get("classificationReason"):
                    candidate["classificationReason"] = result["classificationReason"]
                ai_status["generated"] += 1
            except Exception as exc:
                if len(ai_status["failed"]) < 5:
                    ai_status["failed"].append({"doi": candidate["doi"], "error": str(exc)[:300]})
        new_papers.append(candidate)

    all_papers = sorted(existing + new_papers, key=lambda row: row.get("date", ""), reverse=True)
    atomic_write_json(papers_path, all_papers)
    status = {
        "lastRun": now.isoformat(),
        "windowStart": start,
        "windowEnd": end,
        "schedule": "每天 07:17（香港时间，GitHub 调度可能略有延迟）",
        "earliestDate": earliest_date or None,
        "removedByDateCutoff": removed_by_date_cutoff,
        "existing": len(existing),
        "uniqueDoisBeforeTitleMerge": raw_candidate_count,
        "duplicateTitles": duplicate_titles,
        "uniqueCandidates": len(candidates),
        "eligibleNew": len(prepared),
        "skippedLowEvidence": skipped,
        "skippedReasons": skipped_reasons,
        "skippedSamples": skipped_samples,
        "deferredByDailyCap": max(0, len(prepared) - len(selected)),
        "added": len(new_papers),
        "total": len(all_papers),
        "ai": ai_status,
        "sources": source_status,
        "topics": [topic["id"] for topic in config["topics"]],
    }
    atomic_write_json(data_dir / "update-status.json", status)
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "public" / "data")
    parser.add_argument("--sources", default=",".join(SOURCE_NAMES), help="逗号分隔：OpenAlex,Europe PMC,Crossref")
    parser.add_argument("--days", type=int)
    parser.add_argument("--max-per-query", type=int)
    parser.add_argument("--max-new", type=int)
    parser.add_argument("--no-ai", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / "scripts" / "topics.json").read_text(encoding="utf-8"))
    sources = [name.strip() for name in args.sources.split(",") if name.strip()]
    unknown = set(sources) - set(SOURCE_NAMES)
    if unknown:
        parser.error(f"未知来源：{', '.join(sorted(unknown))}")
    if args.no_ai:
        for name in ("AI_API_KEY", "AI_BASE_URL", "AI_MODEL"):
            os.environ.pop(name, None)
    status = run_update(
        args.data_dir,
        config,
        sources=sources,
        days=args.days,
        max_per_query=args.max_per_query,
        max_new=args.max_new,
    )
    print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
