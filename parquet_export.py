"""Clean original data with Pandas and write indexed Parquet row groups."""
import argparse
from pipeline import clean, ROOT
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'data/test_data.csv')
    p.add_argument('--output',type=Path,default=ROOT/'output/clean_cars.parquet')
    a=p.parse_args(); df,_,_=clean(a.input)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    df.to_parquet(a.output,engine='pyarrow',index=False,row_group_size=128)
    print(f'Exported {len(df)} rows to {a.output}')
if __name__=='__main__': main()
