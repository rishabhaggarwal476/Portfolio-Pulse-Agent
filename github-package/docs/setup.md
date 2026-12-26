# Setup choices

The [Quick Start](../README.md#quick-start) is enough for most people. This page covers the choices.

**Where records are kept.** The setup step "Check where it is saved" writes, reads and removes a test record. If it says the page's own storage works, your portfolio is available wherever you open the dashboard. If it says this browser only, download the full tracker after each session.

**Google Sheets copy.** Reports > Download full tracker. In a private Google Sheet: File > Import > Upload > Replace spreadsheet. If Google Drive is connected to Claude, you can ask Claude to do it.

**Existing history.** Upload past MIS files together. They are processed in date order.

**Several managers.** Settings > Portfolio managers. Assign each company from Edit Company. Filters change the view, not who can see the data.

**Moving to a newer version.** Upload the new Skill ZIP the same way as in the [Quick Start](../README.md#quick-start), and switch off or remove the earlier one. Then ask Claude: "Update my existing Portfolio Pulse dashboard to the installed version and keep my records." Download the full tracker first.

**Coming from MIS-to-Insights.** Portfolio Pulse is the same product under a new name. Claude treats it as a separate Skill, so switch off or remove `mis-to-insights` after installing it. Your dashboard keeps its link, records and Drive folder.

**Comments and names.** Each entry carries the profile chosen in the form or in Settings. It is a label, not a sign-in.

**Sharing the tool with a colleague.** Send them the Skill ZIP, not your dashboard. Your dashboard holds your portfolio.

## Google Drive

Optional. It saves each company's Excel calculation workbook after a successful review.

1. Connect Google Drive to Claude first: **Customize > Connectors > Google Drive > Connect**. On Team and Enterprise plans an owner adds it.
2. Ask Claude: "Allow my Portfolio Pulse dashboard to use Google Drive." Claude adds three permissions to the page: read a file's name, search, create a file.
3. In the dashboard, choose **Settings > Google Drive**. Paste a folder link or find the folder, then choose **Connect Google Drive** and allow it when asked.
4. Check the file name and folder shown, then tick **Save Excel after each successful review**.

Files go to *Your folder / Company / Processed Financials / Company_Calculated_Metrics_2026-12.xlsx*. A corrected month is saved as a new revision. Earlier files stay. The page never shares or deletes anything, and nothing waits to be uploaded later if you say no.

If the page says **Manual download only**, use **Download Excel**, or paste the request it shows into a Claude chat with Google Drive connected.
