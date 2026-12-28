from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from daily_update import (  # noqa: E402
    base_candidate,
    classify_metadata,
    has_target_scope,
    normalize_crossref,
    normalize_doi,
    normalize_europepmc,
    normalize_openalex,
    run_update,
    search_crossref,
    search_europepmc,
    search_openalex,
    topic_title_match,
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


class SearchPaginationTests(unittest.TestCase):
    def test_openalex_uses_date_order_and_numbered_pages(self):
        calls = []

        def fake_request(_url, **kwargs):
            params = kwargs["params"]
            calls.append(params)
            offset = (params["page"] - 1) * 100
            count = min(params["per_page"], 101 - offset)
            works = [
                {"id": f"W{index}", "doi": f"10.1000/oa.{index}", "title": f"Paper {index}"}
                for index in range(offset, offset + count)
            ]
            return {"results": works}

        with patch("daily_update.request_json", side_effect=fake_request), patch("daily_update.time.sleep"):
            rows = search_openalex(CONFIG["topics"][0], "2026-12-16", "2026-12-28", 101)
        self.assertEqual(len(rows), 101)
        self.assertEqual(len({row["doi"] for row in rows}), 101)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["sort"], "publication_date:desc")
        self.assertEqual(calls[1]["page"], 2)
        self.assertEqual(calls[1]["per_page"], 100)

    def test_crossref_uses_date_order_and_offset_pages(self):
        calls = []

        def fake_request(_url, **kwargs):
            params = kwargs["params"]
            calls.append(params)
            offset = params["offset"]
            count = min(params["rows"], 101 - offset)
            works = [
                {"DOI": f"10.1000/cr.{index}", "title": [f"Paper {index}"]}
                for index in range(offset, offset + count)
            ]
            return {"message": {"items": works}}

        with patch("daily_update.request_json", side_effect=fake_request), patch("daily_update.time.sleep"):
            rows = search_crossref(CONFIG["topics"][0], "2026-12-16", "2026-12-28", 101)
        self.assertEqual(len(rows), 101)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["sort"], "published")
        self.assertEqual(calls[0]["order"], "desc")
        self.assertEqual(calls[1]["offset"], 100)

    def test_europepmc_uses_cursor_pages(self):
        calls = []

        def fake_request(_url, **kwargs):
            params = kwargs["params"]
            calls.append(params)
            offset = 0 if params["cursorMark"] == "*" else 1000
            count = min(params["pageSize"], 1001 - offset)
            works = [
                {"doi": f"10.1000/epmc.{index}", "title": f"Paper {index}"}
                for index in range(offset, offset + count)
            ]
            return {
                "resultList": {"result": works},
                "nextCursorMark": "page-2" if offset == 0 else None,
            }

        with patch("daily_update.request_json", side_effect=fake_request), patch("daily_update.time.sleep"):
            rows = search_europepmc(CONFIG["topics"][0], "2026-12-16", "2026-12-28", 1001)
        self.assertEqual(len(rows), 1001)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[1]["cursorMark"], "page-2")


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

    def test_abstract_does_not_broaden_primary_system_or_components(self):
        tags = classify_metadata(
            "Layered oxide cathodes for sodium-ion batteries",
            "Compared with lithium-ion batteries, this review also mentions anodes, electrolytes, interfaces and full cells.",
        )
        self.assertEqual(tags["systems"], ["钠离子电池"])
        self.assertEqual(tags["components"], ["正极"])

    def test_scope_and_topic_title_filters(self):
        self.assertFalse(has_target_scope("Taming zinc anode instability via a multifunctional membrane for aqueous Zn-ion batteries"))
        self.assertFalse(has_target_scope("Solvation structure for high-performance lithium-oxygen batteries"))
        self.assertFalse(has_target_scope("Bridging electrolyte design principles for lithium-mediated electrochemical ammonia synthesis"))
        self.assertTrue(has_target_scope("Layered oxide cathodes for sodium-ion batteries"))
        self.assertTrue(has_target_scope("Stable Li metal anodes for batteries"))
        self.assertTrue(has_target_scope("Dendrite-free Na metal anodes for batteries"))
        topic = TEST_CONFIG["topics"][0]
        self.assertTrue(topic_title_match("Lithiophilic current collector for lithium metal anodes", topic))
        self.assertFalse(topic_title_match("Thermal conductivity of lithium-ion battery components", topic))

    def test_formula_and_electrolyte_only_titles_are_not_missed(self):
        li_cathode = next(topic for topic in CONFIG["topics"] if topic["id"] == "li-cathode")
        li_anode = next(topic for topic in CONFIG["topics"] if topic["id"] == "li-anode")
        commercial = "Multiscale Investigation of Electrode Evolution in Commercial Graphite/LiFePO 4 Batteries"
        self.assertTrue(has_target_scope(commercial))
        self.assertTrue(topic_title_match(commercial, li_cathode))
        self.assertTrue(topic_title_match(commercial, li_anode))

        nickel_rich = "In Situ Polymerized Gel Electrolytes for Nickel-Rich Cathodes"
        self.assertEqual(classify_metadata(nickel_rich)["systems"], ["锂离子电池"])
        formula = "Electrochemical Properties of LiNi0.92Co0.04Mn0.04O2 Cathodes"
        self.assertTrue(has_target_scope(formula))
        self.assertTrue(topic_title_match(formula, li_cathode))

        electrolyte = "Insights into a Sodium Oxychloride Solid-State Electrolyte"
        self.assertTrue(has_target_scope(electrolyte))
        self.assertEqual(classify_metadata(electrolyte)["systems"], ["钠离子电池"])
        self.assertFalse(has_target_scope("Lithium Chloride Water-in-Salt Electrolytes for Rhenium Electrodeposition"))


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

    def test_unmatched_topic_hints_are_not_applied(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            config = {
                **TEST_CONFIG,
                "topics": [next(topic for topic in CONFIG["topics"] if topic["id"] == item) for item in ("li-anode", "li-cathode")],
            }
            fetchers = {"OpenAlex": lambda *_: [candidate("10.1000/graphite", "Graphite anodes for lithium-ion batteries", "OpenAlex")]}
            run_update(data_dir, config, sources=["OpenAlex"], now=NOW, fetchers=fetchers)
            rows = json.loads((data_dir / "papers.json").read_text(encoding="utf-8"))
            self.assertEqual(rows[0]["components"], ["负极"])
            self.assertEqual(rows[0]["topics"], ["li-anode"])

    def test_earliest_date_prunes_old_papers_and_bounds_search(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            rows = [
                {"doi": "10.1000/old", "title": "Old", "date": "2026-12-19"},
                {"doi": "10.1000/boundary", "title": "Boundary", "date": "2026-12-20"},
                {"doi": "10.1000/recent", "title": "Recent", "date": "2026-12-21"},
            ]
            (data_dir / "papers.json").write_text(json.dumps(rows), encoding="utf-8")
            observed = []

            def empty_fetch(_topic, start, end, _limit):
                observed.append((start, end))
                return []

            config = {**TEST_CONFIG, "earliestDate": "2026-12-20"}
            status = run_update(data_dir, config, sources=["OpenAlex"], now=NOW, fetchers={"OpenAlex": empty_fetch})
            saved = json.loads((data_dir / "papers.json").read_text(encoding="utf-8"))
            self.assertEqual(observed, [("2026-12-20", "2026-12-21")])
            self.assertEqual([row["doi"] for row in saved], ["10.1000/recent", "10.1000/boundary"])
            self.assertEqual(status["removedByDateCutoff"], 1)
            self.assertEqual(status["windowStart"], "2026-12-20")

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

    def test_same_title_language_editions_are_merged(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            title = "Artificial solid electrolyte interphase for stable lithium metal anodes"
            fetchers = {"OpenAlex": lambda *_: [
                candidate("10.1000/english", title, "OpenAlex"),
                candidate("10.1000/german", title + ".", "Europe PMC"),
            ]}
            status = run_update(data_dir, TEST_CONFIG, sources=["OpenAlex"], now=NOW, fetchers=fetchers)
            rows = json.loads((data_dir / "papers.json").read_text(encoding="utf-8"))
            self.assertEqual(status["added"], 1)
            self.assertEqual(status["duplicateTitles"], 1)
            self.assertEqual(len(rows), 1)

    def test_low_evidence_candidate_is_not_added(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            fetchers = {"OpenAlex": lambda *_: [candidate("10.1000/unrelated", "A study of medieval literature", "OpenAlex", "No relevant metadata")]}
            status = run_update(data_dir, TEST_CONFIG, sources=["OpenAlex"], now=NOW, fetchers=fetchers)
            self.assertEqual(status["added"], 0)
            self.assertEqual(status["skippedLowEvidence"], 1)
            self.assertEqual(status["skippedReasons"]["outsideTargetScope"], 1)
            self.assertEqual(status["skippedSamples"]["outsideTargetScope"][0]["doi"], "10.1000/unrelated")
            self.assertEqual(status["deferredByDailyCap"], 0)
            self.assertEqual(status["sources"]["OpenAlex"]["cappedQueries"], 0)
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
