"""Local interactive dashboard served using Python's standard library."""
import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import pandas as pd
from plotly.offline import get_plotlyjs
ROOT = Path(__file__).resolve().parent

def payload():
    with sqlite3.connect(ROOT/'output/cars.db') as conn:
        df = pd.read_sql_query('SELECT * FROM cars', conn)
    cols = ['ListingID','Brand','Model','year','price_try','kilometers','FuelType','City','mileage_review','price_review']
    return json.dumps({'cars':json.loads(df[cols].to_json(orient='records')), 'report':json.loads((ROOT/'output/cleaning_report.json').read_text(encoding='utf-8'))},ensure_ascii=False)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path).path
        if route == '/': content, mime = (ROOT/'dashboard.html').read_text(encoding='utf-8'), 'text/html'
        elif route == '/plotly.js': content, mime = get_plotlyjs(), 'application/javascript'
        elif route == '/data': content, mime = payload(), 'application/json'
        elif route == '/cleaning-report': content, mime = (ROOT/'CLEANING.md').read_text(encoding='utf-8'), 'text/plain'
        elif route == '/raw-preview':
            cols=['ListingID','Brand','Year','Price(TRY)','Kilometers','ListingDate','EngineSize','EnginePower']
            content, mime = pd.read_csv(ROOT/'data/test_data.csv',encoding='cp1254',usecols=cols,nrows=10).to_json(orient='records',force_ascii=False,indent=2), 'application/json'
        elif route == '/database-info':
            with sqlite3.connect(ROOT/'output/cars.db') as conn:
                content = json.dumps({'columns':conn.execute('PRAGMA table_info(cars)').fetchall(),'row_count':conn.execute('SELECT COUNT(*) FROM cars').fetchone()[0],'indexes':conn.execute('PRAGMA index_list(cars)').fetchall()},indent=2)
            mime='application/json'
        else: self.send_error(404); return
        body = content.encode('utf-8')
        self.send_response(200); self.send_header('Content-Type',mime+'; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--port',type=int,default=8000); a=p.parse_args()
    print(f'Dashboard: http://127.0.0.1:{a.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
if __name__ == '__main__': main()
