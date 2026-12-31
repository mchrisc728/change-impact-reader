"""Reads two made-up patches, ranks the likely impact and grades the calls. Run: python demo.py"""
from pathlib import Path

from change_reader.__main__ import report

S = Path(__file__).parent / "sample_data"
for season in ["spring", "autumn"]:
    print(f"\n===== {season.upper()} (made-up data) =====")
    print(report(S / f"{season}_changes.txt", S / "domain.json", S / f"{season}_outcomes.csv"))
