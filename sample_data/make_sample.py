"""Builds the made-up sample. The game, characters, items and numbers are all invented.

The outcomes are generated so that harmful changes matter and helpful ones barely do. That mirrors what the
real test found, so the sample shows how the tool works. It is NOT evidence that the tool works.
"""
import csv
import json
import random
from pathlib import Path

HERE = Path(__file__).parent
rng = random.Random(20)
NAMES = ("Alder Brisk Cobble Dapple Ember Fennick Gable Hollis Isolde Jasper Kestrel Lumen Marrow Nettle Orla "
         "Pike Quill Rook Sable Tamsin Umber Vesper Wick Yarrow").split()
GROUPS = ["fast attackers", "heavy hitters", "casters"]
SHARED = {"Oak Charm": 31, "Swift Gloves": 27, "Ember Ring": 24, "Iron Vest": 22, "Focus Stone": 18, "Long Bow": 14,
          "Quick Draught": 12, "Storm Rod": 9, "Glass Edge": 6, "Heavy Maul": 5, "Tide Lens": 4, "Thorn Cloak": 3}
SKILL = ["skill damage", "health", "skill cooldown", "move speed"]
ITEM = [("attack speed", 20), ("weapon damage", 15), ("spell power", 10), ("cooldown", 30), ("health", 80)]

subjects = {n: sorted(rng.sample(GROUPS, rng.choice([1, 1, 2]))) for n in NAMES}
domain = {
    "about": "Made-up game, for the sample only.",
    "lower_is_better": ["cooldown"], "lower_is_better_except": ["cooldown reduction"],
    "group_rules": [{"words": ["attack speed"], "group": "fast attackers"},
                    {"words": ["weapon damage"], "group": "heavy hitters"},
                    {"words": ["spell", "skill"], "group": "casters"}],
    "default_group": "everyone",
    "subjects": subjects, "shared": SHARED,
    "easy_to_miss": {"min_reach": 10, "min_list_length": 20},
}
(HERE / "domain.json").write_text(json.dumps(domain, indent=2) + "\n", encoding="utf-8")


def line(target, what, base, up):
    new = base * (1 + (0.1 if up else -0.1) * rng.choice([1, 2]))
    return f"{target}: {what} {base:g} -> {new:g}"


for season in ["spring", "autumn"]:
    lines, net = [f"# Made-up {season} patch notes for a made-up game"], {n: 0 for n in NAMES}
    for n in rng.sample(NAMES, 15):
        good = rng.random() < 0.5
        for what in rng.sample(SKILL, rng.choice([1, 2, 3])):
            lines.append(line(n, what, {"skill cooldown": 20, "health": 600, "move speed": 7}.get(what, 80),
                              good != (what == "skill cooldown")))
            net[n] += 1 if good else -1
    for item in rng.sample(sorted(SHARED), 7):
        what, base = rng.choice(ITEM)
        lines.append(line(item, what, base, rng.random() < 0.6))
    (HERE / f"{season}_changes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(HERE / f"{season}_outcomes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["subject", "before", "after"])
        for n in NAMES:
            before = rng.gauss(50, 3)
            effect = 0.9 * net[n] if net[n] < 0 else 0.1 * net[n]
            w.writerow([n, f"{before:.1f}", f"{before + effect + rng.gauss(0.4, 0.8):.1f}"])
