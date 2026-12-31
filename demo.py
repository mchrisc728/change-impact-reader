"""Compares two made-up folders, then reads two made-up patches and grades the calls. Run: python demo.py"""
from pathlib import Path

from change_reader.__main__ import report
from change_reader.compare import compare
from change_reader.show import as_html, as_text

S = Path(__file__).parent / "sample_data"
print("===== WHAT CHANGED BETWEEN TWO FOLDERS (made-up data) =====")
results = compare(S / "before", S / "after")
print(as_text(results))
Path("comparison.html").write_text(as_html(results, "What changed (made-up data)"), encoding="utf-8")
print("\nThe same thing, highlighted, is in comparison.html")

for season in ["spring", "autumn"]:
    print(f"\n===== {season.upper()} PATCH: WHO IT HELPS OR HURTS (made-up data) =====")
    print(report(S / f"{season}_changes.txt", S / "domain.json", S / f"{season}_outcomes.csv"))
