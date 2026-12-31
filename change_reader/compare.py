"""Compare two sets of files: what was added, what was removed and what changed.

Give it two files or two folders. Files are paired by name, then each pair is compared in the way that suits it:
tables (.csv, .tsv) row by row, .json value by value, and everything else line by line.
"""
import csv
import hashlib
import io
import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

NUMBER = re.compile(r"^([^\d+-]*)([+-]?\d[\d,]*(?:\.\d+)?)(\D*)$", re.S)
SIMILAR = 0.6            # how alike two lines must be to count as one line that changed
MAX_PAIRS = 250_000      # past this many line pairs, lines are only added or removed


@dataclass(frozen=True)
class Diff:
    file: str
    kind: str            # added, removed or changed
    where: str           # row and column, JSON path or line number
    old: str = ""
    new: str = ""

    @property
    def percent(self):
        """Size of a move between two numbers with the same unit, or None."""
        a, b = NUMBER.match(self.old.strip()), NUMBER.match(self.new.strip())
        if self.kind != "changed" or not a or not b or (a[1], a[3]) != (b[1], b[3]):
            return None
        old, new = (float(m[2].replace(",", "")) for m in (a, b))
        return None if old == 0 else 100 * (new - old) / abs(old)


@dataclass
class FileResult:
    name: str
    status: str          # added, removed, renamed, changed or same
    diffs: list
    note: str = ""


def same(a, b):
    """Equal as text, or as plain numbers, so 10 and 10.0 are not a change. Codes like 007 stay text."""
    a, b = a.strip(), b.strip()
    if a == b:
        return True
    plain = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")
    return bool(plain.fullmatch(a) and plain.fullmatch(b)) and float(a) == float(b)


# ---------- tables

def table(text, sep):
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=sep) if any(c.strip() for c in r)]
    if not rows:
        return [], []
    head = [h.strip() for h in rows[0]]
    return head, [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows[1:]]


def pick_key(head_a, a, head_b, b):
    """The column that names each row: no repeats or blanks in either file, and the most names in common."""
    best, most = None, 0
    for col in head_a:
        if col not in head_b:
            continue
        x, y = [r[col].strip() for r in a], [r[col].strip() for r in b]
        if all(x) and all(y) and len(set(x)) == len(x) and len(set(y)) == len(y):
            shared = len(set(x) & set(y))
            if shared > most:
                best, most = col, shared
    return best


def compare_tables(name, old, new, key=None):
    sep = "\t" if name.lower().endswith(".tsv") else ","
    (ha, a), (hb, b) = table(old, sep), table(new, sep)
    if any(len(set(h)) != len(h) for h in (ha, hb)):
        return compare_text(name, old, new), "two columns share a name, so it was compared line by line"
    if key and (key not in ha or key not in hb):
        return compare_text(name, old, new), f"no column called {key}, so it was compared line by line"
    key = key or pick_key(ha, a, hb, b)
    if not key:
        return compare_text(name, old, new), "no column names each row, so it was compared line by line"
    A, B = ({r[key].strip(): r for r in rows} for rows in (a, b))
    if len(A) != len(a) or len(B) != len(b):
        return compare_text(name, old, new), f"{key} repeats, so it was compared line by line"
    show = lambda r: ", ".join(f"{c} {v}" for c, v in r.items() if c != key and v.strip())
    out = [Diff(name, "added", f"column {c}") for c in hb if c not in ha]
    out += [Diff(name, "removed", f"column {c}") for c in ha if c not in hb]
    out += [Diff(name, "added", k, new=show(r)) for k, r in B.items() if k not in A]
    out += [Diff(name, "removed", k, old=show(r)) for k, r in A.items() if k not in B]
    out += [Diff(name, "changed", f"{k}: {c}", r[c].strip(), B[k][c].strip())
            for k, r in A.items() if k in B for c in ha if c in hb and not same(r[c], B[k][c])]
    return out, f"rows matched by {key}"


# ---------- JSON

def flatten(value, path=""):
    if isinstance(value, dict) and value:
        for k, v in value.items():
            yield from flatten(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list) and value:
        names = None
        if all(isinstance(v, dict) for v in value):
            for field in ("id", "name", "key"):
                got = [str(v.get(field, "")) for v in value]
                if all(got) and len(set(got)) == len(got):
                    names = got
                    break
        elif not any(isinstance(v, (dict, list)) for v in value) and len({json.dumps(v) for v in value}) == len(value):
            names = [json.dumps(v, ensure_ascii=False) for v in value]      # a plain list: order does not matter
        for i, v in enumerate(value):
            yield from flatten(v, f"{path}[{names[i] if names else i}]")
    else:
        yield path or "(whole file)", json.dumps(value, ensure_ascii=False)


def compare_json(name, old, new):
    try:
        A, B = dict(flatten(json.loads(old))), dict(flatten(json.loads(new)))
    except ValueError:
        return compare_text(name, old, new), "not valid JSON, so it was compared line by line"
    out = [Diff(name, "added", k, new=v) for k, v in B.items() if k not in A]
    out += [Diff(name, "removed", k, old=v) for k, v in A.items() if k not in B]
    out += [Diff(name, "changed", k, v, B[k]) for k, v in A.items() if k in B and not same(v, B[k])]
    return out, ""


# ---------- text

def compare_text(name, old, new):
    a = [(i, l.strip()) for i, l in enumerate(old.splitlines(), 1) if l.strip()]
    b = [(i, l.strip()) for i, l in enumerate(new.splitlines(), 1) if l.strip()]
    gone, came = [], []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [l for _, l in a], [l for _, l in b], autojunk=False).get_opcodes():
        if op != "equal":
            gone += a[i1:i2]
            came += b[j1:j2]
    for item in list(gone):                                   # a line that only moved is not a change
        hit = next((c for c in came if c[1] == item[1]), None)
        if hit:
            gone.remove(item)
            came.remove(hit)
    pairs = []
    if len(gone) * len(came) <= MAX_PAIRS:
        for g in gone:
            for c in came:
                m = SequenceMatcher(None, g[1].split(), c[1].split(), autojunk=False)
                if m.real_quick_ratio() >= SIMILAR and m.ratio() >= SIMILAR:
                    pairs.append((-m.ratio(), abs(g[0] - c[0]), g, c))
    used, out = set(), []
    for _, _, g, c in sorted(pairs):
        if ("a", g[0]) not in used and ("b", c[0]) not in used:
            used |= {("a", g[0]), ("b", c[0])}
            out.append(Diff(name, "changed", f"line {c[0]}", g[1], c[1]))
    out.sort(key=lambda d: int(d.where.split()[1]))
    out += [Diff(name, "added", f"line {i}", new=l) for i, l in came if ("b", i) not in used]
    out += [Diff(name, "removed", f"line {i}", old=l) for i, l in gone if ("a", i) not in used]
    return out


def mark(old, new):
    """The words of a changed line as (word group, same / old / new) pieces."""
    a, b = re.findall(r"\S+\s*", old), re.findall(r"\S+\s*", new)
    out = []
    strip = lambda ws: [w.strip() for w in ws]
    for op, i1, i2, j1, j2 in SequenceMatcher(None, strip(a), strip(b), autojunk=False).get_opcodes():
        if op == "equal":
            out.append(("".join(b[j1:j2]), "same"))
        else:
            out += [(t, k) for t, k in (("".join(a[i1:i2]), "old"), ("".join(b[j1:j2]), "new")) if t]
    return out


# ---------- files and folders

def collect(path):
    path = Path(path)
    if path.is_file():
        return {path.name: path}
    if not path.is_dir():
        raise FileNotFoundError(f"no such file or folder: {path}")
    return {p.relative_to(path).as_posix(): p for p in sorted(path.rglob("*"))
            if p.is_file() and not p.is_symlink() and not any(x.startswith(".") for x in p.relative_to(path).parts)}


def compare_pair(name, a, b, key=None):
    if a == b:
        return [], ""
    if b"\0" in a or b"\0" in b:
        return [Diff(name, "changed", "whole file", f"{len(a):,} bytes", f"{len(b):,} bytes")], "not text, so only the size is shown"
    old, new = (x.decode("utf-8-sig", errors="replace") for x in (a, b))
    kind = name.lower().rsplit(".", 1)[-1]
    if kind in ("csv", "tsv"):
        return compare_tables(name, old, new, key)
    if kind == "json":
        return compare_json(name, old, new)
    return compare_text(name, old, new), ""


def compare(before, after, key=None):
    """Compare two files or two folders. Returns one FileResult per file."""
    A, B = collect(before), collect(after)
    if Path(before).is_file() and Path(after).is_file():      # two single files are a pair whatever they are called
        A = {next(iter(B)): next(iter(A.values()))}
    results = []
    for name in sorted(A.keys() & B.keys()):
        diffs, note = compare_pair(name, A[name].read_bytes(), B[name].read_bytes(), key)
        results.append(FileResult(name, "changed" if diffs else "same", diffs, note))
    gone, came = {n: p for n, p in A.items() if n not in B}, {n: p for n, p in B.items() if n not in A}
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    by_content = {digest(p): n for n, p in gone.items() if p.stat().st_size}
    for name, p in came.items():
        was = by_content.pop(digest(p), None)
        if was:
            del gone[was]
            results.append(FileResult(name, "renamed", [], f"was {was}"))
        else:
            results.append(FileResult(name, "added", []))
    results += [FileResult(n, "removed", []) for n in gone]
    return sorted(results, key=lambda r: r.name)


def biggest_first(diffs):
    """Added, then removed, then changed with the biggest moves first."""
    order = {"added": 0, "removed": 1, "changed": 2}
    return sorted(diffs, key=lambda d: (order[d.kind], -abs(d.percent) if d.percent is not None else 0))


def as_changes(results):
    """Number changes in tables as `Target: what OLD -> NEW` lines, which the impact steps can read."""
    out = []
    for r in results:
        if not r.note.startswith("rows matched by"):
            continue
        for d in r.diffs:
            a, b = NUMBER.match(d.old), NUMBER.match(d.new)
            if d.kind == "changed" and a and b and (a[1], a[3]) == (b[1], b[3]):
                target, what = d.where.rsplit(": ", 1)
                old, new = (m[2].replace(",", "").lstrip("+") for m in (a, b))
                out.append(f"{target.replace(':', ' -')}: {what} {old} -> {new}")
    return out
