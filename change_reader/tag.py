"""Step 2: say who or what each change affects.

A change either names one subject directly, or hits something shared that many subjects use.
For shared things, the domain file's rules turn the wording into a group.
"""


def group_for(change, domain):
    text = change.what.lower()
    for rule in domain["group_rules"]:                 # first match wins, so put specific rules first
        if any(word in text for word in rule["words"]):
            return rule["group"]
    return domain["default_group"]


def split(changes, domain):
    """Return (direct changes, shared changes, changes to something the domain file does not know)."""
    direct = [c for c in changes if c.target in domain["subjects"]]
    shared = [c for c in changes if c.target in domain["shared"]]
    known = set(domain["subjects"]) | set(domain["shared"])
    return direct, shared, [c for c in changes if c.target not in known]


def shared_report(shared, domain, list_length):
    """One row per shared change: group, direction, reach, and whether it is easy to miss."""
    easy = domain["easy_to_miss"]
    rows = []
    for c in shared:
        reach = domain["shared"][c.target]             # percent of cases that use it
        rows.append({
            "change": c, "group": group_for(c, domain), "helps": c.helps, "reach": reach,
            "easy_to_miss": bool(c.helps) and reach >= easy["min_reach"] and list_length >= easy["min_list_length"],
        })
    return sorted(rows, key=lambda r: (r["group"], not r["helps"], -r["reach"]))


def members(group, domain):
    return sorted(s for s, groups in domain["subjects"].items() if group in groups)
