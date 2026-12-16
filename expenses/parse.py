"""Read statement exports and pull the useful parts out of each narration.

UPI narration:  UPI/DR/<12-digit ref>/<payee name>/<bank>/<upi id>/<note>
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def load_statements(folder: Path) -> pd.DataFrame:
    frames = [pd.read_csv(f, dtype={"Chq./Ref.No.": str}).assign(source_file=f.name)
              for f in sorted(folder.glob("statement_*.csv"))]
    df = pd.concat(frames, ignore_index=True)
    df.columns = ["date", "narration", "ref", "debit", "credit", "source_file"]
    df["date"] = pd.to_datetime(df.date, format="%d/%m/%y")
    return df


def parse_narration(n: str) -> dict:
    parts = str(n).split("/")
    if parts[0] == "UPI" and len(parts) >= 7:
        vpa = parts[5].lower()
        return dict(channel="UPI", payee=parts[3].strip().upper(), upi_id=vpa,
                    upi_handle=vpa.split("@")[0], note=parts[6].strip().lower())
    m = re.match(r"NEFT (DR|CR)-([^-]*)-([^-]*)-([^-]*)", str(n))
    if m:
        return dict(channel="NEFT", payee=m.group(3).strip().upper(), upi_id="",
                    upi_handle="", note=m.group(4).strip().lower())
    return dict(channel="OTHER", payee="", upi_id="", upi_handle="", note="")


def is_person_handle(handle: str) -> bool:
    """UPI IDs made of a 10-digit phone number usually belong to a person or a small stall."""
    return bool(re.fullmatch(r"\d{10}", handle))
