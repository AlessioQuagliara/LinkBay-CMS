# PLAN.md — LinkBay GEO-Lite

Trasformare LinkBay-CMS (oggi SaaS di monitoraggio SEO con GSC, AI e Paddle) in un micro-CMS **proprietario e leggerissimo** per landing page e schede informative ottimizzate per la GEO (Generative Engine Optimization). Prodotto e brand (LinkBayCMS) di proprietà di Alessio Quagliara, marchio registrato; servizio gestito, non self-hosted né open source.

## Obiettivo e vincoli

- Un form strutturato (identità, offerte/prezzi, FAQ, contatti) salvato come JSON.
- Dagli stessi dati: HTML + Tailwind con JSON-LD Schema.org, Markdown pulito, `llms.txt`, `robots.txt`, `sitemap.xml`.
- Multi-tenant a sottodomini (`cliente.tuodominio.it`) su un solo VPS.
- Riuso di design, sessioni e login già esistenti.
- Nessun cliente attuale: si può resettare il DB e scartare ogni compatibilità all'indietro.
- Stack mantenuto: Flask 3 (il repo non usa Quart), Jinja2, PostgreSQL, Traefik, Docker Compose.

## Principi GEO

1. Il Markdown deve contenere gli stessi fatti dell'HTML. Un test lo verifica.
2. Content negotiation (`Accept: text/markdown` + `Vary: Accept`) sullo stesso URL, più `/index.md` esplicito e `<link rel="alternate" type="text/markdown">`.
3. Lo User-Agent serve SOLO a contare le visite dei bot, mai a cambiare il contenuto (rischio cloaking).
4. `llms.txt` è un extra a basso costo: l'evidenza di efficacia sulle citazioni è debole. Il valore vero è HTML veloce + JSON-LD completo + contenuti chiari.
5. Nessun cookie né sessione sulle pagine pubbliche (cache e velocità).

## Tenere / togliere

| Area | Decisione |
|---|---|
| `app/auth/` (login, OTP, reset, captcha, forms) | Tieni |
| `models/user.py`, `email_otp.py`, `password_reset_token.py` | Tieni, colonne ridotte |
| `base.html`, `partials/`, `errors/`, layout `dashboard/` | Tieni (design) |
| `settings/`, `i18n.py`, `translations/` | Tieni, riduci stringhe |
| `emails/` (Resend) | Tieni solo OTP e reset |
| `extensions.py` (db, csrf, limiter, login_manager) | Tieni |
| `admin/` (Flask-Admin) | Tieni minimo: utenti e siti |
| `main/`, `landing/` | Riscrivi |
| `ai/`, `chat/`, `linkbay_ai` | Elimina |
| `billing/`, `entitlements/`, `webhooks/`, modelli Paddle/AppSumo/crediti | Elimina |
| `gsc/`, `rules/`, `alerts/`, `audits/`, `exports/`, `demo/`, `jobs/` | Elimina |
| Modelli GSC, `page_alert`, `audit_presentation`, `ai_analysis`, `resource_usage_log` | Elimina |
| Servizi `redis`, `worker` (RQ), `cron` | Elimina |
| Dipendenze: weasyprint, google-*, requests-oauthlib, rq, redis | Elimina |

## Fase 0 — Preparazione (1 h)

- [x] Tag `pre-geo-lite` su `main`, branch `geo-lite`.
- [x] Nessuna migrazione dati: DB di produzione azzerabile.
- [x] Rinomina progetto (es. `linkbay-geo`), aggiorna README.
- [ ] Controlla storia git e file sensibili (`.env*`, `.claude`, `.agents`, `.continue`, `.DS_Store`) prima di rendere pubblico il repo; ripulisci con `git-filter-repo` se serve. **Aperto:** l'indice del repo è pulito ma la STORIA contiene ancora il vecchio LICENSE (contratto privato con dati personali) e i file tool: scelta distruttiva da confermare.

## Fase 1 — Potatura (1-2 gg)

- [x] Togli da `_register_blueprints` tutto tranne `main_bp`, `auth_bp`, `dashboard_bp`, `settings_bp`.
- [x] Rimuovi `init_access_gate`, `init_rate_limits`, context processor crediti AI.
- [x] Elimina i comandi CLI tranne `init-db` e `make-admin`.
- [x] `users` ridotta a: `id`, `email`, `password_hash`, `email_verified`, `locale`, `is_admin`, `created_at`.
- [x] Elimina `_ADDED_COLUMNS` / `_ensure_columns`; introduci **Alembic** con migrazione iniziale pulita (nessun cliente = baseline nuova).
- [x] Ripulisci `templates/` e `tests/`; `pytest` verde su auth e dashboard.
- [x] Rimuovi dipendenze inutili da `requirements.txt`.
- [x] Un blueprint alla volta, test a ogni passo (base.html, layout dashboard e `utils.py` sono condivisi: attenzione agli import orfani).
- [x] Tag: `v0-pruned`.

## Fase 2 — Modello dati (1 gg)

Solo PostgreSQL (niente SQLite per tenant: sessioni e login richiedono comunque Postgres).

```sql
sites(
  id serial PK, user_id int FK users, slug text UNIQUE NOT NULL,
  data jsonb NOT NULL,
  schema_version int DEFAULT 1,
  status text DEFAULT 'active',
  updated_at timestamptz, created_at timestamptz);

bot_hits_daily(
  site_id int FK sites, day date, bot text, format text,
  hits int, PRIMARY KEY(site_id, day, bot, format));

reserved_slugs(slug text PRIMARY KEY);   -- www, app, api, admin, mail...

sessions(...)                            -- gestita da Flask-Session (SQLAlchemy)
```

- [x] Validazione `data` con Pydantic (lunghezze, max FAQ/offerte, URL ammessi).
- [x] Limite siti per utente (es. 3).
- [x] Log bot aggregato: `INSERT ... ON CONFLICT DO UPDATE SET hits = hits + 1`.

## Fase 3 — Motore di rendering (2-3 gg)

Modulo `app/geo/`:

- [x] `schema.py` — modello Pydantic del form.
- [x] `render.py` — `render_all(site) -> {html, md, jsonld}` da un'unica sorgente.
- [x] `templates/public/`: `page.html.j2`, `page.md.j2`, `llms.txt.j2`, `robots.txt.j2`, `sitemap.xml.j2`.
- [x] JSON-LD in un solo `@graph`: `Organization`/`LocalBusiness`, `FAQPage`, `Offer`.
- [x] Un solo CSS Tailwind precompilato, nome con hash, `Cache-Control: immutable`.
- [x] Test di parità: ogni FAQ, prezzo e contatto in HTML è presente anche nel Markdown.

Blueprint `public_bp` (solo host dei tenant):

| Route | Risposta |
|---|---|
| `/` | HTML, o Markdown con `Accept: text/markdown` (`Vary: Accept`) |
| `/index.md` | Markdown esplicito |
| `/llms.txt` | Indice Markdown |
| `/robots.txt` | Regole + riferimenti a sitemap/llms.txt |
| `/sitemap.xml` | Sitemap |

Regole:
- [x] `before_request` per host tenant: nessuna sessione, nessun `Set-Cookie`.
- [x] Cache in memoria per worker con chiave `(site_id, updated_at)`, `ETag` + 304.
- [x] Rilevamento bot da User-Agent solo per il conteggio.
- [x] Slug inesistente o sospeso: 404.

## Fase 4 — Infrastruttura (1 gg)

Traefik resta (resolver `le` con DNS challenge Cloudflare e SAN wildcard già presenti).

- [x] Compose finale con soli `traefik`, `db`, `web`. Via `redis`, `worker`, `cron`.
- [x] Flask-Session su backend SQLAlchemy (`SESSION_TYPE = "sqlalchemy"`).
- [x] Rate limiter con `memory://` (un solo container) o Redis minimo se servono limiti condivisi.
- [x] Pulizia sessioni scadute con comando CLI da cron dell'host.
- [x] Togli il bind mount `.:/app` in produzione: solo immagine.
- [x] Router Traefik: dashboard su `app.tuodominio.it` (priority alta) + `HostRegexp` per i tenant (priority bassa).

```yaml
labels:
  - "traefik.enable=true"
  - "traefik.http.services.geo.loadbalancer.server.port=3000"
  - "traefik.http.routers.geo-app.rule=Host(`app.tuodominio.it`)"
  - "traefik.http.routers.geo-app.priority=100"
  - "traefik.http.routers.geo-app.entrypoints=websecure"
  - "traefik.http.routers.geo-app.tls.certresolver=le"
  - "traefik.http.routers.geo-app.service=geo"
  - "traefik.http.routers.geo-sites.rule=HostRegexp(`^[a-z0-9-]+\\.tuodominio\\.it$`)"
  - "traefik.http.routers.geo-sites.priority=10"
  - "traefik.http.routers.geo-sites.entrypoints=websecure"
  - "traefik.http.routers.geo-sites.tls.certresolver=le"
  - "traefik.http.routers.geo-sites.tls.domains[0].main=tuodominio.it"
  - "traefik.http.routers.geo-sites.tls.domains[0].sans=*.tuodominio.it"
  - "traefik.http.routers.geo-sites.service=geo"
```

- [x] `before_request`: host app -> dashboard/auth; sottodominio -> `public_bp`.

## Fase 5 — Dashboard e lancio (2-3 gg)

- [x] Dashboard: elenco siti, editor a form con anteprima HTML / Markdown / JSON-LD, statistiche bot.
- [x] Riuso layout, sidebar e partial; via voci Billing, AI, GSC, Audit.
- [x] Signup con OTP esistente, slug riservati, rate limit.
- [x] Test: parità contenuti, header (`Vary`, `ETag`, `Content-Type`), 404, assenza di `Set-Cookie` sul pubblico.
- [x] README, LICENSE, CONTRIBUTING.
- [ ] Deploy e smoke test con 2-3 siti reali (i tuoi).

## Tempi

7-10 giorni netti; a ritmo part-time circa 3-4 settimane.

## Rischi

- Import orfani dopo la potatura (file condivisi): procedere per blueprint, test continui.
- Nessun cliente dopo mesi di marketing: il problema non è tecnico. Prima del lancio definire una nicchia (es. professionisti locali: LocalBusiness + FAQPage + Offer) e validarla con 5-10 persone contattate direttamente, prima di costruire funzioni extra.
- Abusi sul servizio: slug riservati, limite siti per utente, rate limit al signup, dimensioni massime dei campi, escape dell'input.

## Dopo l'MVP (non ora)

- Domini personalizzati con il resolver `le-http` già presente in Traefik.
- Più template grafici.
- Export/import JSON dei siti.
