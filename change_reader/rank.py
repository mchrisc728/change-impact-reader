"""Step 3: rank the likely impact on each subject.

The score is the number of helpful changes minus the number of harmful ones, held between -5 and 5,
because a long list of small edits is not proportionally stronger. It is simple on purpose.
"""
from collections import Counter

CAP = 5


def score(direct, subjects):
    net = Counter({s: 0 for s in subjects})
    for c in direct:
        if c.helps is not None:
            net[c.target] += 1 if c.helps else -1
    return {s: max(-CAP, min(CAP, n)) for s, n in net.items()}


def ranked(scores):
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
