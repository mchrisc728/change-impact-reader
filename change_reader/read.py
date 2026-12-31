"""Step 1: read a list of changes.

One change per line:   Target: what changed OLD -> NEW
Blank lines and lines that start with # are skipped. A line that does not fit is reported, never guessed at.
"""
import re
from dataclasses import dataclass

LINE = re.compile(r"^(?P<target>[^:]+):\s*(?P<what>.+?)\s+(?P<old>-?\d+(?:\.\d+)?)\S*\s*->\s*(?P<new>-?\d+(?:\.\d+)?)\S*$")


@dataclass(frozen=True)
class Change:
    target: str
    what: str
    old: float
    new: float
    helps: bool | None          # None means the value did not move

    @property
    def percent(self):
        return None if self.old == 0 else 100 * (self.new - self.old) / abs(self.old)

    def __str__(self):
        return f"{self.target}: {self.what} {self.old:g} -> {self.new:g}"


def lower_is_better(what, domain):
    text = what.lower()
    return (any(w in text for w in domain["lower_is_better"])
            and not any(w in text for w in domain.get("lower_is_better_except", [])))


def read_changes(text, domain):
    """Return (changes, lines that could not be read)."""
    changes, unread = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            unread.append(line)
            continue
        old, new = float(m["old"]), float(m["new"])
        helps = None if old == new else (new > old) != lower_is_better(m["what"], domain)
        changes.append(Change(m["target"].strip(), m["what"], old, new, helps))
    return changes, unread
