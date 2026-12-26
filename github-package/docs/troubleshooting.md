# Troubleshooting

| What you see | What to do |
|---|---|
| Claude does not use the Skill | Open **Plugins** ([claude.ai/plugins](https://claude.ai/plugins)), or **Customize > Skills** in the older layout. Check Portfolio Pulse is switched on, then paste the prompt from [START-HERE.md](../START-HERE.md) in a new chat |
| MIS-to-Insights and Portfolio Pulse are both listed | They are the same product. Remove `mis-to-insights`, the earlier name |
| Skill upload is refused | Upload `Portfolio-Pulse-Claude-Skill.zip` itself, still zipped, not GitHub's **Code > Download ZIP**. If it is the right file, code execution may be off, or your organisation may not allow people to upload Skills. Ask its owner |
| There is no **Upload plugin** | Accounts on the older layout use **Customize > Skills > + > + Create skill > Upload a skill** |
| GitHub opens a page instead of downloading | Choose **View raw** or the **Download raw file** arrow |
| You see NeuroLens instead of your companies | Look at the switch at the top. Choose **Live Portfolio**. **Reset Demo** never affects your companies |
| Your dashboard looks light or has no Guide | It is an earlier version. Ask Claude: "Update my existing Portfolio Pulse dashboard to the installed version and keep my records" |
| "In this browser only" under the page | The page has no database. Ask Claude to recreate the Artifact with its database and downloads switched on |
| The page asks for a current snapshot | Ask Claude to rebuild the dashboard from your tracker |
| A label was read wrongly | In the upload window, open "Check how each line was read" and correct it. The choice is remembered |
| Wrong units or currency | Correct them in the upload window before processing |
| "Already imported" | The same file was processed before. Nothing changed |
| A metric says "Not enough data" | The MIS lacks an input. Metric details list what is needed |
| A PDF or scan is not read | Choose Hand to Claude, then ask "Process the files waiting in my dashboard" |
| Connection says Reference only | The link opened but that Artifact cannot answer. Ask Claude to read it, or transfer a file |
| Connection says Permission required | Check you can open it yourself. If you own it, ask Claude to add your dashboard's ID, shown by the test, to its allowed list. Do not make it public |
| "May be out of date" on evidence | The last refresh failed, was paused, or is over 45 days old. The MIS review is not affected |
| Google Drive says **Manual download only** | This view, account or connector cannot write Excel files from a page. Use **Download Excel** |
| Google Drive says **Reconnect needed** | Reconnect Google Drive in Claude's connector settings, then open Settings > Google Drive. The review itself is complete |
| "Not saved to Drive" | Choose **Retry save**. It does not repeat the review or add a second copy |
| An audit event says **Pending** | It is only in this browser until the next save succeeds. Keep the page open and choose **Saved changes > Save now** |
| A PDF or Word download fails | Allow the download when Claude asks. In the mobile app, open the page in a browser |
| A figure says **Difference** | The two calculations disagree. Do not use it. Download the Calculation Audit Report and ask Claude to look into it |
| **Save formula** is greyed out | The note above the comparison says why, such as wrong units or a circular formula. It is also grey while the formula is unchanged |
| A new formula will not save | The note in the window says why: the same formula exists, the name is used, a line is missing from the MIS, or the units do not match. For similar formulas, tick the box after checking them |
| My description in words was not understood | Use metric names as they appear in the list, joined by divided by, plus, minus, times or as a percentage of. Or copy the request shown and paste it to Claude |
| A new formula shows No result for early months | It uses earlier months or lines that the MIS does not have yet. Later months fill in as files arrive |
| A formula is missing for a company added later | Open the formula and choose **Apply to other companies** |
| A formula change did not affect an older month | It applies from the month you chose. Edit again and choose an earlier month, or **recalculate all months** |
