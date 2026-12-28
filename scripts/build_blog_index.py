#!/usr/bin/env python3
"""Rebuild the blog page's banner, card grid and BlogPosting schema from data/blog_posts.json.

Run after adding a post (and its image with build_blog_images.py):
    python3 scripts/build_blog_index.py
    python3 scripts/build_prices.py
Only the part of templates/blog/index.html between the BLOG:START and BLOG:END
comments, and the "blogPost" list in its structured data, are rewritten.

This writes the TEMPLATE, not the page. blog/index.html became a template on
2026-12-27 so the Trailers dropdown in its header could be generated with every
other page's. Writing the page instead would put two writers on one file: this
one would add the new post, and the next price build -- nightly, unattended --
would render the template straight back over it and the post would vanish from
/blog/ while its own page stayed live, so nothing would 404 and nobody would
notice. Run build_prices.py afterwards to put the result on the page.
"""
import datetime, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://emtrailerrentals.rent'
PHONE_DISPLAY, PHONE_TEL = '(385) 269-0712', '+13852690712'
TAGS = ['Dump Trailer', 'Enclosed Trailer', 'Car Hauler', 'Equipment Trailer', 'Utility Trailer', 'Towing Tips', 'Pricing', 'Rental Tips']
CAL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M8 7V3m8 4V3M4 11h16M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>'
PHONE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"/></svg>'
TRUCK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 7h11v9H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>'
e = lambda s: html.escape(s, quote=True)

def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime('%b ') + str(d.day) + d.strftime(', %Y')

def media(p, eager=False):
    s = p['slug']
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<div class="blog-media"><img src="/images/blog/{s}-640.jpg" srcset="/images/blog/{s}-640.jpg 640w, /images/blog/{s}.jpg 1200w" '
            f'sizes="(max-width: 620px) 100vw, (max-width: 960px) 50vw, 360px" width="640" height="336" alt="{e(p["alt"])}, Eagle Mountain Trailer Rental" {load} decoding="async"></div>')

def meta(p):
    return (f'<div class="blog-meta">{CAL}<time datetime="{p["date"]}">{nice_date(p["date"])}</time>'
            f'<span class="dot">&bull;</span><span>{p["read"]} min read</span></div>')

def card(p):
    return (f'      <a href="{p["slug"]}.html" class="blog-card blog-reveal" data-tag="{e(p["tag"])}" data-date="{p["date"]}">\n'
            f'        {media(p)}\n'
            f'        <div class="blog-card-body">\n'
            f'          <span class="blog-tag">{e(p["tag"])}</span>\n'
            f'          <h3>{e(p["title"])}</h3>\n'
            f'          <p>{e(p["excerpt"])}</p>\n'
            f'          {meta(p)}\n'
            f'        </div>\n'
            f'      </a>\n')

def build(posts):
    first, rest = posts[0], posts[1:]
    used = [t for t in TAGS if any(p['tag'] == t for p in posts)]
    out = ['<!-- BLOG:START (built by scripts/build_blog_index.py from data/blog_posts.json; edit those, not this block) -->\n']
    out.append(f'''<section class="blog-hero">
  <div class="blog-hero-inner">
    <div class="blog-hero-eyebrow">Blog &middot; Eagle Mountain, UT</div>
    <h1>Trailer Rental <em>Tips &amp; Guides</em></h1>
    <p class="blog-hero-sub">Towing laws, loading, sizing and real cost comparisons for renters in Eagle Mountain and Utah County. Read up, then pick the trailer and the dates that fit.</p>
    <div class="blog-hero-btns">
      <a href="/#trailers" class="btn-hero-primary">{TRUCK}Browse Trailers</a>
      <a href="tel:{PHONE_TEL}" class="btn-hero-secondary">{PHONE}Call {PHONE_DISPLAY}</a>
    </div>
  </div>
</section>

<script>document.documentElement.classList.add('blog-js');</script>
<main class="blog-main">
  <div class="blog-wrap">
    <div class="breadcrumb"><a href="/">Home</a><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6"/></svg>Blog</div>

    <a href="{first["slug"]}.html" class="blog-featured" data-tag="{e(first["tag"])}" data-date="{first["date"]}">
      {media(first, eager=True).replace('<div class="blog-media">', '<div class="blog-media"><span class="blog-ribbon">Newest</span>', 1).replace('sizes="(max-width: 620px) 100vw, (max-width: 960px) 50vw, 360px"', 'sizes="(max-width: 760px) 100vw, 600px"')}
      <div class="blog-featured-body">
        <span class="blog-tag">{e(first["tag"])}</span>
        <h2>{e(first["title"])}</h2>
        <p>{e(first["excerpt"])}</p>
        {meta(first)}
        <span class="blog-readmore">Read the guide</span>
      </div>
    </a>

    <div class="blog-filter" role="group" aria-label="Filter posts by topic">
      <button type="button" data-filter="all" aria-pressed="true">All posts</button>
''')
    for t in used:
        out.append(f'      <button type="button" data-filter="{e(t)}" aria-pressed="false">{e(t)}</button>\n')
    out.append('    </div>\n\n    <div class="blog-grid">\n')
    for i, p in enumerate(rest):
        out.append(card(p))
        if i == 5:
            out.append(f'''      <div class="blog-book-strip blog-reveal">
        <div><strong>Ready to haul? Book online 24/7.</strong><span>Six trailers in Eagle Mountain, pickup any time, no delivery fees.</span></div>
        <a href="https://emtrailerrentals.hqrent.com/" target="_blank" rel="noopener" class="btn-cta-primary">Book Now</a>
      </div>
''')
    out.append('      <p class="blog-empty" hidden>No posts on that topic yet.</p>\n    </div>\n    <div class="blog-more-wrap"><button type="button" class="blog-more" hidden>More posts <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button></div>\n  </div>\n</main>\n')
    out.append('''<script>
(function () {
  var cards = [].slice.call(document.querySelectorAll('.blog-card'));
  var strip = document.querySelector('.blog-book-strip');
  var empty = document.querySelector('.blog-empty');
  var featured = document.querySelector('.blog-featured');
  // "New" ribbon for posts from the last 30 days
  var now = new Date();
  cards.forEach(function (c) {
    var d = new Date(c.getAttribute('data-date') + 'T12:00:00');
    if ((now - d) / 86400000 <= 30) {
      var r = document.createElement('span'); r.className = 'blog-ribbon'; r.textContent = 'New';
      c.querySelector('.blog-media').appendChild(r);
    }
  });
  // "More posts": show 9 cards at a time (all posts stay in the page for Google)
  var PAGE = 9, limit = PAGE, more = document.querySelector('.blog-more');
  function showAll() {
    cards.forEach(function (c, i) { c.hidden = i >= limit; });
    if (more) more.hidden = limit >= cards.length;
  }
  showAll();
  if (more) more.addEventListener('click', function () {
    var first = limit; limit += PAGE; showAll();
    if (cards[first]) { cards[first].classList.add('is-in'); cards[first].focus({ preventScroll: true }); }
  });
  // topic filter
  document.querySelectorAll('.blog-filter button').forEach(function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-filter'), shown = 0;
      document.querySelectorAll('.blog-filter button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      if (f === 'all') { showAll(); shown = 1; } else {
        if (more) more.hidden = true;
        cards.forEach(function (c) {
          var on = c.getAttribute('data-tag') === f;
          c.hidden = !on; if (on) { shown++; c.classList.add('is-in'); }
        });
      }
      var featOn = f === 'all' || featured.getAttribute('data-tag') === f;
      featured.style.display = featOn ? '' : 'none';
      if (strip) strip.hidden = f !== 'all';
      if (empty) empty.hidden = shown > 0 || featOn;
    });
  });
  // gentle fade-in on scroll
  var items = document.querySelectorAll('.blog-reveal');
  if (!('IntersectionObserver' in window)) { items.forEach(function (i) { i.classList.add('is-in'); }); return; }
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -40px 0px' });
  items.forEach(function (i) { io.observe(i); });
})();
</script>
''')
    out.append('<!-- BLOG:END -->\n')
    return ''.join(out)

def schema(posts):
    rows = []
    for p in posts:
        rows.append('    ' + json.dumps({
            '@type': 'BlogPosting', 'headline': p['headline'], 'url': f'{SITE}/blog/{p["slug"]}.html',
            'image': f'{SITE}/images/blog/{p["slug"]}.jpg', 'datePublished': p['date'], 'description': p['excerpt'],
        }, ensure_ascii=False, separators=(',', ':')))
    return '"blogPost":[\n' + ',\n'.join(rows) + '\n  ]'

def fail(msg):
    sys.exit('BLOG INDEX BUILD FAILED: ' + msg)


def check(posts):
    """Refuse what would publish quietly wrong rather than fail."""
    for p in posts:
        # A tag outside TAGS gets no filter button, so the post is reachable
        # only under 'All posts' -- and because the newest post is also the
        # featured card, picking any topic hides that too.
        if p['tag'] not in TAGS:
            fail('post %r has tag %r, which is not one of the filter buttons.'
                 '\n  The buttons are built from TAGS in this script: %s.'
                 '\n  Use one of those, or add the new one to TAGS, or the post shows up'
                 ' under "All posts" only.' % (p['slug'], p['tag'], ', '.join(TAGS)))
        # The card and the BlogPosting schema both point at these two files.
        # Missing, they render as broken images and a rich result whose
        # required image 404s -- and the build stays green.
        for img in ('images/blog/%s.jpg' % p['slug'], 'images/blog/%s-640.jpg' % p['slug']):
            if not os.path.exists(os.path.join(ROOT, img.replace('/', os.sep))):
                fail('post %r has no %s.'
                     '\n  Run scripts/build_blog_images.py first, or the card and the'
                     ' BlogPosting schema both point at an image that is not there.'
                     % (p['slug'], img))


def main():
    path = os.path.join(ROOT, 'templates/blog/index.html')
    # newline='' keeps the file's own line endings out of Python's hands, so
    # this script never rewrites all of them. Pinning them either way fights
    # git: this repo has core.autocrlf=true and no .gitattributes, so git
    # checks the template out with CRLF on Windows, and writing LF left it
    # reported as modified forever with an empty diff -- which quietly breaks
    # the CR/LF check this repo relies on, where a plain diff and an
    # --ignore-cr-at-eol diff have to agree.
    with open(path, encoding='utf-8', newline='') as f:
        page = f.read()
    eol = '\r\n' if '\r\n' in page else '\n'
    page = page.replace('\r\n', '\n')
    posts = sorted(json.load(open(os.path.join(ROOT, 'data/blog_posts.json'), encoding='utf-8')), key=lambda p: p['date'], reverse=True)
    check(posts)
    block = build(posts)
    # Both rewrites are checked. The old else-branch here looked for
    # '<section class="hero"', which this file has not contained since the
    # BLOG markers were introduced, so a missing marker fell through to a
    # substitution that matched nothing: the script printed success having
    # updated the schema but not the cards, leaving the page advertising
    # posts it had no cards for -- and since this file is now the source of
    # truth, the next build renders that divergence onto the live page
    # instead of overwriting it.
    page, n = re.subn(r'<!-- BLOG:START.*?<!-- BLOG:END -->\n', lambda m: block, page, flags=re.S)
    if n != 1:
        fail('found %d BLOG:START..BLOG:END blocks in templates/blog/index.html, expected 1.'
             '\n  Both markers have to be there, each on its own line, or the cards cannot'
             ' be replaced. Restore them from git.' % n)
    page, n = re.subn(r'"blogPost":\[.*?\n  \]', lambda m: schema(posts), page, count=1, flags=re.S)
    if n != 1:
        fail('could not find the "blogPost" list in the structured data of'
             ' templates/blog/index.html.'
             '\n  The cards would have been updated and the schema left stale, telling'
             ' Google about a different set of posts. Restore it from git.')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(page.replace('\n', eol))
    print(f'Rebuilt templates/blog/index.html with {len(posts)} posts. '
          f'Now run scripts/build_prices.py to put it on the page.')

if __name__ == '__main__':
    main()
