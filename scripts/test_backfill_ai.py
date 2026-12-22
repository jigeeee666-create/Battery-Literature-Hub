from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from backfill_ai import abstract_from_doi, needs_backfill  # noqa: E402


class BackfillTests(unittest.TestCase):
    def test_only_automatic_pending_papers_need_backfill(self):
        self.assertTrue(needs_backfill({"titleZh": "", "summaryBasis": "自动规则初筛 · 待中文审校"}))
        self.assertFalse(needs_backfill({"titleZh": "人工整理", "summaryBasis": "人工阅读"}))
        self.assertFalse(needs_backfill({"titleZh": "已有中文", "summaryBasis": "自动规则初筛"}))

    def test_doi_lookup_uses_available_openalex_abstract(self):
        def fake_request(url: str, **_kwargs):
            if "openalex" in url:
                return {
                    "doi": "https://doi.org/10.1000/ABC.1",
                    "title": "A lithium metal study",
                    "abstract_inverted_index": {"interface": [1], "Stable": [0]},
                }
            raise RuntimeError("Crossref has no abstract")

        with patch("backfill_ai.request_json", side_effect=fake_request):
            abstract, source = abstract_from_doi("10.1000/abc.1")
        self.assertEqual(abstract, "Stable interface")
        self.assertEqual(source, "OpenAlex")

    def test_missing_abstract_is_reported_without_ai(self):
        with patch("backfill_ai.request_json", side_effect=RuntimeError("not found")):
            with self.assertRaisesRegex(ValueError, "not found"):
                abstract_from_doi("10.1000/missing")


if __name__ == "__main__":
    unittest.main()
