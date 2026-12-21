import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

QUERIES = [
    "artificial solid electrolyte interphase lithium metal",
    "hard carbon sodium ion batteries",
    "localized high concentration electrolyte",
    "ceramic coated separators lithium ion batteries",
    "high voltage cathode surface coating lithium ion",
    "three dimensional current collector lithium metal",
]


def abstract_from_index(index):
    if not index:
        return ""
    positions = []
    for word, places in index.items():
        positions.extend((place, word) for place in places)
    return " ".join(word for _, word in sorted(positions))


def fetch(query):
    params = urllib.parse.urlencode({
        "search": query,
        "filter": "from_publication_date:2000-01-01,type:article|review",
        "per_page": 4,
        "select": "id,doi,title,display_name,publication_date,authorships,primary_location,best_oa_location,cited_by_count,abstract_inverted_index,type",
    })
    request = urllib.request.Request(
        "https://api.openalex.org/works?" + params,
        headers={"User-Agent": "BatteryLiteratureAtlas/0.1 (research prototype)"},
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        return json.load(response)["results"]


rows = {}
for query in QUERIES:
    try:
        for work in fetch(query):
            doi = (work.get("doi") or "").replace("https://doi.org/", "").lower()
            if not doi or doi in rows:
                continue
            location = work.get("primary_location") or {}
            source = location.get("source") or {}
            rows[doi] = {
                "id": work.get("id"),
                "doi": doi,
                "title": work.get("title") or work.get("display_name"),
                "date": work.get("publication_date"),
                "authors": [
                    (item.get("author") or {}).get("display_name")
                    for item in work.get("authorships", [])
                ],
                "journal": source.get("display_name") or "",
                "url": location.get("landing_page_url") or ("https://doi.org/" + doi),
                "pdf": (work.get("best_oa_location") or {}).get("pdf_url") or "",
                "cites": work.get("cited_by_count") or 0,
                "type": work.get("type"),
                "abstract": abstract_from_index(work.get("abstract_inverted_index")),
                "query": query,
            }
        print(f"OK {query}: total {len(rows)}")
    except Exception as exc:
        print(f"ERROR {query}: {exc}")
    time.sleep(0.3)

output = Path(__file__).resolve().parents[1] / "src" / "data" / "openalex-papers.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(list(rows.values()), ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Wrote {len(rows)} papers to {output}")
