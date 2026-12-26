# Test report, version 1.8

Checked on 26 December 2026. **All 241 automated checks passed on the final version. Nothing is known to be failing.** What was not tested is listed below.

## Passed

### New name (1.8)

| Check | What was seen |
|---|---|
| Dashboard | Portfolio Pulse in the sidebar, tab title, welcome page, Guide and copied requests, in Demo and Live Portfolio |
| Files | Word, PDF and Excel, including their document properties, carry the new name |
| Records saved by version 1.7 | Open without change, in the page database and in a browser |
| Files exported under the earlier name | Still load. Connected records tagged with the earlier name are still recognised |
| Remaining uses of the earlier name | Only the version history, the upgrade notes and the code that accepts older files |

### Adding formulas (from 1.7)

| Check | What was seen |
|---|---|
| 1. Create with menus | Cash burn per site: all six preview months matched separate arithmetic (₹8.1 lakh in December). Saved as version 1, with past months filled in |
| 2. Create in words | 16 descriptions gave the expected formula. Three unclear ones were refused, with the words at fault. Nothing was guessed |
| 3. Duplicates | 12 rewrites were matched to the existing metric under a different name, such as `(1-cogs_calc/revenue)*100` to Gross margin. Saving was blocked. View and Use existing both work, and the draft is kept |
| 4. Similar formulas | Another scale, an upside-down ratio and a near-identical name were listed. Saving waited for a tick, and the tick did not carry over to a changed formula |
| 5. Validation | Ten faulty formulas were refused: missing inputs, wrong units, circular use, zero divisor and typed code |
| 6. Units | Percentage and whole-currency conversions were offered and applied. A custom unit shows wherever the metric does |
| 7. Priority, alert, reports | The new KPI reached the company page, All Metrics, Targets & Alerts, the alert list, the Word review and the Excel workbook |
| 8. Versions and Audit Trail | Created, edited, then restored: three versions, each with reason and person |
| 9. Persistence | January's MIS filled in the new formulas by itself (25.7%, matching separate arithmetic). December did not change. All were there after a reload |
| 10. Companies | Three live test companies: entire portfolio, one company, then extended to two more. A company without the input was skipped, with the reason. The demo did not change |
| 11. Claude's route | Duplicate, similar and faulty formulas were stopped. One formula was added to three companies with priority and alert |
| 12. Page and Claude agree | 36 duplicate checks and every saved row were the same in both |

### Everything from 1.6

| Check | What was seen |
|---|---|
| 1. All arithmetic is done by code | Every output was traced to its calculating code. See [where each number comes from](calculation-methodology.md#where-each-number-comes-from). No figure came from the language model |
| 2. The formula library | All 101 formulas are listed with six filters and search. For NeuroLens, 308 monthly results are verified and 78 have no result because the MIS lacks the inputs |
| 3. Trace a figure to the MIS | Runway to average burn, to October burn, to September cash in cell D8. The original file holds the same 477 |
| 4. Change a formula | Runway on six-month burn: 4.3 to 4.9 months. The KPI, concern, alert, target, review, Word and Excel changed together. November did not change |
| 5. Restore | The default gave 4.3 months again. An earlier version was then restored from a later month |
| 6. Change history | Three versions kept. The Audit Trail shows company, metric, both formulas, both results, reason, person, time and start month |
| 7. Dashboard against downloads | The Excel workbook was recalculated in LibreOffice and matches. Every sentence with a number in the Word and PDF reports matches a report rebuilt from the second calculation |
| 8. Company names | Open the company wherever they appear |
| 9. Cards, alerts, tables, charts | All six summary cards open their list. A margin alert opens the trend, calculation, history and comments. Chart points, status labels and headings respond to mouse and keyboard |
| 10. Back | Status filter, month, sort order, scroll position and search came back |
| 11. Demo and Live Portfolio | The same clicks work in both. A change across two live companies did not touch the demo |
| 12. Next month's MIS | January used the edited formula. December kept both its reviews |

## Independent calculation of NeuroLens

| Area | Verified | Different |
|---|---|---|
| Metrics, six months | 308 | 0 |
| Base and downside cash scenarios | 144 | 0 |
| Targets and alert levels | 13, and one budget rule with no budget to compare | 0 |
| Quarterly figures | 56 | 0 |
| Word and PDF reports | 35 | 0 |
| Missing, negative and zero inputs, unusual periods | 19 | 0 |
| Arithmetic written out from the MIS cells | 302 | 0 |

The check was itself tested: 25 results altered by one part in ten thousand and 25 altered numbers in report text were all caught. Full detail is in the [sample report](../samples/Calculation%20Audit%20Report.xlsx).

## Failed while testing 1.7, then fixed

| Problem | Correction |
|---|---|
| When Claude changed a formula for every company and the request also named one company, the others kept old results until their next MIS (also in 1.6) | Every company in the request is recalculated |
| A description using "revenue" was read as the last twelve months of revenue | Exact names come first. A shortened name counts only when it fits one metric |
| A wrong unit hid the duplicate notice | Duplicates are checked whatever the unit, and the unit is now suggested from the formula |
| The Excel workbook could not be made after a tracker with a new formula was reopened | Corrected, and covered by a test |

## Not tested

- Saving to a live Google Drive folder. A stand-in connector was used.
- Installing the ZIP in a second Claude account. The menu steps were compared with Anthropic's [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).
- The rendered GitHub page.
- Two live Artifacts exchanging records.
- Safari and Firefox.
- The duplicate check is a strong test on fixed numbers, not a mathematical proof. [Its limits](calculation-methodology.md#new-formulas-and-duplicates).
- The second calculation does not cover alert rules that combine several conditions or need several months in a row. They would show as Not tested. NeuroLens has none.

## Links

| Kind | Checked | Result |
|---|---|---|
| Files, images and headings linked inside the package | 36 | All resolve from the extracted ZIP, with exact capitals |
| Files named in the text | 14 | All present |
| Anthropic pages | 3 addresses | The install article was opened on 26 December 2026. The Plugins page needs a sign-in, so it was not opened |

## Automated checks

| Test | Result |
|---|---|
| New formulas | 15 of 15 |
| Formulas and navigation | 24 of 24 |
| Calculation audit | 5 of 5 |
| Calculation engine and workflow | 56 of 56 |
| Dashboard and Claude engine give the same records, including formula changes | 19 of 19 |
| Notes, audit trail, modes, PDF, Excel, Drive, Guide, design | 29 of 29 |
| First use, demo, setup and connections | 34 of 34 |
| Upload, months, companies and managers in the page | 24 of 24 |
| Dashboard filters, screens and exports | 21 of 21 |
| Company form menus | 14 of 14 |
| NeuroLens figures against version 1.7 | 6,249 recorded values identical |
| Records saved by version 1.7 | Open without change |
| Private data, credentials, private links in both ZIPs | None found |

The browser checks used Chromium with a stand-in database. To repeat them, open `source/portfolio-pulse/tests/`.
