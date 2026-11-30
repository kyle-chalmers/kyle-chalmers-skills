#!/usr/bin/env python3
"""Build a left to right, build order data pipeline diagram from a JSON spec. Standard library only.

  python3 scripts/build.py spec.json --out diagram.html   standalone page, light and dark
  python3 scripts/build.py spec.json --fragment           fragment for an inline widget tool
  python3 scripts/build.py --selftest                     check the validator against SKILL.md's example

The layout, CSS and line drawing live in ../template.html; this script validates the spec,
injects it, and for --out wraps it in a page with fallback values for the host CSS variables.
"""
import argparse
import copy
import datetime
import hashlib
import html
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
COLORS = ("purple", "teal", "coral", "pink", "blue", "amber")  # keep in step with RAIL in template.html
QUALIFIED = re.compile(r"^[^.\s]+\.[^.\s]+\.[^.\s]+$")
ID = re.compile(r"^[a-z][a-z0-9_]*$")
ALLOWED = {
    "spec": {"title", "as_of", "note", "keys", "tables", "target", "exclusions", "candidates"},
    "key": {"id", "label", "color"},
    "card": {"id", "name", "count", "object", "non_database", "raw", "note", "reads", "selected", "filter", "transform"},
    "target": {"name", "short", "object", "non_database", "note", "grain", "columns", "notes", "reads"},
    "read": {"from", "on"},
    "listed": {"name", "objects", "non_database", "note", "reason"},
}
# Fields from the old three-column layout, with how to convert each one.
TO_TABLES = 'move its cards into one "tables" list, give each card an "id", and turn each "uses" into "reads"'
OLD = {
    "spec": {"lookups": TO_TABLES, "sources": TO_TABLES},
    "key": {"from": 'drop it, because the reads now say where a key comes from'},
    "card": {"uses": 'replace it with "reads": one {"from": "<card id>", "on": "<key id>"} for each card this one joins to'},
}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{color-scheme:light dark;--surface-0:#FFFFFF;--surface-1:#F7F6F2;--text-primary:#1F1E1D;--text-secondary:#5F5E5A;--text-muted:#888780;--border:#D3D1C7;--border-strong:#B4B2A9;--text-accent:#185FA5;--bg-accent:#E6F1FB;--border-accent:#85B7EB;--font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme: dark){:root{--surface-0:#1F1E1D;--surface-1:#2C2C2A;--text-primary:#F1EFE8;--text-secondary:#B4B2A9;--text-muted:#888780;--border:#444441;--border-strong:#5F5E5A;--text-accent:#85B7EB;--bg-accent:#042C53;--border-accent:#185FA5}}
body{margin:0;padding:24px;background:var(--surface-0);color:var(--text-primary);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:16px;line-height:1.5}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
</style></head><body>
__FRAGMENT__
</body></html>
"""


def find_loop(graph):
    """Return the ids of one loop in the reads, first id repeated at the end, or None."""
    state, path = {}, []

    def visit(n):
        state[n], _ = "open", path.append(n)
        for m in graph.get(n, []):
            if state.get(m) == "open":
                return path[path.index(m):] + [m]
            if m not in state:
                found = visit(m)
                if found:
                    return found
        state[n], _ = "done", path.pop()
        return None

    for n in graph:
        if n not in state:
            found = visit(n)
            if found:
                return found
    return None


def reachable(graph, start):
    """Every id that start reads, directly or through other cards."""
    seen, todo = set(), list(graph.get(start, []))
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo.extend(graph.get(n, []))
    return seen


def validate(spec):
    """Return a list of plain-language errors; an empty list means the spec builds."""
    errs = []
    if not isinstance(spec, dict):
        return ["The spec must be a JSON object."]

    def unknown(obj, kind, where):
        old = OLD.get(kind, {})
        for f in sorted(set(obj) & set(old)):
            errs.append(f'{where}: "{f}" is from the old three-column layout. To convert, {old[f]}.')
        for f in sorted(set(obj) - ALLOWED[kind] - set(old)):
            errs.append(f'{where}: unknown field "{f}". Allowed: {", ".join(sorted(ALLOWED[kind]))}.')

    def text(obj, field, where, hint=""):
        v = obj.get(field)
        if isinstance(v, str) and v.strip():
            return True
        errs.append(f'{where}: "{field}" is missing or empty.{hint}')
        return False

    def qualified(name, item, where):
        if not item.get("non_database") and not (isinstance(name, str) and QUALIFIED.match(name.strip())):
            errs.append(f'{where}: "{name}" is not fully qualified as DATABASE.SCHEMA.TABLE. '
                        'For a file or API, add "non_database": "file" (or "API").')

    def items(field, required):
        v = spec.get(field)
        if v is None and not required:
            return []
        if not isinstance(v, list) or (required and not v):
            errs.append(f'"{field}" must be a {"non-empty " if required else ""}list.')
            return []
        bad = [i for i, x in enumerate(v) if not isinstance(x, dict)]
        for i in bad:
            errs.append(f"{field}[{i}]: must be an object.")
        return [(i, x) for i, x in enumerate(v) if isinstance(x, dict)]

    def where(field, i, x):
        return f'{field}[{i}] "{x.get("name") or x.get("id") or "?"}"'

    unknown(spec, "spec", "spec")
    text(spec, "title", "spec")
    if text(spec, "as_of", "spec"):
        try:
            # fromisoformat also takes week dates like 2026-W48-7 on Python 3.11+, so round-trip it.
            if datetime.date.fromisoformat(spec["as_of"]).isoformat() != spec["as_of"]:
                raise ValueError
        except ValueError:
            errs.append(f'spec: "as_of" must be a date as YYYY-MM-DD, got "{spec["as_of"]}".')

    keys = {}
    for i, k in items("keys", False):
        w = where("keys", i, k)
        unknown(k, "key", w)
        for f in ("id", "label", "color"):
            text(k, f, w)
        kid = k.get("id")
        if isinstance(kid, str) and kid:
            if not ID.match(kid):
                errs.append(f'{w}: "id" must be lowercase letters, digits and underscores.')
            if kid in keys:
                errs.append(f'{w}: key id "{kid}" is declared twice.')
            keys[kid] = k
        if k.get("color") and k.get("color") not in COLORS:
            errs.append(f'{w}: "color" must be one of {", ".join(COLORS)}.')
    seen = [k.get("color") for k in keys.values() if isinstance(k.get("color"), str)]
    for c in sorted({c for c in seen if seen.count(c) > 1 and c}):
        errs.append(f'keys: colour "{c}" is used by more than one key. Give each key its own colour.')

    def read_list(c, w, own):
        """Check one card's "reads"; return the usable ones as (from, on, where) tuples."""
        rs = c.get("reads", [])
        if not isinstance(rs, list):
            errs.append(f'{w}: "reads" must be a list of {{"from": "<card id>", "on": "<key id>"}}.')
            return []
        out = []
        for j, rd in enumerate(rs):
            rw = f"{w} reads[{j}]"
            if not isinstance(rd, dict):
                errs.append(f'{rw}: must be an object like {{"from": "<card id>", "on": "<key id>"}}.')
                continue
            unknown(rd, "read", rw)
            src, on = rd.get("from"), rd.get("on")
            if not (isinstance(src, str) and src.strip()):
                errs.append(f'{rw}: "from" is missing or empty.')
                continue
            if src == own:
                errs.append(f'{rw}: the target cannot read "target".' if own == "target" else f'{rw}: the card reads itself.')
                continue
            if "on" in rd and not isinstance(on, str):
                errs.append(f'{rw}: "on" must be one key id as text. For a join on several columns, '
                            'declare one combined key, such as "order id and ship date".')
                continue
            if "on" in rd and on not in keys:
                errs.append(f'{rw}: "on" is "{on}", which is not declared in "keys". '
                            'Leave "on" out when rows flow in without a key join.')
            if any(s == src and o == on for s, o, _ in out):
                errs.append(f'{rw}: reads "{src}"{f" on {on}" if on else ""} twice.')
                continue
            out.append((src, on, rw))
        return out

    cards, pending = {}, []
    for i, c in items("tables", True):
        w = where("tables", i, c)
        unknown(c, "card", w)
        for f in ("name", "selected", "transform"):
            text(c, f, w)
        text(c, "filter", w, ' State the filter applied, or write "none".')
        if text(c, "object", w):
            qualified(c["object"], c, w)
        raw = c.get("raw", [])
        for name in [raw] if isinstance(raw, str) else raw if isinstance(raw, list) else [None]:
            qualified(name, c, w + " raw")
        cid = c.get("id")
        if text(c, "id", w, " Every table needs one, so other cards can read it."):
            if not ID.match(cid) or cid == "target":
                errs.append(f'{w}: "id" must be lowercase letters, digits and underscores, and not "target".')
                cid = None
            elif cid in cards:
                errs.append(f'{w}: card id "{cid}" is used twice.')
                cid = None
            else:
                cards[cid] = c
        else:
            cid = None
        pending.append((cid, read_list(c, w, cid)))

    t = spec.get("target")
    if not isinstance(t, dict):
        errs.append('"target" is missing or not an object.')
    else:
        unknown(t, "target", "target")
        text(t, "name", "target")
        if text(t, "object", "target"):
            qualified(t["object"], t, "target")
        if not t.get("reads"):
            errs.append('target: "reads" is missing or empty. List each card the target is built from, '
                        'as {"from": "<card id>", "on": "<key id>"}.')
        pending.append(("target", read_list(t, "target", "target")))
        notes = t.get("notes", [])
        if not (isinstance(notes, list) and all(isinstance(n, str) and n.strip() for n in notes)):
            errs.append('target: "notes" must be a list of text lines, such as ["Rebuilt every night."].')
        cols = t.get("columns")
        if not isinstance(cols, list) or not cols:
            errs.append('target: "columns" must list each column as ["name", "a few words of meaning"].')
        else:
            for j, col in enumerate(cols):
                if not (isinstance(col, list) and len(col) == 2 and all(isinstance(s, str) and s.strip() for s in col)):
                    errs.append(f'target.columns[{j}]: must be ["name", "a few words of meaning"].')

    # The build graph: each card id (and "target") maps to the ids it reads.
    graph, used = {}, set()
    for cid, reads in pending:
        known = []
        for src, on, rw in reads:
            if on:
                used.add(on)
            if src in cards or src == "target":
                known.append(src)
            else:
                errs.append(f'{rw}: "from" is "{src}", which is not the id of any table, or "target".')
        if cid:
            graph[cid] = known
    for kid in keys:
        if kid not in used:
            errs.append(f'keys "{kid}": no read uses it. Add "on": "{kid}" to the reads that join on it, or drop the key.')

    loop = find_loop(graph)
    if loop:
        errs.append(f'The reads go round in a loop: {" reads ".join(chr(34) + x + chr(34) for x in loop)}. '
                    'A table cannot be built from itself, so remove one of these reads.')
    read_by_some_card = {src for srcs in graph.values() for src in srcs}
    for cid in cards:
        if cid not in read_by_some_card and "target" not in reachable(graph, cid):
            errs.append(f'tables "{cid}": nothing reads it, and it is not built from the target. '
                        'Add it to the "reads" of the card built from it, or leave the card out.')

    ex = spec.get("exclusions")
    if isinstance(ex, str) and ex.strip().lower() == "none considered":
        spec["exclusions"] = "none considered"
    elif not isinstance(ex, list) or not ex:
        errs.append('"exclusions" is missing or empty. List each whole source left out with its reason, '
                    'or write "exclusions": "none considered".')
    for field in ("exclusions", "candidates"):
        if field == "exclusions" and not isinstance(ex, list):
            continue
        for i, x in items(field, False):
            w = where(field, i, x)
            unknown(x, "listed", w)
            text(x, "name", w)
            if field == "exclusions":
                text(x, "reason", w)
            objs = x.get("objects")
            if not isinstance(objs, list) or not objs:
                errs.append(f'{w}: "objects" must list the stored object names.')
            else:
                for name in objs:
                    qualified(name, x, w)
    return errs


def render(spec):
    tpl = (SKILL_DIR / "template.html").read_text(encoding="utf-8")
    data = json.dumps(spec, ensure_ascii=False)
    data = data.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    # Each diagram gets its own element ids, so two fragments can share one page.
    tpl = tpl.replace("std-", "dd" + hashlib.sha1(data.encode()).hexdigest()[:8] + "-")
    return tpl.replace("__SPEC_JSON__", data)


def page(spec):
    return PAGE.replace("__TITLE__", html.escape(spec["title"])).replace("__FRAGMENT__", render(spec))


def selftest():
    md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    good = json.loads(re.search(r"```json\n(.*?)\n```", md, re.S).group(1))
    assert validate(copy.deepcopy(good)) == [], validate(copy.deepcopy(good))
    assert "__SPEC_JSON__" not in page(good) and "<!doctype html>" not in render(good)

    def run(mutate):
        s = copy.deepcopy(good)
        mutate(s)
        return validate(s)

    def bad(mutate, expect):
        errs = run(mutate)
        assert any(expect in e for e in errs), (expect, errs)

    def ok(mutate):
        errs = run(mutate)
        assert errs == [], errs

    # The example's second table must read something, so the read rules have a read to bend.
    first, reader = good["tables"][0]["id"], good["tables"][1]
    assert reader.get("reads"), "the SKILL.md example's second table should have reads"
    built_from_target = {"id": "export", "name": "Export", "object": "WAREHOUSE.EXPORTS.SUMMARY", "selected": "every column",
                         "filter": "none", "transform": "copied as is", "reads": [{"from": "target"}]}

    def tbl(s, i=1):
        return s["tables"][i]

    bad(lambda s: s["target"].pop("columns"), '"columns"')
    bad(lambda s: tbl(s).pop("selected"), '"selected" is missing')
    bad(lambda s: s.pop("title"), '"title" is missing')
    bad(lambda s: tbl(s).update(object="ORDERS"), "not fully qualified")
    bad(lambda s: tbl(s).update(raw=["PUBLIC.ORDERS"]), "not fully qualified")
    ok(lambda s: tbl(s).update(object="exports/orders.csv", raw=[], non_database="file"))
    bad(lambda s: tbl(s).pop("filter"), 'or write "none"')
    bad(lambda s: tbl(s).update(filter="  "), 'or write "none"')
    ok(lambda s: tbl(s).update(filter="none"))
    bad(lambda s: s.update(exclusions=[]), '"none considered"')
    bad(lambda s: s.pop("exclusions"), '"none considered"')
    ok(lambda s: s.update(exclusions="none considered"))
    bad(lambda s: s["exclusions"][0].pop("reason"), '"reason" is missing')
    bad(lambda s: tbl(s).update(filters="x"), 'unknown field "filters"')
    # tables and ids
    bad(lambda s: s.pop("tables"), '"tables" must be a non-empty list')
    bad(lambda s: s.update(tables=[]), '"tables" must be a non-empty list')
    bad(lambda s: tbl(s, 0).pop("id"), '"id" is missing')
    bad(lambda s: tbl(s).update(id=first), "is used twice")
    bad(lambda s: tbl(s, 0).update(id="target"), 'and not "target"')
    # reads
    bad(lambda s: tbl(s)["reads"][0].update(via="x"), 'unknown field "via"')
    bad(lambda s: tbl(s)["reads"].append({"from": "nowhere"}), "not the id of any table")
    bad(lambda s: tbl(s)["reads"].append({"from": tbl(s)["id"]}), "the card reads itself")
    bad(lambda s: tbl(s)["reads"][0].update(on="nope"), 'not declared in "keys"')
    bad(lambda s: tbl(s)["reads"].append(dict(tbl(s)["reads"][0])), "twice")
    bad(lambda s: s["target"].pop("reads"), 'target: "reads" is missing')
    bad(lambda s: s["target"]["reads"].append({"from": "target"}), 'cannot read "target"')
    bad(lambda s: tbl(s, 0).setdefault("reads", []).append({"from": tbl(s)["id"]}), "go round in a loop")
    bad(lambda s: s["tables"].append(dict(tbl(s, 0), id="spare")), "nothing reads it")
    bad(lambda s: s["keys"].append({"id": "spare", "label": "spare id", "color": "amber"}), "no read uses it")
    ok(lambda s: s["tables"].append(copy.deepcopy(built_from_target)))
    ok(lambda s: s["target"]["reads"].append({"from": first}))
    # fields from the old three-column layout
    bad(lambda s: s.update(lookups=[]), '"lookups" is from the old three-column layout')
    bad(lambda s: s.update(sources=[]), '"sources" is from the old three-column layout')
    bad(lambda s: tbl(s).update(uses=["x"]), '"uses" is from the old three-column layout')
    bad(lambda s: s["keys"][0].update({"from": first}), '"from" is from the old three-column layout')
    bad(lambda s: tbl(s)["reads"][0].update(on=["account"]), '"on" must be one key id as text')
    bad(lambda s: s["keys"][0].update(color=["teal"]), '"color" must be one of')
    bad(lambda s: s["target"].update(notes="Rebuilt every night."), '"notes" must be a list')
    ok(lambda s: s["target"].update(notes=["Rebuilt every night."]))
    bad(lambda s: s.update(as_of="2026-W48-7"), 'must be a date as YYYY-MM-DD')
    two = render(good) + render(dict(good, title="Second"))
    assert len(set(re.findall(r'id="(dd[0-9a-f]{8})-spec"', two))) == 2, "two fragments must not share ids"
    print("selftest passed: SKILL.md example builds and every validator rule fires")


def main():
    ap = argparse.ArgumentParser(description="Build a build order data pipeline diagram from a JSON spec.")
    ap.add_argument("spec", nargs="?", help="path to the JSON spec")
    ap.add_argument("--out", help="write a standalone HTML page here")
    ap.add_argument("--fragment", action="store_true", help="print the inline widget fragment to stdout")
    ap.add_argument("--selftest", action="store_true", help="check the validator and exit")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.spec or not (a.out or a.fragment):
        ap.error("give a spec path and --out FILE, --fragment, or both")
    try:
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.exit(f"Cannot read {a.spec}: {exc}")
    if a.out and Path(a.out).exists() and Path(a.out).samefile(a.spec):
        sys.exit(f"--out {a.out} is the spec itself; writing there would replace it. Choose another path.")
    errs = validate(spec)
    if errs:
        sys.exit(f"{a.spec} has {len(errs)} problem(s), nothing was built:\n- " + "\n- ".join(errs))
    if a.out:
        Path(a.out).write_text(page(spec), encoding="utf-8")
        print(f"wrote {a.out}", file=sys.stderr)
    if a.fragment:
        sys.stdout.write(render(spec))


if __name__ == "__main__":
    main()
