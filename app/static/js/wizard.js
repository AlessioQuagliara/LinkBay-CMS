/* Editor dei siti della dashboard.
   - CREAZIONE: stepper 5 step con validazione per step e riepilogo.
   - MODIFICA: schede dirette (tab) senza stepper forzato + barra sticky di
     salvataggio (data-layout="tabs").
   - Sanitizza lo slug in input, carica gli starter template JSON di categoria,
     color picker con anteprima live, repeater dinamici (offerte/FAQ/link/orari),
     scroll automatico al primo campo con errore (lato server o client).
   Vanilla JS, nessuna dipendenza. Se JS non gira il form resta monolitico e
   utilizzabile (progressive enhancement: la classe .js-on è aggiunta qui). */
(function () {
  "use strict";
  var LIMITS = { offer: 8, faq: 8, link: 10, hour: 7 };
  var WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];
  var ALL = WEEK.concat(["Saturday", "Sunday"]);
  var CURRENCY = { EUR: "€", USD: "$", GBP: "£", CHF: "Fr." };

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }
  function indicesUsed(form, prefix, field) {
    var re = new RegExp("^" + prefix + "_(\\d+)_" + field + "$");
    var out = [];
    form.querySelectorAll("input[name], textarea[name], select[name]").forEach(function (el) {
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
  /* Contrasto testo su colore: stessa logica di on_accent_for (schema.py). */
  function contrastFor(hex) {
    var n = String(hex || "").replace("#", "");
    if (n.length !== 6) return "#ffffff";
    var c = [0, 2, 4].map(function (i) { return parseInt(n.substr(i, 2), 16) / 255; })
      .map(function (v) { return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    var lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    var white = 1.05 / (lum + 0.05), dark = (lum + 0.05) / 0.062;
    return white < 3 && dark > white ? "#0f172a" : "#ffffff";
  }

  ready(function () {
    var form = document.getElementById("siteForm");
    if (!form) return;
    form.classList.add("js-on");
    var layout = form.getAttribute("data-layout") || "wizard";

    var panels = Array.prototype.slice.call(form.querySelectorAll(".wizard-step"));
    var steps = layout === "wizard" ? Array.prototype.slice.call(document.querySelectorAll("#wizard-steps .wz-step")) : [];
    var tabBtns = Array.prototype.slice.call(form.querySelectorAll("[data-tab-btn]"));
    var tipEl = document.getElementById("wizard-tip");
    var back = document.getElementById("wz-back");
    var next = document.getElementById("wz-next");
    var submit = document.getElementById("wz-submit");
    var current = 0;

    function panelIndexOf(el) {
      var panel = el && el.closest ? el.closest(".wizard-step") : null;
      return panel ? panels.indexOf(panel) : -1;
    }

    function show(i, scroll) {
      current = Math.max(0, Math.min(panels.length - 1, i));
      panels.forEach(function (p, idx) { p.classList.toggle("active", idx === current); });
      if (steps.length) {
        steps.forEach(function (s, idx) {
          s.classList.toggle("wz-on", idx === current);
          s.classList.toggle("wz-done", idx < current);
        });
      }
      tabBtns.forEach(function (b, idx) {
        b.setAttribute("aria-selected", idx === current ? "true" : "false");
      });
      // il tip dello step 1 viene riscritto da applyMode() in base alla modalità
      if (tipEl) tipEl.textContent = panels[current].getAttribute("data-tip") || "";
      if (back) back.hidden = current === 0;
      if (next) next.hidden = current === panels.length - 1;
      if (submit) submit.hidden = current !== panels.length - 1;
      if (layout === "wizard" && current === panels.length - 1) fillSummary();
      if (scroll !== false) window.scrollTo({ top: 0, behavior: "smooth" });
      // anteprima live: riallinea dopo il cambio scheda (i campi repeater appena resi visibili)
      if (pvRefresh) pvRefresh();
    }

    function validField(el) {
      if (el.value.trim()) { el.classList.remove("input-error"); return true; }
      el.classList.add("input-error");
      return false;
    }
    function validStep(i) {
      var bad = null;
      var first = null;
      panels[i].querySelectorAll("[required]").forEach(function (el) {
        if (!validField(el) && !first) first = el;
      });
      bad = first;
      if (bad) { bad.focus(); return false; }
      return true;
    }
    /* Primo campo obbligatorio vuoto di TUTTO il form (validazione al POST:
       nelle schede l'utente può salvare dopo aver compilato anche campi di
       altre schede senza "perdere" lo step corrente). */
    function firstInvalid() {
      var bad = null;
      form.querySelectorAll("[required]").forEach(function (el) {
        if (!bad && !el.value.trim()) bad = el;
      });
      return bad;
    }
    /* Porta l'utente dove sta l'errore: scheda attiva, bordo rosso, scroll. */
    function jumpTo(el) {
      var idx = panelIndexOf(el);
      if (idx >= 0) show(idx, false);
      el.classList.add("input-error");
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      try { el.focus({ preventScroll: true }); } catch (e) { el.focus(); }
    }

    if (layout === "wizard") {
      next && next.addEventListener("click", function () { if (validStep(current)) show(current + 1); });
      back && back.addEventListener("click", function () { show(current - 1); });
    }
    if (layout === "tabs") {
      tabBtns.forEach(function (b, idx) {
        b.addEventListener("click", function () { show(idx, false); });
      });
    }
    form.addEventListener("submit", function (e) {
      var bad = firstInvalid();
      if (bad) { e.preventDefault(); jumpTo(bad); return; }
      // wizard: il POST arriva solo dalla barra finale
      if (layout === "wizard" && submit && submit.hidden) e.preventDefault();
    });

    /* ---------- slug: sanitizzazione live (minuscolo, trattini, niente spazi) ---------- */
    var slugEl = form.querySelector('input[name="slug"]');
    if (slugEl && slugEl.type !== "hidden") {
      slugEl.addEventListener("input", function () {
        var clean = this.value.toLowerCase()
          .replace(/[^a-z0-9-]/g, "-")
          .replace(/-+/g, "-")
          .replace(/^-+|-+$/g, "");
        if (clean !== this.value) this.value = clean;
      });
    }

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
          item.querySelectorAll("input:not([type=checkbox]),textarea,select").forEach(function (i) { i.value = ""; });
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

    /* ---------- starter template precompilati per categoria ----------
       La selezione del tipo Schema.org suggerisce l'esempio della categoria:
       offerte, FAQ e orari del JSON (app/geo/templates_data/) riempiono i
       repeater, così non si parte da un form vuoto. Niente file/PDF: solo
       dati strutturati negli stessi campi del form. */
    var starterBox = document.getElementById("starter-box");
    var starterBtn = document.getElementById("starter-load");
    var starterLabel = document.getElementById("starter-label");
    var startersMap = {};
    try { startersMap = JSON.parse(form.getAttribute("data-starters") || "{}"); } catch (err) { startersMap = {}; }
    var starterUrl = form.getAttribute("data-starter-url") || "";
    var starterKey = null;
    var typeSel = document.getElementById("schema-type");

    function updateStarter() {
      if (!starterBox || !typeSel) return;
      starterKey = startersMap[typeSel.value] || null;
      starterBox.classList.toggle("hidden", !starterKey);
      if (starterLabel && starterKey) {
        var opt = typeSel.options[typeSel.selectedIndex];
        starterLabel.textContent = "Esempio «" + (opt ? opt.text : starterKey) + "»";
      }
    }
    if (typeSel) typeSel.addEventListener("change", updateStarter);
    updateStarter();

    function applyStarter(st) {
      if (!st) return;
      fillRepeater("offers-repeat", "offer", st.offers || [], ["name", "description", "price", "price_value", "price_currency", "url"]);
      fillRepeater("faqs-repeat", "faq", st.faqs || [], ["question", "answer"]);
      fillRepeater("hours-repeat", "hour", st.opening_hours || [], ["opens", "closes"], true);
      // i testi "anagrafici" reali restano all'utente: tagline/description/
      // price_range vengono compilati solo se ancora vuoti.
      ["tagline", "description", "price_range"].forEach(function (f) {
        var el = form.querySelector('[name="' + f + '"]');
        if (el && !el.value.trim() && st[f]) el.value = st[f];
      });
      if (pvRefresh) pvRefresh();
    }
    function fillRepeater(containerId, kind, items, fields, withDays) {
      var box = document.getElementById(containerId);
      var tpl = document.querySelector('template[data-tpl="' + kind + '"]');
      if (!box || !tpl) return;
      box.textContent = "";
      items.slice(0, LIMITS[kind]).forEach(function (item, idx) {
        var wrap = document.createElement("div");
        wrap.innerHTML = tpl.innerHTML.split("__I__").join(String(idx));
        var node = wrap.firstElementChild;
        fields.forEach(function (f) {
          var el = node.querySelector('[name$="_' + f + '"]');
          if (!el) return;
          var v = item[f];
          if (v === undefined || v === null) return;
          el.value = String(v);
        });
        if (withDays && Array.isArray(item.days)) {
          node.querySelectorAll("[data-days] input[type=checkbox]").forEach(function (c) {
            c.checked = item.days.indexOf(c.value) !== -1;
          });
        }
        box.appendChild(node);
      });
    }
    if (starterBtn) {
      starterBtn.addEventListener("click", function () {
        if (!starterKey || !starterUrl) return;
        starterBtn.disabled = true;
        fetch(starterUrl.replace("__KEY__", starterKey), { credentials: "same-origin" })
          .then(function (r) { if (!r.ok) throw new Error("starter"); return r.json(); })
          .then(function (st) {
            applyStarter(st);
            starterBtn.textContent = "Esempio caricato ✓";
          })
          .catch(function () { alert("Esempio non disponibile, compila pure a mano."); })
          .finally(function () { starterBtn.disabled = false; });
      });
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

    /* ---------- modalità sito: landing standalone vs integrazione headless ----------
       I blocchi [data-mode-block] nell'HTML (slug, URL esterno, Aspetto, nota) si
       scambiano secondo la modalità; il server valida comunque lo stesso campo. */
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
      if (slugEl && slugEl.type !== "hidden") {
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
      if (current === 0 && tipEl) tipEl.textContent = panels[0].getAttribute("data-tip");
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
      var colorEl = document.getElementById("primary_color");
      var paletteInput = document.getElementById("palette-input");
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
      /* Stesso fallback di display_price (schema.py): prezzo mostrato vuoto →
         "[valore] [simbolo]" dal prezzo numerico. */
      function normalizeOfferPrices(offers) {
        offers.forEach(function (o) {
          if (o.price) return;
          var n = parseFloat(o.price_value);
          if (!isFinite(n) || !o.price_currency) return;
          o.price = (Math.round(n * 100) / 100) + " " + (CURRENCY[o.price_currency] || o.price_currency);
        });
        return offers;
      }

      // --------- color picker: accento live su anteprima + hidden palette ---------
      function pvApplyAccent(hex) {
        if (!hex) return;
        if (pvPage) {
          pvPage.style.setProperty("--p-accent", hex);
          pvPage.style.setProperty("--p-on-accent", contrastFor(hex));
        }
        pvNodes("accent-hex").forEach(function (el) { el.textContent = hex; });
      }
      form.querySelectorAll(".swatch-btn").forEach(function (b) {
        b.addEventListener("click", function () {
          var hex = b.getAttribute("data-color");
          if (colorEl && hex) colorEl.value = hex;
          if (paletteInput) paletteInput.value = b.getAttribute("data-palette") || paletteInput.value;
          form.querySelectorAll(".swatch-btn").forEach(function (x) { x.classList.remove("sw-on"); });
          b.classList.add("sw-on");
          if (pvPage) {
            ["bg", "surface", "fg", "muted", "border"].forEach(function (k) {
              var v = b.getAttribute("data-" + k);
              if (v) pvPage.style.setProperty("--p-" + k, v);
            });
          }
          pvApplyAccent(hex);
          if (pvRefresh) pvRefresh();
        });
      });
      if (colorEl) {
        colorEl.addEventListener("input", function () { pvApplyAccent(colorEl.value); });
        // swatch attivo = colore iniziale corrispondente
        form.querySelectorAll(".swatch-btn").forEach(function (x) {
          if (colorEl && x.getAttribute("data-color") === colorEl.value.toLowerCase()) x.classList.add("sw-on");
        });
      }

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
        var offers = normalizeOfferPrices(collectRepeater("offers-repeat", ["name", "price", "price_value", "price_currency", "description"]));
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

        // --- mini-navbar dinamica: un link per ogni sezione presente ---
        pvBlock("navbar", offers.length > 0 || faqs.length > 0 || !!addr);

        // --- JSON-LD (nodo business, solo campi valorizzati) ---
        var entries = [
          ["@type", [{ t: "[ ", cls: JP }, { t: JSON.stringify(schemaType), cls: JS }, { t: " ]", cls: JP }]],
          ["@id", [{ t: JSON.stringify(url + "#business"), cls: JS }]],
          ["name", [{ t: JSON.stringify(name), cls: JS }]],
          ["url", [{ t: JSON.stringify(url), cls: JS }]]
        ];
        if (tagline) entries.push(["slogan", [{ t: JSON.stringify(tagline), cls: JS }]]);
        if (desc) entries.push(["description", [{ t: JSON.stringify(desc), cls: JS }]]);
        if (phone) entries.push(["telephone", [{ t: JSON.stringify(phone), cls: JS }]]);
        if (email) entries.push(["email", [{ t: JSON.stringify(email), cls: JS }]]);
        if (pr) entries.push(["priceRange", [{ t: JSON.stringify(pr), cls: JS }]]);
        if (addr) {
          var ap = ['"@type": "PostalAddress"'];
          if (street) ap.push('"streetAddress": ' + JSON.stringify(street));
          if (locality) ap.push('"addressLocality": ' + JSON.stringify(locality));
          entries.push(["address", [{ t: "{ " + ap.join(", ") + " }", cls: JS }]]);
        }
        var sameAs = linkRows.map(function (l) { return l.url; }).filter(Boolean).slice(0, 4);
        if (sameAs.length) {
          entries.push(["sameAs", [{ t: "[ ", cls: JP }, { t: sameAs.map(function (u) { return JSON.stringify(u); }).join(", "), cls: JS }, { t: " ]", cls: JP }]]);
        }
        jRender(entries);
      }

      function pvApplyTheme() {
        var themeSel = document.getElementById("theme-select");
        if (pvPage && themeSel) pvPage.setAttribute("data-pv-theme", themeSel.value);
      }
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
      var tabBtnsPv = frame.querySelectorAll("[data-pv-tab]");
      function pvSetTab(t) {
        frame.querySelectorAll("[data-pv-view]").forEach(function (v) {
          v.classList.toggle("hidden", v.getAttribute("data-pv-view") !== t);
        });
        tabBtnsPv.forEach(function (b) {
          var on = b.getAttribute("data-pv-tab") === t;
          b.setAttribute("aria-selected", on ? "true" : "false");
          b.classList.toggle("border-primary", on);
          b.classList.toggle("text-primary", on);
          b.classList.toggle("border-transparent", !on);
          b.classList.toggle("text-base-content/50", !on);
        });
      }
      tabBtnsPv.forEach(function (b) {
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
      form.addEventListener("change", pvRender);

      pvRefresh = function () {
        pvRender();
        pvApplyTheme();
        if (colorEl) pvApplyAccent(colorEl.value);
      };
      pvSetTab("page");
      pvRefresh();
    }

    applyMode(); // dopo i blocchi preview: usa i loro hook (pvHooks)

    /* Priorità iniziale: se il server ha segnato campi con errore (bordo rosso
       o messaggio [data-err]), apri la scheda interessata e scorri lì.
       Altrimenti si parte dalla prima scheda/step. */
    var firstErr = form.querySelector("[data-err]");
    if (!firstErr) firstErr = form.querySelector(".input-error");
    if (firstErr) {
      var idx = panelIndexOf(firstErr);
      show(idx >= 0 ? idx : 0, false);
      firstErr.classList.add("input-error");
      setTimeout(function () {
        firstErr.scrollIntoView({ behavior: "smooth", block: "center" });
      }, 80);
    } else {
      show(0, false);
    }
  });
})();
