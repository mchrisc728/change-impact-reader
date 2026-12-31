"""A domain file holds everything that is specific to one kind of change list. See README, "Use it on something else"."""
import json

NEEDED = ["lower_is_better", "group_rules", "default_group", "subjects", "shared", "easy_to_miss"]


def load_domain(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    missing = [k for k in NEEDED if k not in d]
    if missing:
        raise ValueError(f"domain file is missing: {', '.join(missing)}")
    return d
