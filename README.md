# Presentation gallery template

A tiny static-site template for presentations and design reviews: thin full-width ruled lines, bracketed corners, mostly black and white, Inter Tight and JetBrains Mono. Use it instead of Cursor canvases, so anyone with the link can open the result without signing in.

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
    "theme": { "mode": "light", "accent": "#1f4fff" },   // mode: "light" or "dark"; accent: any hex color
    "nav": [ { "label": "Comparison", "href": "#compare" } ], // optional; omitted = built from section ids
    "footer": { "left": "…", "right": "…" }
  },
  "sections": [ /* any of the blocks below, in any order, as many as you like */ ]
}
```

Every section accepts `id` (anchor), `eyebrow` (small mono label), `number` (overrides the auto "/ 01" counter), `title`, `text`, and `nav` (header label, or `false` to hide it from the header). Text fields allow `**bold**`, backtick code and `[label](url)`; everything else is escaped.

| type | what it shows | fields |
|---|---|---|
| `intro` | big title, lede and up to 4 note columns | `title`, `text`, `notes: [{title, text}]` |
| `highlights` | "start here" row of up to 5 picks | `items: [{ref, title, text, href}]` |
| `cards` | grid of image cards | `columns` (1–4), `ratio` ("16/10"), `cta`, `items: [{number, name, note, image, href, accent, tags: [], links: [{label, href}], cta, id}]` |
| `matrix` | items × features comparison table | `item_label`, `columns: []`, `rows: [{number, item, href, values: []}]` (`true` = ●, `false`/empty = —) |
| `text` | notes or prose | `paragraphs: []`, `bullets: []`, `html` (raw HTML you trust) |
| `embed` | live HTML in an iframe | `src` (a file in `assets/` or a URL that allows embedding), `height`, `caption` |

Card ids default to `item-<number>`, so `"href": "#item-03"` jumps to card 03.

Keep each file under 95 MB (GitHub rejects files over 100 MB); `build.py` warns you. Prefer WebP/PNG screenshots and short MP4 clips.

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
