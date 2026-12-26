# Start here

1. **Download the installer:** [Portfolio-Pulse-Claude-Skill.zip](downloads/Portfolio-Pulse-Claude-Skill.zip). On GitHub, choose **View raw** or the **Download raw file** arrow. Keep it zipped.
2. **Open Plugins** in Claude's sidebar, or go to [claude.ai/plugins](https://claude.ai/plugins).
3. **Upload it.** Choose **Add**, then **Upload plugin**, and select the ZIP.
4. **Check it is on** under **Your plugins**.
5. **Start a new chat and paste this:**

```text
I’ve installed Portfolio Pulse. Create my private dashboard from the bundled template. Let me choose Explore Demo or Live Portfolio. In Demo, show me how to review a NeuroLens insight, add a comment, record an action and download a PDF. In Live Portfolio, help me add my first company and upload its MIS. Offer Google Drive saving as an optional step.
```

**Which ZIP?** Only `Portfolio-Pulse-Claude-Skill.zip` installs. GitHub's **Code > Download ZIP** gives you the whole repository, which is not an installer.

**No Plugins in your sidebar?** Your account has the older layout. Use **Customize > Skills > + > + Create skill > Upload a skill**.

**Option missing or upload refused?** Code execution must be on: **Settings > Capabilities > Code execution and file creation** (newer layout: **Create and edit files**). On Team and Enterprise plans an owner controls this in **Organization settings > Plugins & skills**, and whether people may upload their own Skills.

## Then

- **Explore Demo:** open a concern, choose **Add Comment**, then **Record Action Taken**. In **Reports**, choose **PDF** for December.
- **Live Portfolio:** use the switch at the top of any page. Choose **+ Add Company**, then **+ Upload MIS**.
- **Check any figure:** choose it to see its formula, inputs and source cell. **Formula & Audit Centre** lists every formula. You can change one, or choose **+ Add New Formula** to create your own, without code.
- **Guide** in the sidebar explains everything else.

The dashboard is private to you unless you share it. No other account is needed. Google Drive is optional.

More: [README](README.md), [setup choices](docs/setup.md), [troubleshooting](docs/troubleshooting.md).

## For the person publishing this repository

Extract the GitHub package and upload what is inside it, so `README.md` is at the top level of the repository. Leave the installer in `downloads/` zipped: readers install that file as it is.
