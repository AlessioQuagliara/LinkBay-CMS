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
    var steps = Array.prototype.slice.call(document.querySelectorAll("#wizard-steps .wz-step"));
    var tipEl = document.getElementById("wizard-tip");
    var back = document.getElementById("wz-back");
    var next = document.getElementById("wz-next");
    var submit = document.getElementById("wz-submit");
    var current = 0;

    function show(i) {
      current = Math.max(0, Math.min(panels.length - 1, i));
      panels.forEach(function (p, idx) { p.classList.toggle("active", idx === current); });
      steps.forEach(function (s, idx) {
        s.classList.toggle("wz-on", idx === current);
        s.classList.toggle("wz-done", idx < current);
      });
      // il tip dello step 1 viene riscritto da applyMode() in base alla modalità
      tipEl.textContent = panels[current].getAttribute("data-tip") || "";
      back.hidden = current === 0;
      next.hidden = current === panels.length - 1;
      submit.hidden = current !== panels.length - 1;
      if (current === panels.length - 1) fillSummary();
      (form.closest("main") || window).scrollTo ? window.scrollTo({ top: 0, behavior: "smooth" }) : null;
      // anteprima live: riallinea dopo il cambio step (i campi repeater appena resi visibili)
      if (typeof pvRefresh === "function") pvRefresh();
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
        if (pvRefresh) pvRefresh();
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
        if (pvRefresh) pvRefresh();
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
      var ext = (form.querySelector('[name="external_url"]') || {}).value || "—";
      var st = (form.querySelector('[name="schema_type"]') || {});
      var tipo = st.selectedIndex >= 0 ? st.options[st.selectedIndex].text : "—";
      var domainEl = form.querySelector("[data-domain]");
      var domain = domainEl ? domainEl.getAttribute("data-domain") : "";
      var headless = form.getAttribute("data-mode") === "headless";
      var rows = [
        ["Attività", name],
        ["Indirizzo", headless ? ext : slug + (domain ? "." + domain : "")],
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

    /* ---------- modalità sito: landing standalone vs integrazione headless ----------
       I blocchi [data-mode-block] nell'HTML (slug, URL esterno, Aspetto, nota) si
       scambiano secondo la modalità; il server valida comunque lo stesso campo. */
    var slugEl = form.querySelector('input[name="slug"]');
    var extEl = form.querySelector('input[name="external_url"]');
    var submitLabel = document.getElementById("wz-submit-label");
    var MODE_TIPS = {
      standalone: "Scegli uno slug corto: sarà il tuo indirizzo pubblico definitivo e non potrà essere modificato in seguito.",
      headless: "Inserisci l'URL del sito esistente: LinkBay erogherà JSON-LD, Markdown e llms.txt su quel dominio; la grafica resta nel tuo CMS."
    };
    function currentMode() {
      var checked = form.querySelector('input[name="mode"]:checked');
      if (checked) return checked.value;
      return form.getAttribute("data-mode") || "standalone";
    }
    function applyMode() {
      var m = currentMode();
      form.setAttribute("data-mode", m);
      form.querySelectorAll("[data-mode-block]").forEach(function (el) {
        el.classList.toggle("mode-on", el.getAttribute("data-mode-block") === m);
      });
      if (slugEl) {
        if (m === "standalone") slugEl.setAttribute("required", "");
        else slugEl.removeAttribute("required");
      }
      if (extEl) {
        if (m === "headless") extEl.setAttribute("required", "");
        else extEl.removeAttribute("required");
      }
      if (submitLabel) {
        submitLabel.textContent = m === "headless"
          ? "Salva i dati e ottieni lo script"
          : "Pubblica la tua pagina";
      }
      if (panels[0]) panels[0].setAttribute("data-tip", MODE_TIPS[m] || MODE_TIPS.standalone);
      if (current === 0 && tipEl) tipEl.textContent = panels[0] ? panels[0].getAttribute("data-tip") : "";
      // Headless: non c'è una pagina LinkBay da simulare → vista dati AI & JSON-LD.
      if (pvHooks.setTab) pvHooks.setTab(m === "headless" ? "md" : "page");
      if (pvHooks.pageTabEl) pvHooks.pageTabEl.classList.toggle("hidden", m === "headless");
      if (pvRefresh) pvRefresh();
    }
    form.querySelectorAll('input[name="mode"]').forEach(function (r) {
      r.addEventListener("change", applyMode);
    });

    /* ================= live preview (split-screen, solo "nuovo sito") =================
       Ogni riga del form è speculare a un nodo [data-pv]/[data-pv-block] dentro il
       frame: riscriviamo il DOM con textContent (mai innerHTML con dati utente).
       Il frame è uno solo e viene spostato tra aside (desktop) e foglio (mobile). */
    var pvRefresh = null;
    var pvHooks = { setTab: null, pageTabEl: null }; // esposti alla logica modalità
    var frame = document.getElementById("pv-frame");
    if (frame) {
      var pvAside = frame.parentNode;
      var pvPage = frame.querySelector("[data-pv-page]");
      var jsonldBox = frame.querySelector('[data-pv="jsonld"]');
      var paletteSel = document.getElementById("palette-select");
      var logoInput = form.querySelector('input[name="logo"]');
      var logoImg = frame.querySelector('[data-pv="logo"]');
      var logoPh = frame.querySelector('[data-pv="logo-ph"]');
      var domain = form.getAttribute("data-domain") || "linkbay-cms.com";
      var logoUrl = null;

      function pvNodes(k) { return frame.querySelectorAll('[data-pv="' + k + '"]'); }
      function pvText(k, v) { pvNodes(k).forEach(function (el) { el.textContent = v; }); }
      function pvBlock(k, on) {
        frame.querySelectorAll('[data-pv-block="' + k + '"]').forEach(function (el) {
          el.classList.toggle("hidden", !on);
        });
      }
      function fv(name) {
        var el = form.querySelector('[name="' + name + '"]');
        return el ? el.value.trim() : "";
      }
      function collectRepeater(containerId, fields) {
        var out = [];
        var box = document.getElementById(containerId);
        if (!box) return out;
        box.querySelectorAll("[data-item],[data-hour]").forEach(function (item) {
          var row = {}, any = false;
          fields.forEach(function (f) {
            var el = item.querySelector('[name$="_' + f + '"]');
            row[f] = el ? el.value.trim() : "";
            if (row[f]) any = true;
          });
          if (any) out.push(row);
        });
        return out;
      }
      function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
      function qstr(v) { return JSON.stringify(v); }

      // --------- JSON-LD mock: token colorati, righe opzionali corrette ---------
      var JP = "text-slate-500", JK = "text-violet-300", JS = "text-emerald-300/90";
      function jLine(parts, comma) {
        var div = document.createElement("span");
        div.className = "block";
        parts.forEach(function (p) {
          var s = document.createElement("span");
          if (p.cls) s.className = p.cls;
          s.textContent = p.t;
          div.appendChild(s);
        });
        if (comma) {
          var c = document.createElement("span");
          c.className = JP;
          c.textContent = ",";
          div.appendChild(c);
        }
        jsonldBox.appendChild(div);
      }
      function jKv(indent, key, toks, comma) {
        var parts = [{ t: indent, cls: JP }, { t: '"' + key + '"', cls: JK }, { t: ": ", cls: JP }];
        parts = parts.concat(toks);
        jLine(parts, comma);
      }
      function jRender(entries) {
        jsonldBox.textContent = "";
        jLine([{ t: "{", cls: JP }], false);
        entries.forEach(function (e, i) { jKv("  ", e[0], e[1], i < entries.length - 1); });
        jLine([{ t: "}", cls: JP }], false);
      }

      function pvRender() {
        var name = fv("name") || "Nome attività";
        var slug = fv("slug") || "tuoslug";
        var tagline = fv("tagline");
        var desc = fv("description");
        var phone = fv("phone"), email = fv("email"), pr = fv("price_range");
        var street = fv("address_street"), locality = fv("address_locality");
        var st = form.querySelector('[name="schema_type"]');
        var stOpt = st && st.selectedIndex >= 0 ? st.options[st.selectedIndex] : null;
        var schemaType = stOpt ? stOpt.value : "LocalBusiness";
        // URL canonico: dominio del cliente in headless, sottodominio LinkBay
        // in standalone (il JSON-LD mockato deve essere quello reale).
        var headless = form.getAttribute("data-mode") === "headless";
        var ext = fv("external_url").replace(/\/+$/, "");
        var base = headless ? (ext || "https://tuosito.it") : "https://" + slug + "." + domain;
        var url = base + "/";

        pvText("name", name);
        pvText("url", base);
        pvText("url-page", url);
        pvText("initial", name.charAt(0).toUpperCase());
        pvText("type-label", stOpt ? stOpt.textContent : "Attività");
        pvText("tagline", tagline);
        pvText("description", desc);
        pvText("price_range", pr);
        var addr = [street, locality].filter(Boolean).join(", ");
        pvText("addr", addr);
        pvBlock("tagline", !!tagline);
        pvBlock("md-tagline", !!tagline);
        pvBlock("description", !!desc);
        pvBlock("md-desc", !!desc);
        pvBlock("contact", !!(phone || email));
        pvBlock("price", !!pr);
        pvBlock("addr", !!addr);

        // --- link (chips nel footer + sameAs nel JSON-LD) ---
        var linkRows = collectRepeater("links-repeat", ["label", "url"]);
        var linkNames = linkRows.map(function (l) { return l.label; }).filter(Boolean).slice(0, 4).join(" · ");
        pvText("links", linkNames);
        pvBlock("links", !!linkNames);

        // --- offerte: lista mini (HTML) e righe markdown (crawler) ---
        var offers = collectRepeater("offers-repeat", ["name", "price", "description"]);
        var list = frame.querySelector('[data-pv="offer-list"]');
        list.textContent = "";
        offers.slice(0, 3).forEach(function (o) {
          var row = document.createElement("div");
          row.className = "flex items-baseline justify-between gap-2 border-b pv-hair pb-1";
          var n = document.createElement("span");
          n.className = "font-semibold";
          n.textContent = o.name;
          row.appendChild(n);
          if (o.price) {
            var p = document.createElement("span");
            p.className = "pv-accent font-bold";
            p.textContent = o.price;
            row.appendChild(p);
          }
          list.appendChild(row);
          if (o.description) {
            var dd = document.createElement("p");
            dd.className = "pv-muted text-[9px] mt-0.5";
            dd.textContent = o.description;
            list.appendChild(dd);
          }
        });
        if (offers.length > 3) {
          var more = document.createElement("p");
          more.className = "pv-muted text-[9px] mt-1";
          more.textContent = "… e altre " + (offers.length - 3);
          list.appendChild(more);
        }
        pvBlock("offers-page", offers.length > 0);

        var mdo = frame.querySelector('[data-pv="md-offer-list"]');
        mdo.textContent = "";
        offers.slice(0, 6).forEach(function (o) {
          var line = document.createElement("span");
          line.className = "block";
          line.appendChild(document.createTextNode("\n"));
          var h = document.createElement("span");
          h.className = "text-emerald-300/90";
          h.textContent = "### " + o.name + (o.price ? " — " + o.price : "");
          line.appendChild(h);
          line.appendChild(document.createTextNode("\n"));
          if (o.description) {
            var dd2 = document.createElement("span");
            dd2.className = "text-slate-400";
            dd2.textContent = o.description + "\n";
            line.appendChild(dd2);
          }
          mdo.appendChild(line);
        });
        pvBlock("md-offers", offers.length > 0);

        // --- contatti nel markdown ---
        var mdc = frame.querySelector('[data-pv="md-contact-list"]');
        mdc.textContent = "";
        var cl = [];
        if (addr) cl.push("- Indirizzo: " + addr);
        if (phone) cl.push("- Telefono: " + phone);
        if (email) cl.push("- Email: " + email);
        if (pr) cl.push("- Fascia di prezzo: " + pr);
        cl.forEach(function (t) {
          var s = document.createElement("span");
          s.className = "block text-slate-400";
          s.textContent = t + "\n";
          mdc.appendChild(s);
        });
        pvBlock("md-contacts", cl.length > 0);

        // --- FAQ: la prima in entrambe le viste ---
        var faqs = collectRepeater("faqs-repeat", ["question", "answer"]);
        pvText("faq-q", faqs.length ? faqs[0].question : "");
        pvText("faq-a", faqs.length ? faqs[0].answer : "");
        pvBlock("faq", faqs.length > 0);

        // --- JSON-LD (nodo business, solo campi valorizzati) ---
        var entries = [
          ["@type", [{ t: "[ ", cls: JP }, { t: qstr(schemaType), cls: JS }, { t: " ]", cls: JP }]],
          ["@id", [{ t: qstr(url + "#business"), cls: JS }]],
          ["name", [{ t: qstr(name), cls: JS }]],
          ["url", [{ t: qstr(url), cls: JS }]]
        ];
        if (tagline) entries.push(["slogan", [{ t: qstr(tagline), cls: JS }]]);
        if (desc) entries.push(["description", [{ t: qstr(desc), cls: JS }]]);
        if (phone) entries.push(["telephone", [{ t: qstr(phone), cls: JS }]]);
        if (email) entries.push(["email", [{ t: qstr(email), cls: JS }]]);
        if (pr) entries.push(["priceRange", [{ t: qstr(pr), cls: JS }]]);
        if (addr) {
          var ap = ['"@type": "PostalAddress"'];
          if (street) ap.push('"streetAddress": ' + qstr(street));
          if (locality) ap.push('"addressLocality": ' + qstr(locality));
          entries.push(["address", [{ t: "{ " + ap.join(", ") + " }", cls: JS }]]);
        }
        var sameAs = linkRows.map(function (l) { return l.url; }).filter(Boolean).slice(0, 4);
        if (sameAs.length) {
          entries.push(["sameAs", [{ t: "[ ", cls: JP }, { t: sameAs.map(qstr).join(", "), cls: JS }, { t: " ]", cls: JP }]]);
        }
        jRender(entries);
      }

      // --------- palette: swatch ⇄ select hidden ---------
      function pvSyncSwatches() {
        var opt = themeSel ? themeSel.options[themeSel.selectedIndex] : null;
        var allow = ((opt && opt.getAttribute("data-palettes")) || "").split(",").filter(Boolean);
        form.querySelectorAll('input[name="palette_pick"]').forEach(function (r) {
          var ok = !allow.length || allow.indexOf(r.value) !== -1;
          r.disabled = !ok;
          r.closest("label").classList.toggle("off", !ok);
          r.checked = paletteSel ? r.value === paletteSel.value : r.checked;
        });
      }
      function pvApplyPalette() {
        var pick = form.querySelector('input[name="palette_pick"]:checked');
        if (!pick) return;
        if (paletteSel) paletteSel.value = pick.value;
        var ds = pick.dataset;
        if (pvPage) {
          [["bg", "bg"], ["surface", "surface"], ["fg", "fg"], ["muted", "muted"],
           ["accent", "accent"], ["on_accent", "on-accent"], ["border", "border"]].forEach(function (m) {
            pvPage.style.setProperty("--p-" + m[1], ds[m[0]]);
          });
        }
        pvNodes("palette-name").forEach(function (el) { el.textContent = cap(pick.value); });
      }
      function pvApplyTheme() {
        if (pvPage && themeSel) pvPage.setAttribute("data-pv-theme", themeSel.value);
      }
      form.querySelectorAll('input[name="palette_pick"]').forEach(function (r) {
        r.addEventListener("change", function () { pvApplyPalette(); });
      });
      if (logoInput) {
        logoInput.addEventListener("change", function () {
          if (logoUrl) { URL.revokeObjectURL(logoUrl); logoUrl = null; }
          var f = logoInput.files && logoInput.files[0];
          if (f && logoImg && logoPh) {
            logoUrl = URL.createObjectURL(f);
            logoImg.src = logoUrl;
            logoImg.classList.remove("hidden");
            logoPh.classList.add("hidden");
          } else if (logoImg && logoPh) {
            logoImg.removeAttribute("src");
            logoImg.classList.add("hidden");
            logoPh.classList.remove("hidden");
          }
        });
      }

      // --------- tab ---------
      var tabBtns = frame.querySelectorAll("[data-pv-tab]");
      function pvSetTab(t) {
        frame.querySelectorAll("[data-pv-view]").forEach(function (v) {
          v.classList.toggle("hidden", v.getAttribute("data-pv-view") !== t);
        });
        tabBtns.forEach(function (b) {
          var on = b.getAttribute("data-pv-tab") === t;
          b.setAttribute("aria-selected", on ? "true" : "false");
          b.classList.toggle("border-primary", on);
          b.classList.toggle("text-primary", on);
          b.classList.toggle("border-transparent", !on);
          b.classList.toggle("text-base-content/50", !on);
        });
      }
      tabBtns.forEach(function (b) {
        b.addEventListener("click", function () { pvSetTab(b.getAttribute("data-pv-tab")); });
      });
      pvHooks.setTab = pvSetTab;
      pvHooks.pageTabEl = frame.querySelector('[data-pv-tab="page"]');

      // --------- foglio mobile (< xl): sposta il frame dentro il drawer ---------
      var fab = document.getElementById("pv-fab");
      var sheet = document.getElementById("pv-sheet");
      var slot = document.getElementById("pv-sheet-slot");
      function pvOpen() {
        if (!sheet) return;
        sheet.classList.remove("hidden");
        slot.appendChild(frame);
        document.body.classList.add("pv-lock");
        if (fab) fab.classList.add("hidden");
      }
      function pvClose() {
        if (!sheet || sheet.classList.contains("hidden")) return;
        sheet.classList.add("hidden");
        pvAside.appendChild(frame);
        document.body.classList.remove("pv-lock");
        if (fab) fab.classList.remove("hidden");
      }
      if (fab) fab.addEventListener("click", pvOpen);
      if (sheet) {
        sheet.querySelector("#pv-sheet-close").addEventListener("click", pvClose);
        sheet.querySelector("#pv-sheet-bg").addEventListener("click", pvClose);
      }
      document.addEventListener("keydown", function (e) { if (e.key === "Escape") pvClose(); });
      var mq = window.matchMedia("(min-width: 1280px)");
      var onMq = function (e) { if (e && e.matches) pvClose(); };
      if (mq.addEventListener) mq.addEventListener("change", onMq); else mq.addListener(onMq);

      // --------- reattività: qualunque input/select nel form ---------
      form.addEventListener("input", pvRender);
      form.addEventListener("change", function () { pvRender(); pvApplyPalette(); });
      if (themeSel) themeSel.addEventListener("change", function () { pvSyncSwatches(); });
      if (paletteSel) paletteSel.addEventListener("change", pvSyncSwatches);

      pvRefresh = function () {
        pvSyncSwatches();
        pvRender();
        pvApplyPalette();
        pvApplyTheme();
      };
      pvSetTab("page");
      pvRefresh();
    }

    applyMode(); // dopo i blocchi preview: usa i loro hook (pvHooks)
    show(0);
  });
})();
