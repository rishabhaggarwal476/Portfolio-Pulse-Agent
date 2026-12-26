"""Custom metrics and formula changes. Formulas are validated before they are saved and recalculated every period."""
import ast
from core import DEFS, INPUTS, Engine, FormulaError, metric_name, names_in, now, parse, shift, slug

MONEY_SCALES = {"thousand": 1e3, "lakh": 1e5, "crore": 1e7, "million": 1e6, "billion": 1e9, "unit": 1, "₹": 1, "₹ thousand": 1e3, "₹ lakh": 1e5, "₹ crore": 1e7}


def company_defs(store, cid):
    d = dict(DEFS)
    for r in store.rows("definitions", company_id=cid):
        if r["origin"] == "Custom" and r["active"] not in (False, "FALSE"):
            d[r["metric_id"]] = dict(name=r["name"], cat=r["category"] or "Custom", unit=r["unit"], dir=r["direction"] or "up", formula=str(r["formula"]).strip(), desc=r["description"] or "", note=r["note"] or "", custom=True)
    return versioned(d, store.rows("formulas", company_id=cid))


def versioned(d, rows):
    """Lay a company's formula versions over the dictionary. The default stays available as base."""
    by = {}
    for r in sorted(rows, key=lambda r: int(r["version"])): by.setdefault(r["metric_id"], []).append(r)
    for mid, rs in by.items():
        if mid not in d: continue
        b = d[mid]["formula"]; vs = [{"from": str(r["effective_from"] or ""), "formula": str(r["formula"]).strip(), **{k: r[k] for k in ("name", "note") if r.get(k)}} for r in rs]
        d[mid] = {**d[mid], "base": b, "formula": vs[-1]["formula"], "versions": vs, "base_name": d[mid]["name"], "base_note": d[mid].get("note") or ""}
    return d


def check(engine, formula, periods):
    """Validate a formula and return its history, or say what is missing."""
    unknown = [n for n in names_in(formula) if n not in engine.defs and n not in engine.inputs and n not in INPUTS]
    if unknown: raise FormulaError("Unknown metric: " + ", ".join(sorted(unknown)))
    need = sorted({m for n in names_in(formula) for m in (engine.missing(n, periods[-1]) if engine.val(n, periods[-1]) is None else ())}) if periods else []
    return {p: engine.expr(formula, p) for p in periods}, need


def create(store, engine, cid, name, formula, unit, direction="up", description="", periods=(), by="agent"):
    mid = "c_" + slug(name)
    if formula and mid in names_in(formula): raise FormulaError("A metric cannot refer to itself")
    hist, need = check(engine, formula, list(periods))
    row = store.one("definitions", company_id=cid, metric_id=mid)
    kw = dict(name=name, category="Custom", unit=unit, direction=direction, formula=formula, description=description or name, note="", origin="Custom", active=True)
    if row: store.update("definitions", row, by=by, **kw)
    else: store.add("definitions", definition_id=f"{cid}|{mid}", company_id=cid, metric_id=mid, updated_by=by, **kw)
    return mid, hist, need


# ---------- changing a formula ----------
def dims(n, unit):
    """Follow money and days through a formula. Returns (money, days), or None for a plain number."""
    if isinstance(n, ast.Constant): return None
    if isinstance(n, ast.Name): u = unit(n.id); return (1, 0) if u in ("money", "unit_money") else (0, 1) if u == "days" else (0, 0)
    if isinstance(n, ast.UnaryOp): return dims(n.operand, unit)
    if isinstance(n, ast.BinOp):
        a, b = dims(n.left, unit), dims(n.right, unit)
        if isinstance(n.op, (ast.Add, ast.Sub)):
            if a is not None and b is not None and a != b: raise FormulaError("Units do not match: it adds or subtracts " + " and ".join(kind(x) for x in (a, b)))
            return a if a is not None else b
        if a is None and b is None: return None
        a, b = a or (0, 0), b or (0, 0); s = 1 if isinstance(n.op, ast.Mult) else -1; return (a[0] + s * b[0], a[1] + s * b[1])
    f, a = n.func.id, n.args
    if f == "days": return (0, 1)
    if f in ("growth", "cagr"): dims(a[0], unit); return (0, 0)
    if f == "months": return (0, 0)
    ds = [x for x in (dims(z, unit) for z in (a if f in ("first", "min", "max") else a[:1])) if x is not None]
    if any(x != ds[0] for x in ds): raise FormulaError("Units do not match: it chooses between " + " and ".join(kind(x) for x in dict.fromkeys(ds)))
    return ds[0] if ds else None


def kind(d): return {(1, 0): "money", (0, 1): "days", (0, 0): "a plain number"}.get(d, "mixed units")


def loop(defs, mid, names):
    """The chain by which a formula would come back to itself, if any."""
    every = lambda m: set().union(*(names_in(f) for f in {defs[m]["formula"], defs[m].get("base") or defs[m]["formula"], *(v["formula"] for v in defs[m].get("versions") or [])})) if m in defs else set()
    todo, seen = [(n, [n]) for n in sorted(names)], set()
    while todo:
        n, path = todo.pop()
        if n == mid: return path
        if n in seen: continue
        seen.add(n); todo += [(x, path + [x]) for x in sorted(every(n))]
    return None


def why(e, n, p, name):
    """The first reason a formula has no result for a month."""
    if isinstance(n, ast.Constant): return None
    if isinstance(n, ast.Name): return None if n.id == "cu" or e.val(n.id, p) is not None else f"{name(n.id)} is not available"
    if isinstance(n, ast.UnaryOp): return why(e, n.operand, p, name)
    if isinstance(n, ast.BinOp):
        r = why(e, n.left, p, name) or why(e, n.right, p, name)
        return r or ("it divides by zero" if isinstance(n.op, ast.Div) and e.ev(n.right, p) == 0 else None)
    if e.ev(n, p) is not None: return None
    f, a = n.func.id, n.args
    if f == "pos": return why(e, a[0], p, name) or "a value that must be positive is zero or negative"
    if f in ("prev", "avg", "sum", "prevavg", "growth", "cagr"): return "there is not enough history" if e.ev(a[0], p) is not None and f != "avg" else why(e, a[0], p, name) or "there is not enough history"
    return next((r for x in a if (r := why(e, x, p, name))), "an input is missing")


def preview(store, comp, mid, formula, start, ps, inputs, fresh=None):
    """What a change would do, without saving it: errors, warnings, both results for each month, and the other measures that move."""
    cid = comp["company_id"]; defs = company_defs(store, cid); cu = SCALES()[comp["scale"]]; e = Engine(inputs, dict(defs), cu)
    if fresh: defs[mid] = dict(name=fresh["name"], cat="Custom", unit=fresh["unit"], dir="up", formula=formula, desc="", custom=True)
    name = lambda m: metric_name(m, comp, defs); out = dict(errors=[], warnings=[], history=[], dependents=[])
    if mid not in defs: out["errors"].append("Only calculated metrics have a formula. Reported figures come from the MIS."); return out
    try:
        names = names_in(formula); tree = parse(formula)
        bad = sorted(n for n in names if n not in defs and n not in inputs and n not in INPUTS)
        if bad: raise FormulaError("Unknown metric: " + ", ".join(bad))
        if not names: raise FormulaError("The formula does not use any metric")
        ring = loop(defs, mid, names)
        if ring: raise FormulaError("Circular: " + " uses ".join(name(x) for x in [mid, *ring]))
        got, want = dims(tree, lambda n: (defs.get(n) or INPUTS.get(n) or {}).get("unit")), {"money": (1, 0), "unit_money": (1, 0), "days": (0, 1)}.get(defs[mid]["unit"], (0, 0))
        if got != want and not str(defs[mid]["unit"]).startswith("custom:"): raise FormulaError(f"Wrong unit: the result is {kind(got)}, but {name(mid)} is {kind(want)}")
    except FormulaError as x: out["errors"].append(str(x)); return out
    rows = [r for r in store.rows("formulas", company_id=cid)]; new = dict(metric_id=mid, version=1 + max([int(r["version"]) for r in rows if r["metric_id"] == mid] or [0]), effective_from=start, formula=formula, name="", note="")
    clean = {m: ({k: v for k, v in d.items() if k not in ("versions", "base", "base_name", "base_note")} | {"formula": d["base"]} if "base" in d else d) for m, d in defs.items()}; e2 = Engine(inputs, versioned(clean, rows + [new]), cu); miss = {}
    for p in ps:
        a, b = e.val(mid, p), e2.val(mid, p) if p >= (start or "") else e.val(mid, p); full = e2.expr(formula, p); out["history"].append(dict(period=p, existing=a, proposed=full, applies=p >= (start or "")))
        if full is None: miss.setdefault(why(e2, tree, p, name) or "an input is missing", []).append(p)
    if ps and all(h["proposed"] is None for h in out["history"]): out["errors"].append("No result for any month: " + next(iter(miss)))
    else: out["warnings"] += [f"No result for {', '.join(label_(p) for p in xs)}: {r}" for r, xs in miss.items()]
    z = next((h for h in reversed(out["history"]) if h["existing"] and h["proposed"]), None)
    if z and not 1 / 50 < abs(z["proposed"] / z["existing"]) < 50: out["warnings"].append("The result is more than 50 times larger or smaller than before. Check percentages and units")
    if ps:
        p = ps[-1]; out["dependents"] = [dict(metric_id=m, existing=a, proposed=b) for m in defs if m != mid for a, b in [(e.val(m, p), e2.val(m, p))] if a != b and (a is None or b is None or abs(a - b) > 1e-9)]
    return out


def label_(p):
    from core import label
    return label(p)


def SCALES():
    from core import SETTINGS
    return SETTINGS["scales"]


def change_formula(store, comp, mid, formula, start, reason, by, inputs, ps, action="Changed", note="", name="", basis="Claude", scope="Company"):
    """Adds a new version. Nothing earlier is edited or removed, so any version can be restored."""
    cid = comp["company_id"]; defs = company_defs(store, cid); d = defs.get(mid) or {}
    if action == "Reset": formula, note, name = d.get("base") or d.get("formula"), "", ""
    if not str(reason or "").strip(): raise FormulaError("Give a reason for the change")
    r = preview(store, comp, mid, formula, start, ps, inputs)
    if r["errors"]: raise FormulaError("; ".join(r["errors"]))
    z = ps[-1] if ps else None; h = next((x for x in r["history"] if x["period"] == z), {}); old = Engine(inputs, defs, SCALES()[comp["scale"]]); v = 1 + max([int(x["version"]) for x in store.rows("formulas", company_id=cid, metric_id=mid)] or [0])
    return store.add("formulas", formula_id=f"{cid}|{mid}|v{v}", company_id=cid, metric_id=mid, metric=metric_name(mid, comp, defs), version=v, action=action, formula=formula, previous_formula=old.formula(mid, z or "9999-12"), effective_from=start or "", period=z, previous_value=h.get("existing"), new_value=h.get("proposed") if h.get("applies") else h.get("existing"), name=name or "", note=note or "", reason=str(reason).strip(), scope=scope, changed_by=by, author_basis=basis, changed_at=now(), updated_by=by), r


# ---------- new formulas: is it already there? ----------
def test_number(point, metric, lag):
    """A fixed, scattered whole number for a metric, month and test set. The page uses the same rule, so both reach the same answer."""
    x = (point * 7919 + metric * 104729 + lag * 1299709 + 17) % 2147483647
    for _ in range(3): x = x * 48271 % 2147483647; y = x % 46337; x = (y * y + x) % 2147483647
    return 1 + x % 9973


def leaves(defs, names):
    out, todo, seen = set(), list(names), set()
    while todo:
        n = todo.pop()
        if n in seen: continue
        seen.add(n)
        if n in defs: todo += names_in(defs[n]["formula"])
        else: out.add(n)
    return out


def same_formula(store, comp, formula, inputs, exclude=None, name=""):
    """Compares a formula with every other one by what it does, not how it is written: both are worked out in exact fractions on 32 sets of test numbers.
    Eight sets hold every input, eight only what this company reports, eight only what the new formula reads, eight with random gaps."""
    import difflib, verify_calculations as vc
    cid = comp["company_id"]; defs = company_defs(store, cid); rules = {m: ([("", d["formula"])], False) for m, d in defs.items()}; ids = sorted({*INPUTS, *inputs}); at = {m: i for i, m in enumerate(ids)}; own = leaves(defs, names_in(formula)); new = vc.Reader(formula).level(); cu = SCALES()[comp["scale"]]
    pool = [(m, metric_name(m, comp, defs), None, vc.Reader(m).level(), names_in(d["formula"])) for m, d in defs.items() if m != exclude] + [(m, metric_name(m, comp), None, vc.Reader(m).level(), {m}) for m in ids if m not in defs and m != exclude]; have = {x[0] for x in pool} | {exclude}
    for c in store.t["companies"]:
        if c["company_id"] == cid or c.get("record_status") == "Archived": continue
        for m, d in company_defs(store, c["company_id"]).items():
            if d.get("custom") and m not in have and all(n in defs or n in at for n in names_in(d["formula"])): have.add(m); pool.append((m, d["name"], c["name"], vc.Reader(d["formula"]).level(), names_in(d["formula"])))
    tally = {x[0]: [[0, 0, 0, None, True, None, True] for _ in range(4)] for x in pool}       # both, equal, only one, ratio, ratio fixed, product, product fixed
    near = lambda a, b: abs(a - b) <= 1e-9 * max(1, abs(a), abs(b))
    for i in range(32):
        kind, p0 = i % 4, shift("2026-12", i); has = lambda m: kind == 0 or (m in inputs if kind == 1 else m in own if kind == 2 else test_number(i, at[m], 99) % 10 >= 3)

        class Sample(vc.Check):
            def value(s, m, p):
                if m in s.rules: return super().value(m, p)
                if (m, p) not in s.seen: lag = (int(p0[:4]) - int(p[:4])) * 12 + int(p0[5:]) - int(p[5:]); s.seen[m, p] = vc.Fr(test_number(i, at[m], lag)) if m in at and has(m) else None
                return s.seen[m, p]
        k = Sample({}, rules, cu); a = k.work(new, p0); a = None if a is None else float(a)
        for m, _, _, tree, _ in pool:
            t = tally[m][kind]; b = k.work(tree, p0); b = None if b is None else float(b)
            if a is None or b is None: t[2] += (a is None) != (b is None); continue
            t[0] += 1; t[1] += near(a, b)
            if b == 0 or a == 0: t[4] = t[6] = False; continue
            if t[3] is None: t[3], t[5] = a / b, a * b
            t[4] &= near(t[3], a / b); t[6] &= near(t[5], a * b)
    ok = lambda t: t[0] >= 3 and t[1] == t[0]; best, similar = None, []; direct = names_in(formula); live = lambda ns: {n for n in ns if n in defs or n in inputs}
    for m, n, where, _, refs in pool:
        T = tally[m]; strict = ok(T[0]); exact = strict and not any(t[2] for t in T); rank = 3 if exact else 2 if strict and (ok(T[2]) or T[2][0] < 3) else 1 if ok(T[2]) else 0
        if rank and (best is None or rank > best[0]): best = (rank, dict(metric_id=m, name=n, company=where, strict=rank >= 2, exact=exact, note="" if exact else "They differ only when some lines are missing from the MIS, or a value is zero or negative." if rank == 2 else "The existing one also allows for lines this formula leaves out, if the MIS reports them."))
        if rank: continue
        t = T[0]; why = None
        if t[0] >= 3 and t[4] and t[3] is not None: why = f"the same measure on another scale (× {t[3]:.6g})"
        elif t[0] >= 3 and t[6] and t[5] is not None: why = "the same measure turned upside down"
        elif ok(T[1]): why = "the same result with the lines this company reports today"
        elif name and difflib.SequenceMatcher(None, plain_name(name), plain_name(n)).ratio() >= .85: why = "a very similar name"
        elif len(live(direct)) >= 2 and live(direct) == live(refs) and not where: why = "built from the same metrics"
        if why: similar.append(dict(metric_id=m, name=n, company=where, why=why))
    if best and best[1]["strict"] and not best[1]["company"]: similar = []
    order = ["the same measure", "the same result", "a very", "built"]; similar.sort(key=lambda x: next(i for i, o in enumerate(order) if x["why"].startswith(o)))
    return dict(same=best[1] if best else None, similar=similar[:5])


def plain_name(s): return "".join(ch for ch in str(s).lower() if ch.isalnum())


def add_metric(store, comp, v, by, inputs, ps, basis="Claude"):
    """Creates a company's own metric as version 1, with an optional priority and alert. Refuses an equal of an existing one."""
    cid = comp["company_id"]; defs = company_defs(store, cid); name = str(v.get("name") or "").strip(); formula = "".join(str(v.get("formula") or "").split()); unit = v.get("unit") or "count"; mid = "c_" + (slug(name) or "metric")
    if not name: raise FormulaError("Give the formula a name")
    if mid in defs or any(plain_name(metric_name(m, comp, defs)) == plain_name(name) for m in {**INPUTS, **defs}): raise FormulaError(f"The name {name} is already used. Choose another name, or edit the existing formula")
    r = preview(store, comp, mid, formula, "", ps, inputs, dict(name=name, unit=unit))
    if r["errors"]: raise FormulaError("; ".join(r["errors"]))
    d = same_formula(store, comp, formula, inputs, name=name); q = d["same"]
    if q and not q["company"] and (q["strict"] or not v.get("keep_both")): raise FormulaError(f"This formula already exists under {q['name']}. {q['note']}".strip())
    if d["similar"] and not v.get("reviewed"): raise FormulaError("Similar formulas need a look first: " + "; ".join(f"{x['name']} ({x['why']})" for x in d["similar"]))
    z = ps[-1] if ps else None; h = next((x for x in r["history"] if x["period"] == z), {})
    store.add("definitions", definition_id=f"{cid}|{mid}", company_id=cid, metric_id=mid, name=name, category="Custom", unit=unit, direction=v.get("direction") or "up", formula=formula, description=v.get("description") or name, note=v.get("note") or "", origin="Custom", active=True, updated_by=by)
    store.add("formulas", formula_id=f"{cid}|{mid}|v1", company_id=cid, metric_id=mid, metric=name, version=1, action="Created", formula=formula, previous_formula="", effective_from="", period=z, previous_value=None, new_value=h.get("proposed"), name="", note="", reason=str(v.get("reason") or "").strip() or "New formula", scope=v.get("scope") or "Company", changed_by=by, author_basis=basis, changed_at=now(), updated_by=by)
    if v.get("priority"): prioritise(store, comp, mid, v["priority"], unit, by)
    if v.get("alert"): watch(store, comp, mid, name, v["alert"], unit, z or now()[:7], by)
    return mid, r, d


def prioritise(store, comp, mid, level, unit, by):
    cid = comp["company_id"]; rows = store.rows("priorities", company_id=cid); old = next((x for x in rows if x["metric_id"] == mid), None); kw = dict(level=level, unit=unit, source="Manager selected", active=True)
    if old: store.update("priorities", old, by=by, **kw)
    else: store.add("priorities", priority_id=f"{cid}|{mid}", company_id=cid, metric_id=mid, order=1 + max([int(x["order"] or 0) for x in rows] or [0]), updated_by=by, **kw)


def watch(store, comp, mid, name, a, unit, start, by):
    n = sum(r["metric_id"] == mid for r in store.rows("rules", company_id=comp["company_id"])) + 1
    store.add("rules", rule_id=f"{comp['company_id']}|{mid}|manager{n}", company_id=comp["company_id"], metric_id=mid, name=name, enabled=True, level=a.get("level") or "High", method="value", basis="none", op=a.get("op") or "<", warning=a.get("warning"), critical=a.get("critical"), unit={"money": comp["scale"], "pct": "%"}.get(unit, unit.replace("custom:", "")), streak=1, frequency="Every upload", notify="Dashboard only", effective_from=start, origin="Manager", updated_by=by)
