#!/usr/bin/env python3
"""Read-only inspector for exported Automa workflow files.

  python3 -I automa_check.py summary FILE   print the workflow as a readable graph
  python3 -I automa_check.py check   FILE   validate it; exit 1 if any FAIL

Never modifies FILE. Run with -I so the current directory is not imported from.
"""
import json
import re
import sys

SECRET_KEY = re.compile(r"(token|secret|password|passwd|api[_-]?key|authorization|cookie)", re.I)
SECRET_VALUE = re.compile(r"(Bearer\s+[A-Za-z0-9._-]{12,}|sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})")
PARSEINT = re.compile(r"parseInt\s*\(.*,\s*['\"]?(\d+)['\"]?\s*\)")  # per line; .* lets nested calls inside the argument through


def load(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    return json.loads(raw.decode("utf-8-sig"))


def graph(d):
    flow = d.get("drawflow") or {}
    return flow.get("nodes") or [], flow.get("edges") or []


def walk(obj, path=""):
    """Yield (path, key, value) for every scalar in a nested structure."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}" if path else k)
            if not isinstance(v, (dict, list)):
                yield path, k, v
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


def describe(n):
    data = n.get("data") or {}
    bits = []
    for key in ("url", "selector", "attributeName", "time", "range", "type", "action"):
        if data.get(key) not in (None, "", False):
            bits.append(f"{key}={data[key]!r}")
    if data.get("multiple"):
        bits.append("multiple")
    if data.get("saveData") and data.get("dataColumn"):
        bits.append(f"->column {data['dataColumn']}")
    if n.get("label") == "javascript-code":
        bits.append(f"code={len(data.get('code') or '')} chars")
    return " ".join(bits)


def cmd_summary(path):
    d = load(path)
    nodes, edges = graph(d)
    byid = {n["id"]: n for n in nodes}
    print(f"name: {d.get('name')!r}  extVersion: {d.get('extVersion')}  blocks: {len(nodes)}  edges: {len(edges)}")
    print("table columns:")
    for c in d.get("table") or []:
        print(f"  {c.get('id')}  {c.get('name')}  ({c.get('type')})")
    print("blocks:")
    for n in nodes:
        data = n.get("data") or {}
        off = " [DISABLED]" if data.get("disableBlock") else ""
        print(f"  {n['id']}  {n.get('label')}{off}  {data.get('description') or ''}  {describe(n)}")
    print("connections:")
    for e in edges:
        s, t = byid.get(e.get("source")), byid.get(e.get("target"))
        sh = (e.get("sourceHandle") or "").replace(str(e.get("source")) + "-output-", "")
        sl = s.get("label") if s else "?"
        tl = t.get("label") if t else "?"
        print(f"  {e.get('source')} ({sl}) --[{sh}]--> {e.get('target')} ({tl})")
    return 0


def cmd_check(path):
    fails, warns, infos = [], [], []
    try:
        d = load(path)
    except (OSError, ValueError) as exc:
        print(f"FAIL  cannot read as JSON: {exc}")
        return 1
    if not isinstance(d, dict):
        print("FAIL  top level is not an object")
        return 1

    for key in ("name", "drawflow", "table", "settings"):
        if key not in d:
            fails.append(f"missing top-level key {key!r}")
    nodes, edges = graph(d)
    if not nodes:
        fails.append("no blocks found under drawflow.nodes")

    ids = [n.get("id") for n in nodes]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        fails.append(f"duplicate block ids: {dup}")
    byid = {n.get("id"): n for n in nodes}

    triggers = [n for n in nodes if n.get("label") == "trigger"]
    if len(triggers) != 1:
        fails.append(f"expected exactly 1 trigger block, found {len(triggers)}")

    cols = d.get("table") or []
    col_ids = [c.get("id") for c in cols]
    col_names = [c.get("name") for c in cols]
    if len(set(col_ids)) != len(col_ids):
        fails.append("duplicate table column ids")
    if len(set(col_names)) != len(col_names):
        warns.append("duplicate table column names")

    out_of = {}
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s not in byid:
            fails.append(f"edge from unknown block {s!r}")
            continue
        if t not in byid:
            fails.append(f"edge to unknown block {t!r}")
            continue
        sh, th = e.get("sourceHandle") or "", e.get("targetHandle") or ""
        if not sh.startswith(f"{s}-output-"):
            fails.append(f"edge {s}->{t}: sourceHandle {sh!r} does not belong to {s}")
        if not th.startswith(f"{t}-input-"):
            fails.append(f"edge {s}->{t}: targetHandle {th!r} does not belong to {t}")
        out_of.setdefault(s, []).append(e)

    # conditions: handle must name an existing path id or 'fallback'
    for n in nodes:
        if n.get("label") != "conditions":
            continue
        paths = {p.get("id") for p in (n.get("data") or {}).get("conditions") or []}
        used = set()
        for e in out_of.get(n["id"], []):
            suffix = (e.get("sourceHandle") or "")[len(n["id"]) + len("-output-"):]
            used.add(suffix)
            if suffix != "fallback" and suffix not in paths:
                fails.append(f"conditions {n['id']}: edge uses unknown path id {suffix!r}")
        if "fallback" not in used:
            warns.append(f"conditions {n['id']}: fallback output not connected (run ends or stalls when no path matches)")
        for p in paths - used:
            warns.append(f"conditions {n['id']}: path {p} has no outgoing edge")

    # reachability from the trigger
    if len(triggers) == 1:
        seen, stack = set(), [triggers[0]["id"]]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(e["target"] for e in out_of.get(cur, []) if e.get("target") in byid)
        for n in nodes:
            if n["id"] not in seen and not (n.get("data") or {}).get("disableBlock"):
                warns.append(f"block {n['id']} ({n.get('label')}) is not reachable from the trigger")

    # column references
    for n in nodes:
        data = n.get("data") or {}
        for key in ("dataColumn", "extraRowDataColumn"):
            v = data.get(key)
            if v and v not in col_ids:
                fails.append(f"block {n['id']} ({n.get('label')}): {key}={v!r} is not a table column id")
        if data.get("saveData") and data.get("label") != "google-sheets" and n.get("label") in ("attribute-value", "get-text") and not data.get("dataColumn"):
            warns.append(f"block {n['id']} ({n.get('label')}): saveData is on but no dataColumn is chosen")

    # javascript blocks
    for n in nodes:
        if n.get("label") != "javascript-code":
            continue
        code = (n.get("data") or {}).get("code") or ""
        if "automaNextBlock" not in code:
            fails.append(f"javascript block {n['id']}: never calls automaNextBlock(), so the workflow will hang on it")
        for line in code.splitlines():
            for m in PARSEINT.finditer(line):
                if m.group(1) != "10":
                    warns.append(f"javascript block {n['id']}: parseInt radix {m.group(1)} (expected 10)")

    # loops without any waiting
    cycle_nodes = find_cycle_nodes(byid, out_of)
    if cycle_nodes:
        waits = any(byid[i].get("label") == "delay"
                    or (byid[i].get("data") or {}).get("waitForSelector") for i in cycle_nodes)
        if not waits:
            warns.append("a loop exists but no block in it waits (delay or wait-for-selector)")
        if not any(byid[i].get("label") in ("conditions", "loop-breakpoint", "repeat-task", "while-loop")
                   for i in cycle_nodes):
            warns.append("a loop exists with no Conditions/loop block inside it; nothing may stop it")
        infos.append(f"loop detected through {len(cycle_nodes)} block(s)")

    # secrets
    token = (d.get("settings") or {}).get("aipowerToken")
    if token:
        fails.append("settings.aipowerToken is not empty")
    for where, key, value in walk({k: v for k, v in d.items() if k != "drawflow"}):
        if isinstance(value, str) and value and SECRET_KEY.search(key) and key != "aipowerToken":
            fails.append(f"{where or '(top)'}.{key} looks like a secret and is not empty")
    for n in nodes:
        for where, key, value in walk(n.get("data") or {}, f"block {n.get('id')}"):
            if isinstance(value, str) and SECRET_VALUE.search(value):
                fails.append(f"{where}.{key} contains something that looks like a credential")
            elif isinstance(value, str) and value and SECRET_KEY.search(key) and key not in ("description",):
                warns.append(f"{where}.{key}: field name suggests a secret; check it is not one")

    # google sheets hygiene
    for n in nodes:
        if n.get("label") != "google-sheets":
            continue
        data = n.get("data") or {}
        if data.get("type") == "append" and data.get("keysAsFirstRow"):
            warns.append(f"google-sheets {n['id']}: keysAsFirstRow is on, so the column names are appended as a row on every run")
        if data.get("spreadsheetId"):
            infos.append(f"google-sheets {n['id']}: spreadsheetId is stored in the file; move it to global data if the repo is shared")

    # globalData must be a JSON string
    gd = d.get("globalData")
    if gd is not None:
        if not isinstance(gd, str):
            fails.append("globalData is not a string")
        else:
            try:
                json.loads(gd)
            except ValueError:
                fails.append("globalData is not valid JSON text")

    if triggers and (triggers[0].get("data") or {}).get("type") == "manual":
        infos.append("trigger type is manual: the workflow is not scheduled")

    for m in fails:
        print("FAIL ", m)
    for m in warns:
        print("WARN ", m)
    for m in infos:
        print("INFO ", m)
    print(f"checked {len(nodes)} blocks, {len(edges)} edges: {len(fails)} FAIL, {len(warns)} WARN")
    return 1 if fails else 0


def find_cycle_nodes(byid, out_of):
    """Blocks that sit on a cycle (strongly connected components of size > 1, or self loops)."""
    index, low, on, stack, comps = {}, {}, set(), [], []
    counter = [0]

    def strong(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for e in out_of.get(v, []):
            w = e.get("target")
            if w not in byid:
                continue
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            comps.append(comp)

    sys.setrecursionlimit(10000)
    for v in byid:
        if v not in index:
            strong(v)
    result = set()
    for comp in comps:
        if len(comp) > 1 or any(e.get("target") == comp[0] for e in out_of.get(comp[0], [])):
            result.update(comp)
    return result


def main(argv):
    if len(argv) != 3 or argv[1] not in ("summary", "check"):
        print(__doc__)
        return 2
    return cmd_summary(argv[2]) if argv[1] == "summary" else cmd_check(argv[2])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
