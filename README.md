# UPI expense categoriser

Takes 23 monthly bank statement exports and turns them into one list of transactions with a category, a confidence score and a monthly summary. Anything it's unsure about gets flagged for a person to check.

UPI narrations look like this, which is why it's not just a lookup:

```
UPI/DR/692093570168/BUNDL TECHNOLOGIES/ICIC/swiggy@icici/Payment
```

The statements are synthetic (`generate_statements.py`, Jan 2025 - Nov 2026) and come with an answer key so everything can be scored.

## Duplicates

Each export starts in the last week of the previous month, so the files overlap and 421 payments show up twice. Total spend was 15.4% too high.

| | total spend | vs true |
|---|---|---|
| all rows | ₹8,47,260 | +15.4% |
| drop same date + amount + payee | ₹7,32,607 | -0.2% (deletes 54 real payments) |
| drop same UPI reference no. | ₹7,34,151 | exact |

Same date/amount/payee looked like the obvious fix but it deletes real payments, e.g. two ₹20 chai payments at the same stall on the same day. The 12 digit UPI reference is unique per payment so that's the key now.

## Categories

Trained on 2025 (treated as hand labelled), tested on 2026.

| | accuracy |
|---|---|
| keyword rules (SWIGGY = food etc) | 74.1% |
| merchant map by UPI ID | 100% on the 76.8% it covers |
| map first, then a model for the rest | 95.7% |

Keyword rules went wrong in a few dumb ways:
- `PAYTM = recharge` also caught the auto driver's UPI ID (`7738099876@paytm`), so 64 auto rides became bills
- `RENT` matches inside `PARENT`, so pocket money from home was counted as rent
- Swiggy shows up as `BUNDL TECHNOLOGIES` and Ola as `ANI TECHNOLOGIES`

So merchants are mapped by UPI ID instead of name ([output/merchant_mapping.csv](output/merchant_mapping.csv), 63 IDs). An ID only goes in the map if 95%+ of its 2025 labels agree, so mixed ones like `amazonpay@apl` and `paytm@paytm` go to the model instead.

The model is logistic regression on payee words, UPI handle, note and amount band. Under 0.60 confidence it flags instead of guessing. 83.8% gets done automatically at 99.9% accuracy, 169 are left to check, mostly 4 merchants that only appear in 2026 (Blinkit, Rapido, a new vada pav stall). Labelling each once adds it to the map.

## Output

- `output/categorised_2026.csv` - every 2026 transaction with category, confidence, review flag
- `output/monthly_spend_2026.csv` - spend by month and category
- `output/merchant_mapping.csv`

## Run

```bash
pip install -r requirements.txt
python generate_statements.py
python run_categoriser.py
pytest -q
```
