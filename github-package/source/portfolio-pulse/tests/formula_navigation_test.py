#!/usr/bin/env python3
"""Formula & Audit Centre, formula changes, calculation tracing, and click-through navigation, in a real browser and through Claude's own scripts.
The page database is a stand-in. Needs Playwright. Usage: python formula_navigation_test.py [report.json]"""
import ast, base64, contextlib, functools, http.server, io, json, re, subprocess, sys, tempfile, threading
from pathlib import Path
import openpyxl
from docx import Document
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import run, update_tracker as ut, verify_calculations as vc, calculate_metrics as cm, custom_metrics as xm
T = Path(tempfile.mkdtemp()); IN = ROOT / "tests/sample_inputs"; RES, ERR = [], []; web = T / "web"; quiet = lambda *a: contextlib.redirect_stdout(io.StringIO())
with quiet(): run.main(["dashboard", "--out", str(web)])
MOCK = ast.literal_eval(re.search(r'MOCK = (""".*?""")', (ROOT / "tests/page_workflow_test.py").read_text(encoding="utf-8"), re.S).group(1))


def t(group, name, f):
    try: d = f(); RES.append(dict(group=group, test=name, result="Passed", detail=str(d or "")))
    except Exception as e:
        RES.append(dict(group=group, test=name, result="Failed", detail=f"{type(e).__name__}: {str(e)[:600]}"))
        if g: g.screenshot(path=f"/tmp/fn{len(RES)}.png"); g.evaluate("document.querySelector('#dlg').open && document.querySelector('#dlg').close()")
        if "--stop" in sys.argv: print(RES[-1]); sys.exit(1)
    print(RES[-1]["result"], "|", name, "|", RES[-1]["detail"][:500])


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(web))); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{srv.server_port}/index.html"
F_, N_ = "Formulas", "Navigation"; g = None
with sync_playwright() as pw:
    b = pw.chromium.launch(); cx = b.new_context(viewport=dict(width=1440, height=900), reduced_motion="reduce"); cx.add_init_script(MOCK); g = cx.new_page(); g.set_default_timeout(8000); g.on("pageerror", lambda e: ERR.append(str(e))); g.goto(URL); g.wait_for_selector("text=Explore Demo"); g.wait_for_timeout(500)
    txt = lambda s="main": g.inner_text(s); click = g.click; ev = g.evaluate; idle = lambda: g.wait_for_function("document.querySelector('footer').innerText.includes('All changes saved')"); nav = lambda v: click(f"nav [data-go={v}]"); shut = lambda: ev("document.querySelector('#dlg').open && document.querySelector('#dlg').close()"); demo = lambda: (shut(), click("#sw [data-a=demo]"), g.wait_for_selector("#ctx .mode"), g.wait_for_timeout(400)); live = lambda: (shut(), click("#sw [data-a=leaveDemo]"), g.wait_for_selector("#ctx .livet"), g.wait_for_timeout(400)); pan = lambda: txt("#din")
    def co(): nav("companies"); click("main tr.k [data-co] >> nth=0"); g.wait_for_selector(".kp")
    def calc(m, p="2026-12"): shut(); nav("formulas"); click("[data-a=fxclear]") if g.locator("[data-a=fxclear]").count() else None; g.fill("#fxq", m); g.wait_for_timeout(150); click(f".lib tbody [data-pn*='|{m}|{p}'] .lk"); return pan()
    def dl(sel): n = ev("saved.length"); click(sel); g.wait_for_function(f"saved.length>{n}"); nm, z = ev("saved.at(-1)"); f = T / f"d{n}" / nm; f.parent.mkdir(exist_ok=True); f.write_bytes(base64.b64decode(z)); return f
    def save(why, who="PM-A"): g.fill("#fxw", why); g.select_option("#fxu", who) if g.locator("select#fxu").count() else g.fill("#fxu", "R. Analyst"); click("[data-a=fxsave]"); g.wait_for_selector("#dlg.side", timeout=15000); idle(); g.wait_for_timeout(200)

    def library():
        demo(); nav("formulas"); s = txt(); assert "0 different" in s and "Verified" in s; m = re.search(r"(\d+) verified", s); allm = set()
        while True:
            allm |= set(ev("[...document.querySelectorAll('.lib tbody tr')].map(r=>r.dataset.pn.split('|')[2])")); nx = g.locator("[data-fxp]:has-text('Next')")
            if nx.is_disabled(): break
            nx.click()
        from core import DEFS
        assert set(DEFS) <= allm, set(DEFS) - allm; heads = ev("[...document.querySelectorAll('.lib th')].map(x=>x.innerText)"); assert heads == ["Metric", "Formula", "Current value", "Unit", "Calculation method", "Status"], heads
        for k, v, w in (("cat", "Cash flow", "Net cash burn"), ("st", "Not enough data", "Not enough data"), ("how", "Month-by-month projection", "Runway: Base case"), ("org", "Reported", "Reported in the MIS"), ("per", "2026-09", "Verified")): click("[data-a=fxclear]") if g.locator("[data-a=fxclear]").count() else None; g.select_option(f"[data-fxf={k}]", v); assert w in txt(".lib"), (k, v)
        click("[data-a=fxclear]"); g.fill("#fxq", "gross margin"); g.wait_for_timeout(100); assert "Gross profit" in txt(".lib"); return f"All {len(DEFS)} library formulas listed; {m[1]} results verified for December, none different; six filters and search work"
    t(F_, "The library holds every formula, with filters", library)

    def trace():
        out = []
        for m, want in (("net_burn", ["Cash balance 1 month earlier − Cash balance", "353 − 280", "₹73 lakh", "cell F8", "cell G8", "NeuroLens_MIS.xlsx"]), ("gross_profit", ["Revenue × Gross margin (reported) ÷ 100", "41 × 48 ÷ 100", "₹19.7 lakh", "cell G5"]), ("revenue_growth", ["(Revenue ÷ Revenue 1 month earlier − 1) × 100", "((41 ÷ 33) − 1) × 100", "24.2%"]), ("runway", ["280 ÷ 65.6667", "4.3 months", "MIS!G8", "Verified", "Default formula"])):
            s = calc(m); miss = [w for w in want if w not in s]; assert not miss, (m, miss, s[:700]); out.append(m)
        for h in ("Formula", "Inputs", "History", "Method", "Targets and monitoring", "Edit Formula"): assert h in s, h
        click("#din [data-pn*='avg_burn_3m']"); assert "average of (73, 66, 58)" in pan(), pan()[:500]; click("#din [data-pn*='|burn_ex_financing|2026-10']"); click("#din [data-pn*='|cash|2026-09']"); s = pan(); assert "Reported by the company" in s and "cell D8" in s, s[:400]; f = dl("#din [data-orig]"); assert openpyxl.load_workbook(f).active["D8"].value == 477, openpyxl.load_workbook(f).active["D8"].value; click("[data-pb]"); click("[data-pb]"); click("[data-pb]"); assert "4.3 months" in pan(); return "Runway to average burn to October burn to September cash, cell D8, and the original file, which holds 477. Back returned step by step"
    t(F_, "Trace a figure to the original cell without leaving the panel", trace)

    CH = lambda: ev("[...document.querySelectorAll('#fxr tbody tr')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    def invalid():
        calc("runway"); click("#din [data-fx]"); ev("document.querySelector('#fxt').closest('details').open=true"); B = lambda: g.is_disabled("[data-a=fxsave]"); out = []
        for f, w in (("available_cash", "Wrong unit"), ("available_cash+receivable_days", "Units do not match"), ("available_cash/runway", "Circular"), ("available_cash/nonsense", "Unknown metric"), ("available_cash/", "incomplete"), ("available_cash/(cash-cash)", "divides by zero"), ("available_cash/recurring_revenue", "is not available"), ("constructor(cash)", "not an approved function"), ("alert(1)", "not an approved function"), ("available_cash;cash", "Unexpected"), ("12/3", "does not use any metric")): g.fill("#fxt", f); s = txt("#fxr"); assert w in s and B(), (f, w, s[:200]); out.append(w)
        g.fill("#fxt", "available_cash/pos(net_burn/runway_latest)"); assert "Circular" not in txt("#fxr"); shut(); calc("avg_burn_3m"); click("#din [data-fx]"); ev("document.querySelector('#fxt').closest('details').open=true"); g.fill("#fxt", "available_cash/runway"); assert "Circular" in txt("#fxr") and B(); shut(); return f"{len(out) + 1} faulty formulas refused with a plain reason, including wrong units, circular use, zero divisor, missing inputs and code"
    t(F_, "Faulty formulas are refused before saving", invalid)

    BASE = {}
    def builder():
        co(); BASE["review"] = ev("saved.length"); f = dl_review(); BASE["doc"] = f; calc("runway"); click("#din [data-fx]"); assert all(x in txt("#fxpre") for x in ("Latest month's burn", "Three-month average burn", "Six-month average burn", "Normalised operating burn", "Forward projected burn")); res = {}
        for i in range(5): click(f"#fxpre [data-fxpre='{i}']"); res[i] = CH()[-1][2]
        assert res[0] == "3.8 months" and res[1] == "4.3 months" and len(set(res.values())) >= 4, res; click("#fxpre [data-fxpre='1']")
        for _ in range(2): click("[data-fxa=del]")
        n = g.locator("#fxc .chip").count()
        while g.locator("#fxc .chip").count(): click("[data-fxa=del]")
        g.select_option("#fxm", "available_cash"); click("[data-fxa=m]"); click("[data-fxa='/']"); g.select_option("#fxm", "burn_ex_financing"); g.select_option("#fxh", "avg:6"); click("[data-fxa=m]"); s = txt("#fxr"); assert "Available cash ÷ 6-month average of Cash burn before financing" in s and "Existing" in s and "Proposed" in s, s[:300]; h = CH(); v = 280 / ((45 + 46 + 52 + 58 + 66 + 73) / 6); assert h[-1][1] == "4.3 months" and h[-1][2] == f"{v:.1f} months", (v, h); assert "Keeps the existing result" in h[0][4] and h[-1][4] == "Changes"; click("[data-a=fxsave]"); assert "Give a reason" in txt("#fxe"); BASE["six"] = h[-1][2]; save("Longer view agreed with the investment team"); s = pan(); assert h[-1][2] in s and "Version 1" in s and "Portfolio Manager A" in s and "Verified" in s and "Customised" in s, s[:900]; return f"Built from menus and buttons: 4.3 months to {h[-1][2]}, with the effect on every month shown first. A reason and a name were required"
    def dl_review(): nav("reports"); return dl("[data-doc='NEUROLENS|2026-12'] >> nth=0")
    t(F_, "Build a new runway formula with menus, compare and save", builder)

    def flows():
        shut(); co(); s = txt(); six = BASE["six"]; assert six in txt(".kpi:has-text('Cash runway')") and f"Cash covers {six}" in s and "on the edited runway formula" in s, s[:900]; click(".tabs [data-tab='Targets & Alerts']"); assert six in txt(); click(".tabs [data-tab='Reviews & History']"); assert "revision 1" in txt() and "revision 2" in txt(); click("[data-revn='1']"); assert "4.3 months" in txt(".card:has([data-revn])"); f2 = dl_review(); a, z = ("\n".join([p.text for p in Document(f).paragraphs] + [c.text for tb in Document(f).tables for r in tb.rows for c in r.cells]) for f in (BASE["doc"], f2)); assert "4.3 months" in a and six in z and "4.3 months" not in z
        x = dl("[data-calc='NEUROLENS|2026-12'] >> nth=0"); subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(T / "lo"), str(x)], capture_output=True, timeout=90); wb = openpyxl.load_workbook(T / "lo" / x.name, data_only=True); r = next(r for r in wb["Calculations"].iter_rows(min_row=6, values_only=True) if r[0] == "runway"); assert f"{r[-1]:.1f}".rstrip("0").rstrip(".") == six.split()[0] and abs(r[-2] - 6.0) < .1, r; assert "Formula versions" in wb.sheetnames; return "KPI, concern, alert, questions, review, Word and Excel all moved together. November kept its result. The issued review stays as revision 1"
    t(F_, "The change reaches every dependent output, and issued reports stay", flows)

    def dependents():
        calc("avg_burn_3m"); click("#din [data-fx]"); click("#fxpre [data-fxpre='1']"); s = txt("#fxr"); assert "No other metric depends on it" in s; shut(); calc("gross_margin"); click("#din [data-fx]"); ev("document.querySelector('#fxt').closest('details').open=true"); g.fill("#fxt", "(gross_profit-2)/revenue*100"); s = txt("#fxr"); assert "Operating break-even revenue" in s and "Gross margin change" in s, s[-600:]; shut(); return "Operating break-even revenue, margin change and others are listed with both values before saving. Average burn correctly shows none, now that runway no longer uses it"
    t(F_, "Dependent metrics are shown before saving", dependents)

    def audit():
        nav("audit"); r = ev("[...document.querySelectorAll('.au tr.k')].map(r=>[...r.cells].map(c=>c.innerText.trim()))"); e = next(x for x in r if x[4].startswith("Formula changed")); assert e[2] == "NeuroLens" and e[3] == "Dec-26" and "4.3 months" in e[5] and BASE["six"] in e[6] and "Portfolio Manager A" in e[1], e; click(".au tr.k:has-text('Formula changed') button >> nth=0"); s = txt(".au"); assert "Longer view agreed" in s and "Applies from" in s and "6-month average" in s, s[:1200]; click(".au [data-aug]"); assert "Cash runway" in pan(); shut(); return "Company, metric, both formulas, both values, reason, person, time and effective month"
    t(F_, "The Audit Trail records the change in full", audit)

    def month():
        shut(); click("#ctx [data-a=verify]"); click("[data-vgo=january]"); click("[data-a=january]"); g.wait_for_selector("[data-a=process]"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); shut(); s = calc("runway", "2027-01"); assert "6-month average" in s and "Verified" in s and "Version 1" in s, s[:500]; v = 222.7 / ((46 + 52 + 58 + 66 + 73 + 280 - 222.7) / 6); assert f"{v:.1f} months" in s, (v, s[:300]); shut(); co(); click(".tabs [data-tab='Reviews & History']"); click("[data-month='2026-12']"); assert "revision 1" in txt(); return f"January uses the edited formula: {v:.1f} months, matching separate arithmetic. December keeps both reviews"
    t(F_, "The next month's MIS keeps the edited formula and all history", month)

    def restore():
        calc("runway", "2027-01"); click("#din [data-fx$='|0']"); assert "Restore default" in txt("[data-a=fxsave]"); g.select_option("#fxs", "2026-12"); save("Return to the standard method"); s = pan(); assert "Version 2, reset" in s and "Version 1, changed" in s, s[-900:]; click("#din [data-pn$='|runway|2026-12'] >> nth=0"); assert "4.3 months" in pan(), pan()[:300]; click("#din [data-fx$='|1']"); assert "Restore this version" in txt("[data-a=fxsave]"); g.select_option("#fxs", "2027-02"); assert "Nothing changes until" in txt("#fxr"); save("Use it again from February"); assert "Version 3, restored" in pan(); shut(); nav("audit"); s = txt(".au"); assert "Formula reset to default" in s and "Formula restored" in s; click("#ctx [data-a=askReset]"); click("[data-a=resetNow]"); g.wait_for_timeout(1300); return "Default restored from December: 4.3 months again. Version 1 then restored from February, with nothing changed before then. Three versions kept"
    t(F_, "Restore the default, then an earlier version", restore)

    def two():
        live(); nav("overview"); ev("localStorage.setItem('mti-started','1')")
        for n, f in (("Alphaco", IN / "NeuroLens_MIS.xlsx"), ("Betaco", IN / "NeuroLens_MIS.xlsx")):
            click("header [data-a=addco]"); g.fill("#a_name", n); click("[data-a=saveco]"); g.wait_for_selector("text=Ready for the first MIS"); idle(); w = openpyxl.load_workbook(f); w.active["A1"] = n + ": monthly MIS, ₹ lakh"; w.active["G8"] = 280 if n == "Alphaco" else 300; p = T / f"{n}.xlsx"; w.save(p); click("#main [data-a=uploadco]")
            with g.expect_file_chooser() as c: click("[data-pick]")
            c.value.set_files(str(p)); g.wait_for_selector("[data-a=process]"); g.select_option("[data-u^=company]", label=n); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); shut(); idle()
        nav("formulas"); g.fill("#fxq", "receivable_days"); g.wait_for_timeout(150); assert "Company" in txt(".lib thead"); click(".lib [data-pn*='ALPHACO|receivable_days|'] .lk"); click("#din [data-fx]"); click("#fxpre [data-fxpre='1']"); g.select_option("#fxo", "all"); g.fill("#fxw", "House method"); g.fill("#fxu", "R. Analyst"); click("[data-a=fxsave]"); g.wait_for_selector("#dlg.side", timeout=20000); idle(); shut(); nav("audit"); r = ev("[...document.querySelectorAll('.au tr.k')].map(r=>[...r.cells].map(c=>c.innerText.trim()))"); e = [x[2] for x in r if x[4].startswith("Formula changed")]; assert sorted(e) == ["Alphaco", "Betaco"], e; g.reload(); g.wait_for_selector("#ctx .livet"); g.wait_for_timeout(700); s = calc("receivable_days"); assert "average" in s.lower() and "Verified" in s and "R. Analyst" in s; shut(); f = dl_tracker(); s = ut.Store.load(f); assert len(s.t["formulas"]) == 2 and {r["scope"] for r in s.t["formulas"]} == {"Portfolio"}; BASE["trk"] = f; demo(); assert "Customised" not in calc("receivable_days"); live(); return "Both companies changed, one audit event each, kept after a reload and in the tracker. The demo did not change"
    def dl_tracker(): nav("reports"); return dl("[data-a=fullTracker]")
    t(F_, "Live Portfolio: apply across the portfolio", two)

    def claude():
        out = T / "cl"; doc = T / "f.json"; doc.write_text(json.dumps(dict(formulas=[dict(company_id="ALPHACO", metric_id="runway", formula="available_cash/pos(avg(burn_ex_financing,6))", name="Cash runway (6m average burn)", reason="Asked in chat"), dict(company_id="ALPHACO", metric_id="runway", formula="available_cash+receivable_days", reason="Faulty")])))
        o = io.StringIO()
        with contextlib.redirect_stdout(o): run.main(["apply", str(doc), "--tracker", str(BASE["trk"]), "--out", str(out), "--by", "Claude for R. Analyst"])
        j = json.loads(o.getvalue())["applied"]; assert len(j["formulas_changed"]) == 1 and "Units do not match" in j["formulas_not_changed"][0]["why"], j; tr = out / "Portfolio Intelligence/Portfolio Tracker/Portfolio_Tracker.xlsx"; s = ut.Store.load(tr); c = next(c for c in s.t["companies"] if c["name"] == "Alphaco"); r = vc.audit(s, c, out / "Portfolio Intelligence"); k = {a: vc.tally(r[a]) for a in ("metrics", "scenarios", "targets", "quarter", "reports", "edge")}; assert not any(v["Difference"] for v in k.values()), [x for a in k for x in r[a] if x["status"] == "Difference"][:4]; assert any(e["event"] == "Formula changed" and "Claude" in e["user"] for e in s.t["audit"]); return f"Claude's own route gives the same checks and one audit event. {sum(v['Verified'] for v in k.values())} figures, including the regenerated Word, PDF and Excel files, verified after two edits"
    t(F_, "Claude can change a formula too, and the files still reconcile", claude)

    def report():
        nav("formulas"); f = dl("[data-a=calcaudit]"); w = openpyxl.load_workbook(f); st = [r[10] for r in w["Metrics"].iter_rows(min_row=2, values_only=True)]; assert st.count("Verified") > 250 and "Difference" not in st and {"Summary", "Metrics", "Scenarios", "Formula versions"} <= set(w.sheetnames), w.sheetnames; return f"{f.name}: {st.count('Verified')} results verified, with formulas, inputs, source cells and differences"
    t(F_, "Calculation Audit Report downloads from the page", report)

    def who():
        demo(); nav("formulas"); click("[data-a=fxwho]"); g.check("[data-fxed='PM-B']"); click("[data-a=fxwhosave]"); g.wait_for_timeout(800); calc("runway"); click("#din [data-fx]"); click("#fxpre [data-fxpre='2']"); g.fill("#fxw", "x"); g.select_option("#fxu", "PM-A"); click("[data-a=fxsave]"); assert "may not change formulas" in txt("#fxe"); shut(); return "A profile that is not on the list cannot save"
    t(F_, "Who can edit", who)

    # ---------- navigation ----------
    def cards():
        nav("overview"); out = []
        for lab, want in (("Portfolio companies", "h1:has-text('Companies')"), ("Reviewed for", "h1:has-text('Reports')"), ("Need intervention", ".chips:has-text('Intervention required')"), ("Under 6 months", ".chips:has-text('Runway under 6 months')")): click(f".stats button:has-text('{lab}')"); g.wait_for_selector(want); out.append(lab); assert "NeuroLens" in txt(); click("[data-bk]"); g.wait_for_selector(".stats")
        click(".stats button:has-text('Open commitments')"); assert "Collect ₹20 lakh" in pan(); click("#din [data-pn^=commit]"); assert "Updates" in pan() and "Source:" in pan(); shut(); click(".stats button:has-text('MIS overdue')"); assert "Pending MIS" in pan(); shut(); return "All six summary cards open their own list"
    t(N_, "Summary cards", cards)

    def names():
        nav("companies"); click("main [data-pn^='mgr|']"); s = pan(); assert "assigned" in s and "NeuroLens" in s and "Runway" in s; click("#din [data-co]"); g.wait_for_selector("h1:has-text('NeuroLens')"); click("#main [data-pn^='mgr|'] >> nth=1"); assert "Portfolio Manager B" in pan(); shut(); nav("overview"); click("#main .con [data-co] >> nth=0"); g.wait_for_selector("h1:has-text('NeuroLens')"); return "Company and manager names open wherever they appear"
    t(N_, "Company and portfolio manager names", names)

    def figures():
        nav("companies"); click("main [data-pn^='fin|']"); s = pan(); assert "EBITDA" in s and "Gross margin" in s and "Collections" in s; click("#din [data-pn*='|ebitda|2026-11']"); assert "17.2 − 66" in pan() or "− 66" in pan(), pan()[:400]; click("[data-pb]"); assert "Financial performance" in pan(); shut(); click("main [data-pn*='|runway|']"); click("#din [data-jump]"); g.wait_for_selector("#runway"); y = ev("document.querySelector('#runway').getBoundingClientRect().top"); assert -50 < y < 900, y; click("#runway [data-pn^='cash|']"); assert "Assumptions" in pan() and "Verified" in pan(); shut(); co(); click(".kpi:has-text('Gross margin') .kv"); assert "History" in pan() and "Configure monitoring" in pan(); shut(); click(".tabs [data-tab='Targets & Alerts']"); click("main [data-pn^='target|'] >> nth=0"); assert "Actual less target" in pan(); shut(); return "Revenue to financial performance to EBITDA; runway to scenarios and starting figures; KPI card to history; variance to its arithmetic"
    t(N_, "Revenue, runway, KPI and variance figures", figures)

    def alert():
        co(); click("#main .con .ins [data-note=c] >> nth=2"); g.fill("#n_text", "Margin view from the manager"); click("[data-a=savenote]"); g.wait_for_timeout(800); click("#bell"); click("#din [data-alrt*='gross_margin'] >> nth=0"); g.wait_for_selector("#dlg.side"); s = pan(); assert "Gross margin" in s and "41 × 48 ÷ 100" in s or "÷ 41 × 100" in s, s[:400]; assert "Margin view from the manager" in s and "Gross margin fell 900 bps" in s and "Jul-26" in s, s[-900:]; assert g.locator("h1:has-text('NeuroLens')").count(); click("#din [data-pn^='flag|'] >> nth=0"); s = pan(); assert "Management actions" in s and "Supporting figures" in s and "How it developed" in s; shut(); return "The margin alert opens the company, its trend, calculation, history and the manager's comment, then the red flag's analysis and actions"
    t(N_, "From an alert to its trend, calculation and comments", alert)

    def charts():
        co(); s = g.locator("svg.pk").first; box = g.locator("svg[aria-label^='Gross margin']").first; box.scroll_into_view_if_needed(); bb = box.bounding_box(); box.click(position=dict(x=46 + (bb["width"] - 72) * 2 / 5, y=60)); assert "Sep-26" in pan() and "57%" in pan(), pan()[:200]; click("#din [data-rv*='2026-09'] >> nth=0"); g.wait_for_selector("[data-month='2026-09'][aria-pressed=true]"); click("[data-bk]"); g.wait_for_selector("#runway"); box = g.locator("svg[aria-label^='Projected cash']"); box.focus(); g.keyboard.press("ArrowLeft"); g.keyboard.press("Enter"); assert "Projected cash for" in pan() and "Closing" in pan(); shut(); assert ev("getComputedStyle(document.querySelector('svg.pk')).cursor") == "pointer"; return "A click on September opens September's margin and then that review. Charts also work with the arrow keys and Enter"
    t(N_, "Chart points", charts)

    def tables():
        co(); click(".tabs [data-tab='Reviews & History']"); click("[data-month='2026-12']"); h = "th.so:has-text('Current') >> nth=0"; click(h); a = ev("[...document.querySelectorAll('th.so')].find(x=>x.innerText.startsWith('Current')).closest('table').tBodies[0].rows[0].innerText"); click(h); z = ev("[...document.querySelectorAll('th.so')].find(x=>x.innerText.startsWith('Current')).closest('table').tBodies[0].rows[0].innerText"); assert a != z, (a, z); g.focus("th.so:has-text('KPI')"); g.keyboard.press("Enter"); assert g.get_attribute("th.so:has-text('KPI')", "aria-sort") == "ascending"; click("#main [data-pn*='|collection_rate|']"); assert "19 ÷ 41 × 100" in pan(), pan()[:300]; shut(); nav("companies"); click("main .tag:has-text('Intervention')"); assert "Showing: Intervention required" in txt(); click("[data-fclr]"); assert not g.locator(".chips").count(); nav("attention"); click("#main button.tag:has-text('High') >> nth=0"); assert "Critical" not in " ".join(ev("[...document.querySelectorAll('#main .con button.tag')].map(x=>x.innerText)")); return "Headings sort by mouse and keyboard, review KPIs open their calculation, and status labels filter"
    t(N_, "Tables, sorting and status labels", tables)

    def back():
        nav("overview"); g.select_option("[data-fil=status]", "Intervention required"); g.select_option("#per", "2026-11"); click("#main th [data-sort=revenue]"); g.set_viewport_size(dict(width=1440, height=600)); g.locator("#main tr.k [data-co]").last.scroll_into_view_if_needed(); y = ev("scrollY"); assert y > 100, y; click("#main .card:has(h2:has-text('Portfolio tracker')) tr.k [data-co] >> nth=0"); g.wait_for_selector("h1:has-text('NeuroLens')"); assert "Portfolio Overview" in txt(".crumb") and "NeuroLens" in txt(".crumb"); click(".tabs [data-tab='All Metrics']"); g.fill("#mq", "margin"); assert "All Metrics" in txt(".crumb"); click("[data-bk]"); g.wait_for_timeout(100); click("[data-bk]"); g.wait_for_selector(".stats"); assert g.input_value("[data-fil=status]") == "Intervention required" and g.input_value("#per") == "2026-11" and "▲" in txt("#main th:has([data-sort=revenue])") and abs(ev("scrollY") - y) < 5, (ev("scrollY"), y); g.set_viewport_size(dict(width=1440, height=900)); g.select_option("#per", ""); nav("companies"); click("main tr.k [data-co] >> nth=0"); click(".crumb [data-cr=companies]"); g.wait_for_selector("h1:has-text('Companies')"); g.fill("#q", "margin"); g.wait_for_selector("text=results for"); click("#main .con [data-pn*=gross_margin] >> nth=0") if g.locator("#main .con [data-pn*=gross_margin]").count() else None; shut(); click("#main [data-rv] >> nth=0"); g.wait_for_selector("h1:has-text('NeuroLens')"); click("[data-bk]"); g.wait_for_selector("text=results for"); assert g.input_value("#q") == "margin"; click("[data-a=clearq]"); return "Status filter, month, sort order and scroll position came back exactly. Search results too"
    t(N_, "Back and breadcrumbs restore filters, sorting and scroll", back)

    def docs():
        co(); click(".tabs [data-tab=Documents]"); f = dl("#main [data-orig] >> nth=0"); assert openpyxl.load_workbook(f).active["G8"].value == 280; click("#main [data-pn^='report|'] >> nth=0"); assert "Download Word" in pan() and "Download PDF" in pan() and "Recommendation" in pan(); shut(); click("#main [data-pn^='quarter|'] >> nth=0"); assert "Quarterly Investor Update" in pan(); shut(); nav("reports"); click("#main [data-pn^='report|'] >> nth=0"); assert "Open full review" in pan(); shut(); return "Source files download; report names open a preview with downloads"
    t(N_, "Source documents and report previews", docs)

    def same():
        live(); nav("companies"); r = []
        for a in ("[data-pn^='fin|']", "[data-pn*='|runway|']", "[data-pn*='|gross_margin|']"): click(f"main {a} >> nth=0"); assert "Alphaco" in pan() or "Betaco" in pan(); r.append(a); shut()
        click("main tr.k [data-co] >> nth=0"); click(".kpi .vc >> nth=0"); assert "Verified" in pan(); shut(); click("[data-bk]"); assert g.locator("h1:has-text('Companies')").count(); demo(); return "The same clicks work with live companies"
    t(N_, "Same behaviour in Live Portfolio", same)

    def access():
        ok = {x.lower() for x in "#0D1117 #101620 #161D27 #1E2836 #2B3544 #A1C944 #40883F #023564 #F1F5F9 #B8C2D0 #98A6B8 #222D3B #65B881 #E9B949 #E57373 #679DE0 #49A99A #000000".split()}; COL = """()=>{const s=new Set();for(const e of document.querySelectorAll('body *')){const c=getComputedStyle(e);for(const k of ['color','backgroundColor']){const m=/^rgb\\((\\d+), (\\d+), (\\d+)\\)$/.exec(c[k]);if(m)s.add('#'+m.slice(1).map(x=>(+x).toString(16).padStart(2,'0')).join(''))}}return[...s]}"""
        CON = """()=>{const L=c=>{const a=c.map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*a[0]+.7152*a[1]+.0722*a[2]},rgb=s=>{const m=s.match(/[\\d.]+/g).map(Number);return m.length>3&&m[3]===0?null:m.slice(0,3)},bg=e=>{for(;e;e=e.parentElement){const c=rgb(getComputedStyle(e).backgroundColor);if(c)return c}return[13,17,23]},out=[];const w=document.createTreeWalker(document.querySelector('#din'),4);while(w.nextNode()){const t=w.currentNode,e=t.parentElement;if(!t.data.trim()||/SCRIPT|STYLE|OPTION/.test(e.tagName)||e.closest(':disabled'))continue;const a=L(rgb(getComputedStyle(e).color)),b=L(bg(e)),r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(r<4.5)out.push([t.data.trim().slice(0,30),+r.toFixed(2)])}return out}"""
        calc("runway"); assert not ev(CON), ev(CON); assert not set(ev(COL)) - ok, set(ev(COL)) - ok; click("#din [data-fx]"); g.wait_for_timeout(250); assert not ev(CON), ev(CON); shut(); co()
        for w in (360, 768):
            g.set_viewport_size(dict(width=w, height=800))
            for v in ("overview", "formulas"): nav(v); assert ev("document.documentElement.scrollWidth") <= w, (v, w)
            calc("runway"); bx = g.locator("#dlg").bounding_box(); assert bx["x"] >= 0 and bx["x"] + bx["width"] <= w + 1, bx; click("#din [data-fx]"); bx = g.locator("#dlg").bounding_box(); assert bx["x"] >= 0 and bx["x"] + bx["width"] <= w + 1; shut()
        g.set_viewport_size(dict(width=1440, height=900)); calc("runway"); g.keyboard.press("Escape"); assert not ev("document.querySelector('#dlg').open"); return "Panels keep the palette, 4.5 to 1 contrast, fit at 360 and 768 pixels, and close with Escape"
    t(N_, "Panels: colours, contrast, phone width, keyboard", access)
    t(N_, "No browser errors", lambda: (_ for _ in ()).throw(AssertionError(ERR[:3])) if ERR else "None"); b.close()
if len(sys.argv) > 1 and not sys.argv[1].startswith("--"): Path(sys.argv[1]).write_text(json.dumps(RES, ensure_ascii=False, indent=1))
print(sum(r["result"] == "Passed" for r in RES), "of", len(RES), "passed"); sys.exit(any(r["result"] != "Passed" for r in RES))
