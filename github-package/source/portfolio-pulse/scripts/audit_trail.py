"""Audit trail: compares the records before and after a change and writes one readable event for each thing a person or an import changed.
Events are only ever added. Mirrored in assets/workflow.js (auditEvents)."""
import json, re, uuid
from core import DEFS, SETTINGS, fmt, now, metric_name, label

NOTES = ["text"]; ACT = ["action", "outcome", "owner", "next_step", "follow_up", "follow_up_state"]
WATCH = {  # table: (event, fields a person can change, field that names the record)
    "companies": ("Company edited", "name sector subsector business_model stage description investment_date investment_notes management status_note currency scale fiscal_start expected_day reporting_frequency fundraising_started record_status".split(), "name"),
    "assignments": ("Manager assignment", ["manager_id", "role", "from", "to"], "role"), "managers": ("Manager details", ["name", "email", "role", "notify_mode", "active"], "name"),
    "priorities": ("KPI priority", ["level", "order", "target", "direction", "owner", "deadline", "instructions", "active"], "metric_id"), "definitions": ("KPI formula", ["name", "unit", "direction", "formula", "active"], "name"),
    "targets": ("Target", ["value", "value_high", "period", "period_type", "direction", "source", "active"], "metric_id"), "rules": ("Alert rule", "enabled level method basis op warning critical unit streak conditions logic frequency notify manager_id effective_from effective_to".split(), "name"),
    "alerts": ("Alert status", ["workflow", "assigned_to", "snooze_until"], "message"), "issues": ("Issue details", ["owner", "due_date", "workflow", "management_response"], "headline"),
    "commitments": ("Commitment", ["commitment", "due", "status", "target_value", "evidence"], "commitment"), "scenarios": ("Scenario assumption", ["value"], "key"), "thesis": ("Investment thesis", ["pillar", "expectation", "assessment", "evidence"], "pillar"),
    "comments": ("Comment", NOTES, "insight"), "actions_taken": ("Action", ACT, "insight"), "settings": ("Setting", ["value"], "key"), "connections": ("Connection", ["name", "link", "companies", "fields", "access", "schedule", "status"], "name"),
    "facts": ("Linked evidence", ["decision", "status"], "title"), "outgoing": ("Record sent", ["status"], "title")}
NAMES = {"companies": "Company created", "comments": "Comment added", "actions_taken": "Action recorded"}; HUMAN = ("comments", "actions_taken"); SKIP = re.compile(r"(storage_checked|reviewed|hide_sample|drive_(last|link|error|doubt|dir_|folder))")



def on(v): return v in (True, "TRUE", "true", 1, "Yes")


def show(v):
    if v is None or v == "": return ""
    if isinstance(v, bool): return "Yes" if v else "No"
    return f"{v:g}" if isinstance(v, (int, float)) else str(v)[:600]


def events(before, store, by="Claude", basis="Claude", event=None):
    """before: the tables as they were loaded. Returns new audit rows, grouped by record, with an import grouped as one."""
    from update_tracker import KEYS, SHARED
    out, after = [], store.t; key = lambda t, r: f"{r.get('company_id')}|{r.get('key')}" if t == "scenarios" else r.get(KEYS.get(t, "key")); mgr = {m["manager_id"]: m["name"] for m in [*before.get("managers", []), *after["managers"]]}
    old_ids = {c["company_id"] for c in before["companies"]}; fresh = {c["company_id"] for c in after["companies"]} - old_ids; comp = {c["company_id"]: c for c in after["companies"]}
    seen = {d["file_id"] for d in before["documents"]}; files = {}
    for d in after["documents"]:
        if d["doc_type"] == "Original MIS" and d["file_id"] not in seen: files.setdefault(d["company_id"], []).append(d)

    def add(cid, name, item_type, item_id, item, prev, new, period="", result="Saved", changes=None):
        out.append(dict(event_id="AU-" + uuid.uuid4().hex[:12], at=now(), user=by, user_basis=basis, company_id=cid or None, company=(comp.get(cid) or {}).get("name"), manager=store_owner(store, cid) if cid else None, period=period or None, event=name, item_type=item_type, item_id=item_id, item=item, previous=prev, new=new, result=result, changes=json.dumps(changes, ensure_ascii=False) if changes else None))
    for cid in [c for c in comp if c in fresh]: add(cid, "Company created", "companies", cid, comp[cid]["name"], "", comp[cid]["name"])
    for cid, ds in files.items():
        cur = lambda t: {(r["metric_id"], r["period"]): r["value"] for r in t["metrics"] if r["company_id"] == cid and r["kind"] == "Reported" and r["scope"] == "actual" and on(r["is_current"])}
        a, b = cur(before), cur(after); ch = [dict(item=metric_name(m, comp[cid]), period=p, previous=show(a.get((m, p))), new=show(v)) for (m, p), v in sorted(b.items(), key=lambda x: (x[0][1], x[0][0])) if (m, p) not in a or a[(m, p)] != v]; rev = [x for x in ch if x["previous"]]; ps = sorted({x["period"] for x in ch})
        add(cid, "MIS revision" if rev else "MIS upload", "documents", ds[0]["file_id"], ", ".join(d["file_name"] for d in ds), f"{len(rev)} earlier figure{'' if len(rev) == 1 else 's'} replaced" if rev else "", f"{len(ch)} figure{'' if len(ch) == 1 else 's'}, {label(ps[0])}{' to ' + label(ps[-1]) if len(ps) > 1 else ''}" if ps else "No new figures", ps[-1] if ps else ds[0]["period"], "Saved. Metrics, alerts and review updated" if ch else "Saved. Nothing changed", ch[:400])
    for t, (name, fields, nm) in WATCH.items():
        was = {key(t, r): r for r in before.get(t, [])}; rows = []
        for r in after[t]:
            cid = r.get("company_id") if t not in SHARED else None; k = key(t, r); o = was.get(k)
            if cid in fresh and t not in HUMAN or cid in files and t not in HUMAN and t != "companies" or o is None and t in ("issues", "alerts", "companies"): continue
            if t == "definitions" and o is None and any(x["action"] == "Created" and x["company_id"] == cid and x["metric_id"] == r["metric_id"] for x in after["formulas"]): continue
            f = [x for x in fields if show((o or {}).get(x)) != show(r.get(x))]
            if not f or t == "settings" and SKIP.match(str(k)): continue
            sh = lambda x, v: mgr.get(v, v) if x == "manager_id" else show(v); many = len(fields) > 1; txt = lambda q: "; ".join((f"{x.replace('_id', '').replace('_', ' ')}: " if many else "") + sh(x, q.get(x)) for x in f if show(q.get(x))); item = r.get(nm) or k
            if nm == "metric_id": item = metric_name(item, comp.get(cid) or {}, None)
            ev = NAMES.get(t, name) if o is None else {"comments": "Comment edited", "actions_taken": "Action edited"}.get(t, name)
            if t == "companies" and "record_status" in f: ev = "Company archived" if r["record_status"] == "Archived" else "Company restored"
            elif t == "companies" and "name" in f: ev = "Company renamed"
            if t == "issues" and "workflow" in f: ev = "Issue status"
            if t == "actions_taken" and o and f == ["follow_up_state"]: ev = "Follow-up closed" if r["follow_up_state"] == "Done" else "Follow-up reopened"
            if t == "settings" and str(k).startswith("drive_"): ev = "Google Drive"
            rows.append((cid, ev, t, k, show(item), txt(o) if o else "", txt(r), r.get("period") if t in HUMAN else ""))
        by_c = {}
        for x in rows: by_c.setdefault((x[0], x[1]), []).append(x)
        for (cid, ev), xs in by_c.items():
            if len(xs) > 6: add(cid, ev, t, None, f"{len(xs)} records", "", f"{len(xs)} records changed", changes=[dict(item=x[4], period="", previous=x[5], new=x[6]) for x in xs[:400]])
            else:
                for x in xs: add(*x)
    known = {r["formula_id"] for r in before.get("formulas", [])}
    for r in after["formulas"]:
        if r["formula_id"] in known: continue
        c = comp.get(r["company_id"]) or {}; u = (DEFS.get(r["metric_id"]) or next((d for d in after["definitions"] if d["company_id"] == r["company_id"] and d["metric_id"] == r["metric_id"]), {})).get("unit") or "count"; mv = lambda v: "no result" if v in (None, "") else fmt(v, u, SETTINGS["symbols"].get(c.get("currency"), ""), c.get("scale")); frm = r["effective_from"] or ""
        new = r["action"] == "Created"; dfn = next((d for d in after["definitions"] if d["company_id"] == r["company_id"] and d["metric_id"] == r["metric_id"]), {})
        add(r["company_id"], {"Created": "Formula created", "Changed": "Formula changed", "Restored": "Formula restored", "Reset": "Formula reset to default"}[r["action"]], "formulas", r["metric_id"], r["metric"], "" if new else f"{r['previous_formula']} = {mv(r['previous_value'])}", f"{r['formula']} = {mv(r['new_value'])}", frm, "Saved", [dict(item="Reason", period="", previous="", new=r["reason"]), dict(item="Applies from", period=frm, previous="", new=label(frm) if frm else "First month"), dict(item="Formula", period="", previous=r["previous_formula"], new=r["formula"]), dict(item="Result", period=r["period"] or "", previous="" if new else mv(r["previous_value"]), new=mv(r["new_value"])), dict(item="Version", period="", previous="", new=str(r["version"])), dict(item="Scope", period="", previous="", new=r["scope"]), *([dict(item="Description", period="", previous="", new=dfn.get("description") or ""), dict(item="Unit", period="", previous="", new=str(dfn.get("unit") or "").replace("custom:", ""))] if new else [])])
    if event: add(*event)
    return out


def store_owner(store, cid):
    a = [x for x in store.t["assignments"] if x["company_id"] == cid and x["role"] == "Primary" and not x["to"]]
    return next((m["name"] for m in store.t["managers"] if a and m["manager_id"] == a[-1]["manager_id"]), None)


def record(store, by="Claude"):
    """Called once before a tracker is saved."""
    base = getattr(store, "loaded", None)
    if base is None: return
    new = events(base, store, by or "Claude"); have = {r["file_id"] for r in base["documents"]}; imp = {e["company_id"] for e in new if e["event"].startswith("MIS")}; docs = {}
    for d in store.t["documents"]:
        if d["file_id"] not in have and d["doc_type"] != "Original MIS" and d["company_id"] not in imp: docs.setdefault(d["company_id"], []).append(d)
    for cid, ds in docs.items(): new.append(dict(event_id="AU-" + uuid.uuid4().hex[:12], at=now(), user=by or "Claude", user_basis="Claude", company_id=cid, company=next((c["name"] for c in store.t["companies"] if c["company_id"] == cid), None), manager=store_owner(store, cid), period=max(str(d["period"] or "") for d in ds), event="Report generated", item_type="documents", item_id=ds[0]["file_id"], item=f"{len(ds)} file{'' if len(ds) == 1 else 's'}", previous="", new=", ".join(sorted({d["doc_type"] for d in ds})), result="Saved", changes=json.dumps([dict(item=d["file_name"], period=d["period"], previous="", new=d["doc_type"]) for d in ds], ensure_ascii=False)))
    store.t["audit"] += new
