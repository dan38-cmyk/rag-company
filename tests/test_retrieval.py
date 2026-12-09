"""Exercise the real model, import, rankings, and role boundaries offline."""
import json
from contextlib import closing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rag_app import run, vector


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.previous_runtime = run.RUNTIME
        cls.model_dir = cls.previous_runtime / 'embedding-model'
        original_embed = vector.embed
        cls.model_patch = patch.object(
            vector, 'embed', side_effect=lambda texts, _path: original_embed(texts, cls.model_dir))
        cls.model_patch.start()
        run.RUNTIME = Path(cls.temp.name)
        cls.record = run.import_source()

    @classmethod
    def tearDownClass(cls):
        run.RUNTIME = cls.previous_runtime
        cls.model_patch.stop()
        cls.temp.cleanup()

    def test_import_stores_metadata_and_real_vectors(self):
        self.assertEqual(self.record['embedding_dimension'], 384)
        self.assertEqual(len(self.record['sha256']), 64)
        with closing(run.database()) as con:
            self.assertEqual(con.execute('SELECT COUNT(*) FROM embeddings').fetchone()[0],
                             self.record['chunk_count'])
            self.assertEqual(con.execute('SELECT LENGTH(vector) FROM embeddings LIMIT 1').fetchone()[0], 384 * 4)
        self.assertEqual(run.import_source()['chunk_count'], self.record['chunk_count'])

    def test_semantic_and_keyword_comparison(self):
        _, semantic = run.retrieve('Which product is most popular?', 'ceo')
        _, keyword = run.retrieve('Which product is most popular?', 'ceo', 'keyword')
        self.assertEqual(semantic[0]['id'], 'company-000')
        self.assertNotEqual(keyword[0]['id'], 'company-000')
        self.assertIn('Notebook', semantic[0]['text'])

    def test_retrieval_filters_employee_records_before_ranking(self):
        _, ceo = run.retrieve('Which employee sold the most units?', 'ceo')
        _, staff = run.retrieve('Which employee sold the most units?', 'staff')
        self.assertTrue(any('Maya Chen' in passage['text'] for passage in ceo))
        self.assertTrue(all(passage['scope'] != 'ceo' for passage in staff))
        self.assertTrue(all('Maya Chen' not in passage['text'] for passage in staff))

    def test_dashboard_employee_details_restricted(self):
        staff = run.company_dashboard('staff')
        ceo = run.company_dashboard('ceo')
        self.assertNotIn('employees', staff)
        self.assertNotIn('sales_rows', staff)
        self.assertEqual(len(ceo['sales_rows']), 54)
        self.assertEqual(next(e['units'] for e in ceo['employees'] if e['name'] == 'Maya Chen'), 240)
        self.assertEqual(next(m['revenue'] for m in ceo['monthly'] if m['month'] == '2026-07'), 1253)

    def test_profit_margin_is_not_in_source(self):
        data = json.loads((run.ROOT / 'company_data.json').read_text(encoding='utf-8-sig'))
        self.assertNotIn('costs', data)
        self.assertNotIn('profit', data)


if __name__ == '__main__':
    unittest.main()
