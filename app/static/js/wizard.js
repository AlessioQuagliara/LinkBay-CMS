/* Wizard della dashboard: stepper, consigli contestuali, validazione per step,
   repeater dinamici (Offerte/FAQ/Link/Orari) con max, scorciatoie orari,
   riepilogo. Vanilla JS, nessuna dipendenza. Se JS non gira, il form resta
   monolitico e utilizzabile (progressive enhancement: la classe .js-on è
   aggiunta qui). */
(function () {
  "use strict";
  var LIMITS = { offer: 8, faq: 8, link: 10, hour: 7 };
  var WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
  var ALL = WEEK.concat(["Saturday", "Sunday"]);

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  function indicesUsed(form, prefix, field) {
    var re = new RegExp("^" + prefix + "_(\\d+)_" + field + "$");
    var out = [];
    form.querySelectorAll("input[name], textarea[name]").forEach(function (el) {
      var m = re.exec(el.getAttribute("name"));
      if (m) out.push(parseInt(m[1], 10));
    });
    return out;
  }

  function nextIndex(form, prefix, field) {
    var used = indicesUsed(form, prefix, field);
    return used.length ? Math.max.apply(null, used) + 1 : 0;
  }

  function count(form, prefix, field) {
    var container = document.getElementById(prefix === "hour" ? "hours-repeat" : prefix + "s-repeat");
    return container ? container.querySelectorAll("[data-item],[data-hour]").length : 0;
  }

  ready(function () {
    var form = document.getElementById("siteForm");
    if (!form) return;
    form.classList.add("js-on");

    var panels = Array.prototype.slice.call(form.querySelectorAll(".wizard-step"));
    var steps = Array.prototype.slice.call(document.querySelectorAll("#wizard-steps .step"));
    var tipEl = document.getElementById("wizard-tip");
    var back = document.getElementById("wz-back");
    var next = document.getElementById("wz-next");
    var submit = document.getElementById("wz-submit");
    var current = 0;

    function show(i) {
      current = Math.max(0, Math.min(panels.length - 1, i));
      panels.forEach(function (p, idx) { p.classList.toggle("active", idx === current); });
      steps.forEach(function (s, idx) { s.classList.toggle("step-primary", idx <= current); });
      tipEl.textContent = panels[current].getAttribute("data-tip") || "";
      back.hidden = current === 0;
      next.hidden = current === panels.length - 1;
      submit.hidden = current !== panels.length - 1;
      if (current === panels.length - 1) fillSummary();
      (form.closest("main") || window).scrollTo ? window.scrollTo({ top: 0, behavior: "smooth" }) : null;
    }

    function requiredIn(panel) {
      return Array.prototype.slice.call(panel.querySelectorAll("[required]"));
    }

    function validStep(i) {
      var bad = null;
      requiredIn(panels[i]).forEach(function (el) {
        if (!el.value.trim()) { el.classList.add("input-error"); if (!bad) bad = el; }
        else el.classList.remove("input-error");
      });
      if (bad) { bad.focus(); return false; }
      return true;
    }

    next && next.addEventListener("click", function () { if (validStep(current)) show(current + 1); });
    back && back.addEventListener("click", function () { show(current - 1); });
    // se JS c'è, il POST avviene solo dall'ultimo step: previeni gli invii prematuri
    form.addEventListener("submit", function (e) {
      if (!submit || submit.hidden) e.preventDefault();
    });

    // ---------- repeater: aggiungi / rimuovi ----------
    form.addEventListener("click", function (e) {
      var addBtn = e.target.closest("[data-add]");
      if (addBtn) {
        var kind = addBtn.getAttribute("data-add");
        if (count(form, kind) >= LIMITS[kind]) return;
        var tpl = document.querySelector('template[data-tpl="' + kind + '"]');
        if (!tpl) return;
        var field = kind === "hour" ? "opens" : (kind === "offer" ? "name" : (kind === "faq" ? "question" : "label"));
        var idx = nextIndex(form, kind, field);
        var html = tpl.innerHTML.split("__I__").join(String(idx));
        var wrap = document.createElement("div");
        wrap.innerHTML = html.trim();
        var node = wrap.firstElementChild;
        var container = document.getElementById(kind === "hour" ? "hours-repeat" : kind + "s-repeat");
        container.appendChild(node);
        return;
      }
      var rmBtn = e.target.closest("[data-remove]");
      if (rmBtn) {
        var item = rmBtn.closest("[data-item],[data-hour]");
        var container2 = item.parentNode;
        // lascia sempre almeno un blocco: se è l'ultimo, svuotarlo
        var siblings = container2.querySelectorAll("[data-item],[data-hour]");
        if (siblings.length <= 1) {
          item.querySelectorAll("input:not([type=checkbox]),textarea").forEach(function (i) { i.value = ""; });
          item.querySelectorAll("input[type=checkbox]").forEach(function (c) { c.checked = false; });
        } else {
          item.remove();
        }
        return;
      }
    });

    // ---------- scorciatoie orari ----------
    form.addEventListener("click", function (e) {
      var q = e.target.closest("[data-hour-quick]");
      if (!q) return;
      var block = q.closest("[data-hour]");
      var mode = q.getAttribute("data-hour-quick");
      var want = mode === "week" ? WEEK : (mode === "all" ? ALL : []);
      block.querySelectorAll('[data-days] input[type=checkbox]').forEach(function (c) {
        c.checked = want.indexOf(c.value) !== -1;
      });
      if (mode === "week") { setTimes(block, "09:00", "18:00"); }
      else if (mode === "all") { setTimes(block, "09:00", "19:00"); }
    });
    function setTimes(block, open, close) {
      var o = block.querySelector('input[name$="_opens"]');
      var c = block.querySelector('input[name$="_closes"]');
      if (o && !o.value) o.value = open;
      if (c && !c.value) c.value = close;
    }

    // ---------- riepilogo ----------
    function fillSummary() {
      var s = document.getElementById("wizard-summary");
      if (!s) return;
      var name = (form.querySelector('[name="name"]') || {}).value || "—";
      var slug = (form.querySelector('[name="slug"]') || {}).value || "—";
      var st = (form.querySelector('[name="schema_type"]') || {});
      var tipo = st.selectedIndex >= 0 ? st.options[st.selectedIndex].text : "—";
      var domainEl = form.querySelector("[data-domain]");
      var domain = domainEl ? domainEl.getAttribute("data-domain") : "";
      var rows = [
        ["Attività", name],
        ["Indirizzo", slug + (domain ? "." + domain : "")],
        ["Tipo Schema.org", tipo],
        ["Offerte", String(count(form, "offer"))],
        ["FAQ", String(count(form, "faq"))],
        ["Fasce orarie", String(count(form, "hour"))],
        ["Collegamenti", String(count(form, "link"))]
      ];
      s.innerHTML = rows.map(function (r) {
        return '<li><span class="text-base-content/60">' + r[0] + ":</span> <strong>" + escapeHtml(r[1]) + "</strong></li>";
      }).join("");
    }
    function escapeHtml(t) {
      return String(t).replace(/[&<>"]/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
      });
    }

    // ---------- tema → palette ammesse ----------
    var themeSel = document.getElementById("theme-select");
    var paletteSel = form.querySelector('select[name="palette"]');
    function syncPalettes() {
      if (!themeSel || !paletteSel) return;
      var opt = themeSel.options[themeSel.selectedIndex];
      var allowed = ((opt && opt.getAttribute("data-palettes")) || "").split(",").filter(Boolean);
      Array.prototype.forEach.call(paletteSel.options, function (o) {
        var ok = !allowed.length || allowed.indexOf(o.value) !== -1;
        o.disabled = !ok; o.hidden = !ok;
      });
      var sel = paletteSel.selectedOptions[0];
      if (!sel || sel.disabled) {
        for (var i = 0; i < paletteSel.options.length; i++) {
          if (!paletteSel.options[i].disabled) { paletteSel.value = paletteSel.options[i].value; break; }
        }
      }
    }
    if (themeSel) themeSel.addEventListener("change", syncPalettes);
    syncPalettes();

    show(0);
  });
})();
