#!/usr/bin/env python3
"""Build a static presentation gallery from content.json + assets/.

Usage: python3 build.py [content.json] [output_dir]     (defaults: content.json, site/)
No dependencies beyond the Python 3 standard library.
"""
import html, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "content.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "site")
HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
BT = chr(96)


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def inline(s):
    """Escape text, then allow **bold**, backtick code, and [label](url)."""
    t = e(s)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(BT + r"(.+?)" + BT, r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), t)
    return t


def ext(href):
    return ' target="_blank" rel="noopener"' if re.match(r"^https?://", href or "") else ""


def eyebrow(sec, idx):
    return '<div class="eb"><b>/ %s</b> %s</div>' % (e(sec.get("number", "%02d" % idx)), e(sec.get("eyebrow", "")))


def head(sec, idx):
    out = eyebrow(sec, idx)
    if sec.get("title"):
        out += "<h2>%s</h2>" % inline(sec["title"])
    if sec.get("text") and sec["type"] != "text":
        out += '<p class="sub">%s</p>' % inline(sec["text"])
    return out


def r_intro(s, i):
    notes = s.get("notes", [])
    body = eyebrow(s, i) + '<div class="lede"><h1>%s</h1><p>%s</p></div>' % (inline(s.get("title", "")), inline(s.get("text", "")))
    if notes:
        n = "".join("<div><b>%s</b>%s</div>" % (e(x.get("title")), inline(x.get("text"))) for x in notes)
        body += '<div class="notes" style="--n:%d">%s</div>' % (min(len(notes), 4), n)
    return body


def r_highlights(s, i):
    items = s.get("items", [])
    out = []
    for it in items:
        tag, href = ("a", ' href="%s"' % e(it["href"])) if it.get("href") else ("div", "")
        out.append('<%s class="pick"%s><span>%s</span><b>%s</b><p>%s</p></%s>' % (tag, href, e(it.get("ref", "")), e(it.get("title")), inline(it.get("text", "")), tag))
    return head(s, i) + '<div class="picks" style="--n:%d">%s</div>' % (max(1, min(len(items), 5)), "".join(out))


def r_cards(s, i):
    cols = max(1, min(4, int(s.get("columns", 2))))
    out = []
    for k, it in enumerate(s.get("items", [])):
        pos = k % cols
        cls = "card" + (" first" if pos == 0 else "") + (" last" if pos == cols - 1 else "")
        cid = it.get("id") or "item-%s" % it.get("number", k + 1)
        href = it.get("href", "")
        shot = ""
        if it.get("image"):
            pic = '<img src="%s" alt="%s" loading="lazy">' % (e(it["image"]), e(it.get("alt") or it.get("name", "")))
            shot = '<a class="shot brk" href="%s"%s>%s</a>' % (e(href), ext(href), pic) if href else '<div class="shot brk">%s</div>' % pic
        sw = '<i class="sw" style="background:%s" title="%s"></i>' % (it["accent"], e(it["accent"])) if HEX.match(it.get("accent", "")) else ""
        name = '<a href="%s"%s>%s</a>' % (e(href), ext(href), e(it.get("name"))) if href else e(it.get("name"))
        tags = "".join("<li>%s</li>" % e(t) for t in it.get("tags", []))
        links = ['<a class="go" href="%s"%s>%s →</a>' % (e(href), ext(href), e(it.get("cta", s.get("cta", "Open"))))] if href else []
        links += ['<a href="%s"%s>%s</a>' % (e(l.get("href")), ext(l.get("href")), e(l.get("label"))) for l in it.get("links", [])]
        out.append('<article class="%s" id="%s">%s<div class="hd"><span class="num">%s</span><h3>%s</h3>%s</div>%s%s%s</article>' % (
            cls, e(cid), shot, e(it.get("number", "")), name, sw,
            '<p class="note">%s</p>' % inline(it["note"]) if it.get("note") else "",
            '<ul class="tags">%s</ul>' % tags if tags else "",
            '<div class="links">%s</div>' % "".join(links) if links else ""))
    return head(s, i) + '<div class="grid" style="--cols:%d;--ratio:%s">%s</div>' % (cols, e(s.get("ratio", "16/10")), "".join(out))


def cell(v):
    if v is True:
        return '<td class="y">●</td>'
    if v is False or v is None or v == "":
        return '<td class="no">—</td>'
    return "<td>%s</td>" % inline(v)


def r_matrix(s, i):
    cols = s.get("columns", [])
    rows = []
    for r in s.get("rows", []):
        label = e(r.get("item", ""))
        if r.get("href"):
            label = '<a href="%s">%s</a>' % (e(r["href"]), label)
        num = "<span>%s</span>" % e(r["number"]) if r.get("number") else ""
        rows.append('<tr><td class="nm">%s%s</td>%s</tr>' % (num, label, "".join(cell(v) for v in r.get("values", []))))
    th = "<th>%s</th>" % e(s.get("item_label", "Item")) + "".join("<th>%s</th>" % e(c) for c in cols)
    return head(s, i) + '<div class="tw"><table style="min-width:%dpx"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (max(600, 130 * (len(cols) + 1)), th, "".join(rows))


def r_text(s, i):
    paras = s.get("paragraphs") or ([s["text"]] if s.get("text") else [])
    body = "".join("<p>%s</p>" % inline(p) for p in paras)
    if s.get("bullets"):
        body += "<ul>%s</ul>" % "".join("<li>%s</li>" % inline(b) for b in s["bullets"])
    if s.get("html"):
        body += s["html"]  # raw HTML you trust
    return head(s, i) + '<div class="prose">%s</div>' % body


def r_embed(s, i):
    src = s.get("src", "")
    cap = '<div class="cap"><span>%s</span><a href="%s"%s>Open full screen →</a></div>' % (e(s.get("caption", "")), e(src), ext(src))
    return head(s, i) + '<div class="embed brk on"><iframe src="%s" style="height:%dpx" loading="lazy" title="%s"></iframe>%s</div>' % (e(src), int(s.get("height", 600)), e(s.get("title", "Embedded page")), cap)


RENDER = {"intro": r_intro, "highlights": r_highlights, "cards": r_cards, "matrix": r_matrix, "text": r_text, "embed": r_embed}
ROBOTS = '<meta name="robots" content="noindex, nofollow">'


def main():
    with open(CONTENT, encoding="utf-8") as f:
        c = json.load(f)
    site, sections = c.get("site", {}), c.get("sections", [])
    theme = site.get("theme", {})
    mode = "dark" if theme.get("mode") == "dark" else "light"
    acc = theme.get("accent", "#1f4fff")
    if not HEX.match(acc):
        sys.exit("site.theme.accent must be a hex color like #1f4fff")
    parts, ids = [], []
    for idx, s in enumerate(sections):
        t = s.get("type")
        if t not in RENDER:
            sys.exit("Section %d: unknown type %r (use one of: %s)" % (idx, t, ", ".join(RENDER)))
        sid = s.get("id") or "%s-%d" % (t, idx)
        ids.append(sid)
        parts.append('<section id="%s"><div class="wrap"><i class="cx"></i>%s</div></section>' % (e(sid), RENDER[t](s, idx)))
    nav = site.get("nav")
    if nav is None:
        nav = [{"label": s.get("nav") or s.get("eyebrow") or s["type"].title(), "href": "#" + ids[k]}
               for k, s in enumerate(sections) if s["type"] != "intro" and s.get("nav", True) is not False][:5]
    foot = site.get("footer", {})
    page = """<!doctype html>
<html lang="%s" data-mode="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
%s<meta name="googlebot" content="noindex, nofollow">
<title>%s</title><meta name="description" content="%s">
<link rel="stylesheet" href="theme/style.css"><style>:root{--acc:%s}</style></head><body>
<header class="top"><div class="wrap"><span class="lg">%s</span><nav>%s</nav></div></header>
%s
<footer><div class="wrap"><span>%s</span><span>%s</span></div></footer>
</body></html>
""" % (e(site.get("lang", "en")), mode, ROBOTS, e(site.get("title", "Presentation")), e(site.get("description", "")), acc,
       e(site.get("brand") or site.get("title", "")), "".join('<a href="%s">%s</a>' % (e(n["href"]), e(n["label"])) for n in nav),
       "\n".join(parts), inline(foot.get("left", "Draft for discussion. Not indexed by search engines.")), inline(foot.get("right", "")))

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "theme"), os.path.join(OUT, "theme"))
    if os.path.isdir(os.path.join(ROOT, "assets")):
        shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    # Add noindex to any HTML you dropped into assets/ (for example a live page you embed).
    for root, _, files in os.walk(os.path.join(OUT, "assets")):
        for fn in files:
            if fn.lower().endswith((".html", ".htm")):
                p = os.path.join(root, fn)
                s = open(p, encoding="utf-8", errors="ignore").read()
                if 'name="robots"' not in s:
                    s2 = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + ROBOTS, s, count=1, flags=re.I)
                    open(p, "w", encoding="utf-8").write(s2 if s2 != s else ROBOTS + s)
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write("User-agent: *\nDisallow: /\n")
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    big = [os.path.join(r, f) for r, _, fs in os.walk(OUT) for f in fs if os.path.getsize(os.path.join(r, f)) > 95 * 1024 * 1024]
    if big:
        print("WARNING: these files are over 95 MB and GitHub will reject them:", big)
    print("Built %d sections into %s" % (len(sections), OUT))


if __name__ == "__main__":
    main()
