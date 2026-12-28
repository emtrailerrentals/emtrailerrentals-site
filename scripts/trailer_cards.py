# -*- coding: utf-8 -*-
"""Render everything the site repeats per trailer, from data/trailers.json.

Each template carries a token where a per-trailer block goes, and this file
fills it in. build_prices.py expands these before it substitutes the price
tokens, because the blocks they emit contain price tokens of their own.

    {{TRAILER_CARDS}}        the fleet card grid, homepage (no localised alt text)
    {{TRAILER_CARDS:Lehi}}   the same grid on a city or county page
    {{TRAILER_NAV}}          the Trailers dropdown in the header, all 43 templates
    {{TRAILER_TILES}}        the homepage fleet strip, tap one to jump to it
    {{TRAILER_HERO}}         the homepage hero slides (only trailers with a "hero")
    {{TRAILER_BOOK_CONV}}    the Google Ads conversion rows in chat-widget.js
    {{TRAILER_GA4}}          the GA4 trailer-label rows in chat-widget.js
    {{TRAILER_LLMS_PRICES}}  the Trailers & Pricing list in llms.txt
    {{TRAILER_LLMS_LINKS}}   the per-trailer links in llms.txt

The point of this file is that a new trailer is one entry in data/trailers.json
plus its photos, instead of the same facts retyped into eighteen card blocks,
forty-three nav menus, two tracking tables and a text file. The output is
deliberately byte-identical to the hand-written markup it replaced, except in
llms.txt, where the three hand-kept lists were each in a different order and
are now all in manifest order.

What is still written by hand, and on purpose: the trailer's own detail page,
the per-load tip prose in picker.js, and every sentence that says how many
trailers there are in words. `fleet_word` in the manifest is how the build
catches that last one -- see check_fleet_word().
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(os.path.dirname(HERE), "data", "trailers.json")
TOKEN = re.compile(r"\{\{TRAILER_CARDS(?::([^}]*))?\}\}")

# For "Compare all six", and for checking fleet_word against the real count.
NUMBER_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
    8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
    13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen",
    17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty",
}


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


def js_str(v):
    """For anything going inside a single-quoted JavaScript string literal.

    The phone menu is built by concatenating single-quoted strings in
    chat-widget.js, and esc() deliberately leaves the apostrophe alone because
    every trailer here is named like 7'x14'. Put such a name in that menu
    unescaped and the literal closes early: the file stops parsing, and since
    .nav-links is display:none below 1101px, the phone loses its whole
    navigation while the desktop nav still looks perfect.

    Escaping, not refusing, because an apostrophe in a trailer's name is
    ordinary here -- unlike one in a URL path or a conversion label, which
    validate() does refuse as a typo.
    """
    return str(v).replace("\\", "\\\\").replace("'", "\\'")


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


def on_disk(key, what, src):
    """Refuse a picture the manifest names that the repo does not have.

    Case is checked against the real directory listing, not left to the
    filesystem. Windows does not care about it and the Linux runner that builds
    the live site does, so `Utility-Trailer.jpg` for `Utility-trailer.jpg` would
    pass here, pass review, and then serve a broken image to every visitor.
    """
    root = os.path.dirname(HERE)
    path = os.path.join(root, src.lstrip("/").replace("/", os.sep))
    if not os.path.exists(path):
        raise ValueError(
            "trailer %r %s points at %s, which is not in the repo. Check the filename."
            % (key, what, src))
    here, want = root, src.strip("/").split("/")
    for i, part in enumerate(want):
        try:
            entries = os.listdir(here)
        except OSError:
            return
        if part not in entries:
            actual = [e for e in entries if e.lower() == part.lower()]
            raise ValueError(
                "trailer %r %s points at %s, but the repo spells that %r, not %r. This "
                "machine ignores the difference and the Linux runner that builds the live "
                "site does not, so the picture would simply not load."
                % (key, what, src, actual[0] if actual else part, part))
        here = os.path.join(here, part)


def check_fleet_word(data):
    """Make the build notice when the fleet grows but the prose still says "six".

    The number of trailers is written out in words in roughly fifty sentences --
    meta descriptions, JSON-LD descriptions, hero paragraphs, body copy, "Compare
    all six". None of that is a list, so none of it is generated; it is prose and
    it reads like prose. What this does is stop the build the moment the count
    and the word disagree, and say where the sentences are, so the one job that
    has to be done by hand is handed over rather than discovered months later.
    """
    n = len(data["trailers"])
    word = data.get("fleet_word")
    if not word:
        raise ValueError(
            "data/trailers.json needs a top-level \"fleet_word\": the number of trailers "
            "written out, e.g. %r for %d." % (NUMBER_WORDS.get(n, str(n)), n))
    want = NUMBER_WORDS.get(n)
    if want and word != want:
        raise ValueError(
            "data/trailers.json has %d trailers but fleet_word is %r, so every sentence on "
            "the site that counts the fleet now says the wrong number. Find them with\n"
            "    grep -rni '\\b%s\\b' templates/\n"
            "reword each one (watch for \"two car haulers\" and \"%s in all\" as well), then "
            "set fleet_word to %r." % (n, word, word, word, want))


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
              "capacity", "price_token", "page", "booking", "photos", "bullets",
              "short_name", "nav_note", "thumb", "llms_spec", "tracking")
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
            on_disk(key, "photo %d" % (i + 1), ph["src"])
        on_disk(key, "thumb", t["thumb"])

        hero = t.get("hero")
        if hero is not None:
            for f in ("base", "width", "height", "alt"):
                if not hero.get(f):
                    raise ValueError(
                        "trailer %r has a 'hero' with no %r. Leave 'hero' out altogether to "
                        "keep this trailer out of the homepage slideshow." % (key, f))
            # The slideshow asks for two sizes of one picture by convention.
            on_disk(key, "hero photo", hero["base"] + "-hero.jpg")
            on_disk(key, "hero photo", hero["base"] + "-800.jpg")

        track = t["tracking"]
        if "ads_label" not in track:
            raise ValueError(
                "trailer %r has no 'ads_label' in its tracking. A booking click on it would "
                "not be counted as a Google Ads conversion. Paste the conversion label in, or "
                "write null to say deliberately that it has no conversion action yet." % key)
        if not track.get("ga4_label") or not track.get("match"):
            raise ValueError(
                "trailer %r needs both 'ga4_label' and a non-empty 'match' list in its "
                "tracking, or no click on it can be told apart from any other trailer's." % key)
        # A bare string here iterates as characters, and four of the six trailers
        # hold a single fragment today, so writing "dump-trailer" for
        # ["dump-trailer"] is one missing bracket away. Each character then
        # becomes its own needle: 'd', 'u', 'm', 'p' match almost every URL on
        # the site, and this trailer collects everybody's conversions.
        if not isinstance(track["match"], list):
            raise ValueError(
                "trailer %r has tracking.match as %s, not a list. Write it as a list even "
                "for one fragment -- [\"%s\"] -- or each character becomes a separate "
                "thing to match and this trailer is credited with the whole site's bookings."
                % (key, type(track["match"]).__name__, track["match"]))
        for i, m in enumerate(track["match"]):
            # An empty fragment is a substring of everything. It sorts last among
            # the generated rows but still above the hand-written Utah County
            # fallback, so this one trailer would quietly collect the conversion
            # for every generic Book Now click on the site, at its own day rate.
            if not isinstance(m, str) or not m.strip():
                raise ValueError(
                    "trailer %r has a blank entry in tracking.match (number %d). A blank "
                    "matches every booking link on the site, so this trailer would be "
                    "credited with everyone else's bookings. Give it the part of its own "
                    "booking URL that identifies it." % (key, i + 1))
            if m != m.strip():
                raise ValueError(
                    "trailer %r has %r in tracking.match, with a space at one end. It is "
                    "matched against the URL as written, so it would never match."
                    % (key, m))
        # The same padding trap as match, on the two labels. A conversion label
        # with a stray space is reported to Google as written and simply never
        # matches the action, and it is invisible in review.
        for field in ("ads_label", "ga4_label"):
            v = track.get(field)
            if isinstance(v, str) and v != v.strip():
                raise ValueError(
                    "trailer %r has %r as its %s, with a space at one end. It is sent to "
                    "Google exactly as written, so it would quietly match nothing."
                    % (key, v, field))
        for v in [track["ads_label"] or ""] + list(track["match"]) + [track["ga4_label"]]:
            if "'" in v or "\\" in v:
                # These go straight into single-quoted JavaScript strings. Rather
                # than escape a quote that can only be a typo in a URL path or an
                # Ads label, refuse it and say so.
                raise ValueError(
                    "trailer %r has %r in its tracking. A quote or a backslash there would "
                    "break chat-widget.js, and neither belongs in a URL path or a conversion "
                    "label -- check it for a typo." % (key, v))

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

    # 'order' is not in `needed` because the first trailer's is 0, which is
    # falsy; it gets its own check. Leaving it out used to default to 0 and put
    # the trailer silently at the front of the nav, the cards, the tiles, the
    # footer, the phone menu and llms.txt -- and make it the first hero slide.
    orders = {}
    for key, t in trailers.items():
        o = t.get("order")
        if not isinstance(o, int) or isinstance(o, bool) or o < 0:
            raise ValueError(
                "trailer %r needs an 'order': a whole number from 0 up saying where it comes "
                "in the fleet, everywhere the fleet is listed. Without one it goes first."
                % key)
        if o in orders:
            raise ValueError(
                "trailers %r and %r both have order %d, so which of them comes first is "
                "whatever the file happens to list first rather than a decision. Give them "
                "different numbers." % (orders[o], key, o))
        orders[o] = key

    check_labels_unique(data)
    # Misattributed clicks before the word count: if both are wrong, the one
    # about money is the one to read first.
    check_tracking_credit(data)
    check_fleet_word(data)


def check_labels_unique(data):
    """No two trailers may share a conversion label or a GA4 label.

    check_tracking_credit() compares trailers, so it is blind to this: each
    trailer's booking URL still finds its own row, and the row simply carries
    somebody else's label. It has happened here before -- an enclosed car hauler
    page shipped with the open car hauler's label on 2026-11-02 -- and the cost
    is not just a wrong count: the borrowed conversion action is fed bookings it
    never earned, and the campaign has been bidding on conversions since
    2026-11-29, so the bidding learns from them.
    """
    for field, what in (("ads_label", "Google Ads conversion label"),
                        ("ga4_label", "GA4 trailer label")):
        seen = {}
        for t in ordered(data):
            v = t["tracking"].get(field)
            if not v:            # ads_label: null is the deliberate "none yet"
                continue
            if v in seen:
                raise ValueError(
                    "trailers %r and %r share the same %s. Bookings for both would be "
                    "reported as one trailer's, and for Ads at one trailer's price. Every "
                    "trailer needs its own conversion action -- create one for %r and paste "
                    "its label in, or write null until you have." % (seen[v], t["key"], what, t["key"]))
            seen[v] = t["key"]


def check_tracking_credit(data):
    """Prove every trailer's own clicks are credited to itself, not to another trailer.

    This is the one guard here that is about money. Both tables in chat-widget.js
    stop at the first needle they find in the booking URL (or, for a generic Book
    Now, the page path), so a new trailer whose booking URL happens to contain an
    older trailer's needle gets that older trailer's conversion label and its day
    rate -- which is exactly what nearly happened with the two enclosed trailers,
    whose booking URLs share the /enclosed-trailer/ path. It builds clean, the
    page looks right, and the Ads account quietly reports the wrong trailer.

    So: run the generated tables over every trailer's real booking URL and real
    page path and insist each one comes back to the trailer it belongs to.
    """
    rows = tracking_rows(data)
    ads = [(m, t) for m, t in rows if t["tracking"].get("ads_label")]

    def credit(table, hay):
        for m, t in table:
            if m in hay:
                return t
        return None

    for t in ordered(data):
        for what, hay in (("booking URL", t["booking"]), ("page path", t["page"])):
            got = credit(rows, hay)
            if got is None or got["key"] != t["key"]:
                raise ValueError(
                    "the %s of trailer %r (%s) is matched by %r, which belongs to trailer %r. "
                    "Google Analytics would file its clicks under the wrong trailer. Give %r a "
                    "'match' entry specific enough to win -- the longest needle is tried first, "
                    "so one including the booking id works."
                    % (what, t["key"], hay,
                       next((m for m, x in rows if m in hay), "nothing"),
                       got["key"] if got else "(none)", t["key"]))
            if not t["tracking"].get("ads_label"):
                wrong = credit(ads, hay)
                if wrong is not None:
                    raise ValueError(
                        "trailer %r has no ads_label, so it is left out of the Ads table -- but "
                        "its %s (%s) still matches %r, belonging to %r, and its bookings would be "
                        "counted as that trailer's conversions at that trailer's price. Give %r "
                        "its own conversion label."
                        % (t["key"], what, hay,
                           next(m for m, x in ads if m in hay), wrong["key"], t["key"]))
            elif credit(ads, hay)["key"] != t["key"]:
                raise ValueError(
                    "the %s of trailer %r (%s) is credited to %r in the Google Ads table. Its "
                    "conversions would be reported against the wrong trailer, at the wrong "
                    "price." % (what, t["key"], hay, credit(ads, hay)["key"]))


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


def ordered(data):
    """Every trailer, in the order the manifest puts them in, each knowing its key."""
    return sorted([dict(v, key=k) for k, v in data["trailers"].items()],
                  key=lambda t: t.get("order", 0))


def render_grid(data, place=None, template_rel=None):
    icons = data["icons"]
    extras = (data.get("page_extra_bullets") or {}).get(template_rel, {}) if template_rel else {}
    return "\n".join(render_card(t, icons, place, extras.get(t["id"], ()))
                     for t in ordered(data))


# ---------------------------------------------------------------------------
# The other four places the fleet used to be listed by hand.
#
# Note which values get esc() and which do not, because it is not arbitrary:
# anything landing inside a double-quoted HTML attribute is escaped, and
# anything landing as element text is not, because short_name, nav_note, name
# and tagline are written as HTML in the manifest and carry entities of their
# own (&times;, &amp;). That is the same split render_card() already uses.
# ---------------------------------------------------------------------------

def render_nav(data, template_rel=None):
    """The Trailers dropdown. Every template carries the same bare token.

    Which entry is marked `active` is worked out from the template's own path
    rather than written into the token, so a trailer page cannot end up
    highlighting a different trailer than the one it is. templates/index.html
    is not a trailer page, so nothing is active there.
    """
    out = []
    for t in ordered(data):
        here = template_rel == "templates%sindex.html" % t["page"]
        out.append('        <a href="%s"%s><strong>%s</strong><span>%s</span></a>'
                   % (esc(t["page"]), ' class="active"' if here else "",
                      t["short_name"], t["nav_note"]))
    out.append('        <a class="nav-dropdown-all" href="/#trailers">Compare all %s &rarr;</a>'
               % data["fleet_word"])
    return "\n".join(out)


def render_tiles(data):
    """The homepage fleet strip. alt is empty on purpose: the name is right beside it."""
    return "\n".join(
        '      <a class="fleet-tile" href="#%s"><img src="%s" width="320" height="240" '
        'alt="" loading="lazy" decoding="async"><span class="fleet-tile-name">%s</span>'
        '<span class="fleet-tile-price">${{%s_DAY}}/day</span></a>'
        % (esc(t["id"]), esc(t["thumb"]), t["name"], t["price_token"])
        for t in ordered(data))


def render_hero(data):
    """The homepage hero slides -- only the trailers given a "hero" in the manifest.

    The hero is a rotation of the photogenic few, not the whole fleet, so a new
    trailer joins it only by being given a hero block. The first slide is the
    one the page paints before anything else runs, so it alone is loaded eagerly
    and marked is-on; the rest wait on data-src until the rotation reaches them.
    """
    out = []
    for t in [x for x in ordered(data) if x.get("hero")]:
        h = t["hero"]
        first = not out
        pre = "" if first else "data-"
        out.append(
            '    <img %ssrc="%s-hero.jpg" %ssrcset="%s-800.jpg 800w, %s-hero.jpg 1200w" '
            'sizes="(max-width: 760px) 100vw, 58vw" width="%d" height="%d" alt="%s" '
            'class="hs-slide%s"%s decoding="async" data-name="%s" '
            'data-price="${{%s_DAY}}/day" data-href="#%s">'
            % (pre, esc(h["base"]), pre, esc(h["base"]), esc(h["base"]),
               h["width"], h["height"], esc(h["alt"]),
               " is-on" if first else "", ' fetchpriority="high"' if first else "",
               esc(t["name"]), t["price_token"], esc(t["id"])))
    return "\n".join(out)


def hero_trailers(data):
    return [t for t in ordered(data) if t.get("hero")]


def render_hero_preload(data):
    """The LCP preload for the first hero slide.

    Hung off the same manifest entry as the slide itself, because the two have
    to name the same picture: preloading the wrong one costs the page its
    largest-contentful-paint head start and fetches an image nobody sees.
    """
    h = hero_trailers(data)
    if not h:
        return ""
    b = esc(h[0]["hero"]["base"])
    return ('<link rel="preload" as="image" href="%s-hero.jpg" imagesrcset="%s-800.jpg 800w, '
            '%s-hero.jpg 1200w" imagesizes="(max-width: 760px) 100vw, 58vw" fetchpriority="high">'
            % (b, b, b))


def render_hero_caption(data):
    """The caption under the hero, as it reads before the slideshow first ticks.

    The script rewrites this from each slide's data-name/data-price as the
    rotation moves, so the only thing written here is the first slide's -- which
    means it has to be the first slide's, or the page opens naming one trailer
    over a photo of another.
    """
    h = hero_trailers(data)
    if not h:
        return ""
    t = h[0]
    return ('    <a class="hs-cap" href="#%s"><strong>%s</strong> '
            '<span class="hs-cap-price">${{%s_DAY}}/day</span> '
            '<span class="hs-cap-see">See it \u203a</span></a>'
            % (esc(t["id"]), t["name"], t["price_token"]))


def tracking_rows(data):
    """Every (needle, trailer) pair for the two click-tracking tables, most specific first.

    Both tables in chat-widget.js walk their rows in order and stop at the first
    needle found in the booking URL (or the page path), so order decides which
    trailer a click is credited to. One needle can sit inside another --
    'enclosed-trailer' is inside the 20ft enclosed car hauler's booking URL
    '.../enclosed-trailer/d9586049...' -- and whichever comes first wins. Sorting
    longest needle first is what makes that safe: a needle that contains another
    is always the longer of the two, so it is always tried first. Ties keep
    manifest order, so the output does not shuffle between builds.
    """
    rows = []
    for t in ordered(data):
        for i, m in enumerate(t["tracking"]["match"]):
            rows.append((-len(m), t.get("order", 0), i, m, t))
    return [(m, t) for _, _, _, m, t in sorted(rows, key=lambda r: r[:3])]


def render_book_conv(data):
    """The Google Ads conversion rows. The generic fallback row stays in the template."""
    rows = [(m, t) for m, t in tracking_rows(data) if t["tracking"].get("ads_label")]
    pad = max([len("'%s'," % m) for m, _ in rows] or [0])
    return "\n".join(
        "    { match: %-*s send_to: '%s', value: {{%s_DAY_RAW}} },"
        % (pad + 1, "'%s'," % m, t["tracking"]["ads_label"], t["price_token"])
        for m, t in rows)


def render_ga4(data):
    """The GA4 rows. No trailing comma on the last one; the list closes right after."""
    rows = tracking_rows(data)
    return ",\n".join("    ['%s', '%s']" % (m, t["tracking"]["ga4_label"]) for m, t in rows)


def render_mobile_menu(data):
    """The phone menu, built as a JavaScript string in chat-widget.js.

    This is the one that actually matters on a phone: .nav-links is display:none
    below 1101px, so below that width the dropdown above does not exist and this
    is the whole navigation. A trailer missing from here is invisible to every
    phone visitor, which is most of them.
    """
    return "\n".join(
        "      '<a href=\"%s\">%s \u2014 ${{%s_DAY}}/day</a>' +"
        % (js_str(esc(t["page"])), js_str(t["short_name"]), t["price_token"])
        for t in ordered(data))


def render_footer(data):
    """The Trailers column in the footer, on 47 pages.

    Emitted with no whitespace between the links, which is how the footer's
    other columns are already written. .footer-col a is display:block, so the
    whitespace between them was never doing anything.
    """
    return "".join('<a href="%s">%s Rental</a>' % (esc(t["page"]), t["short_name"])
                   for t in ordered(data))


def render_llms_prices(data):
    return "\n".join(
        "- %s \u2014 %s: ${{%s_DAY}}/day, ${{%s_WEEK}}/week, ${{%s_MONTH}}/month"
        % (t["short_name"], t["llms_spec"], t["price_token"], t["price_token"], t["price_token"])
        for t in ordered(data))


def render_llms_links(data):
    return "\n".join(
        "- [%s Rental](https://emtrailerrentals.rent%s)" % (t["short_name"], t["page"])
        for t in ordered(data))


BLOCKS = {
    "{{TRAILER_NAV}}": lambda d, rel: render_nav(d, rel),
    "{{TRAILER_TILES}}": lambda d, rel: render_tiles(d),
    "{{TRAILER_HERO}}": lambda d, rel: render_hero(d),
    "{{TRAILER_HERO_PRELOAD}}": lambda d, rel: render_hero_preload(d),
    "{{TRAILER_HERO_CAPTION}}": lambda d, rel: render_hero_caption(d),
    "{{TRAILER_MOBILE_MENU}}": lambda d, rel: render_mobile_menu(d),
    "{{TRAILER_FOOTER}}": lambda d, rel: render_footer(d),
    "{{TRAILER_BOOK_CONV}}": lambda d, rel: render_book_conv(d),
    "{{TRAILER_GA4}}": lambda d, rel: render_ga4(d),
    "{{TRAILER_LLMS_PRICES}}": lambda d, rel: render_llms_prices(d),
    "{{TRAILER_LLMS_LINKS}}": lambda d, rel: render_llms_links(d),
}


def expand(content, template_rel, data=None):
    """Fill in every per-trailer token in one template."""
    if "{{TRAILER_" not in content:
        return content
    data = data or load()
    # The templates are CRLF and these blocks are built with \n, so match
    # whatever the file already uses rather than leaving it with mixed endings.
    nl = "\r\n" if "\r\n" in content else "\n"
    def fit(text):
        return text.replace("\n", nl) if nl != "\n" else text
    def sub(m):
        place = (m.group(1) or "").strip() or None
        return fit(render_grid(data, place, template_rel))
    content = TOKEN.sub(sub, content)
    for token, render in BLOCKS.items():
        if token in content:
            content = content.replace(token, fit(render(data, template_rel)))
    return content
