"""Step 4: grade the calls once the real outcomes are in.

A call is right when the subject lands on the predicted side of the middle subject. The middle is used
instead of zero because everyone can drift together, for example when a gain for one is a loss for another.
"""
import csv
import math
import random
from statistics import mean, median


def load_outcomes(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {row["subject"]: float(row["after"]) - float(row["before"]) for row in csv.DictReader(f)}


def _ranks(values):
    order = sorted(range(len(values)), key=values.__getitem__)
    out, i = [0.0] * len(values), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in order[i:j + 1]:
            out[k] = (i + j) / 2
        i = j + 1
    return out


def rank_correlation(x, y):
    a, b = _ranks(x), _ranks(y)
    ma, mb = mean(a), mean(b)
    top = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    bottom = math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))
    return top / bottom if bottom else 0.0


def grade(scores, outcomes, shuffles=5000, seed=1):
    if set(scores) != set(outcomes):
        raise ValueError(f"subjects do not match: {sorted(set(scores) ^ set(outcomes))}")
    names = sorted(scores)
    x, y = [scores[n] for n in names], [outcomes[n] for n in names]
    mid, real = median(y), rank_correlation(x, y)
    rng, z, beat = random.Random(seed), y[:], 0
    for _ in range(shuffles):
        rng.shuffle(z)
        beat += rank_correlation(x, z) >= real - 1e-12
    hurt, helped = [n for n in names if scores[n] < 0], [n for n in names if scores[n] > 0]
    return {
        "harm_right": sum(outcomes[n] < mid for n in hurt), "harm_calls": len(hurt),
        "help_right": sum(outcomes[n] > mid for n in helped), "help_calls": len(helped),
        "rank_correlation": real, "chance": (beat + 1) / (shuffles + 1),
    }
