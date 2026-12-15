# LinkBayCMS

Micro-CMS **proprietario e leggerissimo** per landing page e schede informative ottimizzate per la **GEO** (Generative Engine Optimization): dagli stessi dati strutturati di un form si generano HTML, Markdown, JSON-LD Schema.org, `llms.txt`, `robots.txt` e `sitemap.xml`.

Ogni sito è pubblicato su un sottodominio (`cliente.linkbay-cms.com`) da un unico VPS con Docker Compose + Traefik. Nessun tracking, nessun cookie e nessuna sessione sulle pagine pubbliche.

## Perché

I motori di ricerca generativi (ChatGPT, Perplexity, Claude, Copilot…) citano pagine che sanno leggere: HTML veloce e leggibile, stessi fatti esposti in Markdown pulito sullo stesso URL, JSON-LD completo (`LocalBusiness`/`Organization` + `FAQPage` + `Offer`). È questo che fa la differenza sulle citazioni — più che `llms.txt`, che qui costa poco e quindi c'è.

## Come funziona

1. In dashboard compili un form: identità (nome, tagline, descrizione, tipo, contatti, indirizzo, orari), offerte/prezzi, FAQ, link.
2. Il salvataggio valida tutto con **Pydantic** (lunghezze, massimali, URL solo http/https, niente HTML) e lo mette in un JSON (`sites.data`).
3. Da quell'unico JSON, `app/geo/render.py` produce **tutte** le rappresentazioni: la parità HTML↔Markdown è verificata dai test.

| URL (sul sottodominio del sito) | Contenuto |
|---|---|
| `/` | HTML; Markdown con `Accept: text/markdown` (stesso URL, `Vary: Accept`) |
| `/index.md` | Markdown esplicito |
| `/llms.txt` | Indice in stile llms.txt |
| `/robots.txt` | Regole + riferimenti a sitemap e versione Markdown |
| `/sitemap.xml` | Sitemap |

Lo User-Agent serve **solo** a contare le visite dei bot (`/dashboard/sites/<id>/stats`) — non cambia mai il contenuto: niente cloaking.

## Stack

- **Flask 3** + Jinja2 + **PostgreSQL** (sessioni in DB con Flask-Session, nessuna Redis)
- **Pydantic** per la validazione, **Alembic** per lo schema
- **Traefik** con certificato wildcard (DNS challenge Cloudflare)
- CSS Tailwind **precompilato** (nome con digest, `Cache-Control: immutable`): l'app runtime non ha dipendenze JavaScript

## Sviluppo locale

```bash
cp .env.example .env            # impostare SECRET_KEY (vedi commento nel file)
python3 -m venv venv && venv/bin/pip install -r requirements-dev.txt

docker compose up -d db         # solo il Postgres (porta 5432)
venv/bin/flask --app run.py init-db   # oppure: venv/bin/python run.py
venv/bin/python run.py          # http://localhost:3000
```

Per provare i sottodomini in locale: `BASE_DOMAIN=localhost` in `.env`, poi
`http://tuoslug.localhost:3000/` (macOS e Chrome risolvono `*.localhost` da
soli). Crea un utente da `/auth/register` (in dev senza Resend il codice OTP è
mostrato a schermo) e un admin con `flask make-admin <email>`.

Il CSS dei siti pubblici si rigenera con:

```bash
npm install && ./scripts/build_geo_css.sh   # e commita il geo-<hash>.css generato
```

## Produzione

Due file: `compose.prod.yml` (traefik + db + web) e `.env`. Sostituisci
`linkbay-cms.com` con il tuo dominio nel compose e in `.env` (`APP_BASE_URL=https://www.linkbay-cms.com`, `BASE_DOMAIN=linkbay-cms.com`).

```bash
docker compose -f compose.prod.yml build
docker compose -f compose.prod.yml up -d
```

- Il DNS deve avere un record wildcard `*.linkbay-cms.com` (Cloudflare: record `A` `*` → IP del VPS).
- Lo schema del DB è applicato all'avvio via Alembic (hook `on_starting` di gunicorn).
- Sessioni scadute: cron **dell'host** (non serve un container) con
  `docker compose -f compose.prod.yml exec -T web flask cleanup-sessions` una
  volta al giorno.
- Anti-abusi già inclusi: Turnstile sul signup, OTP email, rate limit
  (registrazione 5/min, login 10/min), limite siti per utente
  (`MAX_SITES_PER_USER`), slug riservati, validazione rigida dei campi, host
  sconosciuti respinti (`ALLOW_UNKNOWN_HOSTS=0` di default).

## Struttura del repo

```
app/
  geo/            # il cuore: schema Pydantic, render, blueprint pubblico, host
  models/         # user, site, bot_hit, reserved_slug, email_otp, pwd_reset
  auth/           # login OTP, reset password, captcha (Turnstile)
  dashboard/      # elenco siti, editor, anteprime, statistiche bot
  settings/       # lingua e password
  main/           # pagine legali, /healthz, switch lingua
  admin/          # Flask-Admin: utenti e siti
  emails/         # invio OTP/reset via Resend
  templates/      # design (base.html + partials) e viste auth/dashboard
migrations/       # Alembic (baseline 0001)
tests/            # auth, dashboard, parità/header GEO
scripts/          # build CSS Tailwind
```

## Test

```bash
venv/bin/python -m pytest -q
```

La suite copre: flusso auth completo, CRUD dei siti con validazione e limiti,
parità dei fatti HTML↔FAQ/offerte/contatti (principio GEO #1), content
negotiation, `Vary`/`ETag`/304, `Set-Cookie` assente sui tenant, JSON-LD
`@graph`, 404 per slug inesistenti/sospesi, dispatch degli host, conteggio bot.

## Deploy e smoke test

Dopo il deploy: crea 2–3 siti reali dalla dashboard, poi verifica:

```bash
curl -sI https://tuoslug.linkbay-cms.com/ | grep -E "Vary|ETag|Cache"
curl -s -H "Accept: text/markdown" https://tuoslug.linkbay-cms.com/ | head -5
curl -s https://tuoslug.linkbay-cms.com/llms.txt
```

## Licenza

Prodotto **proprietario** © 2026 Alessio Quagliara — tutti i diritti riservati. Il
nome "LinkBayCMS" e il logo sono marchi registrati a nome di Alessio Quagliara.
Dettagli in [LICENSE](LICENSE). Il documento [CONTRIBUTING.md](CONTRIBUTING.md)
riporta le linee guida tecniche del progetto (uso interno).
