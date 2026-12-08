import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import workflows


class WorkflowTests(unittest.TestCase):
    def test_keyword_scores_and_tie_order(self):
        pages = [
            {"page": 2, "text": "Demand demand rose"},
            {"page": 1, "text": "Demand rose"},
            {"page": 3, "text": "Other text"},
        ]
        result = workflows.search_pages({"question": "demand rose", "pages": pages, "top_k": 1})
        self.assertEqual(result["matches"][0]["page"], 1)
        self.assertEqual(result["matches"][0]["score"], 2)
        self.assertEqual(result["matches"][0]["matched_words"], ["demand", "rose"])

    def test_no_match_skips_model(self):
        pdf = Path(__file__).resolve().parents[2] / "data/financial_reports/company_2024.pdf"
        with patch.object(workflows, "ChatOpenAI") as model:
            result = workflows.run_workflow("keyword", pdf, "xyzzynonexistent")
        model.assert_not_called()
        self.assertEqual(result["matches"], [])
        self.assertIn("No matching pages", result["answer"])

    def test_both_graphs_generate_from_pdf_and_history(self):
        pdf = Path(__file__).resolve().parents[2] / "data/financial_reports/company_2024.pdf"
        messages = []
        class FakeModel:
            def __init__(self, **kwargs): pass
            def invoke(self, value):
                messages.append(value)
                return SimpleNamespace(text="Revenue: 120 million", usage_metadata={"input_tokens": 99, "output_tokens": 8})
        with patch.object(workflows, "ChatOpenAI", FakeModel):
            for mode in ("full", "keyword"):
                result = workflows.run_workflow(mode, pdf, "What was revenue?", [{"question": "What year?", "answer": "2024"}])
                self.assertEqual(result["usage"]["input_tokens"], 99)
                self.assertIn("120", result["pdf_text"])
                if mode == "keyword":
                    self.assertEqual(result["matches"][0]["page"], 1)
        self.assertTrue(all(("human", "What year?") in value for value in messages))


if __name__ == "__main__":
    unittest.main()
