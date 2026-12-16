import pandas as pd

from expenses.categorise import keyword_rules, predict_with_confidence, train_model
from expenses.parse import is_person_handle, parse_narration


def test_parse_upi_narration():
    p = parse_narration("UPI/DR/123456789012/BUNDL TECHNOLOGIES/ICIC/swiggy@icici/Payment")
    assert p["payee"] == "BUNDL TECHNOLOGIES" and p["upi_id"] == "swiggy@icici" and p["upi_handle"] == "swiggy"


def test_parse_neft():
    p = parse_narration("NEFT DR-HDFC0001234-ANITA KULKARNI-PG RENT-123")
    assert p["channel"] == "NEFT" and p["note"] == "pg rent"


def test_keyword_rules_known_bugs():
    # the two bugs the README describes, kept as tests so they stay visible
    assert keyword_rules("NEFT CR-PARENT ACCOUNT-POCKET MONEY-1") == "Rent"          # 'RENT' inside 'PARENT'
    assert keyword_rules("UPI/DR/1/SURESH YADAV/UTIB/7738099876@paytm/Payment") == "Bills & recharge"


def test_person_handle():
    assert is_person_handle("9819011223") and not is_person_handle("swiggy")


def test_model_returns_confidence():
    rows = []
    for i in range(20):
        rows.append(dict(payee="SWIGGY", upi_handle="swiggy", note="payment", channel="UPI", debit=300, credit=0))
        rows.append(dict(payee="UBER", upi_handle="uber", note="payment", channel="UPI", debit=200, credit=0))
    df = pd.DataFrame(rows)
    model = train_model(df, pd.Series(["Food delivery", "Transport"] * 20))
    out = predict_with_confidence(model, df.head(2))
    assert list(out.category) == ["Food delivery", "Transport"]
    assert out.confidence.between(0, 1).all()
