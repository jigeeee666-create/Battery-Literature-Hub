from __future__ import annotations

import json
from pathlib import Path

from daily_update import base_candidate, classify_metadata, enrich_with_ai


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "scripts" / "topics.json").read_text(encoding="utf-8"))
    paper = base_candidate(
        "10.0000/kimi-connection-test",
        "Artificial SEI Design for Stable Lithium Metal Anodes",
        "Kimi connection test",
    )
    abstract = (
        "An artificial interphase is designed to regulate lithium deposition and improve "
        "interfacial stability in lithium metal batteries. The study evaluates plating "
        "and stripping behavior and reports improved cycling stability under the tested conditions."
    )
    paper.update(classify_metadata(paper["title"], abstract))
    result = enrich_with_ai(paper, abstract, config["taxonomy"])
    print(json.dumps({
        "ok": True,
        "titleZh": result["titleZh"],
        "summaryLength": len(result["summary"]),
        "classificationReturned": bool(result.get("classificationReason")),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
