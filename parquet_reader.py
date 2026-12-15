"""Read selected columns and row groups from the cleaned Parquet file."""
import argparse
from pathlib import Path
import pandas as pd

def read_slice(path, columns, start, rows):
    import pyarrow.parquet as pq
    pf = pq.ParquetFile(path)
    if start < 0 or rows < 0:
        raise ValueError('Offsets must be nonnegative')
    end = min(start + rows, pf.metadata.num_rows)
    if start >= end:
        return pd.DataFrame(columns=columns)
    groups, offset, first = [], 0, None
    for i in range(pf.num_row_groups):  # metadata groups, not data rows
        stop = offset + pf.metadata.row_group(i).num_rows
        if offset < end and stop > start:
            groups.append(i)
            if first is None: first = offset
        offset = stop
    return pf.read_row_groups(groups, columns=columns).slice(start-first, end-start).to_pandas()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--columns', nargs='+', default=['Brand','price_try'])
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--rows',type=int,default=10)
    p.add_argument('--input',type=Path,default=Path(__file__).parent/'output/clean_cars.parquet')
    a=p.parse_args()
    print(read_slice(a.input,a.columns,a.start,a.rows).to_string(index=False))
if __name__=='__main__': main()
