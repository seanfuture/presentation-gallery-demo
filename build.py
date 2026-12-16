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


ALL = []  # (index, section, id) for every top-level section, used by the TOC


def eyebrow(sec, idx):
    if sec.get("_nested"):
        return '<div class="eb">%s</div>' % e(sec["eyebrow"]) if sec.get("eyebrow") else ""
    return '<div class="eb"><b>/ %s</b> %s</div>' % (e(sec.get("number", "%02d" % idx)), e(sec.get("eyebrow", "")))


def head(sec, idx):
    out = eyebrow(sec, idx)
    if sec.get("title"):
        tag = "h3" if sec.get("_nested") else "h2"
        out += "<%s>%s</%s>" % (tag, inline(sec["title"]), tag)
    if sec.get("text") and sec["type"] not in OWN_TEXT:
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



# ---------------------------------------------------------------------------
# Content blocks added for canvas-style documents (TOC, KPIs, tables, charts, ...)
# ---------------------------------------------------------------------------
import datetime, math

TONES = ("success", "warning", "danger", "info", "accent")
OWN_TEXT = ("text", "callout")


def tone_of(t, default=""):
    return t if t in TONES else default


def num(v, prefix="", suffix="", dec=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if dec is None:
        dec = 0 if float(v).is_integer() else 2
    return "%s%s%s" % (prefix, format(v, ",.%df" % dec), suffix)


def pill(text, tone):
    return '<span class="pill t-%s">%s</span>' % (tone_of(tone, "info"), e(text))


def nice(mx, n=4):
    if mx <= 0:
        return 1, 1
    raw = mx / float(n)
    mag = 10 ** math.floor(math.log10(raw))
    step = mag * 10
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    return step, math.ceil(mx / step) * step


def r_toc(s, i):
    """Compact contents card, modeled on the grok/canvas TableOfContents component (items of label + id)."""
    items = []
    for idx, sec, sid in ALL:
        if sec.get("type") in ("toc", "intro") or sec.get("toc") is False or not (sec.get("title") or sec.get("eyebrow")):
            continue
        label = sec.get("toc_label") or sec.get("title") or sec.get("eyebrow")
        items.append('<li><a href="#%s"><span>%s</span>%s</a></li>' % (e(sid), e(sec.get("number", "%02d" % idx)), inline(label)))
    cols = max(1, min(int(s.get("columns", 2 if len(items) > 8 else 1)), 3))
    return '<nav class="toc" aria-label="%s" style="--cols:%d"><div class="toc-h">%s</div><ol>%s</ol></nav>' % (
        e(s.get("title", "Contents")), cols, e(s.get("title", "Contents")), "".join(items))


def r_metrics(s, i):
    items = s.get("items", [])
    out = []
    for m in items:
        t = tone_of(m.get("tone"))
        out.append('<div class="kpi%s"><span>%s</span><b>%s</b><p>%s</p></div>' % (
            " t-" + t if t else "", e(m.get("label")), e(m.get("value")), inline(m.get("detail", ""))))
    return head(s, i) + '<div class="kpis" style="--n:%d">%s</div>' % (max(1, min(len(items), 4)), "".join(out))


def r_callout(s, i):
    t = tone_of(s.get("tone"), "info")
    lead = '<b>%s</b> ' % inline(s["lead"]) if s.get("lead") else ""
    title = "<h2>%s</h2>" % inline(s["title"]) if s.get("title") else ""
    return eyebrow(s, i) + title + '<div class="callout t-%s">%s%s</div>' % (t, lead, inline(s.get("text", "")))


def cell_html(v):
    if isinstance(v, dict):
        txt = v.get("text", "")
        body = '<a href="%s"%s>%s</a>' % (e(v["href"]), ext(v["href"]), inline(txt)) if v.get("href") else inline(txt)
        if v.get("tone"):
            body = pill(txt, v["tone"])
        sort = ' data-v="%s"' % e(v["sort"]) if "sort" in v else ""
        return "<td%s>%s</td>" % (sort, body), 1
    if v is True:
        return '<td class="y">●</td>', 0
    if v is False or v is None or v == "":
        return '<td class="no">—</td>', 0
    return "<td>%s</td>" % inline(v), 0


def r_table(s, i):
    cols = [c if isinstance(c, dict) else {"label": c} for c in s.get("columns", [])]
    aligns = s.get("align", [])
    sortable = s.get("sortable", True)
    for k, c in enumerate(cols):
        c.setdefault("align", aligns[k] if k < len(aligns) else "start")
    emph = set(s.get("emphasis", []))
    rows = s.get("rows", [])
    th = "".join('<th class="a-%s"%s>%s</th>' % (c["align"], ' data-s="1" tabindex="0"' if sortable and c.get("sort", True) else "", e(c["label"])) for c in cols)
    body = []
    for r_i, r in enumerate(rows):
        tds = []
        for k, v in enumerate(r):
            h, _ = cell_html(v)
            al = cols[k]["align"] if k < len(cols) else "start"
            tds.append(h.replace("<td", '<td class="a-%s"' % al, 1) if 'class="' not in h[:12] else h.replace('class="', 'class="a-%s ' % al, 1))
        body.append("<tr%s>%s</tr>" % (' class="em"' if r_i in emph else "", "".join(tds)))
    tools = ""
    if s.get("filter", False) or s.get("filters"):
        tools += '<input class="dt-q" type="search" placeholder="Filter rows" aria-label="Filter rows">' if s.get("filter", False) else ""
        for name in s.get("filters", []):
            ci = [c["label"] for c in cols].index(name)
            vals = []
            for r in rows:
                v = r[ci] if ci < len(r) else ""
                v = v.get("text", "") if isinstance(v, dict) else v
                if str(v) and str(v) not in vals:
                    vals.append(str(v))
            opts = '<option value="">All %s</option>' % e(name) + "".join('<option>%s</option>' % e(v) for v in vals)
            tools += '<select class="dt-f" data-col="%d" aria-label="%s">%s</select>' % (ci, e(name), opts)
        tools += '<span class="dt-n"></span>'
    cap = '<div class="tcap">%s</div>' % inline(s["caption"]) if s.get("caption") else ""
    toolbar = '<div class="dt-tools">%s</div>' % tools if tools else ""
    return head(s, i) + '<div class="dt" data-dt>%s<div class="tw"><table style="min-width:%dpx"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>%s</div>' % (
        toolbar, max(480, 110 * len(cols)), th, "".join(body), cap)


def fmt_of(s):
    return dict(prefix=s.get("prefix", ""), suffix=s.get("suffix", ""), dec=s.get("decimals"))


def svg_axes(W, H, L, R, T, B, lo, hi, step, fm):
    out = []
    y = lo
    while y <= hi + 1e-9:
        py = T + (H - T - B) * (1 - (y - lo) / float(hi - lo))
        out.append('<line class="gl" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/><text class="ax" x="%d" y="%.1f" text-anchor="end">%s</text>' % (L, W - R, py, py, L - 8, py + 4, e(num(y, **fm))))
        y += step
    return "".join(out)


def r_chart(s, i):
    kind = s.get("kind", "bar")
    fm = fmt_of(s)
    data = s.get("data", [])
    emph = s.get("emphasis")
    cap = '<div class="tcap">%s</div>' % inline(s["caption"]) if s.get("caption") else ""
    if kind == "bar":
        mx = max([abs(d["value"]) for d in data] + [1e-9])
        rows = []
        for k, d in enumerate(data):
            cls = "bar" + (" on" if emph is None or emph == k else "") + (" neg" if d["value"] < 0 else "") + (" t-" + d["tone"] if d.get("tone") in TONES else "")
            rows.append('<div class="%s"><span class="bl">%s</span><span class="bt"><i style="width:%.2f%%"></i></span><span class="bv">%s</span></div>' % (
                cls, e(d["label"]), abs(d["value"]) / mx * 100, e(d.get("display") or num(d["value"], **fm))))
        return head(s, i) + '<div class="bars">%s</div>%s' % ("".join(rows), cap)
    if kind == "donut":
        tot = float(sum(d["value"] for d in data)) or 1.0
        R_, C = 70, 2 * math.pi * 70
        off, segs, leg = 0.0, [], []
        for k, d in enumerate(data):
            ln = d["value"] / tot * C
            segs.append('<circle class="seg c%d" r="70" cx="100" cy="100" stroke-dasharray="%.2f %.2f" stroke-dashoffset="%.2f"/>' % (k % 6 + 1, max(ln - 1.5, 0.1), C - max(ln - 1.5, 0.1), -off))
            off += ln
            leg.append('<li><i class="c%d"></i><span>%s</span><b>%s</b><em>%.0f%%</em></li>' % (k % 6 + 1, e(d["label"]), e(d.get("display") or num(d["value"], **fm)), d["value"] / tot * 100))
        mid = '<text class="mid" x="100" y="106" text-anchor="middle">%s</text>' % e(s.get("center", num(tot, **fm)))
        svg = '<svg viewBox="0 0 200 200" role="img" aria-label="%s"><g transform="rotate(-90 100 100)">%s</g>%s</svg>' % (e(s.get("title", "Donut chart")), "".join(segs), mid)
        return head(s, i) + '<div class="donut">%s<ul class="legend">%s</ul></div>%s' % (svg, "".join(leg), cap)
    # column / line / area share axes
    if data and not s.get("series"):
        xs = [d["label"] for d in data]
        series = [{"name": "", "values": [d["value"] for d in data]}]
    else:
        xs, series = s.get("x", []), s.get("series", [])
    allv = [v for se in series for v in se["values"]]
    lo = min(0, min(allv)) if allv else 0
    step, hi = nice(max(allv + [0]) - 0 if lo == 0 else max(allv) - lo)
    if lo < 0:
        lo = -math.ceil(-lo / step) * step
        hi = lo + math.ceil((max(allv) - lo) / step) * step
    W, H, L, Rr, T, B = 720, 320, 60, 16, 16, 40
    pw, ph = W - L - Rr, H - T - B
    py = lambda v: T + ph * (1 - (v - lo) / float(hi - lo))
    out = [svg_axes(W, H, L, Rr, T, B, lo, hi, step, fm)]
    n = max(len(xs), 1)
    skip = max(1, int(math.ceil(n / 12.0)))
    if kind == "column":
        gw = pw / float(n)
        ns = len(series)
        bw = gw * 0.62 / ns
        for k, x in enumerate(xs):
            gx = L + gw * k + gw * 0.19
            for j, se in enumerate(series):
                v = se["values"][k]
                on = (emph is None or emph == k) if ns == 1 else True
                cls = "c%d" % (j % 6 + 1) if ns > 1 else ("c1" if on else "off")
                y0, y1 = py(max(v, 0)), py(min(v, 0))
                out.append('<rect class="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f"><title>%s: %s</title></rect>' % (cls, gx + j * bw, y0, bw - 2, max(y1 - y0, 1), e(x), e(num(v, **fm))))
            if k % skip == 0:
                out.append('<text class="ax" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (L + gw * k + gw / 2, H - B + 20, e(x)))
    else:
        gx = lambda k: L + (pw * k / float(max(n - 1, 1)) if n > 1 else pw / 2)
        for j, se in enumerate(series):
            pts = ["%.1f,%.1f" % (gx(k), py(v)) for k, v in enumerate(se["values"])]
            if kind == "area":
                out.append('<polygon class="ar c%d" points="%s %.1f,%.1f %.1f,%.1f"/>' % (j % 6 + 1, " ".join(pts), gx(len(pts) - 1), py(max(lo, 0)), gx(0), py(max(lo, 0))))
            out.append('<polyline class="ln c%d" points="%s"/>' % (j % 6 + 1, " ".join(pts)))
            for k, v in enumerate(se["values"]):
                out.append('<circle class="dot c%d" cx="%.1f" cy="%.1f" r="3.5"><title>%s: %s</title></circle>' % (j % 6 + 1, gx(k), py(v), e(xs[k]), e(num(v, **fm))))
        for k, x in enumerate(xs):
            if k % skip == 0:
                out.append('<text class="ax" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (gx(k), H - B + 20, e(x)))
    legend = ""
    if len(series) > 1:
        legend = '<ul class="legend inline">%s</ul>' % "".join('<li><i class="c%d"></i><span>%s</span></li>' % (j % 6 + 1, e(se.get("name", ""))) for j, se in enumerate(series))
    svg = '<svg class="chart" viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>' % (W, H, e(s.get("title", "Chart")), "".join(out))
    return head(s, i) + '<div class="chartw">%s</div>%s%s' % (svg, legend, cap)


def r_properties(s, i):
    items = s.get("items", [])
    out = []
    for it in items:
        v = pill(it.get("value"), it["tone"]) if it.get("tone") else inline(it.get("value", ""))
        out.append("<div><dt>%s</dt><dd>%s</dd></div>" % (e(it.get("label")), v))
    return head(s, i) + '<dl class="props" style="--cols:%d">%s</dl>' % (max(1, min(int(s.get("columns", 2)), 3)), "".join(out))


def r_rows(s, i):
    out = []
    for it in s.get("items", []):
        st = it.get("status") or {}
        title = '<a href="%s"%s>%s</a>' % (e(it["href"]), ext(it["href"]), e(it.get("title"))) if it.get("href") else e(it.get("title"))
        out.append('<li><div><b>%s</b>%s</div><span class="meta">%s</span>%s</li>' % (
            title, '<p>%s</p>' % inline(it["detail"]) if it.get("detail") else "", e(it.get("meta", "")),
            pill(st.get("label"), st.get("tone")) if st else ""))
    return head(s, i) + '<ul class="rowlist">%s</ul>' % "".join(out)


def r_steps(s, i):
    out = []
    for k, it in enumerate(s.get("items", [])):
        it = {"title": it} if isinstance(it, str) else it
        out.append('<li><span>%02d</span><div><b>%s</b>%s</div></li>' % (k + 1, inline(it.get("title")), "<p>%s</p>" % inline(it["detail"]) if it.get("detail") else ""))
    return head(s, i) + '<ol class="steps">%s</ol>' % "".join(out)


def r_list(s, i):
    style = s.get("style", "bullet")
    out = []
    for it in s.get("items", []):
        it = {"text": it} if isinstance(it, str) else it
        if style == "check":
            out.append('<li><label><input type="checkbox"%s> <span>%s</span></label></li>' % (" checked" if it.get("done") else "", inline(it.get("text"))))
        else:
            out.append("<li>%s</li>" % inline(it.get("text")))
    tag = "ol" if style == "number" else "ul"
    return head(s, i) + '<%s class="list %s">%s</%s>' % (tag, style, "".join(out), tag)


def r_code(s, i):
    lang = s.get("language", "")
    return head(s, i) + '<figure class="code"><figcaption><span>%s</span><button type="button" class="copy">Copy</button></figcaption><pre><code>%s</code></pre></figure>%s' % (
        e(s.get("filename") or lang or "code"), e(s.get("code", "").strip("\n")), '<div class="tcap">%s</div>' % inline(s["caption"]) if s.get("caption") else "")


def r_diagram(s, i):
    nodes = s.get("nodes", [])
    ids = [n["id"] for n in nodes]
    edges = s.get("edges") or [{"from": a, "to": b} for a, b in zip(ids, ids[1:])]
    horiz = s.get("direction", "horizontal") != "vertical"
    layer = dict((x, 0) for x in ids)
    for _ in range(len(ids)):
        ch = False
        for ed in edges:
            a, b = ed["from"], ed["to"]
            if a in layer and b in layer and layer[b] < layer[a] + 1 and layer[a] < len(ids) - 1:
                layer[b] = layer[a] + 1
                ch = True
        if not ch:
            break
    groups = {}
    for n in nodes:
        groups.setdefault(layer[n["id"]], []).append(n["id"])
    NW, NH, GX, GY, P = 190, 78, 70, 26, 14
    maxc = max([len(v) for v in groups.values()] + [1])
    pos = {}
    for ly, members_ in groups.items():
        c = len(members_)
        for k, nid in enumerate(members_):
            if horiz:
                pos[nid] = (P + ly * (NW + GX), P + (maxc - c) * (NH + GY) / 2.0 + k * (NH + GY))
            else:
                pos[nid] = (P + (maxc - c) * (NW + GY) / 2.0 + k * (NW + GY), P + ly * (NH + 46))
    nl = max(groups) + 1 if groups else 1
    W = P * 2 + (nl * NW + (nl - 1) * GX if horiz else maxc * NW + (maxc - 1) * GY)
    H = P * 2 + (maxc * NH + (maxc - 1) * GY if horiz else nl * NH + (nl - 1) * 46)
    mid = "ah%d" % i
    out = ['<defs><marker id="%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="arrow"/></marker></defs>' % mid]
    for ed in edges:
        if ed["from"] not in pos or ed["to"] not in pos:
            continue
        (x1, y1), (x2, y2) = pos[ed["from"]], pos[ed["to"]]
        if horiz:
            ax, ay, bx, by = x1 + NW, y1 + NH / 2.0, x2, y2 + NH / 2.0
            d = "M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (ax, ay, ax + GX / 2.0, ay, bx - GX / 2.0, by, bx, by)
        else:
            ax, ay, bx, by = x1 + NW / 2.0, y1 + NH, x2 + NW / 2.0, y2
            d = "M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (ax, ay, ax, ay + 23, bx, by - 23, bx, by)
        out.append('<path class="edge" d="%s" marker-end="url(#%s)"/>' % (d, mid))
        if ed.get("label"):
            out.append('<text class="el" x="%.1f" y="%.1f" text-anchor="middle">%s</text>' % ((ax + bx) / 2.0, (ay + by) / 2.0 - 6, e(ed["label"])))
    for n in nodes:
        x, y = pos[n["id"]]
        out.append('<foreignObject x="%.1f" y="%.1f" width="%d" height="%d"><div class="dn k-%s"><b>%s</b><span>%s</span></div></foreignObject>' % (
            x, y, NW, NH, e(n.get("kind", "default")), inline(n.get("label")), inline(n.get("detail", ""))))
    svg = '<svg viewBox="0 0 %d %d" style="width:100%%;min-width:%dpx;max-width:%dpx" role="img" aria-label="%s">%s</svg>' % (W, H, min(W, 560), W, e(s.get("title", "Diagram")), "".join(out))
    return head(s, i) + '<div class="diagramw">%s</div>' % svg


def r_proscons(s, i):
    def col(items, cls, h):
        return '<div class="%s"><h3>%s</h3><ul>%s</ul></div>' % (cls, e(h), "".join("<li>%s</li>" % inline(x) for x in items))
    return head(s, i) + '<div class="pc">%s%s</div>' % (col(s.get("pros", []), "pros", s.get("pros_heading", "Pros")), col(s.get("cons", []), "cons", s.get("cons_heading", "Cons")))


def r_links(s, i):
    items = s.get("items", [])
    if s.get("style") == "list":
        li = "".join('<li><a href="%s"%s>%s</a><span>%s</span></li>' % (e(x["href"]), ext(x["href"]), e(x.get("title")), e(" · ".join(v for v in (x.get("site", ""), x.get("date", "")) if v) or x.get("note", ""))) for x in items)
        return head(s, i) + '<ol class="srcs">%s</ol>' % li
    cards = "".join('<a class="lk" href="%s"%s><span>%s</span><b>%s</b>%s<em>%s →</em></a>' % (
        e(x["href"]), ext(x["href"]), e(x.get("site", "")), e(x.get("title")), "<p>%s</p>" % inline(x["note"]) if x.get("note") else "", e(x.get("date", "Open"))) for x in items)
    return head(s, i) + '<div class="lks" style="--n:%d">%s</div>' % (max(1, min(int(s.get("columns", 3)), 4)), cards)


def one_media(m, ratio):
    st = 'style="aspect-ratio:%s"' % e(m.get("ratio", ratio))
    if m.get("type") == "video" or m.get("src", "").lower().endswith((".mp4", ".webm")):
        inner = '<video src="%s" %s controls muted loop playsinline preload="metadata"%s></video>' % (e(m["src"]), st, ' poster="%s"' % e(m["poster"]) if m.get("poster") else "")
    else:
        inner = '<img src="%s" alt="%s" %s loading="lazy">' % (e(m["src"]), e(m.get("alt", "")), st)
        if m.get("href"):
            inner = '<a href="%s"%s>%s</a>' % (e(m["href"]), ext(m["href"]), inner)
    return '<figure class="media brk">%s%s</figure>' % (inner, "<figcaption>%s</figcaption>" % inline(m["caption"]) if m.get("caption") else "")


def r_media(s, i):
    items = s.get("items") or [s]
    cols = max(1, min(int(s.get("columns", 1 if len(items) == 1 else 2)), 4))
    return head(s, i) + '<div class="gal" style="--cols:%d">%s</div>' % (cols, "".join(one_media(m, s.get("ratio", "16/9")) for m in items))


def r_grid(s, i):
    kids = []
    for k, ch in enumerate(s.get("sections", [])):
        t = ch.get("type")
        if t not in RENDER or t in ("grid", "toc"):
            sys.exit("grid child %d: type %r not allowed" % (k, t))
        ch = dict(ch, _nested=True)
        kids.append('<div class="cell" id="%s">%s</div>' % (e(ch.get("id", "g%d-%d" % (i, k))), RENDER[t](ch, i * 100 + k)))
    return head(s, i) + '<div class="gridc" style="--cols:%d">%s</div>' % (max(1, min(int(s.get("columns", 2)), 4)), "".join(kids))


def pdate(v):
    return datetime.date.fromisoformat(v)


def r_timeline(s, i):
    items = s.get("items", [])
    if not items:
        return head(s, i)
    lo = min(pdate(x["start"]) for x in items)
    hi = max(pdate(x.get("end") or x["start"]) for x in items)
    td = pdate(s["today"]) if s.get("today") else None
    if td:
        lo, hi = min(lo, td), max(hi, td)
    span = max((hi - lo).days, 1)
    pc = lambda d: (d - lo).days / float(span) * 100
    ticks, d = [], datetime.date(lo.year, lo.month, 1)
    while d <= hi:
        if d >= lo:
            ticks.append('<span class="tk" style="left:%.2f%%">%s</span>' % (pc(d), d.strftime("%b %Y" if d.month == 1 or not ticks else "%b")))
        d = datetime.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    grid = "".join('<i style="left:%.2f%%"></i>' % pc(pdate(t)) for t in [])
    rows = []
    for x in items:
        a = pdate(x["start"])
        b = pdate(x["end"]) if x.get("end") else None
        t = tone_of(x.get("tone"), "accent")
        if b:
            mark = '<b class="bar t-%s" style="left:%.2f%%;width:%.2f%%"></b>' % (t, pc(a), max(pc(b) - pc(a), 1.0))
            rng = "%s – %s" % (a.strftime("%b %d"), b.strftime("%b %d"))
        else:
            mark = '<b class="ms t-%s" style="left:%.2f%%"></b>' % (t, pc(a))
            rng = a.strftime("%b %d")
        today = '<u style="left:%.2f%%"></u>' % pc(td) if td else ""
        rows.append('<div class="gr"><div class="gn"><b>%s</b><span>%s%s</span></div><div class="gt">%s%s</div></div>' % (
            e(x.get("label")), e(rng), " · " + e(x["detail"]) if x.get("detail") else "", today, mark))
    return head(s, i) + '<div class="gantt"><div class="gin"><div class="gr gh"><div class="gn"></div><div class="gt">%s</div></div>%s</div></div>' % ("".join(ticks), "".join(rows))


def r_accordion(s, i):
    out = []
    for k, it in enumerate(s.get("items", [])):
        out.append('<details%s><summary>%s</summary><div>%s</div></details>' % (" open" if it.get("open") else "", inline(it.get("q") or it.get("title")), "".join("<p>%s</p>" % inline(p) for p in ([it["a"]] if isinstance(it.get("a"), str) else it.get("a", [])))))
    return head(s, i) + '<div class="acc">%s</div>' % "".join(out)


RENDER = {"intro": r_intro, "highlights": r_highlights, "cards": r_cards, "matrix": r_matrix, "text": r_text, "embed": r_embed,
          "toc": r_toc, "metrics": r_metrics, "callout": r_callout, "table": r_table, "chart": r_chart, "properties": r_properties,
          "rows": r_rows, "steps": r_steps, "list": r_list, "code": r_code, "diagram": r_diagram, "proscons": r_proscons,
          "links": r_links, "media": r_media, "grid": r_grid, "timeline": r_timeline, "accordion": r_accordion}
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
    if site.get("toc") and not any(x.get("type") == "toc" for x in sections):
        sections.insert(1 if sections and sections[0].get("type") == "intro" else 0, {"type": "toc", "id": "toc", "eyebrow": "Contents", "title": site.get("toc_title", "Contents")})
    parts, ids = [], []
    for idx, s in enumerate(sections):
        t = s.get("type")
        if t not in RENDER:
            sys.exit("Section %d: unknown type %r (use one of: %s)" % (idx, t, ", ".join(RENDER)))
        sid = s.get("id") or "%s-%d" % (t, idx)
        ids.append(sid)
        ALL.append((idx, s, sid))
    for idx, s in enumerate(sections):
        t, sid = s["type"], ids[idx]
        cls = ' class="compact tocs"' if t == "toc" else (' class="compact"' if s.get("compact") else "")
        parts.append('<section id="%s"%s><div class="wrap"><i class="cx"></i>%s</div></section>' % (e(sid), cls, RENDER[t](s, idx)))
    nav = site.get("nav")
    if nav is None:
        nav = [{"label": s.get("nav") or s.get("eyebrow") or s["type"].title(), "href": "#" + ids[k]}
               for k, s in enumerate(sections) if s["type"] not in ("intro", "toc") and s.get("nav", True) is not False][:5]
    foot = site.get("footer", {})
    page = """<!doctype html>
<html lang="%s" data-mode="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
%s<meta name="googlebot" content="noindex, nofollow">
<title>%s</title><meta name="description" content="%s">
<link rel="icon" href="data:,"><link rel="stylesheet" href="theme/style.css"><script src="theme/gallery.js" defer></script><style>:root{--acc:%s}</style></head><body>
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
