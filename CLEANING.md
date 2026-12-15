# Cleaning report

Input: 1,617 rows and 23 columns. Decode with CP1254, strip surrounding whitespace and convert empty strings to missing values. Remove 491 duplicate rows. Parse TRY prices and kilometers with strict regular expressions; parse Turkish month names into dates. Validate year, price, mileage, gearbox and fuel categories. Reject two malformed records and export them for inspection. Keep the most recent valid record per listing ID, using original order to break equal-date ties; this removes 31 additional duplicates. Final result: 1,093 rows.

Engine displacement and power are converted to numeric values only when exact values are supplied. Ranges are preserved in the original fields and numeric equivalents remain missing rather than guessing. Tax is extracted only from annual MTV entries; insurance and other labels are not treated as tax. Missing optional values are not filled with zero. Vehicle age uses listing year rather than today's year. The address field is excluded from the cleaned analytical dataset. Asking prices are not sale prices. Dataset source and collection method require confirmation. Duplicate conflicts and optional-field semantics warrant further review before final submission.

## Detailed audit and limitations

| Issue | Method | Outcome |
|---|---|---|
| Windows-1254 encoding | `read_csv(encoding='cp1254')` | Turkish characters decoded |
| Whitespace and blanks | column-wise `str.strip()` and `replace` | blanks treated as missing |
| Exact duplicates | `drop_duplicates()` | 491 removed |
| Price and mileage strings | `str.extract`, `str.replace`, `to_numeric` | numeric TRY and km |
| Turkish dates | regex extraction, month mapping, `to_datetime` | dates standardized |
| Shifted fields | Boolean masks for year, mileage, price, gearbox and fuel | 2 rows rejected (IDs 28934586 and 27285645); no guessed repairs |
| Repeated listing IDs | stable date sort and `drop_duplicates('ListingID')` | 31 additional rows removed |
| Engine units | regex extraction of exact values only | 187 displacement and 190 power values unavailable numerically |
| Mixed annual tax / insurance | extract only annual MTV label | 662 annual tax values unavailable |
| Optional missing values | preserve nulls | no artificial zero filling |
| Extreme mileage/price | vectorized review flags: mileage > 1,000,000 km, price > 10,000,000 TRY | 1 mileage flag, 10 price flags; retained and filterable |
| Address | excluded from analytical output | city retained |
| Vehicle age | listing year minus model year | no dependence on current year |

These thresholds are project-defined review rules, not verified market limits. All retained values remain available; the dashboard offers a filter to hide flagged listings. Raw records and rejected records remain separate. The full per-column missing counts and stage totals are in `output/cleaning_report.json`. The observed mileage maximum is 100,000,000 km; it is not silently corrected. The data cover listing dates from 2024-12-31 to 2025-04-17. Source URL, collection permissions, and collection method must be confirmed by the student before public publication. No external data or invented replacement values were added.

## Analytical findings

The middle 50% of asking prices spans 410,000–1,050,000 TRY. Spearman rank correlation between mileage and asking price is approximately -0.656 across retained records. This is descriptive association, not a causal estimate. The audit includes explicit rejection flags; multiple reasons may apply to one rejected row. The dashboard adds a missingness chart and a rejection summary.

## Additional range-preservation and reproducible step audit

Exact engine values also populate lower and upper bounds. Explicit closed ranges populate separate lower and upper columns using vectorized regex extraction; no midpoint is invented. Open-ended ranges remain text with unknown numeric bounds. The generated JSON includes ordered stage names, before/after row counts and representative real before/after values. The web pipeline exposes these steps, raw sample and SQLite schema.

## Run-specific stage evidence

### 1. Decode source

CP1254 preserves Turkish characters; source has 23 columns. Rows: 1,617 → 1,617.

- ` Dizel` → ` Dizel`
- ` LPG & Benzin` → ` LPG & Benzin`
- ` Benzin` → ` Benzin`

### 2. Trim whitespace / blanks

Strip outer whitespace; blanks become null. Rows: 1,617 → 1,617.

- ` Önden Çekiş / ` → `Önden Çekiş`
- `None` → `None`
- ` Arkadan İtiş / ` → `Arkadan İtiş`

### 3. Exact duplicates

Remove identical normalized rows. Rows: 1,617 → 1,126.


### 4. Parse asking price

Vectorized extraction and conversion; invalid formats remain missing. Rows: 1,126 → 1,126.

- `1.260.000 TL` → `1260000`
- `599.999 TL` → `599999`
- `270.000 TL` → `270000`

### 5. Parse mileage

Vectorized extraction and conversion; invalid formats remain missing. Rows: 1,126 → 1,126.

- `151.000 km` → `151000.0`
- `310.000 km` → `310000.0`
- `245.000 km` → `245000.0`

### 6. Parse model year

Vectorized extraction and conversion; invalid formats remain missing. Rows: 1,126 → 1,126.

- `2017` → `2017.0`
- `2008` → `2008.0`
- `1999` → `1999.0`

### 7. Parse Turkish dates

Vectorized extraction and conversion; invalid formats remain missing. Rows: 1,126 → 1,126.

- `16 Nisan 2025` → `2025-04-16`
- `15 Nisan 2025` → `2025-04-15`
- `14 Nisan 2025` → `2025-04-14`

### 8. Validate essential fields

Reject malformed rows; preserve them in rejected_rows.csv. Rows: 1,126 → 1,124.

- `2023` → `2023.0`
- `25.000 km` → `None`

### 9. Resolve listing ID duplicates

Keep newest valid listing; stable source order resolves date ties. Rows: 1,124 → 1,093.


### 10. Parse EngineSize

Extract only exact units; do not guess values from ranges. Rows: 1,093 → 1,093.

- `1401 - 1600 cm3` → `None`
- `1500 cc` → `1500.0`
- `1598 cc` → `1598.0`

### 11. Preserve EngineSize intervals

Retain explicit range bounds; open-ended or unknown values remain null. Rows: 1,093 → 1,093.

- `1401 - 1600 cm3` → `1401.0`
- `1801 - 2000 cm3` → `1801.0`
- `2501 - 3000 cm3` → `2501.0`

### 12. Parse EnginePower

Extract only exact units; do not guess values from ranges. Rows: 1,093 → 1,093.

- `101 - 125 HP` → `None`
- `120 hp` → `120.0`
- `136 hp` → `136.0`

### 13. Preserve EnginePower intervals

Retain explicit range bounds; open-ended or unknown values remain null. Rows: 1,093 → 1,093.

- `101 - 125 HP` → `101.0`
- `76 - 100 HP` → `76.0`
- `226 - 250 HP` → `226.0`

### 14. Separate annual tax

Only annual MTV labels are parsed; insurance is not tax. Rows: 1,093 → 1,093.

- `Takasa Uygun / Takasa Uygun` → `None`
- `Ortalama Kasko / 17.532 TL` → `None`
- `Yıllık MTV / 1.606 TL` → `1606.0`

### 15. Derive vehicle age

Listing year minus model year; negative ages remain missing. Rows: 1,093 → 1,093.

- `2021.0` → `4.0`
- `2020.0` → `5.0`
- `2015.0` → `10.0`

### 16. Exclude address

City retained; detailed address omitted from analytics. Rows: 1,093 → 1,093.


### 17. Flag suspicious observations

Retain mileage > 1 million km or price > 10 million TRY for review. Rows: 1,093 → 1,093.

- `99999999.0` → `True`

### 18. Preserve unknown optional values

No fabricated zeros or exact engine values. Rows: 1,093 → 1,093.


### 19. Store SQLite and CSV

Unique listing index; dashboard reads SQLite. Rows: 1,093 → 1,093.


