"""Remove overlap duplicates, categorise every transaction, summarise spending.

    python generate_statements.py
    python run_categoriser.py

2025 is treated as the year I labelled by hand (training); 2026 is scored.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from expenses.categorise import keyword_rules, predict_with_confidence, train_model
from expenses.parse import load_statements, parse_narration

ROOT = Path(__file__).parent
OUT = ROOT / "output"


def main() -> None:
    raw = load_statements(ROOT / "data" / "statements")
    key = pd.read_csv(ROOT / "data" / "answer_key.csv", dtype={"ref": str})
    true_spend = raw.drop_duplicates("ref").debit.sum()

    # ---- 1. duplicates from overlapping exports
    naive = raw.drop_duplicates(["date", "debit", "credit", "narration"])
    naive2 = raw.assign(p=raw.narration.str.split("/").str[3]).drop_duplicates(["date", "debit", "p"])
    clean = raw.drop_duplicates("ref").copy()
    print(f"{len(raw):,} rows in {raw.source_file.nunique()} exports; {len(clean):,} real transactions\n")
    print("Total spend, Jan 2025 - Nov 2026")
    print(f"  all rows as exported          Rs {raw.debit.sum():>10,.0f}  ({raw.debit.sum() / true_spend - 1:+.1%})")
    print(f"  drop same date+amount+payee   Rs {naive2.debit.sum():>10,.0f}  ({naive2.debit.sum() / true_spend - 1:+.1%}, "
          f"{len(clean) - len(naive2)} real payments deleted)")
    print(f"  drop same reference number    Rs {clean.debit.sum():>10,.0f}  (exact)")
    _ = naive  # narration differs per payment (unique ref inside), so a full-row check removes nothing extra

    # ---- 2. categorise
    clean = clean.join(pd.DataFrame([parse_narration(n) for n in clean.narration], index=clean.index))
    clean = clean.merge(key, on="ref")
    train = clean[clean.date.dt.year == 2025]
    test = clean[clean.date.dt.year == 2026].copy()
    print(f"\nCategorising: trained on {len(train):,} labelled 2025 transactions, scored on {len(test):,} from 2026")

    test["kw"] = test.narration.map(keyword_rules)
    kw_acc = (test.kw == test.true_category).mean()
    print(f"  1. keyword rules                      accuracy {kw_acc:.1%}")
    wrong = test[test.kw != test.true_category]
    top = (wrong.kw + " <- should be " + wrong.true_category).value_counts().head(4)
    for k, v in top.items():
        print(f"       {v:>4}  {k}")

    # merchant map: a UPI ID whose 2025 labels agree >= 95% decides the category
    shares = train[train.upi_id != ""].groupby("upi_id").true_category.agg(
        category=lambda s: s.mode().iloc[0], agreement=lambda s: s.value_counts(normalize=True).iloc[0],
        payee_spellings=lambda s: None)
    spellings = train[train.upi_id != ""].groupby("upi_id").payee.agg(lambda s: " | ".join(sorted(set(s))))
    shares["payee_spellings"] = spellings
    mapping = shares[shares.agreement >= 0.95]
    ambiguous = shares[shares.agreement < 0.95]
    test["mapped"] = test.upi_id.map(mapping.category)
    new_ids = ~test.upi_id.isin(shares.index) & (test.upi_id != "")
    print(f"       UPI IDs never seen in 2025: {test[new_ids].upi_id.nunique()} ({new_ids.sum()} transactions)")
    covered = test.mapped.notna()
    print(f"  2. merchant map (by UPI ID)           covers {covered.mean():.1%}, "
          f"accuracy on those {(test.mapped[covered] == test.true_category[covered]).mean():.1%}")
    print(f"       ambiguous UPI IDs (label depends on the note): {', '.join(ambiguous.index)}")

    model = train_model(train, train.true_category)
    pred = predict_with_confidence(model, test)
    test = test.join(pred)
    test["final"] = test.mapped.fillna(test.category)
    test["needs_review"] = test.mapped.isna() & test.needs_review
    auto = ~test.needs_review
    print(f"  3. map first, then model              accuracy {(test.final == test.true_category).mean():.1%}; "
          f"auto-categorised {auto.mean():.1%} at {(test.final[auto] == test.true_category[auto]).mean():.1%}, "
          f"{test.needs_review.sum()} left to check")

    # ---- outputs
    OUT.mkdir(exist_ok=True)
    mapping.reset_index().rename(columns={"upi_id": "upi_id"}).to_csv(OUT / "merchant_mapping.csv", index=False)
    test[["date", "narration", "debit", "credit", "final", "confidence", "needs_review"]].rename(
        columns={"final": "category"}).to_csv(OUT / "categorised_2026.csv", index=False)
    summary = (test[test.debit > 0].assign(month=test.date.dt.to_period("M").astype(str))
               .pivot_table(index="month", columns="final", values="debit", aggfunc="sum", fill_value=0))
    summary.to_csv(OUT / "monthly_spend_2026.csv")
    print(f"\nWrote merchant_mapping.csv ({len(mapping)} UPI IDs), categorised_2026.csv, monthly_spend_2026.csv")


if __name__ == "__main__":
    main()
