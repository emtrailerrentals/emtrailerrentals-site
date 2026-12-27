/* "I need to haul" trailer chooser, for any page with a fleet grid.

   The load list and its wording are lifted verbatim from the homepage's inline
   copy that used to live in templates/index.html; the homepage now loads this
   file instead, so there is one copy of this behaviour rather than two.

   The trailers themselves are not listed here. Each card carries data-key and
   data-hauls, written by scripts/trailer_cards.py out of data/trailers.json,
   so adding a trailer to the manifest is enough for it to appear in the
   chooser. Only the tip prose below, which names trailers in words, is still
   written by hand.

   Needs only an empty <div class="pk-hl"></div> placed just before the grid.
   All of its styling, light and dark, is already in css/style.css and
   css/dark.css, which every page loads. */
(function(){
  var mount = document.querySelector('.pk-hl');
  if (!mount) return;
  // The grid sits beside the mount point; the homepage nests it under #trailers.
  var grid = (mount.parentElement && mount.parentElement.querySelector('.card-grid-3'))
             || document.querySelector('#trailers .card-grid-3');
  if (!grid) return;

  var LOADS = [
    { id:'move',    label:'Furniture or a move',
      tip:'<strong>Go enclosed to keep it dry and locked.</strong> The 24ft trailer holds a full household move, and the 20ft enclosed car hauler works as a moving trailer too. For a few big pieces on a dry day, the open utility trailer is the lowest-cost pick.' },
    { id:'vehicle', label:'A car or truck',
      tip:'<strong>The 22ft car hauler and the 14k equipment trailer</strong> take cars and trucks on an open deck with slide-out ramps. To keep it out of the weather and out of sight, take the 20ft enclosed car hauler or the 24ft enclosed trailer.' },
    { id:'junk',    label:'Demo debris or junk',
      tip:'<strong>The 14k dump trailer</strong> carries 9,800 lb and tips it out at the dump, so there is no shoveling. Concrete chunks and large rocks are fine if you load them by hand. Dropping them in with a skid steer or excavator damages the floor.' },
    { id:'yard',    label:'Gravel, mulch or brush',
      tip:'<strong>Dirt, gravel and rock get heavy fast,</strong> so take the dump trailer and let it unload itself. For mulch, plants or sod, the open utility trailer (1,945 lb payload) is the lower-cost pick.' },
    { id:'atv',     label:'An ATV or side-by-side',
      tip:'<strong>The utility trailer\u2019s ramp</strong> fits most ATVs, dirt bikes and side-by-sides under 60 inches wide. For a wider UTV or more than one machine, take the 22ft car hauler. To keep them out of the weather, take the 24ft enclosed trailer or the 20ft enclosed car hauler.' },
    { id:'machine', label:'A skid steer or tractor',
      tip:'<strong>Skid steers, mini excavators and compact tractors</strong> go on the 14k equipment trailer: 10,200 lb payload, dovetail ramps and a winch. Plan on a 3/4-ton truck with a brake controller. The car hauler and the dump trailer also work for lighter machines.' }
  ];

  // Which trailer each card is, and what it is good for, are stamped on the
  // card itself by scripts/trailer_cards.py from data/trailers.json. Reading
  // them here is what lets a trailer added to the manifest show up in the
  // chooser with no change to this file. data-hauls is a space-separated list
  // of load:rank, rank 1 being the one to offer first.
  var cards = Array.prototype.slice.call(grid.querySelectorAll('.trailer-card-full[data-key]'));
  if (!cards.length) return;

  // -1 when this card is not offered for that load.
  function rankOf(card, loadId){
    if (!loadId) return -1;
    var pairs = (card.getAttribute('data-hauls') || '').split(' ');
    for (var i = 0; i < pairs.length; i++) {
      var bits = pairs[i].split(':');
      if (bits[0] === loadId) return parseInt(bits[1], 10);
    }
    return -1;
  }

  var hint = 'Tap what you are hauling and the trailers that fit will light up.';
  mount.innerHTML = '<p class="pk-ask">I need to haul\u2026</p><div class="pk-chips" role="group" aria-label="What are you hauling?">'
    + LOADS.map(function(l){ return '<button type="button" class="pk-chip" data-load="'+l.id+'" aria-pressed="false">'+l.label+'</button>'; }).join('')
    + '</div><p class="pk-tip" aria-live="polite">'+hint+'</p>';
  var tip = mount.querySelector('.pk-tip');
  function pick(id){
    var load = null; LOADS.forEach(function(l){ if (l.id===id) load=l; });
    mount.querySelectorAll('.pk-chip').forEach(function(b){ b.setAttribute('aria-pressed', String(!!load && b.getAttribute('data-load')===id)); });
    // Only dim the others if something actually matched. Otherwise a load that
    // nothing fits -- say the one trailer that suited it has been sold and taken
    // out of the manifest -- greys out the whole fleet under a tip that still
    // names a trailer by hand, and the only way back is Show all trailers.
    var anyMatch = false;
    cards.forEach(function(c){ if (rankOf(c, load && load.id) > 0) anyMatch = true; });
    grid.classList.toggle('pk-on', !!load && anyMatch);
    tip.classList.toggle('is-set', !!load);
    tip.innerHTML = load ? load.tip + ' <button type="button" class="pk-clear">Show all trailers</button>' : hint;
    cards.forEach(function(c){
      var rank = rankOf(c, load && load.id);
      c.classList.toggle('is-match', rank > 0);
      c.style.order = '';
    });
    // Move the cards in the page itself, not only on screen. CSS `order` slides
    // them about visually but leaves the keyboard tabbing through the original
    // sequence, so what the eye sees and what Tab follows drift apart. Cards that
    // do not fit keep their own relative order behind the ones that do, and with
    // nothing picked every card sorts back to where it started.
    function seat(c){
      var r = rankOf(c, load && load.id);
      return r > 0 ? r : 100 + cards.indexOf(c);
    }
    cards.slice().sort(function(a, b){ return seat(a) - seat(b); })
      .forEach(function(c){ grid.appendChild(c); });
    // Taking a card out of the page and putting it back scrolls its photo rail
    // right back to the first photo -- but the browser fires no scroll event for
    // that, and cards.js only repaints the little dots when one arrives. So the
    // photo would jump back to the first while the dot stayed lit on whichever
    // one you had swiped to. Telling each rail it scrolled makes cards.js read
    // the real position again, whatever the browser left it at.
    cards.forEach(function(c){
      var rail = c.querySelector('.tc-rail');
      if (rail) rail.dispatchEvent(new Event('scroll'));
    });
  }
  mount.addEventListener('click', function(e){
    if (e.target.closest('.pk-clear')) {
      // This button is destroyed by the tip rewrite inside pick(), so note where
      // the keyboard should land before it goes. Without this the browser drops
      // focus on <body> and the next Tab restarts from the logo. Same bug that
      // was fixed for the reviews Load more / Show less buttons in 6c8fbf8.
      var pressed = mount.querySelector('.pk-chip[aria-pressed="true"]');
      pick(null);
      if (pressed) pressed.focus();
      return;
    }
    var c = e.target.closest('.pk-chip');
    if (c) pick(c.getAttribute('aria-pressed')==='true' ? null : c.getAttribute('data-load'));
  });
})();
