# Portfolio Pulse

Each month, portfolio companies send an MIS spreadsheet. This turns it into checked metrics, cash runway, a one-page review, questions for the founder and an updated portfolio dashboard, inside your own Claude account.

![The NeuroLens demo dashboard](screenshots/02-demo-overview.png)

**See it before installing:** download [the demo page](demo/Portfolio-Pulse_Dashboard.html) with GitHub's **Download raw file** arrow, open it in a browser and choose **Explore Demo**. Or read a [sample monthly review (PDF)](samples/NeuroLens_Portfolio_Review_2026-12.pdf) and the [sample Calculation Audit Report (Excel)](samples/Calculation%20Audit%20Report.xlsx).

## Quick Start

1. **Download the installer:** [Portfolio-Pulse-Claude-Skill.zip](downloads/Portfolio-Pulse-Claude-Skill.zip). On GitHub, choose **View raw** or the **Download raw file** arrow. Keep it zipped.
2. **Open Plugins** in Claude's sidebar, or go to [claude.ai/plugins](https://claude.ai/plugins).
3. **Upload it.** Choose **Add**, then **Upload plugin**, and select the ZIP.
4. **Check it is on** under **Your plugins**.
5. **Start a new chat and paste this:**

```text
I’ve installed Portfolio Pulse. Create my private dashboard from the bundled template. Let me choose Explore Demo or Live Portfolio. In Demo, show me how to review a NeuroLens insight, add a comment, record an action and download a PDF. In Live Portfolio, help me add my first company and upload its MIS. Offer Google Drive saving as an optional step.
```

Claude creates your private dashboard and offers **Explore Demo** or **Live Portfolio**.

**Which ZIP?** Only `Portfolio-Pulse-Claude-Skill.zip` installs. GitHub's **Code > Download ZIP** gives you the whole repository, which is not an installer.

**No Plugins in your sidebar?** Your account has the older layout. Use **Customize > Skills > + > + Create skill > Upload a skill**.

**Option missing or upload refused?** Code execution must be on: **Settings > Capabilities > Code execution and file creation** (newer layout: **Create and edit files**). On Team and Enterprise plans an owner controls this in **Organization settings > Plugins & skills**, and whether people may upload their own Skills.

Menu names checked against Anthropic's [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) on 26 December 2026.

## Demo and Live Portfolio

The **Demo | Live Portfolio** switch is at the top of every page. Demo is NeuroLens, a fictional company with six months of figures. It shows an amber badge and a banner, and its files say they are sample data. Live Portfolio is your own companies. Each side keeps its own records, history, filters and unfinished work. **Reset Demo** asks first and never touches your portfolio.

| Demo | Live Portfolio, before the first company |
|---|---|
| ![Demo company page](screenshots/03-demo-company.png) | ![Live Portfolio](screenshots/01-live-portfolio.png) |

Choose **Verify in five minutes**. Each expected result was worked out from the workbook's cells with separate arithmetic.

| Check | Expected |
|---|---|
| December cash burn | 353 − 280 = ₹73 lakh |
| December collections | 52 + 41 − 74 = ₹19 lakh, or 46.3% of revenue |
| Gross margin critical threshold moved from 50 to 45 | December changes from critical to warning |
| Runway, then with the largest customer paying 60 days late | 3.9 months, then 3.6 |
| January test file uploaded twice | Added once, then recognised |
| Sample board note about one customer's payment | Held as unverified, with a request for the customer ledger |


## Everyday tasks

**Add your view, or what you did.** Under any concern, KPI exception or alert, choose **Add Comment** or **Record Action Taken**. They are saved separately and keep their history. An open follow-up appears again next month. Neither changes a figure or closes the issue, and both stay out of Word, PDF and investor reports.

![Comment and action on a concern](screenshots/04-comment-and-action.png)

**See who changed what.** **Audit Trail** lists uploads, edits, comments, reports, exports and failed saves, with old and new values. Names are the profile chosen in the dashboard, not a verified account.

![Audit Trail](screenshots/05-audit-trail.png)

**Download a review.** **Word**, **PDF** and **Excel** sit beside each month in **Reports**.

**Check a number.** Choose it. A side panel shows the formula, the numbers in it, the source file and cell, and the history. Choose an input to go one step further back.

![Trace a calculation](screenshots/06-trace-a-calculation.png)

**See every formula.** **Formula & Audit Centre** lists them all. **Verified** means a second, separate calculation gave the same result. No figure is calculated by the language model. [How it works](docs/calculation-methodology.md).

![Formula & Audit Centre](screenshots/10-formula-centre.png)

**Change a formula.** Open a figure and choose **Edit Formula**. Pick a common choice, such as six-month burn for runway, or build your own from menus. You see both results for every month before saving. Issued reviews keep their figures, and any earlier version can be restored.

![Edit a formula](screenshots/11-edit-formula.png)

**Add a formula.** In **Formula & Audit Centre**, choose **+ Add New Formula**. Build it from menus, or type it in words, such as "EBITDA divided by operating sites". You see every past month before saving. If another metric already gives the same result, even under a different name, you are told which one. New formulas can be priority KPIs with alerts, and they continue with each MIS.

![Add a formula](screenshots/12-add-formula.png)

**Move around.** Companies, managers, months, concerns, alerts, reports, files and chart points open the detail behind them. **Back** returns you to the same filters and position.

**Change a threshold.** Company > Targets & Alerts > Configure monitoring. It shows what the rule would have triggered before you save.

**Upload next month.** + Upload MIS. Check the month, currency and units, then Process. Earlier months stay as issued. A corrected figure is recorded as a revision.

**Save to Google Drive, if you want.** Settings > Google Drive. See [Google Drive](docs/setup.md#google-drive).

**Find out how.** **Guide** in the sidebar covers every task, with links to the right place.

**Connect another Artifact.** Settings > Connected Artifacts. Start with read only. See below for what truly exchanges records.

**Ask Claude.** "Which companies have under six months of runway?" "Prepare me for the NeuroLens meeting." "Process the files waiting in my dashboard."

## What is saved, and where

| Item | Where |
|---|---|
| Companies, figures, reviews, rules, connections | In the dashboard Artifact's own database, private to you. In a browser-only copy, in that browser |
| Comments, actions, audit trail | With the same records, and in the full tracker |
| Reports (Word, PDF, Excel) | Wherever you download them |
| Excel workbook after each review | In your Google Drive folder, only if you connect one and turn saving on |
| Second copy of everything | Reports > Download full tracker. It opens in Excel and Google Sheets |

**Restore history.** Reviews & History keeps every issued review and its revisions. Archived companies can be restored from Companies > Show archived. To recover a whole portfolio, give the last full tracker to Claude and ask it to rebuild the dashboard.

## Connections

Everything above works without any connection.

| Connection | What it does | Tested for this release |
|---|---|---|
| Another Artifact, direct | Reads or writes approved records when that Artifact has the connection module and allows your dashboard | Between two pages in a browser, not between two live Artifacts. Blocked in Demo |
| Another Artifact, through Claude | You ask Claude in a chat. Labelled Manual sync | Live write and read of one disposable record |
| Any link without the module | Opens it. Labelled Reference only | Yes |
| Google Drive, from the dashboard | Saves one Excel workbook per company after a review, in a folder you choose | With a stand-in connector only, not with a live Google account. If it cannot write, the page says **Manual download only** |
| Google Sheets, Google Drive, Notion, through Claude | Claude reads or files records when you have connected them | Not tested live. Manual import works |
| Weekly or monthly automatic sync | Not offered | No |

Details: [Connected Artifacts](source/portfolio-pulse/references/connected-artifacts.md) and [Sheets, Drive and Notion](source/portfolio-pulse/references/connections.md).

**These always need your action:** saving incoming records, sending anything out, test writes, sharing the dashboard. Nothing is ever emailed to a company or an investor.

## Plans

| Part of an existing plan | Optional |
|---|---|
| Uploading a Skill, with code execution on. Anthropic lists Skills for Free, Pro, Max, Ultra, Team and Enterprise; on Team and Enterprise an owner may need to allow it | Google Drive, Google Sheets, Notion |
| Creating a private Artifact. Its database depends on your plan and organisation settings. Without it, work stays in one browser | A second Artifact to exchange records with |

No server, paid API or extra subscription is used. Limits and availability change, so check [Anthropic's help centre](https://support.claude.com).

## Privacy

Your files stay in your Claude account and browser. The scripts make no network calls. The page contacts nothing outside Claude, except Google Drive if you connect it. A manager filter is a view, not access control: anyone you share the dashboard with can see every company in it. Keep it private, and never make an Artifact public to connect it.

## Known limits

- Scanned PDFs and old `.xls` files need Claude in a chat. The page itself reads `.xlsx` and `.csv`.
- Collections are estimated from receivables unless the MIS reports them. The review says so.
- Default thresholds are starting points, not advice. Set your own.
- "Verified" checks the arithmetic, not whether the MIS is right or the method suits the business.
- Limiting who can edit formulas relies on a chosen profile, not a sign-in.
- Nothing runs in the background. Reminders and alerts appear when a file is processed.
- Installation has been checked against Anthropic's documentation, not by installing in a second Claude account.
- Google Drive saving has not been tested with a live Google account.
- The dashboard is always dark. Word, PDF and Excel files keep a light layout for printing.

## In this repository

| Folder | Contents |
|---|---|
| `downloads/` | The installer |
| `demo/` | The dashboard as one page. It works offline |
| `samples/` | NeuroLens MIS, January test file, calculation workbook, Calculation Audit Report, tracker, Word and PDF reports |
| `screenshots/` | Both modes |
| `docs/` | [Calculation methodology](docs/calculation-methodology.md), [setup](docs/setup.md), [troubleshooting](docs/troubleshooting.md), [test report](docs/test-report.md) |
| `source/` | The same Skill, uncompressed. [Methodology](source/portfolio-pulse/references/financial_methodology.md) |
| `CHANGELOG.md` | [Version history](CHANGELOG.md) |

**Licence:** none chosen yet. See [LICENSE-NOTE.md](LICENSE-NOTE.md). All companies and figures here are fictional or synthetic.
