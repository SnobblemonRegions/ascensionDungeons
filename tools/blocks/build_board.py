#!/usr/bin/env python3
"""Builds the block-design board: one self-contained HTML page (textures and fonts embedded) from the generated block sets.
Usage: python build_board.py <design dir>   (reads sets.json, textures/ and fonts/, writes index.html)"""
import base64
import json
import os
import sys


def b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode('ascii')


def main(base):
    sets = json.load(open(os.path.join(base, 'sets.json'), encoding='utf-8'))
    for t in sets['types']:
        for b in t['blocks']:
            b['png'] = 'data:image/png;base64,' + b64(os.path.join(base, 'textures', t['id'], b['role'] + '.png'))
    for b in sets['shared']:
        b['png'] = 'data:image/png;base64,' + b64(os.path.join(base, 'textures', 'shared', b['role'] + '.png'))
    fonts = ''
    for fam, wt, fn in (('Big Shoulders Display', 800, 'BigShouldersDisplay-800.woff2'), ('Special Elite', 400, 'SpecialElite-400.woff2'),
                        ('Atkinson Hyperlegible', 400, 'AtkinsonHyperlegible-400.woff2'), ('Atkinson Hyperlegible', 700, 'AtkinsonHyperlegible-700.woff2')):
        fonts += "@font-face{font-family:'%s';font-weight:%d;font-style:normal;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}\n" % (fam, wt, b64(os.path.join(base, 'fonts', fn)))
    html = TEMPLATE.replace('/*FONTS*/', fonts).replace('__DATA__', json.dumps(sets, ensure_ascii=False).replace('</', '<\\/'))
    out = os.path.join(base, 'index.html')
    open(out, 'w', encoding='utf-8').write(html)
    print('wrote', out, round(len(html) / 1024), 'KB')


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dungeon Block Sets</title>
<style>
/*FONTS*/
:root{
  color-scheme:dark;
  --ground:#090b0c; --chest:#2c3b44; --chest-hi:#3b4d58; --chest-lo:#1c272d; --edge:#0f1619;
  --felt:#0c0e0f; --felt-hi:#171c1f; --felt-line:#252c30;
  --brass:#b99a4d; --brass-hi:#e2c675; --brass-lo:#6e5c2b;
  --card:#e4ebee; --ink:#182126; --text:#d9e2e6; --muted:#9db0ba; --focus:#f3d77f;
  --display:'Big Shoulders Display','Arial Narrow',sans-serif; --typed:'Special Elite','Courier New',monospace; --ui:'Atkinson Hyperlegible',system-ui,sans-serif;
  --cell:96px; --lit:1;
}
*{box-sizing:border-box}
html{scrollbar-color:#46585f var(--ground)}
::selection{background:var(--brass);color:#1a1405}
body{margin:0;background:radial-gradient(1400px 800px at 25% -10%,#131b1e,var(--ground) 70%) fixed;color:var(--text);font:400 1rem/1.5 var(--ui);
  padding:max(16px,env(safe-area-inset-top)) max(16px,env(safe-area-inset-right)) max(24px,env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));min-height:100dvh}
:focus-visible{outline:3px solid var(--focus);outline-offset:3px;border-radius:4px}
button{font:inherit;color:inherit}
h1,h2,h3,p{margin:0}
.chest{max-width:1480px;margin:0 auto;padding:18px;border-radius:12px;
  background:linear-gradient(180deg,var(--chest-hi),var(--chest) 3%,var(--chest-lo));
  box-shadow:0 34px 70px rgba(0,0,0,.6),0 6px 16px rgba(0,0,0,.4),inset 0 1px 0 rgba(255,255,255,.08),inset 0 0 0 1px var(--edge);display:grid;gap:18px;position:relative}
.chest::before{content:"";position:absolute;inset:0;pointer-events:none;border-radius:12px;background:radial-gradient(circle at 11px 11px,#93a8b3 0 2px,#0e1518 2.6px 4px,transparent 4.6px) left top/22px 22px no-repeat,radial-gradient(circle at 11px 11px,#93a8b3 0 2px,#0e1518 2.6px 4px,transparent 4.6px) right top/22px 22px no-repeat,radial-gradient(circle at 11px 11px,#93a8b3 0 2px,#0e1518 2.6px 4px,transparent 4.6px) left bottom/22px 22px no-repeat,radial-gradient(circle at 11px 11px,#93a8b3 0 2px,#0e1518 2.6px 4px,transparent 4.6px) right bottom/22px 22px no-repeat}

/* the stamped plate and the switches on the frame */
.top{display:flex;flex-wrap:wrap;gap:18px 28px;align-items:flex-end;justify-content:space-between}
.plate{background:linear-gradient(180deg,#d6dee2,#aab8c0);color:var(--ink);border-radius:6px;padding:14px 22px 16px;
  box-shadow:inset 0 1px 0 #fff,inset 0 -2px 3px rgba(0,0,0,.25),0 10px 20px rgba(0,0,0,.4);max-width:44rem}
.plate h1{font:800 clamp(2.4rem,5.2vw,4.6rem)/.92 var(--display);text-transform:uppercase;letter-spacing:.015em;text-wrap:balance;text-shadow:0 1px 0 rgba(255,255,255,.55)}
.plate p{margin-top:8px;font:400 .95rem/1.45 var(--ui);max-width:60ch;color:#26323a}
.switches .note{flex-basis:100%;margin:0;font:400 .85rem/1.35 var(--ui);color:var(--muted);max-width:44ch}
.switches{display:flex;flex-wrap:wrap;gap:14px;flex:0 1 30rem;background:var(--felt);padding:12px 14px;border-radius:8px;box-shadow:inset 0 2px 6px rgba(0,0,0,.7),0 1px 0 rgba(255,255,255,.07)}
fieldset{border:0;margin:0;padding:0;min-width:0}
legend{font:400 .84rem/1 var(--typed);color:var(--muted);padding:0;margin-bottom:7px;letter-spacing:.04em}
.seg{display:flex;border-radius:6px;overflow:hidden;box-shadow:0 0 0 1px #3a474e}
.seg label{position:relative;cursor:pointer}
.seg input{position:absolute;opacity:0;inset:0;margin:0;cursor:pointer}
.seg span{display:block;padding:9px 13px;font:700 .86rem/1.1 var(--ui);background:#192024;color:var(--muted);white-space:nowrap;min-width:3.2rem;text-align:center}
.seg label+label span{border-left:1px solid #2c363c}
.seg input:checked+span{background:var(--brass);color:#1a1405}
.seg input:focus-visible+span{outline:3px solid var(--focus);outline-offset:-3px}
.seg label:hover input:not(:checked)+span{background:#222c31;color:var(--text)}

/* the body: the pulled drawer, and the fronts */
.body{display:grid;grid-template-columns:minmax(0,1fr);gap:20px;align-items:start}
@media (min-width:1040px){.body{grid-template-columns:minmax(340px,31rem) minmax(0,1fr)}}
.drawer{background:var(--chest-lo);border-radius:8px;border-inline:6px solid #4a5c66;box-shadow:inset 0 0 0 1px var(--edge),0 18px 34px rgba(0,0,0,.45);overflow:hidden}
@media (min-width:1040px){.drawer{position:sticky;top:16px;max-height:calc(100dvh - 32px);overflow:auto;overscroll-behavior:contain}}
.drawer.pulled{animation:pull .55s cubic-bezier(.16,1,.3,1)}
@keyframes pull{from{clip-path:inset(0 0 100% 0);transform:translateY(-10px)}to{clip-path:inset(0);transform:none}}
.face{padding:12px 12px 14px;background:linear-gradient(180deg,var(--chest-hi),var(--chest));border-bottom:1px solid var(--edge);position:relative}
.card{border:4px solid transparent;border-radius:4px;color:var(--ink);font-family:var(--typed);padding:9px 12px 10px;background:linear-gradient(var(--card),var(--card)) padding-box,linear-gradient(180deg,var(--brass-hi),var(--brass) 40%,var(--brass-lo)) border-box;box-shadow:0 4px 10px rgba(0,0,0,.4)}
.card h2{font:800 clamp(1.9rem,3.4vw,2.6rem)/.95 var(--display);text-transform:uppercase;letter-spacing:.015em}
.card .dg{font-size:.95rem;margin-top:3px}
.card .st{font-size:.84rem;margin-top:7px;padding-top:6px;border-top:1px dashed rgba(0,0,0,.35);line-height:1.35}
.pull{display:block;margin:12px auto 0;flex:none;width:84px;height:12px;border-radius:7px;background:linear-gradient(180deg,var(--brass-hi),var(--brass-lo));box-shadow:0 4px 8px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.5)}
.felt{background:var(--felt);padding:14px 14px 16px;display:grid;gap:16px;box-shadow:inset 0 10px 18px rgba(0,0,0,.65)}
.loupe{display:grid;grid-template-columns:auto 1fr;gap:14px;align-items:center}
.loupe .big{width:144px;height:144px;border-radius:4px;box-shadow:0 0 0 3px #232b2f,0 6px 14px rgba(0,0,0,.6)}
.loupe b{font:800 1.35rem/1 var(--display);text-transform:uppercase;letter-spacing:.02em;display:block}
.loupe small{font:400 .88rem/1.3 var(--typed);color:var(--muted);display:block;margin-top:4px}
.loupe p{font-size:.9rem;color:var(--muted);margin-top:8px;max-width:34ch}
.lang{font-size:.98rem;max-width:62ch}
.lang strong{color:var(--brass-hi);font-weight:700}
.tray{background:var(--felt-hi);border-radius:6px;padding:10px 10px 12px;box-shadow:inset 0 2px 8px rgba(0,0,0,.7),0 0 0 1px var(--felt-line)}
.tray h3{font:400 .86rem/1.2 var(--typed);color:var(--muted);letter-spacing:.04em;margin-bottom:9px}
.row{display:flex;flex-wrap:wrap;gap:10px 8px}
.spec{width:var(--cell);margin:0}
.cell{display:block;position:relative;width:var(--cell);height:var(--cell);padding:0;border:0;background:#000;cursor:pointer;border-radius:3px;
  box-shadow:0 0 0 2px #2b363c,0 5px 10px rgba(0,0,0,.55);overflow:hidden}
.cell:hover{box-shadow:0 0 0 2px var(--brass),0 5px 10px rgba(0,0,0,.55)}
.cell[aria-pressed=true]{box-shadow:0 0 0 3px var(--brass-hi),0 5px 10px rgba(0,0,0,.55)}
.px{display:block;width:100%;height:100%;background-repeat:repeat;background-size:var(--cell) var(--cell);image-rendering:pixelated;filter:brightness(var(--lit))}
.chest[data-repeat="3"] .px{background-size:calc(var(--cell) / 3) calc(var(--cell) / 3)}
.cell::after{content:"";position:absolute;inset:0;pointer-events:none;mix-blend-mode:multiply;background:none}
.chest[data-light="4"] .cell::after{background:radial-gradient(circle at 28% 22%,rgba(255,196,120,.0) 0,rgba(255,170,90,.0) 30%,rgba(0,0,0,.62) 100%)}
.cell[data-emissive] .px,.big[data-emissive]{filter:none}
.spec figcaption{margin-top:6px;font:400 .84rem/1.25 var(--typed);color:var(--text)}
.spec figcaption i{display:block;font:400 .8rem/1.25 var(--ui);color:var(--muted)}

/* the fronts */
.fronts li{display:flex;flex-direction:column}
.fronts li::after{content:"";display:block;height:7px;margin:7px 10px 0;border-radius:4px;background:linear-gradient(180deg,#0f1619,#2c3a42 55%,#0f1619);box-shadow:inset 0 1px 0 rgba(255,255,255,.08)}
.fronts li.shelf{grid-column:span 3}
.fronts li.shelf .sw{flex-wrap:wrap}
.fronts{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}
.front{display:flex;flex-direction:column;justify-content:space-between;width:100%;text-align:left;cursor:pointer;border:0;border-radius:6px;padding:10px 10px 12px;
  background:linear-gradient(180deg,var(--chest-hi),#32434d);box-shadow:inset 0 1px 0 rgba(255,255,255,.1),inset 0 0 0 1px var(--edge),0 10px 18px rgba(0,0,0,.4);
  transition:transform .35s cubic-bezier(.16,1,.3,1),box-shadow .35s cubic-bezier(.16,1,.3,1)}
.front:hover{transform:translateY(-3px);box-shadow:inset 0 1px 0 rgba(255,255,255,.12),inset 0 0 0 1px var(--edge),0 16px 24px rgba(0,0,0,.45)}
.front .card{padding:7px 9px 9px}
.front .card b{display:block;font:800 1.45rem/.95 var(--display);text-transform:uppercase;letter-spacing:.015em}
.front .card span.d{display:block;font-size:.86rem;line-height:1.2;margin-top:3px}
.sw{display:flex;gap:3px;margin-top:8px}
.sw i{width:48px;height:48px;flex:none;background-size:48px 48px;image-rendering:pixelated;box-shadow:0 0 0 1px rgba(0,0,0,.45)}
.front .tag{display:inline-block;font:400 .8rem/1 var(--typed);margin-top:7px;padding:4px 7px;border-radius:2px;background:#cdd8dd;color:#1d272c}
.front .tag.pilot{background:var(--brass);color:#1a1405}
.front[aria-current=true]{background:linear-gradient(180deg,#1a2328,#222d33);box-shadow:inset 0 6px 14px rgba(0,0,0,.7),inset 0 0 0 2px var(--brass);transform:none}
.front[aria-current=true] .pull{background:#2a343a;box-shadow:inset 0 2px 4px rgba(0,0,0,.7)}
.front .tag.open{background:var(--brass-hi);color:#1a1405}

.foot{display:grid;gap:10px 28px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));background:var(--felt);border-radius:8px;padding:14px 18px;box-shadow:inset 0 2px 6px rgba(0,0,0,.6)}
.foot p{font-size:.9rem;color:var(--muted)}
.foot b{color:var(--text);font-weight:700}
@media (max-width:1039px){.fronts li.shelf{grid-column:1/-1}}
@media (max-width:560px){.loupe{grid-template-columns:1fr;justify-items:start}.fronts{grid-template-columns:repeat(auto-fill,minmax(172px,1fr));gap:12px}.sw i{width:32px;height:32px;background-size:32px 32px}}
@media (prefers-reduced-motion:reduce){.drawer.pulled{animation:none}.front,.front:hover{transition:none}}
</style>
</head>
<body>
<div class="chest" id="chest" data-light="10" data-repeat="1">
  <div class="top">
    <div class="plate">
      <h1>Dungeon Block Sets</h1>
      <p>Original 16&times;16 blocks for the seventeen type dungeons. Each type has its own shape language, and its three depth bands change as you go down.</p>
    </div>
    <div class="switches" role="group" aria-label="How the blocks are shown">
      <fieldset class="" id="lightset">
        <legend>Light level</legend>
        <div class="seg">
          <label><input type="radio" name="light" value="15"><span>15 Full</span></label>
          <label><input type="radio" name="light" value="10" checked><span>10 Dungeon</span></label>
          <label><input type="radio" name="light" value="4"><span>4 Dim</span></label>
        </div>
      </fieldset>
      <fieldset id="repeatset">
        <legend>Repeat</legend>
        <div class="seg">
          <label><input type="radio" name="repeat" value="1" checked><span>Single</span></label>
          <label><input type="radio" name="repeat" value="3"><span>3&times;3</span></label>
        </div>
      </fieldset>
      <p class="note">Approximate: the light switch darkens every block evenly, which is not the game&rsquo;s own lighting. The loupe always shows a block at full brightness.</p>
    </div>
  </div>
  <div class="body">
    <section class="drawer" id="drawer" aria-label="Open drawer" aria-live="polite"></section>
    <nav aria-label="Dungeon types"><ul class="fronts" id="fronts"></ul></nav>
  </div>
  <div class="foot">
    <p><b>How these reach players.</b> As Polymer virtual blocks: the server sends a vanilla block state and the resource pack re-textures it. A vanilla client can still join; it sees these textures once it accepts the pack, and plain vanilla blocks if it does not. The pool of spare block states is limited, and 159 blocks is the number to check against it.</p>
    <p><b>Where they come from.</b> Every texture is generated by script (the tools/blocks folder) from original recipes, and each file records that. No Pok&eacute;mon, Nintendo or Cobblemon art or motifs are used.</p>
    <p><b>What is drawn.</b> Water, Ghost and Dragon are the pilot sets, drawn and reviewed on screen. The other fourteen types are first passes, not yet reviewed block by block. Nothing here has been seen in the game yet.</p>
  </div>
</div>
<noscript><p style="padding:24px">This board needs JavaScript to open its drawers.</p></noscript>
<script id="data" type="application/json">__DATA__</script>
<script>
(function () {
  var D = JSON.parse(document.getElementById('data').textContent);
  var chest = document.getElementById('chest'), drawer = document.getElementById('drawer'), fronts = document.getElementById('fronts');
  var LIT = { '15': 1, '10': 0.68, '4': 0.34 };
  var ROLE = { wall_outer: 'Wall', wall_mid: 'Wall', wall_deep: 'Wall', trim: 'Trim', floor: 'Floor', border: 'Floor border', pillar: 'Pillar', accent: 'Relief', light: 'Light' };
  var selected = null, spec = null;
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function setLight(v) { chest.setAttribute('data-light', v); chest.style.setProperty('--lit', LIT[v]); }
  function byRole(t, r) { return t.blocks.filter(function (b) { return b.role === r; })[0]; }
  var all = D.types.map(function (t) { return t; });
  var shared = { id: 'shared', name: 'Every type', dungeon: 'The shared vocabulary', status: 'shared', bands: [], palette: [], blocks: D.shared.map(function (s) { return { role: s.role, name: s.name, note: s.note, png: s.png }; }),
    language: 'What a Nest, a cache, a hoard, a hazard, a checkpoint and the way out look like is learned once and means the same in every type.', descent: '' };

  function cellHtml(b, label, sel) {
    var em = b.role === 'light' ? ' data-emissive' : '';
    return '<figure class="spec"><button class="cell" type="button" data-role="' + b.role + '"' + em + ' aria-pressed="' + (sel ? 'true' : 'false') + '" aria-label="' + esc(b.name + ', ' + label) + '">' +
      '<span class="px" style="background-image:url(' + b.png + ')"></span></button><figcaption>' + esc(b.name) + '<i>' + esc(label) + '</i></figcaption></figure>';
  }
  function status(t) {
    if (t.status === 'pilot') return 'Pilot set: every block drawn and reviewed on screen. Not yet seen in the game.';
    if (t.status === 'shared') return 'Shared set: drawn once, used in all seventeen types.';
    return 'First pass: generated by script, not yet reviewed block by block. Expect revisions.';
  }
  function render(id, animate) {
    var t = id === 'shared' ? shared : all.filter(function (x) { return x.id === id; })[0];
    if (!t) return;
    selected = t.id;
    var first = t.id === 'shared' ? t.blocks[0] : byRole(t, 'wall_outer');
    var trays = '', common = '';
    if (t.id === 'shared') {
      common = '<div class="tray"><h3>Six blocks, one meaning each</h3><div class="row">' + t.blocks.map(function (b) { return cellHtml(b, b.note, false); }).join('') + '</div></div>';
    } else {
      trays = '<div class="tray"><h3>Going down: the wall in each band</h3><div class="row">' + ['wall_outer', 'wall_mid', 'wall_deep'].map(function (r, i) {
        var b = byRole(t, r); return cellHtml(b, t.bands[i], false); }).join('') + '</div></div>';
      common = '<div class="tray"><h3>The same in every band</h3><div class="row">' + ['trim', 'floor', 'border', 'pillar', 'accent', 'light'].map(function (r) {
        var b = byRole(t, r); return cellHtml(b, ROLE[r], false); }).join('') + '</div></div>';
    }
    drawer.className = 'drawer' + (animate ? ' pulled' : '');
    drawer.innerHTML =
      '<div class="face"><div class="card"><h2>' + esc(t.name) + '</h2><div class="dg">' + esc(t.dungeon) + '</div><div class="st">' + esc(status(t)) + '</div></div><span class="pull"></span></div>' +
      '<div class="felt"><div class="loupe"><div class="big" id="bigbox"><span class="px" id="bigpx"></span></div><div><b id="lname"></b><small id="lrole"></small><p>Select any block to inspect its pixels.</p></div></div>' +
      '<p class="lang">' + (t.id === 'shared' ? '' : '<strong>Shape language.</strong> ') + esc(t.language) + (t.descent ? ' <strong>Descent.</strong> ' + esc(t.descent) : '') + '</p>' + trays + common + '</div>';
    var big = document.getElementById('bigpx');
    big.style.cssText = 'display:block;width:144px;height:144px;background-repeat:no-repeat;background-size:144px 144px;image-rendering:pixelated;filter:none';
    function inspect(b, label, btn) {
      big.style.backgroundImage = 'url(' + b.png + ')';
      document.getElementById('lname').textContent = b.name;
      document.getElementById('lrole').textContent = label;
      drawer.querySelectorAll('.cell').forEach(function (c) { c.setAttribute('aria-pressed', c === btn ? 'true' : 'false'); });
    }
    var cells = drawer.querySelectorAll('.cell'), list = t.id === 'shared' ? t.blocks : ['wall_outer', 'wall_mid', 'wall_deep', 'trim', 'floor', 'border', 'pillar', 'accent', 'light'].map(function (r) { return byRole(t, r); });
    cells.forEach(function (c, i) {
      var b = list[i], label = t.id === 'shared' ? b.note : (i < 3 ? 'Wall, ' + t.bands[i] : ROLE[b.role]);
      c.addEventListener('click', function () { inspect(b, label, c); });
      c.addEventListener('mouseenter', function () { if (matchMedia('(hover:hover)').matches) inspect(b, label, c); });
    });
    inspect(first, t.id === 'shared' ? first.note : 'Wall, ' + t.bands[0], cells[0]);
    document.querySelectorAll('.front').forEach(function (f) {
      var on = f.getAttribute('data-id') === t.id, tag = f.querySelector('.tag');
      if (on) f.setAttribute('aria-current', 'true'); else f.removeAttribute('aria-current');
      tag.textContent = on ? 'Open' : tag.getAttribute('data-orig'); tag.className = on ? 'tag open' : tag.getAttribute('data-cls');
    });
    if (location.hash !== '#' + t.id) history.replaceState(null, '', '#' + t.id);
  }
  function front(t, shelf) {
    var s = t.id === 'shared' ? t.blocks : [byRole(t, 'wall_outer'), byRole(t, 'wall_mid'), byRole(t, 'wall_deep')];
    var label = t.status === 'pilot' ? 'Pilot' : (t.status === 'shared' ? 'Shared' : 'First pass');
    var cls = t.status === 'pilot' ? 'tag pilot' : 'tag';
    return '<li' + (shelf ? ' class="shelf"' : '') + '><button class="front" type="button" data-id="' + t.id + '" aria-label="Open drawer: ' + esc(t.name) + ', ' + esc(t.dungeon) + '"><div class="card"><b>' + esc(t.name) + '</b><span class="d">' + esc(t.dungeon) + '</span>' +
      '<div class="sw">' + s.map(function (b) { return '<i style="background-image:url(' + b.png + ')"></i>'; }).join('') + '</div><span class="' + cls + '" data-orig="' + label + '" data-cls="' + cls + '">' + label + '</span></div><span class="pull"></span></button></li>';
  }
  fronts.innerHTML = all.map(function (t) { return front(t, false); }).join('') + front(shared, true);
  fronts.addEventListener('click', function (e) {
    var b = e.target.closest('.front'); if (!b) return;
    render(b.getAttribute('data-id'), true);
    if (matchMedia('(max-width:1039px)').matches) {
      var h = drawer.querySelector('h2'); h.setAttribute('tabindex', '-1');
      drawer.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' });
      h.focus({ preventScroll: true });
    }
  });
  document.querySelectorAll('input[name=light]').forEach(function (r) { r.addEventListener('change', function () { setLight(r.value); }); });
  document.querySelectorAll('input[name=repeat]').forEach(function (r) { r.addEventListener('change', function () { chest.setAttribute('data-repeat', r.value); }); });
  setLight('10');
  var start = location.hash.slice(1);
  render(all.concat([shared]).some(function (t) { return t.id === start; }) ? start : 'water', false);
  window.addEventListener('hashchange', function () { var h = location.hash.slice(1); if (h && h !== selected) render(h, true); });
})();
</script>
</body>
</html>
"""

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'outputs/block-designs')
