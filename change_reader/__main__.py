"""Two commands:

python -m change_reader compare BEFORE AFTER [--key COLUMN] [--html REPORT.html] [--changes CHANGES.txt]
python -m change_reader impact CHANGES.txt --domain DOMAIN.json [--outcomes OUTCOMES.csv]
"""
import argparse
from pathlib import Path

from .compare import as_changes, compare
from .domain import load_domain
from .grade import grade, load_outcomes
from .rank import ranked, score
from .read import read_changes
from .show import as_html, as_text
from .tag import shared_report, split


def report(changes_path, domain_path, outcomes_path=None):
    domain = load_domain(domain_path)
    changes, unread = read_changes(Path(changes_path).read_text(encoding="utf-8"), domain)
    direct, shared, unknown = split(changes, domain)
    scores = score(direct, domain["subjects"])
    out = [f"{len(changes)} changes read: {len(direct)} direct, {len(shared)} shared"]

    out.append("\nLIKELY IMPACT (helpful changes minus harmful ones)")
    moved = [(s, n) for s, n in ranked(scores) if n]
    out += [f"  {n:+d}  {s}" for s, n in moved] or ["  nobody is named directly"]
    out.append(f"   0  {len(scores) - len(moved)} others")

    rows = shared_report(shared, domain, len(changes))
    out.append("\nSHARED CHANGES BY GROUP")
    group = None
    for r in rows:
        if r["group"] != group:
            group = r["group"]
            out.append(f"  {group}")
        way = {True: "helps", False: "hurts", None: "same "}[r["helps"]]
        out.append(f"    {way}  {r['change']}  (used in {r['reach']:g}% of cases)")

    out.append("\nEASY TO MISS (helps, widely used, one line in a long list)")
    out += [f"  {r['change']}" for r in sorted(rows, key=lambda r: -r["reach"]) if r["easy_to_miss"]] or ["  none"]

    if unread or unknown:
        out.append("\nNOT USED, CHECK BY HAND")
        out += [f"  could not read: {line}" for line in unread] + [f"  unknown name: {c}" for c in unknown]

    if outcomes_path:
        g = grade(scores, load_outcomes(outcomes_path))
        out += ["\nHOW THE CALLS DID",
                f"  expected to lose: {g['harm_right']} of {g['harm_calls']} right",
                f"  expected to gain: {g['help_right']} of {g['help_calls']} right",
                f"  rank correlation {g['rank_correlation']:.2f}, "
                + ("matched by chance less than 0.1% of the time" if g["chance"] < 0.001
                   else f"matched by chance {100 * g['chance']:.1f}% of the time")]
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="change_reader")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("compare", help="find what was added, removed and changed between two files or folders")
    c.add_argument("before")
    c.add_argument("after")
    c.add_argument("--key", help="the column that names each row in a table; found for you if left out")
    c.add_argument("--top", type=int, default=20, help="lines to print per file, 0 for all")
    c.add_argument("--html", help="also write a highlighted page here")
    c.add_argument("--changes", help="also write the number changes here, ready for the impact command")
    i = sub.add_parser("impact", help="work out who a list of changes helps or hurts")
    i.add_argument("changes")
    i.add_argument("--domain", required=True)
    i.add_argument("--outcomes")
    a = p.parse_args(argv)
    if a.command == "impact":
        print(report(a.changes, a.domain, a.outcomes))
        return
    try:
        results = compare(a.before, a.after, a.key)
    except FileNotFoundError as err:
        p.error(str(err))
    print(as_text(results, a.top))
    if a.html:
        Path(a.html).write_text(as_html(results), encoding="utf-8")
    if a.changes:
        Path(a.changes).write_text("\n".join(as_changes(results)) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
