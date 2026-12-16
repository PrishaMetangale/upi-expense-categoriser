"""Three ways to categorise a transaction.

keyword_rules   if the narration contains SWIGGY -> Food delivery, and so on
merchant_map    the UPI ID decides the merchant (payee names vary, UPI IDs don't);
                a mapping table turns the merchant into a category
model           logistic regression on payee words, UPI handle, note and amount,
                trained on months I labelled by hand; each guess has a confidence,
                and unsure guesses are left for me to check
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

KEYWORDS = {
    "SWIGGY": "Food delivery", "ZOMATO": "Food delivery", "UBER": "Transport", "OLA": "Transport",
    "METRO": "Transport", "DMART": "Groceries", "ZEPTO": "Groceries", "AMAZON": "Shopping",
    "MYNTRA": "Shopping", "NETFLIX": "Entertainment", "BOOKMYSHOW": "Entertainment",
    "APOLLO": "Health", "JIO": "Bills & recharge", "PAYTM": "Bills & recharge",
    "RENT": "Rent", "POCKET MONEY": "Income", "CANTEEN": "Food out", "TEA": "Food out",
}
REVIEW_BELOW = 0.60


def keyword_rules(narration: str) -> str:
    n = narration.upper()
    for k, cat in KEYWORDS.items():
        if k in n:
            return cat
    return "Uncategorised"


def text_features(df: pd.DataFrame) -> pd.Series:
    amount_band = pd.cut(df.debit.fillna(0) + df.credit.fillna(0),
                         [-1, 50, 200, 1000, 5000, 1e9], labels=["xs", "s", "m", "l", "xl"]).astype(str)
    person = np.where(df.upi_handle.str.fullmatch(r"\d{10}"), "person_handle", "")
    return (df.payee + " handle_" + df.upi_handle + " " + df.note + " amt_" + amount_band
            + " " + df.channel + " " + person)


def train_model(df: pd.DataFrame, labels: pd.Series):
    model = make_pipeline(TfidfVectorizer(token_pattern=r"[a-z0-9_@&]+", ngram_range=(1, 2)),
                          LogisticRegression(max_iter=2000))
    model.fit(text_features(df), labels)
    return model


def predict_with_confidence(model, df: pd.DataFrame) -> pd.DataFrame:
    proba = model.predict_proba(text_features(df))
    best = proba.argmax(1)
    return pd.DataFrame({"category": model.classes_[best], "confidence": proba.max(1).round(2),
                         "needs_review": proba.max(1) < REVIEW_BELOW}, index=df.index)
