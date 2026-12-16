# frontend-slides — 세부 기준

[SKILL.md](../SKILL.md)에서 분리한 원문이다(내용 무수정).

### 6A: Deploy to a Live URL (Vercel)

This deploys the presentation to Vercel — a free hosting platform. The link works on any device and stays live until the user takes it down. (In the Claude app, a published artifact already provides a shareable link; prefer that.)

**If the user has never deployed before, guide them step by step:**

1. **Check if Vercel CLI is installed** — Run `npx vercel --version`. If not found, install Node.js first (`brew install node` on macOS, or download from https://nodejs.org).

2. **Check if user is logged in** — Run `npx vercel whoami`.
   - If NOT logged in, explain: _"Vercel is a free hosting service. You need an account to deploy. Let me walk you through it:"_
     - Step 1: Ask user to go to https://vercel.com/signup in their browser
     - Step 2: They can sign up with GitHub, Google, email — whatever is easiest
     - Step 3: Once signed up, run `vercel login` and follow the prompts (it opens a browser window to authorize)
     - Step 4: Confirm login with `vercel whoami`
   - Wait for the user to confirm they're logged in before proceeding.

3. **Deploy** — Run the deploy script:

   ```bash
   bash scripts/deploy.sh <path-to-presentation>
   ```

   The script accepts either a folder (with index.html) or a single HTML file.

4. **Share the URL** — Tell the user:
   - The live URL (from the script output)
   - That it works on any device — they can text it, Slack it, email it
   - To take it down later: visit https://vercel.com/dashboard and delete the project
   - The Vercel free tier is generous — they won't be charged

**⚠ Deployment gotchas:**

- **Local images/videos must travel with the HTML.** The deploy script auto-detects files referenced via `src="..."` in the HTML and bundles them. But if the presentation references files via CSS `background-image` or unusual paths, those may be missed. **Before deploying, verify:** open the deployed URL and check that all images load. If any are broken, put the HTML and all its assets into a single folder and deploy the folder instead.
- **Prefer folder deployments when the presentation has many assets.** Deploy the folder directly: `bash scripts/deploy.sh ./my-deck/`.
- **Filenames with spaces work but can cause issues.** Vercel URLs encode spaces as `%20`. If images break, rename files to use hyphens.
- **Redeploying updates the same URL.**

### 6B: Export to PDF

This captures each slide as a screenshot and combines them into a PDF. Animations and interactivity are not preserved — mention this to the user.

1. **Run the export script:**

   ```bash
   bash scripts/export-pdf.sh <path-to-html> [output.pdf]
   ```

   If no output path is given, the PDF is saved next to the HTML file.

2. **Behind the scenes:** a headless browser opens the presentation at 1920×1080, screenshots each slide, and combines them into a single PDF. The script needs Playwright — it installs automatically if missing.

3. **If Playwright installation fails:** run `npx playwright install chromium`; if that fails, it may be a network/firewall issue.

4. **Deliver the PDF** — Tell the user the file location and size; animations are replaced by their final visual state.

**⚠ PDF export gotchas:**

- **First run is slow** (~150MB Chromium download, 30-60 seconds).
- **Slides must use `class="slide"`.** Otherwise the script reports "0 slides found".
- **Local images must be loadable via HTTP** — use relative paths, not absolute filesystem paths.
- **Large presentations produce large PDFs** (an 18-slide deck ≈ 20MB). If over 10MB, offer compression and re-run with `--compact` (renders at 1280×720, 50-70% smaller).
