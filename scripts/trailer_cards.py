# -*- coding: utf-8 -*-
"""Render the fleet-card grid from data/trailers.json.

Every city and county page, and the homepage, carries one token where its six
(or seven, or twelve) trailer cards go:

    {{TRAILER_CARDS}}            on the homepage, which does not localise alt text
    {{TRAILER_CARDS:Lehi}}       on a city or county page

build_prices.py expands these before it substitutes the price tokens, because
the cards it emits contain price tokens of their own.

The point of this file is that a new trailer is one entry in data/trailers.json
plus its photos, instead of a 38-line card block pasted into eighteen pages.
The output is deliberately byte-identical to the hand-written cards it replaced.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(os.path.dirname(HERE), "data", "trailers.json")
TOKEN = re.compile(r"\{\{TRAILER_CARDS(?::([^}]*))?\}\}")


def esc(v):
    """For anything going inside an HTML attribute.

    Trailer names and alt text are written by hand in the manifest, and this
    business measures things in feet and inches. One inch mark in a name or an
    alt -- 24" sides -- used to close the attribute it sat in and turn the rest
    of the tag into stray attributes. `size` has carried 8'6" all along and was
    only ever safe because it renders as text rather than inside an attribute.
    """
    # Only the four that matter inside a double-quoted attribute. Deliberately NOT
    # the apostrophe: every trailer here is named like 7'x14', and escaping those
    # would rewrite all eighteen pages to say &#x27; for no gain, since nothing in
    # this file delimits an attribute with a single quote.
    return (str(v).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def load(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    validate(data)
    return data


def load_vocabulary(path=None):
    """The load ids the chooser actually has, read out of picker.js.

    The two halves of this contract live in different files: the ids and their
    wording are in picker.js's LOADS, the rank values are in data/trailers.json.
    Nothing tied them together, so a near-miss like "vehicl" built clean and the
    trailer simply never lit up for that chip, under a tip that still named it.
    Reading the ids here is what makes that a build error instead.
    """
    path = path or os.path.join(os.path.dirname(HERE), "picker.js")
    try:
        with open(path, encoding="utf-8") as f:
            js = f.read()
    except OSError as e:
        raise ValueError("cannot read %s to learn the chooser's loads: %s" % (path, e))
    ids = re.findall(r"\{\s*id\s*:\s*'([a-z0-9_-]+)'", js)
    if not ids:
        raise ValueError(
            "found no load ids in %s. If its LOADS list was reformatted, update "
            "load_vocabulary() in this file to match, or trailers can no longer be "
            "checked against it." % path)
    return set(ids)


def validate(data):
    """Catch manifest mistakes that would otherwise show up as a quietly wrong page.

    Two trailers ranked the same for one load is the one worth being strict about.
    Nothing crashes -- the tie just breaks by whichever card happens to come
    first -- so the recommendation order silently stops being anybody's decision.
    Better to stop the build and have the ranks say what is meant.
    """
    trailers = data.get("trailers") or {}
    if not trailers:
        raise ValueError("data/trailers.json has no trailers")
    loads = load_vocabulary()
    tokens_seen = {}
    needed = ("id", "name", "tagline", "rail_label", "alt_local", "size",
              "capacity", "price_token", "page", "booking", "photos", "bullets")
    seen_by_load = {}
    for key, t in trailers.items():
        for f in needed:
            if not t.get(f):
                raise ValueError("trailer %r has no %r in data/trailers.json" % (key, f))
        if len(t["photos"]) < 1:
            raise ValueError("trailer %r needs at least one photo" % key)
        for i, ph in enumerate(t["photos"]):
            if not ph.get("src") or not ph.get("alt"):
                raise ValueError("trailer %r photo %d needs both src and alt" % (key, i + 1))
        tok = t["price_token"]
        if tok in tokens_seen:
            raise ValueError(
                "trailers %r and %r both use price_token %r, so one of them would quietly "
                "show the other's prices. Give each trailer its own token and its own row "
                "in the Google Sheet." % (tokens_seen[tok], key, tok))
        tokens_seen[tok] = key

        for i, ph in enumerate(t["photos"]):
            disk = os.path.join(os.path.dirname(HERE), ph["src"].lstrip("/").replace("/", os.sep))
            if not os.path.exists(disk):
                raise ValueError(
                    "trailer %r photo %d points at %s, which is not in the repo. Check the "
                    "filename." % (key, i + 1, ph["src"]))

        if not t.get("hauls"):
            raise ValueError(
                "trailer %r has no 'hauls', so the I-need-to-haul chooser could never offer "
                "it. Give it at least one of these loads: %s" % (key, ", ".join(sorted(loads))))
        for load, rank in t["hauls"].items():
            if load not in loads:
                raise ValueError(
                    "trailer %r is listed for a load called %r, which the chooser does not "
                    "have. It would build fine and then never be offered for it. The loads "
                    "picker.js knows are: %s" % (key, load, ", ".join(sorted(loads))))
            if isinstance(rank, int) and rank > len(trailers):
                raise ValueError(
                    "trailer %r has hauls[%r] = %d, past the %d trailers there are to rank. "
                    "Ranks are positions in the list offered for that load, so 1 to %d."
                    % (key, load, rank, len(trailers), len(trailers)))
            if not isinstance(rank, int) or rank < 1:
                raise ValueError(
                    "trailer %r has hauls[%r] = %r; it must be a whole number from 1 up, "
                    "1 meaning offer this one first" % (key, load, rank))
            clash = seen_by_load.setdefault(load, {}).get(rank)
            if clash:
                raise ValueError(
                    "trailers %r and %r are both rank %d for the %r load. Give them "
                    "different ranks in data/trailers.json so the order they are "
                    "offered in is a decision, not an accident of page order."
                    % (clash, key, rank, load))
            seen_by_load[load][rank] = key


def render_card(t, icons, place=None, extra_bullets=()):
    p = t["photos"]
    lead_alt = ("%s rental in %s" % (t["alt_local"], place)) if place else p[0]["alt"]
    out = []
    a = out.append
    # data-key and data-hauls are what let picker.js work out which card is
    # which and what each one is good for, so a trailer added to the manifest
    # reaches the chooser without anyone editing JavaScript.
    hauls = " ".join("%s:%d" % (k, v) for k, v in (t.get("hauls") or {}).items())
    a('      <div class="trailer-card-full tc" id="%s" data-key="%s" data-hauls="%s">'
      % (esc(t["id"]), esc(t["key"]), esc(hauls)))
    a('        <div class="tc-pics">')
    a('          <div class="tc-rail" tabindex="0" role="group" aria-label="%s photos">' % esc(t["rail_label"]))
    a('            <img src="%s" loading="lazy" decoding="async" width="800" height="600" alt="%s" class="trailer-card-img">'
      % (esc(p[0]["src"]), esc(lead_alt)))
    for q in p[1:]:
        a('            <img data-src="%s" decoding="async" width="800" height="600" alt="%s">' % (esc(q["src"]), esc(q["alt"])))
    a('          </div>')
    a('          <div class="tc-title"><div class="trailer-card-name">%s</div><div class="tc-best">%s</div></div>'
      % (t["name"], t["tagline"]))
    a('          <div class="tc-dots" aria-hidden="true">%s</div>'
      % ('<i class="is-on"></i>' + "<i></i>" * (len(p) - 1)))
    a('          <button type="button" class="tc-nav tc-prev" aria-label="Previous photo">\u2039</button>')
    a('          <button type="button" class="tc-nav tc-next" aria-label="Next photo">\u203a</button>')
    a('        </div>')
    a('        <div class="trailer-card-body">')
    a('          <div class="tc-specs">')
    a('            <div class="tc-spec">%s<div><span class="tc-spec-lbl">Length \u00d7 width</span><span class="tc-spec-val">%s</span></div></div>'
      % (icons["size"], t["size"]))
    a('            <div class="tc-spec">%s<div><span class="tc-spec-lbl">Capacity</span><span class="tc-spec-val">%s</span></div></div>'
      % (icons["capacity"], t["capacity"]))
    a('          </div>')
    a('          <div class="rate-bar tc-rates">')
    tok = t["price_token"]
    a('            <div class="rate-item is-day"><span class="rate-lbl">Day</span><span class="rate-val">${{%s_DAY}}</span></div>' % tok)
    a('            <div class="rate-item"><span class="rate-lbl">Week</span><span class="rate-val">${{%s_WEEK}}</span></div>' % tok)
    a('            <div class="rate-item"><span class="rate-lbl">Month</span><span class="rate-val">${{%s_MONTH}}</span></div>' % tok)
    a('          </div>')
    a('          <details class="tc-more" open>')
    a('            <summary>More specs</summary>')
    a('            <ul class="feature-list">')
    for b in list(t["bullets"]) + list(extra_bullets):
        a('              <li>%s</li>' % b)
    a('            </ul>')
    a('          </details>')
    a('          <div class="tc-acts">')
    a('            <a href="%s" target="_blank" rel="noopener" class="btn-book">' % esc(t["booking"]))
    a('              %s' % icons["booking"])
    a('              Check Availability')
    a('            </a>')
    a('            <a href="%s" class="tc-details" aria-label="Details: %s">Details</a>' % (esc(t["page"]), esc(t["name"])))
    a('          </div>')
    a('        </div>')
    a('      </div>')
    return "\n".join(out)


def render_grid(data, place=None, template_rel=None):
    icons = data["icons"]
    extras = (data.get("page_extra_bullets") or {}).get(template_rel, {}) if template_rel else {}
    trailers = sorted(
        [dict(v, key=k) for k, v in data["trailers"].items()],
        key=lambda t: t.get("order", 0))
    return "\n".join(render_card(t, icons, place, extras.get(t["id"], ())) for t in trailers)


def expand(content, template_rel, data=None):
    """Replace every {{TRAILER_CARDS}} / {{TRAILER_CARDS:Place}} in one template."""
    if "{{TRAILER_CARDS" not in content:
        return content
    data = data or load()
    # The templates are CRLF and the cards are built with \n, so match whatever
    # the file already uses rather than leaving it with mixed line endings.
    nl = "\r\n" if "\r\n" in content else "\n"
    def sub(m):
        place = (m.group(1) or "").strip() or None
        grid = render_grid(data, place, template_rel)
        return grid.replace("\n", nl) if nl != "\n" else grid
    return TOKEN.sub(sub, content)
