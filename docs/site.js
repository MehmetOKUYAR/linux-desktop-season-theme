/* Snow that falls on the page and piles up on the top edge of [data-pile] elements.
   Click an empty spot to throw a snowball that scatters the nearest pile. */
(function () {
  "use strict";

  // Copy buttons work regardless of motion settings.
  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest("[data-copy]");
    if (!btn) return;
    var src = document.getElementById(btn.getAttribute("data-copy"));
    if (!src) return;
    var text = src.textContent;
    var done = function () {
      btn.textContent = "Copied";
      btn.classList.add("done");
      setTimeout(function () { btn.textContent = "Copy"; btn.classList.remove("done"); }, 1800);
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text); done(); });
    } else { fallbackCopy(text); done(); }
  });
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (err) { /* ignore */ }
    document.body.removeChild(ta);
  }

  var canvas = document.getElementById("snow");
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext("2d");
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var coarse = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;

  var header = document.querySelector(".top");
  var COL = 3;              // pile column width in CSS px
  var W = 0, H = 0, dpr = 1;
  var piles = [];           // { el, left, top, width, h: Float32Array, max }
  var flakes = [];
  var bits = [];            // short-lived particles (snowball, bursts)
  var balls = [];
  var running = false, rafId = 0, last = 0, lastMeasure = 0, wind = 0, windT = 0;

  function resizeCanvas() {
    W = canvas.clientWidth || document.documentElement.clientWidth;
    H = canvas.clientHeight || window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, coarse ? 1.5 : 2);
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function pileMax(width) { return Math.max(5, Math.min(16, width * 0.06)); }

  // Measure targets in document coordinates; keep pile shape when width changes.
  function measure() {
    var sx = window.scrollX, sy = window.scrollY;
    var els = document.querySelectorAll("[data-pile]");
    var next = [];
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var r = el.getBoundingClientRect();
      if (r.width < 8 || r.height === 0) continue;
      // keep the pile on the flat part of rounded shapes (pill buttons, cards)
      var rad = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, r.height / 2);
      var inset = rad * 0.7, w = r.width - inset * 2;
      if (w < 8) continue;
      var old = null;
      for (var j = 0; j < piles.length; j++) if (piles[j].el === el) { old = piles[j]; break; }
      var n = Math.max(2, Math.round(w / COL) + 1);
      var h = new Float32Array(n);
      if (old) {
        for (var k = 0; k < n; k++) h[k] = old.h[Math.min(old.h.length - 1, Math.round(k * (old.h.length - 1) / (n - 1)))];
      }
      next.push({ el: el, left: r.left + sx + inset, top: r.top + sy, width: w, h: h, max: pileMax(w) });
    }
    piles = next;
  }

  // Cap at each column: rounded at both ends so piles look like snow, not bricks.
  function capAt(p, i) {
    var n = p.h.length - 1;
    var edge = Math.min(i, n - i) * COL;
    var t = Math.min(1, edge / (p.max * 1.6));
    return p.max * Math.sqrt(t);
  }

  function deposit(p, x, amount) {
    var c = Math.round((x - p.left) / COL);
    for (var d = -4; d <= 4; d++) {
      var i = c + d;
      if (i < 0 || i >= p.h.length) continue;
      var add = amount * Math.exp(-(d * d) / 6);
      p.h[i] = Math.min(capAt(p, i), p.h[i] + add);
    }
    // let steep steps slide a little
    for (var s = Math.max(1, c - 6); s < Math.min(p.h.length - 1, c + 6); s++) {
      var diff = p.h[s] - p.h[s + 1];
      if (Math.abs(diff) > 2.2) { var m = diff * 0.25; p.h[s] -= m; p.h[s + 1] = Math.min(capAt(p, s + 1), p.h[s + 1] + m); }
    }
  }

  function prefill(amount) {
    for (var i = 0; i < piles.length; i++) {
      var p = piles[i];
      var phase = Math.random() * 6;
      for (var k = 0; k < p.h.length; k++) {
        var wave = 0.75 + 0.25 * Math.sin(k * 0.21 + phase) * Math.sin(k * 0.057 + phase * 2);
        p.h[k] = Math.max(p.h[k], capAt(p, k) * amount * wave);
      }
    }
  }

  function newFlake(top) {
    return {
      x: Math.random() * W,
      y: top ? -10 - Math.random() * 40 : Math.random() * H,
      r: 1 + Math.random() * (coarse ? 1.8 : 2.2),
      vy: 28 + Math.random() * 42,
      ph: Math.random() * 6.28,
      sw: 8 + Math.random() * 18,
      prevDocY: null
    };
  }

  function flakeTarget() {
    var area = W * H;
    var n = Math.round(area / (coarse ? 11000 : 8500));
    return Math.max(25, Math.min(coarse ? 55 : 160, n));
  }

  function syncFlakeCount() {
    var target = flakeTarget();
    while (flakes.length < target) flakes.push(newFlake(false));
    if (flakes.length > target) flakes.length = target;
  }

  function step(dt, t) {
    var sy = window.scrollY, sx = window.scrollX;
    windT += dt;
    wind = 10 * Math.sin(windT * 0.13) + 5 * Math.sin(windT * 0.41);

    // candidates: piles whose top is in or near the viewport
    var vis = [];
    for (var i = 0; i < piles.length; i++) {
      var p = piles[i];
      var vt = p.top - sy;
      if (vt > -30 && vt < H + 30) vis.push(p);
    }

    for (var f = 0; f < flakes.length; f++) {
      var fl = flakes[f];
      fl.y += fl.vy * dt;
      fl.x += (wind + Math.sin(t * 0.0012 + fl.ph) * fl.sw) * dt;
      if (fl.x < -10) fl.x += W + 20; else if (fl.x > W + 10) fl.x -= W + 20;
      var docY = fl.y + sy, docX = fl.x + sx;
      if (fl.prevDocY !== null && Math.abs(docY - fl.prevDocY) < 24) {
        for (var v = 0; v < vis.length; v++) {
          var q = vis[v];
          if (docX < q.left || docX > q.left + q.width) continue;
          var c = Math.round((docX - q.left) / COL);
          var surf = q.top - q.h[Math.max(0, Math.min(q.h.length - 1, c))];
          if (fl.prevDocY + fl.r < surf && docY + fl.r >= surf) {
            deposit(q, docX, fl.r * 0.55);
            flakes[f] = fl = newFlake(true);
            docY = fl.y + sy;
            break;
          }
        }
      }
      fl.prevDocY = fl.y + sy;
      if (fl.y > H + 10) { flakes[f] = newFlake(true); flakes[f].prevDocY = null; }
    }

    // snowballs
    for (var b = balls.length - 1; b >= 0; b--) {
      var ball = balls[b];
      ball.t += dt / ball.dur;
      if (ball.t >= 1) { impact(ball.tx, ball.ty); balls.splice(b, 1); continue; }
    }

    for (var k = bits.length - 1; k >= 0; k--) {
      var bit = bits[k];
      bit.life -= dt;
      if (bit.life <= 0) { bits.splice(k, 1); continue; }
      bit.vy += 900 * dt;
      bit.x += bit.vx * dt;
      bit.y += bit.vy * dt;
    }
  }

  function draw() {
    // viewport can change without a resize event (mobile toolbars, headless)
    if (canvas.clientWidth !== W || canvas.clientHeight !== H) { resizeCanvas(); measure(); }
    var sy = window.scrollY, sx = window.scrollX;
    ctx.clearRect(0, 0, W, H);

    // piles (clipped below the sticky header)
    var hb = header ? header.getBoundingClientRect().bottom : 0;
    ctx.save();
    ctx.beginPath(); ctx.rect(0, hb, W, H - hb); ctx.clip();
    ctx.fillStyle = "#f4f8fd";
    ctx.shadowColor = "rgba(160, 196, 235, .55)";
    ctx.shadowBlur = 6;
    ctx.beginPath();
    for (var i = 0; i < piles.length; i++) {
      var p = piles[i];
      var top = p.top - sy, left = p.left - sx;
      if (top < -20 || top > H + 20) continue;
      ctx.moveTo(left, top + 0.5);
      for (var k = 0; k < p.h.length; k++) {
        var x = left + Math.min(p.width, k * COL);
        ctx.lineTo(x, top + 0.5 - p.h[k]);
      }
      ctx.lineTo(left + p.width, top + 0.5);
      ctx.closePath();
    }
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.restore();

    // flakes
    if (!reduced) {
      ctx.fillStyle = "rgba(244, 248, 253, .9)";
      ctx.beginPath();
      for (var f = 0; f < flakes.length; f++) {
        var fl = flakes[f];
        ctx.moveTo(fl.x + fl.r, fl.y);
        ctx.arc(fl.x, fl.y, fl.r, 0, 6.2832);
      }
      ctx.fill();
    }

    // snowballs in flight
    for (var b = 0; b < balls.length; b++) {
      var ball = balls[b], t = ball.t;
      var bx = ball.sx + (ball.tx - ball.sx) * t;
      var by = ball.sy + (ball.ty - ball.sy) * t - ball.arc * 4 * t * (1 - t);
      var rad = 9 - 3 * t;
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.arc(bx, by, rad, 0, 6.2832); ctx.fill();
      ctx.fillStyle = "rgba(150, 185, 225, .55)";
      ctx.beginPath(); ctx.arc(bx + rad * 0.3, by + rad * 0.35, rad * 0.6, 0, 6.2832); ctx.fill();
    }

    if (bits.length) {
      ctx.fillStyle = "#f4f8fd";
      ctx.beginPath();
      for (var j = 0; j < bits.length; j++) {
        var bt = bits[j];
        ctx.moveTo(bt.x + bt.r, bt.y);
        ctx.arc(bt.x, bt.y, bt.r, 0, 6.2832);
      }
      ctx.fill();
    }
  }

  function burst(x, y, count, power) {
    for (var i = 0; i < count; i++) {
      var a = -Math.PI / 2 + (Math.random() - 0.5) * 2.6;
      var s = power * (0.35 + Math.random() * 0.75);
      bits.push({ x: x, y: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, r: 1 + Math.random() * 2.2, life: 0.6 + Math.random() * 0.5 });
    }
  }

  // Hit point in viewport coords; scatter any pile within reach.
  function impact(x, y) {
    var sy = window.scrollY, sx = window.scrollX;
    var docX = x + sx, docY = y + sy, hit = false;
    for (var i = 0; i < piles.length; i++) {
      var p = piles[i];
      if (docX < p.left - 30 || docX > p.left + p.width + 30) continue;
      if (docY < p.top - p.max - 40 || docY > p.top + 30) continue;
      var c = Math.round((docX - p.left) / COL), removed = 0;
      for (var k = Math.max(0, c - 18); k <= Math.min(p.h.length - 1, c + 18); k++) {
        var f = 1 - Math.abs(k - c) / 19;
        var take = p.h[k] * Math.min(1, f * 1.4);
        p.h[k] -= take; removed += take;
        if (take > 0.6 && Math.random() < 0.5) {
          bits.push({ x: p.left - sx + k * COL, y: p.top - sy - p.h[k] - 2, vx: (k - c) * 14 + (Math.random() - 0.5) * 80, vy: -160 - Math.random() * 260, r: 1 + Math.random() * 2.2, life: 0.7 + Math.random() * 0.5 });
        }
      }
      if (removed > 0.5) hit = true;
    }
    burst(x, y, hit ? 16 : 22, hit ? 260 : 220);
  }

  function throwBall(tx, ty) {
    var sx = tx < W / 2 ? W * 0.82 : W * 0.18;
    var dist = Math.hypot(tx - sx, H + 20 - ty);
    balls.push({ sx: sx, sy: H + 20, tx: tx, ty: ty, t: 0, dur: Math.min(0.55, 0.28 + dist / 2400), arc: Math.min(160, dist * 0.25) });
    if (!running) start();
  }

  function loop(t) {
    if (!running) return;
    var dt = last ? Math.min(0.05, (t - last) / 1000) : 0.016;
    last = t;
    // re-measure targets twice a second: catches reflows that fire no event
    // (font swap, viewport set before first layout, late images)
    if (t - lastMeasure > 500) { lastMeasure = t; measure(); }
    step(dt, t);
    draw();
    rafId = requestAnimationFrame(loop);
  }
  function start() {
    if (running || document.hidden) return;
    running = true; last = 0;
    rafId = requestAnimationFrame(loop);
  }
  function stop() { running = false; cancelAnimationFrame(rafId); }

  // Static mode for reduced motion: draw the piles, redraw on scroll.
  var queued = false;
  function redrawSoon() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; draw(); });
  }

  var resizeTimer = 0;
  function relayout() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      resizeCanvas(); measure();
      if (reduced) { prefill(0.6); redrawSoon(); } else syncFlakeCount();
    }, 120);
  }

  function init() {
    resizeCanvas();
    measure();
    if (reduced) {
      prefill(0.6);
      draw();
      window.addEventListener("scroll", redrawSoon, { passive: true });
    } else {
      prefill(0.3);
      syncFlakeCount();
      start();
      document.addEventListener("visibilitychange", function () { if (document.hidden) stop(); else start(); });
      document.addEventListener("click", function (e) {
        if (e.defaultPrevented || e.button !== 0) return;
        if (e.target.closest("a, button, summary, input, textarea, select, label, pre, code, .cmd, .top")) return;
        var sel = window.getSelection && window.getSelection();
        if (sel && !sel.isCollapsed) return;
        throwBall(e.clientX, e.clientY);
      });
    }
    window.addEventListener("resize", relayout);
    if (window.ResizeObserver) new ResizeObserver(relayout).observe(document.body);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(relayout);
    window.addEventListener("load", relayout);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
