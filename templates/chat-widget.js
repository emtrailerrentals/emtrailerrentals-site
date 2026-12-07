/* SOURCE file — rendered to /chat-widget.js by the price build (scripts/build_prices.py).
   Edit THIS file under templates/, never the root copy (the nightly sync overwrites it).
   This file injects three things site-wide:
     1. The mobile hamburger menu (header nav on small screens)
     2. The AI chat widget (talks to the chat API over HTTPS)
     3. Google Ads conversion tracking on booking-link clicks */
(function() {
  'use strict';

  // ── CHAT ON/OFF SWITCH ───────────────────────────────────────────
  // Set to false to hide the chat widget site-wide without deleting it.
  // The mobile menu and conversion tracking below always stay active.
  const CHAT_ENABLED = true;

  const API_URL = 'https://chat.emtrailerrentals.rent/api/chat';
  const GREETING = 'Hi! Ask me anything about our trailers, rates, or availability.';

  // ── MOBILE MENU ──────────────────────────────────────────────────
  function initMobileMenu() {
    const header = document.querySelector('.site-header');
    if (!header || document.querySelector('.menu-btn')) return;

    const btn = document.createElement('button');
    btn.className = 'menu-btn';
    btn.setAttribute('aria-label', 'Open menu');
    btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke-width="2.5" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';

    const menu = document.createElement('nav');
    menu.className = 'mobile-menu';
    menu.innerHTML =
      '<a href="/">Home</a>' +
      '<a href="/utility-trailer-rental/">Utility Trailer — ${{UTILITY_DAY}}/day</a>' +
      '<a href="/enclosed-trailer-rental/">Enclosed Trailer — ${{ENCLOSED_DAY}}/day</a>' +
      '<a href="/dump-trailer-rental/">Dump Trailer — ${{DUMP_DAY}}/day</a>' +
      '<a href="/car-hauler-rental/">Car Hauler — ${{CAR_HAULER_DAY}}/day</a>' +
      '<a href="/enclosed-car-hauler-rental/">Enclosed Car Hauler — ${{ENCLOSED_20_DAY}}/day</a>' +
      '<a href="/equipment-trailer-rental/">Equipment Trailer — ${{RAWMAX_6_DAY}}/day</a>' +
      '<a href="tel:+13852690712">Call (385) 269-0712</a>' +
      '<a class="mm-cta" href="https://emtrailerrentals.hqrent.com/" target="_blank" rel="noopener">Book Now — Open 24/7</a>';

    btn.addEventListener('click', function() {
      const open = menu.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });

    const cta = header.querySelector('.header-cta');
    header.insertBefore(btn, cta || null);
    document.body.appendChild(menu);
  }

  // ── TRAILERS DROPDOWN ──────────────────────────────
  // CSS already opens it on hover and on keyboard focus. This only keeps
  // aria-expanded honest and lets a click or tap open it on touch screens.
  function initNavDropdown() {
    document.querySelectorAll('.nav-dropdown').forEach(function(dd) {
      const toggle = dd.querySelector('.nav-dropdown-toggle');
      if (!toggle) return;
      function set(open) {
        if (open) { dd.setAttribute('data-open', ''); } else { dd.removeAttribute('data-open'); }
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      }
      toggle.addEventListener('click', function(e) {
        e.preventDefault();
        set(!dd.hasAttribute('data-open'));
      });
      dd.addEventListener('mouseenter', function() { toggle.setAttribute('aria-expanded', 'true'); });
      dd.addEventListener('mouseleave', function() { set(false); });
      dd.addEventListener('focusin', function() { toggle.setAttribute('aria-expanded', 'true'); });
      dd.addEventListener('focusout', function(e) {
        if (!dd.contains(e.relatedTarget)) set(false);
      });
      document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && dd.hasAttribute('data-open')) { set(false); toggle.blur(); }
      });
      document.addEventListener('click', function(e) {
        if (!dd.contains(e.target)) set(false);
      });
    });
  }

  // ── CHAT WIDGET CSS ──────────────────────────────────────────────
  const css = `
    #chat-toggle { position:fixed; bottom:24px; right:24px; width:60px; height:60px; border-radius:50%; background:var(--orange,#E8B923); color:var(--navy,#1a2f4a); border:none; cursor:pointer; box-shadow:0 4px 18px rgba(232,185,35,0.45); z-index:9998; display:flex; align-items:center; justify-content:center; transition:transform 0.2s; }
    #chat-toggle:hover { transform:scale(1.08); }
    #chat-toggle svg { width:28px; height:28px; }

    #chat-window { display:none; position:fixed; bottom:100px; right:24px; width:370px; height:520px; background:white; border-radius:16px; box-shadow:0 8px 40px rgba(0,0,0,0.18); flex-direction:column; overflow:hidden; z-index:9999; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; }
    #chat-window.open { display:flex; }

    #chat-header { background:linear-gradient(135deg,var(--navy,#1a2f4a),var(--navy-light,#1e3a5f)); color:white; padding:14px 16px; font-weight:800; font-size:15px; display:flex; align-items:center; justify-content:space-between; gap:10px; }
    #chat-close { background:none; border:none; color:rgba(255,255,255,0.75); font-size:22px; cursor:pointer; line-height:1; padding:0 2px; }
    #chat-close:hover { color:white; }

    #chat-messages { flex:1; padding:16px 14px; overflow-y:auto; background:#F5F5F7; display:flex; flex-direction:column; gap:10px; }
    #chat-messages::-webkit-scrollbar { width:4px; }
    #chat-messages::-webkit-scrollbar-track { background:#f1f5f9; }
    #chat-messages::-webkit-scrollbar-thumb { background:#cbd5e1; border-radius:2px; }

    .tc-msg { max-width:80%; padding:10px 14px; border-radius:12px; font-size:14px; line-height:1.45; white-space:pre-wrap; overflow-wrap:break-word; }
    .tc-msg.user { align-self:flex-end; background:var(--navy,#1a2f4a); color:white; border-bottom-right-radius:3px; }
    .tc-msg.bot { align-self:flex-start; background:white; color:#1e293b; border:1px solid #e2e8f0; border-bottom-left-radius:3px; }

    .tc-typing { display:flex; gap:4px; align-items:center; align-self:flex-start; background:white; border:1px solid #e2e8f0; border-radius:12px; border-bottom-left-radius:3px; padding:13px 14px; }
    .tc-typing span { width:7px; height:7px; background:#94a3b8; border-radius:50%; animation:tc-bounce 1.2s infinite; }
    .tc-typing span:nth-child(2) { animation-delay:0.2s; }
    .tc-typing span:nth-child(3) { animation-delay:0.4s; }
    @keyframes tc-bounce { 0%,80%,100%{transform:translateY(0);} 40%{transform:translateY(-6px);} }

    #chat-inputbar { padding:12px; border-top:1px solid #e2e8f0; display:flex; gap:8px; background:white; }
    #chat-input { flex:1; min-width:0; padding:11px 13px; border:1.5px solid #e2e8f0; border-radius:10px; font-size:16px; outline:none; font-family:inherit; color:#1e293b; }
    #chat-input:focus { border-color:var(--orange,#E8B923); }
    #send-btn { background:var(--orange,#E8B923); color:var(--navy,#1a2f4a); border:none; border-radius:10px; padding:0 18px; font-weight:800; font-size:14px; cursor:pointer; font-family:inherit; transition:background 0.15s; }
    #send-btn:hover { background:var(--orange-hover,#CBA017); }
    #send-btn:disabled { opacity:0.55; cursor:default; }

    @media(max-width:480px){ #chat-window { width:calc(100vw - 24px); right:12px; } }
    @media(max-width:640px){
      /* clear the .sticky-mobile Book Now bar */
      #chat-toggle { bottom:80px; }
      #chat-window { bottom:146px; height:min(520px, calc(100vh - 160px)); }
    }
  `;

  // ── CHAT WIDGET ──────────────────────────────────────────────────
  let chatWindow, messagesDiv, input, sendBtn;
  let history = [];
  let sending = false;
  let greeted = false;

  function addMessage(text, isUser) {
    const div = document.createElement('div');
    div.className = 'tc-msg ' + (isUser ? 'user' : 'bot');
    div.textContent = text;
    messagesDiv.appendChild(div);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    return div;
  }

  function showTyping() {
    const div = document.createElement('div');
    div.className = 'tc-typing';
    div.innerHTML = '<span></span><span></span><span></span>';
    messagesDiv.appendChild(div);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    return div;
  }

  async function sendMessage() {
    const message = input.value.trim();
    if (!message || sending) return;

    addMessage(message, true);
    history.push({ role: 'user', content: message });
    input.value = '';
    sending = true;
    sendBtn.disabled = true;
    const typing = showTyping();

    try {
      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, history })
      });
      const data = await res.json();
      if (!res.ok || typeof data.reply !== 'string') throw new Error('bad response');
      typing.remove();
      // display without markdown bold markers; keep the original in history
      addMessage(data.reply.replace(/\*\*/g, ''), false);
      history.push({ role: 'assistant', content: data.reply });
    } catch (err) {
      typing.remove();
      addMessage('Sorry, I had trouble connecting. Please try again.', false);
    } finally {
      sending = false;
      sendBtn.disabled = false;
      input.focus();
    }
  }

  function toggleChat(forceClose) {
    let open;
    if (forceClose) {
      chatWindow.classList.remove('open');
      open = false;
    } else {
      open = chatWindow.classList.toggle('open');
    }
    if (open && !greeted) {
      greeted = true;
      addMessage(GREETING, false);
    }
    if (open) input.focus();
  }

  // ── PHOTO LIGHTBOX ───────────────────────────────────────────────
  // Click/tap a main gallery photo to view it full-screen. Injects its OWN
  // <style> and is initialised ABOVE the CHAT_ENABLED guard on purpose, so
  // switching the chat off never takes the lightbox (or the menu) with it.
  const lightboxCss = `
    .gallery-main, .photo-gallery-main { cursor: zoom-in; transition: transform 0.18s ease, box-shadow 0.18s ease; }
    .gallery-main:hover, .photo-gallery-main:hover { transform: scale(1.01); box-shadow: 0 8px 28px rgba(16,24,40,0.18); }
    #em-lb { position: fixed; inset: 0; background: rgba(15,26,44,0.94); z-index: 10000; display: none; align-items: center; justify-content: center; }
    #em-lb.open { display: flex; }
    #em-lb img { max-width: 92vw; max-height: 86vh; object-fit: contain; border-radius: 10px; box-shadow: 0 12px 48px rgba(0,0,0,0.5); }
    .em-lb-btn { position: absolute; background: rgba(255,255,255,0.14); color: #fff; border: none; border-radius: 50%; width: 44px; height: 44px; font-size: 24px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; }
    .em-lb-btn:hover { background: rgba(255,255,255,0.28); }
    #em-lb-close { top: 16px; right: 16px; }
    #em-lb-prev { left: 16px; top: 50%; transform: translateY(-50%); }
    #em-lb-next { right: 16px; top: 50%; transform: translateY(-50%); }
    #em-lb-count { position: absolute; bottom: 18px; left: 50%; transform: translateX(-50%); color: rgba(255,255,255,0.85); font-size: 13px; font-weight: 600; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
    @media(max-width:560px){ #em-lb img { max-width: 96vw; max-height: 78vh; } .em-lb-btn { width: 38px; height: 38px; font-size: 20px; } }
  `;

  function initLightbox() {
    const mains = document.querySelectorAll('.gallery-main, .photo-gallery-main');
    if (!mains.length) return;

    const style = document.createElement('style');
    style.textContent = lightboxCss;
    document.head.appendChild(style);

    const box = document.createElement('div');
    box.id = 'em-lb';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-label', 'Photo viewer');
    box.innerHTML =
      '<img alt="">' +
      '<button class="em-lb-btn" id="em-lb-close" aria-label="Close photo viewer">&times;</button>' +
      '<button class="em-lb-btn" id="em-lb-prev" aria-label="Previous photo">&#8249;</button>' +
      '<button class="em-lb-btn" id="em-lb-next" aria-label="Next photo">&#8250;</button>' +
      '<div id="em-lb-count"></div>';
    document.body.appendChild(box);

    const lbImg = box.querySelector('img');
    const prevBtn = box.querySelector('#em-lb-prev');
    const nextBtn = box.querySelector('#em-lb-next');
    const countEl = box.querySelector('#em-lb-count');
    let photos = [], idx = 0, lastFocus = null;

    function show(i) {
      idx = (i + photos.length) % photos.length;
      lbImg.src = photos[idx].src;
      lbImg.alt = photos[idx].alt || 'Trailer photo';
      countEl.textContent = photos.length > 1 ? (idx + 1) + ' / ' + photos.length : '';
      const many = photos.length > 1;
      prevBtn.style.display = many ? 'flex' : 'none';
      nextBtn.style.display = many ? 'flex' : 'none';
    }

    function open(list, start) {
      photos = list; lastFocus = document.activeElement;
      show(start);
      box.classList.add('open');
      document.body.style.overflow = 'hidden';
      box.querySelector('#em-lb-close').focus();
    }

    function close() {
      box.classList.remove('open');
      document.body.style.overflow = '';
      if (lastFocus && lastFocus.focus) lastFocus.focus();
    }

    // Build each gallery's photo list from its sibling thumb strip.
    mains.forEach(function (main) {
      main.addEventListener('click', function () {
        const scope = main.closest('.gallery-card, .photo-gallery-wrap, .panel') || document;
        const thumbs = scope.querySelectorAll('[data-full]');
        let list = [];
        thumbs.forEach(function (t) { list.push({ src: t.dataset.full, alt: t.alt }); });
        if (!list.length) list = [{ src: main.getAttribute('src'), alt: main.alt }];
        const cur = main.getAttribute('src');
        let start = 0;
        for (let i = 0; i < list.length; i++) { if (list[i].src === cur) { start = i; break; } }
        open(list, start);
      });
    });

    box.querySelector('#em-lb-close').addEventListener('click', close);
    prevBtn.addEventListener('click', function (e) { e.stopPropagation(); show(idx - 1); });
    nextBtn.addEventListener('click', function (e) { e.stopPropagation(); show(idx + 1); });
    box.addEventListener('click', function (e) { if (e.target === box) close(); });
    document.addEventListener('keydown', function (e) {
      if (!box.classList.contains('open')) return;
      if (e.key === 'Escape') close();
      else if (e.key === 'ArrowLeft') show(idx - 1);
      else if (e.key === 'ArrowRight') show(idx + 1);
    });
  }

  function init() {
    initMobileMenu();
    initNavDropdown();
    initLightbox();

    if (!CHAT_ENABLED) return; // chat disabled — skip injecting the widget

    const style = document.createElement('style');
    style.textContent = css;
    document.head.appendChild(style);

    const wrap = document.createElement('div');
    wrap.id = 'trailer-chat-widget';
    wrap.innerHTML =
      '<button id="chat-toggle" aria-label="Open chat">' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>' +
      '</button>' +
      '<div id="chat-window" role="dialog" aria-label="Chat with Eagle Mountain Trailer Rental">' +
        '<div id="chat-header">' +
          '<span>Eagle Mountain Trailer Rental</span>' +
          '<button id="chat-close" aria-label="Close chat">&times;</button>' +
        '</div>' +
        '<div id="chat-messages"></div>' +
        '<div id="chat-inputbar">' +
          '<input id="chat-input" type="text" placeholder="Ask about trailers..." autocomplete="off">' +
          '<button id="send-btn">Send</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(wrap);

    chatWindow = document.getElementById('chat-window');
    messagesDiv = document.getElementById('chat-messages');
    input = document.getElementById('chat-input');
    sendBtn = document.getElementById('send-btn');

    document.getElementById('chat-toggle').addEventListener('click', function() { toggleChat(); });
    document.getElementById('chat-close').addEventListener('click', function() { toggleChat(true); });
    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keydown', function(e) {
      if (e.key === 'Enter') sendMessage();
    });
  }

  // Init on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // ── SITE-WIDE BOOK-NOW CONVERSION TRACKING ───────────────────────
  // Any click on a link to the booking system fires the matching trailer
  // conversion. Links with their own inline onclick handlers (landing-page
  // calculator buttons) are skipped to avoid double-counting.
  // The 8.5x20 enclosed car hauler shares the /enclosed-trailer/ path with the 24ft,
  // so match its booking id first, and its page path for generic Book Online links.
  const BOOK_CONV = [
    { match: 'enclosed-trailer/d9586049', send_to: 'AW-18032854621/ZXi4CJbzgLEdEN2M3pZD', value: {{ENCLOSED_20_DAY_RAW}} },
    { match: 'car-hauler-trailers/6dc475ce', send_to: 'AW-18032854621/FTsOCJnzgLEdEN2M3pZD', value: {{RAWMAX_6_DAY_RAW}} },
    { match: 'equipment-trailer', send_to: 'AW-18032854621/FTsOCJnzgLEdEN2M3pZD', value: {{RAWMAX_6_DAY_RAW}} },
    { match: 'enclosed-car-hauler', send_to: 'AW-18032854621/ZXi4CJbzgLEdEN2M3pZD', value: {{ENCLOSED_20_DAY_RAW}} },
    { match: 'utility-trailer',  send_to: 'AW-18032854621/W79jCOqx-bscEN2M3pZD', value: {{UTILITY_DAY_RAW}} },
    { match: 'dump-trailer',     send_to: 'AW-18032854621/Xd8WCP2--bscEN2M3pZD', value: {{DUMP_DAY_RAW}} },
    { match: 'enclosed-trailer', send_to: 'AW-18032854621/5MEtCIC_-bscEN2M3pZD', value: {{ENCLOSED_DAY_RAW}} },
    { match: 'car-hauler',       send_to: 'AW-18032854621/HAOjCJmKscwcEN2M3pZD', value: {{CAR_HAULER_DAY_RAW}} },
    // Last, so it only catches a generic Book Now that matched no trailer: the
    // Utah County page is an ad destination whose CTAs all point at the HQRent
    // root. $80 is a fixed midpoint of the day rates, not any one trailer's price.
    { match: 'trailer-rental-utah-county', send_to: 'AW-18032854621/S-CZCJO5uLEdEN2M3pZD', value: 80 }
  ];
  document.addEventListener('click', function (e) {
    const a = e.target && e.target.closest ? e.target.closest('a[href*="emtrailerrentals.hqrent.com"]') : null;
    if (!a || a.getAttribute('onclick') || typeof gtag !== 'function') return;
    const href = a.getAttribute('href') || '';
    // Match trailer from the booking URL; fall back to the page we're on.
    const hay = href.indexOf('hqrent.com/') !== -1 && href.split('hqrent.com/')[1] ? href : location.pathname;
    for (const c of BOOK_CONV) {
      if (hay.indexOf(c.match) !== -1) {
        gtag('event', 'conversion', { 'send_to': c.send_to, 'value': c.value, 'currency': 'USD' });
        return;
      }
    }
  }, true);

  // ── GA4: BOOKING, PHONE AND EMAIL TAPS ───────────────────────────
  // Sends every booking-link, phone and email tap to Google Analytics,
  // which records the page it happened on. Unlike the Ads conversions
  // above, this also counts the generic Book Now links and landing-page
  // buttons with their own onclick. send_to keeps these events out of
  // Google Ads.
  const GA4_ID = 'G-WFGVJC7784';
  const GA4_TRAILERS = [
    ['enclosed-trailer/d9586049', 'enclosed-20'],
    ['car-hauler-trailers/6dc475ce', 'rawmax-6'],
    ['equipment-trailer', 'rawmax-6'],
    ['enclosed-car-hauler', 'enclosed-20'],
    ['utility-trailer', 'utility-trailer'],
    ['dump-trailer', 'dump-trailer'],
    ['enclosed-trailer', 'enclosed-trailer'],
    ['car-hauler', 'car-hauler']
  ];
  document.addEventListener('click', function (e) {
    const a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || typeof gtag !== 'function') return;
    const href = a.getAttribute('href') || '';
    const text = (a.innerText || a.textContent || '').trim().slice(0, 100);
    if (href.indexOf('emtrailerrentals.hqrent.com') !== -1) {
      const hay = href.split('hqrent.com/')[1] ? href : location.pathname;
      let trailer = 'general';
      for (const t of GA4_TRAILERS) {
        if (hay.indexOf(t[0]) !== -1) { trailer = t[1]; break; }
      }
      gtag('event', 'book_click', { send_to: GA4_ID, trailer_type: trailer, link_text: text, link_url: href });
    } else if (href.indexOf('search.google.com/local/writereview') !== -1) {
      gtag('event', 'review_click', { send_to: GA4_ID, link_text: text });
    } else if (href.indexOf('tel:') === 0) {
      gtag('event', 'phone_click', { send_to: GA4_ID, link_text: text });
    } else if (href.indexOf('mailto:') === 0) {
      gtag('event', 'email_click', { send_to: GA4_ID, link_text: text });
    }
  }, true);
})();
