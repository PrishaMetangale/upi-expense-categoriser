from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 21
OUT = Path(__file__).parent / "data"

MERCHANTS = {
    "Swiggy": ("Food delivery", ["SWIGGY", "Swiggy Instamart", "BUNDL TECHNOLOGIES"], "swiggy@icici", (120, 650), 5),
    "Zomato": ("Food delivery", ["ZOMATO", "Zomato Ltd", "zomato online"], "zomato@hdfcbank", (150, 700), 4),
    "Chai stall": ("Food out", ["SANTOSH TEA CENTRE", "Santosh Tea"], "9819011223@ybl", (15, 40), 14),
    "College canteen": ("Food out", ["SOMAIYA CANTEEN", "Canteen Somaiya"], "somaiyacanteen@sbi", (40, 160), 10),
    "Uber": ("Transport", ["UBER INDIA", "Uber"], "uber@axisbank", (90, 420), 4),
    "Ola": ("Transport", ["OLA", "ANI TECHNOLOGIES"], "olacabs@hdfcbank", (80, 380), 3),
    "Mumbai Metro": ("Transport", ["MMOPL METRO", "Mumbai Metro One"], "mumbaimetro@icici", (20, 60), 12),
    "Auto rickshaw": ("Transport", ["SURESH YADAV", "RAMESH AUTO"], "7738099876@paytm", (25, 120), 6),
    "DMart": ("Groceries", ["AVENUE SUPERMARTS", "DMART"], "dmart@hdfcbank", (300, 2200), 2),
    "Zepto": ("Groceries", ["ZEPTO", "KIRANAKART TECHNOLOGIES"], "zepto@ybl", (150, 900), 3),
    "Amazon": ("Shopping", ["AMAZON", "Amazon Seller Services"], "amazon@apl", (250, 3500), 2),
    "Myntra": ("Shopping", ["MYNTRA", "Myntra Designs"], "myntra@icici", (500, 2800), 1),
    "Netflix": ("Entertainment", ["NETFLIX"], "netflix@hdfcbank", (199, 199), 1),
    "BookMyShow": ("Entertainment", ["BOOKMYSHOW", "Bigtree Entertainment"], "bookmyshow@icici", (200, 900), 1),
    "Apollo Pharmacy": ("Health", ["APOLLO PHARMACY", "Apollo Pharmacies Ltd"], "apollo@axisbank", (80, 900), 1),
    "Jio": ("Bills & recharge", ["RELIANCE JIO", "Jio Prepaid"], "jio@sbi", (299, 299), 1),
}
NEW_IN_2026 = {
    "Blinkit": ("Groceries", ["BLINKIT", "BLINK COMMERCE"], "blinkit@hdfcbank", (120, 900), 3),
    "Rapido": ("Transport", ["RAPIDO", "ROPPEN TRANSPORTATION"], "rapido@axisbank", (40, 200), 4),
    "Vada pav stall": ("Food out", ["MAHESH GUPTA", "Mahesh Vada Pav"], "9867012345@ybl", (15, 60), 6),
    "Spotify": ("Entertainment", ["SPOTIFY INDIA"], "spotify@icici", (119, 119), 1),
}
NEW_FRIENDS = ["KARAN KAPOOR", "ISHA MENON", "YASH PAWAR"]
AMAZON_PAY = [("Bills & recharge", "Electricity bill"), ("Shopping", "Order"), ("Bills & recharge", "Gas bill")]
PAYTM = [("Bills & recharge", "Mobile recharge"), ("Entertainment", "Movie tickets"), ("Bills & recharge", "DTH recharge")]
FRIENDS = ["RAHUL SHAH", "PRIYA MEHTA", "AMIT PATIL", "SNEHA IYER", "ROHAN DESAI", "NEHA JOSHI"]
BANKS = ["YESB", "HDFC", "ICIC", "SBIN", "UTIB", "PYTM"]


def upi(rng, payee, vpa, note=""):
    rrn = rng.randint(10 ** 11, 10 ** 12 - 1)
    return f"UPI/DR/{rrn}/{payee}/{rng.choice(BANKS)}/{vpa}/{note or 'Payment'}", rrn


def main() -> None:
    rng = random.Random(SEED)
    txns = []

    def add(d, narration, rrn, debit, credit, cat):
        txns.append(dict(txn_date=d, narration=narration, ref=rrn, debit=debit, credit=credit, true_category=cat))

    d = date(2025, 1, 1)
    while d <= date(2026, 11, 30):
        merchants = {**MERCHANTS, **NEW_IN_2026} if d.year == 2026 else MERCHANTS
        for m, (cat, payees, vpa, (lo, hi), per_month) in merchants.items():
            if rng.random() < per_month / 30:
                n = 2 if m == "Chai stall" and rng.random() < 0.35 else 1
                amount = rng.randint(lo, hi)
                for _ in range(n):
                    nar, rrn = upi(rng, rng.choice(payees), vpa)
                    add(d, nar, rrn, amount, 0, cat)
        if rng.random() < 2 / 30:
            cat, note = rng.choice(AMAZON_PAY)
            if rng.random() < 0.3:
                note = "Payment"
            nar, rrn = upi(rng, rng.choice(["AMAZON PAY", "Amazon Pay India"]), "amazonpay@apl", note)
            add(d, nar, rrn, rng.randint(150, 1800), 0, cat)
        if rng.random() < 1.5 / 30:
            cat, note = rng.choice(PAYTM)
            nar, rrn = upi(rng, "PAYTM", "paytm@paytm", note)
            add(d, nar, rrn, rng.randint(150, 700), 0, cat)
        if rng.random() < 4 / 30:
            f = rng.choice(FRIENDS + (NEW_FRIENDS if d.year == 2026 else []))
            nar, rrn = upi(rng, f, f"{rng.randint(7000000000, 9999999999)}@ybl", rng.choice(["", "dinner", "trip", "notes"]))
            add(d, nar, rrn, rng.randint(50, 1500), 0, "Transfers to friends")
        if d.day == 1:
            ref = rng.randint(10 ** 11, 10 ** 12 - 1)
            add(d, f"NEFT CR-PARENT ACCOUNT-POCKET MONEY-{ref}", ref, 0, 8000, "Income")
        if d.day == 5:
            ref = rng.randint(10 ** 11, 10 ** 12 - 1)
            add(d, f"NEFT DR-HDFC0001234-ANITA KULKARNI-PG RENT-{ref}", ref, 6500, 0, "Rent")
        d += timedelta(days=1)

    all_txns = pd.DataFrame(txns)
    all_txns["txn_date"] = pd.to_datetime(all_txns.txn_date)

    (OUT / "statements").mkdir(parents=True, exist_ok=True)
    months = pd.period_range("2025-01", "2026-11", freq="M")
    for p in months:
        start = (p.start_time - pd.Timedelta(days=7)) if p != months[0] else p.start_time
        part = all_txns[(all_txns.txn_date >= start) & (all_txns.txn_date <= p.end_time)]
        out = part.assign(**{"Date": part.txn_date.dt.strftime("%d/%m/%y")})[
            ["Date", "narration", "ref", "debit", "credit"]]
        out.columns = ["Date", "Narration", "Chq./Ref.No.", "Withdrawal Amt.", "Deposit Amt."]
        out.to_csv(OUT / "statements" / f"statement_{p}.csv", index=False)
    all_txns[["ref", "true_category"]].to_csv(OUT / "answer_key.csv", index=False)
    print(f"{len(all_txns):,} real transactions in {len(months)} monthly exports")


if __name__ == "__main__":
    main()
