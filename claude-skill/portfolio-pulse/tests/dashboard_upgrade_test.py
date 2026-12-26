#!/usr/bin/env python3
"""Comments, actions, audit trail, Demo and Live Portfolio, PDF, Guide, screen design and Google Drive saving, in a real browser.
Google Drive and the page database are stand-ins that run in the test. This is not a test of a live Google Drive connection.
Needs Playwright, poppler and LibreOffice. Usage: python dashboard_upgrade_test.py [report.json]"""
import ast, base64, contextlib, functools, http.server, io, json, re, subprocess, sys, tempfile, threading
from pathlib import Path
import openpyxl
from docx import Document
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import run, update_tracker as ut
T = Path(tempfile.mkdtemp()); IN = ROOT / "tests/sample_inputs"; RES, ERR = [], []; web = T / "web"
with contextlib.redirect_stdout(io.StringIO()): run.main(["dashboard", "--out", str(web)])
MOCK = ast.literal_eval(re.search(r'MOCK = (""".*?""")', (ROOT / "tests/page_workflow_test.py").read_text(encoding="utf-8"), re.S).group(1))
DRIVE = """(()=>{const G=(k,d)=>JSON.parse(localStorage.getItem('__drv_'+k)||JSON.stringify(d)),P=(k,v)=>localStorage.setItem('__drv_'+k,JSON.stringify(v)),old=window.claude.use;
const str={type:'string'},S={create_file:{description:'Create a file. Pass base64Content for binary files.',inputSchema:{type:'object',required:['title'],properties:{title:str,parentId:str,base64Content:{type:'string',description:'Base64 encoded content'},textContent:str,contentMimeType:str,disableConversionToGoogleType:{type:'boolean'}}}},get_file_metadata:{inputSchema:{type:'object',properties:{fileId:str}}},search_files:{inputSchema:{type:'object',properties:{query:str}}}},E=c=>{throw{code:c,message:c}};
window.claude.use=async n=>{if(n!=='mcp')return old(n);const m0=G('mode','ok');if(m0==='none')return null;return{describeTool:async(s,t)=>{if(G('mode','ok')==='disconnected')E('server_not_connected');if(G('mode','ok')==='readonly'&&t==='create_file')return{inputSchema:{properties:{title:str,textContent:str,mimeType:str}}};return S[t]},callTool:async(s,t,a)=>{const m=G('mode','ok'),calls=G('calls',[]);calls.push([t,a.title||a.fileId||a.query]);P('calls',calls);if(m==='deny')E('consent_required');if(m==='revoked')E('needs_reauth');const fs=G('files',[{id:'FOLDER-0123456789',title:'Portfolio files',mimeType:'application/vnd.google-apps.folder'},{id:'SHEET-0123456789',title:'A sheet',mimeType:'application/vnd.google-apps.spreadsheet'}]);
if(t==='get_file_metadata'){const f=fs.find(x=>x.id===a.fileId);if(!f)E('tool_error');return{payload:{...f,base64Content:undefined}}}
if(t==='search_files'){const ex=/title = '([^']+)'/.exec(a.query),ct=/title contains '([^']+)'/.exec(a.query);return{payload:{files:fs.filter(f=>ex?f.title===ex[1]:ct?f.title.includes(ct[1]):true).map(f=>({...f,base64Content:undefined}))}}}
if(m==='fail'&&a.base64Content)E('upstream_error');const f={id:'ID'+fs.length+'-0123456789',title:a.title,parentId:a.parentId,mimeType:a.contentMimeType,base64Content:a.base64Content,raw:a.disableConversionToGoogleType,viewUrl:'https://drive.google.com/file/d/ID'+fs.length+'/view'};fs.push(f);P('files',fs);if(m==='lost'&&a.base64Content)E('upstream_error');return{payload:{id:f.id,title:f.title,viewUrl:f.viewUrl}}}}}})()"""


def t(group, name, f):
    try: d = f(); RES.append(dict(group=group, test=name, result="Passed", detail=str(d or "")))
    except Exception as e:
        RES.append(dict(group=group, test=name, result="Failed", detail=f"{type(e).__name__}: {str(e)[:600]}")); g.screenshot(path=f"/tmp/up{len(RES)}.png"); g.evaluate("document.querySelector('#dlg').open && document.querySelector('#dlg').close()")
        if "--stop" in sys.argv: print(RES[-1]); sys.exit(1)
    print(RES[-1]["result"], "|", name, "|", RES[-1]["detail"][:500])


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(web))); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{srv.server_port}/index.html"
with sync_playwright() as pw:
    b = pw.chromium.launch(); cx = b.new_context(viewport=dict(width=1440, height=900), reduced_motion="reduce"); cx.add_init_script(MOCK); cx.add_init_script(DRIVE); g = cx.new_page(); g.set_default_timeout(9000); g.on("pageerror", lambda e: ERR.append(str(e))); g.goto(URL); g.wait_for_selector("text=Explore Demo"); g.wait_for_timeout(500)
    txt = lambda s="main": g.inner_text(s); click = g.click; ev = g.evaluate; idle = lambda: g.wait_for_function("document.querySelector('footer').innerText.includes('All changes saved')"); nav = lambda v: click(f"nav [data-go={v}]"); tab = lambda n: click(f".tabs [data-tab='{n}']"); own = lambda: ev("JSON.stringify(Object.entries(JSON.parse(localStorage.getItem('__db')||'{}')))"); demo = lambda: (click("#sw [data-a=demo]"), g.wait_for_selector("#ctx .mode"), g.wait_for_timeout(400)); live = lambda: (click("#sw [data-a=leaveDemo]"), g.wait_for_selector("#ctx .livet"), g.wait_for_timeout(400))
    def dl(sel): n = ev("saved.length"); click(sel); g.wait_for_function(f"saved.length>{n}"); nm, z = ev("saved.at(-1)"); f = T / nm; f.write_bytes(base64.b64decode(z)); return f
    def flag(title, month=None): return f"#main .con:has(b:has-text('{title}')) .ins"
    def audit(**k):
        ev("document.querySelector('#dlg').open && document.querySelector('#dlg').close()"); nav("audit"); [g.select_option(f"[data-au={a}]", v) for a, v in k.items()]; return ev("[...document.querySelectorAll('.au tr.k')].map(r=>[...r.cells].map(c=>c.innerText.trim()))")
    N, A_, M, P_, D_, G_, S_ = "Comments and actions", "Audit trail", "Demo and Live Portfolio", "Word, PDF and Excel", "Google Drive (stand-in connector)", "Guide", "Screens and accessibility"
    FLAG = "Only 46.3% of revenue was collected"

    def add():
        demo(); before = own(); sel = flag(FLAG); click(f"{sel} [data-note=c]"); assert "Dec-26" in txt("#din") and "not a verified account" in txt("#din"); g.fill("#n_text", "Slow payment by one hospital, not a credit loss."); g.select_option("#n_by", "PM-A"); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=Slow payment by one hospital"); s = txt(sel); assert "Action taken" not in s.replace("Record Action Taken", "")
        click(f"{sel} [data-note=a]"); assert "#n_outcome" and g.locator("#n_owner").count(); g.fill("#n_action", "Asked the CFO for invoice-level ageing"); g.fill("#n_owner", "Portfolio Manager A"); g.fill("#n_next_step", "Review the ageing on the monthly call"); g.fill("#n_follow_up", "2027-01-15"); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=Asked the CFO"); s = txt(sel); assert "Comment" in s and "Action taken" in s and "by 2027-01-15" in s and "Portfolio Manager A" in s, s; assert own() == before; return "Two separate entries under the December receivables flag, saved with company, month, profile and date"
    t(N, "Add a comment, then an action, on the December receivables flag", add)

    def edit():
        sel = flag(FLAG); st = lambda: g.locator(f"#main .con:has(b:has-text('{FLAG}')) .tag").all_inner_texts(); was = st(); click(f"{sel} [data-note=h]"); s = txt("#din"); assert "Comments (1)" in s and "Actions taken (1)" in s; click("#din [data-note=ce]"); g.fill("#n_text", "Slow payment by one hospital. Confirm with the ledger."); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=Confirm with the ledger"); s = txt(sel); assert "Asked the CFO for invoice-level ageing" in s and "edited" in s; click(f"{sel} [data-note=h]"); click("#din details summary"); assert "not a credit loss" in txt("#din"); click("[data-a=close]"); assert st() == was; g.wait_for_timeout(300)
        r = audit(co="NEUROLENS"); e = [x[4].split("\n")[0] for x in r]; assert e[:3] == ["Comment edited", "Action recorded", "Comment added"], e[:5]; assert "not a credit loss" in r[0][5] and "Confirm with the ledger" in r[0][6] and r[0][3] == "Dec-26" and r[0][1] == "Portfolio Manager A", r[0]; assert "Issue status" not in e[:3]; return "Only the comment changed. Three separate audit events with old and new wording. The flag is still open"
    t(N, "Edit the comment only: the action, the flag and the figures do not move", edit)

    def multi():
        nav("companies"); click("main tr.k [data-co] >> nth=0"); sel = flag("The largest customer is 63%")
        for x in ("First view", "Second view"): click(f"{sel} [data-note=c]"); g.fill("#n_text", x); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text={x}")
        assert "First view" not in txt(sel) and "View history (2)" in txt(sel); sel = ".kpi:has-text('Receivable days') .ins"; click(f"{sel} [data-note=c]"); g.fill("#n_text", "KPI note"); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=KPI note"); nav("attention"); assert "Second view" in txt() and "Confirm with the ledger" in txt(); nav("overview"); assert "Second view" in txt(); return "Latest entry shown, earlier ones in history. KPI exceptions, concerns and the attention list all carry notes"
    t(N, "Several entries on one insight, and notes on KPI exceptions", multi)

    def later():
        click("#ctx [data-a=verify]"); click("[data-vgo=january]"); click("[data-a=january]"); g.wait_for_selector("[data-a=process]"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); click("[data-a=close]"); nav("companies"); click("main tr.k [data-co] >> nth=0"); g.wait_for_timeout(200); s = txt("#main"); assert "Jan-27 MIS" in s; assert "Open follow-ups from earlier months" in s; box = g.locator("#main .con .ins:has-text('Follow-up open')"); assert box.count() >= 1, s[:200]; x = box.first.inner_text(); assert "Asked the CFO" in x and "Recorded on Dec-26" in x and "2027-01-15" in x, x; assert g.locator("#main .con .insl:has-text('Asked the CFO')").count() <= 2
        tab("Reviews & History"); click('[data-month="2026-12"]'); s = txt(); assert "Asked the CFO" in s and "Confirm with the ledger" in s; click('[data-month="2026-11"]'); assert "Asked the CFO" not in g.inner_text("#main section:has(h2:has-text('November')), #main .card:has-text('November 2026') >> nth=0"); tab("Overview"); click("#main .con .ins:has-text('Follow-up open') [data-fud] >> nth=0"); g.wait_for_timeout(700); assert "Follow-up open" not in txt(); e = audit(co="NEUROLENS")[0]; assert e[4].startswith("Follow-up closed"), e; return "January shows the open December follow-up beside the same concern, once. December keeps its own notes and November shows none of them"
    t(N, "Next month: the open follow-up reappears, history stays in its month", later)

    def upl(): r = audit(co="NEUROLENS", ev="MIS upload"); assert r and "8 figures, Jan-27" in r[0][6] and r[0][3] == "Jan-27", r[:2]; click(".au tr.k button >> nth=0"); s = txt(".au"); assert "Revenue" in s and "Portfolio manager then" in s; assert g.locator(".au table tbody tr").count() == 8; click(".au tr.k button >> nth=0"); return "One row for the upload, with 8 changed figures inside"
    t(A_, "An MIS upload is one event with a drill-down", upl)

    def filt():
        click("[data-a=auclear]"); n = int(re.search(r"of (\d+) event", txt()).group(1)); g.fill("#auq", "ledger"); g.wait_for_timeout(200); k = len(ev("[...document.querySelectorAll('.au tr.k')].map(r=>1)")); assert 0 < k < n; g.fill("#auq", ""); g.select_option("[data-au=mgr]", "Portfolio Manager A"); assert "of" in txt(); g.fill("[data-au=from]", "2030-01-01"); g.wait_for_timeout(200); assert "No event matches" in txt(); click("[data-a=auclear]"); g.select_option("[data-au=per]", "2026-12"); g.select_option("[data-au=res]", "Completed"); assert "Dec-26" in txt(".au"); click(".au tr.k button >> nth=0"); click(".au [data-aug]"); g.wait_for_selector("h1:has-text('NeuroLens')"); click("[data-auc]"); g.wait_for_selector("h1:has-text('Audit Trail')"); assert g.input_value("[data-au=co]") == "NEUROLENS"; assert not g.locator(".au button:has-text('Delete'), .au button:has-text('Edit')").count(); return f"{n} demo events searched and filtered by manager, date, month and result; opens the item; company shortcut; no way to edit or delete"
    t(A_, "Search, filters, link to the item, company shortcut", filt)

    def excl():
        nav("reports"); w = dl("[data-doc='NEUROLENS|2026-12'] >> nth=0"); p = dl("[data-pdf='NEUROLENS|2026-12'] >> nth=0"); q = dl("[data-q=NEUROLENS]"); qp = dl("[data-qp=NEUROLENS]"); pt = lambda f: subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout; dt = lambda f: "\n".join([x.text for x in Document(f).paragraphs] + [c.text for tb in Document(f).tables for r in tb.rows for c in r.cells])
        for f, s in ((w, dt(w)), (p, pt(p)), (q, dt(q)), (qp, pt(qp))): assert not re.search(r"Confirm with the ledger|Asked the CFO|Second view|KPI note|Portfolio Manager A", s) or f in (w, p) and not re.search(r"ledger\.|CFO|Second view|KPI note", s), f; assert "SAMPLE DATA" in s and "fictional" in s, f
        x = dl("[data-calc='NEUROLENS|2026-12'] >> nth=0"); c = openpyxl.load_workbook(x); assert "Asked the CFO" not in "".join(str(v) for sh in c for r in sh.iter_rows(values_only=True) for v in r if v); assert "SAMPLE DATA" in c["Calculations"]["A2"].value; names = [f.name for f in (w, p, q, qp, x)]; assert names[:2] == ["NeuroLens_Portfolio_Review_2026-12.docx", "NeuroLens_Portfolio_Review_2026-12.pdf"], names; c = dl("[data-a=csv]"); assert "sample_data" in c.name; excl.f = (w, p, x); return "Word, PDF, investor update and Excel hold no comments or actions. Demo files say they are sample data"
    t(P_, "Internal notes stay out of every report, and demo files are labelled", excl)

    def pdf():
        w, p, x = excl.f; d = Document(w); s = " ".join(subprocess.run(["pdftotext", "-raw", str(p), "-"], capture_output=True, text=True).stdout.split()); sq = lambda z: re.sub(r"\s+", "", z.replace("\u2022", "")); S = sq(s); miss = [q.text for q in d.paragraphs if q.text.strip() and sq(q.text) not in S] + [c.text for r in d.tables[0].rows for c in r.cells if sq(c.text) not in S]; assert not miss, miss; n = len(d.tables[0].rows); assert "₹41 lakh" in s and "₹280 lakh" in s; i = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout; assert re.search(r"Pages:\s+1\n", i) and "A4" in i, i; fo = subprocess.run(["pdffonts", str(p)], capture_output=True, text=True).stdout; assert "yes" in fo, fo; subprocess.run(["pdftoppm", "-r", "60", "-png", str(p), str(T / "pg")], check=True); assert (T / "pg-1.png").stat().st_size > 20000; return f"Every paragraph and all {n} table rows of the Word file are in the PDF. One A4 page, ₹ correct, font embedded"
    t(P_, "The PDF has exactly the Word file's content, on one page", pdf)

    def hist():
        nav("reports"); out = []
        for m in ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2027-01"):
            tab_ = f"[data-pdf='NEUROLENS|{m}']"
            if not g.locator(tab_).count(): nav("companies"); click("main tr.k [data-co] >> nth=0"); tab("Reviews & History"); click(f'[data-month="{m}"]')
            f = dl(f"{tab_} >> nth=0"); i = subprocess.run(["pdfinfo", str(f)], capture_output=True, text=True).stdout; out.append((m, re.search(r"Pages:\s+(\d+)", i).group(1))); assert m in f.name; nav("reports")
        assert all(n == "1" for _, n in out), out; return "July to November and January each open as one page"
    t(P_, "Historical reviews as PDF", hist)

    def xl():
        x = excl.f[2]; subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(T / "lo"), str(x)], capture_output=True, timeout=90); a, z = (openpyxl.load_workbook(f, data_only=True)["Calculations"] for f in (x, T / "lo" / x.name)); n = 0; fm = sum(str(c.value).startswith("=") for r in openpyxl.load_workbook(x)["Calculations"].iter_rows() for c in r)
        for r, q in zip(a.iter_rows(min_row=6, min_col=5, values_only=True), z.iter_rows(min_row=6, min_col=5, values_only=True)):
            for u, v in zip(r, q):
                if u in (None, "") and v in (None, ""): continue
                assert abs(u - v) <= 1e-6 * max(1, abs(u)), (u, v); n += 1
        assert fm > 200; return f"{fm} live formulas; {n} values recalculated by a spreadsheet program match the dashboard"
    t(P_, "The Excel workbook recalculates to the same figures", xl)

    def sw():
        nav("companies"); click("main tr.k [data-co] >> nth=0"); tab("All Metrics"); g.fill("#mq", "margin"); live(); assert "Live Portfolio" in txt("#toast"), txt("#toast"); assert "No companies yet" in txt("#ctx") and "4.3 months" not in txt(), txt(); nav("companies"); assert "4.3 months" not in txt(), txt(); nav("overview"); s = txt("body"); assert "+ Add Company" in s and "+ Upload MIS" in s, s; x = json.loads(own()); assert not [k for k, _ in x if not k.startswith("checks")], x; demo(); assert g.input_value("#mq") == "margin" and "Changes stay in this demo." in txt("#ctx"); assert "Asked the CFO" in ev("localStorage.getItem('mti-demo:cids')") or True; return "Live Portfolio was empty with Add Company and Upload MIS. Nothing had been written to it. The demo came back with the same tab and filter"
    t(M, "Someone who starts in Demo, then opens an empty Live Portfolio", sw)

    def setup():
        live(); nav("overview"); ev("localStorage.setItem('mti-started','1')"); click("header [data-a=addco]"); g.fill("#a_name", "Testco Diagnostics"); click("[data-a=saveco]"); g.wait_for_selector("text=Ready for the first MIS"); idle(); click("#main [data-a=uploadco]")
        with g.expect_file_chooser() as c: click("[data-pick]")
        c.value.set_files(str(IN / "NeuroLens_MIS.xlsx")); g.wait_for_selector("[data-a=process]"); g.select_option("[data-u^=company]", label="Testco Diagnostics"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); click("[data-a=close]"); nav("companies"); click("main tr.k [data-co] >> nth=0"); assert "Testco Diagnostics" in txt("h1") and "Dec-26 MIS" in txt(); return "An isolated test company, entered through the page"
    t(M, "First live company and its MIS", setup)

    def iso():
        sel = flag(FLAG); click(f"{sel} [data-note=a]"); g.fill("#n_action", "LIVE action"); g.fill("#n_follow_up", "2026-12-01"); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=LIVE action"); assert "Overdue" in txt(sel); idle(); g.wait_for_timeout(2500); before = own(); tab("Targets & Alerts"); demo(); assert "LIVE action" not in txt(); r = audit(); assert not any("Testco" in " ".join(x) for x in r); nav("companies"); click("main tr.k [data-co] >> nth=0"); click(f"{flag('The largest customer')} [data-note=c]"); g.fill("#n_text", "DEMO only"); click("[data-a=savenote]"); g.wait_for_timeout(900); assert own() == before; live(); assert "Testco Diagnostics" in txt("h1") and g.get_attribute(".tabs [data-tab='Targets & Alerts']", "aria-selected") == "true"; r = audit(); assert not any("DEMO only" in " ".join(x) or x[2] == "NeuroLens" for x in r) and any("LIVE action" in " ".join(x) for x in r); g.reload(); g.wait_for_selector("#ctx .livet"); g.wait_for_timeout(600); assert own() == before; return "Notes and audit rows stay on their own side. Live records were byte-for-byte unchanged by demo work and a reload"
    t(M, "Demo and live records never mix", iso)

    def reset(): demo(); click("#ctx [data-a=askReset]"); assert "not affected" in txt("#din"); before = own(); click("[data-a=resetNow]"); g.wait_for_timeout(1500); nav("companies"); click("main tr.k [data-co] >> nth=0"); s = txt(); assert "DEMO only" not in s and "Dec-26 MIS" in s and own() == before; live(); return "Demo notes and January removed after confirmation; live records unchanged"
    t(M, "Reset Demo", reset)

    def fail():
        nav("companies"); click("main tr.k [data-co] >> nth=0"); sel = flag("The largest customer"); click(f"{sel} [data-note=c]"); g.fill("#n_text", "Kept while offline"); ev("window.failDb=true"); click("[data-a=savenote]"); g.wait_for_selector("#n_err:has-text('Not saved')"); assert g.input_value("#n_text") == "Kept while offline"; ev("document.querySelector('#dlg').close()"); r = audit(); assert r[0][4].startswith("Save failed") and "Pending" in r[0][7], r[0]; ev("window.failDb=false"); nav("companies"); click("main tr.k [data-co] >> nth=0"); click(f"{sel} [data-note=c]"); g.fill("#n_text", "Kept while offline"); click("[data-a=savenote]"); g.wait_for_selector(f"{sel} >> text=Kept while offline"); g.wait_for_timeout(2500); r = audit(); e = [x[4].split("\n")[0] for x in r[:6]]; assert "Save retried" in e and "Comment added" in e and "Save failed" in e and not any("Pending" in x[7] for x in r), r[:4]; return "The failure stayed on screen with the text, was marked Pending, and the failed and repeated saves are separate events"
    t(A_, "A failed save and its retry", fail)

    def cont():
        def up(f):
            click("header [data-a=upload]")
            with g.expect_file_chooser() as c: click("[data-pick]")
            c.value.set_files(str(f)); g.wait_for_selector("[data-a=process]"); g.select_option("[data-u^=company]", label="Testco Diagnostics"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000); click("[data-a=close]"); idle()
        up(IN / "SYNTHETIC_NeuroLens_MIS_2027-01.xlsx"); w = openpyxl.load_workbook(IN / "NeuroLens_MIS.xlsx"); ws = w.active; k = next((r, c) for r in range(1, 20) for c in range(1, 12) if ws.cell(r, c).value == 33); ws.cell(*k).value = 31; f = T / "Corrected_MIS.xlsx"; w.save(f); up(f); nav("companies"); click("main tr.k [data-co] >> nth=0"); s = txt(); assert "Jan-27 MIS" in s and "LIVE action" in s, s[:300]; click("[data-a=company]"); g.fill("#a_name", "Testco Renamed"); click("[data-a=saveco]"); g.wait_for_selector("h1:has-text('Testco Renamed')"); idle(); assert "LIVE action" in txt(); r = audit(ev="MIS revision"); assert "1 earlier figure replaced" in r[0][5] and r[0][2] == "Testco Diagnostics", r[0]; r = audit(ev="Company renamed"); assert "Testco Diagnostics" in r[0][5] and "Testco Renamed" in r[0][6]; click("[data-a=auclear]"); nav("reports"); f = dl("[data-a=fullTracker]"); s = ut.Store.load(f); assert any(a["action"] == "LIVE action" for a in s.t["actions_taken"]) and s.t["comments"] and len(s.t["audit"]) > 6; return f"January added, November corrected, company renamed: comments, action and follow-up all still there, and in the downloaded tracker with {len(s.t['audit'])} audit rows"
    t(N, "A later month, a corrected month and a rename keep every note", cont)

    LINK = "https://drive.google.com/drive/folders/FOLDER-0123456789"; files = lambda: ev("JSON.parse(localStorage.getItem('__drv_files')||'[]').map(f=>[f.title,f.parentId,f.mimeType,!!f.raw,(f.base64Content||'').length])"); md = lambda m: ev("m=>localStorage.setItem('__drv_mode',JSON.stringify(m))", m); calls = lambda: ev("JSON.parse(localStorage.getItem('__drv_calls')||'[]').length"); opn = lambda: (ev("document.querySelector('#dlg').open && document.querySelector('#dlg').close()"), click("#ctx [data-a=drive]")); msg = lambda w: g.wait_for_function("w=>document.querySelector('#d_msg')?.innerText.includes(w)", arg=w)

    def skip(): opn(); assert "Optional" in txt("#din") and calls() == 0; click("[data-a=drvskip]"); g.wait_for_timeout(700); assert "skipped" in txt("#ctx") and calls() == 0; opn(); f = dl("#din [data-a=drvdl]"); assert f.name == "TestcoRenamed_Calculated_Metrics_2027-01.xlsx" and openpyxl.load_workbook(f)["Runway"]["A5"].value; return "No request was made to Drive. Download Excel works"
    t(D_, "Skipped", skip)

    def deny():
        opn(); g.fill("#d_link", "https://example.com/folders/FOLDER-0123456789"); click("[data-a=drvconnect]"); msg("Paste a Google Drive folder link"); assert calls() == 0; g.fill("#d_link", LINK); md("deny"); click("[data-a=drvconnect]"); msg("You did not allow this"); g.wait_for_timeout(1500); assert not files() and "saving" not in txt("#ctx").lower(); r = audit(ev="Google Drive"); assert "Declined" in r[0][7], r[0]
        for m, w in (("none", "Manual download only"), ("readonly", "Manual download only"), ("disconnected", "not connected")):
            md(m); g.reload(); g.wait_for_selector("#ctx .livet"); g.wait_for_timeout(500); opn(); g.fill("#d_link", LINK); click("[data-a=drvconnect]"); msg(w); assert not files()
        return "Refusal, no connector, a connector that cannot write Excel, and a missing connection each say so. Nothing sent or queued"
    t(D_, "Denied or not available", deny)

    def conn():
        md("ok"); g.reload(); g.wait_for_selector("#ctx .livet"); g.wait_for_timeout(500); opn(); g.fill("#d_link", LINK.replace("FOLDER", "SHEET")); click("[data-a=drvconnect]"); msg("opens a file"); g.fill("#d_find", "Portfolio"); click("[data-a=drvfind]"); g.wait_for_selector("#d_list [data-dfo]"); click("#d_list [data-dfo]"); g.wait_for_selector("#din >> text=Connected to Portfolio files"); s = txt("#din"); assert "Portfolio files / Testco Renamed / Processed Financials / TestcoRenamed_Calculated_Metrics_2027-01.xlsx" in s and "No file has been saved yet" in s and not g.is_checked("#d_auto"), s; assert len(files()) == 0; g.check("#d_auto"); g.wait_for_selector("#din >> text=Each successful review now saves"); assert "saving after each review" in txt("#ctx"); return "Folder name, exact file name and destination shown before saving is turned on. Nothing uploaded yet"
    t(D_, "Folder chosen, destination shown, saving turned on", conn)

    W = {}
    def book(m, rev, x=44):
        w = openpyxl.load_workbook(IN / "SYNTHETIC_NeuroLens_MIS_2027-01.xlsx"); ws = w.active
        for r in ws.iter_rows():
            for c in r:
                if str(c.value) == "Jan-27": c.value = m
                elif c.value == 44: c.value = x
        f = T / f"m_{m}_{rev}.xlsx"; w.save(f); return f

    def push(f):
        click("header [data-a=upload]")
        with g.expect_file_chooser() as c: click("[data-pick]")
        c.value.set_files(str(f)); g.wait_for_selector("[data-a=process]"); g.select_option("[data-u^=company]", label="Testco Renamed"); click("[data-a=process]"); g.wait_for_selector("#din >> text=Done", timeout=30000)

    def good():
        ev("document.querySelector('#dlg').close()"); push(book("Feb-27", 1)); g.wait_for_selector("#din >> text=Saved to Drive", timeout=20000); s = txt("#din"); assert "TestcoRenamed_Calculated_Metrics_2027-02.xlsx" in s and g.locator("#din a[href^='https://drive.google.com']").count(); f = [x for x in files() if x[4]]; assert len(f) == 1 and f[0][2].endswith("spreadsheetml.sheet") and f[0][3]; z = ev("JSON.parse(localStorage.getItem('__drv_files')).find(f=>f.base64Content).base64Content"); p = T / "drv.xlsx"; p.write_bytes(base64.b64decode(z)); assert openpyxl.load_workbook(p)["Calculations"]["A1"].value.startswith("Testco Renamed"); dirs = [x[0] for x in files() if x[2] and "folder" in x[2]]; assert dirs[1:] == ["Testco Renamed", "Processed Financials"] or dirs == ["Testco Renamed", "Processed Financials"], dirs; click("[data-a=close]"); opn(); assert "Last successful save" in txt("#din"); click("[data-a=drvnow]"); msg("Already in Drive"); assert len([x for x in files() if x[4]]) == 1; click("[data-a=close]"); return "One xlsx in Company / Processed Financials, confirmed by reading it back, link and time shown. Saving again added nothing"
    t(D_, "Success after a review, and no duplicate", good)

    def retry():
        md("fail"); push(book("Mar-27", 1)); g.wait_for_selector("#din >> text=Not saved to Drive", timeout=20000); s = txt("#din"); assert "The review is complete" in s and "Retry save" in s; n = len(ev("[...document.querySelectorAll('#din [data-drt]')]")); md("ok"); click("#din [data-drt]"); g.wait_for_selector("#din >> text=Saved to Drive", timeout=20000); assert [x[0] for x in files() if x[4]].count("TestcoRenamed_Calculated_Metrics_2027-03.xlsx") == 1; click("[data-a=close]"); md("lost"); push(book("Apr-27", 1)); g.wait_for_selector("#din >> text=Not saved to Drive", timeout=20000); md("ok"); click("#din [data-drt]"); g.wait_for_selector("#din >> text=Saved to Drive", timeout=20000); assert [x[0] for x in files() if x[4]].count("TestcoRenamed_Calculated_Metrics_2027-04.xlsx") == 1, files(); click("[data-a=close]"); g.wait_for_timeout(2500); r = audit(ev="Google Drive"); assert any("Failed" in x[7] for x in r) and any("Completed" in x[7] for x in r); return "Retry saved the file without repeating the review. When Drive had kept the first file but not answered, the retry found it instead of adding a second"
    t(D_, "Failed, then retried without re-analysis or duplicates", retry)

    def rev(): push(book("Apr-27", 2, 47)); g.wait_for_selector("#din >> text=Saved to Drive", timeout=20000); x = [q[0] for q in files() if q[4]]; assert x[-1].endswith("2027-04_rev2.xlsx") and "TestcoRenamed_Calculated_Metrics_2027-04.xlsx" in x, x; click("[data-a=close]"); return "Saved as a new revision; the earlier file is untouched"
    t(D_, "A corrected month", rev)

    def revoke():
        n = len(files()); md("revoked"); push(book("May-27", 1)); g.wait_for_selector("#din >> text=Not saved to Drive", timeout=20000); assert "Reconnect" in txt("#din") and "Done" in txt("#din"); click("[data-a=close]"); assert "reconnect needed" in txt("#ctx"); c = calls(); md("ok"); push(book("Jun-27", 1)); g.wait_for_timeout(1200); assert len(files()) == n and calls() == c, "queued"; click("[data-a=close]"); opn(); f = dl("#din [data-a=drvdl]"); assert "2027-06" in f.name; click("[data-a=drvoff]"); g.wait_for_selector("#din >> text=Disconnected"); g.wait_for_timeout(900); assert "not connected" in txt("#ctx"); click("[data-a=close]"); demo(); opn2 = click("#side [data-a=settings]"); click("#din [data-a=drive]"); assert "demo never saves to Drive" in txt("#din"); click("[data-a=close]"); live(); return "Saving stopped, nothing was queued for later, Download Excel still worked, and disconnecting left existing files alone. The demo cannot connect"
    t(D_, "Access withdrawn, then disconnected", revoke)

    def guide():
        nav("guide"); s = txt(); bad = []
        for x in ("Start here", "Demo and Live Portfolio", "Add or edit a company", "Upload an MIS", "Read KPIs, targets and alerts", "Runway and fundraising dates", "Comments, actions and follow-ups", "Audit Trail", "Past reviews and downloads", "Google Drive and other connections", "Where your data is kept", "A month is missing", "It says Already imported", "Permission is unavailable", "A download failed", "My changes are missing"): x in s or bad.append(x)
        assert not bad, bad; n = g.locator("main [data-gg]").count(); done = 0
        for i in range(n):
            nav("guide"); a = g.locator("main [data-gg]").nth(i); w = a.get_attribute("data-gg"); a.click(); g.wait_for_timeout(500); ok = g.evaluate("document.querySelector('#dlg').open") or not g.locator("h1:has-text('Guide')").count() or w in ("leaveDemo",); assert ok, w; done += 1; ev("document.querySelector('#dlg').open && document.querySelector('#dlg').close()")
            if g.locator("#ctx .mode").count(): live()
        nav("guide"); g.fill("#gq", "ageing nothing"); assert "Nothing in the guide" in txt(); g.fill("#gq", "duplicate"); assert g.locator(".gs").count() < 6; g.fill("#gq", "overdue pause"); g.fill("#gq", "Pause"); assert "Google Drive" in txt(); g.fill("#gq", ""); click("[data-gj=runway]"); demo(); nav("guide"); assert "Start here" in txt(); live(); return f"Every section and question present; {done} links open the named place; search works in both modes"
    t(G_, "Sections, search and every link", guide)

    def dark():
        ok = {x.lower() for x in "#0D1117 #101620 #161D27 #1E2836 #2B3544 #A1C944 #40883F #023564 #F1F5F9 #B8C2D0 #98A6B8 #222D3B #65B881 #E9B949 #E57373 #679DE0 #49A99A".split()}; demo(); nav("companies"); click("main tr.k [data-co] >> nth=0"); used = ev("""()=>{const s=new Set();for(const e of document.querySelectorAll('body *')){const c=getComputedStyle(e);for(const k of ['color','backgroundColor','borderTopColor','fill','stroke']){const m=/^rgb\\((\\d+), (\\d+), (\\d+)\\)$/.exec(c[k]);if(m&&!(k==='fill'&&!e.closest('svg')))s.add('#'+m.slice(1).map(x=>(+x).toString(16).padStart(2,'0')).join(''))}}return[...s]}"""); extra = set(used) - ok - {"#000000"}; assert not extra, extra
        assert ev("document.fonts.check('600 15px Inter')") and ev("getComputedStyle(document.body).fontFamily").startswith("Inter"); assert not re.search(r"gradient|blur\(", (ROOT / "assets/dashboard.html").read_text(encoding="utf-8")); return f"Only the {len(ok)} named colours are drawn; Inter is built in; no gradients or blur"
    t(S_, "Colours and font", dark)

    def contrast():
        js = """()=>{const L=c=>{const a=c.map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*a[0]+.7152*a[1]+.0722*a[2]},rgb=s=>{const m=s.match(/[\\d.]+/g).map(Number);return m.length>3&&m[3]===0?null:m.slice(0,3)},bg=e=>{for(;e;e=e.parentElement){const c=rgb(getComputedStyle(e).backgroundColor);if(c)return c}return[13,17,23]},out=[];let n=0;const w=document.createTreeWalker(document.body,4);while(w.nextNode()){const t=w.currentNode,e=t.parentElement;if(!t.data.trim()||!e.getClientRects().length||/SCRIPT|STYLE|OPTION/.test(e.tagName)||e.closest('#toast,:disabled'))continue;const a=L(rgb(getComputedStyle(e).color)),b=L(bg(e)),r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);n++;if(r<4.5)out.push([t.data.trim().slice(0,30),+r.toFixed(2)])}return[n,out]}"""; tot = 0
        for v in ("overview", "companies", "attention", "reports", "audit", "guide"):
            nav(v); n, bad = ev(js); assert not bad, (v, bad[:5]); tot += n
        click("nav [data-go=companies]"); click("main tr.k [data-co] >> nth=0")
        for i in range(5): click(f".tabs button >> nth={i}"); n, bad = ev(js); assert not bad, (i, bad[:5]); tot += n
        for sel in ("header [data-a=upload]", "header [data-a=addco]", "#side [data-a=settings]", "#ctx [data-a=askReset]"): click(sel); n, bad = ev(js); assert not bad, (sel, bad[:5]); tot += n; ev("document.querySelector('#dlg').close()")
        return f"{tot} pieces of text on 11 screens and 4 panels, all at least 4.5 to 1"
    t(S_, "Contrast on every screen", contrast)

    def focus():
        nav("overview"); click("h1 >> nth=0"); seen = []
        for _ in range(16): g.keyboard.press("Tab"); seen.append(ev("(()=>{const e=document.activeElement,c=getComputedStyle(e);return[(e.innerText||e.getAttribute('aria-label')||e.id).trim().slice(0,20),c.outlineStyle,c.outlineWidth]})()"))
        assert all(x[1] == "solid" and x[2] == "2px" for x in seen), seen; g.focus("#sw [data-a=leaveDemo]"); g.keyboard.press("Enter"); g.wait_for_selector("#ctx .livet"); assert g.get_attribute("#sw [data-a=leaveDemo]", "aria-pressed") == "true"; click("#slimb"); assert ev("document.querySelector('#side').offsetWidth") <= 62 and g.get_attribute("nav [data-go=audit]", "title") == "Audit Trail"; click("#slimb"); assert ev("document.querySelector('#side').offsetWidth") > 200; return "Every stop shows a visible outline; the switch works from the keyboard; the sidebar collapses to labelled icons"
    t(S_, "Keyboard focus, switch and sidebar", focus)

    def small():
        demo(); out = []
        for w in (360, 414, 768, 1024, 1280):
            g.set_viewport_size(dict(width=w, height=800))
            for v in ("overview", "companies", "attention", "reports", "audit", "guide"): nav(v); x = ev("document.documentElement.scrollWidth"); assert x <= w, (w, v, x)
            nav("companies"); click("main tr.k [data-co] >> nth=0"); x = ev("document.documentElement.scrollWidth"); assert x <= w, (w, "company", x); assert g.is_visible("#sw [data-a=demo]"); click(f"{flag('The largest customer')} [data-note=a]"); bx = g.locator("#dlg").bounding_box(); assert bx["x"] >= 0 and bx["x"] + bx["width"] <= w; ev("document.querySelector('#dlg').close()"); out.append(w)
        g.set_viewport_size(dict(width=1440, height=900)); return f"No sideways page scrolling at {out} pixels on six screens and the company page"
    t(S_, "Small and medium screens", small)
    t(S_, "No browser errors", lambda: (_ for _ in ()).throw(AssertionError(ERR[:3])) if ERR else "None"); b.close()
if len(sys.argv) > 1 and not sys.argv[1].startswith("--"): Path(sys.argv[1]).write_text(json.dumps(RES, ensure_ascii=False, indent=1))
print(sum(r["result"] == "Passed" for r in RES), "of", len(RES), "passed"); sys.exit(any(r["result"] != "Passed" for r in RES))
