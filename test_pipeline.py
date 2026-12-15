import json
import sqlite3
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
from pipeline import clean, ROOT
from dashboard import Handler

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.rejected, cls.report = clean(ROOT/'data/test_data.csv')
    def test_counts(self):
        r=self.report
        self.assertEqual((r['raw_rows'],r['raw_columns'],r['clean_rows']),(1617,23,1093))
        self.assertEqual(r['raw_rows']-r['duplicates_after_whitespace_normalization']-r['invalid_core_rows']-r['additional_duplicate_ids_removed'],len(self.df))
        self.assertEqual(len(self.rejected),2)
    def test_validity(self):
        d=self.df
        self.assertTrue(d.ListingID.is_unique)
        self.assertTrue(d.price_try.gt(0).all())
        self.assertTrue(d.kilometers.ge(0).all())
        self.assertTrue(d.listing_date.notna().all())
        self.assertTrue(d.year.between(1900,2025).all())
    def test_statistics(self):
        self.assertEqual(self.df.price_try.median(),675000)
        self.assertEqual(self.df.kilometers.median(),179000)
        self.assertEqual(int(self.df.mileage_review.sum()),1)
        self.assertEqual(int(self.df.price_review.sum()),10)
    def test_sqlite(self):
        with sqlite3.connect(ROOT/'output/cars.db') as c:
            self.assertEqual(c.execute('SELECT COUNT(*), COUNT(DISTINCT ListingID) FROM cars').fetchone(),(1093,1093))
    def test_http(self):
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                base=f'http://127.0.0.1:{server.server_port}'
                with urlopen(base+'/') as res:
                    html = res.read().decode('utf-8')
                    self.assertIn('Pipeline / cleaning audit', html)
                    self.assertIn('COE203 · ADVANCED PYTHON', html)
                    self.assertIn('charset=utf-8', res.headers['Content-Type'])
                with urlopen(base+'/data') as res: self.assertEqual(len(json.load(res)['cars']),1093)
                with urlopen(base+'/plotly.js') as res: self.assertGreater(len(res.read()),10000)
            finally: server.shutdown();t.join()

class AuditTests(unittest.TestCase):
    def test_stage_samples(self):
        d,_,r=clean(ROOT/'data/test_data.csv')
        self.assertGreaterEqual(len(r['stages']),15)
        self.assertEqual(r['stages'][-1]['after'],len(d))
        self.assertTrue(r['stages'][3]['examples'])
    def test_ranges(self):
        d,_,_=clean(ROOT/'data/test_data.csv')
        for prefix in ['engine_cc','engine_hp']:
            known=d[prefix+'_lower'].notna() & d[prefix+'_upper'].notna()
            self.assertTrue(d.loc[known,prefix+'_lower'].le(d.loc[known,prefix+'_upper']).all())
            ranged=known & d[prefix].isna()
            self.assertTrue(ranged.any())
    def test_parquet(self):
        import importlib.util, tempfile
        if importlib.util.find_spec('pyarrow') is None: self.skipTest('PyArrow unavailable')
        from pathlib import Path
        from parquet_reader import read_slice
        d,_,_=clean(ROOT/'data/test_data.csv')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample.parquet';d.to_parquet(p,index=False,row_group_size=128)
            columns=['Brand','price_try']
            actual=read_slice(p,columns,125,10)
            self.assertEqual(actual.to_dict('records'),d[columns].iloc[125:135].to_dict('records'))

if __name__ == '__main__':
    unittest.main()
