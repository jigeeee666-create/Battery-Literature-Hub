from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from daily_update import (  # noqa: E402
    base_candidate,
    classify_metadata,
    normalize_crossref,
    normalize_doi,
    normalize_europepmc,
    normalize_openalex,
    run_update,
)

CONFIG = json.loads((SCRIPTS / "topics.json").read_text(encoding="utf-8"))
TEST_CONFIG = {
    "topics": [next(topic for topic in CONFIG["topics"] if topic["id"] == "li-metal-anode")],
    "taxonomy": CONFIG["taxonomy"],
    "lookbackDays": 3,
    "maxPerQuery": 20,
    "maxNewPerRun": 30,
}
NOW = dt.datetime(2026, 12, 21, 23, 17, tzinfo=dt.timezone.utc)


def candidate(doi: str, title: str, source: str, abstract: str = "") -> dict:
    row = base_candidate(doi, title, source)
    row["abstract"] = abstract
    row["date"] = "2026-12-20"
    return row


class NormalizeTests(unittest.TestCase):
    def test_doi_normalization(self):
        self.assertEqual(normalize_doi("https://doi.org/10.1000/ABC.1 "), "10.1000/abc.1")
        self.assertEqual(normalize_doi("not-a-doi"), "")

    def test_openalex_abstract_and_metadata(self):
        row = normalize_openalex({
            "id": "https://openalex.org/W1",
            "doi": "https://doi.org/10.1000/OA.1",
            "title": "A lithium metal study",
            "publication_date": "2026-12-20",
            "authorships": [{"author": {"display_name": "A. Researcher"}}],
            "primary_location": {"source": {"display_name": "Battery Journal"}},
            "cited_by_count": 4,
            "abstract_inverted_index": {"stable": [1], "Lithium": [0], "interface": [2]},
        })
        self.assertEqual(row["abstract"], "Lithium stable interface")
        self.assertEqual(row["doi"], "10.1000/oa.1")
        self.assertEqual(row["journal"], "Battery Journal")

    def test_crossref_and_europepmc_normalization(self):
        crossref = normalize_crossref({
            "DOI": "10.1000/CR.1",
            "title": ["A <i>battery</i> study"],
            "abstract": "<jats:p>Useful abstract.</jats:p>",
            "published": {"date-parts": [[2026, 12, 19]]},
        })
        self.assertEqual(crossref["title"], "A battery study")
        self.assertEqual(crossref["abstract"], "Useful abstract.")
        self.assertEqual(crossref["date"], "2026-12-19")
        epmc = normalize_europepmc({
            "doi": "10.1000/EPMC.1",
            "title": "A sodium study",
            "authorString": "A. One, B. Two",
            "firstPublicationDate": "2026-12-18",
            "pubTypeList": {"pubType": ["Review"]},
        })
        self.assertEqual(epmc["type"], "review")
        self.assertEqual(epmc["authors"], ["A. One", "B. Two"])


class RuleTests(unittest.TestCase):
    def test_multi_topic_classification(self):
        tags = classify_metadata(
            "Artificial SEI on three-dimensional lithiophilic current collectors for lithium-metal and sodium-metal anodes",
            "The interface suppresses dendrite growth and improves plating and stripping during long-term cycling.",
        )
        self.assertEqual(set(tags["systems"]), {"锂金属电池", "钠金属电池"})
        self.assertIn("负极", tags["components"])
        self.assertIn("界面", tags["components"])
        self.assertIn("人工 SEI", tags["strategies"])
        self.assertIn("三维集流体", tags["strategies"])
        self.assertIn("沉积／剥离行为", tags["strategies"])
        self.assertIn("长循环", tags["performance"])


class UpdateTests(unittest.TestCase):
    def test_end_to_end_deduplicates_preserves_and_enriches(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            existing = {
                "id": "curated", "doi": "10.1000/existing", "title": "Original",
                "titleZh": "人工修改题名", "summary": "人工修改简读", "date": "2025-01-01",
            }
            (data_dir / "papers.json").write_text(json.dumps([existing], ensure_ascii=False), encoding="utf-8")
            new_doi = "10.1000/new"
            abstract = "A three-dimensional lithiophilic current collector regulates lithium plating and stripping and suppresses dendrites during long-term cycling."
            fetchers = {
                "OpenAlex": lambda *_: [
                    candidate(new_doi, "Lithiophilic 3D current collector for lithium metal anode", "OpenAlex", abstract),
                    candidate("10.1000/existing", "Automated replacement", "OpenAlex", "Should not overwrite"),
                ],
                "Europe PMC": lambda *_: [
                    candidate(new_doi, "Lithiophilic 3D current collector for stable lithium metal anode", "Europe PMC", abstract + " Stable interface.")
                ],
            }

            def ai(paper, text, taxonomy):
                self.assertIn("Stable interface", text)
                return {
                    "titleZh": "亲锂三维集流体稳定锂金属负极",
                    "summary": "三维亲锂集流体调控锂沉积与剥离，并抑制枝晶，以提升界面循环稳定性。",
                    "systems": ["锂金属电池"],
                    "components": ["负极", "界面"],
                    "objects": ["锂金属", "集流体", "不在词表的标签"],
                    "strategies": ["三维集流体", "亲锂位点"],
                    "performance": ["长循环"],
                    "classificationReason": "题名和摘要明确给出三维亲锂集流体及锂沉积调控。",
                }

            status = run_update(
                data_dir, TEST_CONFIG, sources=["OpenAlex", "Europe PMC"], now=NOW,
                fetchers=fetchers, ai_enricher=ai,
            )
            rows = json.loads((data_dir / "papers.json").read_text(encoding="utf-8"))
            self.assertEqual(status["added"], 1)
            self.assertEqual(status["uniqueCandidates"], 2)
            self.assertEqual(len(rows), 2)
            self.assertEqual(sum(row["doi"] == new_doi for row in rows), 1)
            old = next(row for row in rows if row["doi"] == "10.1000/existing")
            self.assertEqual(old["titleZh"], "人工修改题名")
            self.assertEqual(old["summary"], "人工修改简读")
            new = next(row for row in rows if row["doi"] == new_doi)
            self.assertEqual(new["source"], "OpenAlex + Europe PMC")
            self.assertEqual(new["titleZh"], "亲锂三维集流体稳定锂金属负极")
            self.assertIn("三维集流体", new["strategies"])
            self.assertNotIn("不在词表的标签", new["objects"])
            self.assertEqual(new["reviewStatus"], "待审核")
            self.assertEqual(status["ai"]["generated"], 1)

    def test_missing_abstact_does_not_call_ai(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            called = []
            fetchers = {"OpenAlex": lambda *_: [candidate("10.1000/no-abstract", "Lithium metal anode", "OpenAlex")]}
            status = run_update(
                data_dir, TEST_CONFIG, sources=["OpenAlex"], now=NOW, fetchers=fetchers,
                ai_enricher=lambda *_: called.append(True),
            )
            rows = json.loads((data_dir / "papers.json").read_text(encoding="utf-8"))
            self.assertFalse(called)
            self.assertEqual(status["ai"]["generated"], 0)
            self.assertEqual(rows[0]["summaryBasis"], "自动题录初筛 · 缺摘要")
            self.assertEqual(rows[0]["reviewStatus"], "待审核")

    def test_low_evidence_candidate_is_not_added(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            fetchers = {"OpenAlex": lambda *_: [candidate("10.1000/unrelated", "A study of medieval literature", "OpenAlex", "No relevant metadata")]}
            status = run_update(data_dir, TEST_CONFIG, sources=["OpenAlex"], now=NOW, fetchers=fetchers)
            self.assertEqual(status["added"], 0)
            self.assertEqual(status["skippedLowEvidence"], 1)
            self.assertEqual(json.loads((data_dir / "papers.json").read_text(encoding="utf-8")), [])

    def test_all_sources_failed_keeps_data_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            original = [{"doi": "10.1000/keep", "title": "Keep"}]
            (data_dir / "papers.json").write_text(json.dumps(original), encoding="utf-8")

            def fail(*_):
                raise RuntimeError("offline")

            with self.assertRaises(RuntimeError):
                run_update(data_dir, TEST_CONFIG, sources=["OpenAlex"], now=NOW, fetchers={"OpenAlex": fail})
            self.assertEqual(json.loads((data_dir / "papers.json").read_text(encoding="utf-8")), original)
            self.assertFalse((data_dir / "update-status.json").exists())


if __name__ == "__main__":
    unittest.main()
