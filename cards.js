/* Fleet-card photos and specs fold, for the county and city trailer pages.
   Lifted verbatim from the homepage's inline script in templates/index.html,
   which keeps its own copy -- this file is not loaded there, so nothing is
   bound twice. Does nothing on a page with no .tc-pics. */
(function(){
  if (!document.querySelector('.tc-pics')) return;
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Cards: swipe or arrow through three photos.
  Array.prototype.forEach.call(document.querySelectorAll('.tc-pics'), function(p){
    var rail = p.querySelector('.tc-rail');
    var ds = p.querySelectorAll('.tc-dots i');
    // The browser's own lazy loading fetches photos thousands of pixels early, so
    // photos two and three are held back until this card is actually on screen.
    function wakeRail(){
      Array.prototype.forEach.call(rail.querySelectorAll('img[data-src]'), function(im){
        im.src = im.getAttribute('data-src'); im.removeAttribute('data-src');
      });
    }
    if ('IntersectionObserver' in window) {
      var seen = new IntersectionObserver(function(es){
        if (es.some(function(e){ return e.isIntersecting; })) { seen.disconnect(); wakeRail(); }
      });
      seen.observe(p);
    } else { wakeRail(); }
    function at(){ return Math.round(rail.scrollLeft / (rail.clientWidth || 1)); }
    function go(n){
      wakeRail();
      var c = rail.children.length;
      rail.scrollTo({ left: ((n + c) % c) * rail.clientWidth, behavior: still ? 'auto' : 'smooth' });
    }
    rail.addEventListener('scroll', function(){
      var n = at();
      Array.prototype.forEach.call(ds, function(d, k){ d.classList.toggle('is-on', k === n); });
    }, { passive: true });
    p.querySelector('.tc-prev').addEventListener('click', function(){ go(at() - 1); });
    p.querySelector('.tc-next').addEventListener('click', function(){ go(at() + 1); });
    rail.addEventListener('keydown', function(e){
      if (e.key === 'ArrowRight') { e.preventDefault(); go(at() + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); go(at() - 1); }
    });
  });

  // Specs and rates ship open, so they read in full without JavaScript and on
  // computers; on phones they start folded behind a tap.
  var mq = window.matchMedia && matchMedia('(max-width: 640px)');
  function fold(){
    Array.prototype.forEach.call(document.querySelectorAll('.tc-more'), function(d){ d.open = !(mq && mq.matches); });
  }
  fold();
  if (mq && mq.addEventListener) mq.addEventListener('change', fold);
})();
