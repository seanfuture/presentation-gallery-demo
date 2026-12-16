# Presentation gallery template

A tiny static-site template for presentations and design reviews: thin full-width ruled lines, bracketed corners, mostly black and white, Inter Tight and JetBrains Mono. Use it instead of Cursor canvases, so anyone with the link can open the result without signing in.

- Replaces Cursor canvases: contents card, KPI cards, sortable tables, charts, timelines, diagrams, callouts, checklists, code, media and more (see the reference below).
- Everything on the page comes from **one file**: `content.json`.
- Images, clips and live HTML go in `assets/`.
- `build.py` (Python 3 standard library only, no installs) writes the static site to `site/`.
- A GitHub Actions workflow builds and deploys to GitHub Pages on every push to `main`.
- Every page gets `noindex`, and `robots.txt` blocks crawlers. The URL is still open to anyone who has it.

## Make a new gallery in 3 steps

1. **Use this template**: on GitHub, click **Use this template → Create a new repository**. Make it **public** (see "Why public" below).
2. **Edit content**: change `content.json` and drop your images, clips or HTML pages into `assets/`.
3. **Push** to `main`. The Action builds and deploys. The site lives at `https://<owner>.github.io/<repo>/`.

The first time only, turn on Pages for the new repo with the source set to **GitHub Actions**: Settings → Pages → Source: GitHub Actions, or run the `gh api` command below.

## Why public

On the current GitHub plan, Pages only works on **public** repositories. This template repo is private; every copy that needs a Pages URL must be public. Don't put secrets, customer data you can't share, or anything confidential in a gallery repo. The noindex tags and robots.txt keep it out of search engines, but the repo and the site can be opened by anyone who finds them.

## Preview locally

```bash
python3 build.py
python3 -m http.server 8000 -d site
# open http://localhost:8000
```

## content.json reference

```jsonc
{
  "site": {
    "title": "Browser tab title",
    "brand": "Text in the top-left of the header",
    "description": "Optional",
    "toc": true,                       // add an automatic Contents card after the intro
    "toc_title": "Contents",
    "theme": { "mode": "light", "accent": "#1f4fff" },   // mode: "light" or "dark"; accent: any hex color
    "nav": [ { "label": "Table", "href": "#vendors" } ],  // optional; omitted = built from section ids (max 5)
    "footer": { "left": "…", "right": "…" }
  },
  "sections": [ /* any of the blocks below, in any order, as many as you like */ ]
}
```

Every section accepts: `id` (anchor, used by links and the TOC), `eyebrow` (small mono label), `number` (overrides the auto "/ 01" counter), `title`, `text` (intro line), `nav` (header label, or `false`), `toc` (`false` keeps it out of the Contents card), `toc_label`, and `compact` (`true` = less padding). Text fields allow `**bold**`, backtick code and `[label](url)`; everything else is escaped. Cells and items also accept a `tone` of `success`, `warning`, `danger`, `info` or `accent`.

**All section types:** `intro` · `toc` · `highlights` · `metrics` · `callout` · `table` · `chart` · `matrix` · `cards` · `properties` · `rows` · `timeline` · `diagram` · `steps` · `list` · `proscons` · `code` · `media` · `embed` · `accordion` · `links` · `grid` · `text`

A short example of each (the demo site shows them all, rendered; see `content.json` for full versions):

| type | what it shows | minimal example |
|---|---|---|
| `intro` | big title, lede, up to 4 note columns | `{"type":"intro","title":"Review","text":"Pick **two**.","notes":[{"title":"How","text":"Reply by number"}]}` |
| `toc` | Contents card built from section titles. Easiest: `"toc": true` in `site`. Or place it yourself | `{"type":"toc","title":"Contents","columns":3}` |
| `highlights` | "start here" row, up to 5 picks | `{"type":"highlights","items":[{"ref":"01","title":"Option A","text":"Safest","href":"#item-01"}]}` |
| `metrics` | KPI cards | `{"type":"metrics","items":[{"label":"Margin","value":"28.8%","detail":"Half rack","tone":"success"}]}` |
| `callout` | boxed note | `{"type":"callout","tone":"warning","lead":"Heads up:","text":"Prices rose in June."}` |
| `table` | sortable table. `filter` adds a search box; `filters` adds a dropdown per named column; `emphasis` lists bold row indexes. Cells: text, number, `true`/`false`, or `{text, href, tone, sort}` | `{"type":"table","filter":true,"filters":["Region"],"columns":["Vendor","Region",{"label":"Price","align":"end"}],"rows":[["Acme","EU","$429"]]}` |
| `chart` | SVG/CSS chart, no libraries. `kind`: `bar`, `column`, `line`, `area`, `donut` | `{"type":"chart","kind":"bar","data":[{"label":"A","value":38,"display":"$38"}],"emphasis":0}` and for line/area/column with series: `{"type":"chart","kind":"line","x":["Jan","Feb"],"series":[{"name":"A","values":[1,2]}]}`. Also `prefix`, `suffix`, `decimals`, `center` (donut) |
| `matrix` | items × features grid, `true` = ●, `false` = — | `{"type":"matrix","columns":["Dark mode"],"rows":[{"number":"01","item":"A","values":[true]}]}` |
| `cards` | image cards with tags and links | `{"type":"cards","columns":2,"items":[{"number":"01","name":"A","note":"…","image":"assets/a.png","href":"assets/a.png","tags":["Light"],"links":[{"label":"Clip","href":"assets/a.mp4"}]}]}` |
| `properties` | label/value list (value can be a status pill with `tone`) | `{"type":"properties","columns":2,"items":[{"label":"Owner","value":"Design"},{"label":"Status","value":"Ready","tone":"success"}]}` |
| `rows` | list rows with a status pill | `{"type":"rows","items":[{"title":"Legal copy","meta":"Dec 19","status":{"label":"Blocked","tone":"danger"}}]}` |
| `timeline` | Gantt bars; no `end` = milestone; `today` draws a marker | `{"type":"timeline","today":"2026-12-16","items":[{"label":"Build","start":"2026-12-22","end":"2027-01-23"}]}` |
| `diagram` | flow diagram from `nodes` and `edges`; `direction` horizontal/vertical; node `kind`: default, terminal, decision, person, accent | `{"type":"diagram","nodes":[{"id":"a","label":"Edit"},{"id":"b","label":"Push"}],"edges":[{"from":"a","to":"b","label":"git"}]}` (omit `edges` to chain nodes in order) |
| `steps` | numbered steps | `{"type":"steps","items":[{"title":"Edit","detail":"Change content.json"}]}` |
| `list` | `style`: `bullet`, `number`, `check` (clickable boxes) | `{"type":"list","style":"check","items":[{"text":"Review","done":true},"Ship"]}` |
| `proscons` | two columns | `{"type":"proscons","pros":["Fast"],"cons":["New tooling"]}` |
| `code` | code block with Copy button | `{"type":"code","filename":"run.sh","code":"python3 build.py"}` |
| `media` | image, video or gallery (`items`, `columns`, `ratio`) | `{"type":"media","columns":2,"items":[{"src":"assets/a.png","caption":"A"},{"src":"assets/clip.mp4"}]}` |
| `embed` | live HTML in an iframe | `{"type":"embed","src":"assets/demo.html","height":500}` |
| `accordion` | FAQ, click to open | `{"type":"accordion","items":[{"q":"Why?","a":"Because.","open":true}]}` |
| `links` | link cards, or `"style":"list"` for numbered sources | `{"type":"links","items":[{"title":"Brief","site":"Notion","date":"Dec 4","href":"https://…"}]}` |
| `grid` | puts other sections side by side (`columns` 1–4) | `{"type":"grid","columns":2,"sections":[{"type":"chart","kind":"bar","data":[…]},{"type":"properties","items":[…]}]}` |
| `text` | prose, bullets, optional raw `html` | `{"type":"text","paragraphs":["…"],"bullets":["…"]}` |

Card ids default to `item-<number>`, so `"href": "#item-03"` jumps to card 03.

Keep each file under 95 MB (GitHub rejects files over 100 MB); `build.py` warns you. Prefer WebP/PNG screenshots and short MP4 clips.

### Moving from a Cursor canvas

| Canvas component | Section type here |
|---|---|
| `TableOfContents` | `site.toc: true` or `toc` |
| `Page` title/summary, `Text` | `intro`, `text` |
| `Metrics` | `metrics` |
| `Callout` | `callout` |
| `Table` (with `Select` filters) | `table` with `filter` / `filters` |
| `Bars` | `chart` kind `bar` (also column, line, area, donut) |
| `Properties`, `Rows`, `Status` | `properties`, `rows`, pills via `tone` |
| `Steps`, `NumberedList`, `BulletList`, `Checklist` | `steps`, `list` |
| `Diagram`, mermaid text | `diagram` |
| `CodeBlock` | `code` |
| `ProsCons` | `proscons` |
| `LinkCards` / sources | `links` |
| `Image`, `Video` | `media` |
| `Grid` | `grid` |

Not supported: live calculators (`Toggle`, `Segmented` driving formulas). Make the numbers static, or put a small HTML page in `assets/` and use `embed`.

## For Grok Bots: end-to-end with gh

Signed in with `gh` as the owning account. Replace `OWNER`/`REPO`.

```bash
# 1. Create a public repo from the template and clone it
gh repo create OWNER/REPO --public --template seanfuture/presentation-gallery-template --clone
cd REPO

# 2. Turn on Pages with GitHub Actions as the source (once per repo)
gh api -X POST repos/OWNER/REPO/pages -f build_type=workflow

# 3. Replace the example: write content.json, copy your files into assets/
rm -rf assets/example
cp -r /path/to/your/screens assets/
#   ...edit content.json...
python3 build.py            # checks the content and builds site/ locally

# 4. Commit and push (use the account's noreply email if email privacy is on)
git add -A
git -c user.name="NAME" -c user.email="ID+LOGIN@users.noreply.github.com" commit -m "Gallery content"
git push origin main

# 5. If the first Actions run started before Pages was on, run it again, then wait
gh workflow run pages.yml
gh run watch "$(gh run list --workflow pages.yml --limit 1 --json databaseId --jq '.[0].databaseId')" --exit-status

# 6. Check it is live
curl -s -o /dev/null -w "%{http_code}
" https://OWNER.github.io/REPO/
```

Bots: never use Cursor canvases for these reviews. Share the `github.io` link instead. It opens for anyone without signing in.

## Live example

https://seanfuture.github.io/presentation-gallery-demo/ is built from an unmodified copy of this template.
