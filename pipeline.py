import argparse
import json
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
MONTHS = dict(zip('Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split(), range(1,13)))

def clean(source):
    raw = pd.read_csv(source, encoding='cp1254')
    df = raw.copy()
    stages = []
    def audit(name, before, after, detail, examples=None):
        stages.append(dict(stage=name, before=before, after=after, detail=detail, examples=examples or []))
    def examples(old, new):
        pairs = pd.DataFrame({'before':old.astype('string'),'after':new.astype('string')}).drop_duplicates().head(3)
        return json.loads(pairs.to_json(orient='records',force_ascii=False))
    audit('Decode source', len(raw), len(raw), 'CP1254 preserves Turkish characters; source has 23 columns.', examples(raw['FuelType'],raw['FuelType']))
    cols = df.select_dtypes(include=['object', 'string']).columns
    df[cols] = df[cols].apply(lambda s: s.str.strip().replace('', pd.NA))
    audit('Trim whitespace / blanks',len(raw),len(df),'Strip outer whitespace; blanks become null.',examples(raw['DriveType'],df['DriveType']))
    df = df.drop_duplicates()
    audit('Exact duplicates',len(raw),len(df),'Remove identical normalized rows.')
    after_exact = len(df)
    df['price_try'] = pd.to_numeric(df['Price(TRY)'].str.extract(r'^(\d[\d.]*)\s*TL$', expand=False).str.replace('.', '', regex=False), errors='coerce')
    df['kilometers'] = pd.to_numeric(df['Kilometers'].str.extract(r'^(\d[\d.]*)\s*km$', expand=False).str.replace('.', '', regex=False), errors='coerce')
    df['year'] = pd.to_numeric(df['Year'].where(df['Year'].str.fullmatch(r'\d{4}',na=False)), errors='coerce')
    dates = df['ListingDate'].str.extract(r'^(\d{1,2})\s+(\S+)\s+(\d{4})$')
    df['listing_date'] = pd.to_datetime(dict(day=pd.to_numeric(dates[0]),month=dates[1].map(MONTHS),year=pd.to_numeric(dates[2])),errors='coerce')
    for field, target, label in [('Price(TRY)','price_try','Parse asking price'),('Kilometers','kilometers','Parse mileage'),('Year','year','Parse model year'),('ListingDate','listing_date','Parse Turkish dates')]:
        audit(label,len(df),len(df),'Vectorized extraction and conversion; invalid formats remain missing.',examples(df[field],df[target]))
    valid = df['price_try'].gt(0) & df['kilometers'].ge(0) & df['year'].between(1900,2025) & df['GearType'].isin(['Düz','Otomatik','Yarı Otomatik']) & df['FuelType'].isin(['Dizel','Benzin','LPG & Benzin','Hibrit','Elektrik'])
    valid &= df['listing_date'].notna() & df['ListingID'].notna() & df['Brand'].notna()
    rejected = df.loc[~valid].copy()
    rejected['invalid_year'] = ~rejected['year'].between(1900,2025)
    rejected['invalid_price'] = ~rejected['price_try'].gt(0)
    rejected['invalid_mileage'] = ~rejected['kilometers'].ge(0)
    rejected['invalid_date'] = rejected['listing_date'].isna()
    rejected['invalid_gear'] = ~rejected['GearType'].isin(['Düz','Otomatik','Yarı Otomatik'])
    rejected['invalid_fuel'] = ~rejected['FuelType'].isin(['Dizel','Benzin','LPG & Benzin','Hibrit','Elektrik'])
    df = df.loc[valid].copy()
    before_ids = len(df)
    audit('Validate essential fields',after_exact,before_ids,'Reject malformed rows; preserve them in rejected_rows.csv.',examples(rejected['Year'],rejected['year']))
    df = df.sort_values('listing_date',ascending=False,na_position='last',kind='stable').drop_duplicates('ListingID')
    audit('Resolve listing ID duplicates',before_ids,len(df),'Keep newest valid listing; stable source order resolves date ties.')
    for original, name, unit in [('EngineSize','engine_cc',r'cc|cm3'),('EnginePower','engine_hp',r'hp')]:
        s = df[original].str.lower()
        df[name] = pd.to_numeric(s.str.extract(r'^(\d+)\s*(?:'+unit+r')$',expand=False),errors='coerce')
        audit('Parse '+original,len(df),len(df),'Extract only exact units; do not guess values from ranges.',examples(df[original],df[name]))
        bounds = s.str.extract(r'^(\d+)\s*-\s*(\d+)\s*(?:'+unit+r')$')
        df[name+'_lower'] = pd.to_numeric(bounds[0],errors='coerce').fillna(df[name])
        df[name+'_upper'] = pd.to_numeric(bounds[1],errors='coerce').fillna(df[name])
        audit('Preserve '+original+' intervals',len(df),len(df),'Retain explicit range bounds; open-ended or unknown values remain null.',examples(df.loc[bounds[0].notna(),original],df.loc[bounds[0].notna(),name+'_lower']))
    df['annual_tax_try'] = pd.to_numeric(df['VehicleTax(TRY)'].str.extract(r'^Yıllık MTV\s+([\d.]+) TL$',expand=False).str.replace('.','',regex=False),errors='coerce')
    audit('Separate annual tax',len(df),len(df),'Only annual MTV labels are parsed; insurance is not tax.',examples(df['VehicleTax(TRY)'],df['annual_tax_try']))
    df['vehicle_age'] = df['listing_date'].dt.year - df['year']
    df.loc[df['vehicle_age'].lt(0),'vehicle_age'] = pd.NA
    keep = ['ListingID','Title','City','Brand','Series','Model','year','price_try','kilometers','listing_date','GearType','FuelType','BodyType','Color','EngineSize','EnginePower','engine_cc','engine_hp','DriveType','PaintAndPartsCondition','TradeInStatus','SellerType','annual_tax_try','VehicleTax(TRY)','TramerCondition','vehicle_age']
    audit('Derive vehicle age',len(df),len(df),'Listing year minus model year; negative ages remain missing.',examples(df['year'],df['vehicle_age']))
    keep += ['engine_cc_lower','engine_cc_upper','engine_hp_lower','engine_hp_upper']
    result = df[keep].copy()
    audit('Exclude address',len(df),len(result),'City retained; detailed address omitted from analytics.')
    result['mileage_review'] = result['kilometers'].gt(1000000)
    result['price_review'] = result['price_try'].gt(10000000)
    report = {'raw_rows':len(raw),'raw_columns':len(raw.columns),'exact_duplicates_raw':int(raw.duplicated().sum()),'duplicates_after_whitespace_normalization':len(raw)-after_exact,'invalid_core_rows':len(rejected),'additional_duplicate_ids_removed':before_ids-len(df),'clean_rows':len(result),'mileage_review_rows':int(result.mileage_review.sum()),'price_review_rows':int(result.price_review.sum()),'raw_missing':raw.isna().sum().to_dict(),'missing_after_cleaning':result.isna().sum().to_dict()}
    audit('Flag suspicious observations',len(result),len(result),'Retain mileage > 1 million km or price > 10 million TRY for review.',examples(result.loc[result.mileage_review,'kilometers'],result.loc[result.mileage_review,'mileage_review']))
    audit('Preserve unknown optional values',len(result),len(result),'No fabricated zeros or exact engine values.')
    report['stages'] = stages
    report['statistics'] = {'median_price':float(result.price_try.median()),'price_q1':float(result.price_try.quantile(.25)), 'price_q3':float(result.price_try.quantile(.75)), 'median_km':float(result.kilometers.median()), 'mileage_price_spearman':float(result[['kilometers','price_try']].corr(method='spearman').iloc[0,1])}
    report['rejection_reasons'] = rejected.filter(regex='^invalid_').sum().astype(int).to_dict()
    return result, rejected, report

def main():
    parser=argparse.ArgumentParser(description='Clean used-car listings and store results in SQLite.')
    parser.add_argument('--input',type=Path,default=ROOT/'data/test_data.csv')
    parser.add_argument('--output',type=Path,default=ROOT/'output')
    args=parser.parse_args()
    df,rejected,report=clean(args.input)
    args.output.mkdir(parents=True,exist_ok=True)
    df.to_csv(args.output/'clean_cars.csv',index=False)
    rejected.to_csv(args.output/'rejected_rows.csv',index=False)
    with sqlite3.connect(args.output/'cars.db') as conn:
        df.to_sql('cars',conn,if_exists='replace',index=False)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_listing ON cars(ListingID)')
    report['stages'].append(dict(stage='Store SQLite and CSV',before=len(df),after=len(df),detail='Unique listing index; dashboard reads SQLite.',examples=[]))
    (args.output/'cleaning_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
