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


def load(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def render_card(t, icons, place=None, extra_bullets=()):
    p = t["photos"]
    lead_alt = ("%s rental in %s" % (t["alt_local"], place)) if place else p[0]["alt"]
    out = []
    a = out.append
    a('      <div class="trailer-card-full tc" id="%s">' % t["id"])
    a('        <div class="tc-pics">')
    a('          <div class="tc-rail" tabindex="0" role="group" aria-label="%s photos">' % t["rail_label"])
    a('            <img src="%s" loading="lazy" decoding="async" width="800" height="600" alt="%s" class="trailer-card-img">'
      % (p[0]["src"], lead_alt))
    for q in p[1:]:
        a('            <img data-src="%s" decoding="async" width="800" height="600" alt="%s">' % (q["src"], q["alt"]))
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
    a('            <a href="%s" target="_blank" rel="noopener" class="btn-book">' % t["booking"])
    a('              %s' % icons["booking"])
    a('              Check Availability')
    a('            </a>')
    a('            <a href="%s" class="tc-details" aria-label="Details: %s">Details</a>' % (t["page"], t["name"]))
    a('          </div>')
    a('        </div>')
    a('      </div>')
    return "\n".join(out)


def render_grid(data, place=None, template_rel=None):
    icons = data["icons"]
    extras = (data.get("page_extra_bullets") or {}).get(template_rel, {}) if template_rel else {}
    trailers = sorted(data["trailers"].values(), key=lambda t: t.get("order", 0))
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
