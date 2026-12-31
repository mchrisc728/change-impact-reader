"""Show a comparison as plain text or as one HTML page."""
from html import escape

from .compare import biggest_first, mark

SIGN = {"added": "+", "removed": "-", "changed": "~"}


def counts(results):
    d = [x for r in results for x in r.diffs]
    n = lambda k: sum(x.kind == k for x in d)
    f = lambda k: sum(r.status == k for r in results)
    files = ", ".join(f"{f(k)} {k}" for k in ("changed", "added", "removed", "renamed", "same") if f(k)) or "none"
    return f"Files: {files}", f"Inside them: {n('added')} added, {n('removed')} removed, {n('changed')} changed"


def size(d):
    return "" if d.percent is None else f"{d.percent:+.0f}%" if abs(d.percent) >= 1 else f"{d.percent:+.1f}%"


def is_line(d):
    return d.where.startswith("line ")


def as_text(results, top=20):
    out = list(counts(results))
    for r in results:
        if r.status == "same":
            continue
        out.append(f"\n{r.name}: {r.status}" + (f" ({r.note})" if r.note else ""))
        rows = biggest_first(r.diffs)
        for d in rows[:top] if top else rows:
            if d.kind != "changed":
                out.append(f"  {SIGN[d.kind]} {d.where}  {d.new or d.old}".rstrip())
            elif is_line(d):
                words = "".join({"same": t, "old": f"[-{t.strip()}-] ", "new": f"{{+{t.strip()}+}} "}[k] for t, k in mark(d.old, d.new))
                out.append(f"  ~ {d.where}  {words.strip()}")
            else:
                out.append(f"  ~ {d.where}  {d.old or '(blank)'} -> {d.new or '(blank)'}" + (f"  ({size(d)})" if size(d) else ""))
        if top and len(rows) > top:
            out.append(f"  and {len(rows) - top} more")
    return "\n".join(out)


CSS = """:root{color-scheme:light dark}*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:auto;padding:24px 16px;
background:light-dark(#fff,#15171a);color:light-dark(#1b1d20,#eceef0)}h1{font-size:28px;margin:0 0 4px}h2{font-size:20px;margin:30px 0 4px;overflow-wrap:anywhere}
small,.w{color:light-dark(#5b6168,#a5abb2)}ul{list-style:none;margin:0;padding:0}li{display:grid;grid-template-columns:90px minmax(0,1fr) auto;gap:2px 12px;padding:7px 8px;
border-bottom:1px solid light-dark(#e2e5e8,#33383d);overflow-wrap:anywhere}ins,del{text-decoration:none;border-radius:3px;padding:0 3px}
ins{background:light-dark(#c9f0d4,#1d5130)}del{background:light-dark(#fbd3cf,#6b2620);text-decoration:line-through}b{font-weight:600}
@media(max-width:600px){li{grid-template-columns:1fr}}"""


def as_html(results, title="What changed"):
    e = escape
    out = [f"<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
           f"<title>{e(title)}</title><style>{CSS}</style><h1>{e(title)}</h1><p>{'<br>'.join(map(e, counts(results)))}</p>"]
    for r in results:
        if r.status == "same":
            continue
        out.append(f"<h2>{e(r.name)}</h2><small>{e(r.status)}{', ' + e(r.note) if r.note else ''}</small><ul>")
        for d in biggest_first(r.diffs):
            if d.kind == "added":
                body = f"<b>{e(d.where)}</b> <ins>{e(d.new or d.where)}</ins>"
            elif d.kind == "removed":
                body = f"<b>{e(d.where)}</b> <del>{e(d.old or d.where)}</del>"
            elif is_line(d):
                body = f"<b>{e(d.where)}</b> " + " ".join(
                    {"same": e(t), "old": f"<del>{e(t.strip())}</del>", "new": f"<ins>{e(t.strip())}</ins>"}[k] for t, k in mark(d.old, d.new))
            else:
                body = f"<b>{e(d.where)}</b> <del>{e(d.old or '(blank)')}</del> <ins>{e(d.new or '(blank)')}</ins>"
            out.append(f"<li><span class=w>{d.kind.capitalize()}</span><span>{body}</span><span>{size(d)}</span></li>")
        out.append("</ul>")
    out.append("<h2>Not changed</h2><p>" + (", ".join(e(r.name) for r in results if r.status == "same") or "None") + "</p></html>")
    return "\n".join(out)
