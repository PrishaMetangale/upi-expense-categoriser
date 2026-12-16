# UPI Expense Categoriser

Turns 23 monthly bank statement exports into one clean list of transactions, each
with a spending category, a confidence score and a monthly summary. Unsure guesses
are left for a person to check instead of being guessed.

## The problem

I wanted to know where a student's money actually goes. Net banking only gives monthly
CSV exports, and UPI narrations look like this:

```
UPI/DR/692093570168/BUNDL TECHNOLOGIES/ICIC/swiggy@icici/Payment
```

The statements here are synthetic (`generate_statements.py`, Jan 2025 to Nov 2026, with an
answer key), built to have the same problems as real ones.

## What broke, and how it was fixed

Run `python run_categoriser.py` to reproduce.

### 1. Spending inflated by 15.4%

Each export was downloaded from the previous month's last week, so consecutive files overlap
and 421 payments appear twice.

| Method | Total spend | vs. true |
| --- | --- | --- |
| All rows as exported | ₹8,47,260 | +15.4% |
| Drop rows with the same date, amount and payee | ₹7,32,607 | -0.2%, **54 real payments deleted** |
| Drop rows with the same UPI reference number | ₹7,34,151 | exact |

The obvious fix deleted real payments: two ₹20 chai payments at the same stall on the same day
look identical. *Fix:* every UPI payment carries a unique 12-digit reference number, so that is
the key.

### 2. Keyword rules got 74.1% right

Trained on 2025 (treated as hand-labelled), scored on 2026:

| Method | Accuracy | Notes |
| --- | --- | --- |
| Keyword rules (`SWIGGY` = food...) | 74.1% | |
| Merchant map by UPI ID | 100% on the 76.8% it covers | |
| Map first, then a model with confidence scores | **95.7%** | 83.8% done automatically at 99.9%; 169 left to check |

What broke in the keyword rules:
- **64 auto rides counted as bills.** The rule `PAYTM = recharge` also matched the auto driver's
  UPI ID, `7738099876@paytm`.
- **Pocket money counted as rent.** `RENT` is inside `PARENT` (`NEFT CR-PARENT ACCOUNT-POCKET MONEY`).
- **Company names missed.** Swiggy appears as `BUNDL TECHNOLOGIES`, Ola as `ANI TECHNOLOGIES`.

*Fix 1: map merchants by UPI ID, not by name.* Payee names vary; the UPI ID doesn't.
[`output/merchant_mapping.csv`](output/merchant_mapping.csv) lists 63 UPI IDs, every payee spelling seen for
each, and its category. An ID only goes in the map if 95%+ of its 2025 labels agree, so
`amazonpay@apl` (shopping *and* electricity bills) and `paytm@paytm` (recharges *and* movies)
are left to the model, which reads the note.

*Fix 2: a model for everything else, with a confidence score.* Logistic regression on payee words,
UPI handle, note and amount band. Below 0.60 confidence a transaction is flagged instead of guessed.
The 169 flagged ones are mostly 4 merchants that first appeared in 2026 (Blinkit, Rapido, a new
vada pav stall): labelling each once adds it to the map.

## Outputs

- [`output/categorised_2026.csv`](output/categorised_2026.csv): every 2026 transaction, its category, confidence and review flag
- [`output/monthly_spend_2026.csv`](output/monthly_spend_2026.csv): spending by month and category
- [`output/merchant_mapping.csv`](output/merchant_mapping.csv): UPI ID to category, with the payee spellings behind it

## Run it

```bash
pip install -r requirements.txt
python generate_statements.py   # data/statements/: 23 monthly exports
python run_categoriser.py       # dedup, categorise, outputs
pytest -q                       # 5 tests
```
