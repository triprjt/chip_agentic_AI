import unittest
from evaluate_retrieval import scores, fused

class EvaluationTests(unittest.TestCase):
    def test_metrics_use_fixed_k_and_distinct_recall(self):
        result = scores([2, 2, 7], [2, 5], 3)
        self.assertAlmostEqual(result['labeled_page_precision_at_k'], 2 / 3)
        self.assertEqual(result['labeled_page_recall_at_k'], 0.5)
        self.assertEqual(result['labeled_page_reciprocal_rank'], 1.0)
        self.assertEqual(result['labeled_page_hit_at_k'], 1.0)

    def test_missing_and_fewer_than_k(self):
        result = scores([9], [2], 3)
        self.assertEqual(result['labeled_page_precision_at_k'], 0)
        self.assertEqual(result['labeled_page_recall_at_k'], 0)
        self.assertEqual(result['labeled_page_reciprocal_rank'], 0)

    def test_fusion_uses_chunk_id_not_page(self):
        a={'id': 1, 'page': 4, 'text': 'a'}
        b={'id': 2, 'page': 4, 'text': 'b'}
        result = fused([a, b], [b, a], 2)
        self.assertEqual({x['id'] for x in result}, {1, 2})

if __name__ == '__main__': unittest.main()
